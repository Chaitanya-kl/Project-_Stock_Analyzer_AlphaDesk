from datetime import datetime, timedelta, timezone

from app.agents.reviewer_ledger import ReviewerLedgerAgent
from app.db.models import (
    ConfidenceLabel,
    HorizonType,
    Idea,
    LedgerEntry,
    LedgerStatus,
    Tier,
)


def _make_idea(db_session, symbol: str, tier: Tier) -> Idea:
    idea = Idea(
        symbol=symbol,
        name=symbol,
        tier=tier,
        sector="Test",
        thesis="t",
        entry_range_low=100,
        entry_range_high=105,
        target_1=120,
        stop_loss=90,
        expected_holding_period="1 month",
        horizon_type=HorizonType.SWING,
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


def test_stats_with_no_closed_entries(db_session):
    _make_idea(db_session, "NOENTRY", Tier.LARGE)
    agent = ReviewerLedgerAgent(db_session)
    stats = agent.stats_for_tier(Tier.LARGE)

    assert stats.closed_ideas == 0
    assert stats.hit_rate is None


def test_stats_compute_hit_rate_and_expectancy(db_session):
    win_idea = _make_idea(db_session, "WINNER", Tier.MID)
    loss_idea = _make_idea(db_session, "LOSER", Tier.MID)

    win_entry = LedgerEntry(
        idea_id=win_idea.id, entry_price=100, target=120, stop=90, horizon="1 month",
        status=LedgerStatus.TARGET_HIT, outcome_pct=20.0,
    )
    loss_entry = LedgerEntry(
        idea_id=loss_idea.id, entry_price=100, target=120, stop=90, horizon="1 month",
        status=LedgerStatus.STOPPED_OUT, outcome_pct=-10.0,
    )
    db_session.add_all([win_entry, loss_entry])
    db_session.commit()

    agent = ReviewerLedgerAgent(db_session)
    stats = agent.stats_for_tier(Tier.MID)

    assert stats.closed_ideas == 2
    assert stats.hit_rate == 0.5
    assert stats.avg_win_pct == 20.0
    assert stats.avg_loss_pct == -10.0
    assert stats.expectancy_pct == 5.0  # 0.5*20 + 0.5*(-10)
    assert stats.max_drawdown_pct == -10.0


def test_weekly_pnl_sums_realized_rupees_for_trades_closed_this_week(db_session):
    now = datetime.now(timezone.utc)
    win_idea = _make_idea(db_session, "WEEKWIN", Tier.LARGE)
    loss_idea = _make_idea(db_session, "WEEKLOSS", Tier.LARGE)

    # +10% on 100 entry * 50 shares = +500 rupees
    win_entry = LedgerEntry(
        idea_id=win_idea.id, entry_price=100, target=120, stop=90, quantity=50,
        horizon="1 month", status=LedgerStatus.TARGET_HIT, outcome_pct=10.0, closed_at=now,
    )
    # -5% on 100 entry * 20 shares = -100 rupees
    loss_entry = LedgerEntry(
        idea_id=loss_idea.id, entry_price=100, target=120, stop=90, quantity=20,
        horizon="1 month", status=LedgerStatus.STOPPED_OUT, outcome_pct=-5.0, closed_at=now,
    )
    db_session.add_all([win_entry, loss_entry])
    db_session.commit()

    agent = ReviewerLedgerAgent(db_session)
    weeks = agent.weekly_pnl(weeks=1, target_rupees=5000.0)

    assert len(weeks) == 1
    this_week = weeks[0]
    assert this_week.trades_closed == 2
    assert this_week.wins == 1
    assert this_week.losses == 1
    assert this_week.realized_pnl_rupees == 400.0  # 500 - 100
    assert this_week.target_met is False  # 400 < 5000


def test_weekly_pnl_target_met_when_realized_pnl_meets_target(db_session):
    now = datetime.now(timezone.utc)
    idea = _make_idea(db_session, "BIGWIN", Tier.LARGE)
    entry = LedgerEntry(
        idea_id=idea.id, entry_price=100, target=200, stop=90, quantity=100,
        horizon="1 month", status=LedgerStatus.TARGET_HIT, outcome_pct=100.0, closed_at=now,
    )
    db_session.add(entry)
    db_session.commit()

    agent = ReviewerLedgerAgent(db_session)
    weeks = agent.weekly_pnl(weeks=1, target_rupees=5000.0)

    assert weeks[0].realized_pnl_rupees == 10000.0  # 100% of 100 * 100 shares
    assert weeks[0].target_met is True


def test_weekly_pnl_zero_for_week_with_no_closed_trades(db_session):
    agent = ReviewerLedgerAgent(db_session)
    weeks = agent.weekly_pnl(weeks=3, target_rupees=5000.0)

    assert len(weeks) == 3
    for week in weeks:
        assert week.realized_pnl_rupees == 0.0
        assert week.trades_closed == 0
        assert week.target_met is False


def test_weekly_pnl_excludes_trades_from_other_weeks(db_session):
    now = datetime.now(timezone.utc)
    old_idea = _make_idea(db_session, "OLDTRADE", Tier.LARGE)
    old_entry = LedgerEntry(
        idea_id=old_idea.id, entry_price=100, target=120, stop=90, quantity=50,
        horizon="1 month", status=LedgerStatus.TARGET_HIT, outcome_pct=20.0,
        closed_at=now - timedelta(days=30),
    )
    db_session.add(old_entry)
    db_session.commit()

    agent = ReviewerLedgerAgent(db_session)
    weeks = agent.weekly_pnl(weeks=1, target_rupees=5000.0)

    assert weeks[0].trades_closed == 0
    assert weeks[0].realized_pnl_rupees == 0.0
