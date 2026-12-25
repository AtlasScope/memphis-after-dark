"""North door of the Pyramid: a log front under the ledge, a green gable with the painted oval, open exit stairs.

Same axes as pyramid.py. Roofs, stairs and ledge are lidar; walls, doors, signs and antlers were measured in a photograph
taken by a visitor in spring, date unknown, after its camera had been solved on the joints of the steel. It shows the east
half: the west half is taken as its mirror image, without the burger sign.
"""
import numpy as np
from shapely.geometry import Point, Polygon, box

from .badge import badge
from .kit import *

PLASTER = (196, 166, 140)  # same paint as the ledge, never in the sun
STEEL_ = (120, 98, 84)
BOARDS = (108, 92, 80)
CHINK = (168, 158, 142)
STAIN = (112, 68, 46)
TRUNK = (74, 54, 42)
ROOF = (76, 108, 86)
GREEN = (26, 66, 58)
BONE = (214, 204, 184)
GROUND, SOFFIT = -1.1, 9.05
BACK, BOX, FRONT = 68.4, 73.6, 77.62  # recess wall, log front, wall of the gable
EAST, WEST = 8.9, -10.1  # ends of the log front
LEFT = (-1, 0, 0)  # what someone looking at the door calls right


def north(b, shape, v, front=0.0, back=None, **kw):
    """A shape on a wall that looks north. Its x runs west."""
    return sheet(b, shape, (0, 0, -v), LEFT, (0, 1, 0), front, back, **kw)


def recess(b):
    """Plaster under the ledge: the upper half stands a hand's breadth in front of the lower; piers on the building's grid."""
    shade = lambda p: 0.34 + 0.4 * np.clip(1 - (p[:, 1] - GROUND) / 9.5, 0, 1)
    kw = dict(color=PLASTER, mat=MATTE, ao=shade)
    for x0, x1 in ((-42.5, -EAST), (-WEST, 42.5)):
        north(b, box(x0, 3.71, x1, SOFFIT), BACK, **kw)
        north(b, box(x0, GROUND - 1.5, x1, 3.71), BACK - 0.15, **kw)
        quad(b, [(-x1, 3.71, -BACK), (-x0, 3.71, -BACK), (-x0, 3.71, 0.15 - BACK), (-x1, 3.71, 0.15 - BACK)], color=PLASTER, mat=MATTE, ao=0.3)
    for u in (17.36, 26.2, 35.0):
        for s in (-1, 1):
            b.box((s * u, (SOFFIT + GROUND - 1.5) / 2, -BACK - 0.15), (0.64, SOFFIT - GROUND + 1.5, 0.75), skip=("-y", "+y"), **kw)


def logs(b, fine):
    """Weathered boards with pale joints, flush with the ledge above."""
    y0 = GROUND - 1.5
    shade = lambda p: 0.55 + 0.3 * np.clip(1 - (p[:, 1] - GROUND) / 9.0, 0, 1)
    kw = dict(color=BOARDS, mat=WOOD, ao=shade)
    north(b, box(-EAST, y0, -WEST, SOFFIT), BOX, **kw)
    ends = ((EAST, 0.15 - BACK, (0, 0, -1)), (WEST, -BOX, (0, 0, 1)))  # both return walls, from their left edge
    for u, z, r in ends:
        sheet(b, box(0, y0, BOX - BACK + 0.15, SOFFIT), (u, 0, z), r, (0, 1, 0), **kw)
        log(b, [(u, y0, -BOX + 0.1), (u, SOFFIT, -BOX + 0.1)], 0.24, sides=8, caps=False, color=TRUNK, ao=0.8)
    line = dict(color=CHINK, mat=MATTE, ao=0.75)
    for y in np.arange(GROUND + 0.35, SOFFIT - 0.1, 0.4):
        for x0, x1 in ((-EAST + 0.25, -5.4), (6.1, -WEST - 0.25)) if y < 5.2 else ((-EAST + 0.25, -WEST - 0.25),):
            north(fine, box(x0, y, x1, y + 0.05), BOX, 0.012, **line)
        for u, z, r in ends:
            sheet(fine, box(0.15, y, BOX - BACK, y + 0.05), (u, 0, z), r, (0, 1, 0), 0.012, **line)


def gable(b, fine):
    """The door itself: stained boards between dark trunks, a green metal roof, a weathervane."""
    mid, ridge, k, half, lip = -0.35, 8.95, 0.545, 6.7, 78.4
    top = lambda u: ridge - k * abs(u - mid)
    y0 = GROUND - 1.5
    w = half * np.hypot(1, k)
    for s in (-1, 1):
        e = mid + s * half
        q = [(mid, ridge, -lip), (e, top(e), -lip), (e, top(e), -BOX), (mid, ridge, -BOX)]  # west plane first turn
        uv = [(0, 0), (0, w), (lip - BOX, w), (lip - BOX, 0)]
        quad(b, q if s < 0 else q[::-1], uv=uv if s < 0 else uv[::-1], color=ROOF, mat=CORRUGATED)
        quad(b, [(p[0], p[1] - 0.26, p[2]) for p in (q[::-1] if s < 0 else q)], color=(84, 60, 46), mat=WOOD, ao=0.5)
        b.beam((mid, ridge - 0.06, -lip), (e, top(e) - 0.06, -lip), 0.12, 0.4, color=(52, 40, 34), mat=PAINT)
        log(b, [(mid, ridge - 0.62, 0.3 - lip), (e, top(e) - 0.62, 0.3 - lip)], 0.2, sides=8, color=TRUNK)
        log(b, [(mid + s * (half - 0.75), top(mid + s * (half - 0.75)) - 0.5, -lip - 0.15), (mid + s * (half - 0.75), top(mid + s * (half - 0.75)) - 0.5, -FRONT)], 0.24, sides=8, color=(104, 76, 58))
        b.beam((e, top(e) - 0.13, -lip), (e, top(e) - 0.13, -BOX), 0.16, 0.3, caps=True, color=(36, 58, 50), mat=PAINT)
        g = 5.35 if s > 0 else -6.05
        p, r = ((g, -FRONT), (g, -BOX)) if s < 0 else ((g, -BOX), (g, -FRONT))
        b.wall(p, r, y0, top(g) - 0.2, color=STAIN, mat=WOOD, ao=0.75)
        fine.tube([(e - s * 0.05, top(e) - 0.2, 0.15 - BOX - 0.3), (g + s * 0.1, top(g) - 1.0, 0.1 - BOX - 0.3), (g + s * 0.1, GROUND, 0.1 - BOX - 0.3)], 0.05, sides=5, caps=False, color=(120, 124, 122), mat=PAINT)
    log(b, [(mid, ridge - 0.55, -lip - 0.15), (mid, ridge - 0.55, -FRONT)], 0.24, sides=8, color=(104, 76, 58))

    # boards above the long log, doors below it
    field = Polygon([(-5.35, 2.3), (6.05, 2.3), (6.05, top(-6.05) - 0.2), (-mid, ridge - 0.25), (-5.35, top(5.35) - 0.2)])
    north(b, field, FRONT, color=STAIN, mat=WOOD, ao=0.85)
    dark = dict(color=TRUNK, mat=WOOD)
    north(b, box(-5.35, y0, 6.05, 2.3), FRONT - 0.22, ao=0.6, **dark)
    log(b, [(5.75, 2.3, -FRONT - 0.1), (-6.45, 2.3, -FRONT - 0.1)], 0.23, sides=8, color=TRUNK)
    for u in (5.35, 0.28, -2.98, -6.05):
        log(b, [(u, y0, -FRONT - 0.02), (u, top(u) - 0.3 if abs(u) > 5 else 2.2, -FRONT - 0.02)], 0.24 if abs(u) > 5 else 0.17, sides=8, caps=False, color=TRUNK)
    slide = b.glazing(bay=1.13, storey=2.62, w=1.05, h=2.54, lift=0.03, recess=0.03, mull=(0.52, 0.63), bar=0.04, frame=GREEN, glass=(30, 34, 34), mirror=0.12, blinds=0.0, level=0.018, cool=0.0, use=SHOP, shop=True)
    leaf = b.glazing(bay=1.02, storey=2.82, w=0.74, h=2.3, lift=0.12, recess=0.03, mull=(0.37, 0.57), bar=0.035, frame=(158, 104, 62), glass=(74, 46, 26), mirror=0.05, blinds=0.0, level=0.02, cool=0.0, use=SHOP, shop=True)
    door = lambda u0, u1, y1, part, cols, c: b.wall((u0, 0.12 - FRONT), (u1, 0.12 - FRONT), GROUND, y1, part=part, cols=cols, rows=1, color=c, mat=PAINT, ao=0.85)
    door(4.53, 0.0, 1.52, slide, 4, GREEN)
    north(b, box(-4.53, 1.52, 0.0, 1.8), FRONT, -0.1, -0.22, color=GREEN, mat=PAINT)
    door(-0.65, -2.7, 1.73, leaf, 2, (158, 104, 62))
    door(-3.3, -5.35, 1.73, leaf, 2, (158, 104, 62))

    badge(b, fine, (-0.92, 5.95, -FRONT), LEFT, 4.84, light=0.006)
    lit = dict(color=(240, 244, 240), mat=PAINT, light=0.03, prog=WITH_POWER)
    for s, x0, x1 in (("Outdoor", -3.67, 0.43), ("World", 0.67, 3.81)):
        for g in word(s, "vollkorn", 800, x0, x1, 2.78, 3.86):
            north(b, g, FRONT, 0.2, 0.03, side=(96, 98, 96), **lit)
    oak = Polygon([(3.86, 3.3), (4.02, 3.22), (4.1, 3.3), (4.18, 3.12), (4.34, 3.14), (4.34, 2.98), (4.5, 2.94), (4.44, 2.8), (4.56, 2.68), (4.34, 2.72), (4.22, 2.66), (4.16, 2.82), (4.0, 2.82), (4.02, 2.98), (3.86, 3.04), (3.92, 3.18)])
    north(fine, oak, FRONT, 0.16, 0.04, side=(60, 76, 62), color=(156, 184, 156), mat=PAINT)
    for u, y in ((4.21, 4.16), (3.0, 5.04), (-4.0, 5.0), (-5.16, 4.09)):
        antlers(fine, u, y, FRONT)
    for u, y in ((6.56, 7.6), (4.91, 8.14), (-7.3, 7.6), (-5.6, 8.14)):
        antlers(fine, u, y, BOX)

    # little cupola and an alligator to show the wind
    c = (-0.25, -77.3)
    b.box((c[0], 9.05, c[1]), (0.62, 0.5, 0.62), color=(58, 76, 72), mat=PAINT)
    b.flat([(c[0] - 0.42, 9.3, c[1] + 0.42), (c[0] + 0.42, 9.3, c[1] + 0.42), (c[0] + 0.42, 9.3, c[1] - 0.42), (c[0] - 0.42, 9.3, c[1] - 0.42), (c[0], 9.62, c[1])], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], color=(58, 76, 72), mat=PAINT)
    fine.tube([(c[0], 9.55, c[1]), (c[0], 12.45, c[1])], 0.03, sides=5, color=(44, 42, 40), mat=PAINT)
    fine.lathe([(0.0, 11.77), (0.1, 11.81), (0.15, 11.91), (0.1, 12.01), (0.0, 12.05)], (c[0], 0, c[1]), sides=8, color=(150, 40, 30), mat=PAINT)
    beast = Polygon([(-0.95, 10.86), (-0.82, 10.66), (-0.6, 10.56), (-0.35, 10.62), (0.0, 10.66), (0.3, 10.6), (0.56, 10.66), (0.8, 10.62), (0.6, 10.54), (0.82, 10.48), (0.4, 10.46), (0.3, 10.3), (0.2, 10.44), (-0.2, 10.44), (-0.34, 10.28), (-0.4, 10.42), (-0.66, 10.42), (-0.9, 10.56)])
    for r in (1, -1):
        g = beast if r > 0 else shapely.affinity.scale(beast, -1, 1, origin=(0, 0))
        sheet(fine, g, (c[0], 0, c[1]), (r, 0, 0), (0, 1, 0), 0.02, color=(38, 38, 38), mat=PAINT)

    # somewhere to wait: a bench of branches, a barrel
    twig = dict(sides=5, color=(98, 62, 46), mat=MATTE)
    for y in (-0.66, -0.12):
        for d in (0.0, 0.42) if y < -0.5 else (0.0,):
            fine.tube([(8.0, y, -78.1 - d), (6.3, y, -78.1 - d)], 0.05, **twig)
    for u in (8.0, 6.3):
        for d, y in ((0.0, 0.0), (0.42, -0.4)):
            fine.tube([(u, GROUND, -78.1 - d), (u, y, -78.1 - d)], 0.05, **twig)
    fine.box((7.15, -0.63, -78.31), (1.7, 0.05, 0.42), color=(108, 70, 52), mat=WOOD)
    start = len(fine.uv)
    fine.lathe([(0.0, -1.1), (0.27, -1.1), (0.34, -0.7), (0.27, -0.25), (0.0, -0.25)], (4.85, 0, -78.35), sides=12, color=(118, 104, 92), mat=WOOD)
    upright(fine, start)


def antlers(b, u, y, v, size=1.0):
    """Skull and antlers of an elk, about a metre and a half wide."""
    bone = dict(color=BONE, mat=MATTE)
    at = lambda x, h, d: (u - x * size, y + h * size, -v - d * size)
    skull = [at(-0.1, 0.12, 0.05), at(0.1, 0.12, 0.05), at(0.05, -0.3, 0.12), at(-0.05, -0.3, 0.12), at(0, 0.1, 0.2)]
    b.flat(skull, [(0, 3, 4), (3, 2, 4), (2, 1, 4), (1, 0, 4)], **bone)
    for s in (-1, 1):
        main = [(0.07, 0.1, 0.1), (0.3, 0.24, 0.22), (0.52, 0.52, 0.32), (0.56, 0.92, 0.3), (0.44, 1.2, 0.2)]
        b.tube([at(s * x, h, d) for x, h, d in main], 0.028 * size, sides=3, caps=False, **bone)
        for a, c in (((0.14, 0.14, 0.13), (0.1, 0.42, 0.42)), ((0.36, 0.3, 0.25), (0.3, 0.6, 0.5)), ((0.54, 0.62, 0.32), (0.76, 0.86, 0.42)), ((0.55, 0.95, 0.29), (0.72, 1.22, 0.22))):
            b.tube([at(s * a[0], *a[1:]), at(s * c[0], *c[1:])], 0.02 * size, sides=3, caps=False, **bone)


def burgers(b, fine):
    """Wahlburgers Wild, on the plaster east of the door."""
    white = dict(color=(246, 250, 244), mat=PAINT, light=0.03, prog=WITH_POWER)
    green = dict(color=(34, 168, 46), mat=PAINT, light=0.0018, prog=WITH_POWER)
    north(b, Point(-13.0, 7.7).buffer(0.95, quad_segs=8), BACK, 0.16, 0.0, side=(16, 60, 22), **green)
    for g in word("w", "kaushan-script", 400, -13.5, -12.45, 7.25, 8.2):
        north(b, g, BACK, 0.17, **white)
    for g in word("wahlburgers", "inter", 600, -16.1, -11.58, 5.24, 6.05):
        north(b, g, BACK, 0.12, 0.02, side=(90, 92, 90), **white)
    for g in word("Wild!", "kaushan-script", 400, -11.36, -10.05, 5.42, 6.02):
        north(b, g, BACK, 0.12, 0.02, side=(20, 70, 24), **{**green, "color": (86, 206, 44), "light": 0.004})
    north(b, Polygon([(-11.4, 5.2), (-10.6, 5.27), (-9.98, 5.38), (-9.98, 5.33), (-10.6, 5.21), (-11.4, 5.12)]), BACK, 0.12, **{**green, "color": (86, 206, 44), "light": 0.004})


def exits(b, fine, out=0.0, mid=3.35, rail=STEEL_):
    """Two open stairs from the terrace down to the lawn, brown steel with concrete treads.

    The pair on the south side is the same, `out` metres further from the middle; `mid`: height of its inner landing.
    """
    paint = dict(color=STEEL_, mat=PAINT)
    turn = 70.0 + (mid - 3.35) * 1.5  # where the inner flight ends
    tread = dict(color=(186, 184, 176), mat=CONCRETE)

    def flight(u0, u1, v0, z0, v1, z1):
        """Down from (v0, z0) to (v1, z1)."""
        P = lambda u, v, z: (u, z, -v)
        n = int(round((z0 - z1) / 0.178))
        north_ = v1 > v0
        q = [P(u0, v0, z0 - 0.2), P(u0, v1, z1 - 0.2), P(u1, v1, z1 - 0.2), P(u1, v0, z0 - 0.2)]
        q = q if not north_ else q[::-1]
        quad(b, q, color=(168, 166, 158), mat=CONCRETE)
        quad(b, [(p[0], p[1] - 0.08, p[2]) for p in q[::-1]], ao=0.5, **paint)
        for u in (u0, u1):
            b.beam(P(u, v0, z0 - 0.14), P(u, v1, z1 - 0.14), 0.09, 0.36, **paint)
            railing(fine, [(u, v0, z0), (u, v1, z1)], h=1.02, post=1.9, kind="bars", color=STEEL_, step=0.17)
        dv, dz = (v1 - v0) / n, (z0 - z1) / n
        for k in range(n):
            v, z = v0 + dv * k, z0 - dz * k
            p = [P(u0, v, z), P(u1, v, z), P(u1, v + dv, z), P(u0, v + dv, z)]
            quad(fine, p if north_ else p[::-1], **tread)
            p = [P(u0, v + dv, z - dz), P(u1, v + dv, z - dz), P(u1, v + dv, z), P(u0, v + dv, z)]
            quad(fine, p[::-1] if north_ else p, color=(126, 118, 108), mat=CONCRETE, ao=0.7)

    for s in (1, -1):
        U = lambda a, c: (min(s * (a + out), s * (c + out)), max(s * (a + out), s * (c + out)))
        inner, outer, whole = U(21.3, 23.35), U(23.65, 25.7), U(21.2, 25.8)
        flight(*outer, 73.95, 10.5, 77.5, 8.3)
        flight(*inner, 77.5, 8.3, turn, mid)
        flight(*outer, 70.0, mid, 70.0 + (mid - GROUND) * 1.53, GROUND)
        for v0, v1, z in ((77.5, 80.2, 8.3), (68.3, turn, mid)):
            b.box(((whole[0] + whole[1]) / 2, z - 0.14, -(v0 + v1) / 2), (whole[1] - whole[0], 0.28, v1 - v0), color=(176, 172, 164), mat=CONCRETE)
        b.box(((whole[0] + whole[1]) / 2, 8.12, -80.2), (whole[1] - whole[0] + 0.1, 0.44, 0.1), **paint)
        for u in whole:
            b.box((u, 8.12, -78.85), (0.1, 0.44, 2.7), **paint)
            for v in (77.6, 80.1):
                b.box((u, (9.35 + GROUND - 1.0) / 2, -v), (0.26, 9.35 - GROUND + 1.0, 0.26), **paint)
        railing(fine, [(whole[0], 77.6, 8.3), (whole[0], 80.15, 8.3), (whole[1], 80.15, 8.3), (whole[1], 77.6, 8.3)], h=1.07, post=1.4, kind="bars", color=rail, step=0.17)


def draw(b, fine):
    recess(b)
    logs(b, fine)
    gable(b, fine)
    burgers(b, fine)
    exits(b, fine)
