"""Compare two retrieval runs unit by unit.

    uv run python evaluation/compare_runs.py RUN_A RUN_B [--scope within|corpus] [--metric recall@5]

RUN_A is the baseline, RUN_B the candidate (directories under evaluation/results or full
paths). Reports wins, losses, net wins, exact McNemar p and a paired bootstrap 95% CI for
the mean difference (B - A), overall and per category, and writes compare.json into
RUN_B's directory. Only scored units are compared.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from contract_intel.evaluation.compare import compare

RESULTS = Path("evaluation/results")


CORPUS_EXCLUDED = ("comparison",)  # same exclusion as the corpus-wide headline metrics


def _rows(run: Path, scope: str, metric: str) -> dict[str, dict[str, Any]]:
    out = {}
    for line in (run / "per_question.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if not r["scored"] or (scope == "corpus" and r["category"] in CORPUS_EXCLUDED):
            continue
        out[r["unit_id"]] = {"category": r["category"], "value": r[scope][metric]}
    return out


def _dir(name: str) -> Path:
    p = Path(name)
    return p if p.exists() else RESULTS / name


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_a")
    ap.add_argument("run_b")
    ap.add_argument("--scope", choices=["within", "corpus"], default="within")
    ap.add_argument("--metric", default="recall@5")
    ap.add_argument("--n-boot", type=int, default=10_000)
    args = ap.parse_args()
    a, b = _dir(args.run_a), _dir(args.run_b)
    result = compare(
        _rows(a, args.scope, args.metric), _rows(b, args.scope, args.metric), args.n_boot
    )
    result = {
        "run_a": a.name,
        "run_b": b.name,
        "scope": args.scope,
        "metric": args.metric,
        **result,
    }
    (b / f"compare_{a.name}_{args.scope}.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )

    print(f"{args.metric} ({args.scope}): {a.name} -> {b.name}")
    header = f"{'group':<16}{'n':>4}{'A':>7}{'B':>7}{'win':>5}{'loss':>5}{'net':>5}{'p':>8}  95% CI"
    print(header)
    blocks = [("overall", result["overall"]), *result["by_category"].items()]
    for name, r in blocks:
        lo, hi = r["ci95"]
        print(
            f"{name:<16}{r['n']:>4}{r['mean_a']:>7.3f}{r['mean_b']:>7.3f}{r['wins']:>5}"
            f"{r['losses']:>5}{r['net']:>5}{r['mcnemar_p']:>8.3f}  [{lo:+.3f}, {hi:+.3f}]"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
