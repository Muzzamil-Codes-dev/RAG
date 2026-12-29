"""Request and response models, most of them for POST /ask.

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
    # adaptive: verify the first answer and research it further if needed (the default when an
    # agent is configured). baseline: the G0.2 answer as evaluated.
    mode: Literal["baseline", "adaptive"] | None = None
    fresh: bool = False  # answer anew, and replace the saved answer if there is one


class Validation(BaseModel):
    # accepted | accepted_after_retry | abstained_by_validation | model_abstained | register,
    # or the verification path when an agent took over
    outcome: str
    passed_first_attempt: bool | None
    failures_first_attempt: list[str]  # failure categories only, never quoted text
    failures_retry: list[str]


class PortfolioInfo(BaseModel):
    template: dict[str, Any] | None
    # set when the model's template was rejected: fits, field, operator, value, reasons
    rejected_template: dict[str, Any] | None = None
    plan: dict[str, Any] | None = None
    matching: list[str] = Field(default_factory=list)
    split: str
    rows: list[dict[str, Any]]


class Verification(BaseModel):
    # accepted | unverified | agent_answered | agent_abstained | agent_rejected | agent_stopped
    path: str
    first_verdict: dict[str, Any] | None
    agent_verdict: dict[str, Any] | None
    agent_turns: int
    agent_stopped: str | None


class FirstAnswer(Answer):
    """An answer that passed the quote and number checks but not yet the verifier."""

    route: Literal["single", "comparison", "portfolio"]
    clause_headings: dict[str, str]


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
    mode: Literal["baseline", "adaptive"] = "baseline"
    verification: Verification | None = None
    steps: list[dict[str, Any]] = Field(default_factory=list)
    cost_usd: float = 0.0
    saved_at: str | None = None  # when a repeated answer was saved (UTC); null for a new one


class ContractInfo(BaseModel):
    contract_id: str
    title: str
    contract_type: str
    parties: str
    pages: int
    uploaded: bool


class ClauseInfo(BaseModel):
    clause_id: str
    heading: str
    page_start: int
    page_end: int
    text: str


class SummaryEstimate(BaseModel):
    title: str
    pages: int
    cost_usd: float


class HighlightRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    clause_id: str = Field(max_length=200)
    quote: str = Field(max_length=6000)


class HighlightInfo(BaseModel):
    page: int
    rects: list[tuple[float, float, float, float]]


class Outcomes(BaseModel):
    answered: int
    partially_answered: int
    declined: int
    failed: int


class Latency(BaseModel):
    median: float | None
    p95: float | None
    measured: int  # questions behind the two times: every one that was not a saved answer


class UsageCost(BaseModel):
    total: float
    per_1000: float | None  # over the questions whose cost is known


class Day(BaseModel):
    date: str
    total: int
    failed: int


class UsageSummary(BaseModel):
    days: int
    total: int
    outcomes: Outcomes
    saved: int
    latency_ms: Latency
    cost_usd: UsageCost
    by_day: list[Day]


class ReleaseCheckItem(BaseModel):
    name: str
    label: str
    baseline: float | None
    candidate: float | None
    limit: str
    unit: Literal["questions", "usd", "ms"]
    status: Literal["pass", "fail", "not_measured"]
    reason: str


class ReleaseCheck(BaseModel):
    baseline: str
    candidate: str
    questions: int
    verdict: Literal["ship", "dont_ship", "not_enough_data"]
    checks: list[ReleaseCheckItem]
