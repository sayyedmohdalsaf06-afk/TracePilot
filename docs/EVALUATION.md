# Evaluation and proposed guidance

TracePilot can compare the original SlotSync follow-up instructions with a proposed addition. The comparison uses the same prepared evidence for each side. It does not change the underlying model or automatically apply a proposal.

1. Review a SlotSync report or a comparison result and save a **Needs Revision** verdict with a specific note. Use fictional information: selected notes are sent to the configured Gemini provider.
2. In Evaluation, select one to five notes and create a guidance proposal. Inspect the proposal before comparing it.
3. Run the development comparison. It uses three prepared cases and makes up to six model calls, one per side for each case. The separate reserved set has two cases and makes up to four calls. Proposal generation makes one additional call. Provider usage and quota apply.
4. Inspect the evidence, expected observations and both outputs. Record a human verdict and note for each side. Download the comparison if needed.
5. After at least one development pair completes, a person can explicitly activate the proposal for future SlotSync investigations. The original instructions remain available through **Restore baseline**.

The development and reserved cases are separate, but both are visible in the repository. Each comparison runs the baseline first and the candidate second, once per case. Results include provider errors, duration, token counts when available, structural checks and reviewer decisions. Structural checks do not measure the correctness or usefulness of suggested actions, and this small set cannot establish general accuracy or reliability.

The SlotSync report summarizes collected evidence; Gemini suggests follow-up checks. The connection uses a local endpoint and limited matching access-log entries from the local SlotSync Docker container. It is not a general-purpose integration or a source of complete application logs.

The public demo uses prepared examples and browser-session storage. Its comparisons, feedback and activation are simulations; it does not call Gemini or change the local application.
