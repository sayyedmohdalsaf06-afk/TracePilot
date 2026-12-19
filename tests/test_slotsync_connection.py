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
