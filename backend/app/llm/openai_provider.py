from typing import Type, TypeVar

from pydantic import BaseModel

from app.llm.base import LLMProvider

T = TypeVar("T", bound=BaseModel)


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, api_key: str, model: str = "gpt-5"):
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required to use the openai provider")
        self.api_key = api_key
        self.model = model

    def generate_structured(self, system_prompt: str, user_prompt: str, response_model: Type[T]) -> T:
        raise NotImplementedError(
            "OpenAIProvider.generate_structured is implemented in Phase 4 (agents). "
            "Phase 1 only establishes the provider interface."
        )
