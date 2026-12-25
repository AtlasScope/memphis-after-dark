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


def glass_hall(b, p, q, y0, y1, bars, level, color, mat=PAINT, **pattern):
    """A wall of glass between two plan points with one hall behind it: a single window with many bars, lit as one from nine
    in the morning to eleven at night. bars: spacing of the upright and the level ones. The seed makes all sides alike."""
    w, h = float(np.linalg.norm(np.subtract(q, p))), y1 - y0
    pattern = dict(blinds=0.0, recess=0.06, use=SHOP, seed=0.396) | pattern
    face(b, p, q, y0, y1, part=b.glazing(w, h, w - 0.06, h - 0.06, mull=bars, level=level, **pattern), cols=1, rows=1, color=color, mat=mat)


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


def flat_roof(b, ring, y, parapet=0.9, thick=0.35, color=(118, 116, 112), wall=(170, 166, 158), wall_mat=MATTE, coping=(196, 192, 184), out=0.06):
    """Roof deck, parapet and coping as in the shared kit, whose coping turns its faces inwards and shows a gap from above."""
    r = ccw(ring)
    inner = grow(r, -thick)
    b.prism(Polygon(inner), y - 0.01, y, color=color, mat=MATTE, ao=0.85)
    walls(b, r, y, y + parapet, color=wall, mat=wall_mat)
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        face(b, q, p, y, y + parapet, color=wall, mat=wall_mat, ao=0.8)
    return sweep(b, r, [(0.0, 0.0), (out, 0.0), (out, 0.12), (-thick - out, 0.12), (-thick - out, 0.0)], y + parapet, color=coping, mat=wall_mat)


def washed(hue, *strength):
    """uv of a painted part in the light of coloured lamps: hue 0 green to 1 blue, strength 1 is dazzling, 0.3 a glow."""
    return [(1537 + 255 * hue, 1024 * k) for k in strength]  # clear of the shader's threshold at 1536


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


def seam(along, down):
    """uv of a standing seam roof, a pattern of the MIRROR material. along: metres along the eave, to the right as seen from
    outside; down: metres from the ridge."""
    return along, 1800.0 + down


def log(b, pts, radius, sides=14, cut=((160, 124, 112), (204, 164, 134), (176, 138, 118)), caps=True, **kw):
    """A straight peeled log: grain and drying checks run along it, a pattern of the MIRROR material. In its cut ends, rosy
    or pale, the same pattern draws rings."""
    pts = np.asarray(pts, float)
    r = np.broadcast_to(np.asarray(radius, float), len(pts))
    t = (pts[-1] - pts[0]) / np.linalg.norm(pts[-1] - pts[0])
    s = np.cross((0, 1.0, 0) if abs(t[1]) < 0.9 else (0, 0, -1.0), t)
    s /= np.linalg.norm(s)
    a, n = np.linspace(0, 2 * np.pi, sides + 1), sides + 1
    o = np.outer(np.cos(a), s) + np.outer(np.sin(a), np.cross(t, s))
    ring = [p + o * k for p, k in zip(pts, r)]
    along = np.linalg.norm(pts - pts[0], axis=1) + 37.0 * (len(b.uv) % 23)  # no two logs alike
    tri = [q for k in range(len(pts) - 1) for j in range(sides) for q in ((k * n + j, k * n + j + 1, k * n + n + j + 1), (k * n + j, k * n + n + j + 1, k * n + n + j))]
    b.add(np.concatenate(ring), np.tile(o, (len(pts), 1)), tri, uv=np.stack([np.tile(1901 + a * r.max(), len(pts)), np.repeat(along, n)], 1), **{**kw, "mat": MIRROR})
    for end, way in ((0, -1), (-1, 1)) if caps else ():
        uv = np.stack([np.append(np.full(sides, 1901 + r[end]), 1901.0), np.full(n, along[end])], 1)
        b.add(np.concatenate([ring[end][:-1], pts[end][None]]), np.tile(t * way, (n, 1)), [(j, (j + 1) % sides, sides)[::way] for j in range(sides)], uv=uv, **{**kw, "color": cut[len(b.uv) % len(cut)], "mat": MIRROR})


def upright(b, start):
    """Lets the boards of everything drawn since `start` (a count of pieces, len(b.uv)) run the other way."""
    for k in range(start, len(b.uv)):
        b.uv[k] = b.uv[k][:, ::-1]


def load(name):
    return json.loads((HERE / name).read_text())


def face(b, p, q, y0, y1, **kw):
    """Wall between two plan points, given left to right as seen from outside."""
    b.wall((p[0], -p[1]), (q[0], -q[1]), y0, y1, **kw)
