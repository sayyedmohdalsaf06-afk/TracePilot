# V2 Phase 1 — SlotSync connection

TracePilot can collect a read-only observation from one local SlotSync instance. The connector requests `GET /api/v1/workshops`, the existing workshop catalog endpoint, with a five-second timeout. SlotSync's endpoint queries its database. A successful JSON response confirms that this request received a response, rather than proving that every feature is healthy.

TracePilot records the HTTP status, result category and elapsed time. It does not store the response body. Recent connector events are kept in memory and a snapshot is saved with each investigation. These are TracePilot probe events, not SlotSync application logs. They disappear from the in-memory buffer when TracePilot restarts. Saved investigation evidence remains in the configured database.

## Local setup

1. Start SlotSync locally using its README. Its Docker setup exposes port 3000. Its direct backend setup uses port 8123.
2. Start the TracePilot PostgreSQL container, activate its Python environment and run `alembic upgrade head`.
3. In the TracePilot API terminal, set `DATABASE_URL` as described in the main README. If using the direct SlotSync backend, set `export SLOTSYNC_ORIGIN=http://127.0.0.1:8123`. The default is `http://127.0.0.1:3000`.
4. Start `uvicorn tracepilot.main:app --reload` from the TracePilot root. In another terminal, start the frontend with `cd web && npm run dev`.
5. Open the dashboard, select **New investigation**, choose **SlotSync local connection**, enter a fictional issue description and run it. Open **Evidence** to inspect the result and probe events.
6. Stop SlotSync, run the same check and observe an unreachable result. Restart SlotSync after the test. Saved investigations remain available.

Only local HTTP origins are accepted. The connector sends no credentials, follows no redirects, ignores proxy environment variables and never sends data to an external service. Keep TracePilot bound to localhost because it has no authentication.

## Scope and verification

This is evidence collection only. SlotSync logs, access-controlled integration, generated reports, repeated live testing and deployment are future work. A status of `responding` checks the HTTP status and JSON content type, not the response body or all application operations. A `partial` run records an unreachable service, a timeout or an unexpected response.

Tests cover local origin validation, successful and unreachable probes, non-JSON responses and persistence. A local HTTP server was used to exercise a successful request and a stopped service. Testing against an actual running SlotSync instance on the target Mac remains pending.
