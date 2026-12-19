# Test and evaluation plan

TracePilot uses offline automated checks and separate live-provider verification. Fixture results and structural checks do not measure general report accuracy.

## Automated checks

From the repository root, with the Python environment active:

```bash
python -m pytest -q
python benchmark.py
cd web
npm test
npm run build
npm run build:sample
```

The backend suite covers scenario behavior, evidence handling, persistence, report and review flows, local connection validation, provider failure handling and evaluation comparisons. Frontend tests cover summary calculations and the scripted improvement workflow. The verification workflow also migrates a PostgreSQL database and runs browser checks for review, export and connection flows.

The offline benchmark uses five prepared cases. Its structural checks do not prove that suggested causes or follow-up checks are correct. The automated browser checks use fixtures or mocked responses; they are not live-provider tests.

## Live verification

With a configured provider and quota, run a new SlotSync investigation as described in the [demo guide](DEMO.md). Inspect the endpoint result, filtered logs, report uncertainty and every suggested check. Record provider errors and human review rather than treating them as successful diagnoses.

Historical reports do not change after instructions are updated. Comparing behavior across instruction versions requires the same evidence and settings; a few development runs do not establish general accuracy.

## Guidance comparisons

Each development comparison uses three prepared cases, with one baseline and one candidate call per case. The reserved set has two separate prepared cases and is visible in the repository. Each pair uses the same evidence. Structural checks are reported separately from human verdicts. See [evaluation](EVALUATION.md) for the full procedure and limitations.

## Historical results

[Release notes](RELEASE.md), [Phase 1](../PHASE1.md), [Phase 2](../PHASE2.md), and the [SlotSync verification notes](V2_PHASE2.md) retain development observations. They describe the versions and conditions tested at that time rather than a current accuracy claim.
