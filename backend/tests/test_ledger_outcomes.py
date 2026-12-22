from datetime import datetime, timedelta, timezone

from app.db.models import (
    ConfidenceLabel,
    HorizonType,
    Idea,
    LedgerEntry,
    LedgerStatus,
    Tier,
)
from app.ledger_outcomes import update_ledger_outcomes
from app.data.models import OHLCVBar
from tests.fake_price_provider import FakeFullPriceProvider


def _idea(db_session, symbol: str, horizon_type=HorizonType.SWING) -> Idea:
    idea = Idea(
        symbol=symbol,
        name=symbol,
        tier=Tier.LARGE,
        sector="Test",
        thesis="t",
        entry_range_low=100,
        entry_range_high=105,
        target_1=120,
        stop_loss=90,
        expected_holding_period="2-6 weeks",
        horizon_type=horizon_type,
        risk_reward=2.0,
        confidence_label=ConfidenceLabel.MEDIUM,
        confidence_score=0.5,
        bear_case="b",
        invalidation_condition="i",
        data_timestamp=datetime.now(timezone.utc),
    )
    db_session.add(idea)
    db_session.commit()
    db_session.refresh(idea)
    return idea


def _bars(price: float) -> list[OHLCVBar]:
    return [OHLCVBar(date="2026-01-01", open=price, high=price, low=price, close=price, volume=1000)]


def test_target_hit_closes_entry(db_session):
    idea = _idea(db_session, "WINNER")
    entry = LedgerEntry(idea_id=idea.id, entry_price=100, target=120, stop=90, horizon="2-6 weeks")
    db_session.add(entry)
    db_session.commit()

    price_provider = FakeFullPriceProvider(ohlcv={"WINNER.NS": _bars(125)})
    updated = update_ledger_outcomes(db_session, price_provider)

    assert len(updated) == 1
    assert updated[0].status == LedgerStatus.TARGET_HIT
    assert updated[0].outcome_pct == 20.0


def test_stop_hit_closes_entry(db_session):
    idea = _idea(db_session, "LOSER")
    entry = LedgerEntry(idea_id=idea.id, entry_price=100, target=120, stop=90, horizon="2-6 weeks")
    db_session.add(entry)
    db_session.commit()

    price_provider = FakeFullPriceProvider(ohlcv={"LOSER.NS": _bars(85)})
    updated = update_ledger_outcomes(db_session, price_provider)

    assert updated[0].status == LedgerStatus.STOPPED_OUT
    assert updated[0].outcome_pct == -10.0


def test_still_open_when_neither_hit_and_not_expired(db_session):
    idea = _idea(db_session, "PENDING")
    entry = LedgerEntry(idea_id=idea.id, entry_price=100, target=120, stop=90, horizon="2-6 weeks")
    db_session.add(entry)
    db_session.commit()

    price_provider = FakeFullPriceProvider(ohlcv={"PENDING.NS": _bars(105)})
    updated = update_ledger_outcomes(db_session, price_provider)

    assert updated == []
    db_session.refresh(entry)
    assert entry.status == LedgerStatus.OPEN


def test_expires_after_horizon_elapses(db_session):
    idea = _idea(db_session, "STALE", horizon_type=HorizonType.SWING)
    old_date = datetime.now(timezone.utc) - timedelta(days=50)  # beyond 42-day swing expiry
    entry = LedgerEntry(idea_id=idea.id, entry_price=100, target=120, stop=90, horizon="2-6 weeks", opened_at=old_date)
    db_session.add(entry)
    db_session.commit()

    price_provider = FakeFullPriceProvider(ohlcv={"STALE.NS": _bars(105)})
    updated = update_ledger_outcomes(db_session, price_provider)

    assert updated[0].status == LedgerStatus.EXPIRED


def test_no_data_leaves_entry_untouched(db_session):
    idea = _idea(db_session, "NODATA")
    entry = LedgerEntry(idea_id=idea.id, entry_price=100, target=120, stop=90, horizon="2-6 weeks")
    db_session.add(entry)
    db_session.commit()

    price_provider = FakeFullPriceProvider(ohlcv={})
    updated = update_ledger_outcomes(db_session, price_provider)

    assert updated == []
