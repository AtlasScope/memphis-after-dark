"""Barry Homes, 255 Lauderdale: a tower of flats for older and disabled tenants of the Memphis Housing Authority.

Outline with its saw-tooth bays from the footprint, heights from the lidar, and from the leaning aerial the rhythm of the
east front: every bay a white shaft and a brick one, each with one row of windows, and in the middle a strip of brick
with tall white frames, the common rooms.
"""
from kit import *

WHITE = (232, 226, 219)
PINK = (190, 140, 122)
RED = (128, 74, 64)
ROOF, EDGE = 42.5, 43.3
RING = [(-6.5, -26.3), (-6.5, -32.6), (2.0, -32.5), (2.0, -29.8), (5.0, -29.8), (5.0, -28.1), (7.5, -28.1), (7.5, -26.9), (5.6, -26.9), (5.6, -21.0), (7.6, -21.0), (7.6, -19.4), (5.5, -19.4), (5.5, -13.8), (7.5, -13.8), (7.5, -11.6), (6.3, -11.6), (6.3, -6.6), (8.0, -6.6), (8.0, -4.2), (5.9, -4.2), (5.9, 0.9), (7.8, 0.9), (7.8, 3.1), (6.3, 3.1), (6.3, 7.8), (8.0, 7.8), (8.0, 10.9), (6.7, 10.9), (6.7, 14.7), (8.6, 14.7), (8.6, 19.1), (7.2, 19.1), (7.2, 21.9), (8.2, 21.9), (8.2, 25.7), (6.7, 25.7), (6.7, 32.5), (-3.2, 32.4), (-3.2, 30.4), (-7.5, 30.4), (-7.5, 28.3), (-9.0, 28.3), (-9.0, 23.4), (-7.1, 23.4), (-7.1, 21.2), (-9.1, 21.2), (-9.1, 16.4), (-6.9, 16.4), (-6.9, 14.0), (-8.7, 14.0), (-8.7, 10.3), (-6.6, 10.3), (-6.6, 5.9), (-8.7, 5.9), (-8.7, 3.2), (-6.9, 3.2), (-6.9, 0.2), (-7.8, 0.2), (-7.8, -11.5), (-6.1, -11.5), (-6.1, -16.1), (-7.7, -16.1), (-7.7, -18.7), (-6.1, -18.7), (-6.1, -24.2), (-7.7, -24.2), (-7.7, -26.3)]
STOREY, FLOORS, FIRST = 2.9, 13, 4.5


def build(m, f):
    r = ccw(RING)
    twin = {}

    def window(n):
        n = float(n)
        if n not in twin:
            twin[n] = m.glazing(n, STOREY, 1.55, 1.3, lift=0.1, recess=0.12, mull=(0.775, 0), bar=0.045, frame=(196, 190, 182), use=FLATS, blinds=0.7, seed=0.11 * n % 1)
        return twin[n]

    top = FIRST + STOREY * FLOORS
    for i in range(len(r)):
        a, c = side(RING, i)
        t, o, n = axes(a, c)
        flat = abs(o[0]) > 0.5  # a wall that looks east or west
        proud = flat and (a[0] > 7.0 or a[0] < -7.6)
        kw = dict(color=WHITE, mat=PAINT) if proud or not flat else dict(color=PINK, mat=BRICK)
        wall(m, a, c, FOOT, FIRST, color=RED, mat=BRICK)
        if flat and n > 2.0 and not (o[0] > 0 and -4.3 < min(a[1], c[1]) < 0.9 and a[0] < 6.0):
            wall(m, a, c, FIRST, top, part=window(round(min(n, 6.0), 1)), cols=1, rows=FLOORS, **kw)
            if proud:
                rails(f, a, c, [FIRST + STOREY * k - 0.12 for k in range(1, FLOORS + 1)], 0.24, 0.05, ends=False, **kw)
        else:
            wall(m, a, c, FIRST, top, **kw)
        wall(m, a, c, top, EDGE + (0.6 if proud else 0.0), **kw)
        if proud:
            inside = [np.asarray(a) - o * 0.35, np.asarray(c) - o * 0.35]
            wall(m, inside[1], inside[0], ROOF, EDGE + 0.6, **kw)
    roof(m, RING, ROOF, EDGE - ROOF, 0.3, color=MEMBRANE, wall_color=WHITE)
    # The common rooms: four tall openings in white frames on the brick strip over the entrance.
    a, c = (5.9, -4.2), (5.9, 0.9)
    lounge = m.glazing(3.9, 5.2, 3.3, 4.4, recess=0.5, mull=(1.1, 2.2), bar=0.06, frame=(214, 208, 200), use=FLATS, level=0.009, blinds=0.1)
    for k in range(4):
        y = FIRST + 2.0 + k * STOREY * 3
        wall(m, (5.9, -3.6), (5.9, 0.3), y, y + 5.2, out=0.05, part=lounge, cols=1, rows=1, color=WHITE, mat=PAINT)
        rails(m, (5.9, -3.6), (5.9, 0.3), [y - 0.3, y + 5.2], 0.3, 0.35, color=WHITE, mat=PAINT)
    # Lift and water-tank house.
    pent = rect(-10.2, -8.3, 0.3, 0.2)
    for i in range(4):
        wall(m, *side(pent, i), ROOF - (12 if i == 3 else 0), 49.7, color=WHITE, mat=PAINT)
    roof(m, pent, 48.3, 1.4, 0.3, color=MEMBRANE, wall_color=WHITE)
    equipment(f, rect(-9, -7, -1, -1), 48.3, 8, density=1.4)
    equipment(f, rect(-5, 5, 4, 29), ROOF, 3, density=0.4)
    # The drive-in porch: a dark hipped roof on brick piers.
    slab(m, rect(6.0, -5.0, 16.4, 3.0), 4.1, 4.5, color=WHITE, mat=PAINT)
    lo, hi = rect(5.8, -5.4, 16.8, 3.4), rect(9.0, -1.4, 13.4, -0.6)
    v = [up(p, 4.5) for p in ccw(lo)] + [up(p, 5.5) for p in ccw(hi)]
    m.flat(v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], color=(112, 96, 104), mat=MATTE)
    for p in ((15.7, -4.4), (15.7, 2.4), (10.8, -4.4), (10.8, 2.4)):
        blk(m, p[0] - 0.35, p[0] + 0.35, p[1] - 0.35, p[1] + 0.35, FOOT, 4.1, skip="tb", color=RED, mat=BRICK)
    m.box((11.2, 4.08, 1.0), (4.0, 0.05, 1.0), color=(255, 232, 200), light=0.12, prog=WITH_LAMPS)
    return dict(places={"barry": (RING, 49.7)}, extra=[rect(6, -5.4, 16.8, 3.4)])
