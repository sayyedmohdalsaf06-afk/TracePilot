import { useEffect, useState } from "react";
import { request, sample } from "./data";

type Feedback = { id: string; problem: string; note: string };
type Proposal = { id: string; guidance: string; model: string; status: string; feedback_ids: string[];
  feedback_snapshot?: { problem: string; note: string }[] };
type Side = {
  report: null | { summary: string; next_checks: string[]; uncertainty: string };
  error: string | null;
  duration_ms: number | null;
  input_tokens: number | null;
  output_tokens: number | null;
  checks: Record<string, boolean>;
  review?: { verdict: string; note: string };
};
type Case = { case_id: string; problem: string; evidence: unknown[]; expected?: object; baseline: Side; candidate: Side };
type Comparison = { id: string; proposal_id: string; dataset: string; dataset_version: string; model: string; results: Case[] };
type State = { feedback: Feedback[]; proposals: Proposal[]; comparisons: Comparison[] };

function humanLabel(value: string) {
  return value.replaceAll("_", " ");
}

export function Improvement() {
  const [state, setState] = useState<State>({ feedback: [], proposals: [], comparisons: [] });
  const [selected, setSelected] = useState<string[]>([]);
  const [proposal, setProposal] = useState("");
  const [comparison, setComparison] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function refresh() {
    const data = await request<State>("/improvements");
    setState(data);
    return data;
  }

  useEffect(() => {
    refresh().catch((e: Error) => setError(e.message));
  }, []);

  const currentProposal = state.proposals.find((item) => item.id === proposal) || state.proposals[0];
  const comparisons = state.comparisons.filter((item) => item.proposal_id === currentProposal?.id);
  const currentComparison = comparisons.find((item) => item.id === comparison) || comparisons[0];
  const active = state.proposals.find((item) => item.status === "active");

  async function perform(action: () => Promise<void>) {
    setError("");
    setMessage("");
    setBusy(true);
    try {
      await action();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function propose() {
    const result = await request<Proposal>("/improvements/proposals", { feedback_ids: selected });
    await refresh();
    setProposal(result.id);
    setComparison("");
    setMessage("Proposal saved as a draft.");
  }

  async function compare(dataset: string) {
    if (!currentProposal) return;
    const result = await request<Comparison>(
      "/improvements/proposals/" + currentProposal.id + "/compare",
      { dataset },
    );
    await refresh();
    setComparison(result.id);
    setMessage("Comparison saved. Inspect and review the suggestions below.");
  }

  async function review(row: Case, variant: "baseline" | "candidate", verdict: string, note: string) {
    if (!currentComparison) return;
    const result = await request<Comparison>(
      "/improvements/comparisons/" + currentComparison.id + "/review",
      { case_id: row.case_id, variant, verdict, note },
      "PUT",
    );
    setState((old) => ({ ...old, comparisons: old.comparisons.map((item) => item.id === result.id ? result : item) }));
    if (!sample) await refresh();
  }

  return (
    <section className="improvement">
      <div className="row improvement-heading">
        <div><h2>Evaluate an improvement</h2><p>Use reviewed feedback to propose guidance, then compare it on the same evidence.</p></div>
        <span className="count">{sample ? "Scripted demo" : "Local workspace"}</span>
      </div>
      <p className="improvement-note">
        {sample
          ? "This example uses prepared feedback, suggestions and results. Reviews stay in this browser tab."
          : "Use fictional issue descriptions and review notes. Selected feedback and test evidence are sent to Gemini."}
        {" "}Automated checks verify structure, not whether a suggestion is correct or useful.
      </p>
      {error && <p role="alert">{error}</p>}
      {message && <p role="status" className="improvement-success">{message}</p>}
      <div className="panel improvement-section">
        <span className="eyebrow">01 · Feedback</span>
        <h3>Choose reviews needing revision</h3>
        <p>Select up to five SlotSync investigation or comparison reviews with notes. Your feedback is sent when you create a proposal.</p>
        {state.feedback.length ? <div className="feedback-list">{state.feedback.map((item) => (
          <label key={item.id} className="feedback-item">
            <input type="checkbox" checked={selected.includes(item.id)} disabled={busy}
              onChange={(event) => setSelected((old) => event.target.checked
                ? old.length < 5 ? [...old, item.id] : old
                : old.filter((id) => id !== item.id))} />
            <span><strong>{item.problem}</strong><small>{item.note}</small></span>
          </label>
        ))}</div> : <p className="improvement-empty">No eligible reviews yet. Review a SlotSync report as Needs Revision and add a note.</p>}
        <button className="primary" disabled={busy || !selected.length} onClick={() => perform(propose)}>
          {busy ? "Working…" : "Create proposal"}
        </button>
      </div>

      <div className="panel improvement-section">
        <span className="eyebrow">02 · Proposal</span>
        <h3>Review proposed guidance</h3>
        {currentProposal ? <>
          <label>Saved proposal
            <select aria-label="Saved proposal" value={currentProposal.id} disabled={busy} onChange={(event) => {
              setProposal(event.target.value); setComparison("");
            }}>{state.proposals.map((item) => <option key={item.id} value={item.id}>
              {item.id.slice(0, 8)} · {item.status}
            </option>)}</select>
          </label>
          <blockquote>{currentProposal.guidance}</blockquote>
          <p>Source {currentProposal.model}. The baseline uses the original SlotSync instructions. The candidate adds this guidance.</p>
          {!!currentProposal.feedback_snapshot?.length && <details>
            <summary>Feedback used for this proposal</summary>
            {currentProposal.feedback_snapshot.map((item, index) => <p key={index}><strong>{item.problem}</strong> · {item.note}</p>)}
          </details>}
          <div className="improvement-actions">
            <button className="primary" disabled={busy} onClick={() => perform(() => compare("development"))}>Compare development cases</button>
            <button className="icon" disabled={busy} onClick={() => perform(() => compare("heldout"))}>Run reserved cases</button>
          </div>
          {!sample && <small>Development uses 6 provider calls. Reserved cases use 4. Provider quota may apply.</small>}
        </> : <p className="improvement-empty">Create a proposal from a review to begin.</p>}
      </div>

      <div className="panel improvement-section">
        <span className="eyebrow">03 · Comparison</span>
        <h3>Inspect both versions</h3>
        {currentComparison ? <>
          <label>Saved comparison
            <select aria-label="Saved comparison" value={currentComparison.id} disabled={busy}
              onChange={(event) => setComparison(event.target.value)}>
              {comparisons.map((item) => <option key={item.id} value={item.id}>
                {item.dataset} · {item.id.slice(0, 8)}
              </option>)}
            </select>
          </label>
          <p>Dataset {currentComparison.dataset_version} · Model {currentComparison.model}. Each pair uses the same prepared evidence.</p>
          <button className="icon" onClick={() => {
            const url = URL.createObjectURL(new Blob([JSON.stringify(currentComparison, null, 2)], {type: "application/json"}));
            const link = document.createElement("a");
            link.href = url; link.download = "tracepilot-comparison-" + currentComparison.id + ".json"; link.click();
            window.setTimeout(() => URL.revokeObjectURL(url), 1000);
          }}>Download comparison JSON</button>
          <div className="comparison-totals">
            {(["baseline", "candidate"] as const).map((variant) => {
              const rows = currentComparison.results.map((row) => row[variant]);
              const valid = rows.filter((row) => Object.values(row.checks).every(Boolean)).length;
              const reviewed = rows.filter((row) => row.review);
              const supported = reviewed.filter((row) => row.review?.verdict === "supported").length;
              return <div key={variant}>
                <strong>{variant === "baseline" ? "Original" : "Proposed"}</strong>
                <span>Structural passes {valid} / {rows.length}</span>
                <span>Reports reviewed {reviewed.length} / {rows.filter((row) => row.report).length}</span>
                <span>Supported {supported} / {reviewed.length}</span>
              </div>;
            })}
          </div>
          <div className="case-list">
            {currentComparison.results.map((row) => <article className="case-card" key={row.case_id}>
              <h3>{humanLabel(row.case_id)}</h3><p>{row.problem}</p>
              <details><summary>View shared evidence and expectations</summary><pre>{JSON.stringify({evidence: row.evidence, expected: row.expected}, null, 2)}</pre></details>
              <div className="compare-columns">
                {(["baseline", "candidate"] as const).map((variant) => (
                  <Variant key={variant} title={variant} side={row[variant]} disabled={busy}
                    onSave={(verdict, note) => perform(() => review(row, variant, verdict, note))} />
                ))}
              </div>
            </article>)}
          </div>
        </> : <p className="improvement-empty">Run a comparison to see the case-by-case results.</p>}
        {currentProposal && <div className="adoption">
          <p><strong>Current guidance:</strong> {active ? active.id.slice(0, 8) : "Original baseline"}</p>
          <p>{sample
            ? "This choice is for demonstration only and does not change the prepared investigations."
            : "Choose after inspecting the results. Suggestions are never applied automatically."}</p>
          <div className="improvement-actions">
            <button className="primary" disabled={busy || !comparisons.some((item) => item.dataset === "development")}
              onClick={() => {
                if (window.confirm(sample
                  ? "Mark this scripted example as selected in this browser tab?"
                  : "Use this guidance for future local SlotSync investigations?")) {
                  void perform(async () => {
                    await request("/improvements/proposals/" + currentProposal.id + "/adopt", {}, "PUT");
                    await refresh(); setMessage("Guidance activated.");
                  });
                }
              }}>Use this guidance</button>
            <button className="icon" disabled={busy || !active} onClick={() => perform(async () => {
              await request("/improvements/baseline", {}, "PUT"); await refresh(); setMessage("Original guidance restored.");
            })}>Restore original</button>
          </div>
        </div>}
      </div>
    </section>
  );
}

function Variant({ title, side, disabled, onSave }: {
  title: string; side: Side; disabled: boolean; onSave: (verdict: string, note: string) => Promise<void>;
}) {
  const [verdict, setVerdict] = useState(side.review?.verdict || "");
  const [note, setNote] = useState(side.review?.note || "");
  useEffect(() => { setVerdict(side.review?.verdict || ""); setNote(side.review?.note || ""); }, [side.review]);
  return <div className="variant">
    <h4>{title === "baseline" ? "Original" : "Proposed"}</h4>
    {side.report ? <>
      <p>{side.report.summary}</p>
      <ul>{side.report.next_checks.map((check, index) => <li key={index}>{check}</li>)}</ul>
      <p className="variant-meta">Provider time {side.duration_ms == null ? "—" : (side.duration_ms / 1000).toFixed(2) + " s"} · Tokens {side.input_tokens ?? "—"} / {side.output_tokens ?? "—"}</p>
      <p>Structural checks {Object.values(side.checks).filter(Boolean).length} / {Object.keys(side.checks).length}</p>
      <label>Human review
        <select value={verdict} onChange={(event) => setVerdict(event.target.value)} disabled={disabled}>
          <option value="">Choose verdict</option><option value="supported">Supported</option><option value="needs_revision">Needs revision</option>
        </select>
      </label>
      <label>Review note
        <textarea value={note} maxLength={1000} onChange={(event) => setNote(event.target.value)} disabled={disabled} />
      </label>
      <button className="icon" disabled={!verdict || disabled} onClick={() => void onSave(verdict, note)}>Save assessment</button>
      {side.review && <small>Saved · {humanLabel(side.review.verdict)}</small>}
    </> : <p role="alert">No report · {humanLabel(side.error || "unknown error")}</p>}
  </div>;
}
