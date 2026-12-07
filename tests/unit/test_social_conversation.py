"""Social routing, bounded composition."""

import asyncio
import unittest
from unittest.mock import AsyncMock, Mock

from apps.backend.conversation import Conversation
from apps.backend.personalities import compose_answer, profile_for, social_reply
from apps.backend.query_context import social_kind


class SocialRoutingTests(unittest.IsolatedAsyncioTestCase):
    async def test_complete_social_turns_never_retrieve_or_generate(self):
        knowledge = Mock()
        knowledge.retrieve = AsyncMock(side_effect=AssertionError("Social turn searched documents"))
        model = Mock()
        model.chat = AsyncMock(side_effect=AssertionError("Social turn called LLM"))
        conversation = Conversation(knowledge, model)
        for text in ("¡Hola!", "Saludos desde la UPV", "Hola, ¿cómo te llamas?",
                     "¿Quién eres?", "¿Cómo estás?", "Buenas tardes, ¿cómo estás?",
                     "Hola Panterita", "Muchas gracias", "¿Qué puedes hacer?"):
            with self.subTest(text=text):
                status, reply, citations = await conversation.answer(text, [])
                self.assertEqual(status, "needs_clarification")
                self.assertTrue(reply)
                self.assertEqual(citations, [])
        knowledge.retrieve.assert_not_called()
        model.chat.assert_not_called()

    def test_identity_uses_selected_character_without_reading_a_source(self):
        for name in ("Jaguar chibi", "Jaguar UPV", "Mika Turing", "Panterita"):
            reply = social_reply(profile_for(name), "¿Cómo te llamas?", [], name=name)
            self.assertIn(name, reply)

    async def test_factual_or_mixed_turn_still_searches(self):
        knowledge = Mock()
        knowledge.retrieve = AsyncMock(return_value=([], 1))
        conversation = Conversation(knowledge, Mock())
        for text in ("Hola, ¿cuánto cuesta el examen de admisión de 2026?", "Saludos desde la UPV, ¿dónde está la biblioteca?",
                     "¿Cómo te llamas y dónde está Servicios Escolares?"):
            with self.subTest(text=text):
                self.assertIsNone(social_kind(text))
                await conversation.answer(text, [])
        self.assertEqual(knowledge.retrieve.await_count, 3)

    async def test_no_catalogue_is_needed_for_social_conversation(self):
        conversation = Conversation(Mock(), None)
        self.assertTrue((await conversation.answer("Saludos desde la UPV", []))[1])


class CompositionTests(unittest.IsolatedAsyncioTestCase):
    async def test_joint_master_and_doctorate_remain_in_natural_fallback(self):
        from apps.backend.grounded_writer import academic_words, profile_complete
        row = 'Docente: Dr. Persona Sintética | Formación publicada: Ing. en Computación; M. y Dr. en Ciencias Computacionales | Correo institucional: docente@example.org'
        result = await compose_answer(None, 'answered', row)
        self.assertIn('ingeniería en Computación', result)
        self.assertIn('maestría y doctorado en Ciencias Computacionales', result)
        self.assertNotIn('Formación publicada:', result)
        self.assertNotIn('figura como', result)
        self.assertIn('maestria', academic_words('M. y Dr. en Ciencias Computacionales'))
        self.assertFalse(profile_complete('¿Quién es Persona Sintética?', row, 'Tiene doctorado en Ciencias Computacionales e ingeniería en Computación.'))
    async def test_offer_cannot_drop_a_programme_even_if_reviewer_would_accept(self):
        body = '• Ingeniería Mecatrónica\n• Doctorado en Ciencias de Prueba'
        class Editor:
            async def rewrite(self, messages, schema):
                return {'paragraphs': [{'text': 'La oferta incluye Ingeniería Mecatrónica.', 'evidence_ids': [1]}]}
            async def verify(self, messages, schema):
                raise AssertionError('Missing programme must be caught before review')
        self.assertEqual(await compose_answer(None, 'answered', body, '¿Qué carreras ofrece?', model=Editor()), body)
    async def test_registered_period_can_contextualize_cost_but_question_cannot(self):
        class Editor:
            async def rewrite(self, messages, schema):
                return {"paragraphs": [{"text": "En 2026 el examen cuesta $750.00.", "evidence_ids": [1]}]}
            async def verify(self, messages, schema):
                return {"supported": True, "complete": True}
        body = "Examen: $750.00"
        self.assertEqual(await compose_answer(None, 'answered', body, '¿Costo en 2026?', model=Editor()), body)
        result = await compose_answer(None, 'answered', body, '¿Costo en 2026?', model=Editor(),
                                      source_context=[{'title': 'Admisión', 'period': '2026'}])
        self.assertIn('En 2026', result)

    async def test_teacher_identity_retains_published_qualifications(self):
        body = 'Docente: Dr. Alicia Vector Sintética | Formación publicada: Lic. en Informática; M. en Ingeniería; Dr. en Ciencias Computacionales'
        class Editor:
            async def rewrite(self, messages, schema):
                return {"paragraphs": [{"text": "La Dra. Alicia Vector Sintética es docente.", "evidence_ids": [1]}]}
            async def verify(self, messages, schema):
                raise AssertionError('Incomplete profile must fail before review')
        result = await compose_answer(None, 'answered', body, '¿Quién es Alicia Vector Sintética?', model=Editor())
        self.assertIn('Informática', result)
        self.assertIn('Ciencias Computacionales', result)

    def test_academic_expansions_preserve_guard_against_new_names(self):
        from apps.backend.grounded_writer import protected_values_match
        source = 'Lic. en Informática; M. en Ingeniería; Dr. en Ciencias Computacionales'
        self.assertTrue(protected_values_match('Ha obtenido Licenciatura en Informática, Maestría en Ingeniería y Doctorado en Ciencias Computacionales.', source))
        self.assertFalse(protected_values_match('Ha obtenido Doctorado en la Universidad Inventada.', source))
        self.assertFalse(protected_values_match('El examen cuesta 750.00 dólares americanos.', 'Examen: $750.00 MXN'))
        self.assertTrue(protected_values_match('El examen cuesta 750.00 pesos.', 'Examen: $750.00 MXN'))
        self.assertTrue(protected_values_match('Su formación incluye Máster en Ingeniería.', source))
        self.assertTrue(protected_values_match('Es docente en la Universidad Politécnica de Victoria. Su formación incluye Ingeniería.',
                                              'Universidad Politécnica de Victoria. Formación: Ingeniería'))

    async def test_fallback_has_no_forced_opening_or_closing(self):
        body = "El curso dura 41 horas."
        for name in ("Jaguar chibi", "Jaguar UPV", "Mika Turing", "Panterita"):
            self.assertEqual(await compose_answer(profile_for(name), "answered", body), body)

    async def test_verified_natural_paragraph_and_field_fallback(self):
        class Editor:
            async def rewrite(self, messages, schema):
                return {"paragraphs": [{"text": "El registro cuesta $432.00 MXN.", "evidence_ids": [1]}]}
            async def verify(self, messages, schema):
                return {"supported": True, "complete": True}
        result = await compose_answer(None, "answered", "Costo del registro: $432.00 MXN.", model=Editor())
        self.assertEqual(result, "El registro cuesta $432.00 MXN.")
        row = "Docente: Dra. Persona Sintética | Correo institucional: docente@example.org | Formación publicada: Doctorado en Ciencias"
        result = await compose_answer(None, "answered", row)
        self.assertNotIn("|", result)
        self.assertIn("La Dra. Persona Sintética es docente", result)
        self.assertIn("docente@example.org", result)
        record = "Doctorado, Ciencias de Prueba, Centro Nacional de Prueba (Ciudad, MX), 2011-01-24 to 2015-07-09"
        readable = await compose_answer(None, 'answered', record)
        self.assertIn('El doctorado en Ciencias de Prueba aparece registrado en el Centro Nacional de Prueba', readable)
        self.assertIn('2015-07-09', readable)

    async def test_bad_facts_citations_and_reviewer_cannot_override_rules(self):
        body = "El registro cuesta $432.00 MXN. Solo para nuevo ingreso."
        for draft, ids, supported in (("Cuesta $9999.", [1], True),
                                      ("El registro cuesta $432.00 MXN.", [1], True),
                                      (body, [2], True), (body, [1], False)):
            class Editor:
                async def rewrite(self, messages, schema):
                    return {"paragraphs": [{"text": draft, "evidence_ids": ids}]}
                async def verify(self, messages, schema):
                    return {"supported": supported, "complete": True}
            self.assertEqual(await compose_answer(None, "answered", body, model=Editor()), body)

    async def test_directory_fallback_reads_naturally_and_preserves_fields(self):
        body = ("Área: Rectoría | Asuntos que atiende: Dirección general institucional | "
                "Responsable / Horario: Mtra. Alicia Vector Sintética (Rectora) | "
                "Contacto público: rectoria@example.org | Atención: Solo con cita")
        result = await compose_answer(None, "answered", body)
        self.assertIn("Mtra. Alicia Vector Sintética (Rectora) figura como responsable de Rectoría", result)
        self.assertIn("Dirección general institucional", result)
        self.assertIn("rectoria@example.org", result)
        self.assertIn("Atención: Solo con cita", result)
        self.assertNotIn("Responsable / Horario:", result)
        self.assertNotIn("|", result)

    async def test_acronym_expansion_and_evidence_labels_still_fail_closed(self):
        body = "El registro de la UPV cuesta $432.00 MXN."
        for draft in ("El registro de la Universidad Pedagógica Metropolitana cuesta $432.00 MXN.",
                      body + " evidencia_id: 1"):
            class Editor:
                async def rewrite(self, messages, schema):
                    return {"paragraphs": [{"text": draft, "evidence_ids": [1]}]}
                async def verify(self, messages, schema):
                    raise AssertionError("Unsupported institution or number must fail before review")
            self.assertEqual(await compose_answer(None, "answered", body, model=Editor()), body)

    async def test_slow_writer_falls_back_and_cancellation_propagates(self):
        started = asyncio.Event()
        class Editor:
            async def rewrite(self, messages, schema):
                started.set()
                await asyncio.Event().wait()
            async def verify(self, messages, schema):
                raise AssertionError("No completed draft")
        body = "El curso dura 41 horas."
        self.assertEqual(await compose_answer(None, "answered", body, model=Editor(), budget_seconds=.01), body)
        started.clear()
        task = asyncio.create_task(compose_answer(None, "answered", body, model=Editor()))
        await asyncio.wait_for(started.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task

    async def test_invented_person_and_contact_are_rejected_before_a_lying_reviewer(self):
        body = "Dra. Alicia Vector Sintética cursó su doctorado en la Universidad de Prueba. Correo: alicia@example.org"
        for draft in (body.replace("Alicia", "Beatriz"), body.replace("alicia@example.org", "nuevo@example.org")):
            class Editor:
                async def rewrite(self, messages, schema):
                    return {"paragraphs": [{"text": draft, "evidence_ids": [1]}]}
                async def verify(self, messages, schema):
                    raise AssertionError("The deterministic check must reject first")
            self.assertEqual(await compose_answer(None, "answered", body, model=Editor()), body)
