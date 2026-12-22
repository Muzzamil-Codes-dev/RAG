"""Saved answers: the same question about the same contract is answered once.

Used by the API only. Evaluation and the replay check call QuestionAnswerer directly, so
they always measure a real answer.

Only exact repeats match. Two questions that look alike can have different right answers, so
nothing here compares meaning. The key covers everything that could change the answer. Only
settled results are saved, and a cache that fails never stops a question from being answered.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import sqlite3
from collections.abc import Sequence
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from contract_intel.agent.events import Emit, ignore
from contract_intel.serving.answering import Mode, OnFirst, QuestionAnswerer, State, no_one
from contract_intel.serving.services import Services

log = logging.getLogger(__name__)
ANSWER_CACHE = Path("data/answer_cache.sqlite")
MAX_ROWS = 1000
WAIT_S = 1.0  # for another writer, before going on without the cache
SETTLED_PATHS = {"accepted", "agent_answered", "agent_abstained"}
UNUSABLE = (sqlite3.Error, OSError, ValueError, TypeError)
_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS answers"
    " (key TEXT PRIMARY KEY, saved_at TEXT NOT NULL, answer TEXT NOT NULL)"
)


@dataclass(frozen=True)
class Reply:
    state: State
    saved_at: str | None = None  # None for a new answer


class AnswerCache:
    """A SQLite file. Each call opens its own connection, so any thread may use it."""

    def __init__(self, path: Path, max_rows: int = MAX_ROWS) -> None:
        self._path, self._max_rows = path, max_rows

    def get(self, key: str) -> Reply | None:
        try:
            with closing(self._open()) as db:
                row = db.execute(
                    "SELECT saved_at, answer FROM answers WHERE key = ?", (key,)
                ).fetchone()
            if row is None:
                return None
            return Reply(cast(State, json.loads(row[1])), row[0])
        except UNUSABLE as err:
            _warn("read", err)
            return None

    def put(self, key: str, state: State) -> None:
        try:
            text = json.dumps(_storable(state), ensure_ascii=False)
            now = datetime.now(UTC).isoformat(timespec="seconds")
            with closing(self._open()) as db, db:
                db.execute("REPLACE INTO answers VALUES (?, ?, ?)", (key, now, text))
                # A replaced row gets a new rowid, so rowid order is the order of saving.
                db.execute(
                    "DELETE FROM answers WHERE rowid NOT IN"
                    " (SELECT rowid FROM answers ORDER BY rowid DESC LIMIT ?)",
                    (self._max_rows,),
                )
        except UNUSABLE as err:
            _warn("written", err)

    def _open(self) -> sqlite3.Connection:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self._path, timeout=WAIT_S)
        try:
            db.execute(_SCHEMA)
        except sqlite3.Error:
            db.close()
            raise
        return db


class CachedAnswerer:
    """QuestionAnswerer with saved answers in front. Without a cache it only passes through."""

    def __init__(self, services: Services, cache: AnswerCache | None = None) -> None:
        self._services, self._cache = services, cache
        self._answerer = QuestionAnswerer(services)

    async def answer(
        self,
        question: str,
        contract_ids: Sequence[str],
        mode: Mode | None = None,
        emit: Emit = ignore,
        on_first: OnFirst = no_one,
        fresh: bool = False,
    ) -> Reply:
        """`fresh` skips the saved answer and replaces it."""
        cache = self._cache if _code_is_known(self._services.versions) else None
        if cache is None:
            return Reply(await self._answerer.answer(question, contract_ids, mode, emit, on_first))

        def key() -> str | None:
            return answer_key(self._services, question, contract_ids, mode)

        before = await asyncio.to_thread(key)
        if before and not fresh:
            saved = await asyncio.to_thread(cache.get, before)
            if saved:
                saved.state["question"] = question
                return saved
        state = await self._answerer.answer(question, contract_ids, mode, emit, on_first)
        # The key is taken again in case a contract was replaced while this was being answered.
        if before and is_settled(state) and await asyncio.to_thread(key) == before:
            await asyncio.to_thread(cache.put, before, state)
        return Reply(state)


def answer_key(
    services: Services, question: str, contract_ids: Sequence[str], mode: Mode | None
) -> str | None:
    """A hash of the request and of everything that could change its answer."""
    s = services
    try:
        contracts = [s.corpus[c] for c in contract_ids or s.base_contract_ids]
        parts = {
            "question": " ".join(question.split()),
            "contract_ids": list(contract_ids),
            "mode": mode or "adaptive",
            "versions": s.versions,
            "prompts": [
                s.system_prompt,
                s.portfolio_prompt,
                s.plan_prompt,
                *(s.adaptive.prompts if s.adaptive else ()),
            ],
            # An upload ID can be used again for another file, so the text itself counts.
            "contracts": [[c.contract_id, c.text, c.parsed] for c in contracts],
            # The agent can read the register for a named contract too.
            "register": s.register.get_register(split=s.register_split),
        }
        return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()
    except UNUSABLE as err:
        _warn("keyed", err)
        return None


def is_settled(state: State) -> bool:
    """Whether asking again should give the same answer: nothing failed, ran out or was refused.

    Without a verification it is a register answer or the baseline, which has no later step."""
    check = state.get("verification")
    return check is None or (check["path"] in SETTLED_PATHS and not check["interrupted"])


def _code_is_known(versions: dict[str, Any]) -> bool:
    """Uncommitted changes, or an image built without its commit, hide behind the same SHA."""
    return not versions.get("git_dirty") and versions.get("git_sha", "unknown") != "unknown"


def _storable(state: State) -> dict[str, Any]:
    """The answer without the question, without its cost, and without text it rejected."""
    kept: dict[str, Any] = {k: v for k, v in state.items() if k != "question"}
    # Only the category of a failure (before the first ": ") is ever shown.
    kept["attempts"] = [
        {"failures": [f.split(": ", 1)[0] for f in a["failures"]]} for a in state["attempts"]
    ]
    return {**kept, "cost_usd": 0.0, "node_latency_ms": {}}


def _warn(what: str, err: Exception) -> None:
    log.warning("answer cache could not be %s: %s", what, type(err).__name__)
