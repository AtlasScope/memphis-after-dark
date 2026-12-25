"""Quick pictures of models without a browser: a small software renderer for judging shapes. Not used by the app."""
import numpy as np
from numba import njit
from PIL import Image


@njit(cache=True)
def raster(P, I, W, H):
    z = np.full((H, W), 1e9)
    k = np.full((H, W), -1, np.int64)
    u = np.zeros((H, W, 2))
    for t in range(len(I)):
        a, b, c = P[I[t, 0]], P[I[t, 1]], P[I[t, 2]]
        if a[2] < 0.1 or b[2] < 0.1 or c[2] < 0.1:
            continue
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if d <= 0:  # the picture's y runs down, so what faces us turns this way round after the flip
            continue
        x0, x1 = max(0, int(min(a[0], b[0], c[0]))), min(W - 1, int(max(a[0], b[0], c[0])) + 1)
        y0, y1 = max(0, int(min(a[1], b[1], c[1]))), min(H - 1, int(max(a[1], b[1], c[1])) + 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + 0.5, y + 0.5
                w1 = ((px - a[0]) * (c[1] - a[1]) - (py - a[1]) * (c[0] - a[0])) / d
                w2 = ((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])) / d
                if w1 < 0 or w2 < 0 or w1 + w2 > 1:
                    continue
                q = 1 / ((1 - w1 - w2) / a[2] + w1 / b[2] + w2 / c[2])
                if q < z[y, x]:
                    z[y, x], k[y, x] = q, t
                    u[y, x, 0], u[y, x, 1] = w1 * q / b[2], w2 * q / c[2]
    return z, k, u


def lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c < 0.04, c / 12.9, ((c + 0.055) / 1.055) ** 2.4)


def picture(b, eye, at, size=(900, 500), fov=30, paint=(0.32, 0.02, 0.02), over=2, wire=False, night=False):
    """Draws a MeshBuilder seen from `eye`."""
    W, H = size[0] * over, size[1] * over
    p, n, c = np.concatenate(b.p)[:, :3], np.concatenate(b.n), np.concatenate(b.c)
    g = np.concatenate(b.g)
    I = np.concatenate(b.i)
    # Ground
    k = 60
    g0 = np.linspace(-14, 14, k)
    gx, gz = np.meshgrid(g0, g0)
    base = len(p)
    ground = np.arange(k * k).reshape(k, k) + base
    p = np.vstack([p, np.stack([gx.ravel(), np.zeros(k * k), gz.ravel()], 1)])
    n = np.vstack([n, np.tile([0, 1, 0], (k * k, 1))])
    c = np.vstack([c, np.tile([95, 95, 95, 0], (k * k, 1))])
    g = np.vstack([g, np.zeros((k * k, 4))])
    a, b1, c1, d1 = ground[:-1, :-1].ravel(), ground[:-1, 1:].ravel(), ground[1:, 1:].ravel(), ground[1:, :-1].ravel()
    I = np.vstack([I, np.stack([a, c1, b1], 1), np.stack([a, d1, c1], 1)])
    eye, at = np.asarray(eye, float), np.asarray(at, float)
    f = at - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 1, 0])
    r /= np.linalg.norm(r)
    up = np.cross(r, f)
    v = p - eye
    s = H / 2 / np.tan(np.radians(fov) / 2)
    d = v @ f
    q = np.where(d > 0.05, d, 1e9)
    P = np.stack([W / 2 + (v @ r) / q * s, H / 2 - (v @ up) / q * s, np.where(d > 0.05, d, 0)], 1)
    P[:, 0] = W - P[:, 0]  # mirrored for the orientation test, turned back below
    z, k, u = raster(P, I, W, H)
    hit = k >= 0
    t = I[np.maximum(k, 0)]
    w = np.stack([1 - u.sum(2), u[..., 0], u[..., 1]], 2)[..., None]
    N = (n[t] * w).sum(2)
    N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    X = (p[t] * w).sum(2)
    C = c[t[..., 0]]
    G = g[t[..., 0]]
    V = eye - X
    V /= np.maximum(np.linalg.norm(V, axis=2, keepdims=True), 1e-9)
    mat = C[..., 3].astype(int)
    alb = lin(C[..., :3])
    alb[mat == 5] = paint
    alb[mat == 3] *= 0.08
    L = np.array([0.45, 0.72, 0.52])
    L = L / np.linalg.norm(L)
    ao = 1 - G[..., 2:3] / 255
    sky = lambda D: np.where(D[..., 1:2] > 0, np.array([0.55, 0.68, 0.95]) * (1.25 - 0.55 * D[..., 1:2]), np.array([0.24, 0.23, 0.22])) * 0.9
    ndl = np.clip((N * L).sum(2, keepdims=True), 0, 1)
    # A plain shadow on the ground under the thing
    col = alb * (ndl * 2.6 * np.array([1.0, 0.96, 0.9]) * ao + (0.55 + 0.45 * N[..., 1:2]) * np.array([0.5, 0.58, 0.75]) * ao)
    R = 2 * (N * V).sum(2, keepdims=True) * N - V
    fres = 0.04 + 0.96 * (1 - np.clip((N * V).sum(2, keepdims=True), 0, 1)) ** 5
    gloss = np.isin(mat, [1, 3, 4, 5])[..., None] * 1.0
    metal = (mat == 2)[..., None] * 1.0
    spec = np.clip((R * L).sum(2, keepdims=True), 0, 1) ** 220 * 9
    env = sky(R)
    # Horizon line in the reflections shows dents
    env = env * (1 - 0.55 * np.exp(-((R[..., 1:2] - 0.02) / 0.05) ** 2))
    col = col * (1 - gloss * fres) + gloss * fres * (env + spec) * ao
    col = np.where(metal > 0, alb * (env + spec * 0.4) * ao, col)
    lum = np.where(G[..., 0:1] > 0, 10.0 ** ((G[..., 0:1] - 1) / 254 * 6 - 5), 0)
    if night:
        col = col * 0.02 + np.where(lum > 0, lin(C[..., :3]) * np.minimum(lum * 3, 1.6), 0)
    col = np.where(hit[..., None], col, np.array([0.62, 0.7, 0.8]) * (0.05 if night else 1))
    if wire:
        edge = np.minimum(np.minimum(w[..., 0, 0], w[..., 1, 0]), w[..., 2, 0]) * z * 0 + np.minimum(np.minimum(w[..., 0, 0], w[..., 1, 0]), w[..., 2, 0])
        col = np.where((edge < 0.03)[..., None] & hit[..., None] & (k < len(I) - 2)[..., None], col * 0.3, col)
    col = col[:, ::-1]
    col = 1 - np.exp(-1.15 * col)
    img = np.clip(np.where(col < 0.0031, col * 12.92, 1.055 * np.maximum(col, 1e-9) ** (1 / 2.4) - 0.055), 0, 1)
    img = img.reshape(size[1], over, size[0], over, 3).mean((1, 3))
    return (img * 255).astype(np.uint8)


def sheet(pictures, path, across=2):
    rows = [np.concatenate(pictures[i : i + across], 1) for i in range(0, len(pictures), across)]
    wide = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, wide - r.shape[1]), (0, 0))) for r in rows]
    Image.fromarray(np.concatenate(rows, 0)).save(path)
