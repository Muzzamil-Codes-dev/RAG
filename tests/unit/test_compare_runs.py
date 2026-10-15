import pytest

from contract_intel.evaluation.compare import compare, paired_bootstrap_ci, wins_losses


def rows(values: dict[str, float], category: str = "exact") -> dict[str, dict[str, object]]:
    return {u: {"unit_id": u, "category": category, "value": v} for u, v in values.items()}


def test_wins_and_losses_are_per_unit_and_ties_ignored() -> None:
    a = {"Q1": 1.0, "Q2": 0.0, "Q3": 0.5, "Q4": 1.0}
    b = {"Q1": 1.0, "Q2": 1.0, "Q3": 0.0, "Q4": 1.0}
    assert wins_losses(a, b) == (1, 1)


def test_units_missing_from_either_run_are_an_error() -> None:
    with pytest.raises(ValueError, match="Q9"):
        wins_losses({"Q1": 1.0}, {"Q1": 1.0, "Q9": 0.0})


def test_bootstrap_ci_is_deterministic_and_brackets_the_mean_difference() -> None:
    diffs = [1.0] * 8 + [0.0] * 12  # mean 0.4
    lo, hi = paired_bootstrap_ci(diffs, n=2000, seed=7)
    assert (lo, hi) == paired_bootstrap_ci(diffs, n=2000, seed=7)
    assert lo < 0.4 < hi and lo > 0.1 and hi < 0.7


def test_bootstrap_of_identical_runs_is_zero_width() -> None:
    assert paired_bootstrap_ci([0.0] * 10, n=500, seed=1) == (0.0, 0.0)


def test_compare_reports_overall_and_per_category_with_mcnemar() -> None:
    a = {**rows({f"E{i}": 0.0 for i in range(10)}), **rows({"M1": 1.0, "M2": 1.0}, "multi_clause")}
    b = {**rows({f"E{i}": 1.0 for i in range(10)}), **rows({"M1": 1.0, "M2": 0.0}, "multi_clause")}
    out = compare(a, b, n_boot=1000, seed=3)
    overall = out["overall"]
    assert (overall["n"], overall["wins"], overall["losses"], overall["net"]) == (12, 10, 1, 9)
    assert overall["mean_a"] == pytest.approx(2 / 12)
    assert overall["mean_b"] == pytest.approx(11 / 12)
    assert overall["mcnemar_p"] == pytest.approx(0.01171875)  # exact binomial, 10 vs 1
    exact = out["by_category"]["exact"]
    assert exact["wins"] == 10 and exact["mcnemar_p"] == pytest.approx(0.001953125)
    assert out["by_category"]["multi_clause"]["net"] == -1
