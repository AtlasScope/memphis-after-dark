"""Helpers shared by the riverfront models, on top of the common kit in models/arch.py.

Every building is drawn in its own axes: plan points are (u, v), u to the right along its front and v towards its back,
heights are metres above its own ground. The mesh of an area then takes it in with `place`, which turns and moves it.
"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import Polygon, box

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE.parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from mesh_format import *  # noqa: E402,F403
from mesh_format import MeshBuilder, lettering  # noqa: E402
from arch import *  # noqa: E402,F403
from arch import ccw, up  # noqa: E402

NAVD = 56.092  # NAVD88 height of the scene's zero


def sheet(b, shape, at, right, upward, front=0.0, back=None, side=None, uv=None, **kw):
    """A flat shape standing off a wall: `shape` in metres along right and upward, its face `front` metres out.

    back: where its edges start (metres out); side: colour of the edges or all their settings, the face's own if missing.
    uv: one pair for the whole face, or a function of its points, for patterns that must run another way.
    """
    import mapbox_earcut as earcut

    at, r, t = np.asarray(at, float), np.asarray(right, float), np.asarray(upward, float)
    r, t = r / np.linalg.norm(r), t / np.linalg.norm(t)
    out = np.cross(r, t)
    lay = lambda q, d: at + np.outer(q[:, 0], r) + np.outer(q[:, 1], t) + out * d
    for g in getattr(shape, "geoms", [shape]):
        if g.is_empty or g.area < 1e-6 or g.geom_type != "Polygon":
            continue
        g = shapely.geometry.polygon.orient(g)
        rings = [np.asarray(x.coords)[:-1] for x in [g.exterior, *g.interiors]]
        flat = np.concatenate(rings)
        k = earcut.triangulate_float64(flat, np.cumsum([len(x) for x in rings]).astype(np.uint32)).reshape(-1, 3)
        p, q, s = flat[k[:, 0]], flat[k[:, 1]], flat[k[:, 2]]
        cw = (q[:, 0] - p[:, 0]) * (s[:, 1] - p[:, 1]) - (q[:, 1] - p[:, 1]) * (s[:, 0] - p[:, 0]) < 0
        k = np.where(cw[:, None], k[:, ::-1], k)
        b.add(lay(flat, front), np.tile(out, (len(flat), 1)), k, uv=flat - flat.min(0) if uv is None else uv(flat) if callable(uv) else np.tile(uv, (len(flat), 1)), **kw)
        if back is None:
            continue
        edge = side if isinstance(side, dict) else dict(kw) if side is None else {k: v for k, v in kw.items() if k in ("mat", "ao")} | dict(color=side)
        for x in rings:
            for c, d in zip(x, np.roll(x, -1, 0)):
                e = np.array([c, d])
                n = (d - c)[1] * r - (d - c)[0] * t
                m = np.linalg.norm(n)
                if m > 1e-9:
                    b.add(np.concatenate([lay(e, back), lay(e[::-1], front)]), np.tile(n / m, (4, 1)), [(0, 1, 2), (0, 2, 3)], **edge)
    return b


def word(s, font, weight, x0, x1, y0, y1):
    """A word set to fill exactly the box x0..x1, y0..y1: letters as shapes.

    Outlines lose what is finer than a hundredth of their height; nobody sees it and it is five sixths of the triangles.
    """
    shapes, _ = lettering(s, font, weight, 1.0)
    whole = shapely.unary_union(shapes)
    a, c, d, e = whole.bounds
    move = lambda g: shapely.affinity.affine_transform(g, [(x1 - x0) / (d - a), 0, 0, (y1 - y0) / (e - c), x0 - a * (x1 - x0) / (d - a), y0 - c * (y1 - y0) / (e - c)])
    return [move(g).simplify((y1 - y0) * 0.01) for g in shapes]


def place(b, part, frame, y):
    """Takes a building drawn in its own axes into the mesh of its area. y: scene height of its ground above the mesh's."""
    b.merge(part, offset=(frame.c[0], y, -frame.c[1]), yaw=frame.heading)


def quad(b, p, uv=None, **kw):
    """One flat four-sided face through scene points, counter-clockwise from outside."""
    p = np.asarray(p, float)
    n = np.cross(p[1] - p[0], p[2] - p[0])
    m = np.linalg.norm(n)
    if m < 1e-9:
        n = np.cross(p[2] - p[0], p[3] - p[0])
        m = np.linalg.norm(n)
    if m < 1e-9:
        return
    tri = [(0, 1, 2), (0, 2, 3)][: len(p) - 2]
    b.add(p, np.tile(n / m, (len(p), 1)), tri, uv=uv, **kw)


def as_shape(ring_or_shape):
    return ring_or_shape if hasattr(ring_or_shape, "geom_type") else Polygon(ring_or_shape)


def floor(b, shape, y, **kw):
    """A level surface: `shape` in plan at height y, seen from above."""
    return sheet(b, as_shape(shape), (0, y, 0), (1, 0, 0), (0, 0, -1), **kw)


def under(b, shape, y, **kw):
    """A level underside: `shape` in plan at height y, seen from below."""
    return sheet(b, shapely.affinity.scale(as_shape(shape), 1, -1, origin=(0, 0)), (0, y, 0), (1, 0, 0), (0, 0, 1), **kw)


def ribbon(line, width, smooth=3):
    """A path of even width along a hand-drawn line, its corners rounded off."""
    p = np.asarray(line, float)
    for _ in range(smooth):
        p = np.concatenate([p[:1], np.stack([p[:-1] * 0.75 + p[1:] * 0.25, p[:-1] * 0.25 + p[1:] * 0.75], 1).reshape(-1, 2), p[-1:]])
    return shapely.LineString(p).simplify(0.06).buffer(width / 2, quad_segs=3, join_style="round")


def rounded(ring, smooth=2):
    """A closed outline with its corners cut round, for beds and pools."""
    p = np.asarray(ring, float)
    for _ in range(smooth):
        q = np.roll(p, -1, 0)
        p = np.stack([p * 0.75 + q * 0.25, p * 0.25 + q * 0.75], 1).reshape(-1, 2)
    return Polygon(p).simplify(0.06).buffer(0)


def rect(u0, v0, u1, v1):
    """Corners of an upright rectangle in plan, counter-clockwise."""
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def washed(hue, *strength):
    """uv of a painted part in the light of coloured lamps: hue 0 green to 1 blue, strength 1 is dazzling, 0.3 a glow."""
    return [(1536 + 256 * hue, 1024 * k) for k in strength]


def wash(b, start, hue, strength):
    """Turns everything drawn since `start` (a count of pieces, len(b.uv)) into such parts. Their colour by day stays."""
    for k in range(start, len(b.uv)):
        pos = b.p[k][:, :3]
        s = np.broadcast_to(strength(pos) if callable(strength) else strength, len(pos))
        b.c[k][:, 3] = MIRROR
        b.uv[k] = np.array(washed(hue, *s))


def logs(b, shape, at, right, front=0.0, base=-3.0, **kw):
    """Log siding with pale joints on an upright wall: a pattern of the MIRROR material, its courses counted from height `base`."""
    left = as_shape(shape).bounds[0]
    return sheet(b, as_shape(shape), at, right, (0, 1, 0), front, uv=lambda q: np.stack([q[:, 0] - left + 1802, q[:, 1] - base], 1), mat=MIRROR, **kw)


def load(name):
    return json.loads((HERE / name).read_text())


def face(b, p, q, y0, y1, **kw):
    """Wall between two plan points, given left to right as seen from outside."""
    b.wall((p[0], -p[1]), (q[0], -q[1]), y0, y1, **kw)
