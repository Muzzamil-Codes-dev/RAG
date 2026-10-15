"""Exact inner-product search (FAISS IndexFlatIP) over L2-normalised chunk vectors."""

from __future__ import annotations

import faiss
import numpy as np

from contract_intel.retrieval.chunking import Chunk
from contract_intel.retrieval.embeddings import Vectors


class VectorIndex:
    def __init__(self, chunks: list[Chunk], vectors: Vectors) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("one vector per chunk is required")
        self.chunks = chunks
        vecs = np.ascontiguousarray(vectors, dtype=np.float32).copy()
        faiss.normalize_L2(vecs)
        self._index = faiss.IndexFlatIP(vecs.shape[1])
        self._index.add(vecs)
        self._rows: dict[str, np.ndarray] = {}
        for cid in {c.contract_id for c in chunks}:
            rows = [i for i, c in enumerate(chunks) if c.contract_id == cid]
            self._rows[cid] = np.array(rows, dtype=np.int64)

    def search(
        self, query: Vectors, k: int, contract_id: str | None = None
    ) -> list[tuple[Chunk, float]]:
        """Top-k chunks by cosine similarity, corpus-wide or within one contract."""
        q = np.ascontiguousarray(query.reshape(1, -1), dtype=np.float32).copy()
        faiss.normalize_L2(q)
        params = None
        if contract_id is not None:
            rows = self._rows.get(contract_id)
            if rows is None:
                return []
            k = min(k, len(rows))
            params = faiss.SearchParameters(sel=faiss.IDSelectorBatch(rows))
        k = min(k, self._index.ntotal)
        scores, ids = self._index.search(q, k, params=params)
        found = [(int(i), float(s)) for i, s in zip(ids[0], scores[0], strict=True) if i >= 0]
        found.sort(key=lambda r: (-round(r[1], 6), r[0]))  # deterministic ties
        return [(self.chunks[i], s) for i, s in found]
