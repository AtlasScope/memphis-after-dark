"""People in bronze: soft bodies made of simple shapes, with the sculpting tools of the courthouse figures.

Both monuments stand in the open, but the sculptures are their artists' work. These are new, plainer figures in the same
places and postures of the same event, so that the monuments are there without a copy of them.
"""
import functools

import numpy as np

from civic.figures import arms, ball, brick, head, limb, normals, soft, spin, surface, thinned

from .kit import *


def lee(p):
    """A man who kneels in his boat and leans far out over its side, one hand on the gunwale and one reaching down.

    y = 0 is the gunwale, +z points out over the water.
    """
    d = ball(p, (0, 0.24, -0.30), (0.18, 0.16, 0.17))
    d = soft(d, limb(p, (0, 0.30, -0.24), (0, 0.60, 0.08), 0.150, 0.172, (1.12, 1, 1)), 0.08)
    d = soft(d, limb(p, (-0.17, 0.68, 0.14), (0.17, 0.68, 0.14), 0.088, 0.088), 0.09)
    d = soft(d, limb(p, (0, 0.72, 0.17), (0, 0.84, 0.27), 0.068, 0.058), 0.03)
    for s in (-1, 1):  # thighs and shins
        d = soft(d, limb(p, (0.10 * s, 0.20, -0.32), (0.17 * s, 0.02, -0.06), 0.105, 0.080), 0.05)
        d = soft(d, limb(p, (0.17 * s, 0.00, -0.06), (0.17 * s, -0.10, -0.48), 0.076, 0.050), 0.04)
    crease = 0.006 * np.sin(p[..., 1] * 46 + p[..., 0] * 17) * np.sin(p[..., 2] * 23 + 1)
    d = d + crease
    pose = (((-0.21, 0.68, 0.16), (-0.18, 0.45, 0.46), (-0.07, 0.24, 0.72), (-0.02, 0.13, 0.87)), ((0.21, 0.68, 0.12), (0.41, 0.44, 0.14), (0.35, 0.10, 0.03), (0.35, 0.02, 0.09)))
    d = soft(d, arms(p, pose, sleeve=0.022), 0.03)
    return np.minimum(d, head(p, (0, 0.82, 0.26), spin(yaw=0, nod=34), hair="short"))


def rescued(p):
    """A man in the water in a heavy coat, his head back, reaching up to the hand above him. y = 0 is the water, -z the boat."""
    d = limb(p, (0, -0.10, 0.16), (0, 0.44, 0.02), 0.21, 0.175, (1.15, 1, 1))
    coat = ball(p, (0, 0.04, 0.20), (0.40, 0.26, 0.36)) + 0.022 * np.sin(np.arctan2(p[..., 0], p[..., 2] - 0.2) * 9 + p[..., 1] * 6)
    d = soft(d, coat, 0.12)
    d = soft(d, limb(p, (-0.18, 0.50, 0.02), (0.18, 0.50, 0.02), 0.092, 0.092), 0.09)
    d = soft(d, limb(p, (0, 0.54, 0.02), (0, 0.66, 0.05), 0.066, 0.058), 0.03)
    pose = (((0.21, 0.50, 0.0), (0.17, 0.76, -0.20), (0.06, 1.02, -0.36), (0.02, 1.17, -0.44)), ((-0.21, 0.48, 0.02), (-0.44, 0.28, -0.02), (-0.58, 0.05, -0.16), (-0.62, 0.0, -0.28)))
    d = soft(d, arms(p, pose, sleeve=0.034), 0.03)
    return np.minimum(d, head(p, (0, 0.64, 0.05), spin(yaw=180, nod=-36), hair="short"))


def tall(p, bend=0.0, raise_=0, turn=0.0, seed=0.0):
    """A long thin figure bowed in grief, two and a half times as tall as it is wide in the shoulders."""
    x = p[..., 0] - bend * np.sin(np.clip(p[..., 1] / 1.7, 0, 1) * np.pi) * 0.16
    q = np.stack([x, p[..., 1], p[..., 2]], -1)
    d = limb(q, (0, 0.05, 0), (0, 0.95, 0), 0.105, 0.115, (1, 1, 0.8))
    fold = 0.012 * np.sin(q[..., 0] * 60 + seed) * np.exp(-((q[..., 1] - 0.4) / 0.4) ** 2)
    d = d + fold
    d = soft(d, limb(q, (0, 0.95, 0), (0, 1.32, 0.02), 0.105, 0.13, (1.1, 1, 0.75)), 0.08)
    d = soft(d, limb(q, (-0.13, 1.40, 0.02), (0.13, 1.40, 0.02), 0.055, 0.055), 0.07)
    d = soft(d, limb(q, (0, 1.42, 0.02), (0.02, 1.56, 0.05), 0.042, 0.038), 0.03)
    d = soft(d, ball(q, (0.02 + 0.02 * turn, 1.64, 0.06), (0.066, 0.098, 0.082)), 0.02)
    for s in (-1, 1):
        up_ = raise_ in (s, 2)
        el = (0.24 * s, 1.52, 0.06) if up_ else (0.22 * s, 1.10, 0.04)
        wr = (0.15 * s, 1.80, 0.06) if up_ else (0.11 * s, 0.90, 0.13)
        d = soft(d, soft(limb(q, (0.17 * s, 1.40, 0.02), el, 0.045, 0.036), limb(q, el, wr, 0.036, 0.024), 0.02), 0.025)
    return d


SHAPES = {
    "lee": (lee, (-0.62, -0.24, -0.62), (0.62, 1.16, 1.0), 0.014),
    "rescued": (rescued, (-0.72, -0.04, -0.56), (0.50, 1.26, 0.62), 0.014),
    **{f"tall{k}": (functools.partial(tall, bend=b, raise_=r, turn=t, seed=k * 1.7), (-0.42, 0.0, -0.22), (0.42, 1.95, 0.30), 0.017) for k, (b, r, t) in enumerate([(0.6, 0, 1), (-0.7, 1, -1), (0.3, 2, 0), (-0.4, -1, 1), (0.9, 0, -1)])},
}


@functools.lru_cache(maxsize=None)
def cast_(name, count):
    shape, lo, hi, step = SHAPES[name]
    v, t = surface(shape, np.array(lo), hi, step)
    v, t = thinned(v, t, count)
    n = normals(shape, v)
    f = np.einsum("ij,ij->i", np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), n[t].sum(1))
    return v, n, np.where((f < 0)[:, None], t[:, ::-1], t)


def bronze(b, name, count=3000, at=(0, 0, 0), scale=1.0, turn=0.0, color=BRONZE, mat=PAINT, **kw):
    """Puts a figure into a builder in its own axes. turn: degrees clockwise, 0 looks towards +z."""
    v, n, t = cast_(name, count)
    a = np.radians(turn)
    rot = lambda q: np.stack([q[:, 0] * np.cos(a) - q[:, 2] * np.sin(a), q[:, 1], q[:, 0] * np.sin(a) + q[:, 2] * np.cos(a)], 1)
    b.add(rot(v) * scale + np.asarray(at, float), rot(n), t, color=color, mat=mat, ao=np.clip(0.70 + 0.30 * n[:, 1], 0.45, 1.0), uv=np.abs(v[:, :2]) + 1, **kw)
