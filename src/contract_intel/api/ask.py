"""POST /ask returns the answer; POST /ask/stream sends each step first, then the answer.

The stream also sends the first answer while the verifier is still reading it. The page marks
it as unchecked and takes it back if the verifier objects. A saved answer is sent alone."""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from contract_intel.accounts.access import Access
from contract_intel.accounts.store import Account
from contract_intel.agent.adaptive import ABSTAIN
from contract_intel.agent.budget import BudgetExceeded
from contract_intel.agent.events import Emit, StepEvent, ignore
from contract_intel.api.deps import (
    AccessDep,
    AccountDep,
    AnswererDep,
    ServicesDep,
    UsageDep,
    may_see,
)
from contract_intel.api.errors import explain
from contract_intel.api.request_log import categories, log_request, request_record
from contract_intel.api.schemas import (
    AskRequest,
    AskResponse,
    FirstAnswer,
    PortfolioInfo,
    Validation,
    Verification,
)
from contract_intel.providers.base import ProviderError
from contract_intel.serving.answer_cache import CachedAnswerer
from contract_intel.serving.answering import OnFirst, State, no_one
from contract_intel.serving.routing import route_for
from contract_intel.serving.services import Services
from contract_intel.serving.usage import FAILED, Question, UsageStore

log = logging.getLogger("contract_intel.api")
router = APIRouter()


@router.post("/ask", response_model=AskResponse)
async def ask(
    req: AskRequest,
    services: ServicesDep,
    answerer: AnswererDep,
    usage: UsageDep,
    account: AccountDep,
    access: AccessDep,
) -> AskResponse:
    await _admit(req, services, account, access)
    try:
        return await _counted(req, services, answerer, usage)
    except (BudgetExceeded, ProviderError) as err:
        status, message = explain(err)
        raise HTTPException(status, message) from err


@router.post("/ask/stream")
async def ask_stream(
    req: AskRequest,
    services: ServicesDep,
    answerer: AnswererDep,
    usage: UsageDep,
    account: AccountDep,
    access: AccessDep,
) -> StreamingResponse:
    """Server-sent events: `step` for each step, at most one `first_answer` (not checked yet),
    then exactly one `answer` or `error`."""
    await _admit(req, services, account, access)
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[tuple[str, dict[str, Any]]] = asyncio.Queue()

    def emit(event: StepEvent) -> None:  # called from worker threads as well as the loop
        loop.call_soon_threadsafe(queue.put_nowait, ("step", event.as_dict()))

    def on_first(state: State) -> None:
        early = FirstAnswer(
            **state["final"], route=state["route"], clause_headings=state["clause_headings"]
        )
        loop.call_soon_threadsafe(queue.put_nowait, ("first_answer", early.model_dump()))

    async def work() -> None:
        try:
            response = await _counted(req, services, answerer, usage, emit, on_first)
            result = ("answer", response.model_dump())
        except Exception as err:  # the client must always get a last event
            log.exception("ask stream failed")
            result = ("error", {"message": explain(err)[1]})
        # Through the loop as well, so the result cannot overtake a step still in transit.
        loop.call_soon_threadsafe(queue.put_nowait, result)

    async def events() -> AsyncIterator[str]:
        task = asyncio.create_task(work())
        try:
            while True:
                name, data = await queue.get()
                yield f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
                if name in ("answer", "error"):
                    return
        finally:
            # The reader left, so nothing new starts. A first answer already being written in
            # its thread still finishes, with its one retry if it needs it.
            task.cancel()

    return StreamingResponse(
        events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"}
    )


async def _admit(req: AskRequest, services: Services, account: Account, access: Access) -> None:
    """A question that cannot be answered does not count against the person's share."""
    _check_contracts(req, services, account)
    await asyncio.to_thread(access.spend, account, "question")


def _check_contracts(req: AskRequest, services: Services, account: Account) -> None:
    """Someone else's upload is as unknown as an ID that was never used."""
    entries = services.library.entries if services.library else {}
    unknown = [
        c
        for c in req.contract_ids
        if c not in services.corpus or (c in entries and not may_see(account, entries[c]))
    ]
    if unknown:
        raise HTTPException(422, f"unknown contract IDs: {unknown}")
    try:
        route_for(req.contract_ids)
    except ValueError as err:
        raise HTTPException(422, str(err)) from err


async def _counted(
    req: AskRequest,
    services: Services,
    answerer: CachedAnswerer,
    usage: UsageStore | None,
    emit: Emit = ignore,
    on_first: OnFirst = no_one,
) -> AskResponse:
    """Answers, and counts the question whether that worked or not. A question whose reader
    left before the end has no outcome, so it is not counted."""
    start = time.perf_counter()
    try:
        response, record = await _answer(req, services, answerer, emit, on_first)
    except Exception as err:
        await _count(usage, Question(FAILED, _ms_since(start), error=type(err).__name__))
        raise
    answered = Question(
        outcome=record["outcome"],
        latency_ms=record["latency_ms"],
        path=record["path"] or record["mode"],
        saved=record["cached"],
        cost_usd=record["cost_usd"],
        tokens_in=record["tokens_in"],
        tokens_out=record["tokens_out"],
    )
    await _count(usage, answered)
    return response


async def _count(usage: UsageStore | None, question: Question) -> None:
    if usage is not None:
        await asyncio.to_thread(usage.record, question)


def _ms_since(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)


async def _answer(
    req: AskRequest,
    services: Services,
    answerer: CachedAnswerer,
    emit: Emit = ignore,
    on_first: OnFirst = no_one,
) -> tuple[AskResponse, dict[str, Any]]:
    """The response, and the record of it that was logged."""
    request_id = uuid.uuid4().hex
    start = time.perf_counter()
    reply = await answerer.answer(
        req.question, list(req.contract_ids), req.mode, emit, on_first, req.fresh
    )
    state, cached = reply.state, reply.saved_at is not None
    latency = _ms_since(start)
    validation = validation_summary(state)
    final = state["final"]
    abstained = final["status"] == ABSTAIN
    record = request_record(
        request_id, state, validation, abstained, latency, services.versions, cached
    )
    log_request(record)
    portfolio, verification = state["portfolio"], state.get("verification")
    response = AskResponse(
        **final,
        request_id=request_id,
        route=state["route"],
        evidence_clause_ids=state["evidence_clause_ids"],
        closest_clauses=state["closest_clauses"],
        clause_headings=state["clause_headings"],
        validation=Validation(**validation),
        retry_used=state["retried"],
        abstained=abstained,
        latency_ms=latency,
        node_latency_ms=state["node_latency_ms"],
        versions=services.versions,
        portfolio=PortfolioInfo(**portfolio) if portfolio else None,
        mode=state["mode"],
        verification=Verification(**verification) if verification else None,
        steps=state["steps"],
        cost_usd=round(state["cost_usd"], 6),
        saved_at=reply.saved_at,
    )
    return response, record


def validation_summary(state: State) -> dict[str, Any]:
    path = (state.get("verification") or {}).get("path", "")
    if state["route"] == "portfolio":
        return {
            "outcome": path or "register",
            "passed_first_attempt": None,
            "failures_first_attempt": [],
            "failures_retry": [],
        }
    attempts = state["attempts"]
    first = attempts[0]["failures"] if attempts else []
    retry = attempts[1]["failures"] if len(attempts) > 1 else []
    if path.startswith("agent_"):
        outcome = path
    elif state["abstained_by_validation"]:
        outcome = "abstained_by_validation"
    elif state["final"]["status"] == ABSTAIN:
        outcome = "model_abstained"
    elif state["retried"]:
        outcome = "accepted_after_retry"
    else:
        outcome = "accepted"
    return {
        "outcome": outcome,
        "passed_first_attempt": not first,
        "failures_first_attempt": categories(first),
        "failures_retry": categories(retry),
    }
