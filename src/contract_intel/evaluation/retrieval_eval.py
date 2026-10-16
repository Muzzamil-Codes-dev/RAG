"""Turn gold or silver questions into scored retrieval units.

A unit is one question against one contract. Comparison questions become one unit per
contract; portfolio questions are excluded (they are answered from the register).
answered and redacted units are scored; absent units are not scored for recall, but
their top retrieval score is kept for abstention calibration. Distractor clauses are
never hits; a unit only records whether one was retrieved.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from contract_intel.domain.models import Clause
from contract_intel.evaluation.gold import clause_for_span, quote_span, subtree_span
from contract_intel.evaluation.retrieval_metrics import (
    GoldTarget,
    Retrieved,
    budget_recall,
    full_recall_at_k,
    hit_sets,
    recall_at_k,
    reciprocal_rank,
)

SCORED_TYPES = ("answered", "redacted")
EXCLUDED_CATEGORIES = ("portfolio",)
RANKS_KEPT = 50  # ranks stored per scope, so failures can be placed in a top-20 or top-50 set


class ContractText(Protocol):
    contract_id: str
    text: str
    clauses: list[Clause]


@dataclass
class Unit:
    unit_id: str
    question_id: str
    contract_id: str
    category: str
    answer_type: str
    query: str
    targets: list[GoldTarget] = field(default_factory=list)
    distractors: list[GoldTarget] = field(default_factory=list)
    unmapped: list[str] = field(default_factory=list)

    @property
    def scored(self) -> bool:
        return self.answer_type in SCORED_TYPES and bool(self.targets)


def _targets(
    spans: Sequence[dict[str, Any]], contract: ContractText, unmapped: list[str]
) -> list[GoldTarget]:
    by_clause: dict[str, GoldTarget] = {}
    for ev in spans:
        span = quote_span(contract.text, ev["quote"])
        clause = clause_for_span(span, contract.clauses) if span else None
        if span is None or clause is None:
            unmapped.append(f"{ev['contract_id']}:p{ev['page']}")
            continue
        prev = by_clause.get(clause.clause_id)
        quotes = (*prev.quotes, span) if prev else (span,)
        by_clause[clause.clause_id] = GoldTarget(
            contract.contract_id, clause.clause_id, subtree_span(clause, contract.clauses), quotes
        )
    return list(by_clause.values())


def build_units(
    records: Sequence[dict[str, Any]], corpus: Mapping[str, ContractText]
) -> list[Unit]:
    units: list[Unit] = []
    for rec in records:
        if rec["category"] in EXCLUDED_CATEGORIES:
            continue
        cids = list(rec["contract_ids"])
        for cid in cids:
            contract = corpus[cid]
            unmapped: list[str] = []
            evidence = [e for e in rec.get("evidence") or [] if e["contract_id"] == cid]
            distractors = [
                e for e in rec.get("distractor_evidence") or [] if e["contract_id"] == cid
            ]
            units.append(
                Unit(
                    unit_id=rec["question_id"] if len(cids) == 1 else f"{rec['question_id']}:{cid}",
                    question_id=rec["question_id"],
                    contract_id=cid,
                    category=rec["category"],
                    answer_type=rec.get("answer_type", "answered"),
                    query=rec["question"],
                    targets=_targets(evidence, contract, unmapped),
                    distractors=_targets(distractors, contract, unmapped),
                    unmapped=unmapped,
                )
            )
    return units


def _scope(
    unit: Unit, ranked: Sequence[tuple[Retrieved, float]], budget: int, min_fraction: float
) -> dict[str, Any]:
    chunks = [c for c, _ in ranked]
    gold = {t.clause_id for t in unit.targets}
    sets = hit_sets(chunks, unit.targets, min_fraction)
    trap = hit_sets(chunks[:5], unit.distractors, min_fraction)
    out: dict[str, Any] = {
        "top_score": ranked[0][1] if ranked else None,
        "distractor_retrieved@5": any(trap) if unit.distractors else None,
        "ranked": [
            {"chunk_id": c.chunk_id, "score": round(s, 6), "hits": sorted(h)}
            for (c, s), h in zip(ranked[:RANKS_KEPT], sets[:RANKS_KEPT], strict=True)
        ],
    }
    scored = unit.scored
    tokens = [c.tokens for c in chunks]
    out["recall@1"] = recall_at_k(sets, gold, 1) if scored else None
    out["recall@5"] = recall_at_k(sets, gold, 5) if scored else None
    out["recall@10"] = recall_at_k(sets, gold, 10) if scored else None
    out["mrr"] = reciprocal_rank(sets) if scored else None
    out["full_recall@5"] = (
        float(full_recall_at_k(sets, gold, 5))
        if scored and unit.category == "multi_clause"
        else None
    )
    out[f"recall@{budget}tok"] = budget_recall(sets, tokens, gold, budget) if scored else None
    return out


def evaluate_unit(
    unit: Unit,
    within: Sequence[tuple[Retrieved, float]],
    corpus: Sequence[tuple[Retrieved, float]],
    budget: int,
    min_fraction: float = 0.5,
) -> dict[str, Any]:
    return {
        "unit_id": unit.unit_id,
        "question_id": unit.question_id,
        "contract_id": unit.contract_id,
        "category": unit.category,
        "answer_type": unit.answer_type,
        "scored": unit.scored,
        "gold_clause_ids": [t.clause_id for t in unit.targets],
        "distractor_clause_ids": [t.clause_id for t in unit.distractors],
        "unmapped": unit.unmapped,
        "within": _scope(unit, within, budget, min_fraction),
        "corpus": _scope(unit, corpus, budget, min_fraction),
    }
