"""Parts of classical fronts that arch.py does not have: Ionic columns with real scrolls, antefixes, wreaths."""
import numpy as np
import shapely

from kit import *

BED = [(0.0, 0.0), (0.05, 0.0), (0.05, 0.22), (0.10, 0.24), (0.10, 0.48), (0.17, 0.58), (0.17, 0.69), (0.02, 0.69), (0.02, 1.38), (0.12, 1.42), (0.12, 1.58)]
CROWN = [(0.12, 1.58), (0.24, 1.60), (0.60, 1.66), (0.60, 1.88), (0.70, 2.02), (0.72, 2.24), (0.0, 2.34)]


def turned(b, part, u, v, turn, y=0.0):
    """Adds a part drawn as if it faced south at (u, v), turned counter-clockwise by `turn` degrees: 90 faces east."""
    fr = Frame(u, v, turn)
    return b.merge(part, offset=(fr.c[0], y, -fr.c[1]), yaw=fr.heading)


def blob(points):
    """A closed outline through points, for ornaments cut from a sheet."""
    return shapely.Polygon(points).buffer(0)


def palmette(w, h, lobes=7, steps=5):
    """A fan of petals on a small base, the ornament of Greek roof edges. Stands on y = 0, centred on x = 0."""
    out = [shapely.box(-w * 0.20, 0, w * 0.20, h * 0.18)]
    for k in range(lobes):
        a = np.radians(90 + (k - (lobes - 1) / 2) * 128 / max(1, lobes - 1))
        long = h * (0.98 - 0.42 * (abs(k - (lobes - 1) / 2) / (lobes / 2)) ** 1.4)
        c, s = np.cos(a), np.sin(a)
        petal = [(t * long, np.sin(np.pi * t**1.5) * w * 0.105 * i) for i in (1, -1) for t in (np.linspace(0.08, 1, steps) if i == 1 else np.linspace(1, 0.08, steps)[1:])]
        out.append(blob([(x * c * min(1.0, w / h * 1.1) - q * s, h * 0.05 + x * s + q * c) for x, q in petal]))
    return shapely.union_all(out)


def antefixes(b, a, c, step, w, h, thick=0.10, lean=0.0, back=0.0, **kw):
    """A row of small palmettes along an edge from scene point a to c, upright, seen from its right-hand side."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    n = max(1, int(round(np.linalg.norm(c - a) / step)))
    d = c - a
    r = np.array([d[0], 0, d[2]])
    leaf = blob([(-w * 0.32, 0), (w * 0.32, 0), (w * 0.5, h * 0.55), (w * 0.2, h * 0.86), (0, h), (-w * 0.2, h * 0.86), (-w * 0.5, h * 0.55)])
    for k in range(n):
        sheet(b, leaf, a + d * (k + 0.5) / n, r, (0, 1, 0), front=thick - back, back=-back, **kw)
    return b


def spiral(r, turns=2.4, steps=26, inner=0.16, hand=1):
    """Points of a scroll that starts on top at radius r and winds inwards."""
    t = np.linspace(0, 1, steps + 1)
    rho = r * inner**t
    a = np.pi / 2 - hand * t * turns * 2 * np.pi
    return np.stack([np.cos(a) * rho, np.sin(a) * rho], 1), rho


def scroll(b, at, right, r, hand, out=0.03, steps=12, **kw):
    """The raised rim of one volute on the plane through scene point `at`."""
    right = np.asarray(right, float)
    n = np.cross(right, (0, 1, 0))
    p, rho = spiral(r, steps=steps, hand=hand)
    q = p * 0.70
    lay = lambda s, d: np.asarray(at, float) + np.outer(s[:, 0], right) + np.outer(s[:, 1], (0, 1, 0)) + n * d
    o, i, low = lay(p, out), lay(q, out), lay(q, 0.0)
    for k in range(len(p) - 1):
        f = [(0, 1, 2, 3)] if hand < 0 else [(3, 2, 1, 0)]
        b.flat([o[k], o[k + 1], i[k + 1], i[k]], f, **kw)
        b.flat([i[k], i[k + 1], low[k + 1], low[k]], f, **(kw | {"ao": 0.7}))
    return b


def ionic(m, f, p, y0, y1, r, along=(1, 0), sides=24, sees=(1, -1), base=True, **kw):
    """Ionic column, its base at y0 and the top of its abacus at y1, r the radius at the foot.

    along: the way the beam above it runs. sees: which faces show their scrolls, 1 right of `along`, -1 left of it.
    """
    c = up(p, 0.0)
    t = np.array([along[0], 0.0, -along[1]], float)
    t /= np.linalg.norm(t)
    o = np.cross(t, (0, 1, 0))
    yaw = float(np.arctan2(t[2], t[0]))
    r1, foot = r * 0.87, y0
    if base:
        m.box((c[0], y0 + r * 0.16, c[2]), (r * 2.66, r * 0.32, r * 2.66), yaw=yaw, skip=("-y",), **kw)
        prof = [(1.27, 0.32), (1.33, 0.46), (1.24, 0.60), (1.10, 0.68), (1.17, 0.86), (1.04, 0.96), (1.0, 1.06)]
        m.lathe([(a * r, h * r) for a, h in prof], center=(c[0], y0, c[2]), sides=sides, **kw)
        foot = y0 + r * 1.06
    neck = y1 - r * 0.98
    m.lathe([(r, foot), (r * 0.985, foot + (neck - foot) * 0.42), (r1, neck)], center=c, sides=sides, **kw)
    m.lathe([(r1, neck), (r1 * 1.22, neck + r * 0.34)], center=c, sides=sides, **(kw | {"ao": 0.75}))
    v, w, deep = r * 0.47, r * 0.95, r * 0.98  # scroll radius, distance from the axis, half depth
    m.box((c[0], y1 - r * 0.10, c[2]), (r * 2.42, r * 0.20, r * 2.2), yaw=yaw, **kw)
    m.box((c[0], y1 - r * 0.36, c[2]), (w * 2, r * 0.32, deep * 1.9), yaw=yaw, skip=("+y", "+x", "-x"), **kw)
    for s in (-1, 1):
        q = np.array([c[0], y1 - r * 0.20 - v, c[2]]) + t * w * s
        m.tube([q - o * deep, q - o * deep * 0.25, q + o * deep * 0.25, q + o * deep], [v, v * 0.74, v * 0.74, v], sides=10, **kw)
        if f is None:
            continue
        for e in sees:
            scroll(f, q + o * deep * e, t * e, v * 1.03, hand=s * e, **kw)
    if f is not None:  # egg and dart between the scrolls
        for e in sees:
            for k in range(-1, 2):
                q = np.array([c[0], y1 - r * 0.62, c[2]]) + t * r * 0.36 * k + o * e * r * (1.04 - 0.06 * abs(k))
                f.box(tuple(q), (r * 0.24, r * 0.26, r * 0.16), yaw=yaw, **kw)
    return m


def wreath(f, at, right, r, leaves=14, **kw):
    """Laurel wreath lying on a wall."""
    right = np.asarray(right, float)
    n = np.cross(right, (0, 1, 0))
    at = np.asarray(at, float)
    a = np.linspace(0, 2 * np.pi, leaves, endpoint=False)
    for k in a:
        for tilt, rad in ((0.5, 1.0), (-0.5, 0.80)):
            c = at + (right * np.cos(k) + np.array([0, 1, 0]) * np.sin(k)) * r * rad
            d = right * -np.sin(k + tilt) + np.array([0, 1, 0]) * np.cos(k + tilt)
            s = np.cross(n, d)
            v = [c - d * r * 0.24 + n * 0.02, c + s * r * 0.10 + n * 0.02, c + d * r * 0.26 + n * 0.03, c - s * r * 0.10 + n * 0.02, c + n * 0.09]
            f.flat(v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], **kw)
    return f


def dentils(f, a, c, y, step=0.42, w=0.23, h=0.18, d=0.12, back=0.0, **kw):
    """The row of small blocks under a cornice."""
    n = axes(a, c)[2]
    k = max(1, int(round(n / step)))
    return ribs(f, a, c, [(i + 0.5) * n / k for i in range(k)], y, y + h, w, d + back, back=-back, top=False, **kw)
