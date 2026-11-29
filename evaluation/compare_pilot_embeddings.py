"""Isolated, standard-library embedding comparison over frozen pilot pages."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import sqlite3
import statistics
import subprocess
import time
import unicodedata
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

MODELS = {"qwen3-embedding:0.6b-q8_0": "qwen-instruct", "bge-m3:567m-fp16": "plain"}
INSTRUCTION = "Given a question in Spanish, retrieve relevant evidence from public university documents that can answer the question."
STOPWORDS = frozenset("a al algo ante cada como con cual cuando de del desde donde el ella en entre era es esa ese esta este fue ha hay la las le les lo los me mi nos o para pero por porque que se si sin sobre son su sus te tu un una uno y yo".split())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2) + "\n").encode()


def normalize(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def words(text):
    text = "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c))
    return [word for word in re.findall(r"[^\W_]+", text) if word not in STOPWORDS]


def prepare(snapshot, output):
    info_bytes = (snapshot / "snapshot.json").read_bytes()
    info = json.loads(info_bytes)
    sources_bytes = (snapshot / "sources.json").read_bytes()
    cases_bytes = (snapshot / "cases.jsonl").read_bytes()
    if sha(sources_bytes) != info["sources_sha256"] or sha(cases_bytes) != info["cases_sha256"]:
        raise ValueError("Fuentes o casos difieren de la instantánea")
    sources = {r["sha256"]: r for r in json.loads(sources_bytes)["sources"] if r["selection_status"] == "pilot"}
    chunks = []
    for item in info["page_files"]:
        path = (snapshot / item["path"]).resolve()
        if not path.is_relative_to(snapshot.resolve()):
            raise ValueError("Página fuera de la instantánea")
        data = path.read_bytes()
        if sha(data) != item["sha256"]:
            raise ValueError("Página alterada")
        match = re.fullmatch(r"([0-9a-f]{64})-p([1-9][0-9]*)\.txt", item["path"])
        if not match or match[1] not in sources:
            raise ValueError("Nombre de página no trazable")
        source, page = sources[match[1]], int(match[2])
        tokens = data.decode("utf-8").split()
        start = 0
        while start < len(tokens):
            text = " ".join(tokens[start:start + 180])
            search_text = f"{source['title']} | {source['applicable_period']}\n{text}"
            chunks.append({"id": len(chunks) + 1, "sha256": match[1], "page": page,
                           "title": source["title"], "period": source["applicable_period"],
                           "text": text, "search_text": search_text, "text_sha256": sha(search_text.encode())})
            if start + 180 >= len(tokens):
                break
            start += 140
    cases = [json.loads(line) for line in cases_bytes.decode().splitlines() if line.strip()]
    if not chunks or not cases or len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Fragmentos o casos vacíos/duplicados")
    for case in cases:
        if case["partition"] == "dev" and not any(matches(c, case, full=True) for c in chunks):
            raise ValueError(f"La fragmentación pierde la evidencia del caso {case['id']}")
        if case["partition"] not in {"dev", "control"}:
            raise ValueError("Este piloto no usa reserva")
    common = {"recipe": "poppler-180-words-overlap40-page-v1", "snapshot_sha256": sha(info_bytes),
              "sources_sha256": info["sources_sha256"], "cases_sha256": info["cases_sha256"],
              "chunks": chunks, "cases": cases, "top_k": 5, "rrf_constant": 60}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as handle:
        handle.write(encoded(common))
    return common


def matches(chunk, case, *, full):
    page_ok = chunk["sha256"] == case.get("sha256") and chunk["page"] in case.get("pages", [])
    return page_ok and (not full or normalize(case["evidence_quote"]) in normalize(chunk["text"]))


def eligible(chunks, question):
    years = set(re.findall(r"\b20\d{2}\b", question))
    return {c["id"] for c in chunks if not years or years.intersection(re.findall(r"\b20\d{2}\b", c["period"]))}


def lexical_database(chunks):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE VIRTUAL TABLE passages USING fts5(title,section,body, tokenize='unicode61 remove_diacritics 2')")
    db.executemany("INSERT INTO passages(rowid,title,section,body) VALUES (?,?,?,?)",
                   ((c["id"], c["title"], c["period"], c["text"]) for c in chunks))
    return db


def rank(db, chunks, vectors, query, question):
    allowed = eligible(chunks, question)
    terms = sorted(set(words(question)))[:80]
    lexical = []
    if allowed and terms:
        marks = ",".join("?" for _ in allowed)
        lexical = [r[0] for r in db.execute(
            f"SELECT rowid FROM passages WHERE passages MATCH ? AND rowid IN ({marks}) "
            "ORDER BY bm25(passages,2.0,1.5,1.0),rowid LIMIT 20",
            (" OR ".join('"' + w + '"' for w in terms), *sorted(allowed)))]
    dense = [key for _, key in sorted(
        ((math.sumprod(vectors[c["id"] - 1], query), c["id"]) for c in chunks if c["id"] in allowed),
        key=lambda pair: (-pair[0], pair[1]))[:20]]
    scores = Counter()
    for ranking in (lexical, dense):
        for position, key in enumerate(ranking, 1):
            scores[key] += 1 / (60 + position)
    hybrid = sorted(scores, key=lambda key: (-scores[key], key))[:5]
    return {"lexical": lexical[:5], "vector": dense[:5], "hybrid": hybrid}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class LocalOllama:
    def __init__(self):
        # Fixed loopback, no proxy and no redirects to an external service.
        self.opener = build_opener(ProxyHandler({}), NoRedirect())

    def request(self, endpoint, payload=None):
        data = None if payload is None else json.dumps(payload, allow_nan=False).encode()
        req = Request("http://127.0.0.1:11434" + endpoint, data=data,
                      headers={"Content-Type": "application/json"})
        with self.opener.open(req, timeout=180) as response:
            raw = response.read(16 * 1024 * 1024 + 1)
        if len(raw) > 16 * 1024 * 1024:
            raise ValueError("Respuesta local demasiado grande")
        result = json.loads(raw)
        if "error" in result:
            raise ValueError(result["error"])
        return result

    def embed(self, model, texts, dimension=None):
        start = time.perf_counter()
        response = self.request("/api/embed", {"model": model, "input": texts, "truncate": False,
                                               "keep_alive": "5m", "options": {"num_ctx": 2048}})
        elapsed = (time.perf_counter() - start) * 1000
        vectors = response["embeddings"]
        if len(vectors) != len(texts):
            raise ValueError("Cardinalidad de vectores incorrecta")
        result = []
        for vector in vectors:
            if (not vector or (dimension and len(vector) != dimension)
                    or any(type(v) not in (float, int) or not math.isfinite(v) for v in vector)):
                raise ValueError("Vector inválido o dimensión incompatible")
            dimension = dimension or len(vector)
            norm = math.hypot(*vector)
            if not norm or not math.isfinite(norm):
                raise ValueError("Norma inválida")
            result.append([v / norm for v in vector])
        return result, {"wall_ms": elapsed, "total_duration_ns": response.get("total_duration"),
                        "load_duration_ns": response.get("load_duration"), "prompt_eval_count": response.get("prompt_eval_count")}


def query_text(model, text):
    return f"Instruct: {INSTRUCTION}\nQuery: {text}" if MODELS[model] == "qwen-instruct" else text


def distribution(values):
    ordered = sorted(values)
    return {"count": len(values), "p50_ms": round(statistics.median(values), 3),
            "p95_ms": round(ordered[math.ceil(.95 * len(ordered)) - 1], 3)}


def summarize(rows, chunks):
    byid = {c["id"]: c for c in chunks}
    positives = [r for r in rows if r["case"]["partition"] == "dev"]
    result = {"embedding_warm": distribution([r["embedding"]["wall_ms"] for r in rows]),
              "search_warm": distribution([r["search_ms"] for r in rows]),
              "retrieval_total_warm": distribution([r["embedding"]["wall_ms"] + r["search_ms"] for r in rows]),
              "modes": {}}
    for mode in ("lexical", "vector", "hybrid"):
        metrics = {"positive_observations": len(positives)}
        for full, label in ((False, "page"), (True, "quote")):
            for k in (1, 3, 5):
                metrics[f"{label}_hit_at_{k}"] = sum(any(matches(byid[key], r["case"], full=full)
                    for key in r["rankings"][mode][:k]) for r in positives) / len(positives)
            metrics[f"{label}_mrr_at_5"] = statistics.mean(next((1 / rank for rank, key in enumerate(r["rankings"][mode], 1)
                if matches(byid[key], r["case"], full=full)), 0) for r in positives)
        controls = [r for r in rows if r["case"]["partition"] == "control"]
        metrics["control_observations_with_candidates"] = sum(bool(r["rankings"][mode]) for r in controls)
        metrics["control_observations"] = len(controls)
        result["modes"][mode] = metrics
    return result


def run(common_path, output, model, repetitions):
    if output.exists() or output.with_suffix(".vectors.json").exists():
        raise ValueError("El resultado ya existe; usa otro destino")
    raw = common_path.read_bytes()
    common = json.loads(raw)
    chunks = common["chunks"]
    for number, chunk in enumerate(chunks, 1):
        if chunk["id"] != number or sha(chunk["search_text"].encode()) != chunk["text_sha256"]:
            raise ValueError("Fragmentos alterados o IDs no consecutivos")
    api = LocalOllama()
    installed = next((m for m in api.request("/api/tags")["models"] if m["name"] == model), None)
    if not installed or not re.fullmatch(r"[0-9a-f]{64}", installed["digest"]):
        raise ValueError(f"Falta el modelo local {model}")
    # The CLI stops only this experiment's model, not any other user's model.
    subprocess.run(["ollama", "stop", model], check=True, capture_output=True, timeout=30)
    first = next(c for c in common["cases"] if c["partition"] == "dev")
    cold, cold_timing = api.embed(model, [query_text(model, first["question"])])
    dimension = len(cold[0])
    resident_cold = api.request("/api/ps")
    vectors, build_timings = [], []
    for start in range(0, len(chunks), 4):
        batch, timing = api.embed(model, [c["search_text"] for c in chunks[start:start + 4]], dimension)
        vectors.extend(batch)
        build_timings.append(timing)
        print(f"{model}: {len(vectors)}/{len(chunks)} fragmentos", flush=True)
    rows = []
    with lexical_database(chunks) as db:
        for repeat in range(repetitions):
            for case in common["cases"]:
                vector, timing = api.embed(model, [query_text(model, case["question"])], dimension)
                start = time.perf_counter()
                rankings = rank(db, chunks, vectors, vector[0], case["question"])
                rows.append({"repeat": repeat + 1, "case": case, "embedding": timing,
                             "search_ms": (time.perf_counter() - start) * 1000, "rankings": rankings})
            print(f"{model}: pasada caliente {repeat + 1}/{repetitions}", flush=True)
    result = {"started_at_note": "Timestamp recorded at end; all timings use perf_counter",
              "recorded_at": datetime.now(timezone.utc).isoformat(), "model": installed,
              "recipe": MODELS[model], "dimension": dimension, "common_sha256": sha(raw),
              "options": {"num_ctx": 2048, "truncate": False, "document_batch_size": 4},
              "runtime": {"python": platform.python_version(), "platform": platform.platform(),
                          "sqlite": sqlite3.sqlite_version, "ollama": api.request("/api/version")},
              "license": api.request("/api/show", {"model": model}).get("license"),
              "cold_query": cold_timing, "resident_after_cold": resident_cold,
              "resident_after_warm": api.request("/api/ps"), "document_embedding_timings": build_timings,
              "summary": summarize(rows, chunks), "rows": rows,
              "limits": ["Four PDFs; development cases, no independent reserve or semantic human approval.",
                         "Poppler word windows, not product Docling extraction.",
                         "No answer generation, voice or avatar; controls measure candidates, not abstention.",
                         "Resident memory snapshots, not peak memory; one cold load per model."]}
    output.parent.mkdir(parents=True, exist_ok=True)
    vector_path = output.with_suffix(".vectors.json")
    with vector_path.open("xb") as handle:
        handle.write(encoded({"model_digest": installed["digest"], "common_sha256": sha(raw), "vectors": vectors}))
    with output.open("xb") as handle:
        handle.write(encoded(result))
    subprocess.run(["ollama", "stop", model], check=True, capture_output=True, timeout=30)
    print(json.dumps(result["summary"], indent=2), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--snapshot", type=Path, required=True)
    prep.add_argument("--output", type=Path, required=True)
    bench = sub.add_parser("run")
    bench.add_argument("--input", type=Path, required=True)
    bench.add_argument("--output", type=Path, required=True)
    bench.add_argument("--model", choices=MODELS, required=True)
    bench.add_argument("--repetitions", type=int, default=3)
    args = parser.parse_args()
    if args.command == "prepare":
        common = prepare(args.snapshot, args.output)
        print(f"Congelados {len(common['chunks'])} fragmentos y {len(common['cases'])} casos")
    else:
        if not 1 <= args.repetitions <= 10:
            parser.error("Repeticiones entre 1 y 10")
        run(args.input, args.output, args.model, args.repetitions)


if __name__ == "__main__":
    main()
