"""Evidence context for generation: retrieval units labelled with the clauses they hold.

A retrieval unit can hold several clause nodes (a clause with its sub-clauses, or merged
siblings). Every clause node whose own text lies inside the unit is listed with the unit,
so the model can cite the most specific clause, and the citation stays a real clause node
(retrieval unit != citation unit). Clause text for quote checks is the clause plus its
descendants, the same span the gold mapping uses.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from contract_intel.domain.models import Clause
from contract_intel.evaluation.gold import subtree_span


@dataclass(frozen=True)
class EvidenceUnit:
    label: str  # E1, E2, ... in rank order
    contract_id: str
    clause_ids: tuple[str, ...]
    heading_path: str
    text: str  # the unit's source text (no heading prefix)


def clauses_in_span(span: tuple[int, int], clauses: Sequence[Clause]) -> list[str]:
    """Clause nodes whose own text lies inside the span, in document order."""
    start, end = span
    inside = [
        c
        for c in clauses
        if c.char_end > c.char_start and c.char_start >= start and c.char_end <= end
    ]
    return [c.clause_id for c in sorted(inside, key=lambda c: c.char_start)]


def evidence_unit(
    label: str, contract_id: str, span: tuple[int, int], text: str, clauses: Sequence[Clause]
) -> EvidenceUnit:
    ids = clauses_in_span(span, clauses)
    if not ids:  # a sliver of one clause (a split piece): cite the clause that holds it
        holders = [c for c in clauses if c.char_start <= span[0] and span[1] <= c.char_end]
        ids = [max(holders, key=lambda c: c.level).clause_id] if holders else []
    first = next((c for c in clauses if ids and c.clause_id == ids[0]), None)
    heading = " > ".join(first.heading_path) if first else ""
    return EvidenceUnit(label, contract_id, tuple(ids), heading, text[span[0] : span[1]])


def clause_texts(clause_ids: Sequence[str], clauses: Sequence[Clause], text: str) -> dict[str, str]:
    """Clause ID -> clause text including descendants (the span quotes are checked against)."""
    by_id = {c.clause_id: c for c in clauses}
    out = {}
    for cid in clause_ids:
        start, end = subtree_span(by_id[cid], list(clauses))
        out[cid] = text[start:end]
    return out


def render_evidence(units: Sequence[EvidenceUnit], group_by_contract: bool = False) -> str:
    """Evidence block for the prompt. Comparison questions group units by contract."""
    lines: list[str] = []
    current = None
    for u in units:
        if group_by_contract and u.contract_id != current:
            current = u.contract_id
            lines.append(f"## Contract {u.contract_id}")
        lines.append(
            f'<evidence id="{u.label}" contract="{u.contract_id}" '
            f'clauses="{", ".join(u.clause_ids)}" heading="{u.heading_path}">'
        )
        lines.append(u.text.strip())
        lines.append("</evidence>")
    return "\n".join(lines)
