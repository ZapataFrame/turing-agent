import json
import os
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from dotenv import dotenv_values

from apps.backend.settings import ADMIN_PASSWORD, TAVILY_API_KEY, ENV_FIELDS, Config, admin_password, kiosk_environment, load_config


class KioskSettingsTests(unittest.TestCase):
    def test_tavily_credentials_are_separate_from_serialized_configuration(self):
        self.env_file.write_text("UPV_WEB_SEARCH_ENABLED=true\nTAVILY_API_KEY=technical-secret\n")
        with patch.dict(os.environ, {}, clear=True):
            environment = kiosk_environment(self.env_file)
        config = load_config(None, self.runtime, environment)
        self.assertTrue(config.web_search_enabled)
        self.assertEqual(environment[TAVILY_API_KEY], "technical-secret")
        self.assertNotIn("technical-secret", json.dumps(asdict(config)))
        self.assertNotIn(TAVILY_API_KEY, asdict(config))
        for value, expected in (("false", False), ("0", False), ("ON", True)):
            self.assertEqual(load_config(None, self.runtime, {"UPV_WEB_SEARCH_ENABLED": value}).web_search_enabled, expected)
        with self.assertRaisesRegex(ValueError, "UPV_WEB_SEARCH_ENABLED"):
            load_config(None, self.runtime, {"UPV_WEB_SEARCH_ENABLED": "maybe"})
        with self.assertRaisesRegex(ValueError, "boolean"):
            Config(web_search_enabled="false")

    def test_avatar_voice_assignment_survives_preview_loading_and_validates_references(self):
        values = {"avatar_file": "fixture.livliv", "avatar_voices": {"default": "paired"},
                  "piper_python": "python", "piper_model": "primary.onnx",
                  "voice_choices": {"paired": {"name": "Asignada", "model": "other.onnx", "speaker": 1}}}
        Config(**values)
        for mapping in ({"unknown": "paired"}, {"default": "missing"}, [], {"default": 1}):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                Config(**(values | {"avatar_voices": mapping}))
        (self.runtime / "kiosk-preview.json").write_text(json.dumps(values))
        self.assertEqual(load_config(None, self.runtime, {}).avatar_voices, {"default": "paired"})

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
        self.assertEqual(set(environment), set(ENV_FIELDS) | {ADMIN_PASSWORD, TAVILY_API_KEY})
        self.assertEqual(environment[TAVILY_API_KEY], "")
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

    def test_loads_custom_avatars_alongside_featured_catalog(self):
        choices = {
            f"character-{number}": {
                "name": f"Personaje {number}",
                "file": f"runtime/avatars/character-{number}.livliv",
                "attribution": "Personaje de prueba",
            } for number in range(16)
        }
        saved = self.runtime / "kiosk.json"
        saved.write_text(json.dumps({
            "avatar_file": "runtime/avatars/main.livliv", "avatar_choices": choices,
        }), encoding="utf-8")
        config = load_config(None, self.runtime, {})
        self.assertEqual(config.avatar_choices, choices)
        self.assertEqual(config.avatar_file, "runtime/avatars/main.livliv")

    def test_avatar_catalog_keeps_a_finite_limit(self):
        choices = {
            f"character-{number}": {
                "name": f"Personaje {number}",
                "file": f"runtime/avatars/character-{number}.livliv",
                "attribution": "Personaje de prueba",
            } for number in range(24)
        }
        Config(avatar_choices=choices)
        with self.assertRaisesRegex(ValueError, "at most 24 packages"):
            Config(avatar_choices=choices | {"additional": choices["character-0"]})

    def test_loads_full_voice_catalog_and_preserves_speakers(self):
        choices = {
            f"voice-{number}": {
                "name": f"Voz {number}", "model": f"runtime/voices/{number}.onnx",
                "speaker": number % 2,
            } for number in range(20)
        }
        saved = self.runtime / "kiosk.json"
        saved.write_text(json.dumps({
            "piper_python": "python", "piper_model": "runtime/voices/primary.onnx",
            "voice_choices": choices,
        }), encoding="utf-8")
        config = load_config(None, self.runtime, {})
        self.assertEqual(config.voice_choices, choices)

    def test_voice_catalog_keeps_a_finite_limit(self):
        choices = {
            f"voice-{number}": {"name": f"Voz {number}", "model": f"{number}.onnx"}
            for number in range(32)
        }
        Config(piper_python="python", piper_model="primary.onnx", voice_choices=choices)
        with self.assertRaisesRegex(ValueError, "at most 32 entries"):
            Config(piper_python="python", piper_model="primary.onnx",
                   voice_choices=choices | {"additional": choices["voice-0"]})

    def test_avatar_voice_assignments_survive_saved_and_preview_profiles(self):
        values = {
            "avatar_file": "runtime/avatars/primary.livliv",
            "avatar_choices": {"custom": {"name": "Propio", "file": "runtime/avatars/custom.livliv",
                                          "attribution": "Fixture"}},
            "piper_python": "python", "piper_model": "runtime/voices/primary.onnx",
            "voice_choices": {"paired": {"name": "Asignada", "model": "other.onnx", "speaker": 1}},
            "avatar_voices": {"custom": "paired", "default": "default"},
        }
        for filename in ("kiosk.json", "kiosk-preview.json"):
            (self.runtime / filename).write_text(json.dumps(values), encoding="utf-8")
        for preview in (False, True):
            with self.subTest(preview=preview):
                config = load_config(None, self.runtime, {}, preview=preview)
                self.assertEqual(config.avatar_voices, values["avatar_voices"])
                self.assertEqual(config.voice_choices["paired"]["speaker"], 1)

    def test_avatar_voice_assignments_reject_unknown_references(self):
        for mapping in ([], {"missing": "default"}, {"default": "missing"}, {"default": []}):
            with self.subTest(mapping=mapping), self.assertRaisesRegex(ValueError, "avatar_voices"):
                Config(avatar_file="primary.livliv", avatar_voices=mapping)

    def test_featured_avatars_survive_preview_profile_without_removing_catalog(self):
        values = {
            "avatar_file": "runtime/avatars/primary.livliv",
            "avatar_choices": {"custom": {"name": "Propio", "file": "custom.livliv", "attribution": "Fixture"}},
            "featured_avatar_ids": ["custom"],
        }
        (self.runtime / "kiosk-preview.json").write_text(json.dumps(values), encoding="utf-8")
        config = load_config(None, self.runtime, {}, preview=True)
        self.assertEqual(config.featured_avatar_ids, ["custom"])
        self.assertEqual(config.avatar_file, values["avatar_file"])
        self.assertEqual(config.avatar_choices, values["avatar_choices"])

    def test_featured_avatars_reject_unknown_duplicate_and_invalid_ids(self):
        for featured in ([], "default", ["missing"], ["default", "default"], [[]]):
            with self.subTest(featured=featured), self.assertRaisesRegex(ValueError, "featured_avatar_ids"):
                Config(avatar_file="primary.livliv", featured_avatar_ids=featured)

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
