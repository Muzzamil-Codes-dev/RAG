"""A repeated question gets its saved answer, and anything that could change it does not.

Every test runs against its own cache file. A model that is called without a scripted reply
raises, so a correct answer from `client(path)` proves that no model was called.
"""

import json
import logging
import sqlite3
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from contract_intel.api.app import create_app
from contract_intel.providers.base import ProviderError
from contract_intel.serving import answer_cache
from contract_intel.serving.answer_cache import AnswerCache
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
VERSIONS = {"git_sha": "abc", "git_dirty": False, "config_hash": "h1"}
OUTSIDE = {"fits": False, "filters": [], "show": [], "show_rest": []}
IN_DELAWARE = {"field": "governing_law", "operator": "contains", "value": "Delaware"}
DELAWARE = {**OUTSIDE, "fits": True, "filters": [IN_DELAWARE]}


@pytest.fixture
def path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "answers.sqlite"


def client(
    path: Path,
    *first: Any,
    verdicts: tuple[Any, ...] = (),
    agent: tuple[Any, ...] = (),
    max_turns: int = 6,
    **changed: Any,
) -> TestClient:
    """A server, freshly started, whose models give only these replies."""
    improver, _, ledger = adaptive(scripted(*agent), list(verdicts), max_turns=max_turns)
    services = Services(
        corpus=dict(CORPUS), retrieve=retrieve, generator=Replies(*first), system_prompt="s",
        register=register(LAWS), portfolio_prompt="p", plan_prompt="plan", top_units=2,
        adaptive=improver, ledger=ledger, public_contract_ids=frozenset(CORPUS),
        versions=dict(VERSIONS),
    )  # fmt: skip
    return TestClient(create_app(services=replace(services, **changed), cache=AnswerCache(path)))


def post(c: TestClient, **changes: Any) -> dict[str, Any]:
    with c:
        response = c.post("/ask", json={**ASK, **changes})
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def ask_once(path: Path, **changes: Any) -> dict[str, Any]:
    return post(client(path, NOTICE, verdicts=(verdict(),)), **changes)


def rows(path: Path) -> list[tuple[Any, ...]]:
    if not path.exists():
        return []
    with sqlite3.connect(path) as db:
        return db.execute("SELECT * FROM answers").fetchall()


# A repeat


def test_a_repeat_is_free_and_calls_no_model_even_after_a_restart(path: Path) -> None:
    new = ask_once(path)
    assert new["saved_at"] is None and new["cost_usd"] > 0
    again = post(client(path))
    assert again["saved_at"] and again["cost_usd"] == 0
    assert again["request_id"] != new["request_id"]
    own = {"saved_at", "cost_usd", "request_id", "latency_ms", "node_latency_ms"}
    assert {k: v for k, v in again.items() if k not in own} == {
        k: v for k, v in new.items() if k not in own
    }
    assert again["steps"]


def test_spacing_does_not_matter_but_wording_and_case_do(path: Path) -> None:
    ask_once(path)
    assert post(client(path), question="  How much\n notice  ends it? ")["saved_at"]
    for other in ("how much notice ends it?", "How much notice ends it"):
        assert ask_once(path, question=other)["saved_at"] is None


def test_the_order_of_two_contracts_matters(path: Path) -> None:
    both = {"question": "Compare payment terms.", "contract_ids": ["C001", "C002"]}
    comparison = {**PAYMENT, "status": "partially_answered", "missing_information": "C002"}
    for ids in (["C001", "C002"], ["C002", "C001"]):
        c = client(path, comparison, verdicts=(verdict(),))
        assert post(c, **{**both, "contract_ids": ids})["saved_at"] is None
    assert post(client(path), **both)["saved_at"]


def test_the_stream_sends_a_saved_answer_alone(path: Path) -> None:
    ask_once(path)
    with client(path) as c:
        text = c.post("/ask/stream", json=ASK).text
    assert text.count("event: ") == 1 and text.startswith("event: answer\n")
    assert json.loads(text.split("data: ", 1)[1])["saved_at"]


# What must not be reused


def _upload_reused(services: Services) -> Services:
    other = replace(CORPUS["C001"], text=CORPUS["C001"].text + "Exhibit A.")
    return replace(services, corpus={**CORPUS, "C001": other})


def _verifier_prompt(services: Services) -> Services:
    assert services.adaptive is not None
    services.adaptive._verifier.system_prompt = "a new verifier prompt"
    return services


def _agent_prompt(services: Services) -> Services:
    assert services.adaptive is not None
    services.adaptive._researcher.instructions = "a new agent prompt"
    return services


CHANGES: dict[str, Callable[[Services], Services]] = {
    "config": lambda s: replace(s, versions={**VERSIONS, "config_hash": "h2"}),
    "code": lambda s: replace(s, versions={**VERSIONS, "git_sha": "def"}),
    "generator prompt": lambda s: replace(s, system_prompt="a new prompt"),
    "plan prompt": lambda s: replace(s, plan_prompt="a new prompt"),
    "verifier prompt": _verifier_prompt,
    "agent prompt": _agent_prompt,
    "contract text": _upload_reused,
}


@pytest.mark.parametrize("change", CHANGES)
def test_anything_that_could_change_the_answer_misses(path: Path, change: str) -> None:
    ask_once(path)
    c = client(path, NOTICE, verdicts=(verdict(),))
    app: Any = c.app
    with c:
        app.state.answerer._services = CHANGES[change](app.state.services)
        assert c.post("/ask", json=ASK).json()["saved_at"] is None


def test_another_contract_with_new_text_does_not_matter(path: Path) -> None:
    ask_once(path)
    other = {**CORPUS, "C002": replace(CORPUS["C002"], text="new")}
    assert post(client(path, corpus=other))["saved_at"]


def test_each_mode_has_its_own_answer(path: Path) -> None:
    ask_once(path)
    short = {**NOTICE, "answer": "Ninety (90) days."}
    first = post(client(path, short), mode="baseline")
    assert first["saved_at"] is None and first["mode"] == "baseline"
    assert post(client(path), mode="baseline")["answer"] == short["answer"]
    assert post(client(path), mode="adaptive")["answer"] == NOTICE["answer"]


def test_a_portfolio_answer_lasts_until_the_register_or_the_corpus_changes(path: Path) -> None:
    question = {"question": "Which use Delaware law?", "contract_ids": []}
    assert post(client(path, DELAWARE), **question)["saved_at"] is None
    saved = post(client(path), **question)
    assert saved["saved_at"] and saved["portfolio"]["matching"] == ["C001"]
    changed = register({**LAWS, "C002": {"governing_law": "Delaware"}})
    fresh = post(client(path, DELAWARE, register=changed), **question)
    assert fresh["saved_at"] is None and fresh["portfolio"]["matching"] == ["C001", "C002"]
    corpus = {**CORPUS, "C002": replace(CORPUS["C002"], text="new")}
    assert post(client(path, DELAWARE, corpus=corpus), **question)["saved_at"] is None


@pytest.mark.parametrize(
    "versions", [{**VERSIONS, "git_dirty": True}, {"git_sha": "unknown", "git_dirty": None}, {}]
)
def test_unknown_or_uncommitted_code_neither_reads_nor_writes(
    path: Path, versions: dict[str, Any]
) -> None:
    for _ in range(2):
        c = client(path, NOTICE, verdicts=(verdict(),), versions=versions)
        assert post(c)["saved_at"] is None
    assert not path.exists()


# What is saved


@pytest.mark.parametrize(
    ("outcome", "replies"),
    [
        ("agent_answered", {"verdicts": (verdict(),), "agent": (READ, submit(NOTICE))}),
        ("agent_abstained", {"agent": (READ, submit(NO_ANSWER))}),
    ],
)
def test_a_settled_agent_result_is_saved(path: Path, outcome: str, replies: Any) -> None:
    new = post(client(path, NO_ANSWER, **replies))
    assert new["verification"]["path"] == outcome
    again = post(client(path))
    assert again["saved_at"] and again["verification"] == new["verification"]


@pytest.mark.parametrize(
    ("outcome", "first", "replies"),
    [
        ("unverified", NOTICE, {"verdicts": (ProviderError("down"),)}),
        (
            "agent_rejected",
            NO_ANSWER,
            {"verdicts": (verdict("wrong_clause"),), "agent": (READ, submit(NOTICE))},
        ),
        ("agent_stopped", NO_ANSWER, {"agent": (READ, READ), "max_turns": 2}),
    ],
)
def test_an_unsettled_result_is_not_saved(
    path: Path, outcome: str, first: Any, replies: Any
) -> None:
    assert post(client(path, first, **replies))["verification"]["path"] == outcome
    assert rows(path) == []


def test_an_error_is_not_saved(path: Path) -> None:
    with client(path, ProviderError("down")) as c:
        assert c.post("/ask", json=ASK).status_code == 502
    assert rows(path) == []


def test_an_answer_is_not_saved_if_its_contract_changed_meanwhile(path: Path) -> None:
    corpus = dict(CORPUS)

    class Swaps(Replies):
        def generate_structured(self, *args: Any, **kwargs: Any) -> Any:
            corpus["C001"] = replace(CORPUS["C001"], text="another file")
            return super().generate_structured(*args, **kwargs)

    post(client(path, verdicts=(verdict(),), corpus=corpus, generator=Swaps(NOTICE)))
    assert rows(path) == []


def test_the_question_and_a_rejected_attempt_are_not_stored(path: Path) -> None:
    wrong = {**NOTICE, "claims": [{"text": "x", "citations": [
        {"clause_id": "C001:3", "quote": "an invented quote"}]}]}  # fmt: skip
    new = post(client(path, wrong, NOTICE, verdicts=(verdict(),)))
    [row] = rows(path)
    assert ASK["question"] not in str(row) and "an invented quote" not in str(row)
    assert new["retry_used"] and post(client(path))["validation"] == new["validation"]


# Asking again


def test_fresh_skips_the_saved_answer_and_replaces_it(path: Path) -> None:
    ask_once(path)
    better = {**NOTICE, "answer": "It takes ninety (90) days."}
    fresh = post(client(path, better, verdicts=(verdict(),)), fresh=True)
    assert fresh["saved_at"] is None and fresh["cost_usd"] > 0
    assert post(client(path))["answer"] == better["answer"]
    assert len(rows(path)) == 1


def test_a_fresh_try_that_settles_nothing_keeps_the_saved_answer(path: Path) -> None:
    ask_once(path)
    post(client(path, NOTICE, verdicts=(ProviderError("down"),)), fresh=True)
    assert post(client(path))["saved_at"]


# The log


def test_the_log_marks_a_hit_and_holds_no_text(
    path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="contract_intel"):
        ask_once(path)
        post(client(path))
    lines = [r.getMessage() for r in caplog.records if r.name == "contract_intel.request"]
    miss, hit = map(json.loads, lines)
    assert (miss["cached"], hit["cached"]) == (False, True)
    assert miss["tokens_in"] > 0 and hit["tokens_in"] == hit["cost_usd"] == 0
    assert "ninety" not in str(lines).lower() and ASK["question"] not in str(lines)


# A cache that does not work


def _corrupt(path: Path) -> None:
    path.write_bytes(b"this is not a database" * 100)


def _bad_row(path: Path) -> None:
    with sqlite3.connect(path) as db:
        db.execute("UPDATE answers SET answer = ?", ('{"final": ',))


def _directory(path: Path) -> None:
    path.unlink()
    path.mkdir()


@pytest.mark.parametrize("breakage", [_corrupt, _bad_row, _directory])
def test_a_broken_cache_still_answers(
    path: Path, breakage: Callable[[Path], None], caplog: pytest.LogCaptureFixture
) -> None:
    ask_once(path)
    breakage(path)
    body = ask_once(path)
    assert body["answer"] == NOTICE["answer"] and body["saved_at"] is None
    assert "answer cache" in caplog.text and "ninety" not in caplog.text.lower()


def test_a_locked_cache_still_answers(path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(answer_cache, "WAIT_S", 0.05)
    ask_once(path)
    lock = sqlite3.connect(path)
    lock.execute("BEGIN EXCLUSIVE")
    try:
        assert ask_once(path)["saved_at"] is None
    finally:
        lock.close()


# The store


def _state(text: str) -> Any:
    return {"attempts": [], "cost_usd": 1.0, "final": {"answer": text}}


def test_the_oldest_answers_make_room(path: Path) -> None:
    cache = AnswerCache(path, max_rows=2)
    for key in ("a", "b", "a", "c"):  # "a" is saved again, so "b" is the oldest
        cache.put(key, _state(key))
    assert cache.get("b") is None and cache.get("a") and cache.get("c")


def test_threads_can_share_the_store(path: Path) -> None:
    cache, together = AnswerCache(path, max_rows=1000), threading.Barrier(8)

    def work(n: int) -> bool:
        together.wait()
        for i in range(10):
            cache.put(f"{n}-{i}", _state(f"{n}-{i}"))
        found = [cache.get(f"{n}-{i}") for i in range(10)]
        return all(f and f.state["final"]["answer"] == f"{n}-{i}" for i, f in enumerate(found))

    with ThreadPoolExecutor(8) as pool:
        assert all(pool.map(work, range(8)))
    assert len(rows(path)) == 80


def test_two_requests_at_once_both_get_an_answer(path: Path) -> None:
    with (
        client(path, NOTICE, NOTICE, verdicts=(verdict(), verdict())) as c,
        ThreadPoolExecutor(2) as pool,
    ):
        bodies = list(pool.map(lambda _: c.post("/ask", json=ASK).json(), range(2)))
    assert [b["answer"] for b in bodies] == [NOTICE["answer"]] * 2
    assert len(rows(path)) == 1


def test_only_the_served_app_opens_the_real_cache() -> None:
    """The evaluation scripts, the replay check and QuestionAnswerer never see it."""
    files = [p for d in ("src", "scripts", "evaluation") for p in Path(d).rglob("*.py")]
    users = {p.as_posix() for p in files if "answer_cache" in p.read_text(encoding="utf-8")}
    assert users == {f"src/contract_intel/{p}" for p in (
        "api/app.py", "api/ask.py", "api/deps.py", "serving/answer_cache.py")}  # fmt: skip
