"""Verify catalogue boundaries, rollback and retrieval with isolated technical data."""

import tempfile
import unittest
from pathlib import Path

from ingestion.pdf_rag_store import Store


MODEL = {"name": "local-test", "digest": "technical-test", "dimension": 3}
ALTERNATE = MODEL | {"digest": "different-model"}
METADATA = {
    "title": "Calendario de prueba",
    "publisher": "Institución ficticia para pruebas",
    "source_url": "https://example.org/test-calendar.pdf",
    "source_type": "official_public",
    "validity": "unknown",
}


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        self.store = Store(self.directory / "operational")

    def load(self, serial, body, *, store=None, metadata=None, vector=(1, 0, 0), model=MODEL,
             extraction=None, auto_publish=False):
        if store is None:
            store = self.store
        pdf = self.directory / f"source-{serial}.pdf"
        pdf.write_bytes(b"%PDF-1.7\n" + str(serial).encode())
        item = store.add_pdf(store.create_batch(), pdf, METADATA | (metadata or {}))
        job = store.claim()
        self.assertEqual(job["id"], item["job_id"])
        store.finish(job["id"], [{
            "page_start": 1, "page_end": 2, "section": "Prueba", "text": body,
            "search_text": body, "vector": vector,
        }], model, page_count=2, extraction=extraction, auto_publish=auto_publish)
        return pdf, item

    def approve(self, item):
        version_id = item["version_id"]
        fingerprint = self.store.detail(version_id)["fingerprint"]
        self.store.approve(version_id, "Revisor de prueba", "Verificación técnica", fingerprint)
        return fingerprint

    def test_atomic_publish_replace_retire_and_backup(self):
        _, initial = self.load(1, "El examen tiene una fecha de referencia.")
        self.assertEqual(self.store.search("examen", mode="lexical")["hits"], [])
        self.approve(initial)
        first = self.store.search("examen", (1, 0, 0), MODEL)
        self.assertEqual(first["mode"], "hybrid")
        self.assertEqual(first["hits"][0]["page_end"], 2)
        self.assertTrue(self.store.eligible([initial["version_id"]], first["generation"]))

        _, update = self.load(2, "El examen cambió de fecha en el ejemplo.")
        self.assertEqual(self.store.detail(initial["version_id"])["state"], "active")
        fingerprint = self.approve(update)
        self.assertFalse(self.store.eligible([initial["version_id"]], first["generation"]))
        active = self.store.search("examen", mode="lexical")["hits"]
        self.assertEqual([hit["version_id"] for hit in active], [update["version_id"]])
        self.assertEqual(self.store.detail(initial["version_id"])["state"], "retired")

        copied = self.store.backup(self.directory / "restore")
        restored = Store(copied)
        self.assertEqual(active, restored.search("examen", mode="lexical")["hits"])
        self.assertTrue(Path(restored.detail(update["version_id"])["path"]).is_file())

        self.store.retire(update["version_id"], "Revisor de prueba", "Ensayo de retiro", fingerprint)
        self.assertEqual(self.store.search("examen", mode="lexical")["hits"], [])
        self.assertFalse(self.store.eligible([update["version_id"]]))

    def test_retry_preserves_checkpoint_and_upload_is_idempotent(self):
        pdf = self.directory / "uploaded.pdf"
        pdf.write_bytes(b"%PDF-1.7\ntechnical")
        batch_id = self.store.create_batch()
        item = self.store.add_pdf(batch_id, pdf, METADATA)
        repeated = self.store.add_pdf(batch_id, pdf, METADATA | {"aliases": ["https://example.org/alias.pdf"]})
        self.assertTrue(repeated["duplicate"])
        self.assertEqual(repeated["job_id"], item["job_id"])
        error = self.store.reject_item(batch_id, "not-valid.pdf", "Tipo no permitido")
        self.assertEqual(error["state"], "error")
        job = self.store.claim()
        self.store.set_stage(job["id"], "chunked", {"next": 3})
        self.assertEqual(self.store.recover(), 1)
        job = self.store.claim()
        self.assertEqual(job["checkpoint"], {"next": 3})
        self.assertEqual(job["stage"], "chunked")
        self.store.fail(job["id"], "Ollama no responde")
        self.assertEqual(self.store.batch(batch_id)["errors"], 3)
        self.store.retry(job["id"])
        self.assertEqual(self.store.claim()["checkpoint"], {"next": 3})
        detail = self.store.detail(item["version_id"])
        self.assertIn("https://example.org/alias.pdf", detail["aliases"])
        self.assertEqual(self.store.batches()[0]["total"], 3)

    def test_period_filters_apply_before_ranking_and_models_do_not_mix(self):
        _, first = self.load(1, "Examen de agosto", metadata={
            "period": "2024–2026", "validity": "current",
        })
        _, second = self.load(2, "Examen de septiembre", metadata={
            "period": "2027", "validity": "historical",
            "source_url": "https://example.org/other.pdf",
        })
        self.approve(first)
        self.approve(second)
        results = self.store.search("examen", (1, 0, 0), MODEL, limit=1, period=("2025",), current=True)
        self.assertEqual(results["mode"], "hybrid")
        self.assertEqual([hit["version_id"] for hit in results["hits"]], [first["version_id"]])
        self.assertEqual(self.store.search("examen", period="2027", current=True, mode="lexical")["hits"], [])
        with self.assertRaises(ValueError):
            self.store.search("examen", (1, 0, 0), ALTERNATE)
        with self.assertRaises(ValueError):
            self.store.search("examen", (1, 0), MODEL)
        with self.assertRaises(ValueError):
            self.store.search("examen")

    def test_conflicting_model_and_unreviewed_source_do_not_change_generation(self):
        _, first = self.load(1, "Referencia de la primera prueba")
        self.approve(first)
        generation = self.store.current_generation()
        _, other = self.load(2, "Referencia con modelo alterno", metadata={"source_key": "other"}, model=ALTERNATE)
        with self.assertRaisesRegex(ValueError, "embeddings"):
            self.approve(other)
        self.assertEqual(self.store.current_generation(), generation)

        _, draft = self.load(3, "Referencia sin verificar", metadata={"source_type": "unknown", "source_key": "draft"})
        with self.assertRaisesRegex(ValueError, "fuente pública"):
            self.approve(draft)
        self.assertEqual(self.store.current_generation(), generation)
        self.assertEqual(self.store.detail(draft["version_id"])["reviews"], [])

    def test_partial_replacement_preserves_automatically_published_source(self):
        _, first = self.load(1, "Referencia de examen activa", auto_publish=True,
                             extraction={"status": "success", "missing_pages": []})
        generation = self.store.current_generation()
        _, partial = self.load(2, "Referencia de examen incompleta", auto_publish=True,
                               extraction={"status": "partial_success", "missing_pages": [2]})
        detail = self.store.detail(partial["version_id"])
        self.assertEqual(detail["state"], "error")
        self.assertEqual(detail["extraction"]["missing_pages"], [2])
        self.assertEqual(self.store.current_generation(), generation)
        self.assertEqual(self.store.search("examen", mode="lexical")["hits"][0]["version_id"], first["version_id"])
