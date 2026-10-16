import re

from contract_intel.domain.models import Clause
from contract_intel.retrieval.chunking import clause_aware_chunks


class WordTokenizer:
    def offsets(self, text: str) -> list[tuple[int, int]]:
        return [m.span() for m in re.finditer(r"\S+", text)]

    def count(self, text: str) -> int:
        return len(self.offsets(text))


def build(parts: list[tuple[str, str | None, list[str], str]]) -> tuple[str, list[Clause]]:
    """parts: (clause number, parent number, heading_path, text) in document order."""
    text, clauses, pos = "", [], 0
    for number, parent, path, body in parts:
        start = pos
        text += body + "\n"
        pos = len(text)
        clauses.append(
            Clause(
                clause_id=f"C001:{number}",
                document_id="C001:base",
                contract_id="C001",
                number=number,
                heading=None,
                heading_path=path,
                parent_id=f"C001:{parent}" if parent else None,
                level=1 + number.count("."),
                text=body,
                page_start=1,
                page_end=1,
                char_start=start,
                char_end=start + len(body),
                is_redacted=False,
            )
        )
    return text, clauses


def words(prefix: str, n: int) -> str:
    return " ".join(f"{prefix}{i}" for i in range(n))


def test_clause_with_children_that_fits_is_one_unit_citing_the_clause() -> None:
    text, clauses = build(
        [
            ("1", None, ["1 Term"], "1 Term " + words("a", 8)),
            ("1.1", "1", ["1 Term", "1.1"], "1.1 " + words("b", 8)),
        ]
    )
    [chunk] = clause_aware_chunks(
        "C001", text, clauses, WordTokenizer(), max_tokens=50, merge_under=2
    )
    assert chunk.clause_ids == ("C001:1",)
    assert (chunk.char_start, chunk.char_end) == (0, clauses[1].char_end)
    assert chunk.strategy == "clause_50"


def test_oversized_clause_splits_at_sub_clause_boundaries_with_heading_prefix() -> None:
    text, clauses = build(
        [
            ("2", None, ["2 Fees"], "2 Fees " + words("a", 10)),
            ("2.1", "2", ["2 Fees", "2.1"], "2.1 " + words("b", 20)),
            ("2.2", "2", ["2 Fees", "2.2"], "2.2 " + words("c", 20)),
        ]
    )
    chunks = clause_aware_chunks(
        "C001", text, clauses, WordTokenizer(), max_tokens=30, merge_under=2
    )
    assert [c.clause_ids for c in chunks] == [("C001:2",), ("C001:2.1",), ("C001:2.2",)]
    assert chunks[1].text.startswith("2 Fees\n2.1 b0")  # ancestors' heading path as prefix
    assert text[chunks[1].char_start : chunks[1].char_end].startswith("2.1 b0")


def test_oversized_leaf_is_split_at_sentence_ends_and_each_piece_cites_it() -> None:
    body = "3 Law " + " ".join(f"Sentence {i} has five words." for i in range(10))
    text, clauses = build([("3", None, ["3 Law"], body)])
    chunks = clause_aware_chunks(
        "C001", text, clauses, WordTokenizer(), max_tokens=12, merge_under=2
    )
    assert len(chunks) > 1 and all(c.clause_ids == ("C001:3",) for c in chunks)
    assert all(c.token_count <= 12 for c in chunks)
    assert all(text[c.char_start : c.char_end].rstrip().endswith(".") for c in chunks[:-1])
    assert chunks[0].char_start == 0 and chunks[-1].char_end == clauses[0].char_end


def test_tiny_siblings_merge_only_under_the_threshold() -> None:
    text, clauses = build(
        [
            ("4", None, ["4 Misc"], "4 Misc"),
            ("4.1", "4", ["4 Misc", "4.1"], "4.1 " + words("a", 2)),
            ("4.2", "4", ["4 Misc", "4.2"], "4.2 " + words("b", 2)),
            ("4.3", "4", ["4 Misc", "4.3"], "4.3 " + words("c", 30)),
        ]
    )
    chunks = clause_aware_chunks(
        "C001", text, clauses, WordTokenizer(), max_tokens=34, merge_under=5
    )
    assert [c.clause_ids for c in chunks] == [("C001:4", "C001:4.1", "C001:4.2"), ("C001:4.3",)]


def test_units_never_exceed_the_limit_and_stay_in_document_order() -> None:
    parts: list[tuple[str, str | None, list[str], str]] = [
        (str(i), None, [f"{i} H"], f"{i} H " + words("w", 7 * i)) for i in range(1, 6)
    ]
    text, clauses = build(parts)
    chunks = clause_aware_chunks(
        "C001", text, clauses, WordTokenizer(), max_tokens=20, merge_under=3
    )
    assert all(c.token_count <= 20 for c in chunks)
    assert [c.char_start for c in chunks] == sorted(c.char_start for c in chunks)
    assert [c.chunk_id for c in chunks][:2] == ["C001:clause:0000", "C001:clause:0001"]
