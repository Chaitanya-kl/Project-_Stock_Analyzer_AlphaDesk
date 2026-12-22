"""Shared fake LLM provider for agent unit tests -- no network, no cost, fully
deterministic. Each agent test configures what structured object to hand back."""

from typing import Type, TypeVar

from pydantic import BaseModel

from app.llm.base import LLMProvider

T = TypeVar("T", bound=BaseModel)


class FakeLLMProvider(LLMProvider):
    name = "fake"

    def __init__(self, canned_response: BaseModel):
        self.canned_response = canned_response
        self.last_system_prompt: str | None = None
        self.last_user_prompt: str | None = None

    def generate_structured(self, system_prompt: str, user_prompt: str, response_model: Type[T]) -> T:
        self.last_system_prompt = system_prompt
        self.last_user_prompt = user_prompt
        assert isinstance(self.canned_response, response_model)
        return self.canned_response


class ScriptedLLMProvider(LLMProvider):
    """Returns a different canned response per schema type -- needed for orchestrator
    tests where multiple agents (each with their own output schema) call the same
    LLMProvider instance in one run."""

    name = "scripted-fake"

    def __init__(self, responses_by_schema: dict[type, BaseModel]):
        self._responses = responses_by_schema
        self.calls: list[tuple[str, str, type]] = []

    def generate_structured(self, system_prompt: str, user_prompt: str, response_model: Type[T]) -> T:
        self.calls.append((system_prompt, user_prompt, response_model))
        if response_model not in self._responses:
            raise AssertionError(f"ScriptedLLMProvider has no canned response for {response_model}")
        return self._responses[response_model]
