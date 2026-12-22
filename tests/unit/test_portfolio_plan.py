from typing import Any

import pytest

from contract_intel.generation.portfolio_plan import (
    compose_plan_answer,
    map_plan,
    run_plan,
    validate_plan,
)
from tests.agent_fakes import Replies, register

REGISTER = {
    "C001": {"governing_law": "State of Delaware", "renewal_type": "automatic"},
    "C002": {"governing_law": "Germany", "renewal_type": "automatic"},
    "C003": {"governing_law": "State of Delaware", "renewal_type": "none"},
}
DELAWARE = {"field": "governing_law", "operator": "contains", "value": "Delaware"}
AUTOMATIC = {"field": "renewal_type", "operator": "equals", "value": "automatic"}


def plan(filters: list[dict[str, str]], show: list[str], rest: list[str]) -> dict[str, Any]:
    return {"fits": True, "filters": filters, "show": show, "show_rest": rest}


def test_a_subset_and_the_rest() -> None:
    p = plan([DELAWARE], [], ["governing_law"])
    result = run_plan(p, register(REGISTER), "dev")
    assert result.matching == ["C001", "C003"]
    assert [(r["contract_id"], r["value"]) for r in result.rest_rows] == [("C002", "Germany")]
    text = compose_plan_answer(p, result)["answer"]
    assert "2 contract(s) match" in text and "The others: C002: Germany." in text


def test_conditions_are_joined_by_and() -> None:
    p = plan([DELAWARE, AUTOMATIC], [], [])
    result = run_plan(p, register(REGISTER), "dev")
    assert result.matching == ["C001"]
    assert {r["field"] for r in result.rows} == {"governing_law", "renewal_type"}


def test_no_match_is_an_answer() -> None:
    p = plan([{**DELAWARE, "value": "Peru"}], [], [])
    final = compose_plan_answer(p, run_plan(p, register(REGISTER), "dev"))
    assert final["status"] == "answered" and "0 contract(s) match" in final["answer"]


def test_values_without_a_source_clause_are_not_cited() -> None:
    p = plan([], ["renewal_type"], [])
    final = compose_plan_answer(p, run_plan(p, register(REGISTER), "dev"))
    assert "C003: none" in final["answer"] and len(final["claims"]) == 2


@pytest.mark.parametrize(
    "bad",
    [
        {**plan([], [], []), "fits": False},
        plan([], [], []),
        plan([], ["expiry"], ["expiry"]),
        plan([DELAWARE] * 4, [], []),
        plan([{**DELAWARE, "value": "C001"}], [], []),
        plan([{**DELAWARE, "value": ""}], [], []),
    ],
)
def test_plans_that_cannot_run_are_rejected(bad: dict[str, Any]) -> None:
    assert validate_plan(bad)
    mapped = map_plan("?", Replies(bad), "system")
    assert mapped.plan is None and mapped.rejected and mapped.rejected["reasons"]


@pytest.mark.parametrize(
    ("operator", "value", "status", "named"),
    [("equals", "Delaware", "partially_answered", True), ("is_unknown", "", "answered", False)],
)
def test_contracts_with_an_unknown_value_are_named(
    operator: str, value: str, status: str, named: bool
) -> None:
    laws = {"C001": "Delaware", "C002": "unknown", "C003": "Ohio"}
    repo = register({cid: {"governing_law": law} for cid, law in laws.items()})
    condition = {"field": "governing_law", "operator": operator, "value": value}
    plan = {"fits": True, "filters": [condition], "show": [], "show_rest": []}
    final = compose_plan_answer(plan, run_plan(plan, repo, "dev"))
    assert final["status"] == status and ("C002" in final["missing_information"]) is named
    assert "C003" not in final["missing_information"]


def test_a_contract_that_fails_another_condition_is_not_undetermined() -> None:
    repo = register({"C001": {"governing_law": "unknown", "liability_cap": "none"}})
    filters = [
        {"field": "governing_law", "operator": "equals", "value": "Delaware"},
        {"field": "liability_cap", "operator": "contains", "value": "fees"},
    ]
    plan = {"fits": True, "filters": filters, "show": [], "show_rest": []}
    assert run_plan(plan, repo, "dev").undetermined == []
