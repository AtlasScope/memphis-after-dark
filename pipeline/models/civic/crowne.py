"""Crowne Plaza Memphis Downtown, 300 North Second Street: a white slab beside Interstate 40.

Lidar gives the slab, the stair shafts at both ends, the plant rooms, the box that carries the name and the low halls.
The view from the Pyramid (2016) and the leaning aerials show ribbon windows on the long sides, blank ends, a shaft with
one dark window at its top, and in the garden the pool with its pergola.
"""
from town import *

WHITE = (230, 226, 219)
WINE = (96, 44, 50)
BASE_C = (150, 128, 120)
W, E, S, N = -27.0, 28.0, -11.6, 9.4
FIRST, STOREY, ROOF = 4.6, 2.72, 33.2


def build(m, f):
    kw = dict(color=WHITE, mat=CONCRETE)
    ring = rect(W, S, E, N)
    rooms = m.glazing(3.67, STOREY, 3.5, 1.45, lift=0.18, recess=0.16, mull=(1.75, 0), bar=0.05, frame=(52, 50, 52), use=HOTEL, blinds=0.6, seed=0.09)
    low = m.glazing(3.67, FIRST, 3.2, 2.9, lift=-0.2, recess=0.5, mull=(1.6, 0), bar=0.06, frame=(60, 50, 50), use=HOTEL + ONE_ROOM, shop=True, level=0.014, cool=0.0)
    for i in (0, 2):
        a, c = side(ring, i)
        wall(m, a, c, FOOT, 0.0, color=BASE_C, mat=BRICK)
        wall(m, a, c, 0.0, FIRST, part=low, cols=15, rows=1, margin=0.0, color=BASE_C, mat=BRICK)
        wall(m, a, c, FIRST, FIRST + STOREY * 10, part=rooms, cols=15, rows=10, **kw)
        wall(m, a, c, FIRST + STOREY * 10, ROOF + 0.35, **kw)
        # The white bands stand a hand's breadth before the glass.
        rails(f, a, c, [FIRST + STOREY * k - 0.42 for k in range(11)], 0.84, 0.12, **kw)
    for i, tip, lo, hi, base in ((1, E + 3.7, -3.0, 1.7, 7.0), (3, W - 3.2, -5.2, 1.4, FIRST + 0.6)):
        a, c = side(ring, i)
        wall(m, a, c, FOOT, base, color=BASE_C, mat=BRICK)
        wall(m, a, c, base, ROOF + 0.35, **kw)
        out = 1 if i == 1 else -1
        blk(m, min(a[0], tip), max(a[0], tip), lo, hi, FOOT, 35.9, skip="b" + ("w" if out > 0 else "e"), **kw)
        inner = ((a[0], hi), (a[0], lo)) if out > 0 else ((a[0], lo), (a[0], hi))
        wall(m, *inner, ROOF, 35.9, **kw)
        p, q = ((tip, lo), (tip, hi)) if out > 0 else ((tip, hi), (tip, lo))
        slot = m.glazing(hi - lo, 4.2, hi - lo - 0.7, 3.6, recess=0.3, mull=(0.95, 1.8), bar=0.05, frame=(60, 60, 62), use=HOTEL, level=0.006)
        wall(m, p, q, 30.6, 34.8, out=0.03, part=slot, cols=1, rows=1, **kw)
        # The hotel's mark below that window, a ring with a crown's three points, plum on white.
        at, right = on_wall(p, q, (hi - lo) / 2, 28.6, 0.02)
        disc(f, at, right, 1.05, 0.05, 0.0, 24, 0.86, color=WINE, mat=PAINT)
        sheet(f, Polygon([(-0.55, -0.45), (0.55, -0.45), (0.7, 0.42), (0.28, 0.05), (0, 0.6), (-0.28, 0.05), (-0.7, 0.42)]), at, right, (0, 1, 0), 0.05, 0.0, color=WINE, mat=PAINT)
    roof(m, ring, ROOF, 0.35, 0.3, color=MEMBRANE, wall_color=WHITE, mat=CONCRETE)
    # Plant rooms: an open one with machines to the west, a closed one with a stack, and cooling units at its east end.
    for q, floor, top in ((rect(-12.1, -0.1, -3.2, N - 0.05), 37.0, 38.65), (rect(-3.2, -0.1, 13.0, N - 0.05), 38.4, 38.7)):
        for i in range(4):
            wall(m, *side(q, i), ROOF, top, **kw)
        roof(m, q, floor, top - floor, 0.3, color=MEMBRANE, wall_color=WHITE, mat=CONCRETE)
    blk(m, -1.0, 2.0, 4.0, 7.8, 38.4, 43.4, **kw)
    equipment_on(m, [(-9.8, 1.8, 1.6, 1.6, 1.6), (-6.7, 6.4, 1.8, 1.6, 2.0), (-6.8, 2.4, 1.8, 2.4, 2.2), (-9.6, 6.6, 2.2, 1.4, 1.2), (4.5, 6.9, 1.0, 1.0, 2.2)], 37.0)
    equipment_on(m, [(14.3, 5.0, 1.9, 6.6, 3.9), (16.1, 4.6, 1.4, 5.4, 1.9)], ROOF)
    equipment_on(f, [(-22.0, -6.6, 1.0, 1.0, 0.7), (-22.2, -4.0, 0.9, 0.9, 0.6), (-13.8, -6.6, 1.1, 1.1, 0.6), (8.6, -6.6, 1.0, 1.0, 0.6), (16.0, -6.6, 1.0, 1.0, 0.6), (23.4, -6.7, 1.1, 1.1, 0.6)], ROOF)
    # Low halls: the restaurant towards the garden, glass between white beams in its roof, and the kitchen behind.
    hall = rect(4.2, -22.1, 20.8, S)
    big = m.glazing(3.3, 3.7, 2.9, 2.6, recess=0.25, mull=(1.45, 1.9), bar=0.05, frame=(70, 60, 58), use=SHOP + ONE_ROOM, shop=True, level=0.016, cool=0.0)
    for i in (0, 1, 3):
        a, c = side(hall, i)
        wall(m, a, c, FOOT, 0.4, color=BASE_C, mat=BRICK)
        wall(m, a, c, 0.4, 4.5, part=big, cols=5 if i == 0 else 3, rows=1, margin=0.3, **kw)
        rails(m, a, c, [4.3], 0.75, 0.3, **kw)
    roof(m, hall, 4.45, 0.45, 0.3, color=MEMBRANE, wall_color=WHITE, mat=CONCRETE)
    for k in range(4):
        lid(m, rect(4.9 + 4.05 * k, -21.2, 7.9 + 4.05 * k, -16.8), 4.56, color=(92, 78, 70), mat=GLASS)
    for k in range(5):
        blk(m, 4.3 + 4.05 * k - 0.22, 4.3 + 4.05 * k + 0.22, -21.9, S, 4.4, 5.05, **kw)
    back = rect(0.0, N, 20.2, 13.0)
    for i in (1, 2, 3):
        wall(m, *side(back, i), FOOT, 5.0, color=BASE_C, mat=BRICK)
    roof(m, back, 4.6, 0.4, 0.3, color=MEMBRANE, wall_color=BASE_C)
    # A yard with machines along the back.
    equipment_on(m, [(-29.4, 11.0, 2.2, 3.0, 3.1), (-25.8, 11.2, 3.4, 2.6, 3.2), (-20.6, 10.8, 2.4, 1.8, 1.9), (-14.2, 10.6, 1.6, 1.6, 4.0), (-9.6, 11.4, 1.8, 1.8, 2.0)], 0.0)
    # Garden: a brick terrace with the pool and a pergola on white posts.
    ground = 0.42
    m.flat([up(p, ground + 0.06) for p in rect(-22.4, -28.3, -10.8, -22.3)], [(0, 1, 2, 3)], color=(74, 150, 164), mat=POOL)
    for a_, c_ in zip(rect(-22.7, -28.6, -10.5, -22.0), np.roll(rect(-22.7, -28.6, -10.5, -22.0), -1, 0)):
        m.beam(up(a_, ground + 0.02), up(c_, ground + 0.02), 0.32, 0.24, caps=True, color=(206, 200, 190), mat=CONCRETE)
    for u in (-6.9, -0.6):
        for v in (-26.0, -21.0):
            m.beam(up((u, v), 0.0), up((u, v), 3.05), 0.22, 0.22, up=(1, 0, 0), **kw)
    for v in (-26.0, -21.0):
        m.beam(up((-7.4, v), 3.1), up((-0.1, v), 3.1), 0.14, 0.24, caps=True, **kw)
    for u in grid(-7.2, -0.3, 13):
        f.beam(up((u, -26.5), 3.28), up((u, -20.5), 3.28), 0.07, 0.14, caps=True, **kw)
    # The name stands on a white box on the roof's south edge.
    a, c = (3.6, S - 0.02), (20.5, S - 0.02)
    blk(m, a[0], c[0], S - 0.02, -9.7, ROOF, 35.75, **kw)
    f.text("CROWNE PLAZA", *on_wall(a, c, (c[0] - a[0]) / 2, 33.95, 0.03), (0, 1, 0), 1.35, font="cinzel", weight=700, spacing=0.12, depth=0.1, curve=3, color=WINE, mat=PAINT, light=0.02, prog=WITH_LAMPS)
    return dict(places={"crowne": (rect(W - 3.2, S, E + 3.7, N), 38.7)}, extra=[hall, back])
