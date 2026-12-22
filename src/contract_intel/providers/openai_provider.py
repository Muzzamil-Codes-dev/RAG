"""OpenAI Chat Completions provider with strict JSON-schema structured output.

Strict mode makes the API constrain decoding to the schema, so the runtime enum of
evidence clause IDs is enforced by the server, not only checked afterwards. Chat
Completions (not the Responses API) is used because it accepts `seed` and returns
`system_fingerprint`, which together are OpenAI's best-effort reproducibility controls;
identical outputs are still not guaranteed. Sampling settings come from config and are
only sent when set: reasoning models reject temperature other than the default, so the
grader config leaves it out and sets reasoning_effort instead.
"""

from __future__ import annotations

import json
import time
from functools import cached_property
from typing import Any, cast

import openai
from openai.types.chat import ChatCompletionMessageParam
from openai.types.shared_params import ResponseFormatJSONSchema

from contract_intel.providers.base import ProviderError, ProviderTimeout, StructuredResult, Usage


class OpenAIProvider:
    def __init__(
        self,
        model: str,
        price_in_per_mtok: float,
        price_out_per_mtok: float,
        temperature: float | None = None,
        seed: int | None = None,
        reasoning_effort: str | None = None,
        timeout_s: float = 120.0,
    ) -> None:
        self.model = model
        self.temperature = temperature
        self.seed = seed
        self.reasoning_effort = reasoning_effort
        self._price = (price_in_per_mtok, price_out_per_mtok)
        self._timeout_s = timeout_s

    @cached_property
    def _client(self) -> openai.OpenAI:
        """Built on first use, so contracts can be browsed without an API key."""
        return openai.OpenAI(timeout=self._timeout_s, max_retries=3)

    def _sampling(self) -> dict[str, Any]:
        params = {
            "temperature": self.temperature,
            "seed": self.seed,
            "reasoning_effort": self.reasoning_effort,
        }
        return {k: v for k, v in params.items() if v is not None}

    def generate_structured(
        self, system: str, prompt: str, schema: dict[str, Any], max_tokens: int = 4000
    ) -> StructuredResult:
        response_format = cast(
            ResponseFormatJSONSchema,
            {
                "type": "json_schema",
                "json_schema": {"name": "answer", "strict": True, "schema": schema},
            },
        )
        messages: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ]
        start = time.perf_counter()
        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=messages,
                response_format=response_format,
                max_completion_tokens=max_tokens,
                **self._sampling(),
            )
        except openai.APITimeoutError as err:
            raise ProviderTimeout(type(err).__name__) from err
        except openai.OpenAIError as err:
            raise ProviderError(type(err).__name__) from err
        latency = (time.perf_counter() - start) * 1000
        choice = response.choices[0]
        text = choice.message.content or ""
        refused = choice.message.refusal is not None
        stop_reason = "refusal" if refused else str(choice.finish_reason)
        data: dict[str, Any] | None = None
        if stop_reason == "stop":
            try:
                parsed = json.loads(text)
                data = parsed if isinstance(parsed, dict) else None
            except json.JSONDecodeError:
                data = None
        u = response.usage
        tokens_in = u.prompt_tokens if u else 0
        tokens_out = u.completion_tokens if u else 0
        details = u.completion_tokens_details if u else None
        cost = (tokens_in * self._price[0] + tokens_out * self._price[1]) / 1_000_000
        return StructuredResult(
            data=data,
            raw_text=text if not refused else str(choice.message.refusal),
            usage=Usage(
                input_tokens=tokens_in,
                output_tokens=tokens_out,
                cost_usd=cost,
                latency_ms=latency,
                model=response.model,
                stop_reason=stop_reason,
                request_id=getattr(response, "_request_id", None),
                extra={
                    "system_fingerprint": response.system_fingerprint,
                    "reasoning_tokens": details.reasoning_tokens if details else None,
                },
            ),
        )
