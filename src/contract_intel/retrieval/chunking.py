"""Retrieval chunks over the parser's extracted text.

The retrieval unit is not the citation unit: a chunk is a character span of the extracted
text, and chunk_clause_overlaps maps it back to the real clause nodes it touches, so a
citation is always a clause. Only the fixed-size baseline (R0) lives here; other
strategies are added when an experiment needs them.
"""

from __future__ import annotations

from typing import Protocol

from pydantic import BaseModel, ConfigDict

from contract_intel.domain.models import Clause


class Tokenizer(Protocol):
    def offsets(self, text: str) -> list[tuple[int, int]]:
        """Character [start, end) of each token in `text`, special tokens excluded."""
        ...

    def count(self, text: str) -> int:
        """Tokens in `text`, special tokens excluded."""
        ...


class Chunk(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    chunk_id: str
    contract_id: str
    text: str
    char_start: int
    char_end: int
    token_count: int
    strategy: str


class ClauseOverlap(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    clause_id: str
    clause_fraction: float  # share of the clause's own span inside the chunk
    chunk_fraction: float  # share of the chunk taken by the clause


def fixed_size_chunks(
    contract_id: str, text: str, tokenizer: Tokenizer, size: int = 500, overlap: int = 100
) -> list[Chunk]:
    """Windows of `size` tokens advancing by size - overlap; the last window ends the text."""
    if not 0 <= overlap < size:
        raise ValueError("overlap must be in [0, size)")
    tokens = tokenizer.offsets(text)
    strategy = f"fixed_{size}_{overlap}"
    chunks: list[Chunk] = []
    start = 0
    while start < len(tokens):
        window = tokens[start : start + size]
        cs, ce = window[0][0], window[-1][1]
        piece = text[cs:ce]
        chunks.append(
            Chunk(
                chunk_id=f"{contract_id}:fixed:{len(chunks):04d}",
                contract_id=contract_id,
                text=piece,
                char_start=cs,
                char_end=ce,
                token_count=tokenizer.count(piece),
                strategy=strategy,
            )
        )
        if start + size >= len(tokens):
            break
        start += size - overlap
    return chunks


def chunk_clause_overlaps(chunk: Chunk, clauses: list[Clause]) -> list[ClauseOverlap]:
    """Clauses whose own span overlaps the chunk, in text order."""
    out = []
    width = max(chunk.char_end - chunk.char_start, 1)
    for c in sorted(clauses, key=lambda c: c.char_start):
        shared = min(chunk.char_end, c.char_end) - max(chunk.char_start, c.char_start)
        if shared > 0:
            span = max(c.char_end - c.char_start, 1)
            out.append(
                ClauseOverlap(
                    clause_id=c.clause_id,
                    clause_fraction=shared / span,
                    chunk_fraction=shared / width,
                )
            )
    return out
