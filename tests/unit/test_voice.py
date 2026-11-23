"""Unit tests for the opt-in local STT/TTS voice adapter."""

from __future__ import annotations

import asyncio
import io
import os
from pathlib import Path
import shutil
import socket
import stat
import struct
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
import wave
from typing import Any

import aiohttp
from aiohttp import web

from apps.backend.voice import (
    MAX_STT_RESPONSE_BYTES,
    MAX_TTS_TEXT_CHARS,
    Voice,
    VoiceError,
    VoiceInvalidInput,
    VoiceInvalidOutput,
    VoiceTimeout,
    VoiceUnavailable,
    validate_wav,
)


def _make_pcm_wav(
    *,
    sample_rate: int = 16_000,
    channels: int = 1,
    sample_width: int = 2,
    frames: int = 1_600,
) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00" * (frames * channels * sample_width))
    return buf.getvalue()


async def _start_stt_server(
    inference_handler: Any = None,
    health_handler: Any = None,
) -> tuple[web.AppRunner, str]:
    app = web.Application()
    if inference_handler is not None:
        app.router.add_post("/inference", inference_handler)
    if health_handler is not None:
        app.router.add_get("/health", health_handler)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    sockets = site._server.sockets  # type: ignore[union-attr]
    port = sockets[0].getsockname()[1]
    return runner, f"http://127.0.0.1:{port}"


def _unused_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _write_temp_script(directory: str, name: str, body: str) -> str:
    path = Path(directory) / name
    path.write_text(f"#!{sys.executable}\n{body}\n", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return str(path)


class VoiceValidationTests(unittest.IsolatedAsyncioTestCase):
    async def test_piper_precedes_espeak_and_falls_back_on_engine_error(self):
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "voice.onnx"
            model.touch()
            model.with_suffix(".onnx.json").touch()
            voice = Voice(piper_python=sys.executable, piper_model=str(model), tts_command=sys.executable)
            self.assertEqual(voice.tts_engine, "piper")
            wav = _make_pcm_wav()
            run = AsyncMock(side_effect=[VoiceUnavailable("offline"), wav])
            with patch.object(voice, "_run_tts", run):
                self.assertEqual(await voice.synthesize("Hola"), wav)
            piper, fallback = [call.args for call in run.await_args_list]
            self.assertEqual(piper[0][-1], str(model))
            self.assertNotIn("Hola", piper[0])
            self.assertEqual(fallback[0][1:], ["-v", "es-419", "--stdin", "--stdout"])
            with patch.object(voice, "_run_tts", AsyncMock(side_effect=asyncio.CancelledError)) as cancelled:
                with self.assertRaises(asyncio.CancelledError):
                    await voice.synthesize("Hola")
                cancelled.assert_awaited_once()
            model.unlink()
            self.assertEqual(voice.tts_engine, "espeak")

    async def test_opt_in_default_is_disabled(self) -> None:
        voice = Voice()
        self.assertEqual(voice.available, {"stt": False, "tts": False})
        self.assertFalse(voice.stt_available)
        self.assertFalse(voice.tts_available)
        self.assertEqual(await voice.health(), {"stt": False, "tts": False})

        with self.assertRaises(VoiceUnavailable):
            await voice.transcribe(_make_pcm_wav())
        with self.assertRaises(VoiceUnavailable):
            await voice.synthesize("Hola UPV")

    async def test_rejects_non_loopback_urls_trust_env_and_bad_config(self) -> None:
        async with aiohttp.ClientSession(trust_env=True) as bad_session:
            with self.assertRaisesRegex(ValueError, "trust_env"):
                Voice(bad_session, stt_url="http://127.0.0.1:8080")

        with self.assertRaises(ValueError):
            Voice(stt_url="http://127.0.0.1:8080")

        async with aiohttp.ClientSession() as session:
            bad_urls = [
                "",
                "http://0.0.0.0:8080",
                "http://192.168.1.20:8080",
                "http://example.com:8080",
                "http://localhost.evil.com:8080",
                "ftp://127.0.0.1:8080",
                "http://user:pass@127.0.0.1:8080",
                "http://127.0.0.1:8080/inference",
                "http://127.0.0.1:8080?x=1",
                "http://127.0.0.1:8080#frag",
            ]
            for url in bad_urls:
                with self.subTest(url=url):
                    with self.assertRaises(ValueError):
                        Voice(session, stt_url=url)

            for good_url in (
                "http://127.0.0.1:8080",
                "http://localhost:8080/",
                "http://[::1]:8080",
            ):
                with self.subTest(good_url=good_url):
                    adapter = Voice(session, stt_url=good_url)
                    self.assertTrue(adapter.stt_available)
                    self.assertFalse((adapter.stt_url or "").endswith("/"))

            with self.assertRaises(ValueError):
                Voice(session, stt_url="http://127.0.0.1:8080", stt_language="bad lang")
            with self.assertRaises(ValueError):
                Voice(tts_command="espeak-ng", tts_voice="-evil-flag")
            with self.assertRaises(ValueError):
                Voice(tts_command="  espeak-ng  ")
            with self.assertRaises(ValueError):
                Voice(timeout=0)
            with self.assertRaises(ValueError):
                Voice(timeout=float("nan"))
            with self.assertRaises(ValueError):
                Voice(timeout=True)  # type: ignore[arg-type]

    def test_wav_validation_accepts_valid_and_rejects_malformed(self) -> None:
        valid = _make_pcm_wav(sample_rate=16_000, channels=1, sample_width=2, frames=3_200)
        info = validate_wav(valid)
        self.assertEqual(info.sample_rate, 16_000)
        self.assertEqual(info.channels, 1)
        self.assertEqual(info.bits_per_sample, 16)
        self.assertAlmostEqual(info.duration_seconds, 0.2, places=3)

        # Reject non-bytes, too small, oversized, wrong magic, truncated, non-PCM, empty data
        with self.assertRaises(VoiceInvalidInput):
            validate_wav("not-bytes")  # type: ignore[arg-type]
        with self.assertRaises(VoiceInvalidInput):
            validate_wav(b"RIFF")
        with self.assertRaises(VoiceInvalidInput):
            validate_wav(valid, max_bytes=len(valid) - 1)
        with self.assertRaises(VoiceInvalidInput):
            validate_wav(b"OggS" + valid[4:])
        with self.assertRaises(VoiceInvalidInput):
            validate_wav(valid[:-10])
        with self.assertRaises(VoiceInvalidInput):
            validate_wav(_make_pcm_wav(frames=0))
        with self.assertRaises(VoiceInvalidInput):
            validate_wav(_make_pcm_wav(sample_rate=4_000))
        with self.assertRaises(VoiceInvalidInput):
            validate_wav(_make_pcm_wav(sample_rate=96_000))
        with self.assertRaises(VoiceInvalidInput):
            validate_wav(valid, max_duration_seconds=0.05)

        # Non-PCM audio format (IEEE float = 3)
        non_pcm = bytearray(valid)
        struct.pack_into("<H", non_pcm, 20, 3)
        with self.assertRaises(VoiceInvalidInput):
            validate_wav(bytes(non_pcm))

        # Misaligned data size (odd byte count for 16-bit PCM)
        misaligned = bytearray(_make_pcm_wav(frames=10))
        struct.pack_into("<I", misaligned, 4, len(misaligned) - 8 - 1)
        struct.pack_into("<I", misaligned, 40, 19)
        with self.assertRaises(VoiceInvalidInput):
            validate_wav(bytes(misaligned))


class VoiceSttLoopbackTests(unittest.IsolatedAsyncioTestCase):
    async def test_transcribe_success_sends_wav_in_memory_over_loopback(self) -> None:
        captured: dict[str, Any] = {}
        sample_wav = _make_pcm_wav()

        async def handle_inference(request: web.Request) -> web.Response:
            reader = await request.multipart()
            fields: dict[str, bytes] = {}
            async for part in reader:
                assert part.name is not None
                fields[part.name] = await part.read()
            captured["fields"] = fields
            return web.json_response({"text": "  ¿Dónde está la UPV?  "})

        async def handle_health(_request: web.Request) -> web.Response:
            return web.json_response({"status": "ok"})

        runner, stt_url = await _start_stt_server(handle_inference, handle_health)
        try:
            async with aiohttp.ClientSession() as session:
                voice = Voice(session, stt_url=stt_url, stt_language="es", timeout=5.0)
                self.assertEqual(await voice.health(), {"stt": True, "tts": False})
                transcript = await voice.transcribe(sample_wav)
        finally:
            await runner.cleanup()

        self.assertEqual(transcript, "¿Dónde está la UPV?")
        self.assertEqual(captured["fields"]["file"], sample_wav)
        self.assertEqual(captured["fields"]["language"], b"es")
        self.assertEqual(captured["fields"]["response_format"], b"json")

    async def test_transcribe_rejects_redirect_http_error_unreachable_and_timeout(self) -> None:
        followed = False
        sample_wav = _make_pcm_wav()

        async def handle_redirect(_request: web.Request) -> web.Response:
            raise web.HTTPFound("/other")

        async def handle_other(_request: web.Request) -> web.Response:
            nonlocal followed
            followed = True
            return web.json_response({"text": "should not follow"})

        app = web.Application()
        app.router.add_post("/inference", handle_redirect)
        app.router.add_get("/other", handle_other)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]  # type: ignore[union-attr]
        try:
            async with aiohttp.ClientSession() as session:
                voice = Voice(session, stt_url=f"http://127.0.0.1:{port}", timeout=5.0)
                with self.assertRaises(VoiceUnavailable):
                    await voice.transcribe(sample_wav)
        finally:
            await runner.cleanup()
        self.assertFalse(followed)

        async def handle_503(_request: web.Request) -> web.Response:
            return web.Response(status=503, text="down")

        runner, stt_url = await _start_stt_server(handle_503)
        try:
            async with aiohttp.ClientSession() as session:
                voice = Voice(session, stt_url=stt_url, timeout=5.0)
                with self.assertRaises(VoiceUnavailable):
                    await voice.transcribe(sample_wav)
        finally:
            await runner.cleanup()

        closed_port = _unused_loopback_port()
        async with aiohttp.ClientSession() as session:
            voice = Voice(session, stt_url=f"http://127.0.0.1:{closed_port}", timeout=1.0)
            self.assertEqual(await voice.health(), {"stt": False, "tts": False})
            with self.assertRaises(VoiceUnavailable):
                await voice.transcribe(sample_wav)

        async def handle_slow(_request: web.Request) -> web.Response:
            await asyncio.sleep(0.5)
            return web.json_response({"text": "tarde"})

        runner, stt_url = await _start_stt_server(handle_slow)
        try:
            async with aiohttp.ClientSession() as session:
                voice = Voice(session, stt_url=stt_url, timeout=0.08)
                with self.assertRaises(VoiceTimeout):
                    await voice.transcribe(sample_wav)
        finally:
            await runner.cleanup()

    async def test_transcribe_propagates_cancel_and_rejects_bad_or_oversized_json(self) -> None:
        sample_wav = _make_pcm_wav()
        started = asyncio.Event()
        release = asyncio.Event()

        async def handle_hang(_request: web.Request) -> web.Response:
            started.set()
            await release.wait()
            return web.json_response({"text": "late"})

        runner, stt_url = await _start_stt_server(handle_hang)
        try:
            async with aiohttp.ClientSession() as session:
                voice = Voice(session, stt_url=stt_url, timeout=5.0)
                task = asyncio.create_task(voice.transcribe(sample_wav))
                await started.wait()
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
        finally:
            release.set()
            await runner.cleanup()

        secret = "SENSITIVE_TRANSCRIPT_98765"
        bad_responses = [
            ("non_json", web.Response(text=f"oops {secret}")),
            ("missing_text", web.json_response({"transcript": secret})),
            ("oversized", web.Response(body=b"x" * (MAX_STT_RESPONSE_BYTES + 1))),
        ]
        for label, resp_obj in bad_responses:
            with self.subTest(case=label):
                async def handle_bad(
                    _request: web.Request,
                    resp: web.Response = resp_obj,
                ) -> web.Response:
                    return resp

                runner, stt_url = await _start_stt_server(handle_bad)
                try:
                    async with aiohttp.ClientSession() as session:
                        voice = Voice(session, stt_url=stt_url, timeout=5.0)
                        with self.assertRaises(VoiceInvalidOutput) as ctx:
                            await voice.transcribe(sample_wav)
                        self.assertNotIn(secret, str(ctx.exception))
                finally:
                    await runner.cleanup()


class VoiceTtsSubprocessTests(unittest.IsolatedAsyncioTestCase):
    @unittest.skipUnless(shutil.which("espeak-ng") is not None, "espeak-ng not installed")
    async def test_espeak_ng_synthesizes_valid_pcm_wav_via_stdin(self) -> None:
        voice = Voice(tts_command="espeak-ng", tts_voice="es-419", timeout=10.0)
        self.assertEqual(voice.available, {"stt": False, "tts": True})

        wav_bytes = await voice.synthesize("Bienvenido a la Universidad Politécnica de Victoria.")
        info = validate_wav(wav_bytes)
        self.assertEqual(info.channels, 1)
        self.assertEqual(info.bits_per_sample, 16)
        self.assertGreater(info.duration_seconds, 0.2)

        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            self.assertEqual(wf.getnframes(), info.data_bytes // 2)

        # Text starting with '-' must be passed via stdin, never parsed as CLI flags.
        dash_wav = await voice.synthesize("-v en --version hola")
        dash_info = validate_wav(dash_wav)
        self.assertGreater(dash_info.duration_seconds, 0.1)

    async def test_tts_rejects_invalid_text_and_missing_binary(self) -> None:
        voice = Voice(tts_command="definitely-not-a-real-tts-binary-xyz", timeout=2.0)
        self.assertFalse(voice.tts_available)

        with self.assertRaises(VoiceInvalidInput):
            await voice.synthesize("")
        with self.assertRaises(VoiceInvalidInput):
            await voice.synthesize("   \n\t  ")
        with self.assertRaises(VoiceInvalidInput):
            await voice.synthesize("hola\x00mundo")
        with self.assertRaises(VoiceInvalidInput):
            await voice.synthesize("a" * (MAX_TTS_TEXT_CHARS + 1))
        with self.assertRaises(VoiceInvalidInput):
            await voice.synthesize(123)  # type: ignore[arg-type]
        with self.assertRaises(VoiceUnavailable):
            await voice.synthesize("Hola UPV")

    async def test_tts_timeout_and_cancel_kill_and_reap_child_process(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            pid_file = Path(tmpdir) / "child.pid"
            hang_script = _write_temp_script(
                tmpdir,
                "hang_tts.py",
                f"""
import os, signal, time
with open({str(pid_file)!r}, "w", encoding="utf-8") as fh:
    fh.write(str(os.getpid()))
    fh.flush()
time.sleep(30)
""",
            )

            # Timeout kills child
            voice = Voice(tts_command=hang_script, timeout=0.15)
            with self.assertRaises(VoiceTimeout):
                await voice.synthesize("prueba timeout")
            pid = int(pid_file.read_text(encoding="utf-8").strip())
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)

            # Cancellation kills child and propagates CancelledError
            pid_file.unlink()
            voice_long = Voice(tts_command=hang_script, timeout=10.0)
            task = asyncio.create_task(voice_long.synthesize("prueba cancelación"))
            for _ in range(50):
                if pid_file.exists() and pid_file.read_text(encoding="utf-8").strip():
                    break
                await asyncio.sleep(0.02)
            self.assertTrue(pid_file.exists())
            cancel_pid = int(pid_file.read_text(encoding="utf-8").strip())
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            with self.assertRaises(ProcessLookupError):
                os.kill(cancel_pid, 0)

    async def test_tts_handles_nonzero_exit_invalid_wav_and_oversized_stdout(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            fail_script = _write_temp_script(
                tmpdir,
                "fail_tts.py",
                "import sys; sys.stderr.write('boom'); sys.exit(2)",
            )
            bad_wav_script = _write_temp_script(
                tmpdir,
                "bad_wav.py",
                "import sys; sys.stdout.buffer.write(b'not-a-wav-at-all')",
            )
            huge_script = _write_temp_script(
                tmpdir,
                "huge_tts.py",
                "import sys; sys.stdout.buffer.write(b'x' * 50000)",
            )

            with self.assertRaises(VoiceUnavailable):
                await Voice(tts_command=fail_script, timeout=2.0).synthesize("hola")
            with self.assertRaises(VoiceInvalidOutput):
                await Voice(tts_command=bad_wav_script, timeout=2.0).synthesize("hola")
            with self.assertRaises(VoiceInvalidOutput):
                await Voice(
                    tts_command=huge_script,
                    timeout=2.0,
                    max_tts_wav_bytes=4_096,
                ).synthesize("hola")

    def test_error_hierarchy_inherits_from_voice_error(self) -> None:
        for cls in (VoiceUnavailable, VoiceTimeout, VoiceInvalidInput, VoiceInvalidOutput):
            self.assertTrue(issubclass(cls, VoiceError))


if __name__ == "__main__":
    unittest.main()
