from datetime import datetime, timezone

from app.api.routes import market as market_module
from app.data.models import IndexSnapshot, OHLCVBar


def _snapshot(name: str) -> IndexSnapshot:
    bars = [OHLCVBar(date="2026-01-01", open=100, high=101, low=99, close=100, volume=1000)]
    return IndexSnapshot(name=name, yf_symbol="^TEST", last_close=100, change_pct=1.0, bars=bars, as_of=datetime.now(timezone.utc))


def test_market_overview_returns_indexes_without_network(client, monkeypatch):
    def fake_get_index_snapshot(self, name, period="3mo"):
        return _snapshot(name)

    monkeypatch.setattr(market_module.PriceProvider, "get_index_snapshot", fake_get_index_snapshot)

    response = client.get("/market/overview")
    assert response.status_code == 200
    body = response.json()
    assert len(body["indexes"]) == 4
    assert body["indexes"][0]["last_close"] == 100


def test_market_overview_handles_missing_index(client, monkeypatch):
    def fake_get_index_snapshot(self, name, period="3mo"):
        return None

    monkeypatch.setattr(market_module.PriceProvider, "get_index_snapshot", fake_get_index_snapshot)

    response = client.get("/market/overview")
    assert response.status_code == 200
    assert response.json()["indexes"] == []
