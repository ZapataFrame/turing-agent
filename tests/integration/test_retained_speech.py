"""UI-05: retained text and speech are independent of conversational memory."""
import asyncio
import unittest
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

from apps.backend import server
from apps.backend.sessions import Sessions, KioskError
from apps.backend.settings import Config
from apps.backend.voice import VoiceUnavailable
from tests.integration.test_kiosk_api import Model, technical_wave
from tests.kiosk_fixtures import catalogue, mock_embeddings
from tempfile import TemporaryDirectory
from pathlib import Path


class RetainedSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.sessions = Sessions('test', 30, 0)
        self.addCleanup(self.sessions.close)
        self.key = self.sessions.create()
        self.counter = 0

    async def answer(self, text='Texto registrado', fail=False):
        self.counter += 1
        payload = self.key | {'request_id': f'q-{self.counter}', 'text': str(self.counter)}
        async def execute(_payload, _history):
            if fail: raise ValueError('technical failure')
            return {'text': text, 'status': 'answered', 'citations': []}
        await self.sessions.submit(payload, execute)
        return payload['request_id']

    def speech(self, response, operation='speech-1', **extra):
        return self.key | {'response_request_id': response, 'request_id': operation, **extra}

    async def test_retention_survives_failed_and_cancelled_idempotency_entries(self):
        first = await self.answer()
        for _ in range(40):
            with self.assertRaises(ValueError): await self.answer(fail=True)
        for i in range(35):
            job=self.sessions.submit(self.key | {'request_id':f'cancel-{i}','text':'test'},
                                     lambda *_: asyncio.sleep(30))
            await asyncio.sleep(0)
            result=self.sessions.command(self.key | {'command':'stop_response','request_id':f'cancel-{i}','command_id':f'stop-{i}'})
            self.key.update(generation_epoch=result['generation_epoch'])
            with self.assertRaises(KioskError): await job
        self.assertEqual(self.sessions.speech_response(self.speech(first))['response']['text'], 'Texto registrado')
        with self.assertRaises(KioskError):
            self.sessions.submit(self.key | {'request_id':first,'text':'different'}, lambda *_: None)
        for _ in range(32): await self.answer()
        self.assertEqual(len(self.sessions.session.completed),32)
        self.assertEqual(len(self.sessions.session.history),2)
        with self.assertRaises(KioskError): self.sessions.speech_response(self.speech(first))

    async def test_reading_does_not_change_context_and_late_finish_cannot_stop_next(self):
        first = await self.answer('Primera')
        second = await self.answer('Segunda')
        history = self.sessions.session.history.copy()
        async def synth(text): return text.encode(), .1
        a=self.speech(first)
        self.assertEqual(await self.sessions.start_speech(a,synth),b'Primera')
        self.sessions.finish_speech(a)
        b=self.speech(first,'speech-2')
        await self.sessions.start_speech(b,synth)
        self.sessions.finish_speech(a)
        self.assertEqual(self.sessions.session.active.request_id,'speech-2')
        result=self.sessions.command(self.key | {'command':'stop_response','request_id':'speech-2','command_id':'stop'})
        self.assertEqual(result['generation_epoch'],self.key['generation_epoch'])
        self.assertEqual(self.sessions.session.history,history)
        self.assertEqual(self.sessions.session.latest_completed,second)
        with self.assertRaises(KioskError): await self.sessions.start_speech(b,synth)
        with self.assertRaises(KioskError): self.sessions.speech_response(self.speech(first)|{'session_id':'other'})
        with self.assertRaises(KioskError): self.sessions.speech_response(self.speech(first)|{'generation_epoch':999})
        with self.assertRaises(KioskError): self.sessions.speech_response(self.key|{'request_id':first})
        self.sessions.command(self.key|{'command':'new_query','command_id':'new'})
        self.assertEqual(len(self.sessions.session.completed),0)
        with self.assertRaises(KioskError): self.sessions.speech_response(a)

    async def test_stop_during_synthesis_cancels_without_removing_answer(self):
        first=await self.answer()
        started=asyncio.Event()
        async def synth(_text):
            started.set();await asyncio.Event().wait()
        job=self.sessions.start_speech(self.speech(first),synth)
        await started.wait()
        self.sessions.finish_speech(self.speech(first))
        with self.assertRaises(KioskError): await job
        self.assertIsNone(self.sessions.session.active)
        self.assertIn(first,self.sessions.session.completed)


class RetainedHttpTests(unittest.IsolatedAsyncioTestCase):
    async def test_segments_sources_validation_and_engine_failure(self):
        class Voice:
            tts_available=True
            spoken=[]
            fail=False
            async def synthesize(self,text):
                if self.fail: raise VoiceUnavailable('technical')
                self.spoken.append(text)
                return technical_wave()
        voice=Voice()
        with TemporaryDirectory() as directory:
            store=catalogue(Path(directory))
            with mock_embeddings(store):
                async with TestClient(TestServer(server.create_app(Config(pdf_rag_root=str(store.root)),model=Model(),voice=voice))) as client:
                    session=await (await client.post('/api/sessions',json={'schema_version':'1.0.0','kiosk_id':'upv-kiosk-local'})).json()
                    key={k:session[k] for k in ['schema_version','kiosk_id','session_id','generation_epoch']}
                    long='Texto largo.\n\n' * 430
                    query=await client.post('/api/query',json=key|{'request_id':'q','text':'catálogo'})
                    self.assertEqual(query.status,200)
                    async def long_answer(_self, _text, _history):
                        return 'needs_clarification', long, []
                    with patch.object(server.Conversation, 'answer', long_answer):
                        result=await client.post('/api/query',json=key|{'request_id':'long','text':'texto extenso'})
                        self.assertEqual(result.status,200)
                        registered=(await result.json())['text']
                    count=1
                    index=0
                    start=len(voice.spoken)
                    while index<count:
                        segment=key|{'request_id':f'part-{index}','response_request_id':'long','segment_index':index}
                        result=await client.post('/api/voice/speak',json=segment)
                        self.assertEqual(result.status,200,await result.text() if result.status!=200 else '')
                        count=int(result.headers['X-Kiosk-Speech-Segments'])
                        await client.post('/api/voice/finish',json=segment)
                        index+=1
                    self.assertGreater(len(registered),4000)
                    self.assertEqual(''.join(voice.spoken[start:]),registered)
                    self.assertTrue(all(len(t)<=4000 for t in voice.spoken[start:]))
                    # A second answer makes q historical; no selector invocation is allowed during replay.
                    await client.post('/api/query',json=key|{'request_id':'q2','text':'catálogo'})
                    op=key|{'request_id':'a','response_request_id':'q','segment_index':0}
                    with patch.object(server.Conversation,'eligible',return_value=False):
                        self.assertEqual((await client.post('/api/voice/speak',json=op)).status,503)
                    for bad in [op|{'text':'arbitrary'},op|{'segment_index':-1},op|{'response_request_id':'missing'},op|{'session_id':'other'},op|{'generation_epoch':99}]:
                        self.assertGreaterEqual((await client.post('/api/voice/speak',json=bad)).status,400)
                    with patch.object(server.Conversation,'eligible',side_effect=[True,False]):
                        self.assertEqual((await client.post('/api/voice/speak',json=op)).status,503)
                    voice.fail=True
                    self.assertEqual((await client.post('/api/voice/speak',json=op|{'request_id':'failure'})).status,503)
                    voice.fail=False
                    good=await client.post('/api/voice/speak',json=op|{'request_id':'good'})
                    self.assertEqual(good.status,200)
                    await client.post('/api/voice/finish',json=op|{'request_id':'good'})
                    self.assertEqual((await client.post('/api/query',json=key|{'request_id':'next','text':'catálogo'})).status,200)
