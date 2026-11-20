"""Reject missing or inconsistent provenance mappings in the source catalog."""

import copy
import unittest
from unittest.mock import patch

from scripts import check_m1_artifacts as checks


class SourceCatalogTests(unittest.TestCase):
    def setUp(self):
        self.documents = {"fixture-document": {"source_url": "https://example.invalid/public", "publisher": "Technical fixture"}}
        self.catalog = {"schema_version": "1.0.0", "sources": [{
            "source_id": "fixture-source", "source_url": "https://example.invalid/public",
            "publisher": "Technical fixture", "access": "public_without_credentials",
            "document_ids": ["fixture-document"], "status": "captured_review_pending"}]}

    def check(self, catalog):
        original = checks.read_json
        def read(path):
            return catalog if path == checks.ROOT / "config/sources.json" else original(path)
        with patch.object(checks, "read_json", side_effect=read):
            return checks.check_source_catalog(self.documents)

    def test_document_source_and_publisher_must_match(self):
        self.assertEqual(self.check(self.catalog), 1)
        for field, value in (("source_url", "https://example.invalid/different"), ("publisher", "Different fixture")):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.catalog)
                changed["sources"][0][field] = value
                with self.assertRaisesRegex(ValueError, "mismatch"):
                    self.check(changed)

    def test_missing_document_mapping_is_rejected(self):
        changed = copy.deepcopy(self.catalog)
        changed["sources"][0].update(document_ids=[], status="candidate_not_read")
        with self.assertRaisesRegex(ValueError, "matching source-catalog"):
            self.check(changed)

    def test_uncaptured_source_cannot_list_documents(self):
        for status in ("candidate_not_read", "access_failed"):
            with self.subTest(status=status):
                changed = copy.deepcopy(self.catalog)
                changed["sources"][0]["status"] = status
                with self.assertRaisesRegex(ValueError, f"{status} source cannot list documents"):
                    self.check(changed)

    def test_duplicate_source_id_is_rejected(self):
        changed = copy.deepcopy(self.catalog)
        duplicate = copy.deepcopy(changed["sources"][0])
        duplicate.update(source_url="https://example.invalid/another", document_ids=[], status="candidate_not_read")
        changed["sources"].append(duplicate)
        with self.assertRaisesRegex(ValueError, "Duplicate source"):
            self.check(changed)


if __name__ == "__main__":
    unittest.main()
