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
import roof_lamps  # noqa: E402

NAVD = 56.092  # NAVD88 height of the scene's zero
BOUNDS = (-1500, -2640, 640, 720)

# Colours, sRGB, evened out from photographs taken in soft light; the renderer supplies light and shade.
GLULAM = (134, 91, 55)
CEDAR = (122, 92, 68)
SILVER_WOOD = (124, 110, 96)
DECK = (130, 109, 88)
LOG = (126, 108, 90)
STEEL = (44, 50, 58)
BRONZE = (72, 58, 42)
GALVANISED = (168, 174, 178)
SANDSTONE = (146, 121, 92)
OXBLOOD = (104, 29, 33)
RIPRAP = [(150, 147, 140), (128, 125, 118), (142, 134, 120), (112, 108, 102), (162, 158, 149)]  # quarried limestone, no two alike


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


def toward(b, p, way, uv=None, **kw):
    """A four-sided face that looks in the direction `way`, whichever way round its corners are given."""
    p = [np.asarray(q, float) for q in p]
    if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), way) < 0:
        p, uv = p[::-1], None if uv is None else list(uv)[::-1]
        if np.ndim(kw.get("ao")):
            kw["ao"] = list(kw["ao"])[::-1]
    quad(b, p, uv=uv, **kw)


def plank(b, a, c, w, t, up_=(0, 1, 0), **kw):
    """A board from a to c, w wide and t thick, its grain along it."""
    return b.beam(a, c, w, t, up=up_, caps=True, **kw)


def lit(color, level):
    """What to pass as `light` so that a floodlit surface of this colour looks well exposed at night (level 1), or fainter.

    The renderer keeps the luminance and takes only the hue from the colour, so a deep red needs a third of what white needs.
    370 is the exposure the camera settles at downtown after dark."""
    c = (np.asarray(color, float) / 255) ** 2.2
    return level * float(c @ (0.2126, 0.7152, 0.0722)) / (370 * c.max())


def grounded(b, site):
    """Tells every part that does not know it yet how high the ground under it lies. Without that its height counts from the
    river, and the street lamps, whose light reaches some nine metres up, leave benches and walls black."""
    for p, g in zip(b.p, b.g):
        k = g[:, 3] == 0
        if k.any():
            y = ground(np.stack([site.e + p[k, 0], site.n - p[k, 2]], 1)) - site.y
            g[k, 3] = np.clip(np.round((y + 32.5) * 2), 1, 255)


def lamplight(b, site):
    """Lets the lamps under the roofs shine on whatever stands below them and has no light of its own yet. The light maps of the
    city do not know these lamps, so without this the furniture would stand black on a bright floor."""
    if not b.count:
        return
    p, n, c, g = (np.concatenate(v) for v in (b.p, b.n, b.c, b.g))
    at = np.stack([site.e + p[:, 0], site.n - p[:, 2], site.y + p[:, 1]], 1)
    reach = shapely.buffer(roof_lamps.roofs(), 8.0)
    shapely.prepare(reach)
    k = np.flatnonzero((g[:, 0] == 0) & ~np.isin(c[:, 3], (LAMP, GLASS, MIRROR)) & shapely.contains_xy(reach, at[:, 0], at[:, 1]))
    if not len(k):
        return
    shade = ((c[k, :3] / 255) ** 2.2) @ (0.2126, 0.7152, 0.0722) / np.pi
    light = roof_lamps.shine(at[k], np.stack([n[k, 0], -n[k, 2], n[k, 1]], 1)) * shade * (1 - 0.6 * g[k, 2] / 255)
    seen = light > 1.5e-5
    g[k[seen], 0] = [glow(v) for v in np.minimum(light[seen], 0.004)]
    g[k[seen], 1] = WITH_LAMPS
    b.g = np.split(g, np.cumsum([len(v) for v in b.g])[:-1])


def weather(b):
    """Brings all concrete of a mesh down to what stands outdoors: colours read from photographs come out too bright, because
    cameras lift the ground beside a bright river. Fresh concrete reflects 35 percent at most, old concrete 20 to 25."""
    def worn(c):
        c = np.array(c, float)
        k = c[:, 3] == CONCRETE
        c[k, :3] *= np.interp(c[k, :3].max(1), [0, 90, 140, 180, 215, 255], [1, 1, 0.94, 0.84, 0.77, 0.72])[:, None]
        return c

    b.c = [worn(c) for c in b.c]
    return b


def boulder(b, center, size, seed, color=None, facets=1, tilt=0.35, **kw):
    """A broken stone: the hull of a dozen points on a squarish lump, turned at random. size: (length, height, width);
    facets=0 makes a simple one of about ten faces for heaps."""
    from scipy.spatial import ConvexHull

    rng = np.random.default_rng(seed)
    n = 15 if facets else 9
    q = rng.normal(size=(n * 3, 3))
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    # Keep points that lie well apart, then push them out towards a box, which is how layered limestone breaks
    keep = [0]
    while len(keep) < n:
        far = np.min(1 - q @ q[keep].T, axis=1)
        keep.append(int(far.argmax()))
    q = q[keep]
    q = q / np.abs(q).max(1, keepdims=True) ** 0.62 * rng.uniform(0.84, 1.0, (n, 1))
    p = q * np.asarray(size, float) / 2 * 1.06
    a, t, r = rng.uniform(0, 2 * np.pi), rng.normal(0, tilt / 2), rng.normal(0, tilt / 2)
    ca, sa, ct, st, cr, sr = np.cos(a), np.sin(a), np.cos(t), np.sin(t), np.cos(r), np.sin(r)
    p = p @ np.array([[1, 0, 0], [0, ct, st], [0, -st, ct]]) @ np.array([[cr, sr, 0], [-sr, cr, 0], [0, 0, 1]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
    h = ConvexHull(p)
    base = np.array(RIPRAP[rng.integers(len(RIPRAP))] if color is None else color, float)
    base = base * (1 + rng.uniform(-0.14, 0.10)) * (1, 1 + rng.uniform(-0.02, 0.01), 1 + rng.uniform(-0.06, 0.03))
    for s, eq in zip(h.simplices, h.equations):
        v = p[s]
        nn = eq[:3]
        if nn[1] < -0.75:
            continue
        if np.dot(np.cross(v[1] - v[0], v[2] - v[0]), nn) < 0:
            v = v[::-1]
        # Upward faces are bleached, sides keep some dirt
        shade = 0.90 + 0.12 * max(nn[1], 0) + rng.uniform(-0.05, 0.05)
        b.add(v + np.asarray(center, float), np.tile(nn, (3, 1)), [(0, 1, 2)], color=np.clip(base * shade, 0, 255), mat=STONE, uv=np.abs(v[:, [0, 1]] + v[:, [2, 2]] * 0.5) + 3, ao=0.72 + 0.28 * max(nn[1], 0), **kw)
    return b


def rubble(b, site, area, per, seed, low=0.13, high=0.34, colors=RIPRAP, lift=0.0):
    """Small broken stones strewn over a polygon, `per` square metre: each a slanted cap of ten triangles without an underside."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = area.bounds
    n = rng.poisson((x1 - x0) * (y1 - y0) * per)
    p = rng.uniform((x0, y0), (x1, y1), (n, 2))
    p = p[shapely.contains_xy(area, p[:, 0], p[:, 1])]
    n = len(p)
    if not n:
        return b
    size = low + (high - low) * rng.random(n) ** 1.7
    a = (np.arange(4) + rng.uniform(-0.3, 0.3, (n, 4))) * np.pi / 2 + rng.uniform(0, np.pi, (n, 1))
    r = size[:, None] * rng.uniform(0.42, 0.66, (n, 4))
    way, squash = rng.uniform(0, np.pi, n), rng.uniform(0.55, 0.95, n)
    x, z = np.cos(a) * r, np.sin(a) * r
    side = np.stack([np.cos(way), np.sin(way)], 1)
    along_ = x * side[:, :1] + z * side[:, 1:]
    x, z = x - along_ * side[:, :1] * (1 - squash[:, None]), z - along_ * side[:, 1:] * (1 - squash[:, None])
    high_ = (size * rng.uniform(0.34, 0.62, n))[:, None] * rng.uniform(0.72, 1.22, (n, 4))
    o = np.stack([p[:, 0] - site.e, ground(p) + lift - site.y, site.n - p[:, 1]], 1)[:, None]
    foot = np.stack([x, np.full_like(x, -0.05), z], 2) + o
    top = np.stack([x * 0.64, high_, z * 0.64], 2) + rng.uniform(-0.12, 0.12, (n, 1, 3)) * size[:, None, None] * (1, 0, 1) + o
    tone = np.array(colors, float)[rng.integers(len(colors), size=n)] * rng.uniform(0.84, 1.10, (n, 1))
    nxt = [1, 2, 3, 0]
    faces = np.stack([foot[:, nxt], foot, top, top[:, nxt]], 2).reshape(-1, 4, 3)  # four sides of every stone
    faces = np.concatenate([faces, top[:, ::-1]])
    tone = np.concatenate([np.repeat(tone, 4, 0) * 0.92, tone * 1.03])
    nr = np.cross(faces[:, 2] - faces[:, 0], faces[:, 3] - faces[:, 1])
    nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
    m = len(faces)
    q = faces.reshape(-1, 3)
    k = np.arange(m)[:, None] * 4
    low_ = np.r_[np.tile([0.5, 0.5, 0.95, 0.95], 4 * n), np.ones(4 * n)]
    return b.add(q, np.repeat(nr, 4, 0), np.concatenate([k + (0, 1, 2), k + (0, 2, 3)]), color=np.repeat(np.clip(tone, 0, 255), 4, 0), mat=STONE, uv=np.abs(q[:, [0, 2]]) % 40 + 3, ao=low_)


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


def sweep(b, path, out, profile, closed=False, flip=False, wide=1.0, **kw):
    """Carries a profile [(outwards, up), ...] along a line of points in the mesh. out (n, 3): the level way outwards at each.

    Every side of the profile becomes one smooth band, so that a bent rail shines like one piece and keeps its edges. The
    profile runs counter-clockwise seen with outwards to the right; flip turns its faces round. wide stretches uv across."""
    path, out = np.asarray(path, float), np.asarray(out, float)
    if closed:
        path, out = np.concatenate([path, path[:1]]), np.concatenate([out, out[:1]])
    n = len(path)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    k = np.arange(n - 1) * 2
    side = 0.0
    for (o0, u0), (o1, u1) in zip(profile, profile[1:]):
        size = np.hypot(o1 - o0, u1 - u0)
        nrm = (out * (u1 - u0) - np.array([0, 1.0, 0]) * (o1 - o0)) / size * (-1 if flip else 1)
        a, c = path + out * o0 + [0, u0, 0], path + out * o1 + [0, u1, 0]
        v = np.stack([a, c], 1).reshape(-1, 3)
        tri = np.concatenate([np.stack([k, k + 2, k + 3], 1), np.stack([k, k + 3, k + 1], 1)])
        # The bands of a tight bend may fold: every triangle is turned to the side its corners look to
        way = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
        wrong = (way * np.repeat(nrm, 2, 0)[tri[:, 0]]).sum(1) < 0
        tri = np.where(wrong[:, None], tri[:, ::-1], tri)
        b.add(v, np.repeat(nrm, 2, 0), tri, uv=np.stack([np.repeat(s, 2), np.tile([side * wide, (side + size) * wide], n)], 1), **kw)
        side += size
    return b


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


# What uv is raised by to choose a pattern of its material in solid.frag.glsl: small leaves (both uv of PLANTING), broken
# blocks in uneven courses (uv.x of STONE), grain and drying checks along a peeled log (uv.x of MIRROR)
LEAFY, ROCKY, PEELED = 1950.0, 1024.0, 1900.0


def rocky(b, start):
    """Gives the stone drawn since `start`, a count of pieces len(b.uv), broken faces in uneven courses."""
    for k in range(start, len(b.uv)):
        if (b.c[k][:, 3] == STONE).all():
            b.uv[k] = b.uv[k] + (ROCKY, 0.0)


def timber(b, pts, radius, sides=7, color=(120, 100, 80), cut=1.3, seed=0, caps=True):
    """A peeled trunk along a line of points, its grain running with it. cut: how much paler the sawn ends are."""
    pts = np.asarray(pts, float)
    r = np.broadcast_to(np.asarray(radius, float), len(pts))
    t = pts[-1] - pts[0]
    t /= np.linalg.norm(t)
    s = np.cross((0, 1.0, 0) if abs(t[1]) < 0.9 else (1.0, 0, 0), t)
    s /= np.linalg.norm(s)
    a, n = np.linspace(0, 2 * np.pi, sides + 1), sides + 1
    out = np.outer(np.cos(a), s) + np.outer(np.sin(a), np.cross(t, s))
    ring = [p + out * q for p, q in zip(pts, r)]
    along = np.linalg.norm(pts - pts[0], axis=1) + 31.0 * (seed % 25)
    tri = [q for k in range(len(pts) - 1) for j in range(sides) for q in ((k * n + j, k * n + j + 1, k * n + n + j + 1), (k * n + j, k * n + n + j + 1, k * n + n + j))]
    b.add(np.concatenate(ring), np.tile(out, (len(pts), 1)), tri, uv=np.stack([np.tile(PEELED + a * r.max(), len(pts)), np.repeat(along, n)], 1), color=color, mat=MIRROR)
    for end, way in ((0, -1), (-1, 1)) if caps else ():
        b.add(np.concatenate([ring[end][:-1], pts[end][None]]), np.tile(t * way, (n, 1)), [(j, (j + 1) % sides, sides)[::way] for j in range(sides)], color=np.clip(np.array(color) * cut, 0, 255), mat=MATTE)


def sprigs(b, p, way, size, colors, seed, spread=0.6):
    """Foliage close up: one pointed leaf spray at every point p (n, 3), leaning out along `way` (n, 3) and to all sides."""
    rng = np.random.default_rng(seed)
    p, way = np.asarray(p, float), np.asarray(way, float)
    n = len(p)
    one = lambda v: v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
    d = one(way + rng.normal(0, spread, (n, 3)))
    side = one(np.cross(d, rng.normal(size=(n, 3))))
    L = (size * rng.uniform(0.6, 1.35, n))[:, None]
    face = np.cross(d, side)
    back = (face * (way + (0, 0.7, 0))).sum(1) < 0  # the visible side looks out or up
    side[back] *= -1
    face[back] *= -1
    w = L * rng.uniform(0.20, 0.34, (n, 1))
    tip = p + d * L * 0.72 - (0, 1, 0) * L * rng.uniform(0.02, 0.22, (n, 1))
    v = np.stack([p - d * L * 0.28, p + d * L * 0.16 + side * w, tip, p + d * L * 0.10 - side * w], 1)
    nr = one(way * 0.7 + face * 0.6 + (0, 0.25, 0))
    tone = np.array(colors, float)[rng.integers(len(colors), size=n)] * rng.uniform(0.72, 1.28, (n, 1))
    k = np.arange(n)[:, None] * 4
    return b.add(v.reshape(-1, 3), np.repeat(nr, 4, 0), np.concatenate([k + (0, 2, 1), k + (0, 3, 2)]), color=np.repeat(np.clip(tone, 0, 255), 4, 0), mat=PLANTING, ao=np.tile([0.45, 0.8, 1.0, 0.8], n))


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
