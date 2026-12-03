#!/bin/sh
set -eu

cd "$(dirname "$0")"
uv_bin=uv
if [ -x runtime/bootstrap/uv/uv ]; then uv_bin="$PWD/runtime/bootstrap/uv/uv"; fi
exec "$uv_bin" run --locked --offline python -m deploy.run_kiosk "$@"
