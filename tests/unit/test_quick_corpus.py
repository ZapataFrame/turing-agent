"""Quick questions other than the general campus location require active PDF evidence."""
import unittest
from unittest.mock import AsyncMock, Mock
from apps.backend.conversation import Conversation

QUESTIONS = [
    '¿Qué carreras aparecen en la oferta educativa de la UPV?',
    '¿Cuál es el proceso de admisión para nuevo ingreso?',
    'Menciona 3 profesores de la UPV', '¿Para qué sirve Eclass?',
    '¿Qué puedo consultar en SIISU?',
]


class QuickCorpusTests(unittest.IsolatedAsyncioTestCase):
    async def test_empty_catalog_does_not_fall_back_to_prepared_web_answers(self):
        for question in QUESTIONS:
            with self.subTest(question=question):
                knowledge = Mock()
                knowledge.retrieve = AsyncMock(return_value=([], 1))
                model = Mock()
                conversation = Conversation(knowledge, model)
                status, text, sources = await conversation.answer(question, [])
                self.assertEqual(status, 'no_evidence')
                self.assertEqual(sources, [])
                knowledge.retrieve.assert_awaited_once()
                model.chat.assert_not_called()

    async def test_quick_reply_uses_retrieved_content_and_preserves_origin(self):
        knowledge = Mock()
        knowledge.eligible.return_value = True
        model = Mock()
        model.chat = AsyncMock(return_value={'status': 'answered', 'picks': [1]})
        conversation = Conversation(knowledge, model)
        document = {
            "document_id": "fixture-eclass", "version": "1", "title": "Eclass",
            "content": "Eclass permite consultar las actividades del curso de Prueba.",
            "source_type": "synthetic_demo", "source_url": "https://example.invalid/eclass.pdf",
            "publisher": "Prueba", "retrieved_at": "2026-11-30T12:00:00Z", "published_at": None,
            "provenance": {"source_location": "PDF, página 1"},
            "validity": {"status": "unknown", "applicable_period": None},
        }
        knowledge.retrieve = AsyncMock(return_value=([('fragment-pdf-10-25', document)], 1))
        status, text, sources = await conversation.answer('¿Para qué sirve Eclass?', [])
        self.assertEqual(status, 'answered')
        self.assertIn('actividades del curso de Prueba', text)
        self.assertEqual(sources[0]['source_type'], 'synthetic_demo')
        self.assertEqual(sources[0]['fragment_id'], 'fragment-pdf-10-25')
        model.chat.assert_awaited_once()
