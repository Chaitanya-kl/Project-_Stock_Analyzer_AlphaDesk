from abc import ABC, abstractmethod
from typing import Type, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMProvider(ABC):
    """Common interface every LLM backend (Anthropic, Gemini, OpenAI, ...) must implement.

    Agents call generate_structured() and never talk to a vendor SDK directly, so
    switching LLM_PROVIDER in .env never touches agent code.
    """

    name: str

    @abstractmethod
    def generate_structured(self, system_prompt: str, user_prompt: str, response_model: Type[T]) -> T:
        raise NotImplementedError
