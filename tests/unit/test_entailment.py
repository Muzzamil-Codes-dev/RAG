"""G0.3 entailment judge: items, schema, verdict policy and the pipeline path (mocked model)."""

from typing import Any

from contract_intel.generation.context import EvidenceUnit
from contract_intel.generation.pipeline import answer_question
from contract_intel.providers.base import StructuredResult, Usage
from contract_intel.validation.entailment import (
    EntailmentJudge,
    build_items,
    judge_failures,
    judge_schema,
    render_judge_prompt,
)

TEXTS = {
    "C001:5": "5. Payment. Invoices are payable within thirty (30) days of receipt.",
    "C001:9": "9. Law. This Agreement is governed by the laws of Delaware.",
}
HEADINGS = {"C001:5": "5 Payment", "C001:9": "9 Law"}
UNITS = [
    EvidenceUnit("E1", "C001", ("C001:5",), "5 Payment", TEXTS["C001:5"]),
    EvidenceUnit("E2", "C001", ("C001:9",), "9 Law", TEXTS["C001:9"]),
]
GOOD = {
    "status": "answered",
    "answer": "Invoices are payable within 30 days.",
    "claims": [
        {
            "text": "Payment is due within thirty days.",
            "citations": [{"clause_id": "C001:5", "quote": "payable within thirty (30) days"}],
        }
    ],
    "missing_information": "",
}


def verdicts(**by_item: str) -> dict[str, Any]:
    return {
        "items": [
            {"item_id": i, "verdict": v, "reason": f"reason for {i}"} for i, v in by_item.items()
        ]
    }


class Scripted:
    """Returns replies in order; records prompts and schemas."""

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
        return StructuredResult(data, str(data), Usage(300, 50, 0.002, 4.0, "fake", "stop"))


# items and prompt


def test_items_are_each_claim_plus_the_answer_as_a_whole() -> None:
    items = build_items(GOOD, ["C001"], TEXTS)
    assert [(i.item_id, i.kind, i.clause_ids) for i in items] == [
        ("claim1", "claim", ("C001:5",)),
        ("answer", "answer", ("C001:5",)),
    ]


def test_absence_statement_becomes_an_item_judged_against_all_of_that_contracts_evidence() -> None:
    a = {
        **GOOD,
        "status": "partially_answered",
        "answer": "Invoices are payable within 30 days. "
        "The evidence for C001 does not state a cap.",
    }
    absence = [i for i in build_items(a, ["C001"], TEXTS) if i.kind == "absence"]
    assert len(absence) == 1 and set(absence[0].clause_ids) == set(TEXTS)


def test_redaction_statements_are_not_absence_items() -> None:
    a = {**GOOD, "answer": "The cap is not disclosed in the agreement; it is redacted [***]."}
    assert not [i for i in build_items(a, ["C001"], TEXTS) if i.kind == "absence"]


def test_prompt_carries_question_full_clause_text_with_id_and_heading() -> None:
    items = build_items(GOOD, ["C001"], TEXTS)
    prompt = render_judge_prompt("When is payment due?", GOOD, items, TEXTS, HEADINGS)
    assert "When is payment due?" in prompt
    assert TEXTS["C001:5"] in prompt  # the full clause, not just the quote
    assert 'id="C001:5"' in prompt and 'heading="5 Payment"' in prompt
    assert "C001:9" not in prompt  # only clauses an item refers to


def test_schema_is_strict_with_item_ids_as_an_enum() -> None:
    s = judge_schema(["claim1", "answer"])
    item = s["properties"]["items"]["items"]
    assert s["additionalProperties"] is False and item["additionalProperties"] is False
    assert item["properties"]["item_id"]["enum"] == ["claim1", "answer"]
    assert item["properties"]["verdict"]["enum"] == [
        "supported",
        "partially_supported",
        "not_supported",
        "contradicted",
    ]
    assert set(item["required"]) == {"item_id", "verdict", "reason"}


# verdict policy


def test_not_supported_and_contradicted_fail_partially_supported_does_not() -> None:
    items = build_items(GOOD, ["C001"], TEXTS)
    assert judge_failures(items, verdicts(claim1="supported", answer="partially_supported")) == []
    fails = judge_failures(items, verdicts(claim1="contradicted", answer="not_supported"))
    assert len(fails) == 2 and "reason for claim1" in fails[0]


def test_missing_or_unparseable_judge_output_fails_closed() -> None:
    items = build_items(GOOD, ["C001"], TEXTS)
    assert judge_failures(items, verdicts(claim1="supported"))  # no verdict for answer
    assert judge_failures(items, None)


# pipeline path


def run(generator: Scripted, judge_model: Scripted | None) -> Any:
    judge = EntailmentJudge(judge_model, "judge system") if judge_model else None
    return answer_question(
        "When is payment due?",
        UNITS,
        TEXTS,
        generator,
        "system",
        absence_rule=True,
        judge=judge,
        clause_headings=HEADINGS,
    )


def test_judge_pass_returns_the_answer() -> None:
    judge = Scripted([verdicts(claim1="supported", answer="supported")])
    out = run(Scripted([GOOD]), judge)
    assert out.final == GOOD and not out.retried and len(judge.prompts) == 1
    assert out.attempts[0]["judge"]["verdicts"]["claim1"]["verdict"] == "supported"


def test_judge_block_retries_with_reason_then_abstains_with_closest_clauses() -> None:
    gen = Scripted([GOOD, GOOD])
    judge = Scripted(
        [verdicts(claim1="supported", answer="not_supported")] * 2,
    )
    out = run(gen, judge)
    assert out.abstained_by_validation and out.final["status"] == "insufficient_evidence"
    assert out.closest_clauses == ["C001:5", "C001:9"]
    assert "reason for answer" in gen.prompts[1]  # judge reason fed back to the retry
    assert len(judge.prompts) == 2


def test_judge_block_then_clean_retry_is_accepted() -> None:
    gen = Scripted([GOOD, GOOD])
    judge = Scripted(
        [
            verdicts(claim1="contradicted", answer="supported"),
            verdicts(claim1="supported", answer="supported"),
        ]
    )
    out = run(gen, judge)
    assert out.retried and not out.abstained_by_validation and out.final == GOOD


def test_no_judge_call_when_a_deterministic_check_failed() -> None:
    wrong = {**GOOD, "answer": "Invoices are payable within 45 days."}  # number check fails
    judge = Scripted([])
    out = run(Scripted([wrong, wrong]), judge)
    assert out.abstained_by_validation and judge.prompts == []


def test_without_a_judge_behaviour_is_unchanged() -> None:
    out = run(Scripted([GOOD]), None)
    assert out.final == GOOD and "judge" not in out.attempts[0]
