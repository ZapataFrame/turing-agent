#!/usr/bin/env bash
# Optional native prerequisites. Never refresh Arch databases without an upgrade.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
if [[ "$(uname -s)" != Linux ]]; then
  echo '--system solo admite Linux. Consulta README.md para Windows.' >&2
  exit 1
fi
privilege=()
if (( EUID != 0 )); then privilege=(sudo); fi
. /etc/os-release
case " ${ID:-} ${ID_LIKE:-} " in
  *' arch '*|*' cachyos '*)
    "${privilege[@]}" pacman -S --needed --noconfirm git git-lfs curl python nodejs npm poppler tesseract tesseract-data-spa tesseract-data-osd ffmpeg
    ;;
  *' debian '*|*' ubuntu '*)
    "${privilege[@]}" apt-get update
    "${privilege[@]}" apt-get install -y git git-lfs curl python3 nodejs npm poppler-utils tesseract-ocr tesseract-ocr-spa ffmpeg
    ;;
  *)
    echo 'Distribución no automatizada. Instala los requisitos nativos del README y ejecuta ./setup-kiosk.sh sin --system.' >&2
    exit 1
    ;;
esac
if ! command -v ollama >/dev/null; then
  mkdir -p runtime/bootstrap
  curl --proto '=https' --tlsv1.2 -fL --retry 3 https://ollama.com/install.sh -o runtime/bootstrap/install-ollama.sh
  OLLAMA_VERSION=0.34.4 sh runtime/bootstrap/install-ollama.sh
fi
