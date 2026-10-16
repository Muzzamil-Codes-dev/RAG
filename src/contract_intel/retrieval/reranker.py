"""Cross-encoder reranking (R4 top-n, R4b every unit in the contract).

The reranker scores (query, unit text) pairs jointly. bge-reranker-base takes at most
512 tokens per pair, so long units are truncated; truncated_pairs reports how many.
Scores are raw logits (no sigmoid): the sigmoid squashes most contract-clause scores
towards 0, which hides differences the abstention analysis needs. Ranking is unchanged,
since the sigmoid is monotonic. No abstention threshold is adopted here.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol

from contract_intel.retrieval.chunking import Chunk


class Reranker(Protocol):
    model_name: str
    max_tokens: int

    def score(self, query: str, texts: list[str]) -> list[float]: ...


class CrossEncoderReranker:
    def __init__(
        self,
        model_name: str = "BAAI/bge-reranker-base",
        max_tokens: int = 512,
        batch_size: int = 16,
        device: str = "cpu",
    ) -> None:
        from sentence_transformers import CrossEncoder

        self.model_name = model_name
        self.max_tokens = max_tokens
        self.batch_size = batch_size
        self._model: Any = CrossEncoder(model_name, max_length=max_tokens, device=device)

    @property
    def revision(self) -> str | None:
        from pathlib import Path

        from huggingface_hub import try_to_load_from_cache

        path = try_to_load_from_cache(self.model_name, "config.json")
        if not isinstance(path, str):
            return None
        parts = Path(path).parts
        return parts[parts.index("snapshots") + 1] if "snapshots" in parts else None

    def score(self, query: str, texts: list[str]) -> list[float]:
        if not texts:
            return []
        import torch

        scores = self._model.predict(
            [(query, t) for t in texts],
            batch_size=self.batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
            activation_fn=torch.nn.Identity(),  # raw logits
        )
        return [float(s) for s in scores]

    def truncated_pairs(self, query: str, texts: Sequence[str]) -> int:
        """Pairs whose full tokenisation (with special tokens) exceeds the input limit."""
        tok = self._model.tokenizer
        return sum(
            1
            for t in texts
            if len(tok(query, t, truncation=False, verbose=False)["input_ids"]) > self.max_tokens
        )


def rerank(
    query: str, candidates: Sequence[tuple[Chunk, float]], reranker: Reranker
) -> list[tuple[Chunk, float]]:
    """Candidates reordered by reranker score; ties keep first-stage order."""
    if not candidates:
        return []
    scores = reranker.score(query, [c.text for c, _ in candidates])
    order = sorted(range(len(candidates)), key=lambda i: (-round(scores[i], 9), i))
    return [(candidates[i][0], scores[i]) for i in order]
