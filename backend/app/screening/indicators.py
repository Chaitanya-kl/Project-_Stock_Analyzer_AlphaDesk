"""Pure-Python technical indicators. No I/O, no LLM calls -- just math over OHLCV
closes, so this is fully unit-testable with hand-built price series."""

from __future__ import annotations

from app.data.models import OHLCVBar


def closes(bars: list[OHLCVBar]) -> list[float]:
    return [b.close for b in bars]


def sma(values: list[float], window: int) -> list[float]:
    """Simple moving average. Output is shorter than input by (window - 1)."""

    if len(values) < window:
        return []
    out = []
    running = sum(values[:window])
    out.append(running / window)
    for i in range(window, len(values)):
        running += values[i] - values[i - window]
        out.append(running / window)
    return out


def ema(values: list[float], window: int) -> list[float]:
    if len(values) < window:
        return []
    k = 2 / (window + 1)
    out = [sum(values[:window]) / window]
    for v in values[window:]:
        out.append(v * k + out[-1] * (1 - k))
    return out


def rsi(values: list[float], period: int = 14) -> list[float]:
    """Wilder's RSI."""

    if len(values) < period + 1:
        return []

    gains, losses = [], []
    for i in range(1, len(values)):
        change = values[i] - values[i - 1]
        gains.append(max(change, 0.0))
        losses.append(max(-change, 0.0))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    out = []

    def _rsi_from(avg_gain: float, avg_loss: float) -> float:
        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    out.append(_rsi_from(avg_gain, avg_loss))
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        out.append(_rsi_from(avg_gain, avg_loss))
    return out


def macd(values: list[float], fast: int = 12, slow: int = 26, signal: int = 9) -> tuple[list[float], list[float], list[float]]:
    if len(values) < slow + signal:
        return [], [], []

    ema_fast = ema(values, fast)
    ema_slow = ema(values, slow)
    # align: ema_fast is longer (shorter window -> starts earlier), trim to match ema_slow
    offset = len(ema_fast) - len(ema_slow)
    macd_line = [f - s for f, s in zip(ema_fast[offset:], ema_slow)]
    signal_line = ema(macd_line, signal)
    offset2 = len(macd_line) - len(signal_line)
    histogram = [m - s for m, s in zip(macd_line[offset2:], signal_line)]
    return macd_line, signal_line, histogram


def fifty_two_week_high_low(bars: list[OHLCVBar]) -> tuple[float, float]:
    window = bars[-252:] if len(bars) > 252 else bars
    highs = [b.high for b in window]
    lows = [b.low for b in window]
    return max(highs), min(lows)


def relative_strength_trend(stock_closes: list[float], index_closes: list[float], window: int = 20) -> float:
    """Returns % change of (stock/index ratio) over the trailing window.
    Positive = stock outperforming the index recently."""

    n = min(len(stock_closes), len(index_closes))
    if n < window + 1:
        return 0.0
    stock_tail = stock_closes[-n:]
    index_tail = index_closes[-n:]
    ratio = [s / i for s, i in zip(stock_tail, index_tail) if i]
    if len(ratio) < window + 1:
        return 0.0
    start, end = ratio[-(window + 1)], ratio[-1]
    if start == 0:
        return 0.0
    return ((end - start) / start) * 100


def trend_state(values: list[float]) -> str:
    """Simple 50/200 DMA trend read: 'golden_cross', 'death_cross', 'above_both',
    'below_both', 'mixed', or 'insufficient_data'."""

    sma50 = sma(values, 50)
    sma200 = sma(values, 200)
    if not sma50 or not sma200:
        return "insufficient_data"

    last_price = values[-1]
    last50, last200 = sma50[-1], sma200[-1]

    above50 = last_price > last50
    above200 = last_price > last200

    if last50 > last200 and above50 and above200:
        return "golden_cross"
    if last50 < last200 and not above50 and not above200:
        return "death_cross"
    if above50 and above200:
        return "above_both"
    if not above50 and not above200:
        return "below_both"
    return "mixed"
