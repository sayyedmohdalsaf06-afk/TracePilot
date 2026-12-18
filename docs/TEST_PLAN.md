# Verification, validation and evaluation plan

**Status:** Planned. No tests or benchmark results have been run.

## Acceptance and integration checks

| ID | Scenario | Expected result |
|---|---|---|
| T01 | Start with healthy demo services | Dashboard accurately shows the observed states |
| T02 | Activate and reset a simulated database failure | Demo status and logs change consistently and reset |
| T03 | Submit a valid investigation | A tracked investigation is created |
| T04 | Model requests an allowed or invalid tool | Allowed inputs execute; invalid tools or arguments are rejected and recorded |
| T05 | Database failure produces relevant evidence | Report references actual evidence and marks the cause as a suggestion |
| T06 | A tool times out or fails | Failure is visible; no fabricated successful check |
| T07 | Evidence is insufficient | Report is inconclusive |
| T08 | Restart or reload after a finished investigation | Persisted report and evidence can be reopened |
| T09 | Run fixture evaluation suite | Expected tool behavior and report criteria are checked reproducibly |
| T10 | Submit feedback | Review persists independently of the model report |

## Test layers

Use pytest unit tests for tool validation and status logic, integration tests for API and persistence, and UI checks for the central journey. Use deterministic model fixtures for repeatable checks without network or API fees. Run live Gemini checks separately only when credentials and quota are available; report them as passed, failed or skipped.

## Evaluation design

Create reviewed development scenarios covering service failure, database error, slowness, missing evidence, tool errors and misleading logs. Hold back distinct cases before tuning. Record the scenario version, code revision, provider/model, prompt, tools and settings. For every run retain tool trace, evidence, result, error and duration. Track provider-reported tokens only when available.

Report counts and denominators for relevant-evidence collection, human-reviewed supported diagnoses and appropriate inconclusive results. Keep errors and unreviewed cases visible. Avoid claiming accuracy from a handful of examples. A model judge is optional and must be checked against human-reviewed cases.

## Improvement experiment

Record baseline; inspect failed development cases; change one instruction or tool; rerun matched cases; inspect regressions; freeze the chosen version and evaluate held-out cases. Report unchanged or worse results too. Demonstration incidents are simulated and never represent production performance.

## Milestone 1 verification

The DemoShop tests cover healthy checkout, activating database_failure, HTTP 503, health evidence, generated log, reset, invalid scenario and invalid log limit. Two test functions passed when invoked directly in the development environment; pytest was unavailable there. Live Gemini, PostgreSQL, the dashboard and target Mac have not been tested. Later scenarios and T03–T10 remain planned.
