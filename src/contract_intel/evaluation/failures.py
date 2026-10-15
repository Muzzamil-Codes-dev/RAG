"""Failure analysis helpers for a retrieval run.

A failure is a scored unit whose gold clauses are not all hit in the top 5 within its
contract. Each failure gets one failure_category from a fixed list plus a one-line reason,
kept in a labels file next to the report so the labels survive regeneration.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from contract_intel.evaluation.retrieval_metrics import GoldTarget, Retrieved, is_hit

# Assigned cause-first, in this order of precedence: parsing, label, chunking, metadata,
# lexical, context; otherwise ranking (gold at ranks 6-10) or embedding (beyond 10).
FAILURE_CATEGORIES = (
    "parsing",  # text or clause tree wrong, so the gold clause is mis-bounded or misplaced
    "chunking",  # gold quote split across a chunk boundary, or no chunk satisfies the hit rule
    "metadata",  # contract identity in the query (name, parties) pulls the title/preamble
    # chunk, or the clause needs headings or definitions the chunk lacks
    "lexical",  # a distinctive exact term (heading, defined term, phrase) identifies the gold
    # clause, but the clause is a small part of its chunk and dense similarity misses it
    "embedding",  # gold ranks beyond 10 with no more specific cause
    "ranking",  # gold ranks 6-10 with no more specific cause
    "context",  # answer needs content outside the retrieved window (cross-references)
    "generation",  # reserved for generation runs
    "label",  # the gold label itself is questionable
)


def failed_rows(rows: Iterable[Mapping[str, Any]], k: int = 5) -> list[Mapping[str, Any]]:
    return [r for r in rows if r["scored"] and r["within"][f"recall@{k}"] < 1.0]


def best_rank(row: Mapping[str, Any], scope: str = "within") -> int | None:
    for rank, item in enumerate(row[scope]["ranked"], 1):
        if item["hits"]:
            return rank
    return None


def hittable(target: GoldTarget, chunks: Sequence[Retrieved], min_fraction: float = 0.5) -> bool:
    return any(is_hit(c, target, min_fraction) for c in chunks)


def validate_labels(labels: Mapping[str, Mapping[str, Any]], failures: Sequence[str]) -> list[str]:
    problems = []
    for unit in sorted(set(labels) | set(failures)):
        if unit not in failures:
            problems.append(f"{unit}: labelled but not a failure")
            continue
        label = labels.get(unit)
        if label is None:
            problems.append(f"{unit}: not labelled")
            continue
        if label.get("failure_category") not in FAILURE_CATEGORIES:
            problems.append(f"{unit}: unknown failure_category {label.get('failure_category')!r}")
        if not str(label.get("reason") or "").strip():
            problems.append(f"{unit}: missing reason")
    return problems
