"""Embedding models behind one interface, with an on-disk cache.

R0 uses BAAI/bge-base-en-v1.5 locally through sentence-transformers. BGE retrieval
queries take the instruction prefix below; documents take none. Vectors are
L2-normalised so inner product equals cosine similarity.
"""

from __future__ import annotations

import hashlib
import logging
import threading
from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

import numpy as np
import numpy.typing as npt

from contract_intel.retrieval.chunking import Chunk

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

log = logging.getLogger(__name__)

Vectors = npt.NDArray[np.float32]
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class Embedder(Protocol):
    model_name: str
    dim: int
    max_tokens: int  # model input limit, special tokens included

    def embed_documents(self, texts: list[str]) -> Vectors: ...

    def embed_query(self, text: str) -> Vectors: ...


class HFTokenizer:
    """The embedding model's own tokenizer, as a chunking.Tokenizer.

    A fast tokenizer fails with "Already borrowed" when two threads use it at once, so
    `lock` must be the one that guards every other use of the same tokenizer.
    """

    def __init__(self, tokenizer: Any, lock: threading.Lock) -> None:
        self._tok = tokenizer
        self._lock = lock

    def offsets(self, text: str) -> list[tuple[int, int]]:
        with self._lock:
            enc = self._tok(
                text, add_special_tokens=False, return_offsets_mapping=True, verbose=False
            )
        return [(int(s), int(e)) for s, e in enc["offset_mapping"] if e > s]

    def count(self, text: str) -> int:
        with self._lock:
            enc = self._tok(text, add_special_tokens=False, verbose=False)
        return len(enc["input_ids"])


class SentenceTransformerEmbedder:
    def __init__(
        self,
        model_name: str = "BAAI/bge-base-en-v1.5",
        query_prefix: str = BGE_QUERY_PREFIX,
        batch_size: int = 16,
        device: str = "cpu",
    ) -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.query_prefix = query_prefix
        self.batch_size = batch_size
        self._model: SentenceTransformer = SentenceTransformer(model_name, device=device)
        self._lock = threading.Lock()
        self.dim = int(self._model.get_sentence_embedding_dimension() or 0)
        self.max_tokens = int(self._model.max_seq_length)
        self.tokenizer = HFTokenizer(self._model.tokenizer, self._lock)

    @property
    def revision(self) -> str | None:
        """Snapshot hash of the locally cached model, for run records."""
        from huggingface_hub import try_to_load_from_cache

        path = try_to_load_from_cache(self.model_name, "config.json")
        if not isinstance(path, str):
            return None
        parts = Path(path).parts
        return parts[parts.index("snapshots") + 1] if "snapshots" in parts else None

    def _encode(self, texts: Sequence[str]) -> Vectors:
        with self._lock:
            out = self._model.encode(
                list(texts),
                batch_size=self.batch_size,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
        return np.asarray(out, dtype=np.float32)

    def embed_documents(self, texts: list[str]) -> Vectors:
        return self._encode(texts)

    def embed_query(self, text: str) -> Vectors:
        vectors: Vectors = self._encode([self.query_prefix + text])
        return np.asarray(vectors[0], dtype=np.float32)


class CachedEmbedder:
    """Caches document vectors on disk under <dir>/<model>/<sha256 of text>.npy."""

    def __init__(self, inner: Embedder, cache_dir: Path) -> None:
        self.inner = inner
        self.model_name = inner.model_name
        self.dim = inner.dim
        self.max_tokens = inner.max_tokens
        self._dir = cache_dir / inner.model_name.replace("/", "__")

    def _path(self, text: str) -> Path:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        return self._dir / digest[:2] / f"{digest}.npy"

    def embed_documents(self, texts: list[str]) -> Vectors:
        missing = list(dict.fromkeys(t for t in texts if not self._path(t).exists()))
        if missing:
            for text, vec in zip(missing, self.inner.embed_documents(missing), strict=True):
                path = self._path(text)
                path.parent.mkdir(parents=True, exist_ok=True)
                np.save(path, vec.astype(np.float32))
        return np.stack([np.load(self._path(t)) for t in texts]).astype(np.float32)

    def embed_query(self, text: str) -> Vectors:
        return self.inner.embed_query(text)


def over_token_limit(chunks: list[Chunk], max_tokens: int, special_tokens: int = 2) -> list[str]:
    """IDs of chunks the model would truncate ([CLS] and [SEP] count toward the limit)."""
    over = [c.chunk_id for c in chunks if c.token_count + special_tokens > max_tokens]
    log.info("chunks over the %d-token model limit: %d of %d", max_tokens, len(over), len(chunks))
    return over
