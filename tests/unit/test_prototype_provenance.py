"""Prototype publication requires explicit, hash-bound provenance."""
import unittest
from ingestion.pdf_rag_store import _validate_review_metadata


class PrototypeProvenanceTests(unittest.TestCase):
    def metadata(self):
        record = {'source_type': 'synthetic_demo', 'prototype_scope': '0015-prototype-document-corpus',
                  'sha256': 'a' * 64, 'document_id': 'guide', 'version': '2.0.0',
                  'source_sha256': 'b' * 64}
        return {'title': 'Guide', 'publisher': 'Prototype team',
                'source_url': 'https://github.com/ZapataFrame/turing-agent/blob/main/docs/rag-sources/README.md',
                'source_type': 'synthetic_demo', 'retrieved_at': '2026-11-27T00:00:00+00:00',
                'sha256': 'a' * 64, 'manifest_provenance': [record]}

    def test_explicit_prototype_manifest_is_accepted(self):
        _validate_review_metadata(self.metadata())

    def test_missing_or_mismatched_authorization_is_rejected(self):
        for change in ({'sha256': 'c' * 64}, {'prototype_scope': ''}, {'version': ''}):
            with self.subTest(change=change):
                metadata = self.metadata()
                metadata['manifest_provenance'][0].update(change)
                with self.assertRaises(ValueError):
                    _validate_review_metadata(metadata)
        metadata = self.metadata()
        metadata.pop('manifest_provenance')
        with self.assertRaises(ValueError):
            _validate_review_metadata(metadata)
