"""The usage store: what is counted, what is left out, and what a bad file does."""

import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from contract_intel.domain.stats import MIN_FOR_P95, p95
from contract_intel.serving import usage
from contract_intel.serving.usage import Question, UsageStore

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=UTC)
NOT_A_DATABASE = "this is not a database, and it is long enough to be read as one" * 20


@pytest.fixture
def store(tmp_path: Path) -> UsageStore:
    return UsageStore(tmp_path / "data" / "usage.sqlite")


def asked(outcome: str = "answered", latency_ms: float = 100.0, **changes: Any) -> Question:
    return Question(**{"outcome": outcome, "latency_ms": latency_ms, "cost_usd": 0.01, **changes})


def test_p95_needs_twenty_values() -> None:
    values = [float(v) for v in range(1, 21)]
    assert MIN_FOR_P95 == 20
    assert p95(values[:-1]) is None
    assert p95(values) == pytest.approx(19.05, abs=0.1)


def test_no_file_yet_is_an_empty_summary_and_creates_nothing(
    store: UsageStore, tmp_path: Path
) -> None:
    out = store.summary(7, NOW)
    assert out["total"] == 0 and out["saved"] == 0
    assert out["outcomes"] == {
        "answered": 0, "partially_answered": 0, "declined": 0, "failed": 0,
    }  # fmt: skip
    assert out["latency_ms"] == {"median": None, "p95": None, "measured": 0}
    assert out["cost_usd"] == {"total": 0, "per_1000": None}
    assert [d["date"] for d in out["by_day"]] == [f"2026-12-{d}" for d in range(19, 26)]
    assert not (tmp_path / "data").exists()


def test_every_status_lands_in_one_outcome(store: UsageStore) -> None:
    for status in ("answered", "partially_answered", "conflicting_evidence",
                   "insufficient_evidence", "failed"):  # fmt: skip
        store.record(asked(status), NOW)
    out = store.summary(1, NOW)
    assert out["outcomes"] == {
        "answered": 1, "partially_answered": 2, "declined": 1, "failed": 1,
    }  # fmt: skip
    assert out["total"] == 5 and out["by_day"] == [{"date": "2026-12-25", "total": 5, "failed": 1}]


def test_saved_answers_count_but_not_as_a_time(store: UsageStore) -> None:
    store.record(asked(latency_ms=2000.0), NOW)
    store.record(asked(latency_ms=4000.0), NOW)
    store.record(asked(latency_ms=3.0, saved=True, cost_usd=0.0), NOW)
    out = store.summary(7, NOW)
    assert out["total"] == 3 and out["saved"] == 1
    assert out["latency_ms"] == {"median": 3000.0, "p95": None, "measured": 2}
    assert out["cost_usd"]["per_1000"] == pytest.approx(0.02 / 3 * 1000, abs=1e-3)


def test_p95_appears_at_twenty_measured_questions(store: UsageStore) -> None:
    for i in range(19):
        store.record(asked(latency_ms=float(i + 1)), NOW)
    store.record(asked(latency_ms=1.0, saved=True), NOW)
    assert store.summary(7, NOW)["latency_ms"]["p95"] is None
    store.record(asked(latency_ms=20.0), NOW)
    assert store.summary(7, NOW)["latency_ms"]["p95"] == pytest.approx(19.05, abs=0.1)


def test_an_unknown_cost_is_not_a_free_question(store: UsageStore) -> None:
    store.record(asked("failed", cost_usd=None, error="ProviderError"), NOW)
    assert store.summary(7, NOW)["cost_usd"] == {"total": 0, "per_1000": None}
    store.record(asked(cost_usd=0.02), NOW)
    assert store.summary(7, NOW)["cost_usd"] == {"total": 0.02, "per_1000": 20.0}


def test_days_begin_at_midnight_utc(store: UsageStore) -> None:
    midnight = datetime(2026, 12, 25, tzinfo=UTC)
    store.record(asked(), midnight)
    store.record(asked("failed"), midnight - timedelta(seconds=1))
    store.record(asked(), midnight - timedelta(days=1, seconds=1))  # outside two days
    out = store.summary(2, NOW)
    assert out["by_day"] == [
        {"date": "2026-12-24", "total": 1, "failed": 1},
        {"date": "2026-12-25", "total": 1, "failed": 0},
    ]
    assert out["total"] == 2
    # 01:30 on the 26th in a zone two hours ahead is still the 25th in UTC.
    store.record(asked(), datetime(2026, 12, 26, 1, 30, tzinfo=timezone(timedelta(hours=2))))
    assert store.summary(1, NOW)["total"] == 2


def test_questions_that_finish_together_are_all_recorded(store: UsageStore) -> None:
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: store.record(asked(), NOW), range(40)))
    assert store.summary(1, NOW)["total"] == 40


def test_a_locked_file_is_a_warning(
    store: UsageStore,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(usage, "WAIT_S", 0.05)
    store.record(asked(), NOW)
    other = sqlite3.connect(tmp_path / "data" / "usage.sqlite", isolation_level=None)
    other.execute("BEGIN IMMEDIATE")
    with caplog.at_level(logging.WARNING):
        store.record(asked(), NOW)
    other.close()
    assert "usage could not be recorded: OperationalError" in caplog.text
    assert store.summary(1, NOW)["total"] == 1


def test_a_broken_file_is_a_warning_when_writing_and_an_error_when_reading(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    path = tmp_path / "usage.sqlite"
    path.write_text(NOT_A_DATABASE)
    with caplog.at_level(logging.WARNING):
        UsageStore(path).record(asked(), NOW)
    assert "DatabaseError" in caplog.text
    with pytest.raises(sqlite3.Error):
        UsageStore(path).summary(7, NOW)
