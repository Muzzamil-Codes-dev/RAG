# Contract Intelligence RAG

Answers questions about a selected contract, cites the exact supporting clause, and abstains when the evidence is insufficient. Design summary in `CLAUDE.md`.

## Setup

```bash
uv sync
uv run pytest
```

## Run the API (draft)

Locally, with the dev data in `data/` and `OPENAI_API_KEY` in `.env`:

```bash
uv run uvicorn contract_intel.api.app:app --port 8000
```

With Docker (the image holds code and configs only; `data/` and the Hugging Face cache with
`BAAI/bge-base-en-v1.5` are mounted, and the key comes from `.env` at run time):

```bash
docker compose build --build-arg GIT_SHA=$(git rev-parse HEAD)
docker compose up -d
curl localhost:8000/health
```

Ask a question (0 contracts = portfolio, 1 = single, 2 = comparison):

```bash
curl -s localhost:8000/ask -H "Content-Type: application/json" -d '{"question": "Which state'"'"'s law governs the agreement?", "contract_ids": ["C014"]}'
curl -s localhost:8000/ask -H "Content-Type: application/json" -d '{"question": "Compare the notice to prevent renewal.", "contract_ids": ["C002", "C025"]}'
curl -s localhost:8000/ask -H "Content-Type: application/json" -d '{"question": "Which contracts renew automatically?", "contract_ids": []}'
```

`HF_CACHE_DIR` overrides the host Hugging Face cache path (default `~/.cache/huggingface`).
Without `data/` or a key the container still starts: `/health` reports `degraded` and
`/ask` returns 503. The server loads only the 20 dev contracts; hold-out IDs return 422.

## Final run (once, for the write-up)

```bash
uv run python scripts/final_eval.py          # dry run: plan and cost estimate
uv run python scripts/final_eval.py --final  # the one test-split run
```

## Run the demo

A minimal Streamlit UI over the API (it talks to the API over HTTP only). Needs `data/` and
`OPENAI_API_KEY` in `.env`; no Docker required.

```bash
uv sync --group demo
bash scripts/run_demo.sh
```

On Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run_demo.ps1
```

Then open http://localhost:8501 for the demo, or http://localhost:8000/docs for the API's
Swagger page. The API loads its indexes first (a minute or two); the UI starts once `/health`
reports `ok`. Modes: single contract, compare two, portfolio (register SQL). Contract lists
show the 20 dev contracts only, and the example questions come from the dev gold set.
