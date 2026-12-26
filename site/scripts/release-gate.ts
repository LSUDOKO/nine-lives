import { readdirSync, readFileSync } from "node:fs";
import { releaseBlockers } from "../src/data/release.ts";
import { parseRuns } from "../src/data/runs.ts";

const src = new URL("../src/", import.meta.url);
const runs = parseRuns(JSON.parse(readFileSync(new URL("data/runs.json", src), "utf8")));
const content = Object.fromEntries(
  readdirSync(new URL("content/", src))
    .filter((f) => f.endsWith(".md"))
    .map((f) => [f, readFileSync(new URL(`content/${f}`, src), "utf8")]),
);

const blockers = releaseBlockers(runs, content);
if (blockers.length) {
  console.error(`build:production refused:\n${blockers.map((b) => `  ${b}`).join("\n")}`);
  process.exit(1);
}
