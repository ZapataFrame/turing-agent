"""Collect comparable passage candidates from the isolated PDF experiment."""

import argparse
import json
import re
import statistics
from pathlib import Path
from time import perf_counter, sleep

from ingestion.pdf_rag_ingest import OllamaEmbedder
from ingestion.pdf_rag_store import Store

CASES = Path(__file__).parent / "datasets/pdf-rag/cases.jsonl"


def relevant(hit, case):
    return (hit["sha256"] == case.get("sha256")
            and any(hit["page_start"] <= page <= hit["page_end"] for page in case.get("pages", [])))


def evaluate(store, embedder, cases):
    rows = []
    for case in cases:
        question = case["question"]
        years = tuple(sorted(set(re.findall(r"\b20\d{2}\b", question))))
        filters = {"period": years or None, "current": bool(re.search(r"\b(ahora|hoy)\b", question))}
        started = perf_counter()
        vector = embedder.query(question)
        hybrid = store.search(question, vector=vector, model=embedder.model, **filters)
        elapsed = (perf_counter() - started) * 1000
        lexical = store.search(question, mode="lexical", **filters)
        result = dict(case, hybrid_ms=round(elapsed, 3))
        for mode, search in (("hybrid", hybrid), ("lexical", lexical)):
            if mode == "hybrid" and search["mode"] != "hybrid":
                raise RuntimeError("The experimental index did not use hybrid retrieval")
            result[mode] = search["hits"]
            result[f"{mode}_source_page_match"] = any(relevant(hit, case) for hit in search["hits"])
        rows.append(result)
    return rows


def summarize(rows):
    metrics = {}
    for part in ("dev", "reserve", "control"):
        subset = [row for row in rows if row["partition"] == part]
        times = sorted(row["hybrid_ms"] for row in subset)
        if times:
            metrics[part] = {
                "cases": len(times),
                "p50_ms": statistics.median(times),
                "p95_ms": times[(95 * len(times) + 99) // 100 - 1],
            }
            if part == "control":
                metrics[part]["with_hybrid_candidates"] = sum(bool(row["hybrid"]) for row in subset)
            else:
                for mode in ("hybrid", "lexical"):
                    metrics[part][f"{mode}_candidate_source_page_matches"] = sum(
                        row[f"{mode}_source_page_match"] for row in subset
                    )
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--cases", type=Path, default=CASES)
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="qwen3-embedding:0.6b-q8_0")
    parser.add_argument("--wait-for-ingest", type=float, metavar="SECONDS")
    args = parser.parse_args()
    if args.wait_for_ingest is not None and not 0 <= args.wait_for_ingest <= 86400:
        parser.error("--wait-for-ingest debe estar entre 0 y 86400 segundos")
    cases = [json.loads(line) for line in args.cases.read_text(encoding="utf-8").splitlines() if line]
    if not cases or len({case["id"] for case in cases}) != len(cases):
        parser.error("Expected nonempty cases with unique IDs")
    store = Store(args.root, profile="experiment")
    if args.wait_for_ingest is not None:
        deadline = perf_counter() + args.wait_for_ingest
        while True:
            with store._connect() as db:
                pending = db.execute("SELECT count(*) FROM jobs WHERE status IN ('queued','running')").fetchone()[0]
            if not pending:
                break
            if perf_counter() >= deadline:
                parser.error(f"La ingesta todavía tiene {pending} trabajos pendientes")
            sleep(10)
    model = store.active_model()
    if model is None:
        parser.error("El catálogo experimental no tiene una generación vectorizada")
    embedder = OllamaEmbedder(args.ollama_url, args.model, dimension=model["dimension"])
    generation = store.current_generation()
    rows = evaluate(store, embedder, cases)
    metrics = summarize(rows)
    final_generation = store.current_generation()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"model": embedder.model, "generation_start": generation,
                                      "generation_end": final_generation, "metrics": metrics, "cases": rows},
                                     ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
