import json
from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from app.llm.openrouter_provider import LLMGenerationError, OpenRouterProvider


class Dummy(BaseModel):
    foo: str
    count: int


def _fake_response(content: str):
    message = SimpleNamespace(content=content)
    choice = SimpleNamespace(message=message)
    return SimpleNamespace(choices=[choice])


class FakeCompletions:
    def __init__(self, responses: list[str]):
        self._responses = list(responses)
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        content = self._responses.pop(0)
        return _fake_response(content)


class FakeChat:
    def __init__(self, responses):
        self.completions = FakeCompletions(responses)


class FakeClient:
    def __init__(self, responses):
        self.chat = FakeChat(responses)


def _provider_with_responses(responses: list[str]) -> OpenRouterProvider:
    provider = OpenRouterProvider(api_key="fake-key", model="test/model")
    provider._client = FakeClient(responses)
    return provider


def test_generate_structured_success_first_try():
    provider = _provider_with_responses([json.dumps({"foo": "bar", "count": 3})])
    result = provider.generate_structured("system", "user", Dummy)
    assert result.foo == "bar"
    assert result.count == 3


def test_generate_structured_repairs_after_invalid_json():
    responses = [
        "not valid json at all",
        json.dumps({"foo": "fixed", "count": 1}),
    ]
    provider = _provider_with_responses(responses)
    result = provider.generate_structured("system", "user", Dummy)
    assert result.foo == "fixed"
    assert provider._client.chat.completions.calls == 2


def test_generate_structured_raises_after_two_failures():
    responses = ["still not json", "also not json"]
    provider = _provider_with_responses(responses)
    with pytest.raises(LLMGenerationError):
        provider.generate_structured("system", "user", Dummy)


def test_missing_api_key_raises():
    with pytest.raises(ValueError):
        OpenRouterProvider(api_key="", model="test/model")
