from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel


class Tier(str, Enum):
    LARGE = "Large"
    MID = "Mid"
    SMALL = "Small"


class OHLCVBar(BaseModel):
    date: str  # ISO date, e.g. "2026-09-30"
    open: float
    high: float
    low: float
    close: float
    volume: int


class UniverseEntry(BaseModel):
    symbol: str  # NSE symbol, e.g. "TCS"
    yf_symbol: str  # Yahoo symbol, e.g. "TCS.NS"
    name: str
    industry: str


class IndexSnapshot(BaseModel):
    name: str  # "NIFTY50", "NIFTY_MIDCAP150", "NIFTY_SMALLCAP250", "INDIA_VIX"
    yf_symbol: str
    last_close: float
    change_pct: float
    bars: list[OHLCVBar]
    as_of: datetime


class StockFundamentals(BaseModel):
    trailing_pe: Optional[float] = None
    price_to_book: Optional[float] = None
    debt_to_equity: Optional[float] = None
    return_on_equity: Optional[float] = None
    revenue_growth: Optional[float] = None
    earnings_growth: Optional[float] = None
    held_percent_insiders: Optional[float] = None
    free_cashflow: Optional[float] = None


class StockSnapshot(BaseModel):
    symbol: str
    yf_symbol: str
    name: str
    industry: str
    tier: Optional[Tier] = None
    market_cap: Optional[float] = None
    last_price: Optional[float] = None
    avg_daily_traded_value_20d: Optional[float] = None
    bars: list[OHLCVBar] = []
    fundamentals: Optional[StockFundamentals] = None
    fetched_at: datetime
    is_stale: bool = False
    data_issues: list[str] = []


class DataFreshness(BaseModel):
    source: str
    fetched_at: Optional[datetime]
    age_seconds: Optional[float]
    is_stale: bool
    note: str = ""
