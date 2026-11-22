import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

from apps.backend.server import Config, create_app
from ingestion.pdf_rag_store import Store
from tests.integration.test_kiosk_api import Model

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
        model_patch = patch("apps.backend.pdf_knowledge.OllamaEmbedder", side_effect=OSError)
        model_patch.start()
        self.addCleanup(model_patch.stop)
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

    async def test_filters_before_selection(self):
        self.approve()
        for question in ("¿Qué cartuchos enumera para 2025?", "¿Qué cartuchos enumera hoy?",
                         "¿Qué fecha y hora asignó SIISU a mi examen personal?"):
            status, result = await self.ask(await self.payload(question))
            self.assertEqual((status, result["status"]), (200, "no_evidence"))
        self.assertEqual(self.model.calls, [])
