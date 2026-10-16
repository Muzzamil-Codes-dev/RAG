"""Deterministic generation metrics for G0 (answer correctness is graded separately).

Citations are compared with the gold clause IDs strictly (same clause) and leniently (the
cited clause is the gold clause, its ancestor or its descendant: citing 6.1 for a fact in
6.1(b) is lenient-correct). Abstention treats answer_type=absent questions as positives;
redacted questions are reported separately and never count as correct abstentions.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

ABSTAIN_STATUS = "insufficient_evidence"


def _lineage(cid: str, parent: Mapping[str, str | None]) -> set[str]:
    out = {cid}
    p = parent.get(cid)
    while p is not None:
        out.add(p)
        p = parent.get(p)
    return out


def _related(a: str, b: str, parent: Mapping[str, str | None]) -> bool:
    return a in _lineage(b, parent) or b in _lineage(a, parent)


def citation_scores(
    cited: Sequence[str], gold: Sequence[str], parent: Mapping[str, str | None]
) -> dict[str, float | None]:
    cited_set, gold_set = set(cited), set(gold)
    if not gold_set:
        raise ValueError("citation scores need gold clauses")

    def score(match: Any) -> tuple[float | None, float]:
        precision = (
            sum(1 for c in cited_set if any(match(c, g) for g in gold_set)) / len(cited_set)
            if cited_set
            else None
        )
        recall = sum(1 for g in gold_set if any(match(c, g) for c in cited_set)) / len(gold_set)
        return precision, recall

    p, r = score(lambda c, g: c == g)
    pl, rl = score(lambda c, g: _related(c, g, parent))
    return {"precision": p, "recall": r, "precision_lenient": pl, "recall_lenient": rl}


def abstention(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """rows: answer_type and abstained (final status insufficient_evidence) per question."""
    absent = [r for r in rows if r["answer_type"] == "absent"]
    abstained = [r for r in rows if r["abstained"]]
    true_pos = sum(1 for r in absent if r["abstained"])
    return {
        "absent": len(absent),
        "abstained": len(abstained),
        "precision": true_pos / len(abstained) if abstained else None,
        "recall": true_pos / len(absent) if absent else None,
        "false_abstentions": sum(1 for r in abstained if r["answer_type"] == "answered"),
        "missed_abstentions": len(absent) - true_pos,
        "redacted_abstained": sum(1 for r in abstained if r["answer_type"] == "redacted"),
    }


def redacted_handled(
    final: Mapping[str, Any], gold: Sequence[str], parent: Mapping[str, str | None]
) -> bool:
    """Handled when the answer text (what the user reads) says the value is redacted and a
    claim cites the gold clause (or its ancestor or descendant)."""
    says = "redact" in (final.get("answer") or "").lower()
    cited = [c["clause_id"] for claim in final.get("claims", []) for c in claim["citations"]]
    return bool(says and any(_related(c, g, parent) for c in cited for g in gold))
