import copy
from collections import deque

from tracepilot.agent import Call, ProviderFailure, Turn
from tracepilot.evaluation import CASES, compare


class Provider:
    model = "fixture-model"

    def __init__(self, calls):
        self.turns = deque(calls)
        self.closed = False

    def next_turn(self, results):
        turn = self.turns.popleft()
        if isinstance(turn, Exception):
            raise turn
        return turn

    def close(self):
        self.closed = True


def test_matched_cases_keep_failure_and_snapshot():
    calls = []
    def factory(problem, steps, guidance):
        calls.append((problem, copy.deepcopy(steps), guidance))
        if guidance:
            return Provider([ProviderFailure("provider_timeout")])
        return Provider([Turn([Call("submit_suggestions", {"next_checks": ["Check the local service."]})], 10, 3)])
    rows = compare("development", "Prefer local checks.", factory)
    assert len(rows) == len(CASES["development"])
    for index, row in enumerate(rows):
        assert calls[index * 2][1] == calls[index * 2 + 1][1] == row["evidence"]
        assert row["baseline"]["checks"]["report_created"] is True
        assert row["candidate"]["error"] == "provider_timeout"
        assert row["candidate"]["checks"]["report_created"] is False


def test_proposal_comparison_review_adoption_and_reset(api_client, monkeypatch):
    from tracepilot import main, slotsync
    from tracepilot import gemini

    monkeypatch.setattr(slotsync, "check", lambda: {"status": "unreachable", "http_status": None})
    monkeypatch.setattr(slotsync, "recent_probe_events", lambda: {"entries": []})
    monkeypatch.setattr(slotsync, "application_events", lambda: {"status": "collected", "entries": []})
    provider = Provider([Turn([Call("submit_suggestions", {"next_checks": ["Check the app."]})], 5, 2)])
    monkeypatch.setattr(main, "make_slotsync_provider", lambda *args: provider)
    investigation = api_client.post("/connections/slotsync/collect", json={"problem": "Catalog", "mode": "agent"}).json()
    api_client.put(f'/investigations/{investigation["id"]}/review', json={
        "verdict": "needs_revision", "note": "Prefer checks relevant to local Docker."})
    proposal_provider = Provider([Turn([Call("submit_proposal", {"guidance": "Prefer local Docker checks."})])])
    monkeypatch.setattr(main, "make_proposal_provider", lambda notes: proposal_provider)
    result = api_client.post("/improvements/proposals", json={"feedback_ids": [investigation["id"]]})
    assert result.status_code == 201
    proposal = result.json()
    assert proposal["status"] == "draft" and proposal_provider.closed
    assert proposal["feedback_snapshot"][0]["note"] == "Prefer checks relevant to local Docker."
    assert api_client.put(f'/improvements/proposals/{proposal["id"]}/adopt').status_code == 409

    monkeypatch.setattr(gemini, "provider_settings", lambda: ("key", "fixture-model"))
    def factory(problem, steps, guidance):
        return Provider([Turn([Call("submit_suggestions", {"next_checks": ["Inspect the container."]})], 10, 4)])
    monkeypatch.setattr("tracepilot.evaluation.make_slotsync_provider", factory)
    comparison = api_client.post(f'/improvements/proposals/{proposal["id"]}/compare',
                                 json={"dataset": "development"}).json()
    assert len(comparison["results"]) == 3
    assert comparison["dataset_version"] == "slotsync-cases-v1"
    assert comparison["configuration"]["candidate_guidance"] == proposal["guidance"]
    assert comparison["results"][0]["baseline"]["checks"]["valid_evidence_links"]
    review = api_client.put(f'/improvements/comparisons/{comparison["id"]}/review', json={
        "case_id": comparison["results"][0]["case_id"], "variant": "candidate",
        "verdict": "needs_revision", "note": "Too general."})
    assert review.status_code == 200
    assert review.json()["results"][0]["candidate"]["review"]["note"] == "Too general."
    assert api_client.put(f'/improvements/proposals/{proposal["id"]}/adopt').json()["status"] == "active"

    used = []
    def active_provider(*args):
        used.append(args[-1])
        return Provider([Turn([Call("submit_suggestions", {"next_checks": ["Inspect the container."]})], 10, 4)])
    monkeypatch.setattr(main, "make_slotsync_provider", active_provider)
    active_run = api_client.post("/connections/slotsync/collect", json={"problem": "Catalog", "mode": "agent"}).json()
    assert used == ["Prefer local Docker checks."]
    assert active_run["agent_metadata"]["guidance_id"] == proposal["id"]
    assert api_client.put("/improvements/baseline").json()["status"] == "baseline"
    assert api_client.get("/improvements").json()["proposals"][0]["status"] == "draft"
    feedback = api_client.get("/improvements").json()["feedback"]
    comparison_review = next(item for item in feedback if item["id"].startswith("comparison:"))
    assert comparison_review["note"] == "Too general."
    captured = []
    def proposal_from_comparison(notes):
        captured.extend(notes)
        return Provider([Turn([Call("submit_proposal", {"guidance": "Avoid unsupported assumptions."})])])
    monkeypatch.setattr(main, "make_proposal_provider", proposal_from_comparison)
    updated = api_client.post("/improvements/proposals", json={"feedback_ids": [comparison_review["id"]]})
    assert updated.status_code == 201
    assert captured[0]["note"] == "Too general."
    assert updated.json()["feedback_snapshot"] == captured


def test_cannot_adopt_failed_comparison(api_client, monkeypatch):
    from tracepilot import main, slotsync, gemini
    monkeypatch.setattr(slotsync, "check", lambda: {"status": "unreachable", "http_status": None})
    monkeypatch.setattr(slotsync, "recent_probe_events", lambda: {"entries": []})
    monkeypatch.setattr(slotsync, "application_events", lambda: {"status": "collected", "entries": []})
    monkeypatch.setattr(main, "make_slotsync_provider", lambda *args: Provider([
        Turn([Call("submit_suggestions", {"next_checks": ["Check service."]})])]))
    run = api_client.post("/connections/slotsync/collect", json={"problem": "Catalog", "mode": "agent"}).json()
    api_client.put(f'/investigations/{run["id"]}/review', json={"verdict": "needs_revision", "note": "Be specific."})
    monkeypatch.setattr(main, "make_proposal_provider", lambda notes: Provider([
        Turn([Call("submit_proposal", {"guidance": "Be specific."})])]))
    proposal = api_client.post("/improvements/proposals", json={"feedback_ids": [run["id"]]}).json()
    monkeypatch.setattr(gemini, "provider_settings", lambda: ("key", "model"))
    monkeypatch.setattr("tracepilot.evaluation.make_slotsync_provider", lambda *args: Provider([
        ProviderFailure("provider_timeout")]))
    result = api_client.post(f'/improvements/proposals/{proposal["id"]}/compare', json={"dataset": "development"})
    assert result.status_code == 201
    assert all(not row["candidate"]["checks"]["report_created"] for row in result.json()["results"])
    assert api_client.put(f'/improvements/proposals/{proposal["id"]}/adopt').status_code == 409


def test_proposal_rejects_missing_or_unreviewed_feedback(api_client):
    response = api_client.post("/improvements/proposals", json={"feedback_ids": ["missing"]})
    assert response.status_code == 422
    assert api_client.get("/improvements").json()["proposals"] == []


def test_reserved_cases_are_disjoint_from_development():
    development_ids = {case[0] for case in CASES["development"]}
    reserved_ids = {case[0] for case in CASES["heldout"]}
    assert development_ids.isdisjoint(reserved_ids)
