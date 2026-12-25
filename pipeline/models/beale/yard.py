"""Silky O'Sullivan's yard behind the standing front of the Gallina Building.

Levels, roofs and sheds come from the raw points of the 2017 survey, tables and parasols from the aerial picture of June
2025; the bar with its paper lanterns and the fountain from a photograph that the house published, stage, hall and lamps
from a visitor's of 2026 whose camera could be solved from those points. Coordinates are those of the Gallina front: s runs
west from its east end, o north out of it, so that the yard has negative o; heights are over the pavement of Beale Street.
"""
import numpy as np
import shapely

import goats
from goats import WALL, level_floor, mottled
from kit import *
from kit import BLACK
from mesh_format import BRICK, CONCRETE, CORRUGATED, LAMP, MATTE, METAL, PAINT, STONE, WITH_LAMPS, WOOD, linear
from mesh_format import glow as coded
from neon import BREATHE, REST, Sign, behind, clusters, light_at, pieces
from south import lantern, table

Y, T = 17.95, 0.95  # the pavement, and how thick the front is
TIN, BOARDS, DARK, CREAM, GREEN = (94, 98, 95), (96, 82, 62), (46, 50, 46), (206, 194, 164), (62, 92, 78)
HOUSE = "silky-osullivans"
TREES = ((8.9, -6.1), (17.6, -5.7))  # where src/world/Trees.ts has the two old ones
LIFT = 0.13  # paving over the bare ground, so that the grass which the land grows here stays below it
TERRACE, TERRACE_Y = shapely.Polygon([(20.4, -25.4), (24.6, -25.9), (26.3, -27.6), (28.6, -29.2), (29.6, -31.0), (29.6, -37.4), (18.7, -37.4), (17.5, -30.7), (16.9, -26.2)]), 0.46
SLAB, SLAB_Y = shapely.Polygon([(18.1, -4.9), (22.0, -4.9), (22.0, -13.9), (21.8, -19.0), (15.9, -19.0), (15.9, -11.2), (18.1, -10.6)]), 0.29
FOUNTAIN, FOUNTAIN_Y = (10.4, -7.5), 0.44
HALL = ((8.55, -22.3), (15.75, -21.9), (17.1, -30.5), (9.95, -31.2))  # north-east corner first, then westwards
STAGE = shapely.Polygon([(15.95, -19.3), (19.9, -19.3), (19.9, -24.1), (15.95, -24.1)])
WHOLE = shapely.Polygon([(1.6, -0.9), (WALL, -0.7), (WALL, -29.0), (28.6, -29.2), (18.0, -33.5), (17.2, -30.6), (16.0, -23.9), (8.75, -24.2), (9.6, -31.2), (9.9, -35.3)])


class Yard:
    """Places of the yard, and the lamps that hang in it."""

    def __init__(self, bl):
        self.bl, self.fr = bl, Front(bl, [720.2, -608.1], [701.5, -601.95], Y)
        self.lights = []  # lamps that show what stands here until the morning
        self.floors = []  # what covers the bare ground: outlines and heights in (s, o)

    def plan(self, s, o):
        return self.fr.plan(s, o)

    def at(self, s, h, o):
        return self.fr.at(s, h, o)

    def world(self, s, h, o):
        return self.fr.world(s, h, o)

    def so(self, q):
        """s and o of points of the scene, east and north."""
        d = np.asarray(q, float) - self.bl.origin - self.fr.a
        return np.stack([d @ self.fr.t, d @ self.fr.o], -1)

    def scene(self, p):
        """The place in the scene of a point of the block."""
        return p + [self.bl.origin[0], 0.0, -self.bl.origin[1]]

    def wall(self, p, q):
        """An upright plane from p to q, seen with p at the left."""
        return Front(self.bl, self.plan(*p) + self.bl.origin, self.plan(*q) + self.bl.origin, Y)

    def ground(self, s, o):
        return self.fr.foot(s, o)

    def level(self, s, o):
        """What one stands on."""
        p = shapely.Point(s, o)
        for area, y in ((TERRACE, TERRACE_Y), (SLAB, SLAB_Y), (goats.DECK, goats.DECK_Y)):
            if area.contains(p):
                return y
        for area, laid in self.floors:
            if area.contains(p):
                return laid(s, o)
        return self.ground(s, o) + self.lift(s, o)

    def lift(self, s, o):
        """How far the bricks lie over the bare ground: nothing at the gates to the street."""
        return LIFT * float(np.clip((-o - 0.8) / 1.6, 0, 1))


def plate(b, q, color, under, mat=CORRUGATED, thick=0.07, n=1):
    """A thin sloping roof on four corners: sheet metal above, boards below, in n pieces so that lamps can light a part of it."""
    q = np.asarray(q, float)
    if n > 1:
        cut = lambda t: (q[0] + (q[1] - q[0]) * t, q[3] + (q[2] - q[3]) * t)
        for k in range(n):
            (a, d), (b_, c) = cut(k / n), cut((k + 1) / n)
            plate(b, [a, b_, c, d], color, under, mat, thick)
        return
    if np.cross(q[1] - q[0], q[2] - q[0])[1] < 0:
        q = q[::-1]
    low, face = q - [0, thick, 0], [(0, 1, 2, 3)]
    b.flat(q, face, color=color, mat=mat)
    b.flat(low[::-1], face, color=under, mat=WOOD, ao=0.7)
    for i in range(4):
        j = (i + 1) % 4
        b.flat([low[i], low[j], q[j], q[i]], face, color=under, mat=WOOD)


def run(fr, b, s0, s1, y0, y1, o0, o1, step=1.5, **kw):
    """A long box in pieces, for the same reason."""
    n = max(1, round((s1 - s0) / step))
    for k in range(n):
        fr.box(b, s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n, y0, y1, o0, o1, skip=() if n == 1 else ("+x",) if k == 0 else ("-x",) if k == n - 1 else ("-x", "+x"), **kw)


def paving(yd):
    """Old bricks between two slabs with kerbs: the middle of the yard and the southern terrace lie higher."""
    bl, b = yd.bl, yd.bl.m
    move = lambda g: shapely.transform(g, lambda c: np.array([yd.plan(*q) for q in c]))
    rest = WHOLE
    for g in (TERRACE, SLAB, goats.DECK, goats.PEN, goats.GRASS, STAGE):
        rest = rest.difference(g)
    scene = lambda g: affinity.translate(move(g), *bl.origin)
    HARD.append(scene(shapely.union_all([WHOLE, TERRACE, shapely.Polygon(HALL)])))
    mottled(b, yd, rest, (112, 82, 68), (86, 64, 54), 1.0, 3, BRICK, yd.lift)
    for area, h, color, mat in ((TERRACE, TERRACE_Y, (158, 152, 140), CONCRETE), (SLAB, SLAB_Y, (112, 82, 68), BRICK)):
        plan = move(area)
        inner, kerb = area.buffer(-0.3, join_style="mitre"), {"color": (150, 145, 133), "mat": CONCRETE}
        level_floor(b, yd, inner, h, color, mat)
        level_floor(b, yd, area.difference(inner), h + 0.012, **kerb)
        b.prism(plan, Y - 0.8, Y + h + 0.012, top=False, **kerb)
        FLOORS.append((scene(area), lambda e, n, h=h: Y + h))
    # A round of dark bricks about the mast
    c = goats.MAST
    ring = lambda r: shapely.Polygon([yd.plan(c[0] + r * np.cos(a), c[1] + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 29)[:-1]])
    b.prism(ring(2.1).difference(ring(1.75)), Y + TERRACE_Y - 0.05, Y + TERRACE_Y + 0.016, color=(74, 52, 48), mat=BRICK)
    b.prism(ring(0.9), Y + TERRACE_Y - 0.05, Y + TERRACE_Y + 0.016, color=(84, 58, 52), mat=BRICK)


def bar(yd):
    """The long bar under a lean-to on the back of the front. Between its posts one looks through to the street."""
    bl, fr = yd.bl, yd.fr
    b, f = bl.m, bl.f
    P = lambda s, o: fr.plan(s, o) + bl.origin
    s0, s1, eave = 5.9, 17.9, -3.95
    plate(b, [fr.at(2.0, 3.34, -T), fr.at(18.1, 3.34, -T), fr.at(18.1, 2.64, eave), fr.at(2.0, 2.64, eave)], TIN, BOARDS, n=10)
    # It turns the corner along the wall of the house
    plate(b, [fr.at(2.2, 3.3, eave), fr.at(5.9, 2.64, eave), fr.at(5.9, 2.64, -6.8), fr.at(2.95, 3.3, -6.8)], TIN, BOARDS)
    wood, timber = {"color": DARK, "mat": WOOD}, {"color": DARK, "mat": MATTE}
    run(fr, b, 5.9, 18.1, 2.5, 2.68, eave - 0.04, eave + 0.02, color=BOARDS, mat=MATTE)
    for s in np.linspace(6.0, 18.0, 6):
        fr.box(b if s in (6.0, 18.0) else f, s - 0.06, s + 0.06, -0.4, 2.55, eave, eave + 0.12, skip=(), **timber)
    fr.box(f, 5.78, 5.9, -0.4, 2.6, -6.75, -6.63, skip=(), **timber)
    for s in (s0, s1):  # its ends, and boards before the store beside it
        fr.box(b, s - 0.05, s + 0.05, -0.4, 2.75, -3.4, -T, skip=(), **wood)
    fr.box(b, 2.0, s0, -0.4, 2.62, -3.5, -3.42, skip=(), **wood)
    top = yd.level(12, -3.5) + 0.98
    run(fr, b, s0, s1, -0.4, top - 0.06, -3.55, -3.45, color=(38, 56, 48), mat=PAINT)
    run(fr, b, s0 - 0.05, s1 + 0.05, top - 0.06, top, -3.85, -3.1, color=(104, 72, 46), mat=WOOD)
    for k, s in enumerate(np.linspace(6.8, 17.0, 9)):  # stools
        o = -4.35 - 0.12 * (k % 3)
        f.lathe([(0.2, 0.0), (0.17, 0.03), (0.025, 0.06), (0.025, 0.68), (0.17, 0.7), (0.17, 0.75), (0.0, 0.75)], center=fr.at(s, yd.level(s, o), o), sides=8, color=BLACK, mat=METAL)
    # What stands on it and behind it: taps, cups, bottles, two coolers, a till
    rng = np.random.default_rng(17)
    steel = {"color": (150, 152, 150), "mat": METAL}
    for s in (9.2, 12.6):
        fr.box(f, s - 0.42, s + 0.42, top + 0.26, top + 0.33, -3.42, -3.3, skip=(), **steel)
        for d in (-0.38, 0.38):
            fr.box(f, s + d - 0.03, s + d + 0.03, top, top + 0.26, -3.4, -3.32, skip=(), **steel)
        for k in range(6):
            x = s - 0.35 + 0.14 * k
            fr.box(f, x - 0.018, x + 0.018, top + 0.24, top + 0.44, -3.47, -3.42, skip=(), color=((178, 40, 36), (34, 64, 120), (206, 170, 60), (60, 104, 66), (206, 204, 196), (40, 36, 34))[k], mat=PAINT)
    for s in (7.9, 8.05, 10.9, 14.1, 14.26):
        f.lathe([(0.045, 0.0), (0.05, rng.uniform(0.3, 0.5)), (0.0, 0.5)], center=fr.at(s, top, -3.25), sides=7, color=(214, 212, 204), mat=PAINT)
    fr.box(f, 15.0, 15.36, top, top + 0.3, -3.3, -3.12, skip=(), color=(40, 42, 44), mat=PAINT)
    fr.box(b, s0 + 0.1, 14.7, -0.4, top - 0.12, -1.62, -1.05, skip=(), color=(44, 38, 34), mat=WOOD)
    fr.box(f, s0 + 0.1, 14.7, top - 0.12, top - 0.08, -1.66, -1.02, skip=(), color=(88, 90, 88), mat=METAL)
    for s in (6.9, 11.2):
        fr.box(f, s, s + 1.3, 0.3, top - 0.2, -1.65, -1.62, skip=(), color=(166, 186, 196), mat=LAMP, light=0.012, prog=WITH_LAMPS)
    glass = ((70, 44, 22), (38, 62, 36), (150, 150, 146), (104, 62, 26), (26, 26, 28))
    for k in range(70):
        s = 6.2 + 8.3 * (k + rng.uniform(-0.3, 0.3)) / 70
        h, r = rng.uniform(0.24, 0.33), rng.uniform(0.032, 0.042)
        f.lathe([(r, 0.0), (r, h * 0.62), (0.014, h * 0.78), (0.014, h), (0.0, h)], center=fr.at(s, top - 0.08, -1.24 - 0.13 * (k % 3)), sides=5, color=glass[rng.integers(5)], mat=PAINT)
    # The dark wall at its west end with a slate and a sign in tubes
    fr.box(b, 14.9, s1, top, 2.62, -3.32, -3.24, skip=(), **wood)
    slate = Front(bl, P(17.55, -3.33), P(16.35, -3.33), Y)
    slate.box(f, 0.0, 1.2, 1.45, 2.4, 0.0, 0.03, skip=(), color=(22, 34, 46), mat=MATTE)
    for k, (words, cap) in enumerate((("WELCOME TO", 0.075), ("SILKY O'SULLIVAN'S", 0.085), ("BEALE STREET", 0.075))):
        slate.text(f, 0.6, 2.17 - 0.2 * k, words, cap, "league-gothic", out=0.03, depth=0.0, color=(96, 190, 200), mat=PAINT)
    beer = Sign("silky_bar", HOUSE, "dusk", lift=0.6)
    board = Front(bl, P(16.2, -3.33), P(15.05, -3.33), Y)
    for word, h, cap, gas_ in (("COLD", 2.03, 0.22, "white"), ("BEER", 1.68, 0.22, "red")):
        for g in text_shape(word, "oswald", cap, 500)[0]:
            for q in getattr(g.buffer(-0.012), "geoms", [g.buffer(-0.012)]):
                if not q.is_empty:
                    beer.tube([board.world(0.575 + x, h + y, 0.05) for x, y in q.exterior.simplify(0.006).coords], gas_, 0.006)
    beer.tube([board.world(0.575 + 0.52 * x, 1.99 + 0.42 * y, 0.05) for x, y in ((-1, -0.8), (-0.8, -1), (0.8, -1), (1, -0.8), (1, 0.8), (0.8, 1), (-0.8, 1), (-1, 0.8), (-1, -0.8))], "sky", 0.006)
    beer.floor = Y
    # Paper lanterns along the eave, yellow with a white one here and there
    globes = Sign("silky_globes", HOUSE, "night", lift=0.16, reach=0)
    for k, s in enumerate(np.arange(6.7, 17.8, 1.08)):
        globes.tube([fr.world(s, 2.3, eave + 0.16)], "ice" if k % 4 == 3 else "gold" if k % 2 else "bulb", 0.13)
        fr.rod(f, [(s, 2.42, eave + 0.16), (s, 2.56, eave + 0.16)], 0.004, sides=3, color=BLACK, mat=PAINT)
    globes.floor = Y
    yd.lights.append(globes)
    # White timber and dark steel between the lean-to and the windows without glass
    rear = Front(bl, P(fr.length, -T), P(0.0, -T), Y)
    L = rear.length
    steel = {"color": (44, 58, 54), "mat": PAINT}
    rear.box(b, 0.3, L - 0.3, 4.6, 4.88, 0.0, 0.2, skip=(), **steel)
    rear.box(f, 0.3, L - 0.3, 6.32, 6.44, 0.02, 0.16, skip=(), **steel)
    for s in np.arange(1.7, L - 1.4, 0.92):
        rear.box(f, s - 0.05, s + 0.05, 3.3, 4.6, 0.02, 0.12, skip=("+y", "-y"), color=CREAM, mat=PAINT)
    rear.box(f, 1.6, L - 1.5, 4.46, 4.58, 0.02, 0.12, skip=(), color=CREAM, mat=PAINT)
    flood = Sign("silky_floods", HOUSE, "night", reach=0)
    for s in (7.1, 13.3):
        p = fr.world(s, 9.55, -T - 0.42)
        fr.beam(f, (s, 9.7, -T), (s, 9.62, -T - 0.4), 0.04, 0.04, color=BLACK, mat=METAL)
        flood.tube([p], "led", 0.07)
        flood.lamp(p, 3000, "led", -0.5 * fr.face - np.array([0.0, 0.85, 0.0]))
    flood.floor = Y
    yd.lights.append(flood)


def porch(yd):
    """Lean-to along the wall of the house: tables below cream boards, a lantern on every post."""
    bl = yd.bl
    side = Front(bl, [718.92, -608.09], [699.97, -638.41], Y)
    b, f = bl.m, bl.f
    t0, t1, wide = 7.25, 19.6, 4.55
    plate(b, [side.at(t0, 4.78, 0.0), side.at(t1, 4.78, 0.0), side.at(t1, 3.6, wide), side.at(t0, 3.6, wide)], TIN, CREAM, n=8)
    run(side, b, t0, t1, 3.36, 3.58, wide - 0.05, wide + 0.02, color=CREAM, mat=PAINT)
    side.box(b, t0, t1, 3.2, 3.38, wide - 0.32, wide - 0.18, skip=(), color=DARK, mat=MATTE)
    glow = Sign("silky_porch", HOUSE, "night", reach=0)
    for t in np.linspace(t0 + 0.15, t1 - 0.15, 5):
        g = side.foot(t, wide - 0.25)
        side.box(b, t - 0.08, t + 0.08, g - 0.3, 3.24, wide - 0.33, wide - 0.17, skip=(), color=DARK, mat=MATTE)
        side.beam(f, (t, 2.7, wide - 0.25), (t, 3.28, wide - 0.85), 0.07, 0.07, color=DARK, mat=MATTE)
        lantern(side, t, 2.35, wide - 0.17, kcd=0.05)
        glow.tube([side.world(t, 2.47, wide)], "bulb", 0.042)
    # The way into the house and two windows
    kw = {"color": GREEN, "mat": PAINT}
    for x0, x1, y0, y1, open_ in ((4.4, 6.0, 0.05, 2.25, 1.0), (9.0, 10.7, 0.95, 2.35, 0.0), (12.0, 13.9, 0.05, 2.3, 1.0), (15.3, 17.0, 0.95, 2.35, 0.0)):
        hole = rect(x0, y0, x1, y1)
        side.sheet(b, rect(x0 - 0.12, max(y0 - 0.12, 0.0), x1 + 0.12, y1 + 0.14).difference(hole), 0.05, thick=0.05, **kw)
        side.box(f, (x0 + x1) / 2 - 0.03, (x0 + x1) / 2 + 0.03, y0, y1, 0.02, 0.06, skip=(), **kw)
        Rooms.add(side, x0, x1, y0, y1, 0.016, HOUSE, "bar", open_=open_)
    # Boards that close its south end
    side.box(b, t1 - 0.05, t1 + 0.05, -0.8, 2.4, 0.0, wide, skip=(), color=BOARDS, mat=WOOD)
    glow.floor = Y
    yd.lights.append(glow)


def fountain(yd, candles):
    """Cast-iron fountain of four bowls on a walled bed with a low iron fence."""
    f, bl = yd.bl.f, yd.bl
    c = yd.plan(*FOUNTAIN)
    y = Y + FOUNTAIN_Y
    iron = {"color": (92, 80, 64), "mat": PAINT}
    octagon = lambda r: shapely.Polygon([(c[0] + r * np.cos(a), c[1] + r * np.sin(a)) for a in np.radians(22.5 + 45 * np.arange(8))])
    bl.m.prism(octagon(1.78), y - 0.9, y - 0.1, color=(92, 66, 54), mat=BRICK)
    bl.m.prism(octagon(1.86), y - 0.1, y, bottom=True, color=(118, 110, 96), mat=STONE)
    bl.m.prism(octagon(0.9), y, y + 0.14, color=(120, 112, 98), mat=STONE)
    bl.m.prism(octagon(0.56), y + 0.14, y + 0.5, color=(112, 104, 90), mat=STONE)
    urn = [(0.36, 0.6), (0.36, 0.67), (0.2, 0.73), (0.18, 0.79), (0.31, 0.85), (0.43, 0.96), (0.45, 1.08), (0.42, 1.2), (0.49, 1.29), (0.52, 1.33), (0.45, 1.33), (0.38, 1.25), (0.13, 1.22), (0.11, 1.46), (0.18, 1.55), (0.11, 1.63)]
    bowls = [(0.14, 1.72), (0.34, 1.8), (0.42, 1.88), (0.36, 1.88), (0.1, 1.82), (0.08, 2.04), (0.12, 2.1), (0.29, 2.17), (0.36, 2.24), (0.31, 2.24), (0.08, 2.18), (0.07, 2.35), (0.22, 2.43), (0.28, 2.49), (0.23, 2.49), (0.06, 2.45), (0.05, 2.74), (0.12, 2.86), (0.15, 2.92), (0.06, 2.92), (0.06, 2.97), (0.0, 3.02)]
    k = 0.92
    bl.m.lathe([(r * k, 0.5 + (h - 0.6) * k) for r, h in urn + bowls], center=(c[0], y, -c[1]), sides=18, **iron)
    a = np.linspace(-0.6 * np.pi, 1.35 * np.pi, 15)
    for d in (-1, 1):  # the scrolls at both sides of the great bowl
        r = np.linspace(0.25, 0.07, 15)
        w = np.stack([0.62 + r * np.cos(a), 1.09 + 1.2 * r * np.sin(a)], 1)
        f.tube([np.array([c[0], y, -c[1]]) + yd.fr.right * d * u + [0, v, 0] for u, v in w], 0.04, sides=6, **iron)
    ring = np.asarray(octagon(1.62).exterior.coords) + bl.origin
    fence(f, bl, ring, np.full(len(ring), y), h=0.72, step=0.14, posts=1.24)
    for p in ring[:-1]:  # candle bulbs on the fence
        for h in (0.24, 0.78):
            candles.tube([(p[0], y + h, -p[1])], "bulb", 0.016)


def parasol(yd, s, o, color, open_=True, high=2.62):
    f, c = yd.bl.f, yd.at(s, yd.level(s, o), o)
    look = {"color": color, "mat": MATTE, "smooth": False, "sides": 8}
    if open_:
        f.lathe([(1.35, high - 0.5), (0.7, high - 0.2), (0.04, high + 0.04)], center=c, **look)
        f.lathe([(0.04, high), (0.7, high - 0.24), (1.33, high - 0.52)], center=c, **look)
    else:
        f.lathe([(0.0, 0.95), (0.17, 0.98), (0.14, 1.7), (0.1, 2.25), (0.03, high)], center=c, **look)
    f.lathe([(0.24, 0.0), (0.24, 0.07), (0.025, 0.09), (0.025, high + 0.02)], center=c, sides=8, color=BLACK, mat=METAL)


def tables(yd, candles):
    """Black iron tables with a candle on each: on the terrace where the aerial picture shows them, under the trees by lot."""
    f, fr = yd.bl.f, yd.fr
    rng = np.random.default_rng(12)
    done = [(22.6, -28.0), (26.0, -30.7), (28.0, -31.6), (28.3, -34.4), (23.5, -35.8), (25.8, -36.2), (20.0, -33.9), (18.7, -26.9), (21.0, -26.5)]
    kept = [goats.PEN.buffer(0.9), goats.DECK.buffer(1.6), goats.GRASS, STAGE.buffer(1.3), shapely.Polygon(HALL).buffer(1.6), TERRACE.buffer(0.9), shapely.Point(FOUNTAIN).buffer(2.75), shapely.box(12.6, -22, 15.4, -18.6)]
    kept += [SLAB.exterior.buffer(0.75)] + [shapely.Point(t).buffer(1.3) for t in TREES] + [shapely.Point(s, o).buffer(1.0) for s, o, *_ in (*goats.PALMS, *LAMPS)]
    kept = shapely.union_all(kept)
    for _ in range(900):
        s, o = rng.uniform(4.0, 24.0), -rng.uniform(5.3, 20.4)
        # Clear of the house and of the way along the bar
        if s < 1.2 + 0.2457 * -o + 1.3 or (s < 6.6 and o > -7.8) or kept.contains(shapely.Point(s, o)) or any(np.hypot(s - x, o - z) < 2.35 for x, z in done):
            continue
        done.append((s, o))
        if len(done) >= 32:
            break
    for s, o in done:
        h = yd.level(s, o)
        table(f, fr, s, o, (34, 34, 36), seat=(30, 31, 33), y=h, slats=True)
        candles.tube([fr.world(s + 0.08, h + 0.82, o)], "bulb", 0.012)
    parasol(yd, 13.3, -16.2, (172, 40, 44))
    parasol(yd, 14.4, -12.6, (30, 34, 46))
    for s, o, c in ((24.0, -20.4, (206, 204, 196)), (24.25, -16.0, (206, 204, 196)), (23.9, -18.6, (34, 34, 38)), (26.6, -28.6, (206, 204, 196))):
        parasol(yd, s, o, c, open_=False)


def stage(yd):
    """An open tent of black steel where the bands play, its cloth white above and dark below."""
    b, f = yd.bl.m, yd.bl.f
    s0, o0, s1, o1 = STAGE.bounds
    black, y0, y1 = {"color": (26, 27, 29), "mat": PAINT}, 2.6, 3.15  # its cloth falls to the back
    corners = [(s0, y1, o1), (s1, y1, o1), (s1, y0, o0), (s0, y0, o0)]
    plate(b, [yd.at(*q) for q in corners], (176, 176, 170), (30, 30, 34), mat=MATTE, thick=0.05)
    g = yd.ground(18, -21.7)
    floor_ = shapely.Polygon([yd.plan(s, o) for s, o in ((s0 + 0.1, o0 + 0.1), (s1 - 0.1, o0 + 0.1), (s1 - 0.1, o1 - 0.9), (s0 + 0.1, o1 - 0.9))])
    b.prism(floor_, Y + g - 0.4, Y + 0.44, color=(48, 44, 42), mat=WOOD)
    FLOORS.append((affinity.translate(floor_, *yd.bl.origin), lambda e, n: Y + 0.44))
    for s in (s0 + 0.08, (s0 + s1) / 2, s1 - 0.08):
        for o, h in ((o1 - 0.08, y1), (o0 + 0.08, y0)):
            b.beam(yd.at(s, yd.level(s, o) - 0.4, o), yd.at(s, h - 0.04, o), 0.09, 0.09, **black)
    front = yd.wall((s0, o1 - 0.05), (s1, o1 - 0.05))
    for h in (y1 - 0.1, y1 - 0.42):
        front.box(b, 0, front.length, h - 0.03, h + 0.03, -0.03, 0.03, skip=(), **black)
    for k in range(9):
        s = front.length * k / 9
        front.beam(f, (s, y1 - 0.42 if k % 2 else y1 - 0.1, 0), (s + front.length / 9, y1 - 0.1 if k % 2 else y1 - 0.42, 0), 0.025, 0.025, **black)
    back = yd.wall((s0 + 0.1, o0 + 0.14), (s1 - 0.1, o0 + 0.14))
    cloth = (84, 76, 92)
    back.sheet(b, rect(0, 0.4, back.length, y0 - 0.05), 0.0, both=True, thick=0.03, color=cloth, mat=MATTE)
    LIT.append((back, [], cloth, False, 0.4, y0 - 0.05))
    SCREENS.append((shapely.LineString([back.world(s, 0, -0.03)[[0, 2]] * [1, -1] for s in (0, back.length)]), Y + y0 + 0.1))
    # Amplifiers, loudspeakers on stands, drums
    for s, o, w, h in ((16.9, -23.1, 0.66, 0.6), (18.9, -23.2, 0.7, 0.55), (19.3, -22.9, 0.5, 0.9)):
        yd.fr.box(f, s - w / 2, s + w / 2, 0.44, 0.44 + h, o - 0.17, o + 0.17, skip=(), color=(30, 30, 32), mat=PAINT)
        yd.fr.box(f, s - w / 2 + 0.05, s + w / 2 - 0.05, 0.49, 0.4 + h, o + 0.17, o + 0.18, skip=(), color=(62, 60, 58), mat=MATTE)
    for s in (16.35, 19.5):
        o = -20.6
        f.beam(yd.at(s, 0.44, o), yd.at(s, 1.75, o), 0.04, 0.04, **black)
        yd.fr.box(f, s - 0.19, s + 0.19, 1.75, 2.4, o - 0.17, o + 0.17, skip=(), color=(28, 28, 30), mat=PAINT)
    red, chrome = {"color": (112, 26, 30), "mat": PAINT}, {"color": (150, 150, 148), "mat": METAL}
    c = yd.at(17.95, 0.44 + 0.28, -22.75)
    f.tube([c - yd.fr.face * 0.2, c + yd.fr.face * 0.2], 0.28, sides=16, color=(112, 26, 30), mat=PAINT)
    for s, o, h, r, d in ((17.72, -22.6, 0.68, 0.15, 0.2), (18.16, -22.6, 0.68, 0.16, 0.2), (18.5, -22.95, 0.3, 0.2, 0.38), (17.42, -22.85, 0.52, 0.17, 0.14)):
        f.lathe([(r, 0.0), (r, d), (0.0, d + 0.004)], center=yd.at(s, 0.44 + h, o), sides=12, **red)
        f.lathe([(r + 0.012, d - 0.02), (r + 0.012, d + 0.008)], center=yd.at(s, 0.44 + h, o), sides=12, **chrome)
    for s, o, h in ((17.3, -22.4, 0.92), (18.62, -22.45, 0.98)):
        f.lathe([(0.21, 0.0), (0.03, 0.03), (0.0, 0.03)], center=yd.at(s, 0.44 + h, o), sides=14, color=(176, 142, 66), mat=METAL)
        f.lathe([(0.0, 0.0), (0.21, -0.002)], center=yd.at(s, 0.44 + h, o), sides=14, color=(140, 112, 54), mat=METAL)
        f.beam(yd.at(s, 0.44, o), yd.at(s, 0.44 + h, o), 0.02, 0.02, **chrome)
    for s in (17.0, 18.0, 19.0):
        f.beam(yd.at(s, 0.44, -20.9), yd.at(s, 1.95, -20.9), 0.018, 0.018, **black)
    glow = Sign("silky_stage", HOUSE, "dusk", reach=3.2)
    for k, (s, gas_) in enumerate(((16.2, "magenta"), (17.1, "violet"), (18.0, "aqua"), (18.9, "lilac"), (19.65, "ruby"))):
        q = yd.world(s, y1 - 0.5, o1 - 0.12)
        f.tube([yd.at(s, y1 - 0.48, o1 - 0.1), yd.at(s, y1 - 0.42, o1 + 0.12)], 0.075, sides=8, **black)
        glow.tube([q - yd.fr.face * 0.02], gas_, 0.042, BREATHE, k * 3)
        glow.lamp(q, 1500, gas_, -yd.fr.face)
    glow.floor = Y + 0.44


def hall(yd):
    """The gabled hall at the south-east: a white porch on four columns, clear curtains with warm lamps behind them."""
    b, f = yd.bl.m, yd.bl.f
    ne, nw, sw, se = HALL
    eave, top, deep = 3.3, 4.75, 1.5
    white, siding = {"color": (206, 203, 192), "mat": PAINT}, {"color": (176, 172, 160), "mat": MATTE}
    mid = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    n, s = mid(ne, nw), mid(se, sw)
    for e0, e1, tone in ((ne, se, (120, 130, 136)), (nw, sw, (104, 116, 124))):
        plate(b, [yd.at(*(e0[0], eave, e0[1])), yd.at(n[0], top, n[1]), yd.at(s[0], top, s[1]), yd.at(e1[0], eave, e1[1])], tone, BOARDS)
    front = yd.wall((ne[0] + 0.15, ne[1] - 0.1), (nw[0] - 0.15, nw[1] - 0.1))
    L, m = front.length, front.length / 2
    slope = lambda x: eave - 0.06 + (top - eave) * (1 - abs(x - m) / (m + 0.15))
    front.sheet(b, shapely.Polygon([(0, eave - 0.02), (L, eave - 0.02), (L, slope(L)), (m, slope(m)), (0, slope(0))]), 0.0, both=True, thick=0.08, **white)
    for k in range(1, 7):  # its boards
        y = eave + 0.19 * k
        half = (m + 0.1) * (1 - (y - eave) / (top - eave))
        front.box(f, m - half, m + half, y - 0.012, y, 0.0, 0.016, skip=("+y",), color=(146, 143, 134), mat=PAINT)
    front.box(b, 0, L, 3.0, 3.3, -0.12, 0.05, skip=(), **white)
    for x in (0.12, 1.95, 4.85, L - 0.12):
        g = front.foot(x, 0) + LIFT
        front.box(b, x - 0.11, x + 0.11, -0.7, 3.02, -0.15, 0.07, skip=(), **white)
        front.box(f, x - 0.16, x + 0.16, g, g + 0.2, -0.2, 0.12, skip=(), **white)
        front.box(f, x - 0.15, x + 0.15, 2.88, 3.0, -0.19, 0.11, skip=(), **white)
    lantern(front, m, 3.72, 0.0, kcd=0.05)
    # The room begins a step behind the columns
    wall_ = front.part(0.0, L, -deep)
    wall_.sheet(b, rect(0, -0.8, L, 3.05), 0.0, color=(58, 52, 46), mat=WOOD)
    g = front.foot(m, -deep) + LIFT
    for x0, x1 in ((0.25, 1.85), (2.1, 4.7), (4.98, L - 0.25)):
        Rooms.add(wall_, x0, x1, g + 0.05, 2.75, 0.02, HOUSE, "bar", open_=0.0)
        for x in (x0, x1):
            wall_.box(f, x - 0.05, x + 0.05, g, 2.85, 0.0, 0.07, skip=(), **white)
    for p, q in ((nw, sw), (sw, se), (se, ne)):
        c = np.array(mid(n, s))
        into = lambda q: tuple(np.array(q) + 0.25 * np.sign(c - q))
        w = yd.wall(into(p), into(q))
        gable = (p, q) == (sw, se)
        shape = shapely.Polygon([(0, -1.0), (w.length, -1.0), (w.length, 3.26), (w.length / 2, 4.66), (0, 3.26)]) if gable else rect(0, -1.0, w.length, 3.3)
        w.sheet(b, shape, 0.0, **siding)
        for k in range(1, 15):
            w.box(f, 0, w.length, 0.22 * k - 0.014, 0.22 * k, 0.0, 0.014, skip=("+y",), color=(140, 136, 126), mat=PAINT)
    # An arch of lamps where one comes in from the tables
    glow = Sign("silky_arch", HOUSE, "night", lift=0.4, reach=0)
    a = yd.wall((13.1, -20.3), (14.8, -20.4))
    base, r, c = yd.level(14, -20.3), a.length / 2, a.length / 2
    for d in (0.0, 0.24):
        line = [(c - r + d, base - 0.1), (c - r + d, 2.75)] + [(c - (r - d) * np.cos(t), 2.75 + (r - d) * 1.05 * np.sin(t)) for t in np.linspace(0.2, np.pi - 0.2, 11)] + [(c + r - d, 2.75), (c + r - d, base - 0.1)]
        f.tube([a.at(x, y, 0) for x, y in line], 0.02, sides=5, caps=False, color=(40, 42, 40), mat=METAL)
    path = shapely.LineString([(c - r + 0.12, base + 0.5), (c - r + 0.12, 2.75)] + [(c - (r - 0.12) * np.cos(t), 2.75 + (r - 0.12) * 1.05 * np.sin(t)) for t in np.linspace(0.1, np.pi - 0.1, 15)] + [(c + r - 0.12, 2.75), (c + r - 0.12, base + 0.5)])
    m = int(path.length / 0.17)
    for k in range(m):
        q = path.interpolate((k + 0.5) / m, normalized=True)
        glow.tube([a.world(q.x, q.y, 0.04)], "bulb" if 0.3 < k / m < 0.7 else "pink", 0.017)
    glow.floor = Y
    yd.lights.append(glow)
    # A blue tarpaulin over the store behind the hall
    corners = ((12.3, 2.15, -36.6), (17.4, 2.1, -35.1), (16.6, 2.2, -33.7), (11.3, 2.2, -35.0))
    plate(b, [yd.at(*q) for q in corners], (38, 92, 150), (30, 62, 100), mat=PAINT, thick=0.02)
    for s, h, o in corners:
        f.beam(yd.at(s, yd.ground(s, o) - 0.2, o), yd.at(s, h, o), 0.06, 0.06, color=(96, 98, 96), mat=METAL)


LAMPS = ((21.45, -13.1, 3.35, 1700), (16.6, -16.6, 2.6, 700), (19.3, -28.2, 2.3, 700), (28.9, -30.1, 2.3, 700), (23.6, -23.2, 2.3, 700))  # s, o, how high the lantern hangs, its lumens


def posts(yd):
    """Cast-iron lamp posts: a tall one at the end of the kerb and small ones round the tables."""
    f = yd.bl.f
    glow = Sign("silky_lamps", HOUSE, "night", reach=0)
    iron = {"color": (32, 33, 33), "mat": PAINT}
    for s, o, h, lumens in LAMPS:
        k = 1.5 if lumens > 1000 else 1.0
        c = yd.at(s, yd.level(s, o), o)
        f.lathe([(0.17 * k, 0.0), (0.17 * k, 0.12), (0.12 * k, 0.18), (0.1 * k, 0.62), (0.12 * k, 0.68), (0.06 * k, 0.78), (0.045 * k, h * 0.6), (0.06 * k, h * 0.61), (0.04 * k, h * 0.64), (0.035 * k, h - 0.12), (0.08 * k, h - 0.04), (0.05 * k, h)], center=c, sides=10, **iron)
        w0, w1, tall = 0.1 * k, 0.16 * k, 0.4 * k
        top = c + [0, h, 0]
        f.lathe([(w1 * 1.5, tall), (w1 * 0.8, tall + 0.1 * k), (0.03, tall + 0.2 * k), (0.03, tall + 0.27 * k), (0.0, tall + 0.3 * k)], center=top, sides=4, smooth=False, **iron)
        f.lathe([(w0 * 1.414 * 0.94, 0.02), (w1 * 1.414 * 0.94, tall)], center=top, sides=4, smooth=False, color=(255, 222, 170), mat=LAMP, light=0.3, prog=WITH_LAMPS)
        for i in range(4):
            a = np.pi / 2 * i
            u = np.array([np.cos(a), 0, np.sin(a)])
            f.beam(top + u * w0 * 1.414, top + u * w1 * 1.414 + [0, tall, 0], 0.016 * k, 0.016 * k, **iron)
        glow.lamp(yd.scene(top + [0, tall * 0.5, 0]), lumens)
    glow.floor = Y
    yd.lights.append(glow)


def fences(yd):
    """Iron bars round the terrace and before the hall, with a string of small lamps along these."""
    f, bl = yd.bl.f, yd.bl
    P = lambda s, o: yd.plan(s, o) + bl.origin
    fence(f, bl, [P(29.45, -29.6), P(29.45, -37.25), P(24.0, -37.25), P(18.85, -37.25)], np.full(4, Y + TERRACE_Y), h=1.55, posts=2.4)
    pts = [(8.2, -19.9), (10.4, -20.0), (12.9, -20.2)]
    fence(f, bl, [P(*q) for q in pts], [Y + yd.level(*q) for q in pts], h=1.1, posts=2.0)
    glow = Sign("silky_string", HOUSE, "dusk")
    for (s0, o0), (s1, o1) in zip(pts, pts[1:]):
        for k in range(8):
            u = (k + 0.5) / 8
            s, o = s0 + (s1 - s0) * u, o0 + (o1 - o0) * u
            glow.tube([yd.world(s, yd.level(s, o) + 1.12 - 0.1 * np.sin(np.pi * ((4 * u) % 1)), o + 0.03)], "mint" if k % 4 == 2 else "bulb", 0.016)
    glow.floor = Y


def shone(yd, before):
    """Gives what was built since `before` the light of the lamps that hang here, as far as the light map does not hold it.

    These lamps burn all night, as this light does: it goes on and off with the street lamps. Roofs keep the floodlights
    off and houses hide the floor behind them, other shadows are left out."""
    roofs = [(shapely.Polygon([(2.0, -T), (18.1, -T), (18.1, -3.95), (5.9, -3.95), (5.9, -6.8), (2.2, -6.8)]), 2.5), (shapely.box(22.5, -5.15, WALL, 0.0), 4.1), (STAGE, 2.5), (shapely.Polygon(HALL), 3.15)]
    side = Front(yd.bl, [718.92, -608.09], [699.97, -638.41], Y)
    lean = [side.plan(t, o) + yd.bl.origin for t, o in ((7.25, 0), (19.6, 0), (19.6, 4.55), (7.25, 4.55))]
    roofs.append((shapely.Polygon(yd.so(lean)), 3.3))
    source = [(np.concatenate([np.atleast_2d(q[0]) for q in pieces(s)])[:, 1].max() - Y > 4.0, s) for s in yd.lights]
    n = 0
    for b, start in zip((yd.bl.m, yd.bl.f), before):
        P, N = np.concatenate([p[:, :3] for p in b.p[start:]]), np.concatenate(b.n[start:])
        C = np.concatenate(b.c[start:])
        q = yd.so(np.stack([P[:, 0], -P[:, 2]], 1) + yd.bl.origin)
        under = np.zeros(len(P), bool)
        for area, h in roofs:
            under |= shapely.contains_xy(area, q[:, 0], q[:, 1]) & (P[:, 1] - Y < h)
        floor = (N[:, 1] > 0.9) & (P[:, 1] - Y < 0.6)
        spots, E = yd.scene(P), np.zeros(len(P))
        for high, s in source:
            src = pieces(s)
            e = light_at(spots, N, src)
            e[floor] = 0
            lamps = np.array([q[0] for q in src])
            for k in clusters(lamps):
                seen = ~behind(lamps[k].mean(0), spots[floor, 0], -spots[floor, 2])
                e[floor] += light_at(spots[floor], N[floor], [src[i] for i in k]) * seen[:, None]
            e = e @ (0.2126, 0.7152, 0.0722) * s.lift
            E += e * ~under if high else e
        albedo = linear(C[:, :3]) @ (0.2126, 0.7152, 0.0722)
        L = np.minimum(E, 120.0) / 1000 / np.pi * albedo * np.where(floor, 1 - REST / 2, 1 - REST)
        k = 0
        for i in range(start, len(b.g)):
            g = b.g[i]
            here = L[k : k + len(g)]
            if g[:, 0].max() == 0 and here.max() > 2e-6:  # nothing that glows by itself
                g[:, 0] = [coded(v) for v in here]
                g[:, 1] = 10  # walls and ceilings in the light of warm lamps, see solid.frag.glsl
                n += len(g)
            k += len(g)
    print(f"  lamps of the yard shine on {n} vertices")


def build(bl):
    bl.ground(Y)
    yd = Yard(bl)
    goats.painted_wall(yd)
    before = len(bl.m.p), len(bl.f.p)
    candles = Sign("silky_candles", HOUSE, "dusk")
    parts = (paving, bar, porch, lambda y: fountain(y, candles), stage, hall, posts, fences, goats.build, lambda y: tables(y, candles))
    for part in parts:
        t = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        part(yd)
        u = [sum(len(i) for i in b.i) for b in (bl.m, bl.f)]
        print(f"  {part.__name__:<14} {u[0] - t[0]:>7} main {u[1] - t[1]:>7} fine")
    candles.floor = Y
    shone(yd, before)
    P = lambda s, o: [float(v) for v in yd.plan(s, o) + bl.origin]
    bl.place("silky_yard", "Silky O'Sullivan's yard", "Open-air bar behind the front that lost its house: a cast-iron fountain, two old trees, a stage and live goats.", ring=[P(2.2, -1.2), P(24.0, -1.2), P(24.0, -19.0), P(5.9, -19.0)], top=3.4, base=Y)
