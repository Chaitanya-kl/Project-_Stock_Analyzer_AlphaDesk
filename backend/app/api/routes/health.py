from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.disclaimer import get_disclaimer
from app.db.base import get_db
from app.db.models import Setting

router = APIRouter()


@router.get("/health")
def health(db: Session = Depends(get_db)):
    setting = db.query(Setting).first()
    return {
        "status": "ok",
        "trading_mode": setting.trading_mode.value if setting else "paper",
        "kill_switch_enabled": setting.kill_switch_enabled if setting else False,
        "disclaimer": get_disclaimer(),
    }
