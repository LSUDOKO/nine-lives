/** What was killed. For "heir" and "young" it is the monitor and then the new one: at its work, or just after. */
export const TARGETS = ["monitor", "keeper", "heir", "young", "crash", "storage", "both", "group", "oom", "torn"] as const;
export type Target = (typeof TARGETS)[number];

export type Kill = {
  t_ms: number;
  target: Target;
  pid: number;
  /** Time until the machine ran again. Null when it never did. */
  standstill_ms: number | null;
  survived: boolean;
};

export type ClientSample = {
  t_ms: number;
  ok: boolean;
  /** Response time. Null when the request had no answer. */
  ms: number | null;
};

export type Spread = { p50: number | null; p99: number | null; max: number | null };

export type Summary = {
  kills: number;
  survived: number;
  connections_reset: number;
  checksum_ok: boolean | null;
  /** From the kill until the machine had its next monitor. */
  standstill_ms: Spread;
  /** How long the client waited for the answer that the kill held up. */
  waited_ms: Spread;
};

export type Run = {
  id: string;
  title: string;
  kind: "stock" | "nine";
  workload: string;
  kills: Kill[];
  client: ClientSample[];
  summary: Summary;
};

export type RunsFile = {
  sample: boolean;
  generated: string;
  source: { commit: string; run_url: string; runner: string; virtax: string };
  runs: Run[];
};

type Obj = Record<string, unknown>;

class InvalidRuns extends Error {
  constructor(path: string, want: string, got: unknown) {
    super(`runs.json: ${path} must be ${want}, got ${JSON.stringify(got) ?? "nothing"}`);
    this.name = "InvalidRuns";
  }
}

function obj(v: unknown, path: string): Obj {
  if (typeof v !== "object" || v === null || Array.isArray(v)) throw new InvalidRuns(path, "an object", v);
  return v as Obj;
}
function list<T>(v: unknown, path: string, item: (v: unknown, path: string) => T): T[] {
  if (!Array.isArray(v)) throw new InvalidRuns(path, "a list", v);
  return v.map((x, i) => item(x, `${path}[${i}]`));
}
function str(v: unknown, path: string): string {
  if (typeof v !== "string" || v.trim() === "") throw new InvalidRuns(path, "a non-empty string", v);
  return v;
}
function bool(v: unknown, path: string): boolean {
  if (typeof v !== "boolean") throw new InvalidRuns(path, "true or false", v);
  return v;
}
function num(v: unknown, path: string): number {
  if (typeof v !== "number" || !Number.isFinite(v) || v < 0) throw new InvalidRuns(path, "a number of 0 or more", v);
  return v;
}
function count(v: unknown, path: string): number {
  const n = num(v, path);
  if (!Number.isInteger(n)) throw new InvalidRuns(path, "a whole number", v);
  return n;
}
function orNull<T>(v: unknown, path: string, f: (v: unknown, path: string) => T): T | null {
  return v === null ? null : f(v, path);
}
function oneOf<const T extends string>(v: unknown, path: string, options: readonly T[]): T {
  if (!options.includes(v as T)) throw new InvalidRuns(path, `one of ${options.join(", ")}`, v);
  return v as T;
}
function inOrder<T extends { t_ms: number }>(rows: T[], path: string): T[] {
  rows.forEach((r, i) => {
    const before = rows[i - 1];
    if (before && r.t_ms < before.t_ms) throw new InvalidRuns(`${path}[${i}].t_ms`, `${before.t_ms} or later`, r.t_ms);
  });
  return rows;
}

function parseKill(v: unknown, path: string): Kill {
  const o = obj(v, path);
  const kill: Kill = {
    t_ms: num(o.t_ms, `${path}.t_ms`),
    target: oneOf(o.target, `${path}.target`, TARGETS),
    pid: count(o.pid, `${path}.pid`),
    standstill_ms: orNull(o.standstill_ms, `${path}.standstill_ms`, num),
    survived: bool(o.survived, `${path}.survived`),
  };
  if (!kill.survived && kill.standstill_ms !== null) {
    throw new InvalidRuns(`${path}.standstill_ms`, "null when the machine did not survive", kill.standstill_ms);
  }
  return kill;
}

function parseClient(v: unknown, path: string): ClientSample {
  const o = obj(v, path);
  const sample: ClientSample = {
    t_ms: num(o.t_ms, `${path}.t_ms`),
    ok: bool(o.ok, `${path}.ok`),
    ms: orNull(o.ms, `${path}.ms`, num),
  };
  if (sample.ok && sample.ms === null) throw new InvalidRuns(`${path}.ms`, "a number when ok is true", null);
  return sample;
}

function parseSpread(v: unknown, path: string): Spread {
  const o = obj(v, path);
  return { p50: orNull(o.p50, `${path}.p50`, num), p99: orNull(o.p99, `${path}.p99`, num), max: orNull(o.max, `${path}.max`, num) };
}

function parseRun(v: unknown, path: string): Run {
  const o = obj(v, path);
  const s = obj(o.summary, `${path}.summary`);
  const run: Run = {
    id: str(o.id, `${path}.id`),
    title: str(o.title, `${path}.title`),
    kind: oneOf(o.kind, `${path}.kind`, ["stock", "nine"]),
    workload: str(o.workload, `${path}.workload`),
    kills: inOrder(list(o.kills, `${path}.kills`, parseKill), `${path}.kills`),
    client: inOrder(list(o.client, `${path}.client`, parseClient), `${path}.client`),
    summary: {
      kills: count(s.kills, `${path}.summary.kills`),
      survived: count(s.survived, `${path}.summary.survived`),
      connections_reset: count(s.connections_reset, `${path}.summary.connections_reset`),
      checksum_ok: orNull(s.checksum_ok, `${path}.summary.checksum_ok`, bool),
      standstill_ms: parseSpread(s.standstill_ms, `${path}.summary.standstill_ms`),
      waited_ms: parseSpread(s.waited_ms, `${path}.summary.waited_ms`),
    },
  };
  const survived = run.kills.filter((k) => k.survived).length;
  if (run.summary.kills !== run.kills.length) {
    throw new InvalidRuns(`${path}.summary.kills`, `${run.kills.length}, the length of kills`, run.summary.kills);
  }
  if (run.summary.survived !== survived) {
    throw new InvalidRuns(`${path}.summary.survived`, `${survived}, the kills that survived`, run.summary.survived);
  }
  return run;
}

export function parseRuns(v: unknown): RunsFile {
  const o = obj(v, "file");
  const source = obj(o.source, "source");
  const generated = str(o.generated, "generated");
  if (Number.isNaN(Date.parse(generated))) throw new InvalidRuns("generated", "an ISO date", generated);
  const runs = list(o.runs, "runs", parseRun);
  runs.forEach((r, i) => {
    if (runs.findIndex((x) => x.id === r.id) !== i) throw new InvalidRuns(`runs[${i}].id`, "unique", r.id);
  });
  return {
    sample: bool(o.sample, "sample"),
    generated,
    source: {
      commit: str(source.commit, "source.commit"),
      run_url: str(source.run_url, "source.run_url"),
      runner: str(source.runner, "source.runner"),
      virtax: str(source.virtax, "source.virtax"),
    },
    runs,
  };
}
