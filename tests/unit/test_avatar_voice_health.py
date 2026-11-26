"""Expose per-character voice IDs through health without opening network sockets."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from apps.backend import server
from ingestion.index import Index


class AvatarVoiceHealthTests(unittest.IsolatedAsyncioTestCase):
    async def test_health_exposes_only_configured_avatar_voice_mapping(self):
        class Model:
            async def health(self):
                return True

        class Engine:
            tts_available = True

            async def health(self):
                return {"stt": False, "tts": True}

        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "index.js").write_text("// isolated fixture")
            package = root / "fixture.livliv"
            package.write_bytes(b"fixture")
            config = server.Config(
                avatar_file=str(package),
                avatar_choices={"custom": {"name": "Otro", "file": str(package), "attribution": "Fixture"}},
                piper_python="python", piper_model="primary.onnx",
                voice_choices={"paired": {"name": "Asignada", "model": "other.onnx", "speaker": 1}},
                avatar_voices={"custom": "paired"},
            )
            with patch.object(server, "PLAYER", root), patch.object(server, "Voice", return_value=Engine()):
                index = Index({"fixture": {"document_id": "fixture", "version": "1.0.0",
                                           "title": "Prueba técnica", "content": "Contenido técnico aislado."}})
                app = server.create_app(config, index=index, model=Model(), voice=Engine())
                resources = app.cleanup_ctx[0](app)
                await anext(resources)
                try:
                    handler = next(route.handler for route in app.router.routes()
                                   if route.method == "GET" and route.resource.canonical == "/api/health")
                    response = await handler(None)
                    health = json.loads(response.body)
                    avatars = {entry["id"]: entry for entry in health["avatars"]}
                    self.assertNotIn("voice_id", avatars["default"])
                    self.assertEqual(avatars["custom"]["voice_id"], "paired")
                    self.assertIn("paired", {entry["id"] for entry in health["voices"]})
                finally:
                    await resources.aclose()
