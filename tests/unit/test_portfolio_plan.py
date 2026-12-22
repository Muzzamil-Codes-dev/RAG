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
