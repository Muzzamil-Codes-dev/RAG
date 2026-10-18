#!/usr/bin/env bash
# Start the API (uvicorn :8000) and the demo UI (streamlit :8501) with uv; no Docker.
#
#   uv sync --group demo
#   bash scripts/run_demo.sh
#
# Needs data/ (dev contracts, parses, embedding cache, register) and OPENAI_API_KEY in .env.
# The API loads its indexes at start-up; the UI starts once /health reports ok.
# Stop with Ctrl+C (the API process is stopped too).
set -euo pipefail
cd "$(dirname "$0")/.."

uv run uvicorn contract_intel.api.app:app --port 8000 &
API_PID=$!
trap 'kill "$API_PID" 2>/dev/null || true' EXIT

echo "Waiting for the API to load its indexes (up to 5 minutes)..."
for _ in $(seq 1 150); do
  status=$(curl -fs localhost:8000/health 2>/dev/null \
    | python3 -c "import json,sys; print(json.load(sys.stdin).get('status',''))" 2>/dev/null || true)
  if [ "$status" = "ok" ]; then break; fi
  if [ "$status" = "degraded" ]; then echo "API started degraded; see /health" >&2; exit 1; fi
  sleep 2
done
[ "${status:-}" = "ok" ] || { echo "API did not become healthy" >&2; exit 1; }

echo "API ready: http://localhost:8000/docs   Demo: http://localhost:8501"
uv run --group demo streamlit run frontend/app.py --server.port 8501 --server.headless true --server.address localhost
