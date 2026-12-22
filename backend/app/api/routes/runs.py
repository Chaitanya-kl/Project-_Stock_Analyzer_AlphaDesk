from datetime import datetime
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.base import SessionLocal, get_db
from app.db.models import AnalysisRun, RunStatus
from app.llm.factory import get_llm_provider
from app.orchestrator import ChiefStrategist

router = APIRouter()


class RunOut(BaseModel):
    id: int
    status: RunStatus
    regime: Optional[str]
    exposure_ceiling_pct: Optional[float]
    circuit_breaker_state: Optional[str]
    data_is_stale: bool
    data_freshness_note: str
    started_at: datetime
    finished_at: Optional[datetime]
    error_message: Optional[str]

    model_config = {"from_attributes": True}


class AgentLogEntryOut(BaseModel):
    id: int
    agent_name: str
    symbol: Optional[str]
    message: str
    created_at: datetime

    model_config = {"from_attributes": True}


def _run_analysis_background(run_id: int) -> None:
    """Runs in a background task with its own DB session -- the request that
    triggered this has already returned."""

    db = SessionLocal()
    try:
        run = db.query(AnalysisRun).filter(AnalysisRun.id == run_id).first()
        llm = get_llm_provider()
        strategist = ChiefStrategist(db=db, llm=llm)
        strategist.run_full_analysis(run=run)
    finally:
        db.close()


@router.post("/analysis/run", response_model=RunOut, status_code=202)
def trigger_analysis(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    try:
        get_llm_provider()  # fail fast, before even creating a run row, if misconfigured
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    run = AnalysisRun(status=RunStatus.RUNNING)
    db.add(run)
    db.commit()
    db.refresh(run)

    background_tasks.add_task(_run_analysis_background, run.id)
    return run


@router.get("/runs", response_model=list[RunOut])
def list_runs(db: Session = Depends(get_db)):
    return db.query(AnalysisRun).order_by(AnalysisRun.started_at.desc()).limit(50).all()


@router.get("/runs/{run_id}", response_model=RunOut)
def get_run(run_id: int, db: Session = Depends(get_db)):
    run = db.query(AnalysisRun).filter(AnalysisRun.id == run_id).first()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/runs/{run_id}/log", response_model=list[AgentLogEntryOut])
def get_run_log(run_id: int, db: Session = Depends(get_db)):
    run = db.query(AnalysisRun).filter(AnalysisRun.id == run_id).first()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run.log_entries
