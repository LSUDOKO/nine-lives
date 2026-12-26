import type { ClientSample, Kill, Run } from "./runs.ts";

export type Column = { min: number; max: number; failed: number; count: number };

/** Index of the first row at or after `t`. Rows are sorted by time. */
export function firstAt(rows: readonly { t_ms: number }[], t: number): number {
  let low = 0;
  let high = rows.length;
  while (low < high) {
    const mid = (low + high) >> 1;
    if (rows[mid]!.t_ms < t) low = mid + 1;
    else high = mid;
  }
  return low;
}

/** Folds the requests between two times into `width` columns. A failed request is counted, never dropped. */
export function columns(client: readonly ClientSample[], from: number, to: number, width: number): (Column | null)[] {
  const out: (Column | null)[] = Array.from({ length: width }, () => null);
  for (let i = firstAt(client, from); i < client.length; i++) {
    const row = client[i]!;
    if (row.t_ms > to) break;
    const x = Math.min(width - 1, Math.floor(((row.t_ms - from) / (to - from)) * width));
    const c = (out[x] ??= { min: Infinity, max: -Infinity, failed: 0, count: 0 });
    c.count++;
    if (!row.ok) c.failed++;
    if (row.ms !== null) {
      c.min = Math.min(c.min, row.ms);
      c.max = Math.max(c.max, row.ms);
    }
  }
  return out;
}

export type Moment = {
  kills: number;
  /** The kill the machine did not survive, once it has happened. */
  lost: Kill | null;
  /** The kill the machine is standing still for right now. */
  still: Kill | null;
};

export function momentAt(run: Run, t: number): Moment {
  const past = run.kills.slice(0, firstAt(run.kills, t + 1e-6));
  const last = past.at(-1);
  return {
    kills: past.length,
    lost: past.find((k) => !k.survived) ?? null,
    still: last?.standstill_ms && t < last.t_ms + last.standstill_ms ? last : null,
  };
}

export function duration(runs: readonly Run[]): number {
  return Math.max(1, ...runs.flatMap((r) => [r.client.at(-1)?.t_ms ?? 0, r.kills.at(-1)?.t_ms ?? 0]));
}

/** Runs with one workload are shown together: stock first, then Nine Lives. */
export function byWorkload(runs: readonly Run[]): Map<string, Run[]> {
  const groups = new Map<string, Run[]>();
  for (const run of runs) groups.set(run.workload, [...(groups.get(run.workload) ?? []), run]);
  for (const group of groups.values()) group.sort((a, b) => Number(a.kind === "nine") - Number(b.kind === "nine"));
  return groups;
}
