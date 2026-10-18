"""Test-split portfolio questions are scored against the hold-out register only, per contract.

Synthetic fixture only (contract IDs H001 to H003 and D001 are made up): no real test data.
A test-split portfolio question (like Q134) must see exactly its hold-out scope, never a
dev contract, and is scored contract by contract against its evidence rows.
"""

import sqlite3

import pytest

from contract_intel.evaluation.portfolio_scoring import ScopeError, score_per_contract
from contract_intel.storage.repository import ContractRepository

QUESTION = {
    "question_id": "QX",
    "split": "test",
    "category": "portfolio",
    "evidence": [
        {"contract_id": "H001", "page": 1, "quote": "governed by the laws of the State of Utah"},
        {"contract_id": "H002", "page": 1, "quote": "construed under the laws of Ontario"},
        {"contract_id": "H003", "page": 1, "quote": "subject to the laws of Utah"},
    ],
}
GOLD_CLAUSES = {"QX": ["H001:9", "H002:12", "H003:7"]}


def row(cid: str, value: str, clause: str, quote: str) -> dict[str, object]:
    basis = "unknown" if value == "unknown" else "stated"
    return {"field": "governing_law", "value": value, "basis": basis, "clause_id": clause,
            "quote": quote, "page": 1, "validation": ""}  # fmt: skip


@pytest.fixture
def repo() -> ContractRepository:
    r = ContractRepository(sqlite3.connect(":memory:"))
    r.create_schema()
    r.save_register("D001", [row("D001", "laws of Utah", "D001:3", "laws of Utah")])  # dev
    r.save_register(
        "H001",
        [row("H001", "laws of the State of Utah", "H001:9", "laws of the State of Utah")],
        split="holdout",
    )
    r.save_register(
        "H002", [row("H002", "laws of Quebec", "H002:2", "laws of Quebec")], split="holdout"
    )
    r.save_register("H003", [row("H003", "unknown", "", "")], split="holdout")
    return r


def test_test_split_portfolio_questions_use_holdout_only_register(repo: ContractRepository) -> None:
    rows = repo.query_register("governing_law", "list", "", split="holdout")
    assert {r["contract_id"] for r in rows} == {"H001", "H002", "H003"}  # never D001
    result = score_per_contract(QUESTION, rows, GOLD_CLAUSES)
    assert result["scope"] == ["H001", "H002", "H003"]
    by = {c["contract_id"]: c for c in result["per_contract"]}
    assert by["H001"]["correct"] is True  # quote overlaps the gold quote and clause matches
    assert by["H002"]["correct"] is False  # wrong clause and value
    assert by["H003"]["correct"] is False and by["H003"]["reason"] == "register value unknown"
    assert result["correct"] == 1 and result["of"] == 3


def test_contracts_the_route_did_not_return_count_as_missing(repo: ContractRepository) -> None:
    rows = repo.query_register("governing_law", "contains", "Utah", split="holdout")
    result = score_per_contract(QUESTION, rows, GOLD_CLAUSES)
    by = {c["contract_id"]: c for c in result["per_contract"]}
    assert by["H002"]["reason"] == "not returned by the route"
    assert result["returned"] == ["H001"]


def test_a_dev_contract_in_the_answer_is_a_scope_error(repo: ContractRepository) -> None:
    dev_rows = repo.query_register("governing_law", "list", "", split="dev")
    with pytest.raises(ScopeError):
        score_per_contract(QUESTION, dev_rows, GOLD_CLAUSES)
