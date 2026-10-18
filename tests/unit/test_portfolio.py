"""Portfolio route: question -> fixed register query template -> SQL -> answer."""

import sqlite3
from typing import Any

import pytest

from contract_intel.generation.portfolio import (
    OPERATORS,
    compose_answer,
    map_question,
    map_question_detailed,
    template_schema,
    validate_template,
)
from contract_intel.ingestion.register import FIELDS
from contract_intel.providers.base import StructuredResult, Usage
from contract_intel.storage.repository import ContractRepository

DELAWARE = "laws of the State of Delaware"


def template(**kw: Any) -> dict[str, Any]:
    t = {"fits": True, "field": "governing_law", "operator": "contains", "value": "Delaware"}
    t.update(kw)
    return t


def row(cid: str, field: str, value: str, clause: str = "", quote: str = "") -> dict[str, Any]:
    basis = "unknown" if value == "unknown" else ("derived" if value == "none" else "stated")
    return {"field": field, "value": value, "basis": basis, "clause_id": clause,
            "quote": quote, "page": 1 if clause else None, "validation": ""}  # fmt: skip


@pytest.fixture
def repo() -> ContractRepository:
    r = ContractRepository(sqlite3.connect(":memory:"))
    r.create_schema()
    r.save_register("C001", [
        row("C001", "governing_law", "laws of the State of Delaware", "C001:9", DELAWARE),
        row("C001", "liability_cap", "none"),
        row("C001", "renewal_type", "automatic", "C001:2", "renews automatically"),
    ])  # fmt: skip
    r.save_register("C002", [
        row("C002", "governing_law", "laws of Germany", "C002:9", "laws of Germany"),
        row("C002", "liability_cap", "unknown"),
        row("C002", "renewal_type", "by mutual agreement", "C002:5", "by mutual agreement"),
    ])  # fmt: skip
    r.save_register("C007", [
        row("C007", "governing_law", "laws of the State of Delaware", "C007:1", "Delaware"),
    ], split="holdout")  # fmt: skip
    return r


class Scripted:
    model = "fake"

    def __init__(self, reply: dict[str, Any] | None) -> None:
        self.reply = reply
        self.schemas: list[dict[str, Any]] = []

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult:
        self.schemas.append(schema)
        return StructuredResult(
            self.reply, str(self.reply), Usage(120, 30, 0.0005, 300.0, "fake", "stop")
        )


def test_template_schema_is_strict_with_field_and_operator_enums_and_no_contract_ids() -> None:
    s = template_schema()
    assert s["additionalProperties"] is False
    assert set(s["required"]) == {"fits", "field", "operator", "value"}
    assert s["properties"]["field"]["enum"] == list(FIELDS)
    assert s["properties"]["operator"]["enum"] == list(OPERATORS)
    assert not any("contract" in k for k in s["properties"])


@pytest.mark.parametrize(
    ("t", "expect"),
    [
        (template(fits=False), "no register query template fits"),
        (template(value="C003"), "contract ID"),
        (template(operator="equals", value=""), "needs a value"),
        (template(field="renewal_type", operator="equals", value="evergreen"), "renewal_type"),
    ],
)
def test_invalid_templates_are_rejected(t: dict[str, Any], expect: str) -> None:
    assert any(expect in f for f in validate_template(t))


def test_valid_templates_pass() -> None:
    assert validate_template(template()) == []
    assert validate_template(template(operator="is_none", field="liability_cap", value="")) == []
    assert (
        validate_template(template(field="renewal_type", operator="equals", value="automatic"))
        == []
    )


@pytest.mark.parametrize(
    ("t", "expected"),
    [
        (template(), ["C001"]),
        (template(operator="equals", value="laws of Germany"), ["C002"]),
        (template(field="liability_cap", operator="is_none", value=""), ["C001"]),
        (template(field="liability_cap", operator="is_unknown", value=""), ["C002"]),
        (template(field="renewal_type", operator="equals", value="automatic"), ["C001"]),
        (template(operator="list", value=""), ["C001", "C002"]),
    ],
)
def test_register_queries_by_template_stay_inside_the_split(
    repo: ContractRepository, t: dict[str, Any], expected: list[str]
) -> None:
    rows = repo.query_register(t["field"], t["operator"], t["value"], split="dev")
    assert [r["contract_id"] for r in rows] == expected  # never the hold-out C007


def test_answer_lists_matches_with_register_citations(repo: ContractRepository) -> None:
    t = template()
    matches = repo.query_register("governing_law", "contains", "Delaware", split="dev")
    out = compose_answer(t, matches)
    assert out["status"] == "answered" and "C001" in out["answer"]
    assert out["claims"][0]["citations"] == [
        {"clause_id": "C001:9", "quote": "laws of the State of Delaware"}
    ]


def test_absent_terms_are_listed_but_not_cited(repo: ContractRepository) -> None:
    matches = repo.query_register("liability_cap", "is_none", "", split="dev")
    out = compose_answer(template(field="liability_cap", operator="is_none", value=""), matches)
    assert "C001" in out["answer"] and out["claims"] == []
    assert out["status"] == "answered"


def test_no_matches_is_an_answer_and_no_template_is_insufficient_evidence() -> None:
    none = compose_answer(template(value="Texas"), [])
    assert none["status"] == "answered" and "No contract" in none["answer"]
    assert compose_answer(None, [])["status"] == "insufficient_evidence"


def test_map_question_returns_the_template_or_none_when_it_does_not_fit() -> None:
    t, _ = map_question(
        "Which contracts are governed by Delaware law?", Scripted(template()), "sys"
    )
    assert t == template()
    t, _ = map_question("What is the weather?", Scripted(template(fits=False)), "sys")
    assert t is None
    t, _ = map_question("Which are governed by C003 law?", Scripted(template(value="C003")), "sys")
    assert t is None  # an LLM-produced contract ID never reaches SQL


def test_rejected_template_is_kept_with_its_reasons_for_diagnosis() -> None:
    rejected = template(fits=False, operator="list", value="")
    out = map_question_detailed("Two-part question?", Scripted(rejected), "sys")
    assert out.template is None
    assert out.rejected == {
        "fits": False,
        "field": "governing_law",
        "operator": "list",
        "value": "",
        "reasons": ["no register query template fits the question"],
    }
    accepted = map_question_detailed("Delaware?", Scripted(template()), "sys")
    assert accepted.template == template() and accepted.rejected is None


def test_unparseable_mapper_output_is_recorded_as_rejected() -> None:
    out = map_question_detailed("Q?", Scripted(None), "sys")
    assert out.template is None and out.rejected == {"reasons": ["no parseable template"]}
