from typing import Type, TypeVar

from pydantic import BaseModel

from app.llm.base import LLMProvider

T = TypeVar("T", bound=BaseModel)


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, api_key: str, model: str = "claude-sonnet-5"):
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is required to use the anthropic provider")
        self.api_key = api_key
        self.model = model

    def generate_structured(self, system_prompt: str, user_prompt: str, response_model: Type[T]) -> T:
        raise NotImplementedError(
            "AnthropicProvider.generate_structured is implemented in Phase 4 (agents). "
            "Phase 1 only establishes the provider interface."
        )
