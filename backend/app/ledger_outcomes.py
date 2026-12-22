"""Auto-updates Track Record Ledger outcomes by comparing each open idea's
target/stop against current price. This is what makes the ledger a real, honest
track record rather than a write-only log -- per spec, this is core, not optional.

Horizon-based expiry: expected_holding_period is a free-text label for display
("2-6 months"); for the expiry check we use a fixed duration per horizon_type
(documented simplification) so "has this idea run out of time without hitting
target or stop" has an unambiguous answer.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.data.price_provider import PriceProvider
from app.db.models import HorizonType, LedgerEntry, LedgerStatus

HORIZON_EXPIRY_DAYS = {
    HorizonType.SWING: 42,  # 6 weeks
    HorizonType.POSITIONAL: 180,  # 6 months
    HorizonType.LONG_TERM: 365,  # 12 months
}


def update_ledger_outcomes(db: Session, price_provider: PriceProvider | None = None) -> list[LedgerEntry]:
    price_provider = price_provider or PriceProvider()
    open_entries = db.query(LedgerEntry).filter_by(status=LedgerStatus.OPEN).all()
    if not open_entries:
        return []

    yf_symbols = [f"{e.idea.symbol}.NS" for e in open_entries]
    ohlcv, _failed = price_provider.get_batch_ohlcv(list(set(yf_symbols)), period="5d")

    updated = []
    now = datetime.now(timezone.utc)

    for entry in open_entries:
        yf_symbol = f"{entry.idea.symbol}.NS"
        bars = ohlcv.get(yf_symbol)
        if not bars:
            continue

        current_price = bars[-1].close
        opened_at = entry.opened_at if entry.opened_at.tzinfo else entry.opened_at.replace(tzinfo=timezone.utc)
        days_open = (now - opened_at).days
        expiry_days = HORIZON_EXPIRY_DAYS.get(entry.idea.horizon_type, 180)

        if current_price >= entry.target:
            entry.status = LedgerStatus.TARGET_HIT
            entry.outcome_pct = round(((entry.target - entry.entry_price) / entry.entry_price) * 100, 2)
            entry.closed_at = now
        elif current_price <= entry.stop:
            entry.status = LedgerStatus.STOPPED_OUT
            entry.outcome_pct = round(((entry.stop - entry.entry_price) / entry.entry_price) * 100, 2)
            entry.closed_at = now
        elif days_open >= expiry_days:
            entry.status = LedgerStatus.EXPIRED
            entry.outcome_pct = round(((current_price - entry.entry_price) / entry.entry_price) * 100, 2)
            entry.closed_at = now
        else:
            continue  # still open, nothing to update

        updated.append(entry)

    db.commit()
    return updated
