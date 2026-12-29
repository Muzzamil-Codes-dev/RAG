"""The adaptive path through HTTP and the event stream, with scripted models."""

import asyncio
import json
import logging
import threading
from typing import Any

import pytest
from agents.testing import ScriptedModel
from fastapi.testclient import TestClient

from contract_intel.agent.budget import BudgetExceeded
from contract_intel.api.ask import ask_stream
from contract_intel.api.schemas import AskRequest
from contract_intel.providers.base import ProviderError
from contract_intel.serving.answer_cache import CachedAnswerer
from contract_intel.serving.services import Services
from tests.accounts_fakes import add_account, make_access, signed_in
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
    return signed_in(services=services)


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


def test_a_first_answer_is_sent_before_it_is_checked() -> None:
    with client(scripted(READ, submit(NOTICE)), [verdict("wrong_clause"), verdict()], PAYMENT) as c:
        got = events(c.post("/ask/stream", json={**ASK, "question": "Invoices payable?"}).text)
    order = [data["kind"] if name == "step" else name for name, data in got]
    assert order[:4] == ["retrieve", "generate", "first_answer", "verify"]
    assert order.count("first_answer") == 1 and order[-1] == "answer"
    early = got[2][1]
    assert early["answer"] == PAYMENT["answer"] and early["route"] == "single"
    assert "C001:2" in early["clause_headings"]
    assert got[-1][1]["answer"] == NOTICE["answer"]
    assert PAYMENT["answer"] not in json.dumps(got[-1][1]["steps"])


def test_nothing_is_sent_early_when_there_is_nothing_to_check() -> None:
    plan = {"fits": False, "filters": [], "show": [], "show_rest": []}
    for first, ask, verdicts in (
        (NO_ANSWER, ASK, [verdict()]),
        (PAYMENT, {**ASK, "question": "Invoices payable?", "mode": "baseline"}, []),
        (plan, {**ASK, "contract_ids": []}, [verdict()]),
    ):
        with client(scripted(READ, submit(NOTICE)), verdicts, first) as c:
            got = events(c.post("/ask/stream", json=ask).text)
        assert got[-1][0] == "answer" and "first_answer" not in [name for name, _ in got]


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


def test_the_request_log_is_emitted_without_help_from_the_test(
    capfd: pytest.CaptureFixture[str],
) -> None:
    package = logging.getLogger("contract_intel")
    before, package.handlers = package.handlers, []
    try:
        with client(scripted(), [verdict()], NOTICE) as c:
            c.post("/ask", json=ASK)
        with client(scripted(), [], KeyError("secret detail")) as c:
            c.post("/ask/stream", json=ASK)
    finally:
        package.handlers = before
    err = capfd.readouterr().err
    lines = [json.loads(x) for x in err.splitlines() if x.startswith("{")]
    assert [x["path"] for x in lines if x["event"] == "ask"] == ["accepted"]
    [failure] = [x for x in lines if x.get("error")]
    assert failure["error"] == "KeyError" and failure["at"] and "secret" not in err


def test_leaving_the_stream_starts_nothing_new() -> None:
    writing, left = threading.Event(), threading.Event()

    class Slow(Replies):
        def generate_structured(self, *args: Any, **kwargs: Any) -> Any:
            writing.set()
            left.wait(5)
            return super().generate_structured(*args, **kwargs)

    answerer, judge, _ = adaptive(scripted(), [verdict()])
    services = Services(
        corpus=CORPUS, retrieve=retrieve, generator=Slow(NOTICE), system_prompt="s",
        register=register(), portfolio_prompt="p", top_units=2, adaptive=answerer,
    )  # fmt: skip

    access = make_access()
    account = add_account(access)

    async def leave() -> None:
        response = await ask_stream(
            AskRequest(**ASK), services, CachedAnswerer(services), None, account, access
        )
        stream = response.body_iterator
        assert "retrieve" in str(await anext(stream))
        await asyncio.to_thread(writing.wait, 5)
        await stream.aclose()  # type: ignore[union-attr]
        left.set()
        await asyncio.sleep(0.3)

    asyncio.run(leave())
    assert writing.is_set() and judge.prompts == []


def test_a_failing_provider_is_a_bad_gateway() -> None:
    with client(scripted(), [], ProviderError("APIConnectionError")) as c:
        response = c.post("/ask", json=ASK)
    detail = response.json()["detail"]
    assert response.status_code == 502 and "did not answer" in detail
    assert "APIConnectionError" not in detail  # that is for the log


def test_uploads_stay_out_of_tracing_and_portfolio_scope() -> None:
    with client(scripted(), []) as c:
        services = c.app.state.services  # type: ignore[attr-defined]
        services.public_contract_ids = frozenset({"C001"})  # so C002 plays the upload
        assert services.may_trace(["C001"])
        for scope in (["C002"], ["C001", "C002"], []):
            assert not services.may_trace(scope)
        assert services.base_contract_ids == ["C001"]
