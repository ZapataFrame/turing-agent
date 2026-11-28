"""Programme abbreviations apply to every PDF question, not only academic facts."""
import unittest
from unittest.mock import AsyncMock, Mock
from apps.backend.academic_queries import ABBREVIATIONS, expand_programme_abbreviations
from apps.backend.conversation import Conversation
from apps.backend.query_context import resolve_followup


class ProgrammeAbbreviationTests(unittest.IsolatedAsyncioTestCase):
    async def test_general_questions_reach_retrieval_with_full_name(self):
        for alias, name in ABBREVIATIONS.items():
            for template in ['¿Qué profesores tiene {}?', '¿Qué requisitos piden para ingresar a {}?',
                             '¿Dónde está la dirección de {}?', '¿Qué becas hay para {}?']:
                with self.subTest(alias=alias, template=template):
                    knowledge = Mock()
                    knowledge.retrieve = AsyncMock(return_value=([], 1))
                    conversation = Conversation(None, Mock(), pdf_knowledge=knowledge)
                    result = await conversation.answer(template.format(alias.upper()), [])
                    self.assertEqual(result[0], 'no_evidence')
                    self.assertEqual(knowledge.retrieve.await_args.args[0], template.format(name))

    def test_articles_pronouns_and_larger_words_are_preserved(self):
        for text in ['¿Y para ti?', '¿Dónde está la biblioteca?', '¿Qué significa estima?',
                     '¿Qué es la última convocatoria?']:
            self.assertEqual(expand_programme_abbreviations(text), text)
        self.assertEqual(expand_programme_abbreviations('¿Quién dirige la carrera de LA?'),
                         '¿Quién dirige la carrera de Licenciatura en Administración?')

    def test_mixed_case_punctuation_and_multiple_programmes(self):
        text = expand_programme_abbreviations('¿Requisitos para ItI, IMA e ISA?')
        self.assertNotIn('ItI', text)
        self.assertIn('Manufactura Avanzada', text)
        self.assertIn('Sistemas Automotrices', text)
        self.assertEqual(expand_programme_abbreviations(text), text)
        self.assertIn('Mecatrónica', resolve_followup('¿Quién dirige IM?', []))
