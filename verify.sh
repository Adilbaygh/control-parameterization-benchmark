#!/usr/bin/env bash
# Thin wrapper: the checks live in main.py, which runs the same everywhere.
set -u
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; fi
exec "$PY" -X utf8 -B main.py verify "$@"
