#!/usr/bin/env sh
set -eu
python -m uvicorn api:app --host "${HOST:-127.0.0.1}" --port "${PORT:-8000}"
