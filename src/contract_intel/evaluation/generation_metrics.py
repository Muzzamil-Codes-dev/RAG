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


def gold_coverage(
    gold_by_contract: Mapping[str, Sequence[str]],
    unit_spans: Mapping[str, Sequence[tuple[int, int]]],
    clause_spans: Mapping[str, tuple[int, int]],
    quote_spans: Mapping[str, Sequence[tuple[int, int]]] | None = None,
) -> dict[str, Any]:
    """Which gold clauses the generator actually saw.

    A gold clause counts when its own text span lies inside one of its own contract's
    evidence units, or, for a clause longer than a unit (split by the chunker), when every
    gold quote span in it lies inside that contract's units. No credit for an ancestor
    heading, a sliver without the quoted text, or another contract's units. `each` (the
    headline gold_in_evidence) needs every contract with gold to have at least one covered
    gold clause; `all` needs every gold clause covered.
    """
    quotes = quote_spans or {}

    def inside(span: tuple[int, int], spans: Sequence[tuple[int, int]]) -> bool:
        return any(s <= span[0] and span[1] <= e for s, e in spans)

    per: dict[str, list[str]] = {}
    for cid, golds in gold_by_contract.items():
        spans = unit_spans.get(cid, [])
        per[cid] = [
            g
            for g in golds
            if inside(clause_spans[g], spans)
            or (bool(quotes.get(g)) and all(inside(q, spans) for q in quotes[g]))
        ]
    with_gold = [cid for cid, golds in gold_by_contract.items() if golds]
    return {
        "covered": {cid: per[cid] for cid in with_gold},
        "each": bool(with_gold) and all(per[cid] for cid in with_gold),
        "all": bool(with_gold)
        and all(len(per[cid]) == len(gold_by_contract[cid]) for cid in with_gold),
    }
