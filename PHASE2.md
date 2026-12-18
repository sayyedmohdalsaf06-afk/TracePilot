# Phase 2 — Agent-directed investigation

## Scope and design

The agent works only with the fictional DemoShop checkout service. It uses a small Python loop and the Google Gen AI SDK, without a separate agent framework. The model selects read-only checks and receives actual results. It cannot set demo scenarios, execute commands, modify databases or perform remediation.

| Tool | Parameters | Result |
|---|---|---|
| get_service_status | None | Checkout process status |
| get_database_status | None | Simulated database connectivity |
| get_recent_logs | Optional limit, integer 1–100 | Recent checkout logs |
| submit_report | Structured report | Final result; does not access infrastructure |

The dispatcher validates arguments, rejects unlisted tools and records accepted/rejected/failed checks. Evidence identifiers are 1-based ordinals within an investigation. Reports must cite completed checks; unknown-only evidence cannot support a completed report. The report contains a summary, possible cause (or null), confidence label, uncertainty and suggested next checks. When all three checks complete with explicitly unknown health/connectivity and an empty log result, the backend terminates safely with an inconclusive report and records report_origin=backend_safeguard. Other accepted reports record report_origin=model; failures remain distinct. Confidence is qualitative and uncalibrated; reference validation does not prove semantic correctness. Human review is required.

## Limits

At most five requested checks and six model calls per investigation, including rejected checks. An oversized batch is rejected before execution. The SDK uses a 60-second HTTP timeout per request and one attempt; max output is 4096 tokens per call. Gemini 3.x models use low thinking level to suit the lightweight investigation workload. These are code constants, not a hard overall wall-clock deadline. Tools are local in-memory lookups; there are no external tool calls or separate tool timeouts. The API is synchronous and persists results when a run ends. In-flight progress, interruption recovery, authentication and shared deployment are outside this phase.

Only fictional incident descriptions and synthetic tool outputs should be submitted to Gemini. Never enter credentials or real company data. Keys are environment variables and never written to the database. Model access, limits and pricing depend on the account; select an accessible function-calling model before testing.

## Setup

From the repository root, activate the existing virtual environment, install dependencies and run the additive migration:

```bash
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
docker compose up -d
export DATABASE_URL="postgresql+psycopg://tracepilot:local-only@localhost:5433/tracepilot"
alembic upgrade head
python -m pytest -q
```

Set `GEMINI_API_KEY` privately in the server terminal, and set `GEMINI_MODEL` to the exact model ID available to your account. Do not commit credentials. Start `uvicorn tracepilot.main:app --reload` on localhost. Open `http://127.0.0.1:8000/docs`. To use Phase 1 without configured Gemini, omit mode or use collect.

## API contract

`POST /investigations` accepts the existing service and problem fields plus an optional mode (`collect` by default, `agent` for Gemini).

```json
{"service":"checkout","problem":"Customers cannot complete checkout.","mode":"agent"}
```

Use DemoShop at `http://127.0.0.1:8000/demo/docs` to activate a scenario and call checkout before starting a run. A missing provider configuration returns 503. A created agent record returns 201, with status completed, inconclusive or failed; distinguish HTTP success from the investigation outcome. Provider errors use sanitized codes. Reopen via GET /investigations/{id}. Agent metadata records requested model, prompt version, call counts, provider-reported input and candidate output token counts where complete, and elapsed time. Output counts exclude separately reported thinking tokens. Failed provider runs retain earlier tool results. Existing Phase 1 records have null agent metadata and report.

## Verification

- Offline: 20 tests passed, including scripted tool selection, inconclusive evidence, invalid arguments, budget enforcement, failed checks, provider failure and report persistence. The actual SDK data types were exercised with a mocked response; no API requests were made.
- SQLite migration from 0001 to 0002 preserved an existing investigation and matched ORM metadata.
- Phase 1 PostgreSQL integration passed on the target Mac. Phase 2 PostgreSQL migration and live Gemini agent calls still require target-machine verification. Basic Gemini 3.8 Flash text generation succeeded; the first tool-calling request returned a provider 504 deadline error. The timeout was raised from 30 to 60 seconds and low thinking configured; the live retest is pending. Dependency deprecation warnings remain.
- Live acceptance: database failure should cite observed connectivity or log evidence; insufficient evidence should result in inconclusive without a guessed cause. Capture actual model, results and timings for subsequent evaluation, not production performance claims.


## Live verification and follow-up

On 19 December 2026, migration 0002 and agent persistence were verified with PostgreSQL on the target Mac. Gemini 3.8 Flash experienced a deadline error and a separate invalid follow-up request; the latter was not reproduced with its full upstream error detail. Gemini 3.1 Flash-Lite completed a direct database-failure test in 2.940 s (2 model calls, 1,409 input and 219 candidate output tokens) and an API investigation in 2.746 s (2 calls, 1,395 input and 180 candidate output tokens), with its report confirmed in PostgreSQL. These individual runs are not benchmarks. The model correctly identified observed database unreachability but overstated certainty, and the direct run extrapolated a single log entry. Prompt incident-v2 explicitly requires uncertainty and precise evidence descriptions. A live insufficient-evidence run previously failed report validation; the new backend safeguard distinguishes this expected condition from an execution failure. Live retesting of the new prompt and safeguard is pending.
