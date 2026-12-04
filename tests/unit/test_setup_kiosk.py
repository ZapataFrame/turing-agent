import io
from contextlib import nullcontext, redirect_stdout
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from urllib.error import URLError

from deploy import setup_kiosk as setup


class SetupKioskTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.enterContext(patch.object(setup, "ROOT", self.root))

    def test_plan_does_not_write_or_connect(self):
        with patch.object(setup, "urlopen") as network, patch.object(setup, "run") as run:
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(setup.main(["--plan"]), 0)
        network.assert_not_called()
        run.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertIn("--revision", output.getvalue())
        self.assertIn("tools/speech-input", output.getvalue())
        self.assertIn("runtime/voices/whisper-base/model.bin", output.getvalue())
        self.assertIn("no compilar, importar ni activar corpus", output.getvalue())

    def test_download_keeps_previous_file_when_hash_fails(self):
        target = self.root / "voice.bin"
        target.write_bytes(b"existing model")
        with patch.object(setup, "urlopen", return_value=io.BytesIO(b"truncated download")):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                setup.download(target, "https://example.org/model", "0" * 64)
        self.assertEqual(target.read_bytes(), b"existing model")
        self.assertEqual(list(self.root.glob("*.part")), [])

    def test_download_is_verified_atomic_and_reused(self):
        target = self.root / "voice.bin"
        data = b"verified local test weights"
        expected = hashlib.sha256(data).hexdigest()
        with patch.object(setup, "urlopen", return_value=io.BytesIO(data)) as network:
            setup.download(target, "https://example.org/model", expected)
            setup.download(target, "https://example.org/model", expected)
        self.assertEqual(network.call_count, 1)
        self.assertEqual(target.read_bytes(), data)
        self.assertEqual(list(self.root.glob("*.part")), [])

    def test_install_preserves_settings_credentials_and_catalog(self):
        (self.root / "runtime").mkdir()
        original = {
            "runtime/kiosk.json": b'{"pdf_rag_root":"runtime/custom"}',
            ".env": b"LOCAL_SECRET=keep-private\n",
            "runtime/catalog.sqlite3": b"technical existing database",
        }
        for name, content in original.items():
            (self.root / name).write_bytes(content)
        with patch.object(setup, "prerequisites"), patch.object(setup, "run"), \
             patch.object(setup, "download"), patch.object(setup, "hub_commands", return_value=[]), \
             patch.object(setup, "local_ollama", return_value=nullcontext()), \
             patch.object(setup, "ollama_tags", return_value=setup.MODELS.copy()):
            setup.install("uv")
        for name, content in original.items():
            self.assertEqual((self.root / name).read_bytes(), content)

    def test_different_installed_model_is_not_overwritten(self):
        with patch.object(setup, "prerequisites"), patch.object(setup, "run") as run, \
             patch.object(setup, "download"), patch.object(setup, "hub_commands", return_value=[]), \
             patch.object(setup, "local_ollama", return_value=nullcontext()), \
             patch.object(setup, "ollama_tags", return_value={"phi4-mini:latest": "0" * 64}):
            with self.assertRaisesRegex(ValueError, "se conserva"):
                setup.install("uv")
        self.assertFalse(any(call.args[0][1:2] == ["pull"] for call in run.call_args_list))

    def test_existing_ollama_service_is_not_stopped(self):
        with patch.object(setup, "ollama_tags", return_value=setup.MODELS), patch.object(setup.subprocess, "Popen") as start:
            with setup.local_ollama():
                pass
        start.assert_not_called()

    def test_own_ollama_process_stops_even_on_failure(self):
        process = Mock()
        process.poll.return_value = None
        with patch.object(setup, "ollama_tags", side_effect=[URLError("offline"), setup.MODELS]), \
             patch.object(setup.subprocess, "Popen", return_value=process), \
             patch.object(setup, "executable", return_value="ollama"):
            with self.assertRaisesRegex(RuntimeError, "technical"):
                with setup.local_ollama():
                    raise RuntimeError("technical failure")
        process.terminate.assert_called_once()
        process.wait.assert_called_once_with(timeout=10)

    def test_check_does_not_create_directories_or_download(self):
        with patch.object(setup, "prerequisites"), patch.object(setup, "ollama_tags", return_value={}), \
             patch.object(setup, "download") as download, redirect_stdout(io.StringIO()):
            self.assertEqual(setup.check("uv"), 1)
        download.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])
