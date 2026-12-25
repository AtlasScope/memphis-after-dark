"""Barry Towers, 255 North Lauderdale Street: fourteen floors of flats run by the Memphis Housing Authority.

Outline, with a bay standing out every 7.3 m, and heights from the lidar. The leaning aerial of June 2025 shows the east
front: white shafts and pale brick ones by turns, each with one window to a floor, and in the middle a strip of darker
brick with four tall white frames, the common rooms, over a white block of two floors. The other fronts repeat that.
"""
from town import *

WHITE = (232, 226, 219)
PALE = (212, 184, 172)
PINK = (186, 144, 132)
RED = (128, 74, 64)
ROOF, EDGE = 42.5, 43.3
IN_E, OUT_E, IN_W, OUT_W = 5.4, 6.8, -9.2, -10.35
MIDDLE = (-6.6, 4.6)  # the strip with the common rooms and its white cheeks
STRIP, BACK = (-5.1, 3.3), 6.35  # its brick part, a little behind the cheeks
EAST = [(-28.3, -25.0), (-21.5, -18.1), (-13.6, -10.3), MIDDLE, (8.0, 11.6), (14.9, 18.5), (23.1, 26.2)]
WEST = [(-26.3, -22.8), (-18.7, -15.4), (-11.8, -8.8), (4.3, 7.0), (10.8, 13.8), (18.4, 21.2), (24.9, 28.6)]
LIFT = (-8.0, 0.6)
STOREY, FLOORS, FIRST = 2.9, 13, 4.5


def outline():
    ring = [(-8.7, -32.6), (0.3, -32.6), (0.3, -30.2), (4.3, -30.2), (4.3, EAST[0][0])]
    for lo, hi in EAST:
        ring += [(IN_E, lo), (OUT_E, lo), (OUT_E, hi), (IN_E, hi)]
    ring[5] = (4.3, EAST[0][0])
    ring += [(5.1, EAST[-1][1]), (5.1, 32.4), (-3.7, 32.4), (-3.7, 30.4), (-8.4, 30.4), (-8.4, WEST[-1][1])]
    for lo, hi in sorted(WEST + [LIFT], reverse=True):
        ring += [(IN_W, hi), (OUT_W, hi), (OUT_W, lo), (IN_W, lo)]
    ring += [(-8.7, WEST[0][0])]
    clean = []
    for q in ring:
        if not clean or abs(q[0] - clean[-1][0]) + abs(q[1] - clean[-1][1]) > 1e-6:
            clean.append(q)
    return clean


RING = outline()


def raised(m, a, c, o, **kw):
    """The bays that stand out carry their parapet higher."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    m.prism(Polygon([a, c, c - o * 0.35, a - o * 0.35]), EDGE, EDGE + 0.6, **kw)


def build(m, f):
    twin = {}

    def window(n):
        n = float(n)
        if n not in twin:
            twin[n] = m.glazing(n, STOREY, 1.55, 1.3, lift=0.1, recess=0.12, mull=(0.775, 0), bar=0.045, frame=(196, 190, 182), use=FLATS, blinds=0.7, seed=0.11 * n % 1)
        return twin[n]

    top = FIRST + STOREY * FLOORS
    for i in range(len(RING)):
        a, c = side(RING, i)
        t, o, n = axes(a, c)
        flat = abs(o[0]) > 0.5  # a wall that looks east or west
        proud = flat and (a[0] > OUT_E - 0.1 or a[0] < OUT_W + 0.1)
        if proud and (min(a[1], c[1]), max(a[1], c[1])) == MIDDLE:
            middle(m, f, top)
            continue
        kw = dict(color=WHITE, mat=PAINT) if proud or not flat else dict(color=PALE, mat=BRICK)
        wall(m, a, c, FOOT, FIRST, color=RED, mat=BRICK)
        shaft = proud and (min(a[1], c[1]), max(a[1], c[1])) == LIFT
        if flat and n > 2.0 and not shaft:
            wall(m, a, c, FIRST, top, part=window(round(min(n, 6.0), 1)), cols=1, rows=FLOORS, **kw)
            if proud:
                rails(f, a, c, [FIRST + STOREY * k - 0.12 for k in range(1, FLOORS + 1)], 0.24, 0.05, ends=False, **kw)
        else:
            wall(m, a, c, FIRST, top, **kw)
        wall(m, a, c, top, EDGE, **kw)
        if proud:
            raised(m, a, c, o, **kw)
    # In the middle of the east front the roof's edge steps back with the brick strip.
    k = next(i for i, p in enumerate(RING) if p == (OUT_E, MIDDLE[0])) + 1
    s0, s1 = STRIP
    roof(m, RING[:k] + [(OUT_E, s0), (BACK, s0), (BACK, s1), (OUT_E, s1)] + RING[k:], ROOF, EDGE - ROOF, 0.3, color=MEMBRANE, wall_color=WHITE)
    # Lift and water-tank house, with two rows of ventilators.
    pent = rect(OUT_W + 0.02, LIFT[0], 2.75, LIFT[1])
    for i in range(4):
        wall(m, *side(pent, i), ROOF, 49.7, color=WHITE, mat=PAINT)
    roof(m, pent, 48.3, 1.4, 0.3, color=MEMBRANE, wall_color=WHITE)
    for u in (-3.4, -1.4):
        for k in range(5):
            f.lathe([(0.3, 0), (0.3, 0.7), (0.48, 0.75), (0.48, 0.95), (0, 1.05)], center=up((u, -6.4 + 1.2 * k), 48.3), sides=8, color=(150, 152, 150), mat=METAL)
    # The drive-in porch: a dark hipped roof on brick piers.
    slab(m, rect(6.8, -5.2, 16.5, 3.1), 4.1, 4.5, bottom=True, color=WHITE, mat=PAINT)
    lo, hi = rect(6.8, -5.2, 16.5, 3.1), rect(9.2, -1.4, 13.2, -0.7)
    v = [up(p, 4.5) for p in ccw(lo)] + [up(p, 5.5) for p in ccw(hi)]
    m.flat(v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], color=(112, 96, 104), mat=MATTE)
    for p in ((15.5, -4.3), (15.5, 2.2), (10.8, -4.3), (10.8, 2.2)):
        blk(m, p[0] - 0.35, p[0] + 0.35, p[1] - 0.35, p[1] + 0.35, FOOT, 4.1, skip="tb", color=RED, mat=BRICK)
    m.box((11.2, 4.08, 1.0), (4.0, 0.05, 1.0), color=(255, 232, 200), light=0.12, prog=WITH_LAMPS)
    return dict(places={"barry": (RING, 49.7)}, extra=[rect(6, -5.4, 16.8, 3.4)])


def middle(m, f, top):
    white, brick = dict(color=WHITE, mat=PAINT), dict(color=PINK, mat=BRICK)
    lo, hi, u = MIDDLE[0], MIDDLE[1], OUT_E
    (s0, s1), back = STRIP, BACK
    for a, c in ((lo, s0), (s1, hi)):
        wall(m, (u, a), (u, c), FOOT, EDGE, **white)
        raised(m, (u, a), (u, c), np.array([1.0, 0.0]), **white)
    wall(m, (u, s0), (u, s1), FOOT, 3.0, color=RED, mat=BRICK)
    wall(m, (back, s0), (back, s1), 3.0, EDGE, **brick)
    for v, d in ((s0, 1), (s1, -1)):
        a, c = ((u, v), (back, v)) if d > 0 else ((back, v), (u, v))
        wall(m, a, c, 3.0, EDGE, ao=0.8, **white)
    lounge = m.glazing(4.9, 4.4, 4.3, 3.6, recess=0.4, mull=(1.44, 1.8), bar=0.07, frame=(214, 208, 200), use=FLATS, level=0.009, blinds=0.1)
    for y in (16.8, 22.6, 28.4, 34.2):
        blk(m, back, u + 0.12, -4.3, 0.9, y - 0.3, y + 4.7, skip="we", **white)
        wall(m, (u + 0.12, -4.3), (u + 0.12, 0.9), y - 0.3, y, **white)
        wall(m, (u + 0.12, -4.3), (u + 0.12, 0.9), y, y + 4.4, part=lounge, cols=1, rows=1, **white)
        wall(m, (u + 0.12, -4.3), (u + 0.12, 0.9), y + 4.4, y + 4.7, **white)
        rails(f, (back, s0), (back, s1), [y - 0.75], 0.16, 0.06, ends=False, **white)
    pair = m.glazing(1.75, 3.2, 1.05, 1.9, recess=0.2, mull=(0, 0.95), bar=0.05, frame=(150, 144, 138), use=FLATS, level=0.009, blinds=0.3)
    blk(m, back, u + 0.12, -4.4, 1.0, 7.4, 14.4, skip="we", **white)
    wall(m, (u + 0.12, -4.4), (u + 0.12, 1.0), 7.4, 13.8, part=pair, cols=3, rows=2, **white)
    wall(m, (u + 0.12, -4.4), (u + 0.12, 1.0), 13.8, 14.4, **white)
    doors = m.glazing(2.4, 3.1, 2.2, 2.7, lift=-0.1, recess=0.1, mull=(1.1, 2.1), bar=0.06, frame=(90, 84, 80), use=FLATS + ONE_ROOM, shop=True, level=0.012, cool=0.1)
    wall(m, (u, -3.9), (u, 0.9), 0.0, 3.0, out=0.03, part=doors, cols=2, rows=1, color=RED, mat=BRICK)
