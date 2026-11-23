"""Synthesize one utterance with the optional Piper environment."""

import io
import sys
import wave

from piper import PiperVoice
from piper.config import SynthesisConfig


def main():
    voice = PiperVoice.load(sys.argv[1])
    config = SynthesisConfig(speaker_id=int(sys.argv[2])) if len(sys.argv) == 3 else None
    text = sys.stdin.buffer.read().decode("utf-8")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        voice.synthesize_wav(text, wav, syn_config=config)
    sys.stdout.buffer.write(buffer.getbuffer())


if __name__ == "__main__":
    main()
