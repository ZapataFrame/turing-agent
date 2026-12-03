"""Lossless, bounded speech parts; no stored audio or model calls."""

import re

# Conservative text budget; every produced WAV still passes the existing
# duration and byte limits. No assumption about a voice's speaking rate.
SEGMENT_CHARS = 900


def speech_segments(text):
    parts = []
    while len(text) > SEGMENT_CHARS:
        window = text[:SEGMENT_CHARS]
        boundaries = list(re.finditer(r"\n\n|[.!?](?:[ \n]+)|\s+", window))
        cut = next((m.end() for m in reversed(boundaries) if m.end() >= SEGMENT_CHARS // 2), SEGMENT_CHARS)
        parts.append(text[:cut])
        text = text[cut:]
    if text:
        parts.append(text)
    return parts or [""]
