"""What the buildings of this area share beyond models/arch.py: sheets, smooth fronts, flat signs, cranes and lamps."""
import json
import sys
import zlib
from pathlib import Path

import numpy as np
import shapely

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE.parent, HERE):  # this folder first: the other areas have modules of the same names
    if str(p) in sys.path:
        sys.path.remove(str(p))
    sys.path.insert(0, str(p))

import arch  # noqa: E402
import common  # noqa: E402
import mesh_format  # noqa: E402
from arch import Frame, ccw, grow, up  # noqa: E402
from mesh_format import BRICK, CLADDING, CONCRETE, CORRUGATED, GLASS, LAMP, LATTICE, MATTE, PAINT, STONE, WITH_LAMPS, WOOD, MeshBuilder, lettering  # noqa: E402

PLANS = json.loads((HERE / "plans.json").read_text())

# Colours read from photographs of 2021 to 2025, sRGB. Glass is given darker than it looks: the sky comes on top.
PRECAST = (214, 187, 166)  # St. Jude's pink precast in the older buildings
PALE = (206, 188, 178)  # the two towers of 2025
CREAM = (224, 206, 191)  # the hospital of 1991
RED = (168, 34, 40)  # canopies, letters, lanterns, window frames
TEAL = (24, 74, 84)
ROOF = (222, 220, 214)  # white membrane, weathered
TAN = (196, 168, 142)


def level(navd):
    """Scene height of a survey height (NAVD88): the river gauge's zero is the scene's zero."""
    return navd - 56.092


class Sheet:
    """Everything drawn into one pair of meshes: the shapes seen from afar and the fine work seen from near."""

    def __init__(self, name, east, north):
        self.origin = (east, north)
        self.main, self.fine = MeshBuilder(name), MeshBuilder(name + "-fine")
        self.places, self.plans, self.lamps = [], [], {}

    def frame(self, east, north, turn):
        return Frame(east, north, turn, self.origin)

    def local(self, ring):
        """World east and north to this sheet's plan coordinates."""
        return [(float(e) - self.origin[0], float(n) - self.origin[1]) for e, n in ring]

    def on(self, ground):
        """Tells both meshes where the ground is, for street light on the walls."""
        self.main.ground = self.fine.ground = ground
        return self.main, self.fine

    def place(self, id, name, detail, ring, base, top, basis="reconstructed", also=()):
        """Names a building and takes its generic stand-in out of the city. also: more plans to clear."""
        o = self.origin
        world = [(e + o[0], n + o[1]) for e, n in ccw(ring)]
        self.places.append({"id": id, "name": name, "detail": detail, "basis": basis, "ring": world, "base": base, "top": top})
        self.plans.append(world)
        keep(shapely.Polygon(world))
        for r in also:
            self.clear(r)

    def lamp(self, tint, candela, p):
        """A lamp seen as a point of light from miles away. p: its place in this sheet as (x, y, z); tint: see src/render/Lights.ts."""
        self.lamps.setdefault((tint, candela), []).append([round(float(p[0]) + self.origin[0], 2), round(float(p[1]), 2), round(self.origin[1] - float(p[2]), 2)])

    def clear(self, ring):
        self.plans.append([(e + self.origin[0], n + self.origin[1]) for e, n in ccw(ring)])


def daylight_off(b, share=0.8, keep=0.8, paint=0.92):
    """Turns the colours of photographs into the colours of the things themselves.

    The walls in this package were read from pictures taken in full sun, so they hold the sun's strength and the camera's
    contrast, and the renderer adds both again. share: what stays of the brightness; keep: what stays of the saturation
    (paint: the same for painted signs and metal, which are bright by intent). Lamps, glass, bare metal, plants and water
    were set by other means and stay.
    """
    worn = (MATTE, BRICK, STONE, CONCRETE, CORRUGATED, LATTICE, CLADDING, WOOD)
    to_linear = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    to_srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - 0.055)

    def calm(c, k):
        grey = (c @ np.array([0.2126, 0.7152, 0.0722]))[:, None]
        return (grey + (c - grey) * k) * share

    for a in b.c:
        k = np.where(np.isin(a[:, 3], worn), keep, np.where(a[:, 3] == PAINT, paint, 0.0))
        i = k > 0
        if i.any():
            a[i, :3] = np.round(255 * to_srgb(calm(to_linear(a[i, :3] / 255.0), k[i, None]))).astype(a.dtype)
    for i, q in enumerate(b.presets):  # window frames, held in linear light
        b.presets[i] = (*q[:8], *(float(v) for v in calm(np.array([q[8:11]], float), keep)[0]), *q[11:])
    return b


# Plans ---------------------------------------------------------------------------------------------------------------
def smooth(points, step=3.0, closed=False):
    """A soft line through the given points (centripetal Catmull-Rom), cut into pieces about `step` metres long."""
    p = np.asarray(points, float)
    if closed:
        p = np.concatenate([p[-1:], p, p[:2]])
    else:
        p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t = np.concatenate([[0], np.cumsum(np.sqrt(np.hypot(*(np.diff([a, b, c, d], axis=0).T))))])
        n = max(1, int(round(np.hypot(*(c - b)) / step)))
        for s in np.linspace(t[1], t[2], n, endpoint=False):
            f = lambda x, y, i, j: x * (t[j] - s) / (t[j] - t[i]) + y * (s - t[i]) / (t[j] - t[i])
            ab, bc, cd = f(a, b, 0, 1), f(b, c, 1, 2), f(c, d, 2, 3)
            out.append(f(f(ab, bc, 0, 2), f(bc, cd, 1, 3), 1, 2))
    if not closed:
        out.append(p[-2])
    return [(float(x), float(y)) for x, y in out]


def arc(center, r, a0, a1, step=1.6, ry=None):
    """Points on a circle or an upright ellipse from angle a0 to a1 (degrees, counter-clockwise from +u)."""
    n = max(2, int(round(abs(np.radians(a1 - a0)) * r / step)))
    a = np.radians(np.linspace(a0, a1, n + 1))
    return [(center[0] + r * np.cos(k), center[1] + (ry or r) * np.sin(k)) for k in a]


def rounded(ring, corners, step=1.5):
    """Rounds chosen corners of a counter-clockwise plan. corners: {number of the corner: radius}."""
    r = np.asarray(ring, float)
    out = []
    for i, p in enumerate(r):
        if i not in corners:
            out.append(tuple(p))
            continue
        a, b = r[i - 1] - p, r[(i + 1) % len(r)] - p
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        rad = corners[i]
        half = np.arccos(np.clip(a @ b, -1, 1)) / 2
        cut = rad / np.tan(half)
        c = p + (a + b) / np.linalg.norm(a + b) * rad / np.sin(half)
        q0, q1 = p + a * cut - c, p + b * cut - c
        t0 = np.arctan2(q0[1], q0[0])
        turn = (np.arctan2(q1[1], q1[0]) - t0 + np.pi) % (2 * np.pi) - np.pi
        n = max(2, int(round(abs(turn) * rad / step)))
        out += [(float(c[0] + rad * np.cos(t0 + turn * k / n)), float(c[1] + rad * np.sin(t0 + turn * k / n))) for k in range(n + 1)]
    return out


def along(line, s):
    """Point and direction at s metres along an open line."""
    p = np.asarray(line, float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    i = int(np.clip(np.searchsorted(d, s, side="right") - 1, 0, len(p) - 2))
    t = (p[i + 1] - p[i]) / (d[i + 1] - d[i])
    return p[i] + t * (s - d[i]), t


def length(line):
    return float(np.hypot(*np.diff(np.asarray(line, float), axis=0).T).sum())


def out_of(t):
    """The way out of a wall that runs along t, left to right seen from outside."""
    return np.array([t[1], -t[0]])


# Walls ---------------------------------------------------------------------------------------------------------------
def front(b, line, y0, y1, part=0, **kw):
    """Walls along an open line, left to right seen from outside; whole bays on every piece."""
    p = np.asarray(line, float)
    for a, c in zip(p, p[1:]):
        b.wall((a[0], -a[1]), (c[0], -c[1]), y0, y1, part=part, **kw)
    return b


def ledge(b, line, y0, y1, out, back=0.0, rear=False, **kw):
    """A band standing out of an open front: its face, the shadow side below and the shelf above. rear: its back is seen too, as on a parapet."""
    p = np.asarray(line, float)
    e = np.gradient(p, axis=0)
    n = np.stack([e[:, 1], -e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9)
    q, r = p + n * out, p - n * back
    for i in range(len(p) - 1):
        b.wall((q[i][0], -q[i][1]), (q[i + 1][0], -q[i + 1][1]), y0, y1, **kw)
        b.flat([up(r[i], y0), up(r[i + 1], y0), up(q[i + 1], y0), up(q[i], y0)], [(0, 1, 2, 3)], **(kw | {"ao": 0.55}))
        b.flat([up(q[i], y1), up(q[i + 1], y1), up(r[i + 1], y1), up(r[i], y1)], [(0, 1, 2, 3)], **kw)
        if rear:
            b.wall((r[i + 1][0], -r[i + 1][1]), (r[i][0], -r[i][1]), y0, y1, **(kw | {"ao": 0.8}))
    for i, k in ((0, -1), (len(p) - 1, 1)):
        v = [up(r[i], y0), up(q[i], y0), up(q[i], y1), up(r[i], y1)]
        b.flat(v if k < 0 else v[::-1], [(0, 1, 2, 3)], **kw)
    return b


def post(b, a, c, y0, y1, out, back=0.0, rear=False, **kw):
    """Upright member between two points of a wall line: a pier whose face stands `out` metres in front. rear: it stands free."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    n = out_of((c - a) / np.linalg.norm(c - a))
    p = [a - n * back, a + n * out, c + n * out, c - n * back]
    for i in range(4 if rear else 3):
        q = p[(i + 1) % 4]
        b.wall((p[i][0], -p[i][1]), (q[0], -q[1]), y0, y1, **kw)
    return b.flat([up(q, y1) for q in p], [(0, 1, 2, 3)], **kw)


def lid(b, ring, y, holes=(), **kw):
    """A level roof without sides. holes: plans to leave open; they may touch or cut the edge."""
    import mapbox_earcut as earcut

    g = shapely.Polygon(ccw(ring)).buffer(0)
    for h in holes:
        g = g.difference(shapely.Polygon(ccw(h)).buffer(0))
    for part in getattr(g, "geoms", [g]):
        if part.is_empty or part.area < 1e-3:
            continue
        part = shapely.geometry.polygon.orient(part)
        rings = [np.asarray(r.coords)[:-1] for r in [part.exterior, *part.interiors]]
        flat = np.concatenate(rings)
        t = earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        a, c, d = flat[t[:, 0]], flat[t[:, 1]], flat[t[:, 2]]
        cw = (c[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (c[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0]) < 0
        t = np.where(cw[:, None], t[:, ::-1], t)
        b.add(np.stack([flat[:, 0], np.full(len(flat), float(y)), -flat[:, 1]], 1), np.tile([0, 1.0, 0], (len(flat), 1)), t, uv=flat - flat.min(0), **kw)
    return b


def roof(b, ring, y, parapet=0.8, thick=0.3, color=ROOF, wall=PRECAST, cap=None, mat=CONCRETE, holes=()):
    """Flat roof inside a parapet whose outer face continues the wall below, which must reach y + parapet."""
    r = ccw(ring)
    inner = grow(r, -thick)
    lid(b, inner, y, holes, color=color, ao=0.92)
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        b.wall((q[0], -q[1]), (p[0], -p[1]), y, y + parapet, color=wall, mat=mat, ao=0.8)
    top = y + parapet
    for i in range(len(r)):
        j = (i + 1) % len(r)
        b.flat([up(r[i], top), up(r[j], top), up(inner[j], top), up(inner[i], top)], [(0, 1, 2, 3)], color=cap or wall, mat=mat)
    return b


class Face:
    """One straight front of a building, so that windows and mouldings can be set out along it.

    side: the way it looks in the frame ('s', 'e', 'n', 'w'); line: its distance from the frame's axis. Places on it are
    given as metres along the frame's axis (u for south and north, v for east and west), whatever way the front looks.
    skin: colour and material of the wall, for the corners beside round-headed windows.
    """

    def __init__(self, F, side, line, skin=None):
        self.F, self.side, self.line, self.skin = F, side, line, skin or {}
        self.sign = 1 if side in "se" else -1
        self.out = {"s": -1, "n": 1, "e": 1, "w": -1}[side]
        d = F.u if side in "sn" else F.v
        self.right = (d[0] * self.sign, 0, -d[1] * self.sign)

    def plan(self, s, out=0.0):
        k = self.line + self.out * out
        return self.F(s, k) if self.side in "sn" else self.F(k, s)

    def at(self, s, y, out=0.0):
        return up(self.plan(s, out), y)

    def span(self, s0, s1, out=0.0):
        """Both ends, the left one (seen from outside) first."""
        p = [self.plan(s0, out), self.plan(s1, out)]
        return p if (s1 - s0) * self.sign > 0 else p[::-1]

    def wall(self, b, s0, s1, y0, y1, part=0, **kw):
        return front(b, self.span(s0, s1), y0, y1, part=part, **kw)

    def pier(self, b, s0, s1, y0, y1, out, back=0.0, **kw):
        return post(b, *self.span(s0, s1), y0, y1, out, back, **kw)

    def ledge(self, b, s0, s1, y0, y1, out, **kw):
        return ledge(b, self.span(s0, s1), y0, y1, out, **kw)


def hood(b, face, s, y, w, h, kind="arch", band=0.22, out=0.14, sill=True, **kw):
    """Moulding round the head of a window whose sill lies at height y: an arch with short legs, a lintel or a small gable."""
    r, c = w / 2, shapely.Point(0, h - w / 2)
    if kind == "arch":
        g = c.buffer(r + band, quad_segs=5).union(shapely.box(-r - band, h - r - 0.5, r + band, h - r))
        g = g.intersection(shapely.box(-w, h - r - 0.5, w, h + 1)).difference(c.buffer(r, quad_segs=5).union(shapely.box(-r, 0, r, h - r)))
        g = g.union(shapely.box(-0.13, h, 0.13, h + band + 0.14))
    elif kind == "flat":
        g = shapely.box(-r - band, h, r + band, h + band * 1.5).union(shapely.box(-r - band * 1.7, h + band * 1.2, r + band * 1.7, h + band * 1.9))
    else:
        g = shapely.Polygon([(-r - band * 1.6, h + band), (r + band * 1.6, h + band), (0, h + band + w * 0.42)]).union(shapely.box(-r - band, h, r + band, h + band))
    side = kw.pop("side", None) or kw.get("color")
    plate(b, g, face.at(s, y), face.right, depth=out, side=side, **kw)
    if sill:
        plate(b, shapely.box(-r - 0.16, -0.18, r + 0.16, 0.0), face.at(s, y), face.right, depth=out, side=side, **kw)
    return b


def drawn_in(b, ring, steps, cap=None, **kw):
    """Curved roof: the plan drawn in by growing amounts. steps: [(inset, height)...] from the eaves up; cap: the flat top."""
    r = ccw(ring)
    rows = [(grow(r, -d) if d else r, y) for d, y in steps]
    for (p, y0), (q, y1) in zip(rows, rows[1:]):
        for i in range(len(r)):
            j = (i + 1) % len(r)
            b.flat([up(p[i], y0), up(p[j], y0), up(q[j], y1), up(q[i], y1)], [(0, 1, 2, 3)], **kw)
    if cap is not None:
        lid(b, rows[-1][0], rows[-1][1], **cap)
    return b


def brackets(f, face, s0, s1, y, n, h=0.6, out=0.5, w=0.16, pair=0.0, **kw):
    """Scroll brackets below a cornice, reduced to a deep head and a slim foot. pair: distance of two that stand together."""
    for k in range(n):
        s = s0 + (s1 - s0) * k / max(1, n - 1)
        for d in ((-pair / 2, pair / 2) if pair else (0.0,)):
            face.pier(f, s + d - w / 2, s + d + w / 2, y - h * 0.45, y, out, **kw)
            face.pier(f, s + d - w * 0.36, s + d + w * 0.36, y - h, y - h * 0.45, out * 0.45, **kw)


def cresting(f, line, y, h=0.5, step=0.3, **kw):
    """Cast-iron cresting along a roof edge: a rail, spikes and a point on every second one."""
    p = np.asarray(line, float)
    for a, c in zip(p, p[1:]):
        n = max(1, int(round(np.hypot(*(c - a)) / step)))
        for t in (0.04, h * 0.55):
            f.beam(up(a, y + t), up(c, y + t), 0.05, 0.04, **kw)
        for k in range(n + 1):
            q = a + (c - a) * k / n
            top = h if k % 2 == 0 else h * 0.75
            f.beam(up(q, y), up(q, y + top), 0.035, 0.035, up=(1, 0, 0), caps=False, **kw)
            if k % 2 == 0:
                f.box(up(q, y + h * 0.8), (0.12, 0.12, 0.12), yaw=0.8, **kw)


def turned(b, profile, center=(0, 0, 0), sides=24, **kw):
    """Solid of revolution that is smooth along its profile too: domes and balls without rings of light."""
    p = np.asarray(profile, float)
    d = np.gradient(p, axis=0)
    n = np.stack([d[:, 1], -d[:, 0]], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    for i, up_ in ((0, -1.0), (len(p) - 1, 1.0)):
        if p[i, 0] < 1e-6:
            n[i] = (0.0, up_)
    a = np.linspace(0, 2 * np.pi, sides + 1)
    c, s = np.cos(a), np.sin(a)
    at = np.concatenate([np.stack([r * c, np.full_like(c, y), r * s], 1) for r, y in p]) + np.asarray(center, float)
    out = np.concatenate([np.stack([r * c, np.full_like(c, y), r * s], 1) for r, y in n])
    m, tri = sides + 1, []
    for k in range(len(p) - 1):
        for j in range(sides):
            q = k * m + j
            tri += [t for t, r in (((q, q + m + 1, q + 1), p[k, 0]), ((q, q + m, q + m + 1), p[k + 1, 0])) if r > 1e-6]
    uv = np.concatenate([np.stack([a * max(p[:, 0].max(), 1e-3), np.full_like(a, y)], 1) for _, y in p])
    return b.add(at, out, tri, uv=uv, **kw)


def ball(b, center, r, sides=18, **kw):
    a = np.linspace(-np.pi / 2, np.pi / 2, sides // 2 + 2)
    return turned(b, [(max(r * float(np.cos(t)), 0.0) if abs(t) < 1.57 else 0.0, r * float(np.sin(t))) for t in a], center, sides, **kw)


# Signs ---------------------------------------------------------------------------------------------------------------
def plate(b, shape, at, right, upward=(0, 1, 0), depth=0.08, side=None, **kw):
    """Any flat shape (shapely, metres) as a solid sign on a wall, set up like MeshBuilder.text."""
    import mapbox_earcut as earcut

    at, right, upward = (np.asarray(v, float) for v in (at, right, upward))
    right, upward = right / np.linalg.norm(right), upward / np.linalg.norm(upward)
    out = np.cross(right, upward)
    place = lambda q, d: at + np.outer(q[:, 0], right) + np.outer(q[:, 1], upward) + out * d
    for g in getattr(shape, "geoms", [shape]):
        g = shapely.geometry.polygon.orient(g)
        rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
        flat = np.concatenate(rings)
        t = earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        a, c, d = flat[t[:, 0]], flat[t[:, 1]], flat[t[:, 2]]
        cw = (c[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (c[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0]) < 0
        t = np.where(cw[:, None], t[:, ::-1], t)
        b.add(place(flat, depth), np.tile(out, (len(flat), 1)), t, uv=flat - flat.min(0), **kw)
        if side is not None and depth > 0:
            for r in rings:
                for p, q in zip(r, np.roll(r, -1, 0)):
                    e = np.array([p, q])
                    m = (q - p)[1] * right - (q - p)[0] * upward
                    b.add(np.concatenate([place(e, 0.0), place(e[::-1], depth)]), np.tile(m / max(np.linalg.norm(m), 1e-9), (4, 1)), [(0, 1, 2), (0, 2, 3)], color=side)
    return b


def rocky(b, color):
    """Turns all stone of this colour drawn so far into split-faced block with courses about eight inches high, see solid.frag.glsl.

    A wall that goes on where another ends takes up its stones, so that a bend made of short pieces shows no pattern.
    """
    ends, run = {}, 0.0
    for p, n, c, uv in zip(b.p, b.n, b.c, b.uv):
        if c[0, 3] != STONE or not np.allclose(c[:, :3], color) or uv.max() >= 1000:
            continue
        first, last = (tuple(np.round(p[k, :3], 2)) for k in (uv[:, 0].argmin(), uv[:, 0].argmax()))
        upright = abs(n[0, 1]) < 0.5
        start = ends.get(first, run) if upright else run
        if start + uv[:, 0].max() > 900:
            start = 0.0
        if upright:
            run = ends[last] = start + float(uv[:, 0].max())
        uv[:, 0] += 1024.0 + start


def child(size=1.0):
    """The hospital's sign: a kneeling child in profile, hands folded, on the curve of the earth.

    Outline read off photographs of the sign on the ALSAC Tower and squared up; the ground is y = 0, the head ends at y = 1."""
    px = [(127, 173), (120, 176), (116, 183), (113, 193), (111, 205), (111, 232), (113, 238), (111, 246), (109, 258), (107, 275), (107, 316), (142, 306), (143, 292), (147, 288), (151, 279), (153, 271), (150, 269), (146, 271), (141, 278), (137, 284), (133, 277), (131, 266), (129, 255), (129, 249), (133, 243), (136, 236), (137, 228), (139, 219), (142, 211), (143, 203), (142, 193), (139, 185), (135, 178), (131, 174)]
    sleeve = [(115, 290), (117, 281), (121, 275), (126, 271), (126.5, 273), (122, 277), (118.5, 283), (117, 290)]
    square = lambda q: [((x - 125) * 1.3 / 137, (310 - (y + 0.23 * (x - 125))) / 137) for x, y in q]
    t = np.linspace(-1, 1, 15)
    top = [(0.04 + 0.47 * k, 0.012 - 0.17 * k * k) for k in t]
    low = [(x, y - 0.034 * (1 - 0.75 * abs(k))) for (x, y), k in zip(top, t)]
    body = shapely.Polygon(square(px)).buffer(0).difference(shapely.Polygon(square(sleeve)))
    g = body.union(shapely.Polygon([*top, *low[::-1]]).buffer(0))
    return shapely.affinity.scale(g, size, size, origin=(0, 0))


def heart(size=1.0):
    t = np.linspace(0, 2 * np.pi, 26, endpoint=False)
    x, y = 16 * np.sin(t) ** 3, 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    return shapely.Polygon(np.stack([x, y], 1) / 29 * size).buffer(0)


def bent_text(b, s, line, start, y, cap, font="open-sans", weight=700, spacing=0.0, depth=0.1, side=None, off=0.0, **kw):
    """Lettering that follows a curved front: every letter stands square to the wall behind it."""
    x = start
    for ch in s:
        shapes, width = lettering(ch, font, weight, cap)
        p, t = along(line, x + width / 2)
        if ch != " ":
            q = p + out_of(t) * off
            b.text(ch, up(q, y), right=(t[0], 0, -t[1]), cap=cap, font=font, weight=weight, depth=depth, side=side, curve=3, **kw)
        x += (width if ch != " " else cap * 0.32) + spacing
    return x


def text_length(s, cap, font="open-sans", weight=700, spacing=0.0):
    return sum((lettering(ch, font, weight, cap)[1] if ch != " " else cap * 0.32) + spacing for ch in s) - spacing


# Ground --------------------------------------------------------------------------------------------------------------
class Terrain:
    """Scene heights of the ground from the one-metre lidar model, or the four-metre one outside downtown."""

    def __init__(self, name="r0_1m"):
        import rasterio

        self.set = rasterio.open(common.RAW / "ground" / f"{name}.tif")

    def window(self, e0, n0, e1, n1):
        from rasterio.windows import from_bounds

        w = from_bounds(e0, n0, e1, n1, self.set.transform).round_offsets().round_lengths()
        a = self.set.read(1, window=w, boundless=True, fill_value=np.nan).astype(float) - 56.092
        return a, self.set.window_transform(w)

    def patch(self, e0, n0, e1, n1):
        """Reads the ground of a box once and returns a function that gives heights at world points in it, bilinear."""
        from scipy.ndimage import map_coordinates

        r = self.set.res[0]
        a, t = self.window(e0 - 3 * r, n0 - 3 * r, e1 + 3 * r, n1 + 3 * r)

        def height(points):
            p = np.atleast_2d(np.asarray(points, float))
            return map_coordinates(a, [(t.f - p[:, 1]) / r - 0.5, (p[:, 0] - t.c) / r - 0.5], order=1, mode="nearest")

        return height

    def __call__(self, points):
        p = np.atleast_2d(np.asarray(points, float))
        return self.patch(*p.min(0), *p.max(0))(p)


class Drawn:
    """The ground as the browser draws it: a net of triangles that is true only to a hand's width.

    Floors that follow the survey itself would sink into it here and there. levels: the terrain levels a floor is seen with;
    the finest one downtown is 8 and shown within some 230 m, level 7 within 490 m and the finest beyond downtown.
    box: read this much at once (east, north, east, north) for all floors that lie in it.
    """

    def __init__(self, *levels, box=None):
        self.levels = levels or (7, 8)
        self.box = self.read = None
        if box:
            self.read = self.patch(*box)
            self.box = box

    @classmethod
    def under(cls, ring, origin):
        """The ground under a ring in the plan coordinates of a sheet, read once for all floors inside it."""
        p = np.asarray(ring, float) + np.asarray(origin)
        return cls(box=(*(p.min(0) - 1), *(p.max(0) + 1)))

    def patch(self, e0, n0, e1, n1):
        if self.box and e0 >= self.box[0] and n0 >= self.box[1] and e1 <= self.box[2] and n1 <= self.box[3]:
            return self.read
        from scipy.ndimage import gaussian_filter, grey_dilation

        from models.riverfront.skin import drawn, reader

        e, n, top = drawn((e0 - 4, n0 - 4, e1 + 4, n1 + 4), self.levels, step=1.0)
        even = gaussian_filter(grey_dilation(top, size=(3, 3)), 1.0)
        read = reader(e, n, np.maximum(even, top))
        return lambda points: read(*np.atleast_2d(np.asarray(points, float)).T)


KEPT = []  # what is paved, planted or mown by hand, polygons in world east and north: the app grows no weeds there


def keep(shape, origin=(0, 0)):
    KEPT.append(shapely.transform(shapely.make_valid(shape), lambda q: q + np.asarray(origin)))


def tended():
    """Everything marked with keep() since the last call, as polygons for save_area(kept=)."""
    if not KEPT:
        return []
    whole = shapely.union_all([g.buffer(0.4) for g in KEPT]).buffer(-0.1).simplify(0.4)
    KEPT.clear()
    rings = lambda g: [np.asarray(r.coords)[:-1] for r in (g.exterior, *g.interiors) if shapely.Polygon(r).area > 12]
    return [rings(g) for g in shapely.get_parts(whole) if g.geom_type == "Polygon" and shapely.Polygon(g.exterior).area > 12]


def carpet(b, ring, ground, origin, lift=0.05, step=3.0, holes=(), rim=None, leafy=False, **kw):
    """Paving, lawn or bare soil laid over the ground: the plan cut into squares whose corners follow the terrain.

    ring and holes: plan coordinates of the sheet; ring may be a shape, too. ground: Drawn or Plain. rim: colour of an upright
    edge that closes the gap below, where people can stand beside it. leafy: small leaves on PLANTING, for beds under 90 m.
    The aerial photograph under it is from June 2025.
    """
    import mapbox_earcut as earcut

    g = ring if hasattr(ring, "geom_type") else shapely.Polygon(ccw(ring)).buffer(0)
    for h in holes:
        g = g.difference(shapely.Polygon(ccw(h)).buffer(0))
    if not isinstance(ground, Plain):
        keep(g, origin)
    x0, y0, x1, y1 = g.bounds
    height = ground.patch(x0 + origin[0], y0 + origin[1], x1 + origin[0], y1 + origin[1])
    shift = LEAFY - np.array([(x0 + x1) / 2, (y0 + y1) / 2]) if leafy else 0.0
    before = b.ground
    if rim:
        for part in getattr(g, "geoms", [g]):
            part = shapely.geometry.polygon.orient(part)
            for r in (part.exterior, *part.interiors):
                p = np.asarray(shapely.segmentize(r, step).coords)
                y = height(p + np.asarray(origin)) + lift
                for i in range(len(p) - 1):
                    b.ground = float(y[i]) - lift
                    b.flat([up(p[i], y[i] - lift - 0.3), up(p[i + 1], y[i + 1] - lift - 0.3), up(p[i + 1], y[i + 1]), up(p[i], y[i])], [(0, 1, 2, 3)], color=rim, mat=CONCRETE)
    shapely.prepare(g)
    for i in range(int(np.floor(x0 / step)), int(np.ceil(x1 / step))):
        for j in range(int(np.floor(y0 / step)), int(np.ceil(y1 / step))):
            c = shapely.box(i * step, j * step, (i + 1) * step, (j + 1) * step)
            if not g.intersects(c):
                continue
            q = c if g.contains(c) else g.intersection(c)
            for part in getattr(q, "geoms", [q]):
                if part.geom_type != "Polygon" or part.area < 0.02:
                    continue
                part = shapely.geometry.polygon.orient(part)
                rings = [np.asarray(r.coords)[:-1] for r in [part.exterior, *part.interiors]]
                f = np.concatenate(rings)
                y = height(f + np.asarray(origin)) + lift
                t = earcut.triangulate_float64(f, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
                a, d, e = f[t[:, 0]], f[t[:, 1]], f[t[:, 2]]
                cw = (d[:, 0] - a[:, 0]) * (e[:, 1] - a[:, 1]) - (d[:, 1] - a[:, 1]) * (e[:, 0] - a[:, 0]) < 0
                t = np.where(cw[:, None], t[:, ::-1], t)
                b.ground = float(y.mean()) - lift
                b.add(np.stack([f[:, 0], y, -f[:, 1]], 1), np.tile([0, 1.0, 0], (len(f), 1)), t, uv=f + shift, **kw)
    b.ground = before
    return b


class Soil:
    """The drawn ground itself, for what stands on it. A slab laid on it needs an edge and is pierced where the net bulges."""

    def __init__(self, ring=None, origin=(0, 0)):
        self.read = None
        if ring is not None:
            p = np.asarray(ring, float) + np.asarray(origin)
            self.read = self.patch(*p.min(0), *p.max(0))

    def patch(self, e0, n0, e1, n1):
        if self.read:
            return self.read
        from models.riverfront.skin import soil

        read = soil((e0 - 2, n0 - 2, e1 + 2, n1 + 2), step=0.5)
        return lambda points: read(*np.atleast_2d(np.asarray(points, float)).T)


class Plain:
    """Level floor that carpet() can follow like the ground: decks and terraces."""

    def __init__(self, y):
        self.y = float(y)

    def patch(self, *box):
        return lambda points: np.full(len(np.atleast_2d(points)), self.y)


# Light ---------------------------------------------------------------------------------------------------------------
def wash(top, peak, fade=0.3):
    """Light on a wall from lamps in the ceiling above it, for light=. peak: kcd/m2 at the top; fade: what is left four metres lower."""
    return lambda p: peak * np.clip(1 - (1 - fade) * (top - p[:, 1]) / 4.0, fade * 0.6, 1.0)


def pools(at, h, peak):
    """Light of pole lamps on the paving under them, for light=. at: plan points; h: height of the lamps; peak: kcd/m2 under one.

    The light map of the city lies on the ground, so decks up in the air have to bring their own.
    """
    q = np.asarray(at, float).reshape(-1, 2)
    reach = (1.4 * h) ** 2
    return lambda p: peak * ((1 + ((p[:, None, 0] - q[None, :, 0]) ** 2 + (p[:, None, 2] + q[None, :, 1]) ** 2) / reach) ** -2.0).sum(1)


# Things --------------------------------------------------------------------------------------------------------------
def fans(b, frame, u0, v0, u1, v1, y, rows, cols, r=1.6, color=(188, 190, 188), h=3.2):
    """Cooling towers: a steel box with big fans turning up on top."""
    c = frame.rect(u0, v0, u1, v1)
    for p, q in zip(ccw(c), np.roll(ccw(c), -1, 0)):
        b.wall((p[0], -p[1]), (q[0], -q[1]), y, y + h, color=color, mat=PAINT)
    lid(b, c, y + h, color=color)
    for i in range(cols):
        for j in range(rows):
            u, v = u0 + (u1 - u0) * (i + 0.5) / cols, v0 + (v1 - v0) * (j + 0.5) / rows
            rr = min(r, (u1 - u0) / cols * 0.46, (v1 - v0) / rows * 0.46)
            m = frame.at(u, v, y + h)
            b.lathe([(rr, 0), (rr * 1.04, 0.7), (rr * 0.94, 0.7), (rr * 0.9, 0.15)], center=m, sides=14, color=(168, 170, 168), mat=PAINT)
            b.lathe([(rr * 0.9, 0.12), (0.0, 0.12)], center=m, sides=14, color=(40, 42, 44))
            for k in range(4):
                a = k * np.pi / 2 + 0.4 + i + j
                d = np.array([np.cos(a), 0, np.sin(a)])
                b.beam(np.array(m) + (0, 0.45, 0), np.array(m) + d * rr * 0.9 + (0, 0.45, 0), rr * 0.34, 0.05, color=(150, 152, 150), mat=PAINT)
    return b


LEAFY = 1950.0  # added to both uv of PLANTING, it makes solid.frag.glsl draw small leaves; uv in metres
_PLANTS = {}


def stamp(b, at, key, draw):
    """Sets down the plant of this name, drawn once: a few shapes look like a hundred and pack into a fraction of the bytes.

    draw: draws it at the origin, given a builder and a random generator of its own.
    """
    if key not in _PLANTS:
        one = MeshBuilder("plant")
        draw(one, np.random.default_rng(zlib.crc32(repr(key).encode())))
        _PLANTS[key] = [np.concatenate(k) for k in (one.p, one.n, one.i, one.c, one.uv)]
    p, n, i, c, uv = _PLANTS[key]
    b.add(p[:, :3] + np.asarray(at, float), n, i, color=c[:, :3], mat=PLANTING, uv=uv)


def sprays(b, at, out, tone, size, rng, uv=None):
    """Leaves as loose triangles that show their face to whoever looks at the plant. at, out: places and the way out of it.

    uv: places on the skin of a bush, for sprays that carry its small leaves.
    """
    n = len(at)
    face = out + rng.normal(0, 0.5, (n, 3))
    face /= np.linalg.norm(face, axis=1, keepdims=True)
    back = np.sum(face * out, 1) < 0.15
    face[back] = out[back]
    along = np.cross(face, rng.normal(size=(n, 3)))
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    side = np.cross(face, along)
    ln = size * rng.uniform(0.7, 1.3, (n, 1))
    o = at + out * ln * 0.25
    v = np.stack([o - along * ln * 0.5 - side * ln * 0.27, o - along * ln * 0.5 + side * ln * 0.27, o + along * ln * 0.65], 1)
    if np.mean(np.sum(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]) * face, 1)) < 0:
        v = v[:, ::-1]
    light = 0.8 * out + 0.45 * face
    light /= np.linalg.norm(light, axis=1, keepdims=True)
    if uv is not None:
        uv = (uv[:, None] + np.array([(-0.5, -0.27), (-0.5, 0.27), (0.65, 0.0)]) * ln[:, None]).reshape(-1, 2)
    # Four shades are enough, and they pack better than a new colour for every leaf.
    shade = np.array([0.7, 0.84, 0.98, 1.14])[rng.integers(0, 4, n)][:, None]
    b.add(v.reshape(-1, 3), np.repeat(light, 3, 0), np.arange(3 * n).reshape(-1, 3), color=np.repeat(np.clip(np.asarray(tone, float) * shade, 0, 255), 3, 0), mat=PLANTING, uv=uv)


def bush(b, p, y, r, rng, sides=11, tone=None, leaves=55, tall=1.22, taper=0.0, rows=6, loose=0.08):
    """Clipped evergreen: a dark lumpy body and so many sprays of leaves to the square metre, which break its outline.

    tall: height over radius; taper: how much narrower it gets towards the top (0 to 1); loose: how uneven it is, for shrubs
    left to grow. Sizes go in steps of seven centimetres.
    """
    r = round(0.07 * max(3, round(r / 0.07)), 2)
    key = ("bush", r, sides, tone, leaves, tall, taper, rows, loose, int(rng.integers(0, 4)))
    stamp(b, up(p, y), key, lambda one, own: _bush(one, r, own, sides, tone, leaves, tall, taper, rows, loose))


def _bush(b, r, rng, sides, tone, leaves, tall, taper, rows, loose):
    if tone is None:
        k, olive = (int(rng.integers(0, 3)) for _ in range(2))
        tone = (54 + 6 * k + 5 * olive, 68 + 6 * k, 43 + 4 * k)
    phi = np.linspace(-0.35, np.pi / 2, rows)[:, None]
    th = np.linspace(0, 2 * np.pi, sides, endpoint=False)[None] + rng.random()
    lump = 1 + rng.normal(0, loose, (rows, sides)).clip(-0.15, 2 * loose)
    lump[-1] = lump[-1, 0]
    h = r * tall
    n = np.stack([np.cos(phi) * np.cos(th), np.broadcast_to(np.sin(phi), lump.shape), np.cos(phi) * np.sin(th)], -1)
    slim = 1 - taper * np.clip(np.sin(phi) + 0.35, 0, 1.35) / 1.35
    q = n * np.stack([r * slim, np.full_like(slim, h * 0.7), r * slim], -1) * lump[..., None] + (0, h * 0.3, 0)
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(sides), indexing="ij")
    k = lambda i, j: (i * sides + j % sides).ravel()
    tri = np.concatenate([np.stack([k(i, j), k(i + 1, j), k(i + 1, j + 1)], 1), np.stack([k(i, j), k(i + 1, j + 1), k(i, j + 1)], 1)])
    v, m = q.reshape(-1, 3), n.reshape(-1, 3)
    f = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    area = np.linalg.norm(f, axis=1) / 2
    tri, area, f = tri[area > 1e-6], area[area > 1e-6], f[area > 1e-6]
    turn = np.sum(f * m[tri[:, 0]], 1) < 0
    tri[turn] = tri[turn][:, ::-1]
    dark = np.array([0.62, 0.74, 0.88])[rng.integers(0, 3, len(v))][:, None]
    # The leaves are laid out from the top outwards, by the way down the side, so that there is no seam.
    down = np.hypot(np.diff(r * slim * np.cos(phi), axis=0), np.diff(0.7 * h * np.sin(phi), axis=0))
    rho = np.concatenate([np.cumsum(down[::-1], axis=0)[::-1], [[0.0]]])
    skin = LEAFY + np.stack([rho * np.cos(th), rho * np.sin(th)], -1).reshape(-1, 2)
    b.add(v, m, tri, color=np.asarray(tone, float) * dark, mat=PLANTING, uv=skin)
    pick = rng.choice(len(tri), int(area.sum() * leaves), p=area / area.sum())
    s, t = rng.random((2, len(pick), 1))
    s, t = np.where(s + t > 1, 1 - s, s), np.where(s + t > 1, 1 - t, t)
    a, c, d = (v[tri[pick, x]] for x in range(3))
    out, skin = (k[tri[pick, 0]] * (1 - s - t) + k[tri[pick, 1]] * s + k[tri[pick, 2]] * t for k in (m, skin))
    sprays(b, a + (c - a) * s + (d - a) * t, out / np.linalg.norm(out, axis=1, keepdims=True), tone, (0.6 + 0.28 * r) / np.sqrt(leaves), rng, skin)


def tuft(b, p, y, rng, blades=26, tall=1.0):
    """Tall ornamental grass, straw-coloured from the first frost to spring: thin stiff blades, a third of them with a plume. p: plan point."""

    def draw(one, own):
        t, lean, h = own.uniform(0, 2 * np.pi, blades), own.uniform(0.05, 0.42, blades) * tall, own.uniform(0.55, 1.1, blades) * tall
        way = np.stack([np.cos(t), np.zeros(blades), np.sin(t)], 1)
        turn = own.uniform(0, np.pi, blades)
        wide = np.stack([np.cos(turn), np.zeros(blades), np.sin(turn)], 1)
        foot = way * own.uniform(0, 0.1, (blades, 1))
        tip = foot + way * lean[:, None] + np.stack([np.zeros(blades), h, np.zeros(blades)], 1)
        out = way * 0.6 + (0, 0.8, 0)
        both = np.concatenate([np.arange(3 * blades).reshape(-1, 3), np.arange(3 * blades).reshape(-1, 3)[:, ::-1]])
        tone = own.uniform(0.86, 1.1, (blades, 1))
        one.add(np.stack([foot - wide * 0.013, foot + wide * 0.013, tip], 1).reshape(-1, 3), np.repeat(out, 3, 0), both, color=np.stack([tone * (138, 112, 74)] * 2 + [tone * (206, 180, 130)], 1).reshape(-1, 3))
        k = h > np.quantile(h, 0.66)
        a, w = tip[k], wide[k] * 0.022
        up_ = (tip - foot)[k] / np.linalg.norm((tip - foot)[k], axis=1, keepdims=True)
        n = len(a)
        four = np.concatenate([[(4 * i, 4 * i + 1, 4 * i + 2), (4 * i, 4 * i + 2, 4 * i + 3)] for i in range(n)])
        one.add(np.stack([a - up_ * 0.06, a + up_ * 0.05 + w, a + up_ * 0.24, a + up_ * 0.05 - w], 1).reshape(-1, 3), np.repeat(out[k], 4, 0), np.concatenate([four, four[:, ::-1]]), color=(216, 196, 158))

    stamp(b, up(p, y), ("tuft", blades, tall, int(rng.integers(0, 6))), draw)


def pansies(b, p, y, rng):
    """A clump of pansies half a metre wide, which flower through a Memphis winter: a low cushion of leaves, the flowers just above it."""

    def draw(one, own):
        th = np.linspace(0, 2 * np.pi, 7, endpoint=False) + own.uniform(0, 1)
        rim = np.stack([np.cos(th), np.zeros(7), np.sin(th)], 1) * own.uniform(0.25, 0.34, (7, 1))
        v = np.concatenate([rim - (0, 0.03, 0), rim * 0.72 + (0, 0.07, 0) + own.normal(0, 0.012, (7, 3)), [(0, 0.09, 0)]])
        k = np.arange(7)
        tri = np.concatenate([np.stack([k, k + 7, (k + 1) % 7 + 7], 1), np.stack([k, (k + 1) % 7 + 7, (k + 1) % 7], 1), np.stack([k + 7, np.full(7, 14), (k + 1) % 7 + 7], 1)])
        nrm = np.concatenate([rim * 2 + (0, 0.6, 0), rim * 0.8 + (0, 1, 0), [(0, 1, 0)]])
        one.add(v, nrm / np.linalg.norm(nrm, axis=1, keepdims=True), tri, color=(66, 92, 44), uv=LEAFY + v[:, (0, 2)] * 1.5)
        for _ in range(9):
            a, r = own.uniform(0, 2 * np.pi), 0.29 * np.sqrt(own.uniform())
            n = own.normal(0, 0.4, 3) + (0, 1, 0)
            n /= np.linalg.norm(n)
            s = np.cross(n, (1.0, 0.0, 0.0))
            s /= np.linalg.norm(s)
            t = np.linspace(0, 2 * np.pi, 5, endpoint=False) + own.uniform(0, 1)
            at = np.array([r * np.cos(a), 0.12 - 0.09 * (r / 0.29) ** 2 + own.uniform(0, 0.03), r * np.sin(a)])
            face = at + own.uniform(0.028, 0.037) * (np.outer(np.cos(t), s) + np.outer(np.sin(t), np.cross(n, s)))
            tone = np.array([(240, 196, 40), (232, 178, 28), (244, 214, 96)][own.integers(0, 3)])
            one.add([at, *face], np.tile(n, (6, 1)), [(0, 1 + i, 1 + (i + 1) % 5) for i in range(5)], color=np.concatenate([[(86, 30, 26)], np.tile(tone, (5, 1))]))

    stamp(b, up(p, y), ("pansies", int(rng.integers(0, 6))), draw)


def seat(f, F, u, v, y, turn, color):
    """Metal garden chair with a round back."""
    c, s = np.cos(turn), np.sin(turn)
    at = lambda x, z, h: np.array(F.at(u + x * c - z * s, v + x * s + z * c, y + h))
    look = {"color": color, "mat": PAINT}
    f.flat([at(-0.23, -0.22, 0.44), at(0.23, -0.22, 0.44), at(0.23, 0.22, 0.42), at(-0.23, 0.22, 0.42)], [(0, 1, 2, 3), (3, 2, 1, 0)], **look)
    f.flat([at(-0.23, 0.22, 0.46), at(0.23, 0.22, 0.46), at(0.25, 0.29, 0.74), at(0.12, 0.31, 0.88), at(-0.12, 0.31, 0.88), at(-0.25, 0.29, 0.74)], [(0, 1, 2, 3, 4, 5), (5, 4, 3, 2, 1, 0)], **look)
    for x in (-0.25, 0.25):
        for a, d in ((at(x, -0.24, 0.64), at(x, -0.2, 0.0)), (at(x, 0.27, 0.66), at(x, 0.32, 0.0)), (at(x, -0.24, 0.64), at(x, 0.27, 0.66))):
            f.beam(a, d, 0.03, 0.03, up=(1, 0, 0), caps=False, **look)


def table(f, F, u, v, y, r=0.36):
    """Round table on one leg."""
    f.lathe([(0.22, 0.0), (0.03, 0.05), (0.03, 0.7), (r, 0.71), (r, 0.74), (0.0, 0.74)], center=F.at(u, v, y), sides=12, color=(40, 42, 44), mat=PAINT)


def lantern(b, p, y, h=5.2, banner=None, heading=0.0, kcd=1.6, motto=True):
    """St. Jude's red lamp post: a tall red pole with a six-sided lantern, some with yellow banners.

    One banner carries the child, the other the hospital's motto or a second child, printed on both sides."""
    red = (150, 28, 34)
    x, z = float(p[0]), -float(p[1])
    b.tube([(x, y, z), (x, y + h, z)], [0.075, 0.055], sides=6, color=red, mat=PAINT)
    b.lathe([(0.17, 0), (0.17, 0.35), (0.09, 0.5)], center=(x, y, z), sides=6, color=red, mat=PAINT)
    t = y + h
    b.lathe([(0.06, 0), (0.22, 0.14), (0.25, 0.18)], center=(x, t, z), sides=6, color=red, mat=PAINT)
    b.lathe([(0.215, 0.18), (0.265, 0.80)], center=(x, t, z), sides=6, color=(255, 226, 180), mat=LAMP, light=kcd, prog=WITH_LAMPS)
    for k in range(6):
        a = k * np.pi / 3
        c, s = np.cos(a), np.sin(a)
        b.beam((x + 0.225 * c, t + 0.16, z + 0.225 * s), (x + 0.275 * c, t + 0.82, z + 0.275 * s), 0.035, 0.035, up=(c, 0, s), color=red, mat=PAINT)
    b.lathe([(0.32, 0.80), (0.32, 0.86), (0.12, 1.0), (0.10, 1.08), (0.0, 1.14)], center=(x, t, z), sides=6, color=red, mat=PAINT)
    if banner:
        c, s = np.cos(heading), np.sin(heading)
        for d in (-1, 1):
            for yy in (h - 0.35, h - 2.05):
                b.beam((x, y + yy, z), (x + d * 0.85 * c, y + yy, z - d * 0.85 * s), 0.035, 0.035, color=red, mat=PAINT)
            q = [(x + d * k * c, y + yy, z - d * k * s) for k, yy in ((0.12, h - 2.0), (0.78, h - 2.0), (0.78, h - 0.4), (0.12, h - 0.4))]
            b.flat(q, [(0, 1, 2, 3), (3, 2, 1, 0)], color=banner)
        mark = child(0.30).simplify(0.006)
        words, font = "Finding cures. Saving children.", {"font": "cabin", "weight": 600}
        cap = 1.4 / text_length(words, 1.0, **font)
        for d in (-1, 1):
            r = np.array([d * c, 0, -d * s])
            out = 0.012 * np.cross(r, (0, 1, 0))
            for k in (-0.46,) if motto else (-0.46, 0.46):
                plate(b, mark, np.array([x + k * c, y + h - 1.72, z - k * s]) + out, r, depth=0.0, color=(188, 40, 44))
            if motto:
                b.text(words, np.array([x + (0.46 + 0.4 * d * cap) * c, y + h - 1.2, z - (0.46 + 0.4 * d * cap) * s]) + out, right=(0, 1, 0), up=-r, cap=cap, depth=0.0, curve=2, color=(150, 108, 30), **font)
    return b


def crane(S, p, y, mast_h, jib, heading, raise_deg=62.0, color=(226, 164, 44), night=True):
    """Luffing tower crane as on the St. Jude sites: lattice mast, slewing deck with counterweight, raised jib, stays.

    heading: degrees clockwise from north the jib points to. The mast ends mast_h above y.
    """
    b, fine = S.main, S.fine
    a = np.radians(heading)
    d, s = np.array([np.sin(a), 0, -np.cos(a)]), np.array([np.cos(a), 0, np.sin(a)])
    o = np.array([p[0], y, -p[1]], float)
    w = 1.15

    def truss(p0, p1, half, side, upw, taper=1.0):
        """Four laced faces between two points."""
        for u, v in ((side, upw), (upw, -side), (-side, -upw), (-upw, side)):
            q = [p0 + u * half - v * half, p0 + u * half + v * half, p1 + u * half * taper + v * half * taper, p1 + u * half * taper - v * half * taper]
            ln = float(np.linalg.norm(p1 - p0))
            n = np.cross(q[1] - q[0], q[2] - q[0])
            n /= max(np.linalg.norm(n), 1e-9)
            if n @ u < 0:
                n = -n
            uv = [(0, 0), (half * 2, 0), (half * 2, ln), (0, ln)]
            b.add(q, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)], uv=uv, color=color, mat=LATTICE)
        for u in (side, -side):
            for v in (upw, -upw):
                b.beam(p0 + (u + v) * half, p1 + (u + v) * half * taper, 0.16, 0.16, up=side, color=color, mat=PAINT)

    b.box(o + (0, 0.6, 0), (6.5, 1.2, 6.5), yaw=a, color=(176, 172, 164), mat=CONCRETE)
    top = o + (0, mast_h, 0)
    truss(o + (0, 1.0, 0), top, w, s, d)
    b.lathe([(1.5, -0.6), (1.9, 0.0), (1.9, 0.5), (1.3, 0.9)], center=top, sides=14, color=(120, 122, 122), mat=PAINT)
    deck = top + (0, 1.1, 0)
    b.beam(deck - d * 7.2, deck + d * 2.6, 2.4, 0.7, caps=True, color=color, mat=PAINT)
    b.box(deck - d * 6.0 + (0, 1.5, 0), (3.0, 2.3, 2.2), yaw=a, color=(74, 78, 82), mat=PAINT)
    b.box(deck - d * 3.6 + (0, 1.1, 0), (2.0, 1.6, 2.4), yaw=a, color=(214, 214, 208), mat=PAINT)
    cab = deck + d * 1.4 + s * 1.9 + np.array([0, 0.7, 0])
    b.box(cab, (1.5, 2.0, 2.0), yaw=a, color=(222, 222, 216), mat=PAINT)
    b.box(cab + d * 0.55 + (0, 0.25, 0), (1.52, 1.1, 1.0), yaw=a, color=(60, 80, 90), mat=GLASS)
    e = np.radians(raise_deg)
    j = d * np.cos(e) + np.array([0, np.sin(e), 0])
    ju = -d * np.sin(e) + np.array([0, np.cos(e), 0])
    foot = deck + d * 1.6 + np.array([0, 0.5, 0])
    tip = foot + j * jib
    truss(foot, foot + j * jib * 0.9, 0.72, s, ju)
    truss(foot + j * jib * 0.9, tip, 0.72, s, ju, taper=0.35)
    head = deck - d * 3.4 + np.array([0, 10.5, 0])
    for k in (-0.9, 0.9):
        b.beam(deck + d * 0.6 + s * k, head + s * k * 0.4, 0.22, 0.22, color=color, mat=PAINT)
        b.beam(deck - d * 5.6 + s * k, head + s * k * 0.4, 0.18, 0.18, color=color, mat=PAINT)
        fine.beam(head + s * k * 0.4, foot + j * jib * 0.86 + ju * 0.7 + s * k * 0.5, 0.05, 0.05, color=(60, 60, 60))
    hook = np.array([tip[0], y + mast_h * 0.45, tip[2]])
    fine.beam(tip, hook, 0.05, 0.05, up=(1, 0, 0), color=(50, 50, 50))
    fine.box(hook, (0.5, 0.9, 0.5), yaw=a, color=(200, 150, 40), mat=PAINT)
    if night:
        for q, c, k in ((tip + (0, 0.5, 0), (255, 40, 28), 5.0), (head + (0, 0.4, 0), (255, 40, 28), 5.0)):
            b.lathe([(0.0, -0.22), (0.2, -0.1), (0.2, 0.12), (0.0, 0.24)], center=q, sides=6, color=c, mat=LAMP, light=k, prog=WITH_LAMPS)
            S.lamp("red", 32, q)
        for k in np.arange(0.12, 0.9, 0.16):
            q = foot + j * jib * k + ju * 0.95
            b.box(q, (0.16, 0.16, 0.5), yaw=a, color=(255, 240, 215), mat=LAMP, light=3.0, prog=WITH_LAMPS)
            S.lamp("led", 60, q)
    return b


def fence(b, line, y, h=1.9, color=RED, step=0.16, posts=2.4):
    """Iron fence of upright bars with spear heads. line: plan points; y: height of the ground, one number or one each."""
    p = np.asarray(line, float)
    ys = np.broadcast_to(np.asarray(y, float), (len(p),))
    for a, c, ya, yc in zip(p, p[1:], ys, ys[1:]):
        ln = float(np.hypot(*(c - a)))
        if ln < 0.1:
            continue
        at = lambda s, k: (a[0] + (c[0] - a[0]) * s, ya + (yc - ya) * s + k, -(a[1] + (c[1] - a[1]) * s))
        for k in (0.18, h - 0.22):
            b.beam(at(0, k), at(1, k), 0.045, 0.045, color=color, mat=PAINT)
        n = max(1, int(round(ln / posts)))
        for i in range(n + 1):
            b.beam(at(i / n, 0), at(i / n, h + 0.08), 0.075, 0.075, up=(1, 0, 0), color=color, mat=PAINT)
        m = int(ln / step)
        for i in range(1, m):
            b.beam(at(i / m, 0.1), at(i / m, h), 0.022, 0.022, up=(1, 0, 0), color=color, mat=PAINT)
    return b


# One import for the modules that draw: this kit, the shared kit, and the materials and uses of mesh_format.
_SHARED = {n: getattr(arch, n) for n in arch.__all__} | {n: v for n, v in vars(mesh_format).items() if n.isupper() and isinstance(v, int)}
globals().update({n: v for n, v in _SHARED.items() if n not in globals()})
__all__ = [n for n in globals() if not n.startswith("_") and n not in ("json", "sys", "Path", "np", "shapely", "p", "arch", "common", "mesh_format")]
