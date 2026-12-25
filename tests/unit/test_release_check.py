"""The release check: each verdict, what counts as missing, and which runs are refused."""

import json
import subprocess
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from contract_intel.evaluation import release
from contract_intel.evaluation.release import BadInput, Limits, Row, load_limits, load_run

LIMITS = Limits(1, 1, 0, 2, 1.5)
DECLINED = "insufficient_evidence"
Rows = dict[str, Row]


def run(**changes: Any) -> Rows:
    """Twenty answered questions, all correct, and five absent ones, all declined."""
    good = Row("answered", "correct", "answered", 0.01, 1000.0)
    absent = Row("absent", "correct", DECLINED, 0.01, 1000.0)
    rows = {f"Q{i:03}": good for i in range(20)} | {f"Q{i:03}": absent for i in range(20, 25)}
    return {q: replace(r, **changes) for q, r in rows.items()}


def first(rows: Rows, n: int, **changes: Any) -> Rows:
    return {q: replace(r, **changes) if i < n else r for i, (q, r) in enumerate(rows.items())}


def last(rows: Rows, n: int, **changes: Any) -> Rows:
    return dict(sorted(first(dict(reversed(rows.items())), n, **changes).items()))


def check(candidate: Rows, baseline: Rows | None = None) -> dict[str, Any]:
    return release.check(("A_dev", baseline or run()), ("B_dev", candidate), LIMITS)


def status(result: dict[str, Any], name: str) -> str:
    return next(c["status"] for c in result["checks"] if c["name"] == name)


# The verdicts


def test_an_equal_run_ships() -> None:
    out = check(run())
    assert out["verdict"] == "ship" and out["questions"] == 25
    assert (out["baseline"], out["candidate"]) == ("A_dev", "B_dev")
    assert [(c["name"], c["unit"]) for c in out["checks"]] == [
        ("correct_answers", "questions"),
        ("wrong_refusals", "questions"),
        ("missed_refusals", "questions"),
        ("average_cost", "usd"),
        ("p95_time", "ms"),
    ]
    for c in out["checks"]:
        assert set(c) == {
            "name", "label", "baseline", "candidate", "limit", "unit", "status", "reason",
        }  # fmt: skip
        assert c["status"] == "pass" and c["reason"] and c["limit"]


@pytest.mark.parametrize(
    ("name", "at_limit", "past_limit"),
    [
        ("correct_answers", lambda: first(run(), 1, grade="incorrect"),
         lambda: first(run(), 2, grade="partially_correct")),
        ("wrong_refusals", lambda: first(run(), 1, status=DECLINED),
         lambda: first(run(), 2, status=DECLINED)),
        ("missed_refusals", run, lambda: last(run(), 1, status="answered")),
        ("average_cost", lambda: run(cost_usd=0.02), lambda: run(cost_usd=0.0201)),
        ("p95_time", lambda: run(latency_ms=1500.0), lambda: run(latency_ms=1501.0)),
    ],
)  # fmt: skip
def test_each_limit_passes_at_the_edge_and_fails_past_it(
    name: str, at_limit: Callable[[], Rows], past_limit: Callable[[], Rows]
) -> None:
    assert check(at_limit())["verdict"] == "ship"
    out = check(past_limit())
    assert out["verdict"] == "dont_ship"
    assert [c["name"] for c in out["checks"] if c["status"] == "fail"] == [name]


@pytest.mark.parametrize(
    ("missing", "unmeasured"),
    [
        ({"latency_ms": None}, {"p95_time"}),
        ({"cost_usd": None}, {"average_cost"}),
        ({"grade": None}, {"correct_answers"}),
        ({"status": None}, {"wrong_refusals", "missed_refusals"}),
    ],
)
@pytest.mark.parametrize("side", ["baseline", "candidate"])
def test_one_missing_measurement_is_never_a_pass(
    missing: dict[str, None], unmeasured: set[str], side: str
) -> None:
    gap = last(first(run(), 1, **missing), 1, **missing)
    out = check(gap) if side == "candidate" else check(run(), gap)
    assert out["verdict"] == "not_enough_data"
    lacking = [c for c in out["checks"] if c["status"] == "not_measured"]
    assert {c["name"] for c in lacking} == unmeasured
    for c in lacking:
        assert c[side] is None and "of" in c["reason"]


def test_a_failure_outweighs_a_missing_measurement() -> None:
    assert check(run(latency_ms=None, cost_usd=1.0))["verdict"] == "dont_ship"


def test_refusing_a_redacted_question_is_not_a_wrong_refusal() -> None:
    both = first(run(), 5, answer_type="redacted")
    assert check(first(both, 5, status=DECLINED), both)["verdict"] == "ship"


def test_without_absent_questions_missed_refusals_are_not_measured() -> None:
    known = run(answer_type="answered", status="answered")
    assert status(check(known, known), "missed_refusals") == "not_measured"


def test_too_few_questions_for_a_p95() -> None:
    few = dict(list(run().items())[-10:])
    assert status(check(few, few), "p95_time") == "not_measured"


def test_runs_over_different_questions_are_refused() -> None:
    fewer = dict(list(run().items())[1:])
    with pytest.raises(BadInput, match="Q000"):
        check(fewer)
    with pytest.raises(BadInput):
        check({}, {})


# Reading runs


def write(
    root: Path, name: str, rows: list[dict[str, Any]], meta: dict[str, Any] | None = None
) -> None:
    folder = root / name
    folder.mkdir()
    lines = "\n".join(json.dumps(r) for r in rows)
    (folder / "per_question.jsonl").write_text(lines, encoding="utf-8")
    if meta is not None:
        (folder / "run.json").write_text(json.dumps(meta), encoding="utf-8")


FULL = {
    "question_id": "Q001", "answer_type": "answered", "grade": "correct",
    "final": {"status": "answered"}, "cost_usd": 0.01, "latency_ms": 1000.0,
}  # fmt: skip
AGENT = {
    "question_id": "Q001", "grade": "correct", "final": {"status": "answered"}, "cost_usd": 0.004,
}  # fmt: skip


@pytest.fixture
def results(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    configs = tmp_path / "configs"
    configs.mkdir()
    (configs / "B1.yaml").write_text("split: dev\nbaseline_run: A_dev\n")
    monkeypatch.setattr(release, "CONFIGS", configs)
    monkeypatch.setattr(release, "RESULTS", tmp_path)
    write(tmp_path, "A_dev", [FULL], {"split": "dev"})
    return tmp_path


def test_a_run_is_read_with_every_measurement(results: Path) -> None:
    assert load_run("A_dev") == {"Q001": Row("answered", "correct", "answered", 0.01, 1000.0)}


def test_an_agent_run_pays_for_the_first_answer_too(results: Path) -> None:
    timed = {**AGENT, "node_latency_ms": {"verify_research": 500.0, "retrieve": 9.0}}
    write(results, "B1_dev", [timed])
    assert load_run("B1_dev")["Q001"] == Row(
        "answered", "correct", "answered", pytest.approx(0.014), 1500.0
    )


def test_an_old_agent_row_without_a_time_has_no_time(results: Path) -> None:
    write(results, "B1_dev", [AGENT])
    assert load_run("B1_dev")["Q001"].latency_ms is None


@pytest.mark.parametrize("field", ["grade", "final", "cost_usd", "latency_ms", "answer_type"])
def test_a_row_with_a_missing_field_is_read(results: Path, field: str) -> None:
    write(results, "C_dev", [{k: v for k, v in FULL.items() if k != field}], {"split": "dev"})
    row = load_run("C_dev")["Q001"]
    assert None in (row.answer_type, row.grade, row.status, row.cost_usd, row.latency_ms)


@pytest.mark.parametrize("value", [float("nan"), "0.01", True, None])
def test_a_cost_that_is_not_a_number_is_missing(results: Path, value: object) -> None:
    write(results, "C_dev", [{**FULL, "cost_usd": value}], {"split": "dev"})
    assert load_run("C_dev")["Q001"].cost_usd is None


def test_an_ungraded_answer_has_no_grade(results: Path) -> None:
    write(results, "C_dev", [{**FULL, "grade": "ungraded"}], {"split": "dev"})
    assert load_run("C_dev")["Q001"].grade is None


@pytest.mark.parametrize("name", ["final_v1", "register_holdout_v1", "../A_dev", "A_dev/x", ""])
def test_other_names_are_refused_before_any_file_is_opened(
    name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def never(*_: object, **__: object) -> str:
        raise AssertionError("a file was opened")

    monkeypatch.setattr(Path, "read_text", never)
    monkeypatch.setattr(Path, "open", never)
    with pytest.raises(BadInput, match="not a dev run"):
        load_run(name)


@pytest.mark.parametrize("meta", [{"split": "test"}, {}])
def test_a_dev_name_does_not_hide_another_split(results: Path, meta: dict[str, str]) -> None:
    write(results, "C_dev", [FULL], meta)
    with pytest.raises(BadInput, match="not a dev run"):
        load_run("C_dev")


def test_damaged_and_missing_runs_are_refused(results: Path) -> None:
    write(results, "C_dev", [FULL, FULL], {"split": "dev"})  # the same question twice
    write(results, "D_dev", [FULL], {"split": "dev"})
    (results / "D_dev" / "per_question.jsonl").write_text("{")
    write(results, "B1_dev", [{**AGENT, "question_id": "Q999"}])  # no first answer
    for name in ("C_dev", "D_dev", "B1_dev", "nothing_dev"):
        with pytest.raises(BadInput):
            load_run(name)


def test_limits_must_be_complete(tmp_path: Path) -> None:
    assert load_limits() == LIMITS
    path = tmp_path / "limits.json"
    path.write_text('{"correct_answers_max_fewer": 1}')
    with pytest.raises(BadInput):
        load_limits(path)


# The stored runs


def script(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "scripts/release_check.py", *args], capture_output=True, text=True
    )


def test_the_exit_code_says_what_happened() -> None:
    assert script("G0.2_dev", "G0.2_dev_rerun").returncode == 0
    assert script("G0.2_dev", "A2_dev").returncode == 1
    for bad in (("G0.2_dev", "final_v1"), ("G0.2_dev", "R3b_dev"), ("G0.2_dev",)):
        out = script(*bad)
        assert out.returncode == 3 and "Traceback" not in out.stderr


def test_the_committed_result_matches_the_stored_runs() -> None:
    fresh = release.release_check("G0.2_dev", "A2_dev")
    assert json.loads(release.RESULT.read_text(encoding="utf-8")) == fresh, (
        "run: uv run python scripts/release_check.py G0.2_dev A2_dev --write"
    )
