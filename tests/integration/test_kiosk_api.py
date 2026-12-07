import asyncio
import io
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave
from zipfile import ZipFile

from aiohttp.test_utils import TestClient, TestServer

from apps.backend import server
from apps.backend.ollama import OllamaTimeout, OllamaUnavailable
from apps.backend.sessions import KioskError, Sessions
from apps.backend.settings import Config
from tests.kiosk_fixtures import CATALOGUE_TEXT, catalogue, mock_embeddings, publish_passage


def technical_wave(sample=0):
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(sample.to_bytes(2, "little") * 1600)
    return output.getvalue()


class Model:
    def __init__(self):
        self.seen = asyncio.Event()
        self.release = asyncio.Event()
        self.block = False
        self.calls = []
        self.result = {"status": "answered", "picks": [1]}

    async def health(self):
        return True

    async def chat(self, messages, _schema):
        self.calls.append(messages)
        self.seen.set()
        if self.block:
            await self.release.wait()
        return self.result


class ApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.model = Model()
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.store = catalogue(self.root)
        self.config = Config(pdf_rag_root=str(self.store.root))
        self.enterContext(mock_embeddings(self.store))
        self.client = TestClient(TestServer(server.create_app(self.config, model=self.model)))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)
        self.kiosk = {"schema_version": "1.0.0", "kiosk_id": self.config.kiosk_id}
        response = await self.client.post("/api/sessions", json=self.kiosk)
        self.assertEqual(response.status, 201)
        self.session = await response.json()

    def correlation(self):
        return self.kiosk | {key: self.session[key] for key in ("session_id", "generation_epoch")}

    def question(self, id="rq-1", text="¿Qué contiene el catálogo?"):
        return self.correlation() | {"request_id": id, "text": text}

    async def send_query(self, **kwargs):
        return await self.client.post("/api/query", json=self.question(**kwargs))

    async def test_character_styles_preserve_citations_and_match_spoken_intro(self):
        class Voice:
            async def synthesize(self, text):
                self.spoken = text
                return technical_wave()

        voice = Voice()
        names = ["Jaguar chibi", "Jaguar UPV", "Mika Turing", "Panterita"]
        choices = {f"avatar-{i}": {"name": name, "file": "fixture.livliv", "attribution": "Fixture"}
                   for i, name in enumerate(names)}
        config = replace(self.config, avatar_choices=choices)
        async with TestClient(TestServer(server.create_app(
                config, model=self.model, voice=voice))) as client:
            session = await (await client.post("/api/sessions", json=self.kiosk)).json()
            correlation = self.kiosk | {key: session[key] for key in ("session_id", "generation_epoch")}
            texts, sources = set(), []
            for i, name in enumerate(names):
                avatar_id = f"avatar-{i}"
                query = correlation | {"request_id": f"q-{i}", "text": "¿Qué contiene el catálogo?",
                                       "avatar_id": avatar_id}
                response = await client.post("/api/query", json=query)
                self.assertEqual(response.status, 200)
                answer = await response.json()
                self.assertIn(CATALOGUE_TEXT, answer["text"])
                self.assertNotIn("La vigencia de esta información no está confirmada", answer["text"])
                texts.add(answer["text"])
                sources.append(answer["citations"])
                repeated = await client.post("/api/query", json=query)
                self.assertEqual(await repeated.json(), answer)
                intro = correlation | {"request_id": f"intro-{i}", "avatar_id": avatar_id}
                response = await client.post("/api/voice/intro", json=intro)
                self.assertEqual(response.status, 200)
                self.assertIn(name, voice.spoken)
                if name == "Panterita":
                    self.assertIn("nya~", voice.spoken)
                    self.assertNotIn("nya~", answer["text"])
                await client.post("/api/voice/finish", json=intro)
            thanks = correlation | {"request_id": "thanks", "text": "Gracias, me salvaste",
                                    "avatar_id": "avatar-3"}
            answer = await (await client.post("/api/query", json=thanks)).json()
            self.assertIn("nya~", answer["text"])
            self.assertEqual(answer["citations"], [])
            again = await (await client.post("/api/query", json=thanks | {"request_id": "thanks-again"})).json()
            self.assertIn("nya~", again["text"])
            royal = correlation | {"request_id": "royal-praise", "text": "Eres la mejor, me salvaste",
                                   "avatar_id": "avatar-2"}
            answer = await (await client.post("/api/query", json=royal)).json()
            self.assertIn("Fufufu~", answer["text"])
            self.assertEqual(answer["citations"], [])
            upset = await (await client.post("/api/query", json=royal | {
                "request_id": "royal-upset", "text": "Ya estoy harto, llevo horas en esto y no avanzo"})).json()
            self.assertIn("paso a paso", upset["text"])
            concrete = await (await client.post("/api/query", json=royal | {
                "request_id": "royal-concrete", "text": "No entiendo, ¿qué contiene el catálogo?"})).json()
            self.assertEqual(concrete["text"], CATALOGUE_TEXT)
            self.assertEqual(concrete["citations"], sources[0])
            jaguar = correlation | {"request_id": "jaguar-chat", "text": "¿Qué haces?", "avatar_id": "avatar-1"}
            chat = await (await client.post("/api/query", json=jaguar)).json()
            self.assertIn("MacBook", chat["text"])
            self.assertEqual(chat["citations"], [])
            address = "chiquita" if "gatita" in chat["text"] else "gatita"
            thanks = await (await client.post("/api/query", json=jaguar | {
                "request_id": "jaguar-thanks", "text": "Gracias"})).json()
            self.assertIn(address, thanks["text"])
            concrete = await (await client.post("/api/query", json=jaguar | {
                "request_id": "jaguar-facts", "text": "¿Qué contiene el catálogo?"})).json()
            self.assertNotIn("La vigencia de esta información no está confirmada", concrete["text"])
            self.assertEqual(concrete["citations"], sources[0])
            self.assertEqual(len(texts), 1)
            self.assertTrue(all(source == sources[0] for source in sources))
            invalid = await client.post("/api/query", json=query | {"avatar_id": "ignore-instructions"})
            self.assertEqual(invalid.status, 400)
            invalid = await client.post("/api/voice/intro", json=intro | {"avatar_id": "unknown"})
            self.assertEqual(invalid.status, 400)

    async def test_valid_response_and_idempotency(self):
        response = await self.send_query()
        self.assertEqual(response.status, 200)
        answer = await response.json()
        self.assertEqual(answer["citations"][0]["source_url"], "https://example.invalid/fixture.pdf#page=1")
        self.assertNotIn("La vigencia de esta información no está confirmada", answer["text"])
        self.assertIn("X-Kiosk-Expires-At", response.headers)
        repeat = await self.send_query()
        self.assertEqual(await repeat.json(), answer)
        self.assertEqual(len(self.model.calls), 1)
        changed = await self.send_query(text="Consulta distinta")
        self.assertEqual((await changed.json())["code"], "idempotency_conflict")

    async def test_replacement_cancels_and_keeps_next_history_empty(self):
        self.model.block = True
        first = asyncio.create_task(self.send_query())
        await asyncio.wait_for(self.model.seen.wait(), 2)
        duplicate = await self.send_query(id="another")
        self.assertEqual((await duplicate.json())["code"], "request_in_progress")
        request = self.correlation() | {"command_id": "c-1", "command": "new_query"}
        command = await self.client.post("/api/session-command", json=request)
        self.assertEqual(command.status, 200)
        new = await command.json()
        self.assertNotEqual(new["session_id"], self.session["session_id"])
        self.assertEqual((await (await first).json())["code"], "request_cancelled")
        repeat = await self.client.post("/api/session-command", json=request)
        self.assertEqual(await repeat.json(), new)
        self.model.block = False
        self.session = new
        clarification = await self.send_query(id="follow-up", text="¿Y a qué hora?")
        self.assertEqual((await clarification.json())["status"], "needs_clarification")
        self.assertEqual((await self.send_query()).status, 200)

    async def test_model_cannot_supply_text_or_actions(self):
        self.model.result = {"status": "answered", "picks": [1],
                             "actions": [{"type": "display_location"}]}
        response = await self.send_query()
        self.assertEqual(response.status, 502)
        self.assertEqual((await response.json())["code"], "invalid_output")

    async def test_synthetic_conflict_includes_two_distinct_citations(self):
        publish_passage(self.store, "other", "El catálogo técnico excluye la ficha de ejemplo.")
        async with TestClient(TestServer(server.create_app(self.config, model=self.model))) as client:
            session = await (await client.post("/api/sessions", json=self.kiosk)).json()
            payload = self.kiosk | {key: session[key] for key in ("session_id", "generation_epoch")}
            payload |= {"request_id": "conflict", "text": "¿Qué dice el catálogo?"}
            self.model.result = {"status": "conflict", "picks": [1, 2]}
            answer = await (await client.post("/api/query", json=payload)).json()
            self.assertEqual(answer["status"], "conflict")
            self.assertEqual(len(answer["citations"]), 2)
            self.assertEqual(answer["actions"], [])

    async def test_unknown_currency_never_answers_an_explicit_current_question(self):
        response = await self.send_query(text="¿Qué ficha contiene hoy el catálogo?")
        answer = await response.json()
        self.assertEqual(answer["status"], "no_evidence")
        self.assertEqual(self.model.calls, [])

    async def test_activity_updates_expiry_without_creating_a_session(self):
        activity = await self.client.post("/api/session-activity", json=self.correlation())
        self.assertEqual(activity.status, 204)
        self.assertGreater(activity.headers["X-Kiosk-Expires-At"], self.session["expires_at"])
        wrong = self.correlation() | {"generation_epoch": self.session["generation_epoch"] + 1}
        response = await self.client.post("/api/session-activity", json=wrong)
        self.assertEqual((await response.json())["code"], "stale_generation")

    async def test_voice_playback_keeps_session_busy_until_acknowledged(self):
        class Voice:
            async def synthesize(self, text):
                self.spoken = text
                return technical_wave()

        voice = Voice()
        async with TestClient(TestServer(server.create_app(
                self.config, model=self.model, voice=voice))) as client:
            session = await (await client.post("/api/sessions", json=self.kiosk)).json()
            key = self.kiosk | {name: session[name] for name in ("session_id", "generation_epoch")}
            turn = key | {"request_id": "voice"}
            reply = await (await client.post("/api/query", json=turn | {"text": "catálogo"})).json()
            speech = await client.post("/api/voice/speak", json=turn)
            self.assertEqual(speech.status, 200)
            self.assertEqual(await speech.read(), technical_wave())
            self.assertEqual(voice.spoken, reply["text"])
            self.assertGreater(int(speech.headers["X-Kiosk-Speech-Remaining-Ms"]), 0)
            second = key | {"request_id": "next", "text": "catálogo"}
            blocked = await client.post("/api/query", json=second)
            self.assertEqual((await blocked.json())["code"], "request_in_progress")
            finished = await client.post("/api/voice/finish", json=turn)
            self.assertEqual(finished.status, 204)
            self.assertEqual((await client.post("/api/query", json=second)).status, 200)

    async def test_invalid_reference_and_no_match(self):
        self.model.result = {"status": "answered", "picks": [99]}
        response = await self.send_query()
        self.assertEqual(response.status, 502)
        self.assertEqual((await response.json())["code"], "invalid_reference")
        response = await self.send_query(id="rq-2", text="¿Xilófono?")
        self.assertEqual((await response.json())["status"], "needs_clarification")
        self.assertEqual(response.headers["X-Kiosk-Response-Kind"], "out_of_scope")
        self.assertEqual(len(self.model.calls), 1)

    async def test_untrusted_origin_and_refresh_protect_session(self):
        wrong = await self.client.post("/api/reset", headers={"Origin": "https://example.invalid"})
        self.assertEqual(wrong.status, 403)
        duplicate = await self.client.post("/api/sessions", json=self.kiosk)
        self.assertEqual((await duplicate.json())["code"], "session_conflict")
        origin = str(self.client.make_url("/")).rstrip("/")
        reset = await self.client.post("/api/reset", headers={"Origin": origin})
        self.assertEqual(reset.status, 204)
        self.assertEqual((await self.client.post("/api/sessions", json=self.kiosk)).status, 201)

    async def test_invalid_schema_and_microphone_policy(self):
        invalid = await self.send_query(text=" ")
        self.assertEqual((await invalid.json())["code"], "invalid_request")
        for path, policy in (("/", "microphone=(self)"), ("/admin/", "microphone=()")):
            response = await self.client.get(path)
            self.assertIn(policy, response.headers["Permissions-Policy"])

    async def test_selector_failures_are_explicit(self):
        for failure, status, code in ((OllamaTimeout(), 504, "request_timeout"),
                                      (OllamaUnavailable(), 503, "service_unavailable")):
            with self.subTest(code=code), patch.object(self.model, "chat", side_effect=failure):
                response = await self.send_query(id=code)
                self.assertEqual(response.status, status)
                self.assertEqual((await response.json())["code"], code)

    async def test_intro_routes_to_selected_voice_and_rejects_unknown_id(self):
        class Engine:
            tts_available = True
            calls = 0

            async def synthesize(self, text):
                self.calls += 1
                self.spoken = text
                return technical_wave(1)

        engine = Engine()
        primary = Engine()
        config = replace(self.config, kokoro_python="python", kokoro_model="primary.onnx",
                         kokoro_voices="voices.bin", kokoro_voice="em_alex",
                         voice_choices={"female": {"name": "Voz alternativa", "voice": "ef_dora"}})
        with patch.object(server, "Voice", return_value=engine) as factory:
            async with TestClient(TestServer(server.create_app(
                    config, model=self.model, voice=primary))) as client:
                session = await (await client.post("/api/sessions", json=self.kiosk)).json()
                correlation = self.kiosk | {name: session[name] for name in ("session_id", "generation_epoch")}
                request = correlation | {"request_id": "intro"}
                wrong = await client.post("/api/voice/intro", json=request | {"voice_id": "unknown"})
                self.assertEqual(wrong.status, 400)
                alternate = await client.post("/api/voice/intro", json=request | {"voice_id": "female"})
                self.assertEqual(alternate.status, 200)
                self.assertEqual(await alternate.read(), technical_wave(1))
                self.assertIn("Escribe tu pregunta para comenzar.", engine.spoken)
                self.assertFalse(hasattr(primary, "spoken"))
                self.assertEqual((await client.post("/api/voice/finish", json=request)).status, 204)
                cached = await client.post("/api/voice/intro", json=correlation | {"request_id": "intro-2", "voice_id": "female"})
                self.assertEqual(cached.status, 200)
                self.assertEqual(await cached.read(), technical_wave(1))
                self.assertEqual(engine.calls, 1)
        kwargs = factory.call_args.kwargs
        self.assertIsInstance(kwargs.pop("worker_pool"), server.KokoroWorkerPool)
        self.assertEqual(kwargs, {
            "kokoro_python": "python", "kokoro_model": "primary.onnx",
            "kokoro_voices": "voices.bin", "kokoro_voice": "ef_dora",
            "kokoro_speed": 1.0, "kokoro_lang": "es-419", "kokoro_pitch": None, "timeout": 45.0,
        })

    async def test_health_exposes_avatar_voice_assignment(self):
        class Engine:
            tts_available = True

        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "index.js").write_text("// fixture", encoding="utf-8")
            package = folder / "fixture.livliv"
            package.write_bytes(b"fixture")
            config = replace(self.config,
                avatar_file=str(package),
                avatar_choices={"custom": {"name": "Propio", "file": str(package), "attribution": "Fixture"}},
                kokoro_model="primary.onnx", kokoro_voices="voices.bin", kokoro_voice="em_alex",
                voice_choices={"paired": {"name": "Asignada", "voice": "ef_dora"}},
                avatar_voices={"custom": "paired"},
            )
            with patch.object(server, "PLAYER", folder), patch.object(server, "Voice", return_value=Engine()):
                async with TestClient(TestServer(server.create_app(
                        config, model=self.model, voice=Engine()))) as client:
                    health = await (await client.get("/api/health")).json()
                    avatars = {item["id"]: item for item in health["avatars"]}
                    self.assertEqual(set(avatars), {"default", "custom"})
                    self.assertNotIn("voice_id", avatars["default"])
                    self.assertEqual(avatars["custom"]["voice_id"], "paired")
                    self.assertIn("paired", {item["id"] for item in health["voices"]})

    async def test_avatar_preview_refreshes_after_lfs_package_is_restored(self):
        folder = self.root / "player"
        folder.mkdir()
        (folder / "index.js").write_text("// fixture")
        package = folder / "fixture.livliv"
        package.write_bytes(b"version https://git-lfs.github.com/spec/v1\n")
        config = replace(self.config, avatar_file=str(package))
        with patch.object(server, "PLAYER", folder):
            async with TestClient(TestServer(server.create_app(config, model=self.model))) as client:
                health = await (await client.get("/api/health")).json()
                self.assertIsNone(health["avatars"][0]["thumbnail"])
                self.assertEqual((await client.get("/avatar-thumbnail/default.webp")).status, 404)
                content = b"RIFF\x04\x00\x00\x00WEBP"
                with ZipFile(package, "w") as archive:
                    archive.writestr("cover.webp", content)
                health = await (await client.get("/api/health")).json()
                self.assertEqual(health["avatars"][0]["thumbnail"], "/avatar-thumbnail/default.webp")
                response = await client.get("/avatar-thumbnail/default.webp")
                self.assertEqual(response.status, 200)
                self.assertEqual(await response.read(), content)
                package.unlink()
                self.assertEqual((await client.get("/avatar-thumbnail/default.webp")).status, 404)

    async def test_intro_can_speak_while_evidence_is_unavailable(self):
        class Voice:
            async def synthesize(self, text):
                self.spoken = text
                return technical_wave()

        voice = Voice()
        config = replace(self.config, pdf_rag_root=str(self.root / "empty"))
        async with TestClient(TestServer(server.create_app(config, model=self.model, voice=voice))) as client:
            session = await (await client.post("/api/sessions", json=self.kiosk)).json()
            intro = self.kiosk | {name: session[name] for name in ("session_id", "generation_epoch")}
            intro["request_id"] = "intro"
            invalid = await client.post("/api/voice/intro", json=intro | {"text": "Texto arbitrario."})
            self.assertEqual(invalid.status, 400)
            response = await client.post("/api/voice/intro", json=intro)
            self.assertEqual(response.status, 200)
            self.assertEqual(await response.read(), technical_wave())
            self.assertIn("Escribe tu pregunta", voice.spoken)
            self.assertEqual(self.model.calls, [])
            self.assertEqual((await client.post("/api/voice/finish", json=intro)).status, 204)
            query = await client.post("/api/query", json=intro | {"text": "catálogo"})
            self.assertEqual((await query.json())["status"], "no_evidence")
    async def test_expiry_cancels_job_and_discards_history(self):
        sessions = Sessions("fixture", 0.025, 2)
        metadata = sessions.create()
        started = asyncio.Event()

        async def hanging(_payload, _history):
            started.set()
            await asyncio.Event().wait()

        query = metadata | {"text": "technical", "request_id": "test"}
        work = sessions.submit(query, hanging)
        await started.wait()
        with self.assertRaisesRegex(KioskError, "detuvo"):
            await work
        self.assertIsNone(sessions.session)
        with self.assertRaisesRegex(KioskError, "venció"):
            sessions.require(query)

    async def test_unlimited_query_pauses_idle_expiry_and_remains_cancellable(self):
        sessions = Sessions("fixture", 0.025, 0)
        metadata = sessions.create()
        release = asyncio.Event()

        async def waiting(_payload, _history):
            await release.wait()
            return {"text": "Respuesta técnica", "status": "answered"}

        query = metadata | {"text": "technical", "request_id": "unlimited"}
        work = sessions.submit(query, waiting)
        await asyncio.sleep(.06)
        self.assertIs(sessions.require(query), sessions.session)
        self.assertFalse(work.done())
        release.set()
        self.assertEqual((await work)["text"], "Respuesta técnica")
        self.assertGreater(sessions.session.expiry, asyncio.get_running_loop().time())
        release.clear()
        next_query = query | {"request_id": "cancelled"}
        work = sessions.submit(next_query, waiting)
        sessions.command(metadata | {"command_id": "stop", "command": "stop_response",
                                     "request_id": "cancelled"})
        with self.assertRaises((KioskError, asyncio.CancelledError)):
            await work
        sessions.close()

    async def test_abandoned_playback_releases_and_expires_unlimited_session(self):
        sessions = Sessions("fixture", 0.025, 0)
        self.addCleanup(sessions.close)
        metadata = sessions.create()
        request = metadata | {"request_id": "abandoned"}

        async def synthesize(_text):
            return b"audio", 0.02

        with patch("apps.backend.sessions.PLAYBACK_GRACE_SECONDS", 0.01):
            self.assertEqual(await sessions.start_speech(
                request, synthesize, announcement="Prueba"), b"audio")
        with self.assertRaisesRegex(KioskError, "activa"):
            sessions.create()
        async with asyncio.timeout(1):
            while sessions.session is not None:
                await asyncio.sleep(0.01)
        next_session = sessions.create()
        self.assertNotEqual(next_session["session_id"], metadata["session_id"])
        with self.assertRaisesRegex(KioskError, "venció"):
            sessions.finish_speech(request)
