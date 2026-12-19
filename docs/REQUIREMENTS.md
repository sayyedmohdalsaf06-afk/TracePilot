# Requirements and boundaries

This document describes the current local prototype. It separates supported workflows from possible future extensions.

## Functional scope

| Area | Requirement |
| --- | --- |
| DemoShop | Run controlled checkout scenarios and record service status and log observations |
| Investigations | Save the issue, source, recorded evidence, status and available report |
| Reports | Display the recorded evidence, uncertainty, suggested checks and source of the result |
| Review | Save and update a verdict and optional note without changing original evidence |
| SlotSync | Collect a local workshop endpoint observation, probe history and filtered access records |
| Connections | Test and save loopback HTTP endpoints and collect status evidence |
| Evaluation | Propose guidance from selected revision notes and compare it with the baseline on prepared evidence |
| Export | Download investigation and comparison records as JSON |
| Public sample | Present scripted cases and browser-session reviews without provider calls |

## Operating constraints

- Run the API as a single local user on localhost. Login, authorization and workspace isolation are not implemented.
- Use read-only evidence collection. The application does not execute repairs.
- Keep provider credentials in the backend environment. Use fictional issue descriptions and review notes for demonstrations.
- Preserve provider errors and inconclusive outcomes. A successful endpoint response does not establish full application health.
- Distinguish simulated data, saved historical evidence and live endpoint observations.

## Outside the current scope

General customer onboarding, arbitrary remote service access, broad log-platform integrations, multi-user accounts, retrieval of external documentation, model retraining and automated remediation are not implemented. See [project status](ROADMAP.md).
