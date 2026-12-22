import pytest

from app.core.paper_trading import PaperTradingEngine, TradingBlockedError
from app.db.models import OrderSide, Setting


def test_place_order_updates_position(db_session):
    engine = PaperTradingEngine(db_session)
    engine.reset()
    engine.place_paper_order("RELIANCE", OrderSide.BUY, 10, 2500.0)

    positions = engine.get_positions()
    assert len(positions) == 1
    assert positions[0].symbol == "RELIANCE"
    assert positions[0].quantity == 10
    assert positions[0].average_price == 2500.0

    engine.reset()


def test_kill_switch_blocks_orders(db_session):
    setting = db_session.query(Setting).first()
    if setting is None:
        setting = Setting()
        db_session.add(setting)
    setting.kill_switch_enabled = True
    db_session.commit()

    engine = PaperTradingEngine(db_session)
    with pytest.raises(TradingBlockedError):
        engine.place_paper_order("TCS", OrderSide.BUY, 5, 3500.0)

    setting.kill_switch_enabled = False
    db_session.commit()
