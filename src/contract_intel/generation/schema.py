"""The answer schema (CLAUDE.md "Answer schema"), with clause IDs restricted per request.

No model-reported confidence. An answer is a status, a plain-language answer, a list of
claims each citing at least one evidence clause with a verbatim quote, and a note of what
information is missing. clause_id is an enum of exactly the clause IDs present in the
evidence given for this question, so the model cannot cite a clause it was not shown.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

Status = Literal["answered", "partially_answered", "insufficient_evidence", "conflicting_evidence"]
STATUSES: tuple[str, ...] = (
    "answered",
    "partially_answered",
    "insufficient_evidence",
    "conflicting_evidence",
)


class Citation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    clause_id: str
    quote: str


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    citations: list[Citation]


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Status
    answer: str
    claims: list[Claim]
    missing_information: str


def answer_json_schema(evidence_clause_ids: list[str]) -> dict[str, Any]:
    """JSON schema for structured output; clause_id is limited to the evidence IDs."""
    if not evidence_clause_ids:
        raise ValueError("an answer schema needs at least one evidence clause ID")
    citation = {
        "type": "object",
        "properties": {
            "clause_id": {"type": "string", "enum": sorted(set(evidence_clause_ids))},
            "quote": {"type": "string"},
        },
        "required": ["clause_id", "quote"],
        "additionalProperties": False,
    }
    claim = {
        "type": "object",
        "properties": {
            "text": {"type": "string"},
            "citations": {"type": "array", "items": citation},
        },
        "required": ["text", "citations"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {
            "status": {"type": "string", "enum": list(STATUSES)},
            "answer": {"type": "string"},
            "claims": {"type": "array", "items": claim},
            "missing_information": {"type": "string"},
        },
        "required": ["status", "answer", "claims", "missing_information"],
        "additionalProperties": False,
    }
