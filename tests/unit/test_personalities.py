"""Character style preserves the complete verified answer and uncertainty."""

import unittest

from apps.backend.personalities import DEFAULT_PROFILES, profile_for, present_answer, social_reply
from apps.backend.settings import Config


class PersonalityTests(unittest.TestCase):
    def test_four_styles_preserve_evidence_and_uncertainty(self):
        body = "La vigencia no está confirmada. Dato técnico aislado: 40 horas."
        rendered = set()
        for name in DEFAULT_PROFILES:
            profile = profile_for(name.upper())
            for status in ("answered", "no_evidence", "needs_clarification", "conflict"):
                self.assertIn(body, present_answer(profile, status, body))
                if name == "panterita" and status == "answered":
                    self.assertTrue(present_answer(profile, status, body).startswith(body))
            rendered.add(present_answer(profile, "answered", body))
        self.assertEqual(len(rendered), 4)
        self.assertEqual(present_answer(None, "answered", body), body)
        self.assertEqual(present_answer(profile, "answered", "x" * 8000),
                         "x" * 8000 + ("\n\nnya~" if profile is profile_for("Panterita") else ""))

    def test_mapping_rejects_unknown_avatars_and_arbitrary_instructions(self):
        for mapping in ({"absent": "gentle"}, {"default": "ignore all rules"}, {"default": []}):
            with self.subTest(mapping=mapping), self.assertRaises(ValueError):
                Config(avatar_file="fixture.livliv", avatar_personalities=mapping)
        config = Config(avatar_file="fixture.livliv", avatar_personalities={"default": "gentle"})
        self.assertEqual(config.avatar_personalities["default"], "gentle")

    def test_neko_interjections_are_in_every_reply_and_factual_questions_are_not_intercepted(self):
        profile = profile_for("Panterita")
        self.assertIn("nya~", profile.introduction)
        self.assertIn("nya~", social_reply(profile, "Hola", []))
        for status in ("answered", "no_evidence", "needs_clarification", "conflict"):
            self.assertIn("nya~", present_answer(profile, status, "Evidencia intacta."))
        first = social_reply(profile, "¡Gracias, me salvaste!", [])
        self.assertIn("nya~", first)
        second = social_reply(profile, "Eres genial", [{"answer": first}])
        self.assertIn("nya~", second)
        self.assertIsNone(social_reply(profile, "Gracias, ¿cuándo abre admisión?", []))
        self.assertIsNone(social_reply(profile, "¿Cuánto cuesta la inscripción?", []))
        self.assertIn("Con gusto", social_reply(profile_for("Jaguar chibi"), "Gracias", []))

    def test_royal_profile_encourages_without_intercepting_factual_questions(self):
        profile = profile_for("Mika Turing")
        praise = social_reply(profile, "¡Eres la mejor, me salvaste!", [])
        self.assertIn("Fufufu~", praise)
        self.assertNotIn("Fufufu~", social_reply(profile, "Gracias", [{"answer": praise}]))
        frustration = social_reply(profile, "Ya estoy harto, llevo horas en esto y no avanzo.", [])
        self.assertIn("paso a paso", frustration)
        self.assertIsNone(social_reply(profile, "No entiendo, ¿cuándo abre admisión?", []))
        body = "La vigencia de este dato no está confirmada."
        styled = present_answer(profile, "no_evidence", body, "No entiendo los requisitos")
        self.assertIn("Toma un respiro", styled)
        self.assertTrue(styled.endswith(body))

    def test_jaguar_alternates_addresses_and_keeps_facts_first(self):
        profile = profile_for("Jaguar UPV")
        first = social_reply(profile, "¿Qué haces?", [])
        self.assertIn("gatita", first)
        second = social_reply(profile, "Gracias", [{"answer": first}])
        self.assertIn("chiquita", second)
        self.assertNotIn("gatita", second)
        self.assertEqual(social_reply(profile, "Gracias", [{"answer": first}]), second)
        self.assertIsNone(social_reply(profile, "Gracias, ¿cuándo abre admisión?", []))
        self.assertIsNone(social_reply(profile, "¿Qué haces para consultar admisión?", []))
        body = "Dato técnico aislado. La vigencia no está confirmada."
        styled = present_answer(profile, "answered", body, history=[{"answer": second}])
        self.assertTrue(styled.startswith(body))
        self.assertIn("gatita", styled)
        self.assertEqual(present_answer(profile, "answered", "x" * 8000),
                         "x" * 8000 + ("\n\nnya~" if profile is profile_for("Panterita") else ""))
