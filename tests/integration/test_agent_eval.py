"""The evaluation loop with scripted models: what it saves, and when it must stop."""

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from openai import APIConnectionError
from scripts.agent_eval import WORST_CASE_USD, run_all

from contract_intel.agent.budget import SpendLedger
from contract_intel.providers.base import ProviderError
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

DOWN = APIConnectionError(request=httpx.Request("POST", "http://api.test"))
READ = ("read_clause", {"clause_id": "C001:3"})


def run(
    tmp_path: Path, first: dict[str, Any], model: Any, verdicts: list[Any], ledger: SpendLedger
) -> tuple[str, list[dict[str, Any]], Replies]:
    answerer, _, _ = adaptive(model, verdicts)
    services = Services(
        corpus=CORPUS, retrieve=retrieve, generator=Replies(), system_prompt="s",
        register=register(), portfolio_prompt="", top_units=2, adaptive=answerer,
        public_contract_ids=frozenset(CORPUS),
    )  # fmt: skip
    record = {"question": "When are invoices payable?", "answer": "x"}
    before = {"question_id": "Q1", "contract_ids": ["C001"], "final": first, "grade": "incorrect",
              "grade_reason": "", "attempt_outputs": [first], "stop_reasons": ["stop"]}  # fmt: skip
    grader, out = Replies({"grade": "correct", "reason": "ok"}), tmp_path / "rows.jsonl"
    why = asyncio.run(run_all(services, grader, ledger, [(record, before)], out, "v1"))
    rows = [json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
    return why, rows, grader


def test_an_accepted_answer_keeps_its_grade_and_is_not_graded(tmp_path: Path) -> None:
    why, [row], grader = run(tmp_path, PAYMENT, scripted(), [verdict()], SpendLedger(1.0))
    assert why == "finished" and row["system"] == "v1"
    assert (row["path"], row["grade"]) == ("accepted", "incorrect") and not grader.prompts


def test_a_changed_answer_is_graded(tmp_path: Path) -> None:
    model = scripted(READ, submit(NOTICE))
    _, [row], grader = run(tmp_path, NO_ANSWER, model, [verdict()], SpendLedger(1.0))
    assert row["grade"] == "correct" and len(grader.prompts) == 1


@pytest.mark.parametrize(
    ("first", "calls", "verdicts"),
    [
        (PAYMENT, (), [ProviderError("down")]),
        (NO_ANSWER, (READ, submit(NOTICE)), [ProviderError("down")]),
    ],
)
def test_an_outage_is_not_recorded_as_a_result(
    tmp_path: Path, first: dict[str, Any], calls: tuple[Any, ...], verdicts: list[Any]
) -> None:
    why, rows, _ = run(tmp_path, first, scripted(*calls), verdicts, SpendLedger(1.0))
    assert "not available" in why and rows == []


def test_a_malformed_verdict_is_a_result(tmp_path: Path) -> None:
    _, [row], _ = run(tmp_path, PAYMENT, scripted(), [{"issue": "nonsense"}], SpendLedger(1.0))
    assert row["path"] == "unverified"


def test_it_stops_before_the_limit(tmp_path: Path) -> None:
    ledger = SpendLedger(WORST_CASE_USD - 0.01)
    why, rows, _ = run(tmp_path, PAYMENT, scripted(), [verdict()], ledger)
    assert "spending limit" in why and rows == []
