const WINDOW = 80;
const SLOW_MS = 20;
const LOWEST = 0.7;

/**
 * Picks the drawing resolution from the frame times. A slow second lowers it one step.
 * When a step did not help, the drawing is not what is slow, so it goes back and stops trying.
 */
export class Resolution {
  private window: number[] = [];
  private before: { ratio: number; median: number } | null = null;
  private settled = false;

  constructor(public ratio: number) {}

  /** Takes one frame time. Returns true when `ratio` has changed. */
  frame(ms: number): boolean {
    if (this.settled) return false;
    this.window.push(ms);
    if (this.window.length < WINDOW) return false;
    const median = this.window.sort((a, b) => a - b)[WINDOW / 2]!;
    this.window = [];
    if (this.before && median > this.before.median * 0.9) {
      this.ratio = this.before.ratio;
      this.settled = true;
      return true;
    }
    if (median <= SLOW_MS || this.ratio <= LOWEST) return false;
    this.before = { ratio: this.ratio, median };
    this.ratio = Math.max(LOWEST, this.ratio - 0.25);
    return true;
  }

  /** Forget half a window, after a pause or a change of size. */
  restart() {
    this.window = [];
  }
}
