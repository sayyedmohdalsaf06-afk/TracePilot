from collections import deque

import pytest

from tracepilot.agent import Call, ProviderFailure, Turn
from tracepilot.slotsync_report import generate


class Provider:
    model = "fixture-model"
    timeout_ms = 60000
    thinking_level = "LOW"

    def __init__(self, turns):
        self.turns = deque(turns)
        self.closed = False

    def next_turn(self, results):
        assert results == []
        turn = self.turns.popleft()
        if isinstance(turn, Exception):
            raise turn
        return turn

    def close(self):
        self.closed = True


def good_turn():
    return Turn([Call("submit_suggestions", {"next_checks": ["Check the service logs."]})], 100, 20)


@pytest.fixture
def observations(monkeypatch):
    from tracepilot import slotsync

    def configure(status, logs_available=True):
        monkeypatch.setattr(slotsync, "check", lambda: {
            "source": "slotsync", "check": "workshop_catalog", "status": status,
            "http_status": 200 if status == "responding" else None,
            "duration_ms": 1,
        })
        monkeypatch.setattr(slotsync, "recent_probe_events", lambda: {
            "source": "tracepilot_probe", "entries": []})
        monkeypatch.setattr(slotsync, "application_events", lambda: {
            "source": "slotsync_application",
            "status": "collected" if logs_available else "unavailable",
            "entries": [{"message": "Workshop catalog HTTP 200", "http_status": 200}] if logs_available else [],
        })
    return configure


@pytest.mark.parametrize(("status", "logs_available", "expected", "ids"), [
    ("responding", True, "returned HTTP 200", [1, 2, 3]),
    ("unreachable", True, "could not be reached", [1, 2, 3]),
    ("unreachable", False, "Application access logs were unavailable", [1, 2]),
])
def test_agent_report_and_review_persist(api_client, monkeypatch, observations, status, logs_available, expected, ids):
    from tracepilot import main

    observations(status, logs_available)
    provider = Provider([good_turn()])
    sent = []
    def make(problem, evidence):
        sent.append((problem, evidence))
        return provider
    monkeypatch.setattr(main, "make_slotsync_provider", make)
    response = api_client.post("/connections/slotsync/collect", json={
        "problem": "Workshop catalog not responding", "mode": "agent"})
    assert response.status_code == 201
    result = response.json()
    assert result["status"] == "inconclusive"
    assert result["report"]["possible_cause"] is None
    assert result["report"]["confidence"] == "low"
    assert result["report"]["evidence_ids"] == ids
    assert expected in result["report"]["summary"]
    assert result["agent_metadata"]["report_origin"] == "backend_with_model_suggestions"
    assert provider.closed and len(sent[0][1]) == 3
    review = api_client.put(f'/investigations/{result["id"]}/review', json={
        "verdict": "supported", "note": "Matches the evidence."})
    assert review.status_code == 200
    assert api_client.get(f'/investigations/{result["id"]}').json()["review"]["verdict"] == "supported"


@pytest.mark.parametrize("turn", [
    Turn([], 10, 5),
    Turn([Call("submit_suggestions", {"next_checks": []})], 10, 5),
    ProviderFailure("provider_timeout"),
])
def test_provider_failure_preserves_observations(api_client, monkeypatch, observations, turn):
    from tracepilot import main

    observations("unreachable")
    provider = Provider([turn])
    monkeypatch.setattr(main, "make_slotsync_provider", lambda *args: provider)
    result = api_client.post("/connections/slotsync/collect", json={
        "problem": "Check catalog", "mode": "agent"}).json()
    assert result["status"] == "failed" and result["report"] is None
    assert result["agent_metadata"]["error"] in {"invalid_report", "invalid_report_call", "provider_timeout"}
    assert len(result["steps"]) == 3 and provider.closed
    assert api_client.get(f'/investigations/{result["id"]}').json() == result


def test_provider_configuration_failure_still_saves_evidence(api_client, monkeypatch, observations):
    from tracepilot import main

    observations("responding")
    def fail(*args):
        raise ProviderFailure("gemini_not_configured")
    monkeypatch.setattr(main, "make_slotsync_provider", fail)
    result = api_client.post("/connections/slotsync/collect", json={
        "problem": "Check catalog", "mode": "agent"}).json()
    assert result["status"] == "failed"
    assert result["agent_metadata"]["error"] == "gemini_not_configured"
    assert len(result["steps"]) == 3


def test_invalid_suggestions_are_not_included():
    steps = [{"status": "completed", "result": {"status": "responding"}},
             {"status": "completed", "result": {}},
             {"status": "failed", "result": {}}]
    provider = Provider([Turn([Call("submit_suggestions", {"next_checks": [""]})])])
    result = generate(provider, steps)
    assert result.report is None and result.error == "invalid_report"


def test_sdk_uses_snapshot_and_only_suggestion_tool(monkeypatch):
    from tracepilot.slotsync_report import SlotSyncProvider
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        monkeypatch.delenv(key, raising=False)
    provider = SlotSyncProvider("fixture-key", "gemini-3.1-flash-lite", "Check catalog",
                                [{"tool": "slotsync_workshop_probe", "result": {"status": "unreachable"}}])
    try:
        assert [tool.name for tool in provider.config.tools[0].function_declarations] == ["submit_suggestions"]
        text = provider.history[0].parts[0].text
        assert "slotsync_workshop_probe" in text and "unreachable" in text
        assert "Check catalog" in text
    finally:
        provider.close()
