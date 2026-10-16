"""LLM provider interface. Generation code depends only on this, so the provider can be
swapped (Anthropic API now, Bedrock later) without touching the pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: float
    model: str
    stop_reason: str
    request_id: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class StructuredResult:
    data: dict[str, Any] | None  # None when the model returned no parseable object
    raw_text: str
    usage: Usage


class LLMProvider(Protocol):
    model: str

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult: ...
