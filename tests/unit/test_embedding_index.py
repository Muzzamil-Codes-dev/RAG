import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import sleep
from typing import Any

import numpy as np

from contract_intel.retrieval.chunking import Chunk
from contract_intel.retrieval.embeddings import CachedEmbedder, HFTokenizer, over_token_limit
from contract_intel.retrieval.index import VectorIndex


class FakeEmbedder:
    model_name = "fake/model-v1"
    dim = 3
    max_tokens = 8

    def __init__(self) -> None:
        self.document_calls: list[list[str]] = []

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        self.document_calls.append(list(texts))
        return np.array([[len(t), 1.0, 0.0] for t in texts], dtype=np.float32)

    def embed_query(self, text: str) -> np.ndarray:
        return np.array([1.0, 0.0, 0.0], dtype=np.float32)


def chunk(cid: str, n: int, tokens: int = 5) -> Chunk:
    return Chunk(
        chunk_id=f"{cid}:fixed:{n:04d}",
        contract_id=cid,
        text=f"text {cid} {n}",
        char_start=0,
        char_end=10,
        token_count=tokens,
        strategy="fixed_500_100",
    )


def test_cache_embeds_each_text_once_per_model(tmp_path: Path) -> None:
    fake = FakeEmbedder()
    cached = CachedEmbedder(fake, tmp_path)
    first = cached.embed_documents(["a", "bb", "a"])
    again = CachedEmbedder(fake, tmp_path).embed_documents(["bb", "ccc"])
    assert fake.document_calls == [["a", "bb"], ["ccc"]]
    np.testing.assert_array_equal(first[1], again[0])
    assert cached.model_name == "fake/model-v1" and cached.dim == 3


def test_cache_is_keyed_by_model_name(tmp_path: Path) -> None:
    a, b = FakeEmbedder(), FakeEmbedder()
    b.model_name = "fake/model-v2"
    CachedEmbedder(a, tmp_path).embed_documents(["same"])
    CachedEmbedder(b, tmp_path).embed_documents(["same"])
    assert b.document_calls == [["same"]]


def test_over_token_limit_counts_special_tokens() -> None:
    chunks = [chunk("C001", 0, tokens=6), chunk("C001", 1, tokens=7)]
    assert over_token_limit(chunks, max_tokens=8, special_tokens=2) == ["C001:fixed:0001"]


def test_index_normalises_and_searches_corpus_and_single_contract() -> None:
    chunks = [chunk("C001", 0), chunk("C001", 1), chunk("C002", 0)]
    vectors = np.array([[3.0, 4.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 2.0]], dtype=np.float32)
    index = VectorIndex(chunks, vectors)
    query = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    corpus = index.search(query, k=3)
    assert [c.chunk_id for c, _ in corpus] == [
        "C001:fixed:0001",
        "C001:fixed:0000",
        "C002:fixed:0000",
    ]
    assert [round(s, 4) for _, s in corpus] == [1.0, 0.6, 0.0]
    only = index.search(query, k=5, contract_id="C002")
    assert [c.chunk_id for c, _ in only] == ["C002:fixed:0000"]


def test_index_breaks_score_ties_by_insertion_order() -> None:
    chunks = [chunk("C001", 0), chunk("C001", 1)]
    vectors = np.array([[1.0, 0.0, 0.0], [1.0, 0.0, 0.0]], dtype=np.float32)
    hits = VectorIndex(chunks, vectors).search(np.array([1.0, 0, 0], dtype=np.float32), k=2)
    assert [c.chunk_id for c, _ in hits] == ["C001:fixed:0000", "C001:fixed:0001"]


class OneAtATime:
    """Fails like a fast tokenizer when a second thread enters while it is in use."""

    busy = False

    def __call__(self, text: str, **_: Any) -> dict[str, Any]:
        if self.busy:
            raise RuntimeError("Already borrowed")
        self.busy = True
        sleep(0.001)
        self.busy = False
        return {"input_ids": [1, 2], "offset_mapping": [(0, 1), (1, 2)]}


def test_chunking_and_embedding_never_use_the_tokenizer_at_the_same_time() -> None:
    raw, lock = OneAtATime(), threading.Lock()
    tokenizer = HFTokenizer(raw, lock)

    def embed(_: str) -> None:  # as SentenceTransformerEmbedder does, under the shared lock
        with lock:
            raw("query")

    with ThreadPoolExecutor(6) as pool:
        for work in (tokenizer.count, tokenizer.offsets, embed) * 10:
            pool.submit(work, "ab")
        results = [pool.submit(f, "ab") for f in (tokenizer.count, tokenizer.offsets, embed) * 10]
    assert [r.exception() for r in results] == [None] * 30
