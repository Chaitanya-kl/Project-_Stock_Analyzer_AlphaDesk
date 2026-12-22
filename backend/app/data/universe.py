"""NSE stock universe (NIFTY 500 constituents).

The main nseindia.com site actively blocks non-browser traffic (requires a warmed
browser session with cookies), so we never call it directly. Its static content
archive (archives.nseindia.com) serves plain CSVs without that protection and is
what this adapter uses. If even that is unreachable (network change, NSE altering
the archive path, etc.), we fall back to a bundled snapshot shipped in this repo
(nifty500_fallback.csv) and clearly flag the data as stale via DataFreshness.

This covers ~500 of the most liquid/investable NSE stocks -- a practical proxy for
"the market," not the literal full NSE universe. Documented limitation, not hidden.
"""

from __future__ import annotations

import csv
import io
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests

from app.data.cache import cache_get, cache_set
from app.data.models import UniverseEntry

logger = logging.getLogger(__name__)

NIFTY500_URL = "https://archives.nseindia.com/content/indices/ind_nifty500list.csv"
FALLBACK_PATH = Path(__file__).resolve().parent / "nifty500_fallback.csv"
CACHE_KEY = "nse_universe:nifty500"
CACHE_TTL_SECONDS = 24 * 3600  # constituent list changes rarely; refresh at most daily

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}


def _parse_csv(text: str) -> list[UniverseEntry]:
    reader = csv.DictReader(io.StringIO(text))
    entries = []
    for row in reader:
        symbol = row["Symbol"].strip()
        entries.append(
            UniverseEntry(
                symbol=symbol,
                yf_symbol=f"{symbol}.NS",
                name=row["Company Name"].strip(),
                industry=row["Industry"].strip(),
            )
        )
    return entries


def _fetch_live() -> Optional[str]:
    try:
        resp = requests.get(NIFTY500_URL, headers=_HEADERS, timeout=10)
        resp.raise_for_status()
        if "Symbol" not in resp.text.splitlines()[0]:
            raise ValueError("unexpected CSV header from NSE archive")
        return resp.text
    except Exception as exc:  # noqa: BLE001 - any failure here just means "use fallback"
        logger.warning("NSE universe live fetch failed, will use cache/fallback: %s", exc)
        return None


class NSEUniverseProvider:
    def get_universe(self, force_refresh: bool = False) -> tuple[list[UniverseEntry], bool]:
        """Returns (entries, is_live). is_live=False means the bundled fallback snapshot
        was used (network unavailable or NSE archive layout changed)."""

        if not force_refresh:
            cached = cache_get(CACHE_KEY, CACHE_TTL_SECONDS)
            if cached is not None:
                return [UniverseEntry(**e) for e in cached], True

        text = _fetch_live()
        if text is not None:
            entries = _parse_csv(text)
            cache_set(CACHE_KEY, [e.model_dump() for e in entries])
            return entries, True

        # Fall back to the bundled snapshot -- always available, never network-dependent.
        entries = _parse_csv(FALLBACK_PATH.read_text())
        return entries, False

    def fallback_snapshot_date(self) -> datetime:
        return datetime.fromtimestamp(FALLBACK_PATH.stat().st_mtime, tz=timezone.utc)
