from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.db.models import OrderSide, PaperOrder, PaperPosition, Setting


class TradingBlockedError(Exception):
    """Raised when the kill switch is enabled or another guard rail refuses an order."""


@dataclass
class PaperFill:
    symbol: str
    side: OrderSide
    quantity: int
    price: float


class PaperTradingEngine:
    """Simulated order execution. No real market connectivity yet (that needs Phase 2
    price feeds) — fills happen immediately at the caller-supplied price."""

    def __init__(self, db: Session):
        self.db = db

    def _get_or_create_settings(self) -> Setting:
        setting = self.db.query(Setting).first()
        if setting is None:
            setting = Setting()
            self.db.add(setting)
            self.db.commit()
            self.db.refresh(setting)
        return setting

    def place_paper_order(self, symbol: str, side: OrderSide, quantity: int, price: float) -> PaperFill:
        setting = self._get_or_create_settings()
        if setting.kill_switch_enabled:
            raise TradingBlockedError("Kill switch is enabled; all order placement is blocked.")
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        if price <= 0:
            raise ValueError("price must be positive")

        order = PaperOrder(symbol=symbol, side=side, quantity=quantity, price=price)
        self.db.add(order)

        position = self.db.query(PaperPosition).filter_by(symbol=symbol).first()
        if position is None:
            position = PaperPosition(symbol=symbol, quantity=0, average_price=0.0)
            self.db.add(position)

        if side == OrderSide.BUY:
            total_cost = position.average_price * position.quantity + price * quantity
            position.quantity += quantity
            position.average_price = total_cost / position.quantity if position.quantity else 0.0
        else:
            position.quantity -= quantity
            if position.quantity <= 0:
                position.quantity = max(position.quantity, 0)
                position.average_price = 0.0

        self.db.commit()
        self.db.refresh(order)
        return PaperFill(symbol=symbol, side=side, quantity=quantity, price=price)

    def get_positions(self) -> list[PaperPosition]:
        return self.db.query(PaperPosition).all()

    def reset(self) -> None:
        self.db.query(PaperOrder).delete()
        self.db.query(PaperPosition).delete()
        self.db.commit()
