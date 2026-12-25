"""One place to collect everything the builders make, and small parts several bridges share."""
import numpy as np

from . import lines as L
from .kit import *
from .roads import Layouts, block, column


class Site:
    def __init__(self, first=None):
        """Sites after the first share its colours, lane layouts and steel."""
        self.paints = first.paints if first else Paints()
        self.steel = first.steel if first else Steel(self.paints)
        self.solid = Solid(self.paints)
        self.layouts = first.layouts if first else Layouts()
        self.lamps = []  # x, y, z, candela, height of the deck below: they light what stands around them
        self.lights = []  # kind, x, y, z and two numbers of its own, for Bridges.ts
        self.signs = []  # text, corner, along, up
        self.ground = first.ground if first else None

    def light(self, kind, p, a=0.0, b=0.0):
        self.lights.append([kind, *(round(float(v), 2) for v in p), round(float(a), 2), round(float(b), 2)])


def groups(site, survey, table, normals, show=None, skip=(), under=None):
    """Survey members as bars. table: group name -> keyword arguments for Steel.bars. under: tells from the name and the
    middle of the members which of them lie below a closed deck."""
    for g in survey["members"]:
        name = g["name"]
        if name in skip:
            continue
        if name not in table:
            raise KeyError(f"no entry for member group {name}")
        k = dict(table[name])
        sec = survey["sections"][g["section"]]
        m = np.array(g["members"], float)
        p0, p1 = m[:, :3], m[:, 3:]
        w, d = k.pop("w", sec["w"]), k.pop("d", sec["d"])
        n = normals[k.pop("normal", g["normal"])]
        if show is not None and k.get("group", DARK) != DARK:
            k["show"] = show(p0, p1)
        if under is not None:
            k["under"] = under(name, (p0 + p1) / 2)
        site.steel.bars(p0, p1, n, w, d, **k)


def plate(solid, center, axis, up, size, mat, paint, normal_out, thick=0.03, cut=0.28, uv0=0.0):
    """An octagonal gusset plate seen from one side, with its rim. uv: metres from the centre and half sizes."""
    a, b = size[0] / 2, size[1] / 2
    c = min(a, b) * cut * 2
    ring = [(a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c), (-a + c, -b), (a - c, -b)]
    o, x, y, n = (np.asarray(v, float) for v in (center, axis, up, normal_out))
    if np.dot(np.cross(x, y), n) < 0:
        ring = [(-u, v) for u, v in ring]
    front = np.array([o + x * u + y * v + n * thick for u, v in ring])
    solid.raw(front, n, [[u, v, a, b] for u, v in ring], [[0, i, i + 1] for i in range(1, 7)], mat, paint)
    back = front - n * thick
    for i in range(8):
        j = (i + 1) % 8
        solid.quad(back[i], back[j], front[j], front[i], mat, paint, uv=[[9, 9], [9, 9], [9, 9], [9, 9]])


def framework(solid, origin, across, down, shape, n, paint, half=0.18, smooth=0.02, holes=False, rivets=None, faces=(1, -1)):
    """Plate work of any outline, openings included: its faces and the edge between them. shape: a shapely area in
    metres across and down from `origin`; half: half its thickness along n; smooth: how far a curve may stray from its
    line; holes: a row of ovals along every straight edge, as in the covers of a box girder; rivets: how far from the
    origin they reach. Thin plates need one face only: it is drawn from both sides."""
    import shapely

    o, x, y, n = (np.asarray(v, float) for v in (origin, across, down, n))
    place = lambda p, side: o + p[:, :1] * x + p[:, 1:] * y + n * side * half
    for poly in getattr(shape, "geoms", [shape]):
        poly = shapely.geometry.polygon.orient(poly.simplify(smooth))
        tri = np.array([np.array(t.exterior.coords)[:3] for t in shapely.constrained_delaunay_triangles(poly).geoms])
        flat = tri.reshape(-1, 2)
        uv = np.hstack([flat, np.full((len(flat), 2), rivets or 9.0)])
        for side in faces:
            p = place(flat, side).reshape(-1, 3, 3)
            turn = np.sum(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * n * side, 1) < 0
            ix = np.arange(len(flat)).reshape(-1, 3)
            ix[turn] = ix[turn][:, [0, 2, 1]]
            solid.raw(p.reshape(-1, 3), n * side, uv, ix, PLATE, paint)
        for ring_ in (poly.exterior, *poly.interiors):
            p = np.array(ring_.coords)
            d = np.diff(p, axis=0)
            long = np.linalg.norm(d, axis=1)
            out = (x * d[:, 1:] - y * d[:, :1]) / long[:, None]
            # Where the outline bends gently the light runs on over the bend, and the corners can be shared
            bend = unit(out + np.roll(out, 1, 0))
            soft = np.sum(out * np.roll(out, 1, 0), 1) > 0.77
            first, last = np.where(soft[:, None], bend, out), np.where(np.roll(soft, -1)[:, None], np.roll(bend, -1, 0), out)
            front, back = place(p, 1), place(p, -1)
            for i in range(len(d)):
                c, nrm = [back[i], back[i + 1], front[i + 1], front[i]], [first[i], last[i], last[i], first[i]]
                uv = [[e * long[i] / 2, v * half, -long[i], half] if holes and long[i] > 1.5 else [9, 9, 9, 9] for e, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                if np.dot(np.cross(c[1] - c[0], c[3] - c[0]), out[i]) < 0:
                    c, nrm, uv = c[::-1], nrm[::-1], uv[::-1]
                solid.raw(c, nrm, uv, [0, 1, 2, 0, 2, 3], PLATE, paint)


def gusset(solid, at, x, y, stubs, paint, reach=1.2, hollow=0.3, half=0.012, planes=(0.0,), area=None, smooth=0.03):
    """A gusset as it was cut: a short piece of every member that meets in a point, the corners between them filled by
    arcs. x, y: directions in its plane; stubs: (way it goes, half its depth, its length); hollow: radius of the arcs;
    planes: where it stands along the normal, 0 between the members; area: a shapely area that limits it."""
    import shapely

    at, x, y = (np.asarray(v, float) for v in (at, x, y))
    parts = []
    for way, deep, long in stubs:
        d = np.array([np.dot(way, x), np.dot(way, y)])
        if np.hypot(*d) > 0.5 * np.linalg.norm(way):
            parts.append(shapely.LineString([(0, 0), unit(d) * min(reach, long)]).buffer(deep, cap_style="flat"))
    if len(parts) < 2:
        return
    shape = shapely.union_all(parts).buffer(hollow, quad_segs=3).buffer(-hollow, quad_segs=3)
    shape = shape if area is None else shape.intersection(area)
    n = np.cross(x, y)
    for e in planes:
        framework(solid, at + n * e, x, y, shape, n, paint, half=half, smooth=smooth, rivets=reach, faces=(1 if e >= 0 else -1,))


def meeting(points, a, b, deep, near=0.6):
    """Which members meet in each point: (way it goes, half its depth, its length) per member that ends or passes there."""
    way = b - a
    long = np.linalg.norm(way, axis=1)
    for p in points:
        t = np.clip(np.sum((p - a) * way, 1) / long**2, 0, 1)
        gap = np.linalg.norm(a + way * t[:, None] - p, axis=1)
        out = []
        for i in np.nonzero(gap < near)[0]:
            for e, left in ((1, (1 - t[i]) * long[i]), (-1, t[i] * long[i])):
                if left > near:
                    out.append((way[i] * e, deep[i] / 2, left))
        yield p, out


def joints(a, b, near=0.6):
    """Every place where a member ends, once."""
    found = []
    for p in np.concatenate([a, b]):
        if not found or np.min(np.linalg.norm(np.array(found) - p, axis=1)) > near:
            found.append(p)
    return np.array(found)


def outline_plate(solid, ring, n, mat, paint, half=(1.0, 1.0), center=None):
    """Any flat plate from its outline, facing n."""
    ring = np.asarray(ring, float)
    c = ring.mean(0) if center is None else np.asarray(center, float)
    nn = np.cross(ring[1] - ring[0], ring[2] - ring[1])
    if np.dot(nn, n) < 0:
        ring = ring[::-1]
    x = unit(np.cross(UP, n))
    uv = [[np.dot(p - c, x), p[1] - c[1], *half] for p in ring]
    solid.raw(ring, n, uv, [[0, i, i + 1] for i in range(1, len(ring) - 1)], mat, paint)


def truss_gantry(site, a, b, y0, y1, legs, foot, width=1.0, paint="gantry", cls=BRACE):
    """A sign bridge: four chords with lattice sides from a to b (x, z), on lattice towers standing at `legs` (0..1)."""
    a, b = np.array([a[0], 0, a[1]], float), np.array([b[0], 0, b[1]], float)
    f = unit(b - a)
    side = np.cross(f, UP)
    s = site.steel
    for e in (-width / 2, width / 2):
        for y in (y0, y1):
            s.bars([a + side * e + UP * y], [b + side * e + UP * y], UP, 0.09, 0.09, shape=ROUND, paint=paint, cls=cls)
        s.bars([a + side * e + UP * (y0 + y1) / 2], [b + side * e + UP * (y0 + y1) / 2], side, 0.05, y1 - y0, shape=SCREEN, pat=(ZIGZAG,) * 3, period=y1 - y0, paint=paint, cls=cls)
    for y in (y0, y1):
        s.bars([a + UP * y], [b + UP * y], UP, 0.05, width, shape=SCREEN, pat=(ZIGZAG,) * 3, period=width, paint=paint, cls=MINOR)
    for t in legs:
        c = a + (b - a) * t
        lo = foot(c) if callable(foot) else foot
        for e in (-width / 2, width / 2):
            for g in (-0.25, 0.25):
                q = c + side * e + f * g
                s.bars([q + UP * lo], [q + UP * y1], f, 0.08, 0.08, shape=ROUND, paint=paint, cls=cls)
        for g in (-0.25, 0.25):
            s.bars([c + f * g + UP * lo], [c + f * g + UP * y1], f, 0.05, width, shape=SCREEN, pat=(ZIGZAG,) * 3, period=width, paint=paint, cls=cls)


def sample_ground(ground, x, z):
    """Scene height of the ground below a point; None stands for tests without rasters."""
    return 10.0 if ground is None else ground(x, z)


def bent_parts(site, bent, paint, axis, cap="cap_concrete", n=16):
    """Columns, walls, caps and their walkways as the survey lists them; `axis` is the direction of the bridge."""
    ax = np.array(bent.get("axis_app") or axis, float)
    q = site.solid
    middle = np.array([[p["X"], p["Z"]] for p in bent["parts"] if "Z" in p and "walkway" not in p["part"]] or [[0, 0]]).mean(0)
    for p in bent["parts"]:
        if p["type"] == "profile":  # an outline in z and height, as deep as size_x along the bridge
            r = np.array([[p["X"], y, z] for z, y in p["outline"]], float)
            d = np.array([p["size_x"] / 2, 0, 0])
            for side in (1, -1):
                q.raw(r + d * side, d * side, r[:, [2, 1]], outward_fan(r, d * side), CONCRETE, cap)
            c = r.mean(0)
            for a, b in zip(r, np.roll(r, -1, 0)):
                m = np.cross(b - a, d)
                a, b = (a, b) if np.dot(m, (a + b) / 2 - c) > 0 else (b, a)
                q.quad(a - d, b - d, b + d, a + d, CONCRETE, cap)
            continue
        x, z, y0, y1 = p["X"], p["Z"], p["y0"], p["y1"]
        if p["type"] == "cylinder":
            column(q, x, z, y0, y1, p["r0"], p["r1"], paint, n=n, top="lower" in p["part"] or "base" in p["part"])
        elif p["type"] in ("box_oriented", "box"):
            a, b = p.get("size_along", p.get("size_x")), p.get("size_across", p.get("size_z"))
            if "walkway" in p["part"]:
                walkway(site, np.array([x, y1, z]), ax * a / 2, np.cross(UP, ax) * b / 2, middle)
                continue
            block(q, x, z, y0, y1, a / 2, b / 2, cap if "cap" in p["part"] else paint, ax=(ax[0], ax[2]))


def outward_fan(ring_, n):
    r = np.asarray(ring_)
    f = [[0, i, i + 1] for i in range(1, len(r) - 1)]
    s = sum(np.dot(np.cross(r[i] - r[0], r[j] - r[0]), n) for _, i, j in f)
    return f if s > 0 else [t[::-1] for t in f]


def walkway(site, c, a, b, middle):
    """Grating around a pier cap with a railing on the side away from it. a and b: half sizes as vectors."""
    long, short = (a, b) if np.linalg.norm(a) > np.linalg.norm(b) else (b, a)
    s = site.steel
    s.bars([c - long], [c + long], UP, 0.05, 2 * np.linalg.norm(short), shape=SCREEN, pat=(GRATE,) * 3, period=0.12, paint="galvanised", cls=MINOR)
    away = short if np.dot(short[[0, 2]], c[[0, 2]] - middle) > 0 else -short
    e = c + away + UP * 0.55
    s.bars([e - long], [e + long], unit(short), 0.04, 1.1, shape=SCREEN, pat=(POSTS,) * 3, period=1.9, paint="galvanised", cls=MINOR)
