"""Retrieval chunks over the parser's extracted text.

The retrieval unit is not the citation unit: a chunk is a character span of the extracted
text, and chunk_clause_overlaps maps it back to the real clause nodes it touches, so a
citation is always a clause. Strategies: fixed-size token windows (R0) and clause-aware
units (R1). Clause-aware units also record the clause IDs they cite. The LangChain
baselines (R1b recursive, R1c semantic) live in retrieval.baselines.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from itertools import pairwise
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
    token_count: int  # tokens of `text`, the string that is embedded
    strategy: str
    clause_ids: tuple[str, ...] = ()  # clause-aware units only: the clauses the unit cites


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


# clause-aware units (R1)

_SENTENCE_END = re.compile(r"(?<=[.;:!?])\s+|\n+")


@dataclass
class _Piece:
    clause_ids: list[str]
    parent_id: str | None
    start: int
    end: int
    first: Clause


def clause_aware_chunks(
    contract_id: str,
    text: str,
    clauses: list[Clause],
    tokenizer: Tokenizer,
    max_tokens: int = 500,
    merge_under: int = 40,
) -> list[Chunk]:
    """One unit per clause subtree that fits, prefixed with its ancestors' heading path.

    A subtree over `max_tokens` becomes its own text plus one unit per child (recursively),
    so splits fall on sub-clause boundaries. A leaf over the limit is split at sentence ends
    (token windows as a last resort); every piece still cites its clause. Adjacent units
    under the same parent are merged when one has fewer than `merge_under` tokens and the
    result still fits.
    """
    by_id = {c.clause_id: c for c in clauses}
    ordered = sorted(clauses, key=lambda c: (c.char_start, c.level))
    children: dict[str, list[Clause]] = defaultdict(list)
    for c in ordered:
        if c.parent_id in by_id:
            children[str(c.parent_id)].append(c)
    ends = {c.clause_id: c.char_end for c in clauses}
    for c in sorted(clauses, key=lambda c: -c.level):
        if c.parent_id in ends:
            ends[str(c.parent_id)] = max(ends[str(c.parent_id)], ends[c.clause_id])

    def render(first: Clause, start: int, end: int) -> str:
        prefix = " > ".join(first.heading_path[:-1])
        return f"{prefix}\n{text[start:end]}" if prefix else text[start:end]

    def fits(first: Clause, start: int, end: int) -> bool:
        return tokenizer.count(render(first, start, end)) <= max_tokens

    pieces: list[_Piece] = []

    def split_leaf(c: Clause) -> None:
        bounds = [c.char_start]
        for m in _SENTENCE_END.finditer(text, c.char_start, c.char_end):
            bounds.append(m.end())
        bounds.append(c.char_end)
        segments = [(a, b) for a, b in pairwise(bounds) if b > a]
        start = segments[0][0]
        prev_end = start
        for a, b in segments:
            if fits(c, start, b):
                prev_end = b
                continue
            if prev_end > start:
                pieces.append(_Piece([c.clause_id], c.parent_id, start, prev_end, c))
                start = a
            if fits(c, start, b):
                prev_end = b
                continue
            # a single segment over the limit: token windows
            budget = max_tokens - tokenizer.count(render(c, start, start))
            toks = [(start + s, start + e) for s, e in tokenizer.offsets(text[start:b])]
            for i in range(0, len(toks), max(budget, 1)):
                window = toks[i : i + max(budget, 1)]
                pieces.append(_Piece([c.clause_id], c.parent_id, window[0][0], window[-1][1], c))
            start = prev_end = b
        if prev_end > start:
            pieces.append(_Piece([c.clause_id], c.parent_id, start, prev_end, c))

    def emit(c: Clause) -> None:
        if fits(c, c.char_start, ends[c.clause_id]):
            pieces.append(_Piece([c.clause_id], c.parent_id, c.char_start, ends[c.clause_id], c))
            return
        if text[c.char_start : c.char_end].strip():
            if fits(c, c.char_start, c.char_end):
                pieces.append(_Piece([c.clause_id], c.parent_id, c.char_start, c.char_end, c))
            else:
                split_leaf(c)
        for child in children[c.clause_id]:
            emit(child)

    for root in (c for c in ordered if c.parent_id not in by_id):
        emit(root)

    def tiny(p: _Piece) -> bool:
        return tokenizer.count(text[p.start : p.end]) < merge_under

    merged: list[_Piece] = []
    for p in pieces:
        if merged:
            last = merged[-1]
            related = p.parent_id == last.parent_id or p.parent_id in last.clause_ids
            if related and (tiny(last) or tiny(p)) and fits(last.first, last.start, p.end):
                ids = last.clause_ids + [i for i in p.clause_ids if i not in last.clause_ids]
                merged[-1] = _Piece(ids, last.parent_id, last.start, p.end, last.first)
                continue
        merged.append(p)

    out: list[Chunk] = []
    for p in merged:
        body = render(p.first, p.start, p.end)
        out.append(
            Chunk(
                chunk_id=f"{contract_id}:clause:{len(out):04d}",
                contract_id=contract_id,
                text=body,
                char_start=p.start,
                char_end=p.end,
                token_count=tokenizer.count(body),
                strategy=f"clause_{max_tokens}",
                clause_ids=tuple(p.clause_ids),
            )
        )
    return out
