from app.api.routes import runs as runs_module
from app.db.models import RunStatus


def test_trigger_analysis_fails_fast_when_llm_not_configured(client, monkeypatch):
    def fake_get_llm_provider():
        raise RuntimeError("LLM_PROVIDER is not set in .env. Choose one of: anthropic, gemini, openai, openrouter.")

    monkeypatch.setattr(runs_module, "get_llm_provider", fake_get_llm_provider)

    response = client.post("/analysis/run")
    assert response.status_code == 400
    assert "LLM_PROVIDER" in response.json()["detail"]


def test_trigger_analysis_creates_run_and_executes_in_background(client, monkeypatch):
    calls = []

    class FakeStrategist:
        def __init__(self, db, llm):
            self.db = db

        def run_full_analysis(self, run):
            calls.append(run.id)
            run.status = RunStatus.COMPLETED
            self.db.commit()

    monkeypatch.setattr(runs_module, "get_llm_provider", lambda: object())
    monkeypatch.setattr(runs_module, "ChiefStrategist", FakeStrategist)

    response = client.post("/analysis/run")
    assert response.status_code == 202
    run_id = response.json()["id"]
    assert calls == [run_id]  # TestClient runs BackgroundTasks synchronously

    run_response = client.get(f"/runs/{run_id}")
    assert run_response.status_code == 200
    assert run_response.json()["status"] == "completed"


def test_list_runs_and_log_endpoint(client, monkeypatch):
    monkeypatch.setattr(runs_module, "get_llm_provider", lambda: object())

    class NoOpStrategist:
        def __init__(self, db, llm):
            self.db = db

        def run_full_analysis(self, run):
            run.status = RunStatus.COMPLETED
            self.db.commit()

    monkeypatch.setattr(runs_module, "ChiefStrategist", NoOpStrategist)

    create_response = client.post("/analysis/run")
    run_id = create_response.json()["id"]

    list_response = client.get("/runs")
    assert list_response.status_code == 200
    assert any(r["id"] == run_id for r in list_response.json())

    log_response = client.get(f"/runs/{run_id}/log")
    assert log_response.status_code == 200

    missing_log = client.get("/runs/999999/log")
    assert missing_log.status_code == 404
