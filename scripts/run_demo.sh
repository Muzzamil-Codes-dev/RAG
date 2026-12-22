#!/usr/bin/env bash
# Build the web app if needed and serve it with the API on http://localhost:8000.
#
#   bash scripts/run_demo.sh
#
# Needs data/ (see README, "Run it"). Questions need OPENAI_API_KEY in .env; browsing
# contracts does not. For work on the web app, also run `npm run dev` in web/.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -d web/dist ] || [ -n "$(find web/src web/index.html web/package-lock.json -newer web/dist/index.html -print -quit)" ]; then
  (cd web && npm ci && npm run build)
fi
exec uv run uvicorn contract_intel.api.app:app --port 8000
