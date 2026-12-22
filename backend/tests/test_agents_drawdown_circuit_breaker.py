from datetime import datetime, timedelta, timezone

from app.agents.drawdown_circuit_breaker import DrawdownCircuitBreakerAgent
from app.agents.schemas import CircuitBreakerState
from app.db.models import (
    ConfidenceLabel,
    HorizonType,
    Idea,
    LedgerEntry,
    LedgerStatus,
    Setting,
    Tier,
)


def _idea(db_session, symbol="TEST") -> Idea:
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


def _setting(db_session, **overrides) -> Setting:
    """Settings column defaults (e.g. max_daily_loss_pct=2.0) are applied by
    SQLAlchemy only on flush/commit, not on bare Python instantiation -- so tests
    must persist the row to get real defaults for any field they don't override."""

    setting = Setting(**overrides)
    db_session.add(setting)
    db_session.commit()
    db_session.refresh(setting)
    return setting


def _closed_entry(db_session, outcome_pct: float, closed_at: datetime, status=LedgerStatus.STOPPED_OUT):
    idea = _idea(db_session)
    entry = LedgerEntry(
        idea_id=idea.id,
        entry_price=100,
        target=120,
        stop=90,
        quantity=10,
        horizon="2-6 weeks",
        status=status,
        outcome_pct=outcome_pct,
        closed_at=closed_at,
    )
    db_session.add(entry)
    db_session.commit()
    return entry


def test_no_history_allows_trading(db_session):
    setting = _setting(db_session)
    agent = DrawdownCircuitBreakerAgent(db_session)
    decision = agent.evaluate(setting)

    assert decision.state == CircuitBreakerState.ALLOWED
    assert decision.trading_allowed is True


def test_daily_loss_limit_halts(db_session):
    now = datetime.now(timezone.utc)
    setting = _setting(db_session, max_daily_loss_pct=2.0)
    _closed_entry(db_session, outcome_pct=-3.0, closed_at=now)

    agent = DrawdownCircuitBreakerAgent(db_session)
    decision = agent.evaluate(setting, as_of=now)

    assert decision.state == CircuitBreakerState.HALTED
    assert decision.trading_allowed is False
    assert decision.daily_loss_pct >= 2.0
    assert decision.releases_at is not None


def test_small_daily_loss_within_limit_allows_trading(db_session):
    now = datetime.now(timezone.utc)
    setting = _setting(db_session, max_daily_loss_pct=2.0)
    _closed_entry(db_session, outcome_pct=-1.0, closed_at=now)

    agent = DrawdownCircuitBreakerAgent(db_session)
    decision = agent.evaluate(setting, as_of=now)

    assert decision.trading_allowed is True


def test_weekly_loss_limit_halts(db_session):
    # Fixed mid-week anchor (a Thursday) with trades on the Tue/Wed/Thu of the SAME
    # ISO week -- using datetime.now() here would be flaky whenever the test happens
    # to run early in the week, since "N days ago" can cross the Monday week boundary.
    thursday = datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc)  # 2026-10-26 is a Monday
    setting = _setting(
        db_session, max_daily_loss_pct=50.0, max_weekly_loss_pct=4.0, losing_streak_halt_n=10
    )
    _closed_entry(db_session, outcome_pct=-1.5, closed_at=thursday)
    _closed_entry(db_session, outcome_pct=-1.5, closed_at=thursday - timedelta(days=1))  # Wed
    _closed_entry(db_session, outcome_pct=-1.5, closed_at=thursday - timedelta(days=2))  # Tue

    agent = DrawdownCircuitBreakerAgent(db_session)
    decision = agent.evaluate(setting, as_of=thursday)

    assert decision.state == CircuitBreakerState.HALTED
    assert decision.weekly_loss_pct >= 4.0


def test_monthly_loss_limit_halts(db_session):
    now = datetime.now(timezone.utc)
    setting = _setting(db_session, max_daily_loss_pct=50.0, max_weekly_loss_pct=50.0, max_monthly_loss_pct=4.0)
    _closed_entry(db_session, outcome_pct=-4.5, closed_at=now)

    agent = DrawdownCircuitBreakerAgent(db_session)
    decision = agent.evaluate(setting, as_of=now)

    assert decision.state == CircuitBreakerState.HALTED
    assert decision.monthly_loss_pct >= 4.0


def test_losing_streak_triggers_cooldown(db_session):
    now = datetime.now(timezone.utc)
    setting = _setting(
        db_session,
        max_daily_loss_pct=100.0,
        max_weekly_loss_pct=100.0,
        max_monthly_loss_pct=100.0,
        losing_streak_halt_n=3,
        losing_streak_cooldown_hours=24,
    )
    for i in range(3):
        _closed_entry(db_session, outcome_pct=-0.5, closed_at=now - timedelta(hours=i))

    agent = DrawdownCircuitBreakerAgent(db_session)
    decision = agent.evaluate(setting, as_of=now)

    assert decision.state == CircuitBreakerState.COOLDOWN
    assert decision.trading_allowed is False
    assert decision.current_losing_streak == 3


def test_losing_streak_interrupted_by_win_does_not_trigger(db_session):
    now = datetime.now(timezone.utc)
    setting = _setting(
        db_session,
        max_daily_loss_pct=100.0,
        max_weekly_loss_pct=100.0,
        max_monthly_loss_pct=100.0,
        losing_streak_halt_n=3,
    )
    _closed_entry(db_session, outcome_pct=-0.5, closed_at=now - timedelta(hours=3))
    _closed_entry(db_session, outcome_pct=5.0, closed_at=now - timedelta(hours=2), status=LedgerStatus.TARGET_HIT)
    _closed_entry(db_session, outcome_pct=-0.5, closed_at=now - timedelta(hours=1))
    _closed_entry(db_session, outcome_pct=-0.5, closed_at=now)

    agent = DrawdownCircuitBreakerAgent(db_session)
    decision = agent.evaluate(setting, as_of=now)

    # Only 2 losses since the win interrupted the streak -- below the 3-loss threshold.
    assert decision.current_losing_streak == 2
    assert decision.trading_allowed is True


def test_cooldown_releases_after_window_elapses(db_session):
    now = datetime.now(timezone.utc)
    setting = _setting(
        db_session,
        max_daily_loss_pct=100.0,
        max_weekly_loss_pct=100.0,
        max_monthly_loss_pct=100.0,
        losing_streak_halt_n=2,
        losing_streak_cooldown_hours=1,
    )
    old_time = now - timedelta(hours=5)
    _closed_entry(db_session, outcome_pct=-0.5, closed_at=old_time)
    _closed_entry(db_session, outcome_pct=-0.5, closed_at=old_time + timedelta(minutes=5))

    agent = DrawdownCircuitBreakerAgent(db_session)
    decision = agent.evaluate(setting, as_of=now)  # 5 hours later, well past the 1h cooldown

    assert decision.trading_allowed is True
