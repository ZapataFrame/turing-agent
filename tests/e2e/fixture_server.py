"""Loopback browser fixture. Its technical evidence never enters the corpus."""

import asyncio
import io
import json
import math
import os
from unittest.mock import patch
from contextlib import nullcontext
from apps.backend.conversation import Conversation
import struct
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from aiohttp import web

from apps.backend.server import create_app
from apps.backend.settings import Config
from tests.kiosk_fixtures import catalogue, mock_embeddings


UI_TEXT = "Texto técnico para probar presentación.\n\n- Primer elemento.\n- Segundo elemento.\n\nConsulta [Ejemplo](https://example.invalid/guia) o https://example.invalid/ruta.\n<img src=x onerror=alert(1)> javascript:alert(1)"
LONG_TEXT = ("Párrafo técnico con acentos y orden conservado.\n\n" * 120) + "Último segmento conservado."
original_answer = Conversation.answer


async def ui_answer(self, text, history):
    if text == "presentación técnica": return "needs_clarification", UI_TEXT, []
    if text == "lectura larga": return "needs_clarification", LONG_TEXT, []
    return await original_answer(self, text, history)


class Model:
    async def health(self):
        return True

    async def chat(self, messages, _schema):
        if "espera" in json.loads(messages[-1]["content"])["question"]:
            await asyncio.sleep(20)
        return {"status": "answered", "picks": [1]}


class Voice:
    tts_available = True

    async def synthesize(self, _text):
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as handle:
            handle.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            handle.writeframes(b"".join(
                struct.pack("<h", int(4000 * math.sin(i * 2 * math.pi * 220 / 16000)))
                for i in range(6400 if "Párrafo técnico" in _text else 96000)
            ))
        return buffer.getvalue()


async def main():
    with TemporaryDirectory() as directory:
        store = catalogue(Path(directory))
        with mock_embeddings(store), (patch.object(Conversation, "answer", ui_answer) if os.getenv("KIOSK_UI_FIXTURES") else nullcontext()):
            await serve(store.root)


async def serve(catalogue_root):
    asset = Path("assets/presentation/avatars/jaguar-chibi.livliv")
    avatar = str(asset) if asset.exists() else None
    alternate = Path("assets/presentation/avatars/jaguar-upv.livliv")
    choices = {"custom-1121-7264d8": {"name": "Jaguar UPV", "file": str(alternate),
                                   "attribution": "Jaguar UPV · LivLiv"}}
    config = Config(idle_warning_seconds=int(os.getenv("KIOSK_FIXTURE_IDLE_WARNING", "30")), idle_timeout_seconds=int(os.getenv("KIOSK_FIXTURE_IDLE_TIMEOUT", "300")), pdf_rag_root=str(catalogue_root), avatar_file=avatar, avatar_name="Jaguar chibi",
                    avatar_personalities={"custom-1121-7264d8": "confident"} if alternate.is_file() else None,
                    avatar_choices=choices if alternate.is_file() else None)
    class SpeechInput:
        ready = os.getenv("KIOSK_FAKE_STT") == "1"
        async def transcribe(self, audio):
            return "Ingeniería Mecatrónica"
        async def close(self):
            pass
    app = create_app(config, model=Model(), voice=Voice(), speech_input=SpeechInput())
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
