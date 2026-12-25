"""201 Poplar, the Criminal Justice Center of 1981: a broad brown tower for courts and offices, and the jail behind it.

Blank brick frames each side of the tower round deep openings with ribbons of pale glass. Heights of the ribbons and the
split of the top row were measured in a photograph of the south front and scaled to the lidar height of the roof.
"""
import numpy as np
import shapely

from classic import turned
from kit import *

BROWN = (148, 131, 114)
TAN = (172, 149, 121)
STRIPE = (204, 190, 164)
STEEL = (192, 202, 210)
B = dict(color=BROWN, mat=BRICK)
T = dict(color=TAN, mat=BRICK)
G = dict(color=STEEL, mat=CLADDING)
PAVER = (150, 106, 88)
AT = (153.1, -15.8)  # the jail's own zero, 5 m lower on the slope

TOP = 59.3
SLOTS = (48.4, 50.6)  # the split row on top
BODY = (-32.1, -20.3, 33.3, 20.3)  # outline of the court tower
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
    ring = rect(*BODY)
    mid, south_, north_ = (BODY[0] + BODY[2]) / 2, BODY[1], BODY[3]
    # The slots were read off a photograph as shares of the front, here in metres of the length the lidar gives.
    long_ = lambda x: x * (BODY[2] - BODY[0]) / 62
    short = lambda x: x * (north_ - south_) / 39
    row = [(long_(p), long_(q)) for p, q in ((7.8, 18.9), (19.8, 26.7), (27.3, 35.6), (36.3, 43.0), (43.9, 55.0))]
    n = BODY[2] - BODY[0]
    south, east, north, west = (side(ring, i) for i in range(4))
    tower_side(m, *south, row, long_(7.8), long_(55.0), glass)
    tower_side(m, *north, [(n - q, n - p) for p, q in row[::-1]], long_(7.0), long_(54.2), glass, deep=3.2, door=shapely.box(n / 2 - 11, 0.0, n / 2 + 11, 5.4))
    tower_side(m, *east, [(short(p), short(q)) for p, q in ((7.2, 15.6), (16.6, 21.4), (22.4, 30.4))], short(7.2), short(30.4), glass)
    tower_side(m, *west, [(short(p), short(q)) for p, q in ((9.7, 18.6), (19.6, 23.4), (24.4, 32.4))], short(9.7), short(32.4), glass)
    # The way in from Poplar Avenue: a deep porch with a glass wall.
    lobby = m.glazing(2.2, 5.2, 2.05, 4.9, recess=0.05, mull=(0, 2.4), frame=(70, 66, 60), glass=(60, 72, 78), mirror=0.3, use=OFFICE + ONE_ROOM, shop=True, level=0.02, cool=0.3)
    back = north_ - 5
    wall(m, (mid + 11, back), (mid - 11, back), 0.1, 5.4, part=lobby, rows=1, color=(80, 76, 70), mat=METAL)
    wall(m, (mid + 11, north_), (mid + 11, back), 0, 5.4, ao=0.6, **B)
    wall(m, (mid - 11, back), (mid - 11, north_), 0, 5.4, ao=0.6, **B)
    soffit(m, rect(mid - 11, back, mid + 11, north_), 5.4, color=(170, 160, 146), ao=0.5)
    lid(m, rect(mid - 11, back, mid + 11, north_ + 0.1), 0.12, color=PAVER, mat=BRICK, ao=0.7)
    for u in (-5.5, 0.0, 5.5):
        blk(m, mid + u - 0.6, mid + u + 0.6, north_ - 1.5, north_ - 0.1, 0.1, 5.4, **B)
        f.box((mid + u + 2.75, 5.36, -(north_ - 3)), (0.9, 0.05, 0.9), color=(250, 236, 210), mat=LAMP, light=1.2, prog=WITH_POWER)
    roof(m, ring, 58.2, parapet=1.1, thick=0.6, color=MEMBRANE, wall_color=BROWN, mat=BRICK, coping=(196, 188, 176))
    plant = [(-5.9, -4.3, 15.2, 13.3, 62.75), (-27.7, 6.9, -11.6, 11.6, 60.8), (12.8, -11.8, 28.4, -6.3, 60.8), (15.2, 6.8, 28.4, 11.6, 60.8)]
    for *q, h in plant:
        q = rect(*q)
        blk(m, q[0][0], q[2][0], q[0][1], q[2][1], 58.2, h, **(B if h > 62 else dict(color=STEEL, mat=PAINT)))
        lid(m, grow(q, -0.3), h + 0.01, color=MEMBRANE if h > 62 else STEEL)
    equipment(f, rect(-30, -18, 31, 18), 58.2, seed=21, density=0.4, big=False, keep=[rect(*q[:4]) for q in plant])
    for p, h in (((-4.0, 10.0), 8.5), ((6.0, 3.0), 6.0), ((24.0, 9.5), 4.5), ((-24.0, 9.5), 5.0)):
        f.tube([up(p, 60.5), up(p, 62.8 + h)], [0.05, 0.025], sides=5, color=(170, 172, 172), mat=PAINT)


def slopes_(m):
    """Towards Washington Avenue the base runs out in two long brick slopes with the lower entrance between them."""
    top = lambda u, v: 0.8 + (v + 40) * 0.2735
    south_ = BODY[1]
    west = Polygon([(-12.0, south_), (-12.2, -28.0), (-13.9, -34.0), (-13.4, -42.4), (-5.9, -42.4), (-5.9, south_)])
    east = Polygon([(14.0, south_), (6.8, south_), (6.8, -42.4), (14.2, -42.4), (14.9, -34.0), (14.3, -28.0)])
    for g in (west, east):
        r = [tuple(q) for q in np.asarray(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]]
        for a, c in zip(r, r[1:] + r[:1]):
            if a[1] == c[1] == south_:
                continue
            m.flat([up(a, FOOT), up(c, FOOT), up(c, top(*c)), up(a, top(*a))], [(0, 1, 2, 3)], **B)
        lid(m, r, top, **B)
    # The same slope goes on as a roof over the doors.
    v = -26.6
    q = rect(-5.9, v, 6.8, south_)
    lid(m, q, top, **B)
    m.flat([up(p, y) for p, y in ((q[0], 3.3), (q[1], 3.3), (q[1], top(*q[1])), (q[0], top(*q[0])))], [(0, 1, 2, 3)], **B)
    soffit(m, q, 3.3, color=(168, 158, 144), ao=0.45)
    glass = m.glazing(2.1, 3.2, 1.95, 3.0, recess=0.05, mull=(0, 2.2), frame=(70, 66, 60), glass=(60, 72, 78), mirror=0.3, use=OFFICE + ONE_ROOM, shop=True, level=0.02, cool=0.3)
    wall(m, (-5.9, -22.0), (6.8, -22.0), 0.1, 3.3, part=glass, cols=6, rows=1, color=(80, 76, 70), mat=METAL, ao=0.8)


def forecourt(m, f):
    """A triangular skylight and round planters towards Poplar Avenue; the link to the jail and its cooling towers."""
    m.flat([up((-3.2, 21.6), 0.5), up((3.2, 21.6), 0.5), up((0.0, 29.3), 0.5), up((0, 23.9), 1.9)], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], color=(120, 146, 152), mat=GLASS)
    for u, v, r in ((-7.0, 25.0, 2.1), (6.8, 25.0, 2.1), (-29.0, 27.5, 2.2), (27.0, 27.4, 2.2), (35.9, 15.4, 2.6), (27.4, -28.0, 2.4)):
        m.lathe([(r, -0.5), (r, 0.85), (r - 0.28, 0.85), (r - 0.28, 0.55), (0, 0.65)], center=up((u, v), 0), sides=18, color=(186, 178, 164), mat=CONCRETE)
        bush(m, (u, v), 0.5, r - 0.42, 0.75, seed=int(u), color=(62, 78, 46), sides=15, sprays=0)
        for k in range(7):
            q = 0.62 * r * np.array([np.cos(k * 0.9 + u), np.sin(k * 0.9 + u)])
            bush(f, (u + q[0], v + q[1]), 0.55, 0.42, 0.6 + 0.1 * (k % 3), seed=k + int(u), color=(62, 78, 46), sprays=40)
    link = Polygon([(33.0, 12.6), (42.3, 12.6), (51.0, 4.0), (51.0, -6.9), (60.2, -6.9), (80.0, 12.6), (85.4, 12.6), (85.4, -2.7), (72.5, -2.7), (62.8, -12.4), (33.0, -12.4)])
    m.prism(link, FOOT - 3, 6.7, top=False, **B)
    inner = link.buffer(-0.45, join_style="mitre")
    lid(m, inner, 5.55, color=(206, 208, 206))
    lid(m, link.difference(inner), 6.7, color=(190, 182, 170))
    r = np.asarray(shapely.geometry.polygon.orient(inner).exterior.coords)
    for p, q in zip(r[1:], r):
        wall(m, p, q, 5.55, 6.7, color=BROWN, ao=0.8)
    yard = shapely.LineString([(50.5, 10.2), (66.0, 10.2)]).buffer(4.0, 6).difference(link.buffer(0.6))
    m.prism(yard.difference(yard.buffer(-0.3)), -4, 2.4, color=(196, 190, 178), mat=CONCRETE)
    lid(m, yard.buffer(-0.3), 0.4, color=(120, 118, 114))
    for k in range(3):
        for v, r, h in ((7.9, 2.0, 2.7), (12.0, 1.5, 2.3)):
            u = 51.8 + 6.2 * k
            blk(m, u - r, u + r, v - r * 0.95, v + r * 0.95, 0.4, h - 0.5, color=(182, 186, 186), mat=PAINT)
            m.lathe([(r * 0.9, 0), (r * 0.84, 0.6), (r * 0.74, 0.6), (r * 0.6, 0.15), (0, 0.15)], center=up((u, v), h - 0.5), sides=14, color=(160, 164, 164), mat=PAINT)
    # Transformers in the court behind them.
    for u in (53.8, 57.6):
        blk(m, u - 1.3, u + 1.3, -5.0, -3.0, -1.0, 2.6, color=(132, 140, 134), mat=PAINT)
        for d in (-0.7, 0.0, 0.7):
            f.tube([up((u + d, -4.0), 2.6), up((u + d, -4.0), 4.1)], [0.12, 0.06], sides=6, color=(170, 150, 134), mat=PAINT)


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
    ring = rect(-67.8, -27.0, 13.3, 37.8)
    south, east, north, west = (side(ring, i) for i in range(4))
    bands = [(14.5, 15.6), (11.3, 12.3), (8.0, 9.0)]
    slot_front(m, *north, [(7.4 + 12.4 * k, 18.8 + 12.4 * k) for k in range(5)], bands, low, 25.95, glass, B)
    slot_front(m, *south, [(9.6 + 12.4 * k, 21.0 + 12.4 * k) for k in range(5)], bands, low, 25.95, glass, B)
    slot_front(m, *east, [(42.4, 47.2), (48.0, 53.2), (54.0, 59.4)], bands[:1], low, 25.95, glass, B)
    wall(m, *west, low, 25.95, **B)
    chamfer = Polygon([(-45.1, 36.5), (11.7, 36.5), (11.7, 15.2), (-39.6, 15.2), (-45.1, 20.8)])
    inner = grow(ring, -0.6)
    # The roof lies a little lower on the north side.
    for part, y in ((shapely.box(-90, -40, 30, -2), 25.4), (shapely.box(-90, -2, 30, 50), 24.75)):
        lid(m, Polygon(inner).intersection(part).difference(chamfer), y, color=(222, 212, 196))
    wall(m, (12.7, -2), (-67.2, -2), 24.75, 25.4, color=(200, 190, 176))
    cap(m, ring, 25.95, 0.6, color=(196, 186, 172))
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        wall(m, q, p, 24.75, 25.95, color=BROWN, mat=BRICK, ao=0.8)
    # A lift tower on the west side, where the link from the courts arrives.
    blk(m, -71.9, -67.8, 5.0, 12.6, low, 24.2, skip="be", **B)
    lid(m, rect(-71.9, 5.0, -67.8, 12.6), 24.22, color=(206, 200, 190))
    # Exercise yards on the roof, covered with netting on steel beams.
    r = np.asarray(shapely.geometry.polygon.orient(chamfer).exterior.coords)
    for p, q in zip(r[1:], r):
        wall(m, p, q, 17.7, 24.76, ao=0.6, **B)
    lid(m, chamfer, 17.8, color=(150, 146, 140), mat=CONCRETE, ao=0.55)
    lid(m, chamfer, 24.74, color=(92, 98, 104), mat=LATTICE)
    for k in range(7):
        u = -38.5 + 7.6 * k
        m.box((u, 24.75, -25.9), (0.45, 0.5, 21.0), color=(110, 112, 114), mat=PAINT)
    for v in (21.5, 29.0):
        m.box(((-45.1 + 11.7) / 2, 24.8, -v), (56.5, 0.35, 0.3), color=(110, 112, 114), mat=PAINT)
    cream = (222, 212, 196)
    plant = [(-34.6, 0.3, -22.4, 8.9, 29.6, cream), (-43.2, -5.8, -11.0, -3.3, 27.7, STEEL), (-22.2, 12.4, -16.0, 15.2, 30.1, cream), (-55.1, 0.4, -48.3, 3.1, 27.4, STEEL), (-46.7, 6.6, -39.8, 8.9, 27.2, STEEL), (-9.7, 3.2, -3.0, 6.4, 27.2, STEEL), (4.3, 1.6, 7.3, 11.2, 26.6, STEEL)]
    for u0, v0, u1, v1, h, c in plant:
        blk(m, u0, u1, v0, v1, 24.7, h, color=c, mat=PAINT if c is STEEL else BRICK)
    equipment(f, rect(-66, -25, 12, -7), 25.4, seed=33, density=0.35, big=False)
    # Coils of razor wire along the parapet.
    for i in range(4):
        a, c = side(grow(ring, -0.3), i)
        wall(f, a, c, 25.95, 26.6, color=(170, 174, 176), mat=LATTICE)
        wall(f, c, a, 25.95, 26.6, color=(170, 174, 176), mat=LATTICE)
    # Stair tower with a sloping top on the east side.
    e0, e1, n0, n1 = 13.3, 17.6, 1.4, 9.4
    m.flat([up(p, y) for p, y in (((e0, n0), 25.4), ((e1, n0), 23.6), ((e1, n1), 23.6), ((e0, n1), 25.4))], [(0, 1, 2, 3)], color=(196, 170, 138), mat=METAL)
    for a, c, h0, h1 in (((e0, n0), (e1, n0), 25.4, 23.6), ((e1, n1), (e0, n1), 23.6, 25.4)):
        m.flat([up(a, low), up(c, low), up(c, h1), up(a, h0)], [(0, 1, 2, 3)], **B)
    wall(m, (e1, n0), (e1, n1), low, 23.6, **B)
    # The later east wing: tan brick with pale courses, grey metal above. A lower part joins it to the jail.
    for v0, v1, h in ((-26.2, 7.8, 7.75), (7.8, 29.8, 3.35), (29.8, 36.0, 6.65)):
        m.prism(shapely.box(13.3, v0, 31.3, v1), low, h, top=False, **T)
        lid(m, rect(13.3, v0, 31.3, v1), h, color=MEMBRANE)
    wing = Polygon([(31.3, -38.6), (43.9, -38.6), (43.9, -45.7), (63.9, -45.7), (63.9, -33.4), (69.2, -33.4), (69.2, -26.7), (76.1, -26.7), (76.1, 38.6), (65.2, 38.6), (65.2, 46.0), (43.3, 46.0), (43.3, 36.0), (31.3, 36.0)])
    ring2 = np.asarray(shapely.geometry.polygon.orient(wing).exterior.coords)[:-1]
    m.prism(wing, low, 11.0, top=False, **T)
    lid(m, wing.buffer(-0.4, join_style="mitre"), 10.7, color=MEMBRANE)
    cap(m, ring2, 11.0, 0.4, color=STRIPE)
    for y in (1.6, 3.1, 7.4, 8.9, 10.2):
        for i in range(len(ring2)):
            rails(m, tuple(ring2[i]), tuple(ring2[(i + 1) % len(ring2)]), [y], 0.24, 0.03, color=STRIPE, mat=BRICK, under=False)
    up_ring = rect(37.6, -10.8, 74.2, 15.6)
    for i in range(4):
        wall(m, *side(up_ring, i), 10.7, 16.8, **G)
    roof(m, up_ring, 16.3, 0.5, 0.4, color=MEMBRANE, wall_color=STEEL)
    # Cooling units stand behind a screen on its west side.
    blk(m, 32.8, 33.2, -10.8, 15.6, 10.7, 16.7, **G)
    for v in (-6.5, 2.4, 11.3):
        blk(m, 34.0, 36.9, v - 3.2, v + 3.2, 10.7, 15.2, color=(150, 154, 156), mat=PAINT)
        for d in (-1.6, 1.6):
            f.lathe([(1.15, 0), (1.1, 0.5), (0.95, 0.5), (0.9, 0.1), (0, 0.1)], center=up((35.45, v + d), 15.2), sides=12, color=(96, 100, 102), mat=PAINT)
    louvre = dict(color=(120, 126, 134), mat=CORRUGATED)
    for k in range(4):
        blk(f, 39.5 + 8.6 * k, 45.2 + 8.6 * k, 15.6, 15.66, 11.6, 15.6, skip="sb", **louvre)
    # Bays of grey panels with windows over and under them, on the car park side.
    a, c = (76.1, -26.7), (76.1, 38.6)
    strip = m.glazing(1.4, 1.5, 1.3, 1.3, recess=0.05, frame=(90, 96, 102), glass=(60, 78, 90), mirror=0.35, use=CIVIC)
    for k in range(3):
        s = 32.0 + 8.6 * k
        p, q = (76.1, a[1] + s), (76.1, a[1] + s + 7.6)
        wall(m, p, q, 4.0, 9.8, 0.10, **G)
        for y0, y1 in ((2.9, 4.0), (8.3, 9.5)):
            wall(m, p, q, y0, y1, 0.14, part=strip, rows=1, color=(90, 96, 102), mat=METAL)
    # Public entrance: a glass corner under a deep pale fascia. A curved shield of white metal wraps round it over the doors.
    hall = m.glazing(1.9, 3.2, 1.8, 3.05, recess=0.05, mull=(0, 1.6), frame=(60, 70, 76), glass=(50, 70, 80), mirror=0.35, use=OFFICE + ONE_ROOM, shop=True, level=0.02)
    for p, q in (((65.2, 38.6), (65.2, 46.0)), ((65.2, 46.0), (47.0, 46.0))):
        wall(m, p, q, -2.0, 9.4, 0.04, part=hall, rows=3, color=(60, 70, 76), mat=METAL)
    white = dict(color=(214, 218, 220), mat=CLADDING)
    m.prism(Polygon([(46.0, 38.6), (66.2, 38.6), (66.2, 47.0), (46.0, 46.6)]), 9.4, 11.35, bottom=True, **white)
    shield = [(65.3, 40.6), (66.0, 41.6), (66.4, 43.2), (66.1, 44.9), (65.0, 46.3), (62.9, 47.2), (59.5, 47.8), (55.0, 48.0), (50.0, 47.6), (46.2, 46.7)]
    for a, c in zip(shield, shield[1:]):
        wall(m, a, c, 1.7, 6.7, **white)
        wall(m, c, a, 1.7, 6.7, 0.2, ao=0.6, **white)
    under = [(65.2, 40.6)] + shield + [(46.2, 46.0), (65.2, 46.0)]
    lid(m, under, 6.55, **white)
    soffit(m, under, 1.9, color=(190, 194, 196), ao=0.6)
    for p in ((66.0, 44.6), (61.2, 47.4), (54.0, 47.8)):
        f.beam(up(p, -2.2), up(p, 1.9), 0.25, 0.25, up=(1, 0, 0), color=(200, 204, 206), mat=PAINT)
    # Kitchens and stores on the far side, under roofs of brown gravel.
    shift = lambda pts: Polygon([(u - AT[0], v - AT[1]) for u, v in pts])
    high = shift([(230.9, -29.3), (243.9, -29.3), (243.9, -22.5), (250.0, -22.5), (250.0, -15.0), (262.0, -15.0), (262.0, -5.9), (230.9, -5.9)])
    flat = shift([(229.3, -41.5), (231.0, -41.9), (241.0, -50.8), (241.0, -57.2), (244.2, -57.2), (244.2, -60.0), (259.3, -60.0), (259.3, -57.0), (262.0, -57.0), (262.0, -45.0), (274.2, -45.0), (274.2, -4.6), (262.0, -4.6), (262.0, -5.9), (229.3, -5.9)]).difference(high)
    for g, h, kw in ((high, 8.0, G), (flat, 3.8, T)):
        m.prism(g, low, min(h, 3.8), top=False, **T)
        if g is high:
            m.prism(g, 3.8, h, top=False, **G)
        inner = g.buffer(-0.4, join_style="mitre")
        lid(m, inner, h - 0.4, color=(152, 128, 112))
        lid(m, g.difference(inner), h, color=(206, 200, 190))
        r = np.asarray(shapely.geometry.polygon.orient(inner).exterior.coords)
        for p, q in zip(r[1:], r):
            wall(m, p, q, h - 0.4, h, color=(190, 184, 174), ao=0.8)
    for u in (264.6, 268.2, 271.8):
        blk(m, u - 1.5 - AT[0], u + 1.5 - AT[0], -12.4 - AT[1], -8.8 - AT[1], 3.4, 7.4, color=(170, 174, 176), mat=PAINT)
    for k in range(4):
        blk(f, 80.0 + 7.4 * k, 84.6 + 7.4 * k, 9.9, 9.96, 4.4, 7.0, skip="sb", **louvre)
    for u, w in ((250.5, 4.0), (255.5, 4.0)):
        blk(m, u - w / 2 - AT[0], u + w / 2 - AT[0], -51.0 - AT[1], -48.4 - AT[1], 3.4, 5.1, color=(196, 200, 200), mat=PAINT)
    # Sally port and dock towards Poplar Avenue.
    for v0, v1, h in ((37.8, 40.4, 6.7), (40.4, 46.0, 3.55)):
        blk(m, -14.8, 17.3, v0, v1, low, h, skip="b", **B)
        lid(m, rect(-14.6, v0, 17.1, v1 - 0.2), h + 0.02, color=MEMBRANE)
    outline = lambda g: [tuple(q) for q in np.asarray(g.exterior.coords)[:-1]]
    plans = [ring, outline(wing), outline(high), rect(76.2, -44.2, 121.1, 11.2), rect(13.3, -26.2, 31.3, 36.0), rect(-14.8, 37.8, 17.3, 46.0), rect(-71.9, 5.0, -67.8, 12.6)]
    return m, f, plans


def build(m, f):
    tower(m, f)
    slopes_(m)
    forecourt(m, f)
    jm, jf, plans = jail()
    turned(m, jm, *AT, 0, -5.0)
    turned(f, jf, *AT, 0, -5.0)
    move = lambda r: [(p[0] + AT[0], p[1] + AT[1]) for p in r]
    return dict(places={"cjc_tower": (rect(*BODY), 59.3), "poplar201": (move(rect(-67.8, -27.0, 76.1, 38.6)), 21.0, -5.0)}, extra=[move(r) for r in plans] + [rect(33, -12.4, 85.4, 12.6), rect(46, 5, 71, 15), rect(-13.9, -42.4, 14.9, -20.3)])
