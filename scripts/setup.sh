#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"
command -v python3 >/dev/null 2>&1 || { echo "Python 3 is required" >&2; exit 1; }
python3 -m venv .venv
.venv/bin/python -m pip install --disable-pip-version-check --only-binary=:all: -r backend/requirements-posix-py314.txt
.venv/bin/python -m pip check
command -v node >/dev/null 2>&1 && command -v npm >/dev/null 2>&1 || { echo "Node.js 24 and npm are required" >&2; exit 1; }
(cd frontend && npm ci --ignore-scripts --no-audit --no-fund && npm run lint && npm test && npm run build)
.venv/bin/python -I scripts/check_workspace.py
echo "POSIX setup checks passed. Scanner workers are not tested on this platform."
