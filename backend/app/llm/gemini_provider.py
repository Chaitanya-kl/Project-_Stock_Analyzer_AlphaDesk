"""Gemini LLM provider, via Google's own OpenAI-compatible endpoint
(generativelanguage.googleapis.com/v1beta/openai/) -- confirmed working with a
plain Bearer API key, so this reuses the same shared structured-output strategy as
OpenRouter/NVIDIA rather than a separate google-genai SDK integration.

Model choice note: as of this writing, a free-tier Gemini key hits a quota wall on
`gemini-pro-latest` quickly; `gemini-flash-lite-latest` is the default for that
reason as much as cost -- swap via GEMINI_MODEL once you're on a paid tier if you
want Pro-level reasoning for the judgment-heavy agents.
"""

from __future__ import annotations

from app.llm.openai_compatible import LLMGenerationError, OpenAICompatibleProvider

__all__ = ["GeminiProvider", "LLMGenerationError"]

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"


class GeminiProvider(OpenAICompatibleProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str):
        super().__init__(
            api_key=api_key,
            model=model,
            base_url=GEMINI_BASE_URL,
            key_env_var="GEMINI_API_KEY",
        )
