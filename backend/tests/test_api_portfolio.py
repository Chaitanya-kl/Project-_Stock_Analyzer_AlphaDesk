def test_portfolio_review_reports_not_connected(client):
    response = client.get("/portfolio/review")
    assert response.status_code == 200
    body = response.json()
    assert body["broker_connected"] is False
    assert body["holdings_reviewed"] == 0
