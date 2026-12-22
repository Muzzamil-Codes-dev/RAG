from pathlib import Path
from typing import Any

import pytest

from contract_intel.evaluation.paired_run import fingerprint, needs_grading, summarise
from tests.agent_fakes import NO_ANSWER, NOTICE, PAYMENT


def before(grade: str, answer_type: str = "answered") -> dict[str, Any]:
    return {"grade": grade, "answer_type": answer_type}


def after(qid: str, grade: str, path: str, final: dict[str, Any]) -> dict[str, Any]:
    return {"question_id": qid, "grade": grade, "path": path, "final": final,
            "cost_usd": 0.02, "grader_cost_usd": 0.01}  # fmt: skip


BASELINE = {
    "Q1": before("correct"),
    "Q2": before("incorrect"),
    "Q3": before("correct", "absent"),
    "Q4": before("partially_correct"),
}


def test_only_what_the_grader_would_see_differently_is_graded_again() -> None:
    assert not needs_grading(NOTICE, {**NOTICE, "missing_information": "other words"})
    assert not needs_grading(NO_ANSWER, {**NO_ANSWER, "missing_information": "looked further"})
    assert needs_grading(NO_ANSWER, NOTICE) and needs_grading(PAYMENT, NOTICE)


def test_the_summary_counts_gains_and_losses_and_says_when_it_is_partial() -> None:
    rows = [
        after("Q1", "correct", "accepted", NOTICE),
        after("Q2", "correct", "agent_answered", NOTICE),
        after("Q3", "incorrect", "agent_answered", NOTICE),
    ]
    out = summarise("A1", BASELINE, rows)
    assert (out["wins"], out["losses"], out["escalated"], out["complete"]) == (1, 1, 2, False)
    assert out["mcnemar_p"] == 1.0 and out["cost_usd"] == pytest.approx(0.06)
    assert out["abstention_agent"]["recall"] == 0.0  # Q3 has no answer, and one was given
    assert [c["question_id"] for c in out["changed"]] == ["Q2", "Q3"]
    rows.append(after("Q4", "partially_correct", "agent_rejected", NO_ANSWER))
    assert summarise("A1", BASELINE, rows)["complete"]


def test_no_finished_questions_is_not_an_error() -> None:
    assert summarise("A1", BASELINE, [])["questions"] == 0


def test_the_fingerprint_changes_with_the_code(tmp_path: Path) -> None:
    file = tmp_path / "a.py"
    file.write_text("x = 1")
    first = fingerprint([file])
    file.write_text("x = 2")
    assert fingerprint([file]) != first
