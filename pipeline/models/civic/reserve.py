"""The Memphis branch of the Federal Reserve Bank of St. Louis, 200 North Main Street.

Lidar: the block, 20.3 m, its penthouse with an open well of cooling plant, the low wing towards Second Street and the
porch on the south side. The leaning aerial shows the east front above the wing: three storeys of small upright windows
2.64 m apart, ten north of the stair block and seven south of it. The other fronts repeat that rhythm: that is a guess.
"""
from kit import *

STONE_W = (214, 208, 198)
DARK = (58, 60, 64)
WEST, EAST, SOUTH, NORTH = -38.0, 2.0, -26.0, 32.0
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
    for v0, v1, n in ((SOUTH, -9.0, 7), (4.0, NORTH, 10)):
        wall(m, (EAST, v0), (EAST, v1), FOOT, BASE + 0.3, **kw)
        wall(m, (EAST, v0), (EAST, v1), BASE + 0.3, EDGE, part=cell, cols=n, rows=3, margin=0.25, **kw)
        ribs(f, (EAST, v0), (EAST, v1), grid(0.25, v1 - v0 - 0.25, n), BASE + 0.3, EDGE - 0.35, 0.34, 0.22, **kw)
    blk(m, EAST - 1, 10.0, -9.0, 4.0, FOOT, 20.9, skip="wb", **kw)


def roofs(m, f):
    kw = dict(wall_color=STONE_W, mat=CONCRETE)
    roof(m, rect(WEST, SOUTH, EAST, NORTH), ROOF, EDGE - ROOF, 0.45, color=MEMBRANE, **kw)
    # Penthouse, open to the sky over the cooling towers.
    pent, well = rect(-22.4, -17.0, -1.6, 14.0), rect(-18.0, 3.0, -5.6, 10.0)
    side_wall = dict(color=(224, 222, 216), mat=CORRUGATED)
    for i in range(4):
        wall(m, *side(pent, i), ROOF, 25.6, **side_wall)
        a, c = side(well, i)
        wall(m, c, a, 21.6, 25.3, **(side_wall | {"ao": 0.6}))
    roof(m, pent, 25.3, 0.3, 0.3, color=MEMBRANE, wall_color=(224, 222, 216), holes=[well])
    lid(m, well, 21.6, color=(120, 122, 122), mat=METAL, ao=0.5)
    for u in (-15.6, -11.8, -8.0):
        blk(m, u - 1.6, u + 1.6, 3.7, 9.3, 21.6, 24.7, color=(150, 156, 158), mat=METAL)
        m.lathe([(1.25, 24.7), (1.25, 25.2), (1.1, 25.2), (1.1, 24.9), (0, 24.9)], center=(u, 0, -6.5), sides=12, color=(88, 92, 94), mat=METAL)
    blk(m, -22.4, -16.6, -17.0, -11.6, 25.3, 28.4, color=STONE_W, mat=CONCRETE)
    blk(m, -26.4, -22.4, -2.0, 7.0, ROOF, 21.5, color=STONE_W, mat=CONCRETE)
    blk(m, -18.0, -4.0, 14.0, 17.0, ROOF, 21.5, color=STONE_W, mat=CONCRETE)
    for u in (-17.6, -13.0):  # two long skylights
        blk(m, u, u + 2.6, -12.2, -3.6, 25.3, 25.95, color=(120, 146, 176), mat=GLASS)
    equipment(f, rect(WEST + 2, SOUTH + 2, -24.0, NORTH - 2), ROOF, 11, density=0.5)


def wing(m, f):
    kw = dict(color=STONE_W, mat=CONCRETE)
    ring = rect(EAST, -24.0, 38.6, 30.0)
    a, c = side(ring, 1)
    gate = m.glazing(6.0, 5.0, 4.6, 3.0, lift=-0.2, recess=0.4, mull=(0, 0.25), bar=0.03, frame=(120, 118, 112), use=PARKING, level=0.004)
    wall(m, a, c, FOOT, -0.2, **kw)
    wall(m, a, c, -0.2, 5.45, part=gate, cols=9, rows=1, margin=0.0, **kw)
    for i in (0, 2):
        wall(m, *side(ring, i), FOOT, 5.45, **kw)
    roof(m, ring, 5.1, 0.35, 0.35, color=MEMBRANE, wall_color=STONE_W, mat=CONCRETE)
    ribs(f, a, c, grid(0.2, 53.8, 9), -0.2, 5.1, 0.5, 0.25, **kw)
    for u in (11.5, 19.0, 26.5):
        blk(m, u, u + 5.4, -4.2, -0.6, 5.1, 5.7, color=(150, 170, 190), mat=GLASS)
    equipment(f, rect(12, -20, 36, 26), 5.1, 5, density=0.5)
    # The porch before the entrance on the garden side: a flat roof on square piers.
    blk(m, -16.0, 2.0, -31.8, SOUTH, 4.5, 5.4, skip="n", **kw)
    for u in (-15.4, -9.6, -3.8, 1.4):
        blk(m, u - 0.35, u + 0.35, -31.4, -30.7, FOOT, 4.5, skip="tb", **kw)
    doors = m.glazing(3.0, 3.6, 2.7, 3.3, recess=0.25, mull=(1.35, 2.4), bar=0.06, frame=DARK, use=OFFICE, level=0.02, cool=0.3)
    wall(m, (-14.0, SOUTH), (0.0, SOUTH), 0.8, 4.5, out=0.14, part=doors, cols=4, rows=1, color=STONE_W, mat=CONCRETE)
    # The planted terrace along the north side.
    blk(m, WEST, EAST, NORTH, 34.2, FOOT, 1.1, skip="bs", **kw)


def build(m, f):
    fronts(m, f)
    roofs(m, f)
    wing(m, f)
    return dict(places={"reserve": (rect(WEST, SOUTH, EAST, NORTH), 25.6)}, extra=[rect(EAST, -24, 38.6, 30), rect(-16, -31.8, 2, SOUTH), rect(WEST, NORTH, EAST, 34.2)])
