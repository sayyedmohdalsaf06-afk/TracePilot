# V2 Phase 1 — SlotSync connection

TracePilot can collect a read-only observation from one local SlotSync instance. The connector requests `GET /api/v1/workshops`, the existing workshop catalog endpoint, with a five-second timeout. SlotSync's endpoint queries its database. A successful JSON response confirms that this request received a response, rather than proving that every feature is healthy.

TracePilot records the HTTP status, result category and elapsed time. It does not store the response body. Recent connector events are kept in memory and a snapshot is saved with each investigation. These are TracePilot probe events, not SlotSync application logs. They disappear from the in-memory buffer when TracePilot restarts. Saved investigation evidence remains in the configured database.

## Application log evidence

For the Docker setup, TracePilot reads the most recent 100 lines from the local container `slotsync-app-1` with a five-second timeout. It retains up to 20 matching access records for the exact workshop catalog route. Each retained entry contains the timestamp and HTTP status. Client addresses, query strings, other routes and arbitrary log messages are excluded. A log source failure is recorded without exposing Docker's error output. An empty list means no matching entries were found in the inspected lines, not that no requests occurred.

This collector requires the Docker CLI, access to the Docker daemon and the default container name. A direct backend process or a differently named container is not supported by the log collector. The endpoint check can still run, and the investigation is marked partial if logs cannot be collected.

## Local setup

1. Start SlotSync locally using its README. Its Docker setup exposes port 3000. Its direct backend setup uses port 8123.
2. Start the TracePilot PostgreSQL container, activate its Python environment and run `alembic upgrade head`.
3. In the TracePilot API terminal, set `DATABASE_URL` as described in the main README. If using the direct SlotSync backend, set `export SLOTSYNC_ORIGIN=http://127.0.0.1:8123`. The default is `http://127.0.0.1:3000`.
4. Start `uvicorn tracepilot.main:app --reload` from the TracePilot root. In another terminal, start the frontend with `cd web && npm run dev`.
5. Open the dashboard, select **New investigation**, choose **SlotSync local connection**, enter a fictional issue description and run it. Open **Evidence** to inspect the result and probe events.
6. Stop SlotSync, run the same check and observe an unreachable result. Restart SlotSync after the test. Saved investigations remain available.

Only local HTTP origins are accepted. The connector sends no credentials, follows no redirects, ignores proxy environment variables and never sends data to an external service. Keep TracePilot bound to localhost because it has no authentication.

## Scope and verification

The connection supports evidence-only collection and the report workflow described in [V2 Phase 2](V2_PHASE2.md). Access-controlled integration, broader application logs, repeated live testing and deployment remain future work. A status of `responding` checks the HTTP status and JSON content type, not the response body or all application operations. A `partial` run records an unreachable service, a timeout, an unexpected response or unavailable application logs.

Tests cover local origin validation, successful and unreachable probes, non-JSON responses and persistence. A local HTTP server was used to exercise a successful request and a stopped service. On the target Mac, the endpoint returned HTTP 200, became unreachable when the container stopped, and responded again after restart. The saved investigation remained visible after refresh. The Docker application log collector was verified on the target Mac with filtered HTTP 200 access records.
