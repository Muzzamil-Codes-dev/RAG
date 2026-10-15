"""Clause-level hit rule and retrieval metrics.

A retrieved chunk is a hit for a gold clause when it covers at least half of the clause's
span (clause plus descendants) or contains one of the clause's labelled quotes in full.
Rank metrics work on the per-rank sets of gold clause IDs hit, so any chunking strategy
is scored against the same clause-level targets.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

Span = tuple[int, int]


@dataclass(frozen=True)
class GoldTarget:
    contract_id: str
    clause_id: str
    span: Span
    quotes: tuple[Span, ...]


@dataclass(frozen=True)
class Retrieved:
    chunk_id: str
    contract_id: str
    span: Span
    tokens: int


def _overlap(a: Span, b: Span) -> int:
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def is_hit(chunk: Retrieved, target: GoldTarget, min_fraction: float = 0.5) -> bool:
    if chunk.contract_id != target.contract_id:
        return False
    width = max(target.span[1] - target.span[0], 1)
    if _overlap(chunk.span, target.span) >= min_fraction * width:
        return True
    return any(chunk.span[0] <= s and e <= chunk.span[1] for s, e in target.quotes)


def hit_sets(
    ranked: Sequence[Retrieved], targets: Iterable[GoldTarget], min_fraction: float = 0.5
) -> list[set[str]]:
    targets = list(targets)
    return [{t.clause_id for t in targets if is_hit(c, t, min_fraction)} for c in ranked]


def _check(gold: set[str]) -> None:
    if not gold:
        raise ValueError("a scored question needs at least one gold clause")


def recall_at_k(sets: Sequence[set[str]], gold: set[str], k: int) -> float:
    _check(gold)
    found = set().union(*sets[:k]) if sets[:k] else set()
    return len(found & gold) / len(gold)


def full_recall_at_k(sets: Sequence[set[str]], gold: set[str], k: int) -> bool:
    return recall_at_k(sets, gold, k) == 1.0


def reciprocal_rank(sets: Sequence[set[str]]) -> float:
    for rank, s in enumerate(sets, 1):
        if s:
            return 1.0 / rank
    return 0.0


def budget_recall(
    sets: Sequence[set[str]], tokens: Sequence[int], gold: set[str], budget: int
) -> float:
    """Recall over the top-ranked chunks whose cumulative tokens fit within `budget`."""
    used, k = 0, 0
    for t in tokens:
        if used + t > budget:
            break
        used += t
        k += 1
    return recall_at_k(sets, gold, k)


def aggregate(rows: Sequence[dict[str, Any]], metrics: Sequence[str]) -> dict[str, Any]:
    """Mean of each metric overall and per category; None values are skipped."""

    def summarise(group: Sequence[dict[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {"n": len(group)}
        for m in metrics:
            vals = [float(r[m]) for r in group if r.get(m) is not None]
            out[m] = sum(vals) / len(vals) if vals else None
        return out

    by_cat: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_cat.setdefault(str(row["category"]), []).append(row)
    return {
        "overall": summarise(rows),
        "by_category": {cat: summarise(group) for cat, group in sorted(by_cat.items())},
    }
