import pytest

from demoshop import main as demo
from tracepilot.agent import Call, TOOLS, Turn, investigate, observation_report, dispatch


class ChecksOnly:
    model = "scripted"

    def next_turn(self, results):
        assert not results
        return Turn([Call(name, {}) for name in reversed(TOOLS)])


@pytest.fixture(autouse=True)
def reset():
    yield
    demo.set_scenario(demo.Scenario(scenario="healthy"))


@pytest.mark.parametrize("case,phrase", [
    ("healthy", "sampled checkout succeeded"),
    ("slow_response", "exceeded the latency threshold"),
])
def test_observation_only(case, phrase):
    demo.set_scenario(demo.Scenario(scenario=case))
    for _ in range(105):
        demo.checkout()
    assert len(demo.state["logs"]) == 100
    run = investigate(ChecksOnly())
    assert run.status == "inconclusive" and run.report_origin == "backend_safeguard"
    assert phrase in run.report["summary"]
    assert run.report["possible_cause"] is None and run.report["confidence"] == "low"
    assert run.report["evidence_ids"] == [1, 2, 3]


def test_mixed_or_incomplete_data_cannot_trigger_healthy_summary():
    demo.set_scenario(demo.Scenario(scenario="healthy"))
    demo.checkout()
    steps = [dispatch(Call(name, {})) for name in TOOLS]
    assert observation_report(steps[:2]) is None
    steps[-1].result["entries"].append({"level": "error", "message": "unknown"})
    assert observation_report(steps) is None
