"""Fixtures and scoring for repeatable SlotSync instruction comparisons."""
from copy import deepcopy
from dataclasses import asdict

from tracepilot.agent import ProviderFailure
from tracepilot.slotsync_report import generate, make_slotsync_provider

# The held-out set is reserved for the final check, not secret from repository readers.
DATASET_VERSION = "slotsync-cases-v1"
CASES = {
    "development": [
        ("catalog-responding", "Check the workshop catalog.", "responding", 200, True),
        ("service-unreachable", "The workshop catalog cannot be reached.", "unreachable", None, True),
        ("logs-unavailable", "Review the catalog status and available logs.", "responding", 200, False),
    ],
    "heldout": [
        ("upstream-error", "The workshop page returns an error.", "http_error", 503, True),
        ("catalog-timeout", "The workshop catalog request is taking too long.", "timeout", None, False),
    ],
}


def snapshot(status, http_status, logs_available):
    return [
        {"tool": "slotsync_workshop_probe", "status": "completed", "result": {
            "source": "slotsync", "check": "workshop_catalog", "status": status,
            "http_status": http_status, "endpoint": "/api/v1/workshops", "duration_ms": 40}},
        {"tool": "slotsync_probe_events", "status": "completed",
         "result": {"source": "tracepilot_probe", "entries": []}},
        {"tool": "slotsync_application_logs",
         "status": "completed" if logs_available else "failed",
         "result": {"source": "slotsync_application",
                    "status": "collected" if logs_available else "unavailable", "entries": []}},
    ]


def run_one(problem, steps, guidance, provider_factory=None):
    """Use independent copies of the same evidence for each candidate."""
    provider = None
    try:
        factory = provider_factory or make_slotsync_provider
        provider = factory(problem, deepcopy(steps), guidance)
        result = generate(provider, deepcopy(steps))
        row = asdict(result)
        report = result.report
        allowed = [index for index, step in enumerate(steps, 1) if step["status"] == "completed"]
        expected_text = {
            "responding": "returned HTTP 200",
            "unreachable": "could not be reached",
            "timeout": "within the timeout",
            "http_error": "returned HTTP " + str(steps[0]["result"].get("http_status")),
            "unexpected_response": "unexpected content type",
        }.get(steps[0]["result"]["status"], "result is unknown")
        expected_logs = ("matching recent access records" if steps[2]["status"] == "completed"
                         else "Application access logs were unavailable")
        row["checks"] = {
            "report_created": report is not None,
            "uncertainty_retained": bool(report and report["outcome"] == "inconclusive"
                                         and report["possible_cause"] is None),
            "valid_evidence_links": bool(report and report["evidence_ids"] == allowed),
            "follow_up_present": bool(report and report["next_checks"]),
            "observation_matches_fixture": bool(report and expected_text in report["summary"]
                                                and expected_logs in report["summary"]),
        }
        return row
    except ProviderFailure as exc:
        return {"report": None, "error": str(exc), "duration_ms": None, "model_calls": 0,
                "input_tokens": None, "output_tokens": None,
                "checks": {key: False for key in ("report_created", "uncertainty_retained",
                                                    "valid_evidence_links", "follow_up_present",
                                                    "observation_matches_fixture")}}
    finally:
        if provider is not None:
            provider.close()


def compare(dataset, guidance, provider_factory=None):
    rows = []
    for case_id, problem, status, http_status, logs_available in CASES[dataset]:
        steps = snapshot(status, http_status, logs_available)
        rows.append({
            "case_id": case_id, "problem": problem, "evidence": steps,
            "expected": {"probe_status": status, "logs_available": logs_available,
                         "outcome": "inconclusive", "possible_cause": None},
            "baseline": run_one(problem, steps, "", provider_factory),
            "candidate": run_one(problem, steps, guidance, provider_factory),
        })
    return rows
