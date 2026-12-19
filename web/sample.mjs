// Convert the offline benchmark into browser-only examples without synthetic performance metrics.
import { readFileSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { mkdtempSync, rmSync } from "node:fs";

const dir = mkdtempSync(join(tmpdir(), "tracepilot-"));
try {
  const output = join(dir, "fixtures.json");
  execFileSync("python", ["benchmark.py", "--output", output], {
    cwd: "..",
    stdio: "inherit",
  });
  const rows = JSON.parse(readFileSync(output, "utf8"));
  const cases = rows.map((r, i) => ({
    id: r.case,
    problem: r.problem,
    service: "checkout",
    status: r.status,
    created_at: new Date(Date.now() - i * 60000).toISOString(),
    review: null,
    report: r.report,
    steps: r.steps.map((s, j) => ({
      ...s,
      evidence_id: j + 1,
      duration_ms: null,
    })),
    agent_metadata: {
      model: r.model,
      prompt_version: r.prompt_version,
      model_calls: 0,
      duration_ms: null,
      input_tokens: null,
      output_tokens: null,
      error: null,
      report_origin: r.report_origin === "model" ? "scripted" : r.report_origin,
    },
  }));
  writeFileSync("dist/cases.json", JSON.stringify(cases));
} finally {
  rmSync(dir, { recursive: true, force: true });
}
