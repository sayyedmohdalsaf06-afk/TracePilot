# Dashboard workflow

Start the local backend and frontend using the [README](../README.md). Keep the API bound to localhost.

## Investigations

Select **New investigation**, choose a source and enter a fictional issue description. DemoShop offers controlled scenarios and an option to use current simulator evidence. Selecting a scenario resets the simulator's logs and creates a simulated checkout event. Avoid concurrent scenario changes because the simulator shares process-local state.

The dedicated SlotSync option collects the workshop endpoint, probe history and filtered Docker access records. In Gemini mode, the report combines a backend-produced observation summary with suggested checks. Provider calls consume quota and send the issue description and filtered evidence to the configured provider.

Select a history item to inspect its report, evidence and details. A completed run means a report was produced, not that its cause was independently verified. Save a verdict and optional note under **Review**; edits replace the previous review without changing the recorded evidence. Download an individual record from the investigation header.

The status strip describes the current DemoShop simulator, while a selected investigation displays a saved historical snapshot.

## Connections

Open **Connections** to test and save a local HTTP endpoint, then collect a status observation. This path does not inspect response bodies or produce a Gemini diagnosis. See [connection details](CONNECTIONS.md).

## Evaluation

The Evaluation page shows available model runs, execution failures, durations and review coverage. Median duration includes failed runs with recorded durations. Reviewer support is counted among reviewed reports. The origin distinguishes model and backend-produced results.

The improvement section uses selected revision notes to create a draft, then compares baseline and proposed guidance on prepared evidence. Save human assessments before deciding whether to activate a proposal. See [evaluation](EVALUATION.md).

## Public sample

The hosted sample contains scripted cases and uses browser-session storage. It does not call the live API or provider. See the [demo guide](DEMO.md).
