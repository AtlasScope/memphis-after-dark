"""Crisp ground of the river parks for eyes at 1.65 m: src/world/Riverside.ts draws it over the terrain.

    python pipeline/ground_detail/build.py

Input: plan.json (trace.py) and the lidar ground. Output: public/data/models/parks.ground.bin, one mesh per stretch of
the shore. Every material is a set of polygons draped a hand's breadth above the ground; around them runs a shoulder of
lawn or planting that hides the blurred edge the aerial picture has there. Attributes, as park.vert.glsl reads them:
colour, material number in alpha, uv in quarter metres along and across, openness = distance from the paving (shoulder only),
luminance = light in thousands of lux of the lamps under a roof (roof_lamps.py), ground = how much nearer the paving may come
before a wall (bluff_wall.py), half centimetres.
"""
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
from common import GAUGE_ZERO, OUT, RAW  # noqa: E402
from mesh_format import MeshBuilder, save_bundle  # noqa: E402

import bluff_wall  # noqa: E402
import flyway  # noqa: E402
import roof_lamps  # noqa: E402
import shape  # noqa: E402

# Numbers and usual colours (sRGB) of the materials; keep the numbers in step with park.frag.glsl
CONCRETE, ASPHALT, FINES, CHIPS, RUBBER, TURF, PAINT, PAVERS, BOARDS, FLAGS, PEBBLES, SHOULDER = range(12)
LOOK = dict(
    pale=(CONCRETE, (143, 139, 129)), rose=(CONCRETE, (134, 121, 110)), curb=(CONCRETE, (142, 138, 130)), worn=(CONCRETE, (126, 119, 108)), old=(CONCRETE, (134, 128, 117)), asphalt=(ASPHALT, (86, 84, 83)), court=(ASPHALT, (78, 78, 82)),
    fines=(FINES, (139, 131, 117)), chips=(CHIPS, (102, 78, 58)), sage=(RUBBER, (118, 132, 129)), blue=(RUBBER, (62, 102, 114)), turf=(TURF, (58, 92, 44)),
    green=(RUBBER, (58, 104, 62)), sky=(RUBBER, (48, 92, 138)), sand=(RUBBER, (170, 146, 112)), mat=(PAVERS, (138, 132, 121)), setts=(PAVERS, (134, 121, 107)), brown=(PAVERS, (126, 106, 92)), rollin=(PAVERS, (92, 94, 118)), boards=(BOARDS, (122, 106, 88)), flags=(FLAGS, (142, 119, 90)), sandy=(CONCRETE, (150, 134, 113)), tan=(PAVERS, (134, 118, 102)), slate=(PAVERS, (94, 97, 98)), pebbles=(PEBBLES, (150, 146, 138)), broken=(PEBBLES, (124, 121, 113)), limestone=(PEBBLES, (158, 157, 153)), mulch=(CHIPS, (82, 68, 56)),
)
STYLE = dict(sage=1, rollin=1, curb=1, broken=1, limestone=1)  # a second look of the same material
RAISED = 2  # style of concrete that hangs in the air: no saw cuts along it, and from afar no ground shows through
LAID = (CONCRETE, PAVERS, BOARDS)  # materials whose pattern follows the path
# What lies on top where two shapes meet, strongest first
ORDER = "paint turf curb mat green sky sand blue sage sandy chips boards flags slate tan rollin setts brown pale worn old rose court asphalt pebbles limestone broken fines mulch".split()
LIFT = 0.045
# Stretches of the shore, each one draw call: name and the northing where it starts
STRETCHES = [("garden", 60.0), ("quay", -360.0), ("landing", -590.0), ("gateway", -772.0), ("court", -1012.0), ("batture", -1300.0), ("south", -1600.0), ("martyrs", -2100.0), ("museum", -9999.0)]


class Ground:
    def __init__(self, bounds):
        w, s, e, n = bounds
        with rasterio.open(RAW / "ground" / "r0_1m.tif") as d:
            win = rasterio.windows.from_bounds(w, s, e, n, d.transform).round_offsets().round_lengths()
            a = d.read(1, window=win)
            t, done = d.window_transform(win), shape.settled(d)
        self.e, self.n = t.c + 0.5, t.f - 0.5
        a = a if done else shape.reshape(a, self.e + np.arange(a.shape[1]), self.n - np.arange(a.shape[0]))
        self.a = nd.gaussian_filter(a, 0.7) - GAUGE_ZERO

    def at(self, p):
        return self.raw(bluff_wall.before(p))

    def raw(self, p):
        """The land itself, which climbs in a slope where a wall stands."""
        p = np.atleast_2d(p)
        z = nd.map_coordinates(self.a, [self.n - p[:, 1], p[:, 0] - self.e], order=1, mode="nearest")
        return shape.flat(p, z + GAUGE_ZERO) - GAUGE_ZERO if p[:, 1].max() > -575 else z

    def normal(self, p):
        d = 0.75
        gx = (self.at(p + [d, 0]) - self.at(p - [d, 0])) / (2 * d)
        gn = (self.at(p + [0, d]) - self.at(p - [0, d])) / (2 * d)
        # Coarse steps: a slope is a slope, and equal numbers pack well
        gx, gn = np.round(gx * 16) / 16, np.round(gn * 16) / 16
        n = np.stack([-gx, np.ones_like(gx), gn], 1)
        return n / np.linalg.norm(n, axis=1, keepdims=True)


def polygons(g):
    g = shapely.make_valid(g)
    return [p for p in shapely.get_parts(shapely.get_parts(np.atleast_1d(np.asarray(g, object)))) if p.geom_type == "Polygon" and p.area > 0.02]


def cells(g, size):
    """Cuts a polygon by a square grid, so that no triangle is too large to follow the ground."""
    x0, y0, x1, y1 = g.bounds
    out = []
    for x in np.arange(np.floor(x0 / size) * size, x1, size):
        strip = shapely.intersection(g, shapely.box(x, y0 - 1, x + size, y1 + 1))
        if strip.is_empty:
            continue
        for y in np.arange(np.floor(y0 / size) * size, y1, size):
            c = shapely.box(x, y, x + size, y + size)
            if shapely.intersects(strip, c):
                out += polygons(shapely.intersection(strip, c))
    return out


def triangles(g):
    t = shapely.get_parts(shapely.constrained_delaunay_triangles(g))
    if not len(t):
        return np.zeros((0, 3, 2))
    c = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3]
    a, b, d = c[:, 0], c[:, 1], c[:, 2]
    flip = (b[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0]) < 0
    c[flip] = c[flip][:, ::-1]
    return c


def along(line, p):
    """Metres along a line (from -128 on, to make use of the whole range) and to the side of it: joints follow the path."""
    g = shapely.LineString(line)
    q = shapely.points(p)
    s = shapely.line_locate_point(g, q)
    a = shapely.get_coordinates(shapely.line_interpolate_point(g, np.maximum(s - 0.3, 0)))
    b = shapely.get_coordinates(shapely.line_interpolate_point(g, np.minimum(s + 0.3, g.length)))
    d = b - a
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    c = shapely.get_coordinates(shapely.line_interpolate_point(g, s))
    v = p - c
    return np.stack([s - 128.0, v[:, 0] * d[:, 1] - v[:, 1] * d[:, 0]], 1)


class Sheet:
    def __init__(self, ground):
        self.ground = ground
        self.parts = {}

    def of(self, north):
        name = next(n for n, low in STRETCHES if north > low)
        return self.parts.setdefault(name, MeshBuilder(name))

    def lay(self, g, material, color, uv, lift=LIFT, size=5.0, style=0, level=None):
        """Drapes a polygon. uv: function of points (n, 2) giving metres along and across; level: height of a floor that
        does not follow the ground. Where lamps hang under a roof the floor is cut finer, because it carries their light."""
        roofs = roof_lamps.roofs()
        for piece in polygons(g):
            for c in cells(piece, size):
                x, y = shapely.get_coordinates(shapely.centroid(c))[0]
                if shapely.contains_xy(roofs, x, y):
                    t = np.concatenate([triangles(shapely.segmentize(q, 1.5)) for q in cells(c, 1.45)])
                else:
                    t = triangles(shapely.segmentize(c, 2.6))
                if not len(t):
                    continue
                p = t.reshape(-1, 2)
                y = level(p) if level else self.ground.at(p) + lift
                k = np.clip((uv(p) + 128.0) * 4, 0, 2047) if material in LAID else np.zeros_like(p)
                normal = np.tile([0.0, 1.0, 0.0], (len(p), 1)) if level else self.ground.normal(p)
                self.of(p[:, 1].mean()).add(np.stack([p[:, 0], y, -p[:, 1]], 1), normal, np.arange(len(p)).reshape(-1, 3), color=color, mat=material, uv=k, prog=style, light=roof_lamps.lux(p, y))
                up = np.round(bluff_wall.pull(p, self.ground.raw) * 200)
                self.of(p[:, 1].mean()).g[-1][:, 3] = up  # the shader takes it for how much nearer the paving may come

    def shoulder(self, whole):
        """A strip along the paving, away from it, wherever the picture shows green beside the edge: uv points outwards,
        openness runs from the paving to the terrain. The turf stands a little proud of the paving, else the pale rim comes
        through where the two are cut differently, and then drops below the streets next door, which lie on the bare ground."""
        rows = np.array([(-0.07, LIFT + 0.03), (0.08, -0.015), (0.75, -0.08)])  # metres out from the edge, metres above the ground
        wide = rows[-1, 0] - rows[0, 0]
        for g in polygons(whole):
            for k, r in enumerate([g.exterior, *g.interiors]):
                p = shapely.get_coordinates(shapely.segmentize(r, 1.8).simplify(0.02))[:-1]
                if len(p) < 3:
                    continue
                d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
                d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
                way = (1 if r.is_ccw else -1) * (1 if k == 0 else -1)
                out = np.stack([d[:, 1], -d[:, 0]], 1) * way
                n = len(p)
                i = np.arange(n)
                j = (i + 1) % n
                s = p[j] - p[i]
                turf = green((p[i] + p[j]) / 2, np.stack([s[:, 1], -s[:, 0]], 1) * way / np.linalg.norm(s, axis=1, keepdims=True))
                i, j = i[turf], j[turf]
                if not len(i):
                    continue
                q = np.concatenate([p + out * o for o, _ in rows])
                y = self.ground.at(q) + np.repeat(rows[:, 1], n)
                tri = np.concatenate([np.concatenate([np.stack([i + m, i + m + n, j + m + n], 1), np.stack([i + m, j + m + n, j + m], 1)]) for m in (0, n)])
                m = q[tri]
                area = (m[:, 1, 0] - m[:, 0, 0]) * (m[:, 2, 1] - m[:, 0, 1]) - (m[:, 1, 1] - m[:, 0, 1]) * (m[:, 2, 0] - m[:, 0, 0])
                tri = np.where((area < 0)[:, None], tri[:, ::-1], tri)
                self.of(p[:, 1].mean()).add(np.stack([q[:, 0], y, -q[:, 1]], 1), self.ground.normal(q), tri, mat=SHOULDER, color=(0, 0, 0),
                                            uv=(np.concatenate([out] * 3) + 1) * 100, ao=np.repeat((rows[:, 0] - rows[0, 0]) / wide, n))


def green(p, out):
    """Whether lawn or planting lies beside pieces of an edge, given by their middle and the way out, from the picture of June
    2025. The share of green tells thin lawns from asphalt, which the near infrared does not. Where other paving or bare
    ground follows, the edge stays as crisp as it is."""
    lean = np.array([0.82, -0.10])  # that picture lies this much off
    share = np.zeros(len(p))
    with rasterio.open(RAW / "imagery" / "r0_2025_030.tif") as d:
        for tile in np.unique(np.floor(p / 400), axis=0):
            k = np.flatnonzero((np.floor(p / 400) == tile).all(1))
            win = rasterio.windows.from_bounds(*(p[k].min(0) - 6), *(p[k].max(0) + 6), d.transform).round_offsets().round_lengths()
            a = d.read((1, 2, 3), window=win).astype(np.float32)
            t = d.window_transform(win)
            a = nd.uniform_filter((2 * a[1] - a[0] - a[2]) / np.maximum(a.sum(0), 60), 3)
            for m in (0.6, 0.9, 1.2):
                q = p[k] + out[k] * m + lean
                share[k] += nd.map_coordinates(a, [(t.f - q[:, 1]) / t.a - 0.5, (q[:, 0] - t.c) / t.a - 0.5], order=1, mode="nearest") / 3
    return share > 0.04  # lawns 0.06 and more, paving and bare mulch 0.02 and less


def paint_shapes():
    """The floor under the canopy, a new design in the spirit of the artist's, and the walkers on the cycle path."""
    import court_paint
    import marks

    return court_paint.shapes() + marks.shapes()


def main():
    plan = shape.plan()
    every = np.concatenate([np.concatenate([np.asarray(r) for part in s["rings"] for r in part]) for s in plan])
    ground = Ground((*(every.min(0) - 12), *(every.max(0) + 12)))
    layers = {}
    for s in plan:
        g = shapely.union_all([shapely.Polygon(part[0], part[1:]) for part in s["rings"]])
        layers.setdefault(s["material"], []).append((g, s))
    paint = paint_shapes()
    painted = shapely.union_all([g for g, _ in paint])
    sheet = Sheet(ground)
    taken = painted
    for g, rgb in paint:
        sheet.lay(g, PAINT, rgb, lambda p: p * 0, size=9.0)
    whole = [painted]
    # Deck of the Memphis Flyway and the floor before it. Joints run across the walk, and across the river side of the loop
    concrete = LOOK["pale"][1]
    walk = [(-618.0, -1472.65), *[tuple((np.array(a) + b) / 2) for a, b in zip(flyway.LEFT, flyway.RIGHT) if a[0] > -672]]
    deck, street = flyway.deck(), shapely.box(-669.5, -1500, -600, -1440)
    sheet.lay(shapely.intersection(deck, street), CONCRETE, concrete, lambda p: along(walk, p), size=2.9, style=RAISED, level=lambda p: flyway.level(p) - GAUGE_ZERO)
    sheet.lay(shapely.difference(deck, street), CONCRETE, concrete, lambda p: (p - [-678.0, -1469.0])[:, ::-1], size=2.9, style=RAISED, level=lambda p: flyway.level(p) - GAUGE_ZERO)
    approach = shapely.Polygon(flyway.APPROACH)
    sheet.lay(approach, CONCRETE, concrete, lambda p: along(walk, p), size=1.3, style=RAISED, level=lambda p: flyway.approach_level(p, ground.at))
    taken = shapely.union_all([taken, approach])
    for kind in ORDER:
        if kind not in layers:
            continue
        material, rgb = LOOK[kind]
        level = []
        for g, s in layers[kind]:
            whole.append(g)
            free = shapely.difference(g, taken if not level else shapely.union_all([taken, *level]))
            level.append(g)
            line = s.get("line", s.get("guide"))
            if line:
                uv = lambda p, line=line: along(line, p)
            else:
                a = np.radians(s.get("angle", 53.0))
                turn = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
                mid = np.array(g.centroid.coords[0])
                uv = lambda p, turn=turn, mid=mid: (p - mid) @ turn
            sheet.lay(free, material, rgb, uv, style=STYLE.get(kind, 0))
        taken = shapely.union_all([taken, *level])
    sheet.shoulder(shapely.buffer(shapely.union_all(whole), 0.05).buffer(-0.05))
    save_bundle(OUT / "models" / "parks.ground.bin", [sheet.parts[n] for n, _ in STRETCHES if n in sheet.parts])
    print(json.dumps({k: round(sum(g.area for g, _ in v)) for k, v in layers.items()}))


if __name__ == "__main__":
    main()
