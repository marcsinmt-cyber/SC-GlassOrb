"""Step 3 of 5: the suit parts (own design) as signed distance fields that follow the CC0 body.

Run:  python parts.py body.npz parts.npz [voxel size in m, default 0.002]

Every part is a band at a given height above the body surface, cut to an outline drawn in the front
view (x, z) or in limb coordinates (length along the limb, angle around it), then meshed with
marching cubes. Metres; -y is the front, +x is the wearer's left (right in the picture).
Also writes parts_field.npz (body distance), which render.py uses to press the fabric flat.
"""
import os, sys, time
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, map_coordinates
from skimage.measure import marching_cubes
BODY, OUT = sys.argv[1], sys.argv[2]
VOX = float(sys.argv[3]) if len(sys.argv) > 3 else 0.002
t0 = time.time()
b = np.load(BODY); V, T = b['v'].astype(np.float64), b['t']
fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
for k in range(3): np.add.at(N, T[:, k], fn)
N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
# ---- body distance on a 4 mm half grid (the body is symmetric, x -> |x|) ----
G = 0.004; LO = np.array([-0.032, -0.300, -0.060]); HI = np.array([0.520, 0.220, 1.80])
ax = [np.arange(LO[i], HI[i] + G, G) for i in range(3)]
CACHE = OUT.replace('.npz', '_body4mm.npy')
P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
if os.path.exists(CACHE): D = np.load(CACHE)
else:
    dist, idx = cKDTree(V).query(P, workers=-1, distance_upper_bound=0.09)
    far = ~np.isfinite(dist); idx[far] = 0
    dot = ((P - V[idx]) * N[idx]).sum(1)
    D = np.where(dist < 0.006, dot, np.sign(dot) * dist); D[far] = 0.09
    D = D.reshape([len(a) for a in ax]).astype(np.float32); np.save(CACHE, D)
D1 = gaussian_filter(D, 1.3); D3 = gaussian_filter(D, 3.5)       # light / strong smoothing
print('body field', round(time.time() - t0, 1), 's', D.shape, flush=True)

def field(F, x, y, z):
    c = [(np.abs(x) - LO[0]) / G, (y - LO[1]) / G, (z - LO[2]) / G]
    return map_coordinates(F, [np.broadcast_to(a, np.broadcast_shapes(x.shape, y.shape, z.shape)).ravel() for a in c], order=1, mode='nearest').reshape(np.broadcast_shapes(x.shape, y.shape, z.shape))

def smax(a, b, k=0.005):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1); return b + (a - b) * h + k * h * (1 - h)
def smin(a, b, k=0.005): return -smax(-a, -b, k)
def band(d, lo, hi, k=0.005): return smax(d - hi, lo - d, k)
def poly(px, pz, pts, r=0.006):
    """2D polygon distance, corners rounded by r."""
    pts = np.array(pts, float); d = np.full(np.broadcast_shapes(px.shape, pz.shape), 1e9); s = np.ones_like(d)
    n = len(pts); j = n - 1
    for i in range(n):
        ex, ez = pts[j] - pts[i]; wx = px - pts[i, 0]; wz = pz - pts[i, 1]
        h = np.clip((wx * ex + wz * ez) / (ex * ex + ez * ez), 0, 1)
        d = np.minimum(d, (wx - ex * h) ** 2 + (wz - ez * h) ** 2)
        c1 = pz >= pts[i, 1]; c2 = pz < pts[j, 1]; c3 = ex * wz > ez * wx
        s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s); j = i
    return s * np.sqrt(d) - r
def rbox(px, pz, cx, cz, hx, hz, r=0.006, rot=0.0):
    x, z = px - cx, pz - cz
    if rot: c, s = np.cos(rot), np.sin(rot); x, z = c * x + s * z, -s * x + c * z
    qx, qz = np.abs(x) - hx + r, np.abs(z) - hz + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r
def ell(px, pz, cx, cz, rx, rz):
    return (np.hypot((px - cx) / rx, (pz - cz) / rz) - 1) * min(rx, rz)
def limb(x, y, z, A, B):
    """t = 0..1 along the limb, u = arc length around it measured from the front (+ = outer side)."""
    A, B = np.array(A), np.array(B); a = B - A; L = np.linalg.norm(a); a /= L
    f = np.array([0, -1, 0.0]); f -= a * f.dot(a); f /= np.linalg.norm(f); o = np.cross(a, f); o = o if o[0] > 0 else -o
    dx, dy, dz = x - A[0], y - A[1], z - A[2]
    t = dx * a[0] + dy * a[1] + dz * a[2]; pf = dx * f[0] + dy * f[1] + dz * f[2]; po = dx * o[0] + dy * o[1] + dz * o[2]
    return t, np.arctan2(po, pf), L

PARTS = {}
def part(name, mat, lo, hi, fnc, mirror=False, k=None):
    a = [np.arange(lo[i], hi[i] + VOX, VOX) for i in range(3)]
    x, y, z = a[0][:, None, None], a[1][None, :, None], a[2][None, None, :]
    F = np.broadcast_to(fnc(x, y, z), [len(q) for q in a]).astype(np.float32)
    F = gaussian_filter(F, 0.8)
    if F.min() >= 0: print('EMPTY', name); return
    F = np.pad(F, 1, constant_values=0.02)
    v, f, n, _ = marching_cubes(F, 0.0, spacing=(VOX,) * 3)
    v = v - VOX + np.array(lo); f = f[:, ::-1]
    if mirror:
        w = v * [-1, 1, 1]; f = np.concatenate([f, f[:, ::-1] + len(v)]); v = np.concatenate([v, w])
    PARTS[name] = (mat, v.astype(np.float32), f.astype(np.int32))
    print(f'{name:14s} {mat:6s} {len(v):7d} verts  {time.time() - t0:5.1f} s', flush=True)

FRONT = lambda y, y0=0.0: y - y0       # keep y < y0
TLO, THI = (-0.24, -0.23, 0.90), (0.24, 0.18, 1.47)
S, E, W = (0.190, 0.010, 1.350), (0.300, -0.004, 1.085), (0.379, -0.066, 0.868)      # shoulder, elbow, wrist
H, K, A = (0.098, -0.015, 0.860), (0.133, 0.004, 0.490), (0.172, 0.055, 0.100)      # hip, knee, ankle

# ---- soft vest with ribbed lower part ----
VEST = [(0, 1.470), (0.050, 1.470), (0.075, 1.470), (0.150, 1.470), (0.158, 1.370), (0.146, 1.310), (0.168, 1.262), (0.204, 1.228), (0.207, 1.190), (0.186, 1.120), (0.176, 1.058), (0.09, 1.046), (0, 1.044)]
VEST = VEST + [(-x, z) for x, z in VEST[::-1] if x > 0]
def vest(x, y, z):
    rib = 0.0022 * np.cos(2 * np.pi * (z + 0.10 * np.abs(x)) / 0.026) * (1 / (1 + np.exp((z - 1.185) / 0.004)))
    return smax(band(field(D3, x, y, z), 0.004, 0.017 + rib), poly(x, z, VEST), 0.006)
part('vest', 'VEST', TLO, THI, vest)
# ---- flat chest plates, two per side ----
UP = [(0.018, 1.372), (0.055, 1.384), (0.118, 1.366), (0.139, 1.312), (0.134, 1.278), (0.018, 1.262)]
LW = [(0.018, 1.246), (0.132, 1.262), (0.128, 1.232), (0.088, 1.206), (0.018, 1.200)]
part('chest_up', 'PLATE', (0, -0.24, 1.18), (0.2, 0.02, 1.42), lambda x, y, z: smax(smax(band(field(D3, x, y, z), 0.014, 0.027), poly(x, z, UP, 0.005)), FRONT(y)), True)
part('chest_low', 'PLATE', (0, -0.24, 1.16), (0.2, 0.02, 1.30), lambda x, y, z: smax(smax(band(field(D3, x, y, z), 0.014, 0.024), poly(x, z, LW, 0.005)), FRONT(y)), True)
part('zip', 'TRIM', (-0.03, -0.24, 1.03), (0.03, 0.02, 1.42), lambda x, y, z: smax(smax(band(field(D3, x, y, z), 0.014, 0.0205), rbox(x, z, 0, 1.222, 0.0055, 0.170, 0.004)), FRONT(y)))
# ---- harness straps from the vest to the belt ----
part('straps', 'TRIM', (0, -0.24, 0.93), (0.2, 0.0, 1.23), lambda x, y, z: smax(smax(band(field(D3, x, y, z), 0.012, 0.0235, 0.004), rbox(x, z, 0.092, 1.085, 0.0125, 0.130, 0.004, 0.10)), FRONT(y)), True)
part('strap_clip', 'PLATE', (0, -0.24, 1.08), (0.2, 0.0, 1.18), lambda x, y, z: smax(smax(band(field(D3, x, y, z), 0.018, 0.029, 0.004), rbox(x, z, 0.0965, 1.128, 0.0185, 0.0105, 0.004, 0.10)), FRONT(y)), True)
# ---- belt, buckle, belt pouches ----
zb = lambda x: 0.968 - 0.25 * x * x
part('belt', 'TRIM', (-0.24, -0.23, 0.90), (0.24, 0.18, 1.02), lambda x, y, z: smax(band(field(D3, x, y, z), 0.004, 0.0185), np.abs(z - zb(x)) - 0.0195, 0.005))
part('buckle', 'PLATE', (-0.06, -0.24, 0.92), (0.06, 0.0, 1.02), lambda x, y, z: smax(smax(band(field(D3, x, y, z), 0.014, 0.027, 0.004), rbox(x, z, 0, 0.968, 0.029, 0.0165, 0.006)), FRONT(y)))
part('pouches', 'VEST', (0.05, -0.26, 0.86), (0.24, 0.04, 1.02), lambda x, y, z: smax(smax(band(field(D3, x, y, z), 0.012, 0.043, 0.010), rbox(x, z, 0.128, 0.945, 0.0235, 0.0345, 0.008)), FRONT(y, 0.02), 0.01), True)
part('pouch_flap', 'TRIM', (0.05, -0.27, 0.92), (0.24, 0.04, 1.02), lambda x, y, z: smax(smax(band(field(D3, x, y, z), 0.014, 0.047, 0.009), rbox(x, z, 0.128, 0.969, 0.0255, 0.0125, 0.005)), FRONT(y, 0.02), 0.01), True)
# ---- shoulders and arms ----
def shoulder(x, y, z):
    t, th, L = limb(x, y, z, S, E); s = np.sqrt(((x - 0.236) * 1.0) ** 2 + ((y + 0.010) * 1.05) ** 2 + ((z - 1.335) * 0.92) ** 2) - 0.070
    return smax(smax(band(field(D1, x, y, z), 0.006, 0.0175), s, 0.006), 0.150 - x + 0.35 * (z - 1.38), 0.006)
part('shoulder', 'PLATE', (0.12, -0.16, 1.22), (0.36, 0.16, 1.47), shoulder, True)
def armband(a, w, lo, hi, P0, P1):
    def f(x, y, z):
        t, th, L = limb(x, y, z, P0, P1); return smax(band(field(D1, x, y, z), lo, hi, 0.004), np.abs(t - a * L) - w, 0.004)
    return f
part('arm_strap', 'TRIM', (0.18, -0.12, 1.08), (0.36, 0.12, 1.32), lambda x, y, z: smax(armband(0.60, 0.010, 0.002, 0.0095, S, E)(x, y, z), 0.205 - x), True)
def elbow(x, y, z):
    t, th, L = limb(x, y, z, S, E)
    s = np.sqrt((x - 0.325) ** 2 + (y - 0.035) ** 2 + (z - 1.075) ** 2) - 0.055
    return smax(band(field(D1, x, y, z), 0.008, 0.0215), s, 0.006)
part('elbow', 'VEST', (0.2, -0.12, 0.98), (0.42, 0.14, 1.18), elbow, True)
def bracer(lo, hi, t0_, t1_, w0, w1, c=0.35):
    def f(x, y, z):
        t, th, L = limb(x, y, z, E, W); h = np.clip(t / L, 0, 1); hw = w0 + (w1 - w0) * h
        return smax(smax(band(field(D1, x, y, z), lo, hi), np.abs(t - (t0_ + t1_) / 2 * L) - (t1_ - t0_) / 2 * L, 0.006), (np.abs(th - c) - hw) * 0.045, 0.006)
    return f
ARM_LO, ARM_HI = (0.24, -0.18, 0.80), (0.46, 0.10, 1.12)
part('bracer', 'PLATE', ARM_LO, ARM_HI, bracer(0.006, 0.0170, 0.36, 0.82, 1.00, 0.95), True)
part('cuff', 'TRIM', ARM_LO, ARM_HI, armband(0.955, 0.0125, 0.0025, 0.0165, E, W), True)
# ---- legs ----
LEG_LO, LEG_HI = (0.0, -0.20, 0.15), (0.28, 0.20, 0.82)
part('thigh_strap', 'TRIM', (0.0, -0.20, 0.60), (0.28, 0.20, 0.78), lambda x, y, z: smax(smax(band(field(D1, x, y, z), 0.003, 0.0125, 0.004), np.abs(z - 0.672 - 0.18 * (x - 0.1)) - 0.0105, 0.004), 0.012 - x), True)
def pocket(lo, hi, dz, hz, hw=0.60):
    def f(x, y, z):
        t, th, L = limb(x, y, z, H, K)
        return smax(smax(band(field(D1, x, y, z), lo, hi, 0.008), rbox(th * 0.085, z, 1.02 * 0.085, 0.672 + dz, hw * 0.085, hz, 0.008), 0.007), 0.05 - x)
    return f
part('thigh_pocket', 'VEST', LEG_LO, LEG_HI, pocket(0.006, 0.0245, 0.0, 0.066), True)
part('thigh_flap', 'TRIM', LEG_LO, LEG_HI, pocket(0.008, 0.0285, 0.048, 0.0205, 0.64), True)
kx = 0.134
KN = [(0.092, 0.532), (0.172, 0.532), (0.186, 0.492), (0.170, 0.438), (0.104, 0.438), (0.084, 0.492)]
def knee(x, y, z):                      # soft quilted pad, not a joint
    q = 0.0035 * np.exp(-((z - 0.507) / 0.0035) ** 2) + 0.0035 * np.exp(-((z - 0.464) / 0.0035) ** 2)
    return smax(smax(band(field(D3, x, y, z), 0.008, 0.0225 - q), poly(x, z, KN, 0.008), 0.008), FRONT(y, 0.004), 0.006)
part('knee', 'VEST', (0.04, -0.16, 0.38), (0.24, 0.06, 0.58), knee, True)
for nm, zc in (('knee_top', 0.566), ('knee_bot', 0.408)):
    part(nm, 'TRIM', (0.02, -0.16, zc - 0.05), (0.26, 0.16, zc + 0.05), lambda x, y, z, zc=zc: smax(band(field(D1, x, y, z), 0.002, 0.0100, 0.004), np.abs(z - zc) - 0.0095, 0.004), True)
SH = [(0.105, 0.385), (0.196, 0.385), (0.206, 0.335), (0.196, 0.232), (0.146, 0.232), (0.112, 0.335)]
part('shin', 'PLATE', LEG_LO, (0.28, 0.16, 0.42), lambda x, y, z: smax(smax(band(field(D3, x, y, z), 0.012, 0.0235), smax(poly(x, z, SH, 0.004), 0.0028 - np.abs(z - 0.318 + 0.25 * np.abs(x - 0.158)), 0.003), 0.005), FRONT(y, 0.050), 0.005), True)
# ---- boots: closed foot shape, sole, ankle straps ----
foot = np.maximum.accumulate((D1[:, :, ::-1] < 0), axis=2)[:, :, ::-1]
D6 = gaussian_filter(D, 2.4)
def boot(off, top, bot=-0.010):
    return lambda x, y, z: smax(smax(field(D6, x, y, np.maximum(z, 0.030)) - off, z - top, 0.006), bot - z, 0.004)
B_LO, B_HI = (0.06, -0.24, -0.03), (0.34, 0.20, 0.25)
part('boot', 'BOOT', B_LO, B_HI, boot(0.0185, 0.205), True)
part('sole', 'TRIM', B_LO, B_HI, lambda x, y, z: boot(0.0235, 0.012)(x, y, z), True)
part('boot_cuff', 'TRIM', B_LO, B_HI, lambda x, y, z: smax(band(field(D6, x, y, z), 0.008, 0.0225, 0.005), np.abs(z - 0.203) - 0.0125, 0.005), True)
for i, zc in enumerate((0.112, 0.150)):
    part(f'boot_strap{i}', 'TRIM', B_LO, B_HI, lambda x, y, z, zc=zc: smax(band(field(D6, x, y, z), 0.010, 0.0225, 0.004), np.abs(z - zc - 0.25 * (y - 0.03)) - 0.0075, 0.004), True)
# ---- helmet: hard shell at the back and rim, clear visor in front, neck ring ----
C = np.array([0, -0.052, 1.576]); R = np.array([0.126, 0.150, 0.153])
def hel(x, y, z): return (np.sqrt(((x - C[0]) / R[0]) ** 2 + ((y - C[1]) / R[1]) ** 2 + ((z - C[2]) / R[2]) ** 2) - 1) * 0.142
def opening(x, z):                      # visor outline in the front view: wide at the brow, narrow at the chin
    w = 0.102 + 0.10 * np.clip(z - 1.585, -0.16, 0.0) * 1.6
    return (((np.abs(x) / w) ** 2.4 + (np.abs(z - 1.582) / 0.112) ** 2.4) ** (1 / 2.4) - 1) * 0.105
HLO, HHI = (-0.18, -0.24, 1.40), (0.18, 0.14, 1.77)
part('helmet', 'PLATE', HLO, HHI, lambda x, y, z: smax(smax(band(hel(x, y, z), -0.010, 0.0), np.where(y < C[1], -opening(x, z), -0.05), 0.006), 1.436 - z, 0.005))
part('rim', 'TRIM', HLO, HHI, lambda x, y, z: smax(smax(band(hel(x, y, z), -0.012, 0.0045, 0.005), np.abs(opening(x, z) + 0.001) - 0.0060, 0.005), y - C[1] + 0.01))
part('pods', 'TRIM', (0.10, -0.13, 1.50), (0.18, 0.02, 1.63), lambda x, y, z: smax(np.hypot(y - C[1] - 0.006, z - 1.565) - 0.030, np.abs(x - 0.125) - 0.0115, 0.006), True)
def nring(x, y, z):
    zc = 1.437 - 0.10 * (y + 0.03); r = np.hypot(x / 1.0, (y + 0.032) / 1.12)
    return smax(np.abs(r - 0.107) - 0.012, np.abs(z - zc) - 0.0135, 0.007)
part('neck_ring', 'PLATE', (-0.16, -0.20, 1.39), (0.16, 0.14, 1.49), nring)
part('neck_seal', 'TRIM', (-0.16, -0.20, 1.37), (0.16, 0.14, 1.47), lambda x, y, z: smax(np.abs(np.hypot(x, (y + 0.030) / 1.1) - 0.106) - 0.014, np.abs(z - 1.418 + 0.12 * (y + 0.03)) - 0.0085, 0.006))
# ---- wearer's left: small life-support display on the chest and a wrist display (left = +x in the picture) ----
part('module', 'TRIM', (0.02, -0.25, 1.25), (0.16, 0.0, 1.39), lambda x, y, z: smax(smax(band(field(D3, x, y, z), 0.020, 0.0355, 0.004), rbox(x, z, 0.083, 1.323, 0.0325, 0.0255, 0.007)), FRONT(y)))
part('screen', 'SCREEN', (0.02, -0.25, 1.25), (0.16, 0.0, 1.39), lambda x, y, z: smax(smax(band(field(D3, x, y, z), 0.030, 0.0372, 0.002), rbox(x, z, 0.083, 1.323, 0.0265, 0.0195, 0.004), 0.002), FRONT(y)))
wr = lambda lo, hi, a, w: (lambda x, y, z: (lambda q: smax(smax(band(field(D1, x, y, z), lo, hi, 0.003), np.abs(q[0] - 0.60 * q[2]) - a, 0.004), (np.abs(q[1] - 0.25) - w) * 0.045, 0.004))(limb(x, y, z, E, W)))
part('wrist_unit', 'TRIM', ARM_LO, ARM_HI, wr(0.012, 0.0250, 0.034, 0.62))
part('wrist_screen', 'SCREEN', ARM_LO, ARM_HI, wr(0.020, 0.0268, 0.027, 0.48))
# ---- comms cap over scalp and ears, so the face is framed like a real pilot's ----
def cap(x, y, z):
    face = ell(x, z, 0.0, 1.546, 0.068, 0.092)
    return smax(smax(field(D, x, y, z) - 0.0065, np.where(y < -0.045, -face, -0.03), 0.004), smax(1.452 - z, y - 0.2), 0.004)
part('cap', 'VEST', (-0.13, -0.20, 1.44), (0.13, 0.10, 1.72), cap)

np.savez(OUT, **{f'{n}|{m}|v': v for n, (m, v, f) in PARTS.items()}, **{f'{n}|{m}|f': f for n, (m, v, f) in PARTS.items()})
np.savez(OUT.replace('.npz', '_field.npz'), D1=D1, D3=D3, LO=LO, G=G)
print('total', round(time.time() - t0, 1), 's')
