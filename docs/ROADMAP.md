# Roadmap and project management

**Status:** Draft. Scope and schedule are subject to refinement.

## Versions

- **V1 — Demonstration:** DemoShop, controlled failures, read-only Gemini tools, evidence-linked reports, history and deterministic tests.
- **V2 — Real test application:** One authorized data source, connection setup, basic access control, user feedback, broader evaluation and possible cloud deployment.
- **V3 — Team workflow:** Potential multiple sources, roles, alerts, runbooks, notifications and evaluation comparisons, based on feedback.
- **V4 — Research:** Proposed prompt/tool improvements and human-reviewed remediation proposals. No model retraining is implied by saved feedback.

## V1 backlog

1. Refine and review requirements and acceptance tests.
2. Define DemoShop scenario and data contracts.
3. Implement one observable failure and health/log tools.
4. Implement a bounded Gemini tool loop and save evidence.
5. Build the dashboard and report view.
6. Add remaining scenarios, deterministic tests and one inconclusive case.
7. Verify local setup, document results and record a demo.

Feedback and hosted demo are desirable after the core journey works. A hosted demo must use prepared safe sample data and appropriate request limits.

## Dependencies and risks

| Risk | Impact | Response |
|---|---|---|
| Gemini quota or model availability | Live demo interrupted | Configurable model, explicit errors and fixture-backed tests |
| Incorrect AI conclusion | Misleading report | Show source evidence, uncertainty and human review |
| Tool or service timeout | Investigation stalls | Timeouts, bounded calls and visible failures |
| Simulated scenario leaks expected answer | Inflated evaluation | Separate scenario control from agent-visible evidence |
| Scope grows too large | Delayed learning | Deliver one end-to-end flow first |
| Sensitive data exposure | Unsafe future integrations | Synthetic V1 data and explicit access/credential design for V2 |

## Open decisions

Final Gemini model, LangGraph adoption, exact demo scenarios, future source integration, hosting budget and schedule. The owner decides the project timeline.

## Learning milestones

Explain the problem and stakeholders; map requirements to tests; draw the architecture; independently write a tool function; trace a Gemini tool call; query saved investigations; run tests and explain a failure. Keep documentation synchronized with implemented behavior.

## Initial delivery

1. Journey and four V1 scenarios selected. Remaining scenarios are planned.
2. Requirements and acceptance mapping updated; owner review welcome.
3. Python tool loop selected provisionally; Gemini model remains configurable pending account validation.
4. Milestones ordered by dependency as above.
5. Phase 1 completed and PostgreSQL verified on the target Mac. Phase 2 implementation and offline tests are complete; live Gemini verification is pending. Phase 3 dashboard and evaluation remain planned.
