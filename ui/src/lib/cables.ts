// The loose cables of the Grey's Market theme (panel/Cables.svelte): where they hang and how they run.
// Own drawing. They only use the room between the modules, so they never lie on a value, a name or a
// control: the strips left and right of the centre screen, the band under the top bar and the rim
// above the lamp row. All positions come from the page's own modules, so every page has them.

export type Point = [number, number];
export type Box = { left: number; top: number; right: number; bottom: number };

export interface Cable {
  /** Centre line. */
  d: string;
  /** Thickness and colour. */
  w: number;
  color: string;
  /** A corrugated hose has ribs. */
  hose?: boolean;
}
/** What sits on or at the end of a cable; turned by `angle` (0 = pointing down). */
export interface Fitting {
  kind: 'bare' | 'plug' | 'tie' | 'clip' | 'socket';
  x: number;
  y: number;
  angle: number;
  w: number;
  color: string;
}
export interface Wiring {
  cables: Cable[];
  fittings: Fitting[];
}

/** The free room of a page, in pixels of the panel. */
export interface Room {
  /** Lower edge of the top bar and upper edge of the lamp row (or of the screen). */
  top: number;
  bottom: number;
  /** Free strips left and right of the centre screen: x from, x to. */
  left: Point;
  right: Point | null;
  /** How far a cable may hang down from the top bar in front of the modules. */
  sag: number;
  /** Gaps between the modules of the right column. */
  gaps: number[];
  /** Right end of the board. */
  width: number;
  /** There is a rim at the bottom that a cable can lie on. */
  rim: boolean;
}

const BLACK = '#23231f';
const HOSE = '#45453d';
const RED = '#93382a';
const YELLOW = '#bb8f2f';
const WHITE = '#c8c2ae';
const BLUE = '#456c78';

const round = (value: number) => Math.round(value * 10) / 10;

/** A smooth line through the points (Catmull-Rom as Bézier curves). */
export function through(points: Point[]): string {
  let d = `M${round(points[0][0])} ${round(points[0][1])}`;
  for (let i = 0; i < points.length - 1; i++) {
    const [a, b, c, e] = [points[Math.max(i - 1, 0)], points[i], points[i + 1], points[Math.min(i + 2, points.length - 1)]];
    const near = [b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6];
    const far = [c[0] - (e[0] - b[0]) / 6, c[1] - (e[1] - b[1]) / 6];
    d += `C${[...near, ...far, ...c].map(round).join(' ')}`;
  }
  return d;
}

/** The angle at the end of a line, 0 = straight down. */
function endAngle(points: Point[]): number {
  const [a, b] = points.slice(-2);
  return round((Math.atan2(-(b[0] - a[0]), b[1] - a[1]) * 180) / Math.PI);
}

/** A cable that hangs between two points: lowest near the middle. */
function hang(from: Point, to: Point, sag: number): Point[] {
  return [0, 0.12, 0.3, 0.5, 0.7, 0.88, 1].map((t) => [
    from[0] + (to[0] - from[0]) * t,
    from[1] + (to[1] - from[1]) * t + sag * 4 * t * (1 - t),
  ]);
}

export function wiring(room: Room): Wiring {
  const cables: Cable[] = [];
  const fittings: Fitting[] = [];
  const { top, bottom, sag } = room;
  const height = bottom - top;

  const cable = (points: Point[], w: number, color: string, end?: 'bare' | 'plug' | 'socket', hose = false) => {
    cables.push({ d: through(points), w, color, hose });
    if (end) {
      const [x, y] = points[points.length - 1];
      fittings.push({ kind: end, x, y, angle: endAngle(points), w, color });
    }
  };
  const put = (kind: Fitting['kind'], x: number, y: number, w: number, angle = 0, color = BLACK) =>
    fittings.push({ kind, x, y, angle, w, color });

  // A strip: u runs from -1 (left end of the room) to 1, v from 0 (top bar) to 1 (lamp row).
  const strip = ([from, to]: Point) => {
    const at = (u: number, v: number): Point => [from + ((u + 1) / 2) * (to - from), top + v * height];
    return (...points: Point[]) => points.map(([u, v]) => at(u, v));
  };

  // ---- left of the centre screen: a bundle out of the top bar, held by one tie, then every cable
  // goes its own way.
  const left = strip(room.left);
  if (room.rim) {
    // One end lies on the rim above the lamp row. Drawn first: it comes out from behind the hose.
    const x = room.left[1];
    cable([...left([-0.18, 0.84], [-0.3, 0.92]), [x + 6, bottom - 11], [x + 66, bottom - 3], [x + 130, bottom - 10], [x + 190, bottom - 3], [x + 236, bottom - 8]], 4, BLUE, 'bare');
  }
  cable(left([0.15, -0.03], [-0.05, 0.12], [0.3, 0.27], [-0.2, 0.47], [0.2, 0.68], [-0.15, 0.86], [0.1, 1.02]), 9, HOSE, undefined, true);
  cable(left([0.75, -0.03], [0.3, 0.12], [0.75, 0.25], [0.6, 0.42], [-0.35, 0.56], [-0.72, 0.66], [-0.6, 0.76]), 4, YELLOW, 'bare');
  cable(left([-0.7, -0.03], [-0.32, 0.12], [-0.75, 0.24], [-0.5, 0.4], [0.35, 0.46], [0.82, 0.39], [0.72, 0.31]), 4, RED, 'bare');
  cable(left([-0.2, -0.03], [-0.2, 0.12], [-0.1, 0.3], [0.45, 0.52], [0.8, 0.7], [0.45, 0.85], [0.6, 1.02]), 3, WHITE);
  cable(left([0.4, -0.03], [0.12, 0.12], [-0.45, 0.2], [-0.72, 0.31], [-0.62, 0.37]), 5, BLUE, 'plug');
  const [tieX, tieY] = left([0, 0.12])[0];
  put('tie', tieX, tieY, (room.left[1] - room.left[0]) * 0.36 + 7);

  // ---- in front of the left module's upper frame
  const reach = room.left[0];
  cable(hang([reach - 262, top - 6], [reach + 8, top - 6], Math.min(sag, 24) + 2), 5, BLACK);
  cable(hang([reach - 190, top - 6], [reach + 2, top - 6], Math.min(sag, 24) - 6), 3, RED);

  // ---- in front of the upper frame of the centre screen
  const centre = room.right === null ? room.width - 12 : room.right[0];
  const start = room.left[1];
  const clip = start + (centre - start) * 0.44;
  cable(hang([start + 54, top - 6], [clip, top + 3], sag - 3), 6, BLACK);
  cable(hang([start + 96, top - 6], [clip, top + 3], sag - 14), 3, YELLOW);
  if (room.right === null) {
    cable(hang([clip, top + 3], [centre - 30, top - 6], sag - 8), 6, BLACK);
  }

  // ---- right of the centre screen: the cables from above the screen turn down here.
  if (room.right !== null) {
    const right = strip(room.right);
    const over = (depth: number) => hang([clip, top + 3], [centre + 4, top + 12], depth).slice(0, -1);
    cable([...over(sag - 9), ...right([-0.15, 0.09], [0.2, 0.24], [-0.25, 0.42], [0.15, 0.6], [-0.2, 0.8], [0, 1.02])], 6, BLACK);
    cable([...over(sag - 19), ...right([-0.45, 0.1], [-0.6, 0.24], [-0.1, 0.36], [0.62, 0.31], [0.66, 0.22])], 3, YELLOW, 'bare');
    cable(right([0.6, -0.03], [0.35, 0.12], [-0.35, 0.28], [-0.7, 0.45], [-0.35, 0.6], [-0.55, 0.7]), 4, RED, 'plug');
    cable(right([-0.1, -0.03], [0.2, 0.1], [0.62, 0.24], [0.1, 0.4], [0.5, 0.6], [0.2, 0.74], [0.62, 0.86]), 3, WHITE, 'bare');
    // A tap line into the gap between two modules of the right column.
    const gap = room.gaps[1] ?? room.gaps[0];
    if (gap !== undefined) {
      const x = room.right[1];
      cable([...right([0.5, -0.03], [0.62, 0.12], [0.3, 0.3], [0.66, 0.48]), [x - 7, gap - 40], [x + 8, gap - 7], [x + 44, gap + 2], [x + 96, gap - 1], [x + 150, gap + 1]], 5, BLUE, 'socket');
    }
    cable(hang([room.right[1] - 8, top - 6], [room.right[1] + 205, top - 6], Math.min(sag, 24) - 2), 4, RED);
  }
  put('clip', clip, top + 2, 12);

  return { cables, fittings };
}
