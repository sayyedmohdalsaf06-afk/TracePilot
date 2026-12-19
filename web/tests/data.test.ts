import { test } from "node:test";
import assert from "node:assert/strict";
import {
  runLabel,
  reviewCount,
  summarize,
  duration,
  type Run,
} from "../src/data";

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

test("distinguish no reviews from zero supported reports", () => {
  assert.equal(reviewCount(0, 0), "—");
  assert.equal(reviewCount(0, 3), "0 / 3");
});

test("history distinguishes a provider failure from observed database state", () => {
  const run = {
    service: "checkout",
    steps: [{ status: "completed", result: { database: "unreachable" } }],
  } as Run;
  assert.equal(runLabel(run), "Database unreachable");
  assert.equal(
    runLabel({ ...run, agent_metadata: { error: "provider_timeout" } } as Run),
    "provider timeout",
  );
});

test("history preserves the symptom when the cause is unknown", () => {
  const run = {
    status: "inconclusive",
    steps: [
      {
        status: "completed",
        result: {
          entries: [
            { message: "Simulated checkout latency exceeded threshold" },
          ],
        },
      },
    ],
  } as Run;
  assert.equal(runLabel(run), "Latency warning");
});

test("scripted cases do not contribute latency samples", () => {
  assert.equal(
    summarize([{ agent_metadata: { duration_ms: null } }] as Run[]).median,
    null,
  );
});

test("SlotSync history identifies the current probe result", () => {
  const run = {
    service: "slotsync",
    status: "inconclusive",
    steps: [{ tool: "slotsync_workshop_probe", status: "completed", result: { status: "unreachable" } }],
  } as Run;
  assert.equal(runLabel(run), "SlotSync unreachable");
});
