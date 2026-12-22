"""Stored model outputs in place of the paid model, for offline checks and paired runs."""

from __future__ import annotations

import json
from typing import Any

from contract_intel.providers.base import StructuredResult, Usage


class Replay:
    """Returns the stored attempt outputs of the current question, in order."""

    model = "replay"

    def __init__(self) -> None:
        self.queue: list[tuple[dict[str, Any] | None, str]] = []

    def load(self, row: dict[str, Any]) -> None:
        self.queue = list(zip(row["attempt_outputs"], row["stop_reasons"], strict=True))

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult:
        data, stop = self.queue.pop(0)
        return StructuredResult(data, json.dumps(data), Usage(0, 0, 0.0, 0.0, "replay", stop))
