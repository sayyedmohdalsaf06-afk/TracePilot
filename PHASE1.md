# Phase 1 — Evidence collection (verified)

The local foundation includes a simulated checkout service, a FastAPI investigation API, and persistent investigation records.

## Workflow

Set a scenario with POST /demo/demo/scenario. Supported values are healthy, database_failure, checkout_unavailable, insufficient_evidence and slow_response. Call POST /demo/checkout to produce a checkout event. POST /investigations with service checkout and a problem description records health and logs. Reopen via GET /investigations/{id} or list via GET /investigations.

The demo uses process-local state and resets on reload; use a single process. Health and failures are simulated. Slow response emits a synthetic warning rather than inserting an actual delay. The investigation records use the configured database.

## Verification

On 19 December 2026, the target M2 Mac ran Python 3.13.7, Docker and PostgreSQL 16. Alembic created all three Phase 1 tables; five tests passed (one dependency deprecation warning). In a live local database-failure scenario, checkout returned 503, the investigation collected health reporting database unreachable and a log reporting a database connection timeout. Direct SQL queries confirmed one investigation and two completed steps in PostgreSQL.

Phase 1 uses predefined evidence checks. See [Phase 2](PHASE2.md) for agent-directed investigation. Local setup is in the [README](README.md).
