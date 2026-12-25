"""What the live app has been doing: one row for each question asked over HTTP.

A row says when, how it ended, how long it took and what it cost. It never holds the
question, contract IDs, clause text or the answer. A file that cannot be written loses the
row and never the answer.
"""

from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import median
from typing import Any

from contract_intel.domain.stats import p95

log = logging.getLogger(__name__)
USAGE = Path("data/usage.sqlite")
WAIT_S = 1.0  # for another writer, before the row is lost
FAILED = "failed"
# How each answer status (generation/schema.py) is counted. Clauses that disagree leave the
# question partly open.
OUTCOMES = {
    "answered": "answered",
    "partially_answered": "partially_answered",
    "conflicting_evidence": "partially_answered",
    "insufficient_evidence": "declined",
    FAILED: "failed",
}
_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS questions"
    " (at TEXT NOT NULL, outcome TEXT NOT NULL, path TEXT, saved INTEGER NOT NULL,"
    " latency_ms REAL NOT NULL, cost_usd REAL, tokens_in INTEGER, tokens_out INTEGER,"
    " error TEXT)"
)


@dataclass(frozen=True)
class Question:
    """`cost_usd` is None when it is not known, as after an error."""

    outcome: str  # a key of OUTCOMES
    latency_ms: float
    path: str | None = None
    saved: bool = False
    cost_usd: float | None = None
    tokens_in: int | None = None  # of the first answer only, as in the request log
    tokens_out: int | None = None
    error: str | None = None  # the type, never the message


class UsageStore:
    """A SQLite file. Each call opens its own connection, so any thread may use it."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def record(self, q: Question, now: datetime | None = None) -> None:
        at = (now or datetime.now(UTC)).astimezone(UTC).isoformat(timespec="seconds")
        row = (at, OUTCOMES[q.outcome], q.path, q.saved, q.latency_ms, q.cost_usd,
               q.tokens_in, q.tokens_out, q.error)  # fmt: skip
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with closing(self._open()) as db, db:
                db.execute("INSERT INTO questions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", row)
        except (sqlite3.Error, OSError) as err:
            log.warning("usage could not be recorded: %s", type(err).__name__)

    def summary(self, days: int, now: datetime | None = None) -> dict[str, Any]:
        """The last `days` days in UTC, today included. Raises if the file cannot be read."""
        today = (now or datetime.now(UTC)).astimezone(UTC).date()
        dates = [(today - timedelta(days=d)).isoformat() for d in reversed(range(days))]
        rows = [r for r in self._since(dates[0]) if r[0] <= dates[-1]]
        by_day: dict[str, dict[str, Any]] = {d: {"date": d, "total": 0, "failed": 0} for d in dates}
        outcomes = dict.fromkeys(OUTCOMES.values(), 0)
        for date, outcome, *_ in rows:
            outcomes[outcome] += 1
            by_day[date]["total"] += 1
            by_day[date]["failed"] += outcome == FAILED
        times = [ms for _, _, saved, ms, _ in rows if not saved]
        costs = [usd for *_, usd in rows if usd is not None]
        return {
            "days": days,
            "total": len(rows),
            "outcomes": outcomes,
            "saved": sum(1 for _, _, saved, *_ in rows if saved),
            "latency_ms": {
                "median": round(median(times), 1) if times else None,
                "p95": p95(times),
                "measured": len(times),
            },
            "cost_usd": {
                "total": round(sum(costs), 6),
                "per_1000": round(sum(costs) / len(costs) * 1000, 4) if costs else None,
            },
            "by_day": list(by_day.values()),
        }

    def _since(self, date: str) -> list[tuple[str, str, int, float, float | None]]:
        if not self._path.exists():
            return []
        with closing(self._open()) as db:
            return db.execute(
                "SELECT substr(at, 1, 10), outcome, saved, latency_ms, cost_usd"
                " FROM questions WHERE at >= ?",
                (date,),
            ).fetchall()

    def _open(self) -> sqlite3.Connection:
        db = sqlite3.connect(self._path, timeout=WAIT_S)
        try:
            db.execute(_SCHEMA)
        except sqlite3.Error:
            db.close()
            raise
        return db
