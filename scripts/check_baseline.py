"""Fail if a retrieval run regresses against metrics/baseline.json beyond the delta threshold.

    uv run python scripts/check_baseline.py evaluation/results/ci_R3b/metrics.json

Compares the overall within-contract and corpus-wide metrics of a dev retrieval run with
the committed baseline. The delta threshold is --max-units (default 1) scored units per
scope: a drop larger than max_units / n on any checked metric fails, where n is that scope's
number of scored units (81 within, 73 corpus-wide). One unit of slack absorbs platform-level
float differences (CI runs on Linux) without hiding a real regression. Improvements are
reported, not failed: a better number should become the new baseline by a deliberate
commit, not silently.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CHECKED = {
    "within": ("recall@5", "recall@1", "mrr", "recall@1500tok"),
    "corpus": ("recall@5", "recall@10"),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("metrics", type=Path)
    ap.add_argument("--baseline", type=Path, default=Path("metrics/baseline.json"))
    ap.add_argument("--max-units", type=float, default=1.0)
    args = ap.parse_args()
    run = json.loads(args.metrics.read_text(encoding="utf-8"))
    base = json.loads(args.baseline.read_text(encoding="utf-8"))
    if run.get("scored_units", base["scored_units"]) != base["scored_units"]:
        print(f"scored units differ: {run.get('scored_units')} vs {base['scored_units']}")
        return 1
    failed = False
    for scope, metrics in CHECKED.items():
        n = base[scope]["overall"]["n"]
        max_drop = args.max_units / n + 1e-9
        for m in metrics:
            b, r = base[scope]["overall"][m], run[scope]["overall"][m]
            delta = r - b
            status = "FAIL" if delta < -max_drop else ("better" if delta > 0 else "ok")
            failed |= status == "FAIL"
            print(
                f"{scope:<7} {m:<15} baseline {b:.4f}  run {r:.4f}  delta {delta:+.4f}"
                f"  (max drop {max_drop:.4f}, n={n})  {status}"
            )
    verdict = "FAILED" if failed else "passed"
    print(f"max allowed drop: {args.max_units:g} unit(s) per scope; {verdict}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
