from app.data.models import OHLCVBar, UniverseEntry
from app.data.provider import LIQUIDITY_THRESHOLDS, MarketDataService
from app.data.models import Tier


class FakeUniverseProvider:
    def __init__(self, entries, is_live=True):
        self._entries = entries
        self._is_live = is_live

    def get_universe(self, force_refresh=False):
        return self._entries, self._is_live


class FakePriceProvider:
    def __init__(self, market_caps, ohlcv):
        self._market_caps = market_caps
        self._ohlcv = ohlcv

    def get_market_caps(self, yf_symbols, max_workers=16):
        caps = {s: self._market_caps[s] for s in yf_symbols if s in self._market_caps}
        failed = [s for s in yf_symbols if s not in self._market_caps]
        return caps, failed

    def get_batch_ohlcv(self, yf_symbols, period="6mo"):
        bars = {s: self._ohlcv[s] for s in yf_symbols if s in self._ohlcv}
        failed = [s for s in yf_symbols if s not in self._ohlcv]
        return bars, failed


def _bars(prices_and_volumes):
    return [
        OHLCVBar(date=f"2026-09-{i+1:02d}", open=p, high=p, low=p, close=p, volume=v)
        for i, (p, v) in enumerate(prices_and_volumes)
    ]


def test_tiers_assigned_by_market_cap_rank():
    entries = [
        UniverseEntry(symbol="BIG", yf_symbol="BIG.NS", name="Big Co", industry="X"),
        UniverseEntry(symbol="MED", yf_symbol="MED.NS", name="Med Co", industry="X"),
        UniverseEntry(symbol="SML", yf_symbol="SML.NS", name="Small Co", industry="X"),
    ]
    universe_provider = FakeUniverseProvider(entries)

    # Fake market caps engineered so ranks fall into Large/Mid/Small with tiny cutoffs
    # by monkeypatching the cutoffs is overkill -- instead just check relative ordering.
    market_caps = {"BIG.NS": 3_000.0, "MED.NS": 2_000.0, "SML.NS": 1_000.0}
    ohlcv = {
        "BIG.NS": _bars([(100, 100000)] * 20),
        "MED.NS": _bars([(50, 50000)] * 20),
        "SML.NS": _bars([(10, 10000)] * 20),
    }
    price_provider = FakePriceProvider(market_caps, ohlcv)

    service = MarketDataService(universe_provider=universe_provider, price_provider=price_provider)
    snapshots, freshness = service.build_universe_snapshot()

    assert len(snapshots) == 3
    by_symbol = {s.symbol: s for s in snapshots}
    # With only 3 entries, all rank within the Large cutoff (<=100) under current
    # thresholds -- verifying ranking order is preserved is the meaningful check here.
    assert by_symbol["BIG"].market_cap > by_symbol["MED"].market_cap > by_symbol["SML"].market_cap
    assert by_symbol["BIG"].tier == Tier.LARGE
    assert freshness.is_stale is False


def test_missing_data_flagged_as_issue():
    entries = [
        UniverseEntry(symbol="GOOD", yf_symbol="GOOD.NS", name="Good Co", industry="X"),
        UniverseEntry(symbol="GONE", yf_symbol="GONE.NS", name="Delisted Co", industry="X"),
    ]
    universe_provider = FakeUniverseProvider(entries)
    market_caps = {"GOOD.NS": 1000.0}  # GONE.NS missing on purpose
    ohlcv = {"GOOD.NS": _bars([(100, 100000)] * 20)}  # GONE.NS missing on purpose
    price_provider = FakePriceProvider(market_caps, ohlcv)

    service = MarketDataService(universe_provider=universe_provider, price_provider=price_provider)
    snapshots, _ = service.build_universe_snapshot()

    gone = next(s for s in snapshots if s.symbol == "GONE")
    assert "market cap unavailable" in gone.data_issues
    assert "price history unavailable (possibly delisted/renamed)" in gone.data_issues


def test_liquidity_filter_excludes_below_threshold():
    entries = [
        UniverseEntry(symbol="LIQUID", yf_symbol="LIQUID.NS", name="Liquid Co", industry="X"),
        UniverseEntry(symbol="ILLIQUID", yf_symbol="ILLIQUID.NS", name="Illiquid Co", industry="X"),
    ]
    universe_provider = FakeUniverseProvider(entries)
    market_caps = {"LIQUID.NS": 2000.0, "ILLIQUID.NS": 1000.0}
    ohlcv = {
        # ADTV well above the Large threshold
        "LIQUID.NS": _bars([(1000, 1_000_000)] * 20),
        # ADTV far below any tier threshold
        "ILLIQUID.NS": _bars([(5, 100)] * 20),
    }
    price_provider = FakePriceProvider(market_caps, ohlcv)

    service = MarketDataService(universe_provider=universe_provider, price_provider=price_provider)
    snapshots, _ = service.build_universe_snapshot()
    filtered = service.liquidity_filtered(snapshots)

    symbols = {s.symbol for s in filtered}
    assert "LIQUID" in symbols
    assert "ILLIQUID" not in symbols
    assert LIQUIDITY_THRESHOLDS[Tier.LARGE] > 0
