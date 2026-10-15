import re

import pytest

from contract_intel.domain.models import Clause
from contract_intel.retrieval.chunking import (
    Chunk,
    chunk_clause_overlaps,
    fixed_size_chunks,
)


class WordTokenizer:
    """Each whitespace-separated word is one token."""

    def offsets(self, text: str) -> list[tuple[int, int]]:
        return [m.span() for m in re.finditer(r"\S+", text)]

    def count(self, text: str) -> int:
        return len(self.offsets(text))


def words(n: int) -> str:
    return " ".join(f"w{i}" for i in range(n))


def test_windows_have_fixed_size_and_overlap_and_cover_the_text() -> None:
    text = words(23)
    chunks = fixed_size_chunks("C001", text, WordTokenizer(), size=10, overlap=3)
    assert [c.token_count for c in chunks] == [10, 10, 9]
    assert [c.text.split()[0] for c in chunks] == ["w0", "w7", "w14"]
    assert chunks[0].text.split()[-3:] == chunks[1].text.split()[:3]
    assert chunks[-1].text.endswith("w22") and chunks[-1].char_end == len(text)


def test_chunk_text_is_the_exact_source_slice_and_ids_are_stable() -> None:
    text = "alpha  beta\ngamma delta epsilon"
    chunks = fixed_size_chunks("C009", text, WordTokenizer(), size=3, overlap=1)
    for c in chunks:
        assert c.text == text[c.char_start : c.char_end]
        assert c.strategy == "fixed_3_1"
    assert [c.chunk_id for c in chunks] == ["C009:fixed:0000", "C009:fixed:0001"]


def test_short_text_is_one_chunk_and_empty_text_none() -> None:
    assert len(fixed_size_chunks("C001", words(4), WordTokenizer(), size=10, overlap=3)) == 1
    assert fixed_size_chunks("C001", "   ", WordTokenizer(), size=10, overlap=3) == []


def test_overlap_must_be_smaller_than_size() -> None:
    with pytest.raises(ValueError):
        fixed_size_chunks("C001", words(5), WordTokenizer(), size=3, overlap=3)


def clause(cid: str, start: int, end: int) -> Clause:
    return Clause(
        clause_id=cid,
        document_id="C001:base",
        contract_id="C001",
        number=None,
        heading=None,
        heading_path=[],
        parent_id=None,
        level=1,
        text="x" * (end - start),
        page_start=1,
        page_end=1,
        char_start=start,
        char_end=end,
        is_redacted=False,
    )


def test_chunk_maps_to_overlapping_clauses_with_fractions() -> None:
    chunk = Chunk(
        chunk_id="C001:fixed:0000",
        contract_id="C001",
        text="x" * 60,
        char_start=40,
        char_end=100,
        token_count=6,
        strategy="fixed_10_3",
    )
    clauses = [clause("C001:1", 0, 50), clause("C001:2", 50, 80), clause("C001:3", 80, 200)]
    got = {
        o.clause_id: (o.clause_fraction, o.chunk_fraction)
        for o in chunk_clause_overlaps(chunk, clauses)
    }
    assert got == {
        "C001:1": (pytest.approx(10 / 50), pytest.approx(10 / 60)),
        "C001:2": (1.0, pytest.approx(30 / 60)),
        "C001:3": (pytest.approx(20 / 120), pytest.approx(20 / 60)),
    }
