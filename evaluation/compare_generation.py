"""Report non-determinism between two generation runs of the same config.

    uv run python evaluation/compare_generation.py G0_dev G0_dev_rerun

Per question: same final status, same answer text, same cited clause IDs, same quotes,
same LLM grade. Writes determinism.json into the second run's directory.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

RESULTS = Path("evaluation/results")


def _rows(run: str) -> dict[str, dict[str, Any]]:
    lines = (RESULTS / run / "per_question.jsonl").read_text(encoding="utf-8").splitlines()
    return {r["question_id"]: r for r in map(json.loads, lines)}


def _cites(r: dict[str, Any]) -> list[tuple[str, str]]:
    return sorted(
        (c["clause_id"], c["quote"]) for cl in r["final"]["claims"] for c in cl["citations"]
    )


def main() -> int:
    a, b = _rows(sys.argv[1]), _rows(sys.argv[2])
    qids = sorted(set(a) & set(b))
    checks = {
        "status": lambda r: r["final"]["status"],
        "answer_text": lambda r: r["final"]["answer"],
        "cited_clause_ids": lambda r: sorted({c for c, _ in _cites(r)}),
        "quotes": _cites,
        "retried": lambda r: r["retried"],
        "grade": lambda r: r.get("grade"),
    }
    report: dict[str, Any] = {"questions": len(qids), "differences": {}}
    for name, fn in checks.items():
        diff = [q for q in qids if fn(a[q]) != fn(b[q])]
        report["differences"][name] = {"count": len(diff), "question_ids": diff}
        print(f"{name:<18} differs on {len(diff):>3} of {len(qids)}: {diff[:12]}")
    (RESULTS / sys.argv[2] / "determinism.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
