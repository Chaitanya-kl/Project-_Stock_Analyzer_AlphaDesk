import json
from types import SimpleNamespace

import httpx
import pytest
from openai import RateLimitError
from pydantic import BaseModel

from app.llm import openai_compatible as compat_module
from app.llm.openai_compatible import (
    MAX_RATE_LIMIT_RETRIES,
    LLMGenerationError,
    OpenAICompatibleProvider,
    _extract_retry_delay,
)


class Dummy(BaseModel):
    foo: str


def _rate_limit_error(message: str = "rate limited") -> RateLimitError:
    request = httpx.Request("POST", "https://example.com")
    response = httpx.Response(429, request=request, json={"error": {"message": message}})
    return RateLimitError(message, response=response, body={"error": {"message": message}})


def _fake_success(content: str):
    message = SimpleNamespace(content=content)
    choice = SimpleNamespace(message=message)
    return SimpleNamespace(choices=[choice])


class FlakyCompletions:
    """Raises RateLimitError N times, then succeeds."""

    def __init__(self, fail_times: int, final_content: str):
        self.fail_times = fail_times
        self.final_content = final_content
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise _rate_limit_error(f"retry in {self.calls}s")
        return _fake_success(self.final_content)


class AlwaysRateLimitedCompletions:
    def __init__(self):
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        raise _rate_limit_error("retry in 1s")


def _provider_with_completions(completions) -> OpenAICompatibleProvider:
    provider = OpenAICompatibleProvider.__new__(OpenAICompatibleProvider)
    provider.name = "test-provider"
    provider.model = "test/model"
    provider._client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    return provider


def test_extract_retry_delay_parses_gemini_style_message():
    err = _rate_limit_error("Please retry in 49.5s")
    assert _extract_retry_delay(err) == 49.5


def test_extract_retry_delay_parses_structured_retry_delay_field():
    err = _rate_limit_error("retryDelay': '33s")
    assert _extract_retry_delay(err) == 33.0


def test_extract_retry_delay_falls_back_when_unparseable():
    err = _rate_limit_error("no timing info here")
    assert _extract_retry_delay(err) > 0  # falls back to the default backoff


def test_retries_and_succeeds_after_transient_rate_limit(monkeypatch):
    monkeypatch.setattr(compat_module.time, "sleep", lambda s: None)
    completions = FlakyCompletions(fail_times=2, final_content=json.dumps({"foo": "bar"}))
    provider = _provider_with_completions(completions)

    result = provider.generate_structured("system", "user", Dummy)

    assert result.foo == "bar"
    assert completions.calls == 3  # 2 failures + 1 success


def test_gives_up_after_max_retries(monkeypatch):
    monkeypatch.setattr(compat_module.time, "sleep", lambda s: None)
    completions = AlwaysRateLimitedCompletions()
    provider = _provider_with_completions(completions)

    with pytest.raises(LLMGenerationError, match="stayed rate-limited"):
        provider.generate_structured("system", "user", Dummy)

    assert completions.calls == MAX_RATE_LIMIT_RETRIES + 1
