"""Evaluate predefined multi-turn cases through the local kiosk HTTP API."""

import argparse
import asyncio
import json
from pathlib import Path
from time import perf_counter

from aiohttp.test_utils import TestClient, TestServer

from apps.backend.server import create_app
from apps.backend.settings import Config

CASES = Path(__file__).parent / "datasets/pdf-rag/kiosk-conversations.json"


def passed(case, response, citations):
    expected = case["references"]
    return (
        response.get("status") == case["status"]
        and all(fact.casefold() in response.get("text", "").casefold() for fact in case["facts"])
        and bool(expected) == bool(citations)
        and all(any(part in url for part in alternatives for url in citations) for alternatives in expected)
    )


async def evaluate(config, cases):
    kiosk = {"schema_version": "1.0.0", "kiosk_id": config.kiosk_id}
    rows = []
    async with TestClient(TestServer(create_app(config))) as client:
        health = await (await client.get("/api/health")).json()
        if not health["ollama_ready"] or not health["evidence_ready"]:
            raise RuntimeError("El catálogo PDF y el modelo local deben estar disponibles.")
        for case in cases:
            created = await client.post("/api/sessions", json=kiosk)
            created.raise_for_status()
            session = await created.json()
            base = kiosk | {key: session[key] for key in ("session_id", "generation_epoch")}
            for number, turn in enumerate(case["turns"], start=1):
                start = perf_counter()
                response = await client.post(
                    "/api/query", json=base | {"request_id": f"turn-{number}", "text": turn["question"]},
                )
                body = await response.json()
                urls = [source["source_url"] for source in body.get("citations", [])]
                row = {
                    "case": case["id"], "turn": number, "question": turn["question"],
                    "http_status": response.status, "status": body.get("status", body.get("code")),
                    "text": body.get("text", body.get("message")), "sources": urls,
                    "elapsed_ms": round(1000 * (perf_counter() - start), 1),
                    "passed": response.status == 200 and passed(turn, body, urls),
                }
                rows.append(row)
                print(f"{case['id']}:{number} {row['status']} {row['elapsed_ms']} ms "
                      f"{'OK' if row['passed'] else 'FAIL'}", flush=True)
            ended = await client.post("/api/session-command", json=base | {
                "command": "end_session", "command_id": "end",
            })
            ended.raise_for_status()
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--cases", type=Path, default=CASES)
    parser.add_argument("--ollama-url", default=Config.ollama_url)
    parser.add_argument("--case", action="append")
    args = parser.parse_args()
    if not (args.root / "catalog.sqlite3").is_file():
        parser.error("La ruta no contiene un catálogo PDF operativo.")
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    if args.case:
        cases = [case for case in cases if case["id"] in args.case]
    if not cases:
        parser.error("Selecciona al menos un caso.")
    config = Config(pdf_rag_root=str(args.root.resolve()), top_k=5, ollama_url=args.ollama_url)
    rows = asyncio.run(evaluate(config, cases))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    count = sum(row["passed"] for row in rows)
    print(f"{count}/{len(rows)} turnos con estado, texto y citas esperados")
    return int(count != len(rows))


if __name__ == "__main__":
    raise SystemExit(main())
