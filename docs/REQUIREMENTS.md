# Product and software requirements

**Status:** Draft. All requirements describe intended behavior.

## Goal and scope

V1 demonstrates one complete incident investigation using controlled DemoShop scenarios. It captures tool activity and evidence and produces a report for human review.

## Functional requirements

| ID | Requirement | Priority | Planned verification |
|---|---|---|---|
| FR-01 | Display health for checkout and demo database | Must | T01 |
| FR-02 | Activate and reset controlled demo scenarios | Must | T02 |
| FR-03 | Accept service and problem description and start an investigation | Must | T03 |
| FR-04 | Allow Gemini to request only defined read-only checks with validated inputs | Must | T04 |
| FR-05 | Record actual tool requests, results and failures | Must | T04, T06 |
| FR-06 | Produce a report with possible cause, evidence references and next checks | Must | T05 |
| FR-07 | Mark insufficient evidence as inconclusive and report failed checks honestly | Must | T06, T07 |
| FR-08 | Save and reopen investigations and visible evidence | Must | T08 |
| FR-09 | Evaluate known scenarios using repeatable tests | Must | T09 |
| FR-10 | Record human feedback on a report | Should | T10 |

## Nonfunctional requirements

| ID | Requirement | Verification |
|---|---|---|
| NFR-01 | Run locally on the owner's M2 Mac with documented setup | Follow setup on target machine |
| NFR-02 | Test core workflows without paid API calls using labelled fixtures | Run offline test suite |
| NFR-03 | Keep Gemini credentials on backend and outside Git | Inspect configuration and repository |
| NFR-04 | Clearly label simulated incidents and unsupported conclusions | UI and report review |
| NFR-05 | Distinguish running, completed, inconclusive and failed investigations | Status transition tests |
| NFR-06 | Provide readable keyboard-accessible controls, loading and error states | Manual keyboard and UI review |
| NFR-07 | Bound tool calls and timeouts using documented configurable limits | T04, T06 |
| NFR-08 | Report checks run and skipped without inventing benchmark numbers | Test and release report review |

## Example acceptance scenario

Given the database-failure simulation, when a user investigates checkout, the application displays real results from the demo checks and a report referencing those results. The developer can reopen the investigation. If a relevant tool fails, the failure is visible and is not represented as successful evidence.

## Not in V1

Real company connections, automatic fixes, real customer data, payments, multi-company support, Kubernetes, mandatory paid services and autonomous prompt rewriting.

## Open questions

- Which Gemini model is available on the owner's account and free quota?
- Will a plain Python tool loop or LangGraph be clearer for the V1 implementation?
- Which incident scenarios best fit available development time?
- Will the later hosted demonstration be read-only or require additional controls?

## V1 decisions and user journey

V1 scenarios are healthy, database failure, checkout unavailable, and insufficient evidence. Database failure is the first implementation slice. A developer chooses a scenario, triggers checkout to generate evidence, starts an investigation, reviews actual tool results, and reopens the report. Show provider unavailable, timeout, rejected tool and insufficient evidence distinctly. V1 is local, single user and simulated. Feedback remains a should-have.
