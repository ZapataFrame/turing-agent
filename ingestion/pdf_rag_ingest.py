"""Prepare PDF evidence and vectors for the local RAG catalogs."""

import argparse
from collections import defaultdict
from contextlib import closing, contextmanager
from hashlib import sha256
from importlib.metadata import version as library_version
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .pdf_rag_store import Store


REPO = Path(__file__).resolve().parents[1]
ASSETS = REPO / "runtime" / "rag-assets"
MODEL = "qwen3-embedding:0.6b-q8_0"
OLLAMA_URL = "http://127.0.0.1:11434"
RECIPE = "upv-qwen3-retrieval-v1"
QUERY_INSTRUCTION = "Given a question in Spanish, retrieve relevant evidence from public university documents that can answer the question."
BATCH_SIZE = 16
TARGET_TOKENS = 350
MAX_TOKENS = 500
MAX_PAGES = 300
DEFAULT_DOCUMENT_TIMEOUT = 180
MAX_PDF_BYTES = 50 * 1024 * 1024
CHECKPOINT_VERSION = 1


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class OllamaEmbedder:
    """Direct loopback client shared by ingestion and query retrieval."""

    def __init__(self, url=OLLAMA_URL, name=MODEL, *, dimension=None, timeout=60, attempts=3):
        endpoint = urlsplit(url)
        try:
            local = ipaddress.ip_address(endpoint.hostname or "").is_loopback
        except ValueError:
            local = endpoint.hostname == "localhost"
        if (
            not local or endpoint.scheme != "http" or endpoint.username is not None
            or endpoint.path not in {"", "/"} or endpoint.query or endpoint.fragment
            or not endpoint.port
        ):
            raise ValueError("Ollama requiere una dirección HTTP de loopback con puerto")
        # Avoid proxy settings and DNS for the localhost spelling.
        self.url = f"http://127.0.0.1:{endpoint.port}" if endpoint.hostname == "localhost" else url.rstrip("/")
        self.name = name
        self.timeout = timeout
        self.attempts = attempts
        self.opener = build_opener(ProxyHandler({}), NoRedirect())
        models = self.request("/api/tags").get("models", [])
        installed = next((m for m in models if m.get("name") == name), None)
        if not installed or not re.fullmatch(r"[0-9a-f]{64}", installed.get("digest", "")):
            raise ValueError(f"El modelo {name} no está instalado localmente con digest verificable")
        self.model = {
            "name": name, "digest": installed["digest"], "recipe": RECIPE,
            "ollama_version": self.request("/api/version").get("version", "unknown"),
            "quantization": installed.get("details", {}).get("quantization_level"),
        }
        self.model["dimension"] = dimension or len(self.encode(["Universidad Politécnica de Victoria"])[0])

    def request(self, endpoint, payload=None):
        raw = None if payload is None else json.dumps(payload, allow_nan=False).encode()
        request = Request(self.url + endpoint, data=raw, headers={"Content-Type": "application/json"})
        for attempt in range(self.attempts):
            try:
                with self.opener.open(request, timeout=self.timeout) as response:
                    data = response.read(16 * 1024 * 1024 + 1)
                if len(data) > 16 * 1024 * 1024:
                    raise ValueError("Ollama excedió el límite de respuesta")
                return json.loads(data)
            except HTTPError as exc:
                if exc.code not in {429, 502, 503, 504} or attempt + 1 == self.attempts:
                    raise ValueError(f"Ollama rechazó {endpoint} con HTTP {exc.code}") from exc
            except (URLError, TimeoutError) as exc:
                if attempt + 1 == self.attempts:
                    raise ValueError("Ollama local no está disponible") from exc
            time.sleep(0.25 * 2**attempt)

    def verify_model(self):
        """Recheck the installed identity before reusing a cached query client."""
        models = self.request("/api/tags").get("models", [])
        installed = next((entry for entry in models if entry.get("name") == self.name), None)
        if (installed is None or installed.get("digest") != self.model["digest"]
                or installed.get("remote_model") or installed.get("remote_host")):
            raise ValueError("El modelo de embeddings instalado cambió; revisa el catálogo y reindexa si corresponde")

    def encode(self, texts):
        if not texts or len(texts) > BATCH_SIZE or not all(isinstance(t, str) and t.strip() for t in texts):
            raise ValueError("Lote de embeddings inválido")
        response = self.request("/api/embed", {"model": self.name, "input": texts, "truncate": False})
        vectors = response.get("embeddings")
        if not isinstance(vectors, list) or len(vectors) != len(texts):
            raise ValueError("Ollama devolvió una cardinalidad de embeddings incorrecta")
        dimension = self.model.get("dimension")
        normalized = []
        for vector in vectors:
            if not isinstance(vector, list) or not vector or (dimension and len(vector) != dimension):
                raise ValueError("Ollama devolvió una dimensión de embedding incorrecta")
            if any(type(v) not in (int, float) or not math.isfinite(v) for v in vector):
                raise ValueError("Ollama devolvió valores de embedding inválidos")
            norm = math.hypot(*vector)
            if norm <= 0 or not math.isfinite(norm):
                raise ValueError("Ollama devolvió un embedding con norma inválida")
            normalized.append([v / norm for v in vector])
        return normalized

    def query(self, text):
        return self.encode([f"Instruct: {QUERY_INSTRUCTION}\nQuery: {text}"])[0]


def clean(text):
    return re.sub(r"\s+", " ", text.replace("\u200b", "")).strip()


def split_unit(text, fits):
    """Prefer sentence and word boundaries, with a hard limit for indivisible text."""
    if fits(text):
        return [text]
    parts = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        if fits(sentence):
            parts.append(sentence)
            continue
        group = ""
        for word in sentence.split():
            proposed = f"{group} {word}".strip()
            if fits(proposed):
                group = proposed
                continue
            if group:
                parts.append(group)
                group = ""
            while not fits(word):
                left, right = 1, len(word)
                while left < right:
                    middle = (left + right + 1) // 2
                    if fits(word[:middle]):
                        left = middle
                    else:
                        right = middle - 1
                parts.append(word[:left])
                word = word[left:]
            group = word
        if group:
            parts.append(group)
    return parts


def make_chunks(elements, metadata, count_tokens):
    title = clean(str(metadata.get("title") or ""))[:180]
    period = clean(str(metadata.get("period") or ""))[:100]
    chunks = []
    pending = []

    def prefix(section):
        return " | ".join(part for part in (title, period, section[:180]) if part)

    def context(section, text):
        before = prefix(section)
        return f"{before}\n{text}" if before else text

    def emit():
        if not pending:
            return
        first = pending[0]
        text = "\n".join(item["text"] for item in pending)
        search_text = context(first["section"], text)
        chunks.append({
            "page_start": min(item["page_start"] for item in pending),
            "page_end": max(item["page_end"] for item in pending),
            "section": first["section"], "text": text, "search_text": search_text,
            "kinds": sorted({item["kind"] for item in pending}),
            "token_count": count_tokens(search_text),
            "locators": list(dict.fromkeys(p for item in pending for p in item["locators"])),
        })
        pending.clear()

    for item in elements:
        section = item["section"]
        if item["kind"] == "table":
            emit()
        for part in split_unit(item["text"], lambda t: count_tokens(context(section, t)) <= MAX_TOKENS):
            combined = "\n".join([*(p["text"] for p in pending), part])
            if pending and (
                pending[-1]["section"] != section or pending[-1]["page_end"] != item["page_start"]
                or count_tokens(context(section, combined)) > TARGET_TOKENS
            ):
                emit()
            pending.append(item | {"text": part})
        if item["kind"] == "table":
            emit()
    emit()
    if not chunks or any(not 1 <= item["token_count"] <= MAX_TOKENS for item in chunks):
        raise ValueError("No se obtuvieron fragmentos dentro del límite de tokens")
    return chunks


def docling_table(item, doc):
    """Repeat each column's heading beside its value when vectorizing rows."""
    frame = item.export_to_dataframe(doc=doc)
    columns = [clean(str(column)) for column in frame.columns]
    meaningful = any(name and not name.isdecimal() for name in columns)
    for row in frame.itertuples(index=False, name=None):
        cells = []
        previous = None
        for heading, value in zip(columns, row, strict=True):
            value = clean(str(value)) if value is not None else ""
            pair = (heading, value)
            if value and pair != previous:
                cells.append(f"{heading}: {value}" if meaningful and heading else value)
                previous = pair
        if cells:
            yield " | ".join(cells)


class DoclingExtractor:
    def __init__(self, assets, document_timeout=DEFAULT_DOCUMENT_TIMEOUT):
        models = assets / "docling-models"
        tessdata = assets / "tessdata"
        if not models.is_dir() or not all((tessdata / name).is_file() for name in ("spa.traineddata", "osd.traineddata")):
            raise ValueError("Faltan los recursos locales de Docling u OCR español")
        os.environ.update({
            "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
            "TESSDATA_PREFIX": str(tessdata.resolve()),
        })
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption

        options = PdfPipelineOptions(
            artifacts_path=models.resolve(), do_ocr=False, do_table_structure=True,
            enable_remote_services=False, document_timeout=document_timeout,
            accelerator_options=AcceleratorOptions(num_threads=3, device=AcceleratorDevice.CPU),
        )
        def converter(pipeline):
            return DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline)})

        self.text_converter = converter(options.model_copy(update={"do_ocr": False}))
        self.version = library_version("docling")

    def extract(self, path):
        from docling.datamodel.base_models import ConversionStatus
        from docling_core.types.doc import TableItem

        # Preflight embedded text page by page. Documents with a usable text layer
        # still go through layout and table parsing, but skip image-region OCR.
        try:
            native = subprocess.run(["pdftotext", "-enc", "UTF-8", str(path), "-"],
                                    check=True, capture_output=True, timeout=15).stdout.decode("utf-8")
            pages = native.split("\f")[:-1]
        except (OSError, ValueError, subprocess.SubprocessError):
            pages = []
        use_ocr = not pages or any(len(clean(page)) < 120 for page in pages)
        # Run layout once on the embedded layer when possible. Whole-page OCR
        # fills pages without usable extracted text using their original locator.
        result = self.text_converter.convert(path, max_num_pages=MAX_PAGES, max_file_size=MAX_PDF_BYTES,
                                             raises_on_error=False)
        if result.status not in {ConversionStatus.SUCCESS, ConversionStatus.PARTIAL_SUCCESS}:
            details = "; ".join(clean(error.error_message) for error in result.errors)
            raise ValueError(f"Docling no pudo abrir el PDF ({result.status.value}) {details[:500]}")
        doc = result.document
        total = result.input.page_count
        headings = []
        elements = []
        for item, depth in doc.iterate_items():
            label = str(getattr(item, "label", ""))
            if label in {"page_header", "page_footer", "picture"}:
                continue
            provisions = getattr(item, "prov", [])
            pages = sorted({p.page_no for p in provisions})
            if not pages:
                continue
            body = clean(getattr(item, "text", ""))
            if label in {"title", "section_header"} and body:
                level = max(1, int(getattr(item, "level", depth)))
                headings = [(d, section) for d, section in headings if d < level]
                headings.append((level, body))
            section = " / ".join(text for _, text in headings) or "Contenido"
            rows = list(docling_table(item, doc)) if isinstance(item, TableItem) else [body]
            for text in rows:
                if text:
                    elements.append({
                        "page_start": pages[0], "page_end": pages[-1], "section": section,
                        "kind": "table" if isinstance(item, TableItem) else label,
                        "locators": [str(item.self_ref)], "text": text,
                    })
        covered = {page for element in elements for page in range(element["page_start"], element["page_end"] + 1)}
        missing = sorted(set(range(1, total + 1)) - covered)
        ocr_pages = []
        warnings = [clean(error.error_message)[:300] for error in result.errors]
        if use_ocr:
            for number in missing:
                try:
                    text = page_ocr(path, number)
                except (OSError, subprocess.SubprocessError) as exc:
                    warnings.append(f"OCR p. {number}: {type(exc).__name__}")
                    continue
                if text:
                    elements.append({"page_start": number, "page_end": number, "section": "OCR por revisar",
                                     "kind": "ocr", "locators": [f"page:{number}"], "text": text})
                    ocr_pages.append(number)
        if not elements:
            raise ValueError("El PDF no contiene texto extraíble con Docling y OCR")
        elements.sort(key=lambda item: item["page_start"])
        return {
            "page_count": total, "elements": elements,
            "extraction": {
                "engine": f"docling {self.version}", "ocr": "Tesseract spa, página completa" if ocr_pages else "Capa de texto del PDF",
                "ocr_pages": ocr_pages, "missing_pages": sorted(set(missing) - set(ocr_pages)),
                "status": result.status.value, "warnings": warnings,
            },
        }


def page_ocr(path, page):
    with TemporaryDirectory() as directory:
        out = Path(directory) / "page"
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-scale-to", "2200",
                        "-singlefile", "-png", str(path), str(out)], check=True,
                       capture_output=True, timeout=20)
        text = subprocess.run(["tesseract", str(out.with_suffix(".png")), "stdout", "-l", "spa"],
                              check=True, capture_output=True, timeout=35).stdout.decode("utf-8")
    return clean(text)


def process(store, job, extractor, embedder, count_tokens):
    identifier = job["id"]
    checkpoint = job.get("checkpoint") or {}
    if checkpoint.get("schema") != CHECKPOINT_VERSION:
        checkpoint = {"schema": CHECKPOINT_VERSION}
    if "parsed" not in checkpoint:
        checkpoint["parsed"] = extractor.extract(Path(job["path"]))
        store.set_stage(identifier, "extracted", checkpoint)
    parsed = checkpoint["parsed"]
    if "chunks" not in checkpoint:
        checkpoint["chunks"] = make_chunks(parsed["elements"], job["metadata"], count_tokens)
        store.set_stage(identifier, "chunked", checkpoint)
    chunks = checkpoint["chunks"]
    if checkpoint.get("model") != embedder.model:
        checkpoint.update({"model": embedder.model, "vectors": []})
    vectors = checkpoint["vectors"]
    previous = store.embedding_cache(embedder.model, {c["search_text"] for c in chunks[len(vectors):]})
    for start in range(len(vectors), len(chunks), BATCH_SIZE):
        texts = [c["search_text"] for c in chunks[start:start + BATCH_SIZE]]
        to_embed = list(dict.fromkeys(text for text in texts if text not in previous))
        if to_embed:
            previous.update(zip(to_embed, embedder.encode(to_embed), strict=True))
        vectors.extend(previous[text] for text in texts)
        store.set_stage(identifier, "vectorizing", checkpoint)
    extraction = parsed["extraction"]
    published = store.finish(
        identifier, [chunk | {"vector": vector} for chunk, vector in zip(chunks, vectors, strict=True)],
        embedder.model, page_count=parsed["page_count"], extraction=extraction | {"elements": parsed["elements"]}, auto_publish=True,
    )
    return extraction, published


def manifest_batch(store, manifest, *, digest=None):
    grouped = defaultdict(list)
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            if digest is None or record.get("sha256") == digest:
                grouped[record["local_path"]].append(record)
    if digest is not None and not grouped:
        raise ValueError("No hay una publicación con ese SHA-256 en el manifiesto")
    base = manifest.parent.resolve()
    batch = store.create_batch()
    results = []
    for relative, records in grouped.items():
        path = (base / relative).resolve()
        result = {"file": relative, "provenances": len(records)}
        try:
            if not path.is_relative_to(base) or path.suffix.lower() != ".pdf":
                raise ValueError("Ruta de PDF fuera de la colección")
            with path.open("rb") as f:
                digest = sha256()
                if path.stat().st_size > MAX_PDF_BYTES:
                    raise ValueError("El PDF supera 50 MiB")
                while data := f.read(1024 * 1024):
                    digest.update(data)
            if any(record.get("sha256") != digest.hexdigest() for record in records):
                raise ValueError("El hash del archivo difiere del manifiesto")
            record = records[0]
            title = record.get("title") or path.stem
            explicit_years = sorted(set(re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", title)))
            period = record.get("period") or (" / ".join(explicit_years) if explicit_years else None)
            metadata = {
                "title": title, "period": period,
                "period_source": "manifest" if record.get("period") else ("title" if period else None),
                "sha256": digest.hexdigest(), "source_url": record.get("source_url"),
                "publisher": record.get("publisher"), "source_type": record.get("source_type"),
                "retrieved_at": record.get("retrieved_at"), "validity": record.get("validity", "unknown"),
                "original_name": path.name,
                "aliases": [r["source_url"] for r in records if r.get("source_url")],
                "manifest_provenance": records,
            }
            result.update(store.add_pdf(batch, path, metadata))
        except (OSError, ValueError) as exc:
            result["error"] = str(exc)
            store.reject_item(batch, Path(relative).name, result["error"])
        results.append(result)
    return {"batch_id": batch, "entries": sum(map(len, grouped.values())), "files": len(grouped), "items": results}


@contextmanager
def worker_lock(root):
    """Use a dedicated SQLite lock to allow one worker per catalog across platforms."""
    with closing(sqlite3.connect(root / "worker-lock.sqlite", timeout=0)) as lock:
        try:
            lock.execute("BEGIN EXCLUSIVE")
        except sqlite3.OperationalError as exc:
            raise ValueError("Ya existe un trabajador para este catálogo") from exc
        yield


def work(store, args):
    from tokenizers import Tokenizer

    tokenizer_path = args.assets / "qwen3-embedding-tokenizer" / "tokenizer.json"
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    with worker_lock(store.root):
        store.recover()
        extractor = DoclingExtractor(args.assets, args.document_timeout)
        embedder = None
        while True:
            if embedder is None:
                try:
                    embedder = OllamaEmbedder(args.ollama)
                except (OSError, ValueError) as exc:
                    if not args.watch:
                        raise
                    print(exc, file=sys.stderr, flush=True)
                    time.sleep(5)
                    continue
            job = store.claim(args.first)
            if job is None:
                if not args.watch:
                    return
                time.sleep(1)
                continue
            start = time.monotonic()
            print(f"Trabajo {job['id']}: procesando", flush=True)
            try:
                _, published = process(store, job, extractor, embedder, lambda text: len(tokenizer.encode(text).ids))
            except (OSError, RuntimeError, ValueError) as exc:
                store.fail(job["id"], clean(str(exc))[:1500] or type(exc).__name__)
                print(f"Trabajo {job['id']}: {type(exc).__name__}: {clean(str(exc))[:300]}", file=sys.stderr, flush=True)
            else:
                outcome = {True: "publicado", False: "error de publicación, consulta el lote",
                           None: "procesado, pendiente de procedencia pública"}[published]
                print(f"Trabajo {job['id']}: {outcome} ({time.monotonic() - start:.1f} s)", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    manifest = commands.add_parser("import-manifest")
    manifest.add_argument("manifest", type=Path)
    manifest.add_argument("--report", type=Path)
    manifest.add_argument("--sha256", help="Importa únicamente el PDF con este SHA-256 completo")
    worker = commands.add_parser("worker")
    worker.add_argument("--assets", type=Path, default=ASSETS)
    worker.add_argument("--ollama", default=OLLAMA_URL)
    worker.add_argument("--watch", action="store_true")
    worker.add_argument("--document-timeout", type=int, default=DEFAULT_DOCUMENT_TIMEOUT,
                        metavar="SECONDS", help="Presupuesto de Docling por PDF (predeterminado: 180 segundos)")
    worker.add_argument("--first", action="append", default=[], metavar="SHA256_PREFIX")
    args = parser.parse_args(argv)
    if getattr(args, "first", None) and any(not re.fullmatch(r"[0-9a-f]{4,64}", prefix) for prefix in args.first):
        parser.error("--first requiere prefijos SHA-256 hexadecimales")
    if args.command == "worker" and args.document_timeout < 1:
        parser.error("--document-timeout debe ser mayor que cero")
    if getattr(args, "sha256", None) and not re.fullmatch(r"[0-9a-f]{64}", args.sha256):
        parser.error("--sha256 requiere 64 caracteres hexadecimales en minúsculas")
    root = args.root or REPO / "runtime/rag-operational"
    try:
        store = Store(root)
        if args.command == "import-manifest":
            report = manifest_batch(store, args.manifest, digest=args.sha256)
            if args.report:
                args.report.parent.mkdir(parents=True, exist_ok=True)
                args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({k: v for k, v in report.items() if k != "items"}, ensure_ascii=False))
            return int(any(item.get("error") for item in report["items"]))
        work(store, args)
    except (OSError, ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
