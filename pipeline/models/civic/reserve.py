"""The Memphis branch of the Federal Reserve Bank of St. Louis, 200 North Main Street.

Lidar: the block, 20.3 m, its penthouse with an open well of cooling plant, the low wing towards Second Street and the
porch on the south side. The leaning aerial shows the east front above the wing: three storeys of small upright windows
2.64 m apart, ten north of the stair block and seven south of it. The other fronts repeat that rhythm: that is a guess.
"""
from town import *

STONE_W = (214, 208, 198)
DARK = (58, 60, 64)
WEST, EAST, SOUTH, NORTH = -37.3, 0.6, -25.1, 31.3
ROOF, EDGE, BASE = 20.3, 20.6, 5.2
STEP = 2.64


def fronts(m, f):
    kw = dict(color=STONE_W, mat=CONCRETE)
    cell = m.glazing(STEP, 5.0, 1.15, 2.75, lift=0.15, recess=0.55, frame=(70, 66, 62), mull=(0, 0), bar=0.05, use=OFFICE, seed=0.03)
    hall = m.glazing(STEP * 2, 4.4, 4.3, 3.1, lift=0.2, recess=1.3, frame=(70, 66, 62), mull=(1.44, 0), bar=0.05, use=OFFICE, shop=False, seed=0.05)
    ring = rect(WEST, SOUTH, EAST, NORTH)
    for i, n in ((0, 15), (1, 0), (2, 15), (3, 22)):
        a, c = side(ring, i)
        if i == 1:
            continue
        wall(m, a, c, FOOT, 0.8, **kw)
        wall(m, a, c, 0.8, BASE, part=hall, cols=n // 2, rows=1, margin=0.3, **kw)
        wall(m, a, c, BASE, BASE + 15, part=cell, cols=n, rows=3, margin=0.12, **kw)
        wall(m, a, c, BASE + 15, EDGE, **kw)
        w = axes(a, c)[2]
        # Shallow ribs between the windows, and a deeper beam over the ground floor.
        ribs(f, a, c, grid(0.12, w - 0.12, n), BASE + 0.35, EDGE - 0.35, 0.34, 0.22, top=True, foot=True, **kw)
        rails(m, a, c, [BASE - 0.3], 0.65, 0.3, **kw)
        rails(f, a, c, [EDGE - 0.35], 0.35, 0.22, **kw)
    # The east front over the low wing, broken by the blank stair block.
    for v0, v1, n in ((SOUTH, -7.1, 7), (3.6, NORTH, 10)):
        wall(m, (EAST, v0), (EAST, v1), FOOT, BASE + 0.3, **kw)
        wall(m, (EAST, v0), (EAST, v1), BASE + 0.3, EDGE, part=cell, cols=n, rows=3, margin=0.25, **kw)
        ribs(f, (EAST, v0), (EAST, v1), grid(0.25, v1 - v0 - 0.25, n), BASE + 0.3, EDGE - 0.35, 0.34, 0.22, **kw)
    blk(m, EAST - 1, 9.3, -7.1, 3.6, FOOT, 20.6, skip="wb", **kw)


def roofs(m, f):
    kw = dict(wall_color=STONE_W, mat=CONCRETE)
    roof(m, rect(WEST, SOUTH, EAST, NORTH), ROOF, EDGE - ROOF, 0.45, color=MEMBRANE, **kw)
    # Penthouse, open to the sky over the cooling plant, which stands in the middle of the well.
    pent, well = rect(-21.4, -16.3, -3.2, 12.6), rect(-20.8, 2.3, -3.8, 11.6)
    side_wall = dict(color=(224, 222, 216), mat=CORRUGATED)
    for i in range(4):
        wall(m, *side(pent, i), ROOF, 25.4, **side_wall)
        a, c = side(well, i)
        wall(m, c, a, 20.9, 25.1, **(side_wall | {"ao": 0.6}))
    roof(m, pent, 25.1, 0.3, 0.3, color=MEMBRANE, wall_color=(224, 222, 216), holes=[well])
    lid(m, well, 20.9, color=(120, 122, 122), mat=METAL, ao=0.5)
    blk(m, -15.3, -9.1, 2.6, 11.3, 20.9, 25.4, color=(168, 176, 184), mat=METAL)
    for v in (4.6, 7.0, 9.4):
        for u in (-13.8, -10.6):
            m.lathe([(1.05, 25.4), (1.0, 25.75), (0.88, 25.75), (0.84, 25.5), (0, 25.5)], center=(u, 0, -v), sides=12, color=(88, 92, 94), mat=METAL)
    for u in (-19.4, -17.3):
        blk(m, u - 0.8, u + 0.8, 5.2, 8.6, 20.9, 24.0, color=(150, 156, 158), mat=METAL)
    for u in (-16.7, -12.2):  # two long skylights
        blk(m, u, u + 2.3, -11.6, -3.2, 25.1, 25.75, color=(120, 146, 176), mat=GLASS)
    equipment_on(m, [(-9.0, -7.6, 1.8, 1.5, 0.9), (-7.9, -15.2, 1.6, 1.2, 0.8)], 25.1)
    equipment_on(m, [(-22.6, -15.5, 1.6, 1.8, 1.4), (-4.6, 24.6, 2.0, 1.8, 0.8), (-4.4, 15.8, 1.8, 2.2, 0.8), (-13.6, 15.0, 8.0, 0.6, 0.6)], ROOF)


def wing(m, f):
    kw = dict(color=STONE_W, mat=CONCRETE)
    ring = rect(EAST, -23.6, 37.0, 29.2)
    a, c = side(ring, 1)
    gate = m.glazing(6.0, 5.0, 4.6, 3.0, lift=-0.2, recess=0.4, mull=(0, 0.25), bar=0.03, frame=(120, 118, 112), use=PARKING, level=0.004)
    wall(m, a, c, FOOT, -0.2, **kw)
    wall(m, a, c, -0.2, 5.45, part=gate, cols=9, rows=1, margin=0.0, **kw)
    for i in (0, 2):
        wall(m, *side(ring, i), FOOT, 5.45, **kw)
    roof(m, ring, 5.1, 0.35, 0.35, color=MEMBRANE, wall_color=STONE_W, mat=CONCRETE)
    ribs(f, a, c, grid(0.2, axes(a, c)[2] - 0.2, 9), -0.2, 5.1, 0.5, 0.25, **kw)
    for u in (11.6, 19.2, 26.6):
        blk(m, u, u + 4.6, -2.9, -1.3, 5.1, 5.7, color=(150, 170, 190), mat=GLASS)
    equipment_on(f, [(6.2, 21.6, 1.8, 1.8, 0.9), (13.0, 17.4, 1.2, 1.2, 0.6), (22.4, 16.2, 1.0, 1.0, 0.5), (3.8, 6.8, 2.2, 1.6, 0.9), (12.2, 7.6, 1.6, 1.2, 0.6), (27.0, 8.2, 1.6, 1.6, 0.8), (28.6, 1.0, 1.4, 1.8, 0.8), (15.0, -9.6, 2.8, 0.7, 0.5), (13.6, -16.8, 2.2, 0.6, 0.5), (21.2, -16.8, 2.2, 0.6, 0.5)], 5.1)
    # The porch before the entrance on the garden side: a flat roof on square piers.
    blk(m, -15.6, 0.7, -30.6, SOUTH, 4.4, 5.2, skip="n", **kw)
    for u in (-15.1, -9.9, -4.9, 0.2):
        blk(m, u - 0.35, u + 0.35, -30.4, -29.7, FOOT, 4.4, skip="tb", **kw)
    doors = m.glazing(3.0, 3.6, 2.7, 3.3, recess=0.25, mull=(1.35, 2.4), bar=0.06, frame=DARK, use=OFFICE, level=0.02, cool=0.3)
    wall(m, (-14.4, SOUTH), (-0.4, SOUTH), 0.8, 4.4, out=0.14, part=doors, cols=4, rows=1, color=STONE_W, mat=CONCRETE)
    # A terrace along the north side.
    blk(m, WEST, EAST, NORTH, 33.5, FOOT, 1.1, skip="bs", **kw)


def build(m, f):
    fronts(m, f)
    roofs(m, f)
    wing(m, f)
    return dict(places={"reserve": (rect(WEST, SOUTH, EAST, NORTH), 25.6)}, extra=[rect(EAST, -23.6, 37.0, 29.2), rect(-15.6, -30.6, 0.7, SOUTH), rect(WEST, NORTH, EAST, 33.5)])
