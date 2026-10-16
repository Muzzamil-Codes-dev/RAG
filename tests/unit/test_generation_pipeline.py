from typing import Any

from contract_intel.generation.context import EvidenceUnit
from contract_intel.generation.pipeline import answer_question
from contract_intel.providers.base import StructuredResult, Usage

UNITS = [
    EvidenceUnit(
        "E1", "C001", ("C001:5",), "5 Payment", "5. Payment. Payable within thirty (30) days."
    ),
    EvidenceUnit("E2", "C001", ("C001:9",), "9 Law", "9. Law. Governed by the laws of Delaware."),
    EvidenceUnit("E3", "C001", ("C001:7", "C001:8"), "7 Term", "7. Term. Two years. 8. Renewal."),
    EvidenceUnit("E4", "C001", ("C001:2",), "2 Scope", "2. Scope. Supply of products."),
]
TEXTS = {
    "C001:5": "5. Payment. Payable within thirty (30) days.",
    "C001:9": "9. Law. Governed by the laws of Delaware.",
    "C001:7": "7. Term. Two years.",
    "C001:8": "8. Renewal.",
    "C001:2": "2. Scope. Supply of products.",
}
GOOD = {
    "status": "answered",
    "answer": "Within 30 days.",
    "claims": [
        {
            "text": "Payable within 30 days.",
            "citations": [{"clause_id": "C001:5", "quote": "within thirty (30) days"}],
        }
    ],
    "missing_information": "",
}
BAD = {**GOOD, "answer": "Within 45 days."}


class ScriptedProvider:
    model = "fake"

    def __init__(self, replies: list[dict[str, Any] | None]) -> None:
        self.replies = replies
        self.prompts: list[str] = []
        self.schemas: list[dict[str, Any]] = []

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult:
        self.prompts.append(prompt)
        self.schemas.append(schema)
        data = self.replies[len(self.prompts) - 1]
        usage = Usage(100, 20, 0.001, 5.0, "fake", "end_turn")
        return StructuredResult(data=data, raw_text=str(data), usage=usage)


def test_valid_first_answer_is_returned_without_retry() -> None:
    p = ScriptedProvider([GOOD])
    out = answer_question("When is payment due?", UNITS, TEXTS, p, "system")
    assert out.final == GOOD and out.retried is False and out.abstained_by_validation is False
    enum = p.schemas[0]["properties"]["claims"]["items"]["properties"]["citations"]["items"]
    assert enum["properties"]["clause_id"]["enum"] == sorted(TEXTS)


def test_failed_answer_is_retried_once_with_the_failures_as_feedback() -> None:
    p = ScriptedProvider([BAD, GOOD])
    out = answer_question("When is payment due?", UNITS, TEXTS, p, "system")
    assert out.retried is True and out.final == GOOD
    assert "number not quoted: 45" in p.prompts[1]


def test_second_failure_abstains_and_returns_the_three_closest_clauses() -> None:
    p = ScriptedProvider([BAD, None])
    out = answer_question("When is payment due?", UNITS, TEXTS, p, "system")
    assert out.abstained_by_validation is True
    assert out.final["status"] == "insufficient_evidence" and out.final["claims"] == []
    assert out.closest_clauses == ["C001:5", "C001:9", "C001:7"]
    assert len(out.attempts) == 2 and out.attempts[1]["failures"][0].startswith("schema")


def test_prompt_marks_evidence_as_data_and_groups_comparisons_by_contract() -> None:
    units = [UNITS[0], EvidenceUnit("E2", "C002", ("C002:3",), "3 Pay", "3. Pay in 60 days.")]
    texts = {"C001:5": TEXTS["C001:5"], "C002:3": "3. Pay in 60 days."}
    p = ScriptedProvider([{**GOOD, "status": "insufficient_evidence", "answer": "", "claims": []}])
    answer_question(
        "Compare payment terms in C001 and C002.", units, texts, p, "system", comparison=True
    )
    assert "## Contract C001" in p.prompts[0] and "## Contract C002" in p.prompts[0]
    assert '<evidence id="E1"' in p.prompts[0]
