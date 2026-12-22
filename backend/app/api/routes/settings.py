from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.base import get_db
from app.db.models import Setting, TradingMode

router = APIRouter()


class SettingOut(BaseModel):
    trading_mode: TradingMode
    kill_switch_enabled: bool
    max_risk_per_trade_pct: float
    max_order_value: float
    max_orders_per_day: int
    paper_capital: float
    max_daily_loss_pct: float
    max_weekly_loss_pct: float
    max_monthly_loss_pct: float
    losing_streak_halt_n: int
    losing_streak_cooldown_hours: int
    use_kelly_sizing: bool
    kelly_min_sample_size: int
    weekly_income_target_rupees: float

    model_config = {"from_attributes": True}


class SettingUpdate(BaseModel):
    trading_mode: Optional[TradingMode] = None
    kill_switch_enabled: Optional[bool] = None
    max_risk_per_trade_pct: Optional[float] = None
    max_order_value: Optional[float] = None
    max_orders_per_day: Optional[int] = None
    paper_capital: Optional[float] = None
    max_daily_loss_pct: Optional[float] = None
    max_weekly_loss_pct: Optional[float] = None
    max_monthly_loss_pct: Optional[float] = None
    losing_streak_halt_n: Optional[int] = None
    losing_streak_cooldown_hours: Optional[int] = None
    use_kelly_sizing: Optional[bool] = None
    kelly_min_sample_size: Optional[int] = None
    weekly_income_target_rupees: Optional[float] = None


def _get_or_create(db: Session) -> Setting:
    setting = db.query(Setting).first()
    if setting is None:
        setting = Setting()
        db.add(setting)
        db.commit()
        db.refresh(setting)
    return setting


@router.get("/settings", response_model=SettingOut)
def read_settings(db: Session = Depends(get_db)):
    return _get_or_create(db)


@router.patch("/settings", response_model=SettingOut)
def update_settings(payload: SettingUpdate, db: Session = Depends(get_db)):
    setting = _get_or_create(db)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(setting, field, value)
    db.commit()
    db.refresh(setting)
    return setting
