"""Both LLM providers with the SDK client mocked (no network)."""

from types import SimpleNamespace
from typing import Any

import anthropic
import httpx
import openai
import pytest

from contract_intel.generation.schema import answer_json_schema
from contract_intel.providers.anthropic_provider import AnthropicProvider
from contract_intel.providers.base import ProviderError, ProviderTimeout
from contract_intel.providers.openai_provider import OpenAIProvider

SCHEMA = answer_json_schema(["C001:5", "C001:9"])
ANSWER = '{"status": "answered", "answer": "x", "claims": [], "missing_information": ""}'


@pytest.fixture(autouse=True)
def fake_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")


class Recorder:
    def __init__(self, response: Any) -> None:
        self.response = response
        self.kwargs: dict[str, Any] = {}

    def create(self, **kwargs: Any) -> Any:
        self.kwargs = kwargs
        return self.response


# OpenAI


def openai_response(
    content: str | None = ANSWER, finish: str = "stop", refusal: str | None = None
) -> Any:
    message = SimpleNamespace(content=content, refusal=refusal)
    usage = SimpleNamespace(
        prompt_tokens=1000,
        completion_tokens=200,
        completion_tokens_details=SimpleNamespace(reasoning_tokens=0),
    )
    return SimpleNamespace(
        choices=[SimpleNamespace(message=message, finish_reason=finish)],
        usage=usage,
        model="gpt-4.1-2025-04-14",
        system_fingerprint="fp_test",
    )


def openai_provider(response: Any, **kw: Any) -> tuple[OpenAIProvider, Recorder]:
    provider = OpenAIProvider("gpt-4.1-2025-04-14", 2.0, 8.0, **kw)
    rec = Recorder(response)
    provider._client = SimpleNamespace(chat=SimpleNamespace(completions=rec))  # type: ignore[assignment]
    return provider, rec


def test_openai_sends_strict_schema_and_pinned_sampling() -> None:
    p, rec = openai_provider(openai_response(), temperature=0, seed=7)
    p.generate_structured("sys", "q", SCHEMA, max_tokens=123)
    fmt = rec.kwargs["response_format"]
    assert fmt["type"] == "json_schema" and fmt["json_schema"]["strict"] is True
    assert fmt["json_schema"]["schema"] is SCHEMA
    assert rec.kwargs["temperature"] == 0 and rec.kwargs["seed"] == 7
    assert rec.kwargs["max_completion_tokens"] == 123
    assert rec.kwargs["messages"][0] == {"role": "system", "content": "sys"}
    assert "reasoning_effort" not in rec.kwargs


def test_openai_omits_unset_sampling_and_passes_reasoning_effort() -> None:
    p, rec = openai_provider(openai_response(), reasoning_effort="medium")
    p.generate_structured("sys", "q", SCHEMA)
    assert rec.kwargs["reasoning_effort"] == "medium"
    assert "temperature" not in rec.kwargs and "seed" not in rec.kwargs


def test_openai_parses_json_and_reports_usage_cost_and_fingerprint() -> None:
    p, _ = openai_provider(openai_response())
    out = p.generate_structured("sys", "q", SCHEMA)
    assert out.data is not None and out.data["status"] == "answered"
    u = out.usage
    assert (u.input_tokens, u.output_tokens, u.stop_reason) == (1000, 200, "stop")
    assert u.cost_usd == pytest.approx((1000 * 2.0 + 200 * 8.0) / 1e6)
    assert u.extra["system_fingerprint"] == "fp_test" and u.model == "gpt-4.1-2025-04-14"


@pytest.mark.parametrize(
    ("response", "stop"),
    [
        (openai_response(finish="length", content='{"status": "ans'), "length"),
        (openai_response(content=None, refusal="I can't help"), "refusal"),
        (openai_response(content="not json"), "stop"),
    ],
)
def test_openai_returns_no_data_on_truncation_refusal_or_bad_json(response: Any, stop: str) -> None:
    p, _ = openai_provider(response)
    out = p.generate_structured("sys", "q", SCHEMA)
    assert out.data is None and out.usage.stop_reason == stop


# Anthropic


def anthropic_response(text: str = ANSWER, stop: str = "end_turn") -> Any:
    return SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)],
        stop_reason=stop,
        usage=SimpleNamespace(input_tokens=1000, output_tokens=200),
        model="claude-sonnet-5-5",
    )


def anthropic_provider(response: Any) -> tuple[AnthropicProvider, Recorder]:
    provider = AnthropicProvider("claude-sonnet-5-5", "medium", {"type": "disabled"}, 2.0, 10.0)
    rec = Recorder(response)
    provider._client = SimpleNamespace(messages=rec)  # type: ignore[assignment]
    return provider, rec


def test_anthropic_sends_schema_effort_and_no_temperature() -> None:
    p, rec = anthropic_provider(anthropic_response())
    p.generate_structured("sys", "q", SCHEMA, max_tokens=123)
    assert rec.kwargs["output_config"] == {
        "effort": "medium",
        "format": {"type": "json_schema", "schema": SCHEMA},
    }
    assert rec.kwargs["system"] == "sys" and rec.kwargs["max_tokens"] == 123
    assert "temperature" not in rec.kwargs


def test_anthropic_parses_json_and_reports_usage_and_cost() -> None:
    p, _ = anthropic_provider(anthropic_response())
    out = p.generate_structured("sys", "q", SCHEMA)
    assert out.data is not None and out.data["status"] == "answered"
    assert out.usage.cost_usd == pytest.approx((1000 * 2.0 + 200 * 10.0) / 1e6)


@pytest.mark.parametrize(
    ("text", "stop"),
    [('{"status": "ans', "max_tokens"), ("", "refusal"), ("not json", "end_turn")],
)
def test_anthropic_returns_no_data_on_truncation_refusal_or_bad_json(text: str, stop: str) -> None:
    p, _ = anthropic_provider(anthropic_response(text, stop))
    out = p.generate_structured("sys", "q", SCHEMA)
    assert out.data is None and out.usage.stop_reason == stop


# Failures


REQUEST = httpx.Request("POST", "http://api.test")


def failing(kind: str, err: Exception) -> Any:
    def create(**_: Any) -> Any:
        raise err

    end = SimpleNamespace(create=create)
    provider: Any
    if kind == "openai":
        provider = OpenAIProvider("m", 2.0, 8.0)
        provider._client = SimpleNamespace(chat=SimpleNamespace(completions=end))
    else:
        provider = AnthropicProvider("m", "low", {"type": "disabled"}, 3.0, 15.0)
        provider._client = SimpleNamespace(messages=end)
    return provider


@pytest.mark.parametrize(("kind", "sdk"), [("openai", openai), ("anthropic", anthropic)])
def test_every_provider_reports_failure_the_same_way(kind: str, sdk: Any) -> None:
    down = sdk.APIConnectionError(message="quotes the prompt", request=REQUEST)
    with pytest.raises(ProviderError) as caught:
        failing(kind, down).generate_structured("s", "p", SCHEMA)
    assert str(caught.value) == "APIConnectionError"  # the kind only, never the message
    assert not isinstance(caught.value, ProviderTimeout)
    with pytest.raises(ProviderTimeout):
        failing(kind, sdk.APITimeoutError(request=REQUEST)).generate_structured("s", "p", SCHEMA)
