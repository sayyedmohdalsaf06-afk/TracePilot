import { test } from "node:test";
import assert from "node:assert/strict";
import { sampleRequest } from "../src/sample";

test("scripted improvement keeps feedback, comparison and assessments in the tab", async () => {
  const storage = new Map<string, string>();
  const session = {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => { storage.set(key, value); },
    removeItem: (key: string) => { storage.delete(key); },
    clear: () => storage.clear(),
    key: (index: number) => [...storage.keys()][index] ?? null,
    get length() { return storage.size; },
  } as Storage;
  Object.defineProperty(globalThis, "sessionStorage", { value: session, configurable: true });
  const initial = await sampleRequest("/improvements") as { feedback: {id: string}[] };
  assert.equal(initial.feedback.length, 1);
  const proposal = await sampleRequest("/improvements/proposals", {feedback_ids: [initial.feedback[0].id]}) as {id: string};
  const comparison = await sampleRequest(`/improvements/proposals/${proposal.id}/compare`, {dataset: "development"}) as {
    id: string; results: {case_id: string}[];
  };
  assert.equal(comparison.results.length, 2);
  await sampleRequest(`/improvements/comparisons/${comparison.id}/review`, {
    case_id: comparison.results[0].case_id, variant: "candidate", verdict: "supported", note: "Useful",
  });
  await sampleRequest(`/improvements/proposals/${proposal.id}/adopt`, {});
  const saved = await sampleRequest("/improvements") as {
    proposals: {status: string}[]; comparisons: {results: {candidate: {review: {note: string}}}[]}[];
  };
  assert.equal(saved.proposals[0].status, "active");
  assert.equal(saved.comparisons[0].results[0].candidate.review.note, "Useful");
  await sampleRequest("/improvements/baseline", {});
  const restored = await sampleRequest("/improvements") as {proposals: {status: string}[]};
  assert.equal(restored.proposals[0].status, "draft");
});
