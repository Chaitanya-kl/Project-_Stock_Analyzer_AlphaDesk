from app.data.models import OHLCVBar
from app.screening.indicators import ema, fifty_two_week_high_low, macd, relative_strength_trend, rsi, sma, trend_state


def _bars(closes: list[float]) -> list[OHLCVBar]:
    return [
        OHLCVBar(date=f"2026-01-{(i % 28) + 1:02d}", open=c, high=c * 1.01, low=c * 0.99, close=c, volume=1000)
        for i, c in enumerate(closes)
    ]


def test_sma_basic():
    values = [1, 2, 3, 4, 5]
    assert sma(values, 3) == [2.0, 3.0, 4.0]


def test_sma_insufficient_data_returns_empty():
    assert sma([1, 2], 5) == []


def test_ema_converges_toward_trend():
    values = [10] * 10 + [20] * 10
    result = ema(values, 5)
    assert result[-1] > result[0]
    assert abs(result[-1] - 20) < 1


def test_rsi_all_gains_is_100():
    values = [float(i) for i in range(1, 30)]  # strictly increasing
    result = rsi(values, period=14)
    assert result[-1] == 100.0


def test_rsi_all_losses_is_0():
    values = [float(i) for i in range(30, 1, -1)]  # strictly decreasing
    result = rsi(values, period=14)
    assert result[-1] == 0.0


def test_macd_returns_empty_for_short_series():
    assert macd([1, 2, 3]) == ([], [], [])


def test_macd_returns_series_for_long_enough_data():
    values = [100 + i * 0.5 for i in range(60)]
    macd_line, signal_line, histogram = macd(values)
    assert len(macd_line) > 0
    assert len(signal_line) > 0
    assert len(histogram) == len(signal_line)


def test_fifty_two_week_high_low():
    closes = [100] * 10 + [150] + [90] + [100] * 10
    bars = _bars(closes)
    high, low = fifty_two_week_high_low(bars)
    assert high >= 150 * 0.99 or high == 150 * 1.01
    assert low <= 90 * 1.01


def test_relative_strength_trend_positive_when_outperforming():
    stock = [100 + i for i in range(25)]  # rising fast
    index = [100 + i * 0.1 for i in range(25)]  # rising slowly
    rs = relative_strength_trend(stock, index, window=20)
    assert rs > 0


def test_relative_strength_trend_zero_on_insufficient_data():
    assert relative_strength_trend([1, 2], [1, 2], window=20) == 0.0


def test_trend_state_golden_cross():
    # Steadily rising series -- sma50 and sma200 both trend up, price above both
    values = [100 + i * 0.3 for i in range(260)]
    assert trend_state(values) == "golden_cross"


def test_trend_state_insufficient_data():
    assert trend_state([1, 2, 3]) == "insufficient_data"
