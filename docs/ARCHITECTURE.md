# Proposed architecture and design

**Status:** Draft. Diagrams and endpoints describe a proposed design, not implemented behavior.

## Components

```mermaid
flowchart TD
    U[Developer] --> F[React dashboard]
    F --> A[FastAPI backend]
    A --> G[Gemini agent]
    G --> T[Read-only tool dispatcher]
    T --> D[DemoShop data]
    T --> G
    G --> A
    A --> P[(PostgreSQL)]
```

DemoShop produces controlled health and log data. The backend exposes only explicitly allowed tools, validates arguments, records results and enforces bounded execution. Gemini can request checks and compose a report. The user sees recorded tool outputs and reviews the report.

## Sequence for a database failure

```mermaid
sequenceDiagram
    actor User
    participant UI as Dashboard
    participant API as Backend
    participant AI as Gemini
    participant Demo as DemoShop
    User->>UI: Start investigation
    UI->>API: Submit service and problem
    API->>AI: Provide problem and allowed tools
    AI->>API: Request a tool
    API->>Demo: Read permitted evidence
    Demo-->>API: Status or logs
    API->>AI: Return tool result
    AI-->>API: Report or request another tool
    API-->>UI: Status, evidence and report
```

A failed check remains a failed check. If evidence is insufficient, the report is inconclusive. Model calls and tools need timeouts and bounded iterations.

## Investigation state

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Running
    Running --> Completed
    Running --> Inconclusive
    Running --> Failed
```

Completed means a report was produced, not that its diagnosis was verified. Define cancellation and interruption recovery during implementation.

## Proposed data relationships

```mermaid
erDiagram
    INVESTIGATION ||--o{ TOOL_STEP : records
    INVESTIGATION ||--o| REPORT : produces
    INVESTIGATION ||--o{ FEEDBACK : receives
    SCENARIO ||--o{ INVESTIGATION : informs
```

Investigation records contain the input, service, status, timestamps, scenario and model/prompt configuration. Tool steps contain tool names, sanitized inputs, results, timestamps and errors. Reports reference supporting steps and include uncertainty. Feedback is separately attributable to a reviewer. Exact retention and schema are open design decisions.

## Proposed API

| Method and route | Purpose |
|---|---|
| GET /services | View demo service health |
| POST /demo/scenarios | Activate a controlled scenario |
| POST /investigations | Start an investigation |
| GET /investigations/{id} | View status, evidence and report |
| GET /investigations | List prior investigations |
| POST /investigations/{id}/feedback | Save a human review |

Specify request shapes, status codes and reset semantics when implementation is designed.

## Stack and decisions

React, TypeScript, Vite and Tailwind for the UI. Python, FastAPI, Pydantic, PostgreSQL, SQLAlchemy and Alembic for backend and data. Gemini using the Google Gen AI SDK. Docker Compose and pytest for local setup and tests.

The team will first learn a minimal Python tool loop and then decide if LangGraph improves clarity. Avoid duplicating the whole implementation. The provider and model ID must be configurable and recorded.

## UI screens

Dashboard and scenario selector; new investigation; live or refreshed tool timeline; report with evidence; history and optional feedback. Clearly label demo data and show loading, empty and error states.

## Future integration boundary

V2 can introduce a source adapter for one authorized test application. Real connections require authentication, securely stored credentials, access boundaries and explicit rules about data sent to the model. They are not present in V1.

## V1 decision record

Use a bounded Python tool-calling loop with the Google Gen AI SDK as the first implementation. Reassess LangGraph if investigation state or branching warrants it. Gemini model ID is configurable because actual account availability and quota remain unknown. Check the model supports function calling before enabling live calls. Read-only tools are allowlisted and inputs validated. Default proposal: at most five tool calls, 10-second tool timeout, 45-second model timeout, all configurable. Model output must reference existing evidence identifiers; unsupported claims are shown as unverified.

DemoShop milestone 1 uses process-local simulated state, a lock and a bounded log buffer. It has POST /demo/scenario with healthy or database_failure, GET /health, POST /checkout, GET /logs. A failure is simulated, not a real PostgreSQL outage. Reset returns to healthy and clears logs. This is local single-process demo behavior, not durable or multi-worker state. Future scenarios remain unimplemented.

For investigation persistence, use UUID identifiers, created_at, updated_at, service, problem, status, provider, model and prompt version; tool steps use investigation ID, ordinal, tool name, validated arguments, status, timestamps, output and error; reports store summary, possible cause, evidence IDs, next steps and uncertainty; feedback links to an investigation. Validate API responses and preserve evidence. Restart recovery is planned and unimplemented.

UI progression: choose scenario → trigger demo checkout → describe incident → request investigation → show real tool steps and evidence → review report → view history. Pending, failed and inconclusive states remain visible. Suggested incident endpoints in the table above are planned, not implemented.

## Implementation update — Phase 2

For the current contract and limits, see [Phase 2](../PHASE2.md). The existing `POST /investigations` supports `mode: collect` (default) and `mode: agent`. Agent reports and metadata are stored as nullable JSON columns on investigations, with validated tool arguments and durations on steps. The actual read-only tools are `get_service_status`, `get_database_status`, and `get_recent_logs`; `submit_report` terminates the loop. Evidence IDs are per-investigation ordinals. Phase 2 uses a synchronous six-model-call/five-tool budget and 60-second per-request provider timeout and low thinking for Gemini 3.x. The earlier proposed state and endpoints do not represent implemented behavior. All scenarios are implemented as simulations; slow response emits a synthetic warning.

## Phase 3 implementation

The React and TypeScript client uses Vite's local /api proxy. Component styles use plain CSS and locally bundled Inter. A single editable review is stored in a nullable JSON column on each investigation (revision 0003). PUT /investigations/{id}/review accepts verdict (supported or needs_revision) and an optional note of up to 1000 characters. The API adds a UTC timestamp. Existing reports and evidence remain unchanged. The browser receives no Gemini credential. See [dashboard workflow](DASHBOARD.md).

## V1 deployment boundaries

The local browser uses the API proxy. The simulator retains at most 100 events in memory. Each agent check reads the current state, so overlapping scenario changes may mix observations. Run one investigation at a time. The backend can return a deterministic report for unknown evidence, a sampled success or a latency warning. The report origin is recorded separately from the provider.

The static build loads cases.json generated by the offline benchmark. Review edits use sessionStorage and never write to the API. Scripted runs have no provider latency or token usage. A fresh tab can start a separate review session. Deployment of the local service requires access control, isolation and quota management first.
\n\n## V2 SlotSync investigation\n\nA local connector collects a fixed snapshot of endpoint status, probe history and filtered Docker access records. In report mode, one bounded provider call suggests follow-up checks. The backend creates the observation summary and evidence citations from the snapshot. Reports remain inconclusive when the root cause is unknown. Provider failures preserve the evidence and a sanitized error. The dashboard exposes the source of the summary and the suggestions.\n