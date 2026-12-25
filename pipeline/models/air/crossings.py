"""Winchester Road below the airfield: a tunnel under runway 18C/36C with its two taxiways, and two bridges that carry
taxiways across the open cut.

The ground data hold only the cut, all the way through. `closed` says how high the pavement runs above it, for the
drawn airfield, for lights and signs and for the aircraft; `build` adds what one sees from the road. Outlines and heights
are measured (map, aerial picture of June 2025, lidar of 2017 beside the cut); walls, columns and lamps are filled in.
"""
import numpy as np
import rasterio
import shapely
from rasterio.windows import from_bounds
from scipy.ndimage import map_coordinates

from common import GAUGE_ZERO, RAW
from mesh_format import ALWAYS, CONCRETE, CORRUGATED, LAMP, MATTE, METAL, PAINT, WITH_LAMPS, MeshBuilder

from models.arch import up

# Middle of the road at the western and the eastern mouth of the tunnel.
MOUTHS = np.array([(7480.8, -10278.3), (7810.5, -10242.3)])
LONG = float(np.linalg.norm(MOUTHS[1] - MOUTHS[0]))
ALONG = (MOUTHS[1] - MOUTHS[0]) / LONG
RIGHT = np.array([ALONG[1], -ALONG[0]])  # to the south
CUT = 28.0  # beyond the edges of the cut, metres from the middle of the road
ROOM = 15.6  # from the middle to the inner walls; the outer lanes end at 13.9
# The two roadways cross the tunnel a little aslant (pipeline/roads). Hence, metres right of the middle at its western and its
# eastern mouth: how far the raised walks reach out from the outer walls, and the kerbs from the wall between the roadways.
WALKS = {-1: (-15.52, -14.2), 1: (14.25, 14.25)}
KERBS = {-1: (-3.9, -2.48), 1: (1.32, 2.65)}
FLOOR, CEILING = 19.8, 25.4

# Decks, corners from the north-west clockwise, and the lines on which columns stand: beside the lanes and between them.
DECKS = {
    "west": (np.array([(6809.4, -10178.0), (6855.6, -10178.0), (6854.8, -10318.0), (6808.2, -10318.0)]), 20.0,
             [((6808, -10205.5), (6855, -10227)), ((6808, -10230.5), (6855, -10252)), ((6808, -10250.5), (6855, -10269)), ((6808, -10270), (6855, -10290))]),
    "east": (np.array([(8171.0, -10178.0), (8234.0, -10178.0), (8219.0, -10282.0), (8157.0, -10282.0)]), 22.1,
             [((8150, -10211.5), (8240, -10212.5)), ((8150, -10228), (8240, -10229.5)), ((8150, -10246), (8240, -10247.5))]),
}
DEEP = 2.1  # slab and girders
# Yellow bars on the shoulders, first and last one (from, to) and how many: nothing heavy may roll there.
BARS = [
    (((6813.6, -10146), (6820.6, -10146)), ((6812.4, -10329), (6820.0, -10329)), 25),
    (((6844.0, -10146), (6852.0, -10146)), ((6842.6, -10329), (6850.6, -10329)), 25),
    (((8178.4, -10183.5), (8185.4, -10184.5)), ((8164.4, -10275), (8171.4, -10276)), 13),
    (((8219.0, -10182.6), (8226.0, -10183.6)), ((8204.0, -10281.6), (8211.0, -10282.6)), 14),
    (((7491.0, -10233.6), (7498.6, -10233.6)), ((7493.0, -10318), (7500.6, -10318)), 12),
    (((7784.0, -10183.9), (7791.4, -10183.9)), ((7785.4, -10297.6), (7793.3, -10297.6)), 16),
]
AT = np.array([7520.0, -10250.0])
STONE, PALE, DUSK = (186, 180, 166), (204, 199, 186), (150, 147, 140)


def on(s, v):
    """A place in the tunnel: metres from its western mouth, metres right of the middle of the road."""
    return MOUTHS[0] + ALONG * s + RIGHT * v


def lid():
    """The roof, a good way over the edge of the cut: the drawn ground slopes down to it in steps of several metres."""
    return shapely.Polygon([on(0, -38), on(LONG, -38), on(LONG, 38), on(0, 38)])


def roofs():
    """Everything of the airfield that lies above the road and not on the ground."""
    return shapely.unary_union([lid(), *[shapely.Polygon(d) for d, _, _ in DECKS.values()]])


def bars():
    for (a, b), (c, d), n in BARS:
        for k in np.linspace(0, 1, n):
            yield np.array(a) + (np.array(c) - a) * k, np.array(b) + (np.array(d) - b) * k


class Survey:
    """The ground around the crossings, scene heights."""

    def __init__(self):
        with rasterio.open(RAW / "ground" / "r1_4m.tif") as f:
            w = from_bounds(6700, -10420, 8330, -10080, f.transform).round_offsets().round_lengths()
            self.z = f.read(1, window=w).astype(np.float64) - GAUGE_ZERO
            self.back = ~f.window_transform(w)

    def __call__(self, e, n):
        c, r = self.back * (np.asarray(e, float), np.asarray(n, float))
        return map_coordinates(self.z, [np.atleast_1d(r) - 0.5, np.atleast_1d(c) - 0.5], order=1, mode="nearest").reshape(np.shape(e))


def closed(e, n, z):
    """Heights `z` of the ground at places (e, n), with the airfield's own height wherever it crosses the road."""
    see = Survey()
    e, n = np.asarray(e, float), np.asarray(n, float)
    z = np.array(z, float)
    # Beyond the mouths the height goes on for a while, so that a coarse grid does not pull the pavement down there.
    s = (e - MOUTHS[0][0]) * ALONG[0] + (n - MOUTHS[0][1]) * ALONG[1]
    v = (e - MOUTHS[0][0]) * RIGHT[0] + (n - MOUTHS[0][1]) * RIGHT[1]
    inside = (np.abs(v) < CUT) & (s > -34) & (s < LONG + 34)
    k = np.clip(s, 16, LONG - 16)
    edge = [see(*(MOUTHS[0][:, None] + ALONG[:, None] * k.ravel() + RIGHT[:, None] * side * CUT)).reshape(z.shape) for side in (-1, 1)]
    z = np.where(inside, edge[0] + (edge[1] - edge[0]) * (v + CUT) / (2 * CUT), z)
    for deck, _, _ in DECKS.values():
        a, b = (deck[0] + deck[1]) / 2, (deck[3] + deck[2]) / 2
        L = np.linalg.norm(b - a)
        d = (b - a) / L
        s = (e - a[0]) * d[0] + (n - a[1]) * d[1]
        v = (e - a[0]) * d[1] - (n - a[1]) * d[0]
        half = np.linalg.norm(deck[1] - deck[0]) / 2
        north, south = ends(see, deck)
        z = np.where((s > 0) & (s < L) & (np.abs(v) < half + 36), north + (south - north) * s / L, z)
    return z


def ends(see, deck):
    """Height of the taxiway where it meets a bridge, in the north and in the south."""
    t = np.linspace(0.2, 0.8, 9)[:, None]
    return [float(np.mean(see(*(deck[i] + (deck[j] - deck[i]) * t).T))) for i, j in ((0, 1), (3, 2))]


def face(b, p, **kw):
    b.flat([up(q - AT, y) for q, y in p], [(0, 1, 2, 3)], **kw)


def height(see, s):
    """Height of the ground on the roof `s` metres from the western mouth, as a function of the place across the road."""
    top = [float(see(*on(np.clip(s, 16, LONG - 16), side * CUT))) for side in (-1, 1)]
    return lambda v: top[0] + (top[1] - top[0]) * (v + CUT) / (2 * CUT)


def mouth(b, s, way, see):
    """The wall around one mouth; `way` is -1 in the west, where it looks west, and 1 in the east."""
    b.ground = FLOOR
    crest = height(see, s)
    order = (lambda a, c: (a, c)) if way < 0 else (lambda a, c: (c, a))
    wide = 33.0
    for v0, v1, y in ((-wide, -ROOM, FLOOR - 0.6), (-0.5, 0.5, FLOOR - 0.6), (ROOM, wide, FLOOR - 0.6), (-ROOM, -0.5, CEILING), (0.5, ROOM, CEILING)):
        p, q = order(v0, v1)
        face(b, [(on(s, p), y), (on(s, q), y), (on(s, q), crest(q) + 0.75), (on(s, p), crest(p) + 0.75)], color=STONE, mat=CONCRETE)
    # A frame stands out around both openings, and a coping lies on the wall.
    out = ALONG * way * 0.14
    for v0, v1 in ((-ROOM, -0.5), (0.5, ROOM)):
        for v in (v0 - 0.3, v1 + 0.3):
            b.box(up(on(s, v) + out / 2 - AT, (FLOOR + CEILING) / 2), (0.28, CEILING - FLOOR + 0.9, 0.62), yaw=np.arctan2(-ALONG[1], ALONG[0]), color=PALE, mat=CONCRETE)
        b.box(up(on(s, (v0 + v1) / 2) + out / 2 - AT, CEILING + 0.32), (0.28, 0.62, v1 - v0 + 1.2), yaw=np.arctan2(-ALONG[1], ALONG[0]), color=PALE, mat=CONCRETE)
    run = 41.0
    b.beam(up(on(s, -run) - AT, crest(-CUT) + 0.5), up(on(s, run) - AT, crest(CUT) + 0.5), 0.36, 0.9, caps=True, color=STONE, mat=CONCRETE)
    b.beam(up(on(s, -run) - AT, crest(-CUT) + 1.0), up(on(s, run) - AT, crest(CUT) + 1.0), 0.56, 0.16, caps=True, color=PALE, mat=CONCRETE)
    if way < 0:
        # In the west the slopes end at walls that run on to the two pump houses.
        for side in (-1, 1):
            v, y0, y1 = side * 18.3, FLOOR + 4.6, crest(side * CUT) + 0.3
            far, near = (on(-13, v), y0), (on(0, v), y1)
            a, c = (far, near) if side < 0 else (near, far)
            face(b, [(a[0], FLOOR - 0.6), (c[0], FLOOR - 0.6), c, a], color=STONE, mat=CONCRETE)
            b.beam(up(far[0] - AT, y0 + 0.1), up(near[0] - AT, y1 + 0.1), 0.5, 0.2, caps=True, color=PALE, mat=CONCRETE)


def tube(b, see):
    """Walls, ceiling and lamps inside. The lamps burn day and night; by day the inside still looks black from outside.

    The light on the road itself is laid over it by the page (`TUNNEL` in src/world/air/field.ts).
    """
    b.ground = FLOOR
    n = 66
    at = np.linspace(0, LONG, n + 1)
    near = lambda s: np.exp(-np.minimum(s, LONG - s) / 9.0)
    bright = np.where(np.arange(n + 1) % 2 == 1, 1.0, 0.62)
    kw = dict(mat=PAINT, prog=WITH_LAMPS)
    for k in range(n):
        s0, s1 = at[k], at[k + 1]
        l0, l1 = 0.0012 * bright[k], 0.0012 * bright[k + 1]
        o0, o1 = 0.03 + 0.6 * near(s0), 0.03 + 0.6 * near(s1)
        for v, back in ((-ROOM, False), (0.5, False), (ROOM, True), (-0.5, True)):
            a, c, la, lc, oa, oc = (s1, s0, l1, l0, o1, o0) if back else (s0, s1, l0, l1, o0, o1)
            face(b, [(on(a, v), FLOOR - 0.6), (on(c, v), FLOOR - 0.6), (on(c, v), CEILING), (on(a, v), CEILING)], color=PALE, light=np.array([la * 0.45, lc * 0.45, lc, la]), ao=np.array([oa, oc, oc, oa]), **kw)
        for v0, v1 in ((-ROOM, -0.5), (0.5, ROOM)):
            face(b, [(on(s0, v0), CEILING), (on(s1, v0), CEILING), (on(s1, v1), CEILING), (on(s0, v1), CEILING)], color=DUSK, light=np.array([l0, l1, l1, l0]) * 0.4, ao=np.array([o0, o1, o1, o0]) * 0.6, **kw)
        # Raised walks along the outer walls, and a kerb on both sides of the one in the middle: without it one would see the
        # ground there, which wears the grass of the aerial picture.
        for way in (-1, 1):
            for edge, q, r, turned in ((WALKS[way], way * ROOM, FLOOR + 0.8, way > 0), (KERBS[way], way * 0.5, FLOOR + 0.3, way < 0)):
                a, c, la, lc, oa, oc = (s1, s0, l1, l0, o1, o0) if turned else (s0, s1, l0, l1, o0, o1)
                p0, p1 = (on(s, np.interp(s, (0, LONG), edge)) for s in (a, c))
                lit, open_ = np.array([la, lc, lc, la]), np.array([oa, oc, oc, oa])
                face(b, [(p0, FLOOR - 0.6), (p1, FLOOR - 0.6), (p1, r), (p0, r)], color=PALE, light=lit * 0.7, ao=open_, **kw)
                face(b, [(p0, r), (p1, r), (on(c, q), r), (on(a, q), r)], color=DUSK, light=lit * 0.8, ao=open_, **kw)
        if k % 2 == 0:
            for v in (-12.2, -4.6, 4.6, 12.2):
                b.box(up(on((s0 + s1) / 2 + LONG / n / 2, v) - AT, CEILING - 0.12), (1.5, 0.14, 0.34), yaw=np.arctan2(-ALONG[1], ALONG[0]), color=(255, 246, 226), mat=LAMP, light=2.2, prog=ALWAYS, skip=("+y",))
    # What of the walks and kerbs shows at the mouths.
    for way in (-1, 1):
        for edge, q, r in ((WALKS[way], way * ROOM, FLOOR + 0.8), (KERBS[way], way * 0.5, FLOOR + 0.3)):
            for s, p in zip((0.0, LONG), edge):
                v0, v1 = sorted((p, q), reverse=s > 0)
                face(b, [(on(s, v0), FLOOR - 0.6), (on(s, v1), FLOOR - 0.6), (on(s, v1), r), (on(s, v0), r)], color=PALE, mat=CONCRETE)


def cover(b, see):
    """Top of the roof, just below the ground that lies on it. Nobody sees it, but without it the sun would shine in along the walls."""
    at = np.linspace(0.5, LONG - 0.5, 12)
    for s0, s1 in zip(at, at[1:]):
        a, c = height(see, s0), height(see, s1)
        p = [(on(s, v), h(v) - 0.6) for s, v, h in ((s0, -CUT, a), (s1, -CUT, c), (s1, CUT, c), (s0, CUT, a))]
        face(b, p, color=DUSK, mat=CONCRETE)
        face(b, p[::-1], color=DUSK, mat=CONCRETE)


def bridge(b, name, see):
    deck, floor, rows = DECKS[name]
    b.ground = floor
    nw, ne, se, sw = deck
    north, south = ends(see, deck)
    a, c = (nw + ne) / 2, (sw + se) / 2
    L = float(np.linalg.norm(c - a))
    d = (c - a) / L
    y = lambda p: north + (south - north) * float(np.dot(p - a, d)) / L + 0.06
    # Edge beams with a kerb, the girders between them, and the slab over both.
    for p, q in ((nw, sw), (se, ne)):
        face(b, [(p, y(p) - DEEP), (q, y(q) - DEEP), (q, y(q) + 0.42), (p, y(p) + 0.42)], color=STONE, mat=CONCRETE)
        t = (q - p) / np.linalg.norm(q - p)
        side = np.array([t[1], -t[0]])
        b.beam(up(p - side * 0.24 - AT, y(p) + 0.2), up(q - side * 0.24 - AT, y(q) + 0.2), 0.5, 0.44, color=PALE, mat=CONCRETE)
        b.beam(up(p + side * 0.06 - AT, y(p) - 0.75), up(q + side * 0.06 - AT, y(q) - 0.75), 0.14, 0.3, color=PALE, mat=CONCRETE)
    face(b, [(nw, y(nw) - DEEP + 0.9), (sw, y(sw) - DEEP + 0.9), (se, y(se) - DEEP + 0.9), (ne, y(ne) - DEEP + 0.9)][::-1], color=DUSK, mat=CONCRETE, ao=0.12)
    many = round(float(np.linalg.norm(ne - nw)) / 3.6)
    for k in range(many + 1):
        t = 0.02 + 0.96 * k / many
        p, q = nw + (ne - nw) * t, sw + (se - sw) * t
        b.beam(up(p - AT, y(p) - DEEP + 0.45), up(q - AT, y(q) - DEEP + 0.45), 0.6, 0.94, color=DUSK, mat=CONCRETE, ao=0.2)
    # The slopes rise to low walls on which the girders end.
    s = np.linspace(4, L - 4, 200)
    under = np.array([y(a + d * v) - DEEP for v in s])
    ground = see(*(a[:, None] + d[:, None] * s))
    low = np.flatnonzero(ground < under - 1.4)
    for k, way in ((low[0], 1), (low[-1], -1)):
        p, q = [e0 + (e1 - e0) * s[k] / L for e0, e1 in ((nw, sw), (ne, se))]
        p, q = (p, q) if way < 0 else (q, p)
        face(b, [(p, ground[k] - 1.5), (q, ground[k] - 1.5), (q, y(q) - DEEP + 0.9), (p, y(p) - DEEP + 0.9)], color=STONE, mat=CONCRETE, ao=0.35)
    outline = shapely.Polygon(deck)
    for p, q in rows:
        line = np.asarray(outline.intersection(shapely.LineString([p, q])).coords)
        t = (line[1] - line[0]) / np.linalg.norm(line[1] - line[0])
        p, q = line[0] + t * 1.6, line[1] - t * 1.6
        b.beam(up(p - t * 0.9 - AT, y(p) - DEEP - 0.55), up(q + t * 0.9 - AT, y(q) - DEEP - 0.55), 1.4, 1.1, caps=True, color=STONE, mat=CONCRETE, ao=0.4)
        n = round(float(np.linalg.norm(q - p)) / 7.4)
        for k in range(n + 1):
            m = p + (q - p) * k / n
            b.lathe([(0.56, float(see(*m)) - 0.8), (0.56, y(m) - DEEP - 1.0)], center=up(m - AT, 0), sides=12, color=STONE, mat=CONCRETE, ao=0.45)


PUMPS = [((7458.6, -10256.6), 20.2, 9.6, (118, 116, 112)), ((7459.6, -10303.4), 25.4, 10.6, (214, 214, 210))]


def pump_house(b, fine, middle, long, wide, roof):
    """One of the two flat houses beside the western mouth: the roof is measured, its walls are guessed."""
    b.ground = fine.ground = FLOOR
    m = np.array(middle)
    yaw = float(np.arctan2(-ALONG[1], ALONG[0]))
    top = 28.0
    b.box(up(m - AT, (FLOOR - 0.6 + top) / 2), (long, top - FLOOR + 0.6, wide), yaw=yaw, color=(164, 148, 126), mat=CONCRETE, skip=("+y", "-y"))
    b.box(up(m - AT, top - 0.45), (long - 0.5, 0.1, wide - 0.5), yaw=yaw, color=roof, mat=MATTE, skip=("-y",))
    for sx, sz, x, z in ((long + 0.24, 0.42, 0, wide / 2 - 0.1), (long + 0.24, 0.42, 0, -wide / 2 + 0.1), (0.42, wide + 0.24, long / 2 - 0.1, 0), (0.42, wide + 0.24, -long / 2 + 0.1, 0)):
        o = ALONG * x + RIGHT * z
        b.box(up(m + o - AT, top + 0.05), (sx, 0.34, sz), yaw=yaw, color=PALE, mat=CONCRETE)
    front = 1 if m[1] > MOUTHS[0][1] else -1
    for x in (-0.3, 0.05, 0.34):
        fine.box(up(m + ALONG * x * long + RIGHT * front * (wide / 2 + 0.03) - AT, FLOOR + (5.6 if x != 0.05 else 1.7)), (3.2 if x != 0.05 else 2.2, 1.5 if x != 0.05 else 3.2, 0.12), yaw=yaw, color=(92, 98, 98), mat=CORRUGATED if x != 0.05 else METAL)


def build():
    """One mesh for all three crossings, one with what only shows from close by, and the outlines one can point at."""
    see = Survey()
    b, fine = MeshBuilder("airport.road"), MeshBuilder("airport.road.fine")
    mouth(b, 0.0, -1, see)
    mouth(b, LONG, 1, see)
    tube(b, see)
    cover(b, see)
    for name in DECKS:
        bridge(b, name, see)
    for p in PUMPS:
        pump_house(b, fine, *p)
    houses = [np.array(m) + ALONG * x * long / 2 + RIGHT * z * wide / 2 for m, long, wide, _ in PUMPS for x, z in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    return b, fine, [houses[:4], houses[4:]]
