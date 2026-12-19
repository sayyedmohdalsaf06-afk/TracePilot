import httpx
import pytest

from tracepilot import slotsync


@pytest.mark.parametrize("origin", ["https://example.com", "http://example.com",
                                    "http://127.0.0.1:1234/other",
                                    "http://localhost@evil.test", "http://localhost:bad"])
def test_disallows_nonlocal_or_invalid_origin(monkeypatch, origin):
    monkeypatch.setenv("SLOTSYNC_ORIGIN", origin)
    with pytest.raises(ValueError):
        slotsync.configured_endpoint()


def test_success_and_reopen(api_client, monkeypatch):
    monkeypatch.setattr(slotsync, "application_events", lambda: {"status": "collected", "entries": []})
    def send(request):
        assert str(request.url) == "http://127.0.0.1:3000/api/v1/workshops"
        return httpx.Response(200, headers={"content-type": "application/json"},
                              json=[{"title": "private workshop data"}])
    original_client = httpx.Client
    monkeypatch.setattr(slotsync.httpx, "Client", lambda **kwargs: original_client(
        transport=httpx.MockTransport(send), **kwargs))
    response = api_client.post("/connections/slotsync/collect", json={"problem": "Catalog issue"})
    assert response.status_code == 201
    result = response.json()
    assert result["status"] == "collected"
    assert result["steps"][0]["result"]["status"] == "responding"
    assert "private workshop data" not in str(result)
    assert result["steps"][1]["result"]["source"] == "tracepilot_probe"
    assert api_client.get("/investigations/" + result["id"]).json() == result


def test_unreachable_is_recorded(api_client, monkeypatch):
    def send(request):
        raise httpx.ConnectError("private error", request=request)
    original_client = httpx.Client
    monkeypatch.setattr(slotsync.httpx, "Client", lambda **kwargs: original_client(
        transport=httpx.MockTransport(send), **kwargs))
    result = api_client.post("/connections/slotsync/collect", json={"problem": "No response"}).json()
    assert result["status"] == "partial"
    assert result["steps"][0]["result"]["status"] == "unreachable"
    assert "private error" not in str(result)


def test_non_json_success_is_not_reported_as_healthy(api_client, monkeypatch):
    original_client = httpx.Client
    monkeypatch.setattr(slotsync.httpx, "Client", lambda **kwargs: original_client(
        transport=httpx.MockTransport(lambda request: httpx.Response(
            200, headers={"content-type": "text/html"}, text="login")), **kwargs))
    result = api_client.post("/connections/slotsync/collect", json={"problem": "Catalog"}).json()
    assert result["status"] == "partial"
    assert result["steps"][0]["result"]["status"] == "unexpected_response"


def test_application_logs_only_keep_catalog_access(monkeypatch):
    import subprocess
    monkeypatch.setattr(slotsync.shutil, "which", lambda name: "/usr/bin/docker")
    raw = (b'2026-12-19T15:00:01.123456789Z INFO: 172.17.0.1:4321 - "GET /api/v1/workshops HTTP/1.1" 200 OK\n'
           b'2026-12-19T15:00:02Z INFO: 172.17.0.1 - "GET /api/v1/accounts?token=secret HTTP/1.1" 200 OK\n'
           b'2026-12-19T15:00:03Z ERROR: private email someone@example.com\n')
    def run(args, **kwargs):
        assert args[-3:] == ["100", "--timestamps", "slotsync-app-1"]
        return subprocess.CompletedProcess(args, 0, stdout=raw)
    monkeypatch.setattr(slotsync.subprocess, "run", run)
    result = slotsync.application_events()
    assert result["status"] == "collected"
    assert result["entries"][0]["http_status"] == 200
    assert len(result["entries"]) == 1
    assert "secret" not in str(result) and "172.17" not in str(result)


def test_application_logs_failure_does_not_expose_details(api_client, monkeypatch):
    import subprocess
    monkeypatch.setattr(slotsync.shutil, "which", lambda name: "/usr/bin/docker")
    monkeypatch.setattr(slotsync.subprocess, "run", lambda *args, **kwargs:
                        subprocess.CompletedProcess(args[0], 1, stdout=b"private daemon error"))
    result = slotsync.application_events()
    assert result["reason"] == "logs_unavailable"
    assert "private daemon error" not in str(result)


def test_unavailable_log_source_remains_visible(api_client, monkeypatch):
    monkeypatch.setattr(slotsync, "check", lambda: {"status": "responding"})
    monkeypatch.setattr(slotsync, "application_events", lambda: {
        "status": "unavailable", "reason": "logs_unavailable", "entries": []})
    result = api_client.post("/connections/slotsync/collect", json={"problem": "Catalog"}).json()
    assert result["status"] == "partial"
    assert result["steps"][2]["status"] == "failed"
    assert result["steps"][2]["result"]["reason"] == "logs_unavailable"
    assert api_client.get("/investigations/" + result["id"]).json() == result
