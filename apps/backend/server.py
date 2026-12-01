"""Start the local UPV kiosk server with the versioned HTTP contracts."""

import argparse
import asyncio
import json
import logging
import re
from pathlib import Path
from uuid import uuid4

import aiohttp
from aiohttp import web

from ingestion.index import DEFAULT_INDEX, Index, load_documents
from scripts.check_m1_artifacts import CONTRACTS, ROOT, errors_for, reject_constant, unique_object
from scripts.check_m1_artifacts import validators as load_validators

from .personalities import profile_for, compose_answer, social_reply
from .conversation import Conversation, InvalidAnswer, InvalidReference, citation, utc_stamp
from .ollama import Ollama, OllamaInvalidOutput, OllamaTimeout, OllamaUnavailable
from .settings import Config, TAVILY_API_KEY, admin_password, kiosk_environment, load_config
from .web_search import TavilySearch
from .sessions import CANCELLED, KioskError, Sessions
from .voice import (MAX_TTS_DURATION_SECONDS, MAX_TTS_WAV_BYTES, Voice, VoiceInvalidInput,
                    VoiceInvalidOutput, VoiceTimeout, VoiceUnavailable, validate_wav)
from .avatar_assets import avatar_thumbnail

LOG = logging.getLogger(__name__)
UI = ROOT / "apps/kiosk"
ASSETS = {"/": "index.html", "/kiosk.css": "kiosk.css", "/kiosk.js": "kiosk.js",
          "/capture.js": "capture.js", "/avatar.js": "avatar.js",
          "/ui.css": ROOT / "apps/shared/ui.css",
          "/upv-logo.png": ROOT / "assets/brand/upv-logo.png",
          "/manrope-latin.woff2": ROOT / "assets/fonts/manrope-latin.woff2"}
PLAYER = ROOT / "assets/avatars/node_modules/@livliv-dev/player/dist"
CAMPUS_ID = "upv-campus-victoria"
CAMPUS_SOURCE = "sic-upv-location-contact"
CAMPUS_ADDRESS = ("Av. Nuevas Tecnologías 5902, Parque Científico y Tecnológico de Tamaulipas, "
                  "carretera Victoria–Soto la Marina km 5.5, C.P. 87138, Ciudad Victoria.")
CAMPUS_MAP = "https://www.google.com/maps?q=23.730110943350000,-99.076192974848000"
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
        return await handler(request)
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
        "Permissions-Policy": "microphone=(self), camera=(), geolocation=()",
    })
    return response


def create_app(config, *, index_path=DEFAULT_INDEX, index=None, model=None, voice=None,
               preview_corpus=False, admin_password=None, tavily_api_key=None, web_search=None):
    schemas = load_validators(sorted(CONTRACTS.glob("*.schema.json")))
    sessions = Sessions(config.kiosk_id, config.idle_timeout_seconds, config.request_timeout_seconds)
    app = web.Application(middlewares=[protect], client_max_size=1024 * 1024)
    if admin_password is not None:
        if not config.pdf_rag_root or preview_corpus:
            raise ValueError("La administración requiere el catálogo operativo PDF")
        from apps.knowledge_admin.server import create_app as create_admin
        from ingestion.pdf_rag_store import Store
        app.add_subapp("/admin", create_admin(Store(Path(config.pdf_rag_root)), admin_password))
    else:
        async def admin_unavailable(_request):
            return web.Response(text="Configura el catálogo PDF y UPV_RAG_ADMIN_PASSWORD para iniciar sesión.",
                                status=503)
        app.router.add_get("/admin/", admin_unavailable)

    async def admin_redirect(_request):
        raise web.HTTPSeeOther("/admin/")

    app.router.add_get("/admin", admin_redirect)
    conversation = None
    pdf_knowledge = None
    campus = None
    avatars = {}
    if config.avatar_file:
        avatars["default"] = {"name": config.avatar_name, "file": config.avatar_file,
                              "attribution": config.avatar_attribution}
    avatars.update(config.avatar_choices or {})
    avatar_files = {key: Path(item["file"]).resolve() for key, item in avatars.items()}
    thumbnails = {key: content for key, path in avatar_files.items() if (content := avatar_thumbnail(path))}
    voice_choices = {}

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
                 "thumbnail": f"/avatar-thumbnail/{key}.webp" if key in thumbnails else None}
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
            value["text"] = "voz"
        value = validated(value, schema)
        return (value, voice_id) if select_voice else value

    async def resources(_app):
        nonlocal index, model, conversation, voice, campus, pdf_knowledge, web_search
        if config.pdf_rag_root is not None:
            if preview_corpus or index is not None:
                raise ValueError("PDF RAG requires a separate operational profile")
            from .pdf_knowledge import PdfKnowledge
            pdf_knowledge = PdfKnowledge(Path(config.pdf_rag_root), config.ollama_url)
        elif index is None:
            try:
                index = (Index(load_documents(require_reviewed=False))
                         if preview_corpus else Index.open(index_path))
            except (ValueError, OSError) as exc:
                LOG.warning("Evidence unavailable: %s", exc)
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
            voice = voice or Voice(client, stt_url=config.stt_url, tts_command=config.tts_command,
                                   tts_voice=config.tts_voice, piper_python=config.piper_python,
                                   piper_model=config.piper_model,
                                   kokoro_python=config.kokoro_python, kokoro_model=config.kokoro_model,
                                   kokoro_voices=config.kokoro_voices, kokoro_voice=config.kokoro_voice,
                                   kokoro_speed=config.kokoro_speed, kokoro_lang=config.kokoro_lang,
                                   kokoro_pitch=config.kokoro_pitch,
                                   timeout=voice_timeout,
                                   max_wav_bytes=1024 * 1024,
                                   max_wav_duration_seconds=30)
            if config.voice_choices:
                for key, item in config.voice_choices.items():
                    if item.get("engine") == "kokoro":
                        engine = Voice(
                            kokoro_python=config.kokoro_python,
                            kokoro_model=config.kokoro_model,
                            kokoro_voices=config.kokoro_voices,
                            kokoro_voice=item["voice"],
                            kokoro_speed=item.get("speed", config.kokoro_speed),
                            kokoro_lang=item.get("lang", config.kokoro_lang),
                            kokoro_pitch=item.get("pitch"),
                            timeout=voice_timeout,
                        )
                    else:
                        engine = Voice(piper_python=config.piper_python, piper_model=item["model"],
                                       piper_speaker=item.get("speaker"))
                    if engine.tts_available:
                        voice_choices[key] = (item["name"], engine)
            if pdf_knowledge is not None:
                conversation = Conversation(None, model, config.top_k, pdf_knowledge=pdf_knowledge, web_search=web_search)
            elif index is not None:
                conversation = Conversation(index, model, config.top_k)
                for fragment, document in index.fragments.items():
                    if document["document_id"] == CAMPUS_SOURCE and document["version"] == "1.0.0":
                        conversation.campus_reference = fragment, document | {"content": CAMPUS_ADDRESS}
                        break
            if conversation is not None and conversation.campus_reference is not None:
                fragment, document = conversation.campus_reference
                campus = {"target_id": CAMPUS_ID, "address": document["content"],
                          "external_url": CAMPUS_MAP, "citation": citation(fragment, document)}
            try:
                yield
            finally:
                sessions.close()

    async def health(_request):
        try:
            async with asyncio.timeout(2):
                ready = await model.health()
        except TimeoutError:
            ready = False
        try:
            async with asyncio.timeout(2):
                voice_status = await voice.health()
        except TimeoutError:
            voice_status = voice.available | {"stt": False}
        catalog = available_avatars()
        default_engine = getattr(voice, "tts_engine", None)
        default_label = (
            "eSpeak NG · respaldo"
            if default_engine == "espeak" and (config.kokoro_model or config.piper_model)
            else config.voice_name
        )
        voices = [{"id": "default", "name": default_label}] if voice_status["tts"] else []
        voices.extend({"id": key, "name": name} for key, (name, _) in voice_choices.items())
        return web.json_response({
            "kiosk_id": config.kiosk_id, "ollama_ready": ready, "evidence_ready": pdf_knowledge.ready() if pdf_knowledge is not None else index is not None,
            "voice_ready": voice_status["stt"] or voice_status["tts"],
            "preview_corpus": preview_corpus, "introduction_text": introduction_text(),
            "stt_ready": voice_status["stt"], "tts_ready": voice_status["tts"],
            "tts_engine": default_engine, "voices": voices,
            "avatar_ready": bool(catalog), "campus_ready": campus is not None,
            "avatar_attribution": catalog[0]["attribution"] if catalog else None, "avatars": catalog,
            "featured_avatar_ids": config.featured_avatar_ids,
            "web_search_enabled": config.web_search_enabled,
            "web_search_configured": pdf_knowledge is not None and web_search.configured,
        })

    async def static(request):
        return web.FileResponse(UI / ASSETS[request.path])

    async def campus_info(_request):
        if campus is None:
            raise KioskError("evidence_unavailable", "La referencia de ubicación aún no está disponible.", 503)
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
        content = thumbnails.get(request.match_info["avatar_id"])
        if content is None:
            raise web.HTTPNotFound()
        return web.Response(body=content, content_type="image/webp")

    async def document_original(request):
        if pdf_knowledge is None:
            raise web.HTTPNotFound()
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
        social = social_reply(profile, value["text"], history, name=name)
        try:
            if social is not None:
                status, text, citations = "needs_clarification", social, []
            else:
                if conversation is None:
                    raise KioskError("evidence_unavailable", "La información del kiosco aún no está lista.",
                                     503, retryable=True)
                status, text, citations = await conversation.answer(value["text"], history)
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
        result = {key: item for key, item in value.items() if key not in {"text", "avatar_id"}}
        actions = []
        if campus and status == "answered":
            source_id = campus["citation"]["citation_id"]
            if any(item["citation_id"] == source_id for item in citations):
                actions = [{"action_id": "campus-location", "type": "display_location", "target_id": CAMPUS_ID,
                            "citation_ids": [source_id], "requires_network": False}]
        if social is None:
            text = await compose_answer(profile, status, text, value["text"], history,
                                        model=None if actions and len(citations) == 1 else model,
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
        if result["citations"] and (conversation is None or not conversation.eligible(result["citations"])):
            raise KioskError("evidence_unavailable", "Las fuentes de esta respuesta cambiaron. Inicia una consulta nueva.",
                             503, retryable=True)
        return web.json_response(result, headers=expiry_headers(value))

    async def with_voice_errors(operation, arg):
        try:
            return await operation(arg)
        except VoiceInvalidInput as exc:
            raise KioskError("invalid_request", "El audio debe ser WAV PCM y durar hasta 30 segundos.", 400) from exc
        except VoiceInvalidOutput as exc:
            raise KioskError("invalid_output", "La salida de voz no se pudo usar. Continúa por texto.", 502) from exc
        except VoiceUnavailable as exc:
            raise KioskError("service_unavailable", "El motor de voz no está disponible. Continúa por texto.", 503,
                             retryable=True) from exc
        except VoiceTimeout as exc:
            raise KioskError("request_timeout", "El motor de voz tardó demasiado. Continúa por texto.", 504,
                             retryable=True) from exc

    async def transcribe(request):
        if request.content_type != "audio/wav":
            raise KioskError(*invalid)
        try:
            headers = request.headers
            value = validated({
                "schema_version": headers["X-Schema-Version"], "kiosk_id": headers["X-Kiosk-Id"],
                "session_id": headers["X-Session-Id"], "request_id": headers["X-Request-Id"],
                "generation_epoch": int(headers["X-Generation-Epoch"]), "text": "voz",
            }, "query")
            sessions.require(value)
            audio = await request.read()
        except (KeyError, ValueError, web.HTTPRequestEntityTooLarge) as exc:
            raise KioskError(*invalid) from exc
        job = sessions.start_media(value, lambda _: with_voice_errors(voice.transcribe, audio))
        transcript = await wait_for_job(job)
        return web.json_response(value | {"text": transcript[:2000]}, headers=expiry_headers(value))

    async def speech_response(request, announcement=None):
        value, voice_id = await payload(request, "query", media=True, select_voice=True)
        if callable(announcement):
            announcement = announcement(value.get("avatar_id", "default"))
        engine = voice if voice_id == "default" else voice_choices[voice_id][1]

        def verify_sources():
            if conversation is None or announcement is not None:
                return
            previous = sessions.require(value).results.get(value["request_id"])
            if previous and previous.response and not conversation.eligible(previous.response["citations"]):
                raise KioskError("evidence_unavailable", "Las fuentes de esta respuesta cambiaron.",
                                 503, retryable=True)

        verify_sources()

        async def synthesize(text):
            if preview_corpus and announcement is None:
                text = "Modo de demostración. " + text
            audio = await engine.synthesize(text)
            try:
                info = validate_wav(audio, max_bytes=MAX_TTS_WAV_BYTES,
                                    max_duration_seconds=MAX_TTS_DURATION_SECONDS)
            except VoiceInvalidInput as exc:
                raise VoiceInvalidOutput("TTS produced invalid WAV output") from exc
            return audio, info.duration_seconds

        job = sessions.start_media(value, lambda text: with_voice_errors(synthesize, text),
                                   speech=True, announcement=announcement)
        audio = await wait_for_job(job)
        verify_sources()
        session = sessions.require(value)
        work = session.active
        lease = work.media_timer if work and work.task is job else None
        remaining_ms = max(0, int(1000 * (lease.when() - asyncio.get_running_loop().time()))) if lease else 0
        headers = expiry_headers(value) | {"X-Kiosk-Speech-Remaining-Ms": str(remaining_ms)}
        return web.Response(body=audio, content_type="audio/wav", headers=headers)

    async def speak(request):
        return await speech_response(request)

    def introduction_text(avatar_id="default"):
        text = "Hola. Soy el asistente del kiosco. Escribe tu pregunta para comenzar."
        if preview_corpus and conversation is not None:
            text = ("Hola. Soy el asistente del kiosco. Esta demostración usa fuentes públicas "
                    "pendientes de revisión humana. Escribe tu pregunta para comenzar.")
        elif conversation is None:
            text = ("Hola. Soy el asistente del kiosco. Puedes probar la voz del kiosco. "
                    "Las respuestas sobre la universidad se habilitarán cuando se aprueben las fuentes.")
        profile = personality(avatar_id)
        if profile:
            text = profile.introduction.format(name=avatars[avatar_id]["name"]) + " " + text.removeprefix("Hola. Soy el asistente del kiosco. ")
        return text

    async def introduce(request):
        return await speech_response(request, announcement=introduction_text)

    async def sample(request):
        text = "Hola. Soy la voz del kiosco de la Universidad Politécnica de Victoria. ¿En qué te puedo orientar?"
        return await speech_response(request, announcement=text)

    async def activity(request):
        value = await payload(request, "session-activity")
        session = sessions.require(value)
        sessions.touch(session)
        return web.Response(status=204, headers=expiry_headers(value))

    async def finish_speech(request):
        value = await payload(request, "query", media=True)
        sessions.finish_speech(value)
        return web.Response(status=204)

    app.cleanup_ctx.append(resources)
    app.add_routes([web.get(path, static) for path in ASSETS])
    app.add_routes([
        web.get("/api/health", health), web.get("/api/campus", campus_info),
        web.get(r"/api/documents/{version_id:[1-9][0-9]*}/original.pdf", document_original),
        web.get("/avatar-player/{module:.*}", player), web.get("/avatar-model.livliv", avatar),
        web.get("/avatar-model/{avatar_id}.livliv", avatar),
        web.get("/avatar-thumbnail/{avatar_id}.webp", thumbnail),
        web.post("/api/sessions", create), web.post("/api/query", query),
        web.post("/api/session-command", command), web.post("/api/session-activity", activity),
        web.post("/api/reset", reset),
        web.post("/api/voice/transcribe", transcribe), web.post("/api/voice/speak", speak),
        web.post("/api/voice/intro", introduce), web.post("/api/voice/sample", sample),
        web.post("/api/voice/finish", finish_speech),
    ])
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--preview-corpus", action="store_true",
                        help="Local demonstration with public sources awaiting human review")
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING)
    try:
        runtime = ROOT / "runtime"
        environment = kiosk_environment(ROOT / ".env")
        config = load_config(args.config, runtime, environment, preview=args.preview_corpus)
        if args.preview_corpus and config.listen_port == Config().listen_port:
            raise ValueError("La demostración requiere un puerto distinto del kiosco estándar (8765).")
        password = admin_password(runtime, environment) if config.pdf_rag_root and not args.preview_corpus else None
        web.run_app(create_app(config, preview_corpus=args.preview_corpus, admin_password=password,
                               tavily_api_key=environment.get(TAVILY_API_KEY)), host="127.0.0.1", port=config.listen_port,
                    access_log=None, handler_cancellation=True)
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(1, f"No se pudo iniciar el kiosco: {exc}\n")


if __name__ == "__main__":
    main()
