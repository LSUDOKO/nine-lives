/**
 * One kill, as a number from 0 to 6. The hero plays it, the scroll walk scrubs it.
 *   0 running   1 SIGKILL   2 keeper wakes   3 state read   4 new monitor   5 machine goes on
 * At 6 the picture is the one at 0, one life further.
 */
export const STEPS = 6;
export const LIVES = 9;

export type Pose = {
  /** Light of the monitor that is killed, and of the one that takes over. */
  old: number;
  next: number;
  /** How far the keeper has moved from the old lamp to the next one. */
  keeperAt: number;
  keeperGlow: number;
  /** The beam that reads the processor state. */
  read: number;
  /** Speed of the machine's clock. At 0 it stands still with its state intact. */
  clock: number;
  smoke: number;
  /** How far the ring has turned towards the next lamp. */
  turn: number;
};

const ramp = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

export function pose(k: number): Pose {
  const waking = ramp(2, 2.6, k);
  const settled = ramp(5.1, 5.8, k);
  return {
    old: 1 - ramp(1, 1.14, k),
    next: ramp(4.55, 5, k),
    keeperAt: ramp(4, 4.6, k),
    keeperGlow: 0.22 + 0.78 * waking * (1 - settled),
    read: ramp(3, 3.35, k) * (1 - ramp(3.85, 4.1, k)),
    clock: 1 - ramp(1, 1.1, k) + ramp(5, 5.3, k),
    smoke: ramp(1.02, 1.3, k) * (1 - ramp(3.6, 5, k)),
    turn: ramp(4.3, 5.9, k),
  };
}
