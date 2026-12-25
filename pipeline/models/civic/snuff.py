"""The American Snuff Company's works on North Front Street: Can Factory, Packing House, Curing, Grinding and Engine buildings
of 1912, the long warehouse of 1919, 1924 and 1949 across the street and the office of 1952 behind it.

Masses from lidar (2017), what has gone since (dust pipes, a boiler house, a link between the first two buildings) from the
aerial of June 2025, bays, storeys and materials from the photographs in the National Register nomination of 2018. Zero is
70.5 m above sea level.
"""
from town import *

PAINTED, BARE = dict(color=(218, 216, 208), mat=MATTE), dict(color=(176, 170, 158), mat=CONCRETE)
RED = dict(color=(144, 82, 66), mat=BRICK)
SOOT, YELLOW, STEEL = (58, 60, 62), (206, 162, 58), dict(color=(196, 200, 202), mat=CORRUGATED)
PEBBLES = (152, 120, 102)
CORNICE = [(0.12, -0.95), (0.2, -0.95), (0.2, -0.55), (0.62, -0.18), (0.62, 0.02), (0.0, 0.02)]
FOOT_ = -2.2


def bank(m, bay, storey, lights, w, h=1.95, lift=0.1, **kw):
    """Sliding windows side by side, each of two panes."""
    return m.glazing(bay, storey, w, h, lift=lift, mull=(w / lights, h / 2), **(dict(recess=0.2, bar=0.055, frame=(88, 90, 90), use=FLATS, blinds=0.45) | kw))


def frame(m, f, a, c, floors, at, lights, style, use=FLATS, ground=None, cornice=True, pier=0.75):
    """One side of a building of reinforced concrete: piers and beams, brick below the windows.

    floors: heights of all floor lines and the roof. at: distances of the piers' middles from a. lights: windows of each
    bay, one number or one for each; 0 is a bay of plain brick. ground: a pattern for the lowest storey.
    """
    t, o, n = axes(a, c)
    P = lambda s: tuple(np.asarray(a, float) + t * s)
    wall(m, a, c, FOOT_, floors[0], **style)
    lights = [lights] * (len(at) - 1) if np.isscalar(lights) else lights
    kinds = {}
    for i, k in enumerate(lights):
        s0, s1 = at[i], at[i + 1]
        for y0, y1, low in [(floors[0], floors[1], True), (floors[1], floors[-1], False)]:
            rows = 1 if low else len(floors) - 2
            storey = (y1 - y0) / rows
            key = (round(s1 - s0, 2), round(storey, 2), k, low)
            if k and key not in kinds:
                w = s1 - s0 - pier - 0.2
                if low and ground is not None:
                    kinds[key] = m.glazing(s1 - s0, storey, w, 1.5, **ground)
                else:
                    kinds[key] = bank(m, s1 - s0, storey, k, w, lift=0.12, use=use)
            kw = dict(part=kinds[key], cols=1, rows=rows) if k else {}
            wall(m, P(s0), P(s1), y0, y1, **(style if low and ground is not None and style is PAINTED else RED), **kw)
    for s0, s1 in ((0.0, at[0]), (at[-1], n)):
        if s1 - s0 > 0.01:
            wall(m, P(s0), P(s1), floors[0], floors[-1], **style)
    ribs(m, a, c, at, FOOT_, floors[-1] - 0.6, pier, 0.13, top=False, **style)
    rails(m, a, c, [y - 0.45 for y in floors[1:-1]], 0.62, 0.11, ends=False, under=False, **style)
    rails(m, a, c, [floors[-1] - 0.95], 0.75, 0.13, ends=False, under=True, **style)
    if cornice:
        corbels(f, a, c, floors[-1] - 0.52, step=1.45, w=0.34, h=0.34, d=0.42, band=0.0, **style)
    return m


def top(m, line, y, style, closed=True):
    """The concrete cornice along the head of a building."""
    line = [tuple(p) for p in line]
    course(m, line + line[:1] if closed else line, CORNICE, y, ends=(not closed, not closed), **style)


def stair_tower(m, f, a, c, y0, y1, storeys, depth, style, split=(0.27, 0.66), hut=None):
    """Brick housing in front of a building with a stair of concrete in the open slot at its middle, seen from outside.

    a, c: the foot of its face, left to right. split: where the slot begins and ends, as parts of the width.
    """
    t, o, n = axes(a, c)
    P = lambda s, d=0.0: tuple(np.asarray(a, float) + t * s + o * d)
    s0, s1 = split[0] * n, split[1] * n
    one = m.glazing(s0, storeys, 0.95, 1.5, lift=0.2, recess=0.16, mull=(0, 0.75), frame=(120, 120, 116), use=FLATS, level=0.0, blinds=0.2)
    two = m.glazing(n - s1, storeys, 1.9, 2.2, lift=0.2, recess=0.16, mull=(0.95, 1.1), frame=(120, 120, 116), use=FLATS, blinds=0.4)
    rows = int(round((y1 - y0) / storeys))
    for p, q, part in ((0.0, s0, one), (s1, n, two)):
        wall(m, P(p), P(q), FOOT_, y0, **RED)
        wall(m, P(p), P(q), y0, y1, part=part, cols=1, rows=rows, **RED)
    for p, q in ((P(0, -depth), P(0)), (P(n), P(n, -depth)), (P(s0), P(s0, -depth)), (P(s1, -depth), P(s1))):
        wall(m, p, q, FOOT_, y1, **RED)
    wall(m, P(s0, -depth), P(s1, -depth), FOOT_, y1, **(RED | {"color": (112, 66, 54)}))
    rails(m, P(0), P(n), [y1], 0.9, 0.05, back=depth, **RED)
    wall(m, P(n, -depth), P(0, -depth), y1 - 0.3, y1 + 0.9, **RED)  # seen from the roof
    top(m, [P(0, -depth), P(0), P(n), P(n, -depth)], y1 + 0.9, style, closed=False)
    lid(m, ccw([P(0), P(n), P(n, -depth), P(0, -depth)]), y1 + 0.9, color=PEBBLES, mat=MATTE)
    # Flights: every storey turns once.
    white, w = dict(color=(214, 212, 204), mat=CONCRETE), s1 - s0
    ribs(m, P(0, -0.3), P(n, -0.3), [s0 + 0.33 * w, s0 + 0.7 * w], y0, y1, 0.22, 0.22, top=False, **white)
    for k in range(2 * rows):
        h = storeys / 2
        ya, yb = y0 + k * h, y0 + (k + 1) * h
        d = -0.75 if k % 2 else -1.75
        lo, hi = (s0 + 0.9, s1 - 0.9) if k % 2 else (s1 - 0.9, s0 + 0.9)
        p, q = P(lo, d), P(hi, d)
        m.beam((p[0], ya, -p[1]), (q[0], yb, -q[1]), 0.95, 0.22, caps=True, **white)
        e = (hi, s1 - 0.02) if hi > lo else (s0 + 0.02, hi)
        r = [P(e[0], -0.2), P(e[1], -0.2), P(e[1], -depth + 0.1), P(e[0], -depth + 0.1)]
        m.prism(Polygon([(x, y) for x, y in ccw(r)]), yb - 0.2, yb, bottom=True, top=True, **white)
        for up_ in (0.5, 1.0):
            p, q = P(lo, d + 0.45), P(hi, d + 0.45)
            f.beam((p[0], ya + up_, -p[1]), (q[0], yb + up_, -q[1]), 0.05, 0.05, color=YELLOW, mat=PAINT)
    if hut:
        s, e, y = hut
        r = ccw([P(s, 0), P(e, 0), P(e, -depth - 1.2), P(s, -depth - 1.2)])
        for i in range(4):
            wall(m, *side(r, i), y1 + 0.9, y, **style)
        lid(m, r, y, color=(150, 146, 138), mat=MATTE)
        rails(m, *side(r, 0), [y - 0.3], 0.3, 0.12, **style)


def dock(m, f, u0, u1, v0, v1, y, wide=None, floor=1.15, drop=0.45, edge=BARE):
    """A loading platform along a wall at u0 (or running to the west if u1 < u0), under a roof hung from the wall."""
    s = 1 if u1 > u0 else -1
    lo, hi = min(u0, u1), max(u0, u1)
    if floor:
        blk(m, lo, hi, v0, v1, FOOT_, floor, color=(178, 172, 160), mat=CONCRETE)
        blk(m, *sorted((u1, u1 + 0.06 * s)), v0, v1, floor - 1.0, floor, **edge)
    e = u1 + 0.4 * s
    q = [up((u0, v0), y + drop), up((u0, v1), y + drop), up((e, v1), y), up((e, v0), y)]
    m.flat(q, [(3, 2, 1, 0) if s > 0 else (0, 1, 2, 3)], **STEEL)
    m.flat(q, [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], ao=0.5, color=(120, 118, 114), mat=METAL)
    blk(m, *sorted((e - 0.08 * s, e)), v0, v1, y - 0.32, y + 0.02, skip="", color=SOOT, mat=PAINT)
    for v in np.arange(v0 + 2.6, v1 - 0.5, 5.3):
        f.beam((u0, y - 0.5, -v), (e - 0.2 * s, y - 0.12, -v), 0.08, 0.16, color=SOOT, mat=PAINT)


def works(m, f):
    """The five buildings between the street and the railway."""
    # Can Factory, an L of four storeys.
    can = [(-35.4, -35.3), (14.8, -35.3), (14.8, -17.2), (-20.0, -17.2), (-20.0, 18.1), (-35.4, 18.1)]
    lines = [0.0, 4.75, 8.8, 12.85, 16.9]
    frosted = dict(lift=0.65, recess=0.1, mull=(1.0, 0.75), frame=(150, 152, 148), glass=(120, 128, 126), use=OFFICE, blinds=0.9)
    f_ = lambda a, c, at, lights, style, **kw: frame(m, f, a, c, lines, at, lights, style, **kw)
    f_(can[0], can[1], grid(0.4, 49.8, 10), 4, PAINTED, use=OFFICE, ground=frosted)
    f_(can[1], can[2], [0.4, 6.1, 11.8, 17.7], [4, 4, 2], PAINTED, use=OFFICE, ground=frosted)
    f_(can[2], can[3], grid(0.4, 34.4, 7), 4, BARE, use=OFFICE)
    f_(can[3], can[4], grid(0.4, 34.9, 7), 3, PAINTED)
    f_(can[4], can[5], [0.4, 7.7, 15.0], [3, 3], BARE)
    f_(can[5], can[0], grid(0.4, 53.0, 11), [0] + [4] * 9 + [0], BARE)
    top(m, can, 17.0, PAINTED)
    lid(m, can, 17.0, color=PEBBLES, mat=MATTE, ao=0.94)
    for u0, u1, v0, v1 in ((5.2, 14.6, -21.6, -17.4), (-35.2, -30.0, -21.4, -17.4)):
        blk(m, u0, u1, v0, v1, 17.0, 20.6, **PAINTED)
        rails(m, (u0, v0), (u1, v0), [20.3], 0.35, 0.14, **PAINTED)
    # Packing House, three storeys, joined to it by a glazed hall.
    pack = rect(-10.6, -14.8, 13.2, 27.8)
    lines = [0.0, 4.75, 8.85, 12.95]
    f_ = lambda i, at, lights, style, **kw: frame(m, f, *side(pack, i), lines, at, lights, style, **kw)
    f_(0, grid(0.4, 23.4, 4), 3, PAINTED, use=OFFICE)
    f_(1, grid(0.4, 42.2, 8), 3, PAINTED, use=OFFICE)
    f_(2, grid(0.4, 23.4, 4), 3, PAINTED, use=OFFICE)
    f_(3, grid(0.4, 42.2, 8), 3, BARE, use=OFFICE)
    top(m, pack, 13.05, PAINTED)
    lid(m, pack, 13.05, color=PEBBLES, mat=MATTE, ao=0.94)
    hall = m.glazing(2.4, 4.3, 2.1, 3.9, recess=0.05, mull=(1.05, 1.3), frame=SOOT, use=OFFICE)
    for a, c in (((10.4, -17.2), (10.4, -14.8)), ((-17.0, -14.8), (-17.0, -17.2))):
        wall(m, a, c, FOOT_, 0.0, **BARE)
        wall(m, a, c, 0.0, 8.6, part=hall, cols=1, rows=2, **PAINTED)
    lid(m, rect(-17.0, -17.2, 10.4, -14.8), 8.6, color=MEMBRANE, mat=MATTE)
    dock(m, f, 13.2, 16.2, -14.8, -4.6, 4.45)
    dock(m, f, 13.2, 16.2, 6.2, 27.8, 4.45)
    # Way in between the two halves of the platform.
    blk(m, 13.2, 15.6, -4.6, 6.2, FOOT_, 1.15, color=(186, 180, 168), mat=CONCRETE)
    stairs(m, (17.6, 0.8), (15.6, 0.8), 0.0, 1.15, 4.0, color=(186, 180, 168), mat=CONCRETE)
    for v in (-1.2, 2.8):
        railing(f, [(17.6, v, 0.0), (15.6, v, 1.15)], h=0.95, post=1.0, color=SOOT)
    blk(m, 13.2, 14.6, -2.0, 3.6, 1.15, 4.4, color=SOOT, mat=METAL)
    m.flat([up((14.62, -1.6), 1.2), up((14.62, 3.2), 1.2), up((14.62, 3.2), 3.9), up((14.62, -1.6), 3.9)], [(0, 1, 2, 3)], color=(120, 126, 128), mat=GLASS)
    # Curing Building, five storeys, with stairs in brick housings on both long sides.
    cure = rect(-22.6, 31.9, 10.8, 89.3)
    lines = [0.0, 5.05, 9.05, 13.05, 17.05, 21.05]
    glass = dict(lift=0.6, recess=0.1, mull=(1.0, 0.75), frame=(150, 152, 148), glass=(120, 128, 126), use=FLATS, blinds=0.9)
    f_ = lambda i, at, lights, style, **kw: frame(m, f, *side(cure, i), lines, at, lights, style, **kw)
    f_(0, grid(0.4, 33.0, 6), 4, PAINTED)
    f_(1, [0.45, 6.2, 12.0, 17.8, 21.0, 33.4, 34.9, 40.4, 45.9, 51.4, 56.95], [4, 4, 4, 2, 0, 1, 4, 4, 4, 4], PAINTED, ground=glass)
    f_(2, grid(0.4, 33.0, 6), 4, PAINTED)
    f_(3, [0.45, 6.0, 11.55, 17.1, 22.6, 25.2, 36.6, 39.8, 45.5, 51.2, 56.95], [4, 4, 4, 4, 2, 0, 2, 4, 4, 4], BARE)
    top(m, cure, 21.15, PAINTED)
    lid(m, cure, 21.15, color=PEBBLES, mat=MATTE, ao=0.94)
    stair_tower(m, f, (13.4, 52.6), (13.4, 65.2), 1.0, 21.4, 4.08, 2.6, PAINTED, hut=(8.0, 12.2, 25.0))
    stair_tower(m, f, (-26.0, 64.0), (-26.0, 52.4), 1.0, 21.4, 4.08, 3.4, BARE, hut=(0.6, 6.4, 24.4))
    blk(m, 10.8, 13.4, 47.6, 52.6, 5.0, 9.4, **RED)
    dock(m, f, 10.8, 15.8, 31.9, 52.4, 4.9)
    dock(m, f, 13.4, 15.8, 52.4, 65.4, 4.9, drop=0.25)
    dock(m, f, 10.8, 15.8, 65.4, 88.4, 4.9)
    # Bridges of sheet metal between the buildings.
    blk(m, -4.0, 1.0, 27.8, 31.9, 4.9, 12.2, skip="sn", **(STEEL | {"color": (206, 206, 200)}))
    # Grinding Building, three storeys.
    mill = rect(-2.8, 91.6, 10.8, 122.4)
    lines = [0.0, 4.05, 7.9, 11.8]
    f_ = lambda i, at, lights, style, **kw: frame(m, f, *side(mill, i), lines, at, lights, style, **kw)
    f_(0, [0.4, 6.8, 13.2], [3, 3], PAINTED)
    f_(1, grid(0.4, 30.4, 6), [4, 4, 4, 4, 4, 2], PAINTED)
    f_(2, [0.4, 6.8, 13.2], [3, 3], PAINTED)
    f_(3, grid(0.4, 30.4, 6), 4, BARE)
    top(m, mill, 11.9, PAINTED)
    lid(m, mill, 11.9, color=PEBBLES, mat=MATTE, ao=0.94)
    blk(m, 0.4, 7.6, 89.3, 91.6, FOOT_, 8.4, skip="snb", **(STEEL | {"color": (206, 206, 200)}))
    # Engine and boiler houses.
    lines = [0.0, 4.4, 8.5]
    east, west_ = rect(-6.5, 122.4, 15.7, 134.5), rect(-20.2, 115.6, -6.5, 133.2)
    frame(m, f, *side(east, 0), lines, [17.7, 21.8], [0], PAINTED)
    frame(m, f, *side(east, 1), lines, [0.4, 3.3, 6.2, 9.0, 11.7], [0, 2, 0, 2], PAINTED)
    frame(m, f, *side(east, 2), lines, grid(0.4, 21.8, 4), [2, 0, 2, 0], PAINTED)
    frame(m, f, *side(west_, 0), lines, grid(0.4, 13.3, 3), 3, BARE)
    frame(m, f, *side(west_, 2), lines, grid(0.4, 13.3, 3), 3, BARE)
    frame(m, f, *side(west_, 3), lines, grid(0.4, 17.2, 4), 3, BARE)
    wall(m, *side(west_, 1), FOOT_, 8.5, **RED)
    wall(m, *side(east, 3), FOOT_, 8.5, **RED)
    for r in (east, west_):
        top(m, r, 8.6, PAINTED if r is east else BARE)
        lid(m, r, 8.6, color=PEBBLES, mat=MATTE, ao=0.94)
    blk(m, -1.2, 9.8, 125.6, 130.6, 8.6, 10.8, **RED)
    blk(m, 10.8, 14.4, 116.6, 122.4, FOOT_, 7.4, **PAINTED)
    # Many small cooling units, one for every flat.
    for u0, u1, v0, v1, y, step in ((-18, 6, 38, 84, 21.15, 5.6), (-32, -23, -10, 14, 17.0, 6.0), (-6, 8, -10, 22, 13.05, 5.4), (0, 8, 95, 119, 11.9, 6.0)):
        for i, u in enumerate(np.arange(u0, u1, step)):
            for j, v in enumerate(np.arange(v0, v1, step * 1.1)):
                if (3 * i + 5 * j) % 4:
                    for du in (0, 1.1):
                        blk(f, u + du, u + du + 0.8, v, v + 0.8, y, y + 0.95, color=(206, 208, 206), mat=METAL)
    equipment_on(m, [(-14.0, -24.0, 7.0, 2.6, 2.0), (3.0, -29.0, 9.0, 2.6, 2.0), (-15.0, -30.0, 9.0, 2.4, 2.0), (-30.0, -8.0, 3.6, 8.0, 2.0)], 17.0)
    equipment_on(m, [(9.4, 4.0, 5.4, 6.0, 3.2), (3.4, -1.6, 3.8, 3.0, 1.6)], 13.05)
    equipment_on(m, [(-6.0, 43.4, 8.2, 2.6, 2.0)], 21.15)
    return can, pack, cure, mill, east, west_


def warehouse(m, f):
    """One storey, 188 m long: red brick above, the snuff makers' yellow paint below."""
    paint, x0, x1 = dict(color=(206, 166, 96), mat=BRICK), 43.6, 88.4
    ring = [(x0, -35.2), (x1, -35.2), (x1, 153.6), (x0, 147.2)]
    steps = [(0.0, 30.0, 6.0), (30.0, 63.0, 6.4), (63.0, 97.0, 6.9), (97.0, 130.0, 6.7), (130.0, 182.4, 7.1)]
    shutter = m.glazing(4.2, 4.0, 3.1, 3.0, lift=-0.35, recess=0.12, mull=(0, 0.33), bar=0.025, frame=(170, 172, 170), glass=(196, 198, 196), use=WAREHOUSE, level=0.0)
    door = m.glazing(2.4, 4.0, 1.1, 2.2, lift=-0.75, recess=0.1, mull=(0, 0), frame=(92, 74, 40), glass=(120, 96, 50), use=WAREHOUSE, level=0.0)
    a, c = ring[3], ring[0]
    n = axes(a, c)[2]
    at = lambda v: ring[3][1] - v
    P = lambda s: (x0, ring[3][1] - s)
    wall(m, a, c, FOOT_, 0.2, **paint)
    cells(m, a, P(at(-25.6)), 0.2, 4.2, [(at(126.0), 4.2, shutter), (at(108.0), 2.4, door), (at(84.0), 4.2, shutter), (at(61.0), 4.2, shutter), (at(40.0), 2.4, door), (at(12.0), 4.2, shutter), (at(-10.0), 4.2, shutter)], **paint)
    wall(m, P(at(-32.6)), c, 0.2, 4.2, **paint)
    for s0, s1, h in steps:
        wall(m, P(n - s1 if s1 < 182 else 0.0), P(n - s0), 4.2, h, **RED)
        blk(m, x0 - 0.06, x0 + 0.4, -35.2 + s0, -35.2 + s1, h, h + 0.12, color=(120, 116, 110), mat=CONCRETE)
        blk(m, x0, x0 + 0.34, -35.2 + s0, -35.2 + s1, 5.0, h, skip="wb", **RED)
    for s in (16.0, 34.0, 52.5, 76.0, 100.5, 118.0, 136.5):  # downpipes, painted with the wall
        f.tube([up((x0 - 0.13, ring[3][1] - s), y) for y in (0.3, 5.7)], [0.09, 0.09], sides=6, color=(214, 188, 116), mat=PAINT)
    # The corner bay where lorries drove in.
    v0, v1 = -32.6, -25.6
    for p, q in (((x0, v0), (x0 + 11.0, v0)), ((x0 + 11.0, v0), (x0 + 11.0, v1)), ((x0 + 11.0, v1), (x0, v1))):
        wall(m, q, p, 0.0, 4.2, color=(150, 142, 126), mat=BRICK, ao=0.6)
    soffit(m, rect(x0, v0, x0 + 11.0, v1), 4.2, color=(120, 114, 104), mat=CONCRETE)
    lid(m, rect(x0, v0, x0 + 11.0, v1), 0.42, color=(150, 146, 138), mat=CONCRETE)
    for i in (0, 1, 2):
        p, q = side(ring, i)
        wall(m, p, q, FOOT_, 3.3 if i else 3.9, **(paint if i == 0 else RED))
        wall(m, p, q, 3.3 if i else 3.9, 6.0, **RED)
        rails(m, p, q, [6.0], 0.12, 0.05, back=0.34, free=True, color=(120, 116, 110), mat=CONCRETE)
        behind(m, p, q, Polygon([(0, 5.4), (axes(p, q)[2], 5.4), (axes(p, q)[2], 6.0), (0, 6.0)]), 0.34, **RED)
    lid(m, ring, lambda u, v: 5.55 + 0.35 * (1 - abs(v % 60 - 30) / 30), color=MEMBRANE, mat=MATTE, ao=0.94)
    for v0, v1 in ((-35.0, 28.4), (40.4, 63.2)):
        q = [up((x1, v0), 5.6), up((x1, v1), 5.6), up((94.0, v1), 5.0), up((94.0, v0), 5.0)]
        m.flat(q, [(3, 2, 1, 0)], color=(214, 214, 210), mat=CORRUGATED)
        for a_, c_ in (((94.0, v0), (94.0, v1)), ((x1, v0), (94.0, v0)), ((94.0, v1), (x1, v1))):
            wall(m, a_, c_, FOOT_ + 1.0, 5.0, color=(206, 204, 196), mat=CORRUGATED)
        for p in (((x1, v0), (94.0, v0), (x1, v0)), ((94.0, v1), (x1, v1), (x1, v1))):
            m.flat([up(p[0], 5.0), up(p[1], 5.0), up(p[2], 5.6)], [(0, 1, 2)], color=(206, 204, 196), mat=CORRUGATED)
    ochre = paint | {"mat": CONCRETE}
    dock(m, f, x0, 40.4, -25.6, 2.0, 4.9, edge=ochre)
    dock(m, f, x0, 40.4, 55.4, 68.4, 5.0, edge=ochre)
    for v0, v1 in ((2.0, 55.4), (68.4, 139.0)):
        blk(m, 40.8, x0, v0, v1, FOOT_, 1.15, color=(178, 172, 160), mat=CONCRETE)
        blk(m, 40.74, 40.8, v0, v1, 0.1, 1.15, **ochre)
    for text_, v in (("1919", -5.0), ("1924", 47.0), ("1949", 122.0)):
        s = at(v)
        rails(f, P(s - 0.75), P(s + 0.75), [4.85], 0.62, 0.05, color=(166, 164, 156), mat=STONE)
        f.text(text_, *on_wall(a, c, s, 5.0, 0.06), (0, 1, 0), 0.34, font="josefin-sans", weight=400, depth=0.02, curve=2, color=(96, 94, 90), mat=MATTE)
    for u in (52.0, 65.5, 78.5):
        for v in (-22.0, 45.0, 82.0):
            blk(m, u - 2.9, u + 2.9, v - 1.1, v + 1.1, 5.6, 6.7, color=(122, 92, 82), mat=PAINT)
    for u in (52.0, 82.0):
        for v in (104.0, 114.0, 121.5, 128.5, 138.5):
            blk(m, u - 1.1, u + 1.1, v - 0.8, v + 0.8, 5.6, 6.6, color=(150, 146, 142), mat=METAL)
    return ring


def office(m, f):
    """The company's office of 1952: long, low, of thin red brick, with bands of steel windows between lines of stone."""
    roman, stone = dict(color=(142, 80, 66), mat=BRICK), dict(color=(196, 190, 178), mat=CONCRETE)
    parts = [rect(101.4, -33.8, 135.9, -14.6), rect(107.4, -14.6, 131.2, -3.2), rect(101.6, -3.2, 136.0, 45.6)]
    whole = shapely.geometry.polygon.orient(shapely.union_all([Polygon(p) for p in parts]).buffer(0.01, join_style="mitre"))
    win = m.glazing(6.2, 4.4, 3.7, 1.75, lift=0.15, recess=0.12, mull=(0.925, 0.44), frame=(204, 206, 200), use=SCHOOL)
    r = [tuple(p) for p in np.asarray(shapely.simplify(whole.exterior, 0.05).coords)[:-1]]
    for i in range(len(r)):
        a, c = r[i], r[(i + 1) % len(r)]
        n = axes(a, c)[2]
        k = int(n // 6.2)
        wall(m, a, c, FOOT_, 1.75, **stone)
        kw = dict(part=win, cols=k, rows=1) if k else {}
        wall(m, a, c, 1.75, 6.15, **kw, **roman)
        wall(m, a, c, 6.15, 6.75, **roman)
        if k:
            rails(m, a, c, [2.95, 5.02], 0.16, 0.06, ends=False, **stone)
    lid(m, whole, 6.25, color=MEMBRANE, mat=MATTE, ao=0.94)
    course(m, r + r[:1], [(0.05, 6.75), (0.05, 6.9), (-0.35, 6.9), (-0.35, 6.25)], color=(190, 186, 176), mat=CONCRETE)
    # Doors to Main Street beside a brick pylon, under a new red canopy; teal frames beside it, as the aerial shows.
    blk(m, 136.0, 136.7, 20.2, 21.4, 1.0, 8.4, skip="wb", **roman)
    blk(m, 136.0, 139.6, 12.4, 19.4, 5.0, 5.3, skip="", color=(196, 44, 46), mat=PAINT)
    for v in (12.7, 19.1):
        blk(m, 139.2, 139.4, v - 0.1, v + 0.1, 1.0, 5.0, color=(196, 44, 46), mat=PAINT)
    blk(m, 136.0, 136.08, 13.4, 18.4, 2.0, 4.7, color=(40, 44, 48), mat=GLASS)
    for v0, v1 in ((23.0, 29.0), (2.0, 8.0)):
        for y0, y1, w0, w1 in ((1.9, 2.1, v0, v1), (5.2, 5.4, v0, v1), (2.1, 5.2, v0, v0 + 0.2), (2.1, 5.2, v1 - 0.2, v1)):
            blk(m, 136.0, 136.5, w0, w1, y0, y1, skip="w", color=(32, 138, 142), mat=PAINT)
    equipment_on(m, [(116.0, -21.0, 2.4, 3.6, 1.4), (116.0, -28.0, 2.4, 3.6, 1.4), (118.0, 6.0, 2.4, 3.6, 1.4), (112.0, 14.0, 3.0, 3.0, 1.2), (124.0, 31.0, 3.0, 3.0, 1.2)], 6.25)
    f.text("701", *on_wall((136.0, 0.0), (136.0, 30.0), 13.0, 5.35, 3.62), (0, 1, 0), 0.5, font="jost", weight=600, depth=0.04, curve=2, color=(236, 234, 228), mat=PAINT)
    return r


def build(m, f):
    can, pack, cure, mill, east, west_ = works(m, f)
    ring = warehouse(m, f)
    return dict(places={"snuff-can": (can, 17.0), "snuff-pack": (pack, 13.1), "snuff-cure": (cure, 21.2), "snuff-mill": (mill, 11.9),
                        "snuff-engine": (east, 8.6), "snuff-store": (ring, 7.0), "snuff-office": (office(m, f), 6.9)},
                extra=[west_, rect(-26.4, 90.0, -2.8, 134.5), rect(-20.0, -17.2, -10.6, 18.1), rect(10.8, 31.9, 16.4, 89.3), rect(13.2, -14.8, 16.6, 27.8), rect(88.4, -35.2, 94.4, 63.2), rect(39.8, -25.8, 43.6, 68.6), rect(-26.2, 52.0, -22.6, 64.4), rect(-20.2, 115.6, 14.6, 122.4)])
