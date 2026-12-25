"""Every question asked over HTTP is counted once, and none of its text is kept."""

import sqlite3
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from contract_intel.agent.budget import BudgetExceeded
from contract_intel.api.app import create_app
from contract_intel.providers.base import ProviderError
from contract_intel.serving.answer_cache import AnswerCache
from contract_intel.serving.services import Services
from contract_intel.serving.usage import UsageStore
from tests.agent_fakes import (
    CORPUS,
    NO_ANSWER,
    NOTICE,
    Replies,
    adaptive,
    register,
    retrieve,
    scripted,
    verdict,
)

WORD = "zyzzyva"
ASK = {"question": f"How much {WORD} notice ends it?", "contract_ids": ["C001"]}


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "usage.sqlite"


def client(path: Path, *first: Any, verdicts: tuple[Any, ...] = (), **options: Any) -> TestClient:
    improver, _, ledger = adaptive(scripted(), list(verdicts))
    services = Services(
        corpus=dict(CORPUS), retrieve=retrieve, generator=Replies(*first), system_prompt="s",
        register=register({}), portfolio_prompt="p", top_units=2, adaptive=improver,
        ledger=ledger, public_contract_ids=frozenset(CORPUS),
        versions={"git_sha": "abc", "git_dirty": False},
    )  # fmt: skip
    app = create_app(services=services, usage_store=UsageStore(path), **options)
    return TestClient(app, raise_server_exceptions=False)


def usage(c: TestClient, days: int = 7) -> dict[str, Any]:
    response = c.get("/usage", params={"days": days})
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


@pytest.mark.parametrize("route", ["/ask", "/ask/stream"])
def test_an_answer_is_counted_once(path: Path, route: str) -> None:
    with client(path, NOTICE, verdicts=(verdict(),)) as c:
        assert c.post(route, json=ASK).status_code == 200
        body = usage(c)
    assert body["total"] == 1 and body["outcomes"]["answered"] == 1
    assert body["cost_usd"]["total"] > 0 and body["latency_ms"]["measured"] == 1
    with sqlite3.connect(path) as db:
        row = db.execute("SELECT path, tokens_in, tokens_out, error FROM questions").fetchone()
    assert row == ("accepted", 100, 20, None)


def test_nothing_that_was_asked_or_answered_is_kept(path: Path) -> None:
    with client(path, NOTICE, ProviderError(WORD), verdicts=(verdict(),)) as c:
        c.post("/ask", json=ASK)
        c.post("/ask", json=ASK)
    kept = b"".join(p.read_bytes() for p in path.parent.iterdir())
    assert b"accepted" in kept and b"ProviderError" in kept
    for text in (WORD, "C001", "ninety", "Agreement"):
        assert text.encode() not in kept


@pytest.mark.parametrize("route", ["/ask", "/ask/stream"])
@pytest.mark.parametrize(
    "error", [ProviderError("down"), BudgetExceeded("spent"), RuntimeError("bug")]
)
def test_an_error_while_answering_is_a_failed_question(
    path: Path, route: str, error: Exception
) -> None:
    with client(path, error) as c:
        c.post(route, json=ASK)
        body = usage(c)
    assert body["total"] == 1 and body["outcomes"]["failed"] == 1
    assert body["cost_usd"] == {"total": 0, "per_1000": None}
    with sqlite3.connect(path) as db:
        assert db.execute("SELECT error FROM questions").fetchall() == [(type(error).__name__,)]


def test_a_repeat_counts_as_saved(path: Path, tmp_path: Path) -> None:
    cache = AnswerCache(tmp_path / "answers.sqlite")
    with client(path, NOTICE, verdicts=(verdict(),), cache=cache) as c:
        c.post("/ask", json=ASK)
        assert c.post("/ask", json=ASK).json()["saved_at"]
        body = usage(c)
    assert body["total"] == 2 and body["saved"] == 1 and body["latency_ms"]["measured"] == 1


def test_a_declined_question_is_not_a_failure(path: Path) -> None:
    with client(path, NO_ANSWER) as c:
        c.post("/ask", json={**ASK, "mode": "baseline"})
        assert usage(c)["outcomes"] == {
            "answered": 0, "partially_answered": 0, "declined": 1, "failed": 0,
        }  # fmt: skip


def test_refused_requests_are_not_questions(path: Path) -> None:
    with client(path) as c:
        for bad in ({"question": ""}, {**ASK, "contract_ids": ["C999"]},
                    {**ASK, "contract_ids": ["C001", "C001"]}):  # fmt: skip
            assert c.post("/ask", json=bad).status_code == 422
        assert usage(c)["total"] == 0


def _no_services() -> Services:
    raise FileNotFoundError("data")


def test_a_server_without_data_still_serves_usage(path: Path) -> None:
    with TestClient(create_app(loader=_no_services, usage_store=UsageStore(path))) as c:
        assert c.post("/ask", json=ASK).status_code == 503
        assert usage(c)["total"] == 0
    assert not path.exists()


@pytest.mark.parametrize(("days", "status"), [(0, 422), (1, 200), (90, 200), (91, 422)])
def test_days_run_from_1_to_90(path: Path, days: int, status: int) -> None:
    with client(path) as c:
        response = c.get("/usage", params={"days": days})
    assert response.status_code == status
    if status == 200:
        assert len(response.json()["by_day"]) == days


def test_a_broken_file_never_stops_an_answer(path: Path) -> None:
    path.parent.mkdir()
    path.write_text("this is not a database, and it is long enough to be read as one" * 20)
    with client(path, NOTICE, verdicts=(verdict(),)) as c:
        assert c.post("/ask", json=ASK).json()["answer"] == NOTICE["answer"]
        broken = c.get("/usage")
    assert broken.status_code == 503 and "usage" in broken.json()["detail"]
