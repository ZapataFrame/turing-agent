#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
SRC_DIR="$ROOT/docs/rag-sources"
OUT_DIR="$ROOT/runtime/rag-pdfs"
mkdir -p "$OUT_DIR"

if [ "$#" -gt 0 ]; then
  FILES=("$@")
else
  shopt -s nullglob
  FILES=("$SRC_DIR"/[0-9]*.tex)
fi

if [ "${#FILES[@]}" -eq 0 ]; then
  echo "No .tex files found to compile." >&2
  exit 1
fi

TMP_DIR="$(mktemp -d)"
cleanup() {
  rm -rf "$TMP_DIR"
  # Limpiar cualquier archivo auxiliar residual en runtime/rag-pdfs/
  rm -f "$OUT_DIR"/*.aux "$OUT_DIR"/*.log "$OUT_DIR"/*.out "$OUT_DIR"/*.toc \
        "$OUT_DIR"/*.fls "$OUT_DIR"/*.fdb_latexmk "$OUT_DIR"/*.xdv "$OUT_DIR"/*.synctex.gz
}
trap cleanup EXIT

for f in "${FILES[@]}"; do
  base="$(basename "$f" .tex)"
  echo "=== Compiling $base (XeLaTeX, 2 passes) ==="
  TEXINPUTS="$SRC_DIR:$SRC_DIR/assets:" xelatex -interaction=nonstopmode -halt-on-error -output-directory="$TMP_DIR" "$f" >/dev/null
  TEXINPUTS="$SRC_DIR:$SRC_DIR/assets:" xelatex -interaction=nonstopmode -halt-on-error -output-directory="$TMP_DIR" "$f" >/dev/null
  cp "$TMP_DIR/$base.pdf" "$OUT_DIR/$base.pdf"
done

echo "=== Automated PDF & RAG cleanliness audit ==="
python3 - "$OUT_DIR" "$TMP_DIR" "${FILES[@]}" <<'PY'
import re, subprocess, sys
from pathlib import Path

out_dir = Path(sys.argv[1])
tmp_dir = Path(sys.argv[2])
tex_files = [Path(p) for p in sys.argv[3:]]
# Los conceptos financieros (p. ej. SPEI o devoluciones) son contenido válido.
noise_rx = re.compile(
    r"no localizad|pendiente de confirmaci|SHA-256|WordPress|sistema RAG|timeout|error tipogr|maquetaci",
    re.I,
)
overfull_rx = re.compile(r"Overfull \\hbox \(([0-9.]+)pt too wide\)")

errors = 0
for tf in tex_files:
    base = tf.stem
    pdf = out_dir / f"{base}.pdf"
    log = tmp_dir / f"{base}.log"
    if not pdf.is_file():
        print(f"FAIL: missing {pdf}")
        errors += 1
        continue
    info = subprocess.check_output(["pdfinfo", str(pdf)]).decode("utf-8", errors="replace")
    m_pages = re.search(r"^Pages:\s+(\d+)", info, re.M)
    pages = int(m_pages.group(1)) if m_pages else 0
    txt = subprocess.check_output(["pdftotext", "-enc", "UTF-8", str(pdf), "-"]).decode("utf-8")
    page_labels = sorted(set(re.findall(r"Página \d+ de \d+", txt)))
    noise = noise_rx.findall(txt)
    fonts = subprocess.check_output(["pdffonts", str(pdf)]).decode("utf-8", errors="replace")
    has_opensans = "OpenSans" in fonts or "Open Sans" in fonts
    overfull = []
    if log.is_file():
        for m in overfull_rx.finditer(log.read_text(errors="replace")):
            if float(m.group(1)) > 10.0:
                overfull.append(float(m.group(1)))
    status = "OK"
    if pages == 0 or len(txt.strip()) < 200 or len(page_labels) != pages or noise or not has_opensans or overfull:
        status = "WARN"
        if pages == 0 or len(txt.strip()) < 200 or noise or not has_opensans:
            errors += 1
    print(
        f"{status}: {pdf.name} | pages={pages} | labels={len(page_labels)} | chars={len(txt)} "
        f"| opensans={has_opensans} | noise={len(noise)} | overfull>10pt={len(overfull)}"
    )
    if noise:
        print(f"   noise hits: {noise[:5]}")
    if overfull:
        print(f"   overfull pt: {overfull[:5]}")

sys.exit(1 if errors else 0)
PY
