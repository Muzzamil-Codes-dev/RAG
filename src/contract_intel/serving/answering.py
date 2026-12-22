"""One question in, one answer state out. Every entry point goes through QuestionAnswerer.

The route comes from the request, never from a model: one contract, two to compare, or none
for a portfolio question. `baseline` is exactly the evaluated G0.2 path
(evaluation/baseline_parity.py replays it against the stored run). `answer` adds verification
and, only where that fails, the research agent.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable, Sequence
from typing import Any, Literal, NotRequired, TypedDict

from contract_intel.agent.adaptive import ABSTAIN, Outcome
from contract_intel.agent.events import Emit, StepEvent, ignore
from contract_intel.agent.toolbox import ContractToolbox
from contract_intel.generation.evidence import EvidenceBundle, build_evidence
from contract_intel.generation.pipeline import answer_question
from contract_intel.generation.portfolio import compose_answer, map_question_detailed
from contract_intel.generation.portfolio_plan import compose_plan_answer, map_plan, run_plan
from contract_intel.serving.routing import Route, route_for
from contract_intel.serving.services import Services

Mode = Literal["baseline", "adaptive"]
CLOSEST = 3


class State(TypedDict):
    """Everything known about one answered question. The API and the evaluation read this."""

    question: str
    contract_ids: list[str]
    route: Route
    final: dict[str, Any]  # the answer schema (generation/schema.py)
    evidence: list[dict[str, Any]]
    evidence_clause_ids: list[str]
    attempts: list[dict[str, Any]]
    retried: bool
    abstained_by_validation: bool
    closest_clauses: list[str]
    portfolio: dict[str, Any] | None
    clause_headings: dict[str, str]
    node_latency_ms: dict[str, float]
    cost_usd: float
    verification: NotRequired[dict[str, Any]]  # only when the verifier or the agent ran
    mode: NotRequired[Mode]  # set by answer(), as is steps
    steps: NotRequired[list[dict[str, Any]]]


# Told about a first answer that is about to be checked, so it can be shown as unchecked.
OnFirst = Callable[[State], None]


def no_one(_: State) -> None:
    """The default listener."""


class _Clock:
    def __init__(self) -> None:
        self.ms: dict[str, float] = {}
        self._last = time.perf_counter()

    def lap(self, name: str) -> None:
        now = time.perf_counter()
        self.ms[name] = round((now - self._last) * 1000, 1)
        self._last = now


class QuestionAnswerer:
    def __init__(self, services: Services) -> None:
        self._s = services

    # Entry points

    def baseline(self, question: str, contract_ids: Sequence[str], emit: Emit = ignore) -> State:
        """G0.2 for named contracts, the single-condition register route for a portfolio."""
        if route_for(contract_ids) == "portfolio":
            return self._register_template(question)
        return self._first_answer(question, contract_ids, emit)[0]

    async def answer(
        self,
        question: str,
        contract_ids: Sequence[str],
        mode: Mode | None = None,
        emit: Emit = ignore,
        on_first: OnFirst = no_one,
    ) -> State:
        """`mode` defaults to adaptive when an agent is configured."""
        steps: list[dict[str, Any]] = []

        def record(event: StepEvent) -> None:
            steps.append(event.as_dict())
            emit(event)

        agent = self._s.adaptive
        if mode == "baseline" or agent is None:
            state = await asyncio.to_thread(self.baseline, question, contract_ids, record)
            return {**state, "mode": "baseline", "steps": steps}
        if route_for(contract_ids) == "portfolio":
            state = await self._portfolio(question, record)
        else:
            state = await self._verified(question, contract_ids, record, on_first)
        return {**state, "mode": "adaptive", "steps": steps}

    # Named contracts

    def _first_answer(
        self, question: str, contract_ids: Sequence[str], emit: Emit
    ) -> tuple[State, EvidenceBundle]:
        s, clock = self._s, _Clock()
        route = route_for(contract_ids)
        clock.lap("route")
        bundle = build_evidence(question, contract_ids, s.corpus, s.retrieve, s.top_units)
        clock.lap("retrieve")
        emit(
            StepEvent(
                "retrieve", "Retrieving the closest clauses", {"clause_ids": bundle.clause_ids}
            )
        )
        out = answer_question(
            question,
            bundle.units,
            bundle.clause_text,
            s.generator,
            s.system_prompt,
            comparison=len(contract_ids) > 1,
            max_tokens=s.max_tokens,
            absence_rule=s.absence_rule,
            judge=None,
            clause_headings=bundle.headings,
        )
        clock.lap("generate_validate")
        emit(
            StepEvent(
                "generate",
                "Writing a first answer",
                {"status": out.final["status"], "retried": out.retried},
            )
        )
        # The generator's own abstention gets the same closest clauses as a validation
        # abstention. Display only: the answer is unchanged.
        closest = out.closest_clauses
        if not closest and out.final["status"] == ABSTAIN:
            closest = [u.clause_ids[0] for u in bundle.units if u.clause_ids][:CLOSEST]
        shown = [*bundle.clause_ids, *closest, *_cited(out.final)]
        state: State = {
            "question": question,
            "contract_ids": list(contract_ids),
            "route": route,
            "final": out.final,
            "evidence": bundle.records,
            "evidence_clause_ids": bundle.clause_ids,
            "attempts": out.attempts,
            "retried": out.retried,
            "abstained_by_validation": out.abstained_by_validation,
            "closest_clauses": closest,
            "portfolio": None,
            "clause_headings": {cid: bundle.headings.get(cid, "") for cid in shown},
            "node_latency_ms": clock.ms,
            "cost_usd": _attempt_cost(out.attempts),
        }
        return state, bundle

    async def _verified(
        self, question: str, contract_ids: Sequence[str], emit: Emit, on_first: OnFirst
    ) -> State:
        assert self._s.adaptive is not None
        state, bundle = await asyncio.to_thread(self._first_answer, question, contract_ids, emit)
        if state["final"]["status"] != ABSTAIN:
            on_first(state)
        toolbox = self._toolbox(contract_ids)
        toolbox.show(bundle.units)
        start = time.perf_counter()
        outcome = await self._s.adaptive.improve(
            question, state["final"], toolbox, emit, self._s.may_trace(contract_ids)
        )
        state = self._with_outcome(state, outcome)
        state["node_latency_ms"]["verify_research"] = _since(start)
        return state

    # Portfolio

    def _register_template(self, question: str) -> State:
        s, clock = self._s, _Clock()
        mapping = map_question_detailed(question, s.generator, s.portfolio_prompt)
        clock.lap("map_template")
        t = mapping.template
        rows = (
            s.register.query_register(t["field"], t["operator"], t["value"], s.register_split)
            if t
            else []
        )
        clock.lap("register_sql")
        info = {"template": t, "rejected_template": mapping.rejected, "rows": rows}
        return self._register_state(
            question, compose_answer(t, rows), rows, mapping.usage, clock, info
        )

    async def _portfolio(self, question: str, emit: Emit) -> State:
        s, clock = self._s, _Clock()
        assert s.adaptive is not None
        mapping = await asyncio.to_thread(map_plan, question, s.generator, s.plan_prompt)
        clock.lap("map_plan")
        emit(
            StepEvent(
                "plan",
                "Planning a register query" if mapping.plan else "The register cannot answer this",
                {"plan": mapping.plan},
            )
        )
        if mapping.plan is not None:
            result = run_plan(mapping.plan, s.register, s.register_split)
            clock.lap("register_sql")
            rows = [*result.rows, *result.rest_rows]
            info = {
                "template": None,
                "plan": mapping.plan,
                "matching": result.matching,
                "rows": rows,
            }
            final = compose_plan_answer(mapping.plan, result)
            return self._register_state(question, final, rows, mapping.usage, clock, info)
        empty = compose_answer(None, [])
        info = {"template": None, "rejected_template": mapping.rejected, "rows": []}
        state = self._register_state(question, empty, [], mapping.usage, clock, info)
        start = time.perf_counter()
        emit(
            StepEvent(
                "escalate", "Searching the contracts instead", {"why": "outside the register"}
            )
        )
        scope = s.base_contract_ids
        outcome = await s.adaptive.search_portfolio(
            question, self._toolbox(scope, portfolio=True), emit, s.may_trace(scope)
        )
        state = self._with_outcome(state, outcome)
        state["node_latency_ms"]["verify_research"] = _since(start)
        return state

    def _register_state(
        self,
        question: str,
        final: dict[str, Any],
        rows: Sequence[dict[str, Any]],
        usage: Any,
        clock: _Clock,
        info: dict[str, Any],
    ) -> State:
        cited = [r["clause_id"] for r in rows if r["clause_id"]]
        return {
            "question": question,
            "contract_ids": [],
            "route": "portfolio",
            "final": final,
            "evidence": [],
            "evidence_clause_ids": cited,
            "attempts": [{"usage": usage.__dict__, "failures": []}],
            "retried": False,
            "abstained_by_validation": False,
            "closest_clauses": [],
            "clause_headings": self._headings(cited),
            "portfolio": {**info, "split": self._s.register_split},
            "node_latency_ms": clock.ms,
            "cost_usd": usage.cost_usd,
        }

    # Shared

    def _toolbox(self, contract_ids: Sequence[str], portfolio: bool = False) -> ContractToolbox:
        s = self._s
        return ContractToolbox(
            s.corpus, s.retrieve, s.register, contract_ids, s.register_split, portfolio
        )

    def _with_outcome(self, state: State, outcome: Outcome) -> State:
        research = outcome.research
        merged: State = {
            **state,
            "final": outcome.final,
            "cost_usd": state["cost_usd"] + outcome.cost_usd,
            "verification": {
                "path": outcome.path,
                "first_verdict": outcome.first_verdict and outcome.first_verdict.as_dict(),
                "agent_verdict": outcome.agent_verdict and outcome.agent_verdict.as_dict(),
                "agent_turns": research.turns if research else 0,
                "agent_stopped": research.stopped if research else None,
                "interrupted": outcome.interrupted,
            },
        }
        if outcome.escalated:
            shown = list(dict.fromkeys([*state["evidence_clause_ids"], *outcome.clause_ids_seen]))
            merged["evidence_clause_ids"] = shown
            merged["clause_headings"] = {**state["clause_headings"], **self._headings(shown)}
            merged["closest_clauses"] = (
                (state["closest_clauses"] or shown[:CLOSEST])
                if outcome.final["status"] == ABSTAIN
                else []
            )
        return merged

    def _headings(self, clause_ids: Sequence[str]) -> dict[str, str]:
        wanted = set(clause_ids)
        out = {}
        for cid in {c.split(":", 1)[0] for c in clause_ids}:
            if cid in self._s.corpus:
                for clause in self._s.corpus[cid].clauses:
                    if clause.clause_id in wanted:
                        out[clause.clause_id] = " > ".join(clause.heading_path)
        return out


def _cited(final: dict[str, Any]) -> list[str]:
    return [c["clause_id"] for claim in final["claims"] for c in claim["citations"]]


def _attempt_cost(attempts: Sequence[dict[str, Any]]) -> float:
    return sum(float(a["usage"]["cost_usd"]) for a in attempts)


def _since(start: float) -> float:
    return round((time.perf_counter() - start) * 1000, 1)
