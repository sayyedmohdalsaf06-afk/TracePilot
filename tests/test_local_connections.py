import pytest

from tracepilot import connections


@pytest.mark.parametrize("url", [
    "http://example.com/health", "http://127.0.0.1.evil.test/",
    "http://127.0.0.1:3000/?token=secret", "http://user:pass@localhost/",
    "http://169.254.169.254/latest", "https://localhost/", "http://localhost/#secret",
])
def test_only_local_urls_without_credentials_are_allowed(url):
    with pytest.raises(ValueError):
        connections.local_endpoint(url)


def test_connection_lifecycle_and_evidence(api_client, monkeypatch):
    client = api_client
    def probe(url):
        return {"endpoint": connections.local_endpoint(url), "status": "responding",
                "http_status": 200, "duration_ms": 1}
    monkeypatch.setattr(connections, "probe", probe)
    payload = {"name": "SlotSync", "endpoint": "http://localhost:3000/api/v1/workshops"}
    assert client.post("/connections/test", json=payload).json()["http_status"] == 200
    saved = client.post("/connections", json=payload)
    assert saved.status_code == 201
    connection = saved.json()
    assert connection["endpoint"] == "http://127.0.0.1:3000/api/v1/workshops"
    assert len(client.get("/connections").json()) == 1
    run = client.post(f"/local-connections/{connection['id']}/collect", json={"problem": "Check the catalog"})
    assert run.status_code == 201
    assert run.json()["service"] == "endpoint"
    assert run.json()["steps"][0]["result"]["http_status"] == 200
    assert client.delete(f"/connections/{connection['id']}").status_code == 204
    assert client.get("/connections").json() == []
    assert client.get(f"/investigations/{run.json()['id']}").status_code == 200
