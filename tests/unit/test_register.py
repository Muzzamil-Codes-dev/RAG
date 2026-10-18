"""Contract register extraction: schema, per-field validation, retry/fallback, storage."""

import sqlite3
from typing import Any

import pytest

from contract_intel.domain.models import Clause
from contract_intel.ingestion.register import (
    FIELDS,
    extract_register,
    register_schema,
    render_contract,
    validate_field,
)
from contract_intel.providers.base import StructuredResult, Usage
from contract_intel.storage.repository import ContractRepository

TEXT = (
    "SUPPLY AGREEMENT between Acme Corp and Beta LLC.\n"
    "1. Term. This Agreement starts on July 1, 2000 and continues for three (3) years.\n"
    "2. Renewal. It renews automatically for one-year terms unless either party gives "
    "ninety (90) days' written notice.\n"
    "3. Law. This Agreement is governed by the laws of Delaware.\n"
)


def clause(cid: str, start: str, end: str | None, page: int = 1) -> Clause:
    s = TEXT.index(start)
    e = TEXT.index(end) if end else len(TEXT)
    return Clause(
        clause_id=f"C001:{cid}", document_id="C001:base", contract_id="C001",
        number=cid if cid[0].isdigit() else None, heading=None, heading_path=[cid],
        parent_id=None, level=1, text=TEXT[s:e], page_start=page, page_end=page,
        char_start=s, char_end=e, is_redacted=False,
    )  # fmt: skip


CLAUSES = [
    clause("p0001", "SUPPLY", "1. Term"),
    clause("1", "1. Term", "2. Renewal"),
    clause("2", "2. Renewal", "3. Law", page=2),
    clause("3", "3. Law", None, page=2),
]


def field(value: str, basis: str, cid: str = "", quote: str = "") -> dict[str, str]:
    return {"value": value, "basis": basis, "clause_id": cid, "quote": quote}


GOOD = {
    "counterparty": field("Acme Corp; Beta LLC", "stated", "C001:p0001", "between Acme Corp and Beta LLC"),  # noqa: E501
    "effective_date": field("July 1, 2000", "stated", "C001:1", "starts on July 1, 2000"),
    "expiry": field("June 30, 2003", "derived", "C001:1", "continues for three (3) years"),
    "renewal_type": field("automatic", "stated", "C001:2", "renews automatically"),
    "termination_notice": field("90 days' written notice", "stated", "C001:2", "ninety (90) days' written notice"),  # noqa: E501
    "liability_cap": field("none", "derived"),
    "governing_law": field("Delaware", "stated", "C001:3", "governed by the laws of Delaware"),
}  # fmt: skip


class Scripted:
    model = "fake"

    def __init__(self, replies: list[dict[str, Any] | None]) -> None:
        self.replies = replies
        self.prompts: list[str] = []

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult:
        self.prompts.append(prompt)
        data = self.replies[len(self.prompts) - 1]
        return StructuredResult(data, str(data), Usage(5000, 400, 0.01, 900.0, "fake", "stop"))


def test_schema_is_strict_with_the_seven_fields() -> None:
    s = register_schema()
    assert list(s["properties"]) == list(FIELDS) and s["additionalProperties"] is False
    for f in FIELDS:
        item = s["properties"][f]
        assert item["additionalProperties"] is False
        assert set(item["required"]) == {"value", "basis", "clause_id", "quote"}
        assert item["properties"]["basis"]["enum"] == ["stated", "derived", "unknown"]


def test_contract_rendering_carries_clause_ids_headings_and_pages() -> None:
    out = render_contract(CLAUSES)
    assert '<clause id="C001:2" heading="2" page="2">' in out and "renews automatically" in out


def test_good_fields_pass() -> None:
    assert all(validate_field(f, GOOD[f], CLAUSES) == [] for f in FIELDS)


@pytest.mark.parametrize(
    ("name", "bad", "expect"),
    [
        ("governing_law", field("Delaware", "stated", "C001:2", "governed by the laws of Delaware"), "quote not in"),  # noqa: E501
        ("governing_law", field("Delaware", "stated", "C001:99", "Delaware"), "unknown clause"),
        ("governing_law", field("Delaware", "stated"), "needs a clause_id and quote"),
        ("termination_notice", field("60 days' notice", "stated", "C001:2", "ninety (90) days' written notice"), "number not quoted"),  # noqa: E501
        ("renewal_type", field("evergreen", "stated", "C001:2", "renews automatically"), "renewal_type must be"),  # noqa: E501
        ("governing_law", field("unknown", "unknown", "C001:3", "Delaware"), "unknown must not cite"),  # noqa: E501
        ("governing_law", field("Delaware", "unknown"), "basis unknown needs value unknown"),
        ("governing_law", field("none", "derived"), "none is not allowed"),
    ],
)  # fmt: skip
def test_invalid_fields_fail(name: str, bad: dict[str, str], expect: str) -> None:
    assert any(expect in f for f in validate_field(name, bad, CLAUSES))


def test_derived_values_may_compute_numbers_not_in_the_quote() -> None:
    assert validate_field("expiry", GOOD["expiry"], CLAUSES) == []


def test_unknown_is_always_allowed_and_none_only_for_absence_fields() -> None:
    assert validate_field("governing_law", field("unknown", "unknown"), CLAUSES) == []
    for f in ("renewal_type", "termination_notice", "liability_cap"):
        assert validate_field(f, field("none", "derived"), CLAUSES) == []


def test_retry_with_failures_then_failed_fields_fall_back_to_unknown() -> None:
    bad = {**GOOD, "governing_law": field("Texas", "stated", "C001:3", "laws of Texas")}
    model = Scripted([bad, bad])
    rows, meta = extract_register("C001", CLAUSES, model, "system")
    by = {r["field"]: r for r in rows}
    assert len(model.prompts) == 2 and "quote not in C001:3" in model.prompts[1]
    assert by["governing_law"]["value"] == "unknown" and by["governing_law"]["validation"]
    assert by["effective_date"]["value"] == "July 1, 2000" and by["effective_date"]["page"] == 1
    assert meta["retried"] is True


def test_clean_first_attempt_is_not_retried() -> None:
    model = Scripted([GOOD])
    rows, meta = extract_register("C001", CLAUSES, model, "system")
    assert len(model.prompts) == 1 and meta["retried"] is False
    assert {r["field"] for r in rows} == set(FIELDS)


def test_register_rows_round_trip_through_sqlite() -> None:
    repo = ContractRepository(sqlite3.connect(":memory:"))
    repo.create_schema()
    rows, _ = extract_register("C001", CLAUSES, Scripted([GOOD]), "system")
    repo.save_register("C001", rows)
    stored = repo.get_register("C001")
    assert {r["field"]: r["value"] for r in stored}["governing_law"] == "Delaware"
    repo.save_register("C001", rows)  # replace, not duplicate
    assert len(repo.get_register("C001")) == len(FIELDS)


def test_register_rows_carry_their_split_and_dev_is_the_default() -> None:
    repo = ContractRepository(sqlite3.connect(":memory:"))
    repo.create_schema()
    rows, _ = extract_register("C001", CLAUSES, Scripted([GOOD]), "system")
    repo.save_register("C001", rows)
    repo.save_register("C007", rows, split="holdout")
    splits = {r["contract_id"]: r["split"] for r in repo.get_register()}
    assert splits == {"C001": "dev", "C007": "holdout"}
    assert {r["contract_id"] for r in repo.get_register(split="dev")} == {"C001"}


def test_create_schema_adds_split_to_an_older_register_table() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute(  # the contract_register layout before the split column existed
        "CREATE TABLE contract_register (contract_id TEXT NOT NULL, field TEXT NOT NULL,"
        " value TEXT NOT NULL, basis TEXT NOT NULL, clause_id TEXT NOT NULL,"
        " quote TEXT NOT NULL, page INTEGER, validation TEXT NOT NULL DEFAULT '',"
        " model TEXT, prompt_sha256 TEXT, parser_version TEXT, extracted_at TEXT,"
        " PRIMARY KEY (contract_id, field))"
    )
    conn.execute(
        "INSERT INTO contract_register (contract_id, field, value, basis, clause_id, quote)"
        " VALUES ('C001', 'governing_law', 'Delaware', 'stated', 'C001:3', 'Delaware')"
    )
    repo = ContractRepository(conn)
    repo.create_schema()
    assert repo.get_register()[0]["split"] == "dev"
