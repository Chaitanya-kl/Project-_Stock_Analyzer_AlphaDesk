import json
from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from app.llm.gemini_provider import GEMINI_BASE_URL, GeminiProvider
from app.llm.openai_compatible import LLMGenerationError


class Dummy(BaseModel):
    foo: str


def _fake_response(content: str):
    message = SimpleNamespace(content=content)
    choice = SimpleNamespace(message=message)
    return SimpleNamespace(choices=[choice])


class FakeCompletions:
    def __init__(self, responses: list[str]):
        self._responses = list(responses)

    def create(self, **kwargs):
        return _fake_response(self._responses.pop(0))


class FakeClient:
    def __init__(self, responses):
        self.chat = SimpleNamespace(completions=FakeCompletions(responses))


def test_missing_api_key_raises():
    with pytest.raises(ValueError):
        GeminiProvider(api_key="", model="gemini-flash-lite-latest")


def test_points_at_gemini_base_url():
    provider = GeminiProvider(api_key="fake-key", model="gemini-flash-lite-latest")
    assert str(provider._client.base_url).rstrip("/") == GEMINI_BASE_URL


def test_generate_structured_success():
    provider = GeminiProvider(api_key="fake-key", model="gemini-flash-lite-latest")
    provider._client = FakeClient([json.dumps({"foo": "bar"})])
    result = provider.generate_structured("system", "user", Dummy)
    assert result.foo == "bar"


def test_generate_structured_raises_after_two_failures():
    provider = GeminiProvider(api_key="fake-key", model="gemini-flash-lite-latest")
    provider._client = FakeClient(["not json", "still not json"])
    with pytest.raises(LLMGenerationError):
        provider.generate_structured("system", "user", Dummy)
