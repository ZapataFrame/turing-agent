import json
import re
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aiohttp import FormData
from aiohttp.test_utils import TestClient, TestServer

from apps.backend.server import Config, create_app
from tests.integration.test_kiosk_api import Model
from ingestion.pdf_rag_ingest import manifest_batch
from ingestion.pdf_rag_store import Store


class KnowledgeAdminTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(Path(directory.name) / "operational")
        self.password = "technical-test-only"
        fallback = patch("apps.backend.pdf_knowledge.OllamaEmbedder", side_effect=OSError)
        fallback.start()
        self.addCleanup(fallback.stop)
        self.config = Config(pdf_rag_root=str(self.store.root), top_k=5)
        self.client = TestClient(TestServer(create_app(self.config, model=Model(), admin_password=self.password)))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)
        self.origin = {"Origin": str(self.client.make_url("/")).rstrip("/")}

    async def test_authenticated_multi_upload_with_duplicate_and_invalid_file(self):
        response = await self.client.get("/admin/", allow_redirects=False)
        self.assertEqual(response.status, 303)
        response = await self.client.post("/admin/login", data={"password": self.password})
        self.assertEqual(response.status, 403)
        response = await self.client.post("/admin/login", data={"password": self.password}, headers=self.origin)
        self.assertEqual(response.status, 200)
        content = await (await self.client.get("/admin/upload")).text()
        token = re.search('name="csrf" value="([^"]+)"', content)[1]

        form = FormData()
        form.add_field("csrf", token)
        form.add_field("validity", "unknown")
        form.add_field("publisher", "Fuente técnica")
        form.add_field("source_url", "https://example.invalid/collection")
        for name, payload in (("A uno.pdf", b"%PDF-1.7\nA"), ("B.pdf", b"%PDF-1.7\nB"),
                              ("A2.pdf", b"%PDF-1.7\nA"), ("bad.pdf", b"bad")):
            form.add_field("files", payload, filename=name, content_type="application/pdf")
        response = await self.client.post("/admin/upload", data=form,
                                          headers=self.origin | {"Accept": "application/json"})
        self.assertEqual(response.status, 202, await response.text())
        target = (await response.json())["url"]
        batch = self.store.batch(int(target.split("/")[-1]))
        self.assertEqual((batch["total"], batch["errors"]), (4, 1))
        self.assertEqual(sum(item["duplicate"] for item in batch["items"]), 1)
        self.assertEqual(batch["items"][0]["name"], "A uno.pdf")
        response = await self.client.get(target + "/status")
        self.assertEqual((await response.json())["total"], 4)
        response = await self.client.get("/admin/")
        self.assertIn("Documentos del kiosco", await response.text())

        self.assertEqual(len({item["version_id"] for item in batch["items"] if item["version_id"]}), 2)
        for _ in range(2):
            job = self.store.claim()
            body = "El catálogo contiene una ficha técnica."
            published = self.store.finish(job["id"], [{
                "page_start": 1, "page_end": 1, "section": "Catálogo",
                "text": body, "search_text": body, "vector": [1, 0],
            }], {"name": "mock", "digest": "1" * 64, "dimension": 2},
                page_count=1, extraction={"status": "success", "missing_pages": []}, auto_publish=True)
            self.assertTrue(published)
        self.assertEqual(sum(item["state"] == "active" for item in self.store.sources()), 2)
        home = await (await self.client.get("/")).text()
        self.assertNotIn('href="/admin/"', home)
        kiosk = {"schema_version": "1.0.0", "kiosk_id": self.config.kiosk_id}
        session = await (await self.client.post("/api/sessions", json=kiosk)).json()
        query = kiosk | {key: session[key] for key in ("session_id", "generation_epoch")}
        response = await self.client.post("/api/query", json=query | {"request_id": "upload-test",
                                         "text": "¿Qué contiene el catálogo?"})
        answer = await response.json()
        self.assertEqual(answer["status"], "answered")
        self.assertTrue(answer["citations"][0]["source_url"].endswith("#page=1"))

    async def test_pdf_upload_without_provenance_can_be_linked_by_hash(self):
        await self.client.post("/admin/login", data={"password": self.password}, headers=self.origin)
        content = await (await self.client.get("/admin/upload")).text()
        token = re.search('name="csrf" value="([^"]+)"', content)[1]
        for removed in ("publisher", "source_url", "title", "validity"):
            self.assertNotIn(f'name="{removed}"', content)

        raw = b"%PDF-1.7\nfixture reviewed later"
        form = FormData()
        form.add_field("csrf", token)
        form.add_field("topic", "Admisión")
        form.add_field("files", raw, filename="guia.pdf", content_type="application/pdf")
        response = await self.client.post("/admin/upload", data=form,
                                          headers=self.origin | {"Accept": "application/json"})
        self.assertEqual(response.status, 202)
        target = (await response.json())["url"]
        version = self.store.sources()[0]
        self.assertEqual(version["metadata"]["source_type"], "local_upload")
        self.assertEqual(version["metadata"]["topic"], "Admisión")

        body = "Texto institucional aislado para probar citas."
        chunks = [{"page_start": 1, "page_end": 1, "section": "", "text": body,
                   "search_text": body, "vector": [1, 0]}]
        model = {"name": "mock", "digest": "1" * 64, "dimension": 2}
        extraction = {"status": "success", "missing_pages": []}
        job = self.store.claim()
        self.assertIsNone(self.store.finish(job["id"], chunks, model, extraction=extraction, auto_publish=True))
        self.assertFalse(self.store.eligible([version["id"]]))
        self.assertIn("1 deshabilitado", (await (await self.client.get(target + "/status")).json())["summary"])
        disabled = await (await self.client.get("/admin/?state=disabled")).text()
        self.assertIn(f'/admin/versions/{version["id"]}', disabled)
        available = await (await self.client.get("/admin/?state=available")).text()
        self.assertNotIn(f'/admin/versions/{version["id"]}', available)

        source = self.store.root / "public-guide.pdf"
        source.write_bytes(raw)
        digest = sha256(raw).hexdigest()
        manifest = source.with_suffix(".jsonl")
        manifest.write_text(json.dumps({
            "local_path": source.name, "sha256": digest, "title": "Guía pública",
            "source_url": "https://example.invalid/public-guide.pdf", "source_type": "official_public",
            "publisher": "Fixture", "retrieved_at": "2026-11-23T10:00:00Z",
        }) + "\n", encoding="utf-8")
        report = manifest_batch(self.store, manifest, digest=digest)
        self.assertEqual(report["items"][0]["version_id"], version["id"])
        job = self.store.claim()
        self.assertTrue(self.store.finish(job["id"], chunks, model, extraction=extraction, auto_publish=True))
        self.assertTrue(self.store.eligible([version["id"]]))
        self.assertEqual(self.store.detail(version["id"])["metadata"]["topic"], "Admisión")
        self.assertEqual(len(self.store.sources()), 1)

        duplicate = FormData()
        duplicate.add_field("csrf", token)
        duplicate.add_field("files", raw, filename="copia.pdf", content_type="application/pdf")
        response = await self.client.post("/admin/upload", data=duplicate,
                                          headers=self.origin | {"Accept": "application/json"})
        self.assertEqual(response.status, 202)
        last_batch = self.store.batches()[0]["id"]
        self.assertTrue(self.store.batch(last_batch)["items"][0]["duplicate"])
        self.assertEqual(len(self.store.sources()), 1)
