#!/usr/bin/env bash
# Thin wrapper: the recomputation lives in main.py, which runs the same
# everywhere. Pass -y to skip the question.
set -u
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; fi
exec "$PY" -X utf8 -B main.py reproduce "$@"
