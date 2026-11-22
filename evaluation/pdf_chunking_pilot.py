"""Compare fixed and structural PDF chunks in an isolated BM25 experiment."""

import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from time import perf_counter

from ingestion.index import Index

CHUNK_LIMIT = 1000
TOP_K = 2
PREFERRED_BREAKS = (re.compile(r"\n\s*\n"), re.compile(r"[.!?…][»”\")]*\s+"))


def document_stream(blocks):
    """Build the single text stream shared by both methods and map offsets to blocks."""
    texts, spans = [], []
    start = 0
    for block in blocks:
        text = unicodedata.normalize("NFC", block["text"].replace("\r\n", "\n"))
        if not text.strip():
            continue
        if texts:
            texts.append("\n\n")
            start += 2
        end = start + len(text)
        spans.append({"start": start, "end": end, "page": block["page"], "section": block["section"]})
        texts.append(text)
        start = end
    if not spans:
        raise ValueError("Each document needs at least one nonempty block")
    return "".join(texts), spans


def structural_ranges(text, spans):
    start = 0
    end = 0
    section = spans[0]["section"]
    for i, span in enumerate(spans):
        # Assign the separator to the previous block so the original is reconstructible.
        block_end = spans[i + 1]["start"] if i + 1 < len(spans) else len(text)
        if end > start and (section != span["section"] or block_end - start > CHUNK_LIMIT):
            yield start, end, None
            start = end
        section = span["section"]
        while block_end - start > CHUNK_LIMIT:
            window = text[start:start + CHUNK_LIMIT]
            cut = None
            reason = "length"
            for pattern, kind in zip(PREFERRED_BREAKS, ("paragraph", "sentence")):
                matches = [match for match in pattern.finditer(window) if window[:match.start()].strip()]
                if matches:
                    cut, reason = matches[-1].end(), kind
                    break
            split = start + (cut or CHUNK_LIMIT)
            yield start, split, reason
            start = split
        # A hard cut at the very end of a block can leave only its separator.
        # In that case carry the separator into the next block's range.
        end = block_end if start < span["end"] else start
    if end > start:
        yield start, end, None


def make_fragments(document, method):
    text, spans = document_stream(document["blocks"])
    ranges = (
        ((start, min(start + CHUNK_LIMIT, len(text)), None)
         for start in range(0, len(text), CHUNK_LIMIT))
        if method == "A" else structural_ranges(text, spans)
    )
    expected_start = 0
    for start, end, reason in ranges:
        source_spans = [
            span | {"start": max(start, span["start"]), "end": min(end, span["end"])}
            for span in spans if span["start"] < end and start < span["end"]
        ]
        if start != expected_start or not 0 < end - start <= CHUNK_LIMIT:
            raise ValueError(f"{document['id']}: invalid {method} range {start}:{end}")
        if not source_spans:
            raise ValueError(f"{document['id']}: range {start}:{end} has no source span")
        expected_start = end
        yield {
            "document_id": document["id"],
            "title": document["title"],
            "period": document["period"],
            "source_url": document["source_url"],
            "sha256": document["sha256"],
            "version": document.get("version", document["sha256"]),
            "start": start,
            "end": end,
            "split_reason": reason,
            "source_spans": source_spans,
            "pages": sorted({span["page"] for span in source_spans}),
            "content": text[start:end],
        }
    if expected_start != len(text):
        raise ValueError(f"{document['id']}: incomplete {method} coverage")


def run_variant(documents, questions, method):
    started = perf_counter()
    fragments = {}
    indexed = {}
    for document in sorted(documents, key=lambda item: item["id"]):
        for fragment in make_fragments(document, method):
            key = f"{document['id']}:{fragment['start']}"
            if key in fragments:
                raise ValueError(f"Duplicate input fragment {key}")
            fragments[key] = fragment
            # BM25 tokenizes title plus content. Period contributes equally in both methods.
            index_title = f"{fragment['title']} {fragment['period'] or ''}"
            indexed[key] = dict(fragment, title=index_title, pilot_key=key)

    index = Index(indexed)
    index_ms = (perf_counter() - started) * 1000
    identified = {
        fragment_id: fragments[record["pilot_key"]] | {"fragment_id": fragment_id}
        for fragment_id, record in index.fragments.items()
    }
    rows, query_times = [], {}
    for case in questions:
        question = case["question"]
        started = perf_counter()
        matches = index.search(question, TOP_K)
        query_times[case["id"]] = (perf_counter() - started) * 1000
        hits = [
            {"rank": rank, "fragment_id": fragment_id}
            for rank, (fragment_id, _) in enumerate(matches, 1)
        ]
        total = sum(len(record["content"]) for _, record in matches)
        rows.append({
            "id": case["id"],
            "question": question,
            "hits": hits,
            "returned_characters": total,
        })
    ordered = sorted(identified.values(), key=lambda record: (record["document_id"], record["start"]))
    return {"fragments": ordered, "queries": rows}, {"index_ms": index_ms, "query_ms": query_times}


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    raw_input = args.input.read_bytes()
    data = json.loads(raw_input)
    questions = data["questions"]
    if not questions or len({case["id"] for case in questions}) != len(questions):
        parser.error("Expected nonempty questions with unique IDs")
    results = {
        "input_sha256": hashlib.sha256(raw_input).hexdigest(),
        "ranking": "bm25",
        "chunk_limit_characters": CHUNK_LIMIT,
        "top_k": TOP_K,
        "budget_characters": CHUNK_LIMIT * TOP_K,
        "variants": {},
    }
    timings = {}
    for method in ("A", "B"):
        results["variants"][method], timings[method] = run_variant(data["documents"], questions, method)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_json(args.output_dir / "results.json", results)
    write_json(args.output_dir / "timings.json", timings)


if __name__ == "__main__":
    main()
