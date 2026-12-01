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
from apps.backend.settings import Config, load_config
from apps.backend.voice import Voice, VoiceUnavailable
from ingestion.index import Index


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

    async def test_kokoro_precedes_piper_and_falls_back_on_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            k_model = root / "kokoro-v1.0.onnx"
            k_voices = root / "voices-v1.0.bin"
            p_model = root / "piper.onnx"
            k_model.touch()
            k_voices.touch()
            p_model.touch()
            p_model.with_suffix(".onnx.json").touch()

            voice = Voice(
                kokoro_python=sys.executable,
                kokoro_model=str(k_model),
                kokoro_voices=str(k_voices),
                kokoro_voice={"ef_dora": 0.4, "am_puck": 0.3, "af_sky": 0.3},
                kokoro_speed=1.08,
                kokoro_lang="es-419",
                kokoro_pitch=1.1,
                piper_python=sys.executable,
                piper_model=str(p_model),
            )
            self.assertEqual(voice.tts_engine, "kokoro")

            wav = _make_pcm_wav()
            run = AsyncMock(side_effect=[VoiceUnavailable("kokoro failed"), wav])
            with patch.object(voice, "_run_tts", run):
                self.assertEqual(await voice.synthesize("Hola UPV"), wav)

            kokoro_call, piper_call = [call.args for call in run.await_args_list]
            self.assertEqual(kokoro_call[0][2], str(k_model))
            self.assertEqual(kokoro_call[0][3], str(k_voices))
            spec = json.loads(kokoro_call[0][4])
            self.assertEqual(spec["voice"], {"af_sky": 0.3, "am_puck": 0.3, "ef_dora": 0.4})
            self.assertEqual(spec["speed"], 1.08)
            self.assertEqual(spec["lang"], "es-419")
            self.assertEqual(spec["pitch"], 1.1)
            self.assertNotIn("Hola UPV", kokoro_call[0])
            self.assertEqual(piper_call[0][-1], str(p_model))

            with patch.object(voice, "_run_tts", AsyncMock(side_effect=asyncio.CancelledError)) as cancelled:
                with self.assertRaises(asyncio.CancelledError):
                    await voice.synthesize("Hola")
                cancelled.assert_awaited_once()

            k_model.unlink()
            self.assertEqual(voice.tts_engine, "piper")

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

    def test_settings_load_kokoro_preview_and_validate_choices(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory)
            preview = {
                "avatar_file": "primary.livliv",
                "avatar_choices": {
                    "upv": {"name": "Jaguar UPV", "file": "upv.livliv", "attribution": "Fixture"},
                },
                "kokoro_python": sys.executable,
                "kokoro_model": "kokoro-v1.0.onnx",
                "kokoro_voices": "voices-v1.0.bin",
                "kokoro_voice": {"ef_dora": 0.4, "am_puck": 0.3, "af_sky": 0.3},
                "kokoro_speed": 1.08,
                "kokoro_lang": "es-419",
                "voice_name": "Jaguar chibi · Kokoro",
                "voice_choices": {
                    "kokoro-upv": {
                        "name": "Jaguar UPV · Kokoro",
                        "engine": "kokoro",
                        "voice": {"em_alex": 0.3, "am_onyx": 0.7},
                        "speed": 0.92,
                        "lang": "es-419",
                    },
                    "kokoro-panterita": {
                        "name": "Panterita · Kokoro",
                        "engine": "kokoro",
                        "voice": {"ef_dora": 0.4, "jf_nezumi": 0.35, "af_heart": 0.25},
                        "speed": 1.07,
                        "lang": "es-419",
                        "pitch": 1.1,
                    },
                },
                "avatar_voices": {"default": "default", "upv": "kokoro-upv"},
            }
            (runtime / "kiosk-preview.json").write_text(json.dumps(preview), encoding="utf-8")
            config = load_config(None, runtime, {}, preview=True)
            self.assertEqual(config.kokoro_speed, 1.08)
            self.assertEqual(config.avatar_voices, {"default": "default", "upv": "kokoro-upv"})
            self.assertEqual(config.voice_choices["kokoro-panterita"]["pitch"], 1.1)

        with self.assertRaisesRegex(ValueError, "Kokoro"):
            Config(
                piper_python=sys.executable,
                piper_model="primary.onnx",
                voice_choices={"bad": {"name": "Sin Kokoro", "engine": "kokoro", "voice": "em_alex"}},
            )

    def test_kokoro_example_config_is_valid(self) -> None:
        example_path = Path("config/kokoro-voices.example.json")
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
                        "engine": "kokoro",
                        "voice": {"em_alex": 0.3, "am_onyx": 0.7},
                        "speed": 0.92,
                    },
                },
                avatar_voices={"default": "default", "upv": "kokoro-upv"},
            )
            with patch.object(server, "PLAYER", root):
                index = Index({"fixture": {"document_id": "fixture", "version": "1.0.0",
                                           "title": "Prueba técnica", "content": "Contenido técnico aislado."}})
                app = server.create_app(config, index=index, model=Model())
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
