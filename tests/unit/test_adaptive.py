"""The rules that decide which answer a user sees, with scripted models."""

import asyncio
import json
from typing import Any

import pytest
from agents import Runner
from agents.testing import ScriptedModel, function_call

from contract_intel.agent.adaptive import AdaptiveAnswerer, Outcome
from contract_intel.agent.budget import BudgetExceeded
from contract_intel.agent.events import StepEvent
from contract_intel.agent.toolbox import ContractToolbox
from tests.agent_fakes import (
    NO_ANSWER,
    NOTICE,
    PAYMENT,
    adaptive,
    answer,
    scripted,
    submit,
    toolbox,
    verdict,
)

READ = ("read_clause", {"clause_id": "C001:3"})


def improve(
    a: AdaptiveAnswerer, first: dict[str, Any], box: ContractToolbox | None = None
) -> tuple[Outcome, list[StepEvent]]:
    box = box or toolbox("C001")
    box.search_clauses("payment", limit=1)
    events: list[StepEvent] = []
    return asyncio.run(a.improve("How much notice?", first, box, events.append)), events


def test_an_accepted_first_answer_is_returned_without_the_agent() -> None:
    model = scripted()
    a, _, _ = adaptive(model, [verdict()])
    out, events = improve(a, PAYMENT)
    assert (out.final, out.path, out.escalated) == (PAYMENT, "accepted", False)
    assert not model.calls and [e.kind for e in events] == ["verify"]


def test_a_rejected_answer_is_replaced_by_a_verified_one() -> None:
    model = scripted(READ, submit(NOTICE))
    a, judge, ledger = adaptive(model, [verdict("wrong_clause"), verdict()])
    out, events = improve(a, PAYMENT)
    assert (out.final, out.path) == (NOTICE, "agent_answered")
    assert [e.kind for e in events] == ["verify", "escalate", "tool", "submit", "verify"]
    assert "Termination" in judge.prompts[1]  # the second check sees what the agent read
    # Two agent turns at 1,000 tokens in and 100 out, plus two verifier calls.
    assert ledger.spent_usd == pytest.approx(2 * 0.0028)
    assert out.cost_usd == pytest.approx(2 * 0.0028 + 2 * 0.001)


def test_an_abstention_goes_straight_to_the_agent() -> None:
    a, judge, _ = adaptive(scripted(READ, submit(NOTICE)), [verdict()])
    out, _ = improve(a, NO_ANSWER)
    assert out.path == "agent_answered" and out.first_verdict is None and len(judge.prompts) == 1


def test_failed_checks_go_back_to_the_agent_which_can_fix_them() -> None:
    bad = answer("C001:3", "ninety (90) days notice", "Forty-five days notice is needed.")
    model = scripted(READ, submit(bad), submit(NOTICE))
    a, _, _ = adaptive(model, [verdict()])
    out, events = improve(a, NO_ANSWER)
    assert out.final == NOTICE
    assert [e.detail["passed"] for e in events if e.kind == "submit"] == [False, True]
    assert "number not quoted: 45" in json.dumps(model.calls[2].input, default=str)


def test_an_agent_answer_the_verifier_rejects_is_never_shown() -> None:
    a, _, _ = adaptive(scripted(READ, submit(NOTICE)), [verdict("different_question")])
    out, _ = improve(a, NO_ANSWER)
    assert out.path == "agent_rejected" and out.final["status"] == "insufficient_evidence"
    assert out.final["claims"] == [] and "Ninety" not in json.dumps(out.final)


def test_the_agent_may_conclude_that_there_is_no_answer() -> None:
    a, judge, _ = adaptive(scripted(submit(NO_ANSWER)), [])
    out, _ = improve(a, NO_ANSWER)
    assert out.path == "agent_abstained" and not judge.prompts


def test_running_out_of_turns_abstains() -> None:
    a, _, _ = adaptive(scripted(READ, READ, READ), [], max_turns=2)
    out, _ = improve(a, NO_ANSWER)
    assert out.path == "agent_stopped" and out.research and out.research.stopped == "max_turns"
    assert out.final["status"] == "insufficient_evidence"


@pytest.mark.parametrize("limits", [{"limit_usd": 0.013}, {"max_usd": 0.013}])
def test_running_out_of_budget_mid_run_abstains_without_overspending(
    limits: dict[str, float],
) -> None:
    a, _, ledger = adaptive(scripted(READ, submit(NOTICE)), [], **limits)
    out, _ = improve(a, NO_ANSWER)
    assert (
        out.path == "agent_stopped"
        and out.research
        and out.research.stopped == ("spending_limit" if "limit_usd" in limits else "budget")
    )
    assert out.research.turns >= 1 and ledger.spent_usd <= 0.013


def test_a_model_failure_abstains_and_frees_its_reservation() -> None:
    from agents.exceptions import ModelBehaviorError

    model = scripted()
    model.enqueue(ModelBehaviorError("bad output"))
    a, _, ledger = adaptive(model, [])
    out, _ = improve(a, NO_ANSWER)
    assert out.research and out.research.stopped == "error"
    ledger.reserve(1.0, "the whole limit is free again")


@pytest.mark.parametrize("failure", [BudgetExceeded("limit"), {"issue": "nonsense"}])
def test_without_a_verifier_the_first_answer_is_kept_and_marked(failure: Any) -> None:
    a, _, _ = adaptive(scripted(), [failure])
    out, _ = improve(a, PAYMENT)
    assert (out.final, out.path) == (PAYMENT, "unverified")


def test_an_agent_answer_that_cannot_be_verified_is_not_shown() -> None:
    a, _, _ = adaptive(scripted(READ, submit(NOTICE)), [BudgetExceeded("limit")])
    out, _ = improve(a, NO_ANSWER)
    assert out.path == "agent_rejected" and not out.final["claims"]


def test_a_refused_tool_call_is_reported_to_the_agent_not_raised() -> None:
    model = scripted(("read_clause", {"clause_id": "C002:1"}), READ, submit(NOTICE))
    a, _, _ = adaptive(model, [verdict()])
    out, events = improve(a, NO_ANSWER)
    assert out.path == "agent_answered"
    refused = next(e for e in events if e.kind == "tool")
    assert "not part of this request" in refused.detail["error"]
    assert "three years" not in json.dumps(model.calls[1].input, default=str)


def test_a_portfolio_search_never_claims_to_be_complete() -> None:
    a, _, _ = adaptive(scripted(READ, submit(NOTICE)), [verdict()])
    box = toolbox("C001", "C002", portfolio=True)
    out = asyncio.run(a.search_portfolio("Which need notice?", box))
    assert out.final["status"] == "partially_answered"
    assert "not by reviewing every one" in out.final["missing_information"]


def tools(model: Any, call: int) -> set[str]:
    return {t.name for t in model.calls[call].tools}


def test_the_last_turn_is_kept_for_a_conclusion() -> None:
    model = scripted(READ, READ, submit(NO_ANSWER))
    a, _, _ = adaptive(model, [], max_turns=3, conclude=True)
    out, _ = improve(a, NO_ANSWER)
    assert out.path == "agent_abstained"
    assert "search_clauses" in tools(model, 1) and tools(model, 2) == {"submit_answer"}
    assert "last turn" not in str(model.calls[1].system_instructions)
    assert "last turn" in str(model.calls[2].system_instructions)
    assert "Turns left: 2." in json.dumps(model.calls[1].input, default=str)


def test_the_last_money_is_kept_for_a_conclusion_too() -> None:
    model = scripted(READ, submit(NO_ANSWER))
    a, _, ledger = adaptive(model, [], max_usd=0.024, conclude=True)
    out, _ = improve(a, NO_ANSWER)
    assert out.path == "agent_abstained" and tools(model, 1) == {"submit_answer"}
    assert ledger.spent_usd <= 0.024


def test_parallel_searches_on_the_turn_before_the_last_all_finish() -> None:
    model = scripted(READ, submit(NOTICE))
    model._steps[0].output.append(  # type: ignore[attr-defined]
        function_call("search_clauses", {"query": "payment"}, call_id="call_x")
    )
    a, _, _ = adaptive(model, [verdict()], max_turns=2, conclude=True)
    out, events = improve(a, NO_ANSWER)
    assert out.final == NOTICE
    assert sorted(e.title for e in events if e.kind == "tool") == ["read_clause", "search_clauses"]


def test_the_trace_flag_reaches_the_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = []
    real = Runner.run

    async def spy(*args: Any, **kwargs: Any) -> Any:
        seen.append(kwargs["run_config"].tracing_disabled)
        return await real(*args, **kwargs)

    monkeypatch.setattr(Runner, "run", spy)
    for trace in (False, True):
        a, _, _ = adaptive(scripted(submit(NO_ANSWER)), [])
        asyncio.run(a.improve("q", NO_ANSWER, toolbox(), trace=trace))
    assert seen == [True, False]


def test_the_shared_limit_is_an_interruption_but_the_question_cap_is_not() -> None:
    shared, _, _ = adaptive(scripted(READ), [], limit_usd=0.001)
    out, _ = improve(shared, NO_ANSWER)
    assert out.interrupted and "spending limit" in out.final["missing_information"]
    capped, _, _ = adaptive(scripted(READ), [], max_usd=0.001)
    out, _ = improve(capped, NO_ANSWER)
    assert out.path == "agent_stopped" and not out.interrupted


def test_a_cancelled_agent_call_is_charged_because_it_was_sent() -> None:
    class Hangs(ScriptedModel):
        async def get_response(self, *args: Any, **kwargs: Any) -> Any:
            await asyncio.sleep(60)

    a, _, ledger = adaptive(Hangs([]), [])

    async def leave() -> None:
        task = asyncio.create_task(a.improve("q", NO_ANSWER, toolbox()))
        await asyncio.sleep(0.2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(leave())
    assert ledger.spent_usd > 0
