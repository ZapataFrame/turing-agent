"""Regression cases for grounded retrieval through the operational PDF adapter."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from apps.backend.conversation import READER_CHARS, READER_SEGMENTS, reader_passages
from apps.backend.answer_facts import admission_facts
from apps.backend.pdf_knowledge import PdfKnowledge, RetrievalUnavailable, asks_for_offer, offer_programs
from ingestion.pdf_rag_ingest import OllamaEmbedder, RECIPE


MODEL = {"name": "test-embedding", "digest": "d" * 64, "dimension": 2}


class PdfKnowledgeTests(unittest.TestCase):
    def test_partial_subject_name_asks_for_specific_published_course(self):
        self.publish('plan', 'Plan de Estudios: Ingeniería Mecatrónica',
                     'Asignatura / Componente: Programación estructurada | Créditos: 4.5\n'
                     'Asignatura / Componente: Programación orientada a objetos | Créditos: 6.0')
        matches, _ = self.knowledge._retrieve('¿Cuántos créditos tiene Programación en la UPV?', 5, set(), False)
        self.assertIn('clarification_message', matches[0][1])
        self.assertIn('Programación estructurada', matches[0][1]['clarification_message'])

    def test_programme_overview_retrieves_explanation_instead_of_internships(self):
        self.publish('overview', 'Ingeniería Mecatrónica', ['Referencias documentales UPV.',
                     'El egresado es un profesional competente para integrar mecánica y electrónica.'])
        self.publish('curriculum', 'Plan de Estudios: Ingeniería Mecatrónica (2024)',
                     'Asignatura / Componente: Estadía | Créditos: 37.50')
        matches, _ = self.knowledge._retrieve('Explícame en qué consiste Ingeniería Mecatrónica en la UPV', 5, set(), False)
        self.assertTrue(matches)
        self.assertTrue(all('profesional' in doc['content'] for _,doc in matches))
        from apps.backend.conversation import citation
        context = self.knowledge.composition_context([citation(*matches[0])])
        self.assertEqual(context[0]['title'], 'Ingeniería Mecatrónica')

    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.knowledge = PdfKnowledge(self.root / "catalog", "http://127.0.0.1:11434")

    def publish(self, source, title, text, *, year=None, vector=(1, 0)):
        store = self.knowledge.store
        original = self.root / f"{source}.pdf"
        original.write_bytes(f"%PDF-1.7\nSynthetic document {source}".encode())
        item = store.add_pdf(store.create_batch(), original, {
            "title": title, "publisher": "Universidad de prueba",
            "source_type": "official_public", "source_url": f"https://example.org/{source}.pdf",
            "retrieved_at": "2026-11-22T15:00:00Z", "period": year, "validity": "unknown",
        })
        job = store.claim()
        pages = [text] if isinstance(text, str) else text
        store.finish(job["id"], [
            {"page_start": page, "page_end": page, "section": "Prueba", "text": body,
             "search_text": f"{title} | {year} | {body}", "vector": vector}
            for page, body in enumerate(pages, start=1)
        ], MODEL, page_count=len(pages))
        version_id = item["version_id"]
        store.approve(version_id, "Prueba", "Documento sintético", store.detail(version_id)["fingerprint"])

    def test_program_listing_uses_degree_rows_and_period(self):
        self.publish("beca", "Convocatoria de becas", "Información sobre carreras técnicas y tecnológicas.")
        self.publish("older", "Convocatoria para nuevo ingreso 2025",
                     "Programas educativos:\nIngeniería de Prueba\nLicenciatura en Simulaciones", year="2025")
        self.publish("recent", "Convocatoria de ingreso 2026",
                     "Programas educativos:\nIngeniería en Datos\nLicenciatura en Contabilidad", year="2026")
        with patch("apps.backend.pdf_knowledge.OllamaEmbedder") as embedding:
            for question in ("Informacion de las carreras de la UPV",
                             "¿Qué carreras aparecen en la oferta educativa de la UPV?"):
                matches, _ = self.knowledge._retrieve(question, 5, set(), False)
                self.assertEqual([doc["validity"]["applicable_period"] for _, doc in matches], ["2026"])
            matches, _ = self.knowledge._retrieve("¿Qué carreras aparecen en la oferta de 2025?", 5,
                                                  {"2025"}, False)
            self.assertEqual([doc["validity"]["applicable_period"] for _, doc in matches], ["2025"])
            question = "¿Qué carreras incluye la convocatoria de ingreso 2026?"
            self.assertTrue(asks_for_offer(question))
            self.assertFalse(asks_for_offer("¿Dónde encuentro la convocatoria de ingreso 2026?"))
            matches, _ = self.knowledge._retrieve(question, 5, {"2026"}, False)
            self.assertEqual(offer_programs(matches[0][1]["content"]),
                             ["Ingeniería en Datos", "Licenciatura en Contabilidad"])
            embedding.assert_not_called()

    def test_faculty_list_skips_tutorials(self):
        self.publish("manual", "Videotutoriales de Eclass | Profesores",
                     "Enlace a videotutoriales para profesores de la UPV.")
        with patch("apps.backend.pdf_knowledge.OllamaEmbedder") as embedding:
            matches, _ = self.knowledge._retrieve("Menciona 3 profesores de la UPV", 5, set(), False)
            self.assertEqual(matches, [])
            embedding.assert_not_called()

    def test_institutional_statement_requires_content_not_a_heading_or_anthem(self):
        self.publish("identity", "Identidad Institucional", [
            "Misión, Visión y Valores Institucionales\nMisión: Formar especialistas en simulación con responsabilidad social.\nVisión: Ser una institución reconocida por la calidad de sus proyectos.",
            "Letra institucional publicada por la UPV: Himno de las universidades.",
        ])
        self.publish("programme", "Ingeniería Mecatrónica", "Misión: Formar profesionales de Mecatrónica.")
        with patch("apps.backend.pdf_knowledge.OllamaEmbedder") as embedding:
            matches, _ = self.knowledge._retrieve("Explícame la misión de la UPV", 5, set(), False)
            embedding.assert_not_called()
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0][1]["content"], "Misión: Formar especialistas en simulación con responsabilidad social.")

    def test_registration_year_uses_explicit_pdf_row_before_semantic_ranking(self):
        self.publish("admission", "Convocatorias de admisión", [
            "Etapa: Solicitud de examen de ad- misión (registro) | Fecha: 4 de marzo al 18 de abril de 2024",
            "Registro de aspirantes: del 7 de febrero al 20 de mayo de 2025.",
        ], year="2024 / 2025")
        question = "¿Cuándo abre el registro de aspirantes de admisión de 2024?"
        with patch("apps.backend.pdf_knowledge.OllamaEmbedder") as embedding:
            matches, _ = self.knowledge._retrieve(question, 5, {"2024"}, False)
            embedding.assert_not_called()
        self.assertEqual(len(matches), 1)
        self.assertTrue(matches[0][1]["source_url"].endswith("#page=1"))
        facts = admission_facts(matches, question, "2024")
        self.assertIn("4 de marzo al 18 de abril de 2024", next(iter(facts)))
        closing = admission_facts(matches, "¿Cuándo cierra el registro de admisión de 2024?", "2024")
        self.assertIn("18 de abril de 2024", next(iter(closing)))

    def test_registration_year_preserves_conflicting_calls(self):
        self.publish("first", "Admisión 2024", "Registro de aspirantes: del 3 de marzo al 16 de mayo de 2024.", year="2024")
        self.publish("second", "Otra admisión 2024", "Registro de aspirantes: del 8 de abril al 19 de junio de 2024.", year="2024")
        question = "¿Cuándo cierra el registro de admisión de 2024?"
        matches, _ = self.knowledge._retrieve(question, 5, {"2024"}, False)
        self.assertEqual(len(admission_facts(matches, question, "2024")), 2)

    def test_dated_offer_keeps_distinct_calls_and_neighbors(self):
        self.publish("regular", "Convocatoria de ingreso 2026 curso regular", [
            "Programas educativos:\nIngeniería Ejemplo Uno\nLicenciatura Ejemplo Dos",
            "Ingeniería Ejemplo Tres",
        ], year="2026")
        self.publish("alternate", "Convocatoria de ingreso 2026 modalidad alterna",
                     "Programas educativos:\nIngeniería Ejemplo Cuatro\nLicenciatura Ejemplo Cinco", year="2026")
        matches, _ = self.knowledge._retrieve("¿Qué carreras incluye la convocatoria de ingreso 2026?",
                                              5, {"2026"}, False)
        self.assertEqual(len({doc["document_id"] for _, doc in matches}), 2)
        neighbor = next(doc for _, doc in matches if "Ejemplo Tres" in doc["content"])
        self.assertTrue(neighbor["source_url"].endswith("#page=2"))

    def test_hybrid_retrieval_reports_missing_or_mismatched_embeddings(self):
        self.publish("guide", "Guía de taller Colibrí", "El taller Colibrí requiere identificación.")
        for failure in (OSError(), Mock(model=MODEL | {"digest": "0" * 64})):
            with self.subTest(failure=failure), patch("apps.backend.pdf_knowledge.OllamaEmbedder", side_effect=[failure]):
                with self.assertRaises(RetrievalUnavailable):
                    self.knowledge._retrieve("¿Qué requisitos pide el taller Colibrí?", 5, set(), False)

    def test_same_section_adds_neighbor_with_its_own_locator(self):
        self.publish("guide", "Guía de taller Colibrí", [
            "Solicitud del taller Colibrí. La lista de requisitos continúa en la página siguiente.",
            "Documento de identidad vigente y constancia institucional.",
            "Anexo general que no se incluye en la ventana.",
        ])
        embedder = Mock(model=MODEL)
        embedder.query.return_value = [1, 0]
        with patch("apps.backend.pdf_knowledge.OllamaEmbedder", return_value=embedder):
            matches, generation = self.knowledge._retrieve("¿Qué requisitos pide el taller Colibrí?",
                                                             5, set(), False)
        self.assertEqual(generation, self.knowledge.store.current_generation())
        self.assertEqual(len(matches), 2)
        self.assertTrue(matches[1][1]["source_url"].endswith("#page=2"))

    def test_generic_search_requires_topic_in_passage_text(self):
        self.publish("incorrect", "Convocatoria de certificación SOLIDWORKS y estacionamiento",
                     "La convocatoria para una beca cuesta cien unidades de prueba.")
        self.publish("correct", "Curso de dibujo asistido", "Taller de certificación SOLIDWORKS.", vector=(0, 1))
        embedder = Mock(model=MODEL)
        embedder.query.return_value = [1, 0]
        with patch("apps.backend.pdf_knowledge.OllamaEmbedder", return_value=embedder):
            matches, _ = self.knowledge._retrieve("¿Hay una convocatoria para certificación SOLIDWORKS?", 5,
                                                  set(), False)
            self.assertEqual([doc["content"] for _, doc in matches], ["Taller de certificación SOLIDWORKS."])
            matches, _ = self.knowledge._retrieve("¿Cuánto cuesta el estacionamiento?", 5, set(), False)
            self.assertEqual(matches, [])

    def test_hybrid_ranks_the_requested_email_kind_above_registration_headings(self):
        self.publish("calendar", "Registro de aspirantes 2026", [
            "Registro de aspirantes. Fecha según el calendario de la convocatoria 2026.",
            "Para registrarse como aspirante se solicita un correo electrónico personal.",
        ], year="2026")
        embedder = Mock(model=MODEL)
        embedder.query.return_value = [1, 0]
        with patch("apps.backend.pdf_knowledge.OllamaEmbedder", return_value=embedder):
            matches, _ = self.knowledge._retrieve(
                "¿Qué tipo de correo pedía el registro de aspirantes de 2026?", 1, {"2026"}, False,
            )
        _, document = matches[0]
        self.assertIn("correo electrónico personal", document["content"])
        self.assertTrue(document["source_url"].endswith("#page=2"))

    def test_admission_email_ignores_registration_of_a_reactivation(self):
        matches = [
            ("admission", {"title": "Admisión y Nuevo Ingreso", "provenance": {"source_location": "Página 3"},
                           "content": "Registrarse en la plataforma con una cuenta de correo personal."}),
            ("reactivation", {"title": "Reinscripción y Reactivación", "provenance": {"source_location": "Página 3"},
                              "content": "Esperar el registro de reactivación y la boleta al correo institucional."}),
        ]
        facts = admission_facts(matches, "¿Qué tipo de correo pedía el registro de aspirantes de 2026?", "2026")
        self.assertEqual(list(facts.values()), [matches[0]])
        self.assertIn("correo electrónico personal", next(iter(facts)))

    def test_reader_keeps_specific_fact_within_prompt_budget(self):
        procedural = "El registro de aspirantes inicia en la plataforma de la institución. " * 12
        matches = [(f"fragment-{i}", {"content": procedural}) for i in range(7)]
        matches.append(("fragment-last", {"content": "El registro solicitaba un correo electrónico personal."}))
        segments = reader_passages(matches, "¿Qué tipo de correo pedía el registro de aspirantes?", None)
        self.assertLessEqual(len(segments), READER_SEGMENTS)
        self.assertLessEqual(sum(len(sentence) for _, sentence in segments), READER_CHARS)
        self.assertTrue(any(fragment == "fragment-last" for fragment, _ in segments))

    def test_reader_keeps_document_blocks_separate(self):
        document = {"content": "Genera un comprobante de pago. 1\n1 Presenta documentación de estancia legal."}
        segments = reader_passages([("pdf", document)], "¿Qué presento para acreditar la estancia legal?", None)
        self.assertEqual(segments[1], ("pdf", "1 Presenta documentación de estancia legal."))

    def test_offer_detection_supports_formatting_instructions_and_all_academic_levels(self):
        demo_query = (
            "Puedes consultar todas las carreras, ofertas academicas de la UPV? "
            "Separalas por salto de linea, seccionado en TSUs y Carreras, menciona Doctorados si existen."
        )
        self.assertTrue(asks_for_offer(demo_query))
        self.assertTrue(asks_for_offer("¿Qué maestrías y doctorados ofrece la UPV?"))
        self.assertFalse(asks_for_offer("¿Cuánto cuesta estudiar en la UPV?"))
        self.assertFalse(asks_for_offer("¿Qué requisitos pide Ingeniería Mecatrónica?"))

        self.publish("offer", "Admisión y Nuevo Ingreso", (
            "Programas educativos:\n"
            "Ingeniería Mecatrónica (titulación intermedia: TSU en Automatización).\n"
            "Ingeniería en Tecnologías de la Información e Innovación Digital (titulación intermedia: TSU en Desarrollo de Software Multiplataforma).\n"
            "TSU en Automatización"
        ), year="2026")
        self.publish("master", "Maestría en Ingeniería", "Nombre oficial | Maestría en Ingeniería", year="2026")
        self.publish("doctorate", "Doctorado en Ciencias y Tecnologías Avanzadas",
                     "Nombre oficial | Doctorado en Ciencias y Tecnologías Avanzadas (DCTA)", year="2026")
        with patch("apps.backend.pdf_knowledge.OllamaEmbedder") as embedding:
            matches, _ = self.knowledge._retrieve(demo_query, 5, set(), False)
            embedding.assert_not_called()
        programs = [name for _, doc in matches for name in offer_programs(doc["content"])]
        self.assertTrue(any("Ingeniería en Tecnologías de la Información" in name for name in programs))
        self.assertTrue(any("TSU en Automatización" in name for name in programs))
        self.assertIn("Maestría en Ingeniería", programs)
        self.assertTrue(any("Doctorado en Ciencias y Tecnologías Avanzadas" in name for name in programs))

    def test_cached_embedder_rejects_changed_installed_digest_before_encoding(self):
        model = MODEL | {"recipe": RECIPE, "ollama_version": "test", "quantization": None}
        with patch.dict(MODEL, model):
            self.publish("guide", "Guía de taller Colibrí", "El taller Colibrí requiere identificación.")
        state = {"digest": model["digest"], "tags": 0, "embeds": 0}

        def request(_embedder, endpoint, payload=None):
            if endpoint == "/api/tags":
                state["tags"] += 1
                return {"models": [{"name": model["name"], "digest": state["digest"]}]}
            if endpoint == "/api/version":
                return {"version": "test"}
            self.assertEqual(endpoint, "/api/embed")
            state["embeds"] += 1
            return {"embeddings": [[1, 0]]}

        question = "¿Qué requisitos pide el taller Colibrí?"
        with patch.object(OllamaEmbedder, "request", request):
            self.knowledge._retrieve(question, 5, set(), False)
            state["digest"] = "0" * 64
            with self.assertRaises(RetrievalUnavailable):
                self.knowledge._retrieve(question, 5, set(), False)
            self.assertEqual(state["tags"], 2)
            self.assertEqual(state["embeds"], 1)
            self.assertIsNone(self.knowledge._embedder)
            state["digest"] = model["digest"]
            self.assertTrue(self.knowledge._retrieve(question, 5, set(), False)[0])
            self.assertEqual(state["embeds"], 2)

    def test_hybrid_reuses_embedder_instance_and_recovers_after_error(self):
        self.publish("guide", "Guía de taller Colibrí", "El taller Colibrí requiere identificación.")
        embedder = Mock(model=MODEL)
        embedder.query.return_value = [1, 0]
        with patch("apps.backend.pdf_knowledge.OllamaEmbedder", return_value=embedder) as ctor:
            self.knowledge._retrieve("¿Qué requisitos pide el taller Colibrí?", 5, set(), False)
            self.knowledge._retrieve("¿Qué requisitos pide el taller Colibrí?", 5, set(), False)
            self.assertEqual(ctor.call_count, 1)
            embedder.verify_model.assert_called_once_with()
            embedder.query.side_effect = OSError("restarted")
            with self.assertRaises(RetrievalUnavailable):
                self.knowledge._retrieve("¿Qué requisitos pide el taller Colibrí?", 5, set(), False)
            embedder.query.side_effect = None
            embedder.query.return_value = [1, 0]
            self.knowledge._retrieve("¿Qué requisitos pide el taller Colibrí?", 5, set(), False)
            self.assertEqual(ctor.call_count, 2)
