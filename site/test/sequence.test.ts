import { expect, test } from "bun:test";
import { pose, STEPS } from "../src/scene/sequence.ts";

test("after one kill the picture is the running one, one life further", () => {
  const start = pose(0);
  const end = pose(STEPS);
  expect(end.next).toBe(start.old);
  expect(end.keeperGlow).toBeCloseTo(start.keeperGlow);
  expect([end.old, end.keeperAt, end.turn, end.clock, end.read, end.smoke]).toEqual([0, 1, 1, 1, 0, 0]);
});

test("the machine stands still from the kill until the new monitor is lit", () => {
  for (let k = 1.1; k <= 5; k += 0.1) expect(pose(k).clock).toBe(0);
  expect(pose(5).next).toBe(1);
});
