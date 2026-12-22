"""Portfolio questions with more than one part, answered by SQL over the register.

portfolio.py maps a question to one condition, so it refuses "which use Delaware law, and
what do the others use?". A plan has up to three conditions joined by AND, the fields to
report for the contracts that match, and optionally the fields to report for the rest. The
model only fills in the plan. It never names a contract, and SQL decides which ones match.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from contract_intel.generation.portfolio import describe, validate_template
from contract_intel.ingestion.register import FIELDS
from contract_intel.providers.base import LLMProvider, Usage
from contract_intel.storage.repository import ContractRepository

FILTER_OPERATORS = ("equals", "contains", "is_none", "is_unknown")
MAX_FILTERS = 3
PROMPT = Path(__file__).with_name("prompts") / "portfolio_plan_v1.md"


def plan_schema() -> dict[str, Any]:
    fields = {"type": "array", "items": {"type": "string", "enum": list(FIELDS)}}
    condition = {
        "type": "object",
        "properties": {
            "field": {"type": "string", "enum": list(FIELDS)},
            "operator": {"type": "string", "enum": list(FILTER_OPERATORS)},
            "value": {"type": "string"},
        },
        "required": ["field", "operator", "value"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {
            "fits": {"type": "boolean"},
            "filters": {"type": "array", "items": condition},
            "show": fields,
            "show_rest": fields,
        },
        "required": ["fits", "filters", "show", "show_rest"],
        "additionalProperties": False,
    }


def validate_plan(plan: Mapping[str, Any]) -> list[str]:
    if not plan.get("fits"):
        return ["the register cannot answer this question"]
    filters, show, show_rest = plan["filters"], plan["show"], plan["show_rest"]
    if len(filters) > MAX_FILTERS:
        return [f"at most {MAX_FILTERS} conditions are supported"]
    if not filters and not show:
        return ["the plan neither filters nor reports a field"]
    if show_rest and not filters:
        return ["reporting the rest needs at least one condition"]
    return [reason for f in filters for reason in validate_template({**f, "fits": True})]


@dataclass
class PlanMapping:
    plan: dict[str, Any] | None
    usage: Usage
    rejected: dict[str, Any] | None = None


def map_plan(question: str, provider: LLMProvider, system_prompt: str) -> PlanMapping:
    result = provider.generate_structured(
        system_prompt, f"<question>{question}</question>", plan_schema(), 500
    )
    if result.data is None:
        return PlanMapping(None, result.usage, {"reasons": ["no parseable plan"]})
    reasons = validate_plan(result.data)
    if reasons:
        return PlanMapping(None, result.usage, {**result.data, "reasons": reasons})
    return PlanMapping(dict(result.data), result.usage)


@dataclass
class PlanResult:
    matching: list[str]
    rows: list[dict[str, Any]]  # register rows for the contracts that match
    rest_rows: list[dict[str, Any]] = field(default_factory=list)
    undetermined: list[str] = field(default_factory=list)  # might match: a value is unknown


def run_plan(plan: Mapping[str, Any], register: ContractRepository, split: str) -> PlanResult:
    def column(name: str) -> dict[str, dict[str, Any]]:
        return {r["contract_id"]: r for r in register.query_register(name, "list", "", split)}

    hits = [
        {
            r["contract_id"]
            for r in register.query_register(f["field"], f["operator"], f["value"], split)
        }
        for f in plan["filters"]
    ]
    unknown = [
        set()
        if f["operator"] == "is_unknown"
        else {cid for cid, r in column(f["field"]).items() if r["value"] == "unknown"}
        for f in plan["filters"]
    ]
    everyone = {r["contract_id"] for r in register.get_register(split=split)}
    matching = sorted(set.intersection(everyone, *hits))
    rest = sorted(everyone - set(matching))
    possible = set.intersection(everyone, *(h | u for h, u in zip(hits, unknown, strict=True)))
    # The filtered fields are always reported, because they are the evidence for the match.
    fields = list(dict.fromkeys([*(f["field"] for f in plan["filters"]), *plan["show"]]))

    def rows(contracts: Sequence[str], names: Sequence[str]) -> list[dict[str, Any]]:
        columns = {name: column(name) for name in names}
        return [columns[n][cid] for cid in contracts for n in names if cid in columns[n]]

    return PlanResult(
        matching,
        rows(matching, fields),
        rows(rest, plan["show_rest"]),
        sorted(possible - set(matching)),
    )


def compose_plan_answer(plan: Mapping[str, Any], result: PlanResult) -> dict[str, Any]:
    """The standard answer schema. Every value with a source clause becomes a cited claim."""
    condition = " and ".join(describe(f) for f in plan["filters"])
    parts = []
    if condition:
        listed = ", ".join(result.matching) or "none"
        parts.append(f"{len(result.matching)} contract(s) match ({condition}): {listed}.")
    if plan["show"] and result.matching:
        parts.append(f"{_listed(result.rows, plan['show'])}.")
    if result.rest_rows:
        parts.append(f"The others: {_listed(result.rest_rows, plan['show_rest'])}.")
    claims = [
        {
            "text": f"{r['contract_id']}: {_label(r['field'])} is {r['value']}",
            "citations": [{"clause_id": r["clause_id"], "quote": r["quote"]}],
        }
        for r in [*result.rows, *result.rest_rows]
        if r["clause_id"] and r["quote"]
    ]
    missing = ""
    if result.undetermined:
        missing = (
            "The register could not determine a value for "
            f"{', '.join(result.undetermined)}, so these may match too."
        )
    return {
        "status": "partially_answered" if missing else "answered",
        "answer": " ".join(parts),
        "claims": claims,
        "missing_information": missing,
    }


def _label(name: str) -> str:
    return name.replace("_", " ")


def _listed(rows: Sequence[Mapping[str, Any]], fields: Sequence[str]) -> str:
    wanted = [r for r in rows if r["field"] in fields]
    if len(set(fields)) == 1:
        return "; ".join(f"{r['contract_id']}: {r['value']}" for r in wanted)
    return "; ".join(f"{r['contract_id']} {_label(r['field'])}: {r['value']}" for r in wanted)
