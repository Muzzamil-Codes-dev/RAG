# Contract Intelligence: the API and the web app it serves.
#
# The image holds code and configs only. Contracts, parsed clauses, embedding cache and the
# SQLite register come from a mounted data volume (/app/data); the embedding model comes
# from a mounted Hugging Face cache (offline). API keys are never baked in: they arrive at
# run time through the environment (.env via docker compose).
#
#   docker compose build --build-arg GIT_SHA=$(git rev-parse HEAD)
#   docker compose up -d

FROM node:24-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-fund --no-audit
COPY web ./
RUN npm run build

FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.5 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/home/app/.cache/huggingface \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1

RUN useradd --create-home --uid 1000 app
WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY src ./src
COPY experiments/configs ./experiments/configs
# The two result files behind the Results page.
COPY evaluation ./evaluation
COPY --from=web /web/dist ./web/dist
# No chown: the app user only reads /app; it writes only to the mounted data volume.
RUN uv sync --frozen --no-dev

# The commit the image was built from (git is not in the image).
ARG GIT_SHA=unknown
ENV CONTRACT_INTEL_GIT_SHA=${GIT_SHA}

USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=180s --retries=3 \
    CMD ["/app/.venv/bin/python", "-c", "import json, sys, urllib.request; s = json.load(urllib.request.urlopen('http://localhost:8000/health', timeout=4))['status']; sys.exit(0 if s == 'ok' else 1)"]
CMD ["/app/.venv/bin/uvicorn", "contract_intel.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
