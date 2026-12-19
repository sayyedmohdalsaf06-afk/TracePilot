import type { Run } from "./data";

const key = (id: string) => "tracepilot:review:v1:" + id;
let cases: Run[] | undefined;

export async function sampleRequest(path: string, data?: object) {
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
