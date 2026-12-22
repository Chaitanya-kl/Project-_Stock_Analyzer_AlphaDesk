from app.core.disclaimer import get_disclaimer


def test_disclaimer_contains_required_phrases():
    text = get_disclaimer().lower()
    assert "not investment advice" in text
    assert "paper" in text
    assert "stop-loss" in text
