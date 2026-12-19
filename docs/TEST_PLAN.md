# Verification, validation and evaluation plan

**Status:** Phase 1 and Phase 2 core checks completed; Phase 3 UI smoke checks and repeatable scenario checks completed locally. One [live development pass](RELEASE.md#live-benchmark) is recorded. Repeated and held-out runs remain open.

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

## Phase 1 and Phase 2 verification

The offline suite contains 20 passing tests, including scenario simulation, request validation, read-only tool dispatch, rejected inputs, execution limits, provider errors, evidence reference validation, report persistence and the insufficient-evidence safeguard. Phase 1 PostgreSQL storage and Phase 2 migration and report storage were verified on the target Mac. Live model-generated database-failure and backend-generated inconclusive reports were observed using Gemini 3.1 Flash-Lite; the model diagnosis still contained an unsupported inference about empty logs. See [Phase 1](../PHASE1.md) and [Phase 2](../PHASE2.md) for actual results. Repeated live evaluation of the remaining scenarios, held-out cases and restart recovery checks remain open. Do not treat offline scripted outputs or the development acceptance runs as measures of general model accuracy.

## Phase 3 verification

See [Dashboard and evaluation](DASHBOARD.md) for browser coverage and remaining work. The local suite now contains 33 Python tests and six frontend tests. Run `python -m pytest -q tests/test_scenarios.py` for the five deterministic evidence cases. These cover simulated signals independently of Gemini. The local review API tests verify edits preserve reports and reject invalid verdicts, missing records and absent reports. The frontend tests cover missing data, review counts and median latency including failed agent runs.

See [release checks](RELEASE.md) for matched scenarios and the difference between structural and human review.
