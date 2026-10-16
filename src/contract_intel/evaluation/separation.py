"""Does a retrieval score separate absent questions from answered ones? (report only)

The pre-generation abstention threshold (CLAUDE.md) is calibrated on dev absent
questions. These helpers describe a score's distribution per answer_type and how well a
single threshold could separate absent from answered: AUC (probability that a random
answered question scores above a random absent one, ties counted half) and the
threshold with the best balanced accuracy. Nothing here adopts a threshold.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np


def summary(values: Sequence[float]) -> dict[str, Any]:
    if not values:
        return {"n": 0}
    v = np.asarray(values, dtype=np.float64)
    q = np.percentile(v, [0, 25, 50, 75, 100])
    return {
        "n": len(v),
        "min": round(float(q[0]), 4),
        "p25": round(float(q[1]), 4),
        "median": round(float(q[2]), 4),
        "p75": round(float(q[3]), 4),
        "max": round(float(q[4]), 4),
    }


def auc(positives: Sequence[float], negatives: Sequence[float]) -> float:
    """P(positive > negative) + 0.5 * P(tie)."""
    if not positives or not negatives:
        raise ValueError("both groups need at least one value")
    wins = sum((p > n) + 0.5 * (p == n) for p in positives for n in negatives)
    return float(wins) / (len(positives) * len(negatives))


def best_threshold(answered: Sequence[float], absent: Sequence[float]) -> dict[str, Any]:
    """Threshold t (answer when score >= t) with the best balanced accuracy."""
    candidates = [*sorted(set(answered) | set(absent)), float("inf")]
    best: dict[str, Any] = {"balanced_accuracy": -1.0}
    for t in candidates:
        tpr = sum(a >= t for a in answered) / len(answered)
        tnr = sum(b < t for b in absent) / len(absent)
        bal = (tpr + tnr) / 2
        if bal > best["balanced_accuracy"]:
            best = {
                "threshold": t,
                "balanced_accuracy": bal,
                "answered_kept": tpr,
                "absent_caught": tnr,
            }
    best["separates"] = best["balanced_accuracy"] == 1.0
    return best
