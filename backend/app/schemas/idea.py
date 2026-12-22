"""Pydantic contract for a final stock idea, as produced by the agent pipeline
(Phase 4 onward). Defined now so agents have a stable schema to validate against
from day one."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Tier(str, Enum):
    LARGE = "Large"
    MID = "Mid"
    SMALL = "Small"


class HorizonType(str, Enum):
    SWING = "swing"
    POSITIONAL = "positional"
    LONG_TERM = "long-term"


class ConfidenceLabel(str, Enum):
    LOW = "Low"
    MEDIUM = "Med"
    HIGH = "High"


class AgentVote(BaseModel):
    agent: str
    stance: str
    note: Optional[str] = None


class IdeaSchema(BaseModel):
    symbol: str
    name: str
    tier: Tier
    sector: str
    thesis: str = Field(..., max_length=1000, description="Max ~5 lines")
    entry_range_low: float
    entry_range_high: float
    target_1: float
    target_2: Optional[float] = None
    stop_loss: float
    expected_holding_period: str
    horizon_type: HorizonType
    risk_reward: float
    confidence_label: ConfidenceLabel
    confidence_score: float = Field(..., ge=0, le=1)
    key_catalysts: list[str] = Field(default_factory=list)
    key_risks: list[str] = Field(default_factory=list)
    bear_case: str
    invalidation_condition: str
    data_timestamp: datetime
    agent_votes: list[AgentVote] = Field(default_factory=list)
