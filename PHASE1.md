# Phase 1 — Evidence collection

TracePilot provides a local demonstration of incident evidence collection. The system includes a simulated checkout service, an investigation API and persistent investigation records.

## Local setup

Start PostgreSQL with `docker compose up -d`. Create a Python virtual environment and install `requirements-dev.txt`. Set `DATABASE_URL=postgresql+psycopg://tracepilot:local-only@localhost:5433/tracepilot`. Run `alembic upgrade head` followed by `uvicorn tracepilot.main:app --reload`. Open `http://127.0.0.1:8000/docs`.

For local experimentation without PostgreSQL, omit DATABASE_URL and run the migration against the default SQLite database.

## Workflow

Set a scenario through POST /demo/demo/scenario. Supported values are healthy, database_failure, checkout_unavailable insufficient_evidence and slow_response. Call POST /demo/checkout to produce a checkout event. POST /investigations with service checkout and a problem description records the observed health and logs. Reopen it using GET /investigations/{id}, or list records with GET /investigations.

The demo uses an in-memory, process-local scenario state. A reload clears it. Run a single process. Health status and failures are simulated. Investigation records use the configured database.

## Verification and limitations

Five pytest checks passed with SQLite in the development environment, including persistence and validation. Alembic upgrade was verified using SQLite. PostgreSQL, Docker and installation on the target Mac remain unverified. The slow-response scenario emits a simulated warning without actually delaying the response. Agent-driven tool selection is not implemented. Investigations collect evidence synchronously and do not generate reports in this phase.
