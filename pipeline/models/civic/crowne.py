"""Crowne Plaza Memphis Downtown, 300 North Second Street: a white slab beside Interstate 40.

Lidar gives the slab, the stair shafts at both ends, the plant room and the low halls. The view from the Pyramid (2016)
and the leaning aerials show ribbon windows on the long sides, blank ends and a shaft with one dark window at its top.
"""
from kit import *

WHITE = (230, 226, 219)
WINE = (96, 44, 50)
BASE_C = (150, 128, 120)
W, E, S, N = -26.6, 28.5, -11.6, 9.2
FIRST, STOREY, ROOF = 4.6, 2.72, 33.2


def build(m, f):
    kw = dict(color=WHITE, mat=CONCRETE)
    ring = rect(W, S, E, N)
    rooms = m.glazing(3.67, STOREY, 3.5, 1.45, lift=0.18, recess=0.16, mull=(1.75, 0), bar=0.05, frame=(52, 50, 52), use=HOTEL, blinds=0.6, seed=0.09)
    low = m.glazing(3.67, FIRST, 3.2, 2.9, lift=-0.2, recess=0.5, mull=(1.6, 0), bar=0.06, frame=(60, 50, 50), use=HOTEL, shop=True, level=0.014, cool=0.0)
    for i in (0, 2):
        a, c = side(ring, i)
        wall(m, a, c, FOOT, 0.0, color=BASE_C, mat=BRICK)
        wall(m, a, c, 0.0, FIRST, part=low, cols=15, rows=1, margin=0.0, color=BASE_C, mat=BRICK)
        wall(m, a, c, FIRST, FIRST + STOREY * 10, part=rooms, cols=15, rows=10, **kw)
        wall(m, a, c, FIRST + STOREY * 10, ROOF + 0.35, **kw)
        # The white bands stand a hand's breadth before the glass.
        rails(f, a, c, [FIRST + STOREY * k - 0.42 for k in range(11)], 0.84, 0.12, **kw)
    for i, tip, lo in ((1, E + 3.1, -3.2), (3, W - 3.5, -5.2)):
        a, c = side(ring, i)
        wall(m, a, c, FOOT, FIRST + 0.6, color=BASE_C, mat=BRICK)
        wall(m, a, c, FIRST + 0.6, ROOF + 0.35, **kw)
        out = 1 if i == 1 else -1
        hi = 1.4
        blk(m, min(a[0], tip), max(a[0], tip), lo, hi, FOOT, 35.9, skip="b" + ("w" if out > 0 else "e"), **kw)
        p, q = ((tip, lo), (tip, hi)) if out > 0 else ((tip, hi), (tip, lo))
        slot = m.glazing(hi - lo, 4.2, hi - lo - 0.7, 3.6, recess=0.3, mull=(0.95, 1.8), bar=0.05, frame=(60, 60, 62), use=HOTEL, level=0.006)
        wall(m, p, q, 30.6, 34.8, out=0.03, part=slot, cols=1, rows=1, **kw)
        # The hotel's mark below that window, a ring with a crown's three points, plum on white.
        at, right = on_wall(p, q, (hi - lo) / 2, 28.6, 0.02)
        disc(f, at, right, 1.05, 0.05, 0.0, 24, 0.86, color=WINE, mat=PAINT)
        sheet(f, Polygon([(-0.55, -0.45), (0.55, -0.45), (0.7, 0.42), (0.28, 0.05), (0, 0.6), (-0.28, 0.05), (-0.7, 0.42)]), at, right, (0, 1, 0), 0.05, 0.0, color=WINE, mat=PAINT)
    roof(m, ring, ROOF, 0.35, 0.3, color=MEMBRANE, wall_color=WHITE, mat=CONCRETE)
    # Plant room with a stack.
    pent = rect(-11.2, -0.6, 13.0, 8.8)
    for i in range(4):
        wall(m, *side(pent, i), ROOF, 38.7, **kw)
    roof(m, pent, 37.1, 1.6, 0.3, color=MEMBRANE, wall_color=WHITE, mat=CONCRETE)
    blk(m, -0.8, 1.3, 4.4, 6.3, 37.1, 43.2, **kw)
    blk(m, 1.3, 2.6, 4.4, 6.3, 37.1, 40.0, **kw)
    equipment(f, rect(-9, 0.5, -2, 7.5), 37.1, 4, density=1.0)
    equipment(f, rect(-24, -9, 10, -2), ROOF, 6, density=0.35)
    # Low halls: the restaurant towards Interstate 40 and the kitchen behind.
    hall = rect(3.6, -24.6, 21.2, S)
    big = m.glazing(3.3, 3.7, 2.9, 2.6, recess=0.25, mull=(1.45, 1.9), bar=0.05, frame=(70, 60, 58), use=SHOP, shop=True, level=0.016, cool=0.0)
    for i in (0, 1, 3):
        a, c = side(hall, i)
        wall(m, a, c, FOOT, 0.4, color=BASE_C, mat=BRICK)
        wall(m, a, c, 0.4, 4.5, part=big, cols=5 if i == 0 else 4, rows=1, margin=0.3, **kw)
        rails(m, a, c, [4.3], 0.75, 0.3, **kw)
    roof(m, hall, 4.5, 0.55, 0.3, color=MEMBRANE, wall_color=WHITE, mat=CONCRETE)
    # The porch over the entrance is the hall's higher front beam.
    blk(m, 5.0, 19.8, -25.6, -21.6, 4.6, 5.6, color=WHITE, mat=CONCRETE)
    back = rect(0.6, N, 20.2, 13.0)
    for i in (1, 2, 3):
        wall(m, *side(back, i), FOOT, 5.0, color=BASE_C, mat=BRICK)
    roof(m, back, 4.6, 0.4, 0.3, color=MEMBRANE, wall_color=BASE_C)
    a, c = side(ring, 0)
    at, right = on_wall(a, c, 23.0, 32.05, 0.03)
    f.text("CROWNE PLAZA", at, right, (0, 1, 0), 1.35, font="cinzel", weight=700, depth=0.1, curve=3, color=WINE, mat=PAINT, light=0.02, prog=WITH_LAMPS)
    return dict(places={"crowne": (rect(W - 3.5, S, E + 3.1, N), 38.7)}, extra=[hall, back])
