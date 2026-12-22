"""Drawdown Circuit Breaker -- deliberately NOT an LLM call. Account-level loss
limits are arithmetic over the ledger's realized outcomes with real-money
consequences; they must be exact and impossible to argue past, which an LLM is the
wrong tool for.

This is the single mechanism in AlphaDesk most directly responsible for "surviving
a bear market": it reads ONLY realized, closed-trade outcomes from the Track Record
Ledger (never a prediction, never a vibe) and halts new idea generation once the
account has taken enough real damage -- a daily/weekly/monthly loss limit, or a
losing streak. No idea the orchestrator ever produces can override this gate.

Ported methodology from tradermonty/claude-trading-skills' drawdown-circuit-breaker
skill (fail-closed on ambiguous state, day/week/month boundaries, losing-streak
cooldown with a timed release) and adapted to AlphaDesk's own ledger schema and
IST market calendar instead of that skill's trader-memory-core YAML files and
America/New_York sessions.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.agents.schemas import CircuitBreakerDecision, CircuitBreakerState
from app.db.models import LedgerEntry, LedgerStatus, Setting

IST = ZoneInfo("Asia/Kolkata")


def _to_ist(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST)


def _day_start(dt: datetime) -> datetime:
    return dt.replace(hour=0, minute=0, second=0, microsecond=0)


def _week_start(dt: datetime) -> datetime:
    monday = dt - timedelta(days=dt.weekday())
    return _day_start(monday)


def _month_start(dt: datetime) -> datetime:
    return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


class DrawdownCircuitBreakerAgent:
    name = "Drawdown Circuit Breaker"

    def __init__(self, db: Session):
        self.db = db

    def evaluate(self, settings: Setting, as_of: datetime | None = None) -> CircuitBreakerDecision:
        now_ist = _to_ist(as_of or datetime.now(timezone.utc))

        closed = (
            self.db.query(LedgerEntry)
            .filter(LedgerEntry.status != LedgerStatus.OPEN)
            .filter(LedgerEntry.closed_at.isnot(None))
            .order_by(LedgerEntry.closed_at.asc())
            .all()
        )

        if not closed:
            return CircuitBreakerDecision(
                state=CircuitBreakerState.ALLOWED,
                trading_allowed=True,
                reasons=["No closed trades yet -- nothing to evaluate."],
                daily_loss_pct=0.0,
                weekly_loss_pct=0.0,
                monthly_loss_pct=0.0,
                current_losing_streak=0,
            )

        day_start = _day_start(now_ist)
        week_start = _week_start(now_ist)
        month_start = _month_start(now_ist)

        daily_pnl_pct = 0.0
        weekly_pnl_pct = 0.0
        monthly_pnl_pct = 0.0

        for entry in closed:
            if entry.outcome_pct is None:
                continue
            closed_ist = _to_ist(entry.closed_at)
            if closed_ist >= day_start:
                daily_pnl_pct += entry.outcome_pct
            if closed_ist >= week_start:
                weekly_pnl_pct += entry.outcome_pct
            if closed_ist >= month_start:
                monthly_pnl_pct += entry.outcome_pct

        daily_loss_pct = abs(min(0.0, daily_pnl_pct))
        weekly_loss_pct = abs(min(0.0, weekly_pnl_pct))
        monthly_loss_pct = abs(min(0.0, monthly_pnl_pct))

        # Current losing streak: count back from the most recent closed trade while
        # every trade in the run is a loss (stopped-out or a negative-outcome expiry).
        streak = 0
        last_loss_closed_at: datetime | None = None
        for entry in reversed(closed):
            is_loss = entry.status == LedgerStatus.STOPPED_OUT or (
                entry.outcome_pct is not None and entry.outcome_pct < 0
            )
            if not is_loss:
                break
            streak += 1
            if last_loss_closed_at is None:
                last_loss_closed_at = entry.closed_at

        reasons: list[str] = []
        state = CircuitBreakerState.ALLOWED
        releases_at: datetime | None = None

        if daily_loss_pct >= settings.max_daily_loss_pct:
            state = CircuitBreakerState.HALTED
            reasons.append(
                f"Daily loss {daily_loss_pct:.2f}% has reached the {settings.max_daily_loss_pct:.2f}% limit."
            )
            next_day = _day_start(now_ist) + timedelta(days=1)
            releases_at = next_day.astimezone(timezone.utc)

        if weekly_loss_pct >= settings.max_weekly_loss_pct:
            state = CircuitBreakerState.HALTED
            reasons.append(
                f"Weekly loss {weekly_loss_pct:.2f}% has reached the {settings.max_weekly_loss_pct:.2f}% limit."
            )
            next_week = _week_start(now_ist) + timedelta(days=7)
            if releases_at is None or next_week.astimezone(timezone.utc) > releases_at:
                releases_at = next_week.astimezone(timezone.utc)

        if monthly_loss_pct >= settings.max_monthly_loss_pct:
            state = CircuitBreakerState.HALTED
            reasons.append(
                f"Monthly loss {monthly_loss_pct:.2f}% has reached the {settings.max_monthly_loss_pct:.2f}% limit."
            )
            this_month_start = _month_start(now_ist)
            next_month = _month_start(this_month_start.replace(day=28) + timedelta(days=4))
            if releases_at is None or next_month.astimezone(timezone.utc) > releases_at:
                releases_at = next_month.astimezone(timezone.utc)

        if streak >= settings.losing_streak_halt_n:
            cooldown_release = (last_loss_closed_at or now_ist.astimezone(timezone.utc)) + timedelta(
                hours=settings.losing_streak_cooldown_hours
            )
            if cooldown_release.tzinfo is None:
                cooldown_release = cooldown_release.replace(tzinfo=timezone.utc)
            if cooldown_release > now_ist.astimezone(timezone.utc):
                if state != CircuitBreakerState.HALTED:
                    state = CircuitBreakerState.COOLDOWN
                reasons.append(
                    f"{streak} consecutive losing trades have triggered a "
                    f"{settings.losing_streak_cooldown_hours}h cooldown."
                )
                if releases_at is None or cooldown_release > releases_at:
                    releases_at = cooldown_release

        if not reasons:
            reasons.append("All loss limits and streak checks are within bounds.")

        return CircuitBreakerDecision(
            state=state,
            trading_allowed=(state == CircuitBreakerState.ALLOWED),
            reasons=reasons,
            daily_loss_pct=round(daily_loss_pct, 3),
            weekly_loss_pct=round(weekly_loss_pct, 3),
            monthly_loss_pct=round(monthly_loss_pct, 3),
            current_losing_streak=streak,
            releases_at=releases_at,
        )
