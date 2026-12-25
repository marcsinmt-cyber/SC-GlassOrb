"""Step 2 of 3: put the skeleton into the body, bone by bone, and turn the hands to the viewer.

Run:  python fit_skeleton.py raw.npz figure.npz
Trunk, arms and legs go to joint positions measured on the body. Fingers and toes are bent by an
optimiser until every bone runs along the middle of the flesh. Only the figure's left side is
fitted, the right side is its mirror image. At the end the forearms of skin and bones get the same
smooth twist, as radius and ulna do it, so that the open hands face the viewer.
"""
import sys
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from raster import normals

raw = np.load(sys.argv[1])
P = lambda *a: np.array(a, float)
bones = {k[:-2]: raw[k] for k in raw.files if k.endswith('|v') and not k.startswith('BODY')}
skin, skin_t = raw['BODY_GEO-body_male_realistic|v'], raw['BODY_GEO-body_male_realistic|t']
left = skin[:, 0] > -0.02
skin_l, skin_n, tree = skin[left], normals(skin, skin_t)[left], cKDTree(skin[left])
fitted = {}


def depth(p):
    """How deep points lie under the skin, in metres (negative: outside)."""
    _, i = tree.query(p, k=4)
    return np.mean(np.einsum('ijk,ijk->ij', skin_l[i] - p[:, None], skin_n[i]), 1)


# ---- trunk and skull ----
SCALE, HIP_Z = 0.944, 0.875


def trunk(v, sx=1.0):
    return np.c_[v[:, 0] * sx, v[:, 1] * SCALE + 0.013, (v[:, 2] - 0.92) * SCALE + HIP_Z]


for n, v in bones.items():
    if n.startswith('spine') or n in ('sacral', 'coccygeal'):
        fitted[n] = trunk(v, SCALE)
fitted['ripcage'], fitted['hip'] = trunk(bones['ripcage']), trunk(bones['hip'], 0.99)
fitted['skull'] = bones['skull'] - bones['spine_cervical_c1'].mean(0) + fitted['spine_cervical_c1'].mean(0)

# ---- shoulder: the socket goes to the body's shoulder, the collar bone stretches along ----
SHOULDER = P(0.170, -0.018, 1.430), P(0.182, 0.003, 1.331)  # in the skeleton, in the body
shift = SHOULDER[1] - trunk(SHOULDER[0][None])[0]
fitted['shoulder_scapula.L'] = trunk(bones['shoulder_scapula.L']) + shift
collar = trunk(bones['clavicle.L'])
fitted['clavicle.L'] = collar + shift * np.clip((collar[:, 0] - 0.02) / 0.145, 0, 1)[:, None]


# ---- long bones: from joint to joint ----
def long_bones(names, start, end, width):
    (p0, q0), (p1, q1) = start, end
    a, b = p1 - p0, q1 - q0
    length = np.linalg.norm(a)
    a, stretch, b = a / length, np.linalg.norm(b) / length, b / np.linalg.norm(b)
    c = np.cross(a, b)
    turn = Rotation.from_rotvec(c / np.linalg.norm(c) * np.arctan2(np.linalg.norm(c), a @ b)).as_matrix()
    for n in names:
        v = bones[n] - p0
        along = np.outer(v @ a, a)
        fitted[n] = ((v - along) * width + along * stretch) @ turn.T + q0


ELBOW = P(0.345, 0.013, 1.160), P(0.2975, 0.004, 1.080)
WRIST = P(0.420, -0.050, 0.947), P(0.3755, -0.0655, 0.8685)
HIP = P(0.075, -0.021, 0.920), trunk(P(0.075, -0.021, 0.920)[None], 0.99)[0]
KNEE = P(0.112, 0.000, 0.488), P(0.1305, 0.006, 0.468)
ANKLE = P(0.1235, -0.014, 0.080), P(0.1765, 0.050, 0.079)
long_bones(['arm_humerus.L'], SHOULDER, ELBOW, 0.93)
long_bones(['arm_radius.L', 'arm_ulna.L'], ELBOW, WRIST, 0.95)
long_bones(['leg_femur.L'], HIP, KNEE, 0.95)
long_bones(['leg_tibula.L', 'leg_fibula.L', 'leg_patella.L'], KNEE, ANKLE, 0.95)


# ---- hands and feet ----
def placement(p, q):
    """The rigid move with one scale that brings the points p closest to q (Kabsch)."""
    pm, qm = p.mean(0), q.mean(0)
    u, d, v = np.linalg.svd((p - pm).T @ (q - qm))
    g = P(1, 1, np.sign(np.linalg.det(v.T @ u.T)))
    turn, scale = v.T @ np.diag(g) @ u.T, (d * g).sum() / ((p - pm) ** 2).sum()
    return lambda x: (x - pm) @ turn.T * scale + qm


def ends(v, near):
    """Both ends of a small bone along its long axis, the one at `near` first."""
    c = v.mean(0)
    a = np.linalg.svd(v - c, full_matrices=False)[2][0]
    t = (v - c) @ a
    e = [c + a * t.min(), c + a * t.max()]
    return e if np.linalg.norm(e[0] - near) < np.linalg.norm(e[1] - near) else e[::-1]


def bend(names, place, root, radius, limit, tip=None):
    """Bends a finger or toe (bones from root to tip) into the flesh. `radius`: half the thickness of
    the flesh at each bone, `limit`: how far each joint likes to bend (rad), `tip`: where it ends."""
    v = [place(bones[n]) for n in names]
    joints, near = [], root
    for x in v:
        joints.append(ends(x, near))
        near = joints[-1][1]
    axes = [np.linspace(a, b, 7) for a, b in joints]
    some = [x[:: max(1, len(x) // 60)] for x in v]
    k = 3 * len(v)  # x: a turn per joint, the shift of the root, one scale

    def move(x, groups):
        turn, off, out = np.eye(3), np.zeros(3), []
        for i, (group, (a, b)) in enumerate(zip(groups, joints)):
            at = turn @ a + off if i else a + x[k : k + 3]
            turn = Rotation.from_rotvec(x[3 * i : 3 * i + 3]).as_matrix() @ turn
            out.append([(p - a) @ turn.T * x[-1] + at for p in group])
            off = at + turn @ ((b - a) * x[-1]) - turn @ b
        return out

    def cost(x):
        placed, r = move(x, list(zip(axes, some))), []
        for i, (axis, points) in enumerate(placed):
            inner = axis[1:-1] if i < len(placed) - 1 else axis[1:-2]
            r += [np.clip((radius[i] - depth(inner)) / radius[i], 0, 3), np.clip(0.0012 - depth(points), 0, 1) / 0.0012 * 0.35]
        end = placed[-1][0][-1]
        r += [[(depth(end[None])[0] - 0.0035) / 0.002] if tip is None else (end - tip) / 0.0012]
        return np.concatenate(r + [x[:k] / np.repeat(limit, 3) * 0.35, x[k : k + 3] / 0.004 * 0.5, [(x[-1] - 1) / 0.12]])

    fit = least_squares(cost, np.r_[np.zeros(k + 3), 1.0], x_scale=np.r_[np.full(k, 0.2), np.full(3, 0.004), 0.1], max_nfev=60, diff_step=1e-3)
    for n, (x,) in zip(names, move(fit.x, [(x,) for x in v])):
        fitted[n] = x
    print(f'{names[-1]:16} cost {fit.cost:.2f}')


FINGERTIPS = {
    'thumb': P(0.369, -0.175, 0.812), 'index': P(0.4205, -0.166, 0.742), 'middle': P(0.432, -0.144, 0.722),
    'ring': P(0.4265, -0.111, 0.720), 'little': P(0.425, -0.063, 0.722),
}
hand = placement(
    np.array([WRIST[0]] + [bones[f'distal.{f}.L'].mean(0) for f in FINGERTIPS]), np.array([WRIST[1], *FINGERTIPS.values()])
)
fitted['hand_center.L'] = hand(bones['hand_center.L'])
for f in FINGERTIPS:
    parts = ['metacarpal', 'proximal', 'distal'] if f == 'thumb' else ['metacarpal', 'proximal', 'middle', 'distal']
    radius = [0.012, 0.010, 0.008] if f == 'thumb' else [0.011, 0.009, 0.0075, 0.006]
    bend([f'{p}.{f}.L' for p in parts], hand, hand(WRIST[0][None])[0], radius, [0.25, 0.6, 0.6, 0.6][: len(parts)])

TOETIPS = [P(0.2275, -0.133, 0.0115), P(0.2445, -0.121, 0.009), P(0.2576, -0.107, 0.0077), P(0.266, -0.091, 0.0095), P(0.2715, -0.074, 0.0087)]
back = P(-0.36, 0.93, 0) / np.hypot(0.36, 0.93)  # from the toes to the heel; the bone ends inside the toe
toes = [q + back * (0.0045 if i else 0.0065) + P(0, 0, 0.001) for i, q in enumerate(TOETIPS)]
heel, heel_at = bones['foot_calcaneus.L'].mean(0), P(0.181, 0.064, 0.0365)


def front(v):
    return v[v[:, 1] < v[:, 1].min() + 0.002].mean(0)


foot = placement(
    np.array([ANKLE[0], heel, heel] + [front(bones[f'distal.{i}.L']) for i in range(1, 6)]),
    np.array([P(0.1775, 0.052, 0.073), heel_at, heel_at] + toes),
)
for n in ('foot_calcaneus.L', 'foot_center.L', 'foot_talus.L'):
    fitted[n] = foot(bones[n])
for i in range(1, 6):
    parts = ['metatarsal', 'proximal', 'distal'] if i == 1 else ['metatarsal', 'proximal', 'middle', 'distal']
    radius = [0.014, 0.010, 0.008] if i == 1 else [0.011, 0.007, 0.006, 0.006]
    bend([f'{p}.{i}.L' for p in parts], foot, foot(bones['foot_center.L'].mean(0)[None])[0], radius, [0.12, 0.3, 0.3, 0.3][: len(parts)], toes[i - 1])

# ---- hands to the viewer ----
AXIS = (WRIST[1] - ELBOW[1]) / np.linalg.norm(WRIST[1] - ELBOW[1])
FOREARM = np.linalg.norm(WRIST[1] - ELBOW[1])


def twist(v, side, degrees=75):
    q = v * P(side, 1, 1)
    t = (q - ELBOW[1]) @ AXIS / FOREARM
    s = np.clip((t - 0.05) / 0.95, 0, 1)
    s = s * s * (3 - 2 * s)
    i = np.flatnonzero((q[:, 0] > 0.24) & (q[:, 2] > 0.6) & (s > 0))
    q[i] = Rotation.from_rotvec(np.outer(np.radians(degrees) * s[i], AXIS)).apply(q[i] - ELBOW[1]) + ELBOW[1]
    return q * P(side, 1, 1)


out = {}
for n in bones:
    if n.endswith('.R'):
        continue
    v, t = fitted[n], raw[n + '|t']
    if n.endswith('.L'):
        v = twist(v, 1)
        out[n[:-1] + 'R|v'], out[n[:-1] + 'R|t'] = v * P(-1, 1, 1), t[:, ::-1]
    out[n + '|v'], out[n + '|t'] = v, t
for k in raw.files:
    if k.startswith('BODY'):
        out[k] = raw[k]
out['BODY_GEO-body_male_realistic|v'] = np.where(skin[:, :1] > 0, twist(skin, 1), twist(skin, -1))
np.savez(sys.argv[2], **out)
