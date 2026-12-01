"""Loopback browser fixture. Its technical evidence never enters the corpus."""

import asyncio
import io
import json
import math
import struct
import wave
from pathlib import Path

from aiohttp import web

from apps.backend.server import Config, create_app
from apps.backend.voice import validate_wav
from ingestion.index import Index

DOCUMENT = {
    "document_id": "browser-fixture", "version": "1.0.0", "title": "Catálogo técnico",
    "content": "El catálogo técnico contiene una ficha de prueba.",
    "source_type": "official_public", "source_url": "https://example.invalid/fixture",
    "publisher": "Fixture de navegador", "retrieved_at": "2026-11-20T12:00:00Z",
    "published_at": None, "validity": {"status": "unknown", "applicable_period": None},
    "provenance": {"source_location": "Sección técnica."},
}


class Model:
    async def health(self):
        return True

    async def chat(self, messages, _schema):
        if "espera" in json.loads(messages[-1]["content"])["question"]:
            await asyncio.sleep(20)
        return {"status": "answered", "picks": [1]}


class Voice:
    available = {"stt": True, "tts": True}  # UI must ignore legacy STT availability.

    async def health(self):
        return self.available

    async def transcribe(self, audio):
        validate_wav(audio, max_duration_seconds=30)
        return "¿Qué contiene el catálogo?"

    async def synthesize(self, _text):
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as handle:
            handle.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            handle.writeframes(b"".join(
                struct.pack("<h", int(4000 * math.sin(i * 2 * math.pi * 220 / 16000)))
                for i in range(32000)
            ))
        return buffer.getvalue()


async def main():
    asset = Path("assets/presentation/avatars/jaguar-chibi.livliv")
    avatar = str(asset) if asset.exists() else None
    alternate = Path("assets/presentation/avatars/jaguar-upv.livliv")
    choices = {"custom-1121-7264d8": {"name": "Jaguar UPV", "file": str(alternate),
                                   "attribution": "Jaguar UPV · LivLiv"}}
    config = Config(avatar_file=avatar, avatar_name="Jaguar chibi",
                    avatar_personalities={"custom-1121-7264d8": "confident"} if alternate.is_file() else None,
                    avatar_choices=choices if alternate.is_file() else None)
    app = create_app(config, index=Index({DOCUMENT["document_id"]: DOCUMENT}),
                     model=Model(), voice=Voice())
    runner = web.AppRunner(app, access_log=None, handler_cancellation=True)
    await runner.setup()
    try:
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        print(f"http://127.0.0.1:{runner.addresses[0][1]}", flush=True)
        await asyncio.Event().wait()
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
