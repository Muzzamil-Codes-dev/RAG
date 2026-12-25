"""May a new version ship? Compares two dev runs on the same questions, from saved files.

One failed check means no. Otherwise one missing measurement means there is not enough data:
a gap is never filled in and never counts as a pass. The limits are in
metrics/release_limits.json and were set before any run was compared.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

import yaml

from contract_intel.domain.stats import MIN_FOR_P95, p95
from contract_intel.evaluation.generation_metrics import ABSTAIN_STATUS
from contract_intel.evaluation.grader import GRADES

RESULTS = Path("evaluation/results")
CONFIGS = Path("experiments/configs")
LIMITS = Path("metrics/release_limits.json")
RESULT = RESULTS / "release_check.json"  # what the API serves
DEV_RUN = re.compile(r"([A-Za-z0-9.]+)_dev(_[A-Za-z0-9]+)*")
UNREADABLE = (OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError)


class BadInput(ValueError):
    """The runs or the limits cannot be compared at all."""


@dataclass(frozen=True)
class Row:
    """One question of a run. None means that it was not recorded."""

    answer_type: str | None
    grade: str | None
    status: str | None
    cost_usd: float | None
    latency_ms: float | None


@dataclass(frozen=True)
class Limits:
    correct_answers_max_fewer: float
    wrong_refusals_max_more: float
    missed_refusals_max_more: float
    average_cost_max_times: float
    p95_time_max_times: float


Rows = Mapping[str, Row]
Measured = tuple[float | None, str]  # the value, or why there is none


def release_check(baseline: str, candidate: str) -> dict[str, Any]:
    return check(
        (baseline, load_run(baseline)), (candidate, load_run(candidate)), load_limits(LIMITS)
    )


# Reading


def load_limits(path: Path = LIMITS) -> Limits:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if any(_number(data[f.name]) is None for f in fields(Limits)):
            raise ValueError("a limit is not a number")
        return Limits(**data)
    except UNREADABLE as err:
        raise BadInput(f"the limits in {path} cannot be used: {type(err).__name__}") from err


def load_run(name: str) -> dict[str, Row]:
    """A saved dev run. Any other name is refused before a file is opened.

    An agent run has no run.json. It replays the first answers of the run its config names, so
    its own rows hold only what the verifier and the agent added. Cost and time are the sum of
    both, which is what a user of that version would pay and wait for.
    """
    match = DEV_RUN.fullmatch(name)
    if match is None:
        raise BadInput(f"{name!r} is not a dev run: only names like G0.2_dev are read")
    folder = RESULTS / name
    try:
        if (folder / "run.json").exists():
            _require_dev(name, json.loads((folder / "run.json").read_text(encoding="utf-8")))
            return {q: _row(r) for q, r in _read_rows(folder).items()}
        added = _read_rows(folder)
        config = yaml.safe_load((CONFIGS / f"{match[1]}.yaml").read_text(encoding="utf-8"))
        _require_dev(name, config)
        first = load_run(config["baseline_run"])
        return {q: _after(first[q], r) for q, r in added.items()}
    except BadInput:
        raise
    except UNREADABLE as err:
        raise BadInput(f"{name} cannot be read: {type(err).__name__}: {err}") from err


def _require_dev(name: str, source: Mapping[str, Any]) -> None:
    if source.get("split") != "dev":
        raise BadInput(f"{name} is not a dev run: its split is {source.get('split')!r}")


def _read_rows(folder: Path) -> dict[str, dict[str, Any]]:
    text = (folder / "per_question.jsonl").read_text(encoding="utf-8")
    rows = [json.loads(line) for line in text.splitlines() if line]
    by_id = {r["question_id"]: r for r in rows}
    if len(by_id) != len(rows):
        raise BadInput(f"{folder.name} holds a question twice")
    return by_id


def _row(r: Mapping[str, Any]) -> Row:
    cost = _number(r.get("cost_usd"))
    judge = _number(r.get("judge_cost_usd", 0.0))  # G0.3 only
    return Row(
        answer_type=r.get("answer_type"),
        grade=r.get("grade") if r.get("grade") in GRADES else None,
        status=(r.get("final") or {}).get("status"),
        cost_usd=_sum(cost, judge),
        latency_ms=_number(r.get("latency_ms")),
    )


def _after(first: Row, added: Mapping[str, Any]) -> Row:
    own = _row(added)
    # The other times in an agent row are of a replayed answer, so they are not real.
    waited = _number((added.get("node_latency_ms") or {}).get("verify_research"))
    return Row(
        answer_type=first.answer_type,
        grade=own.grade,
        status=own.status,
        cost_usd=_sum(first.cost_usd, own.cost_usd),
        latency_ms=_sum(first.latency_ms, waited),
    )


def _number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
        return None
    return float(value)


def _sum(a: float | None, b: float | None) -> float | None:
    return None if a is None or b is None else a + b


# Comparing


def check(
    baseline: tuple[str, Rows], candidate: tuple[str, Rows], limits: Limits
) -> dict[str, Any]:
    (name_a, a), (name_b, b) = baseline, candidate
    if set(a) != set(b):
        raise BadInput(f"the runs cover different questions: {sorted(set(a) ^ set(b))[:10]}")
    if not a:
        raise BadInput("the runs hold no questions")

    def compare(
        name: str,
        label: str,
        unit: str,
        measure: Callable[[Rows], Measured],
        limit: str,
        passes: Callable[[float, float], bool],
    ) -> dict[str, Any]:
        (before, why_a), (after, why_b) = measure(a), measure(b)
        if before is None or after is None:
            gaps = [f"{n}: {w}" for n, w in ((name_a, why_a), (name_b, why_b)) if w]
            status, reason = "not_measured", ". ".join(gaps) + "."
        else:
            status = "pass" if passes(before, after) else "fail"
            reason = _change(before, after, unit)
        return {
            "name": name,
            "label": label,
            "baseline": _shown(before, unit),
            "candidate": _shown(after, unit),
            "limit": limit,
            "unit": unit,
            "status": status,
            "reason": reason,
        }

    fewer, wrong, missed = (
        limits.correct_answers_max_fewer,
        limits.wrong_refusals_max_more,
        limits.missed_refusals_max_more,
    )
    cost, time = limits.average_cost_max_times, limits.p95_time_max_times
    checks = [
        compare("correct_answers", "Correct answers", "questions", _correct,
                f"No more than {fewer:g} fewer", lambda x, y: x - y <= fewer),
        compare("wrong_refusals", "Wrong refusals (contract had the answer)", "questions",
                lambda rows: _refusals(rows, "answered", refused=True),
                _more(wrong), lambda x, y: y - x <= wrong),
        compare("missed_refusals", "Missed refusals (contract had no answer)", "questions",
                lambda rows: _refusals(rows, "absent", refused=False),
                _more(missed), lambda x, y: y - x <= missed),
        compare("average_cost", "Average cost per question", "usd", _average_cost,
                f"At most {cost:g} times the baseline", lambda x, y: _within(x, y, cost)),
        compare("p95_time", "p95 time", "ms", _p95_time,
                f"At most {time:g} times the baseline", lambda x, y: _within(x, y, time)),
    ]  # fmt: skip
    statuses = {c["status"] for c in checks}
    return {
        "baseline": name_a,
        "candidate": name_b,
        "questions": len(a),
        "verdict": "dont_ship"
        if "fail" in statuses
        else "not_enough_data"
        if "not_measured" in statuses
        else "ship",
        "checks": checks,
    }


def _correct(rows: Rows) -> Measured:
    if gap := _gap(rows, "grade", "no grade"):
        return None, gap
    return sum(r.grade == "correct" for r in rows.values()), ""


def _refusals(rows: Rows, answer_type: str, refused: bool) -> Measured:
    """Questions of one kind that were refused, or that were not. Redacted ones are neither."""
    if gap := _gap(rows, "answer_type", "no answer type") or _gap(rows, "status", "no answer"):
        return None, gap
    asked = [r for r in rows.values() if r.answer_type == answer_type]
    if not asked:
        return None, f"0 of {len(rows)} questions are of this kind"
    return sum((r.status == ABSTAIN_STATUS) == refused for r in asked), ""


def _average_cost(rows: Rows) -> Measured:
    if gap := _gap(rows, "cost_usd", "no cost"):
        return None, gap
    return math.fsum(r.cost_usd or 0.0 for r in rows.values()) / len(rows), ""


def _p95_time(rows: Rows) -> Measured:
    if gap := _gap(rows, "latency_ms", "no time"):
        return None, gap
    value = p95([r.latency_ms or 0.0 for r in rows.values()])
    return value, "" if value is not None else f"{len(rows)} of the {MIN_FOR_P95} questions needed"


def _gap(rows: Rows, field: str, what: str) -> str:
    missing = sum(getattr(r, field) is None for r in rows.values())
    return f"{what} was recorded for {missing} of {len(rows)} questions" if missing else ""


def _within(before: float, after: float, times: float) -> bool:
    return after <= before * times * (1 + 1e-9)  # float noise is not a regression


def _more(limit: float) -> str:
    return f"No more than {limit:g} more" if limit else "None more"


def _shown(value: float | None, unit: str) -> float | None:
    if value is None:
        return None
    return round(value, {"questions": 0, "usd": 6, "ms": 1}[unit])


def _change(before: float, after: float, unit: str) -> str:
    if unit != "questions":
        return f"{after / before:.2f} times the baseline." if before else "The baseline is zero."
    diff = after - before
    if not diff:
        return "The same number."
    return f"{abs(diff):g} {'more' if diff > 0 else 'fewer'} than the baseline."
