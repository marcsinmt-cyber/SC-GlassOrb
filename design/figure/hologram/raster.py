"""A small rasteriser for see-through surfaces: it keeps the light of every layer, not only the nearest."""
import numpy as np
from numba import njit


@njit(cache=True, fastmath=True)
def raster(px, py, dep, nz, tri, near, far, near_n, far_n, rim, power):
    """Front view of triangles. near / far: depth of the first and last surface, near_n / far_n: how much
    they face the viewer (0..1), rim: sum of the edge light (1 - facing) ** power over all surfaces."""
    height, width = near.shape
    for k in range(tri.shape[0]):
        a, b, c = tri[k, 0], tri[k, 1], tri[k, 2]
        x0, y0, x1, y1, x2, y2 = px[a], py[a], px[b], py[b], px[c], py[c]
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-12:
            continue
        for y in range(max(0, int(np.ceil(min(y0, y1, y2) - 0.5))), min(height - 1, int(np.floor(max(y0, y1, y2) - 0.5))) + 1):
            for x in range(max(0, int(np.ceil(min(x0, x1, x2) - 0.5))), min(width - 1, int(np.floor(max(x0, x1, x2) - 0.5))) + 1):
                qx, qy = x + 0.5, y + 0.5
                u = ((qx - x0) * (y2 - y0) - (x2 - x0) * (qy - y0)) / area
                v = ((x1 - x0) * (qy - y0) - (qx - x0) * (y1 - y0)) / area
                w = 1 - u - v
                if u < 0 or v < 0 or w < 0:
                    continue
                d = w * dep[a] + u * dep[b] + v * dep[c]
                n = min(abs(w * nz[a] + u * nz[b] + v * nz[c]), 1.0)
                rim[y, x] += (1 - n) ** power
                if d < near[y, x]:
                    near[y, x], near_n[y, x] = d, n
                if d > far[y, x]:
                    far[y, x], far_n[y, x] = d, n


def normals(v, t):
    f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    n = np.zeros_like(v)
    for i in range(3):
        np.add.at(n, t[:, i], f)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-20)
