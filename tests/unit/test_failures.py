from contract_intel.evaluation.failures import (
    FAILURE_CATEGORIES,
    best_rank,
    failed_rows,
    hittable,
    validate_labels,
)
from contract_intel.evaluation.retrieval_metrics import GoldTarget, Retrieved


def row(unit: str, r5: float | None, scored: bool = True) -> dict[str, object]:
    return {
        "unit_id": unit,
        "scored": scored,
        "within": {"recall@5": r5, "ranked": [{"hits": []}, {"hits": ["C001:2"]}]},
    }


def test_failed_rows_are_scored_units_missing_a_gold_clause_in_the_top_five() -> None:
    rows = [row("Q1", 1.0), row("Q2", 0.5), row("Q3", 0.0), row("Q4", None, scored=False)]
    assert [r["unit_id"] for r in failed_rows(rows)] == ["Q2", "Q3"]


def test_best_rank_is_the_first_rank_with_any_hit() -> None:
    assert best_rank(row("Q1", 1.0)) == 2
    assert best_rank({"within": {"ranked": [{"hits": []}]}}) is None


def test_hittable_asks_whether_any_chunk_in_the_contract_satisfies_the_hit_rule() -> None:
    target = GoldTarget("C001", "C001:2", (100, 1100), ((500, 900),))
    # 49% and 48% of the clause; the quote [500, 900) straddles the boundary
    split = [Retrieved("a", "C001", (0, 590), 500), Retrieved("b", "C001", (600, 1080), 500)]
    assert not hittable(target, split)  # neither half the clause nor the whole quote
    whole = [Retrieved("c", "C001", (450, 950), 500)]
    assert hittable(target, whole)


def test_labels_must_cover_every_failure_with_a_known_category_and_reason() -> None:
    assert "chunking" in FAILURE_CATEGORIES and "label" in FAILURE_CATEGORIES
    good = {"Q2": {"failure_category": "ranking", "reason": "gold at rank 7"}}
    assert validate_labels(good, ["Q2"]) == []
    problems = validate_labels(
        {"Q2": {"failure_category": "vibes", "reason": ""}, "Q9": {"failure_category": "label"}},
        ["Q2", "Q3"],
    )
    assert problems == [
        "Q2: unknown failure_category 'vibes'",
        "Q2: missing reason",
        "Q3: not labelled",
        "Q9: labelled but not a failure",
    ]


def test_categories_are_the_fixed_list() -> None:
    assert FAILURE_CATEGORIES == (
        "parsing",
        "chunking",
        "metadata",
        "lexical",
        "embedding",
        "ranking",
        "context",
        "generation",
        "label",
    )
