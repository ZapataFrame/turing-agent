"""Academic answers must follow active PDF rows, their programme and conversation topic."""
import unittest
from unittest.mock import AsyncMock, Mock
from apps.backend.academic_queries import academic_answer, clean_table_line
from apps.backend.conversation import Conversation, reader_passages
from apps.backend.query_context import resolve_followup
from tests.unit import test_pdf_knowledge as fixtures


class AcademicQueriesTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        fixtures.PdfKnowledgeTests.setUp(self)
        self.publish = lambda *a, **kw: fixtures.PdfKnowledgeTests.publish(self, *a, **kw)
        self.publish('mechanics', 'Ingeniería Mecatrónica',
                     'Campo: Duración | Información del programa: 9 cuatrimestres')
        self.publish('ti', 'Ingeniería en Tecnologías de la Información e Innovación Digital',
                     'Campo: Duración | Información del programa: 8 cuatrimestres')
        self.publish('plan', 'Plan de Estudios: Ingeniería Mecatrónica (2024)', [
            'Asignatura / Componente: Primer cuatrimestre - Subtotal: 525 horas',
            'Asignatura / Componente: Inglés I | Horas totales: 75 h',
            'Asignatura / Componente: Matemáticas I | Horas totales: 75 h',
            'Asignatura / Componente: Segundo cuatrimestre - Subtotal: 525 horas',
            'Asignatura / Componente: Inglés II | Horas totales: 75 h',
            'Asignatura / Componente: Sexto cuatrimestre (Estadía TSU) - Subtotal: 600 horas',
            'Asignatura / Componente: Estadía TSU | Horas totales: 600 h',
            'Asignatura / Componente: Décimo cuatrimestre (Estadía) - Subtotal: 600 horas',
            'Asignatura / Componente: Estadía profesional | Horas totales: 600 h',
        ])
        self.publish('other-plan', 'Plan de Estudios: Ingeniería en Sistemas Automotrices', [
            'Asignatura / Componente: Primer cuatrimestre - Subtotal: 525 horas',
            'Asignatura / Componente: Materia de otra carrera | Horas totales: 75 h',
        ])
        self.model = Mock()
        self.model.chat = AsyncMock(side_effect=AssertionError('Explicit PDF facts must not be guessed'))
        self.conversation = Conversation(None, self.model, pdf_knowledge=self.knowledge)

    async def test_duration_subjects_and_placements_keep_programme(self):
        history = []
        questions = ['¿Cuánto dura Ingeniería Mecatrónica?',
                     '¿Y qué materias lleva en primer cuatrimestre?',
                     '1. ¿En qué cuatrimestre hace la estadía?']
        for q, expected in zip(questions, ['9 cuatrimestres', 'Matemáticas I', '6 y 10']):
            status, text, citations = await self.conversation.answer(q, history)
            self.assertEqual(status, 'answered')
            self.assertIn(expected, text)
            self.assertNotIn('Inglés II', text)
            self.assertNotIn('otra carrera', text)
            self.assertNotIn('Subtotal', text)
            self.assertTrue(citations)
            self.assertTrue(all(c['fragment_id'].startswith('fragment-pdf-') for c in citations))
            history.append({'question': resolve_followup(q, history), 'status': status, 'answer': text})
        status, text, _ = await self.conversation.answer('cuantos cuatrimestres son en ITI', history)
        self.assertEqual(status, 'answered')
        self.assertIn('8 cuatrimestres', text)

    async def test_no_career_asks_for_clarification(self):
        result = await self.conversation.answer('¿En qué cuatrimestre hace la estadía?', [])
        self.assertEqual(result[0], 'needs_clarification')
        self.assertEqual(result[2], [])

    async def test_failed_answer_preserves_explicit_topic_but_unrelated_turn_does_not(self):
        history = [{'question': '¿Cuánto dura Ingeniería Mecatrónica?', 'status': 'no_evidence'}]
        result = await self.conversation.answer('¿Y qué materias lleva en primer cuatrimestre?', history)
        self.assertEqual(result[0], 'answered')
        history.append({'question': '¿Dónde está la biblioteca?', 'status': 'answered', 'answer': 'Biblioteca'})
        result = await self.conversation.answer('¿Y qué materias lleva en primer cuatrimestre?', history)
        self.assertEqual(result[0], 'needs_clarification')

    async def test_retired_programme_no_longer_answers_duration(self):
        store = self.knowledge.store
        rows = store.document_passages(lambda m: m['title'] == 'Ingeniería Mecatrónica')['hits']
        vid = rows[0]['version_id']
        store.retire(vid, 'Test', 'Remove fixture', store.detail(vid)['fingerprint'])
        result = await self.conversation.answer('¿Cuánto dura Ingeniería Mecatrónica?', [])
        self.assertEqual(result[0], 'no_evidence')

    def test_duplicate_merged_cells_are_collapsed(self):
        row = 'Asignatura: Sexto cuatrimestre | Horas: Sexto cuatrimestre | Créditos: Sexto cuatrimestre'
        self.assertEqual(clean_table_line(row), 'Sexto cuatrimestre')
        doc = {'document_id': 'plan', 'content': row + '\n' + row}
        self.assertEqual(reader_passages([('row', doc)], 'estadía', None), [('row', 'Sexto cuatrimestre')])
