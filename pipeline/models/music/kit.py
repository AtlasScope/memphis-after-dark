"""What the music places share beyond models/arch.py: sheets, elevations, roofs, lettering on curves, ground.

Plans are metres east and north of a sheet's origin, heights are scene heights (above the zero of the river gauge). A Face is
one side of a building drawn as an elevation: s metres from its left end seen from outside, h metres above `base`, `out`
metres in front of the wall line. A look is a dict of what MeshBuilder.add takes: color, mat, ao, light, prog, and `grain`,
which makes the courses of a material finer (2) or coarser (0.5).
"""
import sys
from pathlib import Path

import numpy as np
import shapely
import shapely.affinity

HERE = Path(__file__).resolve().parent
for p in (HERE.parents[1], HERE.parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import common  # noqa: E402
from arch import Frame, arch_shape, ccw, flag, gable, grow, hip, mast, railing, stairs, up  # noqa: E402,F401
from mesh_format import (BRICK, CARPAINT, CHURCH, CIVIC, CLADDING, CONCRETE, CORRUGATED, FLATS, GLASS, HOTEL, HOUSE, LAMP, LATTICE, LIGHTBOX, MATTE, METAL, MIRROR, OFFICE,  # noqa: E402,F401
                         PAINT, PARKING, PLANTING, POOL, RUBBER, SCHOOL, SCREEN, SHOP, SHOW, STONE, WAREHOUSE, WITH_LAMPS, WITH_POWER, WOOD, MeshBuilder, lettering, linear)

UP = np.array([0.0, 1.0, 0.0])
NAVD = 56.092
TURF = 19  # mown grass, see solid.frag.glsl
LAMPLIGHT = 10  # program of walls and ceilings in the light of warm lamps, see `on` in solid.frag.glsl
LEAFY = 1950.0  # added to both uv of PLANTING it makes solid.frag.glsl draw the small leaves of a clipped shrub


class Flood:
    """Small floodlights near a surface. Given as its `light`, they give every corner what falls on it from where they stand."""

    def __init__(self, lamps, candela):
        self.lamps, self.candela = np.asarray(lamps, float).reshape(-1, 3), candela


class Builder(MeshBuilder):
    """A mesh builder that takes the grain of a material: how large its bricks, boards or stones are drawn, against their usual size.

    What glows by itself (tubes, lit letters, boards) goes into the light-box material: the night picture is exposed for the
    street, and in the plain materials everything above some 0.01 kcd/m2 turns white. Only the floodlights of a game may dazzle.
    """

    def add(self, pos, nrm, tri, color=(200, 200, 200), mat=MATTE, light=0.0, prog=WITH_LAMPS, uv=None, grain=1.0, **kw):
        if isinstance(light, Flood):
            light = shine(pos, nrm, light.lamps, light.candela, color)
        elif mat in (PAINT, METAL, LAMP) and not callable(light) and np.max(light) > 0.008 and not (mat == LAMP and prog == SHOW):
            mat = LIGHTBOX
        uv = uv if uv is None or grain == 1.0 else np.asarray(uv, float) * grain
        return super().add(pos, nrm, tri, color=color, mat=mat, light=light, prog=prog, uv=uv, **kw)


class Ground:
    """Scene heights of the bare ground, bilinear: the one-metre model downtown, the four-metre one elsewhere, as the app draws it."""

    def __init__(self):
        self.sets = {}
        self.kept = {}

    def __call__(self, e, n):
        return float(self.many([(e, n)])[0])

    def many(self, points):
        from scipy.ndimage import map_coordinates

        p = np.atleast_2d(np.asarray(points, float))
        box = np.floor([*p.min(0), *p.max(0)]) / 64
        near = -3490 < p[:, 0].min() and p[:, 0].max() < 2990 and -4490 < p[:, 1].min() and p[:, 1].max() < 3490
        name = "r0_1m" if near else "r1_4m"
        key = (name, *np.floor(box[:2]).astype(int), *np.ceil(box[2:] + 0.02).astype(int))
        if key not in self.kept:
            import rasterio
            from rasterio.windows import from_bounds

            if name not in self.sets:
                self.sets[name] = rasterio.open(common.RAW / "ground" / f"{name}.tif")
            f = self.sets[name]
            pad = 3 * f.res[0]
            w = from_bounds(key[1] * 64 - pad, key[2] * 64 - pad, key[3] * 64 + pad, key[4] * 64 + pad, f.transform).round_offsets().round_lengths()
            self.kept[key] = f.read(1, window=w, boundless=True, fill_value=np.nan).astype(float) - NAVD, f.window_transform(w), f.res[0]
        a, t, r = self.kept[key]
        return map_coordinates(a, [(t.f - p[:, 1]) / r - 0.5, (p[:, 0] - t.c) / r - 0.5], order=1, mode="nearest")


GROUND = Ground()


class Sheet:
    """Everything drawn into one pair of meshes: the shapes seen from afar and the fine work seen from near."""

    def __init__(self, name, east, north):
        self.name, self.origin = name, (float(east), float(north))
        self.main, self.fine, self.close = Builder(name), Builder(name + "-fine"), Builder(name + "-close")
        self.bulbs = Builder(name + "-bulbs")  # one corner a bulb: src/world/Landmarks.ts makes them points of light
        self.places, self.plans = [], []

    def frame(self, east, north, turn=0.0):
        return Frame(east, north, turn, self.origin)

    def local(self, ring):
        """World east and north to plan coordinates of this sheet."""
        return [(float(e) - self.origin[0], float(n) - self.origin[1]) for e, n in ring]

    def world(self, ring):
        return [(float(e) + self.origin[0], float(n) + self.origin[1]) for e, n in ccw(ring)]

    def keep(self, ring):
        """Marks paved or mown ground, a polygon or a ring of plan points."""
        keep(ring if hasattr(ring, "geom_type") else shapely.Polygon(ring).buffer(0), self.origin)

    def ground(self, p):
        """Height of the ground at a plan point."""
        return GROUND(p[0] + self.origin[0], p[1] + self.origin[1])

    def on(self, ground):
        """Tells both meshes where the ground is, for street light on the walls."""
        self.main.ground = self.fine.ground = self.close.ground = ground
        return self.main, self.fine

    def face(self, a, c, base):
        return Face(self.main, self.fine, a, c, base, self.close)

    def faces(self, ring, base):
        r = ccw(ring)
        return [self.face(p, q, base) for p, q in zip(r, np.roll(r, -1, 0))]

    def place(self, id, name, detail, ring, base, top, basis="reconstructed", clear=True):
        """Makes a building something to point at and takes the city's generic one off its plan."""
        w = self.world(ring)
        self.places.append({"id": id, "name": name, "detail": detail, "basis": basis, "ring": w, "base": base, "top": top})
        if clear:
            self.plans.append(self.world(grow(ring, 0.6)))

    def clear(self, ring, more=0.6):
        self.plans.append(self.world(grow(ring, more) if more else ring))


# Low level -----------------------------------------------------------------------------------------------------------
def quads(b, p, uv=None, grain=1.0, mark=0.0, **look):
    """Flat four-cornered faces, (n, 4, 3) scene points counter-clockwise from outside, each with its own normal. mark: added to uv."""
    p = np.asarray(p, float).reshape(-1, 4, 3)
    n = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
    m = np.linalg.norm(n, axis=1)
    ok = m > 1e-7
    if not ok.any():
        return b
    count = len(ok)
    p, n = p[ok], n[ok] / m[ok][:, None]
    if uv is None:
        t = np.stack([n[:, 2], 0 * n[:, 0], -n[:, 0]], 1)
        size = np.linalg.norm(t, axis=1)
        t = np.where((size < 1e-3)[:, None], [1.0, 0, 0], t / np.maximum(size, 1e-9)[:, None])
        uv = np.stack([np.einsum("nki,ni->nk", p, t), np.einsum("nki,ni->nk", p, np.cross(n, t))], -1)
        uv = uv - np.floor(uv.reshape(-1, 2).min(0) / 7.2) * 7.2
    else:
        uv = np.asarray(uv, float).reshape(-1, 4, 2)[ok]
    k = np.arange(len(p))[:, None] * 4
    for key in ("ao", "light"):  # one value per face is allowed
        if np.ndim(look.get(key)) == 1 and len(look[key]) == count:
            look = look | {key: np.repeat(np.asarray(look[key])[ok], 4)}
    if np.ndim(look.get("color")) == 2 and len(look["color"]) == count:
        look = look | {"color": np.repeat(np.asarray(look["color"], float)[ok], 4, 0)}
    return b.add(p.reshape(-1, 3), np.repeat(n, 4, 0), np.concatenate([k + [0, 1, 2], k + [0, 2, 3]]), uv=uv.reshape(-1, 2) * grain + mark, **look)


def flatten(b, shape, place, normal, turn=False, grain=1.0, shift=(0.0, 0.0), **look):
    """Fills a flat shapely shape. place: its (n, 2) points to scene points; turn: the shape is seen from behind."""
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
        uv = (q + shift) if q.min() + min(shift) >= 0 else q - np.floor(q.min(0) / 7.2) * 7.2
        b.add(place(q), np.tile(normal, (len(q), 1)), np.where(cw[:, None], t[:, ::-1], t), uv=uv * grain, **look)
    return b


def offset(line, d):
    """An open line of a plan moved d metres outwards (left to right seen from outside) with mitred corners."""
    p = np.asarray(line, float)
    e = np.diff(p, axis=0)
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    n = np.stack([e[:, 1], -e[:, 0]], 1)
    a, c = np.concatenate([n[:1], n]), np.concatenate([n, n[-1:]])
    return p + (a + c) * d / np.maximum(1 + np.sum(a * c, 1, keepdims=True), 0.25)


def run(b, line, profile, y, closed=False, caps=True, **look):
    """A moulding along a line of a plan. profile: [(out, up)...] in metres, underside first."""
    pr = np.asarray(profile, float)
    if closed:
        r = ccw(line)
        shut = lambda g: np.concatenate([g, g[:1]])
        rows = [np.array([up(q, y + h) for q in shut(grow(r, o) if o else r)]) for o, h in pr]
    else:
        rows = [np.array([up(q, y + h) for q in offset(line, o)]) for o, h in pr]
    p = [np.stack([lo[:-1], lo[1:], hi[1:], hi[:-1]], 1) for lo, hi in zip(rows, rows[1:])]
    shade = np.repeat([0.55 if o1 > o0 + 1e-6 and abs(y1 - y0) < 0.6 * (o1 - o0) else 1.0 for (o0, y0), (o1, y1) in zip(pr, pr[1:])], len(rows[0]) - 1)
    quads(b, np.concatenate(p), **({"ao": shade} | look))
    if caps and not closed:
        back = min(0.0, pr[:, 0].min())
        g = shapely.Polygon(np.concatenate([pr, [[back, pr[-1, 1]], [back, pr[0, 1]]]])).buffer(0)
        for side, (p0, p1) in enumerate(((line[0], line[1]), (line[-1], line[-2]))):
            t = np.subtract(p1, p0) / np.linalg.norm(np.subtract(p1, p0))
            o = np.array([t[1], -t[0]]) * (1 if side == 0 else -1)
            flatten(b, g, lambda q: np.stack([p0[0] + o[0] * q[:, 0], y + q[:, 1], -(p0[1] + o[1] * q[:, 0])], 1), np.array([-t[0], 0, t[1]]), side == 1, **look)
    return b


# Sections for run(), one metre high and one metre out: scale with moulding().
SECTIONS = {
    "classical": [(0, 0), (0.10, 0.0), (0.10, 0.2), (0.22, 0.3), (0.22, 0.45), (0.80, 0.52), (0.80, 0.74), (0.92, 0.86), (1.0, 1.0), (0.0, 1.0)],
    "plain": [(0, 0), (0.2, 0.0), (0.2, 0.4), (0.85, 0.5), (0.85, 0.9), (1.0, 1.0), (0.0, 1.0)],
    "band": [(0, 0), (1, 0), (1, 1), (0, 1)],
    "cavetto": [(0, 0), (0.12, 0.0), (0.12, 0.14), (0.0, 0.16), (0.04, 0.4), (0.18, 0.62), (0.45, 0.8), (0.95, 0.88), (1.0, 0.88), (1.0, 1.0), (0.0, 1.0)],
}


def moulding(kind, h, out):
    return [(o * out, y * h) for o, y in SECTIONS[kind]]


class Face:
    """One side of a building seen as an elevation, see the head of this file. b: seen from afar, d: seen from near."""

    def __init__(self, b, d, a, c, base=0.0, k=None):
        self.b, self.d, self.k, self.base = b, d, k or d, base
        self.a, self.c = np.asarray(a, float), np.asarray(c, float)
        self.L = float(np.hypot(*(self.c - self.a)))
        self.t = (self.c - self.a) / self.L
        self.o = np.array([self.t[1], -self.t[0]])
        self.right = np.array([self.t[0], 0.0, -self.t[1]])
        self.away = np.array([self.o[0], 0.0, -self.o[1]])

    def pick(self, fine):
        """0: seen from afar, 1: fine work, 2: work so thin that it is only drawn close by (wires, handwriting)."""
        return (self.b, self.d, self.k)[int(fine)]

    def plan(self, s, out=0.0):
        q = self.a + self.t * s + self.o * out
        return (float(q[0]), float(q[1]))

    def at(self, s, h, out=0.0):
        """Scene points of an elevation; numbers or arrays."""
        s, h, out = np.broadcast_arrays(np.asarray(s, float), np.asarray(h, float), np.asarray(out, float))
        return np.stack([self.a[0] + s * self.t[0] + out * self.o[0], h + self.base, -(self.a[1] + s * self.t[1] + out * self.o[1])], -1)

    def sub(self, s0, s1, out=0.0):
        """Part of this side as a side of its own, moved out by `out`."""
        return Face(self.b, self.d, self.plan(s0, out), self.plan(s1, out), self.base, self.k)

    # Walls -----------------------------------------------------------------------------------------------------------
    def wall(self, s0, s1, h0, h1, out=0.0, fine=False, **look):
        return self.blocks([(s0, s1, h0, h1)], out, faces="f", fine=fine, **look)

    def win(self, s0, s1, h0, h1, rows, cols, win, out=0.0, fine=False, grain=1.0, cell=(0, 0), **look):
        """Wall with rows x cols windows. win: keywords of MeshBuilder.glazing.

        cell: number of its first window, across and up, so that walls sharing one pattern do not all light the same panes."""
        b = self.pick(fine)
        n = lambda x: max(0.05, round(x / 0.05) * 0.05)
        part = b.glazing(**({"bay": n((s1 - s0) / cols), "storey": n((h1 - h0) / rows)} | win))
        p, q = self.plan(s0, out), self.plan(s1, out)
        b.wall((p[0], -p[1]), (q[0], -q[1]), h0 + self.base, h1 + self.base, part=part, cols=cols, rows=rows, **look)
        if any(cell):
            b.uv[-1] = b.uv[-1] + np.multiply(cell, b.presets[part - 1][:2])
        return self

    def pane(self, s0, s1, h0, h1, out=0.0, mull=(0, 0), fine=False, bar=0.035, color=(120, 120, 118), mat=MATTE, ao=1.0, cell=(0, 0), **win):
        """One sheet of framed glass that fills its place. mull: how many lights across and up."""
        w, h = s1 - s0, h1 - h0
        # Bars are counted from the middle of a pane. An odd number of lights becomes the visible part of a pane that has
        # one light more, so that the bars stand right and the whole window is lit or dark as one.
        more = [n > 1 and n % 2 for n in mull]
        size = [x * (n + 1) / n if odd else x for x, n, odd in zip((w, h), mull, more)]
        self.win(s0, s1, h0, h1, 1, 1, dict(bay=size[0], storey=size[1], w=size[0], h=size[1], recess=0.0, mull=tuple(x / n if n > 1 else 0 for x, n in zip((w, h), mull)), bar=bar) | win,
                 out=out, fine=fine, cell=cell, color=color, mat=mat, ao=ao)
        if any(more):
            b = self.pick(fine)
            start = np.multiply(cell, b.presets[int(b.p[-1][0, 3]) - 1][:2])
            b.uv[-1] = start + (b.uv[-1] - start) * [w / size[0], h / size[1]] + [w / mull[0] if more[0] else 0.0, h / mull[1] if more[1] else 0.0]
        return self

    def blocks(self, rects, out, back=0.0, faces="flrtb", fine=False, soft=0.55, **look):
        """Bodies standing on the wall: rects [(s0, s1, h0, h1)...], from `back` to `out` metres in front of it.

        faces: f front, l left, r right, t top, b underside. soft: how open to the sky the underside is.
        """
        r = np.asarray(rects, float).reshape(-1, 4)
        if not len(r):
            return self
        s0, s1, h0, h1 = r.T
        o, k = np.broadcast_to(np.asarray(out, float), s0.shape), np.broadcast_to(np.asarray(back, float), s0.shape)
        P = lambda *q: np.stack([self.at(*x) for x in q], 1)
        base, shift = -np.floor(min(h0.min(), 0) / 7.2) * 7.2, -np.floor(min(s0.min(), 0) / 7.2) * 7.2
        U = lambda *q: np.stack([np.stack(np.broadcast_arrays(x, y), -1) for x, y in q], 1)
        want = {
            "f": lambda: (P((s0, h0, o), (s1, h0, o), (s1, h1, o), (s0, h1, o)), U((s0 + shift, h0 + base), (s1 + shift, h0 + base), (s1 + shift, h1 + base), (s0 + shift, h1 + base)), 1.0),
            "l": lambda: (P((s0, h0, k), (s0, h0, o), (s0, h1, o), (s0, h1, k)), U((k * 0, h0 + base), (o - k, h0 + base), (o - k, h1 + base), (k * 0, h1 + base)), 0.9),
            "r": lambda: (P((s1, h0, o), (s1, h0, k), (s1, h1, k), (s1, h1, o)), U((k * 0, h0 + base), (o - k, h0 + base), (o - k, h1 + base), (k * 0, h1 + base)), 0.9),
            "t": lambda: (P((s0, h1, o), (s1, h1, o), (s1, h1, k), (s0, h1, k)), U((s0 + shift, k * 0), (s1 + shift, k * 0), (s1 + shift, o - k), (s0 + shift, o - k)), 1.0),
            "b": lambda: (P((s0, h0, k), (s1, h0, k), (s1, h0, o), (s0, h0, o)), U((s0 + shift, k * 0), (s1 + shift, k * 0), (s1 + shift, o - k), (s0 + shift, o - k)), soft),
        }
        got = [want[f]() for f in faces]
        ao = np.concatenate([np.full(len(s0), g[2]) for g in got]) * look.pop("ao", 1.0)
        quads(self.pick(fine), np.concatenate([g[0] for g in got]), np.concatenate([g[1] for g in got]), ao=ao, **look)
        return self

    def hollow(self, s0, s1, h0, h1, depth, sides="lrtb", fine=False, out=0.0, **look):
        """The inner sides of an opening that goes `depth` metres into the wall."""
        k = out - depth
        c = {"l": [(s0, h0, out), (s0, h0, k), (s0, h1, k), (s0, h1, out)], "r": [(s1, h0, k), (s1, h0, out), (s1, h1, out), (s1, h1, k)],
             "t": [(s0, h1, k), (s1, h1, k), (s1, h1, out), (s0, h1, out)], "b": [(s0, h0, out), (s1, h0, out), (s1, h0, k), (s0, h0, k)]}
        shade = {"l": 0.75, "r": 0.75, "t": 0.5, "b": 0.8}
        quads(self.pick(fine), [[self.at(*q) for q in c[x]] for x in sides], **({"ao": np.array([shade[x] for x in sides])} | look))
        return self

    def cut(self, shape, holes=(), depth=0.3, out=0.0, reveal=None, fine=False, **look):
        """A wall of any outline, a shapely shape in (s, h), with openings whose sides go `depth` metres in."""
        g = shape
        if len(holes):
            g = g.difference(shapely.union_all(list(holes)))
        self.sheet(g, out, fine=fine, **look)
        if depth > 0:
            for h in holes:
                h = h.intersection(shape)
                for q in getattr(h, "geoms", [h]):
                    r = ccw(q)
                    a, c = r, np.roll(r, -1, 0)
                    low = shape.bounds[1]
                    keep = ~((np.abs(a[:, 1] - low) < 1e-6) & (np.abs(c[:, 1] - low) < 1e-6))
                    a, c = a[keep], c[keep]
                    quads(self.pick(fine), np.stack([self.at(a[:, 0], a[:, 1], out - depth), self.at(a[:, 0], a[:, 1], out), self.at(c[:, 0], c[:, 1], out), self.at(c[:, 0], c[:, 1], out - depth)], 1),
                          **({"ao": 0.65} | look | (reveal or {})))
        return self

    def sheet(self, shape, out=0.0, back=None, fine=False, side=None, **look):
        """A flat shape in (s, h) standing `out` metres in front; with `back` its edges are drawn from there."""
        b = self.pick(fine)
        x0, y0 = shape.bounds[:2] if not shape.is_empty else (0, 0)
        shift = (-np.floor(min(x0, 0) / 7.2) * 7.2, -np.floor(min(y0, 0) / 7.2) * 7.2)
        flatten(b, shape, lambda q: self.at(q[:, 0], q[:, 1], out), self.away, shift=shift, **look)
        if back is not None:
            edge(b, shape, lambda q, o: self.at(q[:, 0], q[:, 1], o), back, out, **({"ao": 0.85} | look | (side or {})))
        return self

    # Mouldings, signs ------------------------------------------------------------------------------------------------
    def run(self, profile, h, s0=0.0, s1=None, out=0.0, caps=True, fine=False, **look):
        """A level moulding along this side."""
        run(self.pick(fine), [self.plan(s0, out), self.plan(self.L if s1 is None else s1, out)], profile, h + self.base, False, caps, **look)
        return self

    def row(self, step, s0=0.0, s1=None, size=0.0):
        """Middles of evenly spaced things about `step` apart that leave half a step free at both ends."""
        s1 = self.L if s1 is None else s1
        n = max(1, int(round((s1 - s0) / step)))
        return s0 + (np.arange(n) + 0.5) * (s1 - s0) / n

    def studs(self, S, w, h0, h1, out, back=0.0, faces="flrb", fine=True, **look):
        """The same small block at many places: modillions, dentils, corbels."""
        return self.blocks([(s - w / 2, s + w / 2, h0, h1) for s in S], out, back, faces=faces, fine=fine, **look)

    def text(self, s, x, h, cap, out=0.1, font="archivo-black", fine=False, wide=None, **kw):
        """Letters on the wall. x: their middle, or an end with align; wide: made smaller when they are longer than this."""
        if wide:
            cap *= min(1.0, wide / lettering(s, font, kw.get("weight"), cap, kw.get("spacing", 0.0), 1)[1])
        (self.pick(fine)).text(s, self.at(x, h, out), right=self.right, up=UP, cap=cap, font=font, **kw)
        return self

    def lit(self, s0, s1, h0, h1, lamps, cd, out=0.0, step=0.5, fine=False, **look):
        """Piece of wall in the light of small lamps beside it; lamps: scene points, cd: candela of each."""
        s, h = np.meshgrid(*(np.linspace(a, c, max(2, int(np.ceil((c - a) / step)) + 1)) for a, c in ((s0, s1), (h0, h1))))
        P = self.at(s, h, out)
        light = shine(P, self.away, lamps, cd, look["color"])
        skin(self.pick(fine), P, np.broadcast_to(self.away, P.shape), uv=np.stack([s - s0, h - h0], -1), light=light.ravel(), prog=WITH_LAMPS, **look)
        return self

    def awning(self, s0, s1, h, out=1.3, drop=0.8, color=(40, 74, 60), valance=0.2, slat=0.0, fine=False, scallop=0.0):
        """Sloping canvas or striped metal over an opening. slat: width of its stripes; scallop: depth of its cut hem."""
        b = self.pick(fine)
        n = max(1, int(round((s1 - s0) / slat))) if slat else 1
        s = np.linspace(s0, s1, n + 1)
        c = np.asarray(color, float)
        tone = np.array([c * (1.0 if k % 2 == 0 else 0.72) for k in range(n)])
        a, z = s[:-1], s[1:]
        top = np.stack([self.at(a, h - drop, out), self.at(z, h - drop, out), self.at(z, h, 0.03), self.at(a, h, 0.03)], 1)
        hem = np.stack([self.at(a, h - drop - valance, out), self.at(z, h - drop - valance, out), self.at(z, h - drop, out), self.at(a, h - drop, out)], 1)
        for p in (top, hem):
            quads(b, p, color=tone, mat=PAINT if slat else MATTE)
            quads(b, p[:, ::-1], color=tone * 0.8, mat=MATTE, ao=0.6)
        side = shapely.Polygon([(0.03, h - drop), (out, h - drop), (0.03, h)])
        for x, turn in ((s0, True), (s1, False)):
            n_ = self.right * (-1 if turn else 1)
            put = lambda q: self.at(np.full(len(q), x), q[:, 1], q[:, 0])
            flatten(b, side, put, n_, turn=not turn, color=c * 0.9)
            flatten(b, side, put, -n_, turn=turn, color=c * 0.7, ao=0.6)
        if scallop:
            k = max(2, int(round((s1 - s0) / 0.22)))
            w = (s1 - s0) / k
            m = s0 + (np.arange(k) + 0.5) * w
            y = h - drop - valance
            for i in range(k):
                g = shapely.Polygon([(m[i] - w / 2, y), (m[i] - w * 0.3, y - scallop * 0.8), (m[i], y - scallop), (m[i] + w * 0.3, y - scallop * 0.8), (m[i] + w / 2, y)])
                self.sheet(g, out, fine=True, color=c)
        return self


def edge(b, shape, place, back, out, **look):
    """The sides of a flat shape that stands off a surface. place(q, d): its points d metres out."""
    for g in getattr(shape, "geoms", [shape]):
        if g.is_empty or g.geom_type != "Polygon":
            continue
        g = shapely.geometry.polygon.orient(g)
        for r in [g.exterior, *g.interiors]:
            q = np.asarray(r.coords)
            a, c = q[:-1], q[1:]
            quads(b, np.stack([place(a, back), place(c, back), place(c, out), place(a, out)], 1), **look)
    return b


def plate(b, shape, at, right, upward=(0, 1, 0), depth=0.08, side=None, back=False, **look):
    """Any flat shape (shapely, metres) as a solid sign standing free or on a wall, set up like MeshBuilder.text."""
    at, right, upward = (np.asarray(v, float) for v in (at, right, upward))
    right, upward = right / np.linalg.norm(right), upward / np.linalg.norm(upward)
    out = np.cross(right, upward)
    place = lambda q, d: at + np.outer(q[:, 0], right) + np.outer(q[:, 1], upward) + out * d
    flatten(b, shape, lambda q: place(q, depth), out, **look)
    if back:
        flatten(b, shape, lambda q: place(q, 0.0), -out, turn=True, **look)
    if side is not None and depth > 0:
        edge(b, shape, place, 0.0, depth, **({k: v for k, v in look.items() if k not in ("light", "prog")} | side))
    return b


def arc_letters(s, r, cap, font="archivo-black", weight=None, middle=90.0, inward=False, spacing=0.0, curve=3):
    """Letters round a circle as one flat shape about its middle. middle: angle of the word's middle in degrees,
    counter-clockwise from the right; inward: feet on the outside, for the lower half of a round sign."""
    out, a = [], []
    for ch in s:
        shapes, w = lettering(ch, font, weight, cap, 0.0, curve)
        a.append((shapes, w if ch != " " else cap * 0.35))
    total = sum(w for _, w in a) + spacing * (len(a) - 1)
    x = -total / 2
    foot = r + (cap if inward else 0.0)
    for shapes, w in a:
        t = (x + w / 2) / (r + cap / 2)
        ang = np.radians(middle) + (t if inward else -t)
        turn = ang + (np.pi / 2 if inward else -np.pi / 2)
        for g in shapes:
            g = shapely.affinity.translate(g, -w / 2, 0)
            g = shapely.affinity.rotate(g, turn, origin=(0, 0), use_radians=True)
            out.append(shapely.affinity.translate(g, foot * np.cos(ang), foot * np.sin(ang)))
        x += w + spacing
    return shapely.union_all(out) if out else shapely.Polygon()


def letters(s, cap, font="archivo-black", weight=None, spacing=0.0, curve=3, slant=0.0):
    """A line of letters as one flat shape, its baseline from x = 0; slant: metres to the right per metre up."""
    shapes, w = lettering(s, font, weight, cap, spacing, curve)
    g = shapely.union_all(shapes) if shapes else shapely.Polygon()
    if slant:
        g = shapely.affinity.affine_transform(g, [1, slant, 0, 1, 0, 0])
    return g, w


# Plans ---------------------------------------------------------------------------------------------------------------
def smooth(points, step=0.2, closed=False):
    """A soft line through the given points (centripetal Catmull-Rom), cut into pieces about `step` metres long."""
    p = np.asarray(points, float)
    p = np.concatenate([p[-1:], p, p[:2]]) if closed else np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t = np.concatenate([[0], np.cumsum(np.sqrt(np.maximum(np.hypot(*(np.diff([a, b, c, d], axis=0).T)), 1e-6)))])
        n = max(1, int(round(np.hypot(*(c - b)) / step)))
        for s in np.linspace(t[1], t[2], n, endpoint=False):
            f = lambda x, y, i, j: x * (t[j] - s) / (t[j] - t[i]) + y * (s - t[i]) / (t[j] - t[i])
            ab, bc, cd = f(a, b, 0, 1), f(b, c, 1, 2), f(c, d, 2, 3)
            out.append(f(f(ab, bc, 0, 2), f(bc, cd, 1, 3), 1, 2))
    if not closed:
        out.append(p[-2])
    return [(float(x), float(y)) for x, y in out]


def arc(center, r, a0, a1, n=12, ry=None):
    """n + 1 points on a circle or upright ellipse from angle a0 to a1, degrees counter-clockwise from +u."""
    a = np.radians(np.linspace(a0, a1, n + 1))
    return [(center[0] + r * np.cos(k), center[1] + (r if ry is None else ry) * np.sin(k)) for k in a]


def rect(u0, v0, u1, v1):
    return np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], float)


# Roofs and round things ------------------------------------------------------------------------------------------------
def lid(b, ring, y, holes=(), **look):
    """A level surface seen from above."""
    g = ring if hasattr(ring, "exterior") or hasattr(ring, "geoms") else shapely.Polygon(ccw(ring)).buffer(0)
    for h in holes:
        g = g.difference(shapely.Polygon(ccw(h)).buffer(0))
    return flatten(b, g, lambda q: np.stack([q[:, 0], np.full(len(q), float(y)), -q[:, 1]], 1), UP, **look)


def under(b, ring, y, **look):
    """A level surface seen from below: soffits and porch ceilings."""
    return flatten(b, shapely.Polygon(ccw(ring)).buffer(0), lambda q: np.stack([q[:, 0], np.full(len(q), float(y)), -q[:, 1]], 1), -UP, turn=True, **({"ao": 0.55} | look))


def walls(b, ring, y0, y1, part=0, cols=None, rows=None, margin=0.0, skip=(), grain=1.0, **look):
    """Upright walls round a plan. skip: numbers of sides to leave open, counted along the counter-clockwise plan."""
    r = ccw(ring)
    if part:
        for i, (p, q) in enumerate(zip(r, np.roll(r, -1, 0))):
            if i not in skip:
                b.wall((p[0], -p[1]), (q[0], -q[1]), y0, y1, part=part, cols=cols, rows=rows, margin=margin, **look)
        return b
    n = [i for i in range(len(r)) if i not in skip]
    a, c = r[n], np.roll(r, -1, 0)[n]
    L = np.hypot(*(c - a).T)
    P = lambda q, y: np.stack([q[:, 0], np.full(len(q), float(y)), -q[:, 1]], 1)
    U = lambda x, y: np.stack([np.broadcast_to(x, L.shape), np.full(len(L), float(y))], 1)
    return quads(b, np.stack([P(a, y0), P(c, y0), P(c, y1), P(a, y1)], 1), np.stack([U(0 * L, 0), U(L, 0), U(L, y1 - y0), U(0 * L, y1 - y0)], 1), grain=grain, **look)


def deck(b, ring, y, top, thick=0.3, roof=None, wall=None, coping=None, holes=()):
    """Flat roof at height y inside a parapet up to `top`; the parapet's outer face belongs to the walls below."""
    wall = wall or dict(color=(160, 156, 148))
    r = ccw(ring)
    inner = grow(r, -thick)
    lid(b, inner, y, holes, **({"ao": 0.92} | (roof or dict(color=(178, 176, 170)))))
    n = np.roll(np.arange(len(r)), -1)
    if top > y + 0.02:
        quads(b, np.stack([[up(p, h) for p in q] for q, h in ((inner[n], y), (inner, y), (inner, top), (inner[n], top))], 1), **(wall | {"ao": 0.75}))
    quads(b, np.stack([[up(p, top) for p in q] for q in (r, r[n], inner[n], inner)], 1), **(coping or wall))
    return b


def prism(b, ring, y0, y1, top=True, bottom=False, **look):
    """Solid block over a plan without windows."""
    walls(b, ring, y0, y1, **look)
    if top:
        lid(b, ring, y1, **look)
    if bottom:
        under(b, ring, y0, **look)
    return b


def turned(b, c, profile, sides=24, a0=0.0, a1=360.0, part=0, cols=None, rows=None, soft=True, inside=False, ry=1.0, mark=0.0, **look):
    """Something round standing at c in the plan. profile: [(radius, height)...] from below; angles in degrees counter-clockwise from east.

    part: a window pattern that runs round it. inside: seen from the middle. ry: squeezes it north to south. mark: added to uv."""
    a = np.radians(np.linspace(a0, a1, sides + 1))
    co, si = np.cos(a), np.sin(a)
    pr = np.asarray(profile, float)
    n = sides + 1
    k = np.arange(sides)[:, None]
    tri = np.concatenate([k + [0, 1, n + 1], k + [0, n + 1, n]])
    lengths = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pr, axis=0).T))])
    for i, ((r0, y0), (r1, y1)) in enumerate(zip(pr, pr[1:])):
        m = np.hypot(r1 - r0, y1 - y0)
        if m < 1e-6:
            continue
        nr, ny = (y1 - y0) / m, -(r1 - r0) / m
        q = np.concatenate([np.stack([c[0] + r * co, np.full(n, y), -(c[1] + r * si * ry)], 1) for r, y in ((r0, y0), (r1, y1))])
        nn = np.stack([nr * co, np.full(n, ny), -nr * si / ry], 1)
        nn = np.tile(nn / np.linalg.norm(nn, axis=1, keepdims=True), (2, 1))
        round_ = max(r0, r1) * (a - a[0])
        kw = {}
        if part:
            bay, storey = b.presets[part - 1][:2]
            u = np.linspace(0, (cols or max(1, round(round_[-1] / bay))) * bay, n)
            v = (rows or max(1, round((y1 - y0) / storey))) * storey
            uv = np.concatenate([np.stack([u, np.full(n, h)], 1) for h in (0, v)])
            kw = {"part": part}
        else:
            g = look.get("grain", 1.0)
            uv = np.concatenate([np.stack([round_ * g, np.full(n, h * g)], 1) for h in lengths[i : i + 2]]) + mark
        t, nn = (tri[:, ::-1], -nn) if inside else (tri, nn)
        lk = {key: v for key, v in look.items() if key != "grain"}
        if soft:
            b.add(q, nn, t, uv=uv, **lk, **kw)
        else:
            four = np.stack([q[:sides], q[1:n], q[n + 1 :], q[n : n + sides]], 1)
            quads(b, four[:, ::-1] if inside else four, mark=mark, **look)
    return b


def ball(b, c, y, r, sides=10, rings=6, **look):
    """Sphere with its middle at height y."""
    a = np.linspace(-np.pi / 2, np.pi / 2, rings + 1)
    return turned(b, c, [(max(r * np.cos(k), 0.0), y + r * np.sin(k)) for k in a], sides, **look)


def post(b, p, y0, y1, r, sides=8, **look):
    return turned(b, p, [(r, y0), (r, y1), (0.0, y1)], sides, **look)


def bar(b, p, q, w, h=None, **look):
    """Straight square member between two scene points."""
    return b.beam(p, q, w, h or w, **look)


KEPT = []  # paved and mown ground of the area being drawn, polygons in world east and north: no weeds and no high grass there


def keep(shape, origin):
    """Remembers ground on which nothing grows wild. The app's undergrowth knows streets and, near downtown, lawns, but not these places."""
    KEPT.append(shapely.transform(shape, lambda q: q + np.asarray(origin)))


def carpet(b, ring, origin, lift=0.15, step=6.0, holes=(), height=None, rim=False, grain=1.0, **look):
    """Paving or lawn laid over the ground: the plan is cut into squares whose corners follow the terrain.

    height: a function of plan points instead of the terrain. rim: closes its sides, just down to the ground: the ground the
    app draws gives way in depth (terrain.vert.glsl), so that whatever goes deeper is seen, and a walk looks like a wall."""
    g = ring if hasattr(ring, "exterior") or hasattr(ring, "geoms") else shapely.Polygon(ccw(ring)).buffer(0)
    for h in holes:
        g = g.difference(h if hasattr(h, "exterior") else shapely.Polygon(ccw(h)).buffer(0))
    keep(g, origin)
    at = height or (lambda q: GROUND.many(np.asarray(q, float) + np.asarray(origin)))
    put = lambda q: np.stack([q[:, 0], at(q) + lift, -q[:, 1]], 1)
    x0, y0, x1, y1 = g.bounds
    shapely.prepare(g)
    for i in range(int(np.floor(x0 / step)), int(np.ceil(x1 / step))):
        for j in range(int(np.floor(y0 / step)), int(np.ceil(y1 / step))):
            c = shapely.box(i * step, j * step, (i + 1) * step, (j + 1) * step)
            if g.intersects(c):
                flatten(b, c if g.contains(c) else g.intersection(c), put, UP, grain=grain, **look)
    if rim:
        for part in getattr(g, "geoms", [g]):
            for r in [shapely.geometry.polygon.orient(part).exterior, *shapely.geometry.polygon.orient(part).interiors]:
                q = np.asarray(shapely.segmentize(shapely.LineString(r.coords), step).coords)
                top = put(q)
                low = np.stack([top[:, 0], np.minimum(GROUND.many(q + np.asarray(origin)) - 0.03, top[:, 1] - 0.02), top[:, 2]], 1)
                quads(b, np.stack([low[:-1], low[1:], top[1:], top[:-1]], 1), grain=grain, **look)
    return b


def settling(origin, line, drop, reach):
    """Height for carpet() that sinks by `drop` towards a line, so that paving runs out in the ground instead of ending in a step."""
    line = shapely.LineString(line)
    return lambda q: GROUND.many(np.asarray(q, float) + np.asarray(origin)) - drop * (1 - np.clip(shapely.distance(line, shapely.points(np.asarray(q, float))) / reach, 0, 1))


class Stamp:
    """An ornament drawn once (x to the right, y up, z out of the wall) and pressed onto walls or set down many times."""

    def __init__(self, draw, *a, **kw):
        b = Builder("stamp")
        draw(b, *a, **kw)
        self.p, self.n = np.concatenate(b.p)[:, :3], np.concatenate(b.n)
        self.c, self.g, self.uv, self.i = np.concatenate(b.c), np.concatenate(b.g), np.concatenate(b.uv), np.concatenate(b.i)

    def put(self, b, at, right, away, scale=1.0, color=None):
        """at: (k, 3) scene points; right, away: one direction, or one for every copy."""
        at = np.asarray(at, float).reshape(-1, 3)
        k, n = len(at), len(self.p)
        if not k:
            return self
        R, A = (np.broadcast_to(np.asarray(v, float), (k, 3)) for v in (right, away))
        M = np.stack([R, np.broadcast_to(UP, (k, 3)), A], 1)  # (k, 3, 3)
        s = np.broadcast_to(np.asarray(scale, float), (k,))
        p = np.einsum("ni,kij->knj", self.p, M) * s[:, None, None] + at[:, None]
        nn = np.einsum("ni,kij->knj", self.n, M)
        g = self.g.copy()
        g[:, 3] = 0 if b.ground is None else int(np.clip(round((b.ground + 32.5) * 2), 1, 255))
        c = self.c if color is None else np.concatenate([np.broadcast_to(np.asarray(color, float), (n, 3)), self.c[:, 3:]], 1)
        b.p.append(np.concatenate([p.reshape(-1, 3), np.zeros((k * n, 1))], 1))
        b.n.append(nn.reshape(-1, 3))
        b.c.append(np.tile(c, (k, 1)))
        b.g.append(np.tile(g, (k, 1)))
        b.uv.append(np.tile(self.uv, (k, 1)))
        b.i.append((self.i[None] + (np.arange(k) * n)[:, None, None]).reshape(-1, 3) + b.count)
        b.count += k * n
        return self

    def press(self, b, face, S, h, out=0.0, scale=1.0, color=None):
        """Onto a wall. S, h, out: numbers or arrays, one per copy."""
        S, h, out = np.broadcast_arrays(np.atleast_1d(np.asarray(S, float)), h, out)
        return self.put(b, face.at(S, h, out), face.right, face.away, scale, color)


def column(b, H, r, style="ionic", sides=14, look=None, taper=0.86, crown=None):
    """A free-standing round column H metres high for Stamp or merge, about the middle of its foot. crown: look of its capital."""
    look = look or dict(color=(226, 224, 216), mat=PAINT)
    crown = crown or look
    o = (0.0, 0.0)
    b.box((0, 0.2 * r, 0), (r * 2.7, 0.4 * r, r * 2.7), **look)
    t = r * taper
    cap = {"tuscan": 1.0, "ionic": 1.1, "winds": 2.0}[style] * r
    turned(b, o, [(r * 1.3, r * 0.4), (r * 1.32, r * 0.62), (r * 1.08, r * 0.8), (r * 1.14, r * 0.95), (r, r * 1.1), (r, H * 0.36), (t, H - cap), (t * 1.12, H - cap), (t * 1.12, H - cap + 0.1 * r), (t, H - cap + 0.12 * r)], sides, **look)
    y = H - cap
    if style == "winds":  # one row of upright leaves under a bell and a square block
        turned(b, o, [(t, y + 0.12 * r), (r * 1.0, y + 1.2 * r), (r * 1.25, y + 1.7 * r)], sides, **look)
        for k in range(8):
            a = k * np.pi / 4
            away, s = np.array([np.cos(a), 0, np.sin(a)]), np.array([np.sin(a), 0, -np.cos(a)]) * r * 0.3
            p = [away * r * m + UP * (y + r * h) for m, h in ((0.95, 0.1), (1.12, 0.8), (1.34, 1.05))]
            quads(b, [[p[0] - s, p[0] + s, p[1] + s, p[1] - s], [p[1] - s, p[1] + s, p[2] + s * 0.5, p[2] - s * 0.5]], **look)
        b.box((0, H - 0.15 * r, 0), (r * 2.6, 0.3 * r, r * 2.6), **look)
    elif style == "ionic":
        turned(b, o, [(t, y + 0.12 * r), (r * 1.12, y + 0.5 * r)], sides, **crown)
        for x in (-1, 1):
            b.tube([(x * r * 1.02, y + 0.48 * r, -r * 0.95), (x * r * 1.02, y + 0.48 * r, r * 0.95)], r * 0.4, sides=8, **crown)
        b.box((0, H - 0.12 * r, 0), (r * 2.5, 0.24 * r, r * 2.4), **crown)
    else:
        turned(b, o, [(t, y + 0.12 * r), (r * 1.24, y + 0.55 * r)], sides, **look)
        b.box((0, H - 0.2 * r, 0), (r * 2.6, 0.4 * r, r * 2.6), **look)
    return b


def shine(P, N, lamps, cd, color):
    """What small lamps throw on a surface near them, for `light` (kcd/m2): candela, distance, angle and the surface's colour."""
    d = np.asarray(lamps, float).reshape(-1, 3) - np.asarray(P, float)[..., None, :]
    r2 = np.maximum(np.sum(d * d, -1), 0.05)
    cos = np.maximum(np.sum(d * np.asarray(N, float)[..., None, :], -1) / np.sqrt(r2), 0.0)
    return np.sum(cd * cos / r2, -1) * float(np.mean(linear(color))) / np.pi / 1000


def rising(y0, y1, low, high):
    """`light` that changes evenly between two heights, for walls lit from their foot or from under a ceiling."""
    return lambda p: np.interp(np.asarray(p, float).reshape(-1, 3)[:, 1], [y0, y1], [low, high])


def lamp(b, p, y, r=0.16, kcd=3.0, color=(255, 226, 184), prog=WITH_LAMPS, sides=8):
    """Opal globe."""
    return ball(b, p, y, r, sides, 5, color=color, mat=LAMP, light=kcd, prog=prog)


# Houses, stone and gardens ---------------------------------------------------------------------------------------------
def facing(b, p, toward, **look):
    """Quads turned so that they are seen from the side `toward` points to: a direction, or one for each quad."""
    p = np.asarray(p, float).reshape(-1, 4, 3)
    n = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
    back = np.sum(n * np.broadcast_to(np.asarray(toward, float), n.shape), 1) < 0
    return quads(b, np.where(back[:, None, None], p[:, ::-1], p), **look)


def pitched(b, F, u0, u1, v0, v1, eave, ridge, vr=None, ends=0.25, eaves=0.35, thick=0.14, roof=None, trim=None, gable=(None, None), hip=(0.0, 0.0), attic=None):
    """Roof with its ridge along u over the walls u0..u1, v0..v1. eave: height where the slopes meet the wall lines.

    ends, eaves: overhang. gable: looks of the two gable walls (from height `attic`, default the eave), None leaves them out.
    hip: how far the ridge stops short of either end."""
    vr = (v0 + v1) / 2 if vr is None else vr
    P = F.at
    up_, out = np.array([0, 1.0, 0]), np.array(P(0, -1, 0)) - np.array(P(0, 0, 0))
    a0, a1 = u0 - ends, u1 + ends
    look, edge_ = roof or dict(color=(92, 80, 72), mat=WOOD), trim or dict(color=(224, 222, 214), mat=PAINT)
    lows = []
    for v, s in ((v0, -1), (v1, 1)):
        k = (ridge - eave) / abs(vr - v)
        w, y = v + s * eaves, eave - k * eaves
        lows.append((w, y))
        r0, r1 = a0 + (hip[0] + ends if hip[0] else 0), a1 - (hip[1] + ends if hip[1] else 0)
        facing(b, [P(a0, w, y + thick), P(a1, w, y + thick), P(r1, vr, ridge + thick), P(r0, vr, ridge + thick)], up_, **look)
        facing(b, [P(a0, w, y), P(a1, w, y), P(a1, w, y + thick), P(a0, w, y + thick)], out * -s, **edge_)
        facing(b, [P(a0, w, y), P(a1, w, y), P(a1, v, y), P(a0, v, y)], -up_, ao=0.55, **edge_)
        facing(b, [P(a0, v, y), P(a1, v, y), P(a1, v, eave), P(a0, v, eave)], out * -s, ao=0.7, **edge_)
    along = np.array(P(1, 0, 0)) - np.array(P(0, 0, 0))
    for i, (a, u, s) in enumerate(((a0, u0, -1), (a1, u1, 1))):
        (w0, y0), (w1, y1) = lows
        if hip[i]:
            r = a - s * (hip[i] + ends)
            facing(b, [P(a, w0, y0 + thick), P(a, w1, y1 + thick), P(r, vr, ridge + thick), P(r, vr, ridge + thick)], up_, **look)
            facing(b, [P(a, w0, y0), P(a, w1, y1), P(a, w1, y1 + thick), P(a, w0, y0 + thick)], along * s, **edge_)
            facing(b, [P(a, w0, y0), P(a, w1, y1), P(u, w1, y1), P(u, w0, y0)], -up_, ao=0.55, **edge_)
            continue
        for w, y in lows:  # rake boards and the soffit under them
            facing(b, [P(a, w, y - 0.06), P(a, vr, ridge - 0.06), P(a, vr, ridge + thick), P(a, w, y + thick)], along * s, **edge_)
            facing(b, [P(a, w, y - 0.06), P(a, vr, ridge - 0.06), P(u, vr, ridge - 0.06), P(u, w, y - 0.06)], -up_, ao=0.55, **edge_)
        if gable[i]:
            g = shapely.Polygon([(v0, attic if attic is not None else eave), (v1, attic if attic is not None else eave), (v1, eave), (vr, ridge), (v0, eave)]).buffer(0)
            flatten(b, g, lambda q: np.array([P(u, x, y) for x, y in q]), along * s, turn=s < 0, **gable[i])
    return b


def gable_shape(L, base, eave, ridge, at=None):
    """Outline of a gabled wall for Face.cut."""
    return shapely.Polygon([(0, base), (L, base), (L, eave), (L / 2 if at is None else at, ridge), (0, eave)])


def rubble(f, shape, color, seed=1, rows=(0.16, 0.32), wide=(0.22, 0.75), out=(0.008, 0.045), tone=(0.76, 1.18), tint=0.022, joint=0.014, mat=STONE, fine=True):
    """Rock-faced stones over a wall, every one with its own tone, tilt and size. shape: where they lie, openings already cut out."""
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = shape.bounds
    shapely.prepare(shape)
    P, C = [], []
    y = y0
    while y < y1 - 0.05:
        h = min(r.uniform(*rows), y1 - y)
        x = x0 - r.uniform(0, wide[0])
        while x < x1:
            w = r.uniform(*wide)
            split = h > 0.24 and r.random() < 0.3
            for lo, hi in (((y, y + h / 2), (y + h / 2, y + h)) if split else ((y, y + h),)):
                box = shapely.box(x + joint / 2, lo + joint / 2, x + w - joint / 2, hi - joint / 2)
                if not shape.contains(box):
                    box = shape.intersection(box)
                    if box.is_empty or box.geom_type != "Polygon":
                        continue
                    bb = box.bounds
                    if box.area < 0.97 * (bb[2] - bb[0]) * (bb[3] - bb[1]) or box.area < 0.012:
                        continue
                    box = shapely.box(*bb)
                a, c, d, e = box.bounds
                o = r.uniform(*out, 4)
                P.append(np.stack([f.at(s, t, k) for s, t, k in ((a, c, o[0]), (d, c, o[1]), (d, e, o[2]), (a, e, o[3]))]))
                k = r.uniform(*tone)
                C.append(np.clip(np.asarray(color, float) * k * (1 + r.normal(0, tint, 3)), 0, 255))
            x += w
        y += h
    if P:
        quads(f.d if fine else f.b, np.array(P), color=np.array(C), mat=MATTE if mat is None else mat, grain=0.2)
    return f


def shutters(f, s0, s1, h0, h1, w=0.48, color=(26, 46, 38), fine=False):
    """A pair of louvred shutters beside a window; their boards are drawn by the material."""
    for a in (s0 - w - 0.02, s1 + 0.02):
        f.blocks([(a, a + w, h0, h1)], 0.045, 0.0, faces="flrt", fine=fine, color=color, mat=WOOD, grain=2.6)
        f.blocks([(a, a + 0.055, h0, h1), (a + w - 0.055, a + w, h0, h1), (a, a + w, h0, h0 + 0.07), (a, a + w, h1 - 0.07, h1), (a, a + w, (h0 + h1) / 2 - 0.035, (h0 + h1) / 2 + 0.035)], 0.06, 0.045, faces="flrt", fine=True, color=color, mat=PAINT)


def hedge(b, line, y, h=0.9, w=0.8, color=(40, 58, 34), step=1.2):
    """Clipped hedge along an open line; y: a height or a function of plan points."""
    p = np.asarray(shapely.segmentize(shapely.LineString(line), step).coords)
    at = y if callable(y) else (lambda q: np.full(len(q), float(y)))
    l, r = offset(p, w / 2), offset(p, -w / 2)
    P = lambda q, up_: np.stack([q[:, 0], at(p) + up_, -q[:, 1]], 1)
    look = dict(color=color, mat=PLANTING, mark=LEAFY)
    rows = [P(l, -0.3), P(l, h * 0.9), P(offset(p, w / 2 - 0.12), h), P(offset(p, -w / 2 + 0.12), h), P(r, h * 0.9), P(r, -0.3)]
    for lo, hi in zip(rows, rows[1:]):
        quads(b, np.stack([lo[:-1], lo[1:], hi[1:], hi[:-1]], 1), **look)
    for i, turn in ((0, True), (-1, False)):
        q = [k[i] for k in rows]
        quads(b, [[q[0], q[1], q[4], q[5]] if not turn else [q[5], q[4], q[1], q[0]], [q[1], q[2], q[3], q[4]] if not turn else [q[4], q[3], q[2], q[1]]], **look)
    return b


def shrub(b, p, y, r, h, seed=1, color=(54, 68, 40), leaves=64, leaf=1.0):
    """Round bush: an uneven dark core and leaves that stand out from it, each with its own tilt and tone."""
    g = np.random.default_rng(seed)
    n, m = 9, 5
    a, e = np.meshgrid(np.arange(n + 1) * 2 * np.pi / n, np.linspace(-0.5, np.pi / 2, m))
    lump = 1 + 0.13 * np.sin(a * 3 + seed) * np.cos(e) + 0.1 * np.sin(a * 5 + e * 4 + seed * 2.7) * np.cos(e)
    out = np.stack([np.cos(a) * np.cos(e), np.sin(e), -np.sin(a) * np.cos(e)], -1)
    c, size = np.array([p[0], y + h * 0.36, -p[1]]), np.array([r, h * 0.64, r])
    P = c + out * size * lump[..., None] * 0.9
    k = np.arange(n * m).reshape(m, n)[:-1] + np.arange(m - 1)[:, None]  # one spare column closes the seam
    k = k.reshape(-1, 1)
    tri = np.concatenate([k + [0, 1, n + 2], k + [0, n + 2, n + 1]])
    shade = 0.45 + 0.4 * (np.sin(e) * 0.5 + 0.5)
    b.add(P.reshape(-1, 3), out.reshape(-1, 3), tri, color=np.asarray(color, float) * 0.72, mat=PLANTING, ao=shade.reshape(-1),
          uv=np.stack([a * r, (e + 1.0) * h * 0.64], -1).reshape(-1, 2) + LEAFY)
    i = np.arange(leaves)
    z = 1 - (i + 0.5) / leaves * 1.3
    w = i * 2.39996 + g.uniform(-0.2, 0.2, leaves)
    o = np.stack([np.cos(w) * np.sqrt(1 - z * z), z, -np.sin(w) * np.sqrt(1 - z * z)], 1)
    q = c + o * size * g.uniform(0.86, 1.08, leaves)[:, None]
    f = o + g.normal(0, 0.45, (leaves, 3))
    f /= np.linalg.norm(f, axis=1)[:, None]
    s = np.cross(f, g.normal(0, 1, (leaves, 3)))
    s /= np.linalg.norm(s, axis=1)[:, None]
    l = g.uniform(0.2, 0.34, leaves)[:, None] * min(r, 0.5) * leaf
    side = np.cross(f, s)
    blades = np.stack([q - s * l * 0.6, q + side * l * 0.45, q + s * l, q - side * l * 0.45], 1)
    facing(b, blades, f, color=np.clip(np.asarray(color, float) * g.uniform(0.75, 1.5, (leaves, 1)) * g.uniform(0.94, 1.06, (leaves, 3)), 0, 255), mat=PLANTING, mark=LEAFY)
    return b


def ribbon(b, line, w, y, lift=0.2, h=0.0, step=2.5, **look):
    """A strip w metres wide along a line on the ground: drive, walk or, with h, a kerb of that height."""
    p = np.asarray(shapely.segmentize(shapely.LineString(line), step).coords)
    l, r = offset(p, w / 2), offset(p, -w / 2)
    at = np.asarray(y(p), float) + lift if callable(y) else np.full(len(p), float(y) + lift)
    P = lambda q, up_: np.stack([q[:, 0], at + up_, -q[:, 1]], 1)
    run_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    U = lambda x: np.stack([np.stack([run_[:-1], 0 * run_[1:] + x[0]], 1), np.stack([run_[1:], 0 * run_[1:] + x[0]], 1), np.stack([run_[1:], 0 * run_[1:] + x[1]], 1), np.stack([run_[:-1], 0 * run_[1:] + x[1]], 1)], 1)
    top = [P(l, h), P(r, h)]
    quads(b, np.stack([top[0][:-1], top[0][1:], top[1][1:], top[1][:-1]], 1), U((0, w)), **look)
    if h:
        for q, turn in ((l, False), (r, True)):
            lo, hi = P(q, -lift - 0.03), P(q, h)
            k = np.stack([lo[:-1], lo[1:], hi[1:], hi[:-1]], 1)
            quads(b, k[:, ::-1] if turn else k, **look)
    return b


def rail(b, line, y, h=1.0, bars=0.14, thick=0.018, post=2.0, posts=0.05, rails=(0.12, 1.0), color=(34, 34, 36), mat=PAINT):
    """Iron railing along a line: y a height or a function of plan points; rails as fractions of h."""
    at = y if callable(y) else (lambda q: np.full(len(np.atleast_2d(q)), float(y)))
    look = dict(color=color, mat=mat)
    for p, q in zip(line, line[1:]):
        p, q = np.asarray(p, float), np.asarray(q, float)
        L = np.hypot(*(q - p))
        n = max(1, int(round(L / post)))
        k = np.linspace(0, 1, n + 1)
        pts = p + (q - p) * k[:, None]
        ys = at(pts)
        for a, c, y0, y1 in zip(pts, pts[1:], ys, ys[1:]):
            for r in rails:
                b.beam(up(a, y0 + h * r), up(c, y1 + h * r), thick * 1.6, thick * 1.6, **look)
        for a, y0 in zip(pts, ys):
            b.beam(up(a, y0 - 0.1), up(a, y0 + h * 1.04), posts, posts, up=(1, 0, 0), **look)
        if bars:
            m = max(1, int(round(L / bars)))
            s = p + (q - p) * ((np.arange(m) + 0.5) / m)[:, None]
            ys = at(s)
            t = np.array([(q - p)[0], 0, -(q - p)[1]]) / L * thick / 2
            lo, hi = np.stack([s[:, 0], ys + h * rails[0], -s[:, 1]], 1), np.stack([s[:, 0], ys + h * rails[-1], -s[:, 1]], 1)
            k = np.stack([lo - t, lo + t, hi + t, hi - t], 1)
            quads(b, np.concatenate([k, k[:, ::-1]]), **look)
    return b


def urn(b, p, y, h=0.7, sides=10, plant=None, **look):
    """Garden urn on a foot; plant: colour of what grows in it."""
    look = look or dict(color=(224, 222, 214), mat=PAINT)
    turned(b, p, [(0.30 * h, y), (0.30 * h, y + 0.08 * h), (0.12 * h, y + 0.16 * h), (0.10 * h, y + 0.3 * h), (0.26 * h, y + 0.45 * h), (0.34 * h, y + 0.72 * h), (0.32 * h, y + 0.9 * h), (0.42 * h, y + h), (0.36 * h, y + h), (0.0, y + 0.92 * h)], sides, **look)
    if plant:
        turned(b, p, [(0.30 * h, y + 0.95 * h), (0.45 * h, y + 1.2 * h), (0.36 * h, y + 1.5 * h), (0.0, y + 1.7 * h)], 8, color=plant, mat=PLANTING)
    return b


def figure(b, p, y, h=1.7, heading=0.0, arms="down", **look):
    """A standing robed figure for statues and cribs: round shapes only, no face. heading: degrees counter-clockwise from east that it looks to."""
    k = h / 1.7
    turned(b, p, [(0.27 * k, y), (0.25 * k, y + 0.3 * k), (0.19 * k, y + 0.8 * k), (0.17 * k, y + 1.0 * k), (0.21 * k, y + 1.28 * k), (0.12 * k, y + 1.42 * k), (0.055 * k, y + 1.46 * k)], 9, ry=0.8, **look)
    ball(b, p, y + 1.57 * k, 0.115 * k, 8, 5, **look)
    a = np.radians(heading)
    f, r = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])
    c = np.array(up(p, y))
    for s in (-1, 1):
        shoulder = c + r * s * 0.2 * k + UP * 1.32 * k
        if arms == "wide":
            pts = [shoulder, shoulder + r * s * 0.32 * k + UP * 0.02 * k + f * 0.08 * k, shoulder + r * s * 0.62 * k + UP * 0.10 * k + f * 0.16 * k]
        elif arms == "pray":
            pts = [shoulder, shoulder - UP * 0.26 * k + f * 0.12 * k + r * s * 0.03 * k, c + f * 0.26 * k + UP * 1.18 * k + r * s * 0.02 * k]
        else:
            pts = [shoulder, shoulder - UP * 0.28 * k + r * s * 0.04 * k, shoulder - UP * 0.5 * k + f * 0.14 * k]
        b.tube(pts, [0.065 * k, 0.06 * k, 0.04 * k], sides=6, **look)
    return b


def lion(b, p, y, heading, h=0.95, **look):
    """Seated lion of painted stone. heading: where it looks, degrees counter-clockwise from east."""
    look = look or dict(color=(230, 228, 222), mat=PAINT)
    a = np.radians(heading)
    f, r = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])
    o = np.array(up(p, y))
    at = lambda x, s, z: o + h * (f * x + r * s + UP * z)
    b.tube([at(-0.30, 0, 0.12), at(-0.24, 0, 0.26), at(-0.10, 0, 0.45), at(0.05, 0, 0.64), at(0.10, 0, 0.76)], [0.15 * h, 0.21 * h, 0.19 * h, 0.17 * h, 0.13 * h], sides=9, **look)
    g = lambda x, z: (o + h * f * x)[[0, 2]] * [1, -1]
    ball(b, g(0.12, 0), o[1] + 0.80 * h, 0.20 * h, 10, 7, **look)  # mane
    ball(b, g(0.24, 0), o[1] + 0.86 * h, 0.115 * h, 8, 6, **look)
    b.box(at(0.35, 0, 0.82), (0.12 * h, 0.09 * h, 0.12 * h), yaw=-a, **look)
    for s in (-1, 1):
        ball(b, (o + h * (f * -0.18 + r * s * 0.16))[[0, 2]] * [1, -1], o[1] + 0.17 * h, 0.165 * h, 8, 6, **look)
        b.tube([at(0.10, s * 0.11, 0.55), at(0.15, s * 0.11, 0.28), at(0.15, s * 0.11, 0.04), at(0.27, s * 0.11, 0.03)], [0.085 * h, 0.06 * h, 0.05 * h, 0.05 * h], sides=6, **look)
        b.tube([at(-0.12, s * 0.22, 0.05), at(0.08, s * 0.22, 0.04)], [0.06 * h, 0.05 * h], sides=6, **look)
        ball(b, (o + h * (f * 0.16 + r * s * 0.13))[[0, 2]] * [1, -1], o[1] + 0.99 * h, 0.04 * h, 6, 4, **look)
    b.tube([at(-0.38, 0.0, 0.06), at(-0.42, 0.14, 0.05), at(-0.28, 0.27, 0.05), at(-0.10, 0.30, 0.05)], 0.032 * h, sides=5, **look)
    b.box(o - UP * 0.03, (0.92 * h, 0.06, 0.56 * h), yaw=-a, **look)
    return b


def fence(b, line, y, rails=(0.35, 0.75, 1.15), post=2.4, h=1.3, color=(222, 220, 212), size=(0.04, 0.13)):
    """White paddock fence of boards on posts, following the ground."""
    p = np.asarray(shapely.segmentize(shapely.LineString(line), post).coords)
    ys = np.asarray(y(p), float) if callable(y) else np.full(len(p), float(y))
    look = dict(color=color, mat=PAINT)
    for a, c, y0, y1 in zip(p, p[1:], ys, ys[1:]):
        for r in rails:
            b.beam(up(a, y0 + r), up(c, y1 + r), *size, **look)
    for a, y0 in zip(p, ys):
        b.beam(up(a, y0 - 0.4), up(a, y0 + h), 0.12, 0.12, up=(1, 0, 0), caps=True, **look)
    return b


def flags(b, shape, y, seed=1, size=(0.35, 1.5), turn=0.0, joint=0.02, colors=((168, 130, 98), (150, 112, 92), (178, 146, 112), (132, 104, 88), (146, 128, 112)), spread=0.12, sink=0.4, base=(84, 72, 62), mat=STONE, grain=0.5):
    """Irregular stone paving cut from one plan, joints dark; y: height or a function of plan points."""
    r = np.random.default_rng(seed)
    c = shape.centroid
    g = shapely.affinity.rotate(shape, -turn, origin=c)
    at = y if callable(y) else (lambda q: np.full(len(q), float(y)))
    put = lambda q: np.stack([q[:, 0], at(q), -q[:, 1]], 1)
    low = lambda q: put(q) - [0, 0.02, 0]
    flatten(b, shape, low, UP, color=base)
    if sink:
        for part in getattr(shape, "geoms", [shape]):
            for ring in [shapely.geometry.polygon.orient(part).exterior, *shapely.geometry.polygon.orient(part).interiors]:
                q = np.asarray(ring.coords)
                p = put(q)
                quads(b, np.stack([p[:-1] - [0, sink, 0], p[1:] - [0, sink, 0], p[1:], p[:-1]], 1), color=colors[0], mat=mat)
    todo, cells = [g.bounds], []
    while todo:
        x0, y0, x1, y1 = todo.pop()
        w, h = x1 - x0, y1 - y0
        if w * h < r.uniform(*size) and max(w, h) < 2.2 * min(w, h):
            cells.append((x0, y0, x1, y1))
        elif w > h:
            m = x0 + w * r.uniform(0.32, 0.68)
            todo += [(x0, y0, m, y1), (m, y0, x1, y1)]
        else:
            m = y0 + h * r.uniform(0.32, 0.68)
            todo += [(x0, y0, x1, m), (x0, m, x1, y1)]
    shapely.prepare(g)
    for q in cells:
        s = shapely.box(q[0] + joint / 2, q[1] + joint / 2, q[2] - joint / 2, q[3] - joint / 2)
        if not g.intersects(s):
            continue
        s = s if g.contains(s) else s.intersection(g)
        tone = np.array(colors[r.integers(len(colors))]) * r.uniform(1 - spread, 1 + spread)
        flatten(b, shapely.affinity.rotate(s, turn, origin=c), put, UP, color=tone, mat=mat, grain=grain)
    return b


def fieldstone(f, line, base, top, seed=3, cell=(0.62, 0.5), colors=((134, 104, 92), (118, 98, 88), (146, 120, 106), (104, 88, 80), (152, 132, 120)), body=(120, 98, 88), thick=0.42, faces=True, jag=(0.06, 0.34)):
    """Wall of flat fieldstones along a line (left to right seen from outside) with stones standing on edge along its top.

    f: a sheet; base, top: heights as functions of plan points."""
    r = np.random.default_rng(seed)
    b, d = f.main, f.fine
    for p, q in zip(line, line[1:]):
        F = f.face(p, q, 0.0)
        s = np.linspace(0, F.L, max(2, int(F.L / 3) + 1))
        pts = np.array([F.plan(x) for x in s])
        lo, hi = np.asarray(base(pts), float) - 0.7, np.asarray(top(pts), float)
        P = lambda x, y, o: np.stack([F.at(a, h, o) for a, h in zip(x, y)])
        for o, turn in ((0.0, False), (-thick, True)):
            w = np.stack([P(s[:-1], lo[:-1], o), P(s[1:], lo[1:], o), P(s[1:], hi[1:], o), P(s[:-1], hi[:-1], o)], 1)
            quads(b, w[:, ::-1] if turn else w, color=body, mat=STONE, grain=2.0)
        quads(b, np.stack([P(s[:-1], hi[:-1], 0), P(s[1:], hi[1:], 0), P(s[1:], hi[1:], -thick), P(s[:-1], hi[:-1], -thick)], 1), color=body, mat=STONE)
        x = 0.0
        while x < F.L - 0.2:  # the crest
            w = min(r.uniform(0.3, 0.85), F.L - x)
            y = float(np.interp(x + w / 2, s, hi))
            m, h = r.uniform(0.25, 0.75), r.uniform(*jag)
            g = shapely.Polygon([(x, y - 0.1), (x + w * 0.98, y - 0.1), (x + w * 0.98, y + h * r.uniform(0.1, 0.6)), (x + w * m, y + h), (x + 0.01, y + h * r.uniform(0.1, 0.6))])
            F.sheet(g, 0.02 - r.uniform(0, 0.1), -thick + r.uniform(0, 0.12), color=np.array(colors[r.integers(len(colors))]) * r.uniform(0.85, 1.1), mat=STONE, grain=0.4)
            x += w
        if not faces:
            continue
        nx = max(1, int(F.L / cell[0]))
        ny = max(2, int(np.max(hi - lo - 0.7) / cell[1]) + 1)
        g0 = np.stack(np.meshgrid(np.arange(-1, nx + 1), np.arange(-1, ny + 1), indexing="ij"), -1).reshape(-1, 2) + 0.5
        g0[:, 0] += 0.5 * (g0[:, 1] % 2 > 0.9)
        seeds = (g0 + r.uniform(-0.38, 0.38, g0.shape)) * [F.L / nx, cell[1]]
        seeds[:, 1] += np.interp(seeds[:, 0], s, lo + 0.7)
        room = shapely.Polygon(np.concatenate([np.stack([s, lo + 0.45], 1), np.stack([s, hi - 0.02], 1)[::-1]]))
        shapely.prepare(room)
        for v in shapely.voronoi_polygons(shapely.MultiPoint(seeds)).geoms:
            v = v.buffer(-0.018, join_style="mitre")
            if v.is_empty or not room.intersects(v):
                continue
            v = v.intersection(room).simplify(0.03)
            if v.geom_type != "Polygon" or v.area < 0.02:
                continue
            F.sheet(v, r.uniform(0.012, 0.05), fine=True, color=np.array(colors[r.integers(len(colors))]) * r.uniform(0.8, 1.15), mat=STONE, grain=0.3)
    return f


def skin(b, P, N=None, turn=False, uv=None, **look):
    """A curved surface through a grid of scene points (rows, columns, 3) with soft shading; turn: seen from the other side."""
    P = np.asarray(P, float)
    m, n = P.shape[:2]
    if N is None:
        N = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
    k = (np.arange(m - 1)[:, None] * n + np.arange(n - 1)[None]).reshape(-1, 1)
    t = np.concatenate([k + [0, 1, n + 1], k + [0, n + 1, n]])
    a, c, d = (P.reshape(-1, 3)[t[:, i]] for i in range(3))
    face = np.cross(c - a, d - a)
    wrong = np.sum(face * N.reshape(-1, 3)[t].sum(1), 1) < 0
    t = np.where(wrong[:, None], t[:, ::-1], t)
    if turn:
        N, t = -N, t[:, ::-1]
    if uv is None:
        du = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[m // 2], axis=0), axis=1))])
        dv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, n // 2], axis=0), axis=1))])
        uv = np.stack(np.broadcast_arrays(du[None], dv[:, None]), -1)
    return b.add(P.reshape(-1, 3), N.reshape(-1, 3), t, uv=np.asarray(uv).reshape(-1, 2), **look)


def vault(b, F, u0, u1, half, y0, y1, rise, n=8, ends=(True, True), sides=0.0, **look):
    """Barrel canopy of canvas along u of a frame; y0, y1: height of its springing at both ends, sides: straight cloth below it."""
    a = np.linspace(0, np.pi, n + 1)
    row = lambda u, y: np.array([up(F(u, -half * np.cos(k)), y + rise * np.sin(k)) for k in a])
    if sides:
        lo = lambda u, y, s: up(F(u, s * half), y - sides)
    P = np.stack([row(u0, y0), row(u1, y1)])
    mid = np.stack([[up(F(u, 0), y)] * (n + 1) for u, y in ((u0, y0), (u1, y1))])
    N = P - mid
    skin(b, P, N, **look)
    inner = look | dict(color=np.asarray(look.get("color", (40, 60, 90)), float) * 0.6, ao=0.6)
    skin(b, P, N, turn=True, **inner)
    along = np.array(up(F(1, 0), 0)) - np.array(up(F(0, 0), 0))
    if sides:
        for s in (-1, 1):
            q = [lo(u0, y0, s), lo(u1, y1, s), up(F(u1, s * half), y1), up(F(u0, s * half), y0)]
            side = np.array(up(F(0, s), 0)) - np.array(up(F(0, 0), 0))
            facing(b, q, side, **look)
            facing(b, q, -side, **inner)
    for on, u, y, s in ((ends[0], u0, y0, -1), (ends[1], u1, y1, 1)):
        if on:
            g = shapely.Polygon([(-half * np.cos(k), rise * np.sin(k)) for k in a] + ([(half, -sides), (-half, -sides)] if sides else []))
            put = lambda q: np.array([up(F(u, x), y + z) for x, z in q])
            flatten(b, g, put, along * s, turn=s < 0, **look)
            flatten(b, g, put, -along * s, turn=s > 0, **inner)
    return b
