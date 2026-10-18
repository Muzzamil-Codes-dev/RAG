"""FastAPI service: POST /ask and GET /health. No auth (designed for, not built).

The graph and its indexes are loaded once at start-up. If they cannot be loaded (no data
directory, no API key, as in the CI Docker check), the app still starts: /health reports
the problem and /ask returns 503.

    uv run uvicorn contract_intel.api.app:app
"""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request

from contract_intel import __version__
from contract_intel.api.request_log import categories, log_request, request_record
from contract_intel.api.schemas import AskRequest, AskResponse, PortfolioInfo, Validation
from contract_intel.graph.build import build_graph
from contract_intel.graph.routing import route_for
from contract_intel.graph.services import Services

log = logging.getLogger("contract_intel.api")


def validation_summary(state: dict[str, Any]) -> dict[str, Any]:
    if state.get("route") == "portfolio":
        return {
            "outcome": "register",
            "passed_first_attempt": None,
            "failures_first_attempt": [],
            "failures_retry": [],
        }
    attempts = state.get("attempts") or []
    first = attempts[0]["failures"] if attempts else []
    retry = attempts[1]["failures"] if len(attempts) > 1 else []
    if state.get("abstained_by_validation"):
        outcome = "abstained_by_validation"
    elif state["final"]["status"] == "insufficient_evidence":
        outcome = "model_abstained"
    elif state.get("retried"):
        outcome = "accepted_after_retry"
    else:
        outcome = "accepted"
    return {
        "outcome": outcome,
        "passed_first_attempt": not first,
        "failures_first_attempt": categories(first),
        "failures_retry": categories(retry),
    }


def create_app(
    services: Services | None = None, loader: Callable[[], Services] | None = None
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.services, app.state.graph, app.state.load_error = None, None, None
        try:
            if services is not None:
                app.state.services = services
            else:
                from contract_intel.graph.services import load_services

                app.state.services = (loader or load_services)()
            app.state.graph = build_graph(app.state.services)
        except Exception as err:  # degraded start: /health says why, /ask returns 503
            app.state.load_error = f"{type(err).__name__}: {err}"
            log.error("service load failed: %s", app.state.load_error)
        yield

    app = FastAPI(title="Contract Intelligence RAG", version=__version__, lifespan=lifespan)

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
        return {
            "status": "ok",
            "version": __version__,
            "versions": svc.versions,
            "index_loaded": bool(svc.index_info.get("loaded")),
            "index": svc.index_info,
            "register_rows": svc.register.register_counts(),
        }

    @app.post("/ask", response_model=AskResponse)
    def ask(req: AskRequest, request: Request) -> AskResponse:
        svc: Services | None = request.app.state.services
        graph = request.app.state.graph
        if svc is None or graph is None:
            raise HTTPException(503, f"service not loaded: {request.app.state.load_error}")
        unknown = [c for c in req.contract_ids if c not in svc.corpus]
        if unknown:
            raise HTTPException(422, f"unknown contract IDs: {unknown}")
        try:
            route_for(req.contract_ids)
        except ValueError as err:
            raise HTTPException(422, str(err)) from err
        request_id = uuid.uuid4().hex
        start = time.perf_counter()
        state = graph.invoke({"question": req.question, "contract_ids": list(req.contract_ids)})
        latency = round((time.perf_counter() - start) * 1000, 1)
        validation = validation_summary(state)
        final = state["final"]
        abstained = final["status"] == "insufficient_evidence"
        log_request(request_record(request_id, state, validation, abstained, latency, svc.versions))
        portfolio = state.get("portfolio")
        return AskResponse(
            **final,
            request_id=request_id,
            route=state["route"],
            evidence_clause_ids=state.get("evidence_clause_ids") or [],
            closest_clauses=state.get("closest_clauses") or [],
            clause_headings=state.get("clause_headings") or {},
            validation=Validation(**validation),
            retry_used=bool(state.get("retried")),
            abstained=abstained,
            latency_ms=latency,
            node_latency_ms=state.get("node_latency_ms") or {},
            versions=svc.versions,
            portfolio=PortfolioInfo(**portfolio) if portfolio else None,
        )

    return app


app = create_app()
