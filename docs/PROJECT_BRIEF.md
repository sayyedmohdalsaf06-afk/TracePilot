# Project scope

TracePilot is an incident investigation prototype for a developer inspecting a local test application. It combines a reported symptom with read-only observations, presents the recorded evidence, and supports human review of the resulting report.

The current implementation includes simulated DemoShop incidents, a dedicated local SlotSync connector, generic local HTTP endpoint checks, saved investigations, report review and a feedback-driven guidance comparison. A separate public sample demonstrates the workflow with scripted records.

A successful endpoint response establishes the status of that request; it does not establish that every application feature is healthy. A suggestion is not a verified cause. Users should inspect the evidence and uncertainty before acting.

The local application is single-user and unauthenticated. Customer onboarding, access-controlled multi-user workspaces, arbitrary external integrations and automated remediation are outside its current scope. See [architecture](ARCHITECTURE.md) and [demo guide](DEMO.md).
