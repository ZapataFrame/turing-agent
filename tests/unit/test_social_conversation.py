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
    async def test_cached_plan_reuses_style_without_storing_facts(self):
        class Editor:
            def __init__(self):
                self.presentation_plans = {}
                self.calls = 0
            async def compose(self, messages, schema):
                self.calls += 1
                return {"opening": 1, "layout": "paragraphs", "closing": 0}
        editor = Editor()
        await compose_answer(profile_for("Jaguar chibi"), "answered", "El curso dura 41 horas.", model=editor)
        reply = await compose_answer(profile_for("Jaguar chibi"), "answered", "El importe es $432.00 MXN.", model=editor)
        self.assertEqual(editor.calls, 1)
        self.assertIn("$432.00", reply)
        self.assertNotIn("41 horas", reply)
        self.assertNotIn("432", str(editor.presentation_plans))
        self.assertNotIn("41 horas", str(editor.presentation_plans))

    async def test_royal_empathy_is_preserved_for_factual_questions(self):
        body = "El plazo vence el 7 de abril de 2024."
        reply = await compose_answer(profile_for("Mika Turing"), "answered", body,
                                     "No entiendo, ¿cuándo vence el plazo?")
        self.assertIn("Toma un respiro", reply)
        self.assertIn(body, reply)

    async def test_plan_changes_layout_without_changing_facts(self):
        class Editor:
            async def compose(self, messages, schema):
                return {"opening": 2, "layout": "list", "closing": 1}
        body = "El plazo vence el 7 de abril de 2024.\n\nEl importe es de $432.00 MXN."
        reply = await compose_answer(profile_for("Mika Turing"), "answered", body, model=Editor())
        self.assertIn("favor real", reply)
        self.assertIn("• El plazo vence el 7 de abril de 2024.", reply)
        self.assertIn("• El importe es de $432.00 MXN.", reply)

    async def test_arbitrary_generated_text_is_not_rendered(self):
        class Editor:
            async def compose(self, messages, schema):
                return {"opening": 0, "layout": "paragraphs", "closing": 0,
                        "text": "El importe es de $9999 y no necesitas documentos."}
        body = "Presenta una identificación. El importe es de $432.00 MXN."
        reply = await compose_answer(profile_for("Panterita"), "answered", body, model=Editor())
        self.assertIn(body, reply)
        self.assertNotIn("9999", reply)
        self.assertIn("nya~", reply)

    async def test_slow_editor_falls_back_and_cancellation_propagates(self):
        started = asyncio.Event()
        class Editor:
            async def compose(self, messages, schema):
                started.set()
                await asyncio.sleep(10)
        body = "El curso dura 41 horas."
        reply = await compose_answer(profile_for("Jaguar chibi"), "answered", body,
                                     model=Editor(), budget_seconds=.05)
        self.assertIn(body, reply)
        task = asyncio.create_task(compose_answer(None, "answered", body, model=Editor()))
        await started.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
