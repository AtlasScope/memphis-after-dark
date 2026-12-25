"""Thin surfaces laid over the drawn ground: paving, the concrete river, painted maps.

The ground of the scene is a net of triangles that is only true to a hand's width, and coarser from further away. A
surface drawn at its real height would sink into it here and there, so every skin lies on `Ground`, an even cover just
above whatever the browser draws within the distance at which the skin is shown.
"""
import mapbox_earcut as earcut
import numpy as np
import shapely
from scipy import ndimage as ndi
from scipy.interpolate import LinearNDInterpolator

from .kit import *
from terrain import GRID, Z_OFFSET, Z_SCALE, build as terrain_tile, quantum
from common import tile_size, tiles_covering, tile_bounds

CELL = 2.5
KEPT = []  # whatever is paved, planted or mown by hand: the app grows no weeds there


def keep(shape):
    """Marks ground that is looked after, in scene axes."""
    KEPT.append(shape if hasattr(shape, "geom_type") else shapely.Polygon(shape))


def drawn(bounds, levels=(7, 8), step=0.5):
    """Highest of the terrain levels on a grid over bounds (east, north, east, north), rows from the south."""
    e = np.arange(bounds[0], bounds[2] + step / 2, step)
    n = np.arange(bounds[1], bounds[3] + step / 2, step)
    ee, nn = np.meshgrid(e, n)
    top = np.full(ee.shape, -np.inf)
    for level in levels:
        for x, y in tiles_covering(bounds, level):
            _, _, _, col, row, z, _, _ = terrain_tile((level, x, y))
            b = tile_bounds(level, x, y)
            s = tile_size(level) / (GRID - 1)
            here = (ee >= b[0]) & (ee <= b[2]) & (nn >= b[1]) & (nn <= b[3])
            if not here.any():
                continue
            f = LinearNDInterpolator(np.stack([b[0] + col * s, b[1] + row * s], 1), z * quantum(level) * Z_SCALE + Z_OFFSET)
            top[here] = np.fmax(top[here], f(ee[here], nn[here]))
    return e, n, top


def reader(e, n, grid):
    """Reads a grid of heights at any (east, north)."""
    step = e[1] - e[0]

    def read(east, north):
        at = [np.atleast_1d((np.asarray(north, float) - n[0]) / step), np.atleast_1d((np.asarray(east, float) - e[0]) / step)]
        h = ndi.map_coordinates(grid, at, order=1, mode="nearest")
        return h if np.ndim(east) else float(h[0])

    return read


def soil(bounds, step=1.0):
    """The drawn ground itself, for whatever stands on it or cuts into it."""
    return reader(*drawn(bounds, step=step))


class Ground:
    """An even cover over the drawn ground. deep: polygons whose surface lies deeper than the cover, as [(shape, metres)]."""

    def __init__(self, bounds, deep=(), clear=0.03, soft=1.6):
        self.e, self.n, top = drawn(bounds)
        need = top + clear
        ee, nn = np.meshgrid(self.e, self.n)
        for shape, depth in deep:
            need = np.where(shapely.contains_xy(shape.buffer(0.6), ee, nn), top + clear + depth, need)
        cover = ndi.gaussian_filter(ndi.grey_dilation(need, size=(5, 5)), soft / 0.5)
        for _ in range(12):
            short = need - cover
            if short.max() < 0.004:
                break
            cover += ndi.gaussian_filter(np.maximum(ndi.grey_dilation(short, size=(5, 5)), 0), 1.2)
        self.read, self.soil = reader(self.e, self.n, cover), reader(self.e, self.n, top)

    def __call__(self, e, n):
        return self.read(e, n)


def pieces(shape, cell=CELL):
    """Cuts a shape along a square grid, so that flat triangles can follow the ground."""
    parts = [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "Polygon" and g.area > 1e-4]
    out = []
    for g in parts:
        x0, y0, x1, y1 = g.bounds
        xs, ys = np.arange(np.floor(x0 / cell), np.ceil(x1 / cell)), np.arange(np.floor(y0 / cell), np.ceil(y1 / cell))
        if len(xs) * len(ys) == 1:
            out.append(g)
            continue
        gx, gy = [v.ravel() for v in np.meshgrid(xs, ys)]
        boxes = shapely.box(gx * cell, gy * cell, (gx + 1) * cell, (gy + 1) * cell)
        shapely.prepare(g)
        boxes = boxes[shapely.intersects(g, boxes)]
        inside = shapely.covers(g, boxes)
        out += list(boxes[inside])
        cut = shapely.get_parts(shapely.intersection(boxes[~inside], g))
        out += [c for c in cut if c.geom_type == "Polygon" and c.area > 1e-4]
    return out


def lay(b, shape, height, lift=0.0, color=(150, 140, 130), mat=MATTE, uv=(1.0, 1.0), turn=0.0, cell=CELL, ao=1.0, **kw):
    """Draws a shape on a ground. height: function of (east, north); color: one, or a function of (east, north) arrays.

    uv: metres per unit of the material's pattern, None for a material that has none (the file is smaller by a third).
    """
    keep(shape)
    pts, tri, count = [], [], 0
    for g in pieces(shape, cell):
        g = shapely.geometry.polygon.orient(g)
        rings = [np.asarray(r.coords)[:-1] for r in (g.exterior, *g.interiors)]
        flat = np.concatenate(rings)
        k = earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3).astype(int)
        if not len(k):
            continue
        a, c, d = flat[k[:, 0]], flat[k[:, 1]], flat[k[:, 2]]
        cw = (c[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (c[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0]) < 0
        pts.append(flat)
        tri.append(np.where(cw[:, None], k[:, ::-1], k) + count)
        count += len(flat)
    if not pts:
        return b
    p = np.concatenate(pts)
    p, back = np.unique(np.round(p, 3), axis=0, return_inverse=True)
    tri = back.reshape(-1)[np.concatenate(tri)]
    y = height(p[:, 0], p[:, 1]) + lift
    u = None
    if uv is not None:
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        q = p - np.floor(p.min(0) / 50) * 50
        u = np.stack([(q[:, 0] * c + q[:, 1] * s), (-q[:, 0] * s + q[:, 1] * c)], 1)
        u = (u - np.floor(u.min(0))) * uv
    col = np.round(np.asarray(color(p[:, 0], p[:, 1])) / 4) * 4 if callable(color) else color
    return b.add(np.stack([p[:, 0], y, -p[:, 1]], 1), np.tile([0.0, 1.0, 0.0], (len(p), 1)), tri, uv=u, color=col, mat=mat, ao=ao, **kw)


def rings_of(shape):
    for g in getattr(shape, "geoms", [shape]):
        if g.geom_type == "Polygon" and g.area > 1e-4:
            g = shapely.geometry.polygon.orient(g)
            yield from (np.asarray(r.coords)[:, :2] for r in (g.exterior, *g.interiors))


def edge(b, shape, height, y0, y1, out=True, step=3.0, **kw):
    """The upright rim of a shape between two heights over the ground, facing outwards or inwards."""
    for r in rings_of(shape):
        r = np.asarray(shapely.segmentize(shapely.LineString(r), step).coords)
        if not out:
            r = r[::-1]
        d = np.diff(r, axis=0)
        long = np.linalg.norm(d, axis=1)
        keep = long > 1e-4
        a, c, d = r[:-1][keep], r[1:][keep], d[keep] / long[keep, None]
        ha, hc = height(a[:, 0], a[:, 1]), height(c[:, 0], c[:, 1])
        n = len(a)
        pos = np.empty((n, 4, 3))
        for i, (q, h) in enumerate(((a, ha + y0), (c, hc + y0), (c, hc + y1), (a, ha + y1))):
            pos[:, i] = np.stack([q[:, 0], h, -q[:, 1]], 1)
        nrm = np.repeat(np.stack([d[:, 1], np.zeros(n), d[:, 0]], 1)[:, None], 4, 1)
        s = np.concatenate([[0], np.cumsum(long[keep])])
        uv = np.empty((n, 4, 2))
        for i, (u, v) in enumerate(((s[:-1], 0), (s[1:], 0), (s[1:], y1 - y0), (s[:-1], y1 - y0))):
            uv[:, i] = np.stack([np.mod(u, 1000), np.full(n, v)], 1)
        base = np.arange(n)[:, None] * 4
        tri = np.concatenate([base + [0, 1, 2], base + [0, 2, 3]], 1).reshape(-1, 3)
        b.add(pos.reshape(-1, 3), nrm.reshape(-1, 3), tri, uv=uv.reshape(-1, 2), **kw)
    return b


def bevel(b, ring, height, y1, y0, width, color, mat=MATTE, **kw):
    """The dark lip of a step: from the edge of the upper level down to the lower one, `width` metres beyond it."""
    r = np.asarray(ring, float)
    closed = np.allclose(r[0], r[-1])
    p = r[:-1] if closed else r
    if len(p) < 2:
        return b
    prev = np.roll(p, 1, 0) if closed else np.concatenate([p[:1] * 2 - p[1:2], p[:-1]])
    nxt = np.roll(p, -1, 0) if closed else np.concatenate([p[1:], p[-1:] * 2 - p[-2:-1]])
    t = nxt - prev
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    o = np.stack([t[:, 1], -t[:, 0]], 1)
    q = p + o * width
    n = len(p)
    h0, h1 = height(p[:, 0], p[:, 1]), height(q[:, 0], q[:, 1])
    pos = np.concatenate([np.stack([p[:, 0], h0 + y1, -p[:, 1]], 1), np.stack([q[:, 0], h1 + y0, -q[:, 1]], 1)])
    nrm = np.stack([o[:, 0] * 0.5, np.full(n, 0.85), -o[:, 1] * 0.5], 1)
    m = n if closed else n - 1
    i = np.arange(m)
    j = (i + 1) % n
    tri = np.concatenate([np.stack([i, i + n, j + n], 1), np.stack([i, j + n, j], 1)])
    return b.add(pos, np.concatenate([nrm, nrm]), tri, color=color, mat=mat, **kw)
