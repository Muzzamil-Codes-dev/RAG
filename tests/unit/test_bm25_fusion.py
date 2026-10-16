import pytest

from contract_intel.retrieval.bm25 import BM25Index, contract_tokens
from contract_intel.retrieval.chunking import Chunk
from contract_intel.retrieval.fusion import minmax_fusion, rrf

# contract-aware tokeniser


def test_keeps_clause_numbers_and_numbers_in_brackets() -> None:
    assert contract_tokens("Section 14.2 requires thirty (30) days") == [
        "section",
        "14.2",
        "requires",
        "thirty",
        "30",
        "days",
    ]


def test_amounts_keep_currency_and_drop_thousands_separators() -> None:
    assert contract_tokens("a cap of £500,000 and $1,250.50") == [
        "cap",
        "£500000",
        "500000",
        "$1250.50",
        "1250.50",
    ]
    assert contract_tokens("500,000 units") == ["500000", "units"]


def test_sub_clause_references_keep_the_full_form_and_the_section() -> None:
    assert contract_tokens("under 17(b) and 2.2(a)(ii)") == ["17(b)", "17", "2.2(a)(ii)", "2.2"]


def test_words_are_lowercased_stopwords_dropped_and_possessives_stripped() -> None:
    assert contract_tokens("The Party's Obligations of the CRO") == ["party", "obligations", "cro"]


# BM25 index


def chunk(cid: str, n: int, text: str) -> Chunk:
    return Chunk(
        chunk_id=f"{cid}:clause:{n:04d}",
        contract_id=cid,
        text=text,
        char_start=0,
        char_end=len(text),
        token_count=len(text.split()),
        strategy="clause_500",
    )


CHUNKS = [
    chunk("C001", 0, "Governing Law. Delaware law governs this agreement."),
    chunk("C001", 1, "Payment within thirty (30) days of invoice."),
    chunk("C001", 2, "Confidentiality obligations survive termination."),
    chunk("C002", 0, "Payment within sixty (60) days of invoice."),
]


def test_bm25_ranks_exact_term_matches_first_within_and_across_contracts() -> None:
    index = BM25Index(CHUNKS)
    within = index.search("When is payment due, 30 days?", k=3, contract_id="C001")
    assert within[0][0].chunk_id == "C001:clause:0001"
    assert {c.contract_id for c, _ in within} == {"C001"}
    corpus = index.search("payment 60 days", k=2)
    assert corpus[0][0].chunk_id == "C002:clause:0000"


def test_bm25_ties_break_by_index_order_and_k_is_respected() -> None:
    index = BM25Index(CHUNKS)
    hits = index.search("nothing matches here", k=2, contract_id="C001")
    assert [c.chunk_id for c, _ in hits] == ["C001:clause:0000", "C001:clause:0001"]


# fusion


def test_rrf_sums_reciprocal_ranks_with_k() -> None:
    fused = rrf([["a", "b", "c"], ["b", "c", "d"]], k=60)
    scores = dict(fused)
    assert scores["b"] == pytest.approx(1 / 62 + 1 / 61)
    assert scores["d"] == pytest.approx(1 / 63)
    assert [i for i, _ in fused][:2] == ["b", "c"]


def test_rrf_ties_keep_first_seen_order() -> None:
    assert [i for i, _ in rrf([["a", "b"], ["b", "a"]], k=60)] == ["a", "b"]


def test_minmax_fusion_normalises_each_list_and_weights_them() -> None:
    dense = [("a", 0.9), ("b", 0.7), ("c", 0.5)]
    sparse = [("c", 12.0), ("d", 6.0), ("a", 0.0)]
    fused = dict(minmax_fusion([dense, sparse], weights=[0.5, 0.5]))
    assert fused["a"] == pytest.approx(0.5)  # 1.0 dense, 0.0 sparse
    assert fused["c"] == pytest.approx(0.5)  # 0.0 dense, 1.0 sparse
    assert fused["b"] == pytest.approx(0.25)  # 0.5 dense, missing sparse counts 0
    assert fused["d"] == pytest.approx(0.25)


def test_minmax_fusion_handles_constant_scores() -> None:
    assert dict(minmax_fusion([[("a", 2.0), ("b", 2.0)]], weights=[1.0])) == {"a": 1.0, "b": 1.0}
