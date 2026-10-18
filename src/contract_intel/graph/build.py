"""The serving graph: route -> contract answer (single or comparison) | portfolio.

Nodes are thin. The logic lives in tested modules:

- routing: graph.routing.route_for (deterministic, never an LLM);
- single and comparison: generation.evidence.build_evidence (R3b retrieval filtered to each
  named contract, top 5 per contract, exactly as G0.2) then generation.pipeline.answer_question
  (generate -> validate -> one retry with the failures -> abstain with the 3 closest clauses);
- portfolio: generation.portfolio.map_question_detailed (template under a strict schema),
  ContractRepository.query_register (SQL over contract_register) and compose_answer.

Comparison is not a fan-out: G0.2 retrieves per contract and makes one generator call over
evidence grouped by contract, so the graph reuses that path. The retry loop stays inside
answer_question, the function G0.2 was evaluated with, rather than being re-implemented as
graph edges; that keeps the served path identical to the evaluated one.
"""

from __future__ import annotations

import time
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from contract_intel.generation.evidence import build_evidence
from contract_intel.generation.pipeline import answer_question
from contract_intel.generation.portfolio import compose_answer, map_question_detailed
from contract_intel.graph.routing import route_for
from contract_intel.graph.services import Services


class GraphState(TypedDict, total=False):
    question: str
    contract_ids: list[str]
    route: str
    final: dict[str, Any]
    evidence: list[dict[str, Any]]
    evidence_clause_ids: list[str]
    attempts: list[dict[str, Any]]
    retried: bool
    abstained_by_validation: bool
    closest_clauses: list[str]
    portfolio: dict[str, Any] | None
    clause_headings: dict[str, str]
    node_latency_ms: dict[str, float]


def _timed(name: str, state: GraphState, start: float) -> dict[str, float]:
    return {
        **state.get("node_latency_ms", {}),
        name: round((time.perf_counter() - start) * 1000, 1),
    }


def build_graph(services: Services) -> Any:
    def headings(contract_id: str) -> dict[str, str]:
        contract = services.corpus.get(contract_id)
        if contract is None:
            return {}
        return {c.clause_id: " > ".join(c.heading_path) for c in contract.clauses}

    def route(state: GraphState) -> GraphState:
        start = time.perf_counter()
        return {
            "route": route_for(state["contract_ids"]),
            "node_latency_ms": _timed("route", state, start),
        }

    def contract_answer(state: GraphState) -> GraphState:
        start = time.perf_counter()
        cids = state["contract_ids"]
        bundle = build_evidence(
            state["question"], cids, services.corpus, services.retrieve, services.top_units
        )
        latency = _timed("retrieve", state, start)
        gen_start = time.perf_counter()
        out = answer_question(
            state["question"],
            bundle.units,
            bundle.clause_text,
            services.generator,
            services.system_prompt,
            comparison=len(cids) > 1,
            max_tokens=services.max_tokens,
            absence_rule=services.absence_rule,
            judge=None,
            clause_headings=bundle.headings,
        )
        latency["generate_validate"] = round((time.perf_counter() - gen_start) * 1000, 1)
        # the generator's own insufficient_evidence gets the same 3 closest clauses as a
        # validation abstention (display only; the answer is unchanged)
        closest = out.closest_clauses
        if not closest and out.final["status"] == "insufficient_evidence":
            closest = [u.clause_ids[0] for u in bundle.units if u.clause_ids][:3]
        return {
            "final": out.final,
            "evidence": bundle.records,
            "evidence_clause_ids": bundle.clause_ids,
            "attempts": out.attempts,
            "retried": out.retried,
            "abstained_by_validation": out.abstained_by_validation,
            "closest_clauses": closest,
            "portfolio": None,
            # heading paths for every clause the answer refers to (display only)
            "clause_headings": {
                cid: bundle.headings.get(cid, "")
                for cid in [
                    *bundle.clause_ids,
                    *closest,
                    *(c["clause_id"] for cl in out.final["claims"] for c in cl["citations"]),
                ]
            },
            "node_latency_ms": latency,
        }

    def portfolio(state: GraphState) -> GraphState:
        start = time.perf_counter()
        mapping = map_question_detailed(
            state["question"], services.generator, services.portfolio_prompt
        )
        template, usage = mapping.template, mapping.usage
        latency = _timed("map_template", state, start)
        sql_start = time.perf_counter()
        matches = (
            services.register.query_register(
                template["field"], template["operator"], template["value"], services.register_split
            )
            if template
            else []
        )
        latency["register_sql"] = round((time.perf_counter() - sql_start) * 1000, 1)
        return {
            "final": compose_answer(template, matches),
            "evidence": [],
            "evidence_clause_ids": [m["clause_id"] for m in matches if m["clause_id"]],
            "clause_headings": {
                m["clause_id"]: headings(m["contract_id"]).get(m["clause_id"], "")
                for m in matches
                if m["clause_id"]
            },
            "attempts": [{"usage": usage.__dict__, "failures": []}],
            "retried": False,
            "abstained_by_validation": False,
            "closest_clauses": [],
            "portfolio": {
                "template": template,
                "rejected_template": mapping.rejected,
                "split": services.register_split,
                "rows": matches,
            },
            "node_latency_ms": latency,
        }

    g = StateGraph(GraphState)
    g.add_node("route", route)
    g.add_node("contract_answer", contract_answer)
    g.add_node("portfolio", portfolio)
    g.add_edge(START, "route")
    g.add_conditional_edges(
        "route",
        lambda s: "portfolio" if s["route"] == "portfolio" else "contract_answer",
        {"portfolio": "portfolio", "contract_answer": "contract_answer"},
    )
    g.add_edge("contract_answer", END)
    g.add_edge("portfolio", END)
    return g.compile()
