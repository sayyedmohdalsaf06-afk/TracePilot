"""Exercise five fictional incidents. No network or database access by default."""
import argparse
import json
from dataclasses import asdict
from pathlib import Path
from statistics import median

from demoshop import main as demo
from tracepilot.agent import Call, PROMPT_VERSION, TOOLS, Turn, investigate
from tracepilot.gemini import make_provider

CASES = {
    "database_failure": ("Orders fail at the final checkout step.", "healthy", "unreachable", "error"),
    "slow_response": ("Customers are waiting unusually long to place orders.", "healthy", "healthy", "warning"),
    "checkout_unavailable": ("The checkout page returns an error.", "unavailable", "healthy", "error"),
    "healthy": ("Is checkout still failing after an earlier complaint?", "healthy", "healthy", "info"),
    "insufficient_evidence": ("We received an order failure alert. What can we verify?", "unknown", "unknown", None),
}


class Fixture:
    """Request all checks and supply prepared reports for observed outages."""
    model = "Scripted demo"

    def next_turn(self, results):
        if not results:
            return Turn([Call(name, {}) for name in TOOLS])
        database = results[1][1]["result"]["database"] == "unreachable"
        return Turn([Call("submit_report", {
            "outcome": "completed",
            "summary": ("Checkout is running. The database is unreachable and one connection timed out."
                        if database else "Checkout is unavailable. The database reports healthy."),
            "possible_cause": ("Loss of database connectivity may be blocking orders."
                               if database else "Checkout service unavailability may explain the errors."),
            "confidence": "medium",
            "uncertainty": "The available checks cannot establish what triggered the outage.",
            "evidence_ids": [1, 2, 3],
            "next_checks": (["Check database availability.", "Test connectivity from checkout."]
                            if database else ["Inspect service restart events.", "Review recent deployments."]),
        })])


def run_case(case, live):
    problem, service, database, level = CASES[case]
    demo.set_scenario(demo.Scenario(scenario=case))
    demo.checkout()
    provider = make_provider("checkout", problem) if live else Fixture()
    try:
        run = investigate(provider)
    finally:
        if live:
            provider.close()
    checks = {step.tool: step.result for step in run.steps if step.status == "completed"}
    logs = checks.get("get_recent_logs", {}).get("entries", [])
    report = run.report or {}
    expected = {"completed", "inconclusive"} if case == "checkout_unavailable" else (
        {"completed"} if case == "database_failure" else {"inconclusive"})
    passed = (
        set(checks) == set(TOOLS)
        and checks["get_service_status"]["status"] == service
        and checks["get_database_status"]["database"] == database
        and [entry["level"] for entry in logs] == ([level] if level else [])
        and run.status in expected and bool(report.get("evidence_ids"))
        and (case != "slow_response" or "latency" in report["summary"].lower())
    )
    return dict(case=case, problem=problem, model=provider.model, prompt_version=PROMPT_VERSION,
                passed=passed, **asdict(run))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Use Gemini quota for five investigations")
    parser.add_argument("--output", type=Path, help="Write the run records to a new JSON file")
    args = parser.parse_args()
    rows = [run_case(case, args.live) for case in CASES]
    for row in rows:
        print(row["case"], row["status"], row["error"] or row["report_origin"], row["passed"])
    if args.output:
        with args.output.open("x") as file:
            json.dump(rows, file, indent=2)
    if args.live:
        print("Median duration (ms), including failures", median(row["duration_ms"] for row in rows))
    passed = sum(row["passed"] for row in rows)
    print("Structural checks", passed, "/", len(rows))
    return int(passed != len(rows))


if __name__ == "__main__":
    raise SystemExit(main())
