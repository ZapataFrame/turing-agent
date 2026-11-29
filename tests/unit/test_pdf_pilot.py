"""Guard the evidence boundary of the isolated, reproducible PDF pilot."""

import argparse
import copy
import json
import tempfile
from pathlib import Path
import unittest

from scripts.collect_public_pdfs import parse_ids, restrict_ids
from scripts.prepare_pdf_pilot import freeze, verify_cases


class PDFPilotTests(unittest.TestCase):
    def test_explicit_selection_rejects_missing_and_duplicate_ids(self):
        self.assertEqual(restrict_ids([{"id": 1}, {"id": 2}], parse_ids("2")), [{"id": 2}])
        with self.assertRaisesRegex(ValueError, "ausentes"):
            restrict_ids([{"id": 1}], {2})
        for value in ("1,1", "0", "-2", "", "1,", "x"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                parse_ids(value)

    def test_evidence_requires_correct_document_and_page(self):
        case = {"id": "P1", "partition": "dev", "sha256": "a", "pages": [2],
                "evidence_quote": "DATO confirmado"}
        documents = {"a": ["otra página", "dato\n confirmado"]}
        verify_cases([case], documents)
        for field, value in (("sha256", "b"), ("pages", [1]), ("pages", [0]),
                             ("pages", [3]), ("pages", [True]), ("evidence_quote", "inventado")):
            changed = copy.deepcopy(case)
            changed[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                verify_cases([changed], documents)

    def test_empty_duplicate_and_reserve_cases_are_rejected(self):
        control = {"id": "C1", "partition": "control"}
        for cases in ([], [control], [control, control], [{"id": "R1", "partition": "reserve"}]):
            with self.subTest(cases=cases), self.assertRaises(ValueError):
                verify_cases(cases, {})

    def test_existing_snapshot_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "snapshot"
            target.mkdir()
            (target / "marker").write_text("unchanged")
            with self.assertRaisesRegex(ValueError, "ya existe"):
                freeze(Path(temporary), target)
            self.assertEqual((target / "marker").read_text(), "unchanged")

    def test_changed_original_and_outside_path_are_rejected_before_extraction(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            dataset = root / "dataset"
            dataset.mkdir()
            (root / "pdfs").mkdir()
            (root / "pdfs/a.pdf").write_bytes(b"%PDF- altered original")
            source = {"id": 1, "selection_status": "pilot", "sha256": "0" * 64,
                      "local_path": "pdfs/a.pdf"}
            (dataset / "cases.jsonl").write_text('{"id":"C1","partition":"control"}\n')
            for path, message in (("pdfs/a.pdf", "alterado"), ("../outside.pdf", "fuera")):
                source["local_path"] = path
                (dataset / "sources.json").write_text(json.dumps({"sources": [source]}))
                with self.subTest(path=path), self.assertRaisesRegex(ValueError, message):
                    freeze(root, root / "snapshot", dataset)
                self.assertFalse((root / "snapshot").exists())


if __name__ == "__main__":
    unittest.main()
