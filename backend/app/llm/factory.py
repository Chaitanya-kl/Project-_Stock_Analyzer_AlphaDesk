from app.config import get_settings
from app.llm.base import LLMProvider


def get_llm_provider() -> LLMProvider:
    """Resolve the active LLMProvider from env. Raises a clear, actionable error
    rather than silently defaulting to any particular vendor."""

    settings = get_settings()
    provider = settings.llm_provider

    if not provider:
        raise RuntimeError("LLM_PROVIDER is not set in .env. Choose one of: anthropic, gemini, openai, openrouter, nvidia.")

    provider = provider.lower()

    if provider == "anthropic":
        from app.llm.anthropic_provider import AnthropicProvider

        if not settings.anthropic_api_key:
            raise RuntimeError("LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is missing in .env")
        return AnthropicProvider(api_key=settings.anthropic_api_key)

    if provider == "gemini":
        from app.llm.gemini_provider import GeminiProvider

        if not settings.gemini_api_key:
            raise RuntimeError("LLM_PROVIDER=gemini but GEMINI_API_KEY is missing in .env")
        return GeminiProvider(api_key=settings.gemini_api_key, model=settings.gemini_model)

    if provider == "openai":
        from app.llm.openai_provider import OpenAIProvider

        if not settings.openai_api_key:
            raise RuntimeError("LLM_PROVIDER=openai but OPENAI_API_KEY is missing in .env")
        return OpenAIProvider(api_key=settings.openai_api_key)

    if provider == "openrouter":
        from app.llm.openrouter_provider import OpenRouterProvider

        if not settings.openrouter_api_key:
            raise RuntimeError("LLM_PROVIDER=openrouter but OPENROUTER_API_KEY is missing in .env")
        return OpenRouterProvider(api_key=settings.openrouter_api_key, model=settings.openrouter_model)

    if provider == "nvidia":
        from app.llm.nvidia_provider import NVIDIAProvider

        if not settings.nvidia_api_key:
            raise RuntimeError("LLM_PROVIDER=nvidia but NVIDIA_API_KEY is missing in .env")
        return NVIDIAProvider(api_key=settings.nvidia_api_key, model=settings.nvidia_model)

    raise RuntimeError(f"Unknown LLM_PROVIDER '{provider}'. Choose one of: anthropic, gemini, openai, openrouter, nvidia.")
