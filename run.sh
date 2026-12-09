#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
echo "Starting MegaStudio + Market Intelligence on http://127.0.0.1:8765"
exec uvicorn backend.app:app --host "${HOST:-127.0.0.1}" --port "${PORT:-8765}"
