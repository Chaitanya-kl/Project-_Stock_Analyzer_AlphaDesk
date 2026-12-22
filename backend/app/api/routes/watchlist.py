from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.base import get_db
from app.db.models import WatchlistItem

router = APIRouter()


class WatchlistItemOut(BaseModel):
    id: int
    symbol: str
    note: str
    created_at: datetime

    model_config = {"from_attributes": True}


class WatchlistItemIn(BaseModel):
    symbol: str
    note: str = ""


@router.get("/watchlist", response_model=list[WatchlistItemOut])
def list_watchlist(db: Session = Depends(get_db)):
    return db.query(WatchlistItem).order_by(WatchlistItem.created_at.desc()).all()


@router.post("/watchlist", response_model=WatchlistItemOut, status_code=201)
def add_watchlist_item(payload: WatchlistItemIn, db: Session = Depends(get_db)):
    symbol = payload.symbol.upper().strip()
    existing = db.query(WatchlistItem).filter_by(symbol=symbol).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"{symbol} is already on the watchlist")

    item = WatchlistItem(symbol=symbol, note=payload.note)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/watchlist/{item_id}", status_code=204)
def remove_watchlist_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(WatchlistItem).filter(WatchlistItem.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Watchlist item not found")
    db.delete(item)
    db.commit()
