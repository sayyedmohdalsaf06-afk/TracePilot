from collections import deque

import pytest

from demoshop import main as demo
from tracepilot.agent import Call, MAX_TOOL_CALLS, ProviderFailure, Turn, investigate


class ScriptedProvider:
    model = "test-fixture"

    def __init__(self, *turns):
        self.turns = deque(turns)
        self.results = []
        self.closed = False

    def next_turn(self, results):
        self.results.append(results)
        turn = self.turns.popleft()
        if isinstance(turn, Exception):
            raise turn
        return Turn(turn, 10, 5)

    def close(self):
        self.closed = True


def report(**changes):
    fields = {
        "outcome": "completed",
        "summary": "Checkout cannot reach the database.",
        "possible_cause": "Database connectivity failure.",
        "evidence_ids": [1, 2],
        "confidence": "medium",
        "uncertainty": "Underlying network cause is not established.",
        "next_checks": ["Inspect database connectivity."],
    }
    return Call("submit_report", fields | changes)


@pytest.fixture(autouse=True)
def reset_demo():
    demo.set_scenario(demo.Scenario(scenario="healthy"))
    yield
    demo.set_scenario(demo.Scenario(scenario="healthy"))


def test_dynamic_calls_and_report():
    demo.set_scenario(demo.Scenario(scenario="database_failure"))
    demo.checkout()
    provider = ScriptedProvider(
        [Call("get_database_status", {})],
        [Call("get_recent_logs", {"limit": 10})],
        [report()],
    )
    run = investigate(provider)
    assert run.status == "completed"
    assert run.report["evidence_ids"] == [1, 2]
    assert run.report_origin == "model"
    assert [step.tool for step in run.steps] == ["get_database_status", "get_recent_logs"]
    assert provider.results[1][0][1]["result"]["database"] == "unreachable"
    assert run.input_tokens == 30 and run.output_tokens == 15
    assert run.model_calls == 3


def test_inconclusive_when_evidence_missing():
    demo.set_scenario(demo.Scenario(scenario="insufficient_evidence"))
    run = investigate(ScriptedProvider(
        [Call("get_database_status", {}), Call("get_recent_logs", {})],
        [report(outcome="inconclusive", possible_cause=None, confidence="low", summary="Not enough evidence")],
    ))
    assert run.status == "inconclusive"
    assert run.report["possible_cause"] is None


def test_rejects_unsupported_conclusion():
    demo.set_scenario(demo.Scenario(scenario="insufficient_evidence"))
    run = investigate(ScriptedProvider(
        [Call("get_database_status", {}), Call("get_recent_logs", {})],
        [report()],
    ))
    assert run.error == "invalid_report" and run.report is None


def test_rejects_unknown_tools_and_invalid_arguments():
    provider = ScriptedProvider(
        [Call("delete_database", {}), Call("get_recent_logs", {"limit": 999})],
        [report(outcome="inconclusive", possible_cause=None, confidence="low", evidence_ids=[])],
    )
    run = investigate(provider)
    assert [step.status for step in run.steps] == ["rejected", "rejected"]
    assert run.status == "inconclusive"


def test_failed_tool_is_not_valid_evidence(monkeypatch):
    def broken():
        raise RuntimeError("private details")

    from tracepilot import agent
    monkeypatch.setitem(agent.TOOLS, "get_database_status", (agent.EmptyArgs, broken, "test"))
    run = investigate(ScriptedProvider(
        [Call("get_database_status", {})],
        [report(evidence_ids=[1])],
    ))
    assert run.steps[0].result == {"error": "tool_failed"}
    assert run.error == "invalid_report"


def test_tool_budget_enforced():
    run = investigate(ScriptedProvider(
        *([[Call("get_service_status", {})]] * (MAX_TOOL_CALLS + 1)),
    ))
    assert len(run.steps) == MAX_TOOL_CALLS
    assert run.error == "tool_budget_exhausted"


def test_provider_failure_preserves_prior_evidence():
    run = investigate(ScriptedProvider(
        [Call("get_service_status", {})],
        ProviderFailure("provider_rate_limited"),
    ))
    assert len(run.steps) == 1 and run.status == "failed"
    assert run.error == "provider_rate_limited"
    assert run.input_tokens is None


def test_agent_endpoint_persists_report_and_steps(monkeypatch, api_client):
    from tracepilot import main
    demo.set_scenario(demo.Scenario(scenario="database_failure"))
    demo.checkout()
    provider = ScriptedProvider(
        [Call("get_database_status", {}), Call("get_recent_logs", {})],
        [report()],
    )
    monkeypatch.setattr(main, "make_provider", lambda *args: provider)
    response = api_client.post("/investigations", json={
        "service": "checkout", "problem": "Failed orders", "mode": "agent",
    })
    assert response.status_code == 201
    result = response.json()
    assert result["status"] == "completed"
    assert result["agent_metadata"]["model"] == "test-fixture"
    assert result["steps"][0]["evidence_id"] == 1
    assert api_client.get("/investigations/" + result["id"]).json() == result
    assert provider.closed


def test_unconfigured_agent_returns_503(monkeypatch, api_client):
    from tracepilot import main
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    response = api_client.post("/investigations", json={
        "service": "checkout", "problem": "Failed orders", "mode": "agent",
    })
    assert response.status_code == 503
    assert response.json()["detail"] == "gemini_not_configured"


def test_all_unknown_checks_stop_with_explicit_safeguard():
    demo.set_scenario(demo.Scenario(scenario="insufficient_evidence"))
    provider = ScriptedProvider([
        Call("get_service_status", {}),
        Call("get_database_status", {}),
        Call("get_recent_logs", {}),
    ])
    run = investigate(provider)
    assert run.status == "inconclusive"
    assert run.report_origin == "backend_safeguard"
    assert run.report["possible_cause"] is None
    assert run.report["confidence"] == "low"
    assert run.report["evidence_ids"] == [1, 2, 3]
    assert run.model_calls == 1 and run.error is None


def test_safeguard_does_not_override_a_failed_check(monkeypatch):
    from tracepilot import agent
    def broken():
        raise RuntimeError("tool failure")
    monkeypatch.setitem(agent.TOOLS, "get_service_status", (agent.EmptyArgs, broken, "test"))
    demo.set_scenario(demo.Scenario(scenario="insufficient_evidence"))
    run = investigate(ScriptedProvider(
        [Call("get_service_status", {}), Call("get_database_status", {}), Call("get_recent_logs", {})],
        ProviderFailure("provider_timeout"),
    ))
    assert run.status == "failed"
    assert run.report_origin is None
    assert run.error == "provider_timeout"


def test_latency_report_repaired_without_rerunning_checks():
    demo.set_scenario(demo.Scenario(scenario="slow_response"))
    demo.checkout()
    provider = ScriptedProvider(
        [Call("get_service_status", {}), Call("get_database_status", {}), Call("get_recent_logs", {})],
        [report(outcome="inconclusive", confidence="high", possible_cause=None)],
        [report(outcome="inconclusive", confidence="low", possible_cause=None,
                summary="Checkout latency exceeded threshold.", evidence_ids=[3])],
    )
    run = investigate(provider)
    assert run.status == "inconclusive" and run.report_origin == "model"
    assert run.report_retries == 1 and run.model_calls == 3
    assert run.error is None and len(run.steps) == 3
    assert provider.results[-1][0][1]["allowed_evidence_ids"] == [1, 2, 3]
    assert run.input_tokens == 30 and run.output_tokens == 15


def test_second_invalid_report_remains_failed():
    run = investigate(ScriptedProvider(
        [Call("get_recent_logs", {}), Call("get_service_status", {})],
        [report(evidence_ids=[999])],
        [report(evidence_ids=[999])],
    ))
    assert run.error == "invalid_report" and run.report is None
    assert run.validation_issue == "invalid evidence citation" and run.report_retries == 1


def test_correction_cannot_request_more_checks_or_echo_raw_data():
    provider = ScriptedProvider(
        [Call("get_service_status", {})],
        [report(confidence="sensitive input")],
        [Call("get_recent_logs", {})],
    )
    run = investigate(provider)
    assert run.error == "invalid_report_call" and len(run.steps) == 1
    assert run.validation_issue == "Invalid report fields: confidence"
    assert "sensitive input" not in str(provider.results)
