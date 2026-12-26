import type { RunsFile } from "./runs.ts";

/** Reasons why the site must not be published as the real one. Empty means it may. */
export function releaseBlockers(runs: RunsFile, content: Record<string, string>): string[] {
  const blockers: string[] = [];
  if (runs.sample) blockers.push("src/data/runs.json holds sample data (\"sample\": true)");
  for (const kind of ["stock", "nine"] as const) {
    if (!runs.runs.some((r) => r.kind === kind)) blockers.push(`src/data/runs.json has no run of kind "${kind}"`);
  }
  for (const [name, text] of Object.entries(content)) {
    text.split("\n").forEach((line, i) => {
      if (/\bTODO\b/.test(line)) blockers.push(`src/content/${name}:${i + 1} ${line.trim()}`);
    });
  }
  return blockers;
}
