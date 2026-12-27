/** Writes the development fixture. The numbers are invented, so `sample` is always true. */
import { writeFileSync } from "node:fs";
import type { ClientSample, Kill, Run, RunsFile } from "../src/data/runs.ts";

function random(seed: number) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 2 ** 32;
  };
}

const round = (n: number) => Math.round(n * 100) / 100;

function quantile(sorted: number[], q: number): number | null {
  return sorted.length ? (sorted[Math.min(sorted.length - 1, Math.floor(q * sorted.length))] ?? null) : null;
}

export function sampleRun(kind: Run["kind"], opts: { id: string; title: string; workload: string; seconds: number; kills: number; everyMs: number; seed: number }): Run {
  const rnd = random(opts.seed);
  const end = opts.seconds * 1000;
  const kills: Kill[] = [];
  for (let i = 0; i < opts.kills; i++) {
    const t_ms = round(((i + 0.55 + rnd() * 0.6) / (opts.kills + 0.5)) * end);
    const target = kind === "nine" && rnd() < 0.3 ? "keeper" : "monitor";
    const survived = kind === "nine";
    const standstill_ms = !survived ? null : target === "keeper" ? 0 : round(20 + rnd() * 40);
    kills.push({ t_ms, target, pid: 4000 + i * 7 + Math.floor(rnd() * 5), standstill_ms, survived });
    if (!survived) break;
  }
  const client: ClientSample[] = [];
  for (let t = 0; t < end; t += opts.everyMs) {
    const dead = kills.some((k) => !k.survived && k.t_ms <= t);
    const hit = kills.find((k) => k.standstill_ms && k.t_ms >= t && k.t_ms < t + opts.everyMs);
    client.push(dead ? { t_ms: t, ok: false, ms: null } : { t_ms: t, ok: true, ms: round(1.5 + rnd() * 1.2 + (hit?.standstill_ms ?? 0)) });
  }
  const still = kills.flatMap((k) => (k.standstill_ms ? [k.standstill_ms] : [])).sort((a, b) => a - b);
  return {
    id: opts.id,
    title: opts.title,
    kind,
    workload: opts.workload,
    kills,
    client,
    summary: {
      kills: kills.length,
      survived: kills.filter((k) => k.survived).length,
      connections_reset: kind === "nine" ? 0 : 1,
      checksum_ok: kind === "nine" ? true : null,
      standstill_ms: { p50: quantile(still, 0.5), p99: quantile(still, 0.99), max: still.at(-1) ?? null },
      waited_ms: { p50: quantile(still, 0.5), p99: quantile(still, 0.99), max: still.at(-1) ?? null },
    },
  };
}

if (import.meta.main) {
  const pg = { workload: "PostgreSQL", seconds: 60, everyMs: 100 };
  const tcp = { workload: "TCP stream", seconds: 40, everyMs: 100 };
  const file: RunsFile = {
    sample: true,
    generated: "2026-12-27T00:00:00Z",
    source: { commit: "sample", run_url: "https://example.invalid/sample", runner: "sample", virtax: "sample" },
    runs: [
      sampleRun("stock", { id: "sample-pg-stock", title: "PostgreSQL on stock virtax", kills: 9, seed: 11, ...pg }),
      sampleRun("nine", { id: "sample-pg-nine", title: "PostgreSQL on Nine Lives", kills: 9, seed: 12, ...pg }),
      sampleRun("stock", { id: "sample-tcp-stock", title: "TCP stream on stock virtax", kills: 14, seed: 21, ...tcp }),
      sampleRun("nine", { id: "sample-tcp-nine", title: "TCP stream on Nine Lives", kills: 14, seed: 22, ...tcp }),
    ],
  };
  writeFileSync(new URL("../src/data/runs.json", import.meta.url), `${JSON.stringify(file)}\n`);
}
