"""Evidence completeness and ranking controls for the isolated embedding pilot."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluation.compare_pilot_embeddings import LocalOllama, eligible, lexical_database, matches, prepare, query_text, rank, sha, summarize


class EmbeddingPilotTests(unittest.TestCase):
    def test_page_match_does_not_count_as_complete_evidence(self):
        chunk = {"sha256": "a", "page": 2, "text": "Un dato distinto"}
        case = {"sha256": "a", "pages": [2], "evidence_quote": "dato esperado"}
        self.assertTrue(matches(chunk, case, full=False))
        self.assertFalse(matches(chunk, case, full=True))
        self.assertFalse(matches(chunk | {"sha256": "b"}, case, full=False))

    def test_year_filter_uses_source_period_not_expected_answer(self):
        chunks = [{"id": 1, "period": "2025"}, {"id": 2, "period": "2026"}]
        self.assertEqual(eligible(chunks, "Admisión 2025"), {1})
        self.assertEqual(eligible(chunks, "Admisión 2028"), set())
        self.assertEqual(eligible(chunks, "Admisión"), {1, 2})

    def test_model_specific_query_recipe(self):
        self.assertEqual(query_text("bge-m3:567m-fp16", "pregunta"), "pregunta")
        self.assertIn("Instruct:", query_text("qwen3-embedding:0.6b-q8_0", "pregunta"))

    def test_embedding_response_rejects_zero_nan_wrong_dimension_and_cardinality(self):
        api = LocalOllama()
        for vectors in ([[0., 0.]], [[float("nan"), 1.]], [[1.]], []):
            with self.subTest(vectors=vectors), patch.object(api, "request", return_value={"embeddings": vectors}):
                with self.assertRaises(ValueError):
                    api.embed("fixture", ["question"], dimension=2)
        with patch.object(api, "request", return_value={"embeddings": [[3., 4.]]}):
            vectors, _ = api.embed("fixture", ["question"], dimension=2)
            self.assertEqual(vectors, [[.6, .8]])

    def test_rrf_and_vector_rank_are_bounded_and_period_filtered(self):
        chunks = [{"id": key, "title": "Convocatoria", "period": period, "text": body}
                  for key, period, body in ((1, "2025", "correo personal"), (2, "2026", "correo personal"),
                                             (3, "2025", "calendario escolar"))]
        with lexical_database(chunks) as db:
            result = rank(db, chunks, [[1., 0.], [1., 0.], [0., 1.]], [1., 0.], "correo personal 2025")
        self.assertEqual(result["vector"], [1, 3])
        self.assertEqual(result["lexical"][0], 1)
        self.assertEqual(result["hybrid"][0], 1)
        self.assertTrue(all(2 not in hits for hits in result.values()))

    def test_summary_does_not_turn_controls_into_positive_cases(self):
        chunks = [{"id": 1, "sha256": "a", "page": 1, "text": "correcto"}]
        positive = {"id": "P", "partition": "dev", "sha256": "a", "pages": [1], "evidence_quote": "correcto"}
        control = {"id": "C", "partition": "control"}
        rows = [{"case": case, "embedding": {"wall_ms": 2}, "search_ms": 1,
                 "rankings": {mode: [1] for mode in ("lexical", "vector", "hybrid")}}
                for case in (positive, control)]
        summary = summarize(rows, chunks)
        self.assertEqual(summary["modes"]["hybrid"]["positive_observations"], 1)
        self.assertEqual(summary["modes"]["hybrid"]["quote_hit_at_5"], 1)
        self.assertEqual(summary["modes"]["hybrid"]["control_observations_with_candidates"], 1)

    def test_preparation_rejects_altered_page_before_writing(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            sources = b'{"sources":[]}'
            cases = b''
            (root / "sources.json").write_bytes(sources)
            (root / "cases.jsonl").write_bytes(cases)
            (root / "page.txt").write_text("changed")
            info = {"sources_sha256": sha(sources), "cases_sha256": sha(cases),
                    "page_files": [{"path": "page.txt", "sha256": "0" * 64}]}
            (root / "snapshot.json").write_text(json.dumps(info))
            with self.assertRaisesRegex(ValueError, "alterada"):
                prepare(root, root / "common.json")
            self.assertFalse((root / "common.json").exists())


if __name__ == "__main__":
    unittest.main()
