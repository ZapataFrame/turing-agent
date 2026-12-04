import asyncio
import json
import io
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from aiohttp.test_utils import TestClient, TestServer
from apps.backend.server import create_app
from apps.backend.settings import Config
from tests.integration.test_kiosk_api import Model
from tests.kiosk_fixtures import catalogue, mock_embeddings


class Engine:
    ready = True
    def __init__(self):
        self.started = asyncio.Event()
        self.release = asyncio.Event()
        self.block = False
        self.timeout = False
        self.cancelled = False
    async def transcribe(self, audio):
        self.started.set()
        try:
            if self.timeout:
                raise TimeoutError("worker timed out")
            if self.block:
                await self.release.wait()
            return 'Ingeniería Mecatrónica'
        except asyncio.CancelledError:
            self.cancelled = True
            raise
    async def close(self):
        pass


class SpeechInputTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        folder = TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.store = catalogue(Path(folder.name))
        self.enterContext(mock_embeddings(self.store))
        self.engine = Engine()
        self.client = TestClient(TestServer(create_app(Config(pdf_rag_root=str(self.store.root)), model=Model(), speech_input=self.engine)))
        await self.client.start_server(); self.addAsyncCleanup(self.client.close)
        session = await (await self.client.post('/api/sessions', json={'schema_version':'1.0.0','kiosk_id':'upv-kiosk-local'})).json()
        self.value = {key:session[key] for key in ('schema_version','kiosk_id','session_id','generation_epoch')}
        self.value['request_id'] = 'capture-1'
    async def action(self, action):
        return await self.client.post('/api/voice/capture', json={**self.value,'action':action})
    async def audio(self, raw=b'RIFF0000WAVE'+b'0'*40, origin=None):
        headers = {'Content-Type':'audio/wav','X-Kiosk-Correlation':json.dumps(self.value)}
        if origin: headers['Origin'] = origin
        return await self.client.post('/api/voice/transcribe',data=io.BytesIO(raw),headers=headers)
    async def record(self):
        for action in ('reserve','start','stop'):
            self.assertEqual((await self.action(action)).status,200)
    async def test_reviewable_text_and_no_chat_submission(self):
        await self.record()
        response = await self.audio()
        self.assertEqual(response.status,200)
        self.assertEqual((await response.json())['text'],'Ingeniería Mecatrónica')
        self.assertEqual((await self.audio()).status,409)
    async def test_formats_limits_origin_and_reservation(self):
        self.assertEqual((await self.audio()).status,409)
        await self.record()
        self.assertEqual((await self.audio(origin='https://example.invalid')).status,403)
        self.assertEqual((await self.audio(b'not audio')).status,400)
        oversized = await self.audio(b'x'*(2*1024*1024+1))
        self.assertEqual(oversized.status, 413)
        self.assertEqual(oversized.content_type, 'application/json')
        self.assertEqual((await oversized.json())['code'], 'invalid_request')
        self.assertIn('Content-Security-Policy', oversized.headers)
        self.assertIn('Permissions-Policy', oversized.headers)
        self.assertEqual(oversized.headers.get('Cache-Control'), 'no-store')
        self.assertEqual((await self.action('cancel')).status,200)
    async def test_timeout_returns_504_and_playback_finish_does_not_release_capture(self):
        await self.record()
        finish = await self.client.post('/api/voice/finish', json=self.value)
        self.assertEqual(finish.status, 204)
        self.engine.timeout = True
        response = await self.audio()
        self.assertEqual(response.status, 504)
        body = await response.json()
        self.assertEqual(body['code'], 'request_timeout')
        self.assertTrue(body['retryable'])
    async def test_session_end_cancels_transcription_and_new_session_is_clean(self):
        await self.record(); self.engine.block=True
        pending=asyncio.create_task(self.audio()); await self.engine.started.wait()
        response=await self.client.post('/api/session-command',json={key:value for key,value in self.value.items() if key!='request_id'}|{'command':'new_query','command_id':'new-1'})
        self.assertEqual(response.status,200)
        self.assertEqual((await pending).status,409)
        self.assertTrue(self.engine.cancelled)
    async def test_cancel_releases_capture_without_changing_session_token(self):
        await self.record(); await self.action('cancel')
        self.value['request_id']='capture-2'
        await self.record()
        self.assertEqual((await self.audio()).status,200)
