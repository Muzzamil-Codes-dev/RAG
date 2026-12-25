"""The HTTP service. No auth, so it is meant for localhost only.

The indexes load once at start-up. If they cannot (no data directory, no API key, as in the
CI Docker check), the app still starts: /health reports the problem and the rest answers 503.

    uv run uvicorn contract_intel.api.app:app
"""

from __future__ import annotations

import logging
import os
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from contract_intel import __version__
from contract_intel.api import ask, contracts, evaluation, summaries, usage
from contract_intel.api.request_log import configure_logging
from contract_intel.serving.answer_cache import ANSWER_CACHE, AnswerCache, CachedAnswerer
from contract_intel.serving.services import Services
from contract_intel.serving.usage import USAGE, UsageStore

log = logging.getLogger("contract_intel.api")
WEB_BUILD = Path("web/dist")
# Without auth, the Host check is what stops a web page from reaching this server by DNS
# rebinding. Cross-site uploads are refused in api.deps.
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]", "testserver"]


def create_app(
    services: Services | None = None,
    loader: Callable[[], Services] | None = None,
    cache: AnswerCache | None = None,
    usage_store: UsageStore | None = None,
) -> FastAPI:
    """Without a `cache`, every question is answered anew. Without a `usage_store`, none is
    counted."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging()
        app.state.services, app.state.answerer, app.state.load_error = None, None, None
        try:
            if services is not None:
                loaded = services
            else:
                from contract_intel.serving.services import load_services

                loaded = (loader or load_services)()
            app.state.services, app.state.answerer = loaded, CachedAnswerer(loaded, cache)
        except Exception as err:  # degraded start: /health says why, everything else is 503
            app.state.load_error = f"{type(err).__name__}: {err}"
            log.error("service load failed: %s", app.state.load_error)
        yield

    app = FastAPI(title="Contract Intelligence", version=__version__, lifespan=lifespan)
    app.state.usage = usage_store
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=ALLOWED_HOSTS)
    app.include_router(ask.router)
    app.include_router(contracts.router)
    app.include_router(evaluation.router)
    app.include_router(summaries.router)
    app.include_router(usage.router)

    @app.get("/health")
    def health(request: Request) -> dict[str, Any]:
        svc: Services | None = getattr(request.app.state, "services", None)
        if svc is None:
            return {
                "status": "degraded",
                "version": __version__,
                "index_loaded": False,
                "error": getattr(request.app.state, "load_error", None),
            }
        budget = svc.ledger and {
            "spent_usd": round(svc.ledger.spent_usd, 4),
            "limit_usd": svc.ledger.limit_usd,
        }
        return {
            "status": "ok",
            "version": __version__,
            "versions": svc.versions,
            "index_loaded": bool(svc.index_info.get("loaded")),
            "index": svc.index_info,
            "register_rows": svc.register.register_counts(),
            "agent_enabled": svc.adaptive is not None,
            "api_key_set": bool(os.environ.get("OPENAI_API_KEY")),
            "budget": budget,
        }

    if WEB_BUILD.is_dir():  # last, so that it never hides an API route
        app.mount("/", StaticFiles(directory=WEB_BUILD, html=True), name="web")
    return app


app = create_app(cache=AnswerCache(ANSWER_CACHE), usage_store=UsageStore(USAGE))
