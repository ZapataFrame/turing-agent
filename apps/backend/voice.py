"""Run local Kokoro synthesis in memory and validate WAV output."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
from typing import Any

KOKORO_WORKER = Path(__file__).with_name("kokoro_worker.py").resolve()

ALLOWED_SAMPLE_RATES = (8_000, 48_000)
ALLOWED_CHANNELS = frozenset({1, 2})
ALLOWED_BITS_PER_SAMPLE = frozenset({8, 16, 24, 32})

MIN_WAV_BYTES = 44
MAX_TTS_TEXT_CHARS = 4_000
MAX_TTS_WAV_BYTES = 16 * 1024 * 1024
MAX_TTS_DURATION_SECONDS = 180.0
MAX_TIMEOUT_SECONDS = 120.0
READ_CHUNK_BYTES = 8_192

_LANGUAGE_RE = re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})?$")
_KOKORO_VOICE_RE = re.compile(r"^[a-z]{2}_[a-z0-9_]{1,32}$")


class VoiceError(Exception):
    """Base error for local voice adapter failures."""


class VoiceUnavailable(VoiceError):
    """Raised when TTS is disabled, missing, or unreachable."""


class VoiceTimeout(VoiceError):
    """Raised when an TTS operation exceeds its timeout."""


class VoiceInvalidInput(VoiceError):
    """Raised when text or WAV data fails structural or size validation."""


class VoiceInvalidOutput(VoiceError):
    """Raised when an TTS backend returns malformed or oversized output."""


@dataclass(frozen=True, slots=True)
class WavInfo:
    """Validated metadata for an in-memory PCM WAV buffer."""

    channels: int
    sample_rate: int
    bits_per_sample: int
    data_bytes: int
    duration_seconds: float


def _validate_timeout(timeout: float) -> float:
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError("timeout must be a finite positive number")
    timeout_value = float(timeout)
    if not math.isfinite(timeout_value) or timeout_value <= 0 or timeout_value > MAX_TIMEOUT_SECONDS:
        raise ValueError(f"timeout must be in (0, {MAX_TIMEOUT_SECONDS}] seconds")
    return timeout_value


def _validate_positive_int(name: str, value: int, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    if value < minimum or value > maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return value


def _validate_language(language: str) -> str:
    if not isinstance(language, str) or not _LANGUAGE_RE.fullmatch(language):
        raise ValueError("kokoro_lang must be a valid BCP-47 language tag")
    return language


def validate_kokoro_voice(voice: Any) -> str | dict[str, float]:
    """Validate a Kokoro voice ID or weighted blend mapping."""
    if isinstance(voice, str):
        if not _KOKORO_VOICE_RE.fullmatch(voice):
            raise ValueError("kokoro_voice must be a valid Kokoro voice ID")
        return voice
    if isinstance(voice, dict) and 1 <= len(voice) <= 8:
        cleaned: dict[str, float] = {}
        for name, weight in voice.items():
            if not isinstance(name, str) or not _KOKORO_VOICE_RE.fullmatch(name):
                raise ValueError("kokoro_voice blend keys must be valid Kokoro voice IDs")
            if isinstance(weight, bool) or not isinstance(weight, (int, float)):
                raise ValueError("kokoro_voice blend weights must be positive numbers")
            value = float(weight)
            if not math.isfinite(value) or value <= 0 or value > 100:
                raise ValueError("kokoro_voice blend weights must be finite positive numbers")
            cleaned[name] = value
        return cleaned
    raise ValueError("kokoro_voice must be a Kokoro voice ID or a non-empty weight mapping")


def validate_kokoro_factor(name: str, value: Any) -> float:
    """Validate a Kokoro speed or pitch multiplier."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number in [0.5, 2.0]")
    factor = float(value)
    if not math.isfinite(factor) or not 0.5 <= factor <= 2.0:
        raise ValueError(f"{name} must be a finite number in [0.5, 2.0]")
    return factor


def _validate_local_path(command: str) -> str:
    if not isinstance(command, str) or not command.strip():
        raise ValueError("Local TTS path must be a non-empty string")
    if command != command.strip():
        raise ValueError("Local TTS path must not contain leading or trailing whitespace")
    if any(ord(ch) < 32 for ch in command):
        raise ValueError("Local TTS path must not contain control characters")
    return command


def _resolve_executable(command: str) -> str | None:
    if os.path.sep in command or (os.path.altsep and os.path.altsep in command):
        if os.path.isfile(command) and os.access(command, os.X_OK):
            return command
        return None
    return shutil.which(command)


def validate_wav(
    wav: bytes,
    *,
    max_bytes: int = MAX_TTS_WAV_BYTES,
    max_duration_seconds: float = MAX_TTS_DURATION_SECONDS,
) -> WavInfo:
    """Validate an in-memory PCM WAV payload and return its structural metadata."""
    if not isinstance(wav, bytes):
        raise VoiceInvalidInput("WAV input must be bytes")
    total_len = len(wav)
    if total_len < MIN_WAV_BYTES:
        raise VoiceInvalidInput("WAV input is too small")
    if total_len > max_bytes:
        raise VoiceInvalidInput("WAV input exceeds maximum allowed size")

    if wav[0:4] != b"RIFF" or wav[8:12] != b"WAVE":
        raise VoiceInvalidInput("WAV input must have a RIFF/WAVE header")

    riff_size = struct.unpack_from("<I", wav, 4)[0]
    if riff_size < 36 or riff_size + 8 > total_len:
        raise VoiceInvalidInput("WAV RIFF chunk size is invalid")

    riff_end = riff_size + 8
    offset = 12
    fmt_info: tuple[int, int, int, int, int, int] | None = None
    data_size: int | None = None

    while offset + 8 <= riff_end:
        chunk_id = wav[offset : offset + 4]
        chunk_size = struct.unpack_from("<I", wav, offset + 4)[0]
        payload_start = offset + 8
        payload_end = payload_start + chunk_size
        if payload_end > riff_end:
            raise VoiceInvalidInput("WAV contains a truncated chunk")

        if chunk_id == b"fmt ":
            if fmt_info is not None:
                raise VoiceInvalidInput("WAV contains duplicate fmt chunks")
            if chunk_size < 16:
                raise VoiceInvalidInput("WAV fmt chunk is too short")
            fmt_info = struct.unpack_from("<HHIIHH", wav, payload_start)
        elif chunk_id == b"data":
            if data_size is not None:
                raise VoiceInvalidInput("WAV contains duplicate data chunks")
            data_size = chunk_size

        offset = payload_end + (chunk_size & 1)

    if fmt_info is None or data_size is None:
        raise VoiceInvalidInput("WAV must contain both fmt and data chunks")

    audio_format, channels, sample_rate, byte_rate, block_align, bits_per_sample = fmt_info
    if audio_format != 1:
        raise VoiceInvalidInput("WAV audio must use uncompressed PCM format")
    if channels not in ALLOWED_CHANNELS:
        raise VoiceInvalidInput("WAV channel count is not supported")
    if not (ALLOWED_SAMPLE_RATES[0] <= sample_rate <= ALLOWED_SAMPLE_RATES[1]):
        raise VoiceInvalidInput("WAV sample rate is out of allowed bounds")
    if bits_per_sample not in ALLOWED_BITS_PER_SAMPLE:
        raise VoiceInvalidInput("WAV bit depth is not supported")

    expected_block_align = channels * (bits_per_sample // 8)
    expected_byte_rate = sample_rate * expected_block_align
    if block_align != expected_block_align or byte_rate != expected_byte_rate:
        raise VoiceInvalidInput("WAV fmt header block alignment or byte rate is inconsistent")

    if data_size <= 0 or data_size % block_align != 0:
        raise VoiceInvalidInput("WAV data chunk is empty or misaligned")

    frame_count = data_size // block_align
    duration = frame_count / sample_rate
    if duration <= 0 or duration > max_duration_seconds:
        raise VoiceInvalidInput("WAV duration exceeds allowed bounds")

    return WavInfo(
        channels=channels,
        sample_rate=sample_rate,
        bits_per_sample=bits_per_sample,
        data_bytes=data_size,
        duration_seconds=duration,
    )


def _normalize_streaming_wav(raw: bytes) -> bytes:
    """Resolve the open-ended WAV sizes FFmpeg writes to stdout."""
    total_len = len(raw)
    if total_len < MIN_WAV_BYTES or raw[0:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise VoiceInvalidOutput("TTS produced invalid WAV output")

    riff_size = struct.unpack_from("<I", raw, 4)[0]
    offset = 12
    data_header_offset: int | None = None
    data_declared_size: int | None = None

    while offset + 8 <= total_len:
        chunk_id = raw[offset : offset + 4]
        chunk_size = struct.unpack_from("<I", raw, offset + 4)[0]
        if chunk_id == b"data":
            data_header_offset = offset
            data_declared_size = chunk_size
            break
        payload_end = offset + 8 + chunk_size
        if payload_end > total_len:
            raise VoiceInvalidOutput("TTS produced a truncated WAV header")
        offset = payload_end + (chunk_size & 1)

    if data_header_offset is None or data_declared_size is None:
        raise VoiceInvalidOutput("TTS WAV output is missing data chunk")

    actual_data_size = total_len - (data_header_offset + 8)
    needs_patch = riff_size + 8 > total_len or data_declared_size > actual_data_size
    if not needs_patch:
        return raw

    patched = bytearray(raw)
    struct.pack_into("<I", patched, 4, total_len - 8)
    struct.pack_into("<I", patched, data_header_offset + 4, actual_data_size)
    return bytes(patched)


async def _read_bounded_stream(stream: asyncio.StreamReader | None, max_bytes: int) -> bytes:
    if stream is None:
        return b""
    buffer = bytearray()
    while True:
        chunk = await stream.read(READ_CHUNK_BYTES)
        if not chunk:
            break
        buffer.extend(chunk)
        if len(buffer) > max_bytes:
            raise VoiceInvalidOutput("TTS output exceeds maximum allowed size")
    return bytes(buffer)


async def _write_stdin_and_close(
    stdin: asyncio.StreamWriter | None,
    payload: bytes,
) -> None:
    if stdin is None:
        return
    try:
        stdin.write(payload)
        await stdin.drain()
    except (BrokenPipeError, ConnectionResetError):
        pass
    finally:
        try:
            stdin.close()
            await stdin.wait_closed()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass


class KokoroWorkerPool:
    """Resident Kokoro subprocess pool shared across voice profiles."""

    def __init__(self) -> None:
        self._process: asyncio.subprocess.Process | None = None
        self._key: tuple[str, str, str] | None = None
        self._lock = asyncio.Lock()

    async def close(self) -> None:
        process, self._process, self._key = self._process, None, None
        if process is None:
            return
        if process.returncode is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
        await process.wait()

    async def synthesize(
        self,
        executable: str,
        model_path: Path,
        voices_path: Path,
        spec: dict[str, Any],
        text: str,
        *,
        max_bytes: int,
    ) -> bytes:
        key = (executable, str(model_path), str(voices_path))
        payload = json.dumps({"spec": spec, "text": text}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        async with self._lock:
            try:
                if self._process is None or self._process.returncode is not None or self._key != key:
                    await self.close()
                    self._process = await asyncio.create_subprocess_exec(
                        executable, str(KOKORO_WORKER), "--serve", str(model_path), str(voices_path),
                        stdin=asyncio.subprocess.PIPE,
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.DEVNULL,
                    )
                    self._key = key
                assert self._process.stdin is not None and self._process.stdout is not None
                self._process.stdin.write(struct.pack(">I", len(payload)) + payload)
                await self._process.stdin.drain()
                header = await self._process.stdout.readexactly(5)
                code, size = struct.unpack(">BI", header)
                if size > max_bytes:
                    await self.close()
                    raise VoiceInvalidOutput("TTS output exceeded maximum allowed size")
                raw = await self._process.stdout.readexactly(size)
                if code != 0:
                    await self.close()
                    raise VoiceUnavailable("Persistent Kokoro worker failed to synthesize")
                return raw
            except (asyncio.CancelledError, TimeoutError):
                await self.close()
                raise
            except (VoiceInvalidOutput, VoiceUnavailable):
                raise
            except (EOFError, OSError, asyncio.IncompleteReadError) as exc:
                await self.close()
                raise VoiceUnavailable("Persistent Kokoro worker stopped unexpectedly") from exc


class Voice:
    """Synthesize using one configured Kokoro ONNX voice or blend."""

    def __init__(
        self,
        *,
        kokoro_python: str | None = None,
        kokoro_model: str | None = None,
        kokoro_voices: str | None = None,
        kokoro_voice: str | dict[str, float] | None = None,
        kokoro_speed: float = 1.0,
        kokoro_lang: str = "es-419",
        kokoro_pitch: float | None = None,
        timeout: float = 15.0,
        max_text_chars: int = MAX_TTS_TEXT_CHARS,
        max_tts_wav_bytes: int = MAX_TTS_WAV_BYTES,
        worker_pool: KokoroWorkerPool | None = None,
    ) -> None:
        kokoro_inputs = (kokoro_model, kokoro_voices, kokoro_voice)
        if kokoro_python is not None or any(value is not None for value in kokoro_inputs):
            if not all(value is not None for value in kokoro_inputs):
                raise ValueError("kokoro_model, kokoro_voices and kokoro_voice must be configured together")
            default_python = KOKORO_WORKER.parents[2] / "tools/kokoro-voice/.venv" / (
                "Scripts/python.exe" if os.name == "nt" else "bin/python"
            )
            self._kokoro_python = _validate_local_path(kokoro_python if kokoro_python is not None else str(default_python))
            self._kokoro_model = Path(_validate_local_path(kokoro_model)).resolve()  # type: ignore[arg-type]
            self._kokoro_voices = Path(_validate_local_path(kokoro_voices)).resolve()  # type: ignore[arg-type]
            if self._kokoro_model.suffix.lower() != ".onnx":
                raise ValueError("kokoro_model must point to a local .onnx file")
            if self._kokoro_voices.suffix.lower() != ".bin":
                raise ValueError("kokoro_voices must point to a local .bin file")
            self._kokoro_voice: str | dict[str, float] | None = validate_kokoro_voice(kokoro_voice)
        else:
            self._kokoro_python = None
            self._kokoro_model = None
            self._kokoro_voices = None
            self._kokoro_voice = None
        self._kokoro_speed = validate_kokoro_factor("kokoro_speed", kokoro_speed)
        self._kokoro_lang = _validate_language(kokoro_lang)
        self._kokoro_pitch = (
            validate_kokoro_factor("kokoro_pitch", kokoro_pitch) if kokoro_pitch is not None else None
        )

        self._timeout = _validate_timeout(timeout)
        self._max_text_chars = _validate_positive_int(
            "max_text_chars", max_text_chars, 1, MAX_TTS_TEXT_CHARS
        )
        self._max_tts_wav_bytes = _validate_positive_int(
            "max_tts_wav_bytes", max_tts_wav_bytes, MIN_WAV_BYTES, MAX_TTS_WAV_BYTES
        )
        self._worker_pool = worker_pool

    def _kokoro_executable(self):
        if self._kokoro_model and self._kokoro_voices and self._kokoro_voice is not None:
            if self._kokoro_model.is_file() and self._kokoro_voices.is_file():
                return _resolve_executable(self._kokoro_python)
        return None

    @property
    def tts_available(self) -> bool:
        return self._kokoro_executable() is not None

    async def synthesize(self, text: str) -> bytes:
        """Synthesize text to an in-memory PCM WAV buffer using the configured local TTS binary."""
        if not isinstance(text, str):
            raise VoiceInvalidInput("TTS input text must be a string")
        if "\x00" in text:
            raise VoiceInvalidInput("TTS input text must not contain NUL bytes")
        cleaned = text.strip()
        if not cleaned:
            raise VoiceInvalidInput("TTS input text must not be empty")
        if len(cleaned) > self._max_text_chars:
            raise VoiceInvalidInput("TTS input text exceeds maximum allowed length")

        kokoro = self._kokoro_executable()
        if not kokoro:
            raise VoiceUnavailable("Local Kokoro executable or model is not available")
        spec = {"voice": self._kokoro_voice, "speed": self._kokoro_speed, "lang": self._kokoro_lang}
        command = [kokoro, str(KOKORO_WORKER), str(self._kokoro_model), str(self._kokoro_voices),
                   json.dumps(spec, separators=(",", ":"), sort_keys=True)]
        try:
            async with asyncio.timeout(self._timeout):
                if self._worker_pool is not None:
                    assert self._kokoro_model is not None and self._kokoro_voices is not None
                    raw_wav = await self._worker_pool.synthesize(
                        kokoro, self._kokoro_model, self._kokoro_voices, spec, cleaned,
                        max_bytes=self._max_tts_wav_bytes,
                    )
                else:
                    raw_wav = await self._run_process(command, (cleaned + "\n").encode("utf-8"))
                self._validate_output(raw_wav)
                if self._kokoro_pitch is not None and abs(self._kokoro_pitch - 1.0) > 1e-4:
                    raw_wav = await self._apply_pitch_in_memory(raw_wav, self._kokoro_pitch)
        except TimeoutError as exc:
            raise VoiceTimeout("TTS synthesis timed out") from exc
        return raw_wav

    async def _apply_pitch_in_memory(self, wav: bytes, pitch: float) -> bytes:
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise VoiceUnavailable("The selected Kokoro profile requires FFmpeg with rubberband")
        command = [ffmpeg, "-loglevel", "error", "-f", "wav", "-i", "pipe:0",
                   "-af", f"rubberband=pitch={pitch:.4f}:formant=shifted",
                   "-c:a", "pcm_s16le", "-f", "wav", "pipe:1"]
        tuned = _normalize_streaming_wav(await self._run_process(command, wav))
        self._validate_output(tuned)
        return tuned

    async def _run_process(self, argv: list[str], payload: bytes) -> bytes:
        try:
            proc = await asyncio.create_subprocess_exec(
                *argv,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
        except OSError as exc:
            raise VoiceUnavailable("Failed to start local TTS process") from exc

        send = asyncio.create_task(_write_stdin_and_close(proc.stdin, payload))
        receive = asyncio.create_task(_read_bounded_stream(proc.stdout, self._max_tts_wav_bytes))
        try:
            _, raw_wav = await asyncio.gather(send, receive)
            return_code = await proc.wait()
        except (Exception, asyncio.CancelledError):
            if proc.returncode is None:
                try:
                    proc.kill()
                except ProcessLookupError:
                    pass
            send.cancel()
            receive.cancel()
            await asyncio.gather(send, receive, return_exceptions=True)
            # The paused pipe must reach EOF before wait() can finish after an oversized output.
            while await proc.stdout.read(READ_CHUNK_BYTES):
                pass
            await proc.wait()
            raise

        if return_code != 0:
            raise VoiceUnavailable(f"Local TTS exited with code {return_code}")

        return raw_wav

    def _validate_output(self, wav: bytes) -> None:
        try:
            validate_wav(
                wav,
                max_bytes=self._max_tts_wav_bytes,
                max_duration_seconds=MAX_TTS_DURATION_SECONDS,
            )
        except VoiceInvalidInput as exc:
            raise VoiceInvalidOutput("TTS produced invalid WAV output") from exc
