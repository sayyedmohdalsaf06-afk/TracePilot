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

The original local Gemini runs used multiple prompts and included timeouts, invalid reports and unsupported historical explanations. The incident-v4 safeguards address the latter in matching scenarios. No live v4 accuracy or latency improvement has been measured.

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
