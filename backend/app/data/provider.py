"""DataProvider facade: combines universe + price data into tiered, liquidity-filtered
stock snapshots, with an explicit data-freshness/quality signal for the UI and for
agents to factor into confidence.

Tier classification caveat (documented, not hidden): SEBI's actual Large/Mid/Small
classification is rebalanced twice yearly by AMFI across the full listed market. We
approximate it by ranking NIFTY 500 constituents by live market cap (top 100 = Large,
101-250 = Mid, 251+ = Small). This covers the overwhelming majority of investable,
liquid stocks but is a proxy, not the official list -- surfaced via DataFreshness.note.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from app.data.cache import cache_age_seconds
from app.data.models import DataFreshness, StockSnapshot, Tier
from app.data.price_provider import PriceProvider
from app.data.universe import NSEUniverseProvider

LARGE_CUTOFF = 100
MID_CUTOFF = 250

# Minimum 20-day average daily traded value (INR) per tier. Small-cap gets the
# strictest filter per spec ("especially in the Small tier"); adjustable later
# via Settings.
LIQUIDITY_THRESHOLDS = {
    Tier.LARGE: 5_00_00_000,  # 5 crore
    Tier.MID: 2_00_00_000,  # 2 crore
    Tier.SMALL: 1_00_00_000,  # 1 crore
}


def _assign_tiers(ranked_symbols: list[str]) -> dict[str, Tier]:
    tiers = {}
    for idx, sym in enumerate(ranked_symbols, start=1):
        if idx <= LARGE_CUTOFF:
            tiers[sym] = Tier.LARGE
        elif idx <= MID_CUTOFF:
            tiers[sym] = Tier.MID
        else:
            tiers[sym] = Tier.SMALL
    return tiers


def _avg_daily_traded_value(bars, window: int = 20) -> Optional[float]:
    recent = bars[-window:]
    if not recent:
        return None
    values = [b.close * b.volume for b in recent]
    return sum(values) / len(values)


class MarketDataService:
    def __init__(self, universe_provider: Optional[NSEUniverseProvider] = None, price_provider: Optional[PriceProvider] = None):
        self.universe_provider = universe_provider or NSEUniverseProvider()
        self.price_provider = price_provider or PriceProvider()

    def build_universe_snapshot(self, period: str = "6mo") -> tuple[list[StockSnapshot], DataFreshness]:
        universe, universe_is_live = self.universe_provider.get_universe()
        yf_symbols = [e.yf_symbol for e in universe]

        market_caps, cap_failures = self.price_provider.get_market_caps(yf_symbols)
        ranked = sorted(market_caps.keys(), key=lambda s: market_caps[s], reverse=True)
        tiers = _assign_tiers(ranked)

        ohlcv, ohlcv_failures = self.price_provider.get_batch_ohlcv(yf_symbols, period=period)

        snapshots: list[StockSnapshot] = []
        now = datetime.now(timezone.utc)

        for entry in universe:
            sym = entry.yf_symbol
            issues: list[str] = []

            if sym in cap_failures:
                issues.append("market cap unavailable")
            if sym in ohlcv_failures:
                issues.append("price history unavailable (possibly delisted/renamed)")

            bars = ohlcv.get(sym, [])
            tier = tiers.get(sym)
            market_cap = market_caps.get(sym)
            last_price = bars[-1].close if bars else None
            adtv = _avg_daily_traded_value(bars) if bars else None

            snapshots.append(
                StockSnapshot(
                    symbol=entry.symbol,
                    yf_symbol=sym,
                    name=entry.name,
                    industry=entry.industry,
                    tier=tier,
                    market_cap=market_cap,
                    last_price=last_price,
                    avg_daily_traded_value_20d=adtv,
                    bars=bars,
                    fundamentals=None,
                    fetched_at=now,
                    is_stale=not universe_is_live,
                    data_issues=issues,
                )
            )

        freshness = DataFreshness(
            source="nse_universe+yahoo_finance",
            fetched_at=now,
            age_seconds=0.0,
            is_stale=not universe_is_live,
            note=(
                "Tiers are a proxy (NIFTY 500 ranked by live market cap), not the official "
                "SEBI/AMFI classification."
                + ("" if universe_is_live else " WARNING: using bundled fallback universe snapshot, NSE archive unreachable.")
            ),
        )
        return snapshots, freshness

    def liquidity_filtered(self, snapshots: list[StockSnapshot]) -> list[StockSnapshot]:
        kept = []
        for s in snapshots:
            if s.tier is None or s.avg_daily_traded_value_20d is None:
                continue
            threshold = LIQUIDITY_THRESHOLDS[s.tier]
            if s.avg_daily_traded_value_20d >= threshold:
                kept.append(s)
        return kept

    def data_freshness_for_cache_key(self, key: str, max_age_seconds: float, source: str) -> DataFreshness:
        age = cache_age_seconds(key)
        return DataFreshness(
            source=source,
            fetched_at=datetime.now(timezone.utc) if age is not None else None,
            age_seconds=age,
            is_stale=age is None or age > max_age_seconds,
        )
