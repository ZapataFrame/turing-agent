"""Exercise collection boundaries and resumable, traceable PDF storage offline."""
import json
from pathlib import Path
import re
import tempfile
import unittest

from scripts.collect_public_pdfs import DEFAULT_INCLUDE, collect, safe_url, selected


def item(key=1, title="Mapa curricular"):
    return {"id": key, "title": title, "source_url": f"https://www.upvictoria.edu.mx/{key}.pdf"}


class FakeClient:
    def __init__(self, data=b"%PDF-1.7\nTechnical fixture"):
        self.calls = []
        self.data = data

    def get(self, url, limit):
        self.calls.append(url)
        return self.data, {}, url


class PublicPDFCollectionTests(unittest.TestCase):
    def test_scope_and_https(self):
        self.assertEqual(safe_url("http://www.upvictoria.edu.mx/a.pdf#page=2"),
                         "https://www.upvictoria.edu.mx/a.pdf")
        for url in ("https://evil.invalid/a.pdf", "file:///tmp/a.pdf",
                    "https://www.upvictoria.edu.mx.evil.invalid/a.pdf",
                    "https://user@www.upvictoria.edu.mx/a.pdf",
                    "https://www.upvictoria.edu.mx:8443/a.pdf"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                safe_url(url)

    def test_selection_rejects_personal_records_even_with_broad_filter(self):
        for title in ("Nómina", "Lista de alumnos", "Resultados de examen", "Expediente", "Curriculum vitae", "REALCIÓN DE BECAS 2017", "UPV oficio Becas"):
            self.assertFalse(selected(item(title=title), re.compile(".*")))
        self.assertTrue(selected(item(title="Reglamento de titulación"), re.compile(DEFAULT_INCLUDE)))

    def test_deduplicate_resume_and_repair_changed_local_file(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            client = FakeClient()
            result = collect(client, output, [item(1), item(2)], re.compile(".*"), 10, 1000)
            self.assertEqual(result["downloaded"], 2)
            self.assertEqual(result["duplicates"], 1)
            self.assertEqual(len(list((output / "pdfs").glob("*.pdf"))), 1)
            records = [json.loads(line) for line in (output / "manifest.jsonl").read_text().splitlines()]
            self.assertEqual(records[0]["local_path"], records[1]["local_path"])
            self.assertEqual(records[0]["review_status"], "review_pending")
            client.calls.clear()
            result = collect(client, output, [item(1), item(2)], re.compile(".*"), 10, 1000)
            self.assertEqual(result["reused"], 2)
            self.assertEqual(client.calls, [])
            (output / records[0]["local_path"]).write_bytes(b"corrupted")
            result = collect(client, output, [item(1)], re.compile(".*"), 10, 1000)
            self.assertEqual(result["downloaded"], 1)

    def test_reject_html_and_limit_downloads(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            result = collect(FakeClient(b"<html>login</html>"), output, [item()], re.compile(".*"), 1, 1000)
            self.assertEqual(result["errors"], 1)
            self.assertEqual(list((output / "pdfs").iterdir()), [])
            result = collect(FakeClient(), output, [item(1), item(2)], re.compile(".*"), 1, 1000)
            self.assertEqual(result["downloaded"], 1)


if __name__ == "__main__":
    unittest.main()
