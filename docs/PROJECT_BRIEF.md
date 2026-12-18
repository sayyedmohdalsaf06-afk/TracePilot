# Project brief

**Status:** Draft. The application is not yet implemented.

## Vision

Help a developer gather relevant information about an application incident and review a possible explanation backed by visible evidence.

## Problem

Investigating a failing service can require checking its status, logs and dependencies. This project explores whether an assistant with a small set of read-only tools can collect useful evidence and prepare a reviewable report.

## People involved

| Stakeholder | Need |
|---|---|
| Developer or operations engineer | Investigate a problem and verify the underlying evidence |
| Demo presenter or student | Reproduce known failures and explain the agent workflow |
| Future administrator | Configure approved access to a data source |
| Project owner | Learn Python, SQL, agentic AI, testing and software design |

## User journey

1. Start DemoShop and TracePilot locally.
2. Activate a simulated checkout incident.
3. Describe the problem and start an investigation.
4. Inspect the actual checks and their results.
5. Review a suggested cause or an inconclusive report.
6. Reopen the saved investigation.

## Feasibility

- **Technical:** A small Python backend, local database and simulated service can support the V1 scope. Gemini tool calling and selected framework behavior must be verified during implementation.
- **Economic:** Target no mandatory paid service. Gemini availability, quotas and charges depend on the account and model. A fixture-backed test path must work without paid calls.
- **Operational:** Intended for an individual developer on a MacBook Air M2 with 16 GB memory. Local installation and setup need verification.
- **Schedule:** No present deadline confirmed. Scope and dates should be updated when the owner provides availability.
- **User validation:** We have not interviewed prospective users or established customer demand for this implementation.

## Assumptions and boundaries

The first version uses fictional data and controlled failures. Developers review reports. External company connections, real customer data and automatic remediation require future design and authorization.
