import { expect, test } from "bun:test";
import { Resolution } from "../src/scene/adapt.ts";

const run = (r: Resolution, windows: number, ms: () => number) => {
  for (let i = 0; i < windows * 80; i++) r.frame(ms());
};

test("a fast machine keeps its resolution", () => {
  const r = new Resolution(1.5);
  run(r, 5, () => 16.7);
  expect(r.ratio).toBe(1.5);
});

test("a slow GPU gets fewer pixels until it is fast enough", () => {
  const r = new Resolution(1.5);
  run(r, 8, () => 8 + 14 * r.ratio);
  expect(r.ratio).toBe(0.75);
});

test("when fewer pixels do not help, the picture stays sharp", () => {
  const r = new Resolution(1.5);
  run(r, 8, () => 33);
  expect(r.ratio).toBe(1.5);
});
