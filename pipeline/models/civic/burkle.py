"""The Burkle house at 826 North Second Street, now the Slave Haven museum: one storey of white boards under green roofs.

Masses from lidar (2017), the street front after a photograph of 2008 (CC BY-SA 3.0), where the porch, its columns, the pairs
of windows and the sign on the lawn can be seen. Back and sides are reconstructed. Zero is 77.4 m above sea level, the ground
1.1 m above it.
"""
from town import *

BOARD, TRIM = dict(color=(226, 226, 220), mat=WOOD), dict(color=(232, 232, 226), mat=PAINT)
GREEN = dict(color=(92, 118, 102), mat=METAL)
FLOOR = 1.95


def house(m, r, eaves, ridge, along, windows, tall):
    """Boarded walls on a painted footing under a gabled roof. windows: how many on each side, None where the caller draws
    them; along: 0 for a ridge from west to east, 1 from south to north."""
    for i, k in enumerate(windows):
        a, c = side(r, i)
        wall(m, a, c, -0.6, FLOOR - 0.1, color=(214, 214, 206), mat=MATTE)
        kw = dict(part=tall(axes(a, c)[2] / k), cols=k, rows=1) if k else {}
        if k is not None:
            wall(m, a, c, FLOOR - 0.1, FLOOR + 2.95, **kw, **BOARD)
        wall(m, a, c, FLOOR + 2.95, eaves, **BOARD)
    u0, v0, u1, v1 = r[0][0], r[0][1], r[2][0], r[2][1]
    gable(m, r if along == 0 else [(u1, v0), (u1, v1), (u0, v1), (u0, v0)], eaves, ridge - eaves, over=0.3, thick=0.12, wall=BOARD["color"], **GREEN)


def build(m, f):
    kinds = {}

    def tall(bay):
        key = round(bay, 2)
        if key not in kinds:
            kinds[key] = m.glazing(bay, 3.05, 0.92, 2.15, lift=0.1, recess=0.1, mull=(0.46, 1.07), bar=0.035, frame=(236, 236, 230), use=CIVIC, blinds=0.7, level=0.004)
        return kinds[key]

    front = rect(-8.6, -6.0, -2.6, 7.5)
    house(m, rect(-2.8, -0.6, 8.2, 7.3), 5.05, 6.75, 0, (3, 0, 4, 0), tall)
    house(m, rect(2.6, -6.4, 8.2, -0.4), 4.95, 5.95, 1, (2, 0, 0, 2), tall)
    house(m, rect(-2.8, -6.0, 0.2, -0.4), 4.95, 5.6, 1, (1, 1, 0, 0), tall)
    house(m, front, 5.4, 7.2, 1, (2, 0, 2, None), tall)
    # The front to the street, drawn window by window: two on each side of the porch, two and a door behind it.
    a, c = side(front, 3)
    s = lambda v: 7.5 - v
    door = m.glazing(1.9, 3.05, 1.55, 2.75, lift=-0.13, recess=0.12, mull=(0.42, 2.3), bar=0.06, frame=(228, 228, 222), glass=(30, 30, 32), use=CIVIC, blinds=0.0, level=0.004)
    cells(m, a, c, FLOOR - 0.1, FLOOR + 2.95, [(s(6.3), 1.5, tall(1.5)), (s(4.5), 1.5, tall(1.5)), (s(2.5), 1.3, tall(1.3)), (s(0.5), 1.9, door), (s(-1.4), 1.3, tall(1.3)), (s(-3.4), 1.5, tall(1.5)), (s(-5.1), 1.5, tall(1.5))], **BOARD)
    lintels(f, a, c, [s(6.3), s(4.5), s(-3.4), s(-5.1)], 0.92, FLOOR + 0.42, FLOOR + 2.6, color=(232, 232, 226), sill=0.08, head=0.16, d=0.05, mat=PAINT)
    # Kitchen side under a lean-to roof.
    r = rect(8.2, -6.4, 10.8, 7.1)
    for i in (0, 1, 2):
        wall(m, *side(r, i), -0.6, 3.9, **BOARD)
    slope(m, [(8.2, -6.6, 4.62), (11.1, -6.6, 3.92), (11.1, 7.3, 3.92), (8.2, 7.3, 4.62)], 0.1, **GREEN)
    for p, q, r_ in (((8.2, -6.4), (10.8, -6.4), (8.2, -6.4)), ((10.8, 7.1), (8.2, 7.1), (8.2, 7.1))):
        m.flat([up(p, 3.9), up(q, 3.9), up(r_, 4.6)], [(0, 1, 2)], **BOARD)
    # Porch: floor, steps, four square columns in pairs, a low hipped roof.
    blk(m, -11.1, -8.6, -2.4, 3.4, 0.4, FLOOR, color=(206, 204, 196), mat=WOOD)
    stairs(m, (-12.5, 0.5), (-11.1, 0.5), 1.1, FLOOR, 2.3, color=(150, 122, 100), mat=WOOD)
    for v in (-2.15, -1.35, 2.35, 3.15):
        blk(m, -11.0, -10.76, v - 0.12, v + 0.12, FLOOR, 4.85, **TRIM)
        for y, w in ((FLOOR, 0.17), (4.68, 0.18)):
            blk(f, -10.88 - w, -10.88 + w, v - w, v + w, y, y + 0.16, skip="", **TRIM)
    blk(m, -11.15, -8.6, -2.45, 3.45, 4.85, 5.25, skip="", **TRIM)
    soffit(m, rect(-11.4, -2.7, -8.6, 3.7), 5.24, **TRIM)
    hip(m, rect(-11.4, -2.7, -8.0, 3.7), 5.25, 0.75, 0.0, **GREEN)
    for v in (-0.7, 1.7):
        railing(f, [(-12.5, v, 1.1), (-11.1, v, FLOOR)], h=0.9, post=1.4, kind="bars", color=(34, 34, 36))
    f.box((-8.45, 4.1, 0.7), (0.2, 0.3, 0.16), color=(255, 214, 150), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    lamp(f, (-8.45, -0.7), 4.1, candela=90)
    for v, u in ((5.6, -6.2), (4.0, 1.0)):
        blk(m, u - 0.32, u + 0.32, v - 0.32, v + 0.32, 6.0, 7.75, color=(150, 92, 78), mat=BRICK)
    # The board on the lawn.
    x, v = -21.0, 5.5
    for dv in (-1.35, 1.35):
        blk(m, x - 0.09, x + 0.09, v + dv - 0.09, v + dv + 0.09, 0.2, 3.35, **TRIM)
        blk(f, x - 0.12, x + 0.12, v + dv - 0.12, v + dv + 0.12, 3.35, 3.5, skip="", **TRIM)
    blk(m, x - 0.05, x + 0.05, v - 1.26, v + 1.26, 1.45, 2.95, skip="", color=(228, 206, 182), mat=PAINT)
    a, c = (x - 0.06, v + 1.26), (x - 0.06, v - 1.26)
    ink = (62, 42, 34)
    for words, at, y, h, color in (("S", 0.3, 2.4, 0.36, (58, 132, 58)), ("LAVE HAVEN", 1.4, 2.44, 0.215, (44, 42, 42)), ("UNDERGROUND RAILROAD", 1.3, 2.2, 0.1, ink), ("MUSEUM", 1.3, 2.02, 0.1, ink), ("826 No. Second St.", 1.3, 1.66, 0.15, ink)):
        f.text(words, *on_wall(a, c, at, y, 0.004), (0, 1, 0), h, font="crimson-pro", weight=600, depth=0.0, curve=2, color=color, mat=MATTE)
    return dict(places={"burkle": (rect(-11.2, -6.4, 10.9, 7.5), 7.2)})
