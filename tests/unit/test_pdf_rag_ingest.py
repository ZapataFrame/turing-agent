import hashlib
import json
from subprocess import CompletedProcess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from apps.knowledge_admin.views import extraction_notice
from ingestion.pdf_rag_ingest import make_chunks, manifest_batch, page_ocr
from ingestion.pdf_rag_store import Store


class PdfIngestTests(unittest.TestCase):
    def test_page_ocr_renders_the_requested_page_and_uses_spanish(self):
        source = Path("scanned.pdf")
        with patch("ingestion.pdf_rag_ingest.subprocess.run") as run:
            run.side_effect = [CompletedProcess([], 0), CompletedProcess([], 0, b"Acta  escaneada")]
            self.assertEqual(page_ocr(source, 3), "Acta escaneada")
        render, recognize = [call.args[0] for call in run.call_args_list]
        self.assertEqual(render[:5], ["pdftoppm", "-f", "3", "-l", "3"])
        self.assertEqual(recognize, ["tesseract", render[-1] + ".png", "stdout", "-l", "spa"])
        self.assertFalse(Path(render[-1]).parent.exists())

    def test_partial_extraction_is_visible_even_when_ocr_filled_missing_pages(self):
        result = extraction_notice({"extraction": {
            "status": "partial_success", "missing_pages": [],
            "warnings": ["document timeout exceeded", "document timeout exceeded"],
        }})
        self.assertIn("Extracción parcial", result)
        self.assertEqual(result.count("document timeout exceeded"), 1)

    def test_oversized_paragraph_splits_without_losing_words_or_location(self):
        body = " ".join(f"palabra{i:04d}" for i in range(1100))
        element = {"text": body, "kind": "paragraph", "locators": ["#/texts/0"],
                   "section": "Requisitos", "page_start": 3, "page_end": 3}
        chunks = make_chunks([element], {"title": "Convocatoria", "period": "2026"},
                             lambda value: len(value.split()))
        self.assertGreater(len(chunks), 2)
        self.assertEqual(" ".join(chunk["text"] for chunk in chunks), body)
        for chunk in chunks:
            self.assertLessEqual(chunk["token_count"], 500)
            self.assertEqual((chunk["page_start"], chunk["page_end"]), (3, 3))
            self.assertIn("Requisitos", chunk["search_text"])

    def test_manifest_aliases_and_error_are_visible_in_batch(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            store = Store(root / "catalog")
            pdf = root / "source.pdf"
            pdf.write_bytes(b"%PDF-1.7\nFixture")
            metadata = {"local_path": pdf.name, "title": "Documento 2026",
                        "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
                        "publisher": "Fixture", "retrieved_at": "2026-11-21T01:00:00Z"}
            rows = [metadata | {"source_url": url} for url in
                    ("https://example.invalid/one.pdf", "https://example.invalid/two.pdf")]
            rows.append(metadata | {"local_path": "missing.pdf"})
            manifest = root / "manifest.jsonl"
            manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            report = manifest_batch(store, manifest)
            self.assertEqual((report["entries"], report["files"]), (3, 2))
            self.assertEqual(store.batch(report["batch_id"])["errors"], 1)
            version = store.detail(report["items"][0]["version_id"])
            self.assertEqual(len(version["aliases"]), 2)
            self.assertEqual(version["metadata"]["period"], "2026")
