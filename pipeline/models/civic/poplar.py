"""201 Poplar, the Criminal Justice Center of 1981: a broad brown tower for courts and offices, and the jail behind it.

Blank brick frames each side of the tower round deep openings with ribbons of pale glass. Heights of the ribbons and the
split of the top row were measured in a photograph of the south front and scaled to the lidar height of the roof.
"""
import numpy as np
import shapely

from classic import turned
from kit import *

BROWN = (134, 117, 102)
TAN = (164, 140, 113)
STRIPE = (204, 190, 164)
STEEL = (170, 176, 185)
B = dict(color=BROWN, mat=BRICK)
T = dict(color=TAN, mat=BRICK)
G = dict(color=STEEL, mat=CLADDING)
PAVER = (150, 106, 88)

TOP = 59.3
SLOTS = (48.4, 50.6)  # the split row on top
UPPER = [(36.9, 38.2), (40.9, 42.2), (45.0, 46.4)]  # ribbons in the upper opening
LOWER = [(9.7, 10.9), (14.0, 15.2), (18.3, 19.5), (22.8, 24.1), (27.4, 28.8), (32.2, 33.8)]


def ribbon(b, use=CIVIC, level=None):
    return b.glazing(1.25, 1.3, 1.19, 1.24, recess=0.06, frame=(120, 128, 132), glass=(120, 146, 156), mirror=0.5, blinds=0.35, use=use, level=level, cool=0.8)


def opening(m, a, c, s0, s1, y0, y1, bands, depth, glass):
    """A recess in a blank wall: brick at its back, crossed by ribbons of glass flush with it."""
    t, o, _ = axes(a, c)
    p, q = np.asarray(a) + t * s0 - o * depth, np.asarray(a) + t * s1 - o * depth
    edge = y0
    for g0, g1 in bands:
        wall(m, p, q, edge, g0, ao=0.72, **B)
        wall(m, p, q, g0, g1, part=glass, rows=1, color=(150, 160, 164), mat=METAL, ao=0.85)
        edge = g1
    wall(m, p, q, edge, y1, ao=0.6, **B)


def tower_side(m, a, c, slots, s0, s1, glass, deep=1.35, foot=0.0, door=None):
    """One face: slots are the split openings of the top row, s0 to s1 the span of the two tall recesses below."""
    y0 = 8.6
    holes = [shapely.box(p, SLOTS[0], q, SLOTS[1]) for p, q in slots]
    tall = [(36.0, 46.9), (y0, 35.0)]
    wall_holes = holes + [shapely.box(s0, p, s1, q) for p, q in tall]
    cut_wall(m, a, c, foot + FOOT, TOP, wall_holes + ([door] if door is not None else []), depth=0, **B)
    t, o, _ = axes(a, c)
    for h, d in [(h, 2.0) for h in holes] + [(shapely.box(s0, *[tall[0][0]], s1, tall[0][1]), 1.35), (shapely.box(s0, tall[1][0], s1, tall[1][1]), deep)]:
        x0, v0, x1, v1 = h.bounds
        p0, p1 = np.asarray(a) + t * x0, np.asarray(a) + t * x1
        i0, i1 = p0 - o * d, p1 - o * d
        wall(m, p0, i0, v0, v1, ao=0.62, **B)
        wall(m, i1, p1, v0, v1, ao=0.62, **B)
        m.flat([up(p0, v0), up(p1, v0), up(i1, v0), up(i0, v0)], [(0, 1, 2, 3)], color=(150, 136, 120), ao=0.8)
        m.flat([up(p0, v1), up(p1, v1), up(i1, v1), up(i0, v1)], [(3, 2, 1, 0)], color=BROWN, ao=0.35)
    for p, q in slots:
        opening(m, a, c, p, q, *SLOTS, [(SLOTS[0] + 0.15, SLOTS[1] - 0.45)], 2.0, glass)
    opening(m, a, c, s0, s1, 36.0, 46.9, UPPER, 1.35, glass)
    opening(m, a, c, s0, s1, y0, 35.0, LOWER, deep, glass)


def tower(m, f):
    glass = ribbon(m)
    ring = rect(-31, -19.5, 31, 19.5)
    long_slots = [(7.8, 18.9), (19.8, 26.7), (27.3, 35.6), (36.3, 43.0), (43.9, 55.0)]
    short = [(9.7, 18.6), (19.6, 23.4), (24.4, 32.4)]
    south, east, north, west = (side(ring, i) for i in range(4))
    tower_side(m, *south, long_slots, 7.8, 55.0, glass)
    tower_side(m, *north, [(62 - q, 62 - p) for p, q in long_slots[::-1]], 7.0, 54.2, glass, deep=3.2, door=shapely.box(20.0, 0.0, 42.0, 5.4))
    tower_side(m, *east, [(7.2, 15.6), (16.6, 21.4), (22.4, 30.4)], 7.2, 30.4, glass)
    tower_side(m, *west, short, 9.7, 32.4, glass)
    # The way in from Poplar Avenue: a deep porch with a glass wall.
    lobby = m.glazing(2.2, 5.2, 2.05, 4.9, recess=0.05, mull=(0, 2.4), frame=(70, 66, 60), glass=(60, 72, 78), mirror=0.3, use=CIVIC, shop=True, level=0.02, cool=0.3)
    wall(m, (11, 14.5), (-11, 14.5), 0.1, 5.4, part=lobby, rows=1, color=(80, 76, 70), mat=METAL)
    for u, d in ((11, -1), (-11, 1)):
        wall(m, *(((11, 19.5), (11, 14.5)) if d < 0 else ((-11, 14.5), (-11, 19.5))), 0, 5.4, ao=0.6, **B)
    soffit(m, rect(-11, 14.5, 11, 19.5), 5.4, color=(170, 160, 146), ao=0.5)
    lid(m, rect(-11, 14.5, 11, 19.6), 0.12, color=PAVER, mat=BRICK, ao=0.7)
    for u in (-5.5, 0.0, 5.5):
        blk(m, u - 0.6, u + 0.6, 18.0, 19.4, 0.1, 5.4, **B)
        f.box((u + 2.75, 5.36, -16.5), (0.9, 0.05, 0.9), color=(250, 236, 210), mat=LAMP, light=1.2, prog=WITH_POWER)
    roof(m, ring, 58.2, parapet=1.1, thick=0.6, color=MEMBRANE, wall_color=BROWN, mat=BRICK, coping=(196, 188, 176))
    for u0, u1, v0, v1, h, c in ((-9.0, 14.5, -8.0, 14.0, 62.8, MEMBRANE), (-29.0, -20.5, 3.0, 13.0, 60.8, STEEL), (16.5, 28.0, -11.5, -4.5, 60.9, STEEL), (16.0, 26.0, 9.0, 14.0, 60.9, STEEL), (-20.0, -14.0, -13.5, -9.0, 60.4, STEEL)):
        blk(m, u0, u1, v0, v1, 58.2, h, **(B if h > 62 else dict(color=c, mat=PAINT)))
        lid(m, rect(u0 + 0.3, v0 + 0.3, u1 - 0.3, v1 - 0.3), h + 0.01, color=c)
    equipment(f, rect(-30, -19, 30, 19), 58.2, seed=21, density=0.7, keep=[rect(-9, -8, 14.5, 14), rect(-29, 3, -20.5, 13), rect(16, -11.5, 28, 14)])
    for p, h in (((-4.0, 10.0), 8.5), ((6.0, 3.0), 6.0), ((24.0, 12.0), 4.5), ((-26.0, 11.0), 5.0)):
        f.tube([up(p, 60.5), up(p, 62.8 + h)], [0.05, 0.025], sides=5, color=(170, 172, 172), mat=PAINT)


def forecourt(m, f):
    """Red paving, a triangular skylight and round planters towards Poplar Avenue; cooling towers east of the tower."""
    kw = dict(color=PAVER, mat=BRICK)
    lid(m, rect(-12.0, 19.6, 12.0, 30.5), 0.20, **kw)
    lid(m, shapely.Polygon([(-13, -19.5), (13, -19.5), (13, -29), (4, -34), (4, -52), (-4, -52), (-4, -34), (-13, -29)]), 0.22, **kw)
    m.flat([up((-3.2, 21.0), 0.5), up((3.2, 21.0), 0.5), up((0.0, 29.3), 0.5), up((0, 23.6), 1.9)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], color=(120, 146, 152), mat=GLASS)
    for u, v, r in ((-7.0, 25.2, 2.1), (6.8, 25.2, 2.1), (-29.0, 27.5, 2.2), (27.0, 27.5, 2.2), (35.6, 15.4, 2.6), (27.5, -27.8, 2.4)):
        m.lathe([(r, -0.5), (r, 0.85), (r - 0.28, 0.85), (r - 0.28, 0.55), (0, 0.65)], center=up((u, v), 0), sides=18, color=(186, 178, 164), mat=CONCRETE)
        m.lathe([(r - 0.35, 0.6), (r * 0.7, 1.15), (0, 1.35)], center=up((u, v), 0), sides=10, color=(70, 84, 52), mat=PLANTING)
    link = shapely.Polygon([(31, 12), (40.5, 12), (49, 3.5), (49, -8), (58.5, -8), (75.5, 9), (75.5, -4.5), (69.5, -4.5), (61, -13.2), (31, -13.2)])
    m.prism(link, FOOT - 3, 6.8, top=False, **B)
    lid(m, link.buffer(-0.35), 6.3, color=(206, 208, 206))
    lid(m, link.difference(link.buffer(-0.35)), 6.8, color=(190, 182, 170))
    r = np.asarray(shapely.geometry.polygon.orient(link.buffer(-0.35)).exterior.coords)
    for p, q in zip(r[1:], r):
        wall(m, p, q, 6.3, 6.8, color=BROWN, ao=0.8)
    yard = shapely.LineString([(49.5, 10.5), (66.5, 10.5)]).buffer(4.0, 6)
    m.prism(yard.difference(yard.buffer(-0.3)), -4, 3.0, color=(196, 190, 178), mat=CONCRETE)
    lid(m, yard.buffer(-0.3), 0.6, color=(120, 118, 114))
    for k in range(3):
        for v, r, h in ((7.6, 2.2, 3.6), (12.4, 1.7, 3.2)):
            u = 51.2 + 6.8 * k
            blk(m, u - r, u + r, v - r * 0.95, v + r * 0.95, 0.6, h - 0.5, color=(182, 186, 186), mat=PAINT)
            m.lathe([(r * 0.9, 0), (r * 0.84, 0.6), (r * 0.74, 0.6), (r * 0.6, 0.15), (0, 0.15)], center=up((u, v), h - 0.5), sides=14, color=(160, 164, 164), mat=PAINT)


def slot_front(m, a, c, slots, bands, y0, y1, glass, kw):
    """Blank jail wall with one row of deep slots over ribbons of glass."""
    s0, s1 = slots[0][0], slots[-1][1]
    holes = [shapely.box(p, 16.9, q, 18.9) for p, q in slots]
    cut_wall(m, a, c, y0, y1, holes, depth=1.2, behind=dict(part=glass, rows=1, color=(150, 160, 164), mat=METAL, ao=0.6), **kw)
    t, o, _ = axes(a, c)
    for g0, g1 in bands:
        p, q = np.asarray(a) + t * s0, np.asarray(a) + t * s1
        wall(m, p, q, g0, g1, 0.02, part=glass, rows=1, color=(150, 160, 164), mat=METAL)


def jail():
    m, f = pair("jail")
    glass = ribbon(m, use=HOSPITAL, level=0.010)
    low = -3.0
    ring = rect(-69.5, -29.5, 13.5, 37.3)
    south, east, north, west = (side(ring, i) for i in range(4))
    bands = [(14.5, 15.6), (11.3, 12.3), (8.0, 9.0)]
    slot_front(m, *north, [(8 + 12.6 * k, 19.6 + 12.6 * k) for k in range(5)], bands, low, 26.1, glass, B)
    slot_front(m, *south, [(10 + 12.6 * k, 21.6 + 12.6 * k) for k in range(5)], bands, low, 26.1, glass, B)
    slot_front(m, *east, [(43.6, 48.4), (49.2, 54.4), (55.2, 60.6)], bands[:1], low, 26.1, glass, B)
    wall(m, *west, low, 26.1, **B)
    yard = rect(-57, 10.5, 11.8, 33.8)
    chamfer = shapely.Polygon([(-57, 33.8), (11.8, 33.8), (11.8, 10.5), (-51, 10.5), (-57, 16.5)])
    lid(m, shapely.Polygon(grow(ring, -0.6)).difference(chamfer), 25.4, color=(222, 212, 196))
    cap(m, ring, 26.1, 0.6, color=(196, 186, 172))
    for p, q in zip(grow(ring, -0.6), np.roll(grow(ring, -0.6), -1, 0)):
        wall(m, q, p, 25.4, 26.1, color=BROWN, mat=BRICK, ao=0.8)
    # Exercise yards on the roof, covered with netting on steel beams.
    r = np.asarray(shapely.geometry.polygon.orient(chamfer).exterior.coords)
    for p, q in zip(r[1:], r):
        wall(m, p, q, 17.5, 25.5, ao=0.6, **B)
    lid(m, chamfer, 17.6, color=(150, 146, 140), mat=CONCRETE, ao=0.55)
    lid(m, chamfer, 24.7, color=(92, 98, 104), mat=LATTICE)
    for k in range(8):
        u = -50 + 8.6 * k
        m.box((u, 24.75, -(22.2)), (0.45, 0.5, 23.0), color=(110, 112, 114), mat=PAINT)
    for v in (17.0, 25.0):
        m.box(((-57 + 11.8) / 2, 24.8, -v), (68.5, 0.35, 0.3), color=(110, 112, 114), mat=PAINT)
    for u0, u1, v0, v1, h, c in ((-35.5, -22.0, -2.0, 9.6, 29.7, (222, 212, 196)), (-49.0, -11.0, -9.4, -4.6, 27.8, STEEL), (-22.5, -15.0, 10.5, 17.0, 30.2, (222, 212, 196)), (-64.0, -50.0, -1.0, 5.5, 27.3, STEEL), (-14.0, -7.0, 4.0, 11.5, 27.8, STEEL), (2.0, 10.0, 0.0, 9.5, 26.8, STEEL)):
        blk(m, u0, u1, v0, v1, 25.4, h, color=c, mat=PAINT if c is STEEL else BRICK)
    equipment(f, rect(-68, -28, 12, 9), 25.4, seed=33, density=0.6, keep=[rect(-64, -10, -7, 11)])
    # Coils of razor wire along the parapet.
    for i in range(4):
        a, c = side(grow(ring, -0.3), i)
        wall(f, a, c, 26.1, 26.75, color=(170, 174, 176), mat=LATTICE)
        wall(f, c, a, 26.1, 26.75, color=(170, 174, 176), mat=LATTICE)
    # Stair tower with a sloping top on the east side.
    m.flat([up(p, y) for p, y in (((13.5, -2.2), 26.0), ((18.2, -2.2), 23.4), ((18.2, 13.4), 23.4), ((13.5, 13.4), 26.0))], [(0, 1, 2, 3)], color=(196, 170, 138), mat=METAL)
    for a, c, h0, h1 in (((13.5, -2.2), (18.2, -2.2), 26.0, 23.4), ((18.2, 13.4), (13.5, 13.4), 23.4, 26.0)):
        m.flat([up(a, low), up(c, low), up(c, h1), up(a, h0)], [(0, 1, 2, 3)], **B)
    wall(m, (18.2, -2.2), (18.2, 13.4), low, 23.4, **B)
    # The later east wing: tan brick with pale courses, grey metal above.
    link = shapely.box(13.5, -28.3, 31, 37.2)
    m.prism(link, low, 7.6, top=False, **T)
    lid(m, link, 7.2, color=MEMBRANE)
    wing = shapely.Polygon([(30.5, -42), (42, -42), (42, -46.3), (66, -46.3), (66, -34), (70, -34), (70, -30), (77.7, -30), (77.7, 41.5), (66, 41.5), (66, 46), (42.5, 46), (42.5, 38), (30.5, 38)])
    ring2 = np.asarray(shapely.geometry.polygon.orient(wing).exterior.coords)[:-1]
    m.prism(wing, low, 11.1, top=False, **T)
    lid(m, wing.buffer(-0.4, join_style="mitre"), 10.75, color=MEMBRANE)
    cap(m, ring2, 11.1, 0.4, color=STRIPE)
    for y in (1.6, 3.1, 7.4, 8.9, 10.3):
        for i in range(len(ring2)):
            rails(m, tuple(ring2[i]), tuple(ring2[(i + 1) % len(ring2)]), [y], 0.24, 0.03, color=STRIPE, mat=BRICK, under=False)
    up_ring = rect(30.6, -13.2, 77.6, 17.6)
    for i in range(4):
        wall(m, *side(up_ring, i), 10.75, 16.9, **G)
    roof(m, up_ring, 16.4, 0.5, 0.4, color=MEMBRANE, wall_color=STEEL)
    louvre = dict(color=(120, 126, 134), mat=CORRUGATED)
    for k in range(4):
        blk(f, 36 + 9.0 * k, 42 + 9.0 * k, 17.6, 17.66, 11.6, 15.6, skip="sb", **louvre)
    # Bays of grey panels with windows over and under them, on the car park side.
    a, c = (77.7, -30.0), (77.7, 41.5)
    strip = m.glazing(1.4, 1.5, 1.3, 1.3, recess=0.05, frame=(90, 96, 102), glass=(60, 78, 90), mirror=0.35, use=CIVIC)
    for k in range(3):
        s = 34.5 + 8.6 * k
        p, q = (77.7, a[1] + s), (77.7, a[1] + s + 7.6)
        wall(m, p, q, 4.0, 9.8, 0.10, **G)
        for y0, y1 in ((2.9, 4.0), (8.3, 9.5)):
            wall(m, p, q, y0, y1, 0.14, part=strip, rows=1, color=(90, 96, 102), mat=METAL)
    # Public entrance: a glass corner under a winged roof, with a panel of white metal before it.
    hall = m.glazing(1.9, 3.2, 1.8, 3.05, recess=0.05, mull=(0, 1.6), frame=(60, 70, 76), glass=(50, 70, 80), mirror=0.35, use=CIVIC, shop=True, level=0.02)
    for p, q in (((70.5, 41.5), (70.5, 45.5)), ((70.5, 45.5), (58, 45.5)), ((58, 46.0), (58, 45.5))):
        wall(m, p, q, 0.0, 9.6, 0.05, part=hall, rows=3, color=(60, 70, 76), mat=METAL)
    m.prism(shapely.Polygon([(55, 39), (73.5, 39), (73.5, 49.5), (55, 47.5)]), 9.7, 10.4, bottom=True, color=(206, 212, 216), mat=METAL)
    blk(m, 57.0, 69.5, 47.2, 47.6, 3.2, 7.6, skip="", color=(220, 224, 226), mat=CLADDING)
    for u in (57.6, 68.9):
        f.beam(up((u, 47.4), -1.6), up((u, 47.4), 3.2), 0.25, 0.25, up=(1, 0, 0), color=(200, 204, 206), mat=PAINT)
    # Kitchens and stores on the far side.
    high = shapely.union_all([shapely.box(77.7, 0, 121.8, 13.8), shapely.box(77.7, -6, 100, 0.1), shapely.box(77.7, -14, 92.5, -5.9)])
    flat = shapely.Polygon([(75, -28), (87, -38.5), (87, -45), (107, -45), (107, -30), (121.8, -30), (121.8, 0), (75, 0)]).difference(high)
    for g, h, kw in ((high, 8.1, G), (flat, 4.2, T)):
        m.prism(g, low, 3.6 if g is high else h, top=False, **T)
        if g is high:
            m.prism(g, 3.6, h, top=False, **G)
        lid(m, g.buffer(-0.4, join_style="mitre"), h - 0.35, color=(152, 128, 112))
        lid(m, g.difference(g.buffer(-0.4, join_style="mitre")), h, color=(206, 200, 190))
    for k in range(3):
        blk(f, 104.5 + 5.6 * k, 109.0 + 5.6 * k, 13.8, 13.86, 4.2, 6.9, skip="sb", **louvre)
        blk(f, 121.8, 121.86, 1.4 + 4.0 * k, 4.8 + 4.0 * k, 4.2, 6.9, skip="wb", **louvre)
    blk(m, 105, 120, 2.0, 11.0, 7.75, 9.3, color=(196, 200, 200), mat=PAINT)
    # Sally port and dock towards Poplar and Washington.
    blk(m, -17.5, 13.5, 37.2, 46.2, low, 5.2, **B)
    lid(m, rect(-17.2, 37.4, 13.2, 45.9), 5.22, color=MEMBRANE)
    plans = [ring, ring2, list(np.asarray(high.exterior.coords)[:-1]), rect(75, -45, 121.8, 0), rect(13.5, -28.3, 31, 37.2), rect(-17.5, 37.2, 13.5, 46.2)]
    return m, f, plans


def build(m, f):
    tower(m, f)
    forecourt(m, f)
    jm, jf, plans = jail()
    u, v, y = 153.1, -15.8, -5.0
    turned(m, jm, u, v, 0, y)
    turned(f, jf, u, v, 0, y)
    move = lambda r: [(p[0] + u, p[1] + v) for p in r]
    return dict(places={"cjc_tower": (rect(-31, -19.5, 31, 19.5), 59.3), "poplar201": (move(rect(-69.5, -29.5, 77.7, 41.5)), 21.1, -5.0)}, extra=[move(r) for r in plans] + [rect(31, -13.2, 75.5, 12), rect(45, 5, 71, 15)])
