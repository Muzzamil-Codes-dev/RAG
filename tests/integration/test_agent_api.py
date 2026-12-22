"""The adaptive path through HTTP and the event stream, with scripted models."""

import json
import logging
from typing import Any

import pytest
from agents.testing import ScriptedModel
from fastapi.testclient import TestClient

from contract_intel.agent.budget import BudgetExceeded
from contract_intel.api.app import create_app
from contract_intel.serving.services import Services
from tests.agent_fakes import (
    CORPUS,
    NO_ANSWER,
    NOTICE,
    PAYMENT,
    Replies,
    adaptive,
    register,
    retrieve,
    scripted,
    submit,
    verdict,
)

READ = ("read_clause", {"clause_id": "C001:3"})
ASK = {"question": "How much notice ends it?", "contract_ids": ["C001"]}
LAWS = {"C001": {"governing_law": "Delaware"}, "C002": {"governing_law": "Germany"}}


def client(model: ScriptedModel, verdicts: list[Any], *first: Any) -> TestClient:
    answerer, _, ledger = adaptive(model, verdicts)
    services = Services(
        corpus=CORPUS, retrieve=retrieve, generator=Replies(*first), system_prompt="s",
        register=register(LAWS), portfolio_prompt="p", top_units=1, adaptive=answerer,
        ledger=ledger, public_contract_ids=frozenset(CORPUS), versions={"git_sha": "t"},
    )  # fmt: skip
    return TestClient(create_app(services=services))


def events(text: str) -> list[tuple[str, dict[str, Any]]]:
    out = []
    for block in text.strip().split("\n\n"):
        name, data = block.split("\n", 1)
        out.append((name.removeprefix("event: "), json.loads(data.removeprefix("data: "))))
    return out


def test_a_rejected_answer_is_replaced_and_explained() -> None:
    model = scripted(READ, submit(NOTICE))
    with client(model, [verdict("wrong_clause"), verdict()], PAYMENT | {"answer": "Soon."}) as c:
        body = c.post("/ask", json={**ASK, "question": "Invoices are payable when?"}).json()
    assert body["answer"] == NOTICE["answer"] and body["mode"] == "adaptive"
    assert body["verification"]["path"] == "agent_answered"
    assert body["verification"]["first_verdict"]["issue"] == "wrong_clause"
    assert "C001:3" in body["evidence_clause_ids"] and body["cost_usd"] > 0


def test_baseline_mode_never_calls_the_agent() -> None:
    model = scripted()
    with client(model, [], NO_ANSWER) as c:
        body = c.post("/ask", json={**ASK, "mode": "baseline"}).json()
    assert body["mode"] == "baseline" and body["verification"] is None and not model.calls


def test_the_stream_sends_every_step_and_then_the_answer() -> None:
    with client(scripted(READ, submit(NOTICE)), [verdict()], NO_ANSWER) as c:
        got = events(c.post("/ask/stream", json=ASK).text)
    kinds = [data["kind"] for name, data in got if name == "step"]
    assert kinds == ["retrieve", "generate", "escalate", "tool", "submit", "verify"]
    assert [name for name, _ in got].count("answer") == 1 and got[-1][0] == "answer"
    assert [s["kind"] for s in got[-1][1]["steps"]] == kinds


@pytest.mark.parametrize(
    ("failure", "status", "message"),
    [(BudgetExceeded("secret detail"), 402, "spending limit"), (KeyError("secret"), 500, "wrong")],
)
def test_a_failure_ends_the_stream_with_an_error(
    failure: Exception, status: int, message: str
) -> None:
    with client(scripted(), [], failure) as c:
        name, data = events(c.post("/ask/stream", json=ASK).text)[-1]
    assert name == "error" and message in data["message"] and "secret" not in data["message"]
    if status == 402:
        with client(scripted(), [], failure) as c:
            assert c.post("/ask", json=ASK).status_code == status


def test_two_part_portfolio_questions_are_answered_from_the_register() -> None:
    condition = {"field": "governing_law", "operator": "contains", "value": "Delaware"}
    plan = {"fits": True, "filters": [condition], "show": [], "show_rest": ["governing_law"]}
    with client(scripted(), [], plan) as c:
        question = "Which use Delaware law, and what do the others use?"
        body = c.post("/ask", json={"question": question, "contract_ids": []}).json()
    assert body["portfolio"]["matching"] == ["C001"] and "C002: Germany" in body["answer"]
    assert body["validation"]["outcome"] == "register"


def test_a_question_outside_the_register_is_searched_and_marked_partial() -> None:
    plan = {"fits": False, "filters": [], "show": [], "show_rest": []}
    with client(scripted(READ, submit(NOTICE)), [verdict()], plan) as c:
        body = c.post("/ask", json={"question": "Which need notice?", "contract_ids": []}).json()
    assert body["status"] == "partially_answered" and body["route"] == "portfolio"
    assert body["validation"]["outcome"] == "agent_answered"


def test_the_log_records_the_path_but_no_text(caplog: pytest.LogCaptureFixture) -> None:
    with (
        caplog.at_level(logging.INFO, logger="contract_intel.request"),
        client(scripted(READ, submit(NOTICE)), [verdict()], NO_ANSWER) as c,
    ):
        c.post("/ask", json=ASK)
    [line] = [r.getMessage() for r in caplog.records if r.name == "contract_intel.request"]
    assert json.loads(line)["path"] == "agent_answered"
    assert "ninety" not in line.lower() and ASK["question"] not in line
