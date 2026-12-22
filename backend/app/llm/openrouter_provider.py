"""OpenRouter LLM provider. OpenRouter exposes an OpenAI-compatible endpoint that
proxies to many underlying models (Claude, Gemini, GPT, Llama, ...), so a single
API key and the openai SDK cover all of them -- the active model is just a config
string (OPENROUTER_MODEL), swappable without code changes. See
app.llm.openai_compatible for the shared structured-output strategy.
"""

from __future__ import annotations

from app.llm.openai_compatible import LLMGenerationError, OpenAICompatibleProvider

__all__ = ["OpenRouterProvider", "LLMGenerationError"]

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterProvider(OpenAICompatibleProvider):
    name = "openrouter"

    def __init__(self, api_key: str, model: str):
        super().__init__(
            api_key=api_key,
            model=model,
            base_url=OPENROUTER_BASE_URL,
            key_env_var="OPENROUTER_API_KEY",
            default_headers={
                "HTTP-Referer": "https://github.com/alphadesk",
                "X-Title": "AlphaDesk",
            },
        )
