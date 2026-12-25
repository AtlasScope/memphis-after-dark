"""First Presbyterian Church, 1884, by Edward Culliatt Jones: red brick, round arches, stone-capped buttresses.

Plan, roof pitches and the tower are lidar; the fronts follow photographs of 2004 taken for the National Register from
all four sides. The coloured glass is invented, and its glow after dark assumes that the church is in use on
Christmas Eve. North is +v; the front is on Poplar Avenue.
"""
import numpy as np
import shapely

from brickwork import *

RED = (132, 88, 76)
TRIM = (206, 198, 184)
SLATE = (142, 131, 114)
B = dict(color=RED, mat=BRICK)
T = dict(color=TRIM, mat=MATTE)
ROOF = dict(color=SLATE, mat=MATTE)
DARK = dict(color=(118, 72, 60), mat=BRICK)
F0, F1, FRONT, MID = -4.9, 15.9, -20.9, 5.5  # the front hall
FOOT_ = -1.6


def round_top(s, w, y0, y1, steps=8):
    return arch_shape(s, w, y0, y1, steps=steps)


def hoods(b, a, c, holes, wide, out=0.10, low=None, **kw):
    """Raised brick rims over arched openings, from the springing upwards."""
    at, right = on_wall(a, c, 0.0, 0.0)
    for h in holes:
        x0, y0, x1, y1 = h.bounds
        cut = shapely.box(-1e3, y1 - (x1 - x0) / 2 - 0.1 if low is None else low, 1e3, 1e3)
        sheet(b, h.buffer(wide, join_style="mitre").difference(h.buffer(0.02, join_style="mitre")).intersection(cut), at, right, (0, 1, 0), front=out, back=0.0, **kw)
    return b


def front(m, f):
    a, c = (F0, FRONT), (F1, FRONT)
    n, k = F1 - F0, MID - F0
    slope = (17.95 - 8.3) / (n / 2)
    shape = blob([(0, FOOT_), (n, FOOT_), (n, 8.3), (n / 2, 17.95), (0, 8.3)])
    door = round_top(k, 4.2, 0.75, 7.1, steps=12)
    upper = [round_top(k + d, 0.78, 9.25, y, 6) for d, y in ((-1.12, 11.55), (0, 11.95), (1.12, 11.55))]
    upper += [shapely.Point(k, 13.35).buffer(0.60, 4), shapely.Point(k - 1.02, 12.28).buffer(0.44, 3), shapely.Point(k + 1.02, 12.28).buffer(0.44, 3)]
    low = []
    for s in (2.95, n - 2.95):
        low += [round_top(s - 0.47, 0.72, 1.35, 4.15, 6), round_top(s + 0.47, 0.72, 1.35, 4.15, 6), shapely.Point(s, 5.15).buffer(0.66, 4)]
    church_wall(m, f, a, c, shape, upper + low, depth=0.3, seed=3, **B)
    behind(m, a, c, shape, 0.42, 7.5, **B)
    # The portal is cut deeper than the windows: put it in as a dark recess framed by two brick rings.
    at, right = on_wall(a, c, 0.0, 0.0)
    wood = dict(color=(92, 62, 46), mat=WOOD)
    sheet(m, door, at, right, (0, 1, 0), front=0.012, color=(58, 40, 32), mat=WOOD, ao=0.5)
    for wide, out in ((0.42, 0.24), (0.85, 0.12)):
        sheet(m, door.buffer(wide, join_style="mitre").difference(door.buffer(wide - 0.42, join_style="mitre")).intersection(shapely.box(0, 0.75, n, 20)), at, right, (0, 1, 0), front=out, back=0.0, **B)
    for d in (-1, 1):
        blk(m, MID + d * 2.55 - 0.42, MID + d * 2.55 + 0.42, FRONT - 0.32, FRONT, 4.70, 5.02, skip="bn", **T)
        for j in range(2):
            f.box(up((MID + d * (0.34 + 0.66 * j), FRONT - 0.05), 2.35), (0.60, 2.9, 0.06), **wood)
            for y in (1.6, 3.0):
                f.box(up((MID + d * (0.34 + 0.66 * j), FRONT - 0.10), y), (0.40, 0.95, 0.04), color=(74, 50, 38), mat=WOOD)
    m.box(up((MID, FRONT - 0.09), 4.05), (4.2, 0.34, 0.16), **wood)
    m.box(up((MID, FRONT - 0.09), 4.85), (4.2, 0.22, 0.16), **wood)
    for t in np.linspace(0.16, np.pi - 0.16, 9):  # fanlight
        f.beam(up((MID + np.cos(t) * 0.5, FRONT - 0.06), 4.98 + np.sin(t) * 0.5), up((MID + np.cos(t) * 2.04, FRONT - 0.06), 4.98 + np.sin(t) * 2.0), 0.07, 0.07, **wood)
    hoods(m, a, c, [upper[3]], 0.42, low=13.2, **DARK)
    hoods(m, a, c, [round_top(k, 3.3, 9.2, 13.0, 8)], 0.30, low=11.4, **DARK)
    hoods(m, a, c, [round_top(s, 1.9, 1.3, 5.95, 8) for s in (2.95, n - 2.95)], 0.30, low=4.95, **DARK)
    for s, y in ((k, 7.05), (k, 14.35), (2.95, 5.95), (n - 2.95, 5.95)):  # keystones, once carved with sunflowers
        sheet(m, blob([(s - 0.20, y), (s + 0.20, y), (s + 0.32, y + 0.85), (s - 0.32, y + 0.85)]), at, right, (0, 1, 0), front=0.3, back=0.0, **T)
    for y, h in ((8.72, 0.22), (5.02, 0.16)):
        for s0, s1 in ((0.9, 5.0), (5.95, n - 5.95), (n - 5.0, n - 0.9)) if y > 6 else ((0.9, 1.9), (4.1, 5.0), (n - 5.0, n - 4.1), (n - 1.9, n - 0.9)):
            rails(m, (F0 + s0, FRONT), (F0 + s1, FRONT), [y], h, 0.10, **DARK)
    buttress(m, a, c, [0.5, 5.45, n - 5.45, n - 0.5], 0.95, [(3.45, 0.85), (8.0, 0.5)], FOOT_, TRIM, slope=1.6, **B)
    for s in (5.45, n - 5.45):
        ribs(m, a, c, [s], 8.0, 8.3 + slope * 5.45 + 0.5, 0.95, 0.42, **B)
        pinnacle(m, (F0 + s, FRONT - 0.05), 8.3 + slope * 5.45 + 0.5, 2.3, **T)
    for s in (0.5, n - 0.5):
        ribs(m, a, c, [s], 8.0, 9.0, 0.95, 0.42, **B)
        pinnacle(m, (F0 + s, FRONT - 0.05), 9.0, 2.3, **T)
    for d in (-1, 1):
        m.beam(up((MID + d * (n / 2 + 0.15), FRONT + 0.2), 8.25), up((MID, FRONT + 0.2), 18.05), 0.72, 0.26, caps=True, **T)
    f.lathe([(0.16, 0), (0.10, 0.25), (0.26, 0.5), (0.0, 0.85)], center=up((MID, FRONT + 0.1), 18.1), sides=8, **T)
    stairs(m, (MID, FRONT - 3.0), (MID, FRONT - 0.9), 0.0, 0.75, 6.2, color=(176, 172, 162), mat=CONCRETE)
    blk(m, MID - 3.1, MID + 3.1, FRONT - 0.9, FRONT, -0.5, 0.75, color=(176, 172, 162), mat=CONCRETE)
    # Behind the gable the hall is a short wing with its own roof.
    for q in (((F0, -14.3), (F0, FRONT)), ((F1, FRONT), (F1, -18.6))):
        wall(m, *q, FOOT_, 7.8, **B)
    for u in (F0, F1 - 0.4):  # the shoulders of the front, seen from the side
        blk(m, u, u + 0.4, FRONT + 0.01, FRONT + 0.41, 7.4, 8.3, **B)
    gable(m, [(F1, FRONT + 0.4), (F1, -14.3), (F0, -14.3), (F0, FRONT + 0.4)], 7.75, 9.6, over=0.12, thick=0.2, **ROOF)
    sheet(m, blob([(0, FOOT_), (2.8, FOOT_), (2.8, 7.8), (0, 10.4)]), up((-2.1, -14.3), 0.0), (-1, 0, 0), (0, 1, 0), **B)


def sanctuary(m, f):
    u0, u1, v0, v1 = -2.2, 18.9, -14.4, 12.6
    eave, ridge = 9.95, 20.4
    gable(m, [(u1, v0 + 0.3), (u1, v1 - 0.3), (u0, v1 - 0.3), (u0, v0 + 0.3)], eave, ridge - eave, over=0.55, thick=0.2, **ROOF)
    east, west = ((u1, -12.8), (u1, 10.4)), ((u0, 10.4), (u0, v0))
    for a, c, seed in ((*east, 11), (*west, 12)):
        n = axes(a, c)[2]
        k = 6
        bay = n / k
        at = [bay * (i + 0.5) for i in range(k)]
        high = [round_top(s, 1.35, 5.45, 8.85) for s in at]
        low = [round_top(s, 1.15, 1.25, 3.3) for s in at]
        church_wall(m, f if seed == 11 else None, a, c, (FOOT_, eave), high + low, depth=0.28, seed=seed, **B)
        hoods(f, a, c, high + low, 0.24, out=0.08, **DARK)
        ribs(m, a, c, at, 5.20, 5.45, 1.75, 0.16, foot=True, **T)
        ribs(f, a, c, at, 1.02, 1.25, 1.5, 0.14, foot=True, **T)
        buttress(m, a, c, [bay * i for i in range(1, k)] + ([] if seed == 11 else [0.45, n - 0.45]), 0.72, [(3.1, 0.95), (6.9, 0.55)], FOOT_, TRIM, slope=1.5, **B)
        ribs(m, a, c, [bay * i for i in range(1, k)], 6.9, eave - 0.55, 0.6, 0.14, **B)
        rails(m, a, c, [4.45], 0.18, 0.08, **DARK)
        corbels(f, a, c, eave - 0.55, step=0.55, **DARK)
    for a, c, y in (((u1, 10.4), (u1, v1), 7.5), ((u0, v1), (u0, 10.4), 7.5), ((u1, v0), (u1, -12.8), FOOT_)):
        wall(m, a, c, y, eave, **B)
    wall(m, (18.4, v0), (u1, v0), FOOT_, 7.0, **B)
    # Gable walls: the south one rises over the front hall behind a stepped corbel table.
    for a, c, flip in (((u0, v0), (u1, v0), 1), ((u1, v1), (u0, v1), -1)):
        n = u1 - u0
        g = blob([(0, 7.0), (n, 7.0), (n, eave), (n / 2, ridge + 0.4), (0, eave)])
        pierced(m, a, c, g, [shapely.Point(n / 2, 17.6).buffer(0.55, 4)], depth=0.25, **B)
        at, right = on_wall(a, c, 0.0, 0.0)
        sheet(m, shapely.Point(n / 2, 17.6).buffer(0.55, 4), at, right, (0, 1, 0), front=-0.25, color=(34, 30, 32), mat=GLASS)
        for d in (-1, 1):
            p, q = up((8.35 + d * 10.75, a[1] + 0.15 * flip), eave + 0.02), up((8.35, a[1] + 0.15 * flip), ridge + 0.5)
            m.beam(p, q, 0.6, 0.24, caps=True, **T)
            for i in range(9):  # steps of brick under the slope
                x, y = 8.35 + d * (0.7 + i * 0.75), ridge - 0.55 - (0.7 + i * 0.75) * 0.99
                f.box(up((x, a[1] - 0.09 * flip), y), (0.34, 0.5, 0.18), **DARK)
    for v in (-8.6, -4.4, 2.1, 6.7):  # ventilators on the ridge
        m.lathe([(0.42, -0.5), (0.42, 0.45), (0.72, 0.5), (0.72, 0.72), (0.0, 0.95)], center=up((8.35, v), ridge + 0.1), sides=12, color=(120, 104, 92), mat=PAINT)
    blk(m, 9.6, 10.7, 11.3, 12.5, 18.0, 22.0, **B)
    blk(m, 9.5, 10.8, 11.2, 12.6, 21.6, 21.9, **DARK)


def tower(m, f):
    u0, u1, v0, v1 = 13.55, 18.45, -18.6, -13.35
    ring = rect(u0, v0, u1, v1)
    for i in range(4):
        a, c = side(ring, i)
        n = axes(a, c)[2]
        h = n / 2
        eye = shapely.Point(h, 7.25).buffer(0.52, 4)
        blind = [round_top(h + d, 0.62, 9.65, 10.85, 5) for d in (-0.95, 0, 0.95)]
        panels = [shapely.box(h + d - 0.42, 12.95, h + d + 0.42, 14.55) for d in (-1.05, 0, 1.05)]
        portal = [round_top(h, 1.75, 0.6, 4.35)] if i == 1 else []
        pierced(m, a, c, shapely.box(0, FOOT_, n, 15.5), [eye] + blind + panels + portal, depth=0.22, **B)
        at, right = on_wall(a, c, 0.0, 0.0)
        for h_ in blind + panels:
            sheet(m, h_, at, right, (0, 1, 0), front=-0.22, ao=0.6, **DARK)
        sheet(m, eye, at, right, (0, 1, 0), front=-0.22, color=(40, 36, 42), mat=GLASS, light=0.003, prog=WITH_LAMPS)
        disc(m, on_wall(a, c, h, 7.25)[0], right, 1.05, 0.10, r0=0.66, sides=16, **DARK)
        for p_ in portal:
            sheet(m, p_, at, right, (0, 1, 0), front=-0.22, color=(66, 44, 34), mat=WOOD, ao=0.5)
            hoods(m, a, c, [p_], 0.42, out=0.16, **DARK)
        for y, d, t in ((11.75, 0.24, 0.42), (14.85, 0.22, 0.34), (15.55, 0.16, 0.36)):
            rails(m, a, c, [y], t, d, **T)
        rails(f, a, c, [12.62], 0.2, 0.12, **T)
        corbels(f, a, c, 11.05, step=0.42, h=0.36, d=0.16, band=0.18, **DARK)
        # Open belfry: three arches on slender columns, front and back of the wall.
        bell = shapely.union_all([round_top(h + d, 1.0, 16.05, 19.15, 6) for d in (-1.16, 0, 1.16)] + [shapely.box(h - 1.66, 16.05, h + 1.66, 18.35)])
        pierced(m, a, c, shapely.box(0, 15.5, n, 21.15), [bell], depth=0.5, **B)
        t, o, _ = axes(a, c)
        back = (tuple(np.asarray(c) - o * 0.5 - t * 0.5), tuple(np.asarray(a) - o * 0.5 + t * 0.5))
        pierced(m, *back, shapely.box(0, 15.9, n - 1.0, 21.0), [shapely.affinity.translate(bell, -0.5, 0)], depth=0.0, **(DARK | {"ao": 0.7}))
        for d in (-1.66, -0.58, 0.58, 1.66):
            p = np.asarray(a) + t * (h + d) - o * 0.24
            m.lathe([(0.19, 0), (0.19, 0.22), (0.12, 0.3), (0.115, 1.95), (0.24, 2.3), (0.24, 2.42)], center=up(p, 16.0), sides=8, **T)
        hoods(f, a, c, [round_top(h + d, 1.0, 16.05, 19.15, 6) for d in (-1.16, 0, 1.16)], 0.16, out=0.07, low=18.66, **T)
        arcade(m, a, c, 19.95, 20.85, step=0.56, rise=0.52, out=0.14, color=(188, 170, 152), mat=MATTE)
        rails(m, a, c, [19.62], 0.16, 0.12, **T)
        rails(m, a, c, [20.85], 0.34, 0.22, back=0.5, free=True, **T)
        buttress(m, a, c, [0.42, n - 0.42], 0.8, [(4.4, 0.95), (8.75, 0.55)], FOOT_, TRIM, slope=1.6, **B)
    lid(m, ring, 15.95, color=(120, 100, 90), ao=0.5)
    lid(m, ring, 20.3, color=SLATE)
    soffit(m, grow(ring, -0.5), 20.0, color=(90, 70, 60), ao=0.3)
    for p in ring:
        f.lathe([(0.2, 0), (0.12, 0.2), (0.2, 0.36), (0.0, 0.62)], center=up(p, 21.2), sides=6, **T)
        f.lathe([(0.24, 0), (0.24, 0.3), (0.0, 0.75)], center=up(p, 12.15), sides=6, **T)


def wings(m, f):
    """The hall across the back, with a lower wing at its west end, and the brick carport."""
    sash = m.glazing(4.0, 4.7, 1.9, 2.35, lift=0.2, recess=0.2, mull=(0.95, 1.17), bar=0.06, use=CHURCH, frame=(214, 208, 196), blinds=0.6)
    u0, u1, v0, v1, eave, ridge = -22.6, 22.3, 10.4, 20.5, 8.65, 13.65
    a, c = (u1, v0), (u1, v1)
    n, h = v1 - v0, (v1 - v0) / 2
    at_ = [h - 3.0, h, h + 3.0]
    high, low = [round_top(s, 1.55, 5.65, 8.3) for s in at_], [round_top(s, 1.55, 1.5, 4.2) for s in at_]
    church_wall(m, f, a, c, blob([(0, FOOT_), (n, FOOT_), (n, eave), (h, ridge + 0.45), (0, eave)]), high + low + [shapely.Point(h, 11.2).buffer(0.36, 4)], depth=0.25, seed=21, level=0.003, **B)
    hoods(m, a, c, high + low, 0.36, out=0.08, **DARK)
    ribs(m, a, c, at_, 5.42, 5.65, 2.0, 0.16, foot=True, **T)
    ribs(m, a, c, at_, 1.27, 1.50, 2.0, 0.16, foot=True, **T)
    rails(m, a, c, [4.95, 8.6], 0.16, 0.08, **DARK)
    buttress(m, a, c, [0.35, n - 0.35], 0.75, [(3.7, 0.75), (7.5, 0.45)], FOOT_, TRIM, slope=1.6, **B)
    for d in (-1, 1):
        m.beam(up((u1 - 0.12, v0 + h + d * (h + 0.2)), eave), up((u1 - 0.12, v0 + h), ridge + 0.55), 0.6, 0.22, caps=True, **T)
    wall(m, (u1, v1), (-13.4, v1), FOOT_, 0.4, **B)
    wall(m, (u1, v1), (-13.4, v1), 0.4, eave, part=sash, cols=9, rows=2, **B)
    wall(m, (u0, v1), (u0, 7.9), FOOT_, 0.4, **B)
    wall(m, (u0, v1), (u0, 7.9), 0.4, eave, part=sash, cols=3, rows=2, **B)
    wall(m, (-13.4, v1), (u0, v1), FOOT_, eave, **B)
    for a, c in (((u0, 7.9), (-13.2, 7.9)), ((-13.2, 7.9), (-13.2, v0)), ((-13.2, v0), (-2.2, v0)), ((18.9, v0), (u1, v0))):
        wall(m, a, c, FOOT_, eave, **B)
    gable(m, rect(u0 + 4.7, v0, u1 - 0.3, v1), eave, ridge - eave, over=0.35, thick=0.18, **ROOF)
    gable(m, [(-13.2, 8.0), (-13.2, v1), (u0, v1), (u0, 8.0)], eave - 0.1, 13.05 - eave, over=0.35, thick=0.18, wall=(RED, BRICK), **ROOF)
    blk(m, 3.5, 5.0, 13.7, 15.2, 11.5, 20.6, **B)
    blk(m, 3.4, 5.1, 13.6, 15.3, 20.2, 20.5, **DARK)
    m.lathe([(0.36, 0), (0.36, 0.5), (0.5, 0.55), (0.5, 0.7), (0.0, 0.72)], center=up((4.25, 14.45), 20.6), sides=10, color=(150, 148, 142), mat=PAINT)
    # A flat roof fills the valley between the hall and the church.
    blk(m, 3.4, 16.0, 12.3, 15.6, 9.0, 13.95, skip="b", **B)
    blk(m, 3.3, 16.1, 12.2, 15.7, 13.8, 14.0, skip="", color=MEMBRANE)
    # Link to the chapel, a porch at the back, and the carport on brick posts.
    slab(m, rect(-16.0, 20.5, -11.9, 23.7), 4.1, 4.4, bottom=True, color=TRIM, mat=CONCRETE)
    for u in (-15.7, -12.2):
        blk(m, u - 0.2, u + 0.2, 23.1, 23.5, 0.0, 4.1, skip="tb", **B)
    wall(m, (-9.9, 7.6), (-2.2, 7.6), FOOT_, 5.4, **B)
    lid(m, rect(-9.9, 7.6, -2.2, v0), 5.4, color=MEMBRANE)
    gable(m, [(12.9, 20.7), (12.9, 29.2), (4.1, 29.2), (4.1, 20.7)], 4.75, 0.95, over=0.35, thick=0.22, wall=(RED, BRICK), **ROOF)
    soffit(m, rect(4.1, 20.7, 12.9, 29.2), 4.76, color=(150, 140, 130))
    for u, v in ((4.4, 24.8), (12.6, 24.8), (4.4, 28.9), (12.6, 28.9)):
        blk(m, u - 0.3, u + 0.3, v - 0.3, v + 0.3, -1.0, 4.8, **B)


def chapel(m, f):
    """The chapel of 1955 beside the old church, in lighter brick, with a tall blank arch and a stone cross."""
    light = dict(color=(164, 112, 92), mat=BRICK)
    u0, u1, v0, v1 = -22.35, -9.4, -20.3, 7.85
    ring = rect(u0, v0, u1, v1)
    plain = m.glazing(3.9, 4.6, 1.15, 2.3, lift=0.2, recess=0.2, mull=(0, 0.76), bar=0.05, arch=1.0, use=CHURCH, frame=(200, 192, 176), glass=(52, 48, 56), blinds=0.7)
    for i in range(4):
        a, c = side(ring, i)
        wall(m, a, c, -1.6, 0.4, **light)
        wall(m, a, c, 0.4, 9.6, part=0 if i in (0, 2) else plain, cols=7, rows=2, margin=0.0 if i in (0, 2) else 0.3, **light)
        wall(m, a, c, 9.6, 9.75, **light)
    roof(m, ring, 9.2, 0.55, 0.35, color=MEMBRANE, wall_color=light["color"], mat=BRICK, coping=TRIM)
    a, c = (-20.6, v0 - 0.35), (-11.2, v0 - 0.35)
    n = 9.4
    high = [round_top(s, 1.0, 5.2, 7.5) for s in (1.75, n - 1.75)]
    low = [round_top(s, 0.95, 1.2, 2.55) for s in (1.75, n - 1.75)]
    blank = round_top(n / 2, 2.25, 0.4, 8.9, 10)
    shape = blob([(0, -1.6), (n, -1.6), (n, 10.1), (n / 2, 11.75), (0, 10.1)])
    church_wall(m, f, a, c, shape, high + low, depth=0.25, seed=31, level=0.003, **light)
    behind(m, a, c, shape, 0.34, 9.0, **light)
    at, right = on_wall(a, c, 0.0, 0.0)
    sheet(m, blank.buffer(0.22, join_style="mitre").difference(blank).intersection(shapely.box(0, 0.4, n, 20)), at, right, (0, 1, 0), front=0.10, back=0.0, **light)
    hoods(f, a, c, high + low, 0.22, out=0.07, **light)
    ribs(f, a, c, [1.75, n - 1.75], 4.95, 5.2, 1.35, 0.14, foot=True, **T)
    cross = shapely.union_all([shapely.box(n / 2 - 0.11, 6.2, n / 2 + 0.11, 8.5), shapely.box(n / 2 - 0.6, 7.7, n / 2 + 0.6, 7.92), shapely.Point(n / 2, 7.81).buffer(0.46, 4).difference(shapely.Point(n / 2, 7.81).buffer(0.32, 4))])
    sheet(m, cross, at, right, (0, 1, 0), front=0.12, back=0.0, **T)
    for d in (-1, 1):
        p, q = up((-15.9 + d * 4.8, v0 - 0.3), 10.12), up((-15.9, v0 - 0.3), 11.82)
        m.beam(p, q, 0.6, 0.22, caps=True, **T)
        s0, s1 = (0.0, n / 2) if d < 0 else (n / 2, n)
        cuts = [arch_shape(s0 + 0.31 + 0.58 * i, 0.38, 0, 10.0 + (1 - abs(s0 + 0.31 + 0.58 * i - n / 2) / (n / 2)) * 1.6 - 0.42, steps=4) for i in range(8)]
        slant = blob([(s0, 9.35 if d < 0 else 11.0), (s1, 11.0 if d < 0 else 9.35), (s1, 11.75 if d < 0 else 10.1), (s0, 10.1 if d < 0 else 11.75)])
        sheet(m, slant.difference(shapely.union_all(cuts)), at, right, (0, 1, 0), front=0.10, back=0.0, **T)
    for q in (((-20.6, v0), (-20.6, v0 - 0.35)), ((-11.2, v0 - 0.35), (-11.2, v0))):
        wall(m, *q, -1.6, 10.1, **light)
    slab(m, rect(-20.5, v0 - 0.3, -11.3, v0 + 0.3), 9.6, 10.0, **light)


def build(m, f):
    front(m, f)
    sanctuary(m, f)
    tower(m, f)
    wings(m, f)
    chapel(m, f)
    plan = [(-22.4, -20.7), (-9.4, -20.7), (-9.4, -14.4), (F0, -14.4), (F0, FRONT), (F1, FRONT), (18.45, -18.6), (18.9, 10.4), (22.3, 10.4), (22.3, 20.5), (12.9, 20.5), (12.9, 29.2), (4.1, 29.2), (4.1, 20.5), (-11.9, 20.5), (-11.9, 23.7), (-16.0, 23.7), (-16.0, 20.5), (-22.6, 20.5)]
    return dict(places={"firstpres": (plan, 21.0)})
