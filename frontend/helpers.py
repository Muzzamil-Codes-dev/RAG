"""Pure helpers for the demo UI. No contract_intel imports: the demo only talks to the API."""

from __future__ import annotations

import csv
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Literal

MODES = {"single": "Single contract", "compare": "Compare two", "portfolio": "Portfolio"}
CONTRACT_COUNT = {"single": 1, "compare": 2, "portfolio": 0}
BadgeColor = Literal["red", "orange", "yellow", "blue", "green", "violet", "gray"]
BADGES: dict[str, tuple[str, BadgeColor]] = {
    "answered": ("Answered", "green"),
    "partially_answered": ("Partially answered", "orange"),
    "insufficient_evidence": ("Insufficient evidence", "red"),
    "conflicting_evidence": ("Conflicting evidence", "violet"),
}


def dev_contracts(manifest: Path) -> list[tuple[str, str]]:
    """(contract ID, title) for the dev contracts only; hold-outs are never listed."""
    with manifest.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return [
        (r["contract_id"], (r.get("title") or "").strip())
        for r in rows
        if (r.get("holdout") or "").strip().lower() != "yes"
    ]


def load_examples(path: Path) -> dict[str, list[dict[str, Any]]]:
    examples: dict[str, list[dict[str, Any]]] = json.loads(path.read_text(encoding="utf-8"))[
        "examples"
    ]
    return examples


def build_payload(mode: str, question: str, contract_ids: Sequence[str]) -> dict[str, Any]:
    """The POST /ask body, checked before any call."""
    q = question.strip()
    if not q:
        raise ValueError("enter a question")
    ids = list(contract_ids)
    if len(ids) != CONTRACT_COUNT[mode]:
        raise ValueError(f"{MODES[mode]} needs {CONTRACT_COUNT[mode]} contract(s)")
    if len(set(ids)) != len(ids):
        raise ValueError("choose two different contracts")
    return {"question": q, "contract_ids": ids}


def status_badge(status: str) -> tuple[str, BadgeColor]:
    return BADGES.get(status, (status, "gray"))


def citation_rows(response: Mapping[str, Any]) -> list[dict[str, str]]:
    headings = response.get("clause_headings") or {}
    return [
        {
            "clause_id": c["clause_id"],
            "heading": headings.get(c["clause_id"], ""),
            "quote": c["quote"],
        }
        for claim in response.get("claims") or []
        for c in claim["citations"]
    ]


def closest_rows(response: Mapping[str, Any]) -> list[dict[str, str]]:
    headings = response.get("clause_headings") or {}
    return [
        {"clause_id": cid, "heading": headings.get(cid, "")}
        for cid in response.get("closest_clauses") or []
    ]


def portfolio_rows(response: Mapping[str, Any]) -> list[dict[str, str]]:
    portfolio = response.get("portfolio") or {}
    return [
        {
            "contract": r["contract_id"],
            "value": r["value"],
            "clause": r["clause_id"],
            "quote": r["quote"],
        }
        for r in portfolio.get("rows") or []
    ]


def short_index(version: str) -> str:
    """'parser-2.1.0-97c83a58...' -> 'parser-2.1.0-97c83a58' (prefix plus 8 hash chars)."""
    prefix, _, digest = version.rpartition("-")
    return f"{prefix}-{digest[:8]}" if prefix else version[:8]


def footer_text(response: Mapping[str, Any]) -> str:
    v = response.get("versions") or {}
    models = v.get("models") or {}
    index = short_index(str(v.get("index_version", "")))
    return (
        f"{response.get('latency_ms', 0):.0f} ms | route {response.get('route')} | "
        f"retry {'yes' if response.get('retry_used') else 'no'} | "
        f"generator {models.get('generator')} | embedding {models.get('embedding')} | "
        f"index {index} | git {str(v.get('git_sha', ''))[:7]}"
    )
