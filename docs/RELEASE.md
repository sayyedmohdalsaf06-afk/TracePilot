# TracePilot v1.0.0 release checks

TracePilot investigates simulated checkout incidents. It does not monitor a production service, repair infrastructure or train a model on feedback.

## Evidence and results

A local development run passed 33 Python tests, six frontend tests and both Vite builds. Two Python dependency deprecation warnings remain. The five scripted cases passed the structural checks in benchmark.py. All use the same three read-only checks and a fresh simulator state.

| Case | Observation | Expected interpretation |
|---|---|---|
| Database failure | Healthy checkout process, unreachable database and timeout | Connectivity is a plausible explanation. The underlying reason is unknown. |
| Checkout unavailable | Service unavailable, database healthy | Identify the affected service without claiming a crash. |
| Slow response | Healthy dependencies, warning | Availability and performance can differ. |
| Healthy checkout | One successful checkout | Current success cannot verify an earlier complaint. |
| Missing evidence | Unknown states and empty logs | No diagnosis is justified. |

The original local Gemini runs used multiple prompts and included timeouts, invalid reports and unsupported historical explanations. The incident-v4 safeguards address the latter in matching scenarios. The following run establishes a development baseline. A speed or accuracy improvement would require a matched comparison.

## Live benchmark

On 19 December 2026, one local pass of `benchmark.py --live` used `gemini-3.1-flash-lite` with prompt `incident-v4` on five simulated cases. Each run completed three read-only checks and cited all three results. All five passed structural checks with no execution failures, validation errors or report retries.

| Case | Report source | Outcome | Duration | Input tokens | Output tokens |
|---|---|---|---:|---:|---:|
| Database failure | Gemini | Completed | 2.175 s | 1,757 | 208 |
| Slow response | Backend safeguard | Inconclusive | 0.772 s | 744 | 41 |
| Checkout unavailable | Gemini | Completed | 19.104 s | 1,750 | 232 |
| Healthy checkout | Backend safeguard | Inconclusive | 1.179 s | 744 | 41 |
| Missing evidence | Backend safeguard | Inconclusive | 0.773 s | 747 | 41 |

The seven model calls recorded 5,742 input and 563 output tokens. Each safeguard case used one model call to select checks. Each Gemini report used two calls. Median investigation duration was 1.179 s and mean duration was 4.801 s. The slowest investigation took 19.104 s. These timings cover the agent loop, excluding browser rendering and database persistence.

### Evidence review

The database case supports a connectivity problem. One timeout was recorded, so its frequency remains unknown. The checkout outage report correctly identified unavailability but overstated the evidence by isolating the fault to the checkout process. A healthy database check cannot distinguish application, routing or infrastructure failures.

All three safeguards withheld an unsupported cause. The healthy sample leaves the earlier complaint unresolved. The slow sample shows that availability checks can pass during a delay. The missing evidence sample keeps both health states unknown. These are development cases with one observation each. The pass count measures structure, and the mixed median includes three backend reports.

## Reproduce

From the project root in the activated Python environment, run:

```bash
python -m pytest -q
python benchmark.py
```

For a matched live check, configure GEMINI_API_KEY and GEMINI_MODEL in the shell following [the setup guide](../PHASE2.md). Run `python benchmark.py --live --output /tmp/tracepilot-v4.json` with a new output path. This consumes quota and runs five cases in isolation without writing to investigation history. Keep the output private until reviewed.

Check every conclusion against the cited steps. Record unsupported claims separately from structural failures. Count safeguards separately from model reports. A successful structural check only confirms expected signals, status and basic citations. These cases informed development and cannot measure generalization.

## Browser verification and distribution

The verification workflow checks migrations against PostgreSQL 16, runs tests, builds both clients and exercises the sample in Chromium. It checks review persistence after reload, JSON download, metrics and mobile width. The artifact contains the sample bundle and two dashboard screenshots. The release job is restricted to the explicit v1.0.0 release commit on main after verification succeeds.

To reproduce screenshots locally, build the sample, return to the repository root, install Playwright in the development environment, then run `python -m playwright install chromium` and `python scripts/check_sample.py`. Screenshots are written under screenshots/.

For static hosting, serve only the sample dist directory over HTTPS. Never upload development environment files, exported investigations or database volumes. Roll back by restoring the previous static bundle. The live API stays local.
