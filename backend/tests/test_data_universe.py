from pathlib import Path

from app.data import universe as universe_module
from app.data.universe import NSEUniverseProvider

MINI_CSV = (Path(__file__).parent / "fixtures" / "mini_universe.csv").read_text()


def test_parses_live_csv(monkeypatch):
    monkeypatch.setattr(universe_module, "_fetch_live", lambda: MINI_CSV)
    monkeypatch.setattr(universe_module, "cache_get", lambda *a, **k: None)
    monkeypatch.setattr(universe_module, "cache_set", lambda *a, **k: None)

    provider = NSEUniverseProvider()
    entries, is_live = provider.get_universe()

    assert is_live is True
    assert len(entries) == 3
    assert entries[0].symbol == "TCS"
    assert entries[0].yf_symbol == "TCS.NS"


def test_falls_back_when_live_fetch_fails(monkeypatch):
    monkeypatch.setattr(universe_module, "_fetch_live", lambda: None)
    monkeypatch.setattr(universe_module, "cache_get", lambda *a, **k: None)
    monkeypatch.setattr(universe_module, "cache_set", lambda *a, **k: None)

    provider = NSEUniverseProvider()
    entries, is_live = provider.get_universe()

    assert is_live is False
    assert len(entries) > 0  # bundled fallback snapshot always available
