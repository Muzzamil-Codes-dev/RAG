"""Deterministic routing from the request: never an LLM (CLAUDE.md "Query routing")."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

Route = Literal["single", "comparison", "portfolio"]


def route_for(contract_ids: Sequence[str]) -> Route:
    """1 contract = single, 2 = comparison, 0 = portfolio. More than 2 is rejected."""
    n = len(contract_ids)
    if n == 0:
        return "portfolio"
    if n == 1:
        return "single"
    if n == 2:
        if contract_ids[0] == contract_ids[1]:
            raise ValueError("a comparison needs two different contracts")
        return "comparison"
    raise ValueError(f"a request names 0, 1 or 2 contracts, not {n}")
