export const sample = import.meta.env?.MODE === "sample";

export interface Step {
  evidence_id: number;
  tool: string;
  status: string;
  duration_ms: number | null;
  arguments: Record<string, unknown> | null;
  result: {
    status?: string;
    database?: string;
    entries?: { message?: string; status?: string; timestamp?: string }[];
    error?: string;
  };
}
export interface Run {
  id: string;
  problem: string;
  service: string;
  created_at: string;
  status: string;
  steps: Step[];
  report: null | {
    summary: string;
    possible_cause: string | null;
    confidence: string;
    uncertainty: string;
    next_checks: string[];
    evidence_ids: number[];
  };
  agent_metadata: null | {
    model: string;
    prompt_version: string;
    guidance_id?: string | null;
    model_calls: number;
    duration_ms: number | null;
    input_tokens: number | null;
    output_tokens: number | null;
    report_origin?: string;
    error: string | null;
  };
  review: null | { verdict: string; note: string; reviewed_at: string };
}
export type Health = { status: string; database: string };
export const scenarios = {
  database_failure: "Database failure",
  checkout_unavailable: "Checkout unavailable",
  slow_response: "Slow response",
  insufficient_evidence: "Insufficient evidence",
  healthy: "Healthy checkout",
};

export async function request<T>(
  path: string,
  data?: object,
  method = "POST",
): Promise<T> {
  if (sample)
    return (await import("./sample")).sampleRequest(path, data) as Promise<T>;
  const response = await fetch(
    "/api" + path,
    data
      ? {
          method,
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : undefined,
  );
  const payload = await response.json().catch(() => null);
  if (!response.ok || !payload) {
    if (payload?.detail === "gemini_not_configured")
      throw Error(
        "Configure Gemini in the API terminal or choose evidence only.",
      );
    throw Error(
      typeof payload?.detail === "string"
        ? payload.detail
        : "Cannot reach TracePilot. Check the API server and database migration.",
    );
  }
  return payload;
}

export async function startRun(
  scenario: string,
  problem: string,
  mode: string,
) {
  if (scenario) {
    await request("/demo/demo/scenario", { scenario });
    const response = await fetch("/api/demo/checkout", { method: "POST" });
    const event = await response.json();
    const success = ["healthy", "slow_response"].includes(scenario);
    if (!event.simulated || response.status !== (success ? 200 : 503))
      throw Error("DemoShop did not return the expected checkout event.");
  }
  return request<Run>("/investigations", {
    service: "checkout",
    problem,
    mode,
  });
}

export function summarize(runs: Run[]) {
  const reports = runs.filter((r) => r.report);
  const reviewed = reports.filter((r) => r.review);
  const times = runs
    .flatMap((r) =>
      r.agent_metadata?.duration_ms != null
        ? [r.agent_metadata.duration_ms]
        : [],
    )
    .sort((a, b) => a - b);
  const mid = Math.floor(times.length / 2);
  return {
    reports: reports.length,
    reviewed: reviewed.length,
    supported: reviewed.filter((r) => r.review?.verdict === "supported").length,
    failed: runs.filter((r) => r.status === "failed").length,
    median: times.length
      ? (times[mid] + times[Math.floor((times.length - 1) / 2)]) / 2
      : null,
  };
}
export const duration = (ms?: number | null) =>
  ms == null ? "—" : (ms / 1000).toFixed(2) + " s";
export const date = (value: string) =>
  new Date(value).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
export const readable = (s: string) => s.replaceAll("_", " ");

// Summarize recorded observations without inferring a diagnosis or scenario.
export function runLabel(run: Run) {
  if (run.agent_metadata?.error) return readable(run.agent_metadata.error);
  const checks = run.steps.filter((step) => step.status === "completed");
  if (checks.some((step) => step.result.database === "unreachable"))
    return "Database unreachable";
  if (run.service === "slotsync") {
    const probe = checks.find((step) => step.tool === "slotsync_workshop_probe");
    if (probe?.result.status === "unreachable") return "SlotSync unreachable";
    if (probe?.result.status === "responding") return "SlotSync responding";
    if (probe?.result.status) return readable(probe.result.status);
  }
  if (checks.some((step) => step.result.status === "unavailable"))
    return "Checkout unavailable";
  if (
    checks.some((step) =>
      step.result.entries?.some((entry) =>
        (entry.message || "").includes("latency exceeded"),
      ),
    )
  )
    return "Latency warning";
  if (
    checks.some((step) =>
      step.result.entries?.some(
        (entry) => entry.message === "Demo checkout completed",
      ),
    )
  )
    return "Successful checkout observed";
  if (run.status === "inconclusive") return "Insufficient evidence";
  return run.service;
}

export function reviewCount(count: number, total: number) {
  return total ? count + " / " + total : "—";
}
