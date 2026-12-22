"""Price history, index snapshots, and fundamentals via Yahoo Finance (.NS tickers).

Why Yahoo Finance and not NSE directly: NSE's live site blocks non-browser/cloud
traffic outright (confirmed: direct requests get connection failures), while Yahoo's
chart/history endpoints are reliably reachable and yfinance manages the session
quirks (crumb/cookie handshake) internally. This keeps the adapter isolated behind
PriceProvider so it can be swapped for a licensed feed later without touching
screening or agent code.

Fragility notes (documented, not hidden):
- Yahoo can rate-limit or 429 under heavy unthrottled use -- callers should go
  through the disk cache in app.data.cache rather than hitting this module in a loop.
- Market cap requires a per-symbol call (Yahoo's batch quote endpoint 401s without a
  browser session yfinance doesn't replicate); it is parallelized and cached for 24h
  since shares outstanding/market cap don't move intraday in ways that matter here.
- Delisted/renamed symbols (e.g. post-demerger) fail individually; callers get a
  partial result plus a list of symbols that failed, never a silent full-batch error.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Optional

import pandas as pd
import yfinance as yf

from app.data.cache import cache_get, cache_set
from app.data.models import IndexSnapshot, OHLCVBar, StockFundamentals

logger = logging.getLogger(__name__)

INDEXES = {
    "NIFTY50": "^NSEI",
    "NIFTY_MIDCAP150": "NIFTYMIDCAP150.NS",
    "NIFTY_SMALLCAP250": "NIFTYSMLCAP250.NS",
    "INDIA_VIX": "^INDIAVIX",
}

OHLCV_CACHE_TTL = 6 * 3600  # end-of-day bars; refresh a few times a day is plenty
MARKET_CAP_CACHE_TTL = 24 * 3600
FUNDAMENTALS_CACHE_TTL = 24 * 3600
INDEX_CACHE_TTL = 3600


def _df_to_bars(df: pd.DataFrame) -> list[OHLCVBar]:
    clean = df.dropna(subset=["Open", "High", "Low", "Close"])
    bars = []
    for date, row in clean.iterrows():
        bars.append(
            OHLCVBar(
                date=date.strftime("%Y-%m-%d"),
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
                close=float(row["Close"]),
                volume=int(row["Volume"]) if not pd.isna(row["Volume"]) else 0,
            )
        )
    return bars


class PriceProvider:
    def get_index_snapshot(self, name: str, period: str = "6mo") -> Optional[IndexSnapshot]:
        yf_symbol = INDEXES[name]
        cache_key = f"index:{yf_symbol}:{period}"
        cached = cache_get(cache_key, INDEX_CACHE_TTL)
        if cached is not None:
            return IndexSnapshot(**cached)

        try:
            df = yf.Ticker(yf_symbol).history(period=period)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Index fetch failed for %s (%s): %s", name, yf_symbol, exc)
            return None

        if df.empty:
            return None

        bars = _df_to_bars(df)
        if len(bars) < 2:
            return None

        last_close = bars[-1].close
        prev_close = bars[-2].close
        change_pct = ((last_close - prev_close) / prev_close) * 100 if prev_close else 0.0

        snapshot = IndexSnapshot(
            name=name,
            yf_symbol=yf_symbol,
            last_close=last_close,
            change_pct=change_pct,
            bars=bars,
            as_of=datetime.now(timezone.utc),
        )
        cache_set(cache_key, snapshot.model_dump(mode="json"))
        return snapshot

    def get_batch_ohlcv(self, yf_symbols: list[str], period: str = "6mo") -> tuple[dict[str, list[OHLCVBar]], list[str]]:
        """Returns (symbol -> bars, list of symbols that failed/had no data)."""

        results: dict[str, list[OHLCVBar]] = {}
        failed: list[str] = []
        to_fetch: list[str] = []

        for sym in yf_symbols:
            cache_key = f"ohlcv:{sym}:{period}"
            cached = cache_get(cache_key, OHLCV_CACHE_TTL)
            if cached is not None:
                results[sym] = [OHLCVBar(**b) for b in cached]
            else:
                to_fetch.append(sym)

        if to_fetch:
            try:
                data = yf.download(
                    to_fetch, period=period, group_by="ticker", threads=True, progress=False, auto_adjust=True
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("Batch OHLCV download failed entirely: %s", exc)
                data = pd.DataFrame()

            for sym in to_fetch:
                try:
                    df = data[sym] if len(to_fetch) > 1 else data
                    if df.empty or df["Close"].dropna().empty:
                        failed.append(sym)
                        continue
                    bars = _df_to_bars(df)
                    results[sym] = bars
                    cache_set(f"ohlcv:{sym}:{period}", [b.model_dump(mode="json") for b in bars])
                except (KeyError, TypeError):
                    failed.append(sym)

        return results, failed

    def get_market_caps(self, yf_symbols: list[str], max_workers: int = 16) -> tuple[dict[str, float], list[str]]:
        results: dict[str, float] = {}
        failed: list[str] = []
        to_fetch: list[str] = []

        for sym in yf_symbols:
            cache_key = f"market_cap:{sym}"
            cached = cache_get(cache_key, MARKET_CAP_CACHE_TTL)
            if cached is not None:
                results[sym] = cached
            else:
                to_fetch.append(sym)

        def _fetch_one(sym: str) -> tuple[str, Optional[float]]:
            try:
                cap = yf.Ticker(sym).fast_info.get("marketCap")
                return sym, float(cap) if cap else None
            except Exception:  # noqa: BLE001
                return sym, None

        if to_fetch:
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                futures = {pool.submit(_fetch_one, sym): sym for sym in to_fetch}
                for future in as_completed(futures):
                    sym, cap = future.result()
                    if cap is None:
                        failed.append(sym)
                    else:
                        results[sym] = cap
                        cache_set(f"market_cap:{sym}", cap)

        return results, failed

    def get_fundamentals(self, yf_symbol: str) -> Optional[StockFundamentals]:
        cache_key = f"fundamentals:{yf_symbol}"
        cached = cache_get(cache_key, FUNDAMENTALS_CACHE_TTL)
        if cached is not None:
            return StockFundamentals(**cached)

        try:
            info = yf.Ticker(yf_symbol).info
        except Exception as exc:  # noqa: BLE001
            logger.warning("Fundamentals fetch failed for %s: %s", yf_symbol, exc)
            return None

        if not info:
            return None

        fundamentals = StockFundamentals(
            trailing_pe=info.get("trailingPE"),
            price_to_book=info.get("priceToBook"),
            debt_to_equity=info.get("debtToEquity"),
            return_on_equity=info.get("returnOnEquity"),
            revenue_growth=info.get("revenueGrowth"),
            earnings_growth=info.get("earningsGrowth"),
            held_percent_insiders=info.get("heldPercentInsiders"),
            free_cashflow=info.get("freeCashflow"),
        )
        cache_set(cache_key, fundamentals.model_dump(mode="json"))
        return fundamentals
