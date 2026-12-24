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

# Colours, sRGB. Measured on photographs taken in the light named in the research notes, evened out to what paint and
# stone reflect; the renderer supplies light and shade.
WHITE = (226, 226, 222)
STUCCO = (205, 172, 142)
TAN = (168, 149, 122)


def sheet(b, shape, at, right, upward, front=0.0, back=None, side=None, uv=None, **kw):
    """A flat shape standing off a wall: `shape` in metres along right and upward, its face `front` metres out.

    back: where its edges start (metres out); side: colour of the edges, the face's own if missing.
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
        b.add(lay(flat, front), np.tile(out, (len(flat), 1)), k, uv=flat - flat.min(0) if uv is None else np.tile(uv, (len(flat), 1)), **kw)
        if back is None:
            continue
        edge = dict(kw) if side is None else {k: v for k, v in kw.items() if k in ("mat", "ao")} | dict(color=side)
        for x in rings:
            for c, d in zip(x, np.roll(x, -1, 0)):
                e = np.array([c, d])
                n = (d - c)[1] * r - (d - c)[0] * t
                m = np.linalg.norm(n)
                if m > 1e-9:
                    b.add(np.concatenate([lay(e, back), lay(e[::-1], front)]), np.tile(n / m, (4, 1)), [(0, 1, 2), (0, 2, 3)], **edge)
    return b


def word(s, font, weight, x0, x1, y0, y1, caps=None):
    """A word set to fill exactly the box x0..x1, y0..y1: letters as shapes. caps: height of its first letter."""
    shapes, _ = lettering(s, font, weight, 1.0)
    whole = shapely.unary_union(shapes)
    a, c, d, e = whole.bounds
    move = lambda g: shapely.affinity.affine_transform(g, [(x1 - x0) / (d - a), 0, 0, (y1 - y0) / (e - c), x0 - a * (x1 - x0) / (d - a), y0 - c * (y1 - y0) / (e - c)])
    return [move(g) for g in shapes]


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


def load(name):
    return json.loads((HERE / name).read_text())
