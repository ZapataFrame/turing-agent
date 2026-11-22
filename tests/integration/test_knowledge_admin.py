import re
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from aiohttp import FormData
from aiohttp.test_utils import TestClient, TestServer

from apps.backend.server import Config, create_app
from tests.integration.test_kiosk_api import Model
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
        self.assertIn("Fuentes de conocimiento", await response.text())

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
        self.assertIn('href="/admin/"', home)
        kiosk = {"schema_version": "1.0.0", "kiosk_id": self.config.kiosk_id}
        session = await (await self.client.post("/api/sessions", json=kiosk)).json()
        query = kiosk | {key: session[key] for key in ("session_id", "generation_epoch")}
        response = await self.client.post("/api/query", json=query | {"request_id": "upload-test",
                                         "text": "¿Qué contiene el catálogo?"})
        answer = await response.json()
        self.assertEqual(answer["status"], "answered")
        self.assertTrue(answer["citations"][0]["source_url"].endswith("#page=1"))
