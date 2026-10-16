"""Rank fusion for hybrid retrieval (R3 reciprocal rank fusion, R3b weighted min-max).

Both functions take ranked candidate lists from each retriever and return one fused list,
highest first. Ties keep the order in which items were first seen (retriever order, then
rank), so fusion is deterministic.
"""

from __future__ import annotations

from collections.abc import Hashable, Sequence


def _first_seen[T: Hashable](lists: Sequence[Sequence[T]]) -> dict[T, int]:
    seen: dict[T, int] = {}
    for items in lists:
        for item in items:
            seen.setdefault(item, len(seen))
    return seen


def rrf[T: Hashable](rankings: Sequence[Sequence[T]], k: int = 60) -> list[tuple[T, float]]:
    """score(d) = sum over rankings of 1 / (k + rank of d), ranks starting at 1."""
    scores: dict[T, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    order = _first_seen(rankings)
    return sorted(scores.items(), key=lambda kv: (-round(kv[1], 12), order[kv[0]]))


def minmax_fusion[T: Hashable](
    scored: Sequence[Sequence[tuple[T, float]]], weights: Sequence[float]
) -> list[tuple[T, float]]:
    """Weighted sum of min-max normalised scores; an item missing from a list scores 0 there."""
    if len(scored) != len(weights):
        raise ValueError("one weight per score list")
    fused: dict[T, float] = {}
    for items, weight in zip(scored, weights, strict=True):
        values = [s for _, s in items]
        lo, hi = (min(values), max(values)) if values else (0.0, 0.0)
        for item, s in items:
            norm = 1.0 if hi == lo else (s - lo) / (hi - lo)
            fused[item] = fused.get(item, 0.0) + weight * norm
        for item in fused:
            fused.setdefault(item, 0.0)
    order = _first_seen([[i for i, _ in items] for items in scored])
    return sorted(fused.items(), key=lambda kv: (-round(kv[1], 12), order[kv[0]]))
