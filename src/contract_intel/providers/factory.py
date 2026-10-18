"""Build an LLM provider from a config block (shared by the eval scripts and the server)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from contract_intel.providers.base import LLMProvider


def provider_from_config(c: Mapping[str, Any]) -> LLMProvider:
    if c["provider"] == "anthropic":
        from contract_intel.providers.anthropic_provider import AnthropicProvider

        return AnthropicProvider(
            c["model"], c["effort"], c["thinking"], c["price_in_per_mtok"], c["price_out_per_mtok"]
        )
    if c["provider"] == "openai":
        from contract_intel.providers.openai_provider import OpenAIProvider

        return OpenAIProvider(
            c["model"],
            c["price_in_per_mtok"],
            c["price_out_per_mtok"],
            temperature=c.get("temperature"),
            seed=c.get("seed"),
            reasoning_effort=c.get("reasoning_effort"),
        )
    raise ValueError(f"unknown provider {c['provider']!r}")
