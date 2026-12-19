import type { Run } from "./data";


type ExampleSide = {
  report: { summary: string; uncertainty: string; next_checks: string[] };
  error: null; duration_ms: null; input_tokens: null; output_tokens: null;
  checks: Record<string, boolean>;
  review?: { verdict: string; note: string; reviewed_at: string };
};
type ExampleComparison = {
  id: string; proposal_id: string; dataset: string; dataset_version: string; model: string;
  results: { case_id: string; problem: string; evidence: object[]; baseline: ExampleSide; candidate: ExampleSide }[];
};
type ExampleState = {
  feedback: { id: string; problem: string; note: string }[];
  proposals: { id: string; guidance: string; feedback_ids: string[]; feedback_snapshot: {problem: string; note: string}[]; provider: string; model: string; status: string }[];
  comparisons: ExampleComparison[];
};

const improvementKey = "tracepilot:example-improvements:v1";
function loadImprovement(): ExampleState {
  try {
    return JSON.parse(sessionStorage.getItem(improvementKey) || "null") || {
      feedback: [{ id: "example-feedback", problem: "The local workshop endpoint is unreachable.",
        note: "The proposed infrastructure checks were too broad for a local Docker setup." }],
      proposals: [], comparisons: [],
    };
  } catch {
    return { feedback: [], proposals: [], comparisons: [] };
  }
}
function saveImprovement(value: ExampleState) {
  sessionStorage.setItem(improvementKey, JSON.stringify(value));
}
function exampleSide(problem: string, candidate: boolean): ExampleSide {
  return {
    report: { summary: problem, uncertainty: "The cause is not established from this example.",
      next_checks: candidate ? ["Inspect the local application container and its recent logs."]
        : ["Inspect infrastructure and load balancer metrics."] },
    error: null, duration_ms: null, input_tokens: null, output_tokens: null,
    checks: { report_created: true, uncertainty_retained: true, valid_evidence_links: true, follow_up_present: true },
  };
}
function sampleComparison(proposalId: string, dataset: string): ExampleComparison {
  const entries = dataset === "heldout"
    ? [["catalog-timeout", "The prepared catalog request timed out."]]
    : [["service-unreachable", "The prepared catalog endpoint is unreachable."],
       ["logs-unavailable", "The prepared application log source is unavailable."]];
  return {
    id: crypto.randomUUID(), proposal_id: proposalId, dataset,
    dataset_version: "example-cases-v1", model: "Scripted example",
    results: entries.map(([case_id, problem]) => ({ case_id, problem,
      evidence: [{ source: "prepared example", observation: problem }],
      baseline: exampleSide(problem, false), candidate: exampleSide(problem, true) })),
  };
}

function sampleImprovement(path: string, data?: object) {
  const state = loadImprovement();
  const body = (data || {}) as Record<string, unknown>;
  if (path === "/improvements") return state;
  if (path === "/improvements/proposals") {
    const proposal = { id: crypto.randomUUID(), guidance: "Prefer checks that apply to the local Docker environment.",
      feedback_ids: body.feedback_ids as string[], feedback_snapshot: state.feedback.filter((item) =>
        (body.feedback_ids as string[]).includes(item.id)).map(({problem, note}) => ({problem, note})),
      provider: "example", model: "Scripted example", status: "draft" };
    state.proposals.unshift(proposal); saveImprovement(state); return proposal;
  }
  if (path === "/improvements/baseline") {
    state.proposals.forEach((item) => { item.status = "draft"; });
    saveImprovement(state); return { status: "baseline" };
  }
  const proposalMatch = path.match(/^\/improvements\/proposals\/([^/]+)\/(compare|adopt)$/);
  if (proposalMatch) {
    const proposal = state.proposals.find((item) => item.id === proposalMatch[1]);
    if (!proposal) throw Error("Proposal not found.");
    if (proposalMatch[2] === "adopt") {
      state.proposals.forEach((item) => { item.status = "draft"; });
      proposal.status = "active"; saveImprovement(state); return proposal;
    }
    const result = sampleComparison(proposal.id, String(body.dataset));
    state.comparisons.unshift(result); saveImprovement(state); return result;
  }
  const reviewMatch = path.match(/^\/improvements\/comparisons\/([^/]+)\/review$/);
  if (reviewMatch) {
    const comparison = state.comparisons.find((item) => item.id === reviewMatch[1]);
    const row = comparison?.results.find((item) => item.case_id === body.case_id);
    const variant = body.variant === "candidate" ? "candidate" : "baseline";
    if (!comparison || !row) throw Error("Comparison not found.");
    row[variant].review = { verdict: String(body.verdict), note: String(body.note || ""), reviewed_at: new Date().toISOString() };
    saveImprovement(state); return comparison;
  }
  throw Error("Example action is unavailable.");
}

const key = (id: string) => "tracepilot:review:v1:" + id;
let cases: Run[] | undefined;

export async function sampleRequest(path: string, data?: object) {
  if (path.startsWith("/improvements")) return sampleImprovement(path, data);
  if (!cases) {
    const response = await fetch("./cases.json");
    if (!response.ok) throw Error("Sample cases could not be loaded.");
    cases = (await response.json()) as Run[];
  }
  if (path === "/investigations") {
    return cases.map((run) => ({
      ...run,
      review: JSON.parse(sessionStorage.getItem(key(run.id)) ?? "null"),
    }));
  }
  const run = cases.find((r) => path === "/investigations/" + r.id + "/review");
  if (!run || !data) throw Error("Select a sample case first.");
  const review = { ...data, reviewed_at: new Date().toISOString() };
  sessionStorage.setItem(key(run.id), JSON.stringify(review));
  return { ...run, review };
}
