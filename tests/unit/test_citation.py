from contract_intel.domain.models import Clause
from contract_intel.evaluation.citation import citation_clauses, resolvability


def clause(cid: str, start: int, end: int, parent: str | None = None) -> Clause:
    return Clause(
        clause_id=f"C001:{cid}",
        document_id="C001:base",
        contract_id="C001",
        number=cid,
        heading=None,
        heading_path=[],
        parent_id=f"C001:{parent}" if parent else None,
        level=1 + cid.count("."),
        text="x" * (end - start),
        page_start=1,
        page_end=1,
        char_start=start,
        char_end=end,
        is_redacted=False,
    )


# 1 is a heading-only parent of 1.1 and 1.2; 2 is a separate top-level clause.
CLAUSES = [
    clause("1", 0, 20),
    clause("1.1", 20, 220, "1"),
    clause("1.2", 220, 420, "1"),
    clause("2", 420, 1000),
]


def test_chunk_inside_one_clause_maps_to_it() -> None:
    assert citation_clauses((30, 200), CLAUSES) == ["C001:1.1"]


def test_parent_heading_and_children_collapse_to_the_parent() -> None:
    assert citation_clauses((0, 420), CLAUSES) == ["C001:1"]


def test_chunk_spanning_two_clauses_maps_to_both() -> None:
    assert citation_clauses((300, 700), CLAUSES) == ["C001:1.2", "C001:2"]


def test_a_sliver_of_a_neighbour_is_ignored() -> None:
    assert citation_clauses((415, 900), CLAUSES) == ["C001:2"]  # 5 chars of 1.2


def test_resolvability_is_the_share_of_hits_mapping_to_one_clause() -> None:
    hits = [(30, 200), (300, 700), (0, 420), (415, 900)]
    assert resolvability(hits, CLAUSES) == 0.75
    assert resolvability([], CLAUSES) is None
