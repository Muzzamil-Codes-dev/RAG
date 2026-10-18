"""Evidence for one question, exactly as G0.2 builds it (shared by the eval and the graph).

Per named contract, the top `top_units` retrieval units (R3b, filtered to that contract)
become labelled evidence units E1, E2, ... in rank order; a comparison simply concatenates
the per-contract lists (one generator call over evidence grouped by contract, not a fan-out).
The clause texts that quotes are checked against and the heading paths come from the same
parse. scripts/generation_eval.py and the serving graph both call build_evidence, so the
served answer path is the evaluated one.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from contract_intel.domain.models import Clause
from contract_intel.generation.context import EvidenceUnit, clause_texts, evidence_unit

Retrieve = Callable[[str, int, str | None], list[tuple[Any, float]]]


class ContractLike(Protocol):
    contract_id: str
    clauses: list[Clause]

    @property
    def text(self) -> str: ...


@dataclass
class EvidenceBundle:
    units: list[EvidenceUnit] = field(default_factory=list)
    records: list[dict[str, Any]] = field(default_factory=list)  # label, chunk_id, score, ...
    spans: list[tuple[str, tuple[int, int]]] = field(default_factory=list)
    clause_text: dict[str, str] = field(default_factory=dict)
    headings: dict[str, str] = field(default_factory=dict)

    @property
    def clause_ids(self) -> list[str]:
        return [cid for u in self.units for cid in u.clause_ids]


def build_evidence(
    question: str,
    contract_ids: Sequence[str],
    corpus: Mapping[str, Any],
    retrieve: Retrieve,
    top_units: int,
) -> EvidenceBundle:
    b = EvidenceBundle()
    for cid in contract_ids:
        for rank, (chunk, score) in enumerate(retrieve(question, top_units, cid), 1):
            label = f"E{len(b.units) + 1}"
            u = evidence_unit(
                label,
                cid,
                (chunk.char_start, chunk.char_end),
                corpus[cid].text,
                corpus[cid].clauses,
            )
            b.units.append(u)
            b.spans.append((cid, (chunk.char_start, chunk.char_end)))
            b.records.append(
                {
                    "label": label,
                    "contract_id": cid,
                    "chunk_id": chunk.chunk_id,
                    "rank": rank,
                    "score": round(score, 6),
                    "clause_ids": list(u.clause_ids),
                }
            )
    for cid in contract_ids:
        ids = [c for u in b.units if u.contract_id == cid for c in u.clause_ids]
        b.clause_text.update(clause_texts(ids, corpus[cid].clauses, corpus[cid].text))
    b.headings = {
        c.clause_id: " > ".join(c.heading_path) for cid in contract_ids for c in corpus[cid].clauses
    }
    return b
