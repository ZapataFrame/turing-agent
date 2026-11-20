"""Technical review-record fixtures; no university facts or human approvals."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.corpus_review import ReviewError, _read_json, audit_reviews, document_digest


def technical_document(status="review_pending"):
    return {
        "document_id": "fixture-document",
        "version": "1.0.0",
        "content": "Technical review fixture, not university knowledge.",
        "source_url": "https://example.invalid/technical-fixture",
        "provenance": {"sha256": "a" * 64},
        "review_status": status,
    }


def technical_decision(document, verdict="approved"):
    return {
        "document_id": document["document_id"],
        "document_version": document["version"],
        "document_digest": document_digest(document),
        "decision": verdict,
        "reviewer": "fixture-reviewer-not-a-real-approval",
        "reviewed_at": "2000-01-01T00:00:00Z",
        "notes": "Technical fixture testing record consistency only.",
    }


def manifest(*decisions):
    return {"schema_version": "1.0.0", "decisions": list(decisions)}


class CorpusReviewTests(unittest.TestCase):
    def test_pending_corpus_is_valid_but_not_complete(self):
        document = technical_document()
        result = audit_reviews(manifest(), [document])
        self.assertEqual(result["pending"], [document["document_id"]])
        self.assertFalse(result["review_records_complete"])
        with self.assertRaisesRegex(ReviewError, "not fully reviewed"):
            audit_reviews(manifest(), [document], require_reviewed=True)

    def test_matching_record_and_explicit_status_pass_strict_check(self):
        document = technical_document("reviewed")
        record = manifest(technical_decision(document))
        before = copy.deepcopy((record, document))
        result = audit_reviews(record, [document], require_reviewed=True)
        self.assertTrue(result["review_records_complete"])
        self.assertEqual((record, document), before)

    def test_approval_does_not_silently_mark_pending_document_reviewed(self):
        document = technical_document()
        record = manifest(technical_decision(document))
        with self.assertRaisesRegex(ReviewError, "not fully reviewed"):
            audit_reviews(record, [document], require_reviewed=True)
        self.assertEqual(document["review_status"], "review_pending")

    def test_reviewed_marker_without_matching_approval_is_rejected(self):
        document = technical_document("reviewed")
        with self.assertRaisesRegex(ReviewError, "lacks a matching approval"):
            audit_reviews(manifest(), [document])
        with self.assertRaisesRegex(ReviewError, "lacks a matching approval"):
            audit_reviews(manifest(technical_decision(document, "rejected")), [document])

    def test_changes_to_content_source_or_capture_invalidate_record(self):
        original = technical_document("reviewed")
        record = manifest(technical_decision(original))
        changes = [
            lambda d: d.update(content="Changed technical fixture."),
            lambda d: d.update(source_url="https://example.invalid/another-fixture"),
            lambda d: d["provenance"].update(sha256="b" * 64),
        ]
        for change in changes:
            with self.subTest(change=change):
                changed = copy.deepcopy(original)
                change(changed)
                with self.assertRaisesRegex(ReviewError, "stale review digest"):
                    audit_reviews(record, [changed])

    def test_changed_document_version_is_rejected(self):
        document = technical_document("reviewed")
        record = manifest(technical_decision(document))
        document["version"] = "1.0.1"
        with self.assertRaisesRegex(ReviewError, "stale review version"):
            audit_reviews(record, [document])

    def test_duplicate_or_unknown_decisions_are_rejected(self):
        document = technical_document()
        decision = technical_decision(document)
        with self.assertRaisesRegex(ReviewError, "Duplicate review decision"):
            audit_reviews(manifest(decision, copy.deepcopy(decision)), [document])
        decision["document_id"] = "unknown-fixture"
        with self.assertRaisesRegex(ReviewError, "Unknown document"):
            audit_reviews(manifest(decision), [document])

    def test_rejection_remains_nonactivatable(self):
        document = technical_document()
        record = manifest(technical_decision(document, "rejected"))
        self.assertEqual(audit_reviews(record, [document])["rejected"], [document["document_id"]])
        with self.assertRaisesRegex(ReviewError, "not fully reviewed"):
            audit_reviews(record, [document], require_reviewed=True)

    def test_empty_corpus_and_duplicate_documents_are_rejected(self):
        with self.assertRaisesRegex(ReviewError, "at least one document"):
            audit_reviews(manifest(), [])
        document = technical_document()
        with self.assertRaisesRegex(ReviewError, "Duplicate corpus document"):
            audit_reviews(manifest(), [document, copy.deepcopy(document)])

    def test_timestamp_and_reviewer_are_validated(self):
        document = technical_document()
        for changes in ({"reviewed_at": "not-a-date"}, {"reviewed_at": "2000-99-99T00:00:00Z"},
                        {"reviewer": "   "}, {"notes": " "}):
            with self.subTest(changes=changes):
                decision = technical_decision(document)
                decision.update(changes)
                with self.assertRaisesRegex(ReviewError, "Invalid review manifest"):
                    audit_reviews(manifest(decision), [document])

    def test_digest_ignores_only_root_status_and_key_order(self):
        document = technical_document()
        reviewed = {**document, "review_status": "reviewed"}
        self.assertEqual(document_digest(document), document_digest(reviewed))
        self.assertEqual(document_digest(document), document_digest(dict(reversed(list(document.items())))))
        nested = copy.deepcopy(document)
        nested["provenance"]["review_status"] = "changed nested field"
        self.assertNotEqual(document_digest(document), document_digest(nested))
        with self.assertRaisesRegex(ReviewError, "canonically serialized"):
            document_digest({**document, "invalid_number": float("nan")})

    def test_json_file_rejects_duplicate_keys_and_nonfinite_numbers(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            for text in ('{"schema_version":"1","schema_version":"2"}', '{"x":NaN}'):
                with self.subTest(text=text):
                    path.write_text(text)
                    with self.assertRaises(ReviewError):
                        _read_json(path)
            path.write_text(json.dumps(manifest()))
            self.assertEqual(_read_json(path), manifest())


if __name__ == "__main__":
    unittest.main()
