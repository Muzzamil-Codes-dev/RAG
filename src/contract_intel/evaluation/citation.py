"""Citation resolvability: can a retrieved chunk be cited as exactly one clause?

A clause counts as touched by a chunk when it makes up at least MIN_CHUNK_FRACTION of
the chunk, or at least MIN_CLAUSE_FRACTION of the clause lies inside the chunk. Touched
clauses whose ancestor is also touched collapse into that ancestor (a parent heading
plus its children is one citation). A chunk is resolvable when exactly one clause is left.
Strategy-agnostic: the same rule scores fixed windows and clause-aware units.
"""

from __future__ import annotations

from collections.abc import Sequence

from contract_intel.domain.models import Clause

MIN_CHUNK_FRACTION = 0.05
MIN_CLAUSE_FRACTION = 0.5


def citation_clauses(span: tuple[int, int], clauses: Sequence[Clause]) -> list[str]:
    start, end = span
    width = max(end - start, 1)
    touched = set()
    for c in clauses:
        shared = min(end, c.char_end) - max(start, c.char_start)
        if shared <= 0:
            continue
        own = max(c.char_end - c.char_start, 1)
        if shared / width >= MIN_CHUNK_FRACTION or shared / own >= MIN_CLAUSE_FRACTION:
            touched.add(c.clause_id)
    parent = {c.clause_id: c.parent_id for c in clauses}

    def has_touched_ancestor(cid: str) -> bool:
        p = parent.get(cid)
        while p is not None:
            if p in touched:
                return True
            p = parent.get(p)
        return False

    return sorted(cid for cid in touched if not has_touched_ancestor(cid))


def resolvability(spans: Sequence[tuple[int, int]], clauses: Sequence[Clause]) -> float | None:
    """Share of `spans` (chunks that are hits) that map to exactly one clause."""
    if not spans:
        return None
    return sum(1 for s in spans if len(citation_clauses(s, clauses)) == 1) / len(spans)
