"""Score the adaptive system against the baseline run it starts from, question by question.

Both arms share the first answer, so a question the verifier accepts has the same answer and
keeps its stored grade. Only changed answers are graded again, by the same pinned grader.
That removes most run-to-run noise from the comparison and most of its cost.
"""

from __future__ import annotations

import hashlib
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from contract_intel.evaluation.compare import mcnemar_p, paired_bootstrap_ci, wins_losses
from contract_intel.evaluation.generation_metrics import ABSTAIN_STATUS, abstention
from contract_intel.evaluation.grader import GRADES, render_grading

Row = Mapping[str, Any]


def fingerprint(paths: Iterable[Path]) -> str:
    """Identifies the system that produced a row, so a resumed run never mixes two systems."""
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()[:16]


def needs_grading(before: Row, after: Row) -> bool:
    """Whether the grader would see anything different from what it already graded."""
    return render_grading("", "", before) != render_grading("", "", after)


def summarise(run: str, baseline: Mapping[str, Row], rows: Sequence[Row]) -> dict[str, Any]:
    """The comparison over the questions that finished. `complete` says if that is all."""
    done = {r["question_id"]: r for r in rows}
    before = {q: baseline[q]["grade"] for q in done}
    after = {q: r["grade"] for q, r in done.items()}
    a = {q: float(g == "correct") for q, g in before.items()}
    b = {q: float(g == "correct") for q, g in after.items()}
    wins, losses = wins_losses(a, b)
    ordered = sorted(done)
    declined = abstention(
        [
            {
                "answer_type": baseline[q]["answer_type"],
                "abstained": done[q]["final"]["status"] == ABSTAIN_STATUS,
            }
            for q in ordered
        ]
    )
    return {
        "run": run,
        "complete": set(done) == set(baseline),
        "questions": len(done),
        "grades_baseline": _grades(before.values()),
        "grades_agent": _grades(after.values()),
        "wins": wins,
        "losses": losses,
        "mcnemar_p": mcnemar_p(wins, losses),
        "ci95": list(paired_bootstrap_ci([b[q] - a[q] for q in ordered])) if ordered else [0, 0],
        "escalated": sum(r["path"] not in ("accepted", "unverified") for r in rows),
        "paths": dict(Counter(r["path"] for r in rows)),
        "abstention_agent": declined,
        "cost_usd": round(sum(r["cost_usd"] for r in rows), 4),
        "grader_cost_usd": round(sum(r["grader_cost_usd"] for r in rows), 4),
        "changed": [
            {"question_id": q, "before": before[q], "after": after[q], "path": done[q]["path"]}
            for q in ordered
            if before[q] != after[q]
        ],
    }


def _grades(grades: Iterable[str]) -> dict[str, int]:
    counts = Counter(grades)
    return {g: counts[g] for g in GRADES}
