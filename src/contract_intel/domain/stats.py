"""Summary numbers that are shown to people."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

MIN_FOR_P95 = 20  # with fewer values, the 95th percentile is little more than the slowest one


def p95(values: Sequence[float]) -> float | None:
    if len(values) < MIN_FOR_P95:
        return None
    return round(float(np.percentile(values, 95)), 1)
