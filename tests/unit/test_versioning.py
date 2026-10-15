import pytest

from contract_intel.retrieval.versioning import index_version


def test_index_identity_includes_parser_corpus_and_configuration() -> None:
    a = {"contract": {"contract_id": "C001"}, "parser_version": "2.0.0", "clauses": []}
    b = {"contract": {"contract_id": "C002"}, "parser_version": "2.0.0", "clauses": []}
    v = index_version([a, b], {"model": "bge", "size": 500})
    assert v.startswith("parser-2.0.0-")
    assert v == index_version([b, a], {"size": 500, "model": "bge"})
    assert v != index_version([a, b], {"size": 400, "model": "bge"})
    assert v != index_version([a], {"size": 500, "model": "bge"})
    changed = dict(a, parser_version="2.0.1")
    assert index_version([a], {}) != index_version([changed], {})
    assert index_version([a], {}) != index_version([dict(a, clauses=[{"text": "changed"}])], {})


def test_index_refuses_missing_or_mixed_parser_versions() -> None:
    with pytest.raises(ValueError, match="parser_version"):
        index_version([{"contract": {"contract_id": "C001"}}], {})
    with pytest.raises(ValueError, match="parser_version"):
        index_version([{"parser_version": "1"}, {"parser_version": "2"}], {})
    with pytest.raises(ValueError):
        index_version([], {})
