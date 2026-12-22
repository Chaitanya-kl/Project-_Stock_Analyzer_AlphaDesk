def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["trading_mode"] in ("paper", "live")
    assert "not investment advice" in body["disclaimer"].lower()


def test_settings_get_and_patch(client):
    response = client.get("/settings")
    assert response.status_code == 200
    body = response.json()
    assert "trading_mode" in body

    patch_response = client.patch("/settings", json={"max_orders_per_day": 3})
    assert patch_response.status_code == 200
    assert patch_response.json()["max_orders_per_day"] == 3
