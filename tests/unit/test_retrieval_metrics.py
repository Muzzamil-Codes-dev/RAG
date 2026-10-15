import pytest

from contract_intel.evaluation.retrieval_metrics import (
    GoldTarget,
    Retrieved,
    aggregate,
    budget_recall,
    full_recall_at_k,
    hit_sets,
    is_hit,
    recall_at_k,
    reciprocal_rank,
)

# A clause spanning [100, 300) with its labelled quote at [180, 220).
TARGET = GoldTarget(contract_id="C001", clause_id="C001:5", span=(100, 300), quotes=((180, 220),))


def r(start: int, end: int, cid: str = "C001", tokens: int = 500) -> Retrieved:
    return Retrieved(chunk_id=f"{cid}:{start}", contract_id=cid, span=(start, end), tokens=tokens)


# hit rule: >= 50% of the gold clause span, or the full gold quote


def test_chunk_holding_half_the_clause_is_a_hit() -> None:
    assert is_hit(r(0, 200), TARGET)  # covers [100, 200): exactly 50%
    assert not is_hit(r(0, 199), TARGET)  # 49.5%, and the quote [180, 220) is cut


def test_chunk_holding_the_full_quote_is_a_hit_even_below_half_the_clause() -> None:
    assert is_hit(r(170, 230), TARGET)  # 30% of the clause, whole quote
    assert not is_hit(r(185, 260), TARGET)  # quote start cut off, 37.5% of the clause


def test_any_one_of_several_quotes_is_enough() -> None:
    target = GoldTarget("C001", "C001:5", (100, 1100), ((150, 160), (900, 950)))
    assert is_hit(r(890, 960), target)


def test_chunk_from_another_contract_is_never_a_hit() -> None:
    assert not is_hit(r(0, 400, cid="C002"), TARGET)


# rank metrics over the per-rank sets of gold clause IDs hit

GOLD = {"C001:5", "C001:9"}
SETS = [set(), {"C001:5"}, set(), {"C001:9", "C001:5"}, set(), {"C001:9"}]


def test_hit_sets_mark_each_rank() -> None:
    other = GoldTarget("C001", "C001:9", (1000, 1100), ((1000, 1010),))
    ranked = [r(0, 50), r(100, 250), r(1000, 1100)]
    assert hit_sets(ranked, [TARGET, other]) == [set(), {"C001:5"}, {"C001:9"}]


def test_recall_at_k_is_the_share_of_gold_clauses_hit_in_the_top_k() -> None:
    assert recall_at_k(SETS, GOLD, 1) == 0.0
    assert recall_at_k(SETS, GOLD, 2) == 0.5
    assert recall_at_k(SETS, GOLD, 5) == 1.0


def test_full_recall_needs_every_gold_clause() -> None:
    assert full_recall_at_k(SETS, GOLD, 3) is False
    assert full_recall_at_k(SETS, GOLD, 4) is True


def test_reciprocal_rank_uses_the_first_rank_hitting_any_gold_clause() -> None:
    assert reciprocal_rank(SETS) == 0.5
    assert reciprocal_rank([set(), set()]) == 0.0


def test_budget_recall_takes_chunks_in_rank_order_until_the_budget_is_spent() -> None:
    tokens = [500, 500, 500, 500, 500, 500]
    assert budget_recall(SETS, tokens, GOLD, budget=1500) == 0.5  # ranks 1-3
    assert budget_recall(SETS, [400, 400, 400, 300, 500, 500], GOLD, budget=1500) == 1.0
    assert budget_recall(SETS, [1600, 10, 10, 10, 10, 10], GOLD, budget=1500) == 0.0


def test_metrics_reject_empty_gold() -> None:
    with pytest.raises(ValueError):
        recall_at_k(SETS, set(), 5)


# aggregation


def test_aggregate_means_overall_and_per_category_skipping_missing_values() -> None:
    rows = [
        {"category": "exact", "recall@5": 1.0, "full_recall@5": None},
        {"category": "exact", "recall@5": 0.0, "full_recall@5": None},
        {"category": "multi_clause", "recall@5": 0.5, "full_recall@5": 0.0},
    ]
    out = aggregate(rows, ["recall@5", "full_recall@5"])
    assert out["overall"] == {"n": 3, "recall@5": 0.5, "full_recall@5": 0.0}
    assert out["by_category"]["exact"] == {"n": 2, "recall@5": 0.5, "full_recall@5": None}
    assert out["by_category"]["multi_clause"]["full_recall@5"] == 0.0
