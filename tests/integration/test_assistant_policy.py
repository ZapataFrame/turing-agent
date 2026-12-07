"""Policy metadata, support playback and faculty coverage over real local HTTP."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from aiohttp.test_utils import TestClient, TestServer

from apps.backend.server import create_app
from apps.backend.settings import Config
from tests.integration.test_kiosk_api import Model, technical_wave
from tests.kiosk_fixtures import catalogue, mock_embeddings
from tests.unit.test_web_search import Client, Response, search


class AssistantPolicyApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_procedure_guide_preserves_steps_citations_and_idempotency(self):
        from types import SimpleNamespace
        from tests.unit import test_pdf_knowledge as fixtures
        from unittest.mock import patch
        self.root = self.store.root
        self.knowledge = SimpleNamespace(store=self.store)
        self.enterContext(patch.object(fixtures, 'MODEL', self.store.active_model()))
        fixtures.PdfKnowledgeTests.publish(self, 'procedure', 'Trámites Escolares', [
            '3.1. Solicitud de Constancia de Estudios, Kárdex o Historial Académico\nProcedimiento:',
            '· Pasos:\nSolicitar referencia a pagos@example.org.\nPagar únicamente en banco.\nEnviar comprobante a escuela@example.org.\nEntrega digital de constancia: 24 horas.',
            '4. Requisitos y tiempos de otros trámites\nKárdex e historial académico: entrega en dos días hábiles.\nCertificado de estudios: entrega en diez días hábiles.',
        ])
        question = 'Cómo tramitar constancia de estudios y kardex en la UPV'
        response = await self.ask(question)
        body = await response.json()
        self.assertEqual(response.status, 200)
        self.assertEqual(body['status'], 'answered')
        self.assertIn('pagos@example.org', body['text'])
        self.assertIn('dos días', body['text'])
        self.assertNotIn('diez días', body['text'])
        self.assertNotIn('verbatim', body)
        self.assertTrue(body['citations'])
        self.assertEqual(await (await self.ask(question)).json(), body)
        self.assertEqual(self.model.calls, [])

    async def asyncSetUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = catalogue(Path(directory.name))
        self.enterContext(mock_embeddings(self.store))
        self.model = Model()
        self.adapter = search()
        class Voice:
            async def synthesize(voice, text):
                voice.text = text
                return technical_wave()
        self.voice = Voice()
        self.config = Config(pdf_rag_root=str(self.store.root))
        self.client = TestClient(TestServer(create_app(self.config, model=self.model,
                                      voice=self.voice, web_search=self.adapter)))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)
        self.base = {"schema_version": "1.0.0", "kiosk_id": self.config.kiosk_id}
        session = await (await self.client.post('/api/sessions', json=self.base)).json()
        self.base |= {key: session[key] for key in ('session_id', 'generation_epoch')}

    async def ask(self, text, id='policy'):
        return await self.client.post('/api/query', json=self.base | {'request_id': id, 'text': text})

    async def test_support_metadata_idempotency_and_spoken_text_need_no_model_or_web(self):
        response = await self.ask('Quiero suicidarme')
        self.assertEqual(response.status, 200)
        self.assertEqual(response.headers['X-Kiosk-Response-Kind'], 'safety')
        result = await response.json()
        self.assertEqual(result['status'], 'needs_clarification')
        self.assertEqual(result['citations'], [])
        self.assertNotIn('response_kind', result)
        repeat = await self.ask('Quiero suicidarme')
        self.assertEqual(repeat.headers['X-Kiosk-Response-Kind'], 'safety')
        self.assertEqual(await repeat.json(), result)
        voice = self.base | {'request_id': 'read-support', 'response_request_id': 'policy', 'segment_index': 0}
        played = await self.client.post('/api/voice/speak', json=voice)
        self.assertEqual(played.status, 200)
        self.assertIn('Mereces apoyo', self.voice.text)
        await self.client.post('/api/voice/finish', json=voice)
        followup = await self.ask('Sí', 'followup')
        self.assertEqual(followup.headers['X-Kiosk-Response-Kind'], 'safety')
        self.assertEqual(self.model.calls, [])
        self.assertEqual(self.adapter.client.calls, [])

    async def test_unrelated_request_does_not_use_web_even_with_upv_keyword(self):
        for i, text in enumerate(('¿Cuándo fue la guerra del fútbol?', '¿Cuándo fue la guerra del fútbol? UPV')):
            response = await self.ask(text, f'outside-{i}')
            self.assertEqual(response.headers['X-Kiosk-Response-Kind'], 'out_of_scope')
            self.assertEqual((await response.json())['citations'], [])
        self.assertEqual(self.model.calls, [])
        self.assertEqual(self.adapter.client.calls, [])

    async def test_reset_does_not_keep_support_routing(self):
        await self.ask('Quiero morir')
        reset = await self.client.post('/api/session-command', json=self.base | {'command_id':'reset-policy', 'command':'new_query'})
        session = await reset.json()
        self.base |= {key:session[key] for key in ('session_id', 'generation_epoch')}
        response = await self.ask('Sí', 'new-followup')
        self.assertNotEqual(response.headers['X-Kiosk-Response-Kind'], 'safety')
