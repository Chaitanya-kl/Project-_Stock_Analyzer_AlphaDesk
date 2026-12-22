from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.base import get_db
from app.db.models import ConfidenceLabel, HorizonType, Idea, Tier

router = APIRouter()


class IdeaOut(BaseModel):
    id: int
    run_id: Optional[int]
    symbol: str
    name: str
    tier: Tier
    sector: str
    thesis: str
    entry_range_low: float
    entry_range_high: float
    target_1: float
    target_2: Optional[float]
    stop_loss: float
    expected_holding_period: str
    horizon_type: HorizonType
    risk_reward: float
    confidence_label: ConfidenceLabel
    confidence_score: float
    key_catalysts: list[str]
    key_risks: list[str]
    bear_case: str
    invalidation_condition: str
    data_timestamp: datetime
    agent_votes: dict
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("/ideas", response_model=list[IdeaOut])
def list_ideas(tier: Optional[Tier] = None, latest_run_only: bool = True, db: Session = Depends(get_db)):
    query = db.query(Idea)
    if tier:
        query = query.filter(Idea.tier == tier)

    if latest_run_only:
        latest_run_id = db.query(Idea.run_id).order_by(Idea.run_id.desc()).limit(1).scalar()
        if latest_run_id is not None:
            query = query.filter(Idea.run_id == latest_run_id)

    ideas = query.order_by(Idea.confidence_score.desc()).all()
    return [IdeaOut.model_validate(i, from_attributes=True) for i in ideas]


@router.get("/ideas/{idea_id}", response_model=IdeaOut)
def get_idea(idea_id: int, db: Session = Depends(get_db)):
    idea = db.query(Idea).filter(Idea.id == idea_id).first()
    if idea is None:
        raise HTTPException(status_code=404, detail="Idea not found")
    return IdeaOut.model_validate(idea, from_attributes=True)
