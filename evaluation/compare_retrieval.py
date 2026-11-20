"""Compare lexical rankings on development retrieval labels without writing an index."""

import argparse
import json
import statistics
import time

from ingestion.index import Index, load_documents
from scripts.check_m1_artifacts import PUBLIC


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top-k", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args()
    index = Index(load_documents(require_reviewed=False))
    cases = [json.loads(line) for line in (PUBLIC / "development.jsonl").read_text(encoding="utf-8").splitlines()]
    for ranking in ("overlap", "bm25"):
        elapsed = []
        expected_total = hits = irrelevant = full_matches = answered = 0
        for case in cases:
            started = time.perf_counter()
            result = index.search(case["question"], args.top_k, ranking=ranking)
            elapsed.append((time.perf_counter() - started) * 1000)
            found = {doc["document_id"] for _, doc in result}
            expected = set(case["expected_document_ids"])
            if case["expected_status"] == "answered":
                answered += 1
                expected_total += len(expected)
                hits += len(found & expected)
                full_matches += expected <= found
                irrelevant += len(found - expected)
        print(json.dumps({
            "ranking": ranking, "top_k": args.top_k, "answered_cases": answered,
            "full_matches": full_matches, "expected_found": hits, "expected_total": expected_total,
            "additional_candidates_on_answered": irrelevant,
            "median_search_ms_all_cases": round(statistics.median(elapsed), 3),
        }))


if __name__ == "__main__":
    main()
