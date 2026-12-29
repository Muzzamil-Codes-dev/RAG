"""GET /evaluation: the recorded results, read from the run files so they cannot drift.

GET /release-check: the saved result of scripts/release_check.py. A test recomputes it from the
run files, which are not in the Docker image.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from contract_intel.api.deps import get_account
from contract_intel.api.schemas import ReleaseCheck

router = APIRouter(dependencies=[Depends(get_account)])
RESULTS = Path("evaluation/results")
BASELINE_RUN, AGENT_RUN = "G0.2_dev", "A2_dev"
RELEASE_CHECK = RESULTS / "release_check.json"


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


@router.get("/release-check")
def release_check() -> ReleaseCheck:
    try:
        return ReleaseCheck.model_validate_json(RELEASE_CHECK.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise HTTPException(503, "The saved release check could not be read.") from err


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
