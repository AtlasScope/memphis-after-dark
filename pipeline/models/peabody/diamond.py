"""AutoZone Park at the holidays: from November 21 to January 3 there is a rink of 9,600 square feet and a walk of lights.

Announced by the club: the dates, the size of the ice, its place on the field, fire pits a few steps from it, hot chocolate,
marshmallows, lit figures to walk through. The kinds of figures (tunnel, arches, reindeer, presents, trains, a tree) and their
gold, white and purple are those of the first year, 2023. Where each piece stands, its size and its shape are invented, and so
are the people.
"""
from ballpark import DIRT, F1, F3, SQUARE, field_plan, mown
from figures import COATS, HAIR, HIP, SKIN, TROUSERS, leaning, put, resting, standing, striding
from kit import *
from lamps import LUMA, Lamps, coded, linear, overhead, shine

GRASS = -2.5  # top of the field above the park's zero
ICE = GRASS + 0.22
LONG, WIDE, ROUND = 48.8, 18.3, 6.0  # 160 by 60 feet
RINK = np.array([2.0, 47.0])
TREE = np.array([9.0, 15.0])
WARM, GOLD, WHITE, PURPLE, RUBY = (255, 212, 148), (255, 178, 84), (214, 230, 255), (176, 92, 255), (255, 60, 44)
PIPE = {"color": (222, 220, 212), "mat": PAINT}
GILT = {"color": (190, 150, 70), "mat": PAINT}
CLOTH = {"color": (228, 226, 218), "mat": MATTE}
STEEL = {"color": (44, 48, 50), "mat": PAINT}
PLANK = {"color": (104, 72, 50), "mat": WOOD}
MAT = {"color": (58, 60, 62), "mat": RUBBER}
LIT, OPEN = (17, 23), (17.5, 22)  # hours; the gates open at half past five and close at ten, the lamps stay an hour longer (a guess)
SEASON = (1121, 103)


def eased(p, times=2):
    """A line with its corners cut off, twice."""
    p = np.array(p, float)
    for _ in range(times):
        q = np.stack([p[:-1] * 0.75 + p[1:] * 0.25, p[:-1] * 0.25 + p[1:] * 0.75], 1).reshape(-1, 2)
        p = np.concatenate([p[:1], q[1:-1], p[-1:]])
    return p


PITS = [np.array(c) for c in ((-25.0, 28.0), (-19.0, 29.7), (-13.0, 28.0), (-7.0, 29.7), (-1.0, 28.0), (5.0, 29.7))]
WALK = shapely.LineString(eased([(33, -24), (37.5, -14), (39, -2), (37, 9), (31, 19), (24.5, 26), (18, 31), (13, 35.4)]))
TENTS = [((-44.0, 22.0 + 4.6 * k), words) for k, words in enumerate(("GIFTS", "HOT CHOCOLATE", "S'MORES", "HOT CHOCOLATE", "GIFTS"))]


class Garden:
    """The place once dark and once lit: `on` switches every glow in the mesh. Bulbs go into a list of their own."""

    def __init__(self, on):
        self.on = on
        self.b = MeshBuilder(f"diamond-{'lit' if on else 'dark'}")
        self.bulbs, self.tints = [], []
        self.lamps = Lamps()

    def glow(self, light, **kw):
        return kw | ({"light": light, "prog": WITH_POWER} if self.on else {})

    def string(self, path, tint=WARM, step=0.2, pipe=0.04, candela=0.12, **kw):
        """Bulbs along a line of (u, v, height), on a pipe or a cable. candela: what one of them gives to its surroundings."""
        p = np.array(path, float)
        for a, c in zip(p, p[1:]):
            self.b.beam(up(a[:2], a[2]), up(c[:2], c[2]), pipe, pipe, **(kw or PIPE))
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        t = np.arange(step / 2, s[-1], step)
        q = np.stack([np.interp(t, s, p[:, k]) for k in range(3)], 1)
        self.bulbs.append(q)
        self.tints.append(np.tile(np.array(tint, float), (len(t), 1)))
        for part in np.array_split(q, max(1, round(len(q) * step / 1.6))):
            m = part.mean(0)
            self.lamps.add(up(m[:2], m[2]), candela * len(part), tint)


def turned(c, angle):
    """Local (along, across, height) to plan and height, for a figure at c that looks along angle."""
    f = np.array([np.cos(angle), np.sin(angle)])
    w = np.array([-f[1], f[0]])
    return lambda x, y, h: (*(np.asarray(c) + f * x + w * y), GRASS + h)


def tiles(b, shape, y, size=1.7, **kw):
    """A level floor in pieces small enough to carry the light of lamps close above it."""
    x0, y0, x1, y1 = shape.bounds
    for x in np.arange(x0, x1, size):
        for v in np.arange(y0, y1, size):
            lid(b, box(x, v, x + size, v + size).intersection(shape), y, **kw)


def lawn(g):
    """Grass and dirt once more, a finger higher, as far as the lamps reach: it is there to carry their light."""
    dirt, track, chalk, turf = field_plan()
    dry = lambda c: coded(0.65 * np.array([1.42, 1.12, 0.66]) * (0.5 * (linear(c) @ LUMA) + 0.0525) + 0.35 * linear(c))  # what the season makes of grass
    e = np.linspace(0, SQUARE, 6)
    x, y = (q.ravel()[:, None] for q in np.meshgrid(e, e))
    k = (np.arange(5)[:, None] * 6 + np.arange(5)).ravel()
    up_ = np.tile((0, 1.0, 0), (36, 1))
    for shape, look in ((turf, None), (dirt, DIRT), (track, {"color": (132, 88, 76)}), (chalk, {"color": (206, 204, 198)})):
        for c, tone, corner in mown(shape.difference(Polygon(oval(3.0)))):
            kw = look or {"color": dry(tone), "mat": TURF}
            p = corner + x * F1 + y * F3
            q = np.stack([p[:, 0], np.full(36, GRASS + 0.03), -p[:, 1]], 1)
            if not g.lamps(q, up_)[0].any():
                continue
            if c.area > SQUARE ** 2 * 0.999:
                g.b.add(q, up_, np.concatenate([np.stack([k, k + 1, k + 7], 1), np.stack([k, k + 7, k + 6], 1)]), **kw)
            else:
                for i in k:
                    lid(g.b, Polygon(p[[i, i + 1, i + 7, i + 6]]).intersection(c), GRASS + 0.03, **kw)


def sheet(g, corners, lamps, n=3):
    """White canvas with lamps on one side of it: lit there, and faintly shining on the other. corners: four points in the
    axes of the mesh, the last two at one place for a triangle."""
    a, b, c, d = (np.asarray(q, float) for q in corners)
    s, t = (q.ravel()[:, None] for q in np.meshgrid(*[np.linspace(0, 1, n + 1)] * 2))
    p = (1 - t) * ((1 - s) * a + s * b) + t * ((1 - s) * d + s * c)
    m = np.cross(b - a, c - a) + np.cross(c - a, d - a)
    m = np.tile(m / np.linalg.norm(m), (len(p), 1))
    k = (np.arange(n)[:, None] * (n + 1) + np.arange(n)).ravel()
    tri = np.concatenate([np.stack([k, k + 1, k + n + 2], 1), np.stack([k, k + n + 2, k + n + 1], 1)])
    inner = 1 if (np.mean(lamps.at, 0) - p.mean(0)) @ m[0] > 0 else -1
    lux, tint = lamps(p, m * inner)
    white = linear(CLOTH["color"])
    for side, share in ((inner, 1.0), (-inner, 0.35)):
        kw = dict(color=coded(white * tint), light=share * lux * (white @ LUMA) / np.pi / 1000, prog=WITH_POWER) if g.on else {"color": CLOTH["color"]}
        g.b.add(p, m * side, tri if side > 0 else tri[:, ::-1], mat=MATTE, **kw)


def oval(grow=0.0, n=7):
    return RINK + np.array(rounded(-LONG / 2 - grow, -WIDE / 2 - grow, LONG / 2 + grow, WIDE / 2 + grow, ROUND + grow, n))


def rink(g):
    """The ice in its white boards, and cables with lamps to and fro above it."""
    b = g.b
    tiles(b, Polygon(oval()), ICE, 2.6, color=(206, 218, 228), mat=PAINT)
    for top, foot in ((1.06, 0.5), (0.5, -0.3)):  # two strips, because the light on them changes with the height
        sweep(b, ccw(oval(0.12)), [(0.0, foot), (0.0, top)], ICE, color=(214, 216, 216), mat=PAINT)
        sweep(b, ccw(oval(0.12)), [(-0.12, top), (-0.12, max(foot, 0.0))], ICE, color=(214, 216, 216), mat=PAINT)
    sweep(b, ccw(oval(0.13)), [(0.02, 1.02), (0.02, 1.12), (-0.16, 1.12), (-0.16, 1.02)], ICE, color=(38, 62, 52), mat=PAINT)
    sweep(b, ccw(oval(0.0)), [(-0.01, 0.0), (-0.01, 0.2)], ICE, color=(196, 160, 56), mat=PAINT)
    tiles(b, Polygon(oval(3.2)).difference(Polygon(oval(0.1))), GRASS + 0.06, 2.2, **MAT)
    u = np.linspace(-LONG / 2 + 2, LONG / 2 - 2, 7)
    feet = [[RINK + (q, s * (WIDE / 2 + 1.7)) for q in u] for s in (-1, 1)]
    for p in (p for row in feet for p in row):
        b.lathe([(0.36, 0.0), (0.42, 0.62), (0.37, 0.62), (0.35, 0.5), (0.0, 0.52)], center=up(p, GRASS + 0.05), sides=10, color=(120, 104, 86), mat=WOOD)
        b.beam(up(p, GRASS + 0.4), up(p, GRASS + 7.2), 0.09, 0.09, **STEEL)
    path = [q for pair in zip(*feet) for q in pair]
    t = np.linspace(0, 1, 9)[:, None]
    for a, c in zip(path, path[1:]):
        g.string(np.c_[a + (c - a) * t, GRASS + 7.0 - 4.4 * t * (1 - t)], WARM, 0.55, 0.03, 5.0, color=(30, 32, 34))


def tree(g):
    """A cone of strings on a mast with a star on top."""
    h, r = 12.0, 3.4
    g.b.beam(up(TREE, GRASS), up(TREE, GRASS + h), 0.2, 0.2, color=(40, 58, 44), mat=PAINT)
    t = np.linspace(0, 1, 6)
    for k, a in enumerate(np.arange(24) * 2 * np.pi / 24):
        d = np.array([np.cos(a), np.sin(a)])
        q = r * (1 - t) * (1 - 0.35 * t * (1 - t)) + 0.08
        g.string(np.c_[TREE + d * q[:, None], GRASS + 0.4 + (h - 0.6) * t], GOLD if k % 3 else WHITE, 0.34, 0.03, color=(44, 70, 48))
    for y in (0.4, 3.1, 5.8, 8.6):
        q = r * (1 - (y - 0.4) / (h - 0.6)) + 0.1
        a = np.linspace(0, 2 * np.pi, 17)
        g.string(np.c_[TREE + np.stack([np.cos(a), np.sin(a)], 1) * q, np.full(17, GRASS + y)], PURPLE, 0.3, 0.04)
    star = [(TREE[0] + q * np.cos(a), TREE[1], GRASS + h + 0.9 + q * np.sin(a)) for a, q in ((np.pi / 2 + k * np.pi / 5, 0.95 if k % 2 == 0 else 0.4) for k in range(11))]
    g.string(star, WHITE, 0.09, 0.05)


def hoop(g, c, across, r, color, step=0.2):
    a = np.linspace(0, np.pi, 13)
    x = np.concatenate([[-r], -r * np.cos(a), [r]])
    y = np.concatenate([[0.0], 0.7 + r * np.sin(a), [0.0]])
    g.string(np.c_[c + across * x[:, None], GRASS + y], color, step, 0.06)


def walk(g, line):
    """Mats over the grass, the name over its beginning, a tunnel in the middle of the way and arches before and after it."""
    tiles(g.b, line.buffer(1.5, cap_style="flat"), GRASS + 0.05, 1.3, color=(112, 108, 100), mat=CONCRETE)

    def frame(s):
        p, q = (np.array(line.interpolate(s + e).coords[0]) for e in (-0.05, 0.05))
        d = (q - p) / np.linalg.norm(q - p)
        return (p + q) / 2, np.array([-d[1], d[0]])

    c, w = frame(0.5)
    ahead = np.array([w[1], -w[0]])
    for s in (-2.75, 2.75):
        g.b.beam(up(c + w * s, GRASS), up(c + w * s, GRASS + 4.1), 0.14, 0.14, color=(34, 44, 40), mat=PAINT)
    g.b.box(up(c, GRASS + 3.55), (5.4, 0.95, 0.12), yaw=-np.arctan2(w[1], w[0]), color=(24, 40, 36), mat=PAINT)
    for side in (1, -1):  # read when walking in, and again from inside
        g.b.text("DECK THE DIAMOND", up(c - ahead * 0.08 * side, GRASS + 3.33), right=(-w[0] * side, 0, w[1] * side), cap=0.46, font="oswald", weight=600, depth=0.03, **lit(g.glow(0.006, color=(255, 232, 190), mat=PAINT)))
    q = c - ahead * 0.35
    g.lamps.add(up(q, GRASS + 3.5), 14, WARM, 1.2)

    inside = np.arange(31.0, 49.1, 1.5)
    for s in inside:
        hoop(g, *frame(s), 2.2, GOLD)
    for a in np.linspace(0.12, np.pi - 0.12, 7):  # strings along the vault
        g.string([(*(c + w * -2.2 * np.cos(a)), GRASS + 0.7 + 2.2 * np.sin(a)) for c, w in map(frame, inside)], WARM, 0.3, 0.035)
    for k, s in enumerate((5.0, 13.0, 21.0, 56.0, 64.0)):
        hoop(g, *frame(s), 2.4, PURPLE if k % 2 == 0 else WHITE, 0.13)
    return frame


def deer(g, c, angle, size=1.0, grazing=False):
    """A stag or doe of bent pipe: two outlines side by side, tied together."""
    at = turned(c, angle)
    drop = -0.75 if grazing else 0.0
    head = [(0.95, 1.6 + drop), (1.28, 1.72 + drop * 1.25), (1.38, 1.55 + drop * 1.25), (1.02, 1.42 + drop)]
    body = [(-0.78, 1.02), (-0.3, 1.08), (0.6, 1.06), *head, (0.72, 0.84), (0.3, 0.72), (-0.5, 0.78), (-0.78, 1.02)]
    legs = [[(-0.7, 0.9), (-0.78, 0.45), (-0.68, 0.0)], [(-0.5, 0.78), (-0.5, 0.4), (-0.42, 0.0)], [(0.5, 0.78), (0.52, 0.4), (0.48, 0.0)], [(0.68, 0.84), (0.82, 0.48), (0.7, 0.0)]]
    for w in (-0.2, 0.2):
        put_ = lambda line, spread=0.0: [at(x * size, (w + np.sign(w) * spread * k) * size, y * size) for k, (x, y) in enumerate(line)]
        for line in (body, *legs):
            g.string(put_(line), GOLD, 0.13, 0.035, **GILT)
        if not grazing:
            g.string(put_([(1.0, 1.66), (0.86, 2.0), (1.05, 2.4)], 0.14), WHITE, 0.12, 0.03, **GILT)
            g.string(put_([(0.88, 1.96), (0.62, 2.22)], 0.2), WHITE, 0.12, 0.03, **GILT)
    for x, y in body[:-1]:
        g.b.beam(up(at(x * size, -0.2 * size, 0)[:2], GRASS + y * size), up(at(x * size, 0.2 * size, 0)[:2], GRASS + y * size), 0.03, 0.03, **GILT)


def present(g, c, angle, s, color, ribbon=WHITE):
    """A parcel of lights with a bow."""
    at = turned(c, angle)
    q = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
    for y in (0.05, 1.0):
        g.string([at(x * s / 2, z * s / 2, y * s) for x, z in q], color, 0.14)
    for x, z in q[:4]:
        g.string([at(x * s / 2, z * s / 2, 0.05 * s), at(x * s / 2, z * s / 2, s)], color, 0.14)
    g.string([at(0, -s / 2, 0.05), at(0, -s / 2, s), at(0, s / 2, s), at(0, s / 2, 0.05)], ribbon, 0.12)
    g.string([at(-s / 2, 0, 0.05), at(-s / 2, 0, s), at(s / 2, 0, s), at(s / 2, 0, 0.05)], ribbon, 0.12)
    a = np.linspace(0, 2 * np.pi, 9)
    for e in (-1, 1):
        g.string([at(e * s * 0.17 * (1 - np.cos(k)), 0, s * (1.02 + 0.13 * (1 - np.cos(k))) + s * 0.1 * np.sin(k)) for k in a], ribbon, 0.1)


def wheel(g, at, x, y, r, color=RUBY):
    a = np.linspace(0, 2 * np.pi, 11)
    g.string([at(x + r * np.cos(k), y, r + r * np.sin(k)) for k in a], color, 0.12)


def train(g, c, angle):
    """An engine and two cars, outlines only."""
    at = turned(c, angle)
    ring = lambda x0, x1, y, h0, h1, tint: g.string([at(*p) for p in ((x0, y, h0), (x1, y, h0), (x1, y, h1), (x0, y, h1), (x0, y, h0))], tint, 0.14)
    a = np.linspace(0, 2 * np.pi, 13)
    for x in (0.2, 0.9, 1.6, 2.3):  # boiler
        g.string([at(x, 0.55 * np.cos(k), 1.25 + 0.55 * np.sin(k)) for k in a], WHITE, 0.13)
    for k in a[:-1:3]:
        g.string([at(0.2, 0.55 * np.cos(k), 1.25 + 0.55 * np.sin(k)), at(2.3, 0.55 * np.cos(k), 1.25 + 0.55 * np.sin(k))], WARM, 0.14)
    g.string([at(1.9, 0, 1.8), at(1.8, 0, 2.5), at(2.15, 0, 2.5), at(2.0, 0, 1.8)], GOLD, 0.1)
    for y in (-0.6, 0.6):
        ring(-1.2, 0.1, y, 0.6, 2.4, WARM)
        for x, r in ((-0.6, 0.42), (0.5, 0.3), (1.2, 0.3), (1.9, 0.3)):
            wheel(g, at, x, y * 1.1, r)
        for x0, tint in ((-4.0, PURPLE), (-6.8, GOLD)):
            ring(x0, x0 + 2.3, y, 0.55, 1.35, tint)
            for x in (x0 + 0.5, x0 + 1.8):
                wheel(g, at, x, y * 1.1, 0.27)
    for x in (-1.2, 0.1, -4.0, -1.7, -6.8, -4.5):
        h = 2.4 if x > -1.5 else 1.35
        g.string([at(x, -0.6, h), at(x, 0.6, h)], WARM, 0.14)


def burst(g, c, h=3.2, r=2.9):
    """A star of cool white spikes on a mast."""
    n = 44
    o = np.array([*c, GRASS + h])
    g.b.beam(up(c, GRASS), up(c, GRASS + h), 0.14, 0.14, **PIPE)
    for k in range(n):
        z = 1 - 1.72 * (k + 0.5) / n
        a = k * 2.399963
        d = np.array([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z])
        q = r if k % 3 == 0 else r * 0.68
        g.string([o + d * 0.3, o + d * q], WHITE, 0.17, 0.035)


def spiral(g, c, h, color):
    """A small tree: one string wound up a cone."""
    t = np.linspace(0, 1, 46)
    r, a = 0.3 * h * (1 - t) + 0.03, t * 6.5 * 2 * np.pi
    g.string(np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), GRASS + 0.1 + h * t], color, 0.16, 0.025, color=(60, 84, 62))
    g.b.beam(up(c, GRASS), up(c, GRASS + h), 0.06, 0.06, **PIPE)


def seats(c, k):
    """Where the chairs round fire k stand, and which way is away from the fire."""
    for a in k + np.arange(5) * 2 * np.pi / 5:
        d = np.array([np.cos(a), np.sin(a)])
        yield c + d * 1.75, d


def lounger(b, c, d):
    """A low chair of planks with a slanting back and broad arms. d: away from the fire."""
    w = np.array([-d[1], d[0]])
    at = lambda x, y, z: up(c + w * x + d * z, GRASS + y)
    b.beam(at(0, 0.37, -0.28), at(0, 0.27, 0.24), 0.5, 0.03, caps=True, **PLANK)
    for x in (-0.18, -0.06, 0.06, 0.18):
        b.beam(at(x, 0.25, 0.2), at(x * 1.2, 1.02 - 2.2 * x * x, 0.5), 0.105, 0.022, up=(d[0], 0, -d[1]), caps=True, **PLANK)
    for s in (-1, 1):
        b.beam(at(0.32 * s, 0.58, -0.34), at(0.32 * s, 0.56, 0.36), 0.12, 0.025, caps=True, **PLANK)
        b.beam(at(0.31 * s, 0, -0.26), at(0.31 * s, 0.57, -0.26), 0.04, 0.09, **PLANK)
        b.beam(at(0.26 * s, 0.31, 0.05), at(0.26 * s, 0, 0.5), 0.04, 0.09, **PLANK)


def fire(g, c, k):
    """A fire pit with chairs round it."""
    b, rng = g.b, np.random.default_rng(k)
    b.lathe([(0.62, 0), (0.6, 0.42), (0.44, 0.42), (0.4, 0.3)], center=up(c, GRASS), sides=12, color=(96, 90, 82), mat=STONE)
    b.lathe([(0.4, 0), (0.0, 0.03)], center=up(c, GRASS + 0.3), sides=12, **g.glow(0.03, color=(255, 120, 40)) if g.on else {"color": (40, 36, 34)})
    if g.on:
        for _ in range(5):
            a, q = rng.uniform(0, 6.28), rng.uniform(0.0, 0.2)
            b.lathe([(0.0, 0), (0.09, 0.12), (0.0, rng.uniform(0.35, 0.6))], center=up(c + q * np.array([np.cos(a), np.sin(a)]), GRASS + 0.32), sides=5, color=(255, 150, 52), mat=LAMP, light=0.3, prog=WITH_POWER)
        g.lamps.add(up(c, GRASS + 0.75), 42, (255, 150, 72), 0.5)
    for p, d in seats(c, k):
        lounger(b, p, d)


def tent(g, c, words, w=3.0, d=3.0, eaves=2.4, top=3.5):
    """A white pavilion that opens towards the field: four legs, a pointed roof, a lamp under it, a counter and a sign."""
    at = turned(c, 0.0)
    corner = [at(x * d / 2, z * w / 2, eaves) for x, z in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
    tip = at(0, 0, top)
    v = lambda p, y=None: up(p[:2], p[2] if y is None else y)
    front = lambda x, y: v(at(d / 2 + x, 0, y))
    lamp = Lamps()
    for many in (lamp, g.lamps):
        many.add(front(-1.3, 2.15), 13, WARM, 0.7)
    for p, q in zip(corner, corner[1:] + corner[:1]):
        g.b.beam(v(p, GRASS), v(p), 0.07, 0.07, **PIPE)
        sheet(g, [v(p), v(q), v(tip), v(tip)], lamp)
        sheet(g, [v(p, p[2] - 0.3), v(q, q[2] - 0.3), v(q), v(p)], lamp, 2)
    back = [at(-d / 2, s * w / 2, 0) for s in (-1, 1)]
    sheet(g, [v(back[0]), v(back[1]), v(back[1], GRASS + eaves), v(back[0], GRASS + eaves)], lamp)
    g.b.box(front(-0.3, 0.5), (w - 0.3, 1.0, 0.5), yaw=np.pi / 2, color=(120, 44, 40), mat=PAINT)
    g.b.box(front(0.05, eaves - 0.12), (w - 0.35, 0.44, 0.05), yaw=np.pi / 2, color=(30, 34, 32), mat=PAINT)
    g.b.text(words, front(0.09, eaves - 0.25), right=(0, 0, -1), cap=0.26, font="oswald", weight=600, depth=0.02, **lit(g.glow(0.004, color=(255, 226, 176), mat=PAINT)))


def marquee(g, c, w, d, eaves=2.9, ridge=4.9):
    """Where skates are handed out: a long white tent with open sides, lit from inside."""
    b = g.b
    u0, u1, v0, v1 = c[0] - w / 2, c[0] + w / 2, c[1] - d / 2, c[1] + d / 2
    y0, y1 = GRASS + eaves, GRASS + ridge
    lamps = Lamps()
    for many in (lamps, g.lamps):
        for v in np.linspace(v0 + 1.4, v1 - 1.4, 4):
            many.add(up((c[0], v), y0 + 0.3), 16, WARM, 0.8)
    for s in (u0, u1):
        sheet(g, [up((s, v0), y0), up((s, v1), y0), up((c[0], v1), y1), up((c[0], v0), y1)], lamps, 8)
        for v in np.linspace(v0, v1, 5):
            b.beam(up((s, v), GRASS), up((s, v), y0), 0.09, 0.09, **PIPE)
    for v in (v0, v1):
        sheet(g, [up((u0, v), y0), up((u1, v), y0), up((c[0], v), y1), up((c[0], v), y1)], lamps, 4)
    tiles(b, box(u0, v0, u1, v1), GRASS + 0.08, 1.9, color=(96, 94, 90), mat=RUBBER)
    for v in np.arange(v0 + 1.2, v1, 2.4):  # benches
        b.box(up((c[0] + 1.0, v), GRASS + 0.45), (w * 0.45, 0.06, 0.4), **PLANK)
        for s in (-1, 1):
            b.box(up((c[0] + 1.0 + s * w * 0.19, v), GRASS + 0.25), (0.08, 0.36, 0.36), skip=("-y",), **PLANK)
    b.box(up((u0 + 0.9, c[1]), GRASS + 0.6), (0.7, 1.1, d * 0.8), color=(150, 40, 44), mat=PAINT)
    b.box(up((u1 + 0.03, c[1]), y0 - 0.05), (0.06, 0.6, 2.9), color=(30, 34, 32), mat=PAINT)
    b.text("SKATES", up((u1 + 0.07, c[1]), y0 - 0.22), right=(0, 0, -1), cap=0.36, font="oswald", weight=600, depth=0.02, spacing=0.12, **lit(g.glow(0.004, color=(255, 226, 176), mat=PAINT)))


def garden(on):
    g = Garden(on)
    rink(g), tree(g)
    frame = walk(g, WALK)
    for c, a, s, low in (((24, 6), 2.4, 1.15, False), ((21.4, 9.0), 1.9, 0.95, True), ((27.5, 11), 3.0, 1.0, False), ((46.5, 4), 3.4, 1.2, False), ((45.0, 11.5), 4.0, 1.0, True), ((-6, 20), 0.4, 1.1, False)):
        deer(g, np.array(c, float), a, s, low)
    for c, a, s, tint in (((28.5, -12), 0.3, 2.3, PURPLE), ((31.2, -15.2), 0.8, 1.5, RUBY), ((26.4, -15.6), 0.1, 1.1, GOLD), ((2.5, 11.5), 0.5, 1.7, RUBY), ((4.6, 9.2), 1.0, 1.1, PURPLE)):
        present(g, np.array(c, float), a, s, tint)
    train(g, np.array([22.0, -4.0]), 0.55)
    burst(g, np.array([33.5, 31.5]))
    for k, c in enumerate(((17.5, 20.5), (14.0, 21.8), (43.5, -8), (44.8, -3.5), (41, 19), (37.5, 25), (-16, 23.4), (-28.5, 24.2))):
        spiral(g, np.array(c, float), 3.0 + 0.7 * (k % 3), (WHITE, GOLD, PURPLE)[k % 3])
    for k, c in enumerate(PITS):
        fire(g, c, k)
    for c, words in TENTS:
        tent(g, np.array(c, float), words)
    marquee(g, RINK + (-LONG / 2 - 8.6, 0.5), 7.4, 13.0)
    if on:
        lawn(g)
        shine(g.b, g.lamps, WITH_POWER)
    return g, frame


def visitors(g, frame):
    """Families on the walk, by the fires, at the counters and along the boards."""
    b, rng = MeshBuilder("diamond-folk"), np.random.default_rng(2411)
    bodies = [standing(0.0), standing(0.28), standing(0.1, 0.7), standing(-0.25)]
    seated = [resting(), resting(0.05, -0.06), resting(-0.05, 0.02)]
    wear = lambda: [c[rng.integers(len(c))] for c in (COATS, TROUSERS, SKIN, HAIR, [(26, 26, 28), (70, 52, 38)])]

    def group(c, toward, n):
        d = np.asarray(toward, float) / np.linalg.norm(toward)
        w = np.array([-d[1], d[0]])
        for k in range(n):
            a = rng.normal(0, 0.35)
            f = d * np.cos(a) + w * np.sin(a)
            put(b, bodies[rng.integers(4)], np.asarray(c) + w * (k - (n - 1) / 2) * 0.62 + d * rng.normal(0, 0.12), f, GRASS + 0.06, wear())

    for s in np.sort(rng.uniform(1, WALK.length - 1, 17)):
        c, w = frame(s)
        way = np.array([w[1], -w[0]]) * (1 if rng.random() < 0.7 else -1)
        group(c + w * rng.uniform(-0.6, 0.6), way, rng.integers(1, 4))
    for k, c in enumerate(PITS):
        for p, d in seats(c, k):
            if rng.random() < 0.55:
                put(b, seated[rng.integers(3)], p, -d, GRASS - 0.02, wear())
        a = k + 0.2 * np.pi + rng.integers(5) * 0.4 * np.pi  # and somebody with a stick between two chairs
        d = np.array([np.cos(a), np.sin(a)])
        group(c + d * 1.15, -d, 1)
    for c, _ in TENTS:
        group(np.array(c) + (2.3 + rng.uniform(0, 0.6), 0), (-1, rng.normal(0, 0.2)), rng.integers(1, 4))
    ring = shapely.LinearRing(oval(0.62))
    for s in rng.uniform(0, ring.length, 15):
        p = np.array(ring.interpolate(s).coords[0])
        group(p, RINK - p, rng.integers(1, 3))
    return shine(b, g.lamps, WITH_POWER)


LOOKS = [[(34, 36, 40), SKIN[4], (150, 34, 40)], [(112, 34, 38), SKIN[1], (34, 28, 25)], [(44, 54, 78), SKIN[3], (212, 208, 198)], [(150, 134, 110), SKIN[5], (26, 22, 20)]]
BLADE = (196, 200, 204)


def skaters():
    """Four people and two pairs of legs that src/world/Skaters.ts puts together and moves round. The ice throws much of the
    light back up."""
    bodies, legs = [], []
    for k, (coat, skin, hat) in enumerate(LOOKS):
        bodies.append(MeshBuilder(f"skater-{k}"))
        put(bodies[-1], leaning(), (0, 0), (0, 1), 0.0, [coat, coat, skin, hat])
    for k, (cloth, boot) in enumerate((((52, 64, 88), (36, 34, 34)), ((34, 34, 38), (214, 212, 206)))):
        legs.append(MeshBuilder(f"skater-leg-{k}"))
        put(legs[-1], striding(), (0, 0), (0, 1), 0.0, [cloth, cloth, cloth, cloth, boot, BLADE])
    for b in bodies + legs:
        shine(b, overhead(9.0, 0.6, 0.45), WITH_POWER)
    return bodies, legs


def bulbs(g):
    """One corner a bulb, in triangles that nobody draws: Landmarks.ts turns them into points of light."""
    b = MeshBuilder("diamond-bulbs")
    p, c = np.concatenate(g.bulbs), np.concatenate(g.tints)
    n = len(p) // 3 * 3
    b.add(np.stack([p[:n, 0], p[:n, 2], -p[:n, 1]], 1), np.tile((0, 1.0, 0), (n, 1)), np.arange(n).reshape(-1, 3), color=c[:n])
    return b
