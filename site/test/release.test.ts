import { expect, test } from "bun:test";
import { sampleRun } from "../scripts/make-sample.ts";
import { releaseBlockers } from "../src/data/release.ts";
import type { RunsFile } from "../src/data/runs.ts";

const shape = { title: "t", workload: "w", seconds: 5, kills: 2, everyMs: 100, seed: 3 };
const measured: RunsFile = {
  sample: false,
  generated: "2026-12-30T00:00:00Z",
  source: { commit: "c", run_url: "u", runner: "r", virtax: "v" },
  runs: [sampleRun("stock", { id: "a", ...shape }), sampleRun("nine", { id: "b", ...shape })],
};

test("measured runs and finished text may be published", () => {
  expect(releaseBlockers(measured, { "a.md": "Done." })).toEqual([]);
});

test("sample data blocks the release", () => {
  expect(releaseBlockers({ ...measured, sample: true }, {})).toHaveLength(1);
});

test("a missing side of the comparison blocks the release", () => {
  expect(releaseBlockers({ ...measured, runs: measured.runs.slice(1) }, {})).toEqual(['src/data/runs.json has no run of kind "stock"']);
});

test("a TODO blocks the release and names its line", () => {
  expect(releaseBlockers(measured, { "install.md": "# Install\n\nTODO: the command" })).toEqual(["src/content/install.md:3 TODO: the command"]);
});
