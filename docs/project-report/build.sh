#!/usr/bin/env bash
set -euo pipefail
report_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
project_dir="$(cd -- "$report_dir/../.." && pwd)"
output_dir="$project_dir/runtime/project-report"
command -v xelatex >/dev/null || { echo 'Se requiere XeLaTeX.' >&2; exit 1; }
mkdir -p "$output_dir"
cd "$report_dir"
for pass in 1 2 3; do
    xelatex -no-shell-escape -interaction=nonstopmode -halt-on-error \
        -output-directory="$output_dir" -jobname=project-report main.tex \
        > "$output_dir/build-pass-$pass.log" 2>&1 || {
            cat "$output_dir/build-pass-$pass.log" >&2
            exit 1
        }
done
cp -- "$output_dir/project-report.pdf" "$report_dir/project-report.pdf"
printf 'PDF generado: %s/project-report.pdf\n' "$report_dir"
