from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Tier(str, enum.Enum):
    LARGE = "Large"
    MID = "Mid"
    SMALL = "Small"


class HorizonType(str, enum.Enum):
    SWING = "swing"
    POSITIONAL = "positional"
    LONG_TERM = "long-term"


class ConfidenceLabel(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Med"
    HIGH = "High"


class LedgerStatus(str, enum.Enum):
    OPEN = "open"
    TARGET_HIT = "target_hit"
    STOPPED_OUT = "stopped_out"
    EXPIRED = "expired"


class TradingMode(str, enum.Enum):
    PAPER = "paper"
    LIVE = "live"


class OrderSide(str, enum.Enum):
    BUY = "buy"
    SELL = "sell"


class RunStatus(str, enum.Enum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class AnalysisRun(Base):
    """One execution of the full agent pipeline (manual 'Run analysis now' or
    scheduled pre/post-market job). Every Idea and AgentLogEntry ties back to one of
    these, so the UI's Agent Log can show a full, timestamped reasoning trail."""

    __tablename__ = "analysis_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[RunStatus] = mapped_column(Enum(RunStatus), default=RunStatus.RUNNING)
    regime: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    exposure_ceiling_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    circuit_breaker_state: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    data_is_stale: Mapped[bool] = mapped_column(Boolean, default=False)
    data_freshness_note: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    log_entries: Mapped[list["AgentLogEntry"]] = relationship(back_populates="run")
    ideas: Mapped[list["Idea"]] = relationship(back_populates="run")


class AgentLogEntry(Base):
    """One transparent step in an analysis run -- which agent, what it concluded,
    when. This is the data behind the Agent Log UI page."""

    __tablename__ = "agent_log_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id"))
    agent_name: Mapped[str] = mapped_column(String(128))
    symbol: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    run: Mapped["AnalysisRun"] = relationship(back_populates="log_entries")


class Idea(Base):
    """A single stock idea produced by the agent pipeline (populated from Phase 4 onward)."""

    __tablename__ = "ideas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[Optional[int]] = mapped_column(ForeignKey("analysis_runs.id"), nullable=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    name: Mapped[str] = mapped_column(String(255))
    tier: Mapped[Tier] = mapped_column(Enum(Tier))
    sector: Mapped[str] = mapped_column(String(128))
    thesis: Mapped[str] = mapped_column(Text)
    entry_range_low: Mapped[float] = mapped_column(Float)
    entry_range_high: Mapped[float] = mapped_column(Float)
    target_1: Mapped[float] = mapped_column(Float)
    target_2: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    stop_loss: Mapped[float] = mapped_column(Float)
    expected_holding_period: Mapped[str] = mapped_column(String(64))
    horizon_type: Mapped[HorizonType] = mapped_column(Enum(HorizonType))
    risk_reward: Mapped[float] = mapped_column(Float)
    confidence_label: Mapped[ConfidenceLabel] = mapped_column(Enum(ConfidenceLabel))
    confidence_score: Mapped[float] = mapped_column(Float)
    key_catalysts: Mapped[list] = mapped_column(JSON, default=list)
    key_risks: Mapped[list] = mapped_column(JSON, default=list)
    bear_case: Mapped[str] = mapped_column(Text)
    invalidation_condition: Mapped[str] = mapped_column(Text)
    data_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    agent_votes: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    run: Mapped[Optional["AnalysisRun"]] = relationship(back_populates="ideas")
    ledger_entries: Mapped[list["LedgerEntry"]] = relationship(back_populates="idea")


class LedgerEntry(Base):
    """Track Record Ledger row: one entry per idea that was actually acted on."""

    __tablename__ = "ledger_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    idea_id: Mapped[int] = mapped_column(ForeignKey("ideas.id"))
    entry_price: Mapped[float] = mapped_column(Float)
    target: Mapped[float] = mapped_column(Float)
    stop: Mapped[float] = mapped_column(Float)
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    horizon: Mapped[str] = mapped_column(String(64))
    status: Mapped[LedgerStatus] = mapped_column(Enum(LedgerStatus), default=LedgerStatus.OPEN)
    outcome_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    idea: Mapped["Idea"] = relationship(back_populates="ledger_entries")


class Setting(Base):
    """Single-row runtime settings. This — not an env var — is the source of truth for
    whether trading is paper or live, so flipping it never requires a redeploy."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    trading_mode: Mapped[TradingMode] = mapped_column(Enum(TradingMode), default=TradingMode.PAPER)
    kill_switch_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    max_risk_per_trade_pct: Mapped[float] = mapped_column(Float, default=1.0)
    max_order_value: Mapped[float] = mapped_column(Float, default=25000.0)
    max_orders_per_day: Mapped[int] = mapped_column(Integer, default=5)
    paper_capital: Mapped[float] = mapped_column(Float, default=1_000_000.0)

    # --- Drawdown Circuit Breaker thresholds (account-level, computed from the
    # ledger's realized outcomes; see app.agents.drawdown_circuit_breaker) ---
    max_daily_loss_pct: Mapped[float] = mapped_column(Float, default=2.0)
    max_weekly_loss_pct: Mapped[float] = mapped_column(Float, default=5.0)
    max_monthly_loss_pct: Mapped[float] = mapped_column(Float, default=8.0)
    losing_streak_halt_n: Mapped[int] = mapped_column(Integer, default=3)
    losing_streak_cooldown_hours: Mapped[int] = mapped_column(Integer, default=48)

    # --- Kelly-informed sizing (see app.agents.risk_manager) ---
    use_kelly_sizing: Mapped[bool] = mapped_column(Boolean, default=True)
    kelly_min_sample_size: Mapped[int] = mapped_column(Integer, default=10)

    # --- User's stated weekly income goal. Purely a reporting target -- never fed
    # into sizing or idea generation, so the system can never "try harder" to hit
    # it by taking on more risk. See app.agents.reviewer_ledger weekly P&L tracking. ---
    weekly_income_target_rupees: Mapped[float] = mapped_column(Float, default=5000.0)


class PaperPosition(Base):
    __tablename__ = "paper_positions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    average_price: Mapped[float] = mapped_column(Float, default=0.0)


class PaperOrder(Base):
    __tablename__ = "paper_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    side: Mapped[OrderSide] = mapped_column(Enum(OrderSide))
    quantity: Mapped[int] = mapped_column(Integer)
    price: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class WatchlistItem(Base):
    __tablename__ = "watchlist_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
