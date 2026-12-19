# Architecture

TracePilot consists of a React dashboard, a FastAPI backend, a local database and three evidence sources. The dashboard sends requests through the Vite development proxy. The backend stores investigations and controls provider calls; provider credentials remain in the backend environment.

```mermaid
flowchart TD
    U[User] --> UI[React dashboard]
    UI --> API[FastAPI backend]
    API --> DB[(Local database)]
    API --> DEMO[DemoShop simulator]
    API --> SLOT[Local SlotSync]
    API --> HTTP[Local HTTP endpoint]
    API --> G[Gemini provider]
```

## Investigation paths

| Source | Evidence | Report behavior |
| --- | --- | --- |
| DemoShop | Simulated service and database status, recent logs | Evidence-only collection or a bounded Gemini tool-calling investigation with backend safeguards |
| SlotSync | Workshop endpoint result, TracePilot probe events and filtered Docker access records | Evidence-only collection or a backend observation summary with Gemini-suggested checks |
| Local HTTP connection | HTTP status and elapsed time | Evidence-only collection |

DemoShop state and recent probe events are process-local. Saved investigation snapshots are stored in the configured database. The dedicated SlotSync collector reads matching access records from the local `slotsync-app-1` container when available; it does not collect arbitrary application logs. See [SlotSync connection](V2_PHASE1.md) and [local connections](CONNECTIONS.md).

## Persistence

SQLAlchemy models store investigations and evidence steps. Report, review and provider metadata are stored with the investigation. Separate records retain guidance proposals, feedback snapshots, evaluation comparisons and saved endpoint connections. Alembic manages schema changes.

Reviews can be replaced without modifying original evidence. Comparison records retain the cases and outputs needed for inspection; they are not a measure of model accuracy by themselves.

## Provider boundary

The DemoShop agent can request allowlisted read-only tools through a bounded loop. The backend validates calls and records results. The SlotSync report uses a fixed evidence snapshot; the provider suggests checks and does not directly construct the observation summary. Provider failures are recorded without replacing collected evidence.

Issue descriptions, selected feedback and applicable evidence are sent to the provider for model-backed workflows. Use fictional data and keep credentials outside browser code and source control.

## Evaluation

Selected revision notes produce a draft guidance proposal. Development or reserved comparisons run the original and candidate instructions on matched prepared evidence. A person can record assessments and explicitly activate a proposal or restore the baseline. Feedback does not retrain the model. See [evaluation](EVALUATION.md).

## Public sample and boundaries

The public sample is a static build generated from prepared cases. It does not use the local API or call Gemini; its reviews are stored in the browser session. The local application has no authentication or per-user isolation, is intended for localhost and should not be exposed as a multi-user service.
