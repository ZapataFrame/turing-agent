"""Start the local UPV kiosk server with the versioned HTTP contracts."""

import argparse
import asyncio
import json
import logging
import re
import sqlite3
from pathlib import Path
from uuid import uuid4

import aiohttp
from aiohttp import web

from .contracts import CONTRACTS, ROOT, errors_for, reject_constant, unique_object
from .contracts import validators as load_validators
from .pdf_knowledge import PdfKnowledge, RetrievalUnavailable

from .personalities import profile_for, compose_answer, social_reply
from .conversation import Conversation, InvalidAnswer, InvalidReference, utc_stamp
from .ollama import Ollama, OllamaInvalidOutput, OllamaTimeout, OllamaUnavailable
from .settings import TAVILY_API_KEY, admin_password, kiosk_environment, load_config
from .web_search import TavilySearch
from .sessions import CANCELLED, KioskError, Sessions
from .speech_segments import speech_segments
from .query_progress import report_phase
from .voice import (KokoroWorkerPool, MAX_TTS_DURATION_SECONDS, MAX_TTS_WAV_BYTES, Voice,
                    VoiceInvalidInput, VoiceInvalidOutput, VoiceTimeout, VoiceUnavailable, validate_wav)
from .avatar_assets import avatar_thumbnail
from .stt import SpeechInput, LIMIT as AUDIO_LIMIT
from .answer_types import QueryResult

UI = ROOT / "apps/kiosk"
ASSETS = {"/": "index.html", "/kiosk.css": "kiosk.css", "/kiosk.js": "kiosk.js",
          "/voice-input.js": "voice-input.js", "/voice-input-controls.js": "voice-input-controls.js",
          "/avatar.js": "avatar.js", "/response-card.js": "response-card.js", "/response-text.js": "response-text.js", "/icons.js": "icons.js", "/idle-session.js": "idle-session.js",
          "/ui.css": ROOT / "apps/shared/ui.css",
          "/upv-logo.png": ROOT / "assets/brand/upv-logo.png",
          "/favicon.ico": ROOT / "assets/brand/favicon/jaguar-chibi.ico",
          "/favicon.png": ROOT / "assets/brand/favicon/jaguar-chibi.png",
          "/jaguar-runner.webp": ROOT / "assets/presentation/loading/jaguar-runner.webp",
          "/manrope-latin.woff2": ROOT / "assets/fonts/manrope-latin.woff2"}
PLAYER = ROOT / "assets/avatars/node_modules/@livliv-dev/player/dist"
CAMPUS_ID = "upv-campus-victoria"
CAMPUS_MAP = "https://www.google.com/maps?q=23.730110943350000,-99.076192974848000"
PERMISSIONS = "microphone=(self), camera=(), geolocation=()"
ADMIN_PERMISSIONS = "microphone=(), camera=(), geolocation=()"
POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
    "font-src 'self'; img-src 'self' blob:; media-src 'self' blob:; frame-src 'self'; "
    "base-uri 'none'; form-action 'self'; frame-ancestors 'self'"
)


@web.middleware
async def protect(request, handler):
    # The service is configured for a single local origin and never binds publicly.
    if not re.fullmatch(r"(?:127\.0\.0\.1|localhost)(?::[0-9]{1,5})?", request.host):
        return web.Response(status=400)
    if request.path.startswith("/admin/"):
        response = await handler(request)
        response.headers["Permissions-Policy"] = ADMIN_PERMISSIONS
        return response
    origin = request.headers.get("Origin")
    if origin and origin != f"http://{request.host}":
        return web.Response(status=403)
    if request.headers.get("Sec-Fetch-Site") == "cross-site":
        return web.Response(status=403)
    try:
        response = await handler(request)
    except KioskError as exc:
        result = {
            "schema_version": "1.0.0", "error_id": uuid4().hex,
            "code": exc.code, "message": str(exc), "retryable": exc.retryable,
        }
        response = web.json_response(result, status=exc.status)
    response.headers.update({
        "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer", "Content-Security-Policy": POLICY,
        "Permissions-Policy": PERMISSIONS,
    })
    return response


def create_app(config, *, model=None, voice=None, admin_password=None, tavily_api_key=None, web_search=None, speech_input=None):
    schemas = load_validators(sorted(CONTRACTS.glob("*.schema.json")))
    sessions = Sessions(config.kiosk_id, config.idle_timeout_seconds, config.request_timeout_seconds, config.idle_warning_seconds)
    speech_input = speech_input or SpeechInput(config.stt_python, config.stt_model)
    app = web.Application(middlewares=[protect], client_max_size=16 * 1024)
    pdf_knowledge = PdfKnowledge(Path(config.pdf_rag_root), config.ollama_url)
    if admin_password is not None:
        from apps.knowledge_admin.server import create_app as create_admin
        app.add_subapp("/admin", create_admin(pdf_knowledge.store, admin_password))
    else:
        async def admin_unavailable(_request):
            return web.Response(text="Configura el catálogo PDF y UPV_RAG_ADMIN_PASSWORD para iniciar sesión.",
                                status=503)
        app.router.add_get("/admin/", admin_unavailable)

    async def admin_redirect(_request):
        raise web.HTTPSeeOther("/admin/")

    app.router.add_get("/admin", admin_redirect)
    conversation = None
    campus = None
    avatars = {}
    if config.avatar_file:
        avatars["default"] = {"name": config.avatar_name, "file": config.avatar_file,
                              "attribution": config.avatar_attribution}
    avatars.update(config.avatar_choices or {})
    avatar_files = {key: Path(item["file"]).resolve() for key, item in avatars.items()}
    thumbnails = {}
    voice_choices = {}
    intro_cache = {}
    kokoro_pool = KokoroWorkerPool()

    def preview(key):
        path = avatar_files.get(key)
        if path is None:
            return None
        try:
            stat = path.stat()
        except OSError:
            thumbnails.pop(key, None)
            return None
        signature = (stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
        if key not in thumbnails or thumbnails[key][0] != signature:
            thumbnails[key] = (signature, avatar_thumbnail(path))
        return thumbnails[key][1]

    def personality(avatar_id):
        item = avatars.get(avatar_id)
        return profile_for(item["name"], (config.avatar_personalities or {}).get(avatar_id)) if item else None

    def available_avatars():
        if not (PLAYER / "index.js").is_file():
            return []
        return [{"id": key, "name": item["name"], "attribution": item["attribution"],
                 **({"voice_id": config.avatar_voices[key]} if key in (config.avatar_voices or {}) else {}),
                 "personality": personality(key).description if personality(key) else None,
                 "introduction_text": introduction_text(key),
                 "thumbnail": f"/avatar-thumbnail/{key}.webp" if preview(key) is not None else None}
                for key, item in avatars.items() if avatar_files[key].is_file()]

    invalid = ("invalid_request", "La solicitud no tiene el formato esperado.", 400)

    def validated(value, schema):
        if isinstance(value, dict) and "schema_version" in value and value["schema_version"] != "1.0.0":
            raise KioskError("unsupported_schema_version", "Actualiza la interfaz del kiosco.", 400)
        if errors_for(schemas[schema + ".schema.json"], value):
            raise KioskError(*invalid)
        if value["kiosk_id"] != config.kiosk_id:
            raise KioskError("invalid_request", "El kiosco no coincide con la instalación.", 400)
        avatar_id = value.get("avatar_id")
        if avatar_id is not None and avatar_id not in avatars:
            raise KioskError("invalid_request", "Ese personaje no está disponible.", 400)
        return value

    async def payload(request, schema, *, media=False, select_voice=False):
        if request.content_type != "application/json":
            raise KioskError(*invalid)
        try:
            if request.content_length is not None and request.content_length > 16 * 1024:
                raise KioskError(*invalid)
            raw = await request.read()
            if len(raw) > 16 * 1024:
                raise KioskError(*invalid)
            value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                               parse_constant=reject_constant)
        except (web.HTTPRequestEntityTooLarge, ValueError) as exc:
            raise KioskError(*invalid) from exc
        voice_id = "default"
        if media:
            if not isinstance(value, dict) or "text" in value:
                raise KioskError(*invalid)
            if select_voice:
                voice_id = value.pop("voice_id", voice_id)
                if not isinstance(voice_id, str) or (voice_id != "default" and voice_id not in voice_choices):
                    raise KioskError("invalid_request", "Esa voz no está disponible.", 400)
            schema = "voice"
        value = validated(value, schema)
        return (value, voice_id) if select_voice else value

    async def resources(_app):
        nonlocal model, conversation, voice, campus, web_search
        async with aiohttp.ClientSession(trust_env=False, cookie_jar=aiohttp.DummyCookieJar()) as client:
            web_search = web_search or TavilySearch(client, tavily_api_key, enabled=config.web_search_enabled)
            sessions.on_invalidate = web_search.clear
            model = model or Ollama(client, config.ollama_url, config.ollama_model,
                                    config.request_timeout_seconds, config.ollama_digest)
            voice_timeout = (
                45.0
                if config.request_timeout_seconds == 0
                else max(15.0, min(float(config.request_timeout_seconds), 45.0))
            )
            voice_options = {
                "kokoro_python": config.kokoro_python,
                "kokoro_model": config.kokoro_model,
                "kokoro_voices": config.kokoro_voices,
                "timeout": voice_timeout,
                "worker_pool": kokoro_pool,
            }
            voice = voice or Voice(
                **voice_options, kokoro_voice=config.kokoro_voice, kokoro_speed=config.kokoro_speed,
                kokoro_lang=config.kokoro_lang, kokoro_pitch=config.kokoro_pitch,
            )
            for key, item in (config.voice_choices or {}).items():
                voice_choices[key] = (item["name"], Voice(
                    **voice_options, kokoro_voice=item["voice"], kokoro_speed=item.get("speed", config.kokoro_speed),
                    kokoro_lang=item.get("lang", config.kokoro_lang), kokoro_pitch=item.get("pitch"),
                ))
            conversation = Conversation(pdf_knowledge, model, config.top_k, web_search=web_search)
            _, document = conversation.campus_reference
            campus = {"target_id": CAMPUS_ID, "address": document["content"],
                      "external_url": CAMPUS_MAP, "citation": conversation.campus_citation}
            try:
                yield
            finally:
                sessions.close()
                intro_cache.clear()
                await speech_input.close()
                await kokoro_pool.close()

    async def health(_request):
        try:
            async with asyncio.timeout(2):
                ready = await model.health()
        except TimeoutError:
            ready = False
        catalog = available_avatars()
        tts_ready = voice.tts_available
        voices = [{"id": "default", "name": config.voice_name}] if tts_ready else []
        voices.extend({"id": key, "name": name} for key, (name, engine) in voice_choices.items() if engine.tts_available)
        return web.json_response({
            "kiosk_id": config.kiosk_id, "request_timeout_seconds": config.request_timeout_seconds, "ollama_ready": ready, "evidence_ready": pdf_knowledge.ready(),
            "introduction_text": introduction_text(),
            "stt_ready": speech_input.ready,
            "tts_ready": tts_ready, "tts_engine": "kokoro" if tts_ready else None, "voices": voices,
            "avatar_ready": bool(catalog), "campus_ready": True,
            "avatar_attribution": catalog[0]["attribution"] if catalog else None, "avatars": catalog,
            "web_search_enabled": config.web_search_enabled,
            "web_search_configured": web_search.configured,
        })

    async def static(request):
        return web.FileResponse(UI / ASSETS[request.path])

    async def campus_info(_request):
        return web.json_response(campus)

    async def player(request):
        module = request.match_info["module"]
        if not available_avatars() or not re.fullmatch(r"index\.js|chunks/[A-Za-z0-9_-]+\.js", module):
            raise web.HTTPNotFound()
        return web.FileResponse(PLAYER / module)

    async def avatar(request):
        key = request.match_info.get("avatar_id", "default")
        path = avatar_files.get(key)
        if path is None or not path.is_file() or not (PLAYER / "index.js").is_file():
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Content-Type": "application/octet-stream"})

    async def thumbnail(request):
        content = preview(request.match_info["avatar_id"])
        if content is None:
            raise web.HTTPNotFound()
        return web.Response(body=content, content_type="image/webp")

    async def document_original(request):
        path = await asyncio.to_thread(pdf_knowledge.store.published_original, int(request.match_info["version_id"]))
        if path is None:
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Content-Type": "application/pdf",
                                              "Content-Disposition": 'inline; filename="document.pdf"'})

    async def create(request):
        await payload(request, "session-create")
        return web.json_response(sessions.create(), status=201)

    async def command(request):
        value = await payload(request, "session-command")
        return web.json_response(sessions.command(value))

    async def reset(request):
        if request.headers.get("Origin") != f"http://{request.host}":
            return web.Response(status=403)
        sessions.reset()
        return web.Response(status=204)

    async def execute(value, history):
        profile = personality(value.get("avatar_id", "default"))
        name = avatars.get(value.get("avatar_id", "default"), {}).get("name", "Asistente UPV")
        # This matcher accepts complete social utterances only. Mixed messages
        # always enter Conversation's safety gate before any retrieval.
        social = social_reply(profile, value["text"], history, name=name)
        kind = "standard"
        effective_question = value["text"]
        verbatim = False
        try:
            if social is not None:
                status, text, citations = "needs_clarification", social, []
            else:
                report_phase("local_search")
                answer = await conversation.answer(value["text"], history)
                status, text, citations = answer
                kind = getattr(answer, "kind", "standard")
                verbatim = getattr(answer, 'verbatim', False)
                effective_question = getattr(answer, "effective_question", value["text"])
        except (RetrievalUnavailable, sqlite3.Error) as exc:
            raise KioskError("evidence_unavailable", "La búsqueda en los PDF no está disponible. Revisa el modelo de embeddings y el catálogo.", 503,
                             retryable=True) from exc
        except OllamaUnavailable as exc:
            raise KioskError("service_unavailable", "Esta consulta requiere el modelo local. Espera a que esté disponible e inténtalo de nuevo.", 503,
                             retryable=True) from exc
        except OllamaTimeout as exc:
            raise KioskError("request_timeout", "La consulta tardó demasiado. Intenta con una pregunta más específica.",
                             504, retryable=True) from exc
        except InvalidReference as exc:
            raise KioskError("invalid_reference", "No pude validar las fuentes de la respuesta.", 502,
                             retryable=True) from exc
        except (OllamaInvalidOutput, InvalidAnswer) as exc:
            raise KioskError("invalid_output", "No pude validar la respuesta.", 502, retryable=True) from exc
        result = QueryResult({key: item for key, item in value.items() if key not in {"text", "avatar_id"}}, kind=kind)
        result.effective_question = effective_question
        actions = []
        if status == "answered":
            source_id = campus["citation"]["citation_id"]
            if any(item["citation_id"] == source_id for item in citations):
                actions = [{"action_id": "campus-location", "type": "display_location", "target_id": CAMPUS_ID,
                            "citation_ids": [source_id], "requires_network": False}]
        report_phase("composing")
        if social is None and kind == "standard" and not verbatim:
            source_context = await asyncio.to_thread(conversation.pdf_knowledge.composition_context, citations) if status == "answered" else []
            text = await compose_answer(profile, status, text, value["text"], history,
                                        model=None if actions and len(citations) == 1 else model,
                                        source_context=source_context,
                                        budget_seconds=None)
        for source in citations:
            match = re.fullmatch(r"fragment-pdf-([1-9][0-9]*)-[0-9]+", source["fragment_id"])
            page = re.search(r"página ([1-9][0-9]*)", source["source_location"])
            if match and page:
                source["document_url"] = f"/api/documents/{match[1]}/original.pdf#page={page[1]}"
        result.update(status=status, text=text, citations=citations, actions=actions, completed_at=utc_stamp())
        if not schemas["response.schema.json"].is_valid(result):
            raise KioskError("invalid_output", "No pude validar la respuesta.", 502, retryable=True)
        return result

    async def wait_for_job(task):
        if not isinstance(task, asyncio.Task):
            return task
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            if task.cancelled() and not asyncio.current_task().cancelling():
                raise KioskError(*CANCELLED) from None
            raise

    def expiry_headers(value):
        return {"X-Kiosk-Expires-At": sessions.require(value).expiry_stamp}

    async def query(request):
        value = await payload(request, "query")
        result = await wait_for_job(sessions.submit(value, execute))
        if result["citations"] and not conversation.eligible(result["citations"]):
            raise KioskError("evidence_unavailable", "Las fuentes de esta respuesta cambiaron. Inicia una consulta nueva.",
                             503, retryable=True)
        return web.json_response(result, headers=expiry_headers(value) | {"X-Kiosk-Response-Kind": getattr(result, "kind", "standard")})

    async def capture(request):
        value = await payload(request, 'capture')
        action = value.pop('action')
        sessions.capture(value, action)
        return web.json_response({'revision': value['generation_epoch']}, headers=expiry_headers(value))

    async def transcribe(request):
        try:
            header = request.headers.get('X-Kiosk-Correlation', '')
            if len(header) > 1024:
                raise ValueError()
            value = validated(json.loads(header, object_pairs_hook=unique_object, parse_constant=reject_constant), 'query-status-request')
        except (ValueError, TypeError):
            raise KioskError('invalid_request', 'Falta la identificación de la captura.', 400) from None
        sessions.require_capture(value)
        mime = request.content_type
        if mime not in {'audio/webm', 'audio/ogg', 'audio/mp4', 'audio/wav'}:
            raise KioskError('invalid_request', 'Formato de audio no admitido.', 400)
        if request.content_length is not None and request.content_length > AUDIO_LIMIT:
            raise KioskError('invalid_request', 'La grabación es demasiado larga.', 413)
        try:
            audio = await request.clone(client_max_size=AUDIO_LIMIT).read()
        except web.HTTPRequestEntityTooLarge as exc:
            raise KioskError('invalid_request', 'La grabación es demasiado larga.', 413) from exc
        valid = (mime == 'audio/webm' and audio.startswith(b'\x1aE\xdf\xa3')
                 or mime == 'audio/ogg' and audio.startswith(b'OggS')
                 or mime == 'audio/mp4' and audio[4:8] == b'ftyp'
                 or mime == 'audio/wav' and audio[:4] == b'RIFF' and audio[8:12] == b'WAVE')
        if len(audio) < 44 or not valid:
            raise KioskError('invalid_request', 'El audio no es válido.', 400)
        text = await wait_for_job(sessions.transcribe(value, lambda: speech_input.transcribe(audio)))
        result = {**value, 'text': text}
        if not schemas['transcription.schema.json'].is_valid(result):
            raise KioskError('invalid_output', 'No se pudo validar la transcripción.', 502)
        return web.json_response(result, headers=expiry_headers(value))

    async def query_status(request):
        value = await payload(request, "query-status-request")
        result = sessions.query_status(value)
        return web.json_response(validated(result, "query-status"))

    async def with_voice_errors(operation, arg):
        try:
            return await operation(arg)
        except VoiceInvalidInput as exc:
            raise KioskError("invalid_request", "El texto de la respuesta excede los límites de síntesis.", 400) from exc
        except VoiceInvalidOutput as exc:
            raise KioskError("invalid_output", "La salida de voz no se pudo usar. Continúa por texto.", 502) from exc
        except VoiceUnavailable as exc:
            raise KioskError("service_unavailable", "El motor de voz no está disponible. Continúa por texto.", 503,
                             retryable=True) from exc
        except VoiceTimeout as exc:
            raise KioskError("request_timeout", "El motor de voz tardó demasiado. Continúa por texto.", 504,
                             retryable=True) from exc

    async def speech_response(request, announcement=None):
        value, voice_id = await payload(request, "query", media=True, select_voice=True)
        if announcement is not None and "response_request_id" in value:
            raise KioskError(*invalid)
        if callable(announcement):
            announcement = announcement(value.get("avatar_id", "default"))
        engine = voice if voice_id == "default" else voice_choices[voice_id][1]

        def verify_sources():
            if announcement is not None:
                return
            previous = sessions.speech_response(value)
            if not conversation.eligible(previous["response"]["citations"]):
                raise KioskError("evidence_unavailable", "No se puede reproducir esta respuesta porque sus fuentes cambiaron. Puedes volver a consultarla.",
                                 503, retryable=True)

        verify_sources()
        if announcement is None and "response_request_id" in value:
            previous = sessions.speech_response(value)
            avatar_id = previous["avatar_id"]
            expected_voice = (config.avatar_voices or {}).get(avatar_id, "default")
            if value.get("avatar_id", "default") != avatar_id or voice_id != expected_voice:
                raise KioskError("invalid_request", "La voz no corresponde a esta respuesta.", 400)

        intro_key = (voice_id, value.get("avatar_id", "default"), announcement) if announcement is not None else None

        async def synthesize(text):
            if intro_key is not None and intro_key in intro_cache:
                return intro_cache[intro_key]
            audio = await engine.synthesize(text)
            try:
                info = validate_wav(audio, max_bytes=MAX_TTS_WAV_BYTES,
                                    max_duration_seconds=MAX_TTS_DURATION_SECONDS)
            except VoiceInvalidInput as exc:
                raise VoiceInvalidOutput("TTS produced invalid WAV output") from exc
            if intro_key is not None:
                if len(intro_cache) >= 16:
                    intro_cache.clear()
                intro_cache[intro_key] = (audio, info.duration_seconds)
            return audio, info.duration_seconds

        job = sessions.start_speech(value, lambda text: with_voice_errors(synthesize, text), announcement=announcement)
        audio = await wait_for_job(job)
        try:
            verify_sources()
        except KioskError:
            sessions.finish_speech(value)
            raise
        session = sessions.require(value)
        work = session.active
        lease = work.media_timer if work and work.task is job else None
        if lease is None:
            raise KioskError(*CANCELLED)
        remaining_ms = max(0, int(1000 * (lease.when() - asyncio.get_running_loop().time())))
        headers = expiry_headers(value) | {"X-Kiosk-Speech-Remaining-Ms": str(remaining_ms),
            "X-Kiosk-Speech-Segments": str(len(speech_segments(sessions.speech_response(value)["response"]["text"]))
                if announcement is None and "response_request_id" in value else 1)}
        return web.Response(body=audio, content_type="audio/wav", headers=headers)

    async def speak(request):
        return await speech_response(request)

    def introduction_text(avatar_id="default"):
        text = "Hola. Soy el asistente del kiosco. Escribe tu pregunta para comenzar."
        profile = personality(avatar_id)
        if profile:
            text = profile.introduction.format(name=avatars[avatar_id]["name"]) + " " + text.removeprefix("Hola. Soy el asistente del kiosco. ")
        return text

    async def introduce(request):
        return await speech_response(request, announcement=introduction_text)

    async def activity(request):
        value = await payload(request, "session-activity")
        session = sessions.require(value)
        sessions.touch(session)
        return web.Response(status=204, headers=expiry_headers(value))

    async def finish_speech(request):
        value = await payload(request, "query", media=True)
        sessions.finish_speech(value)
        return web.Response(status=204, headers=expiry_headers(value))

    app.cleanup_ctx.append(resources)
    app.add_routes([web.get(path, static) for path in ASSETS])
    app.add_routes([
        web.post('/api/voice/capture', capture), web.post('/api/voice/transcribe', transcribe),
        web.get("/api/health", health), web.get("/api/campus", campus_info),
        web.get(r"/api/documents/{version_id:[1-9][0-9]*}/original.pdf", document_original),
        web.get("/avatar-player/{module:.*}", player), web.get("/avatar-model.livliv", avatar),
        web.get("/avatar-model/{avatar_id}.livliv", avatar),
        web.get("/avatar-thumbnail/{avatar_id}.webp", thumbnail),
        web.post("/api/sessions", create), web.post("/api/query", query), web.post("/api/query-status", query_status),
        web.post("/api/session-command", command), web.post("/api/session-activity", activity),
        web.post("/api/reset", reset),
        web.post("/api/voice/speak", speak),
        web.post("/api/voice/intro", introduce),
        web.post("/api/voice/finish", finish_speech),
    ])
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING)
    try:
        runtime = ROOT / "runtime"
        environment = kiosk_environment(ROOT / ".env")
        config = load_config(args.config, runtime, environment)
        password = admin_password(runtime, environment)
        web.run_app(create_app(config, admin_password=password,
                               tavily_api_key=environment.get(TAVILY_API_KEY)), host="127.0.0.1", port=config.listen_port,
                    access_log=None, handler_cancellation=True)
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        parser.exit(1, f"No se pudo iniciar el kiosco: {exc}\n")


if __name__ == "__main__":
    main()
