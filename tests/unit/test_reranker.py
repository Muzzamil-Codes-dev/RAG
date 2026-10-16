from contract_intel.retrieval.chunking import Chunk
from contract_intel.retrieval.reranker import rerank


def chunk(n: int, text: str) -> Chunk:
    return Chunk(
        chunk_id=f"C001:clause:{n:04d}",
        contract_id="C001",
        text=text,
        char_start=n * 10,
        char_end=n * 10 + 5,
        token_count=3,
        strategy="clause_500",
    )


class KeywordReranker:
    model_name = "fake/reranker"
    max_tokens = 512

    def __init__(self) -> None:
        self.calls: list[tuple[str, list[str]]] = []

    def score(self, query: str, texts: list[str]) -> list[float]:
        self.calls.append((query, list(texts)))
        words = set(query.lower().split())
        return [float(len(words & set(t.lower().split()))) for t in texts]


CANDIDATES = [
    (chunk(0, "confidentiality obligations survive"), 0.9),
    (chunk(1, "payment due within thirty days"), 0.8),
    (chunk(2, "governing law delaware"), 0.7),
]


def test_rerank_orders_by_cross_encoder_score() -> None:
    out = rerank("when is payment due", CANDIDATES, KeywordReranker())
    assert [c.chunk_id for c, _ in out] == [
        "C001:clause:0001",
        "C001:clause:0000",
        "C001:clause:0002",
    ]
    assert out[0][1] == 2.0  # reranker score replaces the first-stage score


def test_rerank_ties_keep_first_stage_order_and_scores_each_text_once() -> None:
    fake = KeywordReranker()
    out = rerank("nothing in common", CANDIDATES, fake)
    assert [c.chunk_id for c, _ in out] == [c.chunk_id for c, _ in CANDIDATES]
    assert fake.calls == [("nothing in common", [c.text for c, _ in CANDIDATES])]


def test_rerank_of_nothing_is_nothing() -> None:
    assert rerank("q", [], KeywordReranker()) == []
