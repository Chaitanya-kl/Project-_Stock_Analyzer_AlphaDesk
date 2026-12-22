from app.config import Settings


def test_defaults():
    s = Settings(_env_file=None)
    assert s.trading_mode_default == "paper"
    assert s.llm_provider is None


def test_secrets_never_appear_in_repr():
    s = Settings(_env_file=None, anthropic_api_key="super-secret-value")
    assert "super-secret-value" not in repr(s)
    assert "super-secret-value" not in str(s)
