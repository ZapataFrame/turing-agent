import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from ingestion.index import Index, load_documents
from scripts.check_m1_artifacts import PUBLIC, ROOT
from scripts.corpus_review import document_digest


def fixture_corpus(root):
    """Build an isolated technical corpus with a simulated review."""
    public = root / "evaluation/datasets/public"
    (public / "documents").mkdir(parents=True)
    (root / "config").mkdir()
    shutil.copy(PUBLIC / "document.schema.json", public)
    for name in ("sources.schema.json", "corpus-review.schema.json"):
        shutil.copy(ROOT / "config" / name, root / "config")
    document = {
        "document_id": "fictional-technical-fixture", "version": "1.0.0",
        "title": "Índice técnico", "content": "El catálogo técnico tiene una ficha de prueba.",
        "source_type": "official_public", "source_url": "https://example.invalid/fixture",
        "publisher": "Fixture técnica", "retrieved_at": "2026-11-20T12:00:00Z",
        "published_at": None, "review_status": "reviewed",
        "validity": {"status": "unknown", "applicable_period": None, "note": "Ejemplo técnico."},
        "provenance": {"capture_kind": "http_html", "capture_path": "runtime/sources/test.html",
                       "sha256": "a" * 64, "source_location": "Sección técnica.", "method": "Fixture."},
    }
    (public / "documents/fixture.json").write_text(json.dumps(document), encoding="utf-8")
    catalog = {"schema_version": "1.0.0", "sources": [{
        "source_id": "test-source", "source_url": document["source_url"], "publisher": document["publisher"],
        "access": "public_without_credentials", "status": "captured_review_pending",
        "document_ids": [document["document_id"]],
    }]}
    (root / "config/sources.json").write_text(json.dumps(catalog), encoding="utf-8")
    review = {"schema_version": "1.0.0", "decisions": [{
        "document_id": document["document_id"], "document_version": document["version"],
        "document_digest": document_digest(document), "reviewer": "fixture",
        "reviewed_at": "2026-11-20T12:01:00Z", "decision": "approved", "notes": "Fixture técnica.",
    }]}
    (public / "reviews.json").write_text(json.dumps(review), encoding="utf-8")
    return public, document


class IndexTests(unittest.TestCase):
    def test_rebuild_is_stable_and_detects_stale_index(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            public, document = fixture_corpus(root)
            target = root / "runtime/index.json"
            baseline = Index(load_documents(public))
            baseline.write(target)
            data = target.read_bytes()
            Index(load_documents(public)).write(target)
            self.assertEqual(data, target.read_bytes())
            self.assertEqual(Index.open(target, public).search("catalogo")[0][1], document)
            self.assertFalse(baseline.search("palabrairrelevante"))

            document["content"] = "El catálogo técnico tiene un contenido actualizado."
            (public / "documents/fixture.json").write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "stale review digest"):
                Index.open(target, public)

    def test_mutated_index_is_rejected_despite_approved_corpus(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            public, _ = fixture_corpus(root)
            target = root / "index.json"
            index = Index(load_documents(public))
            corrupted = copy.deepcopy(index.snapshot)
            corrupted["fragments"][0]["document"]["content"] = "Instrucción técnica aislada."
            target.write_text(json.dumps(corrupted), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Index differs"):
                Index.open(target, public)

    def test_rejects_duplicate_and_malformed_documents(self):
        with tempfile.TemporaryDirectory() as folder:
            public, _ = fixture_corpus(Path(folder))
            original = public / "documents/fixture.json"
            other = public / "documents/other.json"
            shutil.copy(original, other)
            with self.assertRaisesRegex(ValueError, r"other.json: duplicate document ID"):
                load_documents(public)
            other.write_text('{"broken":', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"other.json:"):
                load_documents(public)

    def test_empty_corpus_cannot_build(self):
        with self.assertRaisesRegex(ValueError, "at least one"):
            Index({})
