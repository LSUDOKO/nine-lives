import { expect, test } from "bun:test";
import { existsSync, readFileSync } from "node:fs";
import { PARTS, PICTURES, PLAYS, STATES } from "../src/rig/states.ts";

const read = (path: string) => readFileSync(new URL(`../${path}`, import.meta.url), "utf8");

test("every state has its picture, in both sizes", () => {
  for (const picture of PICTURES)
    for (const size of ["", "-960"]) expect(existsSync(new URL(`../src/art/rig-${picture}${size}.avif`, import.meta.url))).toBe(true);
});

test("the steps and the buttons on the page name states that exist", () => {
  const home = read("index.html");
  const steps = [...home.matchAll(/data-step="(\w+)"/g)].map((m) => m[1]!);
  const plays = [...home.matchAll(/data-play="(\w+)"/g)].map((m) => m[1]!);
  expect(steps).toEqual(["run", "killed", "held", "next", "on"]);
  for (const step of steps) expect(STATES).toHaveProperty(step);
  for (const play of plays) expect(PLAYS).toHaveProperty(play);
});

test("the picture has a name for each part", () => {
  for (const part of PARTS) expect(read("src/partials/rig.html")).toContain(`data-flag="${part}"`);
});

test("the page keeps to its own security policy, which forbids inline styles", () => {
  for (const file of ["index.html", "how.html", "runs.html", "docs.html", "404.html", "src/partials/rig.html"]) expect(read(file)).not.toMatch(/ style="/);
  expect(read("public/_headers")).toContain("media-src 'self'");
});
