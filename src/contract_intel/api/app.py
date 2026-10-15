from fastapi import FastAPI

from contract_intel import __version__

app = FastAPI(title="Contract Intelligence RAG", version=__version__)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}
