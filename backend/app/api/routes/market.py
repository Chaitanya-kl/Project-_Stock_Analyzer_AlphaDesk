from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.data.models import OHLCVBar
from app.data.price_provider import INDEXES, PriceProvider
from app.db.base import get_db
from app.db.models import AnalysisRun, RunStatus

router = APIRouter()


class IndexOut(BaseModel):
    name: str
    last_close: float
    change_pct: float
    bars: list[OHLCVBar]
    as_of: datetime


class MarketOverview(BaseModel):
    indexes: list[IndexOut]
    latest_regime: Optional[str]
    latest_exposure_ceiling_pct: Optional[float]
    latest_run_at: Optional[datetime]
    data_is_stale: Optional[bool]
    data_freshness_note: Optional[str]


class SymbolOhlcvOut(BaseModel):
    symbol: str
    bars: list[OHLCVBar]


@router.get("/market/overview", response_model=MarketOverview)
def market_overview(db: Session = Depends(get_db)):
    price_provider = PriceProvider()
    indexes = []
    for name in INDEXES:
        snapshot = price_provider.get_index_snapshot(name, period="3mo")
        if snapshot:
            indexes.append(
                IndexOut(
                    name=snapshot.name,
                    last_close=snapshot.last_close,
                    change_pct=snapshot.change_pct,
                    bars=snapshot.bars[-60:],
                    as_of=snapshot.as_of,
                )
            )

    latest_run = (
        db.query(AnalysisRun)
        .filter(AnalysisRun.status == RunStatus.COMPLETED)
        .order_by(AnalysisRun.finished_at.desc())
        .first()
    )

    return MarketOverview(
        indexes=indexes,
        latest_regime=latest_run.regime if latest_run else None,
        latest_exposure_ceiling_pct=latest_run.exposure_ceiling_pct if latest_run else None,
        latest_run_at=latest_run.finished_at if latest_run else None,
        data_is_stale=latest_run.data_is_stale if latest_run else None,
        data_freshness_note=latest_run.data_freshness_note if latest_run else None,
    )


@router.get("/market/symbol/{symbol}/ohlcv", response_model=SymbolOhlcvOut)
def symbol_ohlcv(symbol: str, period: str = "6mo"):
    price_provider = PriceProvider()
    yf_symbol = f"{symbol.upper()}.NS"
    results, _failed = price_provider.get_batch_ohlcv([yf_symbol], period=period)
    return SymbolOhlcvOut(symbol=symbol.upper(), bars=results.get(yf_symbol, []))
