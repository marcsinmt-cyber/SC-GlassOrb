#!/usr/bin/env python3
"""SC GlassOrb logo: builds the vector drawings from their geometry.

The mark is an orb with a spaceship in orbit; the orbit is the ship's engine trail. Own artwork.
Three drawings of the same mark, so that it stays readable: large (48 px and up), medium (24 to 47 px),
small (up to 23 px). Output: plain SVG paths without masks, so every program shows them alike, and
Mark.svelte for the web UI.

  pip install skia-pathops
  python3 build_logo.py <output folder>
"""
import math, os, sys
from pathops import Path, op, PathOp, PathVerb

ORB, SHIP, TILE = '#d2ccf7', '#f5a033', '#0c0c11'
K = 0.5522847498

def fmt(x):
    s = f'{x:.2f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s

def d(path):
    """Path data of a pathops path."""
    out = []
    for verb, pts in path:
        p = ' '.join(f'{fmt(x)} {fmt(y)}' for x, y in pts)
        out.append({PathVerb.MOVE: 'M', PathVerb.LINE: 'L', PathVerb.QUAD: 'Q', PathVerb.CUBIC: 'C', PathVerb.CLOSE: 'Z'}[verb] + p)
    return ''.join(out)

def circle(cx, cy, r):
    p = Path(); k = K * r
    p.moveTo(cx + r, cy)
    p.cubicTo(cx + r, cy + k, cx + k, cy + r, cx, cy + r)
    p.cubicTo(cx - k, cy + r, cx - r, cy + k, cx - r, cy)
    p.cubicTo(cx - r, cy - k, cx - k, cy - r, cx, cy - r)
    p.cubicTo(cx + k, cy - r, cx + r, cy - k, cx + r, cy)
    p.close(); return p

def poly(points):
    p = Path(); p.moveTo(*points[0])
    for q in points[1:]: p.lineTo(*q)
    p.close(); return p

def smooth(p, pts, start):
    """Catmull-Rom curve through the points, as cubic curves."""
    n = len(pts)
    if start: p.moveTo(*pts[0])
    else: p.lineTo(*pts[0])
    for i in range(n - 1):
        a, b, c, e = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        p.cubicTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (e[0] - b[0]) / 6, c[1] - (e[1] - b[1]) / 6, *c)

class Orbit:
    def __init__(self, cx, cy, rx, ry, tilt):
        self.c, self.r, self.t = (cx, cy), (rx, ry), math.radians(tilt)
    def turn(self, x, y): return x * math.cos(self.t) - y * math.sin(self.t), x * math.sin(self.t) + y * math.cos(self.t)
    def at(self, deg):
        a = math.radians(deg); x, y = self.turn(self.r[0] * math.cos(a), self.r[1] * math.sin(a))
        return self.c[0] + x, self.c[1] + y
    def ahead(self, deg):
        a = math.radians(deg); x, y = self.turn(self.r[0] * math.sin(a), -self.r[1] * math.cos(a)); n = math.hypot(x, y)
        return x / n, y / n
    def trail(self, tail, head, w0, w1, a=None, b=None, extra=0, step=7.5):
        """The trail between the angles a and b; its width grows from w0 at the tail to w1 at the head."""
        a = tail if a is None else a; b = head if b is None else b
        n = max(2, round((a - b) / step)); L, R = [], []
        for i in range(n + 1):
            t = a + (b - a) * i / n; w = (w0 + (w1 - w0) * (t - tail) / (head - tail)) / 2 + extra
            (x, y), (dx, dy) = self.at(t), self.ahead(t)
            L.append((x - dy * w, y + dx * w)); R.append((x + dy * w, y - dx * w))
        p = Path(); smooth(p, L, True); smooth(p, R[::-1], False); p.close(); return p

HULL = [(0, -11.5), (1.9, -5.4), (2.9, -.4), (9.4, 5.8), (9.4, 9), (3.8, 7.2), (2.6, 9.6), (-2.6, 9.6), (-3.8, 7.2), (-9.4, 9), (-9.4, 5.8), (-2.9, -.4), (-1.9, -5.4)]
CANOPY = [(0, -5), (1.15, -1.5), (0, 2.2), (-1.15, -1.5)]
DART = [(0, -11), (8.4, 8.4), (0, 4.2), (-8.4, 8.4)]

# Everything in units of a 64 x 64 square.
DRAWINGS = {
    'large':  dict(orb=17, rx=27, ry=8.8, w=(.9, 4.4), gap=2.2, ship=HULL, scale=.84, away=9.8, shine=2.6, canopy=True, tail=285, stop=26),
    'medium': dict(orb=17, rx=26.5, ry=9.2, w=(1.4, 5.4), gap=2.6, ship=HULL, scale=.98, away=9.6, shine=3.2, canopy=False, tail=270, stop=28),
    'small':  dict(orb=16.5, rx=25.5, ry=9, w=(2.6, 6.2), gap=2.8, ship=DART, scale=1.18, away=8.8, shine=0, canopy=False, tail=240, stop=22),
}

def draw(name):
    g = DRAWINGS[name]; cx = cy = 32.0
    o = Orbit(cx, cy, g['rx'], g['ry'], -32); head = 20; tail = g['tail']; w0, w1 = g['w']
    orb = circle(cx, cy, g['orb'])
    front = o.trail(tail, head, w0, w1, a=180, b=g['stop']); behind = o.trail(tail, head, w0, w1, b=178)
    s = g['scale']; (x, y), (dx, dy) = o.at(head), o.ahead(head); x += dx * g['away'] * s; y += dy * g['away'] * s
    # the ship points along its path
    h = math.atan2(dx, -dy); put = lambda pts: [(x + s * (px * math.cos(h) - py * math.sin(h)), y + s * (px * math.sin(h) + py * math.cos(h))) for px, py in pts]
    ship = poly(put(g['ship']))
    if g['canopy']: ship = op(ship, poly(put(CANOPY)), PathOp.DIFFERENCE)
    trail = op(front, op(behind, orb, PathOp.DIFFERENCE), PathOp.UNION)
    halo = o.trail(tail, head, w0, w1, a=184, extra=g['gap'])
    body = op(orb, halo, PathOp.DIFFERENCE)
    shine = None
    if g['shine']:
        r = 11.6; w = g['shine'] / 2
        ring = op(circle(cx, cy, r + w), circle(cx, cy, r - w), PathOp.DIFFERENCE)
        a0, a1 = math.radians(193), math.radians(257); far = 40
        shine = op(ring, poly([(cx, cy), (cx + far * math.cos(a0), cy + far * math.sin(a0)), (cx + far * math.cos((a0 + a1) / 2), cy + far * math.sin((a0 + a1) / 2)), (cx + far * math.cos(a1), cy + far * math.sin(a1))]), PathOp.INTERSECTION)
        shine = op(shine, halo, PathOp.DIFFERENCE)
    parts = dict(orb=body, trail=trail, ship=ship)
    # centre the whole mark in the square
    boxes = [p.bounds for p in parts.values()]
    x0, y0, x1, y1 = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)
    f = 60 / max(x1 - x0, y1 - y0); tx, ty = 32 - f * (x0 + x1) / 2, 32 - f * (y0 + y1) / 2
    move = lambda p: p.transform(f, 0, 0, f, tx, ty)
    out = {k: d(move(p)) for k, p in parts.items()}
    out['orb_flat'] = d(move(op(body, shine, PathOp.DIFFERENCE))) if shine else out['orb']
    out['shine'] = d(move(shine)) if shine else ''
    out['centre'] = (f * cx + tx, f * cy + ty, f * g['orb'])
    return out

def flat(p, orb=ORB, ship=SHIP):
    return f'<path fill="{orb}" d="{p["orb_flat"]}"/><path fill="{ship}" d="{p["trail"]}{p["ship"]}"/>'

def glass(p, uid='g', ship=SHIP):
    x, y, r = p['centre']
    return (f'<defs><radialGradient id="{uid}" gradientUnits="userSpaceOnUse" cx="{fmt(x - .28 * r)}" cy="{fmt(y - .44 * r)}" r="{fmt(1.7 * r)}"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="{ORB}"/><stop offset="1" stop-color="#6f64b4"/></radialGradient></defs>'
            f'<path fill="url(#{uid})" d="{p["orb"]}"/><path fill="#fff" d="{p["shine"]}"/><path fill="{ship}" d="{p["trail"]}{p["ship"]}"/>')

def icon(p, size):
    """The app icon: the mark on a dark tile, so it is readable on light and dark taskbars."""
    if size >= 48: inset, body, radius = 8, glass(p), 13
    elif size >= 24: inset, body, radius = 5, flat(p), 11
    else: inset, body, radius = 2.5, flat(p), 10
    k = (64 - 2 * inset) / 64
    edge = f'<rect x=".6" y=".6" width="62.8" height="62.8" rx="{radius - .6}" fill="none" stroke="#3a3850" stroke-width="1.2"/>' if size >= 48 else ''
    return (f'<defs><radialGradient id="t" cx=".4" cy=".3" r=".9"><stop offset="0" stop-color="#25233c"/><stop offset=".85" stop-color="{TILE}"/></radialGradient></defs>'
            f'<rect width="64" height="64" rx="{radius}" fill="url(#t)"/>{edge}<g transform="translate({fmt(inset)} {fmt(inset)}) scale({k:.4f})">{body}</g>')

MARK_SVELTE = '''<script lang="ts">
  // The app's own mark: an orb with a spaceship in orbit, the orbit is its engine trail.
  // Generated by design/logo/build_logo.py (the drawing for 24 to 47 px), in the colours of the theme.
  let { size = 40 }: { size?: number } = $props();
</script>

<svg aria-hidden="true" viewBox="0 0 64 64" width={size} height={size}>
  <path
    fill="var(--acc)"
    d="ORB_PATH"
  />
  <path
    fill="var(--warn)"
    d="SHIP_PATH"
  />
</svg>

<style>
  svg {
    flex: none;
  }
</style>
'''

def svg(body, title='SC GlassOrb'):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="{title}">{body}</svg>\n'

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    P = {n: draw(n) for n in DRAWINGS}
    files = {f'mark-{n}.svg': svg(flat(p)) for n, p in P.items()}
    # The mark of the web UI, in the colours of the theme.
    files['Mark.svelte'] = MARK_SVELTE.replace('ORB_PATH', P['medium']['orb_flat']).replace('SHIP_PATH', P['medium']['trail'] + P['medium']['ship'])
    files['mark-white.svg'] = svg(flat(P['large'], '#ffffff', '#ffffff'))
    files['mark-dark.svg'] = svg(flat(P['large'], '#12101f', '#12101f'))
    files['mark-glass.svg'] = svg(glass(P['large']))
    for s, n in ((256, 'large'), (32, 'medium'), (16, 'small')): files[f'icon-{n}.svg'] = svg(icon(P[n], s))
    for f, t in files.items(): open(os.path.join(out, f), 'w', newline='\n').write(t)
    print({f: len(t) for f, t in files.items()})
