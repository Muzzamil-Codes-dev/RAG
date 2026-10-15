"""Reproducible index identity for the Phase 2 index builder.

Pass full parsed JSON records and resolved chunking/embedding configuration. Legacy
or mixed parses must be regenerated before building a single-version index.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def index_version(parsed: list[dict[str, Any]], config: dict[str, Any]) -> str:
    versions = {p.get("parser_version") for p in parsed}
    if not parsed or len(versions) != 1 or not all(versions):
        raise ValueError("a nonempty corpus with one explicit parser_version is required")
    version = next(iter(versions))
    records = sorted(parsed, key=lambda p: p["contract"]["contract_id"])
    payload = {"parser_version": version, "parsed_contracts": records, "config": config}
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()
    return f"parser-{version}-{digest}"
