"""The passenger terminal seen from the city: three halls under concrete umbrellas, which Memphis calls the martini
glasses, the wings between them, and the car park in front with its lamps.

Plans and heights are measured: lidar of 2017, aerial photograph of June 2025, outlines of the map. The profile of the
umbrellas, the glass, the band and the boxes in front of it come from a photograph taken at dusk from the north, in which
the bay of 12.25 m gives the scale. What stands inside the halls and under the car park's deck is filled in.
"""
import mapbox_earcut as earcut
import numpy as np
import shapely

from common import GAUGE_ZERO, RAW
from mesh_format import CIVIC, CONCRETE, LAMP, METAL, PAINT, PARKING, SHOW, STALLS, WITH_LAMPS, WITH_POWER, MeshBuilder
from models.arch import ccw, up

ORIGIN = np.array([7180.0, -11100.0])
z = lambda navd: navd - GAUGE_ZERO
ROAD, DECK, HEAD, SOFFIT, RIM, DISH, WING = (z(v) for v in (90.4, 95.02, 103.5, 107.65, 108.7, 105.7, 102.45))
BAND = (z(97.35), z(98.35))
# Halls: outer edges of the roofs (east from, to, north from, to) and how many umbrellas
HALLS = {
    "West": ((7027.5, 7077.5), (-11190.5, -11122.0), (4, 5)),
    "Centre": ((7101.0, 7199.0), (-11188.5, -11120.5), (8, 5)),
    "East": ((7222.5, 7273.0), (-11187.0, -11119.0), (4, 5)),
}
# Boxes in front of the glass above the band: rooms of the upper floor, east from and to
BOXES = {"West": [(7046.4, 7051.6)], "Centre": [(7115.8, 7134.1), (7164.9, 7183.2)], "East": [(7248.4, 7253.6)]}
PALE, SAND, TAN, BRONZE, WOOD = (228, 222, 210), (214, 200, 176), (172, 146, 114), (52, 45, 37), (124, 84, 56)
GOLD = dict(mat=CONCRETE, prog=SHOW)  # lit by yellow lamps, whose colour is in src/city/gameNights.ts
WHITE = dict(mat=CONCRETE, prog=WITH_POWER)


def glass():
    """The glass walls of the halls as (east, north) corners, seen from outside from left to right: front, sides, back."""
    out = {}
    for name, (e, n, (cols, rows)) in HALLS.items():
        half = np.array([(e[1] - e[0]) / cols, (n[1] - n[0]) / rows]) / 2
        # The front is one and a half umbrellas behind the edge of the roof, right behind the second row of stems.
        out[name] = [(e[0] + 1.25 * half[0], n[0] + 1.3 * half[1]), (e[1] - 1.25 * half[0], n[0] + 1.3 * half[1]), (e[1] - 1.25 * half[0], n[1] - 3.3 * half[1]), (e[0] + 1.25 * half[0], n[1] - 3.3 * half[1])]
    return out


def rings(shape):
    """Outline and holes of a polygon, each in the order that has the solid ground on its left."""
    return [ccw(np.asarray(shape.exterior.coords)), *[ccw(np.asarray(h.coords))[::-1] for h in shape.interiors]]


def level(b, shape, y, light=None, **kw):
    """A level surface: `y` and `light` may be functions of (n, 2) places."""
    for g in shapely.get_parts(shape):
        if g.geom_type != "Polygon" or g.area < 0.05:
            continue
        r = rings(g)
        v = np.concatenate(r)
        t = earcut.triangulate_float64(v, np.cumsum([len(q) for q in r]).astype(np.uint32)).reshape(-1, 3).astype(int)
        c, d = v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]
        t = np.where((c[:, 0] * d[:, 1] < c[:, 1] * d[:, 0])[:, None], t[:, ::-1], t)
        h = y(v) if callable(y) else np.full(len(v), y)
        glow = {} if light is None else dict(light=light(v) if callable(light) else light)
        b.add(np.stack([v[:, 0], h, -v[:, 1]], 1), np.tile((0.0, 1.0, 0.0), (len(v), 1)), t, uv=v - v.min(0), **glow, **kw)


def panel(b, a, c, y0, y1, out=0.0, **kw):
    """An upright panel from a to c, seen from its right hand side, `out` metres in front of that line."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = (c - a) / np.linalg.norm(c - a)
    n = np.array([d[1], -d[0]]) * out
    b.wall(((a + n)[0], -(a + n)[1]), ((c + n)[0], -(c + n)[1]), y0, y1, **kw)


def block(b, x0, n0, x1, n1, y0, y1, bottom=False, **kw):
    """A box between two corners of the plan, without the side that stands on something."""
    b.box(((x0 + x1) / 2, (y0 + y1) / 2, -(n0 + n1) / 2), (abs(x1 - x0), y1 - y0, abs(n1 - n0)), skip=() if bottom else ("-y",), **kw)


# Umbrellas ------------------------------------------------------------------

STEM = 0.6
# A quarter of the stem's plan: each face has a groove down its middle.
FLUTE = [(-STEM, -STEM), (-0.17, -STEM), (-0.12, -STEM + 0.09), (0.12, -STEM + 0.09), (0.17, -STEM)]
PLAN = np.array([(x * c - y * s, x * s + y * c) for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)) for x, y in FLUTE])
# Where the dish begins on the stem, and how the way from there to its edge is divided: closer together near the stem,
# where the light of the lamps falls off fastest.
NECK = HEAD + 0.24
STEPS = np.array([0.0, 0.09, 0.22, 0.5, 1.0])
CREAM = (250, 246, 236)  # the drive below is pale and throws more daylight up than the ground of the scene does


def umbrella(b, fine, c, half, lit):
    """One umbrella: a slender stem with a groove in each face, a dark collar with lamps on it, and a shallow dish of four
    warped quarters. They are straight along their ribs and meet the thick edge of the roof all round. lit: how the lamps
    colour the concrete."""
    c = np.asarray(c, float)
    stem = lambda v: 0.0036 + 0.011 * np.exp((v[:, 1] - HEAD) / 1.9)
    # Every lamp stands before the middle of a face, so most light runs out along the four ribs.
    near = lambda v, k, s: np.maximum(np.abs(s * v[:, k] - c[k // 2]) - STEM, 0)
    def dish(v):
        e, n = near(v, 0, 1), near(v, 2, -1)
        along = 1 - np.minimum(e, n) / np.maximum(np.maximum(e, n), 0.1)
        return 0.0009 + 0.042 * (0.55 + 0.9 * along**2) / (1 + (np.hypot(e, n) / 0.95) ** 1.9)
    ys = [ROAD - 0.5, DECK + 1.0, HEAD - 2.6, HEAD - 0.7, NECK]
    P = np.array([up(c + q, y) for y in ys for q in PLAN])
    k = len(PLAN)
    side = [(i + r * k, (i + 1) % k + r * k, (i + 1) % k + (r + 1) * k, i + (r + 1) * k) for r in range(len(ys) - 1) for i in range(k)]
    b.flat(P, side, light=stem, color=PALE, **lit)
    square = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
    # The first row and column lie over the stem: from there on the surface climbs in every direction.
    rise, at = SOFFIT - NECK, np.r_[0.0, STEPS]
    n = len(at)
    uu, vv = np.meshgrid(at, at)
    off = lambda k: np.where(np.arange(n) == 0, 0.0, STEM + at * (half[k] - STEM))
    ee, nn_ = np.meshgrid(off(0), off(1))
    for sx, sy in square:
        h = NECK + rise * (1 - (1 - uu) * (1 - vv))
        q = np.stack([c[0] + sx * ee, h, -(c[1] + sy * nn_)], -1).reshape(-1, 3)
        nn = np.stack([sx * rise * (1 - vv) / (half[0] - STEM) * (ee > 0), -np.ones_like(uu), -sy * rise * (1 - uu) / (half[1] - STEM) * (nn_ > 0)], -1).reshape(-1, 3)
        nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        tri = [t for i in range(n - 1) for j in range(n - 1) if i or j for m in [i * n + j] for t in ((m, m + n, m + 1), (m + 1, m + n, m + n + 1))]
        b.add(q, nn, tri if sx * sy > 0 else [t[::-1] for t in tri], light=dish(q), color=CREAM, **lit)
    top = np.array([up(c + q * half, RIM) for q in square])
    for i in range(4):
        b.flat([top[i], top[(i + 1) % 4], up(c, DISH)], [(0, 1, 2)], color=[(216, 213, 205), (216, 213, 205), (186, 182, 172)], mat=CONCRETE)
    # The collar, and four lamps on it that shine up into the dish.
    for i in range(4):
        d = np.array([np.cos(i * np.pi / 2), np.sin(i * np.pi / 2)])
        s = np.array([-d[1], d[0]])
        r = STEM + 0.12
        panel(fine, c + (d + s) * r, c + (d - s) * r, HEAD - 0.02, HEAD + 0.22, color=BRONZE, mat=METAL)
        ring = [c + (d + s) * r, c + (d - s) * r, c + (d - s) * STEM, c + (d + s) * STEM]
        fine.flat([up(p, HEAD + 0.22) for p in ring], [(3, 2, 1, 0)], color=BRONZE, mat=METAL)
        fine.flat([up(p, HEAD - 0.02) for p in ring], [(0, 1, 2, 3)], color=BRONZE, mat=METAL)
        lamp = c + d * (r + 0.015)
        panel(fine, lamp + s * 0.34, lamp - s * 0.34, HEAD + 0.07, HEAD + 0.21, color=(255, 236, 170) if lit is GOLD else (255, 246, 226), mat=LAMP, light=5.0, prog=WITH_LAMPS if lit is GOLD else WITH_POWER)


def rim(b, e, n):
    """The thick edge of a roof."""
    r = [np.array(p) for p in ((e[0], n[0]), (e[1], n[0]), (e[1], n[1]), (e[0], n[1]))]
    for a, c in zip(r, r[1:] + r[:1]):
        panel(b, a, c, SOFFIT, RIM, color=(206, 200, 190), mat=CONCRETE)


# Halls ----------------------------------------------------------------------

SIGNS = [(28, 58, 128), (186, 32, 44), (52, 84, 150), (232, 226, 214), (206, 150, 30), (30, 110, 84), (120, 128, 140), (44, 66, 118)]


def hall(b, fine, name):
    """What the glass encloses: the floor, a wall across the hall with the counters of the airlines before it, the band
    that runs along the front, panels between the doors below it and the boxes above. The glass itself is drawn by
    src/world/Airport.ts, because one looks through it."""
    e, n, (cols, _) = HALLS[name]
    back, _, front, _ = [np.array(p) for p in glass()[name]]
    x0, x1, n0, n1 = back[0], front[0], back[1], front[1]
    level(b, shapely.box(x0, n0, x1, n1), DECK + 0.1, light=0.0042, color=(176, 164, 144), mat=CONCRETE, prog=WITH_POWER, ao=0.55)
    # A wall of wood with a pale strip above it, two thirds of the way in. Lamps along its top shine down on it.
    w = n1 - (n1 - n0) * 0.56
    wash = lambda v: 0.0022 + 0.0085 * np.clip((v[:, 1] - DECK) / 4.0, 0, 1) ** 1.5
    panel(b, (x1 - 3, w), (x0 + 3, w), DECK, DECK + 4.2, color=(158, 118, 78), mat=PAINT, light=wash, prog=WITH_POWER)
    block(b, x0 + 3, w - 7, x1 - 3, w, DECK + 4.2, DECK + 4.7, color=(206, 198, 184), mat=CONCRETE, light=0.0035, prog=WITH_POWER)
    panel(b, (x0 + 3, w - 7), (x1 - 3, w - 7), DECK, DECK + 4.2, color=(190, 182, 168), mat=PAINT, light=wash, prog=WITH_POWER)
    for x, way in ((x0 + 3, -1), (x1 - 3, 1)):
        a, c = (x, w), (x, w - 7)
        panel(b, *((a, c) if way < 0 else (c, a)), DECK, DECK + 4.2, color=(190, 182, 168), mat=PAINT, light=wash, prog=WITH_POWER)
    k = 0
    x = x0 + 5.5
    while x + 7.0 < x1 - 5:
        color = SIGNS[(k * 5 + len(name)) % len(SIGNS)]
        fine.box((x + 3.2, DECK + 3.35, -(w + 0.12)), (6.0, 0.8, 0.2), color=color, mat=LAMP, light=0.012 + 0.006 * (k % 3), prog=WITH_POWER)
        fine.box((x + 3.2, DECK + 0.65, -(w + 2.6)), (6.4, 1.1, 0.8), color=(204, 200, 192), mat=PAINT, light=0.004, prog=WITH_POWER, skip=("-y",))
        fine.box((x + 3.2, DECK + 0.65, -(w + 2.18)), (6.0, 0.9, 0.1), color=color, mat=PAINT, light=0.004, prog=WITH_POWER, skip=("-y",))
        for j in range(3):
            fine.box((x + 1.2 + 2 * j, DECK + 1.45, -(w + 2.5)), (0.5, 0.36, 0.06), color=(150, 190, 230), mat=LAMP, light=0.03, prog=WITH_POWER)
        x += 8.0
        k += 1
    # The front: the band all along it, panels at the stems under it, the doors between them in dark frames.
    half = (e[1] - e[0]) / cols / 2
    block(b, x0 - 0.2, n1 - 0.4, x1 + 0.2, n1 + 1.3, *BAND, bottom=True, color=SAND, mat=CONCRETE, light=lambda v: np.where(v[:, 1] < BAND[0] + 0.1, 0.0028, 0.0011), prog=WITH_LAMPS)
    stems = [e[0] + half * (2 * i + 1) for i in range(cols)]
    for s in stems:
        a, c = max(s - 2.4, x0), min(s + 2.4, x1)
        if c - a > 0.5:
            panel(b, (c, n1 + 0.05), (a, n1 + 0.05), DECK - 0.1, BAND[0], color=TAN, mat=CONCRETE, light=lambda v: 0.0022 * np.clip((v[:, 1] - DECK + 1.0) / 3.2, 0.3, 1), prog=WITH_LAMPS)
    for a, c in zip(stems, stems[1:]):
        for x in np.arange(a + 2.4, c - 2.3, (c - a - 4.8) / 3):
            fine.box((x, (DECK + BAND[0]) / 2, -(n1 + 0.1)), (0.16, BAND[0] - DECK, 0.24), color=BRONZE, mat=METAL)
        fine.box(((a + c) / 2, DECK + 2.02, -(n1 + 0.1)), (c - a - 4.8, 0.12, 0.2), color=BRONZE, mat=METAL)
        fine.box(((a + c) / 2, BAND[0] - 0.03, -(n1 + 0.75)), (3.2, 0.05, 0.3), color=(255, 244, 220), mat=LAMP, light=0.6, prog=WITH_LAMPS)
    for a, c in BOXES[name]:
        block(b, a, n1 - 4.0, c, n1 + 0.7, BAND[1], z(100.75), color=(204, 178, 136), mat=CONCRETE, light=lambda v: 0.0016, prog=WITH_LAMPS)
    if name == "Centre":
        # Panels of dark wood from the drive up into the glass, where the hall has its name, and a steel canopy along the kerb.
        m = 7149.25
        for x in (m - 1.4, m, m + 1.4):
            block(b, x - 0.62, n1 - 0.2, x + 0.62, n1 + 1.55, DECK, z(104.9), color=WOOD, mat=PAINT, light=0.0010, prog=WITH_LAMPS)
        fine.box((m, z(102.3), -(n1 + 1.62)), (3.6, 1.3, 0.1), color=(244, 240, 226), mat=LAMP, light=0.03, prog=WITH_LAMPS)
        x0, x1, k0, k1 = 7112.0, 7143.6, -11118.4, -11114.6
        block(b, x0, k0, x1, k1, z(98.0), z(98.6), bottom=True, color=(34, 32, 32), mat=METAL)
        for x in np.linspace(x0 + 0.3, x1 - 0.3, 10):
            fine.box((x, (DECK + z(98.0)) / 2, -(k0 + 0.3)), (0.16, z(98.0) - DECK, 0.16), color=(34, 32, 32), mat=METAL, skip=("+y", "-y"))
            fine.box((x, z(97.97), -(k0 + k1) / 2), (0.9, 0.05, 0.2), color=(255, 244, 220), mat=LAMP, light=0.8, prog=WITH_LAMPS)


# Wings ----------------------------------------------------------------------

def wing(b, x0, n0, x1, n1):
    """The wings between the halls: plain walls of tan concrete under a pale edge, with the band of the halls running on
    along the front."""
    kw = dict(mat=CONCRETE)
    lit = dict(light=0.0012, prog=WITH_LAMPS)
    corner = [(x0, n0), (x1, n0), (x1, n1), (x0, n1)]
    for k, (a, c) in enumerate(zip(corner, corner[1:] + corner[:1])):
        panel(b, a, c, ROAD - 0.5, BAND[0], color=TAN, **kw, **(lit if k == 2 else {}))
        panel(b, a, c, BAND[1], WING - 1.2, color=TAN, **kw)
        if k != 2:
            panel(b, a, c, *BAND, color=SAND, **kw)
    # Both edges stand out from the wall and are seen from the drive below them, so they are closed underneath.
    block(b, x0, n1 - 0.1, x1, n1 + 0.35, *BAND, bottom=True, color=SAND, **kw, **lit)
    out, deep = 0.12, 0.35
    b.box(((x0 + x1) / 2, WING - 0.6, -(n0 + n1) / 2), (x1 - x0 + 2 * out, 1.2, n1 - n0 + 2 * out), skip=("+y",), color=SAND, **kw)
    level(b, shapely.box(x0 - out, n0 - out, x1 + out, n1 + out).difference(shapely.box(x0 + deep, n0 + deep, x1 - deep, n1 - deep)), WING, color=SAND, **kw)
    inner = [(x0 + deep, n0 + deep), (x0 + deep, n1 - deep), (x1 - deep, n1 - deep), (x1 - deep, n0 + deep)]
    for a, c in zip(inner, inner[1:] + inner[:1]):
        panel(b, a, c, WING - 0.5, WING, color=SAND, **kw)
    level(b, shapely.box(x0 + 0.35, n0 + 0.35, x1 - 0.35, n1 - 0.35), WING - 0.5, color=(224, 220, 210), **kw)
    # Doors to the drive, two leaves of dark glass each. Behind them the shader draws a long hall in which people stand about.
    doors = b.glazing(bay=1.55, storey=2.35, w=1.37, h=2.2, lift=-0.07, recess=0.22, bar=0.05, frame=(44, 39, 33), glass=(24, 26, 28), blinds=0.0, level=0.008, cool=0.6, use=16 + CIVIC, shop=True, seed=0.37)
    m = (x0 + x1) / 2
    for x in (m - 5.4, m, m + 5.4):
        if x0 + 2 < x < x1 - 2:
            panel(b, (x + 1.55, n1 + 0.03), (x - 1.55, n1 + 0.03), DECK, DECK + 2.35, color=BRONZE, mat=METAL, part=doors, cols=2, rows=1)


# Car park -------------------------------------------------------------------

def outline(ids, kind="buildings"):
    """Outlines of the map by their numbers, in metres east and north."""
    import duckdb
    from common import to_local

    db = duckdb.connect()
    db.execute("LOAD spatial")
    rows = db.execute(f"select id, ST_AsWKB(geometry) from '{RAW}/osm/osm_{kind}.parquet' where id in ({','.join(map(str, ids))})").fetchall()
    # The aerial photograph lies half a metre beside the map.
    out = {i: shapely.transform(shapely.from_wkb(bytes(w)), lambda p: np.stack(to_local(p[:, 0], p[:, 1]), 1) + (0.65, -0.55)) for i, w in rows}
    return [out[i] for i in ids]


GARAGE, PIER = 8825919, 652047602  # multi-storey car park, Terminal A
LAMPS = [(e, n) for n in (-10916.5, -11003.0, -11084.5) for e in (7030.0, 7096.7, 7196.7, 7263.5)]
WELLS = [(7046.0, 7049.6), (7243.0, 7246.6)]
HALVES = [(-11083.0, -11004.5), (-10991.5, -10920.0)]
# Middles of the double rows of stalls, and the heads of the single ones with the side on which the cars stand
DOUBLE = (7073.0, 7091.6, 7110.4, 7181.6, 7200.6, 7219.4)
SINGLE = ((7045.6, -1), (7050.0, 1), (7242.6, -1), (7247.0, 1), (7022.3, 1), (7125.0, 1), (7170.3, -1), (7269.2, -1))
DEEP = 5.2


def deck_height(q):
    """The upper deck falls a metre from the terminal to its far end."""
    return z(np.interp(q[:, 1], (-11090, -11000, -10910), (94.75, 94.08, 93.7)))


def deck_light(q):
    """A share of the light of the twelve tall lamps, thousands of candela per square metre that come off grey concrete. The
    rest comes from the light map, for which pipeline/lights.py takes the lamps from airport.area.json."""
    e = sum(1 / (1 + ((q[:, 0] - x) ** 2 + (q[:, 1] - n) ** 2) / 17.0**2) ** 1.5 for x, n in LAMPS)
    return 0.0009 * np.minimum(e, 1.3) + 0.0001


def car_park(b, fine):
    """The car park of two levels: a deck with painted stalls behind a pale parapet, rows of cars seen in the lower level
    under yellow lamps, wells that let light down, and the twelve tall lamps."""
    ring = shapely.transform(shapely.get_parts(outline([GARAGE])[0])[0].simplify(0.4), lambda p: p - ORIGIN)
    q = lambda e0, n0, e1, n1: shapely.box(e0 - ORIGIN[0], n0 - ORIGIN[1], e1 - ORIGIN[0], n1 - ORIGIN[1])
    y = lambda p: deck_height(p + ORIGIN)
    light = lambda p: deck_light(p + ORIGIN)
    wells = [q(e0, n0, e1, n1) for e0, e1 in WELLS for n0, n1 in HALVES]
    deck = ring.difference(shapely.union_all(wells))
    lit = dict(light=light, prog=WITH_LAMPS)
    rows = []
    for x in DOUBLE:
        rows += [(x, n0, n1, -DEEP, DEEP) for n0, n1 in HALVES]
    for x, side in SINGLE:
        rows += [(x, n0, n1, *((0, DEEP) if side > 0 else (-DEEP, 0))) for n0, n1 in HALVES]
    painted = []
    for x, n0, n1, w0, w1 in rows:
        stalls = round((n1 - n0) / 2.65)
        parts = 9
        s = np.linspace(0, 1, parts + 1)
        P = np.array([(x + w - ORIGIN[0], n0 + (n1 - n0) * t - ORIGIN[1]) for w in (w0, w1) for t in s])
        if not deck.buffer(0.3).contains(shapely.Polygon(P[[0, parts, 2 * parts + 1, parts + 1]])):
            continue
        uv = np.array([(2.6 * stalls * t, 5.2 + w) for w in (w0, w1) for t in s])
        m = parts + 1
        f = [t for k in range(parts) for t in ((k, m + k, m + k + 1), (k, m + k + 1, k + 1))]
        b.add(np.stack([P[:, 0], y(P), -P[:, 1]], 1), np.tile((0.0, 1.0, 0.0), (2 * m, 1)), f, uv=uv, color=(150, 147, 140), mat=STALLS, light=light(P), prog=WITH_LAMPS)
        painted.append(shapely.Polygon(P[[0, parts, 2 * parts + 1, parts + 1]]))
    plain = deck.difference(shapely.union_all(painted))
    cells = shapely.box(*np.meshgrid(np.arange(-168, 100, 9.0), np.arange(0, 202, 9.0)), *np.meshgrid(np.arange(-159, 109, 9.0), np.arange(9, 211, 9.0))).ravel()
    for cell in cells:
        level(b, plain.intersection(cell), y, color=(150, 147, 140), mat=CONCRETE, **lit)
    # Edges: a parapet above the slab, below it the open level with cars. Seeds pick lamps of a yellow kind.
    storey = 3.9
    open_ = b.glazing(bay=8.6, storey=storey, w=8.2, h=2.35, lift=0.15, recess=0.8, bar=0.0, frame=(170, 160, 142), glass=(24, 25, 27), use=PARKING, deck=True, seed=0.12, level=0.016, cool=0.2)
    pale = dict(color=(222, 216, 204), mat=CONCRETE)
    for g in (ring, *wells):
        for loop in rings(g) if g is ring else [ccw(g)[::-1]]:
            for a, c in zip(loop, np.roll(loop, -1, 0)):
                long = float(np.linalg.norm(c - a))
                if long < 0.3:
                    continue
                parts = max(1, round(long / 34))
                for k in range(parts):
                    p, s = a + (c - a) * k / parts, a + (c - a) * (k + 1) / parts
                    h = float(y(((p + s) / 2)[None])[0])
                    panel(b, p, s, h - 0.75, h + 1.0, light=0.0006, prog=WITH_LAMPS, **pale)
                    panel(b, s, p, h - 0.02, h + 1.0, out=0.22, light=0.0006, prog=WITH_LAMPS, **pale)
                    d = (s - p) / np.linalg.norm(s - p)
                    o = -np.array([d[1], -d[0]]) * 0.22
                    b.flat([up(p, h + 1.0), up(s, h + 1.0), up(s + o, h + 1.0), up(p + o, h + 1.0)], [(0, 1, 2, 3)], light=0.0006, prog=WITH_LAMPS, **pale)
                    if long > 5:
                        panel(b, p, s, h - 0.75 - 2 * storey, h - 0.75, out=-0.05, part=open_, rows=2, **pale)
                    else:
                        panel(b, p, s, h - 0.75 - 2 * storey, h - 0.75, out=-0.05, **pale)
    lamps = []
    for x, n in LAMPS:
        p = np.array([x, n]) - ORIGIN
        h = float(y(p[None])[0])
        fine.lathe([(0.34, 0.0), (0.34, 0.9)], center=up(p, h), sides=10, color=(196, 190, 178), mat=CONCRETE)
        fine.tube([up(p, h + 0.8), up(p, h + 17.2)], [0.15, 0.08], sides=8, color=(116, 112, 104), mat=PAINT)
        fine.lathe([(0.12, 17.1), (0.62, 17.25), (0.66, 17.5), (0.30, 17.75), (0.0, 17.8)], center=up(p, h), sides=12, color=(110, 106, 98), mat=PAINT)
        fine.lathe([(0.0, 17.12), (0.56, 17.2)], center=up(p, h), sides=12, color=(255, 226, 160), mat=LAMP, light=6.0, prog=WITH_LAMPS)
        lamps.append([x, round(h + 17.1, 2), n])
    return ring, lamps


def rows_of_stalls():
    """The stalls for src/world/air/lot.ts: [east of the heads, north from, to, how many, side on which the cars stand]."""
    out = []
    for x in DOUBLE:
        out += [[x, n0, n1, round((n1 - n0) / 2.65), side] for n0, n1 in HALVES for side in (-1, 1)]
    for x, side in SINGLE:
        out += [[x, n0, n1, round((n1 - n0) / 2.65), side] for n0, n1 in HALVES]
    return out


# Upper drive ----------------------------------------------------------------

DRIVE = (1120621700, 1120621701, 1120621702)  # its parts on the map
LEVEL = (7013.2, 7292.0)  # between its two ramps


def drive(b):
    """The upper drive in its real width, with walks on both sides of the lanes that the streets draw, and the plinths on
    which the halls stand. Between it and the lane at the doors light falls down to the lower road."""
    parts = [shapely.make_valid(g) for g in outline(DRIVE, "areas")]
    floor = shapely.union_all(parts).intersection(shapely.box(LEVEL[0], -11142.6, LEVEL[1], -11090.0))
    for name, (e, n, _) in HALLS.items():
        back, _, front, _ = glass()[name]
        plinth = shapely.box(e[0], n[0], e[1], front[1])
        b.prism(plinth, ROAD - 0.5, DECK, color=TAN, mat=CONCRETE)
        # The walk before the doors, from the plinth to the lane.
        floor = floor.union(shapely.box(e[0], front[1], e[1], -11138.5))
    floor = floor.buffer(0.3, join_style="mitre").buffer(-0.3, join_style="mitre")
    b.prism(floor, DECK - 1.1, DECK - 0.03, bottom=True, color=(182, 176, 164), mat=CONCRETE)
    # Parapets wherever it is open: not at the halls, at the wings or where the ramps begin.
    shut = shapely.union_all([shapely.box(LEVEL[0] - 20, -11200, LEVEL[1] + 20, -11139.0), shapely.box(LEVEL[0] - 9, -11160, LEVEL[0] + 0.4, -11080), shapely.box(LEVEL[1] - 0.4, -11160, LEVEL[1] + 9, -11080), shapely.box(LEVEL[0], -11095.6, LEVEL[1], -11080)])
    for g in shapely.get_parts(floor):
        for ring in rings(g):
            for a, c in zip(ring, np.roll(ring, -1, 0)):
                left = shapely.LineString([a, c]).difference(shut)
                for line in shapely.get_parts(left):
                    if line.length < 0.4:
                        continue
                    p, q = np.asarray(line.coords)[[0, -1]]
                    if np.dot(q - p, c - a) < 0:
                        p, q = q, p
                    d = (q - p) / np.linalg.norm(q - p)
                    o = -np.array([d[1], -d[0]]) * 0.25
                    kw = dict(color=(216, 208, 192), mat=CONCRETE)
                    panel(b, p, q, DECK - 0.1, DECK + 1.0, **kw)
                    panel(b, q + o, p + o, DECK - 0.1, DECK + 1.0, **kw)
                    b.flat([up(p, DECK + 1.0), up(q, DECK + 1.0), up(q + o, DECK + 1.0), up(p + o, DECK + 1.0)], [(0, 1, 2, 3)], **kw)


WINGS = [(7077.5, -11186.0, 7101.0, -11142.5), (7199.0, -11186.0, 7222.5, -11142.5), (7011.0, -11182.0, 7027.5, -11143.0), (7273.0, -11180.0, 7288.0, -11140.0)]
REPLACED = (652047602, 97874881, 97874885, GARAGE, 1120621705, 1120621704)  # Terminals A, B and C, the car park, the roofs of cloth


def build(b, fine):
    """Adds halls, wings, drive and car park to two meshes whose origin is ORIGIN. Returns the plans of the buildings on the
    map that this replaces, and the lamps on the car park as [east, up, north]."""
    main, small = MeshBuilder("halls"), MeshBuilder("halls.fine")
    main.ground = small.ground = ROAD
    for name, (e, n, (cols, rows)) in HALLS.items():
        half = np.array([(e[1] - e[0]) / cols, (n[1] - n[0]) / rows]) / 2
        back, _, front, _ = glass()[name]
        inside = shapely.box(back[0], back[1], front[0], front[1])
        for i in range(cols):
            for k in range(rows):
                c = np.array([e[0], n[0]]) + half * (2 * i + 1, 2 * k + 1)
                umbrella(main, small, c, half, WHITE if inside.contains(shapely.Point(c)) else GOLD)
        rim(main, e, n)
        hall(main, small, name)
    for w in WINGS:
        wing(main, *w)
    drive(main)
    for whole, own in ((b, main), (fine, small)):
        whole.merge(own, offset=(-ORIGIN[0], 0, ORIGIN[1]))
    b.ground = fine.ground = z(89.0)
    _, lamps = car_park(b, fine)
    plans = [ccw(shapely.get_parts(g)[0]) for g in outline(REPLACED)]
    return plans, lamps
