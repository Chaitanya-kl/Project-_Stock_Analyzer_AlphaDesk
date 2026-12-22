from app.agents.fundamental import FundamentalAnalystAgent
from app.agents.schemas import FundamentalOutput
from app.data.models import StockFundamentals, StockSnapshot
from tests.fake_llm import FakeLLMProvider


def _snapshot(fundamentals=None) -> StockSnapshot:
    return StockSnapshot(
        symbol="TCS",
        yf_symbol="TCS.NS",
        name="Tata Consultancy Services",
        industry="IT",
        market_cap=7_500_000_000_000.0,
        fundamentals=fundamentals,
        fetched_at="2026-01-01T00:00:00Z",
    )


def test_fundamental_agent_passes_real_data_in_prompt():
    canned = FundamentalOutput(
        quality_score=0.8,
        growth_durability="Steady compounder.",
        valuation_view="Slightly rich vs history.",
        red_flags=[],
        summary="High quality, fairly valued.",
    )
    fake_llm = FakeLLMProvider(canned)
    agent = FundamentalAnalystAgent(fake_llm)

    fundamentals = StockFundamentals(trailing_pe=21.1, debt_to_equity=10.0, return_on_equity=0.35)
    result = agent.analyze(_snapshot(fundamentals))

    assert result.quality_score == 0.8
    assert "21.1" in fake_llm.last_user_prompt


def test_fundamental_agent_flags_unavailable_data_in_prompt():
    canned = FundamentalOutput(
        quality_score=0.2,
        growth_durability="Unknown.",
        valuation_view="Unknown.",
        red_flags=["fundamentals unavailable"],
        summary="Cannot assess without data.",
        confidence_note="fundamentals unavailable",
    )
    fake_llm = FakeLLMProvider(canned)
    agent = FundamentalAnalystAgent(fake_llm)

    result = agent.analyze(_snapshot(None))

    assert "UNAVAILABLE" in fake_llm.last_user_prompt
    assert result.quality_score <= 0.3
