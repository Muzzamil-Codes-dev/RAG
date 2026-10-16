import re

from contract_intel.retrieval.baselines import recursive_chunks, semantic_chunks


class WordTokenizer:
    def offsets(self, text: str) -> list[tuple[int, int]]:
        return [m.span() for m in re.finditer(r"\S+", text)]

    def count(self, text: str) -> int:
        return len(self.offsets(text))


TEXT = (
    "1. Term. The agreement starts today and runs two years.\n\n"
    "2. Fees. Customer pays monthly within thirty days.\n"
    "Late fees accrue at one percent.\n\n"
    "3. Law. Delaware law governs this agreement."
)


def test_recursive_chunks_are_exact_source_slices_within_the_token_size() -> None:
    chunks = recursive_chunks("C001", TEXT, WordTokenizer(), size=12, overlap=3)
    assert len(chunks) > 1
    for c in chunks:
        assert c.text == TEXT[c.char_start : c.char_end]
        assert c.token_count <= 12 and c.strategy == "recursive_12_3"
    assert chunks[0].char_start == 0


class TopicEmbeddings:
    """Two topics: sentences mentioning fees or payment vs everything else."""

    def _vec(self, text: str) -> list[float]:
        jitter = len(text) / 1000  # small within-topic distances, one large jump between topics
        return [1.0, jitter] if re.search(r"fee|pay", text, re.I) else [jitter, 1.0]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vec(text)


def test_semantic_chunks_map_back_to_source_spans() -> None:
    chunks = semantic_chunks("C001", TEXT, TopicEmbeddings(), WordTokenizer())
    assert len(chunks) >= 2
    covered = "".join(TEXT[c.char_start : c.char_end] for c in chunks)
    assert "Delaware law governs" in covered and "thirty days" in covered
    for c in chunks:
        assert c.text == TEXT[c.char_start : c.char_end] and c.strategy == "semantic_percentile"
    assert [c.char_start for c in chunks] == sorted(c.char_start for c in chunks)
