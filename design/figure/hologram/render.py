"""Step 3 of 3: draw the figure as a hologram and write one picture per theme.

Run:  python render.py figure.npz <output folder>
Every bone is drawn see-through: a weak fill, light on its edges, a thin outline and its fine relief.
Bones behind other bones get less light. RAMPS holds the colours: a new theme needs one entry.
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, gaussian_filter, maximum_filter, minimum_filter, sobel
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from raster import normals, raster

HEIGHT, SS = 1400, 2  # height of the picture, supersampling
TOP, BOTTOM, HALF_WIDTH = 1.696, -0.018, 0.474  # the part of the scene in the picture, in metres
S = HEIGHT * SS / (TOP - BOTTOM)
H, W = HEIGHT * SS, int(round(HALF_WIDTH * S)) * 2 // (2 * SS) * (2 * SS)

# colours from dark to bright for the bones, then the colour of the body
STEPS = [0, 0.16, 0.42, 0.72, 1]
RAMPS = {
    'rsi': ([(0, 0, 0), (34, 66, 108), (40, 122, 204), (98, 196, 250), (214, 244, 255)], (88, 146, 204)),
    'anvil': ([(0, 0, 0), (16, 72, 62), (40, 152, 114), (140, 240, 186), (232, 255, 244)], (74, 156, 128)),
    'drake': ([(0, 0, 0), (88, 48, 22), (204, 112, 48), (255, 184, 116), (255, 242, 222)], (176, 112, 70)),
}


def pieces(v, t):
    """The closed parts of a mesh, for example every rib."""
    n, label = connected_components(coo_matrix((np.ones(len(t) * 2), (t[:, [0, 1]].T.ravel(), t[:, [1, 2]].T.ravel())), (len(v),) * 2), False)
    label = label[t[:, 0]]
    return [t[label == i] for i in range(n) if (label == i).sum() > 8]


def draw(v, n, t):
    """One part in its own small buffers."""
    x, y, u = v[:, 0] * S + W / 2, (TOP - v[:, 2]) * S, np.unique(t)
    x0, x1 = int(max(0, x[u].min() - 12)), int(min(W, x[u].max() + 12))
    y0, y1 = int(max(0, y[u].min() - 12)), int(min(H, y[u].max() + 12))
    shape = (y1 - y0, x1 - x0)
    near, far, near_n, far_n, rim = np.full(shape, 9.0), np.full(shape, -9.0), np.ones(shape), np.ones(shape), np.zeros(shape)
    raster(x - x0, y - y0, v[:, 1], n[:, 1], t.astype(np.int64), near, far, near_n, far_n, rim, 3.0)
    return (slice(y0, y1), slice(x0, x1)), near < 8, near, far, near_n, far_n, rim


def outline(z, mask, jump):
    """The contour of a part and the folds inside it, found as jumps in depth."""
    step = maximum_filter(np.where(mask, z, -9.0), 3) - minimum_filter(np.where(mask, z, 9.0), 3)
    line = np.clip((step - jump) / jump, 0, 1) * mask
    line[mask & ~binary_erosion(mask)] = 1
    return line


def relief(n, mask):
    return np.where(binary_erosion(mask, iterations=2), np.hypot(sobel(n, 0), sobel(n, 1)) / 8, 0)


def light(z, nearest):
    return (0.30 + 0.70 * np.exp(-np.maximum(z - nearest, 0) / 0.022)) * (1 - 0.42 * np.clip((z + 0.085) / 0.17, 0, 1))


scene, parts, nearest = np.load(sys.argv[1]), [], np.full((H, W), 9.0)
for key in scene.files:
    if not key.endswith('|v'):
        continue
    v, t = scene[key], scene[key[:-1] + 't']
    n = normals(v, t)
    if key.startswith('ripcage'):
        v = v + n * 0.0014  # slightly stronger ribs read better at a small size
    for piece in [t] if key.startswith('BODY') else pieces(v, t):
        part = draw(v, n, piece)
        if part[1].any():
            parts.append((key, *part))
            if not key.startswith('BODY'):
                nearest[part[0]] = np.minimum(nearest[part[0]], part[2])

fill, edge, line, fine, body, body_line = (np.zeros((H, W), np.float32) for _ in range(6))
for key, box, mask, near, far, near_n, far_n, rim in parts:
    if key.startswith('BODY'):
        if 'eye' in key:
            line[box] += outline(near, mask, 0.02) * 0.35
        else:
            body[box] += mask * (0.07 + 0.46 * ((1 - near_n) ** 2.2 + 0.6 * (1 - far_n) ** 2.2))
            body_line[box] = outline(near, mask, 0.006)
        continue
    front, rear = np.where(mask, light(near, nearest[box]), 0), np.where(mask, light(np.minimum(far, 9), nearest[box]), 0)
    inner = np.maximum(rim - (1 - near_n) ** 3 - (1 - far_n) ** 3, 0)
    fill[box] += front
    edge[box] += ((1 - near_n) ** 2.6 * front + (1 - far_n) ** 2.6 * rear * 0.7 + inner * rear * 0.35) * mask * (0.62 if key.startswith('skull') and mask.sum() > 2e4 else 1)
    line[box] += outline(near, mask, 0.0016) * front + 0.40 * outline(far, mask, 0.0016) * rear
    fine[box] += relief(near_n, mask) * front + 0.35 * relief(far_n, mask) * rear

shrink = lambda a: a.reshape(H // SS, SS, W // SS, SS).mean((1, 3))
line = gaussian_filter(np.minimum(line, 1.5), 0.9) * 1.7
bones = 1 - np.exp(-1.05 * shrink(fill * 0.105 + edge * 0.56 + np.minimum(fine * 3.4, 1) * 0.50 + line * 0.60))
body = 1 - np.exp(-shrink(body + np.clip(gaussian_filter(body_line, 1.2) * 1.6, 0, 1) * 0.30))
glow = gaussian_filter(bones, 9) * 0.16

os.makedirs(sys.argv[2], exist_ok=True)
for theme, (ramp, skin) in RAMPS.items():
    ramp, dark = np.array(ramp, float) / 255, 1.0
    for value, colour in ((body, np.array(skin) / 255), (glow, ramp[2])):
        dark = dark * (1 - value[..., None] * colour)
    dark = dark * (1 - np.stack([np.interp(bones, STEPS, ramp[:, i]) for i in range(3)], -1))
    rgb = 1 - dark
    alpha = rgb.max(-1, keepdims=True)
    rgba = np.concatenate([rgb / np.maximum(alpha, 1 / 255), alpha], -1)
    path = os.path.join(sys.argv[2], theme + '.webp')
    Image.fromarray((rgba * 255).round().clip(0, 255).astype(np.uint8), 'RGBA').save(path, quality=88, alpha_quality=90, method=6)
    print(path, rgba.shape[1], 'x', rgba.shape[0], os.path.getsize(path) // 1024, 'KB')
