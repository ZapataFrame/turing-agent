"""Opt-in local STT (loopback HTTP) and TTS (subprocess) voice adapter.

Visitor audio and text are processed strictly in memory and never persisted
to disk or echoed into exception messages.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import json
import logging
import math
import os
from pathlib import Path
import re
import shutil
import struct
from typing import Any

import aiohttp

from .local_http import loopback_origin

LOG = logging.getLogger(__name__)
PIPER_WORKER = Path(__file__).with_name("piper_worker.py").resolve()
KOKORO_WORKER = Path(__file__).with_name("kokoro_worker.py").resolve()

ALLOWED_SAMPLE_RATES = (8_000, 48_000)
ALLOWED_CHANNELS = frozenset({1, 2})
ALLOWED_BITS_PER_SAMPLE = frozenset({8, 16, 24, 32})

MIN_WAV_BYTES = 44
MAX_WAV_BYTES = 10 * 1024 * 1024
HARD_MAX_WAV_BYTES = 20 * 1024 * 1024
MAX_WAV_DURATION_SECONDS = 60.0
HARD_MAX_WAV_DURATION_SECONDS = 120.0

MAX_TTS_TEXT_CHARS = 4_000
MAX_TTS_WAV_BYTES = 16 * 1024 * 1024
MAX_TTS_DURATION_SECONDS = 180.0
MAX_STDERR_BYTES = 8_192

MAX_STT_RESPONSE_BYTES = 262_144
MAX_STT_TEXT_CHARS = 8_192
MAX_TIMEOUT_SECONDS = 120.0
READ_CHUNK_BYTES = 8_192

_LANGUAGE_RE = re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})?$")
_VOICE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_+.-]{0,63}$")
_KOKORO_VOICE_RE = re.compile(r"^[a-z]{2}_[a-z0-9_]{1,32}$")


class VoiceError(Exception):
    """Base error for local voice adapter failures."""


class VoiceUnavailable(VoiceError):
    """Raised when STT or TTS is disabled, missing, or unreachable."""


class VoiceTimeout(VoiceError):
    """Raised when an STT or TTS operation exceeds its timeout."""


class VoiceInvalidInput(VoiceError):
    """Raised when audio or text input fails structural or size validation."""


class VoiceInvalidOutput(VoiceError):
    """Raised when an STT or TTS backend returns malformed or oversized output."""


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
        raise ValueError("stt_language must be a valid BCP-47 language tag")
    return language


def _validate_tts_voice(voice: str) -> str:
    if not isinstance(voice, str) or not _VOICE_RE.fullmatch(voice):
        raise ValueError("tts_voice must be a safe voice identifier")
    return voice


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


def _validate_tts_command(command: str) -> str:
    if not isinstance(command, str) or not command.strip():
        raise ValueError("tts_command must be a non-empty string")
    if command != command.strip():
        raise ValueError("tts_command must not contain leading or trailing whitespace")
    if any(ord(ch) < 32 for ch in command):
        raise ValueError("tts_command must not contain control characters")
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
    max_bytes: int = MAX_WAV_BYTES,
    max_duration_seconds: float = MAX_WAV_DURATION_SECONDS,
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
    """Fix non-seekable stdout WAV chunk sizes (e.g. eSpeak NG --stdout)."""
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


async def _read_bounded_http_bytes(response: aiohttp.ClientResponse, max_bytes: int) -> bytes:
    content_length = response.headers.get("Content-Length")
    if content_length is not None:
        try:
            declared = int(content_length)
        except ValueError as exc:
            raise VoiceInvalidOutput("STT returned an invalid Content-Length header") from exc
        if declared < 0 or declared > max_bytes:
            raise VoiceInvalidOutput("STT response exceeds maximum allowed size")

    buffer = bytearray()
    async for chunk in response.content.iter_chunked(READ_CHUNK_BYTES):
        buffer.extend(chunk)
        if len(buffer) > max_bytes:
            raise VoiceInvalidOutput("STT response exceeds maximum allowed size")
    return bytes(buffer)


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


async def _drain_stream(stream: asyncio.StreamReader | None, keep_bytes: int) -> bytes:
    if stream is None:
        return b""
    kept = bytearray()
    while True:
        chunk = await stream.read(READ_CHUNK_BYTES)
        if not chunk:
            break
        remaining = keep_bytes - len(kept)
        if remaining > 0:
            kept.extend(chunk[:remaining])
    return bytes(kept)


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


async def _kill_and_wait(proc: asyncio.subprocess.Process) -> None:
    if proc.returncode is None:
        try:
            proc.kill()
        except ProcessLookupError:
            pass
    try:
        await asyncio.shield(proc.wait())
    except asyncio.CancelledError:
        if proc.returncode is None:
            await proc.wait()
        raise


class Voice:
    """Opt-in local STT (whisper.cpp loopback HTTP) and TTS (Kokoro, Piper or eSpeak NG subprocess) adapter.

    Both capabilities are disabled by default until explicitly configured.
    """

    def __init__(
        self,
        client: aiohttp.ClientSession | None = None,
        *,
        stt_url: str | None = None,
        stt_language: str = "es",
        tts_command: str | None = None,
        tts_voice: str = "es-419",
        piper_python: str | None = None,
        piper_model: str | None = None,
        piper_speaker: int | None = None,
        kokoro_python: str | None = None,
        kokoro_model: str | None = None,
        kokoro_voices: str | None = None,
        kokoro_voice: str | dict[str, float] | None = None,
        kokoro_speed: float = 1.0,
        kokoro_lang: str = "es-419",
        kokoro_pitch: float | None = None,
        timeout: float = 15.0,
        max_wav_bytes: int = MAX_WAV_BYTES,
        max_wav_duration_seconds: float = MAX_WAV_DURATION_SECONDS,
        max_text_chars: int = MAX_TTS_TEXT_CHARS,
        max_tts_wav_bytes: int = MAX_TTS_WAV_BYTES,
    ) -> None:
        if client is not None:
            if not isinstance(client, aiohttp.ClientSession):
                raise TypeError("client must be an aiohttp.ClientSession")
            if client.trust_env:
                raise ValueError("client must disable proxy/environment trust (trust_env=False)")

        validated_stt_url: str | None = None
        if stt_url is not None:
            if client is None:
                raise ValueError("client is required when stt_url is configured")
            validated_stt_url = loopback_origin(stt_url, "stt_url")

        validated_tts_command = (
            _validate_tts_command(tts_command) if tts_command is not None else None
        )

        if (piper_python is None) != (piper_model is None):
            raise ValueError("piper_python and piper_model must be configured together")
        self._piper_python = _validate_tts_command(piper_python) if piper_python is not None else None
        self._piper_model = Path(_validate_tts_command(piper_model)).resolve() if piper_model is not None else None
        if self._piper_model and self._piper_model.suffix.lower() != ".onnx":
            raise ValueError("piper_model must point to a local .onnx file")

        if piper_speaker is not None and (
            self._piper_model is None or type(piper_speaker) is not int or not 0 <= piper_speaker <= 255
        ):
            raise ValueError("piper_speaker needs a configured model and an integer ID from 0 to 255")
        self._piper_speaker = piper_speaker

        kokoro_inputs = (kokoro_python, kokoro_model, kokoro_voices, kokoro_voice)
        if any(value is not None for value in kokoro_inputs):
            if not all(value is not None for value in kokoro_inputs):
                raise ValueError("kokoro_python, kokoro_model, kokoro_voices and kokoro_voice must be configured together")
            self._kokoro_python = _validate_tts_command(kokoro_python)  # type: ignore[arg-type]
            self._kokoro_model = Path(_validate_tts_command(kokoro_model)).resolve()  # type: ignore[arg-type]
            self._kokoro_voices = Path(_validate_tts_command(kokoro_voices)).resolve()  # type: ignore[arg-type]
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

        self._client = client
        self._stt_url = validated_stt_url
        self._stt_language = _validate_language(stt_language)
        self._tts_command = validated_tts_command
        self._tts_voice = _validate_tts_voice(tts_voice)
        self._timeout = _validate_timeout(timeout)
        self._max_wav_bytes = _validate_positive_int(
            "max_wav_bytes", max_wav_bytes, MIN_WAV_BYTES, HARD_MAX_WAV_BYTES
        )
        if (
            isinstance(max_wav_duration_seconds, bool)
            or not isinstance(max_wav_duration_seconds, (int, float))
            or not math.isfinite(float(max_wav_duration_seconds))
            or float(max_wav_duration_seconds) <= 0
            or float(max_wav_duration_seconds) > HARD_MAX_WAV_DURATION_SECONDS
        ):
            raise ValueError(
                f"max_wav_duration_seconds must be in (0, {HARD_MAX_WAV_DURATION_SECONDS}]"
            )
        self._max_wav_duration_seconds = float(max_wav_duration_seconds)
        self._max_text_chars = _validate_positive_int(
            "max_text_chars", max_text_chars, 1, MAX_TTS_TEXT_CHARS
        )
        self._max_tts_wav_bytes = _validate_positive_int(
            "max_tts_wav_bytes", max_tts_wav_bytes, MIN_WAV_BYTES, MAX_TTS_WAV_BYTES
        )

    @property
    def stt_url(self) -> str | None:
        return self._stt_url

    @property
    def stt_language(self) -> str:
        return self._stt_language

    @property
    def tts_command(self) -> str | None:
        return self._tts_command

    @property
    def tts_voice(self) -> str:
        return self._tts_voice

    @property
    def timeout(self) -> float:
        return self._timeout

    @property
    def stt_available(self) -> bool:
        return self._stt_url is not None and self._client is not None

    def _kokoro_executable(self):
        if self._kokoro_model and self._kokoro_voices and self._kokoro_voice is not None:
            if self._kokoro_model.is_file() and self._kokoro_voices.is_file():
                return _resolve_executable(self._kokoro_python)
        return None

    def _piper_executable(self):
        model = self._piper_model
        if model and model.is_file() and model.with_suffix(".onnx.json").is_file():
            return _resolve_executable(self._piper_python)
        return None

    @property
    def tts_engine(self) -> str | None:
        if self._kokoro_executable():
            return "kokoro"
        if self._piper_executable():
            return "piper"
        if self._tts_command and _resolve_executable(self._tts_command):
            return "espeak"
        return None

    @property
    def tts_available(self) -> bool:
        return self.tts_engine is not None

    @property
    def available(self) -> dict[str, bool]:
        """Return configured local capability flags for STT and TTS."""
        return {"stt": self.stt_available, "tts": self.tts_available}

    async def health(self) -> dict[str, bool]:
        """Probe loopback STT /health (when configured) and local TTS binary availability."""
        stt_ok = False
        if self._stt_url is not None and self._client is not None:
            request_timeout = aiohttp.ClientTimeout(total=self._timeout)
            try:
                async with asyncio.timeout(self._timeout):
                    async with self._client.get(
                        f"{self._stt_url}/health",
                        proxy=None,
                        allow_redirects=False,
                        timeout=request_timeout,
                    ) as response:
                        if response.status == 200:
                            await _read_bounded_http_bytes(response, MAX_STT_RESPONSE_BYTES)
                            stt_ok = True
            except (TimeoutError, aiohttp.ClientError, OSError, VoiceInvalidOutput):
                stt_ok = False

        return {"stt": stt_ok, "tts": self.tts_available}

    async def transcribe(self, wav: bytes) -> str:
        """Transcribe an in-memory PCM WAV payload via local loopback whisper.cpp HTTP."""
        if self._stt_url is None or self._client is None:
            raise VoiceUnavailable("Local STT is not configured")

        validate_wav(
            wav,
            max_bytes=self._max_wav_bytes,
            max_duration_seconds=self._max_wav_duration_seconds,
        )

        form = aiohttp.FormData()
        form.add_field("file", wav, filename="audio.wav", content_type="audio/wav")
        form.add_field("language", self._stt_language)
        form.add_field("response_format", "json")
        form.add_field("temperature", "0.0")

        request_timeout = aiohttp.ClientTimeout(total=self._timeout)
        try:
            async with asyncio.timeout(self._timeout):
                async with self._client.post(
                    f"{self._stt_url}/inference",
                    data=form,
                    proxy=None,
                    allow_redirects=False,
                    timeout=request_timeout,
                ) as response:
                    if 300 <= response.status < 400:
                        raise VoiceUnavailable("STT redirect response rejected")
                    if response.status != 200:
                        raise VoiceUnavailable(f"STT returned HTTP {response.status}")
                    raw_body = await _read_bounded_http_bytes(response, MAX_STT_RESPONSE_BYTES)
        except TimeoutError as exc:
            raise VoiceTimeout("STT request timed out") from exc
        except (aiohttp.ClientError, OSError) as exc:
            raise VoiceUnavailable("Local STT service is unavailable") from exc

        try:
            payload: Any = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise VoiceInvalidOutput("STT returned malformed JSON") from exc

        if not isinstance(payload, dict):
            raise VoiceInvalidOutput("STT response payload must be a JSON object")

        text = payload.get("text")
        if not isinstance(text, str):
            raise VoiceInvalidOutput("STT response is missing text field")

        cleaned = text.strip()
        if len(cleaned) > MAX_STT_TEXT_CHARS:
            raise VoiceInvalidOutput("STT transcription exceeds maximum allowed length")
        return cleaned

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
        piper = self._piper_executable()
        espeak = _resolve_executable(self._tts_command) if self._tts_command else None
        if kokoro:
            try:
                spec: dict[str, Any] = {
                    "voice": self._kokoro_voice,
                    "speed": self._kokoro_speed,
                    "lang": self._kokoro_lang,
                }
                if self._kokoro_pitch is not None:
                    spec["pitch"] = self._kokoro_pitch
                command = [
                    kokoro,
                    str(KOKORO_WORKER),
                    str(self._kokoro_model),
                    str(self._kokoro_voices),
                    json.dumps(spec, separators=(",", ":"), sort_keys=True),
                ]
                return await self._run_tts(command, cleaned)
            except (VoiceUnavailable, VoiceInvalidOutput, VoiceTimeout) as exc:
                if not piper and not espeak:
                    raise
                LOG.warning("Kokoro synthesis failed (%s); falling back", type(exc).__name__)
        if piper:
            try:
                command = [piper, str(PIPER_WORKER), str(self._piper_model)]
                if self._piper_speaker is not None:
                    command.append(str(self._piper_speaker))
                return await self._run_tts(command, cleaned)
            except (VoiceUnavailable, VoiceInvalidOutput, VoiceTimeout) as exc:
                if not espeak:
                    raise
                LOG.warning("Piper synthesis failed (%s); using eSpeak NG", type(exc).__name__)
        if espeak:
            return await self._run_tts([espeak, "-v", self._tts_voice, "--stdin", "--stdout"], cleaned)
        raise VoiceUnavailable("Local TTS executable or model is not available")

    async def _run_tts(self, argv: list[str], cleaned: str) -> bytes:
        try:
            proc = await asyncio.create_subprocess_exec(
                *argv,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except OSError as exc:
            raise VoiceUnavailable("Failed to start local TTS process") from exc

        input_bytes = (cleaned + "\n").encode("utf-8")
        try:
            async with asyncio.timeout(self._timeout):
                _, raw_wav, _ = await asyncio.gather(
                    _write_stdin_and_close(proc.stdin, input_bytes),
                    _read_bounded_stream(proc.stdout, self._max_tts_wav_bytes),
                    _drain_stream(proc.stderr, MAX_STDERR_BYTES),
                )
                return_code = await proc.wait()
        except TimeoutError as exc:
            await _kill_and_wait(proc)
            raise VoiceTimeout("TTS synthesis timed out") from exc
        except asyncio.CancelledError:
            await _kill_and_wait(proc)
            raise
        except VoiceInvalidOutput:
            await _kill_and_wait(proc)
            raise
        except Exception:
            await _kill_and_wait(proc)
            raise

        if return_code != 0:
            raise VoiceUnavailable(f"Local TTS exited with code {return_code}")

        normalized = _normalize_streaming_wav(raw_wav)
        try:
            validate_wav(
                normalized,
                max_bytes=self._max_tts_wav_bytes,
                max_duration_seconds=MAX_TTS_DURATION_SECONDS,
            )
        except VoiceInvalidInput as exc:
            raise VoiceInvalidOutput("TTS produced invalid WAV output") from exc
        return normalized
