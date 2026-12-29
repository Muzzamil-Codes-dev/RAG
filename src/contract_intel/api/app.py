"""The HTTP service. Every route needs a signed-in person unless api/gate.py lists it as public.

The indexes load once at start-up. If they cannot (no data directory, no API key, as in the
CI Docker check), the app still starts: /health reports the problem and the rest answers 503.

    uv run uvicorn contract_intel.api.app:app
"""

from __future__ import annotations

import logging
import os
import sqlite3
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from contract_intel import __version__
from contract_intel.accounts.access import Access, AccessError, SignInRefused, TooMany, open_access
from contract_intel.api import ask, auth, contracts, evaluation, summaries, usage
from contract_intel.api.deps import AccountDep
from contract_intel.api.gate import Gate
from contract_intel.api.request_log import configure_logging
from contract_intel.serving.answer_cache import ANSWER_CACHE, AnswerCache, CachedAnswerer
from contract_intel.serving.services import Services
from contract_intel.serving.usage import USAGE, UsageStore

log = logging.getLogger("contract_intel.api")
WEB_BUILD = Path("web/dist")


def create_app(
    services: Services | None = None,
    loader: Callable[[], Services] | None = None,
    cache: AnswerCache | None = None,
    usage_store: UsageStore | None = None,
    access: Access | None = None,
) -> FastAPI:
    """Without a `cache`, every question is answered anew. Without a `usage_store`, none is
    counted. Without an `access`, sign-in is set up from the environment, and the server stops
    if that is not safe."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging()
        app.state.services, app.state.answerer, app.state.load_error = None, None, None
        if access is None:
            load_dotenv()
        app.state.access = access or open_access()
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

    # No public API pages: they load scripts from elsewhere, which the page policy forbids.
    app = FastAPI(
        title="Contract Intelligence", version=__version__, lifespan=lifespan,
        docs_url=None, redoc_url=None, openapi_url=None,
    )  # fmt: skip
    app.state.usage = usage_store
    app.add_middleware(Gate)
    app.include_router(auth.router)
    app.include_router(ask.router)
    app.include_router(contracts.router)
    app.include_router(evaluation.router)
    app.include_router(summaries.router)
    app.include_router(usage.router)

    @app.get("/health")
    def health(request: Request) -> dict[str, str]:
        """For the container and for strangers: is it up? Nothing else."""
        loaded = getattr(request.app.state, "services", None) is not None
        return {"status": "ok" if loaded else "degraded"}

    @app.get("/status")
    def status(request: Request, account: AccountDep) -> dict[str, Any]:
        """For the page. An admin also sees versions, spending and what went wrong."""
        svc: Services | None = request.app.state.services
        if svc is None:
            reason = {"error": request.app.state.load_error} if account.is_admin else {}
            return {"status": "degraded", "version": __version__, **reason}
        body = {
            "status": "ok",
            "version": __version__,
            "agent_enabled": svc.adaptive is not None,
            "api_key_set": bool(os.environ.get("OPENAI_API_KEY")),
        }
        if not account.is_admin:
            return body
        budget = svc.ledger and {
            "spent_usd": round(svc.ledger.spent_usd, 4),
            "limit_usd": svc.ledger.limit_usd,
        }
        return {
            **body,
            "versions": svc.versions,
            "index_loaded": bool(svc.index_info.get("loaded")),
            "index": svc.index_info,
            "register_rows": svc.register.register_counts(),
            "budget": budget,
        }

    @app.exception_handler(RequestValidationError)
    def wrong_request(_: Request, err: RequestValidationError) -> JSONResponse:
        """What is wrong and where, without sending back what was typed: it can be a password."""
        problems = [{k: e[k] for k in ("type", "loc", "msg")} for e in err.errors()]
        return JSONResponse({"detail": problems}, 422)

    @app.exception_handler(AccessError)
    def refused(_: Request, err: AccessError) -> JSONResponse:
        status = 429 if isinstance(err, TooMany) else 401 if isinstance(err, SignInRefused) else 400
        return JSONResponse({"detail": str(err)}, status)

    @app.exception_handler(sqlite3.Error)
    def no_database(_: Request, err: sqlite3.Error) -> JSONResponse:
        log.error("a database could not be used: %s", type(err).__name__)
        return JSONResponse({"detail": "Something is not available. Try again in a moment."}, 503)

    if WEB_BUILD.is_dir():  # last, so that it never hides an API route
        app.mount("/", StaticFiles(directory=WEB_BUILD, html=True), name="web")
    return app


app = create_app(cache=AnswerCache(ANSWER_CACHE), usage_store=UsageStore(USAGE))
