"""Freeze selected local PDFs and verify page evidence without models or network."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata

DATASET = Path(__file__).resolve().parents[1] / "evaluation/datasets/pdf-pilot"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())


def verify_cases(cases, documents):
    if not cases:
        raise ValueError("El banco de casos está vacío")
    ids, positive = set(), 0
    for case in cases:
        key = case["id"]
        if key in ids:
            raise ValueError(f"Caso duplicado: {key}")
        ids.add(key)
        if case["partition"] == "control":
            if "sha256" in case or "pages" in case:
                raise ValueError(f"Control con evidencia positiva: {key}")
            continue
        if case["partition"] != "dev":
            raise ValueError("El piloto solo admite desarrollo y controles; no usa la reserva previa")
        pages = documents.get(case["sha256"])
        expected = case["pages"]
        quote = normalized(case["evidence_quote"])
        if pages is None or not expected or not quote:
            raise ValueError(f"Caso sin documento/página/evidencia: {key}")
        if any(type(page) is not int or not 1 <= page <= len(pages) for page in expected):
            raise ValueError(f"Página inexistente: {key}")
        if not any(quote in normalized(pages[page - 1]) for page in expected):
            raise ValueError(f"La evidencia no aparece en la página indicada: {key}")
        positive += 1
    if not positive:
        raise ValueError("Faltan casos positivos")


def freeze(root, output, dataset=DATASET):
    root, output = root.resolve(), output.resolve()
    if output.exists():
        raise ValueError("El destino ya existe; usa otro para no alterar la instantánea")
    sources_bytes = (dataset / "sources.json").read_bytes()
    cases_bytes = (dataset / "cases.jsonl").read_bytes()
    sources = json.loads(sources_bytes)["sources"]
    cases = [json.loads(line) for line in cases_bytes.decode().splitlines() if line.strip()]
    documents, records, ids = {}, [], set()
    for source in sources:
        if source["id"] in ids:
            raise ValueError("ID de fuente duplicado")
        ids.add(source["id"])
        if source["selection_status"] != "pilot":
            continue
        expected = source["sha256"]
        if not re.fullmatch(r"[0-9a-f]{64}", expected) or expected in documents:
            raise ValueError("Hash inválido o documento piloto duplicado")
        path = (root / source["local_path"]).resolve()
        if not path.is_relative_to(root / "pdfs"):
            raise ValueError("Original fuera del directorio de PDFs")
        data = path.read_bytes()
        if not data.startswith(b"%PDF-") or digest(data) != expected:
            raise ValueError(f"Original alterado: {source['id']}")
        text = subprocess.run(["pdftotext", "-layout", str(path), "-"], check=True,
                              capture_output=True, encoding="utf-8", timeout=60).stdout
        pages = text.split("\f")
        if pages and not pages[-1].strip():
            pages.pop()
        if not pages or not any(page.strip() for page in pages):
            raise ValueError(f"Documento sin texto: {source['id']}; requiere OCR")
        documents[expected] = pages
        records.append({"id": source["id"], "sha256": expected, "pages": len(pages),
                        "source_url": source["source_url"], "retrieved_at": source["retrieved_at"]})
    verify_cases(cases, documents)
    version = subprocess.run(["pdftotext", "-v"], check=True, capture_output=True,
                             text=True, timeout=10)
    snapshot = {"schema_version": "1.0", "sources_sha256": digest(sources_bytes),
                "cases_sha256": digest(cases_bytes), "extractor": (version.stderr or version.stdout).strip(),
                "note": "Texto base por página, sin fragmentación Docling, embeddings ni activación operativa.",
                "sources": records, "page_files": []}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        staging = Path(temporary) / "frozen"
        staging.mkdir()
        for sha, pages in documents.items():
            for number, page in enumerate(pages, 1):
                name = f"{sha}-p{number}.txt"
                data = page.encode("utf-8")
                (staging / name).write_bytes(data)
                snapshot["page_files"].append({"path": name, "sha256": digest(data)})
        (staging / "cases.jsonl").write_bytes(cases_bytes)
        (staging / "sources.json").write_bytes(sources_bytes)
        (staging / "snapshot.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
        staging.rename(output)
    return snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("runtime/pdf-selection"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        snapshot = freeze(args.root, args.output)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Piloto no preparado: {exc}\n")
    print(f"Piloto: {len(snapshot['sources'])} originales y {len(snapshot['page_files'])} páginas; evidencia comprobada")


if __name__ == "__main__":
    main()
