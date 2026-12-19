# V2 Phase 2 — SlotSync investigations

The SlotSync workflow creates a report from one locally collected evidence snapshot. The backend checks the workshop endpoint, captures recent TracePilot probe events and collects filtered SlotSync Docker access records. The snapshot is saved with the investigation.

In **Gemini investigation** mode, the issue description and filtered evidence are sent to the configured Gemini provider. The provider suggests one to four follow-up checks. The backend constructs the factual summary from the recorded probe and log state, and lists the model suggestions separately. The report cites completed evidence entries, identifies its origin and leaves the cause undetermined. A successful endpoint response does not establish the health of every application feature. Older access logs can predate the current probe.

A provider configuration failure, timeout or invalid response creates a failed investigation with the collected evidence and a sanitized error. **Evidence only** remains available without a provider. Saved reports can be reviewed and exported as JSON. Review feedback does not train the model.

## Run locally

Follow [V2 Phase 1](V2_PHASE1.md) to start SlotSync, PostgreSQL and the dashboard. In the TracePilot backend shell set `DATABASE_URL`, `GEMINI_API_KEY` and `GEMINI_MODEL` before starting Uvicorn. Configure the Gemini key using the existing local setup process. Do not put credentials in source files or browser variables.

1. Select **New investigation**, then **SlotSync local connection**.
2. Describe a fictional incident and choose **Gemini investigation**. The issue and filtered evidence are sent to the provider.
3. Inspect the report and its linked evidence. Review suggested checks before acting.
4. Save a review. Reopen the investigation or export it as JSON.
5. Use **Evidence only** when a provider request is not desired.

Only use a local test instance and fictional data. The current API has no login or team isolation. The collector supports the local `slotsync-app-1` container and filters the last 100 Docker lines to catalog access records. Empty logs do not prove no events occurred. Keep both services local.

## Verification

The automated backend tests cover a responding endpoint, an unreachable endpoint, missing logs, invalid provider responses, provider errors and saved review persistence with a scripted provider. Frontend checks include the SlotSync history label. A browser check exercises the dashboard using mocked API responses. These tests do not measure model accuracy.

The Phase 1 endpoint, Docker access records and saved evidence were verified on the target Mac. A live Phase 2 Gemini request and end-to-end review on the target Mac remain pending. No performance or accuracy claim is made for this version.
