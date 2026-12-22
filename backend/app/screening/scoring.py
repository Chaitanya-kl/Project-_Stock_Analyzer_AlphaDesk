"""Composite technical scoring and entry/stop proposals, computed deterministically
from price data -- not by an LLM. Agents consume this as grounded input rather than
inventing price levels themselves; the LLM's job is narrative/judgment on top of
numbers that are already correct.
"""

from __future__ import annotations

from app.data.models import OHLCVBar
from app.screening.indicators import (
    closes,
    fifty_two_week_high_low,
    relative_strength_trend,
    rsi,
    sma,
    trend_state,
)


def atr(bars: list[OHLCVBar], period: int = 14) -> float:
    if len(bars) < period + 1:
        return 0.0
    trs = []
    for i in range(1, len(bars)):
        high, low, prev_close = bars[i].high, bars[i].low, bars[i - 1].close
        tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
        trs.append(tr)
    window = trs[-period:]
    return sum(window) / len(window)


def propose_entry_and_stop(bars: list[OHLCVBar]) -> dict:
    """A deterministic starting point: entry zone around the last close +/- half the
    ATR, stop placed below the recent swing low minus a volatility buffer. Agents may
    adjust this using fundamentals/events context, but never invent it from nothing."""

    if len(bars) < 20:
        return {"entry_low": None, "entry_high": None, "stop_loss": None, "note": "insufficient price history"}

    last_close = bars[-1].close
    volatility = atr(bars, period=14)
    recent_low = min(b.low for b in bars[-20:])

    entry_low = round(last_close - volatility * 0.5, 2)
    entry_high = round(last_close + volatility * 0.25, 2)
    stop_loss = round(min(recent_low, last_close - volatility * 1.5), 2)

    return {"entry_low": entry_low, "entry_high": entry_high, "stop_loss": stop_loss, "note": None}


def propose_targets(entry_price: float, stop_loss: float, bars: list[OHLCVBar]) -> tuple[float, float]:
    """Targets derived from the actual risk on this specific setup (entry - stop)
    and the stock's own 52-week high, not a flat percentage applied to every stock.
    target_1 is pinned to >=2R by construction so it starts from a risk-manager-
    compliant floor; target_2 stretches further using the real 52-week high when
    that level sits above target_1, else a wider risk multiple."""

    risk = entry_price - stop_loss
    if risk <= 0:
        return entry_price, entry_price

    target_1 = round(entry_price + risk * 2, 2)

    high_52w, _ = fifty_two_week_high_low(bars) if bars else (0.0, 0.0)
    stretch = round(entry_price + risk * 3.5, 2)
    target_2 = round(max(stretch, high_52w), 2) if high_52w > target_1 else stretch

    return target_1, target_2


def technical_summary(bars: list[OHLCVBar], index_bars: list[OHLCVBar] | None = None) -> dict:
    """Grounded technical facts for the Technical Analyst Agent's prompt -- every
    number here is computed, not generated, so the agent can reason about real levels."""

    price_closes = closes(bars)
    if len(price_closes) < 20:
        return {"status": "insufficient_data"}

    rsi_series = rsi(price_closes, period=14)
    high_52w, low_52w = fifty_two_week_high_low(bars)
    trend = trend_state(price_closes)
    last_price = price_closes[-1]

    rs_trend = 0.0
    if index_bars:
        rs_trend = relative_strength_trend(price_closes, closes(index_bars), window=20)

    sma50 = sma(price_closes, 50)
    sma200 = sma(price_closes, 200)

    entry_stop = propose_entry_and_stop(bars)

    return {
        "status": "ok",
        "last_price": last_price,
        "rsi_14": round(rsi_series[-1], 1) if rsi_series else None,
        "trend_state": trend,
        "sma_50": round(sma50[-1], 2) if sma50 else None,
        "sma_200": round(sma200[-1], 2) if sma200 else None,
        "pct_from_52w_high": round(((last_price - high_52w) / high_52w) * 100, 1) if high_52w else None,
        "pct_from_52w_low": round(((last_price - low_52w) / low_52w) * 100, 1) if low_52w else None,
        "relative_strength_trend_20d_pct": round(rs_trend, 1),
        "atr_14": round(atr(bars, 14), 2),
        "proposed_entry_low": entry_stop["entry_low"],
        "proposed_entry_high": entry_stop["entry_high"],
        "proposed_stop_loss": entry_stop["stop_loss"],
    }


def momentum_score(bars: list[OHLCVBar], index_bars: list[OHLCVBar] | None = None) -> float:
    """0-1 composite score for ranking candidates during screening (before any LLM
    call). Blends trend state, RSI positioning, relative strength, and proximity to
    52-week high. Not a prediction -- just a cheap, deterministic pre-filter."""

    summary = technical_summary(bars, index_bars)
    if summary.get("status") != "ok":
        return 0.0

    score = 0.0

    trend_points = {
        "golden_cross": 0.35,
        "above_both": 0.25,
        "mixed": 0.1,
        "below_both": 0.0,
        "death_cross": 0.0,
        "insufficient_data": 0.0,
    }
    score += trend_points.get(summary["trend_state"], 0.0)

    rsi_14 = summary.get("rsi_14")
    if rsi_14 is not None:
        if 45 <= rsi_14 <= 65:
            score += 0.25
        elif 65 < rsi_14 <= 75:
            score += 0.15
        elif rsi_14 > 75:
            score += 0.05  # overbought, penalize vs sweet spot

    rs_trend = summary.get("relative_strength_trend_20d_pct", 0.0)
    if rs_trend > 0:
        score += min(rs_trend / 20, 1.0) * 0.25

    pct_from_high = summary.get("pct_from_52w_high")
    if pct_from_high is not None and -15 <= pct_from_high <= 0:
        score += 0.15

    return round(min(score, 1.0), 3)
