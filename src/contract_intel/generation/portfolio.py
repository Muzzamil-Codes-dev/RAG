"""Portfolio route: a question over all contracts, answered from the contract register.

The generator model maps the question to one fixed query template, {field, operator,
value}, under a strict schema whose field and operator are enums; it never outputs
contract IDs (a value that looks like one is rejected). The template runs as SQL over
contract_register (ContractRepository.query_register) and the answer lists the matching
contracts with the register's value, clause_id and quote. If no template fits, the status is
insufficient_evidence. Register quotes were checked against their clauses at extraction,
so the portfolio answer is not re-validated against clause text here.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from contract_intel.ingestion.register import FIELDS, RENEWAL_VALUES
from contract_intel.providers.base import LLMProvider, Usage

# equals / contains compare with `value` (case-insensitive); is_none: the contract has no
# such term (register value "none"); is_unknown: the register could not determine it;
# list: every contract's value for the field.
OPERATORS = ("equals", "contains", "is_none", "is_unknown", "list")
NEEDS_VALUE = ("equals", "contains")
_CONTRACT_ID = re.compile(r"\bC\d{3}\b", re.IGNORECASE)
NO_TEMPLATE = "No register query template fits this question."


def template_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "fits": {"type": "boolean"},
            "field": {"type": "string", "enum": list(FIELDS)},
            "operator": {"type": "string", "enum": list(OPERATORS)},
            "value": {"type": "string"},
        },
        "required": ["fits", "field", "operator", "value"],
        "additionalProperties": False,
    }


def validate_template(t: Mapping[str, Any]) -> list[str]:
    if not t.get("fits"):
        return ["no register query template fits the question"]
    value = (t.get("value") or "").strip()
    if _CONTRACT_ID.search(value):
        return ["template value contains a contract ID; contract IDs never come from the model"]
    if t["operator"] in NEEDS_VALUE and not value:
        return [f"operator {t['operator']} needs a value"]
    if t["field"] == "renewal_type" and t["operator"] == "equals" and value not in RENEWAL_VALUES:
        return [f"renewal_type values are {', '.join(RENEWAL_VALUES)}"]
    return []


@dataclass
class TemplateMapping:
    template: dict[str, Any] | None  # accepted template, or None
    usage: Usage
    # The template the model returned when it was rejected (fits, field, operator, value
    # and the reasons), kept so a rejection is diagnosable without a repeat call.
    rejected: dict[str, Any] | None = None


def map_question_detailed(
    question: str, provider: LLMProvider, system_prompt: str, max_tokens: int = 500
) -> TemplateMapping:
    result = provider.generate_structured(
        system_prompt, f"<question>{question}</question>", template_schema(), max_tokens
    )
    if result.data is None:
        return TemplateMapping(None, result.usage, {"reasons": ["no parseable template"]})
    reasons = validate_template(result.data)
    if reasons:
        raw = {k: result.data.get(k) for k in ("fits", "field", "operator", "value")}
        return TemplateMapping(None, result.usage, {**raw, "reasons": reasons})
    return TemplateMapping(dict(result.data), result.usage)


def map_question(
    question: str, provider: LLMProvider, system_prompt: str, max_tokens: int = 500
) -> tuple[dict[str, Any] | None, Usage]:
    """The template for the question, or None when none fits or it fails validation."""
    m = map_question_detailed(question, provider, system_prompt, max_tokens)
    return m.template, m.usage


def describe(t: Mapping[str, Any]) -> str:
    op, field, value = t["operator"], t["field"], t["value"]
    return {
        "equals": f"{field} equals {value!r}",
        "contains": f"{field} contains {value!r}",
        "is_none": f"the contract has no {field} term",
        "is_unknown": f"{field} could not be determined from the contract",
        "list": f"{field} for every contract",
    }[op]


def compose_answer(
    t: Mapping[str, Any] | None, matches: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """Answer in the standard schema from the register rows that matched the template."""
    if t is None:
        return {
            "status": "insufficient_evidence",
            "answer": "",
            "claims": [],
            "missing_information": NO_TEMPLATE,
        }
    if not matches:
        return {
            "status": "answered",
            "answer": f"No contract in the register matches: {describe(t)}.",
            "claims": [],
            "missing_information": "",
        }
    listed = "; ".join(f"{m['contract_id']}: {m['value']}" for m in matches)
    claims = [
        {
            "text": f"{m['contract_id']}: {m['value']}",
            "citations": [{"clause_id": m["clause_id"], "quote": m["quote"]}],
        }
        for m in matches
        if m["clause_id"] and m["quote"]
    ]
    return {
        "status": "answered",
        "answer": f"{len(matches)} contract(s) match ({describe(t)}): {listed}.",
        "claims": claims,
        "missing_information": "",
    }
