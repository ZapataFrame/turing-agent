"""Synthesize one utterance in memory with the optional Kokoro ONNX environment."""

from __future__ import annotations

import io
import json
import re
import struct
import sys
from typing import Any
import wave

_NYA_TILDE_RE = re.compile(r"\bnya~+", re.IGNORECASE)
_HMPH_RE = re.compile(r"\bhmph\b", re.IGNORECASE)
_MD_LINK_RE = re.compile(r"\[([^\]\n]+)\]\((?:https?://[^\s<>)]+)\)")
_URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>)\]]+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
_PHONE_RE = re.compile(r"\((\d{2,3})\)\s*(\d{3})\s*(\d{2})(\d{2})")
_BULLET_LINE_RE = re.compile(r"^\s*(?:[•●▪*–-]\s+|\d+[.)]\s+)")
_ACRONYMS: dict[str, str] = {
    "UPV": "U P V",
    "DGUTyP": "D G U T y P",
    "ITIID": "I T I I D",
    "SIISU": "Sisu",
    "TSU": "T S U",
    "TSUs": "T S U",
    "LAYGE": "Laige",
    "LCIA": "L C I A",
    "ITM": "I T M",
    "ISA": "I S A",
    "IM": "I M",
    "DCTA": "D C T A",
    "PDF": "P D F",
    "CURP": "Curp",
    "MXN": "pesos mexicanos",
}
_ACRONYM_RE = re.compile(r"\b(" + "|".join(re.escape(key) for key in _ACRONYMS) + r")\b")


def _speak_email(match: re.Match[str]) -> str:
    local = match.group(1).replace("_", " guion bajo ").replace(".", " punto ")
    domain = match.group(2).replace(".", " punto ")
    return f"{local} arroba {domain}"


def _speak_url(match: re.Match[str]) -> str:
    raw = match.group(0)
    trailing = ""
    while raw and raw[-1] in ".,;:!?":
        trailing = raw[-1] + trailing
        raw = raw[:-1]
    return "el enlace mostrado" + trailing


def prepare_spoken_text(text: str) -> str:
    """Clean expressive markers, links, bullets, and institutional acronyms for Spanish TTS."""
    lines = []
    for line in text.splitlines():
        stripped = _BULLET_LINE_RE.sub("", line).strip()
        if not stripped:
            continue
        lines.append(stripped)
    cleaned = ". ".join(
        part[:-1] if part.endswith(":") else part
        for part in lines
    ) if len(lines) > 1 else (lines[0] if lines else text)
    cleaned = re.sub(r"([.!?])\.\s+", r"\1 ", cleaned)
    cleaned = _MD_LINK_RE.sub(r"\1", cleaned)
    cleaned = _URL_RE.sub(_speak_url, cleaned)
    cleaned = _EMAIL_RE.sub(_speak_email, cleaned)
    cleaned = _PHONE_RE.sub(r"\1, \2, \3 \4", cleaned)
    cleaned = _NYA_TILDE_RE.sub("nyaa", cleaned)
    cleaned = _HMPH_RE.sub("Jm", cleaned)
    cleaned = cleaned.replace("~", "")
    cleaned = _ACRONYM_RE.sub(lambda m: _ACRONYMS[m.group(1)], cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned).strip()
    return cleaned or text.strip()


def _resolve_style(kokoro: Any, voice_spec: str | dict[str, float]) -> Any:
    if isinstance(voice_spec, str):
        return voice_spec
    import numpy as np

    total = sum(float(weight) for weight in voice_spec.values())
    if total <= 0:
        raise ValueError("Kokoro voice blend weights must sum to a positive number")
    blended = None
    for name, weight in voice_spec.items():
        vector = kokoro.get_voice_style(name).astype(np.float32) * (float(weight) / total)
        blended = vector if blended is None else blended + vector
    if blended is None:
        raise ValueError("Kokoro voice blend cannot be empty")
    return blended.astype(np.float32)


def _samples_to_wav(samples: Any, sample_rate: int) -> bytes:
    import numpy as np

    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2").tobytes()
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(int(sample_rate))
        wav.writeframes(pcm)
    return buffer.getvalue()


def _read_frame(limit: int = 64 * 1024) -> bytes | None:
    header = sys.stdin.buffer.read(4)
    if not header:
        return None
    if len(header) != 4:
        raise EOFError("INVALID_FRAME")
    size = struct.unpack(">I", header)[0]
    if not 0 < size <= limit:
        raise ValueError("INVALID_FRAME")
    data = sys.stdin.buffer.read(size)
    if len(data) != size:
        raise EOFError("INVALID_FRAME")
    return data


def _write_frame(data: bytes, ok: bool = True) -> None:
    sys.stdout.buffer.write(struct.pack(">BI", 0 if ok else 1, len(data)))
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()


def _serve(model_path: str, voices_path: str) -> None:
    from kokoro_onnx import Kokoro

    kokoro = Kokoro(model_path, voices_path)
    styles: dict[str, Any] = {}
    while True:
        raw = _read_frame()
        if raw is None:
            break
        try:
            payload = json.loads(raw.decode("utf-8"))
            spec = payload["spec"]
            text = payload["text"]
            spoken = prepare_spoken_text(text)
            style_key = json.dumps(spec["voice"], sort_keys=True, separators=(",", ":"))
            if style_key not in styles:
                styles[style_key] = _resolve_style(kokoro, spec["voice"])
            speed = float(spec.get("speed", 1.0))
            lang = str(spec.get("lang", "es-419"))
            samples, sample_rate = kokoro.create(spoken, voice=styles[style_key], speed=speed, lang=lang)
            _write_frame(_samples_to_wav(samples, sample_rate), ok=True)
        except Exception:
            _write_frame(b"TTS_ERROR", ok=False)
            break


def main() -> None:
    if len(sys.argv) >= 4 and sys.argv[1] == "--serve":
        _serve(sys.argv[2], sys.argv[3])
        return

    from kokoro_onnx import Kokoro

    model_path = sys.argv[1]
    voices_path = sys.argv[2]
    spec = json.loads(sys.argv[3])
    text = sys.stdin.buffer.read().decode("utf-8")
    spoken = prepare_spoken_text(text)

    kokoro = Kokoro(model_path, voices_path)
    style = _resolve_style(kokoro, spec["voice"])
    speed = float(spec.get("speed", 1.0))
    lang = str(spec.get("lang", "es-419"))

    samples, sample_rate = kokoro.create(spoken, voice=style, speed=speed, lang=lang)
    sys.stdout.buffer.write(_samples_to_wav(samples, sample_rate))


if __name__ == "__main__":
    main()
