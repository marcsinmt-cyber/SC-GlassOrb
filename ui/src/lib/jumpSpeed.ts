// How fast a quantum jump is, compared with its own fastest part: the pace of the hyperspace effect.
// The game sends only the distance and the time left. In the recorded jump the distance hardly moves at
// first and then falls fast; the average needed for the rest of the way tells that apart from the start.

/** The speed is measured over at least this time, because the frames do not come evenly. */
const WINDOW_S = 0.3;

export class JumpSpeed {
  private points: { at: number; distance: number }[] = [];
  private fastest = 0;
  private value = 0;

  /** For the next jump. */
  reset() {
    this.points = [];
    this.fastest = 0;
    this.value = 0;
  }

  /** Takes the values of a frame that came at `at` seconds; returns 0 (slow) to 1 (as fast as it gets). */
  observe(at: number, distance: number | null, eta: number | null): number {
    // The game may clear the distance before the jump ends: keep the pace.
    if (distance === null) return this.value;
    this.points.push({ at, distance });
    while (this.points.length > 2 && at - this.points[1].at >= WINDOW_S) this.points.shift();
    const [first] = this.points;
    if (at - first.at < WINDOW_S) return this.value;
    const rate = Math.max(0, (first.distance - distance) / (at - first.at));
    this.fastest = Math.max(this.fastest, rate);
    const needed = eta !== null && eta > 0 ? distance / eta : 0;
    const top = Math.max(this.fastest, needed);
    this.value = top > 0 ? rate / top : 0;
    return this.value;
  }
}
