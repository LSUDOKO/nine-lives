import { describe, expect, test } from "bun:test";
import committed from "../src/data/runs.json";
import { parseRuns } from "../src/data/runs.ts";
import { sampleRun } from "../scripts/make-sample.ts";

const shape = { workload: "w", seconds: 10, kills: 5, everyMs: 100 };
const valid = (): any => ({
  sample: true,
  generated: "2026-12-27T00:00:00Z",
  source: { commit: "c", run_url: "u", runner: "r", virtax: "v" },
  runs: [
    sampleRun("stock", { id: "a", title: "A", seed: 1, ...shape }),
    sampleRun("nine", { id: "b", title: "B", seed: 2, ...shape }),
  ],
});

describe("parseRuns", () => {
  test("accepts the committed file", () => {
    expect(parseRuns(committed).runs.length).toBe(committed.runs.length);
  });

  test("accepts a stock run and a Nine Lives run", () => {
    expect(parseRuns(valid())).toEqual(valid());
  });

  test.each([
    ["a missing sample flag", (f: any) => delete f.sample, "sample must be true or false"],
    ["an unknown kind", (f: any) => (f.runs[0].kind = "other"), "runs[0].kind must be one of stock, nine"],
    ["a kill out of order", (f: any) => (f.runs[1].kills[1].t_ms = 0), "runs[1].kills[1].t_ms must be"],
    ["a summary that disagrees with its kills", (f: any) => (f.runs[1].summary.survived -= 1), "runs[1].summary.survived must be"],
    ["an answered request without a time", (f: any) => (f.runs[1].client[0].ms = null), "a number when ok is true"],
    ["a lost machine with a standstill", (f: any) => (f.runs[0].kills[0].standstill_ms = 3), "null when the machine did not survive"],
    ["two runs with one id", (f: any) => (f.runs[1].id = f.runs[0].id), "unique"],
    ["a date that is not a date", (f: any) => (f.generated = "soon"), "an ISO date"],
  ])("rejects %s", (_name, spoil, message) => {
    const file = valid();
    spoil(file);
    expect(() => parseRuns(file)).toThrow(message);
  });
});
