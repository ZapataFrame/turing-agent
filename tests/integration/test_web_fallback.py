import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from datetime import date
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

from apps.backend.ollama import OllamaUnavailable
from apps.backend.server import create_app
from apps.backend.settings import Config
from ingestion.pdf_rag_store import Store
from tests.integration.test_kiosk_api import Model
from tests.kiosk_fixtures import mock_embeddings
from tests.unit.test_web_search import BODY, URL, Client, search, Response, NEWS_BODY, NEWS_QUESTION, NEWS_URL


class WebFallbackApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.store = Store(root / "catalog")
        pdf = root / "local.pdf"
        pdf.write_bytes(b"%PDF-1.7\nTechnical fixture")
        self.store.add_pdf(self.store.create_batch(), pdf, {
            "title": "Guía de impresora", "publisher": "Fixture técnica",
            "source_type": "official_public", "source_url": "https://example.org/local.pdf",
            "retrieved_at": "2026-11-30T12:00:00Z", "validity": "unknown",
        })
        job = self.store.claim()
        published = self.store.finish(job["id"], [{"page_start": 1, "page_end": 1, "section": "Guía",
            "text": "La impresora utiliza cartuchos de tinta azul.",
            "search_text": "La impresora utiliza cartuchos de tinta azul.", "vector": [1, 0]}],
            {"name": "fixture", "digest": "1" * 64, "dimension": 2}, page_count=1,
            extraction={"status": "success", "missing_pages": []}, auto_publish=True)
        self.assertTrue(published)
        self.enterContext(mock_embeddings(self.store))
        self.model = Model()
        self.adapter = search(Client())
        self.config = Config(pdf_rag_root=str(self.store.root), web_search_enabled=True)
        self.client = TestClient(TestServer(create_app(self.config, model=self.model, web_search=self.adapter)))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)
        self.base = {"schema_version": "1.0.0", "kiosk_id": self.config.kiosk_id}
        self.session = await (await self.client.post("/api/sessions", json=self.base)).json()
        self.counter = 0

    def correlation(self):
        return self.base | {key: self.session[key] for key in ("session_id", "generation_epoch")}

    async def ask(self, text="¿Cuándo abre el registro de la UPV en 2028?"):
        self.counter += 1
        response = await self.client.post("/api/query", json=self.correlation() | {
            "request_id": f"web-{self.counter}", "text": text})
        return response.status, await response.json()

    async def command(self, command):
        response = await self.client.post("/api/session-command", json=self.correlation() | {
            "command": command, "command_id": f"command-{self.counter}"})
        self.assertEqual(response.status, 200)
        self.session = await response.json()

    async def test_web_citation_contract_health_and_no_catalog_ingestion(self):
        health = await (await self.client.get("/api/health")).json()
        self.assertTrue(health["web_search_configured"])
        self.assertNotIn("technical-secret", str(health))
        generation = self.store.current_generation()
        status, result = await self.ask()
        self.assertEqual((status, result["status"]), (200, "answered"), result)
        self.assertIn(BODY, result["text"])
        source = result["citations"][0]
        self.assertEqual((source["source_type"], source["origin"], source["source_url"]), ("public_web", "web", URL))
        self.assertEqual(source["site_name"], "www.upvictoria.edu.mx")
        self.assertIn("consulted_at", source)
        self.assertNotIn("document_url", source)
        self.assertNotIn("technical-secret", str(result))
        self.assertEqual(self.store.current_generation(), generation)
        await self.command("new_query")
        self.assertFalse(self.adapter.eligible(source))

    async def test_mixed_question_keeps_local_and_web_sources(self):
        status, result = await self.ask("¿Qué utiliza la impresora? ¿Cuándo abre el registro de la UPV en 2028?")
        self.assertEqual((status, result["status"]), (200, "answered"), result)
        self.assertIn("cartuchos", result["text"])
        self.assertIn("8 de febrero", result["text"])
        self.assertEqual(len(result["citations"]), 2)
        self.assertTrue(any("document_url" in source for source in result["citations"]))
        self.assertTrue(any(source.get("origin") == "web" for source in result["citations"]))
        self.assertEqual(len(self.adapter.client.calls), 2)

    async def test_generic_city_pdf_does_not_cover_yesterdays_news(self):
        pdf = self.store.root.parent / "city.pdf"
        pdf.write_bytes(b"%PDF-1.7\nCity fixture")
        self.store.add_pdf(self.store.create_batch(), pdf, {
            "title": "Ubicación del campus", "publisher": "Fixture técnica",
            "source_type": "official_public", "source_url": "https://example.org/city.pdf",
            "retrieved_at": "2026-11-30T12:00:00Z", "validity": "unknown",
        })
        job = self.store.claim()
        body = "La universidad está en Ciudad Victoria y atiende cada día."
        self.store.finish(job["id"], [{"page_start": 1, "page_end": 1, "section": "Ubicación",
            "text": body, "search_text": body, "vector": [1, 0]}],
            {"name": "fixture", "digest": "1" * 64, "dimension": 2}, page_count=1,
            extraction={"status": "success", "missing_pages": []}, auto_publish=True)
        self.adapter.client = Client(search=Response({"results": [{"url": NEWS_URL, "title": "Noticias"}]}),
                                    extract=Response({"results": [{"url": NEWS_URL, "raw_content": NEWS_BODY}]}))
        generation = self.store.current_generation()
        with patch("apps.backend.news_queries.local_today", return_value=date(2026, 11, 30)):
            status, result = await self.ask(NEWS_QUESTION)
        self.assertEqual((status, result["status"]), (200, "answered"), result)
        self.assertIn(NEWS_BODY, result["text"])
        self.assertEqual(result["citations"][0]["origin"], "web")
        self.assertEqual(len(self.adapter.client.calls), 2)
        self.assertEqual(self.store.current_generation(), generation)

    async def test_reset_cancels_extraction_and_prevents_late_sources(self):
        started, cancelled = asyncio.Event(), asyncio.Event()
        async def pending(_):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()
        self.adapter.retrieve = pending
        task = asyncio.create_task(self.ask())
        await asyncio.wait_for(started.wait(), 3)
        await self.command("new_query")
        status, result = await task
        self.assertEqual((status, result["code"]), (409, "request_cancelled"))
        self.assertTrue(cancelled.is_set())
        self.assertEqual(self.adapter._citations, {})

    async def test_index_and_model_errors_never_trigger_tavily(self):
        for target, failure, code in (
            ("apps.backend.pdf_knowledge.OllamaEmbedder", OSError(), "evidence_unavailable"),
            (self.model, OllamaUnavailable(), "service_unavailable"),
        ):
            failing = (patch(target, side_effect=failure) if isinstance(target, str)
                       else patch.object(target, "chat", side_effect=failure))
            with failing:
                status, result = await self.ask("¿Qué utiliza la impresora?")
                self.assertEqual((status, result["code"]), (503, code))
            self.assertEqual(self.adapter.client.calls, [])

    async def test_local_social_and_private_do_not_use_provider(self):
        for text in ("Hola", "Saludos desde la UPV", "Mis calificaciones", "¿Qué utiliza la impresora?"):
            status, result = await self.ask(text)
            self.assertEqual(status, 200, result)
        self.assertEqual(self.adapter.client.calls, [])
