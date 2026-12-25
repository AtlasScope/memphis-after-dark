"""The Children's Museum of Memphis: the armory of the old fairgrounds, its round glass hall of 2002 and the pavilion of the
Grand Carousel.

Masses and roof heights from the lidar of 2017/18, the north side from photographs, the painted yard from the aerial
photograph of June 2025. The carousel follows a photograph: 48 horses in three rows under lamps, their colours are invented.
No photograph of the south side was found: it is kept plain. u runs east, v north of (7585, -2210).
"""
from .kit import *  # noqa: F403

Z = lambda navd: navd - NAVD
G = Z(93.12)
TAN = dict(color=(152, 134, 106), mat=CONCRETE)
BUFF = dict(color=(146, 130, 106), mat=BRICK)
RED = dict(color=(116, 22, 34), mat=PAINT)
ROOF = dict(color=(186, 184, 178), mat=MATTE)
FIN = dict(color=(116, 122, 132), mat=CLADDING)
EDGE = dict(color=(186, 190, 194), mat=METAL)
SLATE = dict(color=(74, 72, 68), mat=CORRUGATED)
LIGHTS = dict(frame=(104, 26, 36), glass=(26, 46, 48), use=CIVIC, level=0.011, cool=0.15, blinds=0.0, mirror=0.2)
BLOCKS = [("m", (0.1, 8.9), (52, 128, 60)), ("o", (-11.3, -3.1), (84, 128, 164)), ("m", (-23.0, -13.0), (140, 30, 44))]
# The painted yard, metres east and north: colour, corners.
GOLD, ORANGE, SKY, SEA, MOSS, PLUM = (168, 152, 66), (178, 92, 66), (82, 132, 168), (46, 128, 132), (76, 118, 78), (72, 76, 112)
YARD = [
    (GOLD, [(7617.6, -2170.4), (7620.2, -2170.3), (7621.6, -2167.8), (7623.9, -2171.8), (7623.0, -2174.9), (7616.4, -2173.4)]),
    (ORANGE, [(7621.6, -2167.8), (7623.2, -2166.8), (7625.6, -2166.4), (7624.9, -2169.5), (7624.1, -2171.7)]),
    (SKY, [(7625.6, -2166.8), (7627.0, -2166.6), (7628.2, -2167.8), (7630.2, -2170.2), (7632.0, -2171.6), (7632.4, -2173.0), (7631.3, -2176.2), (7628.0, -2176.0), (7625.4, -2174.0), (7624.4, -2172.0), (7624.9, -2169.5)]),
    (MOSS, [(7627.0, -2166.6), (7628.9, -2167.0), (7630.4, -2168.7), (7630.4, -2170.3), (7628.2, -2167.8)]),
    (MOSS, [(7624.0, -2171.8), (7624.4, -2172.0), (7625.4, -2174.0), (7626.2, -2175.1), (7623.1, -2174.9)]),
    (SEA, [(7616.4, -2173.5), (7623.0, -2175.0), (7622.0, -2179.1), (7620.5, -2179.0), (7616.9, -2178.2), (7616.3, -2176.0)]),
    (MOSS, [(7616.9, -2178.3), (7620.5, -2179.1), (7622.0, -2179.3), (7620.5, -2183.6), (7619.7, -2183.2)]),
    (GOLD, [(7623.0, -2175.0), (7626.1, -2175.1), (7629.7, -2181.3), (7622.0, -2179.3)]),
    (SEA, [(7626.6, -2175.9), (7628.0, -2176.1), (7631.3, -2176.3), (7630.0, -2180.4), (7629.3, -2180.5)]),
    (GOLD, [(7632.5, -2172.0), (7636.0, -2172.0), (7637.6, -2174.0), (7637.5, -2177.5), (7635.3, -2177.0), (7632.5, -2173.5)]),
    (PLUM, [(7632.4, -2173.5), (7635.2, -2176.9), (7631.3, -2176.4)]),
    (ORANGE, [(7631.3, -2176.5), (7635.3, -2177.1), (7637.2, -2178.0), (7636.0, -2180.3), (7633.5, -2180.2), (7632.6, -2182.4), (7630.2, -2182.2), (7629.8, -2181.0)]),
    (SKY, [(7622.0, -2179.4), (7629.6, -2181.4), (7628.0, -2186.5), (7621.2, -2186.4), (7620.3, -2185.0), (7620.5, -2183.7)]),
    (MOSS, [(7629.8, -2181.9), (7630.5, -2182.4), (7633.0, -2186.5), (7628.1, -2186.5)]),
    (PLUM, [(7630.5, -2182.4), (7633.0, -2182.6), (7637.6, -2184.9), (7638.6, -2186.8), (7633.2, -2186.6)]),
    (PLUM, [(7621.3, -2186.5), (7628.0, -2186.6), (7625.9, -2192.8), (7623.0, -2192.8)]),
    (GOLD, [(7628.1, -2186.6), (7633.1, -2186.7), (7636.0, -2191.3), (7629.2, -2195.0), (7626.1, -2193.0)]),
    (SEA, [(7634.1, -2186.9), (7638.7, -2187.0), (7638.9, -2189.0), (7636.5, -2189.2), (7635.9, -2190.7)]),
    (ORANGE, [(7634.3, -2192.4), (7636.0, -2191.4), (7637.7, -2195.0), (7635.0, -2197.3), (7633.5, -2197.4), (7629.4, -2195.2)]),
]


def body(S, F, pts, top, look=TAN, roof=ROOF, wall=True):
    """A plain part of the building with its flat roof."""
    r = [F(u, v) for u, v in pts]
    low = min(S.ground(p) for p in r) - 1.5
    if wall:
        walls(S.main, r, low, Z(top), **look)
    deck(S.main, r, Z(top) - 0.35, Z(top), 0.3, roof=roof, wall=look, coping=dict(color=(172, 168, 158), mat=PAINT))
    return r


def armory(S, F):
    """The hall with its clerestory, the drill hall behind it and the later parts on both sides."""
    b, d = S.main, S.fine
    aisle = [(-22.8, 6.9), (-22.8, 11.3), (-13, 11.3), (-13, 9.7), (-11.3, 9.7), (-11.3, 11.3), (-3.1, 11.3), (-3.1, 9.7), (0.1, 9.7), (0.1, 11.3), (8.9, 11.3), (8.9, 9.7), (11.0, 9.7), (11.0, 18.8), (13.6, 20.5), (20.0, 20.5), (28.0, 11.3), (42.6, 11.3), (42.6, 6.9)]
    body(S, F, aisle, 100.4)
    # Clerestory under a flat roof with a red edge.
    nave = [(-24.0, -3.2), (17.4, -3.2), (17.4, -3.9), (42.2, -3.9), (42.2, 6.7), (-24.0, 6.7)]
    r = [F(u, v) for u, v in nave]
    for f in S.faces(r, 0.0):
        f.wall(0, f.L, G - 1.5, Z(100.2), 0.0, **TAN)
        n = max(2, 2 * int(round(f.L / 3.0)))
        f.pane(0, f.L, Z(100.2), Z(101.95), 0.0, mull=(n, 1), bar=0.09, color=(104, 26, 36), mat=PAINT, **LIGHTS)
    e = grow(ccw(r), 0.9)
    prism(b, e, Z(101.95), Z(102.5), bottom=True, **RED)
    lid(b, grow(ccw(r), 0.6), Z(102.52), **ROOF)
    body(S, F, [(-24.4, -3.2), (-24.4, -30.8), (17.6, -30.8), (17.6, -3.2)], 103.15, look=BUFF)
    body(S, F, [(17.6, -3.2), (17.6, -24.9), (25.6, -24.9), (25.6, -3.9), (17.6, -3.9)], 100.3, look=BUFF)
    body(S, F, [(25.6, -3.9), (25.6, -25.2), (42.6, -25.2), (42.6, -3.9)], 100.6, look=BUFF)
    front = body(S, F, [(25.6, -25.2), (25.6, -36.4), (42.4, -36.4), (42.4, -25.2)], 97.1, look=BUFF)
    body(S, F, [(42.6, -9.0), (45.4, -9.0), (45.4, 14.0), (42.6, 14.0)], 97.5, look=TAN)
    body(S, F, [(-60.0, 27.9), (-60.0, 7.9), (-56.5, 7.9), (-56.5, -4.0), (-30.2, -4.0), (-30.2, 19.8), (-38.0, 20.2), (-40.0, 22.5), (-42.0, 25.5), (-44.5, 27.9)], 98.95, look=dict(color=(92, 86, 80), mat=BRICK))
    body(S, F, [(-56.5, -4.0), (-56.5, -8.4), (-24.4, -8.4), (-24.4, -4.0)], 97.85, look=dict(color=(124, 118, 108), mat=CONCRETE))
    body(S, F, [(-50.4, -8.3), (-50.4, -25.2), (-34.1, -25.2), (-34.1, -8.3)], 99.8, look=BUFF)
    body(S, F, [(-51.4, -25.2), (-51.4, -33.5), (-34.0, -33.5), (-34.0, -25.2)], 97.0, look=BUFF)
    body(S, F, [(-34.1, -8.3), (-34.1, -24.0), (-24.4, -24.0), (-24.4, -8.3)], 100.5, look=BUFF)
    body(S, F, [(30.2, -28.0), (37.4, -28.0), (37.4, -25.2), (30.2, -25.2)], 99.1, look=BUFF)
    # Air handlers and skylights where the aerial photograph shows them.
    for u, v, w, l, h, top in ((0.6, -10.2, 4.6, 4.4, 1.85, 102.8), (-8.4, -24.2, 3.2, 3.8, 1.8, 102.8), (31.8, -14.4, 5.0, 5.2, 1.6, 100.2), (21.9, -7.2, 7.4, 4.0, 1.6, 99.9), (22.6, -15.0, 4.6, 2.0, 1.4, 99.9), (20.8, 8.4, 2.6, 3.4, 1.9, 99.95), (-50.0, 17.1, 2.6, 1.8, 1.0, 98.5), (-48.8, 7.7, 3.0, 1.8, 1.0, 98.5), (-34.6, 7.3, 3.0, 1.8, 1.0, 98.5)):
        p = F(u, v)
        b.box((p[0], Z(top) + h / 2, -p[1]), (w, h, l), color=(142, 146, 146), mat=METAL)
    for u in (-12.0, 3.4):
        p = F(u, -17.0)
        b.box((p[0], Z(102.75) + 0.35, -p[1]), (8.6, 0.7, 0.9), color=(120, 124, 124), mat=GLASS)
    # South side, plain: piers on the drill hall, windows and a door in the low front.
    for f in S.faces([F(-24.4, -30.8), F(17.6, -30.8), F(17.6, -29.0), F(-24.4, -29.0)], G):
        if f.L > 20 and f.o[1] < -0.9:
            f.blocks([(s - 0.35, s + 0.35, -1.0, 9.4) for s in f.row(5.2)], 0.25, 0.0, faces="flrt", **BUFF)
            f.wall(0, f.L, 8.6, 9.0, 0.02, color=(168, 162, 148), mat=STONE)
    for f in S.faces(front, G):
        if f.o[1] < -0.9:
            f.win(1.0, f.L - 1.0, 0.0, 3.3, 1, 5, dict(w=2.2, h=1.7, lift=0.9, recess=0.12, mull=(1.1, 0), bar=0.05, frame=(150, 148, 140), glass=(28, 34, 36), use=CIVIC, level=0.010), out=0.02, **BUFF)
    # Entrance walk under a translucent vault, and the green roof beside it.
    a = np.linspace(0, np.pi, 9)
    V = np.array([[[F(21.9 - 2.75 * np.cos(t), v)[0], Z(95.8) + 1.35 * np.sin(t), -F(21.9, v)[1]] for t in a] for v in np.linspace(-37.4, -25.2, 5)])
    skin(b, V, color=(116, 152, 150), mat=PAINT, light=0.0014, prog=WITH_LAMPS)
    skin(b, V - [0, 0.04, 0], turn=True, color=(140, 164, 160), mat=PAINT, light=0.0018, prog=WITH_LAMPS)
    for v in (-37.2, -33.4, -29.5):
        for u in (19.3, 24.5):
            post(b, F(u, v), G - 0.5, Z(95.85), 0.08, 8, color=(150, 154, 154), mat=METAL)
    green = dict(color=(30, 74, 62), mat=CORRUGATED)
    q = lambda u, v, y: (*[F(u, v)[0]], Z(y), -F(u, v)[1])
    quads(b, [[q(10.9, -40.6, 101.1), q(14.7, -40.6, 101.1), q(14.7, -30.4, 101.1), q(10.9, -30.4, 101.1)], [q(14.7, -40.6, 101.1), q(17.7, -40.6, 97.6), q(17.7, -30.4, 97.6), q(14.7, -30.4, 101.1)], [q(7.7, -40.6, 97.6), q(10.9, -40.6, 101.1), q(10.9, -30.4, 101.1), q(7.7, -30.4, 97.6)]], **green)
    for f in S.faces([F(7.9, -40.4), F(17.5, -40.4), F(17.5, -30.4), F(7.9, -30.4)], G):
        if f.o[1] < -0.9:
            f.sheet(shapely.Polygon([(0, -1.0), (f.L, -1.0), (f.L, 4.4), (f.L - 2.9, 7.9), (2.9, 7.9), (0, 4.4)]), 0.0, **BUFF)
            f.pane(2.4, f.L - 2.4, 0.1, 3.4, 0.03, mull=(4, 1), bar=0.08, color=(104, 26, 36), mat=PAINT, **LIGHTS)
        elif abs(f.o[1]) < 0.5:
            f.wall(0, f.L, -1.0, 4.4, 0.0, **BUFF)
    ball(b, F(8.3, -36.0), Z(99.6), 1.5, 14, 9, color=(166, 82, 78), mat=PAINT)


def letters_(S, F):
    """Toy blocks with letters on the north side."""
    for ch, (u0, u1), col in BLOCKS:
        f = S.face(F(u1, 11.3), F(u0, 11.3), G)
        L = f.L
        frame = shapely.box(0.15, -0.6, L - 0.15, 7.25).difference(shapely.box(1.25, 0.85, L - 1.25, 6.35))
        f.sheet(frame, 0.45, 0.0, color=col, mat=PAINT)
        f.sheet(shapely.box(1.25, 0.85, L - 1.25, 6.35), 0.12, color=(150, 126, 78), mat=PAINT)
        g, w = letters(ch, 4.0, "alfa-slab-one", curve=4)
        x0, y0, x1, y1 = g.bounds
        k = min((L - 3.6) / (x1 - x0), 4.3 / (y1 - y0))
        g = shapely.affinity.scale(shapely.affinity.translate(g, -(x0 + x1) / 2, -(y0 + y1) / 2), k, k, origin=(0, 0))
        f.sheet(shapely.affinity.translate(g, L / 2, 3.6), 0.5, 0.12, color=col, mat=PAINT)
        S.main.flat([up(f.plan(0.15, 0.45), G + 7.25), up(f.plan(L - 0.15, 0.45), G + 7.25), up(f.plan(L - 0.15, 0), G + 7.25), up(f.plan(0.15, 0), G + 7.25)], [(0, 1, 2, 3)], color=col, mat=PAINT)


def hall(S, F):
    """The glass hall under a roof shaped like a leaf, eight curved shields in front of its morning side."""
    b, d = S.main, S.fine
    A, B_ = np.array([12.2, 32.9]), np.array([32.6, 11.6])
    M, c = (A + B_) / 2, np.hypot(*(B_ - A))
    t = (B_ - A) / c
    n = np.array([-t[1], t[0]])  # to the north-east
    sag = 7.6
    R = (c * c / 4 + sag * sag) / (2 * sag)
    P = lambda side, r, phi: M + side * n * (r * np.cos(phi) - (R - sag)) + t * r * np.sin(phi)
    # Roof with a red edge and a pale underside.
    top = np.arcsin(c / 2 / R)
    ring = [F(*P(1, R, k)) for k in np.linspace(-top, top, 19)][:-1] + [F(*P(-1, R, k)) for k in np.linspace(top, -top, 19)][:-1]
    ring = ccw(ring)
    prism(b, ring, Z(101.95), Z(102.42), top=False, **RED)
    lid(b, ring, Z(102.42), **ROOF)
    under(b, ring, Z(101.95), color=(170, 162, 140), mat=MATTE, light=0.0011, prog=WITH_LAMPS)
    # Walls: glass between red rails on a grey base, a straight end to the north-west.
    r, half = R - 1.4, 11.4
    w = np.arcsin(half / r)
    k = np.linspace(-w, w, 9)
    face = lambda p, q: S.face(F(*q), F(*p), G)
    sides = [(P(1, r, a), P(1, r, c_)) for a, c_ in zip(k, k[1:])] + [(P(-1, r, c_), P(-1, r, a)) for a, c_ in zip(k, k[1:])] + [(P(-1, r, -w), P(1, r, -w)), (P(1, r, w), P(-1, r, w))]
    for i, (p, q) in enumerate(sides):
        f = face(p, q)
        L = f.L
        f.wall(0, L, -1.2, 0.9, 0.0, color=(112, 118, 126), mat=PAINT)
        for j, (h0, h1) in enumerate(((0.9, 3.95), (3.95, 6.74), (6.74, 8.85))):
            f.pane(0, L, h0, h1, 0.0, mull=(2 if L < 4.5 else 4, 1), bar=0.07, color=(40, 46, 50), mat=PAINT, cell=(i, j), **(LIGHTS | dict(frame=(40, 44, 48), glass=(28, 60, 60), mirror=0.35)))
        f.blocks([(0, L, h - 0.07, h + 0.07) for h in (0.95, 3.95, 6.74)], 0.09, 0.0, faces="ftb", **RED)
        if i < 4:  # the painted meadow along the foot of the glass
            x = np.linspace(0.05, L - 0.05, 9)
            g = shapely.Polygon([(0.05, 1.05), *zip(x, 1.75 + 0.22 * np.sin(x * 1.9 + i)), (L - 0.05, 1.05)])
            f.sheet(g, 0.03, fine=True, color=(74, 116, 44), mat=PAINT)
            rnd = np.random.default_rng(40 + i)
            for s in rnd.uniform(0.4, L - 0.4, 3):
                col = [(170, 60, 50), (190, 150, 40), (60, 90, 160), (170, 90, 130)][rnd.integers(4)]
                f.sheet(shapely.Point(s, 1.62).buffer(0.13, quad_segs=2), 0.05, fine=True, color=col, mat=PAINT)
            if i == 2:
                f.sheet(shapely.box(L / 2 - 0.12, 1.5, L / 2 + 0.12, 2.6), 0.045, fine=True, color=(96, 48, 34), mat=PAINT)
                f.sheet(shapely.unary_union([shapely.Point(L / 2 + a, 2.75 + o).buffer(0.42, quad_segs=3) for a, o in ((-0.5, 0), (0, 0.2), (0.5, 0))]), 0.05, fine=True, color=(78, 126, 40), mat=PAINT)
    # Shields: quarter rounds of metal from the ground to the roof.
    for a in np.linspace(-0.06, w - 0.035, 8):
        root, dirn = P(1, r + 0.12, a), P(1, 1.0, a) - P(1, 0.0, a)
        along = np.array([dirn[1], -dirn[0]])
        along = along if along @ t < 0 else -along
        q = np.linspace(0, np.pi / 2, 7)
        line = [root + dirn * 1.12 * np.sin(x) + along * 1.5 * (1 - np.cos(x)) for x in q]
        for u0, u1, x0, x1 in zip(line, line[1:], q, q[1:]):
            m = dirn * np.sin((x0 + x1) / 2) * 0.6 - along * np.cos((x0 + x1) / 2)
            v3 = lambda p, y: up(F(*p), y)
            nn = np.array([m[0], 0.0, -m[1]])
            facing(b, [v3(u0, G - 0.3), v3(u1, G - 0.3), v3(u1, Z(101.95)), v3(u0, Z(101.95))], nn, **FIN)
            facing(b, [v3(u0, G - 0.3), v3(u1, G - 0.3), v3(u1, Z(101.95)), v3(u0, Z(101.95))], -nn, ao=0.6, **FIN)
        e = F(*line[-1])
        b.beam(up(e, G - 0.3), up(e, Z(101.95)), 0.14, 0.14, up=(1, 0, 0), **EDGE)
        for h in np.arange(1.0, 8.6, 1.08):
            for u0, u1 in zip(line[::2], line[2::2]):
                d.beam(up(F(*(u0 + dirn * 0.02 - along * 0.02)), G + h), up(F(*(u1 + dirn * 0.02 - along * 0.02)), G + h), 0.03, 0.05, caps=False, **EDGE)
    # The bay between the hall and the corner: red window boxes, a steel canopy and a porthole.
    f = S.face(F(42.6, 11.3), F(32.9, 11.3), G)
    red = dict(color=(118, 24, 36), mat=PAINT)
    f.pane(2.2, 6.4, 0.1, 3.5, 0.35, mull=(4, 3), bar=0.16, color=red["color"], mat=PAINT, **LIGHTS)
    f.blocks([(2.0, 2.2, 0, 3.7), (6.4, 6.6, 0, 3.7)], 0.4, 0.0, faces="flr", **red)
    f.blocks([(1.6, 7.0, 3.7, 3.95)], 1.5, 0.0, color=(96, 104, 118), mat=METAL)
    lean = lambda s, h, o: f.at(s, h, 0.35 + (h - 4.0) * 0.22 + o)
    quads(b, [[lean(2.3, 4.0, 0), lean(6.5, 4.0, 0), lean(6.5, 7.9, 0), lean(2.3, 7.9, 0)]], **red)
    for s0, s1 in ((2.55, 3.45), (3.6, 4.4), (4.55, 5.35), (5.5, 6.25)):
        for h0, h1 in ((4.35, 5.35), (5.5, 6.5)):
            quads(b, [[lean(s0, h0, 0.03), lean(s1, h0, 0.03), lean(s1, h1, 0.03), lean(s0, h1, 0.03)]], color=(40, 58, 56), mat=GLASS)
    for s, turn in ((2.3, True), (6.5, False)):
        k_ = [f.at(s, 4.0, 0), lean(s, 4.0, 0), lean(s, 7.9, 0), f.at(s, 7.9, 0)]
        facing(b, k_, -f.right if turn else f.right, **red)
    facing(b, [f.at(2.3, 7.9, 0), f.at(6.5, 7.9, 0), lean(6.5, 7.9, 0), lean(2.3, 7.9, 0)], UP, **red)
    b.beam(f.at(1.8, 3.95, 1.4), f.at(1.2, 6.6, 0.0), 0.1, 0.1, **red)
    f.sheet(shapely.Point(8.4, 2.35).buffer(0.85, quad_segs=6), 0.03, color=(20, 22, 24), mat=GLASS)
    f.sheet(shapely.Point(8.4, 2.35).buffer(0.95, quad_segs=6).difference(shapely.Point(8.4, 2.35).buffer(0.85, quad_segs=6)), 0.08, 0.0, color=(120, 106, 84), mat=PAINT)


def horse(b, coat, mane, saddle, leap):
    """One jumping carousel horse, its nose towards +x."""
    k = dict(color=coat, mat=CARPAINT)
    y = 0.12 * leap
    b.tube([(-0.62, 0.86 + y, 0), (-0.45, 0.92 + y, 0), (0.0, 0.88 + y, 0), (0.38, 0.93 + y, 0), (0.55, 1.02 + y, 0)], [0.10, 0.20, 0.19, 0.21, 0.13], sides=7, **k)
    b.tube([(0.42, 1.0 + y, 0), (0.62, 1.26 + y, 0), (0.70, 1.46 + y, 0)], [0.17, 0.11, 0.09], sides=6, **k)
    b.tube([(0.66, 1.50 + y, 0), (0.86, 1.38 + y, 0), (0.98, 1.26 + y, 0)], [0.10, 0.085, 0.05], sides=6, **k)
    m = dict(color=mane, mat=MATTE)
    b.tube([(0.62, 1.60 + y, 0), (0.50, 1.36 + y, 0.03), (0.34, 1.10 + y, 0.05)], [0.05, 0.07, 0.04], sides=4, **m)
    b.tube([(-0.62, 0.98 + y, 0), (-0.82, 0.92 + y, 0), (-0.92, 0.62 + y, 0)], [0.05, 0.08, 0.03], sides=4, **m)
    for z, front, back in ((0.12, (0.72, 0.60, 0.62, 0.44), (-0.74, 0.52, -0.92, 0.36)), (-0.12, (0.80, 0.72, 0.84, 0.50), (-0.62, 0.50, -0.80, 0.26))):
        b.tube([(0.42, 0.88 + y, z), (front[0], front[1] + y, z), (front[2], front[3] + y, z)], [0.085, 0.045, 0.04], sides=5, **k)
        b.tube([(-0.48, 0.86 + y, z), (back[0], back[1] + y, z), (back[2], back[3] + y, z)], [0.11, 0.05, 0.04], sides=5, **k)
    b.tube([(-0.20, 1.06 + y, 0), (0.0, 1.03 + y, 0), (0.18, 1.08 + y, 0)], [0.13, 0.16, 0.12], sides=6, color=saddle, mat=PAINT)
    b.tube([(0.44, 0.80 + y, 0), (0.50, 1.18 + y, 0)], [0.225, 0.155], sides=6, color=saddle, mat=PAINT)


def carousel(S, c):
    """Pavilion with a faceted roof in two steps; inside, the machine that Dentzel built in Philadelphia in 1909."""
    b, d, k = S.main, S.fine, S.close
    N = 16
    lower, upper = (16.0, 97.5), (11.4, 98.7)
    turned(b, c, [(15.9, Z(97.2)), (16.0, Z(97.55)), (upper[0], Z(upper[1]))], N, soft=False, **SLATE)
    turned(b, c, [(15.9, Z(97.2)), (11.0, Z(97.25)), (0.0, Z(97.3))], N, soft=False, inside=True, color=(120, 108, 90), mat=WOOD, light=0.0019, prog=WITH_LAMPS)
    part = b.glazing(bay=2.2, storey=2.7, w=2.0, h=2.2, lift=0.25, recess=0.05, mull=(1.0, 0), bar=0.06, frame=(66, 66, 64), glass=(30, 38, 40), use=CIVIC, level=0.014, blinds=0.0)
    turned(b, c, [(11.3, Z(98.6)), (11.3, Z(101.3))], N, soft=False, part=part, cols=32, rows=1, color=(84, 82, 78), mat=PAINT)
    turned(b, c, [(12.2, Z(101.2)), (12.2, Z(101.5)), (2.4, Z(104.1)), (0.0, Z(104.35))], N, soft=False, **SLATE)
    turned(b, c, [(12.2, Z(101.2)), (11.2, Z(101.2))], N, soft=False, inside=True, ao=0.6, **SLATE)
    ground = [arc(c, 15.2, 0, 360, N)[i] for i in range(N)]
    lid(b, arc(c, 17.0, 0, 360, 32)[:-1], G + 0.12, color=(142, 138, 130), mat=CONCRETE)
    turned(b, c, [(17.0, G - 0.6), (17.0, G + 0.12)], 32, soft=False, color=(142, 138, 130), mat=CONCRETE)
    frame = dict(color=(70, 70, 68), mat=PAINT)
    for i in range(N):
        p, q = ground[i], ground[(i + 1) % N]
        b.beam(up(p, G), up(p, Z(97.3)), 0.3, 0.3, up=(1, 0, 0), **frame)
        f = S.face(p, q, G)
        f.blocks([(0.15, f.L - 0.15, 0.12, 0.55)], 0.1, -0.1, faces="ft", color=(104, 98, 90), mat=BRICK)
        S.face(q, p, G).wall(0.15, f.L - 0.15, 0.12, 0.55, 0.1, color=(104, 98, 90), mat=BRICK)
        f.blocks([(0, f.L, 3.0, 3.14)], 0.05, -0.05, **frame)
        f.blocks([(s - 0.035, s + 0.035, 0.55, 4.2) for s in (f.L / 3, 2 * f.L / 3)], 0.04, -0.04, faces="flr", fine=True, **frame)
    # The machine.
    y = G + 0.12
    turned(b, c, [(7.7, y), (7.7, y + 0.32), (0.0, y + 0.32)], 32, soft=False, color=(112, 74, 40), mat=WOOD, light=0.0016, prog=WITH_LAMPS)
    turned(b, c, [(2.3, y + 0.32), (2.3, y + 3.4)], 12, soft=False, color=(136, 92, 52), mat=PAINT, light=0.0028, prog=WITH_LAMPS)
    turned(b, c, [(8.2, y + 3.55), (2.3, y + 3.4)], 18, soft=False, inside=True, color=(170, 150, 110), mat=PAINT, light=0.0036, prog=WITH_LAMPS)
    turned(b, c, [(8.35, y + 4.5), (0.4, y + 5.3)], 18, soft=False, color=(120, 40, 44), mat=PAINT)
    gold = dict(color=(150, 104, 40), mat=PAINT)
    cols = [(150, 34, 40), (190, 170, 128), (36, 104, 110), (190, 170, 128)]
    for i in range(18):
        a0, a1 = 360 * i / 18, 360 * (i + 1) / 18
        p, q = arc(c, 8.35, a0, a1, 1)
        f = S.face(p, q, y)
        x = np.linspace(0, f.L, 9)
        g = shapely.Polygon([*zip(x, 3.62 - 0.22 * np.sin(np.pi * x / f.L)), (f.L, 4.5), (f.L / 2, 4.86), (0, 4.5)])
        f.sheet(g, 0.0, color=cols[i % 4], mat=PAINT, light=0.0034, prog=WITH_LAMPS)
        f.sheet(shapely.Point(f.L / 2, 4.05).buffer(0.34, quad_segs=3), 0.03, fine=True, light=0.05, prog=WITH_LAMPS, **gold)
        for s in np.linspace(0.25, f.L - 0.25, 6):
            h = 3.66 - 0.22 * np.sin(np.pi * s / f.L)
            f.blocks([(s - 0.05, s + 0.05, h, h + 0.1)], 0.09, 0.02, faces="ftb", fine=True, color=(255, 214, 150), mat=LAMP, light=5.0, prog=WITH_LAMPS)
        e = np.array(arc(c, 1.0, a0, a1, 1)[0]) - c
        d.beam(up(np.array(c) + e * 2.3, y + 3.42), up(np.array(c) + e * 8.2, y + 3.5), 0.12, 0.14, color=(150, 84, 34), mat=PAINT, light=0.0034, prog=WITH_LAMPS)
        for r in np.linspace(3.0, 7.8, 7):
            m = np.array(c) + e * r
            d.box((m[0], y + 3.38, -m[1]), (0.09, 0.09, 0.09), color=(255, 214, 150), mat=LAMP, light=5.0, prog=WITH_LAMPS, skip="t")
    coats = [(190, 186, 176), (120, 122, 126), (92, 48, 26), (60, 32, 22), (150, 104, 56), (30, 28, 28)]
    manes = [(150, 146, 136), (60, 60, 62), (24, 18, 16), (26, 20, 18), (190, 176, 140), (20, 18, 18)]
    saddles = [(150, 30, 40), (28, 78, 140), (36, 112, 92), (170, 120, 30), (110, 40, 110), (160, 60, 30)]
    stamps = [Stamp(horse, coats[i], manes[i], saddles[i], (i * 5 % 6) / 3.0 - 0.8) for i in range(6)]
    for row, r in enumerate((6.75, 5.35, 3.95)):
        a = (np.arange(16) + row / 3) * np.pi / 8
        at = np.stack([c[0] + r * np.cos(a), np.full(16, y + 0.42), -(c[1] + r * np.sin(a))], 1)
        ahead, out = np.stack([-np.sin(a), 0 * a, -np.cos(a)], 1), np.stack([np.cos(a), 0 * a, -np.sin(a)], 1)
        for i in range(6):
            m = (np.arange(16) * 5 + row * 2) % 6 == i
            stamps[i].put(k, at[m], ahead[m], out[m], scale=1.0 - 0.08 * row)
        for p in at:
            k.beam(p + [0, -0.1, 0], p + [0, 3.0, 0], 0.035, 0.035, caps=False, color=(190, 146, 62), mat=METAL)


def yard(S):
    """The painted play area, a blue sail beside it."""
    for col, pts in YARD:
        r = S.local(pts)
        carpet(S.main, ccw(r), S.origin, 0.22, 3.0, color=col, mat=PAINT)
    F = S.frame(7585, -2210, 0.0)
    P = lambda u, v, y: up(F(u, v), Z(y))
    c = [P(50.4, -16.6, 97.4), P(64.6, -17.0, 96.6), P(64.0, -25.2, 97.5), P(51.0, -25.0, 96.5)]
    n = 6
    x = np.linspace(0, 1, n + 1)
    g = np.array([[(1 - s) * (1 - t) * np.array(c[0]) + s * (1 - t) * np.array(c[1]) + s * t * np.array(c[2]) + (1 - s) * t * np.array(c[3]) - UP * 0.5 * np.sin(np.pi * s) * np.sin(np.pi * t) for s in x] for t in x])
    skin(S.main, g, color=(62, 104, 158), mat=MATTE)
    skin(S.main, g - [0, 0.02, 0], turn=True, ao=0.7, color=(62, 104, 158), mat=MATTE)
    for q, (u, v) in zip(c, ((50.4, -16.6), (64.6, -17.0), (64.0, -25.2), (51.0, -25.0))):
        b0 = up(F(u, v), S.ground(F(u, v)) - 0.4)
        S.main.beam(b0, tuple(np.array(q) + [0, 0.2, 0]), 0.16, 0.16, up=(1, 0, 0), color=(150, 154, 156), mat=METAL)


def build(S):
    F = S.frame(7585.0, -2210.0, -1.1)
    S.on(G)
    armory(S, F)
    letters_(S, F)
    hall(S, F)
    c = tuple(S.frame(7585.0, -2210.0)(-29.0, 35.5))
    carousel(S, c)
    yard(S)
    S.place("childrens-museum", "Children's Museum of Memphis", "In a National Guard armory of the early 1940s since 16 June 1990; the hall with the leaf-shaped roof and the glass front came with the extension of 2002.",
            [F(u, v) for u, v in ((-24.8, -31), (7.5, -31), (7.5, -40.6), (18.1, -40.6), (18.1, -36.6), (42.8, -36.6), (42.8, -9.2), (45.6, -9.2), (45.6, 14.2), (33.5, 12.4), (30, 25), (12.6, 33.6), (10.8, 11.6), (-24.8, 11.6))], G, Z(103))
    S.place("grand-carousel", "Memphis Grand Carousel", "Forty-eight wooden horses carved by the Dentzel company in 1909. They ran at the Fairgrounds until Libertyland closed and turn again here since December 2017.",
            arc(c, 16.0, 0, 360, 16)[:-1], G, Z(104.3))
    S.clear([F(u, v) for u, v in ((-60.4, 28.3), (-60.4, -8.8), (-52, -34), (44, -42), (46, 14.4), (34, 32), (-20, 30))], 0)
