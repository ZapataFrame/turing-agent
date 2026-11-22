"""Freeze the three local PDFs and the development cases for the chunking experiment."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata


ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "docs/research/pdf-chunking-pilot-plan.md"
SOURCES = (
    ("C", "3d36c0f5e8619e2d", "Convocatoria de nuevo ingreso de ingeniería y licenciatura", "septiembre-diciembre 2026", 6),
    ("E", "4ce8d36a3a966d62", "Lineamientos de Eclass para profesores", "edición local con referencia a septiembre-diciembre 2017", 4),
    ("M", "31abafcd04f3aa52", "Mapa curricular de Licenciatura en Ingeniería Mecatrónica", "a partir de septiembre de 2024 según el mapa", 1),
)
CONTROL = "¿Qué fecha oficial de examen fija la convocatoria de septiembre–diciembre de 2026 para el ingreso de 2027?"
FIELDS = re.compile(r"\S(?:.*?\S)?(?=\s{2,}|$)")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def clean(text):
    return unicodedata.normalize("NFC", " ".join(text.replace("\u200b", "").split()))


def paragraphs(lines):
    return [clean(part) for part in re.split(r"\n\s*\n", "\n".join(lines)) if part.strip()]


def fields(line):
    return [(match.start(), match.group()) for match in FIELDS.finditer(line)]


def calendar_rows(lines):
    """Paper row ranges cover staggered cells in the frozen Poppler layout."""
    header = next(number for number, line in enumerate(lines) if clean(line) == "Etapa Fecha Lugar")
    body = lines[header + 1:]
    ranges = ((0, 2), (2, 5), (5, 8), (8, 11), (11, 14), (15, 16), (17, 20), (20, 23))
    if len(body) < 23 or "Inicio del Clases" not in body[21]:
        raise ValueError("La disposición extraída del calendario requiere nueva revisión")
    labels = ("Etapa", "Fecha", "Lugar")
    for start, end in ranges:
        columns = [[], [], []]
        for line in body[start:end]:
            for column, value in fields(line):
                columns[(column >= 45) + (column >= 70)].append(value)
        yield " | ".join(f"{label}: {clean(' '.join(values))}" for label, values in zip(labels, columns) if values)


def call_blocks(pages):
    section = "Programas y destinatarios"
    for page, raw in enumerate(pages, 1):
        raw = raw.split("\nUNIVERSIDAD POLITÉCNICA DE VICTORIA\n")[0]
        lines = raw.splitlines()
        if page == 6:
            start = next(i for i, line in enumerate(lines) if clean(line) == "Calendario General")
            for text in paragraphs(lines[:start]):
                yield page, section, text
            for row in calendar_rows(lines[start:]):
                yield page, "Calendario General", row
            continue
        text = "\n".join(lines)
        parts = re.split(r"(?m)^(?=\s*(?:I|II|III)\. [A-ZÁÉÍÓÚÑ])", text)
        for part in parts:
            part = part.strip()
            if not part:
                continue
            for block in paragraphs(part.splitlines()):
                if re.match(r"^(?:I|II|III)\. ", block):
                    section = clean(part.splitlines()[0])
                yield page, section, block


def eclass_blocks(pages):
    section = "Lineamientos de Eclass para profesores"
    for page, raw in enumerate(pages, 1):
        raw = raw.replace("\u200b", "")
        lines = [line for line in raw.splitlines() if "Lineamientos de Eclass | Para Profesores |" not in line]
        # Split sections and numbered steps while keeping wrapped lines with their numbered item.
        for part in re.split(r"(?m)^(?=[ \t]*\d+(?:\.\d+)*\))", "\n".join(lines)):
            if not part.strip():
                continue
            first = clean(part.strip().splitlines()[0])
            if re.match(r"^\d+(?:\.\d+)?\)", first):
                section = first
            yield page, section, clean(part)


def map_blocks(pages):
    """Recover columns from the horizontally aligned hour rows of this exact map."""
    lines = pages[0].splitlines()
    headings = ("Primer", "Segundo", "Tercer", "Cuarto", "Quinto", "Séptimo", "Octavo", "Noveno")
    centers = (9, 29, 46, 63, 83, 153, 171, 188)
    yield 1, "Encabezado del mapa", clean(" ".join(lines[:4]))
    yield 1, "Ciclos y encabezados", clean(" ".join(lines[4:11]))
    hours_rows = [
        i for i, line in enumerate(lines)
        if len(fields(line)) == len(centers) and all(value.isdecimal() for _, value in fields(line))
    ]
    if len(hours_rows) != 7:
        raise ValueError("La disposición extraída de la cuadrícula requiere nueva revisión")
    cells = [[] for _ in headings]
    annotations = []
    previous = 11
    for end in hours_rows:
        subjects = [[] for _ in headings]
        for line in lines[previous:end]:
            for column, value in fields(line):
                if 90 <= column < 143 or column >= 200:
                    annotations.append(value)
                else:
                    index = min(range(len(centers)), key=lambda i: abs(centers[i] - column - len(value) / 2))
                    subjects[index].append(value)
        for i, ((_, hours), subject) in enumerate(zip(fields(lines[end]), subjects)):
            if not subject:
                raise ValueError("Se perdió una celda de la cuadrícula")
            name = clean(" ".join(subject))
            for split, joined in (
                ("SOCIOEMOCIONA LES", "SOCIOEMOCIONALES"),
                ("INSTRUMENTACI ÓN", "INSTRUMENTACIÓN"),
            ):
                name = name.replace(split, joined)
            cells[i].append(f"{headings[i]} cuatrimestre | {name} | {hours} horas")
        previous = end + 1
    for heading, column in zip(headings, cells):
        for cell in column:
            yield 1, f"{heading} cuatrimestre", cell
    yield 1, "Anotaciones y estadías en columnas intermedias", clean(" | ".join(annotations))
    for text in paragraphs(lines[previous:]):
        yield 1, "Totales y pie del mapa", text


def questions(plan):
    cases = [
        {"id": case, "question": question, "expected": expected, "locator": locator}
        for case, question, expected, locator in re.findall(
            r"^\| ([CEM]\d) \| ([^|]+?) \| ([^|]+?) \| ([^|]+?) \|$", plan, flags=re.M
        )
    ]
    if len(cases) != 10 or CONTROL not in plan:
        raise ValueError("El banco del plan cambió y requiere cotejo")
    return cases + [{"id": "N1", "question": CONTROL, "expected": "Sin evidencia para 2027"}]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collection", type=Path, default=ROOT / "runtime/pdf-collection")
    parser.add_argument("--output", type=Path, default=ROOT / "runtime/chunking-pilot/input.json")
    args = parser.parse_args()

    manifest = [json.loads(line) for line in (args.collection / "manifest.jsonl").read_text().splitlines()]
    documents = []
    extractors = {"C": call_blocks, "E": eclass_blocks, "M": map_blocks}
    for key, prefix, title, period, count in SOURCES:
        records = [rec for rec in manifest if Path(rec["local_path"]).name.startswith(prefix)]
        if not records or len({rec["local_path"] for rec in records}) != 1:
            raise ValueError(f"{key}: copia inequívoca ausente")
        record = records[0]
        path = args.collection / record["local_path"]
        digest = sha256(path.read_bytes())
        if any(rec["sha256"] != digest for rec in records):
            raise ValueError(f"{key}: SHA-256 no coincide con el manifiesto")
        raw = subprocess.check_output(["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"]).decode("utf-8")
        pages = raw.split("\f")[:-1]
        if len(pages) != count or any(not page.strip() for page in pages):
            raise ValueError(f"{key}: conteo o texto de páginas inesperado")
        blocks = [
            {"page": page, "section": section, "text": text}
            for page, section, text in extractors[key](pages)
            if text
        ]
        if {block["page"] for block in blocks} != set(range(1, count + 1)):
            raise ValueError(f"{key}: página sin bloques en el piloto")
        documents.append({
            "id": key, "title": title, "period": period, "source_url": record["source_url"],
            "sha256": digest, "local_path": record["local_path"],
            "source_id": record["document_id"], "version": record["version"],
            "page_count": count, "blocks": blocks,
        })
    plan = PLAN.read_bytes()
    output = {
        "plan_sha256": sha256(plan),
        "documents": documents,
        "questions": questions(plan.decode("utf-8")),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(documents)} PDF y {len(output['questions'])} casos: {args.output}")


if __name__ == "__main__":
    main()
