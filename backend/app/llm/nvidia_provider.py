"""NVIDIA build.nvidia.com (NIM) LLM provider. OpenAI-compatible endpoint hosting
mostly open-weight models (Nemotron, Llama, Mistral, DeepSeek, ...) -- billed on
your own NVIDIA account rather than through OpenRouter. See
app.llm.openai_compatible for the shared structured-output strategy.

Model choice matters more here than with a frontier provider: build.nvidia.com's
catalog is mostly open-weight models, which can reason less deeply than Claude/GPT/
Gemini-class models on judgment-heavy tasks (the Fundamental Analyst and Devil's
Advocate agents especially). Verify/choose your model at https://build.nvidia.com.
"""

from __future__ import annotations

from app.llm.openai_compatible import LLMGenerationError, OpenAICompatibleProvider

__all__ = ["NVIDIAProvider", "LLMGenerationError"]

NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"


class NVIDIAProvider(OpenAICompatibleProvider):
    name = "nvidia"

    def __init__(self, api_key: str, model: str):
        super().__init__(
            api_key=api_key,
            model=model,
            base_url=NVIDIA_BASE_URL,
            key_env_var="NVIDIA_API_KEY",
        )
