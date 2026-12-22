from datetime import datetime, timezone

from app.db.models import (
    ConfidenceLabel,
    HorizonType,
    Idea,
    LedgerEntry,
    LedgerStatus,
    Tier,
)


def _make_idea(db_session, symbol: str, tier: Tier, run_id=None) -> Idea:
    idea = Idea(
        run_id=run_id,
        symbol=symbol,
        name=symbol,
        tier=tier,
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
    return idea


def test_list_ideas_filters_by_tier(client, db_session):
    _make_idea(db_session, "LARGECO", Tier.LARGE, run_id=1)
    _make_idea(db_session, "SMALLCO", Tier.SMALL, run_id=1)

    response = client.get("/ideas", params={"tier": "Large"})
    assert response.status_code == 200
    symbols = [i["symbol"] for i in response.json()]
    assert "LARGECO" in symbols
    assert "SMALLCO" not in symbols


def test_get_idea_detail_and_404(client, db_session):
    idea = _make_idea(db_session, "DETAILCO", Tier.MID, run_id=2)

    ok = client.get(f"/ideas/{idea.id}")
    assert ok.status_code == 200
    assert ok.json()["symbol"] == "DETAILCO"

    missing = client.get("/ideas/999999")
    assert missing.status_code == 404


def test_ledger_list_and_stats(client, db_session):
    idea = _make_idea(db_session, "LEDGERCO", Tier.LARGE, run_id=3)
    entry = LedgerEntry(idea_id=idea.id, entry_price=100, target=120, stop=90, horizon="2-6 weeks")
    db_session.add(entry)
    db_session.commit()

    ledger_response = client.get("/ledger")
    assert ledger_response.status_code == 200
    assert any(e["symbol"] == "LEDGERCO" for e in ledger_response.json())

    stats_response = client.get("/ledger/stats")
    assert stats_response.status_code == 200
    tiers = [s["tier"] for s in stats_response.json()]
    assert set(tiers) == {"Large", "Mid", "Small"}


def test_ledger_weekly_pnl_reflects_real_realized_pnl(client, db_session):
    idea = _make_idea(db_session, "WEEKLYCO", Tier.LARGE, run_id=4)
    entry = LedgerEntry(
        idea_id=idea.id,
        entry_price=100,
        target=120,
        stop=90,
        quantity=50,
        horizon="2-6 weeks",
        status=LedgerStatus.TARGET_HIT,
        outcome_pct=10.0,
        closed_at=datetime.now(timezone.utc),
    )
    db_session.add(entry)
    db_session.commit()

    patch = client.patch("/settings", json={"weekly_income_target_rupees": 400.0})
    assert patch.status_code == 200

    response = client.get("/ledger/weekly-pnl", params={"weeks": 2})
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert body[0]["realized_pnl_rupees"] == 500.0  # 10% of 100 * 50 shares
    assert body[0]["target_met"] is True
    assert body[0]["target_rupees"] == 400.0


def test_watchlist_crud(client):
    create = client.post("/watchlist", json={"symbol": "tcs", "note": "watching for pullback"})
    assert create.status_code == 201
    item = create.json()
    assert item["symbol"] == "TCS"

    duplicate = client.post("/watchlist", json={"symbol": "TCS"})
    assert duplicate.status_code == 409

    listing = client.get("/watchlist")
    assert any(i["symbol"] == "TCS" for i in listing.json())

    delete = client.delete(f"/watchlist/{item['id']}")
    assert delete.status_code == 204

    missing_delete = client.delete(f"/watchlist/{item['id']}")
    assert missing_delete.status_code == 404
