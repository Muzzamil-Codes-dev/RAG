import pytest

from contract_intel.evaluation.separation import auc, best_threshold, summary


def test_auc_is_one_for_perfect_separation_and_half_for_identical() -> None:
    assert auc(positives=[3.0, 4.0], negatives=[1.0, 2.0]) == 1.0
    assert auc(positives=[1.0, 1.0], negatives=[1.0, 1.0]) == 0.5
    assert auc(positives=[1.0, 2.0], negatives=[1.5]) == 0.5


def test_best_threshold_reports_balanced_accuracy_and_whether_it_separates() -> None:
    t = best_threshold(answered=[2.0, 3.0, 4.0], absent=[0.0, 1.0])
    assert t["balanced_accuracy"] == 1.0 and t["separates"] is True
    assert 1.0 < t["threshold"] <= 2.0
    overlap = best_threshold(answered=[1.0, 3.0], absent=[2.0, 0.0])
    assert overlap["separates"] is False and overlap["balanced_accuracy"] == pytest.approx(0.75)


def test_summary_gives_order_statistics() -> None:
    s = summary([1.0, 2.0, 3.0, 4.0, 5.0])
    assert (s["n"], s["min"], s["median"], s["max"]) == (5, 1.0, 3.0, 5.0)
    assert summary([])["n"] == 0
