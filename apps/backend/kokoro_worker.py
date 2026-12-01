"""Synthesize one utterance in memory with the optional Kokoro ONNX environment."""

from __future__ import annotations

import io
import json
import re
import sys
from typing import Any
import wave

_NYA_TILDE_RE = re.compile(r"\bnya~+", re.IGNORECASE)
_HMPH_RE = re.compile(r"\bhmph\b", re.IGNORECASE)


def prepare_spoken_text(text: str) -> str:
    """Clean expressive text markers so Spanish phonemization avoids spelling symbols."""
    cleaned = _NYA_TILDE_RE.sub("nyaa", text)
    cleaned = _HMPH_RE.sub("Jm", cleaned)
    cleaned = cleaned.replace("~", "")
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


def main() -> None:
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
