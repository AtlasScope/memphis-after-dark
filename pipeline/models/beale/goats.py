"""The west side of Silky O'Sullivan's yard: goats in a straw pen and the winding tower they climb, the white portico along
the neighbour's wall, a deck under its own roof, palms with lights in their leaves and a star of light on a mast.

Places and heights come from the raw points of the 2017 survey and the aerial picture of June 2025, the look from visitors'
photographs of up to November 2026 whose cameras could be solved from those points. The big bears that stand in the grass
are left out. s runs west and o north, as in yard.py.
"""
import functools

import numpy as np
import shapely

from kit import *
from kit import BLACK
from mesh_format import CONCRETE, CORRUGATED, MATTE, METAL, PAINT, PLANTING, TURF, WOOD
from neon import CLIMB, Sign
from south import table
from statues import F

HOUSE = "silky-osullivans"
WALL = 31.12  # the neighbour's side wall
TOWER = (28.3, -15.2)
PEN = shapely.Polygon([(WALL, -13.4), (25.3, -13.4), (24.5, -16.5), (24.25, -20.5), (24.45, -24.3), (26.2, -27.0), (28.5, -28.6), (28.6, -25.2), (WALL, -25.2)])
GRASS = shapely.box(25.7, -13.3, WALL, -9.55)
DECK, DECK_Y = shapely.box(25.3, -9.4, WALL, -0.7), 0.55
PALMS = ((12.4, -21.0, 1), (25.0, -14.45, 1), (25.0, -21.5, 0), (24.4, -26.0, 0))  # the last number: lights in the leaves
MAST = (22.4, -32.2)
OLD_WOOD, NEW_WOOD, MOSS, WHITE = (98, 90, 74), (150, 118, 76), (92, 92, 68), (212, 209, 198)


def facing(b, q, to, **kw):
    """A flat face that looks towards `to`, whatever way round its corners are given."""
    q = np.asarray(q, float)
    n = np.cross(q[1] - q[0], q[2] - q[0])
    b.flat(q if n @ np.asarray(to, float) >= 0 else q[::-1], [tuple(range(len(q)))], **kw)


def plank(b, q, to, color, number):
    """One board of four corners, its grain along the longer side."""
    q = np.asarray(q, float)
    n = np.cross(q[1] - q[0], q[2] - q[0])
    n /= np.linalg.norm(n)
    if n @ np.asarray(to, float) < 0:
        q, n = q[::-1], -n
    a, c = np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[1])
    long, wide = np.array([0, a, a, 0]), np.array([0, 0, 1, 1]) * 0.1 + 0.02
    if a < c:
        long, wide = np.array([0, 0, c, c]), np.array([0, 1, 1, 0]) * 0.1 + 0.02
    b.add(q, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], color=color, mat=WOOD, uv=np.stack([long + 2.6 * (number % 23), wide + 0.14 * (number % 31)], 1))


def both(b, q, **kw):
    q = np.asarray(q, float)
    b.flat(q, [tuple(range(len(q)))], **kw)
    b.flat(q[::-1], [tuple(range(len(q)))], **kw)


def mottled(b, yd, area, color, dark, step, seed, mat, lift):
    """Ground cover in patches of two tones; lift(s, o) is how far it lies over the bare ground."""
    rng = np.random.default_rng(seed)
    waves = [(rng.uniform(0.4, 2.6, 2) * rng.choice((-1, 1), 2), rng.uniform(0, 6.3)) for _ in range(6)]
    tone = lambda s, o: np.clip(0.5 + sum(np.sin(s * k[0] + o * k[1] + p) for k, p in waves) / 5, 0, 1)
    x, y = lines(area, step)
    s, o = np.meshgrid(x, y)
    p = yd.fr.a + yd.bl.origin + s[..., None] * yd.fr.t + o[..., None] * yd.fr.o
    start = [yd.fr.y + yd.ground(*q) + lift(*q) for q in zip(s.ravel(), o.ravel())]
    laid = Laid(x, y, yd.bl.floor.drape(p[..., 0], p[..., 1], start)[0] - yd.fr.y)
    yd.floors.append((area, laid))
    FLOORS.append((shapely.transform(area, lambda c: np.array([yd.plan(*q) for q in c]) + yd.bl.origin), lambda e, n: yd.fr.y + laid(*yd.so((e, n)))))
    laid.draw(b, area, lambda s, o, h: yd.at(s, h, o), lambda s, o: np.asarray(dark, float) + (np.asarray(color, float) - dark) * tone(s, o), mat)


def level_floor(b, yd, area, y, color, mat):
    """A level floor in pieces of a metre, so that lamps can light a part of it."""
    x, z = lines(area, 1.0)
    Laid(x, z, np.full((len(z), len(x)), y)).draw(b, area, lambda s, o, h: yd.at(s, h, o), color, mat)


# The tower ----------------------------------------------------------------------------------------------------------
RAMP = ((80, 270, 450, 540, 630), (0.03, 1.25, 2.6, 3.1, 3.45))  # degrees clockwise from north, height over the pen


def tower(yd):
    """A shaft of sheet metal with a ramp of planks round it, one and a half turns up to a platform with a shingled hat."""
    b, f = yd.bl.m, yd.bl.f
    s0, o0 = TOWER
    g = yd.ground(s0, o0)
    at = lambda deg, r, h: yd.at(s0 - r * np.sin(np.radians(deg)), g + h, o0 + r * np.cos(np.radians(deg)))
    away = lambda deg: at(deg, 1.0, 0.0) - at(deg, 0.0, 0.0)
    up, core, rim, inner, drum = np.array([0.0, 1.0, 0.0]), 0.7, 1.6, 0.92, 1.55
    metal, wood = {"color": (122, 124, 119), "mat": MATTE}, {"color": OLD_WOOD, "mat": MATTE}
    b.lathe([(core, -0.5), (core, 3.35)], center=at(0, 0, 0), sides=14, smooth=False, **metal)
    rng = np.random.default_rng(31)
    for k in range(14):
        a = 360 / 14 * (k + 0.5)
        facing(f, [at(a - 1.2, core + 0.012, 0), at(a + 1.2, core + 0.012, 0), at(a + 1.2, core + 0.012, 3.3), at(a - 1.2, core + 0.012, 3.3)], away(a), color=(92, 94, 92), mat=MATTE)
    for _ in range(26):  # lime and rust that ran down
        a, h, w, d = rng.uniform(0, 360), rng.uniform(0.8, 3.2), rng.uniform(3, 9), rng.uniform(0.2, 0.9)
        k = rng.choice(((158, 160, 154), (96, 92, 84), (138, 140, 134)))
        facing(f, [at(a - w, 0.709, h - d), at(a + w, 0.709, h - d), at(a + w * 0.6, 0.709, h), at(a - w * 0.7, 0.709, h)], away(a), color=k, mat=MATTE)
    ramp = lambda deg: float(np.interp(deg, *RAMP))
    steps = np.linspace(80, 630, 45)
    for a0, a1 in zip(steps, steps[1:]):
        h0, h1, mid = ramp(a0), ramp(a1), (a0 + a1) / 2
        facing(b, [at(a0, core, h0), at(a0, rim, h0), at(a1, rim, h1), at(a1, core, h1)], up, **wood)
        facing(b, [at(a0, core, h0 - 0.09), at(a0, rim, h0 - 0.09), at(a1, rim, h1 - 0.09), at(a1, core, h1 - 0.09)], -up, color=(62, 58, 50), mat=MATTE, ao=0.6)
        edge = [at(a0, rim, h0 - 0.13), at(a1, rim, h1 - 0.13), at(a1, rim, h1 + 0.07), at(a0, rim, h0 + 0.07)]
        facing(b, edge, away(mid), color=MOSS, mat=MATTE)
        facing(b, edge, -away(mid), color=MOSS, mat=MATTE)
    n = 72
    for k in range(n):
        a0, a1 = 80 + 550 * k / n, 80 + 550 * (k + 0.86) / n
        tone = np.array(OLD_WOOD) * rng.uniform(0.8, 1.35) + rng.uniform(-6, 6, 3)
        plank(f, [at(a0, core, ramp(a0) + 0.022), at(a0, rim, ramp(a0) + 0.022), at(a1, rim, ramp(a1) + 0.022), at(a1, core, ramp(a1) + 0.022)], up, np.clip(tone, 30, 200), k)
    # Platform: wide towards the deck, narrow where the ramp comes up behind it
    ring = [(a, drum) for a in np.linspace(-100, 95, 16)] + [(a, inner) for a in np.linspace(95, 260, 10)]
    floor_ = shapely.Polygon([at(a, r, 0)[[0, 2]] * [1, -1] for a, r in ring]).buffer(0)
    y = yd.fr.y + g
    b.prism(floor_, y + 3.32, y + 3.44, bottom=True, **wood)
    walls = [(ring[i], ring[i + 1]) for i in range(len(ring) - 1)] + [(ring[-1], ring[0])]
    for (a0, r0), (a1, r1) in walls:
        p, q = at(a0, r0, 0), at(a1, r1, 0)
        out = np.cross(q - p, up)
        out = out if out @ (p + q - 2 * at(0, 0, 0)) > 0 else -out
        side = [p + up * 3.2, q + up * 3.2, q + up * 4.2, p + up * 4.2]
        facing(b, side, out, **wood)
        facing(b, side, -out, color=(84, 76, 62), mat=MATTE)
        out /= np.linalg.norm(out)
        long = np.linalg.norm(q - p)
        m = max(1, round(long / 0.145))
        for k in range(m):  # one board beside the other, none like its neighbour
            u, v = p + (q - p) * (k + 0.05) / m, p + (q - p) * (k + 0.95) / m
            tone = np.array(OLD_WOOD) * rng.uniform(0.82, 1.3) + rng.uniform(-5, 5, 3)
            top = 4.22 + rng.uniform(-0.02, 0.02)
            plank(f, [u + out * 0.022 + up * 3.42, v + out * 0.022 + up * 3.42, v + out * 0.022 + up * top, u + out * 0.022 + up * top], out, np.clip(tone, 30, 200), int(rng.integers(700)))
        facing(f, [p + out * 0.045 + up * 3.18, q + out * 0.045 + up * 3.18, q + out * 0.045 + up * 3.42, p + out * 0.045 + up * 3.42], out, color=MOSS, mat=MATTE)
        facing(f, [p - out * 0.05 + up * 4.24, q - out * 0.05 + up * 4.24, q + out * 0.06 + up * 4.24, p + out * 0.06 + up * 4.24], up, color=MOSS, mat=MATTE)
        facing(f, [p + out * 0.06 + up * 4.18, q + out * 0.06 + up * 4.18, q + out * 0.06 + up * 4.24, p + out * 0.06 + up * 4.24], out, color=MOSS, mat=MATTE)
    for a in np.arange(30, 390, 60):
        b.beam(at(a, 0.8, 3.44), at(a, 0.8, 5.3), 0.13, 0.13, color=(76, 64, 50), mat=MATTE)
    # The hat: a pale rim and shingles
    hat = at(0, 0, 0)
    b.lathe([(1.33, 4.98), (1.36, 5.2)], center=hat, sides=18, color=(196, 188, 172), mat=PAINT)
    b.lathe([(1.36, 5.2), (0.86, 5.78), (0.42, 6.34), (0.0, 6.74)], center=hat, sides=18, smooth=False, color=(96, 70, 56), mat=MATTE)
    b.lathe([(0.0, 5.72), (1.33, 4.98)], center=hat, sides=18, color=(58, 54, 48), mat=MATTE)
    rows = np.linspace(0, 1, 10)
    for u, v in zip(rows, rows[1:]):
        r0, r1, h0, h1 = 1.38 * (1 - u), 1.38 * (1 - v), 5.19 + 1.56 * u, 5.19 + 1.56 * v
        for k in range(18):
            a, w = 20 * k + (10 if round(u * 9) % 2 else 0), 10
            tone = np.array((102, 74, 58)) * rng.uniform(0.75, 1.2)
            q = [at(a - w, r0 + 0.03, h0 + 0.02), at(a + w, r0 + 0.03, h0 + 0.02), at(a + w, r1 + 0.012, h1 + 0.03), at(a - w, r1 + 0.012, h1 + 0.03)]
            facing(f, q, away(a) + 0.8 * up, color=tone, mat=MATTE)
    # The board bends round the platform and faces the deck
    R, W = drum + 0.075, 2.2
    bend = lambda x, h: at(-np.degrees(x / R), R, h)
    for x0, x1 in zip(np.linspace(-W / 2, W / 2, 8), np.linspace(-W / 2, W / 2, 8)[1:]):
        facing(b, [bend(x0, 3.6), bend(x1, 3.6), bend(x1, 4.06), bend(x0, 4.06)], away(-np.degrees((x0 + x1) / 2 / R)), color=(222, 220, 212), mat=PAINT)
    for words, h, cap, width in (("BEWARE", 3.87, 0.125, 0.76), ("IRISH DIVING GOATS", 3.665, 0.14, 2.04)):
        shapes, n = text_shape(words, "libre-franklin", cap, 900)
        for q in shapes:
            q = affinity.scale(q, width / n, 1, origin=(0, 0))
            x = q.centroid.x
            a = -np.degrees(x / R)
            tangent = (at(a - 1, R, 0) - at(a, R, 0)) / np.linalg.norm(at(a - 1, R, 0) - at(a, R, 0))
            c = at(a, R + 0.006, 0)[[0, 2]] * [1, -1] + yd.bl.origin
            t = tangent[[0, 2]] * [1, -1]
            Front(yd.bl, c - t, c + t, y).sheet(f, affinity.translate(q, 1 - x, h), 0.0, color=(186, 34, 34), mat=PAINT)
    # Over to the balcony
    span = shapely.Polygon([yd.plan(s, o) for s, o in ((29.6, -16.2), (30.45, -16.2), (30.45, -14.7), (29.6, -14.7))])
    b.prism(span, y + 3.3, y + 3.42, bottom=True, **wood)
    for o in (-16.2, -14.7):
        pickets(yd, f, (29.7, o), (30.45, o), 3.42, 0.8, OLD_WOOD)


def pickets(yd, b, p, q, y, h, color, gap=0.16):
    """Wooden railing of flat pickets between two points of the plan."""
    w = yd.wall(p, q)
    L, kw = w.length, {"color": color, "mat": MATTE}
    w.box(b, 0, L, y + h - 0.09, y + h, -0.03, 0.03, skip=(), **kw)
    w.box(b, 0, L, y + 0.08, y + 0.16, -0.03, 0.03, skip=(), **kw)
    n = max(1, round(L / gap))
    for k in range(n):
        s = L * (k + 0.5) / n
        w.box(b, s - 0.042, s + 0.042, y + 0.1, y + h - 0.03, -0.012, 0.012, skip=("+y", "-y"), **kw)
    for k in range(max(1, round(L / 1.9)) + 1):
        s = L * k / max(1, round(L / 1.9))
        w.box(b, s - 0.05, s + 0.05, y - 0.1, y + h + 0.05, -0.05, 0.05, skip=(), **kw)


# The portico ---------------------------------------------------------------------------------------------------------
def portico(yd):
    """White columns under a gable before the neighbour's brick wall, a wooden balcony behind them, iron bars below it."""
    b, f, bl = yd.bl.m, yd.bl.f, yd.bl
    p = yd.wall((29.95, -24.75), (29.95, -15.75))  # seen from the yard: south at the left
    L, g = p.length, yd.ground(29.9, -20)
    white, blue = {"color": WHITE, "mat": PAINT}, {"color": (178, 188, 192), "mat": PAINT}
    for x, pair in ((0.5, 0), (2.95, 1), (6.05, 1), (8.3, 0)):
        w = 0.42 if pair else 0.28
        p.box(b, x - w - 0.07, x + w + 0.07, g - 0.4, g + 0.13, -0.34, 0.34, skip=(), **white)
        p.box(b, x - w, x + w, g + 0.13, g + 0.72, -0.26, 0.26, skip=(), **white)
        for d in (-0.2, 0.2) if pair else (0.0,):
            b.lathe([(0.19, g + 0.72), (0.165, g + 0.8), (0.155, 4.0), (0.2, 4.08)], center=p.at(x + d, 0, 0), sides=12, **white)
        p.box(b, x - w + 0.02, x + w - 0.02, 4.08, 4.27, -0.22, 0.22, skip=(), **white)
    p.box(b, 0.05, L - 0.05, 4.27, 4.84, -0.24, 0.24, skip=(), **white)
    p.box(b, -0.12, L + 0.12, 4.84, 4.94, -0.34, 0.36, skip=(), **white)
    m, top = L / 2, 6.72
    gable = shapely.Polygon([(0.1, 4.94), (L - 0.1, 4.94), (m, top - 0.12)])
    p.sheet(b, gable, 0.16, **blue)
    p.sheet(b, gable, 0.0, both=True, thick=0.05, **blue)
    for k in range(1, 9):  # boards of the gable
        y = 4.94 + 0.185 * k
        half = (m - 0.1) * (1 - (y - 4.94) / (top - 0.12 - 4.94))
        p.box(f, m - half, m + half, y - 0.012, y, 0.16, 0.175, skip=("+y",), color=(140, 150, 154), mat=PAINT)
    for d in (-1, 1):
        q = [(m + d * (m + 0.25), 4.9), (m, top - 0.02), (m, top + 0.16), (m + d * (m + 0.25), 5.08)]
        p.sheet(b, shapely.Polygon(q), 0.36, thick=0.22, **white)
        e, r = q[3], q[2]
        back = -(WALL - 29.95) + 0.02
        facing(b, [p.at(e[0], e[1] + 0.02, 0.4), p.at(r[0], r[1] + 0.02, 0.4), p.at(r[0], r[1] + 0.02, back), p.at(e[0], e[1] + 0.02, back)], (0, 1, 0), color=(150, 140, 122), mat=CORRUGATED)
        facing(b, [p.at(e[0], e[1] - 0.08, 0.3), p.at(r[0], r[1] - 0.08, 0.3), p.at(r[0], r[1] - 0.08, back), p.at(e[0], e[1] - 0.08, back)], (0, -1, 0), color=(120, 104, 80), mat=WOOD, ao=0.6)
    # Balcony at the level of the tower's platform
    wood = {"color": NEW_WOOD, "mat": WOOD}
    floor_ = shapely.Polygon([yd.plan(s, o) for s, o in ((30.25, -24.2), (WALL, -24.2), (WALL, -14.55), (30.25, -14.55))])
    b.prism(floor_, yd.fr.y + 3.3, yd.fr.y + 3.44, bottom=True, **wood)
    pickets(yd, f, (30.27, -24.2), (30.27, -16.25), 3.44, 0.95, NEW_WOOD)
    pickets(yd, f, (30.27, -14.65), (WALL - 0.03, -14.6), 3.44, 0.95, NEW_WOOD)
    rail = yd.wall((30.27, -24.2), (30.27, -16.25))
    rail.box(b, 0, rail.length, 4.28, 4.39, -0.04, 0.04, skip=(), **wood)
    for o in (-23.6, -20.3, -17.0):
        b.beam(yd.at(WALL, 2.35, o), yd.at(30.32, 3.3, o), 0.12, 0.12, color=(66, 52, 40), mat=MATTE)
        b.beam(yd.at(30.33, g - 0.4, o + 0.9), yd.at(30.33, 3.3, o + 0.9), 0.13, 0.13, color=(48, 50, 46), mat=MATTE)
    for i in range(2):  # two rows of old bars, no two of them alike
        fence(f, bl, [yd.plan(30.42 + 0.1 * i, o) + bl.origin for o in (-24.6, -20.2, -15.9)], h=2.2 - 0.18 * i, posts=1.5, step=0.125 + 0.03 * i, color=(28, 26, 24))
    glow = Sign("silky_pen", HOUSE, "night", reach=0)
    for o in (-22.9, -20.1, -17.3):
        q = yd.world(30.75, 3.12, o)
        glow.tube([q], "yellow", 0.03)
        glow.lamp(q - [0, 0.05, 0], 380, "yellow", np.array([0.0, -1.0, 0.0]) - 0.2 * p.face)
        f.lathe([(0.09, 0.02), (0.03, 0.1), (0.0, 0.1)], center=yd.at(30.75, 3.14, o), sides=6, color=BLACK, mat=METAL)
    glow.floor = yd.fr.y
    yd.lights.append(glow)


def goat_house(yd):
    """The low shed at the south end of the pen."""
    b = yd.bl.m
    e, w = (28.65, WALL), {"color": (88, 66, 50), "mat": WOOD}
    corners = [(e[1], -25.25), (e[0], -25.25), (e[0], -29.0), (e[1], -29.0)]
    tops = [2.18, 2.18, 1.84, 1.84]
    facing(b, [yd.at(s + d, h + 0.05, o + c) for (s, o), h, d, c in zip(corners, tops, (0, -0.2, -0.2, 0), (0.25, 0.25, -0.2, -0.2))], (0, 1, 0), color=(112, 116, 112), mat=CORRUGATED)
    facing(b, [yd.at(s + d, h, o + c) for (s, o), h, d, c in zip(corners, tops, (0, -0.2, -0.2, 0), (0.25, 0.25, -0.2, -0.2))], (0, -1, 0), color=(70, 56, 44), mat=WOOD)
    for i in range(3):
        p, q = corners[(i + 1) % 4], corners[i]
        t0, t1 = tops[(i + 1) % 4], tops[i]
        v = yd.wall(p, q)
        shape = shapely.Polygon([(0, -0.6), (v.length, -0.6), (v.length, t1), (0, t0)])
        if i == 0:
            hole = rect(0.5, -0.7, 1.35, 1.25)
            v.sheet(b, shape.difference(hole), 0.0, both=True, thick=0.06, **w)
        else:
            v.sheet(b, shape, 0.0, both=True, thick=0.06, **w)


# The pen -------------------------------------------------------------------------------------------------------------
def pen(yd):
    b, f, bl = yd.bl.m, yd.bl.f, yd.bl
    mottled(b, yd, PEN, (150, 126, 84), (100, 80, 54), 0.9, 5, TURF, lambda s, o: 0.055)
    rng = np.random.default_rng(6)
    for _ in range(4200):  # single straws
        s, o = rng.uniform(24.3, WALL), rng.uniform(-28.4, -13.5)
        if not PEN.contains(shapely.Point(s, o)):
            continue
        a, l = rng.uniform(0, np.pi), rng.uniform(0.03, 0.09)
        d, w = np.array([np.cos(a), np.sin(a)]) * l, np.array([-np.sin(a), np.cos(a)]) * 0.0022
        h = yd.ground(s, o) + 0.062
        q = [yd.at(s + x, h + e, o + y) for x, y, e in ((-d[0] - w[0], -d[1] - w[1], 0), (d[0] - w[0], d[1] - w[1], 0.012), (d[0] + w[0], d[1] + w[1], 0.012), (-d[0] + w[0], -d[1] + w[1], 0))]
        facing(f, q, (0, 1, 0), color=np.array((176, 148, 98)) * rng.uniform(0.5, 1.1), mat=MATTE)
    for s, o, r, a in ((26.35, -16.6, 0.34, 20), (26.0, -15.9, 0.3, 50), (26.75, -17.25, 0.32, 80), (25.8, -16.7, 0.26, 10), (26.3, -15.2, 0.3, 65)):
        q = [yd.at(s + r * np.cos(np.radians(a + k)), yd.ground(s, o) + 0.085, o + 0.7 * r * np.sin(np.radians(a + k))) for k in (45, 135, 225, 315)]
        facing(f, q, (0, 1, 0), color=(92, 92, 92), mat=CONCRETE)
    mottled(b, yd, GRASS, (66, 98, 44), (48, 78, 34), 1.3, 8, PLANTING, lambda s, o: 0.055)
    ring = np.array(PEN.exterior.coords)
    line = ring[[0, 1, 2, 3, 4, 5, 6]]
    fence(f, bl, [yd.plan(*q) + bl.origin for q in line], h=1.18, posts=1.8)
    for s, o in ((25.3, -13.4), (28.0, -13.4)):  # gate posts
        yd.wall((s - 0.5, o), (s + 0.5, o)).box(f, 0.42, 0.58, -0.4, 1.5, -0.08, 0.08, skip=(), color=(72, 64, 52), mat=MATTE)
    # Low evergreens inside the fence
    for k in range(15):
        t = (k + 0.5) / 15
        q = np.array([np.interp(t, (0, 0.35, 0.65, 1), (24.95, 24.65, 24.85, 26.4)), np.interp(t, (0, 0.35, 0.65, 1), (-16.4, -20.4, -24.0, -26.6))]) + rng.uniform(-0.12, 0.12, 2)
        r, h, had = rng.uniform(0.26, 0.42), rng.uniform(0.35, 0.62), len(f.uv)
        f.lathe([(r * 0.7, 0.0), (r, h * 0.35), (r * 0.8, h * 0.8), (r * 0.3, h), (0.0, h * 1.02)], center=yd.at(q[0], yd.ground(*q), q[1]), sides=8, color=np.array((58, 74, 42)) * rng.uniform(0.8, 1.15), mat=PLANTING)
        for i in range(had, len(f.uv)):
            f.uv[i] = f.uv[i] + 1950  # leaves instead of a smooth cushion, see solid.frag.glsl
    f.lathe([(0.17, 0.0), (0.23, 0.24), (0.21, 0.24), (0.16, 0.05), (0.0, 0.05)], center=yd.at(28.9, yd.ground(28.9, -23.6) + 0.05, -23.6), sides=10, color=(34, 34, 34), mat=PAINT)
    cannon(yd, 27.5, -21.8)


def cannon(yd, s, o):
    """A small field gun left in the straw, all rust."""
    f, g = yd.bl.f, yd.ground(s, o) + 0.05
    iron = {"color": (74, 48, 34), "mat": MATTE}
    along, across = np.array([0.72, 0.69]), np.array([-0.69, 0.72])  # its barrel looks to the north-west
    at = lambda u, v, h: yd.at(s + along[0] * u + across[0] * v, g + h, o + along[1] * u + across[1] * v)
    for v in (-0.3, 0.3):
        ring = [at(0.33 * np.cos(t), v, 0.34 + 0.33 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 17)]
        f.tube(ring, 0.022, sides=5, caps=False, **iron)
        for t in np.linspace(0, np.pi, 6)[:-1]:
            f.beam(at(-0.32 * np.cos(t), v, 0.34 - 0.32 * np.sin(t)), at(0.32 * np.cos(t), v, 0.34 + 0.32 * np.sin(t)), 0.02, 0.02, **iron)
    f.beam(at(0, -0.36, 0.34), at(0, 0.36, 0.34), 0.05, 0.05, **iron)
    q = [at(u, 0, 0.42 + 0.42 * u) for u in (-0.35, 0.7)]
    f.tube(q, 0.068, sides=9, **iron)
    f.tube([at(u, 0, 0.42 + 0.42 * u) for u in (0.6, 0.7)], 0.082, sides=9, **iron)
    f.beam(at(0.05, 0, 0.36), at(-0.95, 0, 0.03), 0.1, 0.06, color=(96, 78, 58), mat=WOOD)


def goat(p, look=0.0):
    """A dwarf goat on its four legs, nose towards +z: a barrel on short legs. look: how far it turns its head, degrees to its left."""
    d = F.soft(F.limb(p, (0, 0.445, -0.21), (0, 0.44, 0.15), 0.165, 0.15, (0.88, 1.06, 1)), F.ball(p, (0, 0.37, -0.05), (0.185, 0.165, 0.27)), 0.06)
    d = F.soft(d, F.ball(p, (0, 0.47, -0.27), (0.125, 0.13, 0.12)), 0.05)
    d = F.soft(d, F.limb(p, (0, 0.47, 0.18), (0, 0.63, 0.325), 0.112, 0.078, (0.82, 1, 1)), 0.06)
    turn = F.spin(look, 8, 0)
    q = (p - np.array([0, 0.645, 0.34])) @ turn
    h = F.soft(F.ball(q, (0, 0.03, 0.03), (0.058, 0.063, 0.075)), F.limb(q, (0, 0.012, 0.07), (0, -0.05, 0.18), 0.05, 0.034, (0.95, 1, 1)), 0.03)
    h = F.soft(h, F.limb(q, (0, -0.065, 0.13), (0, -0.16, 0.115), 0.016, 0.004), 0.015)
    for k in (-1, 1):
        h = F.soft(h, F.limb(q, (0.045 * k, 0.045, 0.0), (0.16 * k, 0.02, -0.01), 0.024, 0.013, (1, 0.5, 1)), 0.012)
        for a, c, r0, r1 in (((0.024 * k, 0.08, 0.015), (0.04 * k, 0.155, -0.03), 0.015, 0.012), ((0.04 * k, 0.155, -0.03), (0.062 * k, 0.17, -0.10), 0.012, 0.006)):
            h = F.soft(h, F.limb(q, a, c, r0, r1), 0.008)
    d = F.soft(d, h, 0.035)
    for k in (-1, 1):
        z = 0.02 * k
        d = F.soft(d, F.limb(p, (0.08 * k, 0.35, 0.16), (0.082 * k, 0.18, 0.165 + z), 0.055, 0.029), 0.035)
        d = F.soft(d, F.limb(p, (0.082 * k, 0.18, 0.165 + z), (0.082 * k, 0.012, 0.16 + z), 0.027, 0.025), 0.012)
        d = F.soft(d, F.limb(p, (0.085 * k, 0.37, -0.26), (0.09 * k, 0.2, -0.305 - z), 0.085, 0.034), 0.035)
        d = F.soft(d, F.limb(p, (0.09 * k, 0.2, -0.305 - z), (0.09 * k, 0.012, -0.27 - z), 0.03, 0.025), 0.012)
    d = F.soft(d, F.limb(p, (0, 0.55, -0.355), (0, 0.65, -0.42), 0.03, 0.016), 0.02)
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    shag = 0.0045 * np.sin(x * 70 + 7 * np.sin(z * 21)) * np.sin(z * 60 + y * 34) * np.clip((y - 0.2) / 0.1, 0, 1)
    return np.maximum(d + shag, 0.002 - y)


@functools.lru_cache(maxsize=None)
def cast(look, count=1100):
    shape = lambda p: goat(p, look)
    v, t = F.surface(shape, np.array((-0.32, -0.02, -0.52)), (0.32, 1.02, 0.72), 0.0125)
    v, t = F.thinned(v, t, count)
    n = F.normals(shape, v, 0.005)
    f = np.einsum("ij,ij->i", np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), n[t].sum(1))
    return v, n, np.where((f < 0)[:, None], t[:, ::-1], t)


def goats(yd):
    """Two of them, as in the pictures of 2026: a grey one on its way up and a white one with a brown head in the straw."""
    s0, o0 = TOWER
    up = lambda deg, r: (s0 - r * np.sin(np.radians(deg)), o0 + r * np.cos(np.radians(deg)))
    a = 392.0
    ahead = np.subtract(up(a + 12, 1.17), up(a, 1.17))
    climb = np.degrees(np.arctan2(np.interp(a + 12, *RAMP) - np.interp(a, *RAMP), np.linalg.norm(ahead)))
    herd = [
        ((*up(a, 1.17), yd.ground(s0, o0) + float(np.interp(a, *RAMP)) + 0.03), ahead, climb, 24.0, "grey"),
        ((26.75, -20.35, yd.ground(26.75, -20.35) + 0.06), (0.55, 0.83), 0.0, -30.0, "white"),
    ]
    for (s, o, h), to, tilt, look, coat in herd:
        v, n, t = cast(look)
        y, z = v[:, 1], v[:, 2]
        spots = np.sin(v[:, 0] * 13 + 2.1 * np.sin(z * 9)) + np.sin(z * 14 + 1.7 * np.sin(y * 17 + v[:, 0] * 8)) + 0.6 * np.sin(y * 23 + z * 5)
        front = np.clip((z - 0.2 + 0.5 * (y - 0.5)) / 0.08, 0, 1) * np.clip((y - 0.42) / 0.08, 0, 1)
        if coat == "grey":
            c = np.array((142, 132, 122)) + np.clip(spots, -1.6, 1.6)[:, None] * np.array((34, 34, 34))
            c = np.where((z < -0.36)[:, None], (206, 202, 194), c)
        else:
            c = np.tile(np.array((214, 208, 196.0)), (len(v), 1)) - np.clip(spots - 1.2, 0, 1)[:, None] * 60
            c = c * (1 - front[:, None]) + np.array((104, 70, 48)) * front[:, None]
        c = np.where(((y < 0.12) & (coat == "grey") | (y < 0.045))[:, None], (44, 38, 34), c)
        horn = (y > 0.735) & (z < 0.42)
        c = np.where(horn[:, None], (116, 104, 88), c)
        k = np.radians(tilt)
        w = np.stack([v[:, 0], y, z * np.cos(k)], 1)
        w[:, 1] += z * np.sin(k)  # the legs stay upright on a slope
        zed = yd.at(s + to[0], h, o + to[1]) - yd.at(s, h, o)
        zed /= np.linalg.norm(zed)
        ex = np.cross([0, 1, 0], zed)
        M = np.stack([ex, [0, 1, 0], zed], 1)
        yd.bl.f.add(w @ M.T + yd.at(s, h, o), n @ M.T, t, color=np.clip(c, 0, 255), mat=MATTE, ao=np.clip(0.72 + 0.28 * n[:, 1], 0.5, 1.0))


# Palms, star, deck, wall ---------------------------------------------------------------------------------------------
def palm(yd, s, o, lit, glow, seed):
    """An iron palm: plastic leaves, green coconuts, and in some of them green lights along the leaves."""
    b, f = yd.bl.m, yd.bl.f
    rng = np.random.default_rng(seed)
    g, high = yd.level(s, o), 5.55 + rng.uniform(-0.15, 0.25)
    lean = rng.uniform(-0.12, 0.12, 2)
    trunk = [yd.at(s + lean[0] * u**2, g - 0.3 + (high + 0.3) * u, o + lean[1] * u**2) for u in np.linspace(0, 1, 5)]
    for i, r in enumerate((0.125, 0.11, 0.1, 0.09)):
        b.tube(trunk[i : i + 2], r, sides=8, caps=False, color=(112, 108, 100), mat=MATTE)
    f.lathe([(0.3, 0.0), (0.3, 0.04), (0.16, 0.1), (0.12, 0.3)], center=yd.at(s, g, o), sides=10, color=(66, 64, 60), mat=METAL)
    top, green = trunk[-1], (34, 78, 52)
    west, north, up = yd.at(1, 0, 0) - yd.at(0, 0, 0), yd.at(0, 0, 1) - yd.at(0, 0, 0), np.array([0.0, 1.0, 0.0])
    for k in range(11):
        a = 2 * np.pi * (k + rng.uniform(-0.25, 0.25)) / 11
        d = np.cos(a) * west + np.sin(a) * north
        side = np.cross(d, up)
        lift, reach = rng.uniform(0.35, 0.75), rng.uniform(1.75, 2.15)
        rib = [top + d * reach * u + up * (lift * np.sin(min(u * 2.2, 1.57)) * 0.9 - 1.15 * max(u - 0.3, 0) ** 1.7) for u in np.linspace(0, 1, 6)]
        for i in range(5):
            w0, w1 = (0.05, 0.13, 0.15, 0.12, 0.08)[i], (0.13, 0.15, 0.12, 0.08, 0.01)[i]
            both(b, [rib[i] - side * w0, rib[i] + side * w0, rib[i + 1] + side * w1, rib[i + 1] - side * w1], color=green, mat=PAINT)
        for i in range(15):
            u = 0.1 + 0.88 * i / 14
            j = min(int(u * 5), 4)
            c = rib[j] + (rib[j + 1] - rib[j]) * (u * 5 - j)
            long = 0.46 * np.sin(np.pi * min(0.2 + 0.78 * u, 1)) ** 0.7 + 0.05
            for e in (-1, 1):
                tip = c + side * e * long * 0.82 + d * long * 0.5 - up * long * rng.uniform(0.18, 0.42)
                w = d * 0.028
                both(f, [c - w, c + w, tip], color=np.array(green) * rng.uniform(0.75, 1.25), mat=PAINT)
                if lit and i % 3 == 1:
                    glow.tube([yd.scene(c + (tip - c) * 0.15 + up * 0.01), yd.scene(c + (tip - c) * 0.92 + up * 0.01)], "green", 0.006)
    for k in range(6):
        a = 2 * np.pi * k / 6
        f.lathe([(0.0, -0.1), (0.075, -0.07), (0.105, 0.0), (0.075, 0.07), (0.0, 0.1)], center=top + 0.15 * (np.cos(a) * west + np.sin(a) * north) - up * 0.12, sides=8, color=(64, 140, 108), mat=PAINT)
    if lit:
        glow.tube([yd.scene(top + up * 0.16)], "bulb", 0.03)


def star(yd):
    """Sixty rods of light on a white mast that burst from red through gold to green, again and again."""
    b, f = yd.bl.m, yd.bl.f
    s, o = MAST
    g = yd.level(s, o)
    c = yd.at(s, 9.4, o)
    b.tube([yd.at(s, g - 0.2, o), yd.at(s, 4.4, o)], 0.07, sides=8, color=(206, 206, 200), mat=PAINT)
    b.tube([yd.at(s, 4.4, o), c], 0.05, sides=8, color=(206, 206, 200), mat=PAINT)
    f.lathe([(0.2, 0.0), (0.2, 0.03), (0.09, 0.06), (0.09, 0.2)], center=yd.at(s, g, o), sides=10, color=(170, 170, 164), mat=PAINT)
    b.lathe([(0.0, -0.16), (0.12, -0.1), (0.16, 0.0), (0.12, 0.1), (0.0, 0.16)], center=c, sides=10, color=(150, 150, 146), mat=PAINT)
    glow = Sign("silky_star", HOUSE, "dusk", lift=0.05, reach=0)
    n = 60
    for k in range(n):
        y = 1 - 2 * (k + 0.5) / n
        r, a = np.sqrt(1 - y * y), k * 2.399963
        d = np.array([r * np.cos(a), y, r * np.sin(a)])
        if y < -0.93:
            continue  # the mast is there
        f.tube([c + d * 0.14, c + d * 1.92], 0.008, sides=3, caps=False, color=(120, 122, 120), mat=PAINT)
        gases = ("red", "orange", "gold") if y > 0.35 else ("orange", "red", "ruby") if y < -0.45 else ("ruby", "mint", "green")
        for j, (u, v) in enumerate(((0.42, 0.86), (0.93, 1.37), (1.44, 1.9))):
            glow.tube([yd.scene(c + d * u), yd.scene(c + d * v)], gases[j], 0.011, CLIMB, j * 16 + 3)
    glow.floor = g + yd.fr.y


def deck(yd):
    """The raised deck behind the white front: tables under a sheet-metal roof, a railing, and the goats beyond it."""
    b, f, bl = yd.bl.m, yd.bl.f, yd.bl
    area = shapely.Polygon([yd.plan(s, o) for s, o in np.array(DECK.exterior.coords)[:-1]])
    y = yd.fr.y
    b.prism(area, y - 0.5, y + DECK_Y, top=False, color=(106, 90, 72), mat=WOOD)
    level_floor(b, yd, DECK, DECK_Y, (106, 90, 72), WOOD)
    FLOORS.append((affinity.translate(area, *bl.origin), lambda e, n: y + DECK_Y))
    x0, o0, x1, _ = DECK.bounds
    for o in np.arange(o0 + 0.15, -4.2, 0.15):  # gaps between its planks, where one can see them
        q = [yd.at(s, DECK_Y + 0.004, o + d) for s, d in ((x0, -0.006), (x1, -0.006), (x1, 0.006), (x0, 0.006))]
        facing(f, q, (0, 1, 0), color=(44, 38, 32), mat=MATTE)
    pickets(yd, f, (x0, o0 + 0.05), (x1 - 0.02, o0 + 0.05), DECK_Y, 1.0, (118, 92, 66), 0.135)
    pickets(yd, f, (x0 + 0.05, -5.6), (x0 + 0.05, o0 + 0.05), DECK_Y, 1.0, (118, 92, 66), 0.135)
    w = yd.wall((x0, -5.3), (x0, -3.6))
    for k in range(3):  # steps down to the yard
        w.box(b, 0.1, w.length - 0.1, -0.4, DECK_Y - 0.17 * (k + 1), 0.28 * k, 0.28 * (k + 1), skip=(), color=(106, 90, 72), mat=WOOD)
    roof = [(22.5, -0.45, 5.32), (WALL, -0.45, 5.32), (WALL, -5.15, 4.3), (22.5, -5.15, 4.3)]
    facing(b, [yd.at(s, h, o) for s, o, h in roof], (0, 1, 0), color=(136, 146, 150), mat=CORRUGATED)
    facing(b, [yd.at(s, h - 0.09, o) for s, o, h in roof], (0, -1, 0), color=(112, 100, 80), mat=WOOD, ao=0.7)
    front = yd.wall((22.5, -5.1), (WALL, -5.1))
    white = {"color": WHITE, "mat": PAINT}
    front.box(b, 0, front.length, 4.0, 4.22, -0.05, 0.05, skip=(), **white)
    for s in (22.62, 25.42, 28.2, 30.98):
        g = yd.level(s, -5.1)
        front.box(b, s - 22.5 - 0.065, s - 22.5 + 0.065, g - 0.4, 4.02, -0.065, 0.065, skip=(), **white)
    glow = Sign("silky_deck", HOUSE, "night", reach=0)
    drop = lambda u: 3.86 - 0.16 * np.sin(np.pi * u)
    for s0, s1 in ((22.62, 25.42), (25.42, 28.2), (28.2, 30.98)):
        f.tube([yd.at(s0 + (s1 - s0) * u, drop(u) + 0.03, -5.1) for u in np.linspace(0, 1, 7)], 0.005, sides=3, caps=False, color=BLACK, mat=PAINT)
        for u in (0.1, 0.3, 0.5, 0.7, 0.9):
            glow.tube([yd.world(s0 + (s1 - s0) * u, drop(u), -5.1)], "bulb", 0.019)
    # A flood lamp on the roof's edge shows the tower to the tables
    q = yd.world(28.2, 4.45, -5.5)
    glow.tube([q], "clear", 0.032)
    aim = yd.at(TOWER[0], 3.2, TOWER[1]) - yd.at(28.2, 4.45, -5.5)
    glow.lamp(q, 1500, "bulb", aim / np.linalg.norm(aim))
    glow.floor = y + DECK_Y
    yd.lights.append(glow)
    for s, o in ((26.9, -8.1), (29.3, -8.2), (27.0, -5.9), (29.4, -5.8), (27.2, -3.4), (29.5, -3.2)):
        table(f, yd.fr, s, o, (34, 34, 36), seat=(30, 31, 33), y=DECK_Y, slats=True)


def painted_wall(yd):
    """The neighbour's side wall: brick, further north red paint and a framed advertisement for stout."""
    f = yd.bl.f
    w = yd.wall((WALL, -25.4), (WALL, -1.95))
    paint = w.part(0.0, w.length, 0.02)  # the light on it lies before the letters
    x = lambda o: o + 25.4
    red, y1 = (134, 68, 58), 6.62
    w.sheet(f, rect(x(-14.2), -0.4, x(-2.0), y1), 0.012, color=red, mat=PAINT)
    a, c, y0, y2 = x(-9.3), x(-5.3), 0.95, 5.4
    brick, sign = rect(-1, -1, x(-14.2), 8), rect(a, y0, c, y2)
    LIT.append((w, [rect(x(-14.2), -1, 30, 8)], (150, 100, 78), True, 0.0, y1))
    LIT.append((paint, [brick, sign], red, False, 0.0, y1))
    LIT.append((paint, [brick, rect(x(-14.2), -1, a, 8), rect(c, -1, 30, 8), rect(a, -1, c, y0), rect(a, y2, c, 8)], (84, 76, 58), False, 0.0, y1))
    w.sheet(f, rect(a, y0, c, y2), 0.018, color=(198, 176, 74), mat=PAINT)
    w.sheet(f, rect(a + 0.22, y0 + 0.22, a + 1.55, y2 - 0.22), 0.022, color=(58, 60, 66), mat=PAINT)
    w.sheet(f, rect(a + 1.55, y0 + 0.22, c - 0.22, y2 - 0.22), 0.022, color=(34, 42, 54), mat=PAINT)
    w.text(f, a + 2.66, 3.35, "GUINNESS", 0.3, "cinzel", out=0.024, depth=0.004, weight=700, color=(206, 188, 140), mat=PAINT)
    glass = shapely.Polygon([(-0.24, 0), (0.24, 0), (0.27, 0.5), (0.36, 1.0), (0.33, 1.25), (-0.33, 1.25), (-0.36, 1.0), (-0.27, 0.5)])
    head = rect(-0.4, 1.0, 0.4, 1.25).intersection(glass)
    for g, k in ((glass.difference(head), (22, 16, 14)), (head, (222, 212, 188))):
        w.sheet(f, affinity.translate(affinity.scale(g, 1.1, 1.35, origin=(0, 0)), a + 0.9, 1.7), 0.026, color=k, mat=PAINT)
    w.sheet(f, rect(a + 1.85, 1.5, c - 0.45, 2.75), 0.026, color=(206, 192, 96), mat=PAINT)


def build(yd):
    pen(yd)
    tower(yd)
    portico(yd)
    goat_house(yd)
    goats(yd)
    glow = Sign("silky_palms", HOUSE, "dusk", lift=0.05, reach=0)
    for k, (s, o, lit) in enumerate(PALMS):
        palm(yd, s, o, lit, glow, 40 + k)
    glow.floor = yd.fr.y
    star(yd)
    deck(yd)
    P = lambda s, o: [float(v) for v in yd.plan(s, o) + yd.bl.origin]
    s, o = TOWER
    yd.bl.place("silky_goats", "Goat tower at Silky O'Sullivan's", "The bar keeps live goats, and this winding ramp is theirs. A board warns of diving ones.", ring=[P(s + 1.7 * np.cos(a), o + 1.7 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)[:-1]], top=6.8, base=yd.fr.y)

