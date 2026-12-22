import pytest

from contract_intel.agent.toolbox import ContractToolbox, ToolError
from tests.agent_fakes import CORPUS, NOTICE, answer, register, retrieve, toolbox


def ids(hits: list[dict[str, object]]) -> list[object]:
    return [c for h in hits for c in h["clause_ids"]]  # type: ignore[attr-defined]


def test_search_goes_deeper_instead_of_repeating_itself() -> None:
    box = toolbox("C001")
    assert ids(box.search_clauses("payable invoices", limit=1)) == ["C001:2"]
    second = ids(box.search_clauses("payable invoices", limit=5))
    assert second == ["C001:1", "C001:3"]
    assert box.search_clauses("payable invoices") == []


@pytest.mark.parametrize(
    "call",
    [
        lambda b: b.search_clauses("term", "C002"),
        lambda b: b.read_clause("C002:1"),
        lambda b: b.lookup_definition("Agreement", "C002"),
        lambda b: b.follow_references("C002:1"),
    ],
)
def test_a_contract_outside_the_request_is_refused(call) -> None:  # type: ignore[no-untyped-def]
    box = toolbox("C001")
    with pytest.raises(ToolError, match="not part of this request") as err:
        call(box)
    assert "three years" not in str(err.value) and not box.clause_text


def test_an_answer_may_cite_only_what_was_shown() -> None:
    box = toolbox("C001")
    assert box.check_answer(NOTICE) == [
        "unknown clause C001:3 in claim 1",
        "number not quoted: 90 appears in the answer or claims but in no cited quote",
    ]
    box.read_clause("C001:3")
    assert box.check_answer(NOTICE) == []


def test_a_made_up_quote_is_rejected() -> None:
    box = toolbox("C001")
    box.read_clause("C001:3")
    assert "quote not in C001:3" in box.check_answer(answer("C001:3", "ten days", "Ten."))[0]


def test_references_resolve_or_are_reported() -> None:
    box = toolbox("C001")
    out = box.follow_references("C001:1")
    assert [r["clause_id"] for r in out["resolved"]] == ["C001:3"]
    assert out["unresolved"] == ["Section 9"]
    assert "C001:3" in box.clause_text


def test_read_clause_gives_neighbours_and_reports_unknown_clauses() -> None:
    box = toolbox("C001")
    read = box.read_clause("C001:2")
    assert (read["previous"], read["next"], read["truncated"]) == ("C001:1", "C001:3", False)
    with pytest.raises(ToolError, match="no clause"):
        box.read_clause("C001:77")


def test_definitions_match_plural_and_quoted_terms() -> None:
    hits = toolbox("C001").lookup_definition(' "agreements" ')
    assert [h["clause_id"] for h in hits] == ["C001:1"]


def test_register_rows_stay_in_scope_and_become_citable() -> None:
    laws = register({c: {"governing_law": "Delaware"} for c in ("C001", "C002")})
    box = ContractToolbox(CORPUS, retrieve, laws, ["C002"])
    assert [r["contract_id"] for r in box.query_register("governing_law", "list")] == ["C002"]
    assert "C002:1" in box.clause_text
    for field, operator in (("salary", "list"), ("governing_law", "drop table")):
        with pytest.raises(ToolError):
            box.query_register(field, operator)
