"""Memphis Art Museum on the bluff at Union Avenue, open since 6 December 2026.

Axes: u towards Front Street, v north, origin in the middle of the roof, heights above the gallery floor (82.2 m NAVD88).
Plan and roof garden follow an aerial of late 2026 that was fitted to lidar roof corners around it (error under a metre);
heights are scaled from photographs taken from the river and the street, no drawing was available.
"""
import numpy as np
from shapely.geometry import Point, Polygon, box

from .kit import *

U, V = 43.0, 40.5  # half the roof, east to west and north to south
TOP, SOFFIT, UNDER, FOOT = 7.9, 2.8, -0.9, -10.6
LEAN = 0.67  # metres outwards per metre down in the sloping base
BRICK_ = (204, 192, 174)
TIMBER = (158, 104, 58)
BRONZE = (74, 64, 54)
COPING = (222, 226, 228)
RIB = 0.075 / 0.11  # the brick pattern, opened up to courses of eleven centimetres
GARDEN = 7.72

brick = dict(color=BRICK_, mat=BRICK)
level = lambda q: np.stack([q[:, 0] + 60, (q[:, 1] + 12) * RIB], 1)


def wall_(b, a, c, shape, **kw):
    """Ribbed brick from plan point a to c, left to right from outside; shape in metres along it and in height."""
    r = np.array([c[0] - a[0], 0, -(c[1] - a[1])], float)
    return sheet(b, shape, (a[0], 0, -a[1]), r, (0, 1, 0), uv=level, **(brick | kw))


def base(b):
    """The sloping foot towards the river with its wide mouth: a terrace, and steps up to the courtyard."""
    x, y0, y1 = V - 1.75, FOOT, UNDER
    run = (y1 - y0) * LEAN
    k = np.hypot(1, LEAN)
    T = (y1 - y0) * k
    t = lambda y: (y - y0) * k
    mouth = Polygon([(-15.85, t(y1) + 0.01), (-15.1, t(-5.2)), (15.1, t(-5.2)), (15.85, t(y1) + 0.01)])
    u0 = -(U - 1.8)
    faces = (
        ((u0 - run, y0, 0), (0, 0, 1), (LEAN, 1, 0), x, x + run, mouth),
        (((u0 + U - 1.0) / 2, y0, -(x + run)), (-1, 0, 0), (0, 1, LEAN), None, None, None),
        (((u0 + U - 1.0) / 2, y0, x + run), (1, 0, 0), (0, 1, -LEAN), None, None, None),
    )
    for at, r, t_, top, foot, hole in faces:
        if hole is None:
            half = (U - 1.0 - u0) / 2
            left = run if r[0] < 0 else 0
            g = Polygon([(-half - (run if r[0] > 0 else 0), 0), (half + left, 0), (half, T), (-half, T)])
        else:
            g = Polygon([(-foot, 0), (foot, 0), (top, T), (-top, T)]).difference(hole)
        sheet(b, g, at, r, t_, uv=lambda q: np.stack([q[:, 0] + 60, q[:, 1] * RIB], 1), **brick)
    # underside of the box, and the concealed light that draws one line across the river front
    under = box(-U, -V, U, V).difference(box(u0 + 0.05, -x + 0.05, U - 1.05, x - 0.05))
    sheet(b, shapely.affinity.scale(under, -1, 1, origin=(0, 0)), (0, UNDER, 0), (-1, 0, 0), (0, 0, -1), color=(150, 134, 114), mat=MATTE, ao=0.5)
    warm = dict(prog=WITH_POWER)
    for s in (-1, 1):
        a, c = sorted((s * 15.95, s * (x - 0.4)))
        b.box((u0 - 0.1, UNDER - 0.05, (a + c) / 2), (0.12, 0.07, c - a), color=(255, 232, 196), mat=LAMP, light=0.09, **warm)
        # and washes the brick under it in amber that is gone two metres down
        rows = ((0.02, 0.0045), (0.35, 0.0022), (0.9, 0.0007), (2.1, 0.00006))
        for (d0, k0), (d1, k1) in zip(rows, rows[1:]):
            q = [(u0 - 0.03 - d * LEAN, UNDER - d, e) for d, e in ((d1, a), (d1, c), (d0, c), (d0, a))]
            uv = [(e + 60, (FOOT * -1 + UNDER - d) * np.hypot(1, LEAN) * RIB) for d, e in ((d1, a), (d1, c), (d0, c), (d0, a))]
            quad(b, q, uv=uv, light=[k1, k1, k0, k0], **(brick | dict(color=(226, 172, 118))), **warm)
    mouth_(b, u0, run)


def mouth_(b, u0, run):
    """Terrace at mid height, a funnel of brick walls narrowing to the steps, two concrete columns."""
    f, ceiling = -3.85, UNDER
    out = lambda y: u0 - (UNDER - y) * LEAN
    lit = dict(light=0.0016, prog=WITH_POWER)
    pale = dict(color=(176, 160, 138), mat=CONCRETE)
    edge = Polygon([(out(f) - 0.25, -15.6), (out(f) - 0.25, 15.6), (-27.0, 6.4), (-27.0, -6.4)])
    b.prism(edge, f - 0.7, f, color=(182, 170, 152), mat=CONCRETE)
    sheet(b, shapely.affinity.scale(Polygon([(u0, -15.9), (u0, 15.9), (-27.0, 6.4), (-27.0, -6.4)]), -1, 1, origin=(0, 0)), (0, ceiling - 0.01, 0), (-1, 0, 0), (0, 0, -1), color=(150, 112, 76), mat=WOOD, **lit)
    for s in (-1, 1):
        a, c = (out(f), s * 15.5), (-27.0, s * 6.4)
        a, c = (a, c) if s > 0 else (c, a)
        wall_(b, a, c, box(0, f, np.hypot(a[0] - c[0], a[1] - c[1]), ceiling), light=0.001, prog=WITH_POWER)
        b.box((-28.4, (f + ceiling) / 2, s * 3.8), (0.75, ceiling - f, 0.75), color=(150, 140, 126), mat=CONCRETE, light=0.0008, prog=WITH_POWER)
    stairs(b, (-25.0, 0), (-17.6, 0), f, 0.0, 12.2, color=(158, 122, 88), mat=WOOD, light=0.0008, prog=WITH_POWER)
    # the terrace passes over the head of the funnel: its lining goes on to the glass of the court, above the steps
    over = Polygon([(-27.0, -6.4), (-27.0, 6.4), (-23.1, 6.6), (-23.1, -6.6)])
    under(b, over, ceiling - 0.01, color=(150, 112, 76), mat=WOOD, **lit)
    b.wall((-23.1, 6.6), (-23.1, -6.6), ceiling - 0.01, 0.02, color=(120, 84, 52), mat=PAINT, ao=0.7)
    b.wall((-27.0, -6.4), (-25.0, -6.1), f, ceiling, **pale)
    b.wall((-25.0, 6.1), (-27.0, 6.4), f, ceiling, **pale)
    for a, c in (((-25.0, -6.1), (-17.4, -6.1)), ((-17.4, 6.1), (-25.0, 6.1))):  # beside the steps, up to the court's deck
        b.wall(a, c, f, 0.0, color=(168, 132, 96), mat=WOOD, light=0.0006, prog=WITH_POWER)
    # strip window of the river room under the terrace
    for z0, z1, level_ in ((-15.2, -10.86, 0.016), (-10.86, 15.2, 0.0)):  # only its north end is lit after hours
        slot = b.glazing(bay=1.4, storey=0.65, w=1.32, h=0.6, recess=0.05, frame=BRONZE, glass=(28, 30, 32), mirror=0.05, blinds=0.0, level=level_, cool=0.2, use=CIVIC, shop=level_ > 0)
        b.wall((out(-5.2) + 0.5, z0), (out(-5.2) + 0.5, z1), -5.25, -4.5, part=slot, color=BRONZE, mat=PAINT)


def box_(b):
    """The upper box: ribbed brick all round, two big windows to the river, a strip of glass along Front Street."""
    whole = box(0, UNDER, 2 * V, TOP)
    pane = b.glazing(bay=1.09, storey=2.52, w=1.03, h=2.46, recess=0.05, frame=(52, 50, 46), glass=(40, 44, 46), mirror=0.12, blinds=0.35, level=0.016, cool=0.15, use=CIVIC)
    holes = [box(9.1, 0.26, 15.64, 5.3), box(2 * V - 15.45, 0.26, 2 * V - 8.9, 5.3)]
    wall_(b, (-U, V), (-U, -V), whole.difference(shapely.unary_union(holes)))
    for h in holes:
        x0, y0, x1, y1 = h.bounds
        z0, z1, d = -V + x0, -V + x1, 0.45
        b.wall((-U + d, z0), (-U + d, z1), y0, y1, part=pane, color=(52, 50, 46), mat=PAINT)
        for q in ([(-U, y0, z0), (-U, y0, z1), (-U + d, y0, z1), (-U + d, y0, z0)], [(-U + d, y1, z0), (-U + d, y1, z1), (-U, y1, z1), (-U, y1, z0)],
                  [(-U, y0, z0), (-U + d, y0, z0), (-U + d, y1, z0), (-U, y1, z0)], [(-U + d, y0, z1), (-U, y0, z1), (-U, y1, z1), (-U + d, y1, z1)]):
            quad(b, q, color=(190, 170, 144), mat=MATTE, ao=0.65)
    side = box(0, UNDER, 2 * U, TOP)
    wall_(b, (U, V), (-U, V), side)
    wall_(b, (-U, -V), (U, -V), side)

    # Front Street: brick band over glass, broken by the entrance
    front = shapely.unary_union([box(0, SOFFIT, 2 * V, TOP), box(0, UNDER, 0.8, SOFFIT), box(2 * V - 0.7, UNDER, 2 * V, SOFFIT)])
    front = front.difference(box(V - 10.6, UNDER, V + 9.9, TOP - 0.02))
    wall_(b, (U, -V), (U, V), front)
    glass = b.glazing(bay=1.55, storey=2.8, w=1.49, h=2.72, recess=0.06, frame=BRONZE, glass=(38, 38, 36), mirror=0.18, blinds=0.0, level=0.014, cool=0.1, use=CIVIC, shop=False)
    for v0, v1 in ((-V + 0.8, -10.6), (9.9, V - 0.7)):
        b.wall((U - 0.45, -v0), (U - 0.45, -v1), 0.0, SOFFIT, part=glass, color=BRONZE, mat=PAINT)
        quad(b, [(U - 0.45, SOFFIT, -v0), (U, SOFFIT, -v0), (U, SOFFIT, -v1), (U - 0.45, SOFFIT, -v1)][::-1], color=BRICK_, mat=MATTE, ao=0.6)
        b.wall((U - 0.1, -v0), (U - 0.1, -v1), UNDER - 1.0, 0.0, **brick)
    entrance(b, glass)
    steps(b)
    # coping of white metal
    sweep(b, rect(-U, -V, U, V), [(0.0, -0.05), (0.05, -0.05), (0.05, 0.06), (-0.5, 0.06), (-0.5, -0.12)], TOP, color=COPING, mat=PAINT)
    inner = grow(rect(-U, -V, U, V), -0.45)
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        b.wall((q[0], -q[1]), (p[0], -p[1]), GARDEN - 0.02, TOP, color=(190, 186, 178), mat=MATTE, ao=0.8)


def entrance(b, glass):
    """Recess lined with timber, two square posts, a ceiling of polished metal running out into the canopy."""
    v0, v1, deep, ceiling = -10.6, 9.9, U - 8.2, 5.75
    timber = dict(color=TIMBER, mat=WOOD, light=0.004, prog=WITH_POWER)
    upright = lambda q: np.stack([q[:, 1], q[:, 0]], 1)
    side = Polygon([(0, 0), (8.2, 0), (8.2, ceiling), (0, ceiling)])
    sheet(b, side.difference(box(1.0, 0, 2.3, 2.4)).difference(box(3.2, 0, 4.6, 2.4)), (U, 0, -v0), (-1, 0, 0), (0, 1, 0), uv=upright, **timber)
    sheet(b, side, (deep, 0, -v1), (1, 0, 0), (0, 1, 0), uv=upright, **timber)
    b.wall((U - 0.9, -v0 + 0.3), (U - 4.8, -v0 + 0.3), 0, 2.4, color=(30, 28, 26), mat=GLASS)
    tall = b.glazing(bay=1.71, storey=5.75, w=1.63, h=5.6, recess=0.05, mull=(0, 2.95), bar=0.14, frame=BRONZE, glass=(52, 34, 26), mirror=0.1, blinds=0.0, level=0.02, cool=0.0, use=CIVIC)
    b.wall((deep, -v0), (deep, -v1), 0, ceiling, part=tall, color=TIMBER, mat=PAINT)
    b.box((deep + 0.15, 2.7, -(v0 + v1) / 2), (0.3, 0.55, v1 - v0), **timber)
    b.box(((deep + U) / 2 + 0.2, -0.2, -(v0 + v1) / 2), (U - deep + 0.4, 0.4, v1 - v0), color=(196, 176, 148), mat=CONCRETE)
    for v in (v0 + 6.9, v1 - 6.4):
        b.box((U - 0.6, ceiling / 2, -v), (0.62, ceiling, 0.62), color=TIMBER, mat=WOOD, skip=("-y", "+y"), light=0.004, prog=WITH_POWER)
    mirror = dict(color=(196, 176, 154), mat=METAL, ao=0.7)
    quad(b, [(deep, ceiling, -v1), (U + 3.3, ceiling, -v1), (U + 3.3, ceiling, -v0), (deep, ceiling, -v0)], light=0.0016, prog=WITH_POWER, **mirror)
    # canopy: a wedge that thins out over the pavement, ribbed metal on top
    n = v1 - v0
    quad(b, [(U + 3.3, ceiling + 0.12, -v0), (U + 3.3, ceiling + 0.12, -v1), (U - 0.3, TOP + 0.05, -v1), (U - 0.3, TOP + 0.05, -v0)], uv=[(0, 0), (n, 0), (n, 4), (0, 4)], color=(206, 212, 216), mat=CORRUGATED)
    b.box((U + 3.3, ceiling + 0.06, -(v0 + v1) / 2), (0.06, 0.16, n), color=COPING, mat=PAINT)
    for v, s in ((v0, -1), (v1, 1)):
        q = [(U, ceiling, -v), (U + 3.3, ceiling, -v), (U + 3.3, ceiling + 0.12, -v), (U, TOP, -v)]
        quad(b, q if s < 0 else q[::-1], color=(206, 194, 176), mat=METAL)
    for v in (v0 + 3.6, v0 + 9.0, v0 + 12.6, v1 - 3.0):  # pendants
        b.lathe([(0.0, 0.32), (0.05, 0.3), (0.19, 0.0), (0.0, 0.03)], (U - 3.4, 3.3, -v), sides=10, color=(255, 232, 196), mat=LAMP, light=0.5, prog=WITH_POWER)
        b.tube([(U - 3.4, 3.6, -v), (U - 3.4, ceiling, -v)], 0.012, sides=4, caps=False, color=(40, 38, 36), mat=PAINT)
    b.text("55", (deep + 0.32, 2.05, -(v1 - 7.0)), right=(0, 0, -1), cap=0.3, font="barlow", weight=700, depth=0.01, color=(230, 226, 216))


def steps(b):
    """Brick benches as steps along the pavement: the floor is level, Front Street falls to the north."""
    for v0, v1, n, tread, rise in ((-V, -10.6, 2, 0.9, 0.42), (9.9, V, 5, 0.86, 0.42)):
        for k in range(n):
            b.box((U + (tread * (n - k)) / 2 - 0.1, -rise * k - 1.5, -(v0 + v1) / 2), (tread * (n - k) + 0.2, 3.0, v1 - v0), color=BRICK_, mat=CORRUGATED if k % 2 else BRICK, skip=("-y", "-x"))
    for k in range(9):
        b.box((U + 0.36 * (9 - k) / 2 + 0.1, -0.165 * k - 1.0, 0.35), (0.36 * (9 - k) + 0.2, 2.0, 20.5), color=(204, 184, 156), mat=CONCRETE, skip=("-y", "-x"))


def court(b, fine):
    """Hyde Square: a timber deck open to the sky, glass all round it, a metal rim that sheds rain inwards."""
    u0, u1, v0, v1 = -23.1, 12.0, -6.6, 5.7
    o0, o1, w0, w1 = -28.4, 16.5, -10.6, 10.0
    lo, hi = 7.35, 9.05
    rim = dict(color=(202, 210, 218), mat=CORRUGATED)
    inner, outer = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], [(o0, w0), (o1, w0), (o1, w1), (o0, w1)]
    for i in range(4):
        j = (i + 1) % 4
        a, c, d, e = outer[i], outer[j], inner[j], inner[i]
        n, m = np.hypot(c[0] - a[0], c[1] - a[1]), np.hypot(d[0] - e[0], d[1] - e[1])
        quad(b, [up(a, hi), up(c, hi), up(d, lo), up(e, lo)], uv=[(0, 6), (n, 6), ((n + m) / 2, 0), ((n - m) / 2, 0)], **rim)
    walls(b, outer, GARDEN - 0.05, hi, color=(186, 194, 202), mat=CORRUGATED)
    glass = b.glazing(bay=1.6, storey=3.6, w=1.52, h=3.45, recess=0.06, frame=(120, 84, 52), glass=(48, 44, 38), mirror=0.12, blinds=0.0, level=0.017, cool=0.0, use=CIVIC)
    r = np.array(inner)
    for i, (p, q) in enumerate(zip(r, np.roll(r, -1, 0))):
        low = -3.85 if i == 3 else 0.0
        b.wall((q[0], -q[1]), (p[0], -p[1]), 0.0 if i == 3 else low, lo, part=glass, color=(120, 84, 52), mat=PAINT, ao=0.55)
    deck = box(-17.6, v0, u1, v1)
    floor(b, deck, 0.0, color=(166, 138, 110), mat=WOOD, ao=0.6)
    b.lathe([(2.0, 0.0), (2.0, 0.42), (1.7, 0.42), (1.6, 0.3), (0.0, 0.3)], (9.0, 0, -3.8), sides=28, color=(30, 30, 32), mat=PAINT)
    for u in (-0.9, 2.2, 5.6, 9.0):
        for v in (-0.9, -4.2, 3.4)[: 3 if u < 8 else 2]:
            fine.lathe([(0.04, 0.0), (0.04, 0.72), (0.38, 0.72), (0.38, 0.75), (0.0, 0.75)], (u, 0, -v), sides=12, color=(52, 54, 58), mat=PAINT)
            for a in range(4):
                p = (u + 0.72 * np.cos(a * np.pi / 2), v + 0.72 * np.sin(a * np.pi / 2))
                fine.box((p[0], 0.45, -p[1]), (0.42, 0.04, 0.42), color=(52, 54, 58), mat=PAINT)
                fine.box((p[0] + 0.2 * np.cos(a * np.pi / 2), 0.65, -p[1] - 0.2 * np.sin(a * np.pi / 2)), (0.05 if a % 2 == 0 else 0.4, 0.4, 0.4 if a % 2 == 0 else 0.05), color=(52, 54, 58), mat=PAINT)


# The roof garden, traced as centre lines and outlines: metres east and south of the roof's north-west corner.
PATHS = [
    [(34.7, 24.8), (43.5, 25.5), (51.4, 26.6), (55.8, 25.5), (58.5, 21.2), (59.6, 15.3), (61.7, 10.4), (65.5, 6.6), (70.4, 3.6), (75.8, 2.6), (80.1, 4.5), (82.8, 7.8), (83.4, 11.5), (81.2, 15.6)],
    [(55.8, 25.6), (62.0, 25.6), (66.5, 26.2)],
    [(78.8, 25.6), (81.6, 28.8), (83.7, 32.6), (83.9, 38.6), (83.3, 46.2), (83.0, 51.0), (81.1, 54.8), (76.8, 58.0), (71.4, 59.9), (65.0, 60.4), (58.4, 59.1), (53.1, 56.4), (47.8, 54.5), (40.7, 53.9), (32.7, 54.2), (24.6, 54.7), (17.6, 54.7), (12.7, 53.9), (9.3, 52.6), (7.4, 49.3), (6.6, 45.5), (7.6, 41.2), (10.3, 36.9), (11.9, 33.1), (12.4, 31.0)],
    [(9.3, 52.6), (10.3, 55.8), (9.8, 61.2), (9.0, 67.2), (8.7, 71.0), (10.6, 73.6), (13.8, 75.0), (17.2, 74.4)],
    [(65.0, 60.4), (65.0, 63.3), (65.6, 68.0)],
    [(34.7, 4.5), (40.7, 5.0), (45.0, 6.6), (50.2, 7.5)],
]
GREEN = [
    [(34.7, 7.4), (38.5, 10.4), (42.3, 14.2), (48.8, 16.0), (54.7, 15.8), (59.3, 13.9), (59.3, 16.0), (54.7, 17.7), (48.8, 18.2), (42.3, 16.6), (37.5, 13.1), (34.7, 10.9)],
    [(0.7, 26.6), (3.6, 26.1), (4.2, 30.4), (7.8, 32.0), (7.6, 36.5), (5.6, 40.7), (5.2, 46.2), (7.8, 51.6), (8.7, 57.0), (8.4, 61.4), (5.8, 54.8), (3.7, 46.2), (2.0, 35.4)],
    [(0.7, 49.0), (3.0, 50.0), (4.5, 57.0), (3.6, 63.0), (0.7, 67.0)],
    [(45.6, 51.5), (52.6, 52.9), (59.6, 54.0), (66.1, 54.1), (69.4, 51.2), (70.4, 54.0), (66.0, 57.4), (59.0, 56.6), (52.0, 55.2)],
    [(77.0, 60.6), (80.5, 58.2), (81.4, 64.0), (83.4, 70.8), (83.2, 76.0), (79.0, 80.0), (72.6, 80.0), (57.0, 79.6), (66.0, 77.6), (75.8, 77.4), (80.0, 74.6), (80.2, 69.4), (78.0, 63.4)],
    [(32.0, 55.6), (40.7, 55.6), (46.1, 57.6), (44.0, 58.6), (37.0, 58.0), (32.0, 57.4)],
    [(0.7, 71.0), (3.6, 68.0), (5.2, 77.0), (8.0, 80.2), (0.7, 80.2)],
    [(38.8, 3.1), (44.5, 3.3), (49.8, 6.0), (49.8, 6.6), (44.0, 5.0)],
]
SOIL = [
    [(34.7, 14.6), (38.5, 17.0), (43.9, 19.0), (49.3, 20.1), (54.7, 19.0), (58.0, 17.8), (57.4, 22.8), (54.7, 25.4), (49.3, 25.4), (43.4, 23.8), (39.1, 21.1), (35.3, 18.0)],
    [(33.4, 63.4), (40.0, 60.8), (47.5, 60.8), (53.0, 59.0), (56.8, 60.4), (52.0, 64.4), (46.0, 68.8), (38.0, 69.2), (33.4, 68.6)],
    [(24.0, 77.4), (33.6, 74.6), (39.6, 71.0), (45.0, 69.8), (51.0, 73.6), (56.4, 78.0), (50.0, 77.0), (44.0, 78.6), (32.0, 79.0), (20.0, 80.0)],
    [(8.8, 44.0), (11.8, 39.0), (14.3, 37.0), (14.3, 52.4), (11.6, 51.6), (9.2, 48.6)],
    [(72.8, 8.8), (77.4, 5.2), (80.6, 7.4), (81.4, 11.4), (79.4, 16.0), (77.4, 13.2), (73.4, 12.4)],
    [(82.2, 24.0), (85.2, 18.0), (85.2, 45.0), (84.8, 34.0), (82.4, 28.0)],
    [(4.4, 57.0), (7.4, 60.0), (7.6, 68.0), (7.0, 74.0), (10.4, 80.0), (5.6, 77.0), (4.6, 68.0)],
]
STONES = [
    [(35.2, 5.6), (43.5, 5.8), (49.4, 9.3), (59.3, 10.1), (59.3, 13.6), (54.7, 15.5), (48.8, 15.2), (42.8, 13.3), (38.5, 9.3)],
    [(65.0, 3.0), (69.6, 1.0), (71.4, 1.0), (66.6, 5.2), (62.0, 8.0)],
    [(26.0, 80.2), (32.0, 77.8), (40.0, 79.2), (48.8, 77.4), (54.0, 78.6), (57.6, 80.2)],
    [(0.7, 31.0), (2.2, 40.0), (4.0, 48.0), (5.2, 56.0), (3.8, 64.0), (0.9, 69.4), (3.2, 62.0), (3.4, 55.0), (1.0, 47.0)],
    [(60.0, 47.6), (66.6, 47.6), (64.0, 50.4), (59.6, 50.0)],
    [(77.6, 47.6), (81.0, 48.6), (79.6, 54.0), (73.0, 57.6), (66.0, 58.4), (60.4, 57.6), (67.4, 56.6), (74.2, 54.0)],
    [(56.4, 70.8), (60.0, 72.6), (68.0, 72.6), (73.8, 69.0), (72.6, 73.4), (66.0, 76.4), (60.6, 75.8)],
]


def garden(b, fine):
    """The public roof garden: gravel, winding paths, beds of low plants as they stand in the first winter."""
    here = lambda pts: [(e - U, V - s) for e, s in pts]
    deck = box(-U + 0.45, -V + 0.45, U - 0.45, V - 0.45)
    solid = shapely.unary_union([box(-38.0, 9.6, -8.8, 36.6), box(-28.4, -10.6, 16.5, 10.0), box(17.6, -6.9, 39.4, 6.6), box(23.4, 16.2, 34.8, 26.6), box(8.3, 30.8, 15.7, 39.7), box(-28.9, -33.2, -9.6, -16.7)])
    left = deck.difference(solid)
    paths = shapely.unary_union([ribbon(here(p), 2.3) for p in PATHS] + [Point(here([(65.6, 69.0)])[0]).buffer(3.5, quad_segs=8)])
    round_ = Point(here([(65.4, 67.2)])[0]).buffer(9.4, quad_segs=10)
    layers = [(paths, (206, 202, 192), CONCRETE), (round_.difference(ribbon(here([(65.0, 58.0), (65.0, 66.0)]), 4.2)), (92, 88, 68), PLANTING)]
    layers += [(shapely.unary_union([rounded(here(p)) for p in g]), c, m) for g, c, m in ((GREEN, (62, 82, 44), PLANTING), (SOIL, (96, 82, 66), PLANTING), (STONES, (188, 168, 144), MATTE))]
    for g, c, m in layers:
        g = g.intersection(left)
        left = left.difference(g)
        floor(b, g, GARDEN, color=c, mat=m)
    floor(b, left, GARDEN, color=(158, 148, 132), mat=MATTE)
    # low tussocks give the beds relief close by
    rng = np.random.default_rng(12)
    beds = shapely.unary_union([layers[1][0], layers[2][0], layers[3][0]]).intersection(deck.difference(solid)).difference(paths)
    pts = rng.uniform([-U, -V], [U, V], (2600, 2))
    for p in pts[shapely.contains_xy(beds, pts[:, 0], pts[:, 1])]:
        r, h, a = rng.uniform(0.16, 0.34), rng.uniform(0.2, 0.55), rng.uniform(0, 2.1)
        foot = [(p[0] + r * np.cos(a + k * 2.0944), GARDEN, -p[1] - r * np.sin(a + k * 2.0944)) for k in range(3)]
        tone = rng.uniform(0.8, 1.15) * np.array([(84, 96, 52), (142, 124, 82), (112, 104, 66)][rng.integers(3)])
        fine.flat([*foot, (p[0] + rng.uniform(-0.1, 0.1), GARDEN + h, -p[1])], [(0, 1, 3), (1, 2, 3), (2, 0, 3)], color=tone, mat=PLANTING)
    for e, s, w, d in ((67.5, 68.5, 0.5, 1.4), (9.0, 70.0, 0.5, 1.8), (54.5, 57.8, 2.6, 0.5), (46.0, 26.0, 1.4, 0.5)):
        fine.box((e - U, GARDEN + 0.24, -(V - s)), (w, 0.45, d), color=(60, 66, 78), mat=PAINT)
    # thin black railing on the outer side of the walk
    line = np.array(here([(35.0, 1.6), (50.0, 1.4)]) + here([(59.6, 1.4), (68.0, 2.0), (74.0, 1.0), (80.0, 1.6), (84.4, 6.0), (85.0, 12.0), (83.0, 18.0), (82.0, 23.0), (84.0, 28.0), (85.2, 34.0), (85.2, 46.0), (84.6, 52.0), (82.6, 57.0), (82.2, 63.0), (84.6, 71.0), (83.2, 77.0), (78.0, 79.0), (68.0, 79.2), (58.0, 79.4), (52.0, 75.4), (45.0, 71.6), (38.0, 74.0), (28.0, 77.0), (18.0, 77.6), (10.0, 76.8), (6.8, 72.0), (6.9, 62.0), (7.6, 55.0), (4.6, 47.0), (4.8, 39.0), (8.8, 33.6), (9.6, 32.4)]))
    railing(fine, [(p[0], p[1], GARDEN) for p in line], h=1.1, post=1.6, kind="cables", color=(38, 38, 40))


def pavilions(b, fine):
    """What stands on the roof: event pavilion, metal gallery light well, the box with words, plant yard, stair head."""
    y = GARDEN
    # event pavilion: timber posts and a deep beam, glass set back under a thin white roof
    u0, u1, v0, v1 = -38.5, -8.4, 9.2, 37.0
    glass = b.glazing(bay=0.77, storey=3.05, w=0.70, h=3.0, recess=0.05, frame=(214, 208, 198), glass=(62, 50, 40), mirror=0.12, blinds=0.1, level=0.012, cool=0.0, use=CIVIC)
    room = rect(u0 + 1.4, v0 + 1.4, u1 - 1.4, v1 - 1.4)
    walls(b, room, y, y + 3.05, part=glass, color=(150, 112, 74), mat=WOOD)
    walls(b, grow(room, 0.5), y + 3.05, y + 3.7, color=(202, 160, 110), mat=WOOD)
    b.prism(Polygon(grow(room, 0.5)), y + 3.0, y + 3.05, bottom=True, top=False, color=(178, 138, 94), mat=WOOD, ao=0.6)
    b.prism(box(u0, v0, u1, v1), y + 3.98, y + 4.25, bottom=True, color=(232, 232, 228), mat=PAINT)
    b.prism(box(-29.3, 10.9, -18.7, 34.2), y + 4.25, y + 4.85, color=(230, 230, 226), mat=MATTE)
    for p, q in zip(grow(room, 0.2), np.roll(grow(room, 0.2), -1, 0)):
        n = 4
        for k in range(n):
            c = p + (q - p) * (k + 0.5) / n
            b.box((c[0], y + 1.52, -c[1]), (0.42, 3.05, 0.42), color=(206, 164, 116), mat=WOOD, skip=("-y", "+y"))
    for p, q in zip(grow(room, 0.7), np.roll(grow(room, 0.7), -1, 0)):
        L = np.linalg.norm(q - p)
        t = (q - p) / L
        for k in range(int(L / 0.75)):
            c = p + t * (k + 0.5) * 0.75
            fine.box((c[0], y + 3.85, -c[1]), (0.22, 0.26, 0.9) if abs(t[0]) > 0.5 else (0.9, 0.26, 0.22), color=(196, 154, 104), mat=WOOD, skip=("+y",))
    # the museum's initials as open white frames on the river side of that roof
    f = y + 4.3
    bar = lambda pts: [b.beam((u0 + 0.5, f + h0, -a0), (u0 + 0.5, f + h1, -a1), 0.13, 0.13, up=(1, 0, 0), color=(238, 238, 234), mat=PAINT) for (a0, h0), (a1, h1) in zip(pts, pts[1:])]
    bar([(30.6, 0), (30.6, 2.35), (27.8, 2.35), (26.9, 0.95), (25.3, 1.6), (25.3, 0), (30.6, 0)])
    bar([(24.8, 0), (24.8, 1.75), (21.8, 3.05), (21.8, 0), (24.8, 0)])
    bar([(24.8, 1.0), (21.8, 1.0)])
    bar([(21.4, 0), (21.4, 2.4), (18.8, 0.95), (16.1, 1.75), (16.1, 0), (21.4, 0)])

    # tall room clad in metal that turns from lilac to silver green with the light
    ring = [(17.6, 6.9), (39.4, 6.9), (39.4, -6.6), (17.6, -6.6)]
    b.block(ring, y, y + 5.3, color=(196, 194, 204), mat=CLADDING, roof_color=(232, 232, 230))
    for u, v in ((36.9, 2.6), (36.9, -2.0)):
        b.box((u, y + 5.75, -v), (1.2, 0.9, 1.6), color=(206, 208, 210), mat=METAL)

    # LIVING FOR YA MEMPHIS, one side after the other, over a timber lower storey
    c = (22.4, 15.2, 35.6, 27.6)
    b.prism(box(c[0] + 0.7, c[1] + 2.2, c[2] - 0.8, c[3] - 0.7), y, y + 2.6, color=(166, 118, 72), mat=WOOD)
    yy = y + 2.5, y + 6.8
    for a, d, ground in (((c[2], c[1]), (c[2], c[3]), (28, 42, 146)), ((c[2], c[3]), (c[0], c[3]), (226, 214, 172)), ((c[0], c[3]), (c[0], c[1]), (206, 66, 52)), ((c[0], c[1]), (c[2], c[1]), (28, 42, 146))):
        b.wall((a[0], -a[1]), (d[0], -d[1]), *yy, color=ground, mat=PAINT)
    b.prism(box(*c), yy[0] - 0.01, yy[0], bottom=True, top=False, color=(120, 100, 80), mat=MATTE, ao=0.5)
    b.prism(box(c[0] + 0.4, c[1] + 0.4, c[2] - 0.4, c[3] - 0.4), yy[1] - 0.4, yy[1] - 0.3, color=(226, 226, 222), mat=MATTE)
    for s, at, right, n, color in (("LIVING", (c[2], -c[1]), (0, 0, -1), 12.4, (178, 112, 206)), ("FOR YA", (c[2], -c[3]), (-1, 0, 0), 13.2, (214, 92, 38)), ("MEMPHIS", (c[0], -c[3]), (0, 0, 1), 12.4, (92, 176, 204))):
        for g in word(s, "bowlby-one", 400, 0.35, n - 0.35, yy[0] + 0.3, yy[1] - 0.25):
            sheet(b, g, (at[0], 0, at[1]), right, (0, 1, 0), 0.03, color=color, mat=PAINT)
    for u, v, w, d in ((30.4, 20.6, 2.0, 3.4), (26.0, 22.6, 1.0, 1.0), (32.6, 24.4, 1.4, 1.0)):
        b.box((u, yy[1] + 0.3, -v), (w, 1.2, d), color=(214, 216, 216), mat=METAL)

    # plant yard behind magenta panels with a pattern of points
    m = rect(-28.9, -33.2, -9.6, -16.7)
    pink = (171, 22, 88)
    walls(b, m, y - 0.02, y + 3.2, color=pink, mat=PAINT)
    inner = np.array(grow(m, -0.15))
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        b.wall((q[0], -q[1]), (p[0], -p[1]), y, y + 3.2, color=(150, 152, 156), mat=CORRUGATED, ao=0.7)
    b.prism(Polygon(m).difference(Polygon(inner)), y + 3.19, y + 3.2, color=(214, 216, 218), mat=PAINT)
    floor(b, Polygon(inner), y + 0.02, color=(92, 98, 108), mat=CORRUGATED, ao=0.7)
    for p, q in zip(np.array(m), np.roll(np.array(m), -1, 0)):
        r = np.array([(q - p)[0], 0, -(q - p)[1]])
        L = np.linalg.norm(r)
        n = int(round(L / 1.95))
        teeth = [Polygon([(L * k / n, 0.2 * i + 0.02), (L * k / n + (0.85 if (k + i) % 2 else 0.5) * L / n, 0.2 * i + 0.1), (L * k / n, 0.2 * i + 0.18)]) for k in range(n) for i in range(16)]
        for g in teeth:
            sheet(fine, g, (p[0], y, -p[1]), r, (0, 1, 0), 0.02, color=(202, 34, 52), mat=PAINT)
    for v in (-20.4, -25.4):
        b.box((-21.4, y + 1.5, -v), (8.9, 2.3, 2.9), color=(206, 204, 192), mat=CORRUGATED)
        for i in range(7):
            for k in (-0.7, 0.7):
                fine.lathe([(0.5, 0.0), (0.5, 0.12), (0.42, 0.12), (0.42, 0.02), (0.0, 0.02)], (-25.2 + i * 1.26, y + 2.65, -(v + k)), sides=12, color=(40, 42, 44), mat=PAINT)
    for v in (-21.4, -28.4):
        b.box((-12.5, y + 1.0, -v), (1.9, 1.9, 5.4), color=(150, 158, 160), mat=METAL)
    b.box((-20.8, y + 1.3, 31.2), (11.8, 2.5, 3.2), color=(226, 226, 222), mat=MATTE)

    # stair head at the north edge
    b.block([(8.3, -30.8), (15.7, -30.8), (15.7, -39.7), (8.3, -39.7)], y, y + 3.0, color=(204, 208, 210), mat=CLADDING, roof_color=(214, 218, 222))
    b.box((15.72, y + 1.1, -33.0), (0.05, 2.2, 1.1), color=(60, 62, 64), mat=GLASS)


def build():
    b, fine = MeshBuilder("artmuseum"), MeshBuilder("artmuseum-fine")
    b.ground = fine.ground = -1.5
    base(b)
    box_(b)
    court(b, fine)
    garden(b, fine)
    pavilions(b, fine)
    for v in np.arange(-34.0, 39.0, 4.3):  # rounded blocks along the pavement
        h = -0.2 - 1.6 * (v + V) / (2 * V)
        fine.box((U + 8.3, h + 0.28, -v), (0.58, 0.62, 0.58), color=(214, 202, 182), mat=MATTE)
        fine.box((U + 8.3, h + 0.6, -v), (0.48, 0.06, 0.48), color=(218, 206, 188), mat=MATTE)
    return b, fine
