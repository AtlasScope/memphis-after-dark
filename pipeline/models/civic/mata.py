"""The bus station on North Main Street: a long brick house and a great sloping roof on rust red trusses.

Masses from lidar (2017). The east side, the south end, the bands of pale brick and the rows of three windows are measured
in a photograph of May 2025, scaled on the lidar roof; the front to Main Street is reconstructed from the same parts.
Zero is 69.3 m above sea level, the ground lies one to two and a half metres above it.
"""
from town import *

RED, PALE, TAN = (144, 94, 81), (190, 162, 132), (187, 155, 119)
RUST, STEEL = (126, 58, 48), (108, 128, 158)
BRICKS = dict(color=RED, mat=BRICK)
EAST, WEST, DOORS = -7.1, -20.9, -16.9
NORTH = 47.6
BANDS = [3.05, 4.5, 6.9, 7.5, 10.55, 11.6]


def striped(m, f, a, c, y0, y1, cells_=(), out=0.0, thick=(5.45, 9.6)):
    """A brick wall with its thin and its thick pale bands. cells_: [(y0, y1, marks)...] storeys with windows."""
    y = y0
    for lo, hi, marks in cells_:
        wall(m, a, c, y, lo, **BRICKS)
        cells(m, a, c, lo, hi, marks, **BRICKS)
        y = hi
    wall(m, a, c, y, y1, **BRICKS)
    holes = [(lo, hi) for lo, hi, marks in cells_ if marks]
    rails(f, a, c, [b for b in BANDS if y0 < b < y1 - 0.2 and not any(lo < b < hi for lo, hi in holes)], 0.1, 0.02, ends=False, under=False, color=PALE, mat=BRICK)
    rails(m, a, c, [b for b in thick if y0 < b < y1 - 0.2 and not any(lo < b < hi for lo, hi in holes)], 0.26, 0.03, ends=False, under=False, color=PALE, mat=BRICK)


def house(m, f):
    small = m.glazing(1.55, 2.3, 0.85, 1.56, lift=-0.05, recess=0.12, mull=(0, 0), frame=(120, 118, 114), use=OFFICE, blinds=0.35)
    tall = m.glazing(2.56, 3.3, 1.1, 2.7, lift=0.05, recess=0.14, mull=(0.36, 1.35), frame=(156, 154, 150), use=OFFICE, blinds=0.2)
    glass = m.glazing(4.85, 3.7, 4.7, 3.4, lift=0.0, recess=0.2, mull=(0.94, 1.15), frame=(164, 164, 162), use=CIVIC + ONE_ROOM, shop=True, cool=0.6, level=0.02, blinds=0.1)
    tower = [(WEST, -37.1), (WEST, -41.8), (-14.6, -47.3), (EAST, -47.3), (EAST, -37.1)]
    # The end towards A. W. Willis Avenue, with one corner cut off.
    p = tower
    striped(m, f, p[2], p[3], FOOT, 13.1, [(1.7, 5.4, [(axes(p[2], p[3])[2] / 2 - 0.35, 4.85, glass)]), (6.6, 9.9, [(axes(p[2], p[3])[2] / 2 + d, 2.56, tall) for d in (-1.55, 1.0)])])
    striped(m, f, p[1], p[2], FOOT, 13.1, [(1.7, 5.4, [(axes(p[1], p[2])[2] / 2, 4.85, glass)]), (6.6, 9.9, [(axes(p[1], p[2])[2] / 2 + d, 2.56, tall) for d in (-1.3, 1.3)])])
    striped(m, f, p[0], p[1], FOOT, 13.1, [(6.6, 9.9, [(2.45, 2.56, tall)])])
    striped(m, f, p[3], p[4], FOOT, 13.1, [(7.2, 9.5, [(7.85, 1.55, small)])])
    wall(m, p[4], p[0], 10.5, 13.1, **BRICKS)
    roof(m, tower, 10.95, parapet=2.15, color=MEMBRANE, wall_color=RED, mat=BRICK, coping=(150, 78, 68))

    # East side: brick below, stucco above, three windows in every bay of 9.3 m.
    a, c = (EAST, -37.1), (EAST, NORTH)
    striped(m, f, a, c, FOOT, 6.7)
    marks = [(-31.6 + 9.3 * k + d + 37.1, 1.55, small) for k in range(9) for d in (-1.57, 0, 1.57)]
    stucco = dict(color=TAN, mat=MATTE)
    wall(m, a, c, 6.7, 7.2, **stucco)
    cells(m, a, c, 7.2, 9.5, marks, **stucco)
    for v0, v1, top in ((-37.1, 0.0, 12.2), (0.0, 19.0, 11.8), (19.0, NORTH, 12.4)):
        wall(m, (EAST, v0), (EAST, v1), 9.5, top, **stucco)
    rails(m, a, c, [6.62], 0.12, 0.1, color=(92, 60, 52), mat=METAL)
    ribs(f, a, c, [-27.4 + 37.1 + 27.9 * k for k in range(3)], 6.6, 10.1, 0.14, 0.14, color=(48, 46, 46), mat=METAL)
    ribs(f, a, c, [-27.4 + 37.1 + 27.9 * k for k in range(3)], 1.6, 6.6, 0.14, 0.14, color=(214, 214, 210), mat=METAL)

    # Main Street: two long wings and between them, set back, the doors behind the trolley platform.
    three = lambda n, y0, y1, part, k: (y0, y1, [((i + 0.5) * n / k + d, 2.56, part) for i in range(k) for d in (-1.28, 1.28)])
    for v0, v1, top, k in ((-37.1, 0.0, 12.2, 4), (19.0, NORTH, 12.4, 3)):
        a, c = (WEST, v1), (WEST, v0)
        striped(m, f, a, c, FOOT, top, [three(v1 - v0, 2.6, 5.9, tall, k), three(v1 - v0, 6.6, 9.9, tall, k)])
    a, c = (DOORS, 19.0), (DOORS, 0.0)
    doors = m.glazing(3.17, 4.1, 2.85, 3.9, lift=0.0, recess=0.1, mull=(1.42, 1.3), frame=(164, 164, 162), use=CIVIC + ONE_ROOM, shop=True, cool=0.6, level=0.02, blinds=0.0)
    wall(m, a, c, FOOT, 1.6, **BRICKS)
    wall(m, a, c, 1.6, 5.7, part=doors, cols=6, rows=1, **BRICKS)
    striped(m, f, a, c, 5.7, 11.8, [(6.6, 9.9, [((i + 0.5) * 19 / 3 + d, 2.56, tall) for i in range(3) for d in (-1.28, 1.28)])])
    striped(m, f, (DOORS, 0.0), (WEST, 0.0), FOOT, 12.2)
    striped(m, f, (WEST, 19.0), (DOORS, 19.0), FOOT, 12.4)
    wall(m, (EAST, 0.0), (DOORS, 0.0), 10.9, 12.2, **BRICKS)
    wall(m, (DOORS, 19.0), (EAST, 19.0), 10.9, 12.4, **BRICKS)
    striped(m, f, (EAST, NORTH), (WEST, NORTH), FOOT, 12.4, [(6.6, 9.9, [(5.4, 2.56, tall), (8.4, 2.56, tall)])])
    f.text("WILLIAM HUDSON TRANSIT CENTER", *on_wall(a, c, 9.5, 10.5, 0.06), (0, 1, 0), 0.62, font="barlow", weight=600, depth=0.05, curve=2, color=(214, 214, 210), mat=METAL)
    blk(m, -18.9, DOORS, 9.2, 14.8, 4.75, 5.1, color=(212, 210, 204), mat=METAL, skip="")
    ribs(m, (-18.6, 14.8), (-18.6, 9.2), [0.3, 5.3], 1.0, 4.8, 0.22, 0.22, color=(212, 210, 204), mat=METAL)

    kw = dict(color=MEMBRANE, wall_color=RED, mat=BRICK, coping=(150, 78, 68))
    roof(m, rect(WEST, -37.1, EAST, 0.0), 10.95, parapet=1.25, **kw)
    roof(m, rect(DOORS, 0.0, EAST, 19.0), 10.95, parapet=0.85, **kw)
    roof(m, rect(WEST, 19.0, EAST, NORTH), 10.95, parapet=1.45, **kw)
    equipment_on(m, [(-12.4, 39.5, 1.6, 1.6, 1.1), (-13, 31.4, 1.5, 1.5, 0.9), (-13.4, 23.2, 2.3, 2.3, 1.3), (-9.6, 22.6, 1.6, 1.6, 1.0), (-9.6, 8.0, 1.5, 1.5, 0.9), (-13.4, -14.6, 2.6, 1.6, 1.1), (-10.2, -14.6, 1.6, 1.6, 1.1),
                     (-10.4, -17.4, 1.4, 1.4, 0.9), (-9.2, -33.8, 1.8, 1.8, 1.2), (-12.4, -31.2, 1.4, 1.4, 0.9), (-11.4, -41.4, 1.8, 1.4, 1.0)], 10.95)


def bays(m, f):
    """The roof over the buses: one long slope to the east and a short one back to the house."""
    v0, v1 = -21.2, 29.2
    line = [(-6.2, 10.3), (-2.7, 11.3), (20.7, 8.4)]
    for (u0, h0), (u1, h1) in zip(line, line[1:]):
        m.flat([up((u0, v0), h0), up((u1, v0), h1), up((u1, v1), h1), up((u0, v1), h0)], [(0, 1, 2, 3)], color=STEEL, mat=METAL)
        m.flat([up((u0, v0), h0 - 0.16), up((u1, v0), h1 - 0.16), up((u1, v1), h1 - 0.16), up((u0, v1), h0 - 0.16)], [(3, 2, 1, 0)], color=(96, 84, 78), mat=CORRUGATED, ao=0.75)
        for v in (v0, v1):
            q = [up((u0, v), h0 - 0.4), up((u1, v), h1 - 0.4), up((u1, v), h1), up((u0, v), h0)]
            m.flat(q, [(0, 1, 2, 3), (3, 2, 1, 0)], color=RUST, mat=METAL)
    for u, h in ((-6.2, 10.3), (20.7, 8.4)):
        q = [up((u, v0), h - 0.4), up((u, v1), h - 0.4), up((u, v1), h), up((u, v0), h)]
        m.flat(q, [(0, 1, 2, 3), (3, 2, 1, 0)], color=RUST, mat=METAL)
    height = lambda u: float(np.interp(u, [p[0] for p in line], [p[1] for p in line])) - 0.3
    rust = dict(color=RUST, mat=METAL)
    rows = grid(v0 + 0.9, v1 - 0.9, 6)
    knots = [-5.2, -3.4, -1.2, 1.0, 3.2, 5.4, 7.6, 9.8, 12.0, 14.2, 16.4, 18.6]
    low = lambda u: 7.75 if u < 15 else 7.75 + (u - 14.2) * 0.02
    for i, v in enumerate(rows):
        P = lambda u, h: (u, h, -v)
        m.beam(P(-3.4, 7.75), P(18.6, low(18.6)), 0.16, 0.2, caps=True, **rust)
        m.beam(P(-5.8, height(-5.8)), P(-2.7, height(-2.7)), 0.16, 0.2, caps=True, **rust)
        m.beam(P(-2.7, height(-2.7)), P(20.4, height(20.4)), 0.16, 0.2, caps=True, **rust)
        b = m if i in (0, len(rows) - 1) else f
        for k, u in enumerate(knots):
            if u >= -3.4:
                b.beam(P(u, low(u)), P(u, height(u)), 0.1, 0.1, caps=False, **rust)
            if 1 <= k < len(knots) - 1:
                w = knots[k + 1]
                b.beam(P(u, low(u) if k % 2 else height(u)), P(w, height(w) if k % 2 else low(w)), 0.1, 0.1, caps=False, **rust)
        b.beam(P(-3.4, 7.75), P(-5.6, height(-5.6)), 0.12, 0.12, **rust)
        for u in (-3.4, 12.0):
            m.lathe([(0.42, 0.0), (0.42, 6.2), (0.0, 6.2)], center=up((u, v), 0.0), sides=12, color=(204, 200, 190), mat=CONCRETE)
            m.beam(P(u, 6.1), P(u, 7.8), 0.24, 0.24, **rust)
    for u in grid(-1.2, 19.6, 13):
        f.beam((u, height(u) - 0.12, -(v0 + 0.3)), (u, height(u) - 0.12, -(v1 - 0.3)), 0.07, 0.2, caps=False, **rust)
    for a, c in zip(rows, rows[1:]):
        for u in (1.0, 7.6, 14.2):
            f.beam((u, low(u), -a), (u, height(u), -(a + c) / 2), 0.08, 0.08, caps=False, **rust)
            f.beam((u, height(u), -(a + c) / 2), (u, low(u), -c), 0.08, 0.08, caps=False, **rust)

    # Lamps below the trusses, long signs with the bays' letters, and the low roof along the waiting people.
    for v in grid(v0 + 3.4, v1 - 3.4, 8):
        for u in (1.4, 9.4):
            f.lathe([(0.0, 6.8), (0.26, 6.85), (0.2, 7.1), (0.0, 7.2)], center=up((u, v), 0.0), sides=8, color=(255, 226, 180), mat=LAMP, light=3.2, prog=WITH_LAMPS)
            f.beam((u, 7.18, -v), (u, 7.75, -v), 0.03, 0.03, caps=False, color=(60, 58, 56), mat=PAINT)
    # The lamps' pools of light on the ground cannot come from the lamps themselves, so the underside glows a little.
    blk(m, EAST, -3.9, v0, v1, 6.75, 7.05, color=RUST, mat=METAL, skip="")
    ribs(m, (-4.2, v0), (-4.2, v1), grid(0.4, v1 - v0 - 0.4, 10), 0.5, 6.8, 0.16, 0.16, back=0.16, **rust)
    m.box((-5.7, 6.72, -(v0 + v1) / 2), (1.0, 0.05, v1 - v0 - 2), color=(255, 238, 210), mat=LAMP, light=0.5, prog=WITH_LAMPS)
    for u0, u1, a, c in ((EAST, -4.4, v1, 33.1), (EAST, -3.9, -22.7, v0)):
        blk(m, u0, u1, a, c, 5.2, 5.5, color=(220, 220, 216), mat=METAL, skip="")
    for v in (-19.0, -10.6, -2.4):
        blk(f, 1.0, 1.1, v - 1.3, v + 1.3, 6.2, 6.62, color=(222, 222, 218), mat=PAINT, skip="")
    railing(f, [(16.6, -38.0, 0.9), (16.2, -24.0, 1.2), (21.6, -21.8, 1.4), (21.6, 29.4, 1.0)], h=2.4, post=2.4, kind="bars", color=(28, 28, 30), step=0.32, r=0.016)


def platform(m, f):
    """The trolley's shelter in Main Street: a teal vault with low wings on both sides and a raised middle, on white posts."""
    teal, white = dict(color=(62, 118, 124), mat=METAL), dict(color=(204, 208, 204), mat=PAINT)
    nave = [(-36.1, 7.3), (-35.2, 7.62), (-34.1, 7.8), (-33.1, 7.84), (-32.1, 7.78), (-31.1, 7.6), (-30.2, 7.25)]
    v0, v1, a, b = 1.0, 22.0, 8.0, 14.7

    def shell_(line, lo, hi):
        for (u0, h0), (u1, h1) in zip(line, line[1:]):
            m.flat([up((u0, lo), h0), up((u1, lo), h1), up((u1, hi), h1), up((u0, hi), h0)], [(0, 1, 2, 3)], **teal)
            m.flat([up((u0, lo), h0 - 0.1), up((u1, lo), h1 - 0.1), up((u1, hi), h1 - 0.1), up((u0, hi), h0 - 0.1)], [(3, 2, 1, 0)], ao=0.7, **white)
        end = Polygon(line + [(u, h - 0.3) for u, h in line[::-1]]).buffer(0)
        for v, s in ((lo, 1), (hi, -1), (lo + 0.06, -1), (hi - 0.06, 1)):  # a face to either side
            sheet(m, shapely.affinity.scale(end, s, 1, origin=(0, 0)), (0, 0, -v), (s, 0, 0), (0, 1, 0), front=0.0, back=None if v in (lo, hi) else -0.06, **white)
        (u0, h0), (u1, h1) = line[0], line[-1]
        wall(m, (u0, hi), (u0, lo), h0 - 0.1, h0, **white)
        wall(m, (u1, lo), (u1, hi), h1 - 0.1, h1, **white)

    shell_(nave, v0, a)
    shell_([(u, h + 1.75) for u, h in nave], a, b)
    shell_(nave, b, v1)
    shell_([(-38.3, 5.25), (-36.1, 6.0)], v0, v1)
    shell_([(-30.2, 6.0), (-28.5, 5.3)], v0, v1)
    # Glass between the levels of the roof.
    pane = m.glazing(2.33, 1.3, 2.2, 1.16, recess=0.03, frame=(190, 196, 194), glass=(110, 134, 138), mirror=0.2, use=SHOP, level=0.002)
    for lo, hi, top, n in ((v0, a, 7.25, 3), (a, b, 9.0, 3), (b, v1, 7.25, 3)):
        for p, q in (((-30.2, lo), (-30.2, hi)), ((-36.1, hi), (-36.1, lo))):
            wall(m, p, q, 5.95, top, part=pane, cols=n, rows=1, **white)
            wall(m, q, p, 5.95, top, 0.03, part=pane, cols=n, rows=1, **white)
    for v, flip in ((a, False), (b, True)):
        for p, q in (((-36.1, v), (-30.2, v)),):
            p, q = (q, p) if flip else (p, q)
            wall(m, p, q, 7.8, 9.1, part=pane, cols=2, rows=1, **white)
            wall(m, q, p, 7.8, 9.1, 0.03, part=pane, cols=2, rows=1, **white)
    for v in (1.4, 8.0, 14.7, 21.6):
        for u in (-35.9, -30.4):
            m.beam((u, 0.8, -v), (u, 7.2, -v), 0.18, 0.18, **white)
        f.beam((-38.0, 5.2, -v), (-35.9, 5.85, -v), 0.1, 0.16, caps=True, **white)
        f.beam((-28.8, 5.2, -v), (-30.4, 5.85, -v), 0.1, 0.16, caps=True, **white)
        f.beam((-35.9, 6.0, -v), (-30.4, 6.0, -v), 0.12, 0.16, caps=True, **white)
    for v in (4.7, 18.2):
        blk(f, -34.8, -31.6, v - 0.2, v + 0.2, 1.0, 1.5, color=(90, 84, 78), mat=WOOD)
    m.box((-33.15, 5.88, -(v0 + v1) / 2), (0.5, 0.05, v1 - v0 - 3), color=(255, 238, 210), mat=LAMP, light=0.4, prog=WITH_LAMPS)


def build(m, f):
    house(m, f)
    bays(m, f)
    platform(m, f)
    return dict(places={"mata": ([(WEST, -41.8), (-14.6, -47.3), (EAST, -47.3), (EAST, -21.2), (20.7, -21.2), (20.7, 29.2), (EAST, 29.2), (EAST, NORTH), (WEST, NORTH)], 13.1), "mata-stop": (rect(-38.3, 1.0, -28.5, 22.0), 9.6)})
