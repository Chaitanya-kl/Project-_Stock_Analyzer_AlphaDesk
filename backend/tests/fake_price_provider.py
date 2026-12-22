"""Full fake PriceProvider covering every method the orchestrator calls, for
integration-style tests that don't hit the network."""


class FakeFullPriceProvider:
    def __init__(self, index_snapshots=None, market_caps=None, ohlcv=None, fundamentals=None):
        self._index_snapshots = index_snapshots or {}
        self._market_caps = market_caps or {}
        self._ohlcv = ohlcv or {}
        self._fundamentals = fundamentals or {}

    def get_index_snapshot(self, name, period="6mo"):
        return self._index_snapshots.get(name)

    def get_batch_ohlcv(self, yf_symbols, period="6mo"):
        bars = {s: self._ohlcv[s] for s in yf_symbols if s in self._ohlcv}
        failed = [s for s in yf_symbols if s not in self._ohlcv]
        return bars, failed

    def get_market_caps(self, yf_symbols, max_workers=16):
        caps = {s: self._market_caps[s] for s in yf_symbols if s in self._market_caps}
        failed = [s for s in yf_symbols if s not in self._market_caps]
        return caps, failed

    def get_fundamentals(self, yf_symbol):
        return self._fundamentals.get(yf_symbol)


class FakeUniverseProvider:
    def __init__(self, entries, is_live=True):
        self._entries = entries
        self._is_live = is_live

    def get_universe(self, force_refresh=False):
        return self._entries, self._is_live
