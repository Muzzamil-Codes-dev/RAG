"""Contract register: 7 fields per contract, extracted by the generator model from the
parsed clauses, each with a source clause, a verbatim quote and a stated/derived flag.

The whole contract is given (every clause node with ID, heading path and page), so a field
can be "none" when the full contract has no such term: allowed for renewal_type,
termination_notice and liability_cap. "unknown" is always allowed. Quotes must pass the
same normalised substring check as answer citations, and numbers in a stated value must
appear in its quote. A failing extraction is retried once with the failures; a field that
still fails is stored as unknown with the failure recorded, never as an unchecked value.
The clause_id is checked after the call (an enum of every clause ID per field would exceed
the structured-output enum limits for long contracts).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any

from contract_intel.domain.models import Clause
from contract_intel.evaluation.gold import normalise_for_match
from contract_intel.providers.base import LLMProvider
from contract_intel.validation.answer_checks import numbers_in, strip_references

FIELDS = (
    "counterparty",
    "effective_date",
    "expiry",
    "renewal_type",
    "termination_notice",
    "liability_cap",
    "governing_law",
)
BASES = ("stated", "derived", "unknown")
ABSENCE_FIELDS = ("renewal_type", "termination_notice", "liability_cap")
RENEWAL_VALUES = ("automatic", "by mutual agreement", "at a party's option", "none", "unknown")


def register_schema() -> dict[str, Any]:
    item = {
        "type": "object",
        "properties": {
            "value": {"type": "string"},
            "basis": {"type": "string", "enum": list(BASES)},
            "clause_id": {"type": "string"},
            "quote": {"type": "string"},
        },
        "required": ["value", "basis", "clause_id", "quote"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {f: item for f in FIELDS},
        "required": list(FIELDS),
        "additionalProperties": False,
    }


def render_contract(clauses: Sequence[Clause]) -> str:
    return "\n".join(
        f'<clause id="{c.clause_id}" heading="{" > ".join(c.heading_path)}" '
        f'page="{c.page_start}">\n{c.text}\n</clause>'
        for c in clauses
    )


def subtree_text(clause_id: str, clauses: Sequence[Clause]) -> str:
    """The clause's own text followed by its descendants', in document order."""
    keep = {clause_id}
    for c in clauses:  # clauses are in document order: parents come before children
        if c.parent_id in keep:
            keep.add(c.clause_id)
    return "\n".join(c.text for c in clauses if c.clause_id in keep)


def validate_field(name: str, f: Mapping[str, str], clauses: Sequence[Clause]) -> list[str]:
    value, basis = f["value"].strip(), f["basis"]
    cid, quote = f["clause_id"].strip(), f["quote"].strip()
    if basis == "unknown" or value.lower() == "unknown":
        if basis != "unknown":
            return [f"{name}: value unknown needs basis unknown"]
        if value.lower() != "unknown":
            return [f"{name}: basis unknown needs value unknown"]
        return [f"{name}: unknown must not cite a clause or quote"] if cid or quote else []
    if name == "renewal_type" and value not in RENEWAL_VALUES:
        return [f"{name}: renewal_type must be one of {', '.join(RENEWAL_VALUES)}"]
    if value.lower() == "none":
        if name not in ABSENCE_FIELDS:
            return [f"{name}: none is not allowed for {name}; use unknown"]
        if basis != "derived":
            return [f"{name}: none (no such term in the contract) must have basis derived"]
        return [f"{name}: none must not cite a clause or quote"] if cid or quote else []
    if not cid or not quote:
        return [f"{name}: a stated or derived value needs a clause_id and quote"]
    ids = {c.clause_id for c in clauses}
    if cid not in ids:
        return [f"{name}: unknown clause {cid}"]
    if normalise_for_match(quote) not in normalise_for_match(subtree_text(cid, clauses)):
        return [f"{name}: quote not in {cid}: {quote[:80]!r}"]
    if basis == "stated":
        known = [k.split(":", 1)[1] for k in ids]
        missing = numbers_in(strip_references(value, known)) - numbers_in(quote)
        if missing:
            return [f"{name}: number not quoted: {', '.join(sorted(missing))}"]
    return []


def _failures(data: Mapping[str, Any] | None, clauses: Sequence[Clause]) -> dict[str, list[str]]:
    if data is None:
        return {f: [f"{f}: no parseable output"] for f in FIELDS}
    return {f: validate_field(f, data[f], clauses) for f in FIELDS}


def _retry_prompt(base: str, previous: Mapping[str, Any] | None, failures: list[str]) -> str:
    listed = "\n".join(f"- {f}" for f in failures)
    return (
        f"{base}\n\nYour previous extraction was:\n{json.dumps(previous)}\n\n"
        f"It failed these automatic checks:\n{listed}\n\n"
        "Return a corrected extraction for all seven fields. Quote text exactly as it "
        "appears in the cited clause. If you cannot support a value, use unknown."
    )


def extract_register(
    contract_id: str,
    clauses: Sequence[Clause],
    provider: LLMProvider,
    system_prompt: str,
    max_tokens: int = 4000,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Register rows (one per field) and run metadata for one contract."""
    base = f'<contract id="{contract_id}">\n{render_contract(clauses)}\n</contract>'
    prompt = base
    attempts: list[dict[str, Any]] = []
    for _ in range(2):
        result = provider.generate_structured(system_prompt, prompt, register_schema(), max_tokens)
        fails = _failures(result.data, clauses)
        attempts.append({"data": result.data, "failures": fails, "usage": result.usage.__dict__})
        flat = [m for f in FIELDS for m in fails[f]]
        if not flat:
            break
        prompt = _retry_prompt(base, result.data, flat)
    page = {c.clause_id: c.page_start for c in clauses}
    rows = []
    for f in FIELDS:
        chosen = next(
            (a["data"][f] for a in reversed(attempts) if a["data"] and not a["failures"][f]),
            None,
        )
        last = attempts[-1]["failures"][f]
        if chosen is None:
            chosen = {"value": "unknown", "basis": "unknown", "clause_id": "", "quote": ""}
        cid = chosen["clause_id"].strip()
        rows.append(
            {
                "field": f,
                "value": chosen["value"].strip(),
                "basis": chosen["basis"],
                "clause_id": cid,
                "quote": chosen["quote"].strip(),
                "page": page.get(cid),
                "validation": "; ".join(last) if chosen["basis"] == "unknown" and last else "",
            }
        )
    meta = {
        "contract_id": contract_id,
        "retried": len(attempts) > 1,
        "attempt_failures": [a["failures"] for a in attempts],
        "attempt_outputs": [a["data"] for a in attempts],
        "tokens_in": sum(a["usage"]["input_tokens"] for a in attempts),
        "tokens_out": sum(a["usage"]["output_tokens"] for a in attempts),
        "cost_usd": sum(a["usage"]["cost_usd"] for a in attempts),
        "latency_ms": sum(a["usage"]["latency_ms"] for a in attempts),
        "model": attempts[-1]["usage"]["model"],
    }
    return rows, meta
