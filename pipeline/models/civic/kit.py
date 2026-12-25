"""What the buildings of this area share beyond models/arch.py.

Every building is drawn in its own axes: plan points are (u, v), u along its front (roughly east) and v towards the
north, heights are metres above its own ground level. `Group.put` then turns it, moves it to its place in the city and
adds it to one of the few meshes the area is published in.
"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE.parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from arch import *  # noqa: E402,F403
from arch import Frame, ccw, grow, up  # noqa: E402
from arch import lamp_post as post_with_globe  # noqa: E402
from mesh_format import *  # noqa: E402,F403
from mesh_format import MeshBuilder  # noqa: E402
from photo import reflectance  # noqa: E402

ZERO = 56.092  # NAVD88 height of the scene's zero, the river gauge
SITES = json.loads((HERE / "sites.json").read_text())
FOOT = -1.5  # walls start this far below the ground so that no gap shows on a slope

# Colours, sRGB, as photographs show the material in the sun; `Group.put` turns them into what it reflects (photo.py).
MARBLE = (236, 236, 231)
BLACK = (24, 25, 28)
GRAVEL = (172, 168, 160)
MEMBRANE = (222, 221, 216)
TAR = (96, 94, 92)


# These colours are factors of the shader or the light itself.
AS_GIVEN = GLASS, LAMP, WINDOW, PLANTING, MIRROR, POOL, SCREEN, TURF


def as_reflected(b):
    """Turns the colours of a building's walls and window frames from what a photograph shows into what they reflect."""
    for c, n in zip(b.c, b.n):
        own = ~np.isin(c[:, 3], AS_GIVEN)
        if own.any():
            c[own, :3] = reflectance(c[own, :3], n[own, 1])
    for i, p in enumerate(b.presets):
        frame = 255 * np.array([srgb(v) for v in p[8:11]])
        b.presets[i] = (*p[:8], *(float(np.float32(v)) for v in linear(reflectance(frame)[0])), *p[11:])
    return b


def srgb(v):
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


class Group:
    """A pair of meshes for neighbours: shapes seen from afar, and fine work that appears when one comes close."""

    def __init__(self, name, east, north, near=420.0):
        self.at, self.near = (east, 0.0, north), near
        self.main, self.fine = MeshBuilder(name), MeshBuilder(name + "-fine")
        self.places, self.plans, self.lamps = [], [], {}

    def put(self, key, m, f, places=None, extra=()):
        """Takes a building in. key: its entry in sites.json, with its place, turn and ground height.

        places: {entry in sites.json: (outline, top) or (outline, top, foot)} for all that can be pointed at, in the
        building's own axes. extra: more outlines that the general buildings must leave empty.
        """
        s = SITES[key]
        fr = Frame(*s["at"], s.get("turn", -18.0), (self.at[0], self.at[2]))
        y = s["base"] - ZERO
        for mesh, part in ((self.main, m), (self.fine, f)):
            if part is not None and part.count:
                mesh.merge(as_reflected(part), offset=(fr.c[0], y, -fr.c[1]), yaw=fr.heading)
        world = Frame(*s["at"], s.get("turn", -18.0))
        for part in (m, f):
            for p, h, tint, candela in getattr(part, "points", ()):
                e, n = world.ring(p)[0]
                self.lamps.setdefault((tint, candela), []).append([round(float(e), 2), round(y + h, 2), round(float(n), 2)])
        for k, (ring, top, *foot) in (places or {}).items():
            e = SITES[k]
            ring = world.ring(*[tuple(p) for p in ccw(ring)])
            self.plans.append(ring)
            self.places.append({"id": k, "name": e["name"], "detail": e["detail"], "basis": e.get("basis", "reconstructed"), "ring": ring, "base": y + (foot[0] if foot else 0.0), "top": y + top})
        for r in extra:
            self.plans.append(world.ring(*[tuple(p) for p in ccw(r)]))
        return self

    def meshes(self):
        out = [{"mesh": self.main, "at": self.at}]
        if self.fine.count:
            out.append({"mesh": self.fine, "at": self.at, "fine": True, "near": self.near})
        return out


def lamp(b, p, y, tint="ledWarm", candela=350):
    """Marks a lamp that is still seen as a point when its globe has shrunk below a pixel."""
    b.__dict__.setdefault("points", []).append((p, y, tint, candela))
    return b


def lamp_post(b, p, y, h=4.2, globe=0.24, **kw):
    """Post with an opal globe, marked as a lamp for the view from the air."""
    post_with_globe(b, p, y, h, globe, **kw)
    return lamp(b, p, y + h + globe)


def pair(name, ground=0.0):
    """Two empty builders for one building, main and fine, with the ground at the height of its base."""
    m, f = MeshBuilder(name), MeshBuilder(name + "-fine")
    m.ground = f.ground = ground
    return m, f


# Plans ---------------------------------------------------------------------------------------------------------------
def rect(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def side(ring, i):
    """Wall number i of a plan as its two ends, left to right seen from outside. Of a rect: south, east, north, west."""
    r = ccw(ring)
    return tuple(r[i]), tuple(r[(i + 1) % len(r)])


def axes(a, c):
    """Direction along a wall, the way out of it, and its length."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    n = float(np.linalg.norm(c - a))
    t = (c - a) / n
    return t, np.array([t[1], -t[0]]), n


# Walls ---------------------------------------------------------------------------------------------------------------
def wall(b, a, c, y0, y1, out=0.0, **kw):
    """Upright wall from a to c, left to right seen from outside, moved `out` metres towards the viewer."""
    t, o, _ = axes(a, c)
    a, c = np.asarray(a, float) + o * out, np.asarray(c, float) + o * out
    b.wall((a[0], -a[1]), (c[0], -c[1]), y0, y1, **kw)
    return b


def blk(b, u0, u1, v0, v1, y0, y1, skip="b", **kw):
    """A block between two heights. skip: faces nobody sees, letters of s e n w t b."""
    k = {"s": "+z", "n": "-z", "e": "+x", "w": "-x", "t": "+y", "b": "-y"}
    return b.box(((u0 + u1) / 2, (y0 + y1) / 2, -(v0 + v1) / 2), (u1 - u0, y1 - y0, v1 - v0), skip=[k[c] for c in skip], **kw)


def ribs(b, a, c, at, y0, y1, w, d, back=0.0, top=True, foot=False, free=None, **kw):
    """Upright members standing in front of a wall at the given distances from a: fins, piers, mullions.

    free: (lower, upper) heights between which their backs are drawn too, where they stand clear of the wall.
    """
    t, o, _ = axes(a, c)
    a = np.asarray(a, float)
    for s in at:
        m = a + t * s
        p = [m - t * w / 2 - o * back, m - t * w / 2 + o * d, m + t * w / 2 + o * d, m + t * w / 2 - o * back]
        for i in range(3):
            b.wall((p[i][0], -p[i][1]), (p[i + 1][0], -p[i + 1][1]), y0, y1, **kw)
        if free is not None:
            b.wall((p[3][0], -p[3][1]), (p[0][0], -p[0][1]), *free, **kw)
        if top:
            b.flat([up(q, y1) for q in p], [(0, 1, 2, 3)], **kw)
        if foot:
            b.flat([up(q, y0) for q in p], [(3, 2, 1, 0)], **(kw | {"ao": 0.5}))
    return b


def rails(b, a, c, ys, h, d, back=0.0, ends=True, under=True, free=False, **kw):
    """Level members in front of a wall from a to c, each with its foot at one of the heights ys: spandrels, belts.

    free: their backs are drawn too, for copings and hand rails that one can walk behind.
    """
    t, o, n = axes(a, c)
    a, c = np.asarray(a, float), np.asarray(c, float)
    for y in ys:
        p = [a - o * back, a + o * d, c + o * d, c - o * back]
        for i in (*(range(3) if ends else (1,)), *((3,) if free else ())):
            q, r = p[i], p[(i + 1) % 4]
            b.wall((q[0], -q[1]), (r[0], -r[1]), y, y + h, **kw)
        b.flat([up(q, y + h) for q in p], [(0, 1, 2, 3)], **kw)
        if under:
            b.flat([up(q, y) for q in p], [(3, 2, 1, 0)], **(kw | {"ao": 0.5}))
    return b


def lid(b, ring, y, holes=(), slabs=None, **kw):
    """A level surface without sides, facing up.

    slabs: (corner, size) puts the joints of the CONCRETE material round slabs of this size, one of which starts there.
    """
    import mapbox_earcut as earcut

    g = ring if hasattr(ring, "geom_type") else Polygon(ccw(ring), [ccw(h) for h in holes])
    for q in getattr(g, "geoms", [g]):
        if q.is_empty or q.geom_type != "Polygon":
            continue
        q = shapely.geometry.polygon.orient(q)
        rings = [np.asarray(r.coords)[:-1] for r in [q.exterior, *q.interiors]]
        flat = np.concatenate(rings)
        t = earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        p, s, r = flat[t[:, 0]], flat[t[:, 1]], flat[t[:, 2]]
        cw = (s[:, 0] - p[:, 0]) * (r[:, 1] - p[:, 1]) - (s[:, 1] - p[:, 1]) * (r[:, 0] - p[:, 0]) < 0
        t = np.where(cw[:, None], t[:, ::-1], t)
        h = np.array([y(*q) for q in flat]) if callable(y) else np.full(len(flat), float(y))
        b.add(np.stack([flat[:, 0], h, -flat[:, 1]], 1), np.tile([0, 1.0, 0], (len(flat), 1)), t, uv=flat - flat.min(0) if slabs is None else (flat - slabs[0]) / slabs[1] * (3.6, 2.4), **kw)
    return b


def slope(b, pts, thick=0.16, **kw):
    """A roof plane with edges and an underside, for eaves one can look under. pts: (u, v, y), counter-clockwise from above."""
    n = len(pts)
    v = [up((p[0], p[1]), p[2] - d) for d in (0.0, thick) for p in pts]
    return b.flat(v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1)), *((n + i, n + (i + 1) % n, (i + 1) % n, i) for i in range(n))], **kw)


def soffit(b, ring, y, holes=(), **kw):
    """A level surface facing down: the ceiling of an arcade or the underside of an overhang."""
    n = len(b.i)
    lid(b, ring, y, holes, **({"ao": 0.45} | kw))
    for k in range(n, len(b.i)):
        b.i[k] = b.i[k][:, ::-1]
        b.n[k] = -b.n[k]
    return b


def roof(b, ring, y, parapet=0.8, thick=0.35, color=GRAVEL, wall_color=MARBLE, mat=MATTE, coping=None, holes=(), ao=0.92, roof_mat=MATTE):
    """Flat roof inside a parapet whose outer face continues the wall below, which must itself reach y + parapet."""
    r = ccw(ring)
    inner = grow(r, -thick)
    lid(b, inner, y, holes, color=color, mat=roof_mat, ao=ao)
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        b.wall((q[0], -q[1]), (p[0], -p[1]), y, y + parapet, color=wall_color, mat=mat, ao=0.8)
    cap(b, r, y + parapet, thick, color=coping or wall_color, mat=mat)
    return b


def course(b, line, profile, y=0.0, ends=(False, False), **kw):
    """A moulding along an open line of walls, left to right seen from outside, mitred where the line turns.

    profile: [(metres out, metres up)...] from its lower edge to its upper edge, as for arch.sweep.
    ends: whether the cut faces at the start and at the end of the line are drawn, for mouldings that stop in the open.
    """
    r = np.asarray(line, float)
    e = np.diff(r, axis=0)
    n = np.stack([e[:, 1], -e[:, 0]], 1) / np.linalg.norm(e, axis=1, keepdims=True)
    p, q = np.concatenate([n[:1], n]), np.concatenate([n, n[-1:]])
    k = np.maximum(1 + np.sum(p * q, 1, keepdims=True), 0.25)
    for (o0, h0), (o1, h1) in zip(profile, profile[1:]):
        r0, r1 = r + (p + q) * o0 / k, r + (p + q) * o1 / k
        for i in range(len(r) - 1):
            b.flat([up(r0[i], y + h0), up(r0[i + 1], y + h0), up(r1[i + 1], y + h1), up(r1[i], y + h1)], [(0, 1, 2, 3)], **kw)
    low = min(o for o, _ in profile)
    cut = Polygon([(low, y + profile[0][1]), *[(o, y + h) for o, h in profile], (low, y + profile[-1][1])]).buffer(0)
    for wanted, k, s in ((ends[0], 0, -1), (ends[1], -1, 1)):
        if wanted:
            o = n[k]
            sheet(b, cut if s < 0 else shapely.affinity.scale(cut, -1, 1, origin=(0, 0)), up(r[k], 0.0), (-s * o[0], 0, s * o[1]), (0, 1, 0), **kw)
    return b


def skirt(b, line, y0, y1, out=0.0, **kw):
    """Plain wall standing `out` metres before a line of walls, closed at its corners: plinths and thick lower walls."""
    return course(b, line, [(out, y0), (out, y1)], **kw)


def cap(b, ring, y, thick, **kw):
    """The level top of a wall that follows a plan."""
    r = ccw(ring)
    inner = grow(r, -thick)
    for i in range(len(r)):
        j = (i + 1) % len(r)
        b.flat([up(r[i], y), up(r[j], y), up(inner[j], y), up(inner[i], y)], [(0, 1, 2, 3)], **kw)
    return b


def sheet(b, shape, at, right, upward, front=0.0, back=None, side=None, **kw):
    """A flat shape standing off a wall: `shape` in metres along right and upward, its face `front` metres out.

    back: where its edges start, in metres out from the wall; side: colour of the edges, the face's own if missing.
    """
    import mapbox_earcut as earcut

    at, r, t = np.asarray(at, float), np.asarray(right, float), np.asarray(upward, float)
    r, t = r / np.linalg.norm(r), t / np.linalg.norm(t)
    out = np.cross(r, t)
    lay = lambda q, d: at + np.outer(q[:, 0], r) + np.outer(q[:, 1], t) + out * d
    for g in getattr(shape, "geoms", [shape]):
        if g.is_empty or g.geom_type != "Polygon" or g.area < 1e-6:
            continue
        g = shapely.geometry.polygon.orient(g)
        rings = [np.asarray(x.coords)[:-1] for x in [g.exterior, *g.interiors]]
        flat = np.concatenate(rings)
        k = earcut.triangulate_float64(flat, np.cumsum([len(x) for x in rings]).astype(np.uint32)).reshape(-1, 3)
        p, q, s = flat[k[:, 0]], flat[k[:, 1]], flat[k[:, 2]]
        cw = (q[:, 0] - p[:, 0]) * (s[:, 1] - p[:, 1]) - (q[:, 1] - p[:, 1]) * (s[:, 0] - p[:, 0]) < 0
        k = np.where(cw[:, None], k[:, ::-1], k)
        b.add(lay(flat, front), np.tile(out, (len(flat), 1)), k, uv=flat - flat.min(0), **kw)
        if back is None:
            continue
        edge = {k: v for k, v in kw.items() if k in ("mat", "ao", "color")} | ({} if side is None else {"color": side})
        for x in rings:
            for c, d in zip(x, np.roll(x, -1, 0)):
                e = np.array([c, d])
                n = (d - c)[1] * r - (d - c)[0] * t
                size = np.linalg.norm(n)
                if size > 1e-9:
                    b.add(np.concatenate([lay(e, back), lay(e[::-1], front)]), np.tile(n / size, (4, 1)), [(0, 1, 2), (0, 2, 3)], **edge)
    return b


def behind(b, a, c, shape, thick, low=None, **kw):
    """The back of a wall that `sheet` or `pierced` drew from a to c with this outline: gables standing above a roof.

    thick: how far behind the face it lies; low: only what is higher than this.
    """
    t, o, n = axes(a, c)
    q = shape if low is None else shape.intersection(box(-1e3, low, 1e3, 1e3))
    p = np.asarray(c, float) - o * thick
    return sheet(b, shapely.affinity.scale(q, -1, 1, origin=(n / 2, 0)), up(p, 0.0), (-t[0], 0, t[1]), (0, 1, 0), **kw)


def on_wall(a, c, s, y, out=0.0):
    """Where to put a sign: a point s metres along a wall at height y, and the direction the letters run."""
    t, o, _ = axes(a, c)
    p = np.asarray(a, float) + t * s + o * out
    return (float(p[0]), float(y), -float(p[1])), (float(t[0]), 0.0, -float(t[1]))


def disc(b, at, right, r, front, back=0.0, sides=20, r0=0.0, **kw):
    """Round plate or ring on a wall."""
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    g = Polygon(np.stack([np.cos(a), np.sin(a)], 1) * r, [np.stack([np.cos(a), np.sin(a)], 1) * r0] if r0 else [])
    return sheet(b, g, at, right, (0, 1, 0), front, back, **kw)


def grid(a, b, n):
    """n + 1 evenly spaced numbers."""
    return [a + (b - a) * k / n for k in range(n + 1)]


def flood(y0, y1, level, top=0.15):
    """Light of floodlights standing at the foot of a wall: strongest a little above them, fading upwards. kcd/m2."""
    def f(p):
        t = np.clip((p[:, 1] - y0) / (y1 - y0), 0, 1)
        return level * (top + (1 - top) * (1 - t) ** 1.6)
    return f


def mirrored(b, start, u=None, v=None):
    """Repeats everything added since `start` (a value of len(b.p)) mirrored about a line u or v of the plan."""
    axis, value = (0, u) if u is not None else (2, -v)
    first = sum(len(p) for p in b.p[:start])
    for k in range(start, len(b.p)):
        p, n = b.p[k].copy(), b.n[k].copy()
        p[:, axis] = 2 * value - p[:, axis]
        n[:, axis] *= -1
        tri = b.i[k][:, ::-1] - first + b.count
        count = len(p)
        first += count
        b.p.append(p); b.n.append(n); b.c.append(b.c[k]); b.g.append(b.g[k]); b.uv.append(b.uv[k]); b.i.append(tri)
        b.count += count
    return b
