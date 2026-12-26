import { describe, expect, it } from 'vitest';
import { through, wiring, type Point, type Room } from './cables';

// The Flight page on the PC, the same on a tablet and the SETUP page.
const PC: Room = { top: 64, bottom: 628, left: [568, 614], right: [1332, 1379], sag: 36, gaps: [342, 464], width: 1920, rim: true };
const TABLET: Room = { top: 124, bottom: 850, left: [500, 535], right: null, sag: 36, gaps: [], width: 1366, rim: true };
const SETUP: Room = { top: 64, bottom: 628, left: [466, 500], right: [1420, 1454], sag: 24, gaps: [262, 403], width: 1920, rim: true };

/** All points of a path, with the handles of its curves: the curve stays inside their hull. */
function points(d: string): Point[] {
  const numbers = d.match(/-?\d+(\.\d+)?/g)!.map(Number);
  return numbers.flatMap((x, i) => (i % 2 ? [] : [[x, numbers[i + 1]] as Point]));
}

describe('cables', () => {
  it('draws one smooth line through all points', () => {
    expect(through([[0, 0], [10, 20], [0, 40]])).toBe('M0 0C1.7 3.3 10 13.3 10 20C10 26.7 1.7 36.7 0 40');
  });

  for (const [name, room] of Object.entries({ PC, TABLET, SETUP })) {
    it(`keeps them out of the modules: ${name}`, () => {
      const { cables, fittings } = wiring(room);
      expect(cables.length).toBeGreaterThan(8);
      expect(fittings.length).toBeGreaterThan(4);
      const inside = ([x, y]: Point, slack: number) =>
        // The band under the top bar, the rim above the lamp row, the strips, the gap between two modules.
        y <= room.top + room.sag + slack ||
        y >= room.bottom - 14 - slack ||
        (x >= room.left[0] - slack && x <= room.left[1] + slack) ||
        (room.right !== null && x >= room.right[0] - slack && x <= room.right[1] + slack) ||
        room.gaps.some((gap) => Math.abs(y - gap) <= 8 + slack);
      for (const { d } of cables) for (const point of points(d)) expect(inside(point, 3), `${point}`).toBe(true);
      for (const { x, y } of fittings) expect(inside([x, y], 3), `${x} ${y}`).toBe(true);
    });
  }

  it('leaves out what has no room: no right strip on a tablet, no rim on foot', () => {
    expect(wiring(TABLET).cables.length).toBeLessThan(wiring(PC).cables.length);
    expect(wiring({ ...PC, rim: false }).cables.length).toBe(wiring(PC).cables.length - 1);
  });
});
