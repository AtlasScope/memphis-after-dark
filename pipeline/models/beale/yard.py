"""Silky O'Sullivan's yard behind the standing front of the Gallina Building.

Roofs, sheds and their slopes come from the raw points of the 2017 survey, which saw them between the branches; the bar with
its paper lanterns, the fountain and the black iron tables from a photograph that the house published. Coordinates are those
of the Gallina front: s runs west from its east end, out is negative behind it.
"""
import numpy as np
import shapely

from kit import *
from kit import BLACK
from mesh_format import CORRUGATED, MATTE, METAL, PAINT, STONE, WOOD
from neon import Sign
from south import lantern, table

Y, T = 17.95, 0.95  # the pavement, and how thick the front is
TIN, BOARDS, DARK, CREAM, GREEN = (128, 136, 136), (96, 82, 62), (46, 50, 46), (206, 194, 164), (62, 92, 78)
HOUSE = "silky-osullivans"
TREES = ((8.9, -6.1), (17.6, -5.7))  # where src/world/Trees.ts has the two old ones


def plate(b, q, color, under, mat=CORRUGATED, thick=0.07):
    """A thin sloping roof on four corners: sheet metal above, boards below."""
    q = np.asarray(q, float)
    if np.cross(q[1] - q[0], q[2] - q[0])[1] < 0:
        q = q[::-1]
    low, face = q - [0, thick, 0], [(0, 1, 2, 3)]
    b.flat(q, face, color=color, mat=mat)
    b.flat(low[::-1], face, color=under, mat=WOOD, ao=0.7)
    for i in range(4):
        j = (i + 1) % 4
        b.flat([low[i], low[j], q[j], q[i]], face, color=under, mat=WOOD)


def bar(bl, fr):
    """The long bar under a lean-to on the back of the front."""
    b, f = bl.m, bl.f
    P = lambda s, o: fr.plan(s, o) + bl.origin
    s0, s1, eave = 5.9, 17.9, -3.95
    plate(b, [fr.at(2.0, 3.34, -T), fr.at(18.1, 3.34, -T), fr.at(18.1, 2.64, eave), fr.at(2.0, 2.64, eave)], TIN, BOARDS)
    # It turns the corner along the wall of the house
    plate(b, [fr.at(2.2, 3.3, eave), fr.at(5.9, 2.64, eave), fr.at(5.9, 2.64, -6.8), fr.at(2.95, 3.3, -6.8)], TIN, BOARDS)
    wood = {"color": DARK, "mat": WOOD}
    fr.box(b, 5.9, 18.1, 2.5, 2.68, eave - 0.04, eave + 0.02, skip=(), color=BOARDS, mat=WOOD)
    for s in np.linspace(6.0, 18.0, 6):
        fr.box(b if s in (6.0, 18.0) else f, s - 0.06, s + 0.06, -0.4, 2.55, eave, eave + 0.12, skip=(), **wood)
    fr.box(f, 5.78, 5.9, -0.4, 2.6, -6.75, -6.63, skip=(), **wood)
    for s in (s0, s1):  # its ends, and boards before the store beside it
        fr.box(b, s - 0.05, s + 0.05, -0.4, 2.75, -3.4, -T, skip=(), **wood)
    fr.box(b, 2.0, s0, -0.4, 2.62, -3.5, -3.42, skip=(), **wood)
    fr.box(b, s0, s1, -0.4, 1.06, -3.55, -3.45, skip=(), color=(38, 56, 48), mat=PAINT)
    fr.box(b, s0 - 0.05, s1 + 0.05, 1.06, 1.12, -3.85, -3.1, skip=(), color=(104, 72, 46), mat=WOOD)
    inside = Front(bl, P(s1 - 0.05, -2.95), P(s0 + 0.05, -2.95), Y)
    Rooms.add(inside, 0.0, inside.length, 0.9, 2.62, 0.0, HOUSE, "bar", open_=1.0)
    for k, s in enumerate(np.linspace(6.8, 17.0, 9)):  # stools
        c = fr.at(s, 0.0, -4.35 - 0.12 * (k % 3))
        g = fr.foot(s, -4.4)
        f.lathe([(0.2, g), (0.17, g + 0.03), (0.025, g + 0.06), (0.025, 0.72), (0.17, 0.74), (0.17, 0.79), (0.0, 0.79)], center=c, sides=8, color=BLACK, mat=METAL)
    slate = Front(bl, P(17.55, -3.6), P(16.35, -3.6), Y)
    slate.box(f, 0.0, 1.2, 1.28, 2.2, 0.0, 0.03, skip=(), color=(22, 26, 28), mat=MATTE)
    for k, (words, cap) in enumerate((("WELCOME TO", 0.075), ("SILKY O'SULLIVAN'S", 0.085), ("BEALE STREET", 0.075))):
        slate.text(f, 0.6, 1.98 - 0.2 * k, words, cap, "league-gothic", out=0.03, depth=0.0, color=(96, 190, 186), mat=PAINT)
    # Paper lanterns along the eave, yellow with a white one here and there
    globes = Sign("silky_globes", HOUSE, "dusk", lift=0.3)
    for k, s in enumerate(np.arange(6.7, 17.8, 1.08)):
        globes.tube([fr.world(s, 2.3, eave + 0.16)], "ice" if k % 4 == 3 else "gold" if k % 2 else "bulb", 0.13)
        fr.rod(f, [(s, 2.42, eave + 0.16), (s, 2.56, eave + 0.16)], 0.004, sides=3, color=BLACK, mat=PAINT)
    globes.floor = Y
    # White timber and dark steel between the lean-to and the windows without glass
    rear = Front(bl, P(fr.length, -T), P(0.0, -T), Y)
    L = rear.length
    steel = {"color": (44, 58, 54), "mat": PAINT}
    rear.box(b, 0.3, L - 0.3, 4.6, 4.88, 0.0, 0.2, skip=(), **steel)
    rear.box(f, 0.3, L - 0.3, 6.32, 6.44, 0.02, 0.16, skip=(), **steel)
    for s in np.arange(1.7, L - 1.4, 0.92):
        rear.box(f, s - 0.05, s + 0.05, 3.3, 4.6, 0.02, 0.12, skip=("+y", "-y"), color=CREAM, mat=PAINT)
    rear.box(f, 1.6, L - 1.5, 4.46, 4.58, 0.02, 0.12, skip=(), color=CREAM, mat=PAINT)
    flood = Sign("silky_floods", HOUSE, "dusk")
    for s in (7.1, 13.3):
        p = fr.world(s, 9.55, -T - 0.42)
        fr.beam(f, (s, 9.7, -T), (s, 9.62, -T - 0.4), 0.04, 0.04, color=BLACK, mat=METAL)
        flood.tube([p], "led", 0.07)
        flood.lamp(p, 3000, "led", -0.5 * fr.face - np.array([0.0, 0.85, 0.0]))
    flood.floor = Y


def porch(bl, side):
    """Lean-to along the wall of the house: tables below cream boards, a lantern on every post."""
    b, f = bl.m, bl.f
    t0, t1, wide = 7.25, 19.6, 4.55
    plate(b, [side.at(t0, 4.78, 0.0), side.at(t1, 4.78, 0.0), side.at(t1, 3.6, wide), side.at(t0, 3.6, wide)], TIN, CREAM)
    side.box(b, t0, t1, 3.36, 3.58, wide - 0.05, wide + 0.02, skip=(), color=CREAM, mat=PAINT)
    side.box(b, t0, t1, 3.2, 3.38, wide - 0.32, wide - 0.18, skip=(), color=DARK, mat=WOOD)
    glow = Sign("silky_porch", HOUSE, "dusk")
    for t in np.linspace(t0 + 0.15, t1 - 0.15, 5):
        g = side.foot(t, wide - 0.25)
        side.box(b, t - 0.08, t + 0.08, g - 0.3, 3.24, wide - 0.33, wide - 0.17, skip=(), color=DARK, mat=WOOD)
        side.beam(f, (t, 2.7, wide - 0.25), (t, 3.28, wide - 0.85), 0.07, 0.07, color=DARK, mat=WOOD)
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


def fountain(bl, fr, s, o, candles):
    """Cast-iron fountain of four bowls in a low iron fence."""
    f = bl.f
    c = fr.plan(s, o)
    y = float(bl.floor(*(c + bl.origin)))
    iron = {"color": (70, 62, 52), "mat": METAL}
    octagon = lambda r: shapely.Polygon([(c[0] + r * np.cos(a), c[1] + r * np.sin(a)) for a in np.radians(22.5 + 45 * np.arange(8))])
    bl.m.prism(octagon(0.9), y - 0.5, y + 0.2, color=(150, 142, 126), mat=STONE)
    bl.m.prism(octagon(0.56), y + 0.2, y + 0.6, color=(140, 132, 118), mat=STONE)
    urn = [(0.36, 0.6), (0.36, 0.67), (0.2, 0.73), (0.18, 0.79), (0.31, 0.85), (0.43, 0.96), (0.45, 1.08), (0.42, 1.2), (0.49, 1.29), (0.52, 1.33), (0.45, 1.33), (0.38, 1.25), (0.13, 1.22), (0.11, 1.46), (0.18, 1.55), (0.11, 1.63)]
    bowls = [(0.14, 1.72), (0.34, 1.8), (0.42, 1.88), (0.36, 1.88), (0.1, 1.82), (0.08, 2.04), (0.12, 2.1), (0.29, 2.17), (0.36, 2.24), (0.31, 2.24), (0.08, 2.18), (0.07, 2.35), (0.22, 2.43), (0.28, 2.49), (0.23, 2.49), (0.06, 2.45), (0.05, 2.74), (0.12, 2.86), (0.15, 2.92), (0.06, 2.92), (0.06, 2.97), (0.0, 3.02)]
    bl.m.lathe(urn + bowls, center=(c[0], y, -c[1]), sides=18, **iron)
    a = np.linspace(-0.6 * np.pi, 1.35 * np.pi, 15)
    for d in (-1, 1):  # the scrolls at both sides of the great bowl
        r = np.linspace(0.25, 0.07, 15)
        w = np.stack([0.62 + r * np.cos(a), 1.2 + 1.2 * r * np.sin(a)], 1)
        f.tube([np.array([c[0], y, -c[1]]) + fr.right * d * u + [0, v, 0] for u, v in w], 0.04, sides=6, color=iron["color"], mat=METAL)
    ring = np.asarray(octagon(1.4).exterior.coords) + bl.origin
    ys = [float(bl.floor(*p)) for p in ring]
    fence(f, bl, ring, ys, h=0.72, step=0.14, posts=1.1)
    for p, g in zip(ring[:-1], ys):  # candle bulbs on the fence
        for k in (0.24, 0.78):
            candles.tube([(p[0], g + k, -p[1])], "bulb", 0.016)


def tables(bl, fr, spot, candles):
    """Black iron tables with a candle on each, wherever nothing else stands."""
    rng = np.random.default_rng(12)
    done, sheds = [], shapely.union_all([shapely.Polygon([(8.0, -21.4), (16.4, -21.0), (18.0, -32.0), (9.0, -32.0)]), shapely.box(15.2, -25.0, 21.0, -18.4)])
    for _ in range(400):
        s, o = rng.uniform(4.0, 19.0), -rng.uniform(5.3, 20.4)
        if s < 1.2 + 0.2457 * -o + 1.3 or sheds.contains(shapely.Point(s, o)) or (s < 6.6 and o > -7.8) or abs(o + 18.9) < 0.9 and s < 11:
            continue
        if np.hypot(s - spot[0], o - spot[1]) < 2.7 or any(np.hypot(s - x, o - z) < 1.3 for x, z in TREES) or any(np.hypot(s - x, o - z) < 2.35 for x, z in done):
            continue
        done.append((s, o))
        table(bl.f, fr, s, o, (34, 34, 36), seat=(30, 31, 33), slats=True)
        candles.tube([fr.world(s + 0.08, fr.foot(s, o) + 0.82, o)], "bulb", 0.012)
        if len(done) >= 19:
            break
    c = fr.at(13.3, fr.foot(13.3, -16.2), -16.2)  # the one parasol of the aerial picture
    red = {"color": (172, 40, 44), "mat": MATTE, "smooth": False, "sides": 8}
    bl.f.lathe([(1.35, 2.12), (0.7, 2.42), (0.04, 2.66)], center=c, **red)
    bl.f.lathe([(0.04, 2.62), (0.7, 2.38), (1.33, 2.1)], center=c, **red)
    bl.f.lathe([(0.24, 0.0), (0.24, 0.07), (0.025, 0.09), (0.025, 2.64)], center=c, sides=8, color=BLACK, mat=METAL)


def sheds(bl, fr):
    """Gabled shed at the south end and the low one beside it."""
    b, f = bl.m, bl.f
    wood = {"color": (92, 70, 54), "mat": WOOD}
    ne, nw, sw, se = (8.55, -22.3), (15.75, -21.9), (17.1, -30.5), (9.95, -31.2)
    at = lambda q, y: fr.at(q[0], y, q[1])
    mid = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    n, s = mid(ne, nw), mid(se, sw)
    plate(b, [at(ne, 3.3), at(n, 4.75), at(s, 4.75), at(se, 3.3)], (132, 142, 148), BOARDS)
    plate(b, [at(nw, 3.3), at(n, 4.75), at(s, 4.75), at(sw, 3.3)], (132, 142, 148), BOARDS)
    into = lambda q, d=0.3: tuple(np.array(q) + d * np.sign(np.array(mid(n, s)) - q))
    P = lambda q: fr.plan(*q) + bl.origin
    for p, q in ((nw, ne), (ne, se), (se, sw), (sw, nw)):
        w = Front(bl, P(into(p)), P(into(q)), Y)
        gable = (p, q) in ((nw, ne), (se, sw))
        shape = shapely.Polygon([(0, -1.2), (w.length, -1.2), (w.length, 3.26), (w.length / 2, 4.6), (0, 3.26)]) if gable else rect(0, -1.2, w.length, 3.3)
        w.sheet(b, shape, 0.0, **wood)
        if (p, q) == (nw, ne):
            m = w.length / 2
            for d in (-0.72, 0.72):
                w.box(f, m + d - 0.7, m + d + 0.7, -0.2, 2.2, 0.0, 0.05, skip=(), color=GREEN, mat=PAINT)
            glow = Sign("silky_shed", HOUSE, "dusk")
            lantern(w, m, 2.5, 0.0, kcd=0.05)
            glow.tube([w.world(m, 2.62, 0.18)], "bulb", 0.04)
            glow.floor = Y
    low = [(15.95, -19.3), (19.9, -19.3), (19.9, -24.1), (15.95, -24.1)]
    plate(b, [at(low[0], 3.15), at(low[1], 3.15), at(low[2], 2.6), at(low[3], 2.6)], (150, 158, 160), BOARDS)
    for i in range(4):
        p, q = low[(i + 1) % 4], low[i]
        w = Front(bl, P(into2(p, low)), P(into2(q, low)), Y)
        h = [3.1 if k[1] > -20 else 2.55 for k in (p, q)]
        w.sheet(b, shapely.Polygon([(0, -1.0), (w.length, -1.0), (w.length, h[1]), (0, h[0])]), 0.0, **wood)


def into2(q, ring, d=0.2):
    m = np.mean(ring, 0)
    return tuple(np.array(q) + d * np.sign(m - q))


def build(bl):
    bl.ground(Y)
    fr = Front(bl, [720.2, -608.1], [701.5, -601.95], Y)
    side = Front(bl, [718.92, -608.09], [699.97, -638.41], Y)
    candles = Sign("silky_candles", HOUSE, "dusk")
    spot = (10.4, -7.5)  # before the eastern tree, as in the photograph
    bar(bl, fr)
    porch(bl, side)
    fountain(bl, fr, *spot, candles)
    tables(bl, fr, spot, candles)
    sheds(bl, fr)
    candles.floor = Y
    P = lambda s, o: [float(v) for v in fr.plan(s, o) + bl.origin]
    bl.place("silky_yard", "Silky O'Sullivan's yard", "Open-air bar behind the front that lost its house, with a cast-iron fountain and two old trees among the tables.", ring=[P(2.2, -1.2), P(19.5, -1.2), P(19.5, -19.0), P(5.9, -19.0)], top=3.4, base=Y)
