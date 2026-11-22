import re
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from aiohttp import FormData
from aiohttp.test_utils import TestClient, TestServer

from apps.knowledge_admin.server import create_app
from ingestion.pdf_rag_store import Store


class KnowledgeAdminTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = Store(Path(directory.name) / "operational")
        self.password = "technical-test-only"
        self.client = TestClient(TestServer(create_app(self.store, self.password)))
        await self.client.start_server()
        self.addAsyncCleanup(self.client.close)
        self.origin = {"Origin": str(self.client.make_url("/")).rstrip("/")}

    async def test_authenticated_multi_upload_with_duplicate_and_invalid_file(self):
        response = await self.client.get("/", allow_redirects=False)
        self.assertEqual(response.status, 303)
        response = await self.client.post("/login", data={"password": self.password})
        self.assertEqual(response.status, 403)
        response = await self.client.post("/login", data={"password": self.password}, headers=self.origin)
        self.assertEqual(response.status, 200)
        content = await (await self.client.get("/upload")).text()
        token = re.search('name="csrf" value="([^"]+)"', content)[1]

        form = FormData()
        form.add_field("csrf", token)
        form.add_field("validity", "unknown")
        for name, payload in (("A.pdf", b"%PDF-1.7\nA"), ("B.pdf", b"%PDF-1.7\nB"),
                              ("A2.pdf", b"%PDF-1.7\nA"), ("bad.pdf", b"bad")):
            form.add_field("files", payload, filename=name, content_type="application/pdf")
        response = await self.client.post("/upload", data=form,
                                          headers=self.origin | {"Accept": "application/json"})
        self.assertEqual(response.status, 202, await response.text())
        target = (await response.json())["url"]
        batch = self.store.batch(int(target.split("/")[-1]))
        self.assertEqual((batch["total"], batch["errors"]), (4, 1))
        self.assertEqual(sum(item["duplicate"] for item in batch["items"]), 1)
        response = await self.client.get(target + "/status")
        self.assertEqual((await response.json())["total"], 4)
        response = await self.client.get("/")
        self.assertIn("Fuentes de conocimiento", await response.text())
