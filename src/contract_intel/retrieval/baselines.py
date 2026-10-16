"""LangChain chunking baselines for the chunking comparison (R1b recursive, R1c semantic).

Both run untuned with library defaults except the token budget. Chunks are mapped back
to exact spans of the parser's extracted text, so they are scored with the same
clause-level hit rule as every other strategy.
"""

from __future__ import annotations

from typing import Any, Protocol

from contract_intel.evaluation.gold import quote_span
from contract_intel.retrieval.chunking import Chunk, Tokenizer
from contract_intel.retrieval.embeddings import Embedder


class LCEmbeddings(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


def recursive_chunks(
    contract_id: str, text: str, tokenizer: Tokenizer, size: int = 500, overlap: int = 100
) -> list[Chunk]:
    """RecursiveCharacterTextSplitter with default separators, sized in model tokens."""
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=size, chunk_overlap=overlap, length_function=tokenizer.count
    )
    chunks: list[Chunk] = []
    # LangChain's add_start_index assumes a character overlap and returns -1 with a token
    # overlap, so each (exact-substring) chunk is located here, after the previous start.
    search_from = 0
    for piece in splitter.split_text(text):
        start = text.find(piece, search_from)
        if start < 0:
            raise ValueError(f"{contract_id}: recursive chunk not found after offset {search_from}")
        search_from = start + 1
        chunks.append(
            Chunk(
                chunk_id=f"{contract_id}:recursive:{len(chunks):04d}",
                contract_id=contract_id,
                text=piece,
                char_start=start,
                char_end=start + len(piece),
                token_count=tokenizer.count(piece),
                strategy=f"recursive_{size}_{overlap}",
            )
        )
    return chunks


def semantic_chunks(
    contract_id: str, text: str, embeddings: LCEmbeddings, tokenizer: Tokenizer
) -> list[Chunk]:
    """SemanticChunker with its default percentile breakpoints and sentence regex.

    The chunker rejoins sentences with single spaces, so each chunk is located in the
    source by normalised matching from the end of the previous one, and the source slice
    (not the rejoined string) becomes the chunk text.
    """
    from langchain_experimental.text_splitter import SemanticChunker

    splitter = SemanticChunker(embeddings=embeddings)  # type: ignore[arg-type]
    chunks: list[Chunk] = []
    pos = 0
    for piece in splitter.split_text(text):
        span = quote_span(text[pos:], piece)
        if span is None:
            raise ValueError(f"{contract_id}: semantic chunk not found after offset {pos}")
        start, end = pos + span[0], pos + span[1]
        body = text[start:end]
        chunks.append(
            Chunk(
                chunk_id=f"{contract_id}:semantic:{len(chunks):04d}",
                contract_id=contract_id,
                text=body,
                char_start=start,
                char_end=end,
                token_count=tokenizer.count(body),
                strategy="semantic_percentile",
            )
        )
        pos = end
    return chunks


class LangChainEmbeddings:
    """Adapts an Embedder to the LangChain Embeddings interface (documents without prefix)."""

    def __init__(self, embedder: Embedder) -> None:
        self._embedder = embedder

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, v)) for v in self._embedder.embed_documents(texts)]

    def embed_query(self, text: str) -> list[float]:
        return list(map(float, self._embedder.embed_query(text)))

    def __getattr__(self, name: str) -> Any:  # LangChain may probe async variants
        raise AttributeError(name)
