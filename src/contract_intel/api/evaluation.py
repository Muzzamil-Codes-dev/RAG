"""GET /evaluation: the recorded results, read from the run files so they cannot drift."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter

router = APIRouter()
RESULTS = Path("evaluation/results")
BASELINE_RUN, AGENT_RUN = "G0.2_dev", "A1_dev"


def _read(run: str, name: str) -> dict[str, Any] | None:
    path = RESULTS / run / name
    if not path.exists():
        return None
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


@router.get("/evaluation")
def evaluation() -> dict[str, Any]:
    metrics = _read(BASELINE_RUN, "metrics.json")
    return {
        "baseline": metrics and {"run": BASELINE_RUN, **_headline(metrics)},
        "agent": _read(AGENT_RUN, "comparison.json"),
    }


def _headline(m: dict[str, Any]) -> dict[str, Any]:
    overall = m["overall"]
    return {
        "questions": overall["n"],
        "grades": overall["grades"],
        "citation_precision": overall["citation_precision"],
        "citation_recall": overall["citation_recall"],
        "cost_usd": overall["cost_usd"],
        "latency_ms_mean": overall["latency_ms_mean"],
        "abstention": m["abstention"],
    }
