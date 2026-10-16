import pytest

from contract_intel.evaluation.generation_metrics import (
    abstention,
    citation_scores,
    gold_coverage,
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


def test_gold_coverage_needs_the_gold_clause_own_text_inside_a_unit() -> None:
    spans = {"C001:1": (0, 10), "C001:1.8": (200, 260), "C002:2": (50, 90)}
    # an ancestor heading (C001:1) is in a unit, but 1.8's own text is not
    out = gold_coverage({"C001": ["C001:1.8"]}, {"C001": [(0, 120)]}, spans)
    assert out["each"] is False and out["covered"] == {"C001": []}
    # a sliver: the unit holds only part of 1.8
    assert gold_coverage({"C001": ["C001:1.8"]}, {"C001": [(210, 300)]}, spans)["each"] is False
    assert gold_coverage({"C001": ["C001:1.8"]}, {"C001": [(150, 300)]}, spans)["each"] is True


def test_gold_coverage_gives_no_cross_contract_credit_in_comparisons() -> None:
    spans = {"C001:1.8": (200, 260), "C002:2": (50, 90)}
    gold = {"C001": ["C001:1.8"], "C002": ["C002:2"]}
    one_side = gold_coverage(gold, {"C001": [(150, 300)], "C002": [(100, 400)]}, spans)
    assert one_side["each"] is False and one_side["covered"]["C001"] == ["C001:1.8"]
    # C002's span range matches but belongs to C001's units: no credit
    crossed = gold_coverage(gold, {"C001": [(150, 300), (0, 100)], "C002": []}, spans)
    assert crossed["each"] is False
    both = gold_coverage(gold, {"C001": [(150, 300)], "C002": [(0, 100)]}, spans)
    assert both["each"] is True and both["all"] is True


def test_gold_coverage_all_requires_every_gold_clause() -> None:
    spans = {"C001:2": (0, 10), "C001:3": (20, 30)}
    out = gold_coverage({"C001": ["C001:2", "C001:3"]}, {"C001": [(0, 15)]}, spans)
    assert out["each"] is True and out["all"] is False


def test_gold_coverage_counts_a_split_long_clause_when_the_quoted_text_is_in_a_unit() -> None:
    spans = {"C014:13": (0, 2800)}  # longer than any unit
    units = {"C014": [(0, 1500)]}
    assert gold_coverage({"C014": ["C014:13"]}, units, spans)["each"] is False
    quoted = {"C014:13": [(12, 140)]}
    assert gold_coverage({"C014": ["C014:13"]}, units, spans, quoted)["each"] is True
    elsewhere = {"C014:13": [(1600, 1700)]}  # the unit is a sliver without the quote
    assert gold_coverage({"C014": ["C014:13"]}, units, spans, elsewhere)["each"] is False
