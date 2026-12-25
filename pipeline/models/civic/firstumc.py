"""First United Methodist Church at Second and Poplar, with its Sunday school of the 1920s and the hall behind.

The church burnt down in 2006; the new one was a steel frame when the lidar flew in 2017. Plan, eaves, ridge and the
tower's width come from that frame, the skin and the spire from a photograph of the finished building (the tower's
brick scaled to the frame), the roofs from the aerial of 2025. The doorway is half hidden by a tree in the photograph.
"""
from brickwork import *

TAN = (221, 199, 162)
EARTH = (172, 150, 124)
RUBBLE = (144, 132, 113)
SLATE = (98, 102, 111)
IRON = (52, 54, 58)
STEEL = (98, 100, 102)
CREAM = (216, 202, 174)
WHITE = (240, 240, 238)
OLD = (170, 160, 146)
BLUE = (112, 150, 190)
T, D = dict(color=TAN, mat=BRICK), dict(color=EARTH, mat=BRICK)
CAPSTONE = (200, 181, 152)
WEST, SOUTH, NORTH, MID = -16.2, -29.6, -13.6, -21.6
EAVE, RIDGE, SLOPE = 12.7, 18.8, 0.968
CROSS = 14.3  # where the cross wing begins
# Clear glass before a nave whose lamps burn on Christmas Eve, brighter towards the ceiling.
NAVE = dict(color=(74, 57, 40), mat=GLASS, light=lambda p: np.interp(p[:, 1], [2.0, 15.0], [0.0008, 0.0021]), prog=WITH_LAMPS)


def tower(m, f):
    """A square tower with thick corner piers, a round vent on each face, a white louvred lantern and a spire."""
    cu, cv, r = -12.2, -30.0, 3.05
    ring = rect(cu - r, cv - r, cu + r, cv + r)
    for i in range(4):
        a, c = side(ring, i)
        wall(m, a, c, FOOT, 19.9, **T)
        wall(m, a, c, FOOT, 2.2, out=0.32, color=RUBBLE, mat=STONE)
        # Corner piers: thick below the water table, thinner above, ending in a stone cap at 17 m.
        at_ = 0.425, 2 * r - 0.425
        for lo, hi, w, d, kw in ((FOOT, 2.2, 1.45, 0.54, dict(color=RUBBLE, mat=STONE)), (2.2, 8.6, 1.2, 0.32, D), (8.6, 16.6, 1.05, 0.2, D),
                                 (16.6, 17.1, 1.15, 0.26, dict(color=CAPSTONE)), (17.1, 18.4, 0.95, 0.12, D)):
            ribs(m, a, c, at_, lo, hi, w, d, **kw)
        rails(f, a, c, [8.5], 0.26, 0.08, **D)
        rails(f, a, c, [15.5], 0.2, 0.05, **D)
        at, right = on_wall(a, c, r, 14.2)
        disc(m, at, right, 1.2, 0.08, 0.0, 28, 0.94, **D)
        disc(m, at, right, 0.94, 0.03, None, 28, color=(206, 204, 196), mat=PAINT)
        for k in range(9):  # louvres
            y = -0.76 + k * 0.19
            half = np.sqrt(max(0.0, 0.9**2 - y * y))
            sheet(f, shapely.box(-half, y - 0.03, half, y + 0.03), at, right, (0, 1, 0), 0.06, None, color=(150, 146, 138), mat=PAINT)
    # The church's name on the two faces that look at the crossing.
    for i in (0, 3):
        a, c = side(ring, i)
        for words, y, cap, weight in (("MEMPHIS", 5.15, 0.47, 500), ("FIRST", 4.2, 0.68, 600), ("UNITED METHODIST", 3.74, 0.215, 600), ("CHURCH", 2.92, 0.5, 600)):
            at, right = on_wall(a, c, r, y, 0.02)
            f.text(words, at, right, (0, 1, 0), cap, font="eb-garamond", weight=weight, depth=0.04, curve=2, color=(28, 28, 30), mat=PAINT)
        at, right = on_wall(a, c, r, 6.0, 0.0)
        house = lambda k, lift=0.0: Polygon([(-0.55 * k, lift), (0.55 * k, lift), (0.55 * k, 1.35 * k + lift), (0, 1.95 * k + lift), (-0.55 * k, 1.35 * k + lift)])
        sheet(f, house(1).difference(house(0.8, 0.12)), at, right, (0, 1, 0), 0.05, 0.0, color=BLUE, mat=PAINT)
        sheet(f, house(0.62, 0.42).difference(house(0.46, 0.5)), at, right, (0, 1, 0), 0.05, 0.0, color=BLUE, mat=PAINT)
        sheet(f, shapely.box(-0.04, 0.6, 0.04, 1.25).union(shapely.box(-0.18, 0.95, 0.18, 1.02)), at, right, (0, 1, 0), 0.05, 0.0, color=BLUE, mat=PAINT)
    # A dark skirt of shingles leads over to the lantern.
    sweep(m, ring, [(0.16, 19.9), (0.16, 20.5)], color=(96, 92, 92), mat=PAINT)
    soffit(m, grow(ring, 0.16), 19.9, color=(96, 92, 92))
    top = 22.9
    q0, q1 = ccw(grow(ring, 0.16)), ccw(rect(cu - 1.62, cv - 1.62, cu + 1.62, cv + 1.62))
    for i in range(4):
        j = (i + 1) % 4
        m.flat([up(q0[i], 20.5), up(q0[j], 20.5), up(q1[j], top), up(q1[i], top)], [(0, 1, 2, 3)], color=(84, 86, 92), mat=MATTE)
    lantern = rect(cu - 1.5, cv - 1.5, cu + 1.5, cv + 1.5)
    lid(m, lantern, top, color=WHITE, mat=PAINT)
    for i in range(4):
        a, c = side(lantern, i)
        face = Polygon([(0, top), (3, top), (3, 27.2), (3.42, 27.2), (1.5, 28.7), (-0.42, 27.2), (0, 27.2)])
        hole = arch_shape(1.5, 1.25, 23.7, 26.9, steps=8)
        pierced(m, a, c, face, [hole], 0.18, color=WHITE, mat=PAINT)
        at, right = on_wall(a, c, 0, 0)
        sheet(m, hole, at, right, (0, 1, 0), -0.18, color=(176, 178, 178), mat=PAINT)
        for k in range(12):
            y = 23.8 + k * 0.26
            part = shapely.box(0.8, y, 2.2, y + 0.07).intersection(hole)
            sheet(f, part, at, right, (0, 1, 0), -0.08, None, color=WHITE, mat=PAINT)
        ribs(f, a, c, [0.14, 2.86], top, 27.0, 0.28, 0.08, color=WHITE, mat=PAINT)
    # Four small gables, and out of their crossing the eight-sided spire.
    e, k = 1.74, 1.98
    for r_ in (rect(cu - e, cv - k, cu + e, cv + k), [(cu + k, cv - e), (cu + k, cv + e), (cu - k, cv + e), (cu - k, cv - e)]):
        gable(m, r_, 27.0, 1.72, over=0.0, thick=0.26, color=(232, 232, 230), mat=PAINT)
    m.lathe([(1.12, 27.8), (0.98, 28.6), (0.06, 37.0)], center=(cu, 0, -cv), sides=8, smooth=False, color=WHITE, mat=PAINT)
    m.box((cu, 37.6, -cv), (0.07, 1.5, 0.07), color=(210, 212, 214), mat=METAL)
    m.box((cu, 37.85, -cv), (0.75, 0.07, 0.07), color=(210, 212, 214), mat=METAL)


def nave(m, f):
    # West gable with a tall window, two lancets above and two beside the door.
    a, c = (WEST, NORTH), (WEST, SOUTH + 2.0)
    n = axes(a, c)[2]
    mid = NORTH - MID
    slope = SLOPE
    shape = Polygon([(0, FOOT), (n, FOOT), (n, RIDGE - (n - mid) * slope + 0.5), (mid, RIDGE + 0.5), (0, RIDGE - mid * slope + 0.5)])
    great = lancet(mid, 3.0, 8.9, 15.0, 6)
    slits = [lancet(mid + k, 0.85, 9.7, 12.3, 4) for k in (-3.7, 3.7)] + [lancet(mid + k, 0.85, 2.1, 4.9, 4) for k in (-4.0, 4.0)]
    door = arch_shape(mid, 4.0, 1.0, 5.6, steps=8)
    pierced(m, a, c, shape, [great, *slits, door], 0.4, **T)
    behind(m, a, c, shape, 0.45, 10.0, **T)
    wall(m, c, (-15.0, c[1]), FOOT, 13.4, **T)  # the corner beside the tower
    at, right = on_wall(a, c, 0, 0)
    for k, h in enumerate([great, *slits]):
        sheet(m, h, at, right, (0, 1, 0), -0.4, **NAVE)
        sheet(f if k else m, h.buffer(0.42 if not k else 0.24, join_style="mitre").difference(h), at, right, (0, 1, 0), 0.05, 0.0, **D)
        ring = h.difference(h.buffer(-0.07, join_style="mitre"))
        sheet(f, ring, at, right, (0, 1, 0), -0.32, -0.4, color=(226, 222, 210), mat=PAINT)
    # Tracery of the great window: two lancets under a shared head.
    x0 = mid - 1.5
    bars = shapely.union_all([shapely.box(mid - 0.05, 8.9, mid + 0.05, 12.7), shapely.box(x0, 12.55, x0 + 3, 12.65), shapely.box(x0, 10.6, x0 + 3, 10.7), *[lancet(mid + s, 1.5, 12.0, 14.3, 5).exterior.buffer(0.05) for s in (-0.75, 0.75)]])
    sheet(f, bars.intersection(great), at, right, (0, 1, 0), -0.3, -0.4, color=(226, 222, 210), mat=PAINT)
    # The door: three pairs of cream frames in a round arch of stone.
    sheet(m, door.buffer(0.55, join_style="mitre").difference(door).intersection(shapely.box(0, 1.0, n, 9)), at, right, (0, 1, 0), 0.3, 0.0, color=RUBBLE, mat=STONE)
    sheet(m, door, at, right, (0, 1, 0), -0.4, **NAVE | dict(light=0.0028))
    frame = shapely.union_all([shapely.box(mid - 2 + k * 4 / 6 - 0.07, 1.0, mid - 2 + k * 4 / 6 + 0.07, 3.6) for k in range(7)] + [shapely.box(mid - 2, 3.45, mid + 2, 3.75), shapely.box(mid - 2, 1.0, mid + 2, 1.7)])
    sheet(f, frame.intersection(door), at, right, (0, 1, 0), -0.3, -0.4, color=(232, 226, 206), mat=PAINT)
    stairs(m, (WEST - 1.9, MID), (WEST - 0.5, MID), 0.5, 1.0, 6.0, color=(168, 160, 146), mat=CONCRETE)
    blk(m, WEST - 0.5, WEST, MID - 3, MID + 3, FOOT, 1.0, color=(168, 160, 146), mat=CONCRETE)
    # A bay with a flat roof runs back from its north end; piers with stone caps stand on both faces of that corner.
    bay = (-8.6, NORTH), (WEST, NORTH)
    wall(m, *bay, FOOT, EAVE, **T)
    wall(m, (-8.6, -15.5), bay[0], FOOT, EAVE, **T)
    lid(m, rect(WEST, -15.6, -8.6, NORTH), EAVE - 0.05, color=MEMBRANE)
    for q, at_ in (((a, c), (0.62, n - 0.5)), (bay, (6.98,))):
        for lo, hi, w, d, kw in ((FOOT, 2.0, 1.4, 0.75, dict(color=RUBBLE, mat=STONE)), (2.0, 8.6, 1.2, 0.6, D), (8.6, 14.3, 1.05, 0.42, D), (13.0, 13.5, 1.15, 0.5, dict(color=CAPSTONE))):
            ribs(m, *q, at_, lo, hi, w, d, free=(11.0, 14.3) if hi > 14 else None, back=0.25 if hi > 14 else 0.0, **kw)
    rails(f, a, c, [8.5], 0.24, 0.06, ends=False, **D)
    # Long walls. South: a clerestory over a glazed aisle on a base of rough stone. North: plain brick.
    s0, s1 = (-9.15, SOUTH + 2.1), (CROSS, SOUTH + 2.1)
    wall(m, s0, s1, 8.6, 9.6, color=STEEL, mat=PAINT)
    wall(m, s0, s1, 9.6, 9.95, color=STEEL, mat=PAINT)
    wall(m, s0, s1, 9.95, 12.15, -0.03, **NAVE)
    wall(m, s0, s1, 12.15, 12.5, color=STEEL, mat=PAINT)
    ribs(m, s0, s1, [s for i in range(6) for s in np.linspace(0.32, 3.54, 5) + 0.15 + 3.858 * i], 9.95, 12.15, 0.05, 0.03, back=0.03, top=False, color=(206, 206, 200), mat=PAINT)
    aisle0, aisle1 = (-9.15, SOUTH - 0.4), (CROSS, SOUTH - 0.4)
    big = m.glazing(3.9, 3.85, 3.6, 3.75, recess=0.2, mull=(0, 0.9375), bar=0.06, frame=(214, 212, 202), use=CHURCH + ONE_ROOM, shop=True, level=0.005, cool=0.0, blinds=0.0)
    wall(m, aisle0, aisle1, FOOT, 2.25, color=RUBBLE, mat=STONE)
    wall(m, aisle0, aisle1, 2.25, 6.1, part=big, cols=6, rows=1, color=STEEL, mat=PAINT)
    wall(m, aisle0, aisle1, 6.1, 7.9, color=(124, 122, 118), mat=MATTE)
    posts = grid(0.15, 23.3, 6)
    ribs(m, aisle0, aisle1, [s + 3.858 * j / 3 for s in posts[:-1] for j in (1, 2)], 2.25, 6.1, 0.07, -0.1, back=0.2, top=False, color=(214, 212, 202), mat=PAINT)
    ribs(m, aisle0, aisle1, posts, 2.25, 7.8, 0.26, 0.24, color=STEEL, mat=PAINT)
    ribs(m, aisle0, aisle1, posts, FOOT, 2.35, 0.3, 0.46, color=(132, 130, 124), mat=CONCRETE)
    ribs(m, s0, s1, posts, 9.1, 12.4, 0.2, 0.16, top=False, color=STEEL, mat=PAINT)
    m.flat([up(p, y) for p, y in ((aisle0, 7.9), (aisle1, 7.9), (s1, 9.1), (s0, 9.1))], [(0, 1, 2, 3)], color=SLATE, mat=MATTE)
    rails(m, aisle0, aisle1, [7.75], 0.2, 0.25, color=STEEL, mat=PAINT)
    b0, b1 = (CROSS, -15.5), (WEST, -15.5)
    wall(m, b0, b1, FOOT, EAVE, **T)
    # The long roof runs through the cross wing to a gable of its own on the east side.
    e0, e1 = MID - 6.55, MID + 6.55
    h = lambda v: RIDGE - abs(v - MID) * slope
    for v0 in (e0, e1):
        p = [up((WEST + 0.3, v0), h(v0)), up((21.7, v0), h(v0)), up((21.7, MID), RIDGE), up((WEST + 0.3, MID), RIDGE)]
        m.flat(p if v0 < MID else p[::-1], [(0, 1, 2, 3)], color=SLATE, mat=MATTE)
    for p, q in (((WEST + 0.3, e0), (CROSS, e0)), ((CROSS, e1), (WEST + 0.3, e1))):
        rails(m, p, q, [h(e0) - 0.34], 0.3, 0.1, back=0.8, color=IRON, mat=PAINT)
    # Copings of the west gable.
    for v0, v1 in ((NORTH + 0.2, MID), (MID, SOUTH + 1.8)):
        m.beam(up((WEST + 0.1, v0), h(v0) + 0.55), up((WEST + 0.1, v1), h(v1) + 0.55), 0.62, 0.16, caps=True, color=(120, 116, 112), mat=PAINT)


def cross_wing(m, f):
    """The wing across the east end: a gable with a round vent at either end, one with three lancets towards the east."""
    u0, u1, v0, v1, um = CROSS, 21.9, -32.2, -12.6, 18.1
    eave, ridge = 12.9, 18.95
    k = (ridge - eave) / (um - u0)
    peak = Polygon([(0, FOOT), (7.6, FOOT), (7.6, eave + 0.45), (3.8, ridge + 0.45), (0, eave + 0.45)])
    vent = shapely.Point(3.8, 14.0).buffer(0.92, 6)
    coping = dict(color=(132, 128, 124), mat=PAINT)
    for a, c in (((u0, v0), (u1, v0)), ((u1, v1), (u0, v1))):
        pierced(m, a, c, peak, [vent], 0.12, **T)
        behind(m, a, c, peak, 0.3, 11.5, **T)
        at, right = on_wall(a, c, 3.8, 14.0)
        disc(m, at, right, 0.92, -0.1, None, 24, color=(206, 204, 196), mat=PAINT)
        disc(f, at, right, 1.18, 0.06, 0.0, 24, 0.92, **D)
        rails(f, a, c, [8.5], 0.24, 0.06, **D)
        wall(m, a, c, FOOT, 2.25, 0.08, color=RUBBLE, mat=STONE)
        rails(m, a, c, [2.13], 0.12, 0.08, under=False, color=RUBBLE, mat=STONE)
        t, o, _ = axes(a, c)
        y = lambda s: ridge + 0.5 - abs(s - 3.8) * k
        for p, q in ((0, 3.8), (3.8, 7.6)):
            m.beam(up(np.asarray(a) + t * p - o * 0.1, y(p)), up(np.asarray(a) + t * q - o * 0.1, y(q)), 0.6, 0.16, caps=True, **coping)
    for u, du in ((u0, 1), (u1, -1)):  # piers clasp the corners and end in stone caps, like those of the west front
        for v, dv in ((v0, 1), (v1, -1)):
            for lo, hi, d, kw in ((FOOT, 2.25, 0.6, dict(color=RUBBLE, mat=STONE)), (2.25, 13.9, 0.4, D), (13.9, 14.4, 0.46, dict(color=CAPSTONE)), (14.4, 15.2, 0.36, D)):
                (p, q), (r, s) = sorted((u - du * d, u + du * 0.85)), sorted((v - dv * d, v + dv * 0.85))
                blk(m, p, q, r, s, lo, hi, **kw)
    # The east side, whose gable carries the roof of the nave.
    a, c = (u1, v0), (u1, v1)
    mid, half, n = MID - v0, (RIDGE - eave) / SLOPE, v1 - v0
    east = Polygon([(0, FOOT), (n, FOOT), (n, eave), (mid + half, eave), (mid, RIDGE + 0.4), (mid - half, eave), (0, eave)])
    slits = [lancet(mid + d, 1.0, 5.0, 10.5, 4) for d in (-3, 0, 3)]
    pierced(m, a, c, east, slits, 0.3, **T)
    behind(m, a, c, east, 0.3, eave - 0.5, **T)
    at, right = on_wall(a, c, 0, 0)
    for s in slits:
        sheet(m, s, at, right, (0, 1, 0), -0.3, **NAVE)
        sheet(f, s.buffer(0.22, join_style="mitre").difference(s), at, right, (0, 1, 0), 0.05, 0.0, **D)
    for s0, y0, s1, y1 in ((mid - half - 0.1, eave, mid, RIDGE + 0.45), (mid, RIDGE + 0.45, mid + half + 0.1, eave)):
        m.beam(up((u1 - 0.1, v0 + s0), y0), up((u1 - 0.1, v0 + s1), y1), 0.6, 0.16, caps=True, **coping)
    wall(m, (u0, v1), (u0, MID + 5.2), FOOT, eave, **T)
    wall(m, (u0, MID - 5.2), (u0, v0), FOOT, eave, **T)
    R = dict(color=SLATE, mat=MATTE)
    m.flat([up((u0, v0), eave), up((um, v0), ridge), up((um, v1), ridge), up((u0, v1), eave)], [(0, 1, 2, 3)], **R)
    m.flat([up((u1, v0), eave), up((u1, v1), eave), up((um, v1), ridge), up((um, v0), ridge)], [(0, 1, 2, 3)], **R)


def school(m, f):
    """Pepper Memorial Sunday School: pale stone, five bays of windows in three storeys, a pierced parapet."""
    ring = rect(-17.2, -7.3, 26.0, 14.2)
    kw = dict(color=OLD, mat=STONE)
    cell = m.glazing(4.3, 3.95, 2.5, 2.3, lift=0.1, recess=0.3, mull=(1.25, 1.15), bar=0.05, frame=(86, 84, 80), use=SCHOOL, blinds=0.5, seed=0.07)
    side_cell = m.glazing(4.0, 3.95, 1.0, 1.5, lift=0.2, recess=0.2, mull=(0, 0.75), bar=0.05, frame=(210, 204, 192), use=SCHOOL, blinds=0.5, seed=0.08)
    for i, n, part in ((0, 10, cell), (1, 5, side_cell), (2, 10, cell), (3, 5, cell)):
        a, c = side(ring, i)
        kk = kw if i in (0, 3) else dict(color=(196, 184, 164), mat=BRICK)
        wall(m, a, c, FOOT, 1.2, **kk)
        wall(m, a, c, 1.2, 13.05, part=part, cols=n, rows=3, margin=0.3, **kk)
        wall(m, a, c, 13.05, 15.4, **kk)
        rails(m, a, c, [13.05], 0.35, 0.42, **kk)
        rails(m, a, c, [15.1], 0.3, 0.2, **kk)
        if i in (0, 3):
            arcade(f, a, c, 13.4, 15.1, step=0.95, rise=0.95, out=0.14, steps=3, **kw)
    roof(m, ring, 14.4, 1.0, 0.4, color=(74, 78, 88), wall_color=OLD, mat=STONE)
    blk(m, -4.6, 3.4, -7.3, 14.2, 14.4, 18.3, color=(214, 206, 190), mat=PAINT)
    lid(m, rect(-4.6, -7.3, 3.4, 14.2), 18.35, color=(74, 78, 88))
    blk(m, 13.9, 19.6, -12.2, -4.8, FOOT, 18.9, color=(222, 212, 192), mat=BRICK)
    lid(m, rect(14.3, -11.8, 19.2, -5.2), 18.95, color=(74, 78, 88))
    equipment(f, rect(4, -5, 24, 12), 14.4, 13, density=0.9)
    # The link between school and church: a pale gabled front, set back, with a tall window over its own door.
    front, back, top = -15.0, -6.0, 11.1
    pale = dict(color=CREAM, mat=BRICK)
    a, c = (front, -7.3), (front, NORTH)
    shape = Polygon([(0, FOOT), (6.3, FOOT), (6.3, top + 0.1), (3.15, 12.25), (0, top + 0.1)])
    win = arch_shape(3.15, 2.5, 3.6, 8.7, steps=8)
    pierced(m, a, c, shape, [win], 0.3, **pale)
    behind(m, a, c, shape, 0.35, top - 0.3, **pale)
    for v, w in ((-7.3, -10.45), (-10.45, NORTH)):
        y = lambda v: 12.3 - abs(v + 10.45) * 0.334
        m.beam(up((front + 0.14, v), y(v)), up((front + 0.14, w), y(w)), 0.56, 0.16, caps=True, color=(206, 200, 186))
    at, right = on_wall(a, c, 0, 0)
    sheet(m, win, at, right, (0, 1, 0), -0.3, **NAVE | dict(light=lambda p: np.interp(p[:, 1], [3.6, 8.7], [0.0012, 0.0024])))
    sheet(f, win.buffer(0.3, join_style="mitre").difference(win), at, right, (0, 1, 0), 0.06, 0.0, **D)
    bars = shapely.union_all([win.difference(win.buffer(-0.1, join_style="mitre")), *[shapely.box(3.15 + d - 0.05, 3.6, 3.15 + d + 0.05, 8.7) for d in (-0.42, 0.42)], *[shapely.box(1.9, y - 0.05, 4.4, y + 0.05) for y in (4.7, 5.9, 7.2)]])
    sheet(f, bars.intersection(win), at, right, (0, 1, 0), -0.22, -0.3, color=(232, 228, 214), mat=PAINT)
    doors = m.glazing(2.8, 2.5, 2.5, 2.35, recess=0.12, mull=(0.625, 1.0), bar=0.08, frame=(232, 226, 206), use=CHURCH + ONE_ROOM, level=0.006, shop=True)
    wall(m, (front, -9.05), (front, -11.85), 0.5, 3.0, out=0.1, part=doors, cols=1, rows=1, **pale)
    blk(m, front - 0.9, front, -12.6, -8.3, 3.05, 3.45, skip="e", color=(200, 190, 170), mat=MATTE)
    for v in (-12.35, -8.55):
        m.box((front - 0.3, 2.3, -v), (0.24, 0.42, 0.24), color=(255, 226, 184), light=0.05, prog=WITH_LAMPS)
    wall(m, (back, -15.5), (back, -7.3), FOOT, top, color=(196, 184, 164), mat=BRICK)
    lid(m, rect(front, -15.5, back, -7.3), top, color=(140, 142, 146))


def hall(m, f):
    ring = rect(-21.8, 17.6, 13.4, 36.0)
    kw = dict(color=(214, 202, 180), mat=BRICK)
    cell = m.glazing(4.4, 4.0, 2.6, 1.8, lift=0.2, recess=0.2, mull=(0.87, 0), bar=0.05, frame=(70, 72, 76), use=OFFICE, seed=0.04)
    for i, n in ((0, 8), (1, 4), (2, 8), (3, 4)):
        a, c = side(ring, i)
        wall(m, a, c, FOOT, 1.0, **kw)
        wall(m, a, c, 1.0, 9.0, part=cell, cols=n, rows=2, **kw)
        wall(m, a, c, 9.0, 10.9, **kw)
        rails(f, a, c, [8.9, 10.6], 0.24, 0.1, color=(226, 218, 200), mat=MATTE)
    roof(m, ring, 10.2, 0.7, 0.35, color=(70, 72, 80), wall_color=(214, 202, 180), roof_mat=CORRUGATED)
    equipment(f, ring, 10.2, 3, density=0.6)
    # Coloured squares painted on the pavement between hall and school, as the aerial of June 2025 shows them.
    tones = ((236, 214, 128), (222, 90, 100), (120, 200, 212))
    for i in range(12):
        for j in range(2):
            t = [0, 1, 1, 2, 2, 1, 2, 1, 0, 1, 0, 0][i] if (i + j) % 3 else (i * 2 + j) % 3
            if j and i < 5 and i % 2 == 0:
                continue
            u = 1.4 + i * 2.15
            lid(f, rect(u, 13.6 + 2.15 * j, u + 1.8, 15.4 + 2.15 * j), 0.72, color=tones[t], mat=PAINT)


def build(m, f):
    tower(m, f)
    nave(m, f)
    cross_wing(m, f)
    school(m, f)
    hall(m, f)
    whole = [(-16.9, -33.4), (21.9, -33.4), (21.9, -7.3), (26, -7.3), (26, 14.2), (-17.2, 14.2), (-17.2, -13.6), (-16.9, -13.6)]
    return dict(places={"firstumc": (whole, 28.0)}, extra=[rect(-21.8, 17.6, 13.4, 36)])
