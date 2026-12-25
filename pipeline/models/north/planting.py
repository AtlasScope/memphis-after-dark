"""Hedges, shrubs and garden walks at the feet of the houses in Victorian Village and at the main gate of Harbor Town.

What stands where is read from photographs: Woodruff-Fontaine House on 28 November 2026 (J. D. Gale, CC0, dressed for
Christmas), Mallory-Neely and James Lee House in 2021 (Carol M. Highsmith, Library of Congress), Massey House in 2014, the
gate of Harbor Town in 2018 (Paul Sableman), Mollie Fontaine Taylor House in August 2026. The brick walks are traced from
the aerial picture of June 2025. Sizes are good to a hand or two; the backs of the houses are left alone.
"""
import numpy as np
import shapely

from kit import *  # noqa: F403

EVERGREEN = (54, 68, 42)
HOLLY = (46, 62, 38)
PATH = {"color": (166, 116, 100), "mat": BRICK}
# From the foot of the steps to the garden walk of the streets: a slab that lies flush with the lawn.
LANDING = {"color": (180, 176, 166), "mat": CONCRETE, "rim": (150, 146, 136)}
RIBBON = (164, 26, 34)

# World coordinates: the winding brick walks on both sides of the way in, middle lines, 1.5 m wide.
GATE_NORTH = [(427.6, 2124.4), (429.0, 2125.6), (430.6, 2125.8), (431.7, 2124.9), (432.4, 2123.4), (433.3, 2121.9), (434.9, 2121.2), (436.9, 2121.3), (438.8, 2122.0), (440.6, 2122.6), (442.4, 2122.6), (444.0, 2121.7), (445.4, 2120.6), (447.0, 2120.2), (448.6, 2120.8), (450.0, 2121.9), (451.6, 2122.6), (453.2, 2122.2), (454.7, 2121.1), (455.8, 2120.3)]
GATE_SOUTH = [(427.4, 2105.4), (428.7, 2104.4), (430.0, 2104.6), (431.0, 2106.0), (432.4, 2107.1), (434.2, 2107.4), (435.9, 2106.9), (437.4, 2105.9), (439.1, 2105.1), (441.4, 2104.8), (443.6, 2105.1), (445.4, 2105.8), (447.2, 2106.0), (448.9, 2105.4), (450.0, 2104.1), (451.2, 2102.9), (452.9, 2102.8), (454.6, 2103.6)]
# The bed behind the northern pergola, whose shrubs stood 1.0 to 1.3 m high in the survey of 2017.
GATE_BED = [(434.3, 2131.8), (434.9, 2129.2), (437.0, 2127.6), (439.6, 2126.0), (446.2, 2125.6), (446.4, 2130.2), (442.0, 2132.4)]
# The garden between Woodruff-Fontaine and James Lee House: a ring of brick around a green, with arms, inside a hedge.
RING = (2040.6, -17.0)
ARMS = [[(2041.5, -13.4), (2042.7, -10.8)], [(2036.9, -15.9), (2034.9, -15.0)], [(2039.6, -20.6), (2039.1, -23.2)], [(2030.6, -20.8), (2046.0, -25.7)], [(2039.1, -23.2), (2038.0, -25.4)]]
TERRACE = [(2037.6, -7.2), (2048.3, -9.8), (2047.8, -11.8), (2037.0, -8.9)]
# The western side stands up to three metres too far east, because the drive beside it is drawn wider than it is.
HEDGE = [[(2037.0, -4.6), (2035.0, -9.6), (2033.2, -14.4), (2031.6, -19.2)], [(2037.7, -4.1), (2044.0, -5.9), (2051.0, -8.4)], [(2051.2, -9.2), (2050.1, -15.6)]]


class Feet:
    """Plants of one house: they stand on the ground as it is drawn, not on the level of the house."""

    def __init__(self, S, F, ring, seed):
        self.S, self.F, self.rng = S, F, np.random.default_rng(seed)
        ring = [F(*p) for p in ring] if F else S.local(ring)
        self.floor, self.soil = Drawn.under(ring, S.origin), Soil(ring, S.origin)
        keep(shapely.Polygon(ccw(ring)), S.origin)  # the lawns here are mown

    def ground(self, p):
        return float(self.soil.read([np.add(p, self.S.origin)])[0])

    def shrub(self, u, v, r, tall=1.25, tone=EVERGREEN, sides=9, leaves=30, loose=0.1, sink=0.08):
        """One shrub out of five of its kind: repeated shapes pack into a fraction of the bytes."""
        p = self.F(u, v) if self.F else self.S.local([(u, v)])[0]

        def draw(one, own):
            k = own.uniform(0.9, 1.09)
            bush(one, (0.0, 0.0), 0.0, r * k, own, sides=sides, leaves=leaves, tall=tall, tone=tuple(int(c * k) for c in tone), loose=loose)

        stamp(self.S.fine, up(p, self.ground(p) - sink), ("shrub", r, tall, tone, sides, leaves, loose, int(self.rng.integers(0, 5))), draw)

    def row(self, line, r, step=0.85, **kw):
        """A hedge: shrubs that grow into each other. step in radii."""
        p = np.asarray(line, float)
        d = length(p)
        n = max(1, int(round(d / (step * r))))
        for s in np.linspace(0, d, n + 1):
            q, _ = along(p, float(s))
            self.shrub(*(q + self.rng.uniform(-0.05, 0.05, 2)), r, **kw)

    def walk(self, line, wide, lift=0.05, look=PATH, world=False):
        p = self.S.local(line) if world else [self.F(*q) for q in line]
        shape = shapely.LineString(smooth(p, 0.6) if len(p) > 2 else p).buffer(wide / 2, cap_style="flat", join_style="round")
        carpet(self.S.main, shape, self.floor, self.S.origin, lift=lift, step=2.5, **look)

    def landing(self, line, wide, ends=(0.04, 0.02)):
        """Concrete from the foot of the steps to the walk that the streets draw. ends: how far it stands out of the lawn."""
        p = [np.asarray(self.F(*q), float) for q in line]
        d = length(p)
        f = shapely.LineString(p).buffer(wide / 2, cap_style="flat", join_style="mitre")
        read, origin = self.soil.read, np.asarray(self.S.origin)

        class Sloping:
            def patch(_, *box):
                along_ = lambda q: shapely.line_locate_point(shapely.LineString(p), shapely.points(q - origin)) / d
                return lambda q: read(q) + ends[0] + (ends[1] - ends[0]) * along_(np.atleast_2d(np.asarray(q, float)))

        carpet(self.S.main, f, Sloping(), self.S.origin, lift=0.0, step=0.5, **LANDING)


def wreath(f, center, right, r=0.33, rng=None):
    """Fir wreath with a red bow, hanging flat on a wall or a window."""
    rng = rng or np.random.default_rng(12)
    right = np.asarray(right, float)
    out = np.cross(right, (0, 1, 0))
    t = np.linspace(0, 2 * np.pi, 15)
    ring = [np.asarray(center) + right * r * np.cos(k) + np.array((0, 1, 0)) * r * np.sin(k) for k in t]
    f.tube(ring, 0.085, sides=6, color=(30, 50, 34), mat=MATTE)
    k = rng.uniform(0, 2 * np.pi, 60)
    side = rng.uniform(-1, 1, 60)
    way = np.cos(k)[:, None] * right + np.sin(k)[:, None] * np.array((0.0, 1.0, 0.0))
    sprays(f, np.asarray(center) + way * (r + 0.08 * side[:, None]) + out * 0.06, way * side[:, None] + out * 0.8, (44, 72, 44), 0.1, rng)
    low = np.asarray(center) - np.array((0, r, 0)) + out * 0.13
    for s in (-1, 1):
        f.flat([low, low + right * 0.17 * s + (0, 0.1, 0), low + right * 0.2 * s - (0, 0.07, 0)], [(0, 1, 2), (2, 1, 0)], color=RIBBON, mat=PAINT)
        f.flat([low, low + right * 0.05 * s - (0, 0.34, 0), low + right * 0.14 * s - (0, 0.31, 0)], [(0, 1, 2), (2, 1, 0)], color=RIBBON, mat=PAINT)


def wrapped(f, at, r=0.5):
    """A ball of box tied into green cloth for the winter: soft folds run from the top down to the knot."""
    n = 40
    a = np.linspace(0, 2 * np.pi, n + 1)
    rows = np.array([(0.1, -0.6), (0.24, -0.55), (0.4, -0.38), (0.5, -0.14), (0.53, 0.08), (0.48, 0.28), (0.36, 0.44), (0.2, 0.53), (0.0, 0.56)]) * 2 * r
    # Folds gather where the cloth is tied and pull smooth over the belly.
    deep = np.array([0.16, 0.12, 0.07, 0.035, 0.025, 0.035, 0.06, 0.09, 0.0])[:, None]
    wave = np.cos(9 * a + 0.8 * np.sin(2 * a)) * 0.6 + np.cos(16 * a + 1.3) * 0.4
    q = rows[:, :1] * (1 + deep * wave)
    v = np.stack([q * np.cos(a), np.repeat(rows[:, 1:], n + 1, 1), q * np.sin(a)], -1)
    du = np.roll(v[:, :-1], -1, 1) - np.roll(v[:, :-1], 1, 1)
    du = np.concatenate([du, du[:, :1]], 1)
    nrm = np.cross(np.gradient(v, axis=0), du)
    nrm[np.sum(nrm * v, -1) < 0] *= -1
    nrm[-1] = (0, 1, 0)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=-1, keepdims=True), 1e-9)
    i, j = [k.ravel() for k in np.meshgrid(np.arange(len(rows) - 1), np.arange(n), indexing="ij")]
    k = i * (n + 1) + j
    tri = np.concatenate([np.stack([k, k + n + 1, k + n + 2], 1), np.stack([k, k + n + 2, k + 1], 1)])
    f.add(v.reshape(-1, 3) + np.asarray(at) + (0, 1.2 * r, 0), nrm.reshape(-1, 3), tri, color=(16, 84, 62), mat=MATTE)


def museum_sign(S, F, G, u, v):
    """The olive sign on its iron frame, over a bed walled with rough stone."""
    b, f = S.main, S.fine
    g = min(G.ground(F(u + a, v + c)) for a in (-2.3, 2.3) for c in (-0.6, 0.6))
    y = lambda k: g + k
    wall = {"color": (142, 134, 116), "mat": STONE}
    for q in (F.rect(u - 2.3, v - 0.65, u + 2.3, v - 0.3), F.rect(u - 2.3, v + 0.3, u + 2.3, v + 0.65), F.rect(u - 2.3, v - 0.3, u - 1.95, v + 0.3), F.rect(u + 1.95, v - 0.3, u + 2.3, v + 0.3)):
        b.prism(shapely.Polygon(ccw(q)), y(-0.4), y(0.74), **wall)
    rocky(b, wall["color"])
    lid(b, F.rect(u - 1.95, v - 0.3, u + 1.95, v + 0.3), y(0.64), color=(66, 54, 42))
    iron = {"color": (36, 40, 50), "mat": PAINT}
    for s in (-1.27, 1.27):
        b.box(F.at(u + s, v, y(1.32)), (0.08, 1.5, 0.08), yaw=F.heading, **iron)
    b.box(F.at(u, v, y(2.06)), (2.62, 0.08, 0.08), yaw=F.heading, **iron)
    olive, white = {"color": (112, 110, 60), "mat": PAINT}, {"color": (240, 238, 228), "mat": PAINT}
    b.box(F.at(u, v, y(1.36)), (2.36, 0.98, 0.06), yaw=F.heading, **olive)
    for s in (-0.68, 0.68):  # the board hangs from the frame
        f.tube([F.at(u + s, v, y(2.03)), F.at(u + s + 0.03, v, y(1.97)), F.at(u + s, v, y(1.92)), F.at(u + s, v, y(1.84))], 0.013, sides=4, **iron)
    frame = lambda w, h, c: shapely.box(-w, -h, w, h).difference(shapely.union_all([shapely.Point(x * w, z * h).buffer(c, quad_segs=3) for x in (-1, 1) for z in (-1, 1)]))
    for side in ("s", "n"):
        face = Face(F, side, v - 0.031 if side == "s" else v + 0.031)
        at = lambda s, h, o=0.0: face.at(u + s, y(h), o)
        plate(f, frame(1.13, 0.44, 0.1).difference(frame(1.115, 0.425, 0.1)), at(0, 1.36), face.right, depth=0.004, **white)
        words = {"right": face.right, "font": "vollkorn", "weight": 600, "depth": 0.006, "curve": 2, **white}
        f.text("Woodruff Fontaine", at(0, 1.52, 0.004), cap=0.15, **words)
        f.text("House Museum", at(0, 1.31, 0.004), cap=0.15, **words)
        f.text("circa 1871 Victorian Mansion", at(0, 1.2, 0.004), cap=0.05, **(words | {"font": "open-sans", "weight": 600}))
        f.text("WEDNESDAY - SUNDAY   12PM - 4PM", at(0, 1.03, 0.004), cap=0.075, **words)
    # Scrolls of flat iron on the frame, a pointed arch in the middle.
    at = lambda s, h: F.at(u + s, v, y(2.1 + h))
    for s in (-1, 1):
        curl = lambda c0, c1, r0, r1, a0, a1, n=10: [at(s * (c0 + (r0 + (r1 - r0) * t) * np.cos(np.radians(a0 + (a1 - a0) * t))), c1 + (r0 + (r1 - r0) * t) * np.sin(np.radians(a0 + (a1 - a0) * t))) for t in np.linspace(0, 1, n)]
        f.tube([at(0, 0.38), at(s * 0.035, 0.31), at(s * 0.11, 0.22), at(s * 0.05, 0.12), at(s * 0.09, 0.03), at(s * 0.16, 0.0)], 0.011, sides=4, **iron)
        f.tube([*curl(0.26, 0.09, 0.02, 0.1, 270, -90, 12), at(s * 0.4, 0.17), at(s * 0.52, 0.06), at(s * 0.62, 0.02)], 0.011, sides=4, **iron)
        for c in (0.62, 0.74):
            f.tube(curl(c, 0.035, 0.035, 0.035, 0, 360, 8), 0.009, sides=4, **iron)
    for s in np.linspace(-1.7, 1.7, 9):
        bush(f, F(u + s, v - 0.05 + 0.1 * np.sin(5 * s)), y(0.6), 0.21, G.rng, sides=6, leaves=60, tone=(104, 100, 52), loose=0.2)


def woodruff(S, F, g):
    f, y = S.fine, lambda k: g + k
    G = Feet(S, F, [(-11, -34), (13, -34), (13, -6), (-11, -6)], 28)
    G.row([(-9.3, -9.25), (-2.5, -9.4)], 0.6, tall=2.1, tone=HOLLY, leaves=26)
    G.row([(2.5, -9.4), (8.2, -9.0)], 0.64, tall=2.15, tone=HOLLY, leaves=26)
    # Dressed for Christmas, as in the photograph of 28 November 2026.
    right = Face(F, "s", -8.0).right
    wreath(f, F.at(5.3, -7.86, y(3.42)), right)
    wreath(f, F.at(-6.7, -5.72, y(3.1)), right, 0.3)
    for s in (-1.58, 1.58):
        wrapped(f, F.at(s, -9.62, y(1.03)))
    museum_sign(S, F, G, 6.2, -24.6)
    G.landing([(0.0, -12.44), (0.0, -13.2)], 1.9)


def garden(S):
    """The brick garden east of the house."""
    b = S.main
    G = Feet(S, None, [(2028, -30), (2054, -30), (2054, 0), (2028, 0)], 29)
    ring = shapely.Point(S.local([RING])[0])
    lanes = [ring.buffer(4.05, quad_segs=10).difference(ring.buffer(2.3, quad_segs=10)), shapely.Polygon(S.local(TERRACE))]
    lanes += [shapely.LineString(S.local(a)).buffer(0.75, cap_style="flat") for a in ARMS]
    carpet(b, shapely.union_all(lanes), G.floor, S.origin, lift=0.05, step=2.5, color=(158, 122, 112), mat=BRICK)
    carpet(b, ring.buffer(2.3, quad_segs=10).difference(ring.buffer(2.12, quad_segs=10)), G.floor, S.origin, lift=0.14, step=2.5, rim=(190, 180, 164), color=(196, 186, 170), mat=CONCRETE)
    carpet(b, ring.buffer(2.12, quad_segs=10), G.floor, S.origin, lift=0.1, step=2.5, color=(92, 104, 54), mat=TURF)
    G.shrub(*RING, 0.5, tall=1.7)
    # Something round and white on a square of brick, seen from above only; drawn as a stone basin on a foot.
    p = S.local([(2046.1, -18.7)])[0]
    turn = np.radians(-16.7) + np.arange(4) * np.pi / 2 + np.pi / 4
    carpet(b, [(p[0] + 1.5 * np.cos(a), p[1] + 1.5 * np.sin(a)) for a in turn], G.floor, S.origin, lift=0.05, step=2.5, color=(158, 122, 112), mat=BRICK)
    S.fine.lathe([(0.3, 0.0), (0.3, 0.1), (0.12, 0.18), (0.1, 0.62), (0.2, 0.72), (0.44, 0.86), (0.46, 0.92), (0.4, 0.92), (0.2, 0.84), (0.0, 0.82)], center=up(p, G.ground((2046.1, -18.7)) + 0.03), sides=14, color=(216, 214, 206), mat=STONE)
    for line in HEDGE:
        G.row(line, 0.5, step=0.95, tall=2.0, tone=HOLLY, sides=7, leaves=24)


def lee(S, F, g):
    G = Feet(S, F, [(-11, -9), (6, -9), (6, 2), (-11, 2)], 73)
    G.shrub(-2.75, -3.3, 1.2, tall=1.3, tone=(70, 66, 44), leaves=26, sides=11)
    G.shrub(2.35, -3.2, 1.0, tall=1.45, tone=(66, 66, 44), leaves=26, sides=11)
    G.row([(-9.6, -2.1), (-4.6, -2.1)], 0.36, step=1.6, tall=1.5, tone=(92, 66, 46), loose=0.18)


def mallory(S, F, g, mid):
    """Box and holly before the lattice under the porch, iron bowls on the lawn, the board of the museum, the walk."""
    b, f, y = S.main, S.fine, lambda k: g + k
    G = Feet(S, F, [(-15, -30), (14, -30), (14, -8), (-15, -8)], 83)
    for u, r in ((-6.95, 0.6), (-6.35, 0.5), (-5.25, 0.55), (-4.75, 0.62), (-4.0, 0.56), (4.1, 0.6), (4.75, 0.55), (5.15, 0.5), (6.15, 0.62), (6.95, 0.66), (7.95, 0.46), (8.65, 0.5), (10.35, 0.62)):
        G.shrub(u, -11.55, r, tall=1.75, loose=0.16, tone=(60, 78, 44))
    iron = {"color": (38, 42, 50), "mat": PAINT}
    bowl = [(0.17, 0.0), (0.1, 0.05), (0.08, 0.16), (0.2, 0.26), (0.38, 0.38), (0.42, 0.42), (0.36, 0.42), (0.0, 0.36)]
    for u, v in ((-3.05, -11.9), (2.95, -11.95)):
        h = G.ground(F(u, v))
        b.box(F.at(u, v, h + 0.02), (0.56, 0.3, 0.42), yaw=F.heading, color=(206, 202, 192), mat=MATTE)
        f.lathe(bowl, center=F.at(u, v, h + 0.17), sides=14, **iron)
    p = F(-10.6, -13.6)
    f.lathe([(0.36, 0.0), (0.36, 0.22), (0.2, 0.3), (0.12, 0.45), (0.1, 0.62), (0.24, 0.72), (0.4, 0.95), (0.46, 1.0), (0.38, 1.0), (0.0, 0.9)], center=up(p, G.ground(p) - 0.02), sides=16, **iron)
    u = 3.05
    board = Face(F, "s", -11.12)
    b.box(F.at(u, -11.09, y(0.62)), (1.02, 0.68, 0.05), yaw=F.heading, color=(228, 228, 222), mat=PAINT)
    for s in (-0.42, 0.42):
        b.box(F.at(u + s, -11.05, y(0.1)), (0.05, 1.5, 0.05), yaw=F.heading, color=(60, 62, 66), mat=PAINT)
    for words, h, cap in (("Mallory-Neely House", 0.8, 0.074), ("Open Friday & Saturday", 0.66, 0.05), ("Tickets sold at Carriage House", 0.55, 0.04)):
        f.text(words, board.at(u, y(h)), right=board.right, cap=cap, font="vollkorn", weight=600, depth=0.006, curve=2, color=(52, 54, 60), mat=PAINT)
    plate(f, shapely.union_all([shapely.box(-0.16, -0.012, 0.1, 0.012), shapely.Polygon([(0.08, -0.045), (0.18, 0.0), (0.08, 0.045)])]), board.at(u, y(0.42)), board.right, depth=0.006, color=(52, 54, 60), mat=PAINT)
    G.landing([(mid, -15.05), (mid, -17.7)], 1.9)


def massey(S, F, c):
    G = Feet(S, F, [(-8, -14), (14, -14), (14, -4), (-8, -4)], 40)
    G.landing([(c, -11.36), (c + 0.3, -12.1), (c + 1.24, -13.55)], 1.5)
    azalea = {"tone": (62, 78, 44), "loose": 0.16, "leaves": 30}
    G.row([(c + 1.9, -10.3), (c + 5.2, -9.4), (c + 9.4, -8.2)], 0.62, step=1.1, tall=1.45, **azalea)
    for u, v, r in ((c - 2.4, -10.2, 0.62), (c - 4.2, -9.4, 0.7), (c - 5.3, -8.8, 0.66), (c - 6.5, -7.6, 0.6)):
        G.shrub(u, v, r, tall=1.4, **azalea)


def mollie(S, F):
    """Hydrangeas along the fence: bare canes in December, each with the dry head of last summer's white flower."""
    f = S.fine
    G = Feet(S, F, [(-9, -17), (9, -17), (9, -13), (-9, -13)], 86)

    def draw(one, own):
        for _ in range(17):
            a, lean, h = own.uniform(0, 2 * np.pi), own.uniform(0.04, 0.42), own.uniform(0.68, 1.12)
            tip = np.array((lean * np.cos(a), h, lean * np.sin(a)))
            one.tube([tip * (0.2, 0.0, 0.2), tip], 0.007, sides=3, color=(96, 76, 58), mat=WOOD)
            r, tone = own.uniform(0.07, 0.105), own.uniform(0.85, 1.15)
            out = own.normal(size=(16, 3))
            out /= np.linalg.norm(out, axis=1, keepdims=True)
            sprays(one, tip + out * (0.75 * r, 0.9 * r, 0.75 * r), out, tuple(int(k * tone) for k in (138, 112, 84)), 0.075, own)

    for s0, s1 in ((-8.2, 1.7), (4.8, 8.3)):
        for s in np.arange(s0, s1 + 0.1, 0.8):
            p = F(s, -15.3 + G.rng.uniform(-0.15, 0.15))
            stamp(f, up(p, G.ground(p) - 0.03), ("hydrangea", int(G.rng.integers(0, 6))), draw)


def gate(S, domed, round_):
    """Harbor Town's main gate: brick walks that wind over the lawns, shrubs before the house with the dome and its neighbour."""
    G = Feet(S, None, [(426, 2094), (480, 2094), (480, 2134), (426, 2134)], 91)
    for line in (GATE_NORTH, GATE_SOUTH):
        G.walk(line, 1.5, world=True, lift=0.08)
    bed = shapely.Polygon(GATE_BED)
    x0, y0, x1, y1 = bed.bounds
    q = np.stack(np.meshgrid(np.arange(x0, x1, 1.25), np.arange(y0, y1, 1.25)), -1).reshape(-1, 2)
    q = q + G.rng.uniform(-0.3, 0.3, q.shape)
    for p in q[shapely.contains_xy(bed, q)]:
        G.shrub(*p, 0.72, tall=1.55, tone=(64, 76, 46), sides=8, leaves=24, loose=0.16)
    H = Feet(S, domed, [(-10, -7), (10, -7), (10, 2), (-10, 2)], 92)
    for u, v, r, tall in ((-2.6, -3.1, 0.75, 1.1), (-3.9, -3.3, 0.8, 1.1), (-5.0, -3.0, 0.7, 1.1), (-3.4, -1.9, 0.62, 1.3), (-6.3, -2.2, 0.6, 1.3), (-7.5, -0.4, 0.7, 1.4), (2.6, -2.0, 0.6, 1.4), (3.8, -1.9, 0.66, 1.4), (5.0, -1.9, 0.6, 1.4), (2.7, -3.4, 0.5, 1.1), (3.7, -3.5, 0.52, 1.1), (4.7, -3.4, 0.48, 1.1), (5.8, -3.0, 0.55, 1.1), (7.0, -0.6, 0.8, 1.5), (8.4, 0.2, 0.7, 1.9)):
        H.shrub(u, v, r, tall=tall, leaves=34)
    c, y = round_
    at = lambda r, a: (c[0] + r * np.cos(np.radians(a)), c[1] + r * np.sin(np.radians(a)))
    rng = np.random.default_rng(93)
    for a in np.arange(206, 271, 6.5):
        bush(S.fine, at(16.5, a), y + 0.78, float(rng.uniform(0.36, 0.5)), rng, sides=8, leaves=40, tone=(70, 80, 52), loose=0.18)
    for a in (209.5, 229.0, 262.0):  # yuccas
        tuft(S.fine, at(16.4, a), y + 0.8, rng, blades=46, tall=0.8)
