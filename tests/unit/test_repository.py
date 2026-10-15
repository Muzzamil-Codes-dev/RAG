import sqlite3

from contract_intel.domain.models import Clause, Contract, Definition, Document
from contract_intel.storage.repository import ContractRepository

CONTRACT = Contract(
    contract_id="C001",
    title="Supply Agreement",
    counterparty="Acme Ltd",
    contract_type="supply",
    source_file="C001.pdf",
    page_count=6,
)
DOCUMENT = Document(document_id="C001:base", contract_id="C001", role="base")
CLAUSES = [
    Clause(
        clause_id="C001:1",
        document_id="C001:base",
        contract_id="C001",
        number="1",
        heading="Definitions",
        heading_path=["1 Definitions"],
        parent_id=None,
        level=1,
        text="1. Definitions",
        page_start=1,
        page_end=1,
        char_start=0,
        char_end=14,
        is_redacted=False,
    ),
    Clause(
        clause_id="C001:1.1",
        document_id="C001:base",
        contract_id="C001",
        number="1.1",
        heading=None,
        heading_path=["1 Definitions"],
        parent_id="C001:1",
        level=2,
        text='"Product" means [***].',
        page_start=1,
        page_end=2,
        char_start=15,
        char_end=37,
        is_redacted=True,
    ),
]
DEFINITIONS = [
    Definition(
        contract_id="C001", term="Product", definition_text="[***]", source_clause_id="C001:1.1"
    )
]


def repo() -> ContractRepository:
    r = ContractRepository(sqlite3.connect(":memory:"))
    r.create_schema()
    return r


def test_round_trip_preserves_all_records() -> None:
    r = repo()
    r.save_contract(CONTRACT, [DOCUMENT], CLAUSES, DEFINITIONS)

    assert r.get_contract("C001") == CONTRACT
    assert r.get_documents("C001") == [DOCUMENT]
    assert r.get_clauses("C001") == CLAUSES
    assert r.get_definitions("C001") == DEFINITIONS


def test_saving_twice_replaces_rather_than_duplicates() -> None:
    r = repo()
    r.save_contract(CONTRACT, [DOCUMENT], CLAUSES, DEFINITIONS)
    r.save_contract(CONTRACT, [DOCUMENT], CLAUSES[:1], [])

    assert r.get_clauses("C001") == CLAUSES[:1]
    assert r.get_definitions("C001") == []


def test_unknown_contract_returns_none() -> None:
    assert repo().get_contract("C999") is None
