from datetime import datetime, timezone

from app.db.models import (
    ConfidenceLabel,
    HorizonType,
    Idea,
    LedgerEntry,
    LedgerStatus,
    Setting,
    Tier,
)


def test_create_idea(db_session):
    idea = Idea(
        symbol="TCS",
        name="Tata Consultancy Services",
        tier=Tier.LARGE,
        sector="IT",
        thesis="Steady compounder with strong cash generation.",
        entry_range_low=3500,
        entry_range_high=3600,
        target_1=3900,
        target_2=4100,
        stop_loss=3400,
        expected_holding_period="3-6 months",
        horizon_type=HorizonType.POSITIONAL,
        risk_reward=2.5,
        confidence_label=ConfidenceLabel.MEDIUM,
        confidence_score=0.6,
        key_catalysts=["Deal wins"],
        key_risks=["Client budget cuts"],
        bear_case="Slower discretionary IT spend could stall growth.",
        invalidation_condition="Close below 3400 on weekly chart.",
        data_timestamp=datetime.now(timezone.utc),
        agent_votes={"technical": "agree"},
    )
    db_session.add(idea)
    db_session.commit()
    db_session.refresh(idea)

    assert idea.id is not None
    assert idea.tier == Tier.LARGE
    assert idea.key_catalysts == ["Deal wins"]


def test_create_ledger_entry(db_session):
    idea = Idea(
        symbol="INFY",
        name="Infosys",
        tier=Tier.LARGE,
        sector="IT",
        thesis="t",
        entry_range_low=1,
        entry_range_high=2,
        target_1=3,
        stop_loss=0.5,
        expected_holding_period="1 month",
        horizon_type=HorizonType.SWING,
        risk_reward=2.0,
        confidence_label=ConfidenceLabel.LOW,
        confidence_score=0.3,
        bear_case="b",
        invalidation_condition="i",
        data_timestamp=datetime.now(timezone.utc),
    )
    db_session.add(idea)
    db_session.commit()
    db_session.refresh(idea)

    entry = LedgerEntry(idea_id=idea.id, entry_price=1.5, target=3, stop=0.5, horizon="1 month")
    db_session.add(entry)
    db_session.commit()
    db_session.refresh(entry)

    assert entry.status == LedgerStatus.OPEN
    assert entry.idea.symbol == "INFY"


def test_setting_defaults_to_paper(db_session):
    setting = Setting()
    db_session.add(setting)
    db_session.commit()
    db_session.refresh(setting)

    assert setting.trading_mode.value == "paper"
    assert setting.kill_switch_enabled is False
