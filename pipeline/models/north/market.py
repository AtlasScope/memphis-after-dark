"""Cordelia's Market on Harbor Town Square: green plaster between brick piers, and a steel porch on the corner with the name on its roof.

The front on the corner was read from a photograph of 2021, the outline, eaves and parapets from the lidar of 2017, awning
and trellis from the aerial picture of June 2025. The sides away from the corner are not in any photograph.
"""
import numpy as np
import shapely

from kit import *  # noqa: F403

GREEN = {"color": (84, 122, 104), "mat": MATTE}
PIER = {"color": (168, 80, 58), "mat": BRICK}
BUFF = {"color": (200, 176, 138), "mat": PAINT}
STEEL = {"color": (50, 58, 60), "mat": PAINT}
EAVE = {"color": (48, 88, 88), "mat": PAINT}
SEAM = {"color": (156, 196, 188), "mat": CORRUGATED}  # the roofs look much paler from the air than from the street
ORANGE = (228, 78, 36)
DARK = (34, 44, 42)
WARM_LAMP = {"color": (255, 226, 178), "mat": LAMP, "prog": WITH_LAMPS}


def mesh(b, p, q, h0, h1, cell=0.09, **look):
    """Welded wire between two posts, open to both sides. p, q: points in space at height 0."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    w = float(np.linalg.norm((q - p)[[0, 2]])) * 0.62 / cell
    v = [p + (0, h0, 0), q + (0, h0, 0), q + (0, h1, 0), p + (0, h1, 0)]
    n = np.cross(v[1] - v[0], v[3] - v[0])
    b.add(v, np.tile(n / np.linalg.norm(n), (4, 1)), [(0, 1, 2), (0, 2, 3), (0, 2, 1), (0, 3, 2)], uv=[(0, 0), (w, 0), (w, (h1 - h0) * 0.75 / cell), (0, (h1 - h0) * 0.75 / cell)], **{**STEEL, **look, "mat": LATTICE})


def frame_rail(f, F, a, c, h0, h1, wire=True):
    """Steel railing panel from a to c (places in the frame, each with the height of its foot)."""
    p, q = (np.array(F.at(*k)) for k in (a, c))
    for t in (0.08, h1):
        f.beam(p + (0, t, 0), q + (0, t, 0), 0.05, 0.05, **STEEL)
    for k in (p, q):
        f.beam(k, k + (0, h1, 0), 0.06, 0.06, up=(1, 0, 0), **STEEL)
    if wire:
        mesh(f, p, q, h0, h1)


def picket_fence(f, line, y, h=0.62, step=0.19, w=0.085):
    """White pickets on two rails. line: plan points."""
    white = {"color": (236, 236, 232), "mat": PAINT}
    for a, c in zip(np.asarray(line, float), np.asarray(line, float)[1:]):
        ln = float(np.hypot(*(c - a)))
        t = (c - a) / ln
        for k in (0.16, h - 0.2):
            f.beam(up(a, y + k), up(c, y + k), 0.03, 0.06, **white)
        n = max(1, int(ln / step))
        for i in range(n + 1):
            m = a + t * ln * i / n + out_of(t) * 0.03
            p, q = m - t * w / 2, m + t * w / 2
            f.flat([up(p, y), up(q, y), up(q, y + h - 0.05), up(m, y + h), up(p, y + h - 0.05)], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)], **white)


def lean_to(b, f, outer, inner, y, h, rise, n):
    """Metal roof on steel posts, from the shop wall down to its outer edge. Both lines run the same way."""
    b.flat([up(outer[0], y + h), up(outer[1], y + h), up(inner[1], y + h + rise), up(inner[0], y + h + rise)], [(0, 1, 2, 3), (3, 2, 1, 0)], **SEAM)
    b.beam(up(outer[0], y + h - 0.1), up(outer[1], y + h - 0.1), 0.18, 0.24, caps=True, **EAVE)
    for k in range(n + 1):
        p, q = (np.asarray(e[0]) + np.subtract(e[1], e[0]) * k / n for e in (outer, inner))
        b.box(up(p + (q - p) * 0.07, y + h / 2 - 0.3), (0.2, h + 0.3, 0.2), **STEEL)
        if k < n:
            m = np.subtract(outer[1], outer[0]) / n / 2 + (q - p) * 0.5
            f.box(up(p + m, y + h + rise * 0.5 - 0.14), (0.3, 0.06, 0.3), light=1.4, **WARM_LAMP)


def build(S):
    F = S.frame(580.05, 1778.25, 38.35)  # the front that cuts the corner of the block; v runs into the house
    g = level(73.04)
    b, f = S.on(g)
    y = lambda k: g + k
    # The published outline includes the porch; the wall behind it follows the parapet in the lidar.
    ring = S.local([(547.0, 1781.2), (561.7, 1778.6), (576.7, 1775.6), (583.4, 1780.9), (583.6, 1786.6), (584.0, 1804.7), (578.0, 1804.7), (578.0, 1807.0), (561.2, 1805.8), (554.4, 1801.7), (547.7, 1803.0), (543.7, 1781.8)])
    q = ccw(ring)
    dark = dict(frame=DARK, use=SHOP, shop=True, blinds=0.0)
    sash = b.glazing(bay=1.94, storey=2.94, w=1.5, h=2.64, recess=0.12, mull=(0.75, 0.66), bar=0.07, glass=(44, 54, 54), mirror=0.14, level=0.03, cool=0.2, seed=0.71, **dark)
    store = b.glazing(bay=1.55, storey=3.1, w=1.44, h=2.98, recess=0.1, mull=(0, 2.25), bar=0.09, glass=(60, 58, 50), mirror=0.08, level=0.045, cool=0.15, seed=0.73, **dark)
    for a, c in zip(q, np.roll(q, -1, 0)):
        e = [a, c]
        front(b, e, y(-1.5), y(0.95), **PIER)
        front(b, e, y(0.95), y(5.2), **GREEN)
        front(b, e, y(5.2), y(6.1), **BUFF)
        ledge(b, e, y(0.95), y(1.04), 0.05, **PIER)
        for h0, h1, out in ((4.45, 4.58, 0.05), (5.2, 5.36, 0.09), (5.72, 6.1, 0.2)):
            ledge(b, e, y(h0), y(h1), out, **BUFF)
    roof(b, q, y(5.3), parapet=0.8, wall=GREEN["color"], mat=MATTE, color=(234, 233, 229), cap=BUFF["color"])
    # The wall towards the car park stands a metre higher.
    high = S.local([(578.0, 1807.0), (561.2, 1805.8), (555.0, 1802.1)])
    front(b, high, y(6.1), y(7.2), **GREEN)
    front(b, [p for p in (np.asarray(high) + (0.12, -0.36))][::-1], y(5.3), y(7.2), **GREEN)
    for a, c in zip(high, high[1:]):
        b.beam(up(np.asarray(a) + (0.06, -0.18), y(7.2)), up(np.asarray(c) + (0.06, -0.18), y(7.2)), 0.44, 0.14, caps=True, **BUFF)
    equipment(f, q, y(5.3), seed=73, density=0.6, big=False)

    # Sides on the two streets: brick piers, tall sash windows, the café's awning.
    south = Face(S.frame(576.7, 1775.6, -10.64), "s", 0.0)
    east = Face(S.frame(583.4, 1780.9, -1.44), "e", 0.0)
    for s in (-0.42, -8.4, -16.8, -25.2, -33.0):
        south.pier(b, s - 0.4, s + 0.4, y(-1.0), y(6.45), 0.24, 0.3, **PIER)
    for s in (0.42, 6.0, 12.0, 18.0, 23.4):
        east.pier(b, s - 0.4, s + 0.4, y(-1.0), y(6.45), 0.24, 0.3, **PIER)
    for s in (-2.7, -6.0, -10.8, -14.2, -27.5, -30.6):
        pane(b, south, s, sash, y)
    for s in (3.2, 9.0, 15.0, 20.7):
        for d in (-1.1, 1.1):
            pane(b, east, s + d, sash, y)
    cafe = Face(S.frame(576.7, 1775.6, -10.64), "s", -0.12)
    cafe.wall(b, -24.4, -17.6, y(0.1), y(3.2), part=store, rows=1, cols=4, color=DARK, mat=PAINT)
    south.pier(b, -24.5, -17.5, y(3.2), y(3.36), 0.2, **STEEL)
    for s in (-24.45, -17.55):
        south.pier(b, s - 0.05, s + 0.05, y(0.1), y(3.2), 0.16, **STEEL)
    awning(b, south.plan(-24.8, 0.06), south.plan(-17.2, 0.06), y(3.9), out=2.0, drop=0.95, color=(206, 212, 212))
    for s in (-4.35, -12.5):
        a = np.array(south.at(s, y(4.2), 0.0))
        o = np.array(south.at(s, y(4.2), 0.62)) - a
        f.beam(a, a + o * 0.8 + (0, 0.12, 0), 0.04, 0.04, **STEEL)
        f.lathe([(0.2, -0.06), (0.06, 0.12), (0.05, 0.2), (0.0, 0.2)], center=a + o, sides=10, **STEEL)
        f.lathe([(0.0, -0.05), (0.13, -0.05), (0.13, 0.0)], center=a + o, sides=8, light=1.4, **WARM_LAMP)

    porch(b, f, F, y, store)
    # North porch along the car park, and the trellis over the eastern pavement.
    lean_to(b, f, S.local([(579.6, 1811.4), (560.6, 1809.9)]), S.local([(578.6, 1807.0), (561.2, 1805.9)]), y(0.2), 3.25, 1.2, 5)
    lean_to(b, f, S.local([(584.0, 1807.0), (579.6, 1811.4)]), S.local([(582.8, 1804.8), (578.6, 1807.0)]), y(0.2), 3.25, 1.2, 1)
    a, c = (np.asarray(p) for p in S.local([(585.0, 1782.6), (585.5, 1803.4)]))
    b.beam(up(a, y(3.25)), up(c, y(3.25)), 0.24, 0.24, caps=True, **STEEL)
    for k in range(10):
        p = a + (c - a) * k / 9
        b.box(up(p, y(0.35)), (0.5, 1.7, 0.5), **PIER)
        b.box(up(p, y(2.2)), (0.18, 2.0, 0.18), **STEEL)
    for k in range(27):
        p = a + (c - a) * (k + 0.5) / 27
        f.beam(up(p + (0.25, 0), y(3.42)), up(p - (1.75, 0), y(3.42)), 0.06, 0.12, caps=True, **STEEL)
    S.place("mi-market", "Cordelia’s Market", "The grocery of Harbor Town since 1998, named after Cordelia Turley, the mother of the man who developed the island.", ring, g, y(6.1))


def pane(b, face, s, part, y):
    a, c = face.span(s - 0.97, s + 0.97, 0.03)
    front(b, [a, c], y(1.0), y(3.94), part=part, rows=1, cols=1, **GREEN)


def porch(b, f, F, y, store):
    """The corner porch: four steps up between two brick pedestals, wire panels under the eave, copper letters on it."""
    wall = Face(F, "s", 0.0)
    for s in (-3.86, 3.86):
        wall.pier(b, s - 0.42, s + 0.42, y(-1.0), y(6.5), 0.2, 0.3, **PIER)
    shop = Face(F, "s", -0.06)
    shop.wall(b, -3.3, 2.9, y(0.45), y(3.55), part=store, rows=1, cols=4, color=DARK, mat=PAINT)
    wall.ledge(b, -3.4, 3.0, y(3.55), y(3.72), 0.12, **STEEL)
    for s in (-3.35, 2.95):
        wall.pier(b, s - 0.05, s + 0.05, y(0.45), y(3.6), 0.12, **STEEL)
    # Floor and steps.
    concrete = {"color": (186, 184, 178), "mat": CONCRETE}
    floor = [(-4.6, 0.1), (-4.6, -2.6), (-3.6, -3.6), (3.6, -3.6), (4.6, -2.6), (4.6, 0.1)]
    b.prism(shapely.Polygon([F(*p) for p in floor]), y(-1.0), y(0.45), **concrete)
    for k in (1, 2):
        b.box(F.at(0.75, -3.6 - 0.34 * k + 0.17, y(0.45 - 0.15 * k - 0.4)), (4.7, 0.8, 0.34), yaw=F.heading, **concrete)
    # Roof: eaves on three sides and across the corners, ridge on the wall.
    eave = [(-4.85, 0.0), (-4.85, -2.7), (-3.7, -3.85), (3.7, -3.85), (4.85, -2.7), (4.85, 0.0)]
    E = [np.array(F.at(*p, y(3.62))) for p in eave]
    l, r = np.array(F.at(-2.9, 0.0, y(4.4))), np.array(F.at(2.9, 0.0, y(4.4)))
    for v in ((E[0], E[1], l), (E[1], E[2], l), (E[2], E[3], r, l), (E[3], E[4], r), (E[4], E[5], r)):
        n = np.cross(v[1] - v[0], v[-1] - v[0])
        t = (v[1] - v[0]) / np.linalg.norm(v[1] - v[0])
        s = np.cross(n / np.linalg.norm(n), t)
        b.add(v, np.tile(n / np.linalg.norm(n), (len(v), 1)), [(0, 1, 2), (0, 2, 3)][: len(v) - 2], uv=[((p - v[0]) @ t + 1.0, (p - v[0]) @ s) for p in v], **SEAM)
    b.flat([p - (0, 0.16, 0) for p in E][::-1], [(0, 1, 2, 3, 4, 5)], color=(120, 118, 108), mat=PAINT, light=0.0009, prog=WITH_LAMPS)
    for a, c in zip(E, E[1:]):
        b.beam(a - (0, 0.09, 0), c - (0, 0.09, 0), 0.16, 0.2, caps=True, **EAVE)
    # Pedestals across the corners, two posts on each, wire between them all the way round.
    k = np.sqrt(0.5)
    posts = []
    for side in (-1, 1):
        t, n = np.array([side * k, k]), np.array([side * k, -k])  # along the pedestal towards the house, and out of the porch
        m = np.array([side * 4.0, -3.0])
        for half, deep, h0, h1 in ((0.62, 0.28, -1.0, 1.4), (0.66, 0.32, 1.4, 1.48)):
            b.prism(shapely.Polygon([F(*(m + t * i * half + n * j * deep)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), y(h0), y(h1), **PIER)
        for i in (-0.42, 0.42):
            p = m + t * i
            posts.append(p)
            b.box(F.at(*p, y(2.42)), (0.2, 1.9, 0.2), yaw=F.heading + side * np.pi / 4, **STEEL)
    ends = [np.array([-4.55, -0.1]), posts[1], posts[0], posts[2], posts[3], np.array([4.55, -0.1])]
    for p, q in zip(ends, ends[1:]):
        a, c = np.array(F.at(*p, y(0.0))), np.array(F.at(*q, y(0.0)))
        for h, w in ((3.34, 0.14), (2.72, 0.07)):
            b.beam(a + (0, h, 0), c + (0, h, 0), w, w, **STEEL)
        n = max(1, int(round(np.linalg.norm(q - p) / 1.6)))
        for i in range(n):
            u, v = p + (q - p) * i / n, p + (q - p) * (i + 1) / n
            mesh(f, F.at(*u, y(0.0)), F.at(*v, y(0.0)), 2.74, 3.3)
            if i:
                f.beam(F.at(*u, y(2.72)), F.at(*u, y(3.3)), 0.06, 0.06, up=(1, 0, 0), **STEEL)
    for u in (-2.6, 0.0, 2.6):
        f.lathe([(0.0, -0.1), (0.2, -0.1), (0.24, 0.0)], center=F.at(u, -1.9, y(3.44)), sides=10, light=1.5, **WARM_LAMP)
    for u in (-3.75, 3.75):  # chains lead the rain down
        f.tube([F.at(u, -3.9, y(3.45)), F.at(u, -3.9, y(0.0))], 0.03, sides=4, color=(70, 72, 72), mat=PAINT)
    # Railings beside the steps and down them.
    frame_rail(f, F, (-3.35, -3.5, y(0.45)), (-2.45, -3.5, y(0.45)), 0.08, 0.98)
    frame_rail(f, F, (-2.4, -3.5, y(0.45)), (-1.65, -3.5, y(0.45)), 0.08, 0.98)
    for u in (-1.6, 0.75, 3.1):
        frame_rail(f, F, (u, -3.55, y(0.45)), (u, -4.55, y(0.0)), 0.08, 0.95, wire=u != 0.75)
        a = np.array(F.at(u, -3.55, y(0.45 + 0.95)))
        f.beam(a, np.array(F.at(u, -2.7, y(0.45 + 0.95))), 0.05, 0.05, **STEEL)
    frame_rail(f, F, (-4.5, -2.4, y(0.45)), (-4.5, -0.25, y(0.45)), 0.08, 0.98)
    # Letters standing on the eave.
    words, long_, cap = "CORDELIA’S MARKET", 7.55, 0.74
    gap = (long_ - text_length(words, cap, "bebas-neue", 400, 0.0)) / (len(words) - 1)
    front_ = Face(F, "s", -3.8)
    b.text(words, front_.at(0.05, y(3.74)), right=front_.right, cap=cap, font="bebas-neue", weight=400, spacing=gap, depth=0.16, side=(126, 70, 50), color=(214, 122, 78), mat=LAMP, light=0.05, prog=WITH_POWER)
    for h in (3.8, 4.36):
        f.beam(front_.at(-3.7, y(h), -0.05), front_.at(3.8, y(h), -0.05), 0.04, 0.05, **STEEL)
    # Orange chairs, a planter with a white picket fence.
    rng = np.random.default_rng(1998)
    for u, v, h in ((-3.0, -2.3, 0.45), (-3.2, -0.9, 0.45), (2.9, -0.9, 0.45), (3.0, -2.2, 0.45), (-6.4, -1.0, 0.24), (-8.3, 0.4, 0.3), (-10.4, 1.9, 0.33)):
        table(f, F, u, v, y(h))
        a0 = rng.uniform(0, 6.28)
        for k in range(3 if u < -5 else 2):
            a = a0 + k * 2.2 + rng.uniform(-0.2, 0.2)
            seat(f, F, u + 0.72 * np.sin(a), v - 0.72 * np.cos(a), y(h), a + np.pi, ORANGE)
    bed = [(-5.0, -2.9), (-4.9, -4.6), (-7.6, -4.2), (-8.0, -2.0), (-6.0, -2.0)]
    ring = [F(*p) for p in bed]
    b.prism(shapely.Polygon(ring), y(-0.5), y(0.46), color=(196, 178, 150), mat=STONE)
    lid(f, grow(ring, -0.25), y(0.48), color=(70, 56, 44))
    r = [tuple(p) for p in grow(ring, -0.16)]
    picket_fence(f, [*r, r[0]], y(0.46))
    for _ in range(9):
        p = F(rng.uniform(-7.2, -5.5), rng.uniform(-4.0, -2.6))
        bush(f, p, y(0.46), rng.uniform(0.22, 0.42), rng, sides=7)
