"""Request and response models for POST /ask.

AskResponse is the standard answer schema (status, answer, claims with citations,
missing_information) plus how the answer was produced: route, evidence clause IDs,
validation outcome, retry, abstention, latency and the versions that produced it.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from contract_intel.generation.schema import Answer


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=4000)
    contract_ids: list[str] = Field(default_factory=list, max_length=2)


class Validation(BaseModel):
    # accepted | accepted_after_retry | abstained_by_validation | model_abstained | register
    outcome: str
    passed_first_attempt: bool | None
    failures_first_attempt: list[str]  # failure categories only, never quoted text
    failures_retry: list[str]


class PortfolioInfo(BaseModel):
    template: dict[str, Any] | None
    # set when the model's template was rejected: fits, field, operator, value, reasons
    rejected_template: dict[str, Any] | None = None
    split: str
    rows: list[dict[str, Any]]


class AskResponse(Answer):
    request_id: str
    route: Literal["single", "comparison", "portfolio"]
    evidence_clause_ids: list[str]
    closest_clauses: list[str]
    clause_headings: dict[str, str] = Field(default_factory=dict)  # clause ID -> heading path
    validation: Validation
    retry_used: bool
    abstained: bool
    latency_ms: float
    node_latency_ms: dict[str, float]
    versions: dict[str, Any]
    portfolio: PortfolioInfo | None = None
