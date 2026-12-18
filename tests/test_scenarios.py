"""Reproducible evidence expectations for the five local development cases."""
import pytest

from demoshop import main as demo
from tracepilot.agent import Call, dispatch, insufficient_evidence_report


@pytest.mark.parametrize("scenario,http_status,service,database,level", [
    ("healthy", 200, "healthy", "healthy", "info"),
    ("database_failure", 503, "healthy", "unreachable", "error"),
    ("checkout_unavailable", 503, "unavailable", "healthy", "error"),
    ("slow_response", 200, "healthy", "healthy", "warning"),
    ("insufficient_evidence", 503, "unknown", "unknown", None),
])
def test_scenario_evidence(api_client, scenario, http_status, service, database, level):
    try:
        response = api_client.post("/demo/demo/scenario", json={"scenario": scenario})
        assert response.status_code == 200
        assert api_client.post("/demo/checkout").status_code == http_status
        steps = [dispatch(Call(name, {})) for name in (
            "get_service_status", "get_database_status", "get_recent_logs"
        )]
        assert all(step.status == "completed" for step in steps)
        assert steps[0].result["status"] == service
        assert steps[1].result["database"] == database
        entries = steps[2].result["entries"]
        assert [entry["level"] for entry in entries] == ([level] if level else [])
        assert (insufficient_evidence_report(steps) is not None) == (level is None)
    finally:
        demo.set_scenario(demo.Scenario(scenario="healthy"))
