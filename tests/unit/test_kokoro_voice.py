"""Unit tests for Kokoro ONNX TTS integration, settings validation, and text normalization."""

from __future__ import annotations

import asyncio
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
import wave

from apps.backend import server
from apps.backend.kokoro_worker import prepare_spoken_text
from apps.backend.settings import Config
from apps.backend.voice import KokoroWorkerPool, Voice, VoiceUnavailable


def _make_pcm_wav(*, sample_rate: int = 24_000, frames: int = 2_400) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * frames)
    return buf.getvalue()


class KokoroVoiceTests(unittest.IsolatedAsyncioTestCase):
    def test_prepare_spoken_text_cleans_expressive_markers_without_spelling_tilde(self) -> None:
        self.assertEqual(
            prepare_spoken_text("Hola, soy Panterita, nya~. Hmph, pues claro."),
            "Hola, soy Panterita, nyaa. Jm, pues claro.",
        )
        self.assertEqual(
            prepare_spoken_text("Fufufu~ Obviamente, mi súbdito favorito."),
            "Fufufu Obviamente, mi súbdito favorito.",
        )
        self.assertEqual(
            prepare_spoken_text("Consulta los horarios en el calendario oficial."),
            "Consulta los horarios en el calendario oficial.",
        )

    def test_prepare_spoken_text_normalizes_urls_emails_phones_bullets_and_acronyms(self) -> None:
        spoken = prepare_spoken_text(
            "Opciones UPV:\n• Consulta [Portal SIISU](https://www.upvictoria.edu.mx/siisu/) o https://www.upvictoria.edu.mx/dcta/.\n"
            "• Correo: adm_eclass@upv.edu.mx · Tel: (834) 171 1100 · TSU y DGUTyP · $400 MXN"
        )
        self.assertNotIn("https://", spoken)
        self.assertIn("U P V", spoken)
        self.assertIn("Portal Sisu", spoken)
        self.assertIn("el enlace mostrado.", spoken)
        self.assertIn("adm guion bajo eclass arroba upv punto edu punto mx", spoken)
        self.assertIn("834, 171, 11 00", spoken)
        self.assertIn("T S U", spoken)
        self.assertIn("D G U T y P", spoken)
        self.assertIn("pesos mexicanos", spoken)

    async def test_persistent_worker_pool_reuses_single_process_across_profiles(self) -> None:
        wav = _make_pcm_wav()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            worker = root / "persistent_worker.py"
            worker.write_text(
                "import json, os, struct, sys\n"
                "assert sys.argv[1] == '--serve'\n"
                "pid_log = sys.argv[2] + '.pids'\n"
                "with open(pid_log, 'a', encoding='utf-8') as f: f.write(f'{os.getpid()}\\n')\n"
                "while True:\n"
                "    h = sys.stdin.buffer.read(4)\n"
                "    if not h: break\n"
                "    n = struct.unpack('>I', h)[0]\n"
                "    payload = json.loads(sys.stdin.buffer.read(n).decode('utf-8'))\n"
                f"    out = {wav!r}\n"
                "    sys.stdout.buffer.write(struct.pack('>BI', 0, len(out)) + out)\n"
                "    sys.stdout.buffer.flush()\n",
                encoding="utf-8",
            )
            k_model = root / "kokoro-v1.0.onnx"
            k_voices = root / "voices-v1.0.bin"
            k_model.touch()
            k_voices.touch()
            pool = KokoroWorkerPool()
            try:
                with patch("apps.backend.voice.KOKORO_WORKER", worker):
                    first = Voice(kokoro_python=sys.executable, kokoro_model=str(k_model),
                                  kokoro_voices=str(k_voices), kokoro_voice="ef_dora", worker_pool=pool)
                    second = Voice(kokoro_python=sys.executable, kokoro_model=str(k_model),
                                   kokoro_voices=str(k_voices), kokoro_voice="em_alex", worker_pool=pool)
                    self.assertEqual(await first.synthesize("Hola"), wav)
                    self.assertEqual(await second.synthesize("Saludos"), wav)
            finally:
                await pool.close()
            pids = (root / "kokoro-v1.0.onnx.pids").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(pids), 1)

    async def test_kokoro_uses_one_worker_and_propagates_errors(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            k_model = root / "kokoro-v1.0.onnx"
            k_voices = root / "voices-v1.0.bin"
            k_model.touch()
            k_voices.touch()

            voice = Voice(
                kokoro_python=sys.executable,
                kokoro_model=str(k_model),
                kokoro_voices=str(k_voices),
                kokoro_voice={"ef_dora": 0.4, "am_puck": 0.3, "af_sky": 0.3},
                kokoro_speed=1.08,
                kokoro_lang="es-419",
                kokoro_pitch=1.1,
            )
            self.assertTrue(voice.tts_available)

            wav = _make_pcm_wav()
            run = AsyncMock(side_effect=[wav, VoiceUnavailable("FFmpeg failed")])
            with patch.object(voice, "_run_process", run), patch("apps.backend.voice.shutil.which", return_value="ffmpeg"):
                with self.assertRaises(VoiceUnavailable):
                    await voice.synthesize("Hola UPV")

            kokoro_call, pitch_call = [call.args for call in run.await_args_list]
            self.assertEqual(kokoro_call[0][2], str(k_model))
            self.assertEqual(kokoro_call[0][3], str(k_voices))
            spec = json.loads(kokoro_call[0][4])
            self.assertEqual(spec["voice"], {"af_sky": 0.3, "am_puck": 0.3, "ef_dora": 0.4})
            self.assertEqual(spec["speed"], 1.08)
            self.assertEqual(spec["lang"], "es-419")
            self.assertEqual(kokoro_call[1], b"Hola UPV\n")
            self.assertIn("rubberband=pitch=1.1000:formant=shifted", pitch_call[0])
            self.assertEqual(pitch_call[1], wav)
            self.assertNotIn("Hola UPV", kokoro_call[0])

            with patch.object(voice, "_run_process", AsyncMock(side_effect=asyncio.CancelledError)) as cancelled:
                with self.assertRaises(asyncio.CancelledError):
                    await voice.synthesize("Hola")
                cancelled.assert_awaited_once()

            k_model.unlink()
            self.assertFalse(voice.tts_available)
            with self.assertRaises(VoiceUnavailable):
                await voice.synthesize("Hola")

    def test_kokoro_validation_rejects_partial_or_invalid_specs(self) -> None:
        with self.assertRaises(ValueError):
            Voice(kokoro_python=sys.executable, kokoro_model="kokoro.onnx")
        with self.assertRaises(ValueError):
            Voice(
                kokoro_python=sys.executable,
                kokoro_model="kokoro.txt",
                kokoro_voices="voices.bin",
                kokoro_voice="em_alex",
            )
        with self.assertRaises(ValueError):
            Voice(
                kokoro_python=sys.executable,
                kokoro_model="kokoro.onnx",
                kokoro_voices="voices.bin",
                kokoro_voice={"em_alex": -0.5},
            )
        with self.assertRaises(ValueError):
            Voice(
                kokoro_python=sys.executable,
                kokoro_model="kokoro.onnx",
                kokoro_voices="voices.bin",
                kokoro_voice="em_alex",
                kokoro_pitch=3.0,
            )

    def test_kokoro_example_config_is_valid(self) -> None:
        example_path = Path("config/kiosk.example.json")
        config = Config(**json.loads(example_path.read_text(encoding="utf-8")))
        self.assertEqual(config.kokoro_lang, "es-419")
        self.assertEqual(
            set(config.avatar_voices or {}),
            {"default", "custom-1121-7264d8", "custom-1123-cde1c2", "custom-1123-c0bc4c"},
        )

    async def test_health_exposes_kokoro_engine_and_voice_choices(self) -> None:
        class Model:
            async def health(self) -> bool:
                return True

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.js").write_text("// isolated fixture", encoding="utf-8")
            package = root / "fixture.livliv"
            package.write_bytes(b"fixture")
            k_model = root / "kokoro-v1.0.onnx"
            k_voices = root / "voices-v1.0.bin"
            k_model.touch()
            k_voices.touch()

            config = Config(
                pdf_rag_root=str(root / "catalog"),
                avatar_file=str(package),
                avatar_choices={"upv": {"name": "Jaguar UPV", "file": str(package), "attribution": "Fixture"}},
                kokoro_python=sys.executable,
                kokoro_model=str(k_model),
                kokoro_voices=str(k_voices),
                kokoro_voice={"ef_dora": 0.4, "am_puck": 0.3, "af_sky": 0.3},
                voice_name="Jaguar chibi · Kokoro",
                voice_choices={
                    "kokoro-upv": {
                        "name": "Jaguar UPV · Kokoro",
                        "voice": {"em_alex": 0.3, "am_onyx": 0.7},
                        "speed": 0.92,
                    },
                },
                avatar_voices={"default": "default", "upv": "kokoro-upv"},
            )
            with patch.object(server, "PLAYER", root):
                app = server.create_app(config, model=Model())
                resources = app.cleanup_ctx[0](app)
                await anext(resources)
                try:
                    handler = next(
                        route.handler
                        for route in app.router.routes()
                        if route.method == "GET" and route.resource.canonical == "/api/health"
                    )
                    response = await handler(None)
                    health = json.loads(response.body)
                    self.assertEqual(health["tts_engine"], "kokoro")
                    self.assertTrue(health["tts_ready"])
                    voice_ids = {entry["id"] for entry in health["voices"]}
                    self.assertEqual(voice_ids, {"default", "kokoro-upv"})
                    avatars = {entry["id"]: entry for entry in health["avatars"]}
                    self.assertEqual(avatars["upv"]["voice_id"], "kokoro-upv")
                finally:
                    await resources.aclose()
