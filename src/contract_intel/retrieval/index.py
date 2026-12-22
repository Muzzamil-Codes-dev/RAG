"""Exact cosine-similarity search over chunk vectors, in numpy.

This replaced FAISS IndexFlatIP, which computes the same brute-force inner product. At about
a thousand vectors an approximate index has nothing to offer, and on macOS faiss and torch
each load their own OpenMP runtime, which crashes the process.
"""

from __future__ import annotations

import numpy as np

from contract_intel.retrieval.chunking import Chunk
from contract_intel.retrieval.embeddings import Vectors


def _normalise(vectors: Vectors) -> Vectors:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    unit: Vectors = (vectors / np.where(norms == 0, 1.0, norms)).astype(np.float32)
    return unit


class VectorIndex:
    def __init__(self, chunks: list[Chunk], vectors: Vectors) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("one vector per chunk is required")
        self.chunks = chunks
        self._vectors = _normalise(np.asarray(vectors, dtype=np.float32))
        self._rows = {
            cid: np.array([i for i, c in enumerate(chunks) if c.contract_id == cid], dtype=np.int64)
            for cid in {c.contract_id for c in chunks}
        }

    def search(
        self, query: Vectors, k: int, contract_id: str | None = None
    ) -> list[tuple[Chunk, float]]:
        """Top-k chunks by cosine similarity, corpus-wide or within one contract."""
        if contract_id is None:
            rows = np.arange(len(self.chunks))
        elif contract_id in self._rows:
            rows = self._rows[contract_id]
        else:
            return []
        unit = _normalise(np.asarray(query, dtype=np.float32).reshape(1, -1))[0]
        scores = self._vectors[rows] @ unit
        found = [(int(i), float(s)) for i, s in zip(rows, scores, strict=True)]
        found.sort(key=lambda r: (-round(r[1], 6), r[0]))  # deterministic ties
        return [(self.chunks[i], s) for i, s in found[:k]]
