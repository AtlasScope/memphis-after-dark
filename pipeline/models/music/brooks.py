"""The former Memphis Brooks Museum of Art in Overton Park: the marble house of 1916, the galleries of 1955, the round hall of 1989.

Plan and heights from the lidar of 2017 and the aerial photograph of 2025, elevations of the marble house and the round hall
from photographs. The walls of the galleries behind are reconstructed. The museum moved to the river in December 2026,
so its banners are gone and hardly a window is lit.
"""
from .kit import *  # noqa: F403
from .sculpture import lion, robed

Y = 82.7 - NAVD + 7.35  # the plaza at the doors
TURN = -24.0
MARBLE = dict(color=(193, 193, 189), mat=STONE)
CARVED = dict(color=(198, 197, 191), mat=MATTE)
LIME = dict(color=(178, 172, 158), mat=STONE, grain=0.75)
TRIM = dict(color=(192, 188, 177), mat=MATTE)
PLAIN = dict(color=(176, 173, 163), mat=MATTE)
ROOF = dict(color=(104, 106, 106), mat=MATTE)
PAVE = dict(color=(156, 144, 124), mat=CONCRETE)
BLACK = dict(color=(26, 27, 28), mat=PAINT)
OAK = dict(color=(62, 40, 28), mat=WOOD)
GLASS_ = dict(frame=(196, 194, 186), glass=(30, 36, 40), blinds=0.1, use=CIVIC, level=0.004, cool=0.2)


def baluster(b):
    turned(b, (0.0, 0.0), [(0.075, 0.0), (0.075, 0.05), (0.045, 0.09), (0.085, 0.24), (0.04, 0.42), (0.075, 0.5), (0.075, 0.56)], 6, **CARVED)


def balustrade(f, stamp, h, s0, s1, posts, out=0.0, tall=1.05, look=CARVED, wide=0.32):
    """Stone rail on balusters between pedestals; posts: middles of the pedestals along the side, wide: half their width."""
    f.blocks([(s0, s1, h, h + 0.2)], out, out - 0.36, faces="ft", **look)
    f.blocks([(s0, s1, h + tall - 0.2, h + tall)], out + 0.05, out - 0.4, faces="ftb", **look)
    f.blocks([(p - wide, p + wide, h, h + tall - 0.02) for p in posts], out + 0.04, out - 0.42, faces="flr", **look)
    p = sorted(posts)
    for a, c in zip(p, p[1:]):
        n = max(1, int(round((c - a - 2 * wide) / 0.27)))
        s = a + wide + (np.arange(n) + 0.5) * (c - a - 2 * wide) / n
        stamp.press(f.d, f, s, h + 0.2, out - 0.18, scale=(tall - 0.4) / 0.56, color=look["color"])


def order(f, dentils=True):
    """What runs round the marble house: plinth, string course, frieze, cornice and the foot of the parapet."""
    L = f.L
    f.blocks([(0, L, -1.5, 0.5)], 0.1, 0.0, faces="ft", **MARBLE)
    f.run([(0, 0), (0.06, 0.02), (0.14, 0.12), (0.14, 0.4), (0.2, 0.46), (0.2, 0.55), (0, 0.55)], 4.05, **CARVED)
    f.run([(0, 0), (0.06, 0.0), (0.06, 0.12), (0, 0.14)], 6.72, **CARVED)
    f.run([(0, 0), (0.1, 0.0), (0.16, 0.12), (0.16, 0.26), (0.5, 0.32), (0.5, 0.48), (0.62, 0.62), (0, 0.62)], 7.2, **CARVED)
    f.studs(f.row(0.24), 0.13, 7.31, 7.47, 0.24, 0.12, faces="flrb", **CARVED)


def marble_house(S, B):
    b, d = S.main, S.fine
    r = B.rect(-39.6, -19.0, -25.2, 7.6)
    south = S.face(B(-39.6, -19.0), B(-25.2, -19.0), Y)
    west = S.face(B(-39.6, 7.6), B(-39.6, -19.0), Y)
    north = S.face(B(-25.2, 7.6), B(-39.6, 7.6), Y)
    east = S.face(B(-25.2, -19.0), B(-25.2, 7.6), Y)
    stamp = Stamp(baluster)
    # South: three blind arches with statues before them and a niche at either side; a pilaster order above.
    arches, niches = (5.0, 7.2, 9.4), (2.15, 12.25)
    big = [arch_shape(s, 1.62, 0.5, 3.8) for s in arches]
    small = [arch_shape(s, 1.05, 1.05, 3.05) for s in niches]
    south.cut(shapely.box(0, -1.5, south.L, 4.05), big + small, depth=0.42, **MARBLE)
    south.blocks([(s - 0.81, s + 0.81, 0.5, 3.8) for s in arches] + [(s - 0.53, s + 0.53, 1.05, 3.05) for s in niches], -0.42, faces="f", ao=0.75, **MARBLE)
    for s, w, y0, y1 in [(s, 1.62, 0.5, 3.8) for s in arches] + [(s, 1.05, 1.05, 3.05) for s in niches]:
        south.sheet(arch_shape(s, w + 0.3, y0, y1 + 0.15).difference(arch_shape(s, w, y0 - 0.1, y1)), 0.06, 0.0, fine=True, **CARVED)
        south.blocks([(s - 0.12, s + 0.12, y1 - 0.02, y1 + 0.25)], 0.12, 0.0, fine=True, **CARVED)
    south.blocks([(s - 0.7, s + 0.7, 0.92, 1.05) for s in niches], 0.14, 0.0, fine=True, **CARVED)
    south.wall(0, south.L, 4.05, 7.8, **MARBLE)
    pil = (0.42, 3.55, 6.1, 8.3, 10.85, 13.98)
    south.blocks([(p - 0.24, p + 0.24, 4.6, 6.72) for p in pil], 0.12, 0.0, faces="flr", **MARBLE)
    south.blocks([(p - 0.3, p + 0.3, h, h + 0.16) for p in pil for h in (4.6, 6.56)], 0.18, 0.0, fine=True, **CARVED)
    for a, c in zip(pil, pil[1:]):
        m = (a + 0.5, c - 0.5)
        south.blocks([(m[0], m[1], 4.95, 5.03), (m[0], m[1], 6.27, 6.35), (m[0], m[0] + 0.08, 5.03, 6.27), (m[1] - 0.08, m[1], 5.03, 6.27)], 0.05, 0.0, fine=True, **CARVED)
    for s in arches:
        p = south.plan(s, 1.25)
        prism(b, [south.plan(s + x, 1.25 + z) for x, z in ((-0.42, 0.42), (0.42, 0.42), (0.42, -0.42), (-0.42, -0.42))], Y - 0.3, Y + 1.05, **CARVED)
        robed(b, p, Y + 1.05, 2.1, 246, "pray" if s == arches[1] else "down", color=(186, 184, 176), mat=MATTE)
    # West: the first entrance, an arch on two columns between closed walls under a stepped attic.
    M = west.L / 2
    hole = shapely.union_all([shapely.box(M - 3.45, 0.45, M + 3.45, 4.05), arch_shape(M, 3.0, 4.0, 6.05)])
    west.cut(shapely.box(0, -1.5, west.L, 7.8), [hole], depth=2.5, reveal=dict(ao=0.6), **MARBLE)
    west.blocks([(M - 3.45, M + 3.45, 0.45, 6.1)], -2.5, faces="f", ao=0.62, **MARBLE)
    lid(b, [west.plan(M + x, o) for x, o in ((-3.45, 0.1), (3.45, 0.1), (3.45, -2.5), (-3.45, -2.5))], Y + 0.45, ao=0.8, **CARVED)
    west.blocks([(M - 1.0, M + 1.0, 0.45, 3.65)], -2.36, -2.5, faces="flrt", **OAK)
    west.blocks([(M - 1.2, M - 1.0, 0.45, 3.85), (M + 1.0, M + 1.2, 0.45, 3.85), (M - 1.2, M + 1.2, 3.65, 3.85)], -2.3, -2.5, fine=True, **CARVED)
    west.blocks([(M - 0.85 + 0.88 * i, M - 0.03 + 0.88 * i - 0.05, h, h + 0.72) for i in (0, 1) for h in (0.65, 1.5, 2.35)], -2.33, -2.36, fine=True, faces="flrtb", color=(74, 49, 35), mat=WOOD)
    col = Stamp(column, 3.6, 0.27, "ionic", 12, CARVED)
    col.press(b, west, [M - 1.74, M + 1.74], 0.45, -0.3)
    west.blocks([(M - 3.45, M - 1.5, 4.05, 4.6), (M + 1.5, M + 3.45, 4.05, 4.6)], 0.16, -0.6, faces="fb", **CARVED)
    west.sheet(arch_shape(M, 3.9, 4.55, 6.5).difference(arch_shape(M, 3.0, 4.0, 6.05)), 0.12, 0.0, **CARVED)
    west.blocks([(M - 0.2, M + 0.2, 5.95, 6.72)], 0.26, 0.0, faces="flrtb", **CARVED)
    west.blocks([(M + x - 0.32, M + x + 0.32, 0.5, 6.72) for x in (-3.9, 3.9, -4.75, 4.75)], 0.12, 0.0, faces="flr", **MARBLE)
    west.blocks([(M + x - 0.38, M + x + 0.38, h, h + 0.2) for x in (-3.9, 3.9, -4.75, 4.75) for h in (0.5, 3.86, 6.52)], 0.19, 0.0, fine=True, **CARVED)
    for a in (2.3, west.L - 6.1):  # a sunk panel in either closed wall
        west.blocks([(a, a + 3.8, 1.2, 1.32), (a, a + 3.8, 3.3, 3.42), (a, a + 0.12, 1.32, 3.3), (a + 3.68, a + 3.8, 1.32, 3.3)], 0.06, 0.0, fine=True, **CARVED)
    for k in range(3):
        west.blocks([(M - 4.2 - 0.3 * (2 - k), M + 4.2 + 0.3 * (2 - k), -0.3, 0.15 * (k + 1))], 0.6 + 0.36 * (2 - k), 0.0, faces="flrt", **CARVED)
    c = np.array(west.at(M, 4.35, -1.1))
    b.box(c, (0.34, 0.62, 0.34), yaw=B.heading, **BLACK)
    S.close.box(c, (0.36, 0.4, 0.36), yaw=B.heading, color=(255, 214, 150), mat=LAMP, light=0.6, prog=WITH_LAMPS)
    d.beam(c + UP * 0.3, west.at(M, 6.0, -1.1), 0.02, 0.02, **BLACK)
    for f in (south, west, north, east):
        order(f)
    west.blocks([(M - 5.2, M + 5.2, 7.82, 8.75)], 0.12, -0.7, faces="flrt", **CARVED)
    west.blocks([(M - 2.5, M + 2.5, 8.75, 9.35)], 0.06, -0.6, faces="flrt", **CARVED)
    west.run([(0, 0), (0.08, 0.02), (0.08, 0.12), (0, 0.14)], 8.62, M - 5.2, M + 5.2, 0.12, **CARVED)
    west.run([(0, 0), (0.08, 0.02), (0.08, 0.12), (0, 0.14)], 9.25, M - 2.5, M + 2.5, 0.06, **CARVED)
    west.blocks([(M - 1.9 + 1.32 * i, M - 1.9 + 1.32 * i + 1.16, 7.98, 8.5) for i in range(3)], 0.17, 0.12, fine=True, **CARVED)
    balustrade(west, stamp, 7.82, 0.0, M - 5.2, (0.34, 4.1, M - 5.5), 0.05)
    balustrade(west, stamp, 7.82, M + 5.2, west.L, (M + 5.5, west.L - 4.1, west.L - 0.34), 0.05)
    balustrade(south, stamp, 7.82, 0.0, south.L, (0.34, 3.55, 6.1, 8.3, 10.85, south.L - 0.34), 0.05)
    for f in (north, east):
        f.wall(0, f.L, -1.5, 7.8, **MARBLE)
        f.blocks([(0, f.L, 7.82, 8.85)], 0.05, -0.36, faces="ft", **CARVED)
    # Roof, the closed lantern over the hall and the white skylight over the south room.
    lid(b, grow(r, -0.3), Y + 8.1, **ROOF)
    prism(b, B.rect(-36.5, -10.0, -28.2, -2.6), Y + 8.1, Y + 9.6, color=(150, 148, 142), mat=MATTE)
    hip(b, B.rect(-37.3, -18.0, -27.4, -10.6), Y + 8.15, 1.0, over=0.0, color=(206, 208, 206), mat=MATTE)
    # A small apse with steps to the garden in the north.
    for k in range(3):
        c = north.plan(7.2, 0.0)
        turned(b, c, [(3.2 - 0.4 * k, Y - 0.6), (3.2 - 0.4 * k, Y - 0.1 + 0.16 * k), (0.0, Y - 0.1 + 0.16 * k)], 16, 66, 246 - 90, **CARVED)
    north.cut(shapely.box(5.2, 0.35, 9.2, 4.0), [arch_shape(7.2, 2.3, 0.35, 3.6)], depth=0.3, out=0.08, **CARVED)
    north.blocks([(6.05, 8.35, 0.35, 3.6)], 0.02, faces="f", ao=0.7, **OAK)


def round_hall(S, B):
    b, d = S.main, S.fine
    c = B(-7.5, -6.0)
    A = lambda a: a + TURN
    P = lambda r, a, h: up((c[0] + r * np.cos(np.radians(A(a))), c[1] + r * np.sin(np.radians(A(a)))), Y + h)
    R, D0, D1 = 13.0, 236.0, 254.0  # wall, sides of the entrance
    turned(b, c, [(R, Y - 1.5), (R, Y + 8.3)], 30, A(138), A(D0), **LIME)
    turned(b, c, [(R, Y - 1.5), (R, Y + 8.3)], 32, A(D1), A(360.5), **LIME)
    turned(b, c, [(R, Y + 4.25), (R, Y + 8.3)], 6, A(D0), A(D1), **LIME)
    turned(b, c, [(R, Y - 1.5), (R, Y + 1.0)], 6, A(D0), A(D1), **LIME)
    for h0, h1 in ((0.0, 0.55), (1.75, 2.05), (4.3, 4.75), (7.3, 7.65)):
        turned(b, c, [(R, Y + h0), (R + 0.14, Y + h0 + 0.02), (R + 0.14, Y + h1), (R, Y + h1 + 0.03)], 26, A(200 if h0 > 4 else 214), A(D0 if h0 < 4 else 340), soft=False, **TRIM)
        if h0 < 4:
            turned(b, c, [(R, Y + h0), (R + 0.14, Y + h0 + 0.02), (R + 0.14, Y + h1), (R, Y + h1 + 0.03)], 22, A(D1), A(340), soft=False, **TRIM)
    for i, a in enumerate(np.arange(204, 341, 9.0)):  # upright strips between the panels
        lo = 4.7 if D0 - 2.4 < a < D1 + 2.4 else 0.5
        w = 1.35
        for h0, h1 in ((lo, 4.35), (4.7, 7.35), (7.6, 8.25)):
            if h1 > h0:
                quads(b, [[P(R + 0.1, a - w, h0), P(R + 0.1, a + w, h0), P(R + 0.1, a + w, h1), P(R + 0.1, a - w, h1)]], **LIME)
                for x, turn in ((a - w, False), (a + w, True)):
                    q = [P(R - 0.05, x, h0), P(R + 0.1, x, h0), P(R + 0.1, x, h1), P(R - 0.05, x, h1)]
                    quads(d, [q[::-1] if turn else q], **LIME)
    # The wide saucer of the eave with its dark rim.
    turned(b, c, [(R, Y + 8.3), (R + 0.35, Y + 8.5), (R + 0.95, Y + 9.3), (R + 1.55, Y + 10.35)], 64, A(138), A(360.5), color=(184, 179, 166), mat=MATTE)
    turned(b, c, [(R + 1.55, Y + 10.35), (R + 1.72, Y + 10.4), (R + 1.72, Y + 10.85), (R + 1.3, Y + 11.05), (R + 0.9, Y + 10.45)], 64, A(138), A(360.5), color=(52, 56, 60), mat=METAL)
    circle = shapely.Polygon(arc((-7.5, -6.0), R + 0.95, 0, 360, 72))
    south = shapely.Polygon([(-24.4, 4.4), (12.8, -9.8), (12.8, -40), (-40, -40), (-40, 4.4)])
    lid(b, [B(*p) for p in list(circle.intersection(south).exterior.coords)[:-1]], Y + 10.42, **ROOF)
    for u, v in ((-13.0, -2.6), (-0.4, -7.8)):
        prism(b, B.rect(u - 0.9, v - 0.9, u + 0.9, v + 0.9), Y + 10.4, Y + 11.0, color=(188, 190, 188), mat=MATTE)
    # Entrance: a loggia of two round columns with glass doors behind.
    r0 = 11.1
    turned(b, c, [(r0, Y + 1.0), (r0, Y + 4.25)], 5, A(D0), A(D1), part=b.glazing(1.1, 3.25, 1.02, 3.1, 0.08, 0.05, mull=(0, 2.35), bar=0.06, **(GLASS_ | dict(use=CIVIC, level=0.008))), cols=5, rows=1, color=(178, 172, 158), soft=False)
    for a, turn in ((D0, False), (D1, True)):
        q = [P(r0, a, 1.0), P(R, a, 1.0), P(R, a, 4.25), P(r0, a, 4.25)]
        quads(b, [q if turn else q[::-1]], ao=0.7, **LIME)
    k = np.linspace(D0, D1, 7)
    floor = [P(r0, a, 1.0) for a in k] + [P(R + 0.05, a, 1.0) for a in k[::-1]]
    lid(b, [(p[0], -p[2]) for p in floor], Y + 1.0, ao=0.8, **PAVE)
    under(b, [(p[0], -p[2]) for p in floor], Y + 4.25, **TRIM)
    for a in (D0 + 4.0, D1 - 4.0):
        q = P(R - 0.35, a, 0)
        turned(b, (q[0], -q[2]), [(0.3, Y + 1.0), (0.3, Y + 1.15), (0.24, Y + 1.2), (0.23, Y + 4.1), (0.32, Y + 4.25)], 14, **TRIM)
    for a in (D0 + 1.4, 245.0, D1 - 1.4):
        q = P(R - 1.0, a, 4.22)
        S.close.box(q, (0.22, 0.04, 0.22), color=(255, 224, 180), mat=LAMP, light=0.8, prog=WITH_LAMPS)
    # Steps, landing and the long ramp behind the glass frame.
    a = np.radians(A(245.0))
    o, t = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    G = lambda x, z: (c[0] + o[0] * (R + z) + t[0] * x, c[1] + o[1] * (R + z) + t[1] * x)
    prism(b, [G(-2.6, -0.4), G(-2.6, 2.0), G(2.6, 2.0), G(2.6, -0.4)], Y - 0.5, Y + 0.99, **PAVE)
    for i in range(6):
        prism(b, [G(-2.0, 2.0), G(-2.0, 2.0 + 0.34 * (6 - i)), G(2.0, 2.0 + 0.34 * (6 - i)), G(2.0, 2.0)], Y - 0.4, Y + 0.165 * i + 0.05, **PAVE)
    line = [G(2.6, 1.6), G(9.8, 2.6), G(14.0, 1.8)]
    for p, q, h0, h1 in ((line[0], line[1], 0.98, 0.5), (line[1], line[2], 0.5, 0.05)):
        e = np.subtract(q, p) / np.hypot(*np.subtract(q, p))
        n = np.array([e[1], -e[0]]) * 0.85
        top = [up(np.add(p, -n), Y + h0), up(np.add(p, n), Y + h0), up(np.add(q, n), Y + h1), up(np.add(q, -n), Y + h1)]
        facing(b, top, UP, **PAVE)
        for s in (-1, 1):
            w = [up(np.add(p, n * s), Y - 0.5), up(np.add(q, n * s), Y - 0.5), up(np.add(q, n * s), Y + h1), up(np.add(p, n * s), Y + h0)]
            facing(b, w, [n[0] * s, 0, -n[1] * s], **PAVE)
            rail(d, [tuple(np.add(p, n * s * 0.94)), tuple(np.add(q, n * s * 0.94))], lambda z, p=p, q=q, h0=h0, h1=h1: Y + np.interp(np.hypot(*(np.atleast_2d(z) - p).T), [0, np.hypot(*np.subtract(q, p))], [h0, h1]), 1.0, 0.0, post=1.6, rails=(0.35, 0.65, 1.0), thick=0.028)
    for x in (-2.0, 0.0, 2.0):
        q0, q1 = G(x, 2.0), G(x, 4.0)
        rail(d, [q0, q1], lambda z, q0=q0: Y + 1.0 - 0.5 * np.hypot(*(np.atleast_2d(z) - q0).T), 0.95, 0.0, post=2.0, rails=(0.55, 1.0), thick=0.03)
    # The free-standing white frame of glass before the drum.
    f = S.face(B(-9.9, -22.0), B(-2.3, -22.3), Y)
    f.pane(0.35, f.L - 0.35, 1.2, 8.0, 0.0, mull=(2, 2), color=(196, 194, 187), mat=PAINT, bar=0.03, frame=(196, 194, 187), glass=(96, 108, 112), blinds=0.0, use=CIVIC, level=0.0)
    g = S.face(f.plan(f.L), f.plan(0), Y)
    g.pane(0.35, f.L - 0.35, 1.2, 8.0, 0.05, mull=(2, 2), color=(196, 194, 187), mat=PAINT, bar=0.03, frame=(196, 194, 187), glass=(96, 108, 112), blinds=0.0, use=CIVIC, level=0.0)
    W = dict(color=(202, 201, 194), mat=PAINT)
    for s0, s1, h0, h1 in ((0, 0.4, -0.5, 8.3), (f.L - 0.4, f.L, -0.5, 8.3), (f.L / 2 - 0.2, f.L / 2 + 0.2, -0.5, 8.3), (0.4, f.L - 0.4, 7.95, 8.3), (0.4, f.L - 0.4, 4.4, 4.75), (0.4, f.L - 0.4, 0.95, 1.25)):
        f.blocks([(s0, s1, h0, h1)], 0.2, -0.25, faces="flrtb", **W)
        g.blocks([(f.L - s1, f.L - s0, h0, h1)], 0.25, 0.2, faces="f", **W)


def galleries(S, B):
    """The link, the hall of 1989 to the east, the glass spine and the galleries of 1955 with their long skylights."""
    b = S.main
    P = lambda *uv: [B(u, v) for u, v in uv]

    def block(ring, y0, y1, wall=LIME, roof=ROOF, up_=0.35, cope=TRIM):
        r = ccw(ring)
        walls(b, r, Y + y0, Y + y1 + up_, **wall)
        deck(b, r, Y + y1, Y + y1 + up_, 0.3, roof=roof, wall=TRIM, coping=cope)
        return r

    f = S.face(B(-25.2, -14.0), B(-16.5, -14.0), Y)
    block(P((-25.2, -14.0), (-14.0, -14.0), (-14.0, 6.6), (-25.2, 6.6)), -1.5, 9.1)
    f.blocks([(0, 8.2, h, h + 0.4) for h in (4.3, 7.3)] + [(0, 8.2, 0, 0.55)], 0.12, 0.0, faces="ftb", **TRIM)
    f.blocks([(x, x + 0.6, h0, h1) for x in (0.0, 2.5, 5.0) for h0, h1 in ((0.55, 4.3), (4.7, 7.3))], 0.09, 0.0, faces="flr", **LIME)
    east = P((5.0, -14.4), (10.2, -16.4), (10.2, -20.0), (25.7, -20.0), (25.7, 7.0), (5.0, 7.0))
    block(east, -3.0, 8.75)
    for a, c, n in ((B(10.2, -20.0), B(25.7, -20.0), 5), (B(25.7, -20.0), B(25.7, 7.0), 8)):
        g = S.face(a, c, Y)
        g.blocks([(0, g.L, h, h + 0.4) for h in (4.3, 7.3)] + [(0, g.L, -3.0, 0.55)], 0.12, 0.0, faces="ftb", **TRIM)
        x = np.linspace(0, g.L - 0.6, n + 1)
        g.blocks([(k, k + 0.6, h0, h1) for k in x for h0, h1 in ((0.55, 4.3), (4.7, 7.3))], 0.09, 0.0, faces="flr", **LIME)
        for k, q in zip(x, x[1:]):
            g.pane(k + 1.1, q - 0.5, 1.0, 3.7, 0.02, mull=(2, 2), bar=0.05, **(GLASS_ | dict(level=0.003)))
    for v in np.arange(-13.6, -4.6, 0.95):  # white fins over the roof light
        b.beam(B.at(17.9, v, Y + 9.3), B.at(24.6, v, Y + 9.3), 0.12, 0.35, color=(202, 201, 196), mat=PAINT)
    # The terrace over the lower floor on the slope.
    r = ccw(B.rect(25.7, -20.6, 40.0, 6.0))
    walls(b, r, Y - 5.0, Y + 1.45, **LIME)
    deck(b, r, Y + 1.0, Y + 1.45, 0.3, roof=PAVE, wall=LIME, coping=TRIM)
    # The spine: a steep blue-grey slope between white end walls.
    a0, a1, c0, c1 = (-24.4, 4.1), (12.4, -10.0), (-23.0, 7.3), (13.9, -7.1)
    facing(b, [B.at(*a0, Y + 12.1), B.at(*a1, Y + 12.1), B.at(*c1, Y + 15.4), B.at(*c0, Y + 15.4)], UP, color=(92, 112, 122), mat=CORRUGATED)
    out = np.array(B.at(0.356, 0.934, 0)) - np.array(B.at(0, 0, 0))
    facing(b, [B.at(*c0, Y + 9.0), B.at(*c1, Y + 8.0), B.at(*c1, Y + 15.4), B.at(*c0, Y + 15.4)], out, **TRIM)
    facing(b, [B.at(*a0, Y + 8.0), B.at(*a1, Y + 8.0), B.at(*a1, Y + 12.1), B.at(*a0, Y + 12.1)], -out, **TRIM)
    along = np.array(B.at(0.934, -0.356, 0)) - np.array(B.at(0, 0, 0))
    for p, q, s in ((a0, c0, -1), (a1, c1, 1)):
        k = np.array([0.934, -0.356]) * s * 0.45
        tri = [B.at(*p, Y + 8.0), B.at(*q, Y + 8.0), B.at(*q, Y + 15.75), B.at(*p, Y + 12.45)]
        off = np.array(B.at(*k, 0)) - np.array(B.at(0, 0, 0))
        T = np.array(tri)
        facing(b, T + off, along * s, **TRIM)
        facing(b, T, -along * s, **TRIM)
        facing(b, [T[3], T[2], T[2] + off, T[3] + off], UP, **TRIM)
        for i, j in ((0, 3), (1, 2)):
            facing(b, [T[i], T[i] + off, T[j] + off, T[j]], out * (1 if i else -1), **TRIM)
    high = ccw(P((-20.5, 6.4), (13.5, -6.7), (11.2, -5.6), (11.2, 1.4), (14.6, 1.4), (14.6, 6.8), (-20.5, 6.8)))
    g = shapely.Polygon(high).buffer(0)
    lid(b, g, Y + 12.35, **ROOF)
    walls(b, P((-20.5, 6.8), (-20.5, 6.4), (11.2, -5.6), (11.2, 1.4), (14.6, 1.4), (14.6, 6.8)), Y + 5.0, Y + 12.55, skip=(), **PLAIN)
    # Galleries of 1955: flat roofs in steps, each with a raised strip of glass along its west side.
    for u0, u1, v1, w in ((-20.5, -7.3, 25.3, 2.2), (-7.3, 6.2, 37.6, 2.2), (6.2, 22.4, 49.5, 2.4)):
        block(B.rect(u0, 6.8, u1, v1), -4.5, 5.05, wall=PLAIN, up_=0.25)
        q = B.rect(u0 + 0.1, 7.5, u0 + 0.1 + w, v1 - 0.4)
        prism(b, q, Y + 5.05, Y + 6.85, **TRIM)
        h = S.face(B(u0 + 0.1, v1 - 0.4), B(u0 + 0.1, 7.5), Y)
        n = max(2, int(round(h.L / 3.0)))
        h.win(0.3, h.L - 0.3, 5.45, 6.65, 1, n, dict(w=2.6, h=1.05, recess=0.05, mull=(1.3, 0), bar=0.04) | GLASS_, out=0.02, color=(192, 188, 177))
        n_ = S.face(B(u1, v1), B(u0, v1), Y)
        n_.win(1.2, n_.L - 1.2, 1.6, 3.1, 1, max(2, int(n_.L / 2.4)), dict(w=2.0, h=1.4, recess=0.06, mull=(1.0, 0), bar=0.05) | GLASS_, out=0.02, color=(176, 173, 163))
    prism(b, B.rect(20.0, 7.0, 22.4, 49.0), Y + 5.05, Y + 6.85, **TRIM)
    block(B.rect(22.4, 8.0, 30.9, 44.5), -6.0, 1.55, wall=PLAIN)
    dock = S.face(B(30.9, 8.0), B(30.9, 44.5), Y)
    dock.blocks([(x, x + 3.4, -3.6, -0.4) for x in (6.0, 11.0)], 0.05, 0.0, faces="flrt", color=(142, 142, 138), mat=CORRUGATED)
    for u, v in ((26.2, 36.0), (26.4, 22.4)):
        c = B(u, v)
        ball(b, c, Y + 1.6, 1.0, 12, 5, color=(196, 198, 196), mat=PAINT)


def grounds(S, B):
    b, d = S.main, S.fine
    at = lambda q: GROUND.many(np.asarray(q, float) + np.asarray(S.origin))
    o = np.subtract((5960.0, -55.0), S.origin)
    W = lambda *en: [(o[0] + e, o[1] + n) for e, n in en]
    plaza = shapely.Polygon(W((-57, -12.6), (-46, -11), (-43.8, -4.6), (-41.5, -3.8), (-30.5, -9.6), (-24, -14), (-17, -18.4), (-10, -18.8), (-2, -16), (0.5, -21), (-5, -23.6), (-13, -24.4), (-20.5, -22.6), (-27.5, -36), (-35.5, -33.5), (-46.5, -20), (-55.5, -20.6))).buffer(0)
    carpet(b, plaza, S.origin, 0.14, 6.0, rim=True, **PAVE)
    turn = 7.0
    c = shapely.Point(W((-36, -21))[0])
    field = shapely.Polygon(W((-54.5, -13.6), (-45, -12.4), (-31.8, -10.6), (-22.6, -20.4), (-28.6, -34), (-35, -32), (-45.5, -18.6), (-54, -19.4))).buffer(-0.3)
    shapely.prepare(field)
    for i in range(-9, 10):
        for j in range(-8, 9):
            q = shapely.affinity.rotate(shapely.box(c.x + i * 3.3, c.y + j * 2.9, c.x + i * 3.3 + 2.75, c.y + j * 2.9 + 2.35), turn, origin=c)
            if field.intersects(q):
                q = field.intersection(q)
                if q.geom_type == "Polygon" and q.area > 0.8:
                    k = 0.92 + 0.16 * (((i * 7 + j * 13) % 5) / 4)
                    carpet(d, q, S.origin, 0.17, 6.0, color=np.array((128, 104, 88)) * k, mat=BRICK)
    for e, n in ((-56.2, -13.6), (-55.6, -16.2), (-55.2, -18.8), (-46.6, -20.8), (-41.0, -26.8), (-36.4, -33.2), (-30.2, -35.4)):
        p = W((e, n))[0]
        y = float(at([p])[0])
        turned(b, p, [(0.13, y - 0.2), (0.13, y + 0.9), (0.15, y + 0.92), (0.15, y + 1.04), (0.0, y + 1.1)], 8, **BLACK)
    # The stair with the lions on the park road and the terrace before the old entrance.
    L = lambda v, u: B(u, v)
    y0, y1 = float(at([B(-52.0, -6.0)])[0]) + 0.05, Y - 0.12
    n = max(4, int(round((y1 - y0) / 0.15)))
    for k in range(n):
        u0 = -51.4 + 0.36 * k
        prism(b, B.rect(u0, -9.0, -51.4 + 0.36 * n, -2.6), y0 - 0.5, y0 + (y1 - y0) * (k + 1) / n, color=(122, 108, 90), mat=CONCRETE)
    for v in (-9.7, -1.9):
        prism(b, B.rect(-51.8, v - 0.65, -50.5, v + 0.65), y0 - 0.5, y0 + 1.15, color=(140, 126, 106), mat=CONCRETE)
        prism(b, B.rect(-50.5, v - 0.25, -51.4 + 0.36 * n + 0.4, v + 0.25), y0 - 0.5, y1 + 0.2, color=(148, 134, 114), mat=CONCRETE)
        lion(S.fine, B(-51.1, v), y0 + 1.15, 156.0, 1.25, color=(120, 113, 101), mat=MATTE)
    carpet(b, B.rect(-51.4 + 0.36 * n, -7.4, -44.4, -4.2), S.origin, 0.15, 6.0, rim=True, color=(150, 138, 118), mat=CONCRETE)
    carpet(b, B.rect(-44.4, -13.0, -39.7, 1.4), S.origin, 0.17, 6.0, rim=True, **PAVE)
    stamp = Stamp(baluster)
    f = S.face(B(-44.4, 1.4), B(-44.4, -13.0), float(at([B(-44.4, -5.8)])[0]) + 0.15)
    for s0, s1 in ((0.0, 5.2), (9.2, 14.4)):
        balustrade(f, stamp, 0.0, s0, s1, (s0 + 0.32, s1 - 0.32), 0.0, 0.95)
        q = S.face(f.plan(s1, -0.36), f.plan(s0, -0.36), f.base)
        q.blocks([(0, s1 - s0, 0.0, 0.2), (0, s1 - s0, 0.75, 0.95)], 0.04, 0.0, faces="ftb", **CARVED)
    # The garden court to the north: an oval lawn round a white fountain between hedges.
    path = shapely.Polygon([B(*p) for p in arc((-32.4, 18.0), 5.0, 0, 360, 36, ry=9.6)])
    lawn = shapely.Polygon([B(*p) for p in arc((-32.4, 18.0), 3.2, 0, 360, 32, ry=7.4)])
    carpet(b, path.difference(lawn), S.origin, 0.06, 5.0, rim=True, color=(150, 128, 100), mat=CONCRETE)
    y = float(at([B(-32.4, 23.4)])[0])
    c = B(-32.4, 23.4)
    turned(b, c, [(1.9, y - 0.2), (1.9, y + 0.42), (1.65, y + 0.45), (1.6, y + 0.3), (0.0, y + 0.3)], 24, color=(186, 186, 180), mat=MATTE)
    turned(b, c, [(0.28, y + 0.3), (0.16, y + 0.9), (0.75, y + 1.25), (0.78, y + 1.32), (0.0, y + 1.28)], 16, color=(188, 188, 182), mat=MATTE)
    for u in (-40.2, -24.4):
        hedge(b, [B(u, 9.5), B(u, 27.5)], at, 2.7, 1.5, color=(38, 54, 34), step=4.0)


def build(S):
    B = S.frame(5960, -55, TURN)
    S.on(Y)
    marble_house(S, B)
    round_hall(S, B)
    galleries(S, B)
    grounds(S, B)
    S.place("brooks-building", "Former Brooks Museum", "Marble house of 1916 by James Gamble Rogers with a round entrance hall of 1989. It held the city's art museum for 110 years; since 6 December 2026 the collection hangs downtown as the Memphis Art Museum. The use of this building is not decided.",
            [B(*p) for p in ((-39.6, -19.0), (-25.2, -19.0), (-25.2, -14.0), (-16.5, -17.0), (-7.5, -20.6), (3.0, -17.0), (10.2, -20.0), (25.7, -20.0), (25.7, 7.0), (30.9, 8.0), (30.9, 44.5), (22.4, 49.5), (6.2, 49.5), (6.2, 37.6), (-7.3, 37.6), (-7.3, 25.3), (-20.5, 25.3), (-20.5, 7.0), (-39.6, 7.6))], Y - 1.0, Y + 14.0)
