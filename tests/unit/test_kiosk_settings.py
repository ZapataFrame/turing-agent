import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from dotenv import dotenv_values

from apps.backend.settings import ADMIN_PASSWORD, ENV_FIELDS, admin_password, kiosk_environment, load_config


class KioskSettingsTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.runtime = self.root / "runtime"
        self.runtime.mkdir()
        self.env_file = self.root / ".env"

    def test_example_declares_only_supported_settings_and_no_password(self):
        example = Path(__file__).resolve().parents[2] / ".env.example"
        environment = dotenv_values(example, interpolate=False)
        self.assertEqual(set(environment), set(ENV_FIELDS) | {ADMIN_PASSWORD})
        self.assertEqual(environment[ADMIN_PASSWORD], "")
        config = load_config(None, self.runtime, environment)
        self.assertEqual((config.listen_port, config.top_k), (8765, 5))
        self.assertEqual(config.pdf_rag_root, "runtime/rag-operational")

    def test_exported_values_override_file_and_file_overrides_saved_json(self):
        (self.runtime / "kiosk.json").write_text(
            json.dumps({"listen_port": 8767, "voice_name": "Voz guardada", "top_k": 3}), encoding="utf-8",
        )
        self.env_file.write_text(
            "UPV_KIOSK_PORT=8768\nUPV_RAG_TOP_K=4\nUPV_STT_URL=http://127.0.0.1:8888\n",
            encoding="utf-8",
        )
        with patch.dict(os.environ, {"UPV_KIOSK_PORT": "8769"}, clear=True):
            config = load_config(None, self.runtime, kiosk_environment(self.env_file))
        self.assertEqual((config.listen_port, config.top_k), (8769, 4))
        self.assertEqual(config.stt_url, "http://127.0.0.1:8888")
        self.assertEqual(config.voice_name, "Voz guardada")

    def test_explicit_config_and_preview_profiles(self):
        explicit = self.root / "custom.json"
        explicit.write_text('{"listen_port": 8770}', encoding="utf-8")
        environment = {"UPV_KIOSK_PORT": "8771", "UPV_PDF_RAG_ROOT": "runtime/custom"}
        self.assertEqual(load_config(explicit, self.runtime, environment).listen_port, 8770)
        preview = load_config(None, self.runtime, environment, preview=True)
        self.assertEqual(preview.listen_port, 8771)
        self.assertIsNone(preview.pdf_rag_root)

    def test_empty_values_preserve_existing_presentation(self):
        (self.runtime / "kiosk-preview.json").write_text(
            '{"avatar_file": "runtime/avatar.livliv", "listen_port": 8766}', encoding="utf-8",
        )
        config = load_config(None, self.runtime, {"UPV_AVATAR_FILE": ""})
        self.assertEqual(config.avatar_file, "runtime/avatar.livliv")
        self.assertEqual(config.listen_port, 8765)
        self.assertEqual(config.pdf_rag_root, "runtime/rag-operational")

    def test_dotenv_keeps_password_literal_and_ignores_unrelated_variables(self):
        password = "literal ${HOME} $(false) #clave"
        self.env_file.write_text(f"{ADMIN_PASSWORD}='{password}'\nIGNORED=unused\n", encoding="utf-8")
        with patch.dict(os.environ, {}, clear=True):
            environment = kiosk_environment(self.env_file)
            self.assertNotIn(ADMIN_PASSWORD, os.environ)
        self.assertNotIn("IGNORED", environment)
        self.assertEqual(admin_password(self.runtime, environment), password)

    def test_empty_secret_uses_local_password_and_invalid_values_fail_clearly(self):
        self.assertIsNone(admin_password(self.runtime, {ADMIN_PASSWORD: ""}))
        credential = self.runtime / "admin-password"
        credential.write_text("technical-fixture-only", encoding="utf-8")
        credential.chmod(0o600)
        self.assertEqual(admin_password(self.runtime, {ADMIN_PASSWORD: ""}), "technical-fixture-only")
        with self.assertRaisesRegex(ValueError, ADMIN_PASSWORD):
            admin_password(self.runtime, {ADMIN_PASSWORD: "short"})
        with self.assertRaisesRegex(ValueError, "UPV_KIOSK_PORT"):
            load_config(None, self.runtime, {"UPV_KIOSK_PORT": "abc"})
