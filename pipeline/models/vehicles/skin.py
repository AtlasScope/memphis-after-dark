"""Curved sheet metal: patches of a surface that are joined and shaded smoothly across their seams."""
import numpy as np


class Skin:
    """Collects patches. Where they meet at a flat angle the light runs on, where the angle is sharp it breaks."""

    def __init__(self, middle=lambda c: c * np.array([0.0, 0.0, 0.7]) + np.array([0, 0.62, 0]), crease=38.0):
        self.middle, self.crease = middle, crease
        self.t, self.looks, self.which = [], [], []

    def triangles(self, T, **look):
        T = np.asarray(T, float).reshape(-1, 3, 3)
        area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
        T = T[area > 1e-9]
        if len(T):
            self.which.append(np.full(len(T), len(self.looks)))
            self.t.append(T)
            self.looks.append(look)
        return self

    def grid(self, P, cells=None, mirror=False, flip=None, **look):
        """P (rows, columns, 3). cells(i, j) names the look of single cells and may return None to leave one out."""
        P = np.asarray(P, float)
        a, b, c, d = P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]
        # The shorter diagonal keeps curved strips smooth
        short = (np.linalg.norm(a - c, axis=2) <= np.linalg.norm(b - d, axis=2))[..., None, None, None]
        T = np.where(short, np.stack([np.stack([a, b, c], 2), np.stack([a, c, d], 2)], 2), np.stack([np.stack([a, b, d], 2), np.stack([b, c, d], 2)], 2))
        n = np.cross(T[..., 1, :] - T[..., 0, :], T[..., 2, :] - T[..., 0, :])
        if flip is None:
            m = T.mean(-2)
            out = m - self.middle(m)
            flip = (n * out).sum() < 0
        if flip:
            T = T[..., ::-1, :]
        looks = {}
        for i in range(T.shape[0]):
            for j in range(T.shape[1]):
                k = look if cells is None else cells(i, j)
                if k is None:
                    continue
                looks.setdefault(tuple(sorted((x, tuple(y) if isinstance(y, (list, np.ndarray)) else y) for x, y in k.items())), []).append(T[i, j])
        for k, v in looks.items():
            v = np.concatenate(v)
            self.triangles(v, **dict(k))
            if mirror:
                self.triangles((v * np.array([-1, 1, 1]))[:, ::-1], **dict(k))
        return self

    def fan(self, ring, center, mirror=False, **look):
        ring = np.asarray(ring, float)
        c = np.broadcast_to(np.asarray(center, float), ring.shape)
        return self.grid(np.stack([ring, c]), mirror=mirror, **look)

    def write(self, b):
        """Works out the normals and hands everything to a MeshBuilder."""
        if not self.t:
            return b
        T = np.concatenate(self.t)
        which = np.concatenate(self.which)
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])  # its length is twice the area, a good weight
        unit = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        corners = T.reshape(-1, 3)
        _, spot = np.unique(np.round(corners / 0.0012).astype(np.int64), axis=0, return_inverse=True)
        spot = spot.reshape(-1)
        face = np.repeat(np.arange(len(T)), 3)
        order = np.argsort(spot, kind="stable")
        first = np.r_[0, np.flatnonzero(np.diff(spot[order])) + 1, len(order)]
        size = np.diff(first)
        # Every pair of corners at one spot
        rep = np.repeat(size, size)
        i = np.repeat(np.arange(len(order)), rep)
        start = np.repeat(np.repeat(first[:-1], size), rep)
        j = start + (np.arange(len(i)) - np.repeat(np.r_[0, np.cumsum(rep)[:-1]], rep))
        ci, cj = order[i], order[j]
        soft = np.array([k.get("soft", 0) for k in self.looks])[which]
        limit = np.cos(np.radians(np.where(soft[face[ci]] > 0, soft[face[ci]], self.crease)))
        ok = (unit[face[ci]] * unit[face[cj]]).sum(1) > limit
        N = np.zeros((len(corners), 3))
        np.add.at(N, ci[ok], n[face[cj[ok]]])
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
        for k, look in enumerate(self.looks):
            f = np.flatnonzero(which == k)
            c = (f[:, None] * 3 + np.arange(3)).reshape(-1)
            kw = {x: y for x, y in look.items() if x != "soft"}
            b.add(corners[c], N[c], np.arange(len(c)).reshape(-1, 3), **kw)
        return b


def spline(points):
    """Smooth curve through (x, y) points without overshoot, flat beyond the ends."""
    from scipy.interpolate import PchipInterpolator

    x, y = np.asarray(points, float).T
    if len(x) == 1:
        return lambda v: np.full(np.shape(v), y[0])
    f = PchipInterpolator(x, y)
    return lambda v: f(np.clip(v, x[0], x[-1]))
