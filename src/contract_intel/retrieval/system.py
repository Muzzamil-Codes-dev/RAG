"""Retrieval v1 (frozen R3b) as a reusable component for generation.

R1 clause-aware units; dense (bge-base-en-v1.5) and BM25 (contract-aware tokeniser) each
return their top `candidates`, fused by weighted min-max normalisation; no reranker and no
query normalisation. Built from the same config file as the R3b retrieval run, so the
units generation sees are the ones retrieval was evaluated on (scripts/generation_eval.py
checks the top 5 against evaluation/results/R3b_dev).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from contract_intel.retrieval.bm25 import BM25Index
from contract_intel.retrieval.chunking import Chunk, clause_aware_chunks
from contract_intel.retrieval.corpus import CorpusContract
from contract_intel.retrieval.embeddings import CachedEmbedder, SentenceTransformerEmbedder
from contract_intel.retrieval.fusion import minmax_fusion
from contract_intel.retrieval.index import VectorIndex


class RetrievalV1:
    def __init__(
        self,
        corpus: dict[str, CorpusContract],
        cfg: dict[str, Any],
        cache_dir: Path,
        model: SentenceTransformerEmbedder | None = None,
    ) -> None:
        """`model` shares an embedding model that is already loaded with a second index."""
        ch, em, ret = cfg["chunking"], cfg["embedding"], cfg["retrieval"]
        if (ch["strategy"], ret["method"], ret.get("query_normalisation", "none")) != (
            "clause",
            "hybrid_minmax",
            "none",
        ) or ret.get("rerank"):
            raise ValueError(
                "RetrievalV1 is clause units + min-max hybrid, no rerank or normalisation"
            )
        self.cfg = cfg
        self._model = model or SentenceTransformerEmbedder(
            em["model"], query_prefix=em["query_prefix"], batch_size=em["batch_size"]
        )
        embedder = CachedEmbedder(self._model, cache_dir)
        self.chunks: list[Chunk] = [
            c
            for cid in sorted(corpus)
            for c in clause_aware_chunks(
                cid,
                corpus[cid].text,
                corpus[cid].clauses,
                self._model.tokenizer,
                ch["max_tokens"],
                ch["merge_under"],
            )
        ]
        self._dense = VectorIndex(
            self.chunks, embedder.embed_documents([c.text for c in self.chunks])
        )
        self._bm25 = BM25Index(self.chunks)
        self._pool = int(ret["candidates"])
        self._weight = float(ret["dense_weight"])

    @property
    def model(self) -> SentenceTransformerEmbedder:
        return self._model

    @property
    def model_revision(self) -> str | None:
        return self._model.revision

    def retrieve(self, query: str, k: int, contract_id: str | None) -> list[tuple[Chunk, float]]:
        dense = self._dense.search(self._model.embed_query(query), self._pool, contract_id)
        sparse = self._bm25.search(query, self._pool, contract_id)
        by_id = {c.chunk_id: c for c, _ in dense + sparse}
        fused = minmax_fusion(
            [[(c.chunk_id, s) for c, s in dense], [(c.chunk_id, s) for c, s in sparse]],
            [self._weight, 1.0 - self._weight],
        )
        return [(by_id[cid], score) for cid, score in fused[:k]]
