"""Measure synthetic Spanish test phrases with local speech engines only."""

import argparse
import asyncio
import json
import re
import shutil
import time
import unicodedata

import aiohttp

from apps.backend.voice import Voice, _normalize_streaming_wav


PHRASES = [
    "¿Para qué sirve Eclass?",
    "¿Dónde está el campus de la Universidad Politécnica de Victoria?",
    "¿Cuándo fue la convocatoria de admisión?",
    "¿Cuál es el correo de Comercio Internacional y Aduanas?",
]


def words(text):
    # Keep function words so this metric counts omissions.
    plain = unicodedata.normalize("NFKD", text.casefold())
    return re.findall(r"[^\W_]+", "".join(c for c in plain if not unicodedata.combining(c)))


def distance(reference, result):
    row = list(range(len(result) + 1))
    for index, expected in enumerate(reference, 1):
        reverse = [index]
        for column, observed in enumerate(result, 1):
            reverse.append(min(row[column] + 1, reverse[-1] + 1, row[column - 1] + (expected != observed)))
        row = reverse
    return row[-1]


async def evaluate(args):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("ffmpeg is required to resample the synthetic test fixture")
    async with aiohttp.ClientSession(trust_env=False) as client:
        for accent in ("es-419", "es"):
            voice = Voice(client, stt_url=args.stt_url, tts_command="espeak-ng", tts_voice=accent)
            if not all((await voice.health()).values()):
                raise ValueError("Both local voice services must be available")
            for phrase in PHRASES:
                start = time.perf_counter()
                speech = await voice.synthesize(phrase)
                tts = time.perf_counter() - start
                resample = await asyncio.create_subprocess_exec(
                    ffmpeg, "-hide_banner", "-loglevel", "error", "-i", "pipe:0",
                    "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", "-f", "wav", "pipe:1",
                    stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                )
                output, _ = await resample.communicate(speech)
                if resample.returncode:
                    raise ValueError("Could not resample the synthetic fixture")
                start = time.perf_counter()
                text = await voice.transcribe(_normalize_streaming_wav(output))
                stt = time.perf_counter() - start
                reference = words(phrase)
                print(json.dumps({
                    "voice": accent, "reference": phrase, "transcription": text,
                    "word_errors": distance(reference, words(text)), "word_count": len(reference),
                    "tts_seconds": round(tts, 3), "stt_seconds": round(stt, 3),
                }, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stt-url", default="http://127.0.0.1:8080")
    asyncio.run(evaluate(parser.parse_args()))


if __name__ == "__main__":
    main()
