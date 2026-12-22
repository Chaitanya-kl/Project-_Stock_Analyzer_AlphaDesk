from app.agents.universe_screening import UniverseScreeningAgent
from app.data.models import OHLCVBar, StockSnapshot, Tier


def _snapshot(symbol: str, tier: Tier, closes: list[float]) -> StockSnapshot:
    bars = [
        OHLCVBar(date=f"2026-{(i // 28) % 12 + 1:02d}-{(i % 28) + 1:02d}", open=c, high=c * 1.01, low=c * 0.99, close=c, volume=10000)
        for i, c in enumerate(closes)
    ]
    return StockSnapshot(
        symbol=symbol,
        yf_symbol=f"{symbol}.NS",
        name=symbol,
        industry="Test",
        tier=tier,
        market_cap=1000.0,
        last_price=closes[-1],
        avg_daily_traded_value_20d=1_000_000.0,
        bars=bars,
        fetched_at="2026-01-01T00:00:00Z",
    )


def test_screen_ranks_by_momentum_within_tier():
    strong = _snapshot("STRONG", Tier.LARGE, [100 + i * 0.4 for i in range(260)])
    weak = _snapshot("WEAK", Tier.LARGE, [200 - i * 0.4 for i in range(260)])

    agent = UniverseScreeningAgent()
    results = agent.screen([strong, weak])

    large_result = results[Tier.LARGE]
    symbols_in_order = [s.symbol for s, _ in large_result.candidates]
    assert symbols_in_order[0] == "STRONG"
    assert large_result.total_considered == 2


def test_screen_respects_per_tier_shortlist_size():
    snapshots = [_snapshot(f"SMALL{i}", Tier.SMALL, [100 + i for i in range(260)]) for i in range(10)]
    agent = UniverseScreeningAgent()
    results = agent.screen(snapshots)

    assert len(results[Tier.SMALL].candidates) <= 6  # SHORTLIST_SIZE_PER_TIER[Tier.SMALL]


def test_reasoning_trail_is_human_readable():
    strong = _snapshot("STRONG", Tier.MID, [100 + i * 0.4 for i in range(260)])
    agent = UniverseScreeningAgent()
    results = agent.screen([strong])
    trail = results[Tier.MID].reasoning_trail()
    assert "STRONG" in trail
    assert "Mid" in trail
