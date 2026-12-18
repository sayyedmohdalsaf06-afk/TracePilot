import { test } from "node:test";
import assert from "node:assert/strict";
import { summarize, duration, type Run } from "../src/data";

test("empty evaluation does not imply a measured latency", () => {
  assert.equal(duration(summarize([]).median), "—");
});

test("include failures in latency and exclude unreviewed reports from reviewer counts", () => {
  const rows = [
    { status: "failed", report: null, agent_metadata: { duration_ms: 7000 } },
    {
      status: "completed",
      report: {},
      review: { verdict: "supported" },
      agent_metadata: { duration_ms: 3000 },
    },
    {
      status: "inconclusive",
      report: {},
      agent_metadata: { duration_ms: 1000 },
    },
    {
      status: "completed",
      report: {},
      review: { verdict: "needs_revision" },
      agent_metadata: { duration_ms: 2000 },
    },
  ] as Run[];
  assert.deepEqual(summarize(rows), {
    failed: 1,
    reports: 3,
    reviewed: 2,
    supported: 1,
    median: 2500,
  });
});
