import { expect, test } from "bun:test";
import { sampleRun } from "../scripts/make-sample.ts";
import { byWorkload, columns, momentAt } from "../src/data/replay.ts";

const long = sampleRun("nine", { id: "long", title: "t", workload: "w", seconds: 3600, kills: 1000, everyMs: 100, seed: 5 });

test("folding a long run keeps every request and the one that failed", () => {
  const client = structuredClone(long.client);
  client[9_001] = { t_ms: client[9_001]!.t_ms, ok: false, ms: null };
  const folded = columns(client, 0, 3_600_000, 800);
  expect(folded.reduce((n, c) => n + (c?.count ?? 0), 0)).toBe(client.length);
  expect(folded.reduce((n, c) => n + (c?.failed ?? 0), 0)).toBe(1);
  expect(Math.max(...folded.map((c) => c?.max ?? 0))).toBe(Math.max(...client.map((r) => r.ms ?? 0)));
});

test("a stock machine is lost at its first kill and stays lost", () => {
  const run = sampleRun("stock", { id: "s", title: "t", workload: "w", seconds: 10, kills: 3, everyMs: 100, seed: 5 });
  const at = run.kills[0]!.t_ms;
  expect(momentAt(run, at - 1)).toMatchObject({ kills: 0, lost: null });
  expect(momentAt(run, at)).toMatchObject({ kills: 1, lost: run.kills[0] });
  expect(momentAt(run, 10_000).lost).toEqual(run.kills[0]!);
});

test("a Nine Lives machine stands still only for its standstill", () => {
  const kill = long.kills.find((k) => k.standstill_ms)!;
  expect(momentAt(long, kill.t_ms + kill.standstill_ms! / 2).still).toEqual(kill);
  expect(momentAt(long, kill.t_ms + kill.standstill_ms! + 0.1).still).toBeNull();
});

test("runs with one workload stand together, stock first", () => {
  const stock = sampleRun("stock", { id: "s", title: "t", workload: "w", seconds: 1, kills: 1, everyMs: 100, seed: 5 });
  expect(byWorkload([long, stock]).get("w")!.map((r) => r.id)).toEqual(["s", "long"]);
});
