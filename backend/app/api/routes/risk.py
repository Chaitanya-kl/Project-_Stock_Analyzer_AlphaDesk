from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.drawdown_circuit_breaker import DrawdownCircuitBreakerAgent
from app.agents.schemas import CircuitBreakerDecision
from app.db.base import get_db
from app.db.models import Setting

router = APIRouter()


def _get_or_create_settings(db: Session) -> Setting:
    setting = db.query(Setting).first()
    if setting is None:
        setting = Setting()
        db.add(setting)
        db.commit()
        db.refresh(setting)
    return setting


@router.get("/risk/circuit-breaker", response_model=CircuitBreakerDecision)
def circuit_breaker_status(db: Session = Depends(get_db)):
    """Live circuit breaker read, independent of the last analysis run -- lets the
    UI show whether new ideas would be allowed right now without waiting for a run."""

    settings = _get_or_create_settings(db)
    return DrawdownCircuitBreakerAgent(db).evaluate(settings)
