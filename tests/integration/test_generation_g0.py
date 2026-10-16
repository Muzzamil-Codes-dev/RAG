"""G0 question loop end to end with a mocked LLM (no network)."""

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from contract_intel.domain.models import Clause
from contract_intel.providers.base import StructuredResult, Usage
from contract_intel.retrieval.chunking import Chunk

spec = importlib.util.spec_from_file_location("generation_eval", Path("scripts/generation_eval.py"))
assert spec and spec.loader
generation_eval = importlib.util.module_from_spec(spec)
sys.modules["generation_eval"] = generation_eval
spec.loader.exec_module(generation_eval)

TEXT = "1. Term. Two years from signing.\n2. Payment. Payable within thirty (30) days.\n"


def clause(n: str, marker: str, end: str | None) -> Clause:
    s = TEXT.index(marker)
    e = TEXT.index(end) if end else len(TEXT) - 1
    return Clause(
        clause_id=f"C001:{n}", document_id="C001:base", contract_id="C001", number=n,
        heading=None, heading_path=[f"{n}"], parent_id=None, level=1, text=TEXT[s:e],
        page_start=1, page_end=1, char_start=s, char_end=e, is_redacted=False,
    )  # fmt: skip


@dataclass
class FakeContract:
    contract_id: str
    text: str
    clauses: list[Clause]


CORPUS = {
    "C001": FakeContract(
        "C001", TEXT, [clause("1", "1. Term", "2. Payment"), clause("2", "2. Payment", None)]
    )
}


def retrieve(query: str, k: int, contract_id: str | None) -> list[tuple[Chunk, float]]:
    out = []
    for i, c in enumerate(reversed(CORPUS["C001"].clauses)):  # payment clause first
        out.append(
            (
                Chunk(
                    chunk_id=f"C001:clause:{i:04d}",
                    contract_id="C001",
                    text=c.text,
                    char_start=c.char_start,
                    char_end=c.char_end,
                    token_count=5,
                    strategy="clause_500",
                ),
                1.0 - i / 10,
            )
        )
    return out[:k]


class FakeLLM:
    model = "fake"

    def __init__(self, replies: list[dict[str, Any]]) -> None:
        self.replies = replies
        self.calls = 0

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult:
        data = self.replies[min(self.calls, len(self.replies) - 1)]
        self.calls += 1
        return StructuredResult(data, str(data), Usage(200, 40, 0.0008, 3.0, "fake", "end_turn"))


ANSWERED = {
    "question_id": "Q900",
    "question": "When is payment due?",
    "category": "numeric",
    "split": "dev",
    "contract_ids": ["C001"],
    "answer": "Within 30 days.",
    "answer_type": "answered",
    "evidence": [
        {
            "contract_id": "C001",
            "page": 1,
            "quote": "Payable within thirty (30) days",
            "clause_number": "2",
        }
    ],
}
ABSENT = {
    "question_id": "Q901",
    "question": "What is the liability cap?",
    "category": "no_answer",
    "split": "dev",
    "contract_ids": ["C001"],
    "answer": None,
    "answer_type": "absent",
    "near_miss": False,
    "evidence": [],
}
GOOD = {
    "status": "answered",
    "answer": "Within 30 days.",
    "claims": [
        {
            "text": "Payable in 30 days.",
            "citations": [{"clause_id": "C001:2", "quote": "within thirty (30) days"}],
        }
    ],
    "missing_information": "",
}
ABSTAIN = {
    "status": "insufficient_evidence",
    "answer": "",
    "claims": [],
    "missing_information": "No cap stated.",
}


def test_answered_and_absent_questions_flow_through_validation_and_metrics() -> None:
    llm = FakeLLM([GOOD])
    grader = FakeLLM([{"grade": "correct", "reason": "same value"}])
    rows = generation_eval.run_questions([ANSWERED], CORPUS, retrieve, llm, "system", 5, grader)
    [r] = rows
    assert r["final"] == GOOD and not r["retried"] and r["gold_clause_ids"] == ["C001:2"]
    assert r["citation"]["precision"] == 1.0 and r["gold_in_evidence"] is True
    assert r["grade"] == "correct" and r["evidence"][0]["clause_ids"] == ["C001:2"]

    rows = generation_eval.run_questions(
        [ABSENT], CORPUS, retrieve, FakeLLM([ABSTAIN]), "system", 5
    )
    [a] = rows
    assert a["abstained"] is True and a["citation"]["recall"] is None
    summary = generation_eval._summary([r, a])
    assert summary["abstention"]["precision"] == 1.0 and summary["abstention"]["recall"] == 1.0


def test_a_hallucinated_number_is_retried_then_abstained() -> None:
    wrong = {**GOOD, "answer": "Within 45 days."}
    [r] = generation_eval.run_questions(
        [ANSWERED], CORPUS, retrieve, FakeLLM([wrong, wrong]), "system", 5
    )
    assert r["retried"] and r["abstained_by_validation"] and r["numeric_ok_first"] is False
    assert r["closest_clauses"] == ["C001:2", "C001:1"]
