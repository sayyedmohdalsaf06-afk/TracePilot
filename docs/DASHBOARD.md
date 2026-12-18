# Investigation dashboard

## Run a case

Start both servers using the [README](../README.md). Keep the API bound to localhost. The Gemini baseline uses `GEMINI_MODEL=gemini-3.1-flash-lite` and the key in the server environment. Never put a provider key in frontend variables.

1. Select **New investigation**. Pick a scenario and describe a checkout symptom without revealing the diagnosis. A scenario selection clears the simulator's logs and creates one checkout event. The existing investigation history is preserved.
2. Choose **Evidence only** for local checks or **Gemini investigation** to send the fictional issue and tool observations to the configured model. The latter consumes provider quota. Avoid concurrent scenario changes because DemoShop shares one process-local state.
3. Inspect the report and follow an evidence reference to its original tool output. The status strip shows current demo health. Historical evidence belongs to the selected run. The API returns actual checks after the request finishes.
4. Under **Review**, assess whether the observations support each claim. Empty logs alone cannot establish why logs are missing. Save a verdict and note. Editing replaces the previous local review.
5. Open **Evaluation** to filter by model and prompt version. Compare duration, token counts and review coverage. Median duration covers agent runs including failures. Reviewer support is counted among reviewed reports, including backend safeguards. Use the origin column to distinguish them. Download individual records as JSON from the investigation header.

## Development checks

| Case | Expected evidence |
| --- | --- |
| Healthy | Checkout and database healthy, one informational entry |
| Database failure | Checkout process healthy, database unreachable, one error |
| Checkout unavailable | Service unavailable, database healthy, one error |
| Slow response | Warning entry with simulated latency |
| Insufficient evidence | Both states unknown and no entries, triggering the safeguard when all checks run |

Run `python -m pytest -q` from the root. In web, run `npm test` and `npm run build`. For a manual regression, use a temporary database or a dedicated demo instance. Save a review, refresh the page, reopen the same record and verify the verdict and original evidence. Repeat with an inconclusive report and a failed run. Record model and prompt version, failures and unreviewed cases separately.

## Verification scope

Local Chromium smoke checks used SQLite, a previously saved Gemini response and a fresh evidence-only checkout. They covered opening an evidence reference, saving a review, checking evaluation counts, triggering a simulated checkout and checking mobile width at 390 px. The frontend build and tests passed with Node 24. Backend tests passed with two dependency deprecation warnings.

The migration and browser workflow still need a target Mac check with PostgreSQL and a new Gemini request. This single-user demo loads all history and has no authentication. Shared deployment, a held-out evaluation and live progress streaming are outside the current implementation. The Vite development proxy is local only. Serving a built bundle requires equivalent /api routing.

## Report validation and latency

Prompt incident-v3 separates a latency warning from its unknown cause. An inconclusive report can cite a warning and suggest further checks. If the model submits an invalid report after an informative observation, the backend allows one correction within the existing six-call budget. No further tools may run during correction. The Details tab shows report_retries and the most recent validation_issue, even when the correction succeeds. A second invalid submission remains a failure. Prior records have no retroactive diagnostic detail.

The 30-test offline backend suite covers successful correction, repeated invalid references and rejected attempts to run additional checks. Live verification of this change is pending.
