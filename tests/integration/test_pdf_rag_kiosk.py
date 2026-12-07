import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from aiohttp.test_utils import TestClient, TestServer

from apps.backend.server import create_app
from apps.backend.settings import Config
from ingestion.pdf_rag_store import Store
from tests.integration.test_kiosk_api import Model
from tests.kiosk_fixtures import mock_embeddings

EMBEDDING = {"name": "test-embedding", "digest": "1" * 64, "dimension": 2}


class PdfRagKioskTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.store = Store(root / "operational")
        pdf = root / "fixture.pdf"
        pdf.write_bytes(b"%PDF-1.7\nSynthetic storage fixture")
        self.version = self.store.add_pdf(self.store.create_batch(), pdf, {
            "title": "Guía técnica", "publisher": "Fixture aislada",
            "source_type": "official_public", "source_url": "https://example.invalid/fixture.pdf",
            "period": "2026", "validity": "historical", "retrieved_at": "2026-11-21T12:00:00Z",
        })["version_id"]
        job = self.store.claim()
        body = "El manual de la impresora enumera cartuchos para el ciclo 2026."
        self.store.finish(job["id"], [{
            "page_start": 2, "page_end": 2, "section": "Consumibles",
            "text": body, "search_text": body, "vector": [1, 0],
        }], EMBEDDING, page_count=2)
        self.enterContext(mock_embeddings(self.store))
        self.model = Model()
        self.config = Config(pdf_rag_root=str(self.store.root), top_k=5)
        self.client = TestClient(TestServer(create_app(self.config, model=self.model)))
        await self.client.start_server()
        self.session = None
        self.request_count = 0
        self.addAsyncCleanup(self.client.close)

    def approve(self):
        fingerprint = self.store.detail(self.version)["fingerprint"]
        self.store.approve(self.version, "Fixture técnica", "Decisión sintética de prueba.", fingerprint)

    def retire(self):
        fingerprint = self.store.detail(self.version)["fingerprint"]
        self.store.retire(self.version, "Fixture técnica", "Retirada sintética de prueba.", fingerprint)

    async def payload(self, text="¿Qué enumera el manual de la impresora en 2026?"):
        kiosk = {"schema_version": "1.0.0", "kiosk_id": self.config.kiosk_id}
        if self.session is None:
            response = await self.client.post("/api/sessions", json=kiosk)
            self.assertEqual(response.status, 201)
            self.session = await response.json()
        self.request_count += 1
        return kiosk | {k: self.session[k] for k in ("session_id", "generation_epoch")} | {
            "request_id": f"sample-{self.request_count}", "text": text,
        }

    async def ask(self, payload):
        response = await self.client.post("/api/query", json=payload)
        return response.status, await response.json()

    async def test_review_publish_cite_retire_and_block_replay(self):
        status, result = await self.ask(await self.payload())
        self.assertEqual((status, result["status"]), (200, "no_evidence"))
        self.assertEqual(self.model.calls, [])
        self.approve()
        payload = await self.payload()
        status, result = await self.ask(payload)
        self.assertEqual((status, result["status"]), (200, "answered"))
        self.assertIn("página 2", result["citations"][0]["source_location"])
        self.assertEqual(result["citations"][0]["validity"], "historical")
        self.retire()
        status, result = await self.ask(payload)
        self.assertEqual((status, result["code"]), (503, "evidence_unavailable"))
        status, result = await self.ask(await self.payload())
        self.assertEqual((status, result["status"]), (200, "no_evidence"))

    async def test_retirement_during_generation(self):
        self.approve()
        self.model.block = True
        task = asyncio.create_task(self.ask(await self.payload()))
        await asyncio.wait_for(self.model.seen.wait(), 2)
        self.retire()
        self.model.release.set()
        status, result = await task
        self.assertEqual((status, result["status"]), (200, "no_evidence"))
        self.assertEqual(result["citations"], [])

    async def test_citation_opens_only_published_local_pdf(self):
        url = f"/api/documents/{self.version}/original.pdf"
        response = await self.client.get(url)
        self.assertEqual(response.status, 404)
        self.approve()
        status, result = await self.ask(await self.payload())
        self.assertEqual(status, 200)
        source = result["citations"][0]
        self.assertEqual(source["document_url"], url + "#page=2")
        self.assertEqual(source["source_url"], "https://example.invalid/fixture.pdf#page=2")
        response = await self.client.get(url)
        self.assertEqual(response.status, 200)
        self.assertEqual(response.content_type, "application/pdf")
        self.assertEqual(await response.read(), b"%PDF-1.7\nSynthetic storage fixture")
        self.assertTrue(response.headers["Content-Disposition"].startswith("inline;"))
        self.retire()
        response = await self.client.get(url)
        self.assertEqual(response.status, 404)
        response = await self.client.get("/api/documents/999999/original.pdf")
        self.assertEqual(response.status, 404)

    async def test_social_turn_without_catalog_does_not_call_model(self):
        config = Config(pdf_rag_root=str(self.store.root.parent / "empty"))
        app = create_app(config, model=self.model)
        async with TestClient(TestServer(app)) as client:
            base = {"schema_version": "1.0.0", "kiosk_id": config.kiosk_id}
            response = await client.post("/api/sessions", json=base)
            session = await response.json()
            base |= {key: session[key] for key in ("session_id", "generation_epoch")}
            for number, question in enumerate(("Hola", "Saludos desde la UPV", "¿Cómo te llamas?")):
                response = await client.post("/api/query", json=base | {"request_id": f"social-{number}", "text": question})
                self.assertEqual(response.status, 200)
                result = await response.json()
                self.assertEqual(result["citations"], [])
                if number == 2:
                    self.assertIn("Asistente UPV", result["text"])
            self.assertEqual(self.model.calls, [])

    async def test_filters_before_selection(self):
        self.approve()
        for question in ("¿Qué cartuchos enumera para 2025?", "¿Qué cartuchos enumera hoy?",
                         "¿Qué fecha y hora asignó SIISU a mi examen personal?"):
            status, result = await self.ask(await self.payload(question))
            self.assertEqual((status, result["status"]), (200, "no_evidence"))
        self.assertEqual(self.model.calls, [])

    async def test_quick_questions_without_pdf_evidence_do_not_use_web_fallback(self):
        for question in ("¿Qué carreras aparecen en la oferta educativa de la UPV?",
                         "¿Dónde se publica el proceso de admisión?", "¿Para qué sirve Eclass?",
                         "¿Qué puedo consultar en SIISU?", "Menciona 3 profesores de la UPV"):
            with self.subTest(question=question):
                status, result = await self.ask(await self.payload(question))
                self.assertEqual((status, result["status"]), (200, "no_evidence"))
                self.assertEqual(result["citations"], [])
        self.assertEqual(self.model.calls, [])

    async def test_general_campus_address_uses_cited_reference_without_pdf_evidence(self):
        for question in ("dirección", "¿Cuál es la dirección de la UPV?",
                         "¿Dónde se encuentra la UPV?", "¿Cómo llego al campus?"):
            with self.subTest(question=question):
                code, result = await self.ask(await self.payload(question))
                self.assertEqual((code, result["status"]), (200, "answered"))
                self.assertIn("Nuevas Tecnologías 5902", result["text"])
                source, = result["citations"]
                self.assertEqual(source["document_id"], "sic-upv-location-contact")
                self.assertEqual(result["actions"][0]["citation_ids"], [source["citation_id"]])
        for question in ("¿Dónde está la biblioteca de la UPV?",
                         "¿Cuál era la dirección de la UPV en 2013?", "¿Dónde está Victoria?"):
            with self.subTest(question=question):
                code, result = await self.ask(await self.payload(question))
                expected = "needs_clarification" if question == "¿Dónde está Victoria?" else "no_evidence"
                self.assertEqual((code, result["status"]), (200, expected))
                self.assertEqual(result["citations"], [])
        self.assertEqual(self.model.calls, [])

    def publish_pages(self, name, title, chunks, sections=None):
        pdf = self.store.root / f"{name}.pdf"
        pdf.write_bytes(f"%PDF-1.7\nSynthetic document {name}".encode())
        self.store.add_pdf(self.store.create_batch(), pdf, {
            "title": title, "publisher": "Fixture aislada",
            "source_type": "official_public", "source_url": f"https://example.invalid/{name}.pdf",
            "period": "2026", "validity": "historical", "retrieved_at": "2026-11-21T12:00:00Z",
        })
        job = self.store.claim()
        published = self.store.finish(job["id"], [
            {"page_start": page, "page_end": page, "section": sections[page - 1] if sections else "", "text": passage,
             "search_text": passage, "vector": [1, 0]}
            for page, passage in enumerate(chunks, start=1)
        ], EMBEDDING, page_count=len(chunks), extraction={"status": "success", "missing_pages": []}, auto_publish=True)
        self.assertTrue(published)

    async def test_explicit_pdf_facts_are_extracted_with_page_citations(self):
        self.publish_pages("programs", "Convocatoria nuevo ingreso 2026", [
            "Programas educativos\nIngeniería Ejemplo Azul\nLicenciatura Ejemplo Verde",
            "Taller de referencia Xelux.\nCurso con duración de 18 horas para el ciclo de ejemplo.",
            "Calendario de admisión. Etapa: Publicación de Resultados | Fecha: 19 de junio de 2026.",
            "Regístrate en la plataforma con un correo electrónico personal para generar tus datos de ingreso.",
        ])
        for question, value, page in (
            ("¿Qué carreras aparecen en la convocatoria de ingreso 2026?", "Licenciatura Ejemplo Verde", 1),
            ("¿Cuánto dura el taller Xelux?", "18 horas", 2),
            ("¿En qué fecha se publicaron los resultados de admisión de 2026?", "19 de junio de 2026", 3),
            ("¿Qué tipo de correo pedía el registro de aspirantes de admisión de 2026?", "correo electrónico personal", 4),
        ):
            with self.subTest(question=question):
                status, result = await self.ask(await self.payload(question))
                self.assertEqual((status, result["status"]), (200, "answered"))
                self.assertIn(value, result["text"])
                self.assertTrue(result["citations"][0]["source_url"].endswith(f"#page={page}"))
        self.assertEqual(self.model.calls, [])

    async def test_followup_context_and_reset(self):
        self.publish_pages("calendar", "Convocatoria de ingreso 2026", [
            "Calendario de admisión. Solicitud de examen de admisión del 16 de febrero al 29 de mayo de 2026.",
        ])
        status, intro = await self.ask(await self.payload("Hola"))
        self.assertEqual((status, intro["status"], intro["citations"]), (200, "needs_clarification", []))
        status, period = await self.ask(await self.payload("¿Cuándo abre el registro de aspirantes de admisión de 2026?"))
        self.assertEqual((status, period["status"]), (200, "answered"))
        self.assertIn("16 de febrero", period["text"])
        status, end = await self.ask(await self.payload("¿Y cuándo cierra?"))
        self.assertEqual((status, end["status"]), (200, "answered"))
        self.assertIn("29 de mayo de 2026 como cierre", end["text"])
        self.assertEqual(end["citations"][0]["source_url"], period["citations"][0]["source_url"])
        self.assertEqual(self.model.calls, [])
        reset = await self.client.post("/api/session-command", json={
            **{key: self.session[key] for key in ("session_id", "generation_epoch")},
            "schema_version": "1.0.0", "kiosk_id": self.config.kiosk_id,
            "command": "new_query", "command_id": "new-topic",
        })
        self.assertEqual(reset.status, 200)
        self.session = await reset.json()
        status, clarification = await self.ask(await self.payload("¿Y cuándo cierra?"))
        self.assertEqual((status, clarification["status"], clarification["citations"]),
                         (200, "needs_clarification", []))

    async def test_combines_pdf_navigation_with_date_and_marks_partial_coverage(self):
        self.publish_pages("navigation", "Registro en SIISU", [
            "Registro: el registro de aspirantes de admisión se realiza en SIISU.",
        ])
        self.publish_pages("calendar", "Convocatoria de ingreso 2026", [
            "Calendario de admisión. Solicitud de examen de admisión del 16 de febrero al 29 de mayo de 2026.",
        ])
        status, result = await self.ask(await self.payload(
            "¿Dónde me registro para admisión y cuándo cierra el registro de admisión de 2026?",
        ))
        self.assertEqual((status, result["status"]), (200, "answered"))
        self.assertIn("29 de mayo", result["text"])
        self.assertIn("SIISU", result["text"])
        self.assertEqual([citation["source_url"] for citation in result["citations"]],
                         ["https://example.invalid/navigation.pdf#page=1", "https://example.invalid/calendar.pdf#page=1"])
        status, partial = await self.ask(await self.payload(
            "¿Dónde me registro para admisión y cuándo cierra el registro de admisión de 2099?",
        ))
        self.assertEqual((status, partial["status"], len(partial["citations"])), (200, "answered", 1))
        self.assertIn("Falta evidencia para responder la segunda pregunta", partial["text"])

    async def test_rejects_model_selection_without_requested_value(self):
        self.publish_pages("prices", "Manual de kit Colibrí", [
            "El kit Colibrí se entrega con instructivo. El kit Colibrí cuesta 300 pesos.",
        ])
        status, result = await self.ask(await self.payload("¿Cuánto cuesta el kit Colibrí para el taller UPV?"))
        self.assertEqual((status, result["status"], result["citations"]), (200, "no_evidence", []))
        self.model.result = {"status": "answered", "picks": [2]}
        status, result = await self.ask(await self.payload("¿Cuánto cuesta el kit Colibrí para el taller UPV?"))
        self.assertEqual((status, result["status"]), (200, "answered"))
        self.assertIn("300 pesos", result["text"])

    async def test_distinct_document_values_ask_for_the_call(self):
        for name, price in (("regular", 300), ("alterna", 400)):
            self.publish_pages(name, f"Convocatoria de admisión {name}", [
                f"La inscripción al examen de admisión tiene un importe de {price} pesos.",
            ])
        status, result = await self.ask(await self.payload(
            "¿Qué importe pedía el examen de admisión de 2026?",
        ))
        self.assertEqual((status, result["status"], result["citations"]), (200, "needs_clarification", []))
        self.assertIn("modalidad", result["text"])
        self.assertEqual(self.model.calls, [])
