#!/bin/sh
set -eu

cd "$(dirname "$0")"
exec uv run --locked --offline python -m deploy.run_kiosk "$@"
