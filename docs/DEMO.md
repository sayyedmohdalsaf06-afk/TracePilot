# Demonstration guide

TracePilot is a local, single-user incident investigation prototype. The hosted demo is a separate scripted experience. It does not connect to SlotSync or call Gemini.

## Quick interview walkthrough

1. Explain the problem: an engineer has an incident description and needs to see what the available evidence supports.
2. In the local app, select **New investigation**, choose **SlotSync local connection**, and use **Gemini investigation**. Describe an issue relevant to the current setup.
3. Open **Evidence**. Show the workshop endpoint probe and filtered access records, and point out that the probe is only a snapshot. If a collection failed, show that limitation.
4. Open **Report**. Explain the observed result, uncertainty and suggested checks. These are suggestions for an engineer, not automatic repairs.
5. Open **Review** and record an honest verdict. In **Evaluation**, show a saved comparison and explain that structural checks are separate from human review. A draft is activated only by an explicit decision.
6. Optionally open **Connections** and show a saved local HTTP endpoint. Its generic probe records status and timing only; it does not produce the SlotSync Gemini report.

Suggested opening: “TracePilot is a local incident investigation prototype. It collects a limited set of read-only observations, shows the evidence behind a report, and lets a reviewer compare proposed guidance before applying it.”

Use the hosted sample if the local services or provider are unavailable. Its cases, comparisons and feedback are scripted and stay in the browser session. Do not present them as live results.

## Live verification of SlotSync suggestions

Use fictional issue descriptions and notes. Gemini receives the description and filtered evidence, and provider usage may apply.

1. Start the local TracePilot backend and dashboard and ensure the backend process has Gemini configured. Start SlotSync; check that its workshop endpoint responds.
2. Create a **new** SlotSync investigation in Gemini mode. The earlier report is a saved historical snapshot; it does not update when instructions change.
3. Confirm the report records the observed endpoint result and distinguishes uncertainty from established facts. Under **Details**, check the prompt version is `slotsync-v2`.
4. Read every suggested check. Check whether it fits the supplied evidence and local setup. Flag any unestablished event bus, Kubernetes, load balancer or separate service as an assumption rather than a fact. Suggestions can still contain mistakes despite the instruction change.
5. Save your own review with a specific note. Repeat for another relevant condition if available, and record provider errors rather than treating them as passes. A few examples do not establish a general improvement. A rigorous before/after comparison needs both versions run on the same evidence.

An HTTP 200 establishes only that the checked endpoint returned a successful status. Historical access logs do not establish current root cause or the health of all application features.

## What to say about limits

The local API has no login or per-user isolation and should remain on localhost. The current connection configuration is limited to local HTTP endpoints. TracePilot does not automatically repair systems, retrain models or provide retrieval-augmented generation. Do not send real customer information or secrets in demo issue descriptions or review notes.
