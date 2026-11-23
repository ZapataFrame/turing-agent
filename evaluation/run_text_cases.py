"""Run a local development or reserved case partition against the complete text pipeline."""

import argparse
import asyncio
import json
import time

import aiohttp

from apps.backend.conversation import Conversation, InvalidAnswer
from apps.backend.ollama import Ollama, OllamaError
from ingestion.index import Index, load_documents
from scripts.check_m1_artifacts import PUBLIC


async def evaluate(args):
    path = PUBLIC / f"{args.partition}.jsonl"
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if args.case:
        cases = [case for case in cases if case["case_id"] in args.case]
        if {case["case_id"] for case in cases} != set(args.case):
            raise ValueError("A selected case is not in the chosen partition")
    index = Index(load_documents(require_reviewed=False))
    async with aiohttp.ClientSession(trust_env=False) as client:
        model = Ollama(client, args.ollama_url, args.model, args.timeout)
        if not await model.health():
            raise ValueError("Configured local model is unavailable")
        conversation = Conversation(index, model)
        for case in cases:
            started = time.perf_counter()
            summary = {"id": case["case_id"], "expected_status": case["expected_status"]}
            try:
                status, text, citations = await conversation.answer(case["question"], [])
                documents = [cite["document_id"] for cite in citations]
                summary.update(status=status, citations=documents, text=text,
                               status_match=status == case["expected_status"])
                if case["expected_status"] in {"answered", "conflict"}:
                    summary["expected_sources_found"] = set(case["expected_document_ids"]) <= set(documents)
            except (OllamaError, InvalidAnswer) as exc:
                summary["error"] = type(exc).__name__
            summary["wall_seconds"] = round(time.perf_counter() - started, 3)
            print(json.dumps(summary, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--partition", choices=["development", "reserved"], default="development")
    parser.add_argument("--case", action="append")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="phi4-mini:latest")
    parser.add_argument("--timeout", type=float, default=60)
    args = parser.parse_args()
    asyncio.run(evaluate(args))


if __name__ == "__main__":
    main()
