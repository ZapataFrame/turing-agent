#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

system=0
readonly_mode=0
forward=()
for argument in "$@"; do
  case "$argument" in
    --system) system=1 ;;
    --plan|--check|--help|-h) readonly_mode=1; forward+=("$argument") ;;
    *) echo "Opción desconocida: $argument" >&2; exit 2 ;;
  esac
done
if (( readonly_mode )); then
  exec python3 -B -m deploy.setup_kiosk "${forward[@]}"
fi
if (( system )); then
  bash scripts/install-system-deps.sh
fi
uv_bin=uv
if [[ -x runtime/bootstrap/uv/uv ]]; then
  uv_bin="$PWD/runtime/bootstrap/uv/uv"
fi
if ! command -v "$uv_bin" >/dev/null || ! [[ "$("$uv_bin" --version)" =~ ^uv[[:space:]]0[.]13[.]6([[:space:]]|$) ]]; then
  command -v curl >/dev/null || { echo 'Falta curl. Usa ./setup-kiosk.sh --system.' >&2; exit 1; }
  mkdir -p runtime/bootstrap/uv
  curl --proto '=https' --tlsv1.2 -fL --retry 3 https://github.com/astral-sh/uv/releases/download/0.13.6/uv-installer.sh -o runtime/bootstrap/install-uv.sh
  printf '%s  %s\n' 'f7a56e7afaec49a3bcbc3ac3cdbe917e7c6ce30e0d815308a12e531aa5ef23b7' runtime/bootstrap/install-uv.sh | sha256sum -c -
  UV_UNMANAGED_INSTALL="$PWD/runtime/bootstrap/uv" sh runtime/bootstrap/install-uv.sh
  uv_bin="$PWD/runtime/bootstrap/uv/uv"
fi
export PYTHONDONTWRITEBYTECODE=1
exec "$uv_bin" run --no-project --python 3.14.9 python -m deploy.setup_kiosk "${forward[@]}"
