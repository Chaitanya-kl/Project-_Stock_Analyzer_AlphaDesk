"""Reviewer/Ledger Agent -- deliberately NOT an LLM call. Hit rate, average win/loss,
expectancy, and max drawdown are arithmetic over the ledger table; computing them with
an LLM would be slower and risk subtly wrong numbers on the one feature (Track Record)
the whole app's credibility depends on.

Weekly rupee P&L (see weekly_pnl below) answers the user's actual question --
"is this hitting my weekly income target" -- honestly: it sums REALIZED P&L on
trades that actually closed in each calendar week, never a forecast. A week with
zero closed trades reports zero, not a projected average. Methodology adapted from
tradermonty/claude-trading-skills' weekly-performance-digest skill, simplified to
AlphaDesk's own ledger schema (one account, one capital pool, IST weeks).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.agents.schemas import LedgerStats, WeeklyPnlEntry
from app.db.models import LedgerEntry, LedgerStatus, Tier

IST = ZoneInfo("Asia/Kolkata")


def _to_ist(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST)


class ReviewerLedgerAgent:
    name = "Reviewer/Ledger Agent"

    def __init__(self, db: Session):
        self.db = db

    def stats_for_tier(self, tier: Tier) -> LedgerStats:
        entries = (
            self.db.query(LedgerEntry)
            .join(LedgerEntry.idea)
            .filter_by(tier=tier)
            .all()
        )
        total = len(entries)
        closed = [e for e in entries if e.status != LedgerStatus.OPEN]

        if not closed:
            return LedgerStats(
                tier=tier.value,
                total_ideas=total,
                closed_ideas=0,
                hit_rate=None,
                avg_win_pct=None,
                avg_loss_pct=None,
                expectancy_pct=None,
                max_drawdown_pct=None,
            )

        wins = [e for e in closed if e.status == LedgerStatus.TARGET_HIT and e.outcome_pct is not None]
        losses = [e for e in closed if e.status == LedgerStatus.STOPPED_OUT and e.outcome_pct is not None]

        hit_rate = len(wins) / len(closed) if closed else None
        avg_win = sum(e.outcome_pct for e in wins) / len(wins) if wins else 0.0
        avg_loss = sum(e.outcome_pct for e in losses) / len(losses) if losses else 0.0

        win_rate = len(wins) / len(closed)
        loss_rate = len(losses) / len(closed)
        expectancy = (win_rate * avg_win) + (loss_rate * avg_loss)

        drawdowns = [e.outcome_pct for e in closed if e.outcome_pct is not None and e.outcome_pct < 0]
        max_drawdown = min(drawdowns) if drawdowns else 0.0

        return LedgerStats(
            tier=tier.value,
            total_ideas=total,
            closed_ideas=len(closed),
            hit_rate=round(hit_rate, 3) if hit_rate is not None else None,
            avg_win_pct=round(avg_win, 2),
            avg_loss_pct=round(avg_loss, 2),
            expectancy_pct=round(expectancy, 2),
            max_drawdown_pct=round(max_drawdown, 2),
        )

    def weekly_pnl(self, weeks: int, target_rupees: float) -> list[WeeklyPnlEntry]:
        """Realized rupee P&L per calendar week (IST, Monday-Sunday) for the
        trailing `weeks` weeks, most recent first. Rupee P&L per trade is
        outcome_pct * entry_price * quantity / 100 -- quantity is the ACTUAL
        position size the Risk Manager computed for that idea, not an estimate."""

        now_ist = datetime.now(timezone.utc).astimezone(IST)
        this_monday = (now_ist - timedelta(days=now_ist.weekday())).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        closed = (
            self.db.query(LedgerEntry)
            .filter(LedgerEntry.status != LedgerStatus.OPEN)
            .filter(LedgerEntry.closed_at.isnot(None))
            .filter(LedgerEntry.outcome_pct.isnot(None))
            .all()
        )

        results: list[WeeklyPnlEntry] = []
        for week_index in range(weeks):
            week_start = this_monday - timedelta(days=7 * week_index)
            week_end_exclusive = week_start + timedelta(days=7)

            week_trades = [
                e
                for e in closed
                if week_start <= _to_ist(e.closed_at) < week_end_exclusive
            ]

            pnl_rupees = sum(
                (e.outcome_pct / 100) * e.entry_price * e.quantity for e in week_trades
            )
            wins = sum(1 for e in week_trades if e.outcome_pct is not None and e.outcome_pct > 0)
            losses = sum(1 for e in week_trades if e.outcome_pct is not None and e.outcome_pct <= 0)

            results.append(
                WeeklyPnlEntry(
                    week_start=week_start.date().isoformat(),
                    week_end=(week_end_exclusive - timedelta(days=1)).date().isoformat(),
                    realized_pnl_rupees=round(pnl_rupees, 2),
                    trades_closed=len(week_trades),
                    wins=wins,
                    losses=losses,
                    target_rupees=target_rupees,
                    target_met=pnl_rupees >= target_rupees,
                )
            )

        return results
