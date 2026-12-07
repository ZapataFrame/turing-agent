"""Single-process session lifecycle and cancellation for one configured kiosk."""

import asyncio
import hashlib
import json
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from .conversation import utc_stamp
from .query_context import resolve_followup
from .speech_segments import speech_segments
from .query_progress import progress_scope


class KioskError(Exception):
    def __init__(self, code, message, status, *, retryable=False):
        super().__init__(message)
        self.code = code
        self.status = status
        self.retryable = retryable


CANCELLED = ("request_cancelled", "La respuesta se detuvo.", 409)
EXPIRED = ("session_expired", "La sesión venció por inactividad. Inicia una nueva.", 410)
STALE = ("stale_generation", "La sesión cambió. Inicia una consulta nueva.", 409)
CONFLICT = ("session_conflict", "Ya hay una sesión activa en este kiosco.", 409)
REUSE = ("idempotency_conflict", "Ese identificador ya se usó para otra operación.", 409)
BUSY = ("request_in_progress", "Espera la respuesta o detén la consulta actual.", 409)
MISSING = ("session_not_found", "Inicia una sesión nueva.", 404)
WINDOW = 32
PLAYBACK_GRACE_SECONDS = 5


def key_for(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).digest()


def remember(records, key, value):
    records[key] = value
    if len(records) > WINDOW:
        records.popitem(last=False)


@dataclass
class Work:
    request_id: str
    fingerprint: bytes
    task: asyncio.Task | None = None
    response: dict | None = None
    media_timer: asyncio.TimerHandle | None = None
    kind: str = "query"
    phase: str = "reviewing_query"


@dataclass
class Session:
    id: str
    epoch: int
    created: str
    expiry: float = 0
    expiry_stamp: str = ""
    timer: asyncio.TimerHandle | None = None
    active: Work | None = None
    results: OrderedDict = field(default_factory=OrderedDict)
    history: list = field(default_factory=list)
    completed: OrderedDict = field(default_factory=OrderedDict)
    speech_ids: OrderedDict = field(default_factory=OrderedDict)
    latest_completed: str | None = None


class Sessions:
    def __init__(self, kiosk_id, idle_timeout, request_timeout, idle_warning=30):
        self.on_invalidate = None
        self.kiosk_id = kiosk_id
        self.idle_timeout = idle_timeout
        self.idle_warning = min(idle_warning, idle_timeout)
        self.request_timeout = request_timeout or None
        self.epoch = 0
        self.session = None
        self.last_expired = None
        self.commands = OrderedDict()

    def snapshot(self, session, state=None):
        data = {
            "schema_version": "1.0.0", "kiosk_id": self.kiosk_id, "session_id": session.id,
            "generation_epoch": session.epoch, "created_at": session.created,
            "expires_at": session.expiry_stamp, "idle_timeout_seconds": self.idle_timeout,
            "idle_warning_seconds": self.idle_warning,
            "state": state or ("processing" if session.active else "ready"),
        }
        if data["state"] == "processing":
            data["active_request_id"] = session.active.request_id
        return data

    def create(self):
        self.expire_if_due()
        if self.session:
            raise KioskError(*CONFLICT)
        self.epoch += 1
        self.session = Session(uuid4().hex, self.epoch, utc_stamp())
        self.touch(self.session)
        return self.snapshot(self.session)

    def touch(self, session):
        if session.timer:
            session.timer.cancel()
        loop = asyncio.get_running_loop()
        session.expiry = loop.time() + self.idle_timeout
        session.expiry_stamp = utc_stamp(datetime.now(UTC) + timedelta(seconds=self.idle_timeout))
        session.timer = loop.call_at(session.expiry, self.on_expiry, session)

    def on_expiry(self, session):
        if self.session is not session:
            return
        if self.request_timeout is None and session.active:
            return
        self.expire_if_due()
        if self.session is session:
            loop = asyncio.get_running_loop()
            session.timer = loop.call_later(max(0.001, session.expiry - loop.time()),
                                            self.on_expiry, session)

    def expire_if_due(self):
        session = self.session
        if session and self.request_timeout is None and session.active:
            return
        if session and asyncio.get_running_loop().time() >= session.expiry:
            self.last_expired = session.id
            self.reset()

    def invalidate(self, session):
        if self.on_invalidate is not None:
            self.on_invalidate()
        self.epoch += 1
        session.epoch = self.epoch
        work, session.active = session.active, None
        if work and work.media_timer:
            work.media_timer.cancel()
        if work and work.task and not work.task.done():
            work.task.cancel()

    def reset(self):
        if self.session:
            session, self.session = self.session, None
            self.invalidate(session)
            session.timer.cancel()
            session.results.clear()
            session.history.clear()
            session.completed.clear()
            session.speech_ids.clear()

    def close(self):
        self.reset()
        self.commands.clear()

    def require(self, payload):
        self.expire_if_due()
        session = self.session
        if session is None or session.id != payload["session_id"]:
            if payload["session_id"] == self.last_expired:
                raise KioskError(*EXPIRED)
            raise KioskError(*MISSING)
        if payload["generation_epoch"] != session.epoch:
            raise KioskError(*STALE)
        return session

    def submit(self, payload, execute):
        session = self.require(payload)
        request_id = payload["request_id"]
        fingerprint = key_for(payload)
        previous = session.results.get(request_id)
        if previous:
            if fingerprint != previous.fingerprint:
                raise KioskError(*REUSE)
            if previous.response is not None:
                return previous.response
            if previous is session.active:
                return previous.task
            raise KioskError(*CANCELLED)
        retained = session.completed.get(request_id)
        if retained:
            if retained["fingerprint"] != fingerprint:
                raise KioskError(*REUSE)
            return retained["response"]
        if request_id in session.speech_ids:
            raise KioskError(*REUSE)
        if session.active:
            raise KioskError(*BUSY)
        self.touch(session)
        work = Work(request_id, fingerprint)
        session.active = work
        remember(session.results, request_id, work)
        work.task = asyncio.create_task(self.finish(session, work, payload, execute))
        work.task.add_done_callback(self.observe_result)
        return work.task

    @staticmethod
    def observe_result(task):
        if not task.cancelled():
            task.exception()

    async def finish(self, session, work, payload, execute):
        try:
            def update_phase(phase):
                if self.session is session and session.active is work:
                    work.phase = phase
            with progress_scope(update_phase):
                async with asyncio.timeout(self.request_timeout):
                    response = await execute(payload, session.history.copy())
            self.expire_if_due()
            if self.session is not session or session.active is not work:
                raise KioskError(*CANCELLED)
            work.response = response
            session.latest_completed = work.request_id
            remember(session.completed, work.request_id, {"response": response,
                     "response_kind": getattr(response, "kind", "standard"),
                     "avatar_id": payload.get("avatar_id", "default"), "fingerprint": work.fingerprint})
            question = payload["text"]
            # Store the user's resolved topic even after a non-answer, not an inferred fact.
            question = getattr(response, "effective_question", None) or resolve_followup(question, session.history) or question
            session.history.append({"question": question, "answer": response["text"],
                                    "status": response["status"], "response_kind": getattr(response, "kind", "standard")})
            del session.history[:-2]
            return response
        except asyncio.CancelledError as exc:
            raise KioskError(*CANCELLED) from exc
        except TimeoutError as exc:
            raise KioskError("request_timeout", "La consulta tardó demasiado. Inténtalo de nuevo.",
                             504, retryable=True) from exc
        finally:
            if session.active is work:
                session.active = None
                if self.session is session:
                    self.touch(session)

    def query_status(self, value):
        session = self.require(value)
        work = session.results.get(value["request_id"])
        if work is None or work.kind != "query":
            raise KioskError("request_conflict", "Esa consulta ya no está disponible.", 409)
        if work.response is not None:
            phase = "completed"
        elif session.active is work:
            phase = work.phase
        else:
            raise KioskError(*CANCELLED)
        return {**value, "phase": phase}

    def capture(self, value, action):
        session = self.require(value)
        if action == 'reserve':
            if session.active:
                raise KioskError(*BUSY)
            if (value['request_id'] in session.speech_ids
                    or value['request_id'] in session.results
                    or value['request_id'] in session.completed):
                raise KioskError(*REUSE)
            remember(session.speech_ids, value['request_id'], True)
            work = Work(value['request_id'], key_for(value), kind='capture', phase='reserved')
            session.active = work
            work.media_timer = asyncio.get_running_loop().call_later(50, self.cancel_capture, session, work)
            self.touch(session)
            return
        work = session.active
        if work is None or work.kind != 'capture' or work.request_id != value['request_id']:
            if action == 'cancel':
                return
            raise KioskError(*CANCELLED)
        if action == 'cancel':
            self.cancel_capture(session, work)
        elif (action, work.phase) in {('start', 'reserved'), ('stop', 'recording')}:
            work.phase = 'recording' if action == 'start' else 'recorded'
            work.media_timer.cancel()
            work.media_timer = asyncio.get_running_loop().call_later(50, self.cancel_capture, session, work)
            self.touch(session)
        else:
            raise KioskError(*BUSY)

    def require_capture(self, value):
        session = self.require(value)
        work = session.active
        if work is None or work.kind != 'capture' or work.request_id != value['request_id'] or work.phase != 'recorded':
            raise KioskError(*CANCELLED)
        return session, work

    def cancel_capture(self, session, work):
        if session.active is not work:
            return
        session.active = None
        if work.media_timer:
            work.media_timer.cancel()
        if work.task and not work.task.done():
            work.task.cancel()
        if self.session is session:
            self.touch(session)

    def transcribe(self, value, operation):
        session, work = self.require_capture(value)
        work.phase = 'transcribing'
        self.touch(session)
        async def produce():
            try:
                async with asyncio.timeout(42):
                    text = await operation()
                self.require(value)
                if session.active is not work:
                    raise KioskError(*CANCELLED)
                return text
            except asyncio.CancelledError as exc:
                raise KioskError(*CANCELLED) from exc
            except TimeoutError as exc:
                raise KioskError('request_timeout', 'La transcripción tardó demasiado.', 504, retryable=True) from exc
            finally:
                if session.active is work:
                    session.active = None
                    work.media_timer.cancel()
                    self.touch(session)
        work.task = asyncio.create_task(produce())
        work.task.add_done_callback(self.observe_result)
        return work.task

    def start_speech(self, value, operation, *, announcement=None):
        """Synthesize a WAV and keep the session busy during playback."""
        session = self.require(value)
        if session.active:
            raise KioskError(*BUSY)
        request_id = value["request_id"]
        spoken_text = announcement
        if announcement is None:
            previous = self.speech_response(value)
            parts = speech_segments(previous["response"]["text"])
            index = value.get("segment_index", 0)
            if index >= len(parts):
                raise KioskError("invalid_request", "Ese fragmento no está disponible.", 400)
            spoken_text = parts[index] if "response_request_id" in value else previous["response"]["text"]
        if "response_request_id" in value:
            if request_id == value["response_request_id"] or request_id in session.speech_ids or request_id in session.results:
                raise KioskError(*REUSE)
            remember(session.speech_ids, request_id, True)
        self.touch(session)
        work = Work(request_id, key_for(value), kind="intro" if announcement is not None else "speech")
        session.active = work
        deadline = (asyncio.get_running_loop().time() + self.request_timeout
                    if self.request_timeout is not None else None)

        async def produce():
            try:
                async with asyncio.timeout_at(deadline):
                    result = await operation(spoken_text)
                self.require(value)
                if session.active is not work:
                    raise KioskError(*CANCELLED)
                audio, duration = result
                loop = asyncio.get_running_loop()
                playback_deadline = loop.time() + duration + PLAYBACK_GRACE_SECONDS
                if deadline is not None:
                    playback_deadline = min(deadline, playback_deadline)
                work.media_timer = loop.call_at(playback_deadline, self.release_media, session, work)
                return audio
            except asyncio.CancelledError as exc:
                raise KioskError(*CANCELLED) from exc
            except TimeoutError as exc:
                raise KioskError("request_timeout", "La operación de voz tardó demasiado.",
                                 504, retryable=True) from exc
            finally:
                if work.media_timer is None:
                    self.release_media(session, work)

        work.task = asyncio.create_task(produce())
        work.task.add_done_callback(self.observe_result)
        return work.task

    def release_media(self, session, work):
        if session.active is work:
            if work.media_timer:
                work.media_timer.cancel()
            session.active = None
            if self.session is session:
                self.touch(session)

    def speech_response(self, value):
        session = self.require(value)
        response_id = value.get("response_request_id", value["request_id"])
        previous = session.completed.get(response_id)
        if previous is None or ("response_request_id" not in value and response_id != session.latest_completed):
            raise KioskError("request_conflict", "Esta respuesta ya no está disponible en la sesión.", 409)
        return previous

    def finish_speech(self, value):
        session = self.require(value)
        current = session.active
        # A late acknowledgement must never release another reading, capture, or query.
        if current and current.kind in {"speech", "intro"} and current.request_id == value["request_id"]:
            if current.task and not current.task.done():
                current.task.cancel()
            self.release_media(session, current)

    def command(self, payload):
        receipt = (payload["session_id"], payload["command_id"])
        fingerprint = key_for(payload)
        previous = self.commands.get(receipt)
        if previous:
            if fingerprint != previous[0]:
                raise KioskError(*REUSE)
            return previous[1]
        session = self.require(payload)
        command = payload["command"]
        if command == "stop_response":
            if session.active and session.active.kind in {"speech", "intro"}:
                if session.active.request_id != payload["request_id"]:
                    raise KioskError("request_conflict", "La lectura ya cambió.", 409)
                self.finish_speech(payload)
                result = self.snapshot(session)
                remember(self.commands, receipt, (fingerprint, result))
                return result
            if session.active is None or session.active.request_id != payload["request_id"]:
                # A response can finish before the stop reaches the backend.
                previous_work = session.results.get(payload["request_id"])
                if session.active or previous_work is None or session.latest_completed != payload["request_id"]:
                    raise KioskError("request_conflict", "La consulta ya cambió.", 409)
            if session.latest_completed == payload["request_id"]:
                session.results[payload["request_id"]].response = None
                session.completed.pop(payload["request_id"], None)
                session.history.pop()
                session.latest_completed = None
            self.invalidate(session)
            self.touch(session)
            result = self.snapshot(session)
        else:
            self.reset()
            result = self.create() if command == "new_query" else self.snapshot(session, "ended")
        remember(self.commands, receipt, (fingerprint, result))
        return result
