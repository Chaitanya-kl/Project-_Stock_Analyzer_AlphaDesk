import pytest

from app.config import Settings
from app.llm.factory import get_llm_provider
import app.llm.factory as factory_module


def _patch_settings(monkeypatch, **overrides):
    settings = Settings(_env_file=None, **overrides)
    monkeypatch.setattr(factory_module, "get_settings", lambda: settings)
    return settings


def test_raises_when_provider_unset(monkeypatch):
    _patch_settings(monkeypatch)
    with pytest.raises(RuntimeError, match="LLM_PROVIDER is not set"):
        get_llm_provider()


def test_raises_when_unknown_provider(monkeypatch):
    _patch_settings(monkeypatch, llm_provider="made-up-vendor")
    with pytest.raises(RuntimeError, match="Unknown LLM_PROVIDER"):
        get_llm_provider()


@pytest.mark.parametrize(
    "provider,key_field,key_env_name",
    [
        ("anthropic", "anthropic_api_key", "ANTHROPIC_API_KEY"),
        ("gemini", "gemini_api_key", "GEMINI_API_KEY"),
        ("openai", "openai_api_key", "OPENAI_API_KEY"),
        ("openrouter", "openrouter_api_key", "OPENROUTER_API_KEY"),
        ("nvidia", "nvidia_api_key", "NVIDIA_API_KEY"),
    ],
)
def test_raises_clear_error_when_key_missing(monkeypatch, provider, key_field, key_env_name):
    _patch_settings(monkeypatch, llm_provider=provider)
    with pytest.raises(RuntimeError, match=key_env_name):
        get_llm_provider()


@pytest.mark.parametrize(
    "provider,key_field,expected_type_name",
    [
        ("anthropic", "anthropic_api_key", "AnthropicProvider"),
        ("gemini", "gemini_api_key", "GeminiProvider"),
        ("openai", "openai_api_key", "OpenAIProvider"),
        ("openrouter", "openrouter_api_key", "OpenRouterProvider"),
        ("nvidia", "nvidia_api_key", "NVIDIAProvider"),
    ],
)
def test_resolves_correct_provider_when_key_present(monkeypatch, provider, key_field, expected_type_name):
    _patch_settings(monkeypatch, llm_provider=provider, **{key_field: "fake-key"})
    resolved = get_llm_provider()
    assert type(resolved).__name__ == expected_type_name


def test_provider_selection_is_case_insensitive(monkeypatch):
    _patch_settings(monkeypatch, llm_provider="OpenRouter", openrouter_api_key="fake-key")
    resolved = get_llm_provider()
    assert type(resolved).__name__ == "OpenRouterProvider"
