"""Bounded local Whisper worker, adapted from halo-cortana; audio stays in memory."""
import asyncio
import json
import os
import struct
from pathlib import Path

from .contracts import ROOT
from .sessions import KioskError

LIMIT = 2 * 1024 * 1024


class SpeechInput:
    def __init__(self, python=None, model=None):
        self.python = Path(python) if python else ROOT / 'tools/speech-input/.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        self.model = Path(model) if model else ROOT / 'runtime/voices/whisper-base'
        self.process = None
        self.lock = asyncio.Lock()

    @property
    def ready(self):
        return self.python.is_file() and all((self.model / name).is_file() for name in ('model.bin', 'config.json', 'tokenizer.json', 'vocabulary.txt'))

    async def close(self):
        process, self.process = self.process, None
        if process:
            if process.returncode is None:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass
            await process.wait()

    async def transcribe(self, audio):
        if not self.ready:
            raise KioskError('stt_unavailable', 'Prepara el reconocimiento local para usar el micrófono.', 503)
        async with self.lock:
            try:
                async with asyncio.timeout(40):
                    if self.process is None or self.process.returncode is not None:
                        self.process = await asyncio.create_subprocess_exec(
                            str(self.python), str(ROOT / 'apps/backend/stt_worker.py'), str(self.model),
                            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                            stderr=asyncio.subprocess.DEVNULL,
                            env={**os.environ, 'HF_HUB_OFFLINE': '1', 'STT_DEVICE': 'cpu', 'STT_COMPUTE_TYPE': 'int8', 'VOICE_CPU_THREADS': '2'})
                    self.process.stdin.write(struct.pack('>I', len(audio)) + audio)
                    await self.process.stdin.drain()
                    code, size = struct.unpack('>BI', await self.process.stdout.readexactly(5))
                    if size > 20000:
                        raise ValueError('Oversized STT output')
                    raw = await self.process.stdout.readexactly(size)
                    if code:
                        if raw == b'STT_AUDIO_TOO_LONG':
                            raise KioskError('invalid_request', 'La grabación es demasiado larga.', 413)
                        if raw == b'STT_INVALID_AUDIO':
                            raise KioskError('invalid_request', 'El audio no se puede decodificar.', 400)
                        if raw == b'STT_NO_SPEECH':
                            raise KioskError('no_speech', 'No se detectó voz. Prueba de nuevo o escribe tu pregunta.', 422)
                        raise ValueError('Invalid audio or worker failure')
                    value = json.loads(raw)
                    text = value['text']
                    if not isinstance(text, str) or not text.strip() or len(text) > 2000:
                        raise ValueError('Invalid transcript')
                    return text.strip()
            except (asyncio.CancelledError, TimeoutError):
                await self.close()
                raise
            except KioskError:
                raise
            except Exception as exc:
                await self.close()
                raise KioskError('stt_unavailable', 'No se pudo transcribir. Puedes escribir o volver a grabar.', 503, retryable=True) from exc
