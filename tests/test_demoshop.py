from fastapi.testclient import TestClient

from demoshop.main import app

client = TestClient(app)


def test_failure_produces_observable_evidence_and_reset_clears_it():
    assert client.post("/demo/scenario", json={"scenario": "healthy"}).status_code == 200
    assert client.post("/checkout").status_code == 200
    assert client.post("/demo/scenario", json={"scenario": "database_failure"}).status_code == 200
    assert client.post("/checkout").status_code == 503
    assert client.get("/health").json()["database"] == "unreachable"
    assert "Database connection timed out" in client.get("/logs").json()["entries"][0]["message"]
    assert client.post("/demo/scenario", json={"scenario": "healthy"}).status_code == 200
    assert client.get("/logs").json()["entries"] == []
    assert client.post("/checkout").status_code == 200


def test_invalid_scenario_and_log_limit_rejected():
    assert client.post("/demo/scenario", json={"scenario": "unknown"}).status_code == 422
    assert client.get("/logs?limit=0").status_code == 422


def test_slow_response_scenario_records_warning():
    assert client.post("/demo/scenario", json={"scenario": "slow_response"}).status_code == 200
    assert client.post("/checkout").json()["latency"] == "elevated"
    assert "latency" in client.get("/logs").json()["entries"][0]["message"]
    client.post("/demo/scenario", json={"scenario": "healthy"})
