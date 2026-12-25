"""Parts for the buildings between the towers, on top of the common kit in models/arch.py.

Every building is drawn in its own axes: u runs along its frame to the east, v to the north, heights are metres above its
own ground. A Face is one side of it, drawn as an elevation: s metres from its left end seen from outside, h metres up,
`out` metres in front of the wall line. Whole quads are built from arrays, because a row of forty brackets is one thought.
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE.parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from arch import Frame, arch_shape, hip, awning, ccw, cut_wall, equipment, flag, grow, mast, railing, slopes, spire, stairs, sweep, up, walls  # noqa: E402,F401
from mesh_format import (BRICK, CHURCH, CIVIC, CLADDING, CONCRETE, CORRUGATED, FLATS, GLASS, HOTEL, HOUSE, LAMP, LATTICE, MATTE, METAL, OFFICE, PAINT, PARKING,  # noqa: E402,F401
                         ONE_ROOM, PLANTING, POOL, SHOP, SIGN, STONE, TURF, WAREHOUSE, WITH_LAMPS, WITH_POWER, WOOD, MeshBuilder, lettering)

UP = np.array([0.0, 1.0, 0.0])
DARK = (30, 31, 33)
LOBBY, TABLES = 0.8, 0.59  # seeds that give a known room behind shop glass cream walls, a restaurant ochre ones


def quads(b, p, uv=None, **kw):
    """Flat four-cornered faces, (n, 4, 3) scene points counter-clockwise from outside, each with its own normal."""
    p = np.asarray(p, float).reshape(-1, 4, 3)
    n = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
    m = np.linalg.norm(n, axis=1)
    ok = m > 1e-7
    if not ok.any():
        return b
    p, n = p[ok], n[ok] / m[ok][:, None]
    if uv is None:
        t = np.stack([n[:, 2], 0 * m[ok], -n[:, 0]], 1)
        long = np.linalg.norm(t, axis=1)
        t = np.where((long < 1e-3)[:, None], [1.0, 0, 0], t / np.maximum(long, 1e-9)[:, None])
        w = np.cross(n, t)
        uv = np.stack([np.einsum("nki,ni->nk", p, t), np.einsum("nki,ni->nk", p, w)], -1)
        uv = uv - np.floor(uv.reshape(-1, 2).min(0) / 1.2) * 1.2
    else:
        uv = np.asarray(uv, float).reshape(-1, 4, 2)[ok]
    k = np.arange(len(p))[:, None] * 4
    tri = np.concatenate([k + [0, 1, 2], k + [0, 2, 3]])
    for key in ("ao", "light"):  # one value per quad is allowed
        if np.ndim(kw.get(key)) == 1 and len(kw[key]) == len(ok):
            kw = kw | {key: np.repeat(np.asarray(kw[key])[ok], 4)}
    return b.add(p.reshape(-1, 3), np.repeat(n, 4, 0), tri, uv=uv.reshape(-1, 2), **kw)


def seal(m, above=4.5, least=0.3):
    """Lets the flat four-cornered faces of a mesh overlap their neighbours by a hair, so that no daylight shows through the joints.

    Walls are put together from many pieces whose corners do not meet, and a bundle stores positions in steps of a few
    millimetres, which left dotted lines of bright sky. above: only faces that reach this far over their ground, because
    lower down there is no sky behind them and two colours in one plane would flicker underfoot; least: narrower strips stay.
    """
    q = np.concatenate([p[:, :3] for p in m.p])
    by, first = 1.4 * (q.max(0) - q.min(0)).max() / 65535, 0
    for k, (p, g, tri) in enumerate(zip(m.p, m.g, m.i)):
        own, first = tri - first, first + len(p)
        if len(p) % 4 or len(tri) != len(p) // 2 or (own // 4 != own[:, :1] // 4).any():
            continue
        q = p[:, :3].reshape(-1, 4, 3)
        edge = np.roll(q, -1, 1) - q
        long = np.linalg.norm(edge, axis=2)
        ok = (long.min(1) > least) & (q[:, :, 1].max(1) > g[::4, 3] / 2 - 32.5 + above)
        way = edge / np.maximum(long, 1e-9)[..., None]
        q = q + by * (np.roll(way, 1, 1) - way) * ok[:, None, None]
        m.p[k] = np.concatenate([q.reshape(-1, 3), p[:, 3:]], 1)
    return m


def lot(b, part, cell, cols=1):
    """Moves what was drawn last to other cells of its window pattern.

    The shader draws by cell which rooms are lit and which blinds are down: windows drawn one by one would all be cell
    nought and light up together. Whole steps of six keep the panes of one shop together; the numbers stay small enough
    for the packed uv and below 1024, where stone changes its pattern.
    """
    bay, storey = b.presets[part - 1][:2]
    room = int((900.0 / bay - cols) / 6)
    b.uv[-1] = b.uv[-1] + [6 * (cell[0] % room) * bay if room > 0 else 0.0, cell[1] * storey]
    return b


def small_stones(b, k=1.5, first=0):
    """Stone walls drawn since `first` in blocks k times smaller than the shared pattern's 1.2 by 0.6 metres; windows stay as they are."""
    again = {}
    for i in range(first, len(b.uv)):
        ours = b.c[i][:, 3] == STONE
        if not ours.any() or b.uv[i][ours].max() > 1024:
            continue
        part = int(b.p[i][0, 3])
        if part:
            v = b.presets[part - 1]
            if part not in again:
                v2 = tuple(float(np.float32(x * k)) if j < 8 or j == 11 else x for j, x in enumerate(v))
                if v2 not in b.presets:
                    b.presets.append(v2)
                again[part] = b.presets.index(v2) + 1
            b.p[i][:, 3] = again[part]
            first_, last = np.floor(b.uv[i][:, 0].min() / v[0] + 1e-3), np.ceil(b.uv[i][:, 0].max() / v[0] - 1e-3)
            b.uv[i][:, 0] -= (first_ - first_ % max(1, int(900 / k / v[0] - last + first_))) * v[0]  # stays below 1024, see lot()
        b.uv[i] = np.where(ours[:, None], b.uv[i] * k, b.uv[i])
    return b


def grooved(b, first, step=0.41):
    """Plain stone walls drawn since `first` get level grooves every `step` metres: the marked uv of solid.frag.glsl."""
    for i in range(first, len(b.uv)):
        ours = (b.c[i][:, 3] == STONE) & (b.p[i][:, 3] == 0)
        b.uv[i] = np.where(ours[:, None], b.uv[i] * [0.66 / (2.2 * step), 0.375 / step] + [0, 1024], b.uv[i])
    return b


def craggy(b, first=0, scale=(1.0, 1.0), look=None):
    """Plain stone walls drawn since `first` become rock-faced ashlar: the marked uv of solid.frag.glsl.

    There four uneven courses fill 0.9 m; scale (along, up): how many times smaller the stones are here. look: only walls of
    this colour, brighter and darker shades of it included.
    """
    for i in range(first, len(b.uv)):
        ours = (b.c[i][:, 3] == STONE) & (b.p[i][:, 3] == 0) & (b.uv[i].max(1) < 1024 / max(scale))
        if look:
            hue = b.c[i][:, :3] / np.maximum(b.c[i][:, :1], 1)
            ours &= np.abs(hue - np.array(look["color"]) / look["color"][0]).max(1) < 0.004
        b.uv[i] = np.where(ours[:, None], b.uv[i] * scale + [1024, 0], b.uv[i])
    return b


def backs(b, first, out, thick, **look):
    """Closes letters that stand free on a roof: the fronts drawn since `first` (they look along `out`) once more, turned round."""
    out = np.asarray(out, float)
    for i in range(first, len(b.p)):
        if (b.n[i] @ out).min() > 0.999:
            start = b.count  # the triangles of a piece count from the first vertex of the whole mesh
            b.add(b.p[i][:, :3] - out * thick, -b.n[i], (b.i[i] - b.i[i].min())[:, ::-1], **look)
            assert b.count - start == len(b.p[i]) and b.i[i].max() - b.i[i].min() < len(b.p[i])
    return b


def offset(line, d):
    """An open line of a plan moved d metres outwards (left to right seen from outside) with mitred corners."""
    p = np.asarray(line, float)
    e = np.diff(p, axis=0)
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    n = np.stack([e[:, 1], -e[:, 0]], 1)
    a, c = np.concatenate([n[:1], n]), np.concatenate([n, n[-1:]])
    return p + (a + c) * d / np.maximum(1 + np.sum(a * c, 1, keepdims=True), 0.25)


def run(b, line, profile, h, caps=True, **kw):
    """A moulding along an open line of a plan. profile: [(out, up)...] in metres, underside first; ends closed by caps."""
    pr = np.asarray(profile, float)
    rows = [np.array([up(q, h + y) for q in offset(line, o)]) for o, y in pr]
    p = [np.stack([lo[:-1], lo[1:], hi[1:], hi[:-1]], 1) for lo, hi in zip(rows, rows[1:])]
    shade = np.repeat([0.55 if o1 > o0 + 1e-6 and abs(y1 - y0) < 0.6 * (o1 - o0) else 1.0 for (o0, y0), (o1, y1) in zip(pr, pr[1:])], len(line) - 1)
    quads(b, np.concatenate(p), **({"ao": shade} | kw))
    if caps:
        g = shapely.Polygon(np.concatenate([pr, [[min(0, pr[:, 0].min()), pr[-1, 1]], [min(0, pr[:, 0].min()), pr[0, 1]]]])).buffer(0)
        for side, (p0, p1) in enumerate(((line[0], line[1]), (line[-1], line[-2]))):
            t = np.subtract(p1, p0) / np.linalg.norm(np.subtract(p1, p0))
            f = Face(b, b, p0, np.add(p0, t))
            o = f.o if side == 0 else -f.o
            flatten(b, g, lambda q: np.stack([p0[0] + o[0] * q[:, 0], h + q[:, 1], -(p0[1] + o[1] * q[:, 0])], 1), np.array([-t[0], 0, t[1]]), side == 1, **kw)
    return b


def flatten(b, shape, place, normal, turn=False, **kw):
    """Fills a flat shape. place: (n, 2) points of the shape to scene points; normal: one, or a function of those points;
    turn: the shape is seen from behind."""
    import mapbox_earcut as earcut

    for g in getattr(shape, "geoms", [shape]):
        if g.is_empty or g.geom_type != "Polygon" or g.area < 1e-6:
            continue
        g = shapely.geometry.polygon.orient(g)
        rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
        q = np.concatenate(rings)
        t = earcut.triangulate_float64(q, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        a, c, d = q[t[:, 0]], q[t[:, 1]], q[t[:, 2]]
        cw = ((c[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (c[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0]) < 0) != turn
        b.add(place(q), normal(q) if callable(normal) else np.tile(normal, (len(q), 1)), np.where(cw[:, None], t[:, ::-1], t), uv=q - np.floor(q.min(0) / 1.2) * 1.2, **kw)
    return b


class Face:
    """One side of a building seen as an elevation, see the head of this file. b: seen from afar, d: seen from near."""

    def __init__(self, b, d, a, c, low=None):
        self.b, self.d = b, d
        self.a, self.c = np.asarray(a, float), np.asarray(c, float)
        self.L = float(np.hypot(*(self.c - self.a)))
        self.t = (self.c - self.a) / self.L
        self.o = np.array([self.t[1], -self.t[0]])
        self.right = np.array([self.t[0], 0.0, -self.t[1]])
        self.away = np.array([self.o[0], 0.0, -self.o[1]])
        self._low = low

    def low(self, s, out=1.2):
        """Height of the pavement in front of the wall, above the building's own ground."""
        return self._low(*(self.a + self.t * s + self.o * out)) if self._low else 0.0

    def lowest(self, s0, s1):
        return min(self.low(s) for s in np.linspace(s0, s1, 5))

    def highest(self, s0, s1):
        return max(self.low(s) for s in np.linspace(s0, s1, 5))

    def plan(self, s, out=0.0):
        q = self.a + self.t * s + self.o * out
        return (float(q[0]), float(q[1]))

    def at(self, s, h, out=0.0):
        """Scene points of an elevation; numbers or arrays."""
        s, h, out = np.broadcast_arrays(np.asarray(s, float), np.asarray(h, float), np.asarray(out, float))
        return np.stack([self.a[0] + s * self.t[0] + out * self.o[0], h, -(self.a[1] + s * self.t[1] + out * self.o[1])], -1)

    def sub(self, s0, s1, out=0.0):
        """Part of this side as a side of its own, moved out by `out`."""
        return Face(self.b, self.d, self.plan(s0, out), self.plan(s1, out), self._low)

    # Walls ---------------------------------------------------------------------------------------------------------
    def rubble(self, h0, h1, holes=(), s0=0.0, s1=None, out=0.0, seed=1, course=0.2, wide=(0.35, 0.9), high=0.1, thin=0.12, fine=True, **look):
        """The single stones of a rock-faced wall, standing out of it. holes: openings and dressed stone to keep clear."""
        found = lay_stones(s0, self.L if s1 is None else s1, h0, h1, holes, seed, course, wide, high, thin)
        rough_stones(self.d if fine else self.b, lambda s, h, o: (self.at(s, h, out + o), self.right, self.away), found, seed, **look)
        return self

    def wall(self, s0, s1, h0, h1, out=0.0, fine=False, **kw):
        """Plain wall; its courses run on from one piece to the next."""
        self.blocks([(s0, s1, h0, h1)], out, faces="f", fine=fine, **kw)
        return self

    def win(self, s0, s1, h0, h1, rows, cols, win, out=0.0, fine=False, cell=None, **kw):
        """Wall with rows x cols windows. win: keywords of MeshBuilder.glazing; cell: see lot()."""
        b = self.d if fine else self.b
        n = lambda x: max(0.05, round(x / 0.05) * 0.05)
        part = b.glazing(**({"bay": n((s1 - s0) / cols), "storey": n((h1 - h0) / rows)} | win))
        p, q = self.plan(s0, out), self.plan(s1, out)
        b.wall((p[0], -p[1]), (q[0], -q[1]), h0, h1, part=part, cols=cols, rows=rows, **kw)
        plain = win.get("shop") or win.get("deck") or win.get("level") == 0.0
        lot(b, part, ((0, 0) if plain else (self.lot(s0), 0)) if cell is None else cell, cols)
        return self

    def lot(self, s, h=0.0):
        """A number that differs from window to window of a building and stays the same from build to build."""
        return int(abs(s * 3.1 + h * 5.3 + self.a[0] * 7.7 + self.a[1] * 2.3) * 4)

    def pane(self, s0, s1, h0, h1, out=0.0, mull=(0, 0), fine=False, bar=0.035, color=(120, 120, 118), mat=MATTE, ao=1.0, **win):
        """One sheet of framed glass that fills its place. mull: how many lights across and up."""
        w, h = s1 - s0, h1 - h0
        m = (w / mull[0] if mull[0] > 1 else 0, h / mull[1] if mull[1] > 1 else 0)
        if "cell" not in win and not win.get("shop") and win.get("level") != 0.0:
            win["cell"] = (self.lot(s0, h0), int(abs(h0) * 1.9) % 31)
        cell = win.pop("cell", (0, 0))
        known = win.get("shop") and win.get("use", OFFICE) >= ONE_ROOM
        # Bars are counted from the middle of a pane, so an odd number across needs the grid moved by half a light.
        if mull[0] > 1 and (mull[0] % 2 or known):
            self.pane_odd(s0, s1, h0, h1, out, mull, fine, bar, win, color, mat, ao, cell)
        else:
            self.win(s0, s1, h0, h1, 1, 1, dict(w=w, h=h, recess=0.0, mull=m, bar=bar) | win, out=out, fine=fine, cell=cell, color=color, mat=mat, ao=ao)
        return self.along(s0, fine) if known else self

    def along(self, s, fine=False):
        """Lets the glass drawn last show its own stretch of the one long room behind the wall, see ONE_ROOM."""
        b = self.d if fine else self.b
        bay = b.presets[int(b.p[-1][0, 3]) - 1][0]
        b.uv[-1] = b.uv[-1] + [round(max(s, 0.0) / bay) * bay, 0]
        return self

    def pane_odd(self, s0, s1, h0, h1, out, mull, fine, bar, win, color, mat, ao, cell):
        """An odd number of lights: one cell per light, each framed by half a bar."""
        w = (s1 - s0) / mull[0]
        m = (0, (h1 - h0) / mull[1] if mull[1] > 1 else 0)
        self.win(s0, s1, h0, h1, 1, mull[0], dict(w=w, h=h1 - h0, recess=0.0, mull=m, bar=bar * 0.7) | win, out=out, fine=fine, cell=cell, color=color, mat=mat, ao=ao)

    def blocks(self, rects, out, back=0.0, faces="flrtb", fine=False, soft=0.55, **kw):
        """Bodies standing on the wall: rects [(s0, s1, h0, h1)...], from `back` to `out` metres in front of it.

        faces: f front, l left, r right, t top, b underside, i the inner side at the back. soft: how open to the sky the
        underside is.
        """
        r = np.asarray(rects, float).reshape(-1, 4)
        if not len(r):
            return self
        s0, s1, h0, h1 = r.T
        o, k = np.broadcast_to(np.asarray(out, float), s0.shape), np.broadcast_to(np.asarray(back, float), s0.shape)
        P = lambda *q: np.stack([self.at(*x) for x in q], 1)
        base = np.floor(min(h0.min(), 0) / 2.4) * -2.4
        U = lambda *q: np.stack([np.stack(np.broadcast_arrays(x, y), -1) for x, y in q], 1)
        want = {
            "f": (P((s0, h0, o), (s1, h0, o), (s1, h1, o), (s0, h1, o)), U((s0, h0 + base), (s1, h0 + base), (s1, h1 + base), (s0, h1 + base)), 1.0),
            "l": (P((s0, h0, k), (s0, h0, o), (s0, h1, o), (s0, h1, k)), U((k * 0, h0 + base), (o - k, h0 + base), (o - k, h1 + base), (k * 0, h1 + base)), 0.9),
            "r": (P((s1, h0, o), (s1, h0, k), (s1, h1, k), (s1, h1, o)), U((k * 0, h0 + base), (o - k, h0 + base), (o - k, h1 + base), (k * 0, h1 + base)), 0.9),
            "t": (P((s0, h1, o), (s1, h1, o), (s1, h1, k), (s0, h1, k)), U((s0, k * 0), (s1, k * 0), (s1, o - k), (s0, o - k)), 1.0),
            "b": (P((s0, h0, k), (s1, h0, k), (s1, h0, o), (s0, h0, o)), U((s0, k * 0), (s1, k * 0), (s1, o - k), (s0, o - k)), soft),
            "i": (P((s1, h0, k), (s0, h0, k), (s0, h1, k), (s1, h1, k)), U((s0, h0 + base), (s1, h0 + base), (s1, h1 + base), (s0, h1 + base)), 0.85),
        }
        shift = -np.floor(min(s0.min(), 0) / 1.2) * 1.2
        p = np.concatenate([want[f][0] for f in faces])
        uv = np.concatenate([want[f][1] + [shift if f in "ftbi" else 0, 0] for f in faces])
        ao = np.concatenate([np.full(len(s0), want[f][2]) for f in faces]) * kw.pop("ao", 1.0)
        quads(self.d if fine else self.b, p, uv, ao=ao, **kw)
        return self

    def hollow(self, s0, s1, h0, h1, depth, sides="lrtb", fine=False, **kw):
        """The four inner sides of an opening that goes `depth` metres into the wall."""
        c = {"l": [(s0, h0, 0), (s0, h0, -depth), (s0, h1, -depth), (s0, h1, 0)], "r": [(s1, h0, -depth), (s1, h0, 0), (s1, h1, 0), (s1, h1, -depth)],
             "t": [(s0, h1, -depth), (s1, h1, -depth), (s1, h1, 0), (s0, h1, 0)], "b": [(s0, h0, 0), (s1, h0, 0), (s1, h0, -depth), (s0, h0, -depth)]}
        shade = {"l": 0.75, "r": 0.75, "t": 0.5, "b": 0.8}
        p = [[self.at(*q) for q in c[k]] for k in sides]
        quads(self.d if fine else self.b, p, **({"ao": np.array([shade[k] for k in sides])} | kw))
        return self

    def bays(self, h0, h1, rows, groups, module, win, deep=0.25, ends=None, wall=None, fill=None, sill=None, head=None, s0=0.0, s1=None, close="tb", out=0.0):
        """Upright piers with window strips set back between them: the usual front of 1900 to 1930.

        groups: number of windows in each strip; module: metres per window; ends: width of both outer piers, otherwise
        all piers share what the strips leave. fill: look of the strips (spandrels). sill, head: (height, out, look) of
        the stones under and over each row. close: t and b shut the hollow at its top and bottom. Returns (strips, piers).
        """
        s1 = self.L if s1 is None else s1
        n = len(groups)
        wide = [g * module for g in groups]
        rest = (s1 - s0) - sum(wide)
        gaps = [rest / (n + 1)] * (n + 1) if ends is None else [ends, *[(rest - 2 * ends) / max(n - 1, 1)] * (n - 1), ends]
        strips, piers, s = [], [], s0
        for k in range(n):
            piers.append((s, s + gaps[k]))
            s += gaps[k]
            strips.append((s, s + wide[k]))
            s += wide[k]
        piers.append((s, s1))
        piers = [q for q in piers if q[1] - q[0] > 0.02]
        self.blocks([(p, q, h0, h1) for p, q in piers], out, out - deep, faces="flr" if deep else "f", **wall)
        for g, (p, q) in zip(groups, strips):
            self.win(p, q, h0, h1, rows, g, win, out=out - deep, **({"ao": 0.88} | (fill or wall)))
        if deep and close:
            for k in close:
                y = h1 if k == "t" else h0
                self.blocks([(p, q, y, y) for p, q in strips], out, out - deep, faces="b" if k == "t" else "t", **(fill or wall))
        step = (h1 - h0) / rows
        for course, over in ((sill, False), (head, True)):
            if course:
                t, d, look = course
                y = [h0 + (r + 0.5) * step + win.get("lift", 0.0) + (win["h"] / 2 if over else -win["h"] / 2 - t) for r in range(rows)]
                self.blocks([(p, q, k, k + t) for p, q in strips for k in y], out - deep + d, out - deep, faces="ftb", fine=True, **look)
        return strips, piers

    # Openings ------------------------------------------------------------------------------------------------------
    def cut(self, holes, h0, h1, depth=0.35, s0=0.0, s1=None, out=0.0, reveal=None, **kw):
        """Wall with openings of any shape, given as shapely polygons in (s, h)."""
        s1 = self.L if s1 is None else s1
        moved = [shapely.affinity.translate(g, -s0, 0) for g in holes]
        cut_wall(self.b, self.plan(s0, out), self.plan(s1, out), h0, h1, moved, depth, reveal=reveal, **kw)
        return self

    def sheet(self, shape, out, back=None, fine=False, side=None, **kw):
        """A flat shape in (s, h) standing `out` metres in front; with `back` its edges are drawn from there."""
        b = self.d if fine else self.b
        flatten(b, shape, lambda q: self.at(q[:, 0], q[:, 1], out), self.away, **kw)
        if back is not None:
            look = kw if side is None else kw | side
            for g in getattr(shape, "geoms", [shape]):
                if g.is_empty or g.geom_type != "Polygon":
                    continue
                g = shapely.geometry.polygon.orient(g)
                for r in [g.exterior, *g.interiors]:
                    q = np.asarray(r.coords)
                    a, c = q[:-1], q[1:]
                    quads(b, np.stack([self.at(a[:, 0], a[:, 1], back), self.at(c[:, 0], c[:, 1], back), self.at(c[:, 0], c[:, 1], out), self.at(a[:, 0], a[:, 1], out)], 1), **({"ao": 0.8} | look))
        return self

    def hood(self, shape, wide, out, above=None, back=0.0, fine=False, **kw):
        """Moulding round an opening, `wide` metres broad; above: only its part above this height."""
        g = shape.buffer(wide, join_style="mitre", mitre_limit=3).difference(shape)
        x0, y0, x1, y1 = g.bounds
        g = g.intersection(shapely.box(x0, shape.bounds[1] if above is None else above, x1, y1))
        return self.sheet(g, out, back, fine=fine, **kw)

    def shop(self, s0, s1, h1, depth=0.35, bulk=0.45, transom=0.8, lights=2, door=None, frame=(46, 47, 48), stall=None, reveal=None, h0=None, level=None,
             top=None, tint=(24, 27, 29), use=SHOP, blinds=0.12, number=None):
        """Shopfront: glass over a stall riser, a transom, and a door at `door` = (s, width) with the house number over it.

        top: look of a solid transom. The glass goes on behind the bar of an open one, so that both show the same room.
        use: with ONE_ROOM added a known room, else shops drawn by lot.
        """
        g = self.highest(s0, s1) if h0 is None else h0
        stall, reveal = stall or dict(color=(60, 60, 60), mat=STONE), reveal or dict(color=(90, 88, 84), mat=STONE)
        self.hollow(s0, s1, g - 0.02, h1, depth, sides="lrt", **reveal)
        seed = (0.37, 0.58, 0.79)[self.lot(s0) % 3] if use < ONE_ROOM else TABLES if use == SHOP + ONE_ROOM else LOBBY
        look = dict(frame=frame, glass=tint, use=use, shop=True, blinds=blinds, seed=seed) | ({} if level is None else {"level": level})
        cuts = [(s0, s1)] if door is None else [(s0, door[0] - door[1] / 2), (door[0] + door[1] / 2, s1)]
        t = h1 - transom
        head = t if top or transom <= 0.05 else h1
        for p, q in cuts:
            if 0.005 < q - p <= 0.3:  # no room for glass beside the door
                self.blocks([(p, q, g - 1.5, t)], -depth + 0.06, -depth, faces="flr", color=frame, mat=PAINT)
            elif q - p > 0.3:
                self.blocks([(p, q, g - 1.5, g + bulk)], -depth + 0.06, -depth, faces="flrt", **stall)
                self.pane(p, q, g + bulk, head, -depth, (max(1, int(round(lights * (q - p) / (s1 - s0)))), 1), bar=0.045, **look)
        if door:
            p, q = door[0] - door[1] / 2, door[0] + door[1] / 2
            tall = g + 2.35 if t - g > 2.5 else t
            self.pane(p, q, g + 0.02, tall, -depth, (2 if door[1] > 1.4 else 1, 1), bar=0.075, **look)
            if head - tall > 0.15:
                self.pane(p, q, tall, head, -depth, (1, 1), bar=0.05, **look)
            self.blocks([(p, q, g - 1.5, g + 0.02)], 0.0, -depth, faces="flrt", color=(120, 118, 114), mat=STONE)
            mid = [door[0] - 0.09, door[0] + 0.05] if door[1] > 1.4 else [q - 0.22]
            self.blocks([(m, m + 0.04, g + 0.85, g + 1.35) for m in mid], -depth + 0.07, -depth + 0.02, faces="flr", fine=True, color=(190, 186, 176), mat=METAL)
            if number:
                self.number(number, door[0], tall + 0.12 if t - tall > 0.42 else t + 0.14, -depth + 0.01)
        if transom > 0.05 and top:
            self.blocks([(s0, s1, t, h1)], -depth + 0.05, -depth, faces="fb", **top)
        self.blocks([(s0, s1, t - 0.05, t + 0.05)], -depth + 0.07, -depth, faces="ftb", color=frame, mat=PAINT)
        return self

    # Mouldings, columns, signs -------------------------------------------------------------------------------------
    def run(self, profile, h, s0=0.0, s1=None, out=0.0, caps=True, fine=False, mitre=1.0, **kw):
        """A level moulding along this side. caps: whether its ends are cut square, both or (left, right).

        An end without a cap is mitred to meet the moulding of the next side; mitre: 1 for a right angle, 0.41 for half of one.
        """
        s1 = self.L if s1 is None else s1
        left, right = caps if isinstance(caps, tuple) else (caps, caps)
        pr = np.asarray(profile, float) + [out, 0]
        s = lambda o: (s0 - (0 if left else mitre) * o, s1 + (0 if right else mitre) * o)
        b = self.d if fine else self.b
        p = [[self.at(s(o0)[0], h + y0, o0), self.at(s(o0)[1], h + y0, o0), self.at(s(o1)[1], h + y1, o1), self.at(s(o1)[0], h + y1, o1)] for (o0, y0), (o1, y1) in zip(pr, pr[1:])]
        shade = np.array([0.55 if o1 > o0 + 1e-6 and abs(y1 - y0) < 0.6 * (o1 - o0) else 1.0 for (o0, y0), (o1, y1) in zip(pr, pr[1:])])
        quads(b, p, **({"ao": shade} | kw))
        back = min(0.0, pr[:, 0].min())
        g = shapely.Polygon([*pr, (back, pr[-1, 1]), (back, pr[0, 1])]).buffer(0)
        for k, square in enumerate((left, right)):
            n = self.right * (-1 if k == 0 else 1) - self.away * (0.0 if square else mitre)
            flatten(b, g, lambda q: self.at(s(q[:, 0])[k], h + q[:, 1], q[:, 0]), n / np.linalg.norm(n), k == 1, **kw)
        return self

    def row(self, step, s0=0.0, s1=None, size=0.2, ends=False):
        """Middles of evenly spaced things about `step` apart, `size` wide."""
        s1 = self.L if s1 is None else s1
        n = max(1, int(round((s1 - s0) / step)))
        return np.linspace(s0 + size / 2, s1 - size / 2, n + 1) if ends else s0 + (np.arange(n) + 0.5) * (s1 - s0) / n

    def studs(self, S, w, h0, h1, out, back=0.0, faces="flrb", fine=True, **kw):
        """The same small block at many places: modillions, dentils, corbels."""
        return self.blocks([(s - w / 2, s + w / 2, h0, h1) for s in S], out, back, faces=faces, fine=fine, **kw)

    def text(self, s, x, h, cap, out=0.1, font="archivo-black", fine=False, wide=None, **kw):
        """Letters on the wall, x: their middle (or left or right end with align); wide: made smaller if they are longer than this."""
        if wide:
            cap *= min(1.0, wide / lettering(s, font, kw.get("weight"), cap, kw.get("spacing", 0.0), 1)[1])
        (self.d if fine else self.b).text(s, self.at(x, h, out), right=self.right, up=UP, cap=cap, font=font, **kw)
        return self

    def number(self, n, s, h, out, cap=0.19, color=(232, 220, 186)):
        """House number in leaf on the glass over a door."""
        return self.text(n, s, h, cap, out, "montserrat", True, weight=600, depth=0.006, color=color, mat=PAINT)

    def awning(self, s0, s1, h, out=1.4, drop=0.8, color=(60, 80, 70), valance=0.25, fine=False):
        awning(self.d if fine else self.b, self.plan(s0, 0.02), self.plan(s1, 0.02), h, out, drop, color, valance)
        return self

    def frame_of(self, s, out=0.0):
        """The wall at one place as (point, right, away): for things that hang there."""
        return self.at(s, 0, out), self.right, self.away


class Stamp:
    """An ornament drawn once (x to the right, y up, z out of the wall) and pressed onto walls many times."""

    def __init__(self, draw, *a, **kw):
        b = MeshBuilder("stamp")
        draw(b, *a, **kw)
        self.p, self.n = np.concatenate(b.p)[:, :3], np.concatenate(b.n)
        self.c, self.g, self.uv, self.i = np.concatenate(b.c), np.concatenate(b.g), np.concatenate(b.uv), np.concatenate(b.i)

    def press(self, b, face, S, h, out=0.0, scale=1.0, color=None):
        """S, h, out, scale: numbers or arrays, one per copy. color: paints the whole copy."""
        S, h, out, scale = np.broadcast_arrays(np.atleast_1d(np.asarray(S, float)), h, out, scale)
        k, n = len(S), len(self.p)
        if not k:
            return self
        M = np.stack([face.right, UP, face.away])
        p = (self.p @ M)[None] * scale[:, None, None] + face.at(S, h, out)[:, None]
        base = 0 if b.ground is None else int(np.clip(round((b.ground + 32.5) * 2), 1, 255))
        g = self.g.copy()
        g[:, 3] = base
        c = self.c if color is None else np.concatenate([np.broadcast_to(np.asarray(color, float), (n, 3)), self.c[:, 3:]], 1)
        b.p.append(np.concatenate([p.reshape(-1, 3), np.zeros((k * n, 1))], 1))
        b.n.append(np.tile(self.n @ M, (k, 1)))
        b.c.append(np.tile(c, (k, 1)))
        b.g.append(np.tile(g, (k, 1)))
        b.uv.append(np.tile(self.uv, (k, 1)))
        b.i.append((self.i[None] + (np.arange(k) * n)[:, None, None]).reshape(-1, 3) + b.count)
        b.count += k * n
        return self


# Ornaments for Stamp -------------------------------------------------------------------------------------------------
def lay_stones(s0, s1, h0, h1, holes=(), seed=1, course=0.2, wide=(0.35, 0.9), high=0.1, thin=0.12):
    """Places (left, right, foot, head) for the stones of a coursed wall.

    high: share that reaches through two courses, thin: share of courses split into two flat stones; both break the
    evenness that gives a drawn wall away.
    """
    rng = np.random.default_rng(seed)
    rows = max(1, int(round((h1 - h0) / course)))
    step, found, over = (h1 - h0) / rows, [], []
    for r in range(rows):
        free, x = [], s0
        for a, c in sorted(over):
            free.append((x, a))
            x = c
        free.append((x, s1))
        over = []
        for x, end in free:
            while end - x > 0.04:
                w = wide[0] + (wide[1] - wide[0]) * rng.random()
                w = end - x if end - x - w < 0.6 * wide[0] else w
                two = r + 1 < rows and w < 0.75 * wide[1] and rng.random() < high
                y = h0 + r * step
                if two:
                    over.append((x, x + w))
                    found.append((x, x + w, y, y + 2 * step))
                elif rng.random() < thin:
                    found += [(x, x + w, y, y + step / 2), (x, x + w, y + step / 2, y + step)]
                else:
                    found.append((x, x + w, y, y + step))
                x += w
    q = np.array(found)
    if len(holes):
        gone = shapely.union_all(list(holes))
        shapely.prepare(gone)
        hit = shapely.intersects(gone, shapely.box(q[:, 0], q[:, 2], q[:, 1], q[:, 3]))
        cut = []
        for x0, x1, y0, y1 in q[hit]:  # what an opening leaves of a stone is again a square one
            left = max(shapely.get_parts(shapely.box(x0, y0, x1, y1).difference(gone)), key=lambda g: g.area, default=None)
            if left is None or left.is_empty:
                continue
            x0, y0, x1, y1 = left.bounds
            if left.area < 0.96 * (x1 - x0) * (y1 - y0):
                a, e, c, f = shapely.box(x0, y0, x1, y1).difference(left).bounds
                x0, x1, y0, y1 = max(((x0, a, y0, y1), (c, x1, y0, y1), (x0, x1, y0, e), (x0, x1, f, y1)), key=lambda o: (o[1] - o[0]) * (o[3] - o[2]))
            if x1 - x0 > 0.09 and y1 - y0 > 0.06:
                cut.append((x0, x1, y0, y1))
        q = np.concatenate([q[~hit], np.array(cut).reshape(-1, 4)])
    return q


def rough_stones(draw, place, stones, seed=1, lift=(0.015, 0.025, 0.045), inset=(0.012, 0.034), joint=0.007, tints=(0.84, 0.93, 1.0, 1.06, 1.13), color=(200, 200, 200), **kw):
    """Rock-faced stones: each rises over bevels and leans its own way, so that low sun picks out one after the other.

    place(s, h, out) gives points of the wall with its directions to the right and away from it.
    """
    n = len(stones)
    if not n:
        return
    rng, kinds = np.random.default_rng(seed + 1000), 12  # few kinds, because repeated numbers pack well
    x0, x1, y0, y1 = (np.asarray(stones, float) + [joint, -joint, joint, -joint]).T
    k = rng.integers(kinds, size=n)
    c = np.minimum(rng.uniform(*inset, (kinds, 4))[k], 0.3 * np.stack([x1 - x0, x1 - x0, y1 - y0, y1 - y0], 1))
    lean = rng.uniform(-0.17, 0.17, (kinds, 2))[k]
    s = np.stack([x0, x1, x1, x0, x0 + c[:, 0], x1 - c[:, 1], x1 - c[:, 1], x0 + c[:, 0]], 1)
    h = np.stack([y0, y0, y1, y1, y0 + c[:, 2], y0 + c[:, 2], y1 - c[:, 3], y1 - c[:, 3]], 1)
    o = np.concatenate([np.full((n, 4), -0.02), np.repeat(np.asarray(lift, float)[rng.integers(len(lift), size=n)][:, None], 4, 1)], 1)
    pos, right, away = place(s, h, o)
    spread = np.repeat([0.8, 0.2], 4)
    nn = right * (np.tile([-1, 1, 1, -1], 2) * spread + lean[:, :1])[..., None] + away
    nn[..., 1] += np.tile([-1, -1, 1, 1], 2) * spread + lean[:, 1:]
    tone_ = np.asarray(tints, float)[rng.integers(len(tints), size=n)][:, None]
    rgb = np.clip(np.asarray(color, float) * tone_ ** np.array([1.0, 1.08, 1.3]), 0, 255)  # dark stones are the browner ones
    # Every stone keeps inside one block of the shared stone pattern: no joints on it, but its own weathering.
    cell = rng.integers(0, 60, (n, 2))
    uv = np.stack([cell[:, :1] * 1.2 + 0.6 * (cell[:, 1:] % 2) + 0.08 + np.minimum(s - x0[:, None], 1.0), cell[:, 1:] * 0.6 + 0.08 + np.minimum(h - y0[:, None], 0.45)], -1)
    quad = np.array([(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    tri = (np.arange(n)[:, None, None] * 8 + np.concatenate([quad[:, [0, 1, 2]], quad[:, [0, 2, 3]]])[None]).reshape(-1, 3)
    draw.add(pos.reshape(-1, 3), (nn / np.linalg.norm(nn, axis=-1, keepdims=True)).reshape(-1, 3), tri, color=np.repeat(rgb, 8, 0), uv=uv.reshape(-1, 2), **kw)


def rock_face(b, d, look, seed=1, course=0.24, wide=(0.4, 1.0), high=0.15, thin=0.2, least=0.32, **kw):
    """Rock-faced stones in `d` over every upright plain wall of one look in `b`; openings and dressed parts stay free."""
    pos, nrm, col = np.concatenate(b.p), np.concatenate(b.n), np.concatenate(b.c)
    tri = np.concatenate(b.i)
    tri = tri[(np.abs(nrm[tri][..., 1]) < 0.03).all(1)]
    q, n = pos[tri][..., :3], nrm[tri].mean(1)
    n = n / np.linalg.norm(n, axis=1, keepdims=True)
    ours = ((np.abs(col[tri][..., :3] - np.asarray(look["color"])) < 1).all(2) & (col[tri][..., 3] == look["mat"]) & (pos[tri][..., 3] == 0)).all(1)
    way = np.round(np.degrees(np.arctan2(n[:, 2], n[:, 0]))).astype(int) % 360
    depth = (q * n[:, None]).sum(2).mean(1)
    for a in np.unique(way[ours]):
        same = way == a
        away = n[same & ours].mean(0) * [1, 0, 1]
        away /= np.linalg.norm(away)
        right = np.array([away[2], 0.0, -away[0]])
        plan = shapely.polygons(np.stack([q[same] @ right, q[same][..., 1]], -1))
        far, mine = depth[same], ours[same]
        level = np.round(far / 0.02).astype(int)
        for k in np.unique(level[mine]):
            on = mine & (level == k)
            wall = shapely.union_all(shapely.buffer(plan[on], 0.004, join_style="mitre"))
            before = (far > far[on].mean() + 0.004) & (far < far[on].mean() + 0.075)
            if before.any():
                wall = wall.difference(shapely.union_all(plan[before]).buffer(0.01))
            for part in getattr(wall, "geoms", [wall]):
                if part.buffer(-least / 2).area < 0.25 * part.area or part.area < 0.3:
                    continue
                x0, y0, x1, y1 = part.bounds
                y0 = np.floor(y0 / course) * course
                holes = [shapely.box(x0 - 1, y0 - 1, x1 + 1, y1 + 1).difference(part)]
                found = lay_stones(x0, x1, y0, np.ceil(y1 / course) * course, holes, seed, course, wide, high, thin)
                o, seed = far[on].mean(), seed + 1
                rough_stones(d, lambda s, h, z, o=o: (s[..., None] * right + h[..., None] * [0, 1, 0] + (o + z)[..., None] * away, right, away), found, seed, **(look | kw))


def round_wall(c, r):
    """Place for rough_stones() on a round wall: s runs along the curve, against the clock from due east."""
    def place(s, h, o):
        x, z = np.cos(s / r), np.sin(s / r)
        away = np.stack([x, 0 * x, -z], -1)
        return np.stack([c[0] + (r + o) * x, h, -c[1] - (r + o) * z], -1), np.stack([-z, 0 * z, -x], -1), away
    return place


def console(b, side, half, shade=1.0, **look):
    """Bracket with the outline `side` [(out, up)...] and `half` metres to either side; its top and its back stay open."""
    for x in (-half, half):
        flatten(b, shapely.Polygon(side), lambda q, x=x: np.stack([np.full(len(q), x), q[:, 1], q[:, 0]], 1), np.array([np.sign(x), 0.0, 0.0]), x > 0, **tone(look, shade))
    quads(b, [[(-half, y0, z0), (half, y0, z0), (half, y1, z1), (-half, y1, z1)] for (z0, y0), (z1, y1) in zip(side[:-2], side[1:-1])], **look)
    return b


def turned(b, profile, x=0.0, z=0.0, sides=10, a0=0.0, a1=np.pi, flutes=0.0, color=(200, 200, 196), **kw):
    """Something round standing upright; by default only the half in front of a wall. flutes: darkness of every other facet."""
    a = np.linspace(a1, a0, sides + 1)
    pr = np.asarray(profile, float)
    for (r0, y0), (r1, y1) in zip(pr, pr[1:]):
        m = np.hypot(r1 - r0, y1 - y0)
        if m < 1e-6:
            continue
        nr, ny = (y1 - y0) / m, -(r1 - r0) / m
        c, s = np.cos(a), np.sin(a)
        if flutes and abs(r1 - r0) < 0.35 * (y1 - y0):
            for tone, first in ((1.0, 0), (1.0 - flutes, 1)):
                k = np.arange(first, sides, 2)
                q = np.stack([np.stack([x + r * c[j], np.full(len(k), y), z + r * s[j]], 1) for r, y, j in ((r0, y0, k), (r0, y0, k + 1), (r1, y1, k + 1), (r1, y1, k))], 1)
                nn = np.stack([np.stack([nr * c[j], np.full(len(k), ny), nr * s[j]], 1) for j in (k, k + 1, k + 1, k)], 1)
                t = np.arange(len(k))[:, None] * 4
                b.add(q.reshape(-1, 3), nn.reshape(-1, 3), np.concatenate([t + [0, 1, 2], t + [0, 2, 3]]), color=np.asarray(color, float) * tone, uv=np.tile([[0, 0], [0.1, 0], [0.1, 0.1], [0, 0.1]], (len(k), 1)), **kw)
            continue
        q = np.concatenate([np.stack([x + r * c, np.full_like(c, y), z + r * s], 1) for r, y in ((r0, y0), (r1, y1))])
        nn = np.tile(np.stack([nr * c, np.full_like(c, ny), nr * s], 1), (2, 1))
        k = np.arange(sides)[:, None]
        n = sides + 1
        uv = np.concatenate([np.stack([np.abs(a - a1) * max(r0, r1), np.full_like(a, y - pr[0, 1])], 1) for y in (y0, y1)])
        b.add(q, nn, np.concatenate([k + [0, 1, n + 1], k + [0, n + 1, n]]), color=color, uv=uv, **kw)
    return b


def column(b, H, r, style="ionic", flutes=0.22, sides=16, free=False, base=True, look=None, cap=None):
    """A column H metres high. free: standing by itself, otherwise the half that shows in front of a wall."""
    look = look or dict(color=(205, 200, 190), mat=STONE)
    cap = cap or look
    shaft, crown = ({k: v for k, v in q.items() if k != "color"} for q in (look, cap))
    arc = dict(a0=0.0, a1=2 * np.pi) if free else {}
    side = sides * (2 if free else 1)

    def ring(profile, tone=1.0, **kw):
        turned(b, profile, sides=side // 2, color=np.asarray(cap["color"], float) * tone, **arc, **crown, **kw)

    def slab(h0, h1, w, of=cap):
        b.box((0, (h0 + h1) / 2, 0 if free else w / 4), (w, h1 - h0, w if free else w / 2), skip=() if free else ("-z",), **of)

    y0, t = 0.0, r * 0.86
    if base:
        slab(0, 0.4 * r, r * 2.6, look)
        turned(b, [(r * 1.28, r * 0.4), (r * 1.3, r * 0.62), (r * 1.08, r * 0.8), (r * 1.14, r * 0.95), (r, r * 1.1)], sides=side // 2, color=look["color"], **arc, **shaft)
        y0 = r * 1.1
    y = H - {"ionic": 1.0, "doric": 0.8, "corinthian": 2.5, "egyptian": 2.1}[style] * r
    turned(b, [(r, y0), (r, H * 0.36), (t, y)], sides=side, flutes=flutes, color=look["color"], **arc, **shaft)
    if style == "doric":
        ring([(t * 1.1, y), (t * 1.1, y + r * 0.12), (t, y + r * 0.12), (t, y + r * 0.3), (r * 1.25, y + r * 0.52)])
        slab(y + r * 0.52, H, r * 2.6)
    elif style == "ionic":
        ring([(t * 1.08, y), (r * 1.15, y + r * 0.45)])
        for x in (-r * 1.05, r * 1.05):  # the volutes are two rolls that lie front to back
            back = -r * 0.98 if free else 0.0
            b.tube([(x, y + r * 0.42, back), (x, y + r * 0.42, r * 0.98)], r * 0.42, sides=8, caps=True, **cap)
            b.tube([(x, y + r * 0.42, back), (x, y + r * 0.42, r * 1.03)], r * 0.17, sides=6, caps=True, **(cap | {"color": np.asarray(cap["color"], float) * 0.7}))
        slab(y + r * 0.78, H, r * 2.5)
    elif style == "corinthian":
        ring([(t, y), (t * 1.12, y), (t * 1.12, y + r * 0.12), (t * 0.98, y + r * 0.2), (r, y + r * 1.2), (r * 1.35, y + r * 2.1)], 0.8)
        n = 8 if free else 5
        for lift, turn in ((0.15, 0.0), (0.8, 0.5)):  # two rows of leaves that curl outwards
            for j in range(n if free or not turn else n - 1):
                a = (j + turn) * (2 * np.pi / n if free else np.pi / (n - 1))
                away, s = np.array([np.cos(a), 0, np.sin(a)]), np.array([np.sin(a), 0, -np.cos(a)]) * r * 0.26
                p = [away * r * k + UP * (y + r * (lift + h)) for k, h in ((0.96, 0.0), (1.1, 0.75), (1.36, 1.0))]
                quads(b, [[p[0] - s, p[0] + s, p[1] + s, p[1] - s], [p[1] - s, p[1] + s, p[2] + s * 0.5, p[2] - s * 0.5]], **cap)
        slab(y + r * 2.1, H, r * 2.55)
    else:  # an open papyrus bell under a block
        ring([(t * 1.1, y), (t * 1.1, y + r * 0.16), (t * 0.96, y + r * 0.2), (r * 1.02, y + r), (r * 1.45, y + r * 1.6), (r * 1.42, y + r * 1.72)], flutes=flutes)
        slab(y + r * 1.72, H, r * 2.1)
    return b


def rosette(b, r, petals=8, z=0.05, color=(214, 210, 200), eye=None, mat=STONE):
    """A flat flower: petals of two tones round a boss."""
    a = np.linspace(0, 2 * np.pi, petals * 2 + 1)[:-1]
    rad = np.where(np.arange(petals * 2) % 2, r, r * 0.72)
    v = np.concatenate([[[0, 0, z * 1.4]], np.stack([rad * np.cos(a), rad * np.sin(a), np.full(len(a), z)], 1)])
    for tone, first in ((1.0, 0), (0.78, 1)):
        b.flat(v, [(0, 1 + k, 1 + (k + 1) % len(a)) for k in range(first, len(a), 2)], color=np.asarray(color) * tone, mat=mat)
    if eye:
        c = np.linspace(0, 2 * np.pi, 7)[:-1]
        b.add(np.stack([r * 0.28 * np.cos(c), r * 0.28 * np.sin(c), np.full(6, z * 1.6)], 1), np.tile([0, 0, 1.0], (6, 1)), [(0, i, i + 1) for i in range(1, 5)], color=eye, mat=mat)
    return b


LEAFY = 1950.0  # raises both uv of PLANTING: solid.frag.glsl then draws small leaves; uv in metres


def bush(b, at, r, h, seed=1, color=(66, 84, 48), sides=9, sprays=34):
    """A dense shrub standing at a point of the mesh: a lumpy body under drawn leaves, and loose sprays that break its outline."""
    rng, rows = np.random.default_rng(seed), 5
    phi, th = np.linspace(-0.3, np.pi / 2, rows)[:, None], (np.linspace(0, 2 * np.pi, sides, endpoint=False) + rng.random())[None]
    lump = 1 + rng.normal(0, 0.11, (rows, sides)).clip(-0.2, 0.2)
    lump[-1] = lump[-1, 0]
    n = np.stack([np.cos(phi) * np.cos(th), np.broadcast_to(np.sin(phi), lump.shape), np.cos(phi) * np.sin(th)], -1)
    v = n * (r, 0.72 * h, r) * lump[..., None] + np.asarray(at, float) + (0, 0.28 * h, 0)
    down = np.linspace(1.25 * h + 0.5 * r, 0, rows)[:, None]  # the leaves are laid out from the top, so there is no seam
    uv = LEAFY + np.stack([down * np.cos(th), down * np.sin(th)], -1)
    i, j = (k.ravel() for k in np.meshgrid(np.arange(rows - 1), np.arange(sides), indexing="ij"))
    q = lambda i, j: i * sides + j % sides
    tri = np.concatenate([np.stack([q(i, j), q(i + 1, j + 1), q(i, j + 1)], 1), np.stack([q(i, j), q(i + 1, j), q(i + 1, j + 1)], 1)[i < rows - 2]])
    v, n, uv = v.reshape(-1, 3), n.reshape(-1, 3), uv.reshape(-1, 2)
    b.add(v, n, tri, uv=uv, color=np.array(color) * rng.choice([0.72, 0.84, 0.96], (len(v), 1)), mat=PLANTING)
    k = rng.choice(np.flatnonzero(v[:, 1] > at[1] + 0.12 * h), sprays)
    out = n[k] + rng.normal(0, 0.4, (sprays, 3))
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    side = np.cross(out, rng.normal(size=(sprays, 3)))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    size = rng.uniform(0.1, 0.2, (sprays, 1))
    foot = v[k] + rng.normal(0, 0.12 * r, (sprays, 3)) - out * size * 0.4
    leaf = np.stack([foot - side * size * 0.4, foot + side * size * 0.4, foot + (out + (0, 0.3, 0)) * size], 1)
    face = np.cross(leaf[:, 1] - leaf[:, 0], leaf[:, 2] - leaf[:, 0])
    leaf = np.where((np.sum(face * n[k], 1) < 0)[:, None, None], leaf[:, ::-1], leaf)
    b.add(leaf.reshape(-1, 3), np.repeat(n[k], 3, 0), np.arange(3 * sprays).reshape(-1, 3), color=np.repeat(np.array(color) * rng.choice([0.86, 1.05, 1.25], (sprays, 1)), 3, 0), mat=PLANTING)
    return b


def hedge(b, a, c, y, wide, tall, seed=1, color=(66, 84, 48), step=0.8):
    """A clipped hedge along the plan line a to c with an uneven skin of small leaves and rounded ends."""
    rng = np.random.default_rng(seed)
    a, c = np.asarray(a, float), np.asarray(c, float)
    L = float(np.linalg.norm(c - a))
    t = (c - a) / L
    o = np.array([t[1], -t[0]])
    prof = np.array([(-0.5, 0.0), (-0.52, 0.55), (-0.42, 0.97), (0.0, 1.02), (0.42, 0.97), (0.52, 0.55), (0.5, 0.0)]) * (wide, tall)
    n, m = max(2, round(L / step)), len(prof)
    along = np.concatenate([[0], np.linspace(0, L, n + 1), [L]])
    grid = np.empty((n + 3, m, 3))
    for i, x in enumerate(along):
        q = prof * ((0.0, 0.0) if i in (0, n + 2) else (1, 1)) + ((0, 0.5 * tall) if i in (0, n + 2) else (0, 0))
        q = q + rng.normal(0, 0.05 * min(wide, tall) ** 0.5, q.shape).clip(-0.1, 0.1) * (0 < i < n + 2) * (prof[:, 1:] > 0)
        e = a + t * x + q[:, :1] * o
        grid[i] = np.stack([e[:, 0], y + q[:, 1], -e[:, 1]], 1)
    girth = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
    uv = LEAFY + np.stack(np.meshgrid(along + 0.5 * tall * (np.arange(n + 3) > n + 1) - 0.5 * tall * (np.arange(n + 3) < 1) + tall, girth, indexing="ij"), -1)
    i, j = (k.ravel() for k in np.meshgrid(np.arange(n + 2), np.arange(m - 1), indexing="ij"))
    q = lambda i, j: i * m + j
    tri = np.concatenate([np.stack([q(i, j), q(i + 1, j), q(i + 1, j + 1)], 1), np.stack([q(i, j), q(i + 1, j + 1), q(i, j + 1)], 1)])
    v = grid.reshape(-1, 3)
    f = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    tri, f = tri[np.linalg.norm(f, axis=1) > 1e-7], f[np.linalg.norm(f, axis=1) > 1e-7]
    nrm = np.zeros_like(v)
    for k in range(3):
        np.add.at(nrm, tri[:, k], f)
    mid = up((a + c) / 2, y + tall * 0.3)
    if np.sum(nrm * (v - np.array(mid))) < 0:
        tri, nrm = tri[:, ::-1], -nrm
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    return b.add(v, nrm, tri, uv=uv.reshape(-1, 2), color=np.array(color) * rng.choice([0.8, 0.92, 1.05], (len(v), 1)), mat=PLANTING)


def urn(b, h, color=(205, 200, 190), mat=STONE, sides=8):
    """Small urn or ball finial standing free."""
    p = [(0.16, 0), (0.16, 0.08), (0.07, 0.14), (0.07, 0.22), (0.2, 0.42), (0.24, 0.6), (0.2, 0.72), (0.1, 0.78), (0.1, 0.84), (0.04, 0.95), (0.0, 1.0)]
    return b.lathe([(r * h, y * h) for r, y in p], sides=sides, color=color, mat=mat)


def antefix(b, w, h, color, mat=STONE, z=0.1):
    """Upright leaf on top of a cornice, seen from both sides."""
    out = [(-w / 2, 0), (w / 2, 0), (w * 0.42, h * 0.55), (0, h), (-w * 0.42, h * 0.55)]
    f = [(x, y, z) for x, y in out]
    r = [(x, y, 0) for x, y in out]
    b.flat(f, [(0, 1, 2, 3, 4)], color=color, mat=mat)
    b.flat(r, [(4, 3, 2, 1, 0)], color=color, mat=mat)
    for i in range(1, 5):
        j = (i + 1) % 5
        b.flat([r[i], f[i], f[j], r[j]][::-1], [(0, 1, 2, 3)], color=color, mat=mat)
    return b


def lantern(b, h=0.7, color=(34, 33, 32), glowing=(255, 214, 150), kcd=2.2):
    """Iron lantern on a bracket: glass that glows with the street lamps, a cap and a foot."""
    w = h * 0.38
    b.box((0, 0, h * 0.42), (w * 0.8, h * 0.62, w * 0.8), color=glowing, mat=LAMP, light=kcd, prog=WITH_LAMPS, skip=("-y", "+y"))
    for y, s in ((h * 0.36, 1.1), (-h * 0.34, 1.0)):
        b.box((0, y, h * 0.42), (w * s, h * 0.08, w * s), color=color, mat=PAINT)
    b.box((0, h * 0.46, h * 0.42), (w * 0.4, h * 0.14, w * 0.4), color=color, mat=PAINT)
    b.beam((0, h * 0.2, 0), (0, h * 0.2, h * 0.24), 0.04, 0.05, color=color, mat=PAINT)
    for x in (-1, 1):
        for z in (-1, 1):
            b.beam((x * w * 0.42, -h * 0.34, h * 0.42 + z * w * 0.42), (x * w * 0.42, h * 0.34, h * 0.42 + z * w * 0.42), 0.025, 0.025, up=(1, 0, 0), color=color, mat=PAINT)
    return b


class Round:
    """A curved wall drawn unrolled: s metres along it from its left end seen from outside, h up, `out` metres in front.

    c, r: middle and radius in the plan; a0, a1: angles of its ends in degrees, against the clock from due east; step:
    degrees to a facet. Walls take the light as one smooth curve, the glass of a window stands in flat sheets.
    """

    def __init__(self, b, d, c, r, a0, a1, step=10.0):
        self.b, self.d, self.c, self.r, self.a0 = b, d, c, r, np.radians(a0)
        self.L = r * np.radians(a1 - a0)
        self.lines = np.linspace(0, self.L, max(1, int(round((a1 - a0) / step))) + 1)
        self.step = r * np.radians(step)

    def plan(self, s, out=0.0):
        a = self.a0 + s / self.r
        return (self.c[0] + (self.r + out) * np.cos(a), self.c[1] + (self.r + out) * np.sin(a))

    def at(self, s, h, out=0.0):
        s, h, out = np.broadcast_arrays(np.asarray(s, float), np.asarray(h, float), np.asarray(out, float))
        x, y = self.plan(s, out)
        return np.stack([x, h, -y], -1)

    def away(self, q):
        a = self.a0 + q[:, 0] / self.r
        return np.stack([np.cos(a), 0 * a, -np.sin(a)], 1)

    def row(self, step):
        """Middles of evenly spaced things about `step` apart."""
        n = max(1, int(round(self.L / step)))
        return (np.arange(n) + 0.5) * self.L / n

    def sheet(self, shape, out=0.0, back=None, fine=False, side=None, rim=True, **look):
        """A shape in (s, h) laid round the curve; with `back` its edges are drawn from there, without `rim` only those of its openings."""
        b = self.d if fine else self.b
        x0, y0, x1, y1 = shape.bounds
        cuts = [x0, *self.lines[(self.lines > x0 + 1e-3) & (self.lines < x1 - 1e-3)], x1]
        pieces = [shape.intersection(shapely.box(a, y0 - 1, c, y1 + 1)) for a, c in zip(cuts, cuts[1:])]
        for g in pieces:
            g = shapely.MultiPolygon([k for k in shapely.get_parts(g, return_index=False) if k.geom_type == "Polygon"])
            flatten(b, g, lambda q: self.at(q[:, 0], q[:, 1], out), self.away, **look)
        if back is not None:
            for g in getattr(shape, "geoms", [shape]):
                g = shapely.geometry.polygon.orient(g)
                for r in [*([g.exterior] if rim else []), *g.interiors]:
                    way = np.unique(np.concatenate([[r.project(shapely.Point(q)) for q in r.coords[:-1]], *[
                        [r.project(k) for k in shapely.get_parts(r.intersection(shapely.LineString([(x, y0 - 1), (x, y1 + 1)]))) if k.geom_type == "Point"] for x in cuts[1:-1]], [r.length]]).round(5))
                    q = np.array([r.interpolate(k).coords[0] for k in way])
                    a, c = q[:-1], q[1:]
                    quads(b, np.stack([self.at(a[:, 0], a[:, 1], back), self.at(c[:, 0], c[:, 1], back), self.at(c[:, 0], c[:, 1], out), self.at(a[:, 0], a[:, 1], out)], 1), **({"ao": 0.8} | look | (side or {})))
        return self

    def band(self, profile, h, a=0.0, c=None, **look):
        """A moulding round the curve between a and c. profile: [(out, up)...], underside first."""
        s = np.array([a, *self.lines[(self.lines > a + 1e-3) & (self.lines < (self.L if c is None else c) - 1e-3)], self.L if c is None else c])
        pr = np.asarray(profile, float)
        for (o0, h0), (o1, h1) in zip(pr, pr[1:]):
            m = max(np.hypot(o1 - o0, h1 - h0), 1e-9)
            flat = np.repeat(self.away(np.stack([s, s], 1)) * ((h1 - h0) / m), 2, 0) - UP * ((o1 - o0) / m)
            v = np.stack([self.at(s, h + h0, o0), self.at(s, h + h1, o1)], 1).reshape(-1, 3)
            k = np.arange(len(s) - 1)[:, None] * 2
            shade = 0.55 if o1 > o0 + 1e-6 and abs(h1 - h0) < 0.6 * (o1 - o0) else 1.0
            self.b.add(v, flat, np.concatenate([k + [0, 2, 3], k + [0, 3, 1]]), uv=np.stack([np.repeat(s, 2), np.tile([h0 - pr[0, 1], h1 - pr[0, 1] + abs(o1 - o0)], len(s))], 1), **({"ao": shade} | look))
        return self

    def window(self, x0, x1, y0, y1, win, deep=0.16, arch=False, sill=None):
        """One curved window, its glass `deep` metres in. Gives the opening to be cut from the wall.

        The glass is one sheet with one normal, so that the shader sees a single window and not one for every facet.
        """
        w, h = x1 - x0, y1 - y0
        s = np.linspace(x0, x1, max(1, int(round(w / self.step))) + 1)
        k = np.arange(len(s) - 1)[:, None] * 2
        part = self.b.glazing(**(dict(bay=w, storey=h, w=w, h=h, recess=0.0, mull=(0, h / 2), bar=0.08) | win))
        look = dict(color=win.get("frame", DARK), mat=PAINT)
        self.b.add(np.stack([self.at(s, y0, -deep), self.at(s, y1, -deep)], 1).reshape(-1, 3), np.tile(self.away(np.array([[(x0 + x1) / 2, 0.0]])), (2 * len(s), 1)),
                   np.concatenate([k + [0, 2, 3], k + [0, 3, 1]]), uv=np.stack([np.repeat(s - x0, 2), np.tile([0.0, h], len(s))], 1), part=part, **look)
        lot(self.b, part, (int(abs(x0 * 3.1 + self.c[0] * 7.7 + self.c[1] * 2.3) * 4), int(abs(y0) * 1.9) % 31))
        shape = shapely.box(x0, y0, x1, y1)
        if arch:
            shape = arch_shape((x0 + x1) / 2, w, y0, y1, steps=8)
            ring = shape.difference(shape.buffer(-0.08, join_style="mitre"))
            self.sheet(ring.intersection(shapely.box(x0, y1 - w / 2 - 0.05, x1, y1)), 0.01 - deep, **look)
        if sill:
            self.sheet(shapely.box(x0 - 0.12, y0 - 0.14, x1 + 0.12, y0), 0.07, 0.0, fine=True, **sill)
        return shape


# Roofs ---------------------------------------------------------------------------------------------------------------
def lid(b, ring, y, holes=(), **kw):
    """A level surface seen from above. y: one height."""
    g = shapely.Polygon(ccw(ring), [ccw(h) for h in holes]).buffer(0) if not hasattr(ring, "exterior") else ring
    return flatten(b, g, lambda q: np.stack([q[:, 0], np.full(len(q), y), -q[:, 1]], 1), UP, **kw)


def roof(b, ring, y, top, thick=0.35, color=(150, 148, 142), wall=None, coping=None, holes=(), ao=0.92):
    """Flat roof at height y behind a parapet up to `top`; the outside of the parapet belongs to the walls below."""
    wall = wall or dict(color=(160, 156, 148), mat=MATTE)
    r = ccw(ring)
    inner = grow(r, -thick)
    lid(b, inner, y, holes, color=color, ao=ao)
    n = np.roll(np.arange(len(r)), -1)
    if top > y + 0.02:
        quads(b, np.stack([[up(p, h) for p in q] for q, h in ((inner[n], y), (inner, y), (inner, top), (inner[n], top))], 1), **({"ao": 0.75} | wall))
    quads(b, np.stack([[up(p, top) for p in q] for q in (r, r[n], inner[n], inner)], 1), **(coping or wall))
    return b


def house(b, ring, y0, y1, wall, roof_color=(140, 138, 132), lip=0.25, part=0, coping=None, faces=None, margin=0.0):
    """Penthouse, stair head or plant room: walls with a low rim round a flat top."""
    walls(b, ring, y0, y1, part=part, margin=margin, parts=faces, **wall)
    return roof(b, ring, y1 - lip, y1, 0.2, roof_color, wall, coping)


def ngon(c, r, n, a0=0.0, a1=None):
    """Points of a circle, or with a1 of an arc, counter-clockwise from the angle a0."""
    a = a0 + np.arange(n) * 2 * np.pi / n if a1 is None else np.linspace(a0, a1, n)
    return [(c[0] + r * np.cos(k), c[1] + r * np.sin(k)) for k in a]


def cone(b, c, profile, sides=24, **look):
    """Something round standing at c in the plan: drums, domes, conical roofs. profile: [(radius, height)...] from below."""
    return turned(b, profile, c[0], -c[1], sides, 0.0, 2 * np.pi, **look)


def prism(b, c, r, y0, y1, sides=8, top=None, turn=None, cap=False, **look):
    """Flat-sided post, pinnacle or spire at c: `r` to its corners at y0 and `top` (default the same) at y1."""
    a = (np.pi / sides if turn is None else turn) + np.arange(sides + 1) * 2 * np.pi / sides
    k = np.stack([np.cos(a), np.sin(a)], 1)
    lo, hi = (np.array([up(q, y) for q in np.asarray(c, float) + k * w]) for w, y in ((r, y0), (r if top is None else top, y1)))
    if top == 0:
        for p, q in zip(lo[:-1], lo[1:]):
            b.flat([p, q, hi[0]], [(0, 1, 2)], **look)
    else:
        quads(b, np.stack([lo[:-1], lo[1:], hi[1:], hi[:-1]], 1), **look)
        if cap:
            b.flat(hi[:-1], [(0, i, i + 1) for i in range(1, sides - 1)], **look)
            b.flat(lo[:-1][::-1], [(0, i, i + 1) for i in range(1, sides - 1)], ao=0.6, **{k_: v for k_, v in look.items() if k_ != "ao"})
    return b


def spindle(b, c, profile, sides=8, **look):
    """Flat-sided turned piece, such as the spirelet on a pier: one ring of facets per step of the profile [(radius, height)...]."""
    for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
        prism(b, c, r0, y0, y1, sides, top=r1, **look)
    return b


def tent(b, ring, y, top, lip=0.0, **look):
    """Roof whose faces all rise to one point."""
    r = ccw(ring) if not lip else grow(ccw(ring), lip)
    m = np.mean(np.asarray(r, float), 0)
    for p, q in zip(r, np.roll(r, -1, 0)):
        b.flat([up(p, y), up(q, y), up(m, top)], [(0, 1, 2)], **look)
    if lip:
        flatten(b, shapely.Polygon(ccw(r)), lambda q: np.stack([q[:, 0], np.full(len(q), y), -q[:, 1]], 1), -UP, True, **(look | {"ao": 0.5}))
    return b


def plate(b, q, thick, **look):
    """A board or a thin slope of roof: four corners counter-clockwise from above, its underside `thick` metres below, and the edges."""
    q = np.asarray(q, float)
    k = q - [0, thick, 0]
    return quads(b, [q, k[::-1], *[[k[i], k[i - 3], q[i - 3], q[i]] for i in range(4)]], **look)


def gable(b, u0, v0, u1, v1, y, ridge, along="u", lip=0.0, over=0.0, wall=None, thick=0.18, **look):
    """Pitched roof over a rectangle, its ridge along u or v. lip: eaves beyond the side walls; over: beyond the gables."""
    if along == "u":
        P = lambda a, c, h: up((a, c), h)
        a0, a1, c0, c1 = u0, u1, v0, v1
    else:
        P = lambda a, c, h: up((-c, a), h)
        a0, a1, c0, c1 = v0, v1, -u1, -u0
    m, k = (c0 + c1) / 2, (ridge - y) / ((c1 - c0) / 2)
    e = y - lip * k
    lo, hi = a0 - over, a1 + over
    q = [[P(lo, c0 - lip, e), P(hi, c0 - lip, e), P(hi, m, ridge), P(lo, m, ridge)], [P(hi, c1 + lip, e), P(lo, c1 + lip, e), P(lo, m, ridge), P(hi, m, ridge)]]
    quads(b, q, **look)
    if over or lip:
        t = thick
        under = [[P(hi, c0 - lip, e - t), P(lo, c0 - lip, e - t), P(lo, m, ridge - t), P(hi, m, ridge - t)], [P(lo, c1 + lip, e - t), P(hi, c1 + lip, e - t), P(hi, m, ridge - t), P(lo, m, ridge - t)]]
        quads(b, under, **(look | {"ao": 0.5}))
        edge = [[P(lo, c0 - lip, e - t), P(hi, c0 - lip, e - t), P(hi, c0 - lip, e), P(lo, c0 - lip, e)], [P(hi, c1 + lip, e - t), P(lo, c1 + lip, e - t), P(lo, c1 + lip, e), P(hi, c1 + lip, e)],
                [P(hi, c0 - lip, e - t), P(hi, m, ridge - t), P(hi, m, ridge), P(hi, c0 - lip, e)], [P(hi, m, ridge - t), P(hi, c1 + lip, e - t), P(hi, c1 + lip, e), P(hi, m, ridge)],
                [P(lo, m, ridge - t), P(lo, c0 - lip, e - t), P(lo, c0 - lip, e), P(lo, m, ridge)], [P(lo, c1 + lip, e - t), P(lo, m, ridge - t), P(lo, m, ridge), P(lo, c1 + lip, e)]]
        quads(b, edge, **look)
    if wall:
        b.flat([P(a1, c0, y), P(a1, c1, y), P(a1, m, ridge)], [(0, 1, 2)], **wall)
        b.flat([P(a0, c1, y), P(a0, c0, y), P(a0, m, ridge)], [(0, 1, 2)], **wall)
    return b


def louvre(b, look, w=1.6, h=1.6):
    """Pattern number of a louvred opening for walls of plant rooms."""
    return b.glazing(bay=w * 1.25, storey=h * 1.35, w=w, h=h, recess=0.08, mull=(0, 0.16), bar=0.05, frame=look, level=0.0, blinds=0.0, deck=True)


def crest(face, h, kind, out, tall=0.28, step=0.32, wide=0.16, s0=0.0, s1=None, look=None, deep=0.12):
    """Rows of small repeated relief drawn as a pattern: dentils, balusters, flutes. One quad however long it is."""
    s1 = face.L if s1 is None else s1
    n = max(1, int(round((s1 - s0) / step)))
    c = look["color"]
    shape = {"dentil": dict(w=step - wide, h=tall * 0.94, lift=-tall * 0.03), "baluster": dict(w=step - wide, h=tall * 0.9), "arch": dict(w=step - wide, h=tall * 0.86, arch=1.0)}[kind]
    face.win(s0, s1, h, h + tall, 1, n, dict(bay=step, storey=round(tall, 2), recess=deep, bar=0.004, frame=c, level=0.0, blinds=0.0, deck=True) | shape, out=out, **look)
    return face


def parapet_line(ring):
    """Closed ring as a list with its first point repeated: for run() round a whole building."""
    r = [tuple(p) for p in ccw(ring)]
    return r + r[:1]


def courses(face, H, holes=(), s0=0.0, s1=None, thick=0.06, out=0.006, look=None):
    """Joints of a rusticated wall at the heights H, left out where the wall is open."""
    s1 = face.L if s1 is None else s1
    gone = shapely.union_all([g.buffer(0.02) for g in holes]) if len(holes) else shapely.Polygon()
    rects = []
    for h in H:
        line = shapely.LineString([(s0, h), (s1, h)]).difference(gone)
        rects += [(g.coords[0][0], g.coords[-1][0], h, h + thick) for g in getattr(line, "geoms", [line]) if g.length > 0.05]
    return face.blocks(rects, out, 0.0, faces="f", fine=True, **look)


def screen(p, face, shape, thick=0.35, **look):
    """An upright slab with an outline of its own, seen from both sides: stepped parapets and gables. shape: in (s, h)."""
    face.sheet(shape, 0.0, -thick, **look)
    behind = p.face(face.plan(face.L, -thick), face.plan(0.0, -thick))
    behind.sheet(shapely.affinity.scale(shape, -1, 1, origin=(face.L / 2, 0)), 0.0, **look)
    return face


# Looks: colour and material in one word --------------------------------------------------------------------------------
LUMA = np.array([0.2126, 0.7152, 0.0722])


def _print(c):
    """What the daylight print in src/render/shaders/composite.frag.glsl makes of linear colours."""
    def curve(x):
        t = np.clip(x / 0.22, 0, 1)
        toe, tail = 1 - t * t * (3 - 2 * t), 1 - 0.46829 * np.exp(-2.24221 * (x - 0.51714))
        return np.where(x >= 0.51714, tail, 0.22 * (x / 0.22) ** 1.35 * toe + (0.22 + 1.05 * (x - 0.22)) * (1 - toe))

    c = np.maximum(c, 1e-6)
    light = c @ LUMA
    o = 0.65 * curve(c) + 0.35 * np.minimum(c / light * curve(light), 1.0)
    grey = o @ LUMA
    return np.clip(grey + 1.18 * (o - grey), 0, 1)


@lru_cache(None)
def from_photo(r, g, b):
    """The paint a wall needs to look on screen as it does in a photograph.

    A colour read from a photograph has been through a camera, which adds contrast to every channel and some saturation.
    Our picture is printed the same way, so the colour would get all that twice. Its chroma is taken back by what the print
    will add in ordinary daylight, and what shines almost white in the sun becomes the light grey that it is.
    """
    a = np.array([r, g, b], float) / 255
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    light, day = a @ LUMA, np.array([1.32, 1.25, 1.15])
    shown = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
    spread = lambda c: (c.max() - c.min()) / max(c.max(), 1e-6)
    goal, lo, hi = spread(shown(a)), 0.0, 1.0
    if spread(shown(_print(a * day))) > goal:
        for _ in range(24):
            k = (lo + hi) / 2
            lo, hi = (lo, k) if spread(shown(_print((light + k * (a - light)) * day))) > goal else (k, hi)
    t = float(np.clip((light - 0.3) / 0.5, 0, 1))
    return tuple(float(v) for v in 255 * shown((light + hi * (a - light)) * (1 - 0.18 * t * t * (3 - 2 * t))))


def look_of(mat):
    return lambda r, g, b, **kw: dict(color=from_photo(r, g, b), mat=mat) | kw


stone, brick, paint, matte, metal, concrete, cladding, wood = (look_of(m) for m in (STONE, BRICK, PAINT, MATTE, METAL, CONCRETE, CLADDING, WOOD))


def tone(look, k):
    """The same look, k times as bright."""
    return look | {"color": tuple(float(np.clip(c * k, 0, 255)) for c in look["color"])}


def sash(w, h, **kw):
    """Double-hung window: two panes with a meeting rail."""
    return dict(w=w, h=h, mull=(0, h / 2), bar=0.045, recess=0.16) | kw


def pair(w, h, **kw):
    """Two double-hung sashes side by side in one opening."""
    return dict(w=w, h=h, mull=(w / 2, h / 2), bar=0.055, recess=0.16) | kw


# Larger parts --------------------------------------------------------------------------------------------------------
def painted(face, layers, out=0.012, fine=False):
    """A picture on a wall. layers: [(shape in (s, h), look)...] from back to front; each is cut out of those behind it."""
    cover = None
    for shape, look in reversed(layers):
        g = shape.buffer(0) if cover is None else shape.buffer(0).difference(cover)
        face.sheet(g.simplify(0.01), out, fine=fine, **look)
        cover = shape.buffer(0) if cover is None else shapely.union_all([cover, shape.buffer(0)])
    return face


def arches(face, centers, w, spring, h0, h1, foot, depth, wall, inside, hood=None, rise=None, s0=0.0, s1=None, steps=10, reveal=None, out=0.0):
    """A wall with a row of arched openings. inside: keywords of Face.pane for what fills them; hood: (width, out, look)."""
    rise = w / 2 if rise is None else rise
    holes = [arch_shape(c, w, foot, spring + rise, rise, steps) for c in centers]
    face.cut(holes, h0, h1, depth, s0, s1, out, reveal=reveal, **wall)
    for c, g in zip(centers, holes):
        if inside is not None:
            face.pane(c - w / 2, c + w / 2, foot, spring + rise, out - depth, **inside)
        if hood:
            face.hood(g, hood[0], out + hood[1], above=spring, back=out, **hood[2])
    return holes


def gothic(c, w, h0, h1, rise=None, steps=6):
    """Pointed opening standing on h0 with its point at h1; rise: height of the two arcs (0.87 w is the usual one)."""
    r = w * 0.87 if rise is None else rise
    R = (r * r + w * w / 4) / w
    a = np.linspace(0, np.arcsin(min(1.0, r / R)), steps + 1)
    left = [(c - w / 2 + R - R * np.cos(t), h1 - r + R * np.sin(t)) for t in a]
    right = [(2 * c - x, y) for x, y in left[:-1]][::-1]
    return shapely.Polygon([(c - w / 2, h0), *left, *right, (c + w / 2, h0)][::-1])


def tracery(c, w, h0, h1, lights, rise=None, bar=0.09, rails=(), steps=6):
    """Bars of a pointed window whose mullions fork and cross in its head. rails: heights of level bars."""
    r = w * 0.87 if rise is None else rise
    R = (r * r + w * w / 4) / w
    spring = h1 - r
    a = np.linspace(0, np.arcsin(min(1.0, r / R)), steps + 1)
    lines = []
    for k in range(1, lights):
        x = c - w / 2 + w * k / lights
        lines.append(shapely.LineString([(x, h0), (x, spring)]))
        for side in (1, -1):
            lines.append(shapely.LineString([(x + side * (R - R * np.cos(t)), spring + R * np.sin(t)) for t in a]))
    lines += [shapely.LineString([(c - w / 2, y), (c + w / 2, y)]) for y in rails]
    return shapely.union_all([g.buffer(bar / 2, cap_style="flat", join_style="bevel", quad_segs=1) for g in lines]).intersection(gothic(c, w, h0, h1, rise, steps)).simplify(0.01)


def lancet(f, c, w, h0, h1, trim, glass=None, lights=1, rise=None, hood=(0.16, 0.1), bar=0.09, rails=(), out=0.0, depth=0.0, sill=True, fine=False, steps=6):
    """Pointed window. depth: how far the glass lies behind the wall, for walls that were cut open there; 0 sets it on the wall."""
    g = gothic(c, w, h0, h1, rise, steps)
    f.sheet(g, out - depth + 0.012, **(glass or dict(color=(38, 41, 46), mat=GLASS)))
    if lights > 1 or rails:
        f.sheet(tracery(c, w, h0, h1, lights, rise, bar, rails, steps), out - depth + 0.05, fine=fine, **trim)
    if hood:
        f.hood(g, hood[0], out + hood[1], above=h0, back=out, **trim)
    if sill:
        f.blocks([(c - w / 2 - hood[0] - 0.05, c + w / 2 + hood[0] + 0.05, h0 - 0.16, h0)] if hood else [(c - w / 2, c + w / 2, h0 - 0.12, h0)], out + (hood[1] if hood else 0.05) + 0.05, out, faces="flrtb", **trim)
    return g


def voussoirs(face, hole, wide, step=0.2, above=None, out=(0.035, 0.05, 0.065), joint=0.012, tints=(0.9, 0.97, 1.0, 1.04, 1.08), seed=1, **look):
    """Wedge-shaped stones round an arched or round opening, in the fine mesh. above: foot of the ring; without it the ring is closed."""
    rng = np.random.default_rng(seed)
    ring = hole.buffer(wide, join_style="mitre", mitre_limit=3).difference(hole)
    edge = shapely.LineString(hole.exterior.coords)
    x0, y0, x1, y1 = ring.bounds
    if above is not None:
        ring = ring.intersection(shapely.box(x0, above, x1, y1))
        edge = shapely.line_merge(edge.intersection(shapely.box(x0, above, x1, y1)))
        edge = max(shapely.get_parts(edge), key=lambda g: g.length)
    n = max(3, int(round(edge.length / step)))
    n += above is not None and n % 2 == 0  # an odd number leaves a whole stone at the top
    cuts = []
    for d in np.arange(0 if above is None else 1, n) * edge.length / n:
        q, r = (np.array(edge.interpolate(np.clip(d + e, 0, edge.length)).coords[0]) for e in (-0.02, 0.02))
        away = np.array([q[1] - r[1], r[0] - q[0]]) / max(np.hypot(*(r - q)), 1e-9)
        m = (q + r) / 2
        if hole.contains(shapely.Point(m + away * 0.05)):
            away = -away
        cuts.append(shapely.LineString([m - away * 0.05, m + away * 2.2 * wide]))
    for stone_ in shapely.get_parts(ring.difference(shapely.union_all(cuts).buffer(joint / 2, cap_style="flat"))):
        if stone_.area > 0.004:
            face.sheet(stone_, out[rng.integers(len(out))], 0.0, fine=True, **tone(look, tints[rng.integers(len(tints))]))


def leaf(b, x, y, angle, size, z=0.03, side=1, **look):
    """A carved leaf with a groove down its middle, growing from (x, y) at `angle` degrees; side -1: its mirror image."""
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    p = [(side * (x + u * c - v * s), y + u * s + v * c, z + h) for u, v, h in ((0, 0, 0), (0.4 * size, 0.27 * size, 0.035), (size, 0, 0.01), (0.4 * size, -0.27 * size, 0.035))]
    b.flat(p, [(0, 3, 2), (0, 2, 1)] if side > 0 else [(0, 2, 3), (0, 1, 2)], **look)


def merlons(f, s0, s1, h, wide, gap, tall, out, back, look, cap=None, ends=True, faces="flrt"):
    """Battlements between s0 and s1 standing on h; with `cap` each carries a coping."""
    n = max(1, int(round((s1 - s0 + (gap if ends else -gap)) / (wide + gap))))
    step = (s1 - s0 - (wide if ends else -gap)) / max(n - 1 if ends else n, 1)
    a = [s0 + step * k + (0 if ends else gap / 1.0) for k in range(n)]
    f.blocks([(q, q + wide, h, h + tall) for q in a], out, back, faces=faces, **look)
    if cap:
        f.blocks([(q - 0.05, q + wide + 0.05, h + tall, h + tall + 0.12) for q in a], np.asarray(out) + 0.05, back - 0.05, faces="flrtb" + ("i" if "i" in faces else ""), **cap)
    return f


def cross(b, foot, h, look, arm=0.62, bar=0.14, along=(1.0, 0.0), rise=0.66):
    """Standing cross: foot (scene point), h metres high, arms along a direction of the plan."""
    x, y, z = foot
    b.box((x, y + h / 2, z), (bar, h, bar), **look)
    t = np.array([along[0], 0.0, -along[1]]) * h * arm / 2
    m = np.array([x, y + h * rise, z])
    b.beam(tuple(m - t), tuple(m + t), bar, bar, **look)
    return b


def oriel(p, face, s, w, deep, h0, h1, rows, win, look, side=0.7, sidewin=None, floor=True):
    """A stack of bay windows with slanting sides, `w` wide at the wall and `deep` metres out."""
    a = [face.plan(s - w / 2), face.plan(s - w / 2 + side, deep), face.plan(s + w / 2 - side, deep), face.plan(s + w / 2)]
    for i, (q, r) in enumerate(zip(a, a[1:])):
        f = p.face(q, r)
        k = win if i == 1 else sidewin
        if k:
            f.win(0, f.L, h0, h1, rows, 1, k, **look)
        else:
            f.wall(0, f.L, h0, h1, **look)
    lid(face.b, a, h1, **look)
    if floor:
        flatten(face.b, shapely.Polygon(ccw(a)), lambda q: np.stack([q[:, 0], np.full(len(q), h0), -q[:, 1]], 1), -UP, True, **(look | {"ao": 0.5}))
    return a


def decks(face, h0, floors, storey, wall, rail=1.1, s0=0.0, s1=None, out=0.12, deep=0.5, bay=9.0, level=None, slab=0.35, top=True, posts=0.5):
    """Open parking levels: a heavy parapet band in front of every floor and a dark gap above it.

    h0: height of the first floor's surface; the bands reach from `slab` below each floor to `rail` above it.
    """
    s1 = face.L if s1 is None else s1
    n = max(1, int(round((s1 - s0) / bay)))
    gap = storey - rail - slab
    face.win(s0, s1, h0 - slab, h0 - slab + storey * floors, floors, n,
             dict(w=(s1 - s0) / n - posts, h=gap, lift=(rail + slab) / 2 - 0.0, recess=deep, bar=0.002, frame=wall["color"], deck=True, use=PARKING) | ({} if level is None else {"level": level}), **wall)
    y = [h0 + storey * k for k in range(floors)]
    face.blocks([(s0, s1, k - slab, k + rail) for k in y], out, 0.0, faces="flrtb", **wall)
    roof_ = h0 + storey * floors
    if top:
        face.blocks([(s0, s1, roof_ - slab, roof_ + rail)], out, 0.0, faces="flrtbi", **wall)
    else:
        face.wall(s0, s1, roof_ - slab, roof_, **wall)
    return face


def letters(face, words, x, h, cap, look, font="archivo-black", glow_kcd=0.0, prog=WITH_POWER, **kw):
    """Sign letters with dark edges; glow_kcd: how bright they shine after dark."""
    return face.text(words, x, h, cap, font=font, light=glow_kcd, prog=prog, **({"side": (40, 40, 42)} | look | kw))


def blade(p, face, s, h0, h1, wide, thick, look, words, letter, cap=None, font="oswald", kcd=0.0, out=0.35, upright=True, **kw):
    """A sign that stands out from the wall and is read from both sides along the street."""
    a, c = face.plan(s, out), face.plan(s, out + wide)
    t = face.t * thick / 2
    for sign, (q, r) in ((-1, (a, c)), (1, (c, a))):
        q, r = np.array(q) + t * sign, np.array(r) + t * sign
        f = Face(face.b, face.d, q, r)
        f.wall(0, wide, h0, h1, **look)
        if upright:
            step = (h1 - h0 - 0.3) / len(words)
            for k, ch in enumerate(words):
                if ch != " ":
                    f.text(ch, wide / 2, h1 - 0.15 - step * (k + 0.5) - (cap or step * 0.7) / 2, cap or step * 0.7, 0.03, font, light=kcd, prog=WITH_POWER, depth=0.03, **letter, **kw)
        else:
            f.text(words, wide / 2, (h0 + h1) / 2 - (cap or 0.5) / 2, cap or 0.5, 0.03, font, light=kcd, prog=WITH_POWER, depth=0.03, **letter, **kw)
    f = Face(face.b, face.d, np.array(c) - t, np.array(c) + t)
    f.wall(0, thick, h0, h1, **look)
    e = Face(face.b, face.d, np.array(a) - t, np.array(c) - t)
    e.blocks([(0, wide, h0, h1)], thick * 0.0, -thick, faces="tb", **look)
    for y in (h0 + (h1 - h0) * 0.2, h0 + (h1 - h0) * 0.8):
        face.d.beam(face.at(s, y, 0), face.at(s, y, out + 0.05), 0.07, 0.07, color=(50, 50, 52), mat=PAINT)
    return face


def ladder(face, s, w, h0, h1, storey, look=None, s_door=0.0):
    """Iron fire escape: a landing at every floor and flights that change direction."""
    look = look or paint(46, 45, 44)
    d = face.d
    n = int(round((h1 - h0) / storey))
    for k in range(n + 1):
        y = h0 + k * storey
        face.blocks([(s - w / 2, s + w / 2, y - 0.06, y)], 1.05, 0.0, faces="flrtb", fine=True, **look)
        for h in (0.5, 1.0):
            for q, r in (((s - w / 2, 0.0), (s - w / 2, 1.05)), ((s - w / 2, 1.05), (s + w / 2, 1.05)), ((s + w / 2, 1.05), (s + w / 2, 0.0))):
                d.beam(face.at(q[0], y + h, q[1]), face.at(r[0], y + h, r[1]), 0.04, 0.04, **look)
        for x in (-w / 2, 0, w / 2):
            d.beam(face.at(s + x, y, 1.05), face.at(s + x, y + 1.0, 1.05), 0.04, 0.04, up=(1, 0, 0), **look)
        if k < n:
            e = 1 if k % 2 else -1
            for z in (0.35, 0.95):
                d.beam(face.at(s + e * w * 0.42, y, z), face.at(s - e * w * 0.3, y + storey, z), 0.05, 0.16, **look)
            for i in range(1, 9):
                x = s + e * w * (0.42 - 0.72 * i / 9)
                d.beam(face.at(x, y + storey * i / 9, 0.35), face.at(x, y + storey * i / 9, 0.95), 0.2, 0.03, **look)
    return face
