from app.agents.schemas import TechnicalOutput
from app.agents.technical import TechnicalAnalystAgent
from app.data.models import OHLCVBar
from tests.fake_llm import FakeLLMProvider


def _bars(closes):
    return [
        OHLCVBar(date=f"2026-{(i // 28) % 12 + 1:02d}-{(i % 28) + 1:02d}", open=c, high=c * 1.01, low=c * 0.99, close=c, volume=10000)
        for i, c in enumerate(closes)
    ]


def test_technical_agent_uses_computed_summary():
    canned = TechnicalOutput(
        commentary="Healthy uptrend, RSI neutral.",
        entry_low=99.0,
        entry_high=101.0,
        stop_loss=95.0,
        key_levels=["Support near 95", "Resistance near 52w high"],
    )
    fake_llm = FakeLLMProvider(canned)
    agent = TechnicalAnalystAgent(fake_llm)

    bars = _bars([100 + i * 0.4 for i in range(260)])
    result = agent.analyze("TCS", bars)

    assert result.entry_low == 99.0
    assert "trend_state" in fake_llm.last_user_prompt


def test_technical_agent_handles_insufficient_data():
    canned = TechnicalOutput(
        commentary="Not enough data to assess.",
        entry_low=0.0,
        entry_high=0.0,
        stop_loss=0.0,
        key_levels=[],
    )
    fake_llm = FakeLLMProvider(canned)
    agent = TechnicalAnalystAgent(fake_llm)

    result = agent.analyze("NEWCO", _bars([100, 101]))

    assert "insufficient_data" in fake_llm.last_user_prompt
