from datetime import datetime, timezone

from app.agents.market_regime import MarketRegimeAgent
from app.agents.schemas import Aggressiveness, MarketRegimeOutput, Regime
from app.data.models import IndexSnapshot, OHLCVBar
from tests.fake_llm import FakeLLMProvider


def _snapshot(name: str, closes: list[float]) -> IndexSnapshot:
    bars = [OHLCVBar(date=f"2026-01-{i+1:02d}", open=c, high=c, low=c, close=c, volume=1000) for i, c in enumerate(closes)]
    return IndexSnapshot(
        name=name,
        yf_symbol="^TEST",
        last_close=closes[-1],
        change_pct=1.2,
        bars=bars,
        as_of=datetime.now(timezone.utc),
    )


def test_market_regime_agent_passes_computed_facts_and_returns_output():
    canned = MarketRegimeOutput(
        regime=Regime.BULLISH,
        small_cap_aggressiveness=Aggressiveness.MEDIUM,
        rationale="Broad uptrend with controlled volatility.",
        key_signals=["Nifty above 50/200 DMA", "VIX subdued"],
    )
    fake_llm = FakeLLMProvider(canned)
    agent = MarketRegimeAgent(fake_llm)

    snapshots = {
        "NIFTY50": _snapshot("NIFTY50", [100 + i * 0.3 for i in range(250)]),
        "INDIA_VIX": _snapshot("INDIA_VIX", [12] * 250),
    }

    result = agent.analyze(snapshots)

    assert result.regime == Regime.BULLISH
    assert "NIFTY50" in fake_llm.last_user_prompt
    assert fake_llm.last_system_prompt is not None


def test_market_regime_agent_surfaces_missing_indexes():
    canned = MarketRegimeOutput(
        regime=Regime.CAUTIOUS,
        small_cap_aggressiveness=Aggressiveness.LOW,
        rationale="Missing data lowers confidence.",
        key_signals=["VIX unavailable"],
    )
    fake_llm = FakeLLMProvider(canned)
    agent = MarketRegimeAgent(fake_llm)

    snapshots = {"NIFTY50": _snapshot("NIFTY50", [100] * 250), "INDIA_VIX": None}
    agent.analyze(snapshots)

    assert "INDIA_VIX" in fake_llm.last_user_prompt
