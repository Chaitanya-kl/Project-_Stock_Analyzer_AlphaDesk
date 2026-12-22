"""Per-agent structured output schemas. Distinct from app.schemas.idea.IdeaSchema,
which is the final synthesized product the orchestrator assembles from these."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Regime(str, Enum):
    BULLISH = "bullish"
    NEUTRAL = "neutral"
    CAUTIOUS = "cautious"
    DEFENSIVE = "defensive"


class Aggressiveness(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class MarketRegimeOutput(BaseModel):
    regime: Regime
    small_cap_aggressiveness: Aggressiveness
    rationale: str = Field(..., max_length=800)
    key_signals: list[str]


class FundamentalOutput(BaseModel):
    quality_score: float = Field(..., ge=0, le=1)
    growth_durability: str = Field(..., max_length=400)
    valuation_view: str = Field(..., max_length=400)
    red_flags: list[str]
    summary: str = Field(..., max_length=600)
    confidence_note: str = Field(
        default="", description="Required if any key fundamental field was missing/unavailable"
    )


class TechnicalOutput(BaseModel):
    commentary: str = Field(..., max_length=600)
    entry_low: float
    entry_high: float
    stop_loss: float
    key_levels: list[str]
    deviated_from_computed_levels: bool = Field(
        default=False, description="True if the agent chose to override the deterministic proposal"
    )
    deviation_reason: str = ""


class EventRiskLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Med"
    HIGH = "High"


class EventsSentimentOutput(BaseModel):
    event_risk_level: EventRiskLevel
    notes: list[str]
    data_limitation_acknowledged: bool = Field(
        description="Must be true -- this agent has no live corporate-announcements feed"
    )


class RiskDecision(BaseModel):
    approved: bool
    risk_reward: float
    position_size_shares: int
    capital_at_risk: float
    risk_pct_used: float = 0.0
    sizing_method: str = "fixed_fractional"  # or "half_kelly"
    rejection_reason: Optional[str] = None


class CircuitBreakerState(str, Enum):
    ALLOWED = "allowed"
    COOLDOWN = "cooldown"
    HALTED = "halted"


class CircuitBreakerDecision(BaseModel):
    """Account-level trading gate computed from the Track Record Ledger's actual
    realized outcomes -- never from a model's judgment. Checked before any new idea
    is generated for a run; this is the mechanism that stops the system from piling
    on new risk after the account has already taken real damage."""

    state: CircuitBreakerState
    trading_allowed: bool
    reasons: list[str]
    daily_loss_pct: float
    weekly_loss_pct: float
    monthly_loss_pct: float
    current_losing_streak: int
    releases_at: Optional[datetime] = None


class ExposureDecision(BaseModel):
    """Deterministic, numeric cap on how much new capital may be committed this run
    -- derived from the Market Regime Agent's qualitative read plus India VIX, so a
    'cautious' or 'defensive' regime mechanically shrinks every position's size
    rather than relying on the LLM alone to behave conservatively."""

    exposure_ceiling_pct: float = Field(..., ge=0, le=100)
    vix_level: Optional[float] = None
    notes: list[str] = Field(default_factory=list)


class DevilsAdvocateOutput(BaseModel):
    bear_case: str = Field(..., max_length=800)
    counterpoints: list[str]
    bear_case_convincing: bool
    recommended_action: str = Field(..., description="'keep', 'downgrade', or 'drop'")


class WeeklyPnlEntry(BaseModel):
    """One calendar week's REALIZED rupee P&L from the ledger -- actual closed-trade
    outcomes only, never a projection or an estimate. This is the honest answer to
    'did it hit the weekly target', shown whether the answer is yes or no."""

    week_start: str  # ISO date (Monday, IST)
    week_end: str  # ISO date (Sunday, IST)
    realized_pnl_rupees: float
    trades_closed: int
    wins: int
    losses: int
    target_rupees: float
    target_met: bool


class LedgerStats(BaseModel):
    tier: str
    total_ideas: int
    closed_ideas: int
    hit_rate: Optional[float]
    avg_win_pct: Optional[float]
    avg_loss_pct: Optional[float]
    expectancy_pct: Optional[float]
    max_drawdown_pct: Optional[float]
