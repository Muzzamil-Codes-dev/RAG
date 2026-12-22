"""One structured JSON log record per /ask request.

Logged: request ID, route, contract IDs, evidence chunk IDs with ranks and scores,
validation failure categories, retry, outcome, whether it was a saved answer, tokens, cost,
latency per node, versions.
Never logged: clause text, prompts, model outputs, quotes, or the question (CLAUDE.md
"Logging"). A rejected portfolio template (fits, field, operator, value, reasons) is logged
for diagnosis; its value is the short comparison term the mapper chose, not the question.
Validation failures are reduced to their category (the text before the first ": "),
because the full messages quote clause and answer text.
"""

from __future__ import annotations

import json
import logging
import traceback
from collections.abc import Mapping, Sequence
from typing import Any

log = logging.getLogger("contract_intel.request")


class JsonLines(logging.Formatter):
    """One JSON object per line. An exception is logged as its type and where it was raised,
    never its message, which can quote contract text or a request."""

    def format(self, record: logging.LogRecord) -> str:
        if record.name == log.name:
            return record.getMessage()  # already JSON
        line: dict[str, Any] = {
            "event": "log",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info and record.exc_info[1]:
            err = record.exc_info[1]
            line["error"] = type(err).__name__
            line["at"] = [
                f"{f.filename}:{f.lineno}" for f in traceback.extract_tb(err.__traceback__)[-3:]
            ]
        return json.dumps(line)


def configure_logging() -> None:
    """Send this package's log to stderr. Uvicorn sets up only its own loggers."""
    package = logging.getLogger("contract_intel")
    if not any(isinstance(h.formatter, JsonLines) for h in package.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(JsonLines())
        package.addHandler(handler)
    package.setLevel(logging.INFO)


def failure_category(message: str) -> str:
    """'quote not in C001:5 (claim 1): ...' -> 'quote not in C001:5 (claim 1)'."""
    return message.split(": ", 1)[0].strip()


def categories(failures: Sequence[str]) -> list[str]:
    return [failure_category(f) for f in failures]


def request_record(
    request_id: str,
    state: Mapping[str, Any],
    validation: Mapping[str, Any],
    abstained: bool,
    latency_ms: float,
    versions: Mapping[str, Any],
    cached: bool = False,
) -> dict[str, Any]:
    attempts = state.get("attempts") or []
    usage = [a.get("usage") or {} for a in attempts]
    portfolio = state.get("portfolio")
    template = (portfolio or {}).get("template") or {}
    return {
        "event": "ask",
        "request_id": request_id,
        "route": state.get("route"),
        "contract_ids": list(state.get("contract_ids") or []),
        "evidence": [
            {k: e[k] for k in ("label", "contract_id", "chunk_id", "rank", "score")}
            for e in state.get("evidence") or []
        ],
        "evidence_clause_ids": list(state.get("evidence_clause_ids") or []),
        "validation": dict(validation),
        "retry_used": bool(state.get("retried")),
        "outcome": (state.get("final") or {}).get("status"),
        "abstained": abstained,
        "cached": cached,
        "portfolio": (
            {
                "field": template.get("field"),
                "operator": template.get("operator"),
                "matches": len(portfolio.get("rows") or []),
                "rejected_template": portfolio.get("rejected_template"),
            }
            if portfolio is not None
            else None
        ),
        "tokens_in": sum(int(u.get("input_tokens") or 0) for u in usage),
        "tokens_out": sum(int(u.get("output_tokens") or 0) for u in usage),
        "cost_usd": round(float(state.get("cost_usd") or 0.0), 6),
        "mode": state.get("mode"),
        "path": (state.get("verification") or {}).get("path"),
        "node_latency_ms": dict(state.get("node_latency_ms") or {}),
        "latency_ms": latency_ms,
        "versions": {
            k: versions.get(k)
            for k in (
                "git_sha",
                "git_dirty",
                "config_hash",
                "agent_config_hash",
                "index_version",
                "parser_version",
            )
        }
        | {"models": versions.get("models")},
    }


def log_request(record: Mapping[str, Any]) -> None:
    log.info(json.dumps(record, sort_keys=True, default=str))
