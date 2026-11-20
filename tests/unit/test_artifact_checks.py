"""Regression tests for false-positive acceptance in the artifact checker."""

import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import check_m1_artifacts as checks


class ArtifactRejectionTests(unittest.TestCase):
    def test_empty_entities_are_rejected(self):
        original = checks.read_json

        def read_with_empty_entities(path):
            value = original(path)
            if path == checks.PUBLIC / "entities.json":
                value = {**value, "entities": []}
            return value

        with patch.object(checks, "read_json", side_effect=read_with_empty_entities):
            with self.assertRaisesRegex(ValueError, "Invalid entities"):
                checks.check_public(False)

    def test_each_case_partition_must_be_nonempty(self):
        original = Path.read_text
        for partition in ("development", "reserved"):
            with self.subTest(partition=partition):
                target = checks.PUBLIC / f"{partition}.jsonl"

                def read_with_empty_partition(path, *args, **kwargs):
                    return "" if path == target else original(path, *args, **kwargs)

                with patch.object(Path, "read_text", new=read_with_empty_partition):
                    with self.assertRaisesRegex(ValueError, "at least one case"):
                        checks.check_public(False)

    def test_answered_case_needs_expected_evidence_and_fact(self):
        validator = checks.validators([checks.PUBLIC / "case.schema.json"])["case.schema.json"]
        first_line = (checks.PUBLIC / "development.jsonl").read_text().splitlines()[0]
        valid_case = json.loads(first_line)
        self.assertEqual(valid_case["expected_status"], "answered")
        self.assertFalse(checks.errors_for(validator, valid_case))
        for field in ("expected_document_ids", "required_facts"):
            with self.subTest(field=field):
                invalid = copy.deepcopy(valid_case)
                invalid[field] = []
                self.assertTrue(checks.errors_for(validator, invalid))

    def test_entity_manifest_before_relationships_is_still_readable(self):
        path = checks.PUBLIC / "entities.json"
        original = checks.read_json
        data = original(path)
        data["version"] = "1.0.1"
        del data["relations"]
        with patch.object(checks, "read_json",
                          side_effect=lambda target: data if target == path else original(target)):
            checks.check_public(False)

    def test_relation_endpoints_types_and_evidence_must_resolve(self):
        path = checks.PUBLIC / "entities.json"
        original = checks.read_json
        changes = (
            ("to_entity_id", "missing", "Unresolved relation"),
            ("to_entity_id", "upv-campus-victoria", "Wrong entity types"),
            ("evidence", [{"document_id": "missing", "document_version": "1.0.0",
                           "source_location": "Technical fixture"}], "unresolved document"),
        )
        for field, value, message in changes:
            with self.subTest(field=field, value=value):
                data = original(path)
                data["relations"][0][field] = value
                with patch.object(checks, "read_json",
                                  side_effect=lambda target: data if target == path else original(target)):
                    with self.assertRaisesRegex(ValueError, message):
                        checks.check_public(False)

    def test_source_dates_must_precede_or_match_consultation(self):
        document = checks.read_json(checks.PUBLIC / "documents/upv-admission-call-2025.json")
        document["published_at"] = "2099-01-01"
        with self.assertRaisesRegex(ValueError, "after consultation"):
            checks.check_document_dates(document)
        document["published_at"] = None
        document["validity"]["applicable_period"] = None
        with self.assertRaisesRegex(ValueError, "historical document without a period"):
            checks.check_document_dates(document)

    def test_unknown_capture_selection_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown document for capture"):
            checks.check_public(False, capture_ids=["missing"])

    def test_references_must_resolve_to_corpus_version(self):
        original = checks.read_json

        def read_with_stale_version(path):
            value = original(path)
            if path == checks.PUBLIC / "entities.json":
                value = copy.deepcopy(value)
                value["entities"][0]["evidence"][0]["document_version"] = "0.0.0"
            return value

        with patch.object(checks, "read_json", side_effect=read_with_stale_version):
            with self.assertRaisesRegex(ValueError, "version mismatch"):
                checks.check_public(False)


if __name__ == "__main__":
    unittest.main()
