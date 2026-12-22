"""Anthropic Messages API provider with JSON-schema structured output.

Pinned settings come from config. Claude Sonnet 5.5 rejects non-default sampling
parameters, so there is no temperature: thinking is turned off with
{"type": "between_tools"} and effort is fixed, which is the closest available setting to
deterministic decoding (identical outputs are still not guaranteed). The server-side
refusal fallback is deliberately not enabled: an eval must grade one pinned model, so a
refusal is recorded as a refusal, not rerouted.
"""

from __future__ import annotations

import json
import time
from typing import Any, cast

import anthropic
from anthropic.types import MessageParam, OutputConfigParam, ThinkingConfigParam

from contract_intel.providers.base import ProviderError, ProviderTimeout, StructuredResult, Usage


class AnthropicProvider:
    def __init__(
        self,
        model: str,
        effort: str,
        thinking: ThinkingConfigParam,
        price_in_per_mtok: float,
        price_out_per_mtok: float,
        timeout_s: float = 120.0,
    ) -> None:
        self.model = model
        self.effort = effort
        self.thinking = thinking
        self._price = (price_in_per_mtok, price_out_per_mtok)
        self._client = anthropic.Anthropic(timeout=timeout_s, max_retries=3)

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult:
        output_config = cast(
            OutputConfigParam,
            {"effort": self.effort, "format": {"type": "json_schema", "schema": schema}},
        )
        messages: list[MessageParam] = [{"role": "user", "content": prompt}]
        start = time.perf_counter()
        try:
            response = self._client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                thinking=self.thinking,
                output_config=output_config,
                messages=messages,
            )
        except anthropic.APITimeoutError as err:
            raise ProviderTimeout(type(err).__name__) from err
        except anthropic.AnthropicError as err:
            raise ProviderError(type(err).__name__) from err
        latency = (time.perf_counter() - start) * 1000
        text = "".join(b.text for b in response.content if b.type == "text")
        data: dict[str, Any] | None = None
        if response.stop_reason not in ("refusal", "max_tokens"):
            try:
                parsed = json.loads(text)
                data = parsed if isinstance(parsed, dict) else None
            except json.JSONDecodeError:
                data = None
        u = response.usage
        cost = (u.input_tokens * self._price[0] + u.output_tokens * self._price[1]) / 1_000_000
        return StructuredResult(
            data=data,
            raw_text=text,
            usage=Usage(
                input_tokens=u.input_tokens,
                output_tokens=u.output_tokens,
                cost_usd=cost,
                latency_ms=latency,
                model=response.model,
                stop_reason=str(response.stop_reason),
                request_id=getattr(response, "_request_id", None),
            ),
        )
