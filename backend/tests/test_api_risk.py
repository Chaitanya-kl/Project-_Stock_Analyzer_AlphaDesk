from datetime import datetime, timezone

from app.db.models import (
    ConfidenceLabel,
    HorizonType,
    Idea,
    LedgerEntry,
    LedgerStatus,
    Tier,
)


def test_circuit_breaker_status_allowed_with_no_history(client):
    response = client.get("/risk/circuit-breaker")
    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "allowed"
    assert body["trading_allowed"] is True


def test_circuit_breaker_status_reflects_real_losses(client, db_session):
    idea = Idea(
        symbol="RISKCO",
        name="Risk Co",
        tier=Tier.LARGE,
        sector="Test",
        thesis="t",
        entry_range_low=100,
        entry_range_high=105,
        target_1=120,
        stop_loss=90,
        expected_holding_period="2-6 weeks",
        horizon_type=HorizonType.SWING,
        risk_reward=2.0,
        confidence_label=ConfidenceLabel.MEDIUM,
        confidence_score=0.5,
        bear_case="b",
        invalidation_condition="i",
        data_timestamp=datetime.now(timezone.utc),
    )
    db_session.add(idea)
    db_session.commit()
    db_session.refresh(idea)

    patch = client.patch("/settings", json={"max_daily_loss_pct": 1.0})
    assert patch.status_code == 200

    db_session.add(
        LedgerEntry(
            idea_id=idea.id,
            entry_price=100,
            target=120,
            stop=90,
            quantity=10,
            horizon="2-6 weeks",
            status=LedgerStatus.STOPPED_OUT,
            outcome_pct=-5.0,
            closed_at=datetime.now(timezone.utc),
        )
    )
    db_session.commit()

    response = client.get("/risk/circuit-breaker")
    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "halted"
    assert body["trading_allowed"] is False
