"""What the buildings of this district share beyond models/arch.py.

Every building is drawn in its own axes: plan points are (u, v) metres, u roughly east and v roughly north, heights are
metres above the ground in front of it. Walls are drawn through `Face`, which knows left, right and out as somebody on the
pavement sees them. `Site.carpet` lays paving and lawns over the measured ground.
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

from arch import Frame, ccw, equipment, flag, grow, mast, railing, spire, stairs, sweep, up  # noqa: E402,F401
from mesh_format import *  # noqa: E402,F403
from mesh_format import CONCRETE, GLASS, LAMP, MATTE, METAL, PAINT, STONE, WITH_LAMPS, MeshBuilder, lettering  # noqa: E402

ZERO = 56.092  # NAVD88 height of the scene's zero, the river gauge
SITES = {r["id"]: r for r in json.loads((HERE / "sites.json").read_text())}
FOOT = -1.5  # walls start this far below the ground so that no gap shows on a slope
CHANNELLED = ROCKFACED = 1024.0  # what uv.y or uv.x is raised by to mark channelled or rock-faced stone, see solid.frag.glsl

# Colours, sRGB: what the material reflects. The renderer supplies light and shade.
LIMESTONE = (186, 179, 163)
PRECAST = (184, 177, 162)
MEMBRANE = (206, 204, 198)
GRAVEL = (150, 146, 138)
TAR = (92, 90, 88)
STEEL = (54, 56, 58)
BLACK = (28, 29, 31)


class Ground:
    """Heights of the one-metre lidar ground round one building, in that building's own axes and above its zero."""

    def __init__(self, site, reach):
        import rasterio
        from rasterio.windows import from_bounds

        import common

        self.site = site
        e, n = site.frame.c
        with rasterio.open(common.RAW / "ground" / "r0_1m.tif") as f:
            w = from_bounds(e - reach, n - reach, e + reach, n + reach, f.transform).round_offsets().round_lengths()
            self.a, self.t = f.read(1, window=w).astype(float) - ZERO - site.y0, f.window_transform(w)

    def __call__(self, points):
        from scipy.ndimage import map_coordinates

        f, q = self.site.frame, np.atleast_2d(np.asarray(points, float))
        p = f.c + np.outer(q[:, 0], f.u) + np.outer(q[:, 1], f.v)
        return map_coordinates(self.a, [self.t.f - p[:, 1] - 0.5, p[:, 0] - self.t.c - 0.5], order=1, mode="nearest")


class Site:
    """One building. b holds what is seen from afar, d what is lost beyond a few hundred metres."""

    def __init__(self, id):
        self.row, self.id = SITES[id], id
        self.b, self.d = MeshBuilder(id), MeshBuilder(id + "-near")
        self.b.ground = self.d.ground = 0.0
        self.y0 = self.row["ground"] - ZERO
        self.frame = Frame(self.row["e"], self.row["n"], self.row["turn"])
        self.places, self.plans = [], []
        self.fences = []  # chain link: metres high, corners along the ground in the scene
        self.guests = []  # meshes that come and go: (builder, metres within which they show, (first hour, last hour) or a programme of light)

    def face(self, a, c):
        return Face(self, a, c)

    def faces(self, ring):
        """All sides of a plan. Of a rectangle (u0, v0, u1, v1) they come as south, east, north, west."""
        r = rect(*ring) if np.ndim(ring) == 1 else ccw(ring)
        return [Face(self, p, q) for p, q in zip(r, np.roll(r, -1, 0))]

    def to(self, e, n):
        """Plan coordinates of a point given as east and north."""
        d = np.array([e, n]) - self.frame.c
        return float(d @ self.frame.u), float(d @ self.frame.v)

    def place(self, ring, top, id=None, base=0.0, clear=True):
        """Makes a part something to point at, with the name and the sentence from sites.json."""
        e = SITES[id or self.id]
        r = rect(*ring) if np.ndim(ring) == 1 else ccw(ring)
        self.places.append({"id": e["id"], "name": e["name"], "detail": e["detail"], "basis": e.get("basis", "reconstructed"),
                            "ring": [self.frame(*q) for q in r], "base": self.y0 + base, "top": self.y0 + top})
        if clear:
            self.clear(r)

    def ground(self, points, reach=170.0):
        """Measured height of the ground at plan points, above this building's zero."""
        if not hasattr(self, "_ground"):
            self._ground = Ground(self, reach)
        return self._ground(points)

    def carpet(self, shape, lift=0.07, step=4.0, holes=(), b=None, turn=0.0, level=None, **kw):
        """Paving, lawn or soil laid over the measured ground: the plan cut into squares whose corners follow the terrain.
        turn: degrees by which the squares and the joints of the material are turned. level: own heights instead, a function
        of plan points."""
        import mapbox_earcut as earcut

        b = b or self.b
        g = shape if hasattr(shape, "geom_type") else Polygon(ccw(shape)).buffer(0)
        for h in holes:
            g = g.difference(h if hasattr(h, "geom_type") else Polygon(ccw(h)).buffer(0))
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        g = shapely.transform(g, lambda p: np.stack([p[:, 0] * c + p[:, 1] * s, p[:, 1] * c - p[:, 0] * s], 1))
        x0, y0, x1, y1 = g.bounds
        shapely.prepare(g)
        for i in range(int(np.floor(x0 / step)), int(np.ceil(x1 / step))):
            for j in range(int(np.floor(y0 / step)), int(np.ceil(y1 / step))):
                q = box(i * step, j * step, (i + 1) * step, (j + 1) * step)
                if not g.intersects(q):
                    continue
                q = q if g.contains(q) else g.intersection(q)
                for part in getattr(q, "geoms", [q]):
                    if part.geom_type != "Polygon" or part.area < 0.01:
                        continue
                    part = shapely.geometry.polygon.orient(part)
                    rings = [np.asarray(r.coords)[:-1] for r in [part.exterior, *part.interiors]]
                    f = np.concatenate(rings)
                    t = turned(f, earcut.triangulate_float64(f, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3))
                    p = np.stack([f[:, 0] * c - f[:, 1] * s, f[:, 0] * s + f[:, 1] * c], 1)
                    b.add(np.stack([p[:, 0], (level or self.ground)(p) + lift, -p[:, 1]], 1), np.tile([0, 1.0, 0], (len(f), 1)), t, uv=f - np.floor([x0, y0]), **kw)
        return b

    def clear(self, ring, more=0.6):
        """Takes the city's generic stand-in off this plan."""
        r = rect(*ring) if np.ndim(ring) == 1 else ccw(ring)
        r = r[np.linalg.norm(r - np.roll(r, 1, 0), axis=1) > 1e-6]
        self.plans.append([self.frame(*q) for q in (grow(r, more) if more else r)])


def rect(u0, v0, u1, v1):
    return np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], float)


def rounded(u0, v0, u1, v1, r, steps=5, corners="swse nenw"):
    """A rectangle whose named corners are quarter circles of radius r."""
    out = []
    for name, cu, cv, a0 in (("sw", u0 + r, v0 + r, np.pi), ("se", u1 - r, v0 + r, 1.5 * np.pi), ("ne", u1 - r, v1 - r, 0.0), ("nw", u0 + r, v1 - r, 0.5 * np.pi)):
        if name in corners:
            out += [(cu + r * np.cos(a0 + k), cv + r * np.sin(a0 + k)) for k in np.linspace(0, np.pi / 2, steps + 1)]
        else:
            out.append(({"w": u0, "e": u1}[name[1]], {"s": v0, "n": v1}[name[0]]))
    return np.array(out)


def arc(c, r, a0, a1, n):
    """Points on a circle, angles in degrees counter-clockwise from +u."""
    k = np.radians(np.linspace(a0, a1, n + 1))
    return np.stack([c[0] + r * np.cos(k), c[1] + r * np.sin(k)], 1)


class Face:
    """One wall from a to c, left to right for somebody in front of it. s: metres from its left end, y: height, out: metres
    towards the viewer. Methods draw into the main mesh unless b= names another, and take color, mat, light, prog and ao."""

    def __init__(self, site, a, c):
        self.site, self.b, self.d = site, site.b, site.d
        self.a, self.c = np.asarray(a, float), np.asarray(c, float)
        self.n = float(np.linalg.norm(self.c - self.a))
        self.t = (self.c - self.a) / self.n
        self.o = np.array([self.t[1], -self.t[0]])
        self.right = (float(self.t[0]), 0.0, -float(self.t[1]))
        self.joints = 0.0  # CHANNELLED gives plain stone walls deep level grooves
        self.yaw = float(np.arctan2(-self.t[1], self.t[0]))
        self.normal = np.array([self.o[0], 0.0, -self.o[1]])

    def p(self, s, out=0.0):
        q = self.a + self.t * s + self.o * out
        return float(q[0]), float(q[1])

    def at(self, s, y, out=0.0):
        q = self.a + self.t * s + self.o * out
        return float(q[0]), float(y), -float(q[1])

    def lay(self, q, out=0.0):
        """Points (s, y) as positions in space."""
        q = np.asarray(q, float)
        e = self.a + np.outer(q[:, 0], self.t) + self.o * out
        return np.stack([e[:, 0], q[:, 1], -e[:, 1]], 1)

    def sub(self, s0, s1, out=0.0):
        """Part of this wall as a wall of its own, moved outwards."""
        return Face(self.site, self.p(s0, out), self.p(s1, out))

    # Flat walls ----------------------------------------------------------------
    def plane(self, y0, y1, s0=0.0, s1=None, out=0.0, win=None, cols=None, rows=None, cell=(0, 0), b=None, **kw):
        """Upright wall. win: a window pattern as keywords of MeshBuilder.glazing, stretched to whole bays and storeys.
        cell: number of the first bay and storey, so that neighbours do not light the same rooms."""
        b = b or self.b
        s1 = self.n if s1 is None else s1
        if s1 - s0 < 1e-3 or y1 - y0 < 1e-3:
            return self
        part, h0, h1 = 0, y0 - FOOT + self.joints, y1 - FOOT + self.joints
        uv = [(s0, h0), (s1, h0), (s1, h1), (s0, h1)]
        if win:
            part = b.glazing(**win)
            bay, storey = b.presets[part - 1][:2]
            cols, rows = cols or max(1, round((s1 - s0) / bay)), rows or max(1, round((y1 - y0) / storey))
            u, v = cell[0] * bay, cell[1] * storey
            uv = [(u, v), (u + cols * bay, v), (u + cols * bay, v + rows * storey), (u, v + rows * storey)]
        b.add(self.lay([(s0, y0), (s1, y0), (s1, y1), (s0, y1)], out), np.tile(self.normal, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=uv, part=part, **kw)
        return self

    def strips(self, y0, y1, at, width, win, rows=None, s0=0.0, s1=None, out=0.0, cell=(0, 0), b=None, **kw):
        """Wall with one column of windows at each distance in `at`, plain between them: for bays of unequal width."""
        s1, s = self.n if s1 is None else s1, s0
        for k, m in enumerate(at):
            self.plane(y0, y1, s, m - width / 2, out, b=b, **kw)
            self.plane(y0, y1, m - width / 2, m + width / 2, out, win=win, cols=1, rows=rows, cell=(cell[0] + k, cell[1]), b=b, **kw)
            s = m + width / 2
        return self.plane(y0, y1, s, s1, out, b=b, **kw)

    def poly(self, shape, out=0.0, back=None, side=None, b=None, **kw):
        """A flat shape in (s, y), `out` metres in front of the wall. back: how far out its edges start, to give it depth."""
        import mapbox_earcut as earcut

        b = b or self.b
        for g in getattr(shape, "geoms", [shape]):
            if g.is_empty or g.geom_type != "Polygon" or g.area < 1e-6:
                continue
            g = shapely.geometry.polygon.orient(g)
            rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
            f = np.concatenate(rings)
            k = earcut.triangulate_float64(f, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
            b.add(self.lay(f, out), np.tile(self.normal, (len(f), 1)), turned(f, k), uv=f - [0, FOOT - self.joints], **kw)
            if back is None:
                continue
            edge = {k: v for k, v in kw.items() if k in ("mat", "ao", "color")} | (side or {})
            r3, u3 = np.asarray(self.right), np.array([0, 1.0, 0])
            for r in rings:
                for p, q in zip(r, np.roll(r, -1, 0)):
                    m = (q - p)[1] * r3 - (q - p)[0] * u3
                    size = np.linalg.norm(m)
                    if size > 1e-6:
                        L = np.linalg.norm(q - p)
                        b.add(np.concatenate([self.lay([p, q], back), self.lay([q, p], out)]), np.tile(m / size, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (L, 0), (L, abs(out - back)), (0, abs(out - back))], **edge)
        return self

    def cut(self, holes, y0, y1, s0=0.0, s1=None, out=0.0, depth=0.4, behind=None, reveal=None, b=None, **kw):
        """Wall with openings (shapes in s and y) whose sides go `depth` metres in. behind: a wall closing them, as
        keywords of plane()."""
        s1 = self.n if s1 is None else s1
        hole = shapely.union_all(list(holes))
        self.poly(box(s0, y0, s1, y1).difference(hole), out, b=b, **kw)
        r3, u3 = np.asarray(self.right), np.array([0, 1.0, 0])
        b = b or self.b
        for h in holes:
            h = h.intersection(box(s0, y0, s1, y1))
            r = ccw(h)
            for p, q in zip(r, np.roll(r, -1, 0)):
                if abs(p[1] - y0) < 1e-6 and abs(q[1] - y0) < 1e-6 and y0 <= 0:
                    continue
                m = -((q - p)[1] * r3 - (q - p)[0] * u3)
                L = max(np.linalg.norm(q - p), 1e-9)
                b.add(np.concatenate([self.lay([q, p], out), self.lay([p, q], out - depth)]), np.tile(m / L, (4, 1)), [(0, 2, 1), (0, 3, 2)], uv=[(0, 0), (L, 0), (L, depth), (0, depth)], **(kw | {"ao": 0.6} | (reveal or {})))
            if behind is not None:
                x0, v0, x1, v1 = h.bounds
                room = {} if "win" not in behind or "cell" in behind else {"cell": (int(x0 * 2) % 200, int(v0 / 2) + 1)}
                self.plane(v0, v1, x0, x1, out - depth, b=b, **(behind | room))
        return self

    def returns(self, y0, y1, out, s0=0.0, s1=None, b=None, **kw):
        """The two sides of a part of the wall that stands `out` metres forward."""
        s1 = self.n if s1 is None else s1
        for a, c in ((self.p(s0), self.p(s0, out)), (self.p(s1, out), self.p(s1))):
            Face(self.site, a, c).plane(y0, y1, b=b or self.b, **kw)
        return self

    def grid(self, y0, y1, cols, rows, pier=0.8, belt=1.2, depth=0.35, s0=0.0, s1=None, out=0.0, lead=0.03, sill=0.6, win=None,
             cell=(0, 0), ends=True, b=None, glass=(40, 42, 44), foot=None, **kw):
        """Piers and belts standing in front of one sheet of windows: real depth for few triangles. pier: width between
        openings, belt: height between them, sill: the share of a belt that lies above the floor line. lead: how far the
        piers stand in front of the belts. foot: height where the piers start, if not at y0."""
        b = b or self.b
        s1 = self.n if s1 is None else s1
        w, h = (s1 - s0) / cols, (y1 - y0) / rows
        q = lambda x: max(1, round(x * 32)) / 32
        pattern = dict(bay=q(w), storey=q(h), w=w - pier, h=h - belt, lift=belt * (sill - 0.5), recess=0.05) | (win or {})
        self.plane(y0, y1, s0, s1, out - depth, win=pattern, cols=cols, rows=rows, cell=cell, b=b, color=glass)
        for k in range(rows + 1):
            a = y0 + k * h - (belt * (1 - sill) if k else 0)
            c = y0 + k * h + (belt * sill if k < rows else 0)
            if c - a > 1e-3:
                self.block(s0, s1, a, c, out, out - depth, "lr", b, **kw)
        for k in range(cols + 1) if ends else range(1, cols):
            a, c = s0 + k * w - (pier / 2 if k else 0), s0 + k * w + (pier / 2 if k < cols else 0)
            self.block(a, c, y0 if foot is None else foot, y1, out + lead, out - depth, "tb", b, **kw)
        return self

    def bays(self, y0, y1, at, rows=1, belt=1.2, depth=0.35, s0=0.0, s1=None, out=0.0, lead=0.03, sill=0.6, win=None, cell=(0, 0), b=None,
             glass=(40, 42, 44), foot=None, **kw):
        """The same as grid() for windows that do not stand evenly: at lists them as (middle, width)."""
        b = b or self.b
        s1 = self.n if s1 is None else s1
        h, s = (y1 - y0) / rows, s0
        q = lambda x: max(1, round(x * 32)) / 32
        for k in range(rows + 1):
            a = y0 + k * h - (belt * (1 - sill) if k else 0)
            c = y0 + k * h + (belt * sill if k < rows else 0)
            if c - a > 1e-3:
                self.block(s0, s1, a, c, out, out - depth, "lr", b, **kw)
        for k, (m, w) in enumerate(sorted(at)):
            pattern = dict(bay=q(w), storey=q(h), w=w - 0.02, h=h - belt, lift=belt * (sill - 0.5), recess=0.05) | (win or {})
            self.plane(y0, y1, m - w / 2, m + w / 2, out - depth, win=pattern, cols=1, rows=rows, cell=(cell[0] + k, cell[1]), b=b, color=glass)
            self.block(s, m - w / 2, y0 if foot is None else foot, y1, out + lead, out - depth, "tb", b, **kw)
            s = m + w / 2
        return self.block(s, s1, y0 if foot is None else foot, y1, out + lead, out - depth, "tb", b, **kw)

    # Relief --------------------------------------------------------------------
    def block(self, s0, s1, y0, y1, out, back=0.0, skip="", b=None, **kw):
        """A block standing in front of the wall. skip: faces nobody sees, letters of f l r t b."""
        b = b or self.b
        A = lambda s, y, o: self.at(s, y, o)
        quads = {
            "f": [A(s0, y0, out), A(s1, y0, out), A(s1, y1, out), A(s0, y1, out)],
            "l": [A(s0, y0, back), A(s0, y0, out), A(s0, y1, out), A(s0, y1, back)],
            "r": [A(s1, y0, out), A(s1, y0, back), A(s1, y1, back), A(s1, y1, out)],
            "t": [A(s0, y1, out), A(s1, y1, out), A(s1, y1, back), A(s0, y1, back)],
            "b": [A(s0, y0, back), A(s1, y0, back), A(s1, y0, out), A(s0, y0, out)],
        }
        for k, q in quads.items():
            if k not in skip:
                b.flat(q, [(0, 1, 2, 3)], **(kw | {"ao": 0.55} if k == "b" else kw))
        return self

    def ribs(self, at, y0, y1, w, out, back=0.0, skip="b", b=None, **kw):
        """Upright members centred at the given distances: piers, fins, mullions."""
        for s in at:
            self.block(s - w / 2, s + w / 2, y0, y1, out, back, skip, b, **kw)
        return self

    def rails(self, ys, h, out, s0=0.0, s1=None, back=0.0, skip="", b=None, **kw):
        """Level members, each with its foot at one of the heights ys: spandrels, belts, transoms."""
        for y in ys:
            self.block(s0, self.n if s1 is None else s1, y, y + h, out, back, skip, b, **kw)
        return self

    def moulding(self, profile, y=0.0, s0=0.0, s1=None, ends=True, b=None, **kw):
        """A moulding along the wall: profile [(out, up)...] from its lower to its upper edge."""
        b = b or self.b
        s1 = self.n if s1 is None else s1
        for (o0, h0), (o1, h1) in zip(profile, profile[1:]):
            b.flat([self.at(s0, y + h0, o0), self.at(s1, y + h0, o0), self.at(s1, y + h1, o1), self.at(s0, y + h1, o1)], [(0, 1, 2, 3)], **kw)
        if ends:
            g = Polygon([*profile, (min(o for o, _ in profile), profile[-1][1])]).buffer(0)
            for q in getattr(g, "geoms", [g]):
                if q.area < 1e-5:
                    continue
                import mapbox_earcut as earcut

                f = np.asarray(shapely.geometry.polygon.orient(q).exterior.coords)[:-1]
                k = turned(f, earcut.triangulate_float64(f, np.array([len(f)], np.uint32)).reshape(-1, 3))
                for s, flip in ((s0, True), (s1, False)):
                    v = np.array([self.at(s, y + h, o) for o, h in f])
                    nn = np.asarray(self.right) * (-1 if flip else 1)
                    b.add(v, np.tile(nn, (len(f), 1)), k if flip else k[:, ::-1], uv=f, **kw)
        return self

    def frame_(self, s, y0, y1, w, t, out, arch=False, sill=True, b=None, **kw):
        """Raised surround of an opening w metres wide, t metres broad."""
        hole = arched(s, w, y0, y1) if arch else box(s - w / 2, y0, s + w / 2, y1)
        g = (arched(s, w + 2 * t, y0 - (t if sill else 0), y1 + t) if arch else box(s - w / 2 - t, y0 - (t if sill else 0), s + w / 2 + t, y1 + t)).difference(hole)
        return self.poly(g, out, 0.0, b=b or self.d, **kw)

    def disc(self, s, y, r, out, sides=8, b=None, **kw):
        """Boss or medallion: a flat cone on the wall."""
        k = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        q = self.lay(np.stack([s + r * np.cos(k), y + r * np.sin(k)], 1), 0.0)
        v = [*q, self.at(s, y, out)]
        (b or self.d).flat(v, [(i, (i + 1) % sides, sides) for i in range(sides)], **kw)
        return self

    def text(self, s, y, words, cap, out=0.05, b=None, **kw):
        (b or self.d).text(words, self.at(s, y, out), right=self.right, cap=cap, **lit(kw))
        return self

    def awning(self, s0, s1, y, out=1.3, drop=1.1, barrel=True, color=(96, 28, 40), stripes=None, valance=0.2, steps=5, b=None):
        """Canvas over a shopfront: a quarter barrel or a plain slope. stripes: (colour, [(from, to)...] in metres)."""
        b = b or self.d
        k = np.linspace(0, np.pi / 2, steps + 1)
        line = [(out * np.sin(a), y - drop + drop * np.cos(a)) for a in k] if barrel else [(0.0, y), (out, y - drop)]
        line.append((line[-1][0], line[-1][1] - valance))
        cuts = [(s0, s1, color)]
        if stripes:
            cuts, s = [], s0
            for a, c in stripes[1]:
                cuts += [(s, s0 + a, color), (s0 + a, s0 + c, stripes[0])]
                s = s0 + c
            cuts.append((s, s1, color))
        for a, c, col in cuts:
            for (o0, h0), (o1, h1) in zip(line, line[1:]):
                q = [self.at(a, h1, o1), self.at(c, h1, o1), self.at(c, h0, o0), self.at(a, h0, o0)]
                b.flat(q, [(0, 1, 2, 3), (3, 2, 1, 0)], color=col)
        side = [(0.0, y - drop), *[(o, h) for o, h in line[::-1][1:]]]
        for s in (s0, s1):
            v = [self.at(s, h, o) for o, h in side]
            f = tuple(range(len(v)))
            b.flat(v, [f, f[::-1]], color=color)
        return self


def lit(kw):
    """Letters that glow get the material that keeps their colour by night."""
    return kw | {"mat": LIGHTBOX} if kw.get("light") and kw.get("mat", PAINT) in (PAINT, METAL, LAMP) else kw


def rockfaced(b, color):
    """Turns everything built so far of stone in this colour into broken ashlar with uneven courses."""
    for c, uv in zip(b.c, b.uv):
        if c[0, 3] == STONE and np.allclose(c[:, :3], color):
            uv[:, 0] += ROCKFACED


def letters(b, words, at, right, cap, font, weight=None, spacing=0.0, align="center", depth=0.25, color=(200, 60, 48), side=BLACK,
            light=0.0, prog=WITH_LAMPS, mat=PAINT, tube=None, curve=4, back=False):
    """Letters of a big sign as boxes. tube: neon inside the letter's edge, {"inset", "width", "color", "light"}.
    back: also draws the dark back that shows from behind."""
    import mapbox_earcut as earcut

    mat = lit(dict(light=light, mat=mat))["mat"]
    shapes, width = lettering(words, font, weight, cap, spacing, curve)
    at, right, rise = np.asarray(at, float), np.asarray(right, float) / np.linalg.norm(right), np.array([0, 1.0, 0])
    out = np.cross(right, rise)
    x0 = {"left": 0.0, "center": -width / 2, "right": -width}[align]
    put = lambda q, d: at + np.outer(q[:, 0] + x0, right) + np.outer(q[:, 1], rise) + out * d

    def sheet(g, d, flip=False, **kw):
        for poly in getattr(g, "geoms", [g]):
            if poly.is_empty or poly.geom_type != "Polygon" or poly.area < 1e-5:
                continue
            poly = shapely.geometry.polygon.orient(poly)
            rings = [np.asarray(r.coords)[:-1] for r in [poly.exterior, *poly.interiors]]
            f = np.concatenate(rings)
            t = turned(f, earcut.triangulate_float64(f, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3))
            b.add(put(f, d), np.tile(out * (-1 if flip else 1), (len(f), 1)), t[:, ::-1] if flip else t, uv=f - f.min(0), **kw)
            yield rings

    for g in shapes:
        for rings in sheet(g, depth, color=color, light=light, prog=prog, mat=mat):
            for r in rings if side is not None and depth > 0 else ():
                for p, q in zip(r, np.roll(r, -1, 0)):
                    m = (q - p)[1] * right - (q - p)[0] * rise
                    e = np.array([p, q])
                    b.add(np.concatenate([put(e, 0.0), put(e[::-1], depth)]), np.tile(m / max(np.linalg.norm(m), 1e-9), (4, 1)), [(0, 1, 2), (0, 2, 3)], color=side, mat=PAINT)
        if back:
            list(sheet(g, 0.0, True, color=side or BLACK, mat=PAINT))
        if tube:
            line = g.buffer(-tube["inset"], join_style="mitre").boundary.buffer(tube["width"] / 2, quad_segs=1, join_style="mitre", mitre_limit=2)
            list(sheet(line, depth + 0.05, color=tube["color"], light=tube["light"], prog=prog, mat=LIGHTBOX))
    return width


def bent_text(b, words, c, r, middle, y, cap, font, spacing=0.0, gap=0.35, **kw):
    """Letters round a drum of radius r about plan point c, each one flat. middle: angle of the word's middle in degrees
    counter-clockwise from +u, read from outside. gap: width of a space in cap heights."""
    wide = [lettering(k, font, kw.get("weight"), cap)[1] if k != " " else gap * cap for k in words]
    total, x = sum(wide) + spacing * cap * (len(words) - 1), 0.0
    for k, w in zip(words, wide):
        a = np.radians(middle) + (x + w / 2 - total / 2) / r
        if k != " ":
            b.text(k, up((c[0] + r * np.cos(a), c[1] + r * np.sin(a)), y), right=(-np.sin(a), 0, -np.cos(a)), cap=cap, font=font, **lit(kw))
        x += w + spacing * cap
    return b


def turned(f, k):
    """Triangles over flat points, all counter-clockwise."""
    p, q, r = f[k[:, 0]], f[k[:, 1]], f[k[:, 2]]
    cw = (q[:, 0] - p[:, 0]) * (r[:, 1] - p[:, 1]) - (q[:, 1] - p[:, 1]) * (r[:, 0] - p[:, 0]) < 0
    return np.where(cw[:, None], k[:, ::-1], k)


def arched(s, w, y0, y1, rise=None, steps=8):
    """An arched opening centred s metres along a wall. rise: height of the curve, half the width by default."""
    rise = w / 2 if rise is None else rise
    a = np.linspace(0, np.pi, steps + 1)
    return Polygon([(s - w / 2, y0), (s + w / 2, y0), *[(s + np.cos(k) * w / 2, y1 - rise + np.sin(k) * rise) for k in a]])


# Level surfaces and roofs --------------------------------------------------------------------------------------------
def lid(b, shape, y, holes=(), down=False, **kw):
    """A level surface: a ring or a shapely area. y may be a function of (u, v). down: seen from below."""
    import mapbox_earcut as earcut

    g = shape if hasattr(shape, "geom_type") else Polygon(ccw(shape))
    for h in holes:
        g = g.difference(h if hasattr(h, "geom_type") else Polygon(ccw(h)))
    for q in getattr(g, "geoms", [g]):
        if q.is_empty or q.geom_type != "Polygon" or q.area < 1e-4:
            continue
        q = shapely.geometry.polygon.orient(q)
        rings = [np.asarray(r.coords)[:-1] for r in [q.exterior, *q.interiors]]
        f = np.concatenate(rings)
        t = turned(f, earcut.triangulate_float64(f, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3))
        h = np.array([y(*p) for p in f]) if callable(y) else np.full(len(f), float(y))
        n = [0, -1.0, 0] if down else [0, 1.0, 0]
        b.add(np.stack([f[:, 0], h, -f[:, 1]], 1), np.tile(n, (len(f), 1)), t[:, ::-1] if down else t, uv=f - f.min(0), **({"ao": 0.5} if down else {}) | kw)
    return b


LEAFY = 1950.0  # added to both uv of PLANTING it makes solid.frag.glsl draw the small leaves of a clipped shrub


def shrub(b, at, profile, sides=10, color=(48, 66, 38), rough=0.05, seed=1):
    """A clipped or close-grown evergreen: a solid of revolution with small leaves and a slightly uneven skin. at: its foot as
    (right, up, back), profile: (radius, height) from the bottom up."""
    pr, a = np.asarray(profile, float), np.arange(sides + 1) * 2 * np.pi / sides
    r = pr[:, :1] * (1 + rough * np.random.default_rng(seed).normal(size=(len(pr), sides + 1)))
    r[:, -1] = r[:, 0]
    t = np.gradient(pr, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    high = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))])
    flat = np.ones(sides + 1)
    p = np.stack([r * np.cos(a), pr[:, 1:] * flat, r * np.sin(a)], 2) + np.asarray(at, float)
    n = np.stack([t[:, 1:] * np.cos(a), -t[:, :1] * flat, t[:, 1:] * np.sin(a)], 2)
    uv = np.stack([np.tile(a * pr[:, 0].max(), (len(pr), 1)), high[:, None] * flat], 2) + LEAFY
    k = (np.arange(len(pr) - 1)[:, None] * (sides + 1) + np.arange(sides)).ravel()
    w = sides + 1
    b.add(p.reshape(-1, 3), n.reshape(-1, 3), np.concatenate([np.stack([k, k + w, k + w + 1], 1), np.stack([k, k + w + 1, k + 1], 1)]), uv=uv.reshape(-1, 2), color=color, mat=PLANTING)


def ball(r, n=6):
    """Profile of a clipped ball that touches the ground of its own axes."""
    return [(r * np.cos(q), r + r * np.sin(q)) for q in np.linspace(-np.pi / 2, np.pi / 2, n + 1)]


def grasses(S, plan, high=0.95, pitch=0.5, color=(140, 126, 90), seed=5):
    """A bed of tall ornamental grass: a dense low mass for the look from afar, and in the fine mesh a fountain of thin bent
    blades to every half metre."""
    rng = np.random.default_rng(seed)
    g = Polygon(plan).buffer(-0.3, join_style="mitre")
    if g.is_empty:
        return
    color = np.asarray(color, float)
    heart = dict(color=color * 0.6, mat=PLANTING)
    lid(S.b, g.buffer(-0.2, join_style="mitre"), lambda u, v: float(S.ground([(u, v)])[0]) + high * 0.34, **heart)
    r, t = ccw(g), ccw(g.buffer(-0.2, join_style="mitre"))
    if len(r) == len(t):
        t = np.roll(t, -int(np.argmin(np.linalg.norm(t - r[0], axis=1))), 0)
        y, z = S.ground(r), S.ground(t) + high * 0.34
        for i in range(len(r)):
            j = (i + 1) % len(r)
            S.b.flat([up(r[i], y[i]), up(r[j], y[j]), up(t[j], z[j]), up(t[i], z[i])], [(0, 1, 2, 3)], **(heart | {"color": color * 0.45}))
    x0, y0, x1, y1 = g.bounds
    u, v = np.meshgrid(np.arange(x0, x1, pitch), np.arange(y0, y1, pitch * 0.87))
    u[1::2] += pitch / 2
    p = np.stack([u, v], 2).reshape(-1, 2) + rng.normal(0, pitch * 0.13, (u.size, 2))
    p = np.repeat(p[shapely.contains_xy(g, p[:, 0], p[:, 1])], 14, 0)  # 14 blades to a tuft
    n = len(p)
    tuft = np.repeat(rng.uniform(0.8, 1.15, (n // 14, 2)), 14, 0)
    a, far = rng.uniform(0, 2 * np.pi, n), np.sqrt(rng.random(n))
    o, side = np.stack([np.cos(a), np.sin(a)], 1), np.stack([-np.sin(a), np.cos(a)], 1)
    h, reach = high * tuft[:, 0] * rng.uniform(0.8, 1.1, n) * (1.05 - 0.25 * far), high * 0.55 * far
    foot = S.ground(p)
    at = lambda s, w, y: np.stack([(p + o * (reach * s)[:, None] + side * w)[:, 0], foot + h * y, -(p + o * (reach * s)[:, None] + side * w)[:, 1]], 1)
    v = np.stack([at(0.12, -0.02, 0.0), at(0.12, 0.02, 0.0), at(0.42, -0.021, 0.68), at(0.42, 0.021, 0.68), at(1.0, 0.0, 1.0)], 1)
    n3 = np.stack([o[:, 0] * 0.5, np.full(n, 0.85), -o[:, 1] * 0.5], 1)
    k = np.array([(0, 1, 3), (0, 3, 2), (2, 3, 4)])
    shade = np.array([0.4, 0.4, 0.9, 0.9, 1.25])[None, :, None] * tuft[:, 1][:, None, None]
    S.d.add(v.reshape(-1, 3), np.repeat(n3, 5, 0), (np.arange(n)[:, None, None] * 5 + np.concatenate([k, k[:, ::-1]])).reshape(-1, 3), color=np.clip(color * shade, 0, 255).reshape(-1, 3), mat=PLANTING)


class Stalls:
    """The painted top deck of a car park. The rows are cut out of the deck, so that nothing lies on top of anything else;
    the lines themselves are drawn by the material. rows keeps them for the cars: noses from, to, the way out, number."""

    def __init__(self, S, y, lamps=(), high=8.0, lux=21.0, **skin):
        """y: a height or a function of (u, v). lamps: plan points of masts this high, with so much light right under them.
        skin: colour of the deck."""
        self.S, self.lamps, self.taken, self.rows = S, np.asarray(lamps, float).reshape(-1, 2), [], []
        self.y = y if callable(y) else lambda u, v: float(y)
        self.skin = skin | (dict(light=self.pool, prog=WITH_LAMPS) if len(self.lamps) else {})
        self.high, self.lux, self.shine = high, lux, 0.28 / np.pi / 1000  # what grey concrete makes of a lux, in kcd/m2

    def pool(self, pos):
        """Lamplight on the deck."""
        d2 = ((np.asarray(pos)[:, None, [0, 2]] - self.lamps * [1, -1]) ** 2).sum(2) / self.high**2
        return (self.lux * (1 + d2) ** -1.5).sum(1) * self.shine

    def row(self, a, c, n, deep=5.4, lean=0.0, both=False):
        """n stalls between a and c, where the noses of the cars are, deep metres long to the left of that line; both: a second
        row on the right. lean: how far the lines drift along the row on their way out."""
        a, c = np.asarray(a, float), np.asarray(c, float)
        t = (c - a) / np.linalg.norm(c - a)
        out, pitch, edge = np.array([-t[1], t[0]]) * deep + t * lean, np.linalg.norm(c - a) / n, 0.14
        parts = max(1, round(n / 2)) if len(self.lamps) else 1
        s = np.linspace(-edge, n * pitch + edge, parts + 1)
        for o, head, foot in ((out, 5.2, 10.4), (-out, 5.2, 0.0)) if both else ((out, 20.0, 25.2),):
            plan = np.concatenate([a + np.outer(s, t), a + np.outer(s, t) + o])
            uv = np.stack([np.tile(s / pitch * 2.6 + 2.6, 2), np.repeat([head, foot], parts + 1)], 1)
            m = parts + 1
            f = [q for k in range(parts) for q in ((k, k + 1, k + 1 + m), (k, k + 1 + m, k + m))]
            f = f if foot > head else [q[::-1] for q in f]
            self.S.b.add(np.array([up(p, self.y(*p)) for p in plan]), np.tile([0, 1.0, 0], (2 * m, 1)), f, uv=uv, mat=STALLS, **self.skin)
            self.taken.append(Polygon([plan[0], plan[parts], plan[-1], plan[m]]).buffer(0))
            self.rows.append((a, c, o, n))
        return self

    def line(self, pts, closed=False):
        """One painted line, for islands and arrows: a strip of deck with a line in its middle."""
        p = [np.asarray(q, float) for q in pts]
        for a, c in zip(p, p[1:] + (p[:1] if closed else [])):
            t = (c - a) / np.linalg.norm(c - a)
            n = np.array([-t[1], t[0]]) * 0.3
            v = [up(q, self.y(*q) + 0.02) for q in (a - n, c - n, c + n, a + n)]
            self.S.d.add(np.array(v), np.tile([0, 1.0, 0], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(2.3, 50), (2.3, 50), (2.9, 50), (2.9, 50)], mat=STALLS, **self.skin)
        return self

    def deck(self, shape, holes=(), mat=CONCRETE, cell=5.0):
        """The rest of the deck round the rows; under lamps in squares, so that their light can fall off."""
        area = lambda q: q if hasattr(q, "geom_type") else Polygon(ccw(q))
        whole = area(shape).difference(shapely.union_all([area(h) for h in holes]))
        g = whole.difference(shapely.union_all(self.taken))
        lid(self.S.b, whole, lambda u, v: self.y(u, v) - 0.12, mat=mat, **self.skin)  # behind the hairlines between the pieces
        x0, y0, x1, y1 = g.bounds
        nx, ny = (int(np.ceil((x1 - x0) / cell)), int(np.ceil((y1 - y0) / cell))) if len(self.lamps) else (1, 1)
        for x in np.linspace(x0, x1, nx + 1)[:-1]:
            for y in np.linspace(y0, y1, ny + 1)[:-1]:
                lid(self.S.b, g.intersection(box(x, y, x + (x1 - x0) / nx, y + (y1 - y0) / ny)), self.y, mat=mat, **self.skin)
        return self


def sector(b, c, profile, angles, smooth=True, **kw):
    """Part of a solid of revolution about plan point c. profile: [(radius, height)...] with the outside on its right hand,
    angles: degrees counter-clockwise from +u. uv runs round the drum and along the profile."""
    pr, k = np.asarray(profile, float), np.radians(np.asarray(angles, float))
    cu, su = np.cos(k), np.sin(k)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pr, axis=0), axis=1))])
    m = len(k)
    for i, ((r0, y0), (r1, y1)) in enumerate(zip(pr, pr[1:])):
        L = max(along[i + 1] - along[i], 1e-9)
        n = np.array([(y1 - y0) / L, (r0 - r1) / L])
        rm = max(r0, r1)
        pos = np.concatenate([np.stack([c[0] + r * cu, np.full(m, y), -(c[1] + r * su)], 1) for r, y in ((r0, y0), (r1, y1))])
        nrm = np.tile(np.stack([n[0] * cu, np.full(m, n[1]), -n[0] * su], 1), (2, 1))
        uv = np.concatenate([np.stack([(k - k[0]) * rm, np.full(m, along[j])], 1) for j in (i, i + 1)])
        a = np.arange(m - 1)
        tri = np.concatenate([np.stack([a, a + 1, a + m + 1], 1), np.stack([a, a + m + 1, a + m], 1)])
        if r1 < 1e-6:
            tri = tri[: m - 1]
        b.add(pos, nrm, tri, uv=uv, **kw)
    return b


def upright(b, ring, y0, y1, inward=False, closed=True, **kw):
    """Plain walls along a plan; inward: seen from inside."""
    r = np.asarray(ccw(ring) if closed else ring, float)
    q = np.roll(r, -1, 0) if closed else r[1:]
    for a, c in zip(r, q):
        a, c = (c, a) if inward else (a, c)
        b.wall((a[0], -a[1]), (c[0], -c[1]), y0, y1, **kw)
    return b


def roof(b, ring, y, parapet=0.9, thick=0.35, color=GRAVEL, wall=PRECAST, mat=MATTE, coping=None, out=0.05, holes=()):
    """Flat roof at height y behind a parapet. Draws the parapet's inner side and coping; the outer face is the wall below,
    which must reach y + parapet."""
    r = ccw(ring)
    inner = grow(r, -thick)
    lid(b, inner, y, holes, color=color, ao=0.92)
    upright(b, inner, y, y + parapet, inward=True, color=wall, mat=mat, ao=0.8)
    return sweep(b, r, [(-thick, 0.0), (-thick, 0.08), (out, 0.08), (out, 0.0), (0.0, 0.0)], y + parapet, color=coping or wall, mat=mat)


def solid(b, ring, y0, y1, top=True, bottom=False, top_kw=None, **kw):
    """A plain block over a plan."""
    upright(b, ring, y0, y1, **kw)
    if top:
        lid(b, ring, y1, **(kw | (top_kw or {})))
    if bottom:
        lid(b, ring, y0, down=True, **kw)
    return b


def urn(b, p, y, h=1.3, color=(212, 200, 172), sides=8, **kw):
    """Terracotta urn on a parapet."""
    r = h * 0.3
    prof = [(r * 0.55, 0), (r * 0.55, h * 0.12), (r * 0.25, h * 0.2), (r * 0.95, h * 0.42), (r, h * 0.55), (r * 0.72, h * 0.72), (r * 0.8, h * 0.78), (r * 0.3, h * 0.86), (r * 0.22, h * 0.94), (0.0, h)]
    return b.lathe(prof, center=up(p, y), sides=sides, color=color, mat=STONE, **kw)


def lattice(b, a, c, y0, y1, bay=2.0, rows=2, w=0.12, depth=0.0, out=(0, 0), color=(26, 26, 28), mat=PAINT):
    """A steel frame with crossed braces from plan point a to c. depth: a second frame that far behind, tied to the first."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    n = max(1, int(round(np.linalg.norm(c - a) / bay)))
    o = np.asarray(out, float)
    kw = {"color": color, "mat": mat}
    ys = np.linspace(y0, y1, rows + 1)
    for back in (0.0, depth) if depth else (0.0,):
        q = [a + (c - a) * k / n + o * back for k in range(n + 1)]
        for y in ys:
            b.beam(up(q[0], y), up(q[-1], y), w, w, **kw)
        for k in range(n + 1):
            b.beam(up(q[k], y0), up(q[k], y1), w, w, up=(1, 0, 0), **kw)
        for k in range(n):
            for i in range(rows):
                p, r = (q[k], q[k + 1]) if (k + i) % 2 else (q[k + 1], q[k])
                b.beam(up(p, ys[i]), up(r, ys[i + 1]), w * 0.7, w * 0.7, **kw)
    if depth:
        for k in range(n + 1):
            p = a + (c - a) * k / n
            for y in ys:
                b.beam(up(p, y), up(p + o * depth, y), w * 0.7, w * 0.7, **kw)
            for i in range(rows):
                b.beam(up(p, ys[i]), up(p + o * depth, ys[i + 1]), w * 0.6, w * 0.6, **kw)
    return b


def flood(y0, y1, level, top=0.15):
    """Light of floodlights standing at the foot of a wall: strongest low down, fading upwards. kcd/m2."""
    def f(p):
        t = np.clip((p[:, 1] - y0) / (y1 - y0), 0, 1)
        return level * (top + (1 - top) * (1 - t) ** 1.6)
    return f


def spread(a, c, n, ends=True):
    """n evenly spaced numbers from a to c; without ends: the middles of n equal parts."""
    return list(np.linspace(a, c, n)) if ends else [a + (c - a) * (k + 0.5) / n for k in range(n)]
