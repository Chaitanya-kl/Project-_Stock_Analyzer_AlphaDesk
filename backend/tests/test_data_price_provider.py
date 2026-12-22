import json
from pathlib import Path

import pandas as pd

from app.data import price_provider as pp_module
from app.data.price_provider import PriceProvider

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "ohlcv_sample.json").read_text())


def _bars_to_df(bars):
    df = pd.DataFrame(bars)
    df["Date"] = pd.to_datetime(df["date"])
    df = df.set_index("Date")
    return df.rename(
        columns={"open": "Open", "high": "High", "low": "Low", "close": "Close", "volume": "Volume"}
    )[["Open", "High", "Low", "Close", "Volume"]]


def _disable_cache(monkeypatch):
    monkeypatch.setattr(pp_module, "cache_get", lambda *a, **k: None)
    monkeypatch.setattr(pp_module, "cache_set", lambda *a, **k: None)


def test_get_batch_ohlcv_parses_known_symbols_and_flags_unknown(monkeypatch):
    _disable_cache(monkeypatch)

    def fake_download(symbols, period, group_by, threads, progress, auto_adjust):
        frames = {s: _bars_to_df(FIXTURE[s]) for s in symbols if s in FIXTURE}
        return pd.concat(frames.values(), axis=1, keys=frames.keys())

    monkeypatch.setattr(pp_module.yf, "download", fake_download)

    provider = PriceProvider()
    results, failed = provider.get_batch_ohlcv(["TCS.NS", "INFY.NS", "DELISTED.NS"], period="1mo")

    assert set(results.keys()) == {"TCS.NS", "INFY.NS"}
    assert len(results["TCS.NS"]) == len(FIXTURE["TCS.NS"])
    assert failed == ["DELISTED.NS"]


def test_get_market_caps_parallel_fetch(monkeypatch):
    _disable_cache(monkeypatch)
    caps = {"TCS.NS": 7_500_000_000_000.0, "INFY.NS": 4_000_000_000_000.0}

    class FakeFastInfo(dict):
        pass

    class FakeTicker:
        def __init__(self, symbol):
            self._symbol = symbol
            self.fast_info = FakeFastInfo({"marketCap": caps.get(symbol)})

    monkeypatch.setattr(pp_module.yf, "Ticker", FakeTicker)

    provider = PriceProvider()
    results, failed = provider.get_market_caps(["TCS.NS", "INFY.NS", "NODATA.NS"])

    assert results["TCS.NS"] == caps["TCS.NS"]
    assert "NODATA.NS" in failed


def test_get_fundamentals_maps_known_fields(monkeypatch):
    _disable_cache(monkeypatch)

    class FakeTicker:
        def __init__(self, symbol):
            self.info = {
                "trailingPE": 21.1,
                "priceToBook": 1.7,
                "debtToEquity": 36.6,
                "returnOnEquity": None,
                "revenueGrowth": 0.29,
                "earningsGrowth": -0.22,
                "heldPercentInsiders": 0.51,
                "freeCashflow": None,
            }

    monkeypatch.setattr(pp_module.yf, "Ticker", FakeTicker)

    provider = PriceProvider()
    fundamentals = provider.get_fundamentals("RELIANCE.NS")

    assert fundamentals.trailing_pe == 21.1
    assert fundamentals.return_on_equity is None
