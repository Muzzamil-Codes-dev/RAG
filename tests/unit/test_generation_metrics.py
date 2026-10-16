import pytest

from contract_intel.evaluation.generation_metrics import (
    abstention,
    citation_scores,
    redacted_handled,
)

PARENT = {"C001:6.1(b)": "C001:6.1", "C001:6.1": None, "C001:9": None}


def test_citation_scores_strict_and_lenient() -> None:
    s = citation_scores(cited=["C001:6.1"], gold=["C001:6.1(b)"], parent=PARENT)
    assert (s["precision"], s["recall"]) == (0.0, 0.0)
    assert (s["precision_lenient"], s["recall_lenient"]) == (1.0, 1.0)
    s = citation_scores(cited=["C001:6.1(b)", "C001:9"], gold=["C001:6.1(b)"], parent=PARENT)
    assert s["precision"] == 0.5 and s["recall"] == 1.0


def test_citation_scores_without_citations() -> None:
    s = citation_scores(cited=[], gold=["C001:9"], parent=PARENT)
    assert s["precision"] is None and s["recall"] == 0.0


def test_abstention_precision_and_recall_use_absent_questions_as_positives() -> None:
    rows = [
        {"answer_type": "absent", "abstained": True},
        {"answer_type": "absent", "abstained": False},
        {"answer_type": "answered", "abstained": True},
        {"answer_type": "answered", "abstained": False},
        {"answer_type": "redacted", "abstained": False},
    ]
    a = abstention(rows)
    assert a["precision"] == pytest.approx(0.5) and a["recall"] == pytest.approx(0.5)
    assert a["false_abstentions"] == 1 and a["missed_abstentions"] == 1
    assert a["redacted_abstained"] == 0


def test_redacted_handling_needs_the_word_and_the_gold_clause() -> None:
    final = {
        "status": "answered",
        "answer": "The cap is redacted ([***]).",
        "claims": [{"text": "Redacted.", "citations": [{"clause_id": "C001:9", "quote": "[***]"}]}],
    }
    assert redacted_handled(final, gold=["C001:9"], parent=PARENT) is True
    assert redacted_handled(final, gold=["C001:6.1"], parent=PARENT) is False
    silent = {**final, "answer": "The cap is $1m."}
    assert redacted_handled(silent, gold=["C001:9"], parent=PARENT) is False
