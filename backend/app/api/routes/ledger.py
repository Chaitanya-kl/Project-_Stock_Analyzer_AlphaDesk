from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.agents.reviewer_ledger import ReviewerLedgerAgent
from app.agents.schemas import LedgerStats, WeeklyPnlEntry
from app.data.price_provider import PriceProvider
from app.db.base import get_db
from app.db.models import LedgerEntry, LedgerStatus, Setting, Tier
from app.ledger_outcomes import update_ledger_outcomes

router = APIRouter()


def _get_or_create_settings(db: Session) -> Setting:
    setting = db.query(Setting).first()
    if setting is None:
        setting = Setting()
        db.add(setting)
        db.commit()
        db.refresh(setting)
    return setting


class LedgerEntryOut(BaseModel):
    id: int
    idea_id: int
    symbol: str
    entry_price: float
    target: float
    stop: float
    quantity: int
    horizon: str
    status: LedgerStatus
    outcome_pct: Optional[float]
    opened_at: datetime
    closed_at: Optional[datetime]


@router.get("/ledger", response_model=list[LedgerEntryOut])
def list_ledger(tier: Optional[Tier] = None, db: Session = Depends(get_db)):
    query = db.query(LedgerEntry).join(LedgerEntry.idea)
    if tier:
        query = query.filter_by(tier=tier)
    entries = query.order_by(LedgerEntry.opened_at.desc()).all()
    return [
        LedgerEntryOut(
            id=e.id,
            idea_id=e.idea_id,
            symbol=e.idea.symbol,
            entry_price=e.entry_price,
            target=e.target,
            stop=e.stop,
            quantity=e.quantity,
            horizon=e.horizon,
            status=e.status,
            outcome_pct=e.outcome_pct,
            opened_at=e.opened_at,
            closed_at=e.closed_at,
        )
        for e in entries
    ]


@router.get("/ledger/stats", response_model=list[LedgerStats])
def ledger_stats(db: Session = Depends(get_db)):
    agent = ReviewerLedgerAgent(db)
    return [agent.stats_for_tier(tier) for tier in Tier]


@router.post("/ledger/refresh")
def refresh_ledger(db: Session = Depends(get_db)):
    updated = update_ledger_outcomes(db, PriceProvider())
    return {"updated_count": len(updated), "updated_symbols": [e.idea.symbol for e in updated]}


@router.get("/ledger/weekly-pnl", response_model=list[WeeklyPnlEntry])
def weekly_pnl(weeks: int = 12, db: Session = Depends(get_db)):
    """Realized rupee P&L per calendar week against the user's weekly income
    target -- the honest answer to whether the system is actually hitting it."""

    settings = _get_or_create_settings(db)
    agent = ReviewerLedgerAgent(db)
    return agent.weekly_pnl(weeks=weeks, target_rupees=settings.weekly_income_target_rupees)
