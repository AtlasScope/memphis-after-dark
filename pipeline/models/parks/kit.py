"""Helpers of the park models, on top of the common kit in models/arch.py.

Things that stand alone are drawn in their own axes, (x, height, z) with z = -north, and taken in with `place`. Things that
follow the ground are drawn in scene coordinates through a Site, which knows how high the ground is.
"""
import functools
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
import shapely.affinity
from scipy.ndimage import map_coordinates

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE.parent, HERE.parents[1] / "ground_detail"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from mesh_format import *  # noqa: E402,F403
from mesh_format import MeshBuilder, lettering  # noqa: E402
from arch import *  # noqa: E402,F403
from arch import Frame, ccw, up  # noqa: E402
from common import RAW  # noqa: E402
import shape  # noqa: E402

NAVD = 56.092  # NAVD88 height of the scene's zero
BOUNDS = (-1500, -2640, 640, 720)

# Colours, sRGB, evened out from photographs taken in soft light; the renderer supplies light and shade.
GLULAM = (176, 122, 72)
CEDAR = (140, 104, 74)
SILVER_WOOD = (132, 116, 100)
DECK = (146, 122, 98)
LOG = (126, 108, 90)
STEEL = (44, 50, 58)
BRONZE = (72, 58, 42)
GALVANISED = (168, 174, 178)
PALE = (186, 182, 172)
SANDSTONE = (166, 133, 97)
OXBLOOD = (104, 34, 38)
RIPRAP = (172, 168, 160)


@functools.cache
def _ground():
    # Kept beside the raw data until the drawings change: moving the ground takes a while
    import hashlib

    key = hashlib.sha1(b"".join((Path(shape.__file__).parent / f).read_bytes() for f in ("shape.py", "hall.py", "quay_walls.py", "plan.json")) + repr((BOUNDS, (RAW / "ground" / "r0_1m.tif").stat().st_mtime)).encode()).hexdigest()[:12]
    kept = RAW / "ground" / f"parks_{key}.npy"
    if kept.exists():
        return np.load(kept)
    w, s, e, n = BOUNDS
    with rasterio.open(RAW / "ground" / "r0_1m.tif") as d:
        win = rasterio.windows.from_bounds(w, s, e, n, d.transform)
        a, done = d.read(1, window=win), shape.settled(d)
    a = ((a if done else shape.reshape(a, w + 0.5 + np.arange(a.shape[1]), n - 0.5 - np.arange(a.shape[0]))) - NAVD).astype(np.float32)
    for old in kept.parent.glob("parks_*.npy"):
        old.unlink()
    np.save(kept, a)
    return a


def ground(p):
    """Scene height of the ground at points (n, 2) in metres east and north, or at one point."""
    q = np.atleast_2d(np.asarray(p, float))
    y = map_coordinates(_ground(), [BOUNDS[3] - q[:, 1] - 0.5, q[:, 0] - BOUNDS[0] - 0.5], order=1, mode="nearest")
    return float(y[0]) if np.ndim(p) == 1 else y


class Site:
    """Origin of a group of meshes: turns metres east, north and scene height into the coordinates of its builders."""

    def __init__(self, east, north, y):
        self.e, self.n, self.y = east, north, y
        self.at = (east, y, north)

    def p(self, east, north, y):
        """A point at scene height y."""
        return (float(east) - self.e, float(y) - self.y, self.n - float(north))

    def on(self, east, north, lift=0.0):
        """A point `lift` metres above the ground there."""
        return self.p(east, north, ground((east, north)) + lift)

    def ring(self, ring):
        """A plan in the coordinates of the arch kit: east and north from the origin."""
        return [(float(e) - self.e, float(n) - self.n) for e, n in ring]


def place(b, part, east, north, y, turn=0.0, site=None, scale=1.0):
    """Takes a part drawn in its own axes into a mesh. turn: heading of its -z axis, degrees clockwise from north."""
    x, h, z = site.p(east, north, y) if site else (east, y, -north)
    b.merge(part, offset=(x, h, z), yaw=np.radians(turn), scale=scale)


def quad(b, p, uv=None, both=False, **kw):
    """One flat four-sided face, counter-clockwise from outside."""
    p = np.asarray(p, float)
    n = np.cross(p[1] - p[0], p[2] - p[0])
    if np.linalg.norm(n) < 1e-9 and len(p) > 3:
        n = np.cross(p[2] - p[0], p[3] - p[0])
    m = np.linalg.norm(n)
    if m < 1e-9:
        return
    tri = [(0, 1, 2), (0, 2, 3)][: len(p) - 2]
    b.add(p, np.tile(n / m, (len(p), 1)), tri, uv=uv, **kw)
    if both:
        b.add(p, np.tile(-n / m, (len(p), 1)), [t[::-1] for t in tri], uv=uv, **kw)


def plank(b, a, c, w, t, up_=(0, 1, 0), **kw):
    """A board from a to c, w wide and t thick, its grain along it."""
    return b.beam(a, c, w, t, up=up_, caps=True, **kw)


def boulder(b, center, size, seed, color=RIPRAP, facets=1, **kw):
    """A quarried stone: a box with its corners knocked off at random. size: (length, height, width)."""
    rng = np.random.default_rng(seed)
    t = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    pts = []
    for c in t:
        for k in range(3 if facets else 1):
            q = c * rng.uniform(0.82, 1.0, 3)
            if facets:
                q[k] *= rng.uniform(0.62, 0.9)
            pts.append(q)
    from scipy.spatial import ConvexHull

    p = np.array(pts) * np.asarray(size) / 2
    a = rng.uniform(0, 2 * np.pi)
    p = np.stack([p[:, 0] * np.cos(a) - p[:, 2] * np.sin(a), p[:, 1], p[:, 0] * np.sin(a) + p[:, 2] * np.cos(a)], 1)
    h = ConvexHull(p)
    tint = 1 + rng.uniform(-0.12, 0.1)
    col = tuple(np.clip(np.array(color) * tint, 0, 255))
    for s, eq in zip(h.simplices, h.equations):
        q = p[s]
        n = eq[:3]
        if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), n) < 0:
            q = q[::-1]
        b.add(q + np.asarray(center, float), np.tile(n, (3, 1)), [(0, 1, 2)], color=col, mat=STONE, uv=np.abs(q[:, [0, 1]] + q[:, [2, 2]] * 0.5) + 3, **kw)
    return b


def block(b, center, size, turn=0.0, seed=0, color=SANDSTONE, mat=STONE, rough=0.03, **kw):
    """A sawn block of stone with a slightly uneven outline. turn: heading in degrees; size: (along, height, across)."""
    rng = np.random.default_rng(seed)
    x, y, z = np.asarray(size, float) / 2
    v = np.array([[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z], [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]]) + rng.uniform(-rough, rough, (8, 3))
    a = np.radians(turn)
    c, s = np.cos(a), np.sin(a)
    v = np.stack([v[:, 0] * c - v[:, 2] * s, v[:, 1], v[:, 0] * s + v[:, 2] * c], 1) + np.asarray(center, float)
    tint = 1 + rng.uniform(-0.13, 0.13)
    col = tuple(np.clip(np.array(color) * tint * np.array([1, 1 + rng.uniform(-0.03, 0.02), 1 + rng.uniform(-0.08, 0.04)]), 0, 255))
    return b.flat(v, [(4, 5, 6, 7), (1, 0, 3, 2), (5, 1, 2, 6), (0, 4, 7, 3), (7, 6, 2, 3)], color=col, mat=mat, **kw)


def drape(b, site, line, width, lift=0.0, thick=0.0, step=1.2, ys=None, **kw):
    """A strip of even width laid over the ground (or at heights ys) along a line given in metres east and north."""
    g = shapely.LineString(line)
    n = max(2, int(np.ceil(g.length / step)) + 1)
    t = np.linspace(0, g.length, n)
    c = shapely.get_coordinates(shapely.line_interpolate_point(g, t))
    d = np.gradient(c, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    side = np.stack([d[:, 1], -d[:, 0]], 1) * width / 2
    y = ground(c) + lift if ys is None else np.interp(t / g.length, np.linspace(0, 1, len(ys)), ys) + lift
    l, r = c - side, c + side
    for i in range(n - 1):
        a, q, e, f = site.p(*l[i], y[i]), site.p(*r[i], y[i]), site.p(*r[i + 1], y[i + 1]), site.p(*l[i + 1], y[i + 1])
        quad(b, [a, q, e, f], uv=[(t[i], 0), (t[i], width), (t[i + 1], width), (t[i + 1], 0)], **kw)
        if thick:
            low = lambda v: (v[0], v[1] - thick, v[2])
            quad(b, [low(q), low(e), e, q], **kw)
            quad(b, [low(f), low(a), a, f], **kw)
    return c, y


def along(line, step, offset=0.0):
    """Points every `step` metres along a line with the heading of the line there, moved `offset` metres to the right."""
    g = shapely.LineString(line)
    n = max(1, int(round(g.length / step)))
    out = []
    for k in range(n):
        s = (k + 0.5) * g.length / n
        a, c = [np.array(g.interpolate(q).coords[0]) for q in (max(s - 0.4, 0), min(s + 0.4, g.length))]
        d = (c - a) / max(np.linalg.norm(c - a), 1e-9)
        m = np.array(g.interpolate(s).coords[0]) + np.array([d[1], -d[0]]) * offset
        out.append((m[0], m[1], float(np.degrees(np.arctan2(d[0], d[1])))))
    return out


def adirondack(color):
    """A slatted garden chair, facing -z."""
    b = MeshBuilder("adirondack")
    kw = dict(color=color, mat=PAINT)
    for k in range(5):
        x = (k - 2) * 0.115
        b.beam((x, 0.24, 0.30), (x * 1.25, 0.98 - 0.03 * (k - 2) ** 2, 0.62), 0.095, 0.02, up=(0, 0, 1), caps=True, **kw)
    for k in range(5):
        z = -0.28 + k * 0.125
        b.box((0, 0.37 - k * 0.028, z), (0.56, 0.02, 0.105), skip=("-y",), **kw)
    for s in (-1, 1):
        b.beam((s * 0.33, 0.55, -0.36), (s * 0.33, 0.55, 0.42), 0.13, 0.022, caps=True, **kw)
        b.beam((s * 0.31, 0.0, -0.32), (s * 0.31, 0.54, -0.32), 0.03, 0.09, up=(1, 0, 0), **kw)
        b.beam((s * 0.28, 0.34, -0.36), (s * 0.28, 0.02, 0.62), 0.03, 0.11, **kw)
    return b


def pole_light(h=9.2, arms=2, heads=3, color=(38, 42, 46), kcd=9.0):
    """Tall slim park pole with short cross arms and a few aimed spots, as along the main path."""
    b = MeshBuilder("pole")
    kw = dict(color=color, mat=PAINT)
    b.tube([(0, 0, 0), (0, h, 0)], [0.085, 0.05], sides=7, **kw)
    b.lathe([(0.17, 0), (0.17, 0.04), (0.10, 0.10)], sides=8, **kw)
    for k in range(arms):
        y = h - 0.35 - k * 0.75
        a = 0.5 * k
        d = np.array([np.cos(a), 0, np.sin(a)]) * 0.5
        b.beam((-d[0], y, -d[2]), (d[0], y, d[2]), 0.05, 0.05, **kw)
        for s in np.linspace(-1, 1, heads - k % 2):
            p = d * s + np.array([0, y - 0.05, 0])
            q = p + np.array([d[2] * 0.4 * (1 if k else -1), -0.20, d[0] * 0.3])
            b.tube([p, q], [0.075, 0.085], sides=7, caps=False, **kw)
            n = (q - p) / np.linalg.norm(q - p)
            b.tube([q - n * 0.02, q], [0.074, 0.074], sides=7, color=(255, 232, 196), mat=LAMP, light=kcd, prog=WITH_LAMPS)
    return b


@functools.cache
def _picture(bounds):
    with rasterio.open(RAW / "imagery" / "r0_albedo.tif") as d:
        win = rasterio.windows.from_bounds(*bounds, d.transform).round_offsets().round_lengths()
        a = d.read((1, 2, 3), window=win).astype(np.float32)
        return a, ~d.window_transform(win)


def lawn_color(p, bounds, blur=2.5):
    """Colour of the grass at points (n, 2) in the cleaned aerial picture, so that modelled lawn meets real lawn."""
    from scipy.ndimage import gaussian_filter

    a, t = _picture(bounds)
    col, row = t * (np.asarray(p)[:, 0], np.asarray(p)[:, 1])
    return np.stack([map_coordinates(gaussian_filter(x, blur), [row - 0.5, col - 0.5], order=1, mode="nearest") for x in a], 1)


def cloth(b, g, flip=False, uv=None, **kw):
    """A smooth surface through a grid of points (rows, columns, 3). It faces up unless flip."""
    g = np.asarray(g, float)
    n, m = g.shape[:2]
    nr = np.cross(np.gradient(g, axis=1), np.gradient(g, axis=0))
    nr /= np.maximum(np.linalg.norm(nr, axis=2, keepdims=True), 1e-9)
    i, j = [x.ravel() for x in np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")]
    a, q, c, d = i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j
    tri = np.concatenate([np.stack([a, q, c], 1), np.stack([a, c, d], 1)])
    v = g.reshape(-1, 3)
    face = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    if (face[:, 1].sum() < 0) != flip:
        tri = tri[:, ::-1]
    nr = nr.reshape(-1, 3)
    if (nr[:, 1].sum() < 0) != flip:
        nr = -nr
    b.add(v, nr, tri, uv=uv, **kw)
    return b


def sift(b, f, below):
    """Moves every separate piece smaller than `below` metres from the main builder to the fine one. Returns both."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    if not below or not b.count:
        return b, f
    pos = np.concatenate(b.p)[:, :3]
    tri = np.concatenate(b.i)
    _, w = np.unique(np.round(pos, 3), axis=0, return_inverse=True)
    w = w.ravel()
    q = w[tri]
    n = w.max() + 1
    _, piece = connected_components(coo_matrix((np.ones(len(q) * 2), (np.r_[q[:, 0], q[:, 1]], np.r_[q[:, 1], q[:, 2]])), shape=(n, n)), directed=False)
    piece = piece[w]
    lo, hi = np.full((piece.max() + 1, 3), np.inf), np.full((piece.max() + 1, 3), -np.inf)
    np.minimum.at(lo, piece, pos)
    np.maximum.at(hi, piece, pos)
    small = (np.linalg.norm(hi - lo, axis=1) < below)[piece]
    big, little = MeshBuilder(b.name), MeshBuilder(b.name)
    big.presets = little.presets = b.presets
    start = 0
    for chunk in zip(b.p, b.n, b.c, b.g, b.uv, b.i):
        *rows, i = chunk
        here = small[start : start + len(rows[0])]
        for into, take in ((big, ~here), (little, here)):
            if not take.any():
                continue
            number = np.cumsum(take) - 1
            for name, a in zip(("p", "n", "c", "g", "uv"), rows):
                getattr(into, name).append(a[take])
            t = i - start
            into.i.append(number[t[take[t[:, 0]]]] + into.count)
            into.count += int(take.sum())
        start += len(here)
    out = MeshBuilder(f.name if f is not None else b.name + "-fine")
    if f is not None and f.count:
        out.merge(f)
    return big, out.merge(little)
