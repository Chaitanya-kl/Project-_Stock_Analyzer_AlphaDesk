from app.api.routes import market as market_module
from app.data.models import OHLCVBar


def test_symbol_ohlcv_returns_bars(client, monkeypatch):
    bars = [OHLCVBar(date="2026-01-01", open=100, high=101, low=99, close=100, volume=1000)]

    def fake_get_batch_ohlcv(self, yf_symbols, period="6mo"):
        return {"TCS.NS": bars}, []

    monkeypatch.setattr(market_module.PriceProvider, "get_batch_ohlcv", fake_get_batch_ohlcv)

    response = client.get("/market/symbol/tcs/ohlcv")
    assert response.status_code == 200
    body = response.json()
    assert body["symbol"] == "TCS"
    assert len(body["bars"]) == 1


def test_symbol_ohlcv_empty_when_unavailable(client, monkeypatch):
    def fake_get_batch_ohlcv(self, yf_symbols, period="6mo"):
        return {}, yf_symbols

    monkeypatch.setattr(market_module.PriceProvider, "get_batch_ohlcv", fake_get_batch_ohlcv)

    response = client.get("/market/symbol/unknown/ohlcv")
    assert response.status_code == 200
    assert response.json()["bars"] == []
