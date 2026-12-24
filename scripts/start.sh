#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"
test -x .venv/bin/python || { echo "Run scripts/setup.sh first" >&2; exit 1; }
test -f frontend/dist/index.html || { echo "Frontend build missing; run scripts/setup.sh" >&2; exit 1; }
.venv/bin/python -m backend.app.database
exec .venv/bin/python -m uvicorn backend.app.api:app --host 127.0.0.1 --port 8000 --no-proxy-headers --no-access-log
