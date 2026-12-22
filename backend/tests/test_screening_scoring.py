from app.data.models import OHLCVBar
from app.screening.scoring import atr, momentum_score, propose_entry_and_stop, propose_targets, technical_summary


def _bars(closes: list[float]) -> list[OHLCVBar]:
    bars = []
    for i, c in enumerate(closes):
        bars.append(
            OHLCVBar(
                date=f"2026-{(i // 28) % 12 + 1:02d}-{(i % 28) + 1:02d}",
                open=c,
                high=c * 1.02,
                low=c * 0.98,
                close=c,
                volume=100000,
            )
        )
    return bars


def test_atr_zero_for_short_series():
    assert atr(_bars([100, 101, 102]), period=14) == 0.0


def test_atr_positive_for_volatile_series():
    closes = [100, 110, 95, 115, 90, 120, 85, 125, 80, 130, 100, 110, 95, 115, 90]
    result = atr(_bars(closes), period=14)
    assert result > 0


def test_propose_entry_and_stop_insufficient_data():
    result = propose_entry_and_stop(_bars([100, 101, 102]))
    assert result["entry_low"] is None
    assert result["note"] == "insufficient price history"


def test_propose_entry_and_stop_sane_ordering():
    closes = [100 + (i % 5) for i in range(40)]
    result = propose_entry_and_stop(_bars(closes))
    assert result["stop_loss"] < result["entry_low"] <= result["entry_high"]


def test_technical_summary_insufficient_data():
    summary = technical_summary(_bars([100, 101]))
    assert summary["status"] == "insufficient_data"


def test_technical_summary_uptrend_has_expected_fields():
    closes = [100 + i * 0.4 for i in range(260)]
    summary = technical_summary(_bars(closes))
    assert summary["status"] == "ok"
    assert summary["trend_state"] == "golden_cross"
    assert summary["proposed_stop_loss"] < summary["last_price"]


def test_momentum_score_higher_for_strong_uptrend_than_downtrend():
    uptrend = _bars([100 + i * 0.4 for i in range(260)])
    downtrend = _bars([200 - i * 0.4 for i in range(260)])
    assert momentum_score(uptrend) > momentum_score(downtrend)


def test_momentum_score_zero_on_insufficient_data():
    assert momentum_score(_bars([100, 101])) == 0.0


def test_propose_targets_guarantees_minimum_two_r():
    bars = _bars([100 + i * 0.1 for i in range(260)])
    target_1, target_2 = propose_targets(entry_price=100, stop_loss=90, bars=bars)
    risk = 100 - 90
    assert target_1 == 100 + risk * 2
    assert target_2 >= target_1


def test_propose_targets_handles_invalid_risk():
    target_1, target_2 = propose_targets(entry_price=100, stop_loss=100, bars=_bars([100] * 30))
    assert target_1 == 100
    assert target_2 == 100
