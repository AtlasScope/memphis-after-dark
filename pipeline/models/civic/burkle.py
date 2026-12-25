"""The Burkle house at 826 North Second Street, now the Slave Haven museum: one storey of white boards under green roofs.

Masses from lidar (2017), the street front after a photograph of 2008 (CC BY-SA 3.0), where the porch, its columns, the pairs
of windows and the sign on the lawn can be seen. Back and sides are reconstructed. Zero is 77.4 m above sea level, the ground
1.1 m above it.
"""
from town import *

BOARD, TRIM = (226, 226, 220), dict(color=(232, 232, 226), mat=PAINT)
GREEN = dict(color=(84, 112, 96), mat=PAINT)
FLOOR = 1.95
SILL, HEAD = FLOOR + 0.45, FLOOR + 2.6


def boarded(m, f, a, c, outline, windows=()):
    """A boarded wall on a painted footing. outline: (metres along, height) of its upper edge from right to left; windows:
    [(metres along, pattern)...], each pattern with its casing, standing between the usual sill and head unless a door."""
    n = axes(a, c)[2]
    wall(m, a, c, -0.6, FLOOR - 0.1, color=(214, 214, 206), mat=MATTE)
    holes = []
    for s, part in windows:
        w, h = m.presets[part - 1][:2]
        y = FLOOR - 0.1 if h > 2.5 else SILL - 0.12
        holes.append(box(s - w / 2, y, s + w / 2, y + h))
        t = axes(a, c)[0]
        P = lambda x: np.asarray(a, float) + t * x
        wall(m, P(s - w / 2), P(s + w / 2), y, y + h, part=part, cols=1, rows=1, **TRIM)
        # Casing, and a head that throws a shadow.
        ribs(f, a, c, [s - w / 2 + 0.05, s + w / 2 - 0.05], y, y + h, 0.10, 0.025, color=TRIM["color"], mat=PAINT)
        rails(f, P(s - w / 2 - 0.05), P(s + w / 2 + 0.05), [y + h - 0.10], 0.14, 0.05, **TRIM)
        if h < 2.5:
            rails(f, P(s - w / 2 - 0.05), P(s + w / 2 + 0.05), [y + 0.02], 0.07, 0.06, **TRIM)
    weatherboards(m, f, a, c, Polygon([(0, FLOOR - 0.1), (n, FLOOR - 0.1), *outline(n)]), holes, color=BOARD)


def house(m, f, r, eaves, ridge, along, windows, tall):
    """Four boarded walls under a gabled roof. windows: how many on each side, or their places; along: 0 for a ridge from
    west to east, 1 from south to north."""
    for i, k in enumerate(windows):
        a, c = side(r, i)
        n = axes(a, c)[2]
        marks = [(n * (j + 0.5) / k, tall) for j in range(k)] if isinstance(k, int) else k
        level = lambda n: [(n, eaves), (0, eaves)]
        point = lambda n: [(n, eaves), (n / 2, ridge), (0, eaves)]
        boarded(m, f, a, c, point if i % 2 != along else level, marks)
    u0, v0, u1, v1 = r[0][0], r[0][1], r[2][0], r[2][1]
    gable(m, r if along == 0 else [(u1, v0), (u1, v1), (u0, v1), (u0, v0)], eaves, ridge - eaves, over=0.3, thick=0.12, **GREEN)


def build(m, f):
    tall = m.glazing(1.16, 2.39, 0.92, 2.15, recess=0.1, mull=(0.46, 1.07), bar=0.035, frame=(236, 236, 230), use=CIVIC, blinds=0.7, level=0.004)
    door = m.glazing(1.79, 2.87, 1.55, 2.75, lift=-0.04, recess=0.12, mull=(0.42, 2.3), bar=0.06, frame=(228, 228, 222), glass=(30, 30, 32), use=CIVIC, blinds=0.0, level=0.004)
    house(m, f, rect(-2.8, -0.6, 8.2, 7.3), 5.05, 6.75, 0, (3, 0, 4, 0), tall)
    house(m, f, rect(2.6, -6.4, 8.2, -0.4), 4.95, 5.95, 1, (2, 0, 0, 2), tall)
    house(m, f, rect(-2.8, -6.0, 0.2, -0.4), 4.95, 5.6, 1, (1, 1, 0, 0), tall)
    # The front to the street: two windows on each side of the porch, two and a door behind it.
    s = lambda v: 7.5 - v
    front = [(s(6.3), tall), (s(4.5), tall), (s(2.5), tall), (s(0.5), door), (s(-1.4), tall), (s(-3.4), tall), (s(-5.1), tall)]
    house(m, f, rect(-8.6, -6.0, -2.6, 7.5), 5.4, 7.2, 1, (2, 0, 2, front), tall)
    # Kitchen side under a lean-to roof.
    r = rect(8.2, -6.4, 10.8, 7.1)
    for i, outline in ((0, lambda n: [(n, 3.9), (0, 4.6)]), (1, lambda n: [(n, 3.9), (0, 3.9)]), (2, lambda n: [(n, 4.6), (0, 3.9)])):
        boarded(m, f, *side(r, i), outline)
    slope(m, [(8.2, -6.6, 4.62), (11.1, -6.6, 3.92), (11.1, 7.3, 3.92), (8.2, 7.3, 4.62)], 0.1, **GREEN)
    # Porch: floor, steps, four square columns in pairs, a low hipped roof.
    blk(m, -11.1, -8.6, -2.4, 3.4, 0.4, FLOOR, skip="bt", **TRIM)
    lid(m, rect(-11.16, -2.46, -8.6, 3.46), FLOOR, color=(176, 172, 162), mat=WOOD)
    rails(f, (-11.1, 3.4), (-11.1, -2.4), [FLOOR - 0.06], 0.06, 0.06, color=(176, 172, 162), mat=PAINT)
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
    # Clipped evergreens beside the steps, as in the photograph.
    for k, (u, v, w, h) in enumerate(((-10.4, 5.3, 0.95, 1.6), (-12.1, -1.75, 0.62, 1.1), (-12.0, -2.85, 0.66, 1.15), (-11.9, -3.95, 0.6, 1.05))):
        bush(f, (u, v), 1.02, w, h, seed=k + 3)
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
