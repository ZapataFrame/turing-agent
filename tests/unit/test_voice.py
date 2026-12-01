"""Exercise WAV validation and bounded Kokoro subprocess I/O with local stubs."""

import asyncio
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from apps.backend.voice import (
    MAX_TTS_TEXT_CHARS, Voice, VoiceInvalidInput, VoiceInvalidOutput, VoiceTimeout,
    VoiceUnavailable, validate_wav,
)
from tests.unit.test_kokoro_voice import _make_pcm_wav


class VoiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.worker = self.root / "worker.py"
        self.enterContext(patch("apps.backend.voice.KOKORO_WORKER", self.worker))
        self.paths = {"kokoro_model": str(self.root / "model.onnx"),
                      "kokoro_voices": str(self.root / "voices.bin")}
        for path in self.paths.values():
            Path(path).touch()

    def voice(self, **options):
        return Voice(kokoro_python=sys.executable, kokoro_voice="ef_dora", **self.paths, **options)

    def test_wav_validation_accepts_valid_pcm_and_rejects_truncation(self):
        wav = _make_pcm_wav()
        info = validate_wav(wav)
        self.assertEqual((info.sample_rate, info.channels, info.duration_seconds), (24_000, 1, .1))
        for invalid in (b"RIFF", b"OggS" + wav[4:], wav[:-1], _make_pcm_wav(sample_rate=96_000)):
            with self.subTest(size=len(invalid)), self.assertRaises(VoiceInvalidInput):
                validate_wav(invalid)
        with self.assertRaises(VoiceInvalidInput):
            validate_wav(wav, max_duration_seconds=.05)

    async def test_synthesis_only_accepts_bounded_text(self):
        voice = Voice()
        for text in ("", "  ", "hola\x00", "a" * (MAX_TTS_TEXT_CHARS + 1), 123):
            with self.assertRaises(VoiceInvalidInput):
                await voice.synthesize(text)
        with self.assertRaises(VoiceUnavailable):
            await voice.synthesize("Hola")

    async def test_worker_receives_utf8_on_stdin_and_emits_pcm(self):
        wav = _make_pcm_wav()
        self.worker.write_text(
            f'import sys\nassert sys.stdin.buffer.read() == {"México".encode() + bytes([10])!r}\n'
            f'sys.stdout.buffer.write({wav!r})\n', encoding="utf-8",
        )
        self.assertEqual(await self.voice().synthesize(" México "), wav)

    async def test_nonzero_exit_malformed_wav_and_oversized_stdout(self):
        for code, exception in (
            ("raise SystemExit(2)", VoiceUnavailable),
            ("print('not WAV')", VoiceInvalidOutput),
            ("import sys; sys.stdout.buffer.write(b'x' * 1000000)", VoiceInvalidOutput),
        ):
            with self.subTest(exception=exception):
                self.worker.write_text(code, encoding="utf-8")
                with self.assertRaises(exception):
                    await self.voice(timeout=2, max_tts_wav_bytes=4096).synthesize("Hola")

    async def test_timeout_and_cancellation_reap_the_worker(self):
        import apps.backend.voice as adapter

        self.worker.write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
        launch = asyncio.create_subprocess_exec
        started = asyncio.Event()
        children = []

        async def capture_process(*args, **kwargs):
            process = await launch(*args, **kwargs)
            children.append(process)
            started.set()
            return process

        with patch.object(adapter.asyncio, "create_subprocess_exec", side_effect=capture_process):
            with self.assertRaises(VoiceTimeout):
                await self.voice(timeout=.3).synthesize("Hola")
            self.assertIsNotNone(children[-1].returncode)

            started.clear()
            task = asyncio.create_task(self.voice().synthesize("Hola"))
            await asyncio.wait_for(started.wait(), 5)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertIsNotNone(children[-1].returncode)
