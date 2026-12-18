import os
from pathlib import Path
from tempfile import TemporaryDirectory

tmp = TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(tmp.name) / "test.db")

from fastapi.testclient import TestClient
from tracepilot.main import Base, app, engine

Base.metadata.create_all(engine)
client = TestClient(app)


def test_evidence_persists_and_reopens():
    client.post("/demo/demo/scenario", json={"scenario": "database_failure"})
    client.post("/demo/checkout")
    response = client.post("/investigations", json={"service": "checkout", "problem": "Checkout failed"})
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "collected"
    assert data["steps"][0]["result"]["database"] == "unreachable"
    assert "timed out" in data["steps"][1]["result"]["entries"][0]["message"]
    assert client.get("/investigations/" + data["id"]).json() == data
    assert client.get("/investigations").status_code == 200


def test_validation_and_missing_id():
    assert client.post("/investigations", json={"service": "bad", "problem": "x"}).status_code == 422
    assert client.post("/investigations", json={"service": "checkout", "problem": " "}).status_code == 422
    assert client.get("/investigations/missing").status_code == 404
