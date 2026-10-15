"""Paired comparison of two runs on one per-unit metric (Recall@5 by default).

A win is a unit where run B scores higher than run A, a loss the reverse; ties do not
count. McNemar's test is the exact two-sided binomial test on the discordant units
(wins vs losses), which also handles fractional multi-clause recall. The 95% CI for the
mean difference (B - A) is a seeded paired bootstrap over units.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
from scipy.stats import binomtest


def _paired(a: Mapping[str, float], b: Mapping[str, float]) -> list[str]:
    if set(a) != set(b):
        diff = sorted(set(a) ^ set(b))
        raise ValueError(f"runs cover different units: {diff[:10]}")
    return sorted(a)


def wins_losses(a: Mapping[str, float], b: Mapping[str, float]) -> tuple[int, int]:
    units = _paired(a, b)
    wins = sum(1 for u in units if b[u] > a[u])
    losses = sum(1 for u in units if b[u] < a[u])
    return wins, losses


def mcnemar_p(wins: int, losses: int) -> float:
    if wins + losses == 0:
        return 1.0
    return float(binomtest(wins, wins + losses, 0.5).pvalue)


def paired_bootstrap_ci(
    diffs: Sequence[float], n: int = 10_000, seed: int = 0, level: float = 0.95
) -> tuple[float, float]:
    d = np.asarray(diffs, dtype=np.float64)
    rng = np.random.default_rng(seed)
    means = d[rng.integers(0, len(d), size=(n, len(d)))].mean(axis=1)
    tail = (1 - level) / 2 * 100
    lo, hi = np.percentile(means, [tail, 100 - tail])
    return round(float(lo), 6), round(float(hi), 6)


def _block(
    units: list[str], a: Mapping[str, float], b: Mapping[str, float], n_boot: int, seed: int
) -> dict[str, Any]:
    sub_a, sub_b = {u: a[u] for u in units}, {u: b[u] for u in units}
    wins, losses = wins_losses(sub_a, sub_b)
    diffs = [sub_b[u] - sub_a[u] for u in units]
    lo, hi = paired_bootstrap_ci(diffs, n_boot, seed)
    return {
        "n": len(units),
        "mean_a": sum(sub_a.values()) / len(units),
        "mean_b": sum(sub_b.values()) / len(units),
        "diff": sum(diffs) / len(units),
        "wins": wins,
        "losses": losses,
        "net": wins - losses,
        "mcnemar_p": mcnemar_p(wins, losses),
        "ci95": [lo, hi],
    }


def compare(
    rows_a: Mapping[str, Mapping[str, Any]],
    rows_b: Mapping[str, Mapping[str, Any]],
    n_boot: int = 10_000,
    seed: int = 0,
) -> dict[str, Any]:
    """rows_*: unit_id -> {"category", "value"}; returns overall and per-category blocks."""
    a = {u: float(r["value"]) for u, r in rows_a.items()}
    b = {u: float(r["value"]) for u, r in rows_b.items()}
    units = _paired(a, b)
    cats: dict[str, list[str]] = {}
    for u in units:
        cats.setdefault(str(rows_a[u]["category"]), []).append(u)
    return {
        "overall": _block(units, a, b, n_boot, seed),
        "by_category": {c: _block(us, a, b, n_boot, seed) for c, us in sorted(cats.items())},
    }
