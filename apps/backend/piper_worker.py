"""Synthesize one utterance with the optional Piper environment."""

import io
import sys
import wave

from piper import PiperVoice


def main():
    voice = PiperVoice.load(sys.argv[1])
    text = sys.stdin.buffer.read().decode("utf-8")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        voice.synthesize_wav(text, wav)
    sys.stdout.buffer.write(buffer.getbuffer())


if __name__ == "__main__":
    main()
