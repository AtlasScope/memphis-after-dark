"""Crosstown Concourse, the Sears store and mail order plant of 1927 with its tower, and what was built round it for 2017.

Plan, roof steps and heights from the points of the lidar of 2017; the rhythm of the windows (a grid of twenty feet) was
measured in photographs fitted to that lidar. Theatre and pool hall are younger than the lidar: their heights come from
the shadows in the aerial photograph of 2025.
"""
from .kit import *  # noqa: F403

Y = 19.9  # the street in front of the south side
G = 6.096  # the grid: twenty feet
TAN = dict(color=(142, 128, 109), mat=BRICK)
DEEP = dict(color=(130, 116, 98), mat=BRICK)  # spandrels, always a little in the shade
TRIM = dict(color=(170, 160, 142), mat=STONE, grain=1.6)
ROOF = dict(color=(178, 179, 176), mat=MATTE)
BLACK = dict(color=(30, 32, 34), mat=METAL)
STEEL = dict(bar=0.033, frame=(42, 47, 52), glass=(27, 34, 40), mirror=0.06, blinds=0.25)
FRONT = dict(bar=0.07, frame=(26, 28, 30), glass=(28, 30, 32), shop=True, use=SHOP, level=0.009, cool=0.15)
FLOOR = (34.45 - 11.0) / 7  # floors three to nine
R = 0.38  # how far windows and spandrels lie behind the piers
# Plan of the old plant in metres along and across it: south wall, wall of the set back floors, east and north wall of the store.
SOUTH, BACK, EAST, NORTH = 6.05, 8.45, 195.75, 104.9
STREET, PODIUM = (0.55, 110.45), 201.35  # its two high floors reach out to these lines


def sash(w, h, use=OFFICE, **more):
    return STEEL | dict(w=w, h=h, mull=(w / max(1, round(w / 0.53)), h / max(1, round(h / 0.52))), recess=0.14, use=use) | more


def bays(f, C, W, h0, h1, rows, high, lift, top, s0=0.0, s1=None, low=None, glow=(), upper=FLATS, lower=OFFICE, split=4, seed=1, piers=True):
    """Windows and spandrels sunk between brick piers. C, W: middle and width of every strip; top: height of the parapet.

    low: foot of the piers, when they start under the first row. glow: numbers of strips with the lit hall behind them."""
    s1 = f.L if s1 is None else s1
    FL = (h1 - h0) / rows
    for i, (c, w) in enumerate(zip(C, W)):
        for r0, r1, use in ((0, min(split, rows), lower), (min(split, rows), rows, upper)):
            if r1 > r0:
                look = dict(shop=True, level=0.012, cool=0.1, blinds=0.0) if i in glow else {}
                f.win(c - w / 2, c + w / 2, h0 + r0 * FL, h0 + r1 * FL, r1 - r0, 1, sash(w - 0.02, high, use, lift=lift, **look), out=-R, cell=(i + 31 * seed, r0), **DEEP)
    if piers:
        pillars(f, C, W, h0 if low is None else low, h1, s0, s1)
        f.blocks([(s0, s1, h1, top)], 0.0, -R, faces="fb", **TAN)
    f.blocks([(c - w / 2 - 0.02, c + w / 2 + 0.02, h0 + (r + 0.5) * FL + lift - high / 2 - 0.2, h0 + (r + 0.5) * FL + lift - high / 2) for c, w in zip(C, W) for r in range(rows)], -R + 0.1, -R, faces="ft", fine=True, **TRIM)


def pillars(f, C, W, h0, h1, s0, s1):
    """Brick between the strips of windows."""
    e = [s0] + [x for c, w in zip(C, W) for x in (c - w / 2, c + w / 2)] + [s1]
    k = [(a, c, h0, h1) for a, c in zip(e[::2], e[1::2]) if c - a > 0.05]
    f.blocks(k, 0.0, faces="f", **TAN)
    P = []
    for c, w in zip(C, W):
        for s, turn in ((c - w / 2, 1), (c + w / 2, -1)):
            q = [f.at(s, h0, 0.0), f.at(s, h0, -R), f.at(s, h1, -R), f.at(s, h1, 0.0)]
            P.append(q if turn > 0 else q[::-1])
    quads(f.b, P, ao=0.7, **TAN)


def caps(f, C, W, top, s0=0.0, s1=None):
    """Stone coping and, over every pier, a raised block with a slot."""
    s1 = f.L if s1 is None else s1
    f.run([(0, 0), (0.07, 0.02), (0.07, 0.2), (0, 0.22)], top - 0.02, s0, s1, **TRIM)
    m = [(a + w / 2 + b - v / 2) / 2 for (a, w), (b, v) in zip(zip(C, W), zip(C[1:], W[1:]))]
    f.blocks([(s - 0.62, s + 0.62, top - 0.1, top + 0.42) for s in m], 0.1, -0.35, faces="flrt", fine=True, **TAN)
    f.blocks([(s - 0.66, s + 0.66, top + 0.42, top + 0.52) for s in m], 0.14, -0.4, faces="flrtb", fine=True, **TRIM)
    f.blocks([(s - 0.12, s + 0.12, top - 1.5, top - 0.35) for s in m], 0.03, 0.0, faces="flrtb", fine=True, **(TRIM | dict(ao=0.8)))


def west_block(S, F):
    """The long house: ten floors on the grid, the last one set back over its eastern half."""
    b, d = S.main, S.fine
    C = [3.05 + 0.5] + [G * (k + 0.5) for k in range(1, 25)]
    W = [2.9] + [4.2] * 5 + [1.3] + [4.2] * 6 + [2.9] + [4.2] * 9 + [2.65, 3.9]
    f = S.face(F(0, SOUTH), F(25 * G, SOUTH), Y)
    n = 14
    X = n * G
    bays(f, C[:n], W[:n], 11.0, 34.45, 7, 2.1, 0.42, 34.5, 0, X, low=5.6, seed=1)
    w = sash
    for i, (c, v) in enumerate(zip(C, W)):  # the high second floor, and the tenth over the western half
        f.win(c - v / 2, c + v / 2, 5.6, 11.0, 1, 1, w(v - 0.02, 3.6 if i not in (12, 13) else 1.5, OFFICE, lift=0.1 if i not in (12, 13) else 1.0, **(dict(shop=True, level=0.012, cool=0.1) if i >= 20 else {})), out=-R, cell=(i, 40), **DEEP)
        if i < n:
            f.win(c - v / 2, c + v / 2, 34.45, 38.7, 1, 1, w(v - 0.02, 2.9, FLATS, lift=0.2), out=-R, cell=(i, 41), **DEEP)
    pillars(f, C[:n], W[:n], 34.45, 38.7, 0, X)
    f.blocks([(0, X, 38.7, 39.5)], 0.0, -R, faces="fb", **TAN)
    caps(f, C[:n], W[:n], 39.5, 0, X)
    bays(f, C[n:], W[n:], 11.0, 34.45, 7, 2.1, 0.42, 35.5, X, 25 * G, low=5.6, glow=range(6, 11), seed=2)
    caps(f, C[n:], W[n:], 35.5, X, 25 * G)
    f.blocks([(c - v / 2 - 0.02, c + v / 2 + 0.02, 6.4, 6.6) for c, v in zip(C, W)], -R + 0.1, -R, faces="ft", fine=True, **TRIM)
    f.run([(0, 0), (0.06, 0.0), (0.06, 0.3), (0, 0.34)], 5.3, **TRIM)
    g = S.face(F(X, BACK), F(25 * G, BACK), Y)
    c = [x - X for x in C[n:]]
    bays(g, c, W[n:], 34.45, 38.4, 1, 2.3, 0.1, 39.55, seed=5, split=0, glow=range(6, 11))
    g.blocks([(5 * G, g.L, 39.5, 40.8)], 0.0, -0.4, faces="flt", **TAN)
    caps(g, c, W[n:], 39.55, 0, 5 * G)
    g.run([(0, 0), (0.07, 0.02), (0.07, 0.2), (0, 0.22)], 40.78, 5 * G, None, **TRIM)
    S.face(F(X, SOUTH), F(X, BACK), Y).wall(0, BACK - SOUTH, 34.0, 39.5, **TAN)
    lid(b, [F(X, SOUTH), F(25 * G, SOUTH), F(25 * G, BACK), F(X, BACK)], Y + 34.45, **ROOF)
    # The north side repeats the grid between its stair towers.
    N = [G * (k + 0.5) for k in range(25)]
    V = [4.2] * 25
    V[0] = 1.4
    V[15] = V[19] = V[7] = V[24] = 1.4
    use = [k for k in range(25) if k not in (6, 8)]
    e = S.face(F(25 * G, 50), F(0, 50), Y)
    c, v = [25 * G - N[k] for k in use][::-1], [V[k] for k in use][::-1]
    bays(e, c, v, 11.0, 34.45, 7, 2.1, 0.42, 34.5, low=5.6, seed=3)
    for i, (x, w_) in enumerate(zip(c, v)):
        e.win(x - w_ / 2, x + w_ / 2, 5.6, 11.0, 1, 1, w(w_ - 0.02, 3.6, OFFICE, lift=0.1), out=-R, cell=(i, 42), **DEEP)
        e.win(x - w_ / 2, x + w_ / 2, 34.45, 38.7, 1, 1, w(w_ - 0.02, 2.9, FLATS, lift=0.2), out=-R, cell=(i, 43), **DEEP)
    pillars(e, c, v, 34.45, 38.7, 0, e.L)
    e.blocks([(0, e.L, 38.7, 39.5)], 0.0, -R, faces="fb", **TAN)
    caps(e, c, v, 39.5)
    # West end over the low wing.
    q = S.face(F(0, 50), F(0, SOUTH), Y)
    c = [q.L / 2 + G * (k - 3) for k in range(7)]
    bays(q, c, [4.2] * 7, 11.0, 34.45, 7, 2.1, 0.42, 34.5, seed=4)
    for i, x in enumerate(c):
        q.win(x - 2.1, x + 2.1, 34.45, 38.7, 1, 1, w(4.18, 2.9, FLATS, lift=0.2), out=-R, cell=(i, 44), **DEEP)
    pillars(q, c, [4.2] * 7, 34.45, 38.7, 0, q.L)
    q.blocks([(0, q.L, 38.7, 39.5)], 0.0, -R, faces="fb", **TAN)
    caps(q, c, [4.2] * 7, 39.5)
    roof = [F(0, SOUTH), F(X, SOUTH), F(X, BACK), F(25 * G, BACK), F(25 * G, 50), F(0, 50)]
    deck(b, roof, Y + 38.2, Y + 39.5, 0.4, ROOF, TAN, TRIM)
    for u0, v0, u1, v1, h in ((0, 43, 8, 50, 40.9), (36, 40.5, 56, 50, 44.2), (89, 43, 99, 50, 42.6), (115, 41, 123, 50, 46.3), (73.3, SOUTH, 80.4, 11.0, 41.2)):
        r = F.rect(u0, v0, u1, v1)
        for t in S.faces(r, Y):
            t.wall(0, t.L, 38.2, h, 0.02, **TAN)
            t.run([(0, 0), (0.07, 0.02), (0.07, 0.2), (0, 0.22)], h, 0.02, None, **TRIM)
        lid(b, r, Y + h + 0.1, **ROOF)
    ground_south(S, F)


def ground_south(S, F):
    """Shops behind the old loading platform, its long steel roof on rods, and the black canopy over the main door."""
    b, d = S.main, S.fine
    f = S.face(F(-118.3, SOUTH), F(0, SOUTH), Y)
    g = S.face(F(0, SOUTH), F(25 * G, SOUTH), Y)
    lit = dict(color=(255, 214, 150), mat=LAMP, light=2.4, prog=WITH_LAMPS)
    for q, u0, n, first in ((f, -118.3, 19, -19), (g, 0.0, 21, 0)):
        q.wall(0, q.L, -3.0, 5.6, -0.5, **DEEP)
        c = [G * (first + k + 0.5) - u0 for k in range(n)]
        for i, x in enumerate(c):
            shop = i % 5 != 3
            q.pane(x - 2.35, x + 2.35, 0.9, 3.55, -0.46, (4, 1), cell=(i, 1), **(FRONT | dict(level=0.0105 if shop else 0.004)))
            q.pane(x - 2.35, x + 2.35, 4.35, 5.25, -0.46, (6, 1), cell=(i, 2), **(FRONT | dict(level=0.007, bar=0.05)))
        q.blocks([(x - G / 2 - 0.45, x - G / 2 + 0.45, -3.0, 5.6) for x in c[1:]], 0.0, -0.5, faces="flr", **TAN)
        q.blocks([(max(x - G / 2, 0), min(x + G / 2, q.L), -3.0, 0.85) for x in c], 0.35, -0.5, faces="ft", color=(120, 114, 104), mat=CONCRETE)
    # Long roof over the platform, hung on rods from the wall.
    v = SOUTH
    for a, z, y0 in ((-112.2, 0.0, 4.3), (0.0, 127.6, 3.85)):
        p = [F(a, 0.2), F(z, 0.2), F(z, v), F(a, v)]
        lid(b, p, Y + y0, color=(96, 98, 98), mat=METAL)
        under(b, p, Y + y0 - 0.22, color=(66, 62, 56), mat=METAL, light=0.0012, prog=WITH_LAMPS)
        S.face(F(a, 0.2), F(z, 0.2), Y).blocks([(0, z - a, y0 - 0.42, y0 + 0.06)], 0.04, 0.0, faces="flrb", **BLACK)
        for u in np.arange(np.ceil(a / G) * G, z + 0.1, G):
            d.beam(up(F(u, 0.45), Y + y0), up(F(u, v), Y + y0 + 3.4), 0.05, 0.05, **BLACK)
            d.beam(up(F(u, 0.3), Y + y0 - 0.3), up(F(u, v), Y + y0 - 0.3), 0.1, 0.24, **BLACK)
            d.box(up(F(u + G / 2, 2.6), Y + y0 - 0.32), (1.2, 0.08, 0.14), yaw=F.heading, **lit)
    # Second floor of the low wing.
    c = [118.3 - G * (k + 0.5) for k in range(19)][::-1]
    for i, x in enumerate(c):
        f.win(x - 2.1, x + 2.1, 5.6, 10.6, 1, 1, sash(4.18, 3.4, OFFICE, lift=0.35), out=-R, cell=(i, 45), **DEEP)
    pillars(f, c, [4.2] * 19, 5.6, 10.6, 0, f.L)
    f.blocks([(0, f.L, 10.6, 11.4)], 0.0, -R, faces="fb", **TAN)
    caps(f, c, [4.2] * 19, 11.4)
    ring = [F(-118.3, SOUTH), F(0, SOUTH), F(0, 50), F(-42.5, 50), F(-118.3, 24.8)]
    for i, q in enumerate(S.faces(ring, Y)):
        if abs(np.dot(q.o, F.v) + 1) < 0.01 or abs(np.dot(q.o, F.u) - 1) < 0.01:
            continue
        q.wall(0, q.L, -4.5, 5.6, **TAN)
        n = max(1, int(q.L / G))
        c = [q.L * (k + 0.5) / n for k in range(n)]
        for k, x in enumerate(c):
            q.win(x - 2.1, x + 2.1, 5.6, 10.6, 1, 1, sash(4.18, 3.4, OFFICE, lift=0.35), out=-R, cell=(k + 9 * i, 46), **DEEP)
        pillars(q, c, [4.2] * n, 5.6, 10.6, 0, q.L)
        q.blocks([(0, q.L, 10.6, 11.4)], 0.0, -R, faces="fb", **TAN)
        q.run([(0, 0), (0.07, 0.02), (0.07, 0.2), (0, 0.22)], 11.38, **TRIM)
    deck(b, ring, Y + 11.05, Y + 11.5, 0.4, ROOF, TAN, TRIM)
    skylight(S, F, -84.0, 20.0, -79.0, 29.0, 11.0, 0.8, False)
    # Main entrance.
    a, z = 127.6, 147.6
    g.wall(a, z, 0.0, 5.3, 0.0, **BLACK)
    for s0, s1 in ((a + 0.7, a + 5.6), (a + 6.3, a + 12.2), (a + 12.9, a + 15.6), (a + 16.3, z - 0.7)):
        g.pane(s0, s1, 0.05, 3.0, 0.03, (max(2, round((s1 - s0) / 1.15)), 1), **(FRONT | dict(level=0.014, cool=0.1)))
    g.blocks([(a + 6.1, a + 6.45, 0, 3.4), (a + 12.4, a + 12.75, 0, 3.4)], 0.3, 0.0, faces="flr", color=(150, 144, 132), mat=CONCRETE)
    k = shapely.Polygon([(0.0, 4.75), (0.0, 5.7), (6.2, 6.28), (6.2, 5.95)])  # it rises toward the street
    s0, s1 = 128.25, 147.75
    for s, turn in ((s0, True), (s1, False)):
        put = lambda q, s=s: g.at(np.full(len(q), s), q[:, 1], q[:, 0])
        flatten(b, k, put, g.right * (-1 if turn else 1), turn=not turn, **BLACK)
    P = lambda s, o, h: g.at(s, h, o)
    dark = BLACK | dict(light=0.0007, prog=WITH_LAMPS)
    quads(b, [[P(s0, 6.2, 5.95), P(s1, 6.2, 5.95), P(s1, 6.2, 6.28), P(s0, 6.2, 6.28)], [P(s0, 6.2, 6.28), P(s1, 6.2, 6.28), P(s1, 0, 5.7), P(s0, 0, 5.7)]], **BLACK)
    quads(b, [[P(s0, 0, 4.75), P(s1, 0, 4.75), P(s1, 6.2, 5.95), P(s0, 6.2, 5.95)]], ao=0.6, **dark)
    for s in np.linspace(s0 + 1.2, s1 - 1.2, 5):
        d.beam(P(s, 5.5, 6.22), P(s, -0.1, 9.3), 0.06, 0.06, **BLACK)
    oval = shapely.affinity.scale(shapely.Point(0, 0).buffer(1.0, quad_segs=8), 2.1, 0.62)
    m = a + 6.6
    e = lambda q: np.array([P(m + x, 3.4 + 1.6 * y, 4.72 + (3.4 + 1.6 * y) * 1.2 / 6.2) for x, y in q])
    flatten(d, oval.difference(shapely.affinity.scale(oval, 0.72, 0.62)), e, -UP, turn=True, color=(206, 206, 202), mat=METAL, light=0.03, prog=WITH_LAMPS)
    flatten(d, shapely.affinity.scale(oval, 0.3, 0.26).union(shapely.box(0.2, -0.07, 1.5, 0.07)), e, -UP, turn=True, color=(206, 206, 202), mat=METAL, light=0.03, prog=WITH_LAMPS)
    g.text("CROSSTOWN CONCOURSE", z - 5.8, 3.75, 0.62, 0.16, "montserrat", weight=700, wide=10.4, depth=0.12, spacing=0.05, curve=3, color=(236, 236, 230), mat=PAINT, light=0.5, prog=WITH_LAMPS)
    for s in np.linspace(a + 1.5, z - 1.5, 9):
        d.box(P(s, 2.2, 5.15), (0.26, 0.05, 0.26), yaw=F.heading, **lit)


def skylight(S, F, u0, v0, u1, v1, base, rise, along=True):
    """Glass house on the roof over a hall; the light from below shows at night."""
    T = F if along else S.frame(*(np.array(F(u1, v0)) + S.origin), np.degrees(np.arctan2(F.u[1], F.u[0])) + 90)
    a, c, e, g = (u0, u1, v0, v1) if along else (0.0, v1 - v0, 0.0, u1 - u0)
    glass = dict(color=(112, 100, 82), mat=GLASS, light=0.001, prog=WITH_LAMPS)
    walls(S.main, T.rect(a, e, c, g), Y + base, Y + base + 1.0, color=(150, 152, 150), mat=METAL)
    pitched(S.main, T, a, c, e, g, Y + base + 1.0, Y + base + 1.0 + rise, ends=0.0, eaves=0.0, thick=0.05, roof=glass, trim=dict(color=(60, 66, 70), mat=METAL), gable=(glass, glass))
    n = max(2, int((c - a) / 1.6))
    m = (e + g) / 2
    for k in range(n + 1):
        u = a + (c - a) * k / n
        for v in (e, g):
            S.fine.beam(up(T(u, v), Y + base + 1.07), up(T(u, m), Y + base + 1.07 + rise), 0.07, 0.07, color=(60, 66, 70), mat=METAL)


def east_block(S, F):
    """The store: two high floors out to the street, seven above and one set back, a stair tower at either end."""
    b, d = S.main, S.fine
    U0, U1 = 25 * G, EAST
    near = [5.18, 8.63]  # the two slim strips at every corner
    grid = [G * (j + 1.5) for j in range(4)]
    # Fronts of floors three to nine: grid bays, then the corner with two narrow strips.
    south = S.face(F(U0, SOUTH), F(U1, SOUTH), Y)
    k = south.L
    sets = [(south, grid + [k - s for s in near[::-1]], [4.2] * 4 + [1.42] * 2, 6.95, k)]
    e0 = S.face(F(U1, SOUTH), F(U1, 42.75), Y)
    sets.append((e0, near + [e0.L - 3.05 - G * j for j in (3, 2, 1, 0)], [1.42] * 2 + [4.2] * 4, 0, None))
    e1 = S.face(F(U1, 68.4), F(U1, NORTH), Y)
    sets.append((e1, [3.05 + G * j for j in range(4)] + [e1.L - s for s in near[::-1]], [4.2] * 4 + [1.42] * 2, 0, None))
    n0 = S.face(F(U1, NORTH), F(U0, NORTH), Y)
    sets.append((n0, near + [k - s for s in grid[::-1]], [1.42] * 2 + [4.2] * 4, 0, k - 6.95))
    for i, (f, C, W, s0, s1) in enumerate(sets):
        bays(f, C, W, 11.0, 34.45, 7, 2.1, 0.42, 35.5, s0, s1, seed=6 + i)
        caps(f, C, W, 35.5, s0, s1)
    w0 = S.face(F(U0, 92.0), F(U0, 63.0), Y)
    C = [w0.L * (j + 0.5) / 5 for j in range(5)]
    bays(w0, C, [4.2] * 5, 5.6, 34.45, 8, 2.1, 0.42, 34.5, low=5.6, seed=11)
    w0.wall(0, w0.L, -3, 5.6, **TAN)
    w0.win(0, w0.L, 34.5, 38.4, 1, 5, sash(4.2, 2.4, FLATS), **TAN)
    w0.wall(0, w0.L, 38.4, 40.8, **TAN)
    S.face(F(U0, 63), F(U0, 50), Y).wall(0, 13.0, -3, 40.8, **TAN)
    # Tenth floor behind its terrace.
    top = [F(159.3, BACK), F(193.7, BACK), F(193.7, 102.85), F(159.3, 102.85)]
    T = S.faces(top, Y)
    for f in T[:3]:
        n = int(f.L / G)
        C = [f.L / 2 + G * (j - (n - 1) / 2) for j in range(n)]
        bays(f, C, [4.2] * n, 34.45, 38.4, 1, 2.3, 0.1, 41.2, seed=15, split=0)
        f.run([(0, 0), (0.07, 0.02), (0.07, 0.2), (0, 0.22)], 41.18, **TRIM)
    lid(b, [F(U0, SOUTH), F(U1, SOUTH), F(U1, NORTH), F(U0, NORTH)], Y + 34.45, [top], **ROOF)
    deck(b, [F(U0, BACK), F(193.7, BACK), F(193.7, 102.85), F(U0, 102.85)], Y + 40.5, Y + 41.3, 0.4, ROOF, TAN, TRIM)
    for (u0, v0, u1, v1, h) in ((152.7, 6.15, 159.0, 11.4, 42.2), (U0, 11.1, 161.7, 19.95, 46.9), (U0, 54.85, 161.6, 62.55, 53.7), (U0, 91.3, 161.6, 100.1, 46.9), (152.7, 99.8, 159.0, 104.8, 42.2)):
        r = grow(ccw(F.rect(u0, v0, u1, v1)), 0.35 if h < 45 else 0.02)
        for f in S.faces(r, Y):
            f.wall(0, f.L, 5.0 if h < 45 or h > 50 else 34.0, h, **TAN)
            f.run([(0, 0), (0.07, 0.02), (0.07, 0.2), (0, 0.22)], h, **TRIM)
        lid(b, r, Y + h + 0.1, **ROOF)
    # One slim window on every landing of the southern stairs.
    f = S.face(F(152.35, 5.8), F(159.35, 5.8), Y)
    f.win(2.75, 4.15, 11.0, 38.0, 8, 1, sash(1.3, 1.9, OFFICE, lift=0.4, level=0.012), out=0.02, **DEEP)
    f = S.face(F(159.35, 105.15), F(152.35, 105.15), Y)
    f.blocks([(2.8, 4.35, 11.0, 40.3)], 0.08, 0.0, faces="flrt", fine=True, **TAN)
    for j in range(6):
        skylight(S, F, 163.8, 25.4 + 6.15 * j, 175.0, 29.9 + 6.15 * j, 40.4, 1.7)
    for u, v, w, l, h in ((182.0, 28.0, 9.0, 1.4, 1.0), (182.0, 34.0, 9.0, 1.4, 1.0), (170.0, 82.0, 2.4, 2.4, 1.6), (180.0, 94.0, 3.0, 2.0, 1.4), (156.0, 40.0, 1.2, 9.0, 1.2)):
        b.box(up(F(u, v), Y + 40.3 + h / 2), (w, h, l), yaw=F.heading, color=(164, 166, 164), mat=METAL)


def podium(S, F):
    """The two high floors of the old store, now restaurants, clinics and a gallery behind black shopfronts."""
    b, d = S.main, S.fine
    U0, U1, (V0, V1) = 25 * G, PODIUM, STREET
    s = S.face(F(U0, V0), F(U1, V0), Y)
    e0, e1 = S.face(F(U1, V0), F(U1, 48.1), Y), S.face(F(U1, 63.15), F(U1, V1), Y)
    n = S.face(F(U1, V1), F(U0, V1), Y)
    C = [3.25] + [G * (j + 1.5) for j in range(4)] + [34.65, 39.4, 45.3]
    spots = [(s, C, [2.1] + [4.25] * 4 + [3.7, 4.1, 1.85], 0, True), (e0, [e0.L * (j + 0.5) / 7 for j in range(7)], [2.0, 3.6, 3.6, 3.6, 3.6, 3.6, 1.7], 0, False), (e1, [e1.L * (j + 0.5) / 7 for j in range(7)], [1.7, 3.6, 3.6, 3.6, 3.6, 3.6, 2.0], 0, False),
             (n, [3.9, 10.1, 16.2, 22.4, 28.5, 34.6, 40.7], [2.3] + [4.3] * 6, 0, False)]
    for i, (f, C, W, s0, shops) in enumerate(spots):
        for j, (c, w) in enumerate(zip(C, W)):
            f.win(c - w / 2, c + w / 2, 6.2, 11.0, 1, 1, sash(w - 0.02, 4.0, OFFICE, lift=0.0), out=-R, cell=(j + 9 * i, 47), **DEEP)
            f.wall(c - w / 2, c + w / 2, 4.4, 6.2, -R, **DEEP)
            if shops:
                f.wall(c - w / 2, c + w / 2, -0.8, 0.5, -R, **BLACK)
                f.pane(c - w / 2, c + w / 2, 0.5, 4.4, -R, (3, 2), cell=(j, 48), **(FRONT | dict(level=0.0125)))
            else:
                f.wall(c - w / 2, c + w / 2, -3.0, 1.6, -R, **DEEP)
                f.win(c - w / 2, c + w / 2, 1.6, 4.4, 1, 1, sash(w - 0.02, 2.6, OFFICE), out=-R, cell=(j + 9 * i, 49), **DEEP)
        pillars(f, C, W, -3.0, 11.0, s0, f.L)
        f.blocks([(s0, f.L, 11.0, 11.75)], 0.0, -R, faces="fb", **TAN)
        f.run([(0, 0), (0.08, 0.02), (0.08, 0.24), (0, 0.26)], 11.73, s0, None, **TRIM)
        f.run([(0, 0), (0.05, 0.02), (0.05, 0.22), (0, 0.24)], 5.2, s0, None, fine=True, **TRIM)
        x = [(p + q) / 2 for p, q in zip(C, C[1:])]
        if shops:  # lamps on the piers
            f.blocks([(q - 0.14, q + 0.14, 2.6, 3.5) for q in x], 0.2, 0.0, faces="flrtb", fine=True, **BLACK)
            f.blocks([(q - 0.1, q + 0.1, 2.68, 3.42) for q in x], 0.215, 0.2, faces="f", fine=True, color=(255, 232, 196), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    ring = [F(U0, V0), F(U1, V0), F(U1, V1), F(U0, V1)]
    body = F.rect(U0, SOUTH, EAST, NORTH)
    lid(b, grow(ccw(ring), -0.4), Y + 11.0, [body], **ROOF)
    r, q = ccw(ring), grow(ccw(ring), -0.4)
    m = np.roll(np.arange(4), -1)
    quads(b, np.stack([[up(p, Y + h) for p in z] for z, h in ((q[m], 11.0), (q, 11.0), (q, 11.98), (q[m], 11.98))], 1), ao=0.75, **TAN)
    quads(b, np.stack([[up(p, Y + 11.98) for p in z] for z in (r, r[m], q[m], q)], 1), **TRIM)
    # West end of the two high floors, and the small portal at the foot of the stairs before it.
    w = S.face(F(U0, SOUTH), F(U0, V0), Y)
    w.cut(shapely.box(0, 4.0, w.L, 11.98), [shapely.box(2.0, 6.7, 4.1, 10.1)], 0.3, 0.0, **TAN)
    w.pane(2.0, 4.1, 6.7, 10.1, -0.28, (4, 6), **(STEEL | dict(use=OFFICE)))
    small = [F(147.65, V0), F(U0 + 0.05, V0), F(U0 + 0.05, SOUTH), F(147.65, SOUTH)]
    west, front = S.face(small[3], small[0], Y), S.face(small[0], small[1], Y)
    way, pane = shapely.box(1.5, -1.0, 3.5, 2.9), shapely.box(1.1, 0.6, 3.5, 2.9)
    west.cut(shapely.box(0, -1.0, west.L, 4.2), [way], 0.45, 0.0, **TAN)
    west.pane(1.5, 3.5, 0.05, 2.9, -0.43, (2, 1), **(FRONT | dict(level=0.0125)))
    front.cut(shapely.box(0, -1.0, front.L, 4.2), [pane], 0.45, 0.0, **TAN)
    front.pane(1.1, 3.5, 0.6, 2.9, -0.43, (3, 2), **(FRONT | dict(level=0.0125)))
    for f, m in ((west, 2.5), (front, 2.3)):
        f.run([(0, 0), (0.1, 0.0), (0.1, 0.42), (0, 0.46)], 4.18, **TRIM)
        f.blocks([(m - 1.25, m + 1.25, 3.05, 4.1)], 0.1, 0.0, faces="flrtb", **BLACK)
        f.text("WOLF RIVER", m, 3.63, 0.26, 0.11, "bevan", fine=True, wide=2.0, curve=2, align="center", depth=0.0, color=(214, 208, 192), mat=PAINT, light=0.05, prog=WITH_LAMPS)
        f.text("BRISKET CO.", m, 3.24, 0.22, 0.11, "bevan", fine=True, wide=1.8, curve=2, align="center", depth=0.0, color=(214, 208, 192), mat=PAINT, light=0.05, prog=WITH_LAMPS)
    front.blocks([(0.0, front.L, -1.0, 0.5)], 0.9, 0.0, faces="flrt", color=(150, 146, 136), mat=CONCRETE)
    lid(b, small, Y + 4.62, **TRIM)
    # Railing and planters of the roof terrace.
    rail(d, [F(U1 - 0.7, 46.0), F(U1 - 0.7, V0 + 0.7), F(159.9, V0 + 0.7)], Y + 11.98, 0.75, 0.0, 0.02, 2.4, 0.04, rails=(0.4, 0.7, 1.0), color=(60, 62, 62))
    rail(d, [F(U1 - 0.7, V1 - 0.7), F(U1 - 0.7, 65.0)], Y + 11.98, 0.75, 0.0, 0.02, 2.4, 0.04, rails=(0.4, 0.7, 1.0), color=(60, 62, 62))
    for v in (18.0, 26.0, 78.0, 88.0, 98.0):
        d.box(up(F(200.2, v), Y + 11.35), (2.0, 0.7, 2.0), yaw=F.heading, color=(86, 88, 88), mat=METAL)
        d.box(up(F(200.2, v), Y + 11.95), (1.7, 0.6, 1.7), yaw=F.heading, color=(58, 76, 44), mat=PLANTING)


def tower(S, F):
    """Fourteen floors to the street: solid corners, four strips of narrow windows, a crown of brick fins."""
    b, d = S.main, S.fine
    # The shoulders at its foot.
    base = F.rect(176.35, 42.75, 200.95, 68.4)
    for i, f in enumerate(S.faces(base, Y)):
        o = np.dot(f.o, F.u)
        if o > 0.9:  # one column of windows either side of the tower
            C, W = [2.4, f.L - 2.4], [1.25, 1.25]
            bays(f, C, W, 11.0, 38.0, 8, 1.75, 0.35, 38.0, seed=21, split=4)
            for c in C:
                f.win(c - 0.625, c + 0.625, 38.0, 43.0, 1, 1, sash(1.23, 2.9, FLATS, lift=0.6), out=-R, **DEEP)
            pillars(f, C, W, 38.0, 43.0, 0, f.L)
            f.blocks([(0, f.L, 43.0, 44.4)], 0.0, -R, faces="fb", **TAN)
            f.wall(0, f.L, 10.0, 11.0, **TAN)
        else:
            f.wall(0, f.L, 34.0, 44.4, **TAN)
            if abs(o) < 0.1:
                f.blocks([(c - 0.65, c + 0.65, 39.4, 42.2) for c in [2.4, 6.0, f.L - 2.4, f.L - 6.0]], 0.02, 0.0, faces="f", **TRIM)
                for c in (2.4, 6.0, f.L - 2.4, f.L - 6.0):
                    f.pane(c - 0.6, c + 0.6, 39.45, 42.15, 0.03, (2, 5), **(STEEL | dict(use=FLATS)))
        f.run([(0, 0), (0.07, 0.02), (0.07, 0.2), (0, 0.22)], 44.4, **TRIM)
    deck(b, base, Y + 43.7, Y + 44.5, 0.4, ROOF, TAN, TRIM)
    A = (187.15, 47.6, 204.4, 64.25)
    ring = F.rect(*A)
    P, Z = 5.4, 0.9  # corner piers, depth of the middle
    for i, f in enumerate(S.faces(ring, Y)):
        street = np.dot(f.o, F.u) > 0.9
        foot = 11.0 if street else 43.0
        L = f.L
        steps = [(foot, 53.8, 0.0), (53.8, 62.4, 0.28), (62.4, 65.3, 0.5)]
        for h0, h1, k in steps:
            f.blocks([(k, P, h0, h1), (L - P, L - k, h0, h1)], -k, -Z - 0.6, faces="flrt", **TAN)
            f.run([(0, 0), (0.05, 0.0), (0.05, 0.16), (0, 0.2)], h1 - 0.1, k, P, -k, fine=True, **TRIM)
            f.run([(0, 0), (0.05, 0.0), (0.05, 0.16), (0, 0.2)], h1 - 0.1, L - P, L - k, -k, fine=True, **TRIM)
        for s0, s1, w0, w1 in ((0.5, P, 1.7, P), (L - P, L - 0.5, L - P, L - 1.7)):  # corner caps with their cut edge
            f.cut(shapely.Polygon([(s0, 65.3), (s1, 65.3), (s1, 68.9), (w1, 68.9), (w0, 68.9), (s0, 67.4)] if s0 < 1 else [(s0, 65.3), (s1, 65.3), (s1, 67.4), (w1, 68.9), (s0, 68.9)]).buffer(0), (), 0, -0.55, **TAN)
        for s in (2.55, L - 2.55):
            f.blocks([(s - 0.16, s + 0.16, 50.4, 53.4)], 0.06, 0.0, faces="flrb", fine=True, **TRIM)
        # The middle: four strips in pairs, the ninth to the fourteenth floor open over the roofs on the other sides.
        q = f.sub(P, L - P, -Z)
        M = q.L
        x = [0.72, 2.18, M - 2.18, M - 0.72]
        w = 1.02
        if street:
            q.wall(0, M, 11.0, 17.9, -0.35, **DEEP)
            for c in x:
                q.win(c - w / 2, c + w / 2, 17.72, 37.86, 6, 1, sash(w - 0.02, 1.5, OFFICE, lift=0.55), out=-0.35, **DEEP)
        for n, c in enumerate(x):
            q.win(c - w / 2, c + w / 2, 37.86 if street else 43.0, 43.7, 1, 1, sash(w - 0.02, 2.7 if street else 0.3, FLATS, lift=0.9 if street else 0.0), out=-0.35, **DEEP)
            q.win(c - w / 2, c + w / 2, 43.7, 51.3, 2, 1, sash(w - 0.02, 1.9, FLATS, lift=0.45), out=-0.35, **DEEP)
            q.wall(c - w / 2, c + w / 2, 51.3, 54.0, -0.35, **TRIM)
            q.win(c - w / 2, c + w / 2, 54.0, 60.0, 1, 1, sash(w - 0.02, 5.6, CIVIC, lift=0.1, level=0.012, blinds=0.0), out=-0.35, **DEEP)
            q.wall(c - w / 2, c + w / 2, 60.0, 65.8, -0.35, **DEEP)
            q.blocks([(c - 0.13, c + 0.13, 60.9, 63.8)], -0.3, -0.35, faces="f", color=(28, 26, 24))
        e = [0.0] + [y for c in x for y in (c - w / 2, c + w / 2)] + [M]
        fins = [(a, c) for a, c in zip(e[::2], e[1::2])]
        lo = 17.9 if street else 43.0
        for j, (a, c) in enumerate(fins):
            tall = {0: 66.0, 1: 67.3, 2: 68.3, 3: 67.3, 4: 66.0}[j]
            q.blocks([(a, c, lo, 60.2)], 0.0, -0.35, faces="flr", **TAN)
            q.blocks([(a + 0.05, c - 0.05, 60.2, tall)], 0.12 if j == 2 else 0.0, -0.35, faces="flrt", **TAN)
            m = (a + c) / 2
            v = 0.42 if j == 2 else 0.2
            q.sheet(shapely.Polygon([(m - v, tall - 0.6), (m + v, tall - 0.6), (m + v, tall), (m + v * 0.55, tall + 0.35), (m, tall + 0.62), (m - v * 0.55, tall + 0.35), (m - v, tall)]), 0.16, -0.1, **TRIM)
        for c in x:  # carved leaves over the thirteenth floor and between the fins
            for y0, k in ((51.6, 1.0), (63.9, 0.8)):
                q.sheet(shapely.Polygon([(c - 0.5 * k, y0), (c, y0 + 0.75 * k), (c + 0.5 * k, y0), (c + 0.5 * k, y0 + 1.1 * k), (c + 0.28 * k, y0 + 1.7 * k), (c, y0 + 1.35 * k), (c - 0.28 * k, y0 + 1.7 * k), (c - 0.5 * k, y0 + 1.1 * k)]), -0.12, -0.35, fine=True, **TRIM)
        if street:
            q.blocks([(M / 2 - 0.2, M / 2 + 0.2, 17.9, 60.0)], 0.12, 0.0, faces="flr", fine=True, **TAN)
    top = grow(ccw(ring), -1.25)
    deck(b, top, Y + 65.7, Y + 65.9, 0.2, ROOF, TAN, TRIM)
    # Backs and lids of the crown.
    for u in (A[0], A[2]):
        for v in (A[1], A[3]):
            s, t = (1 if u == A[0] else -1), (1 if v == A[1] else -1)
            r = F.rect(*sorted((u + s * 0.55, u + s * P))[:1], *sorted((v + t * 0.55, v + t * P))[:1], *sorted((u + s * 0.55, u + s * P))[1:], *sorted((v + t * 0.55, v + t * P))[1:])
            c = ccw(r)
            k = [i for i, p in enumerate(c) if np.allclose(p, F(u + s * 0.55, v + t * 0.55), atol=0.02)][0]
            low = [68.9] * 4
            low[k] = 67.4
            lid(b, c, Y + 68.88, **TRIM)
            inner = S.faces(c, Y)
            for f in inner:
                if np.dot(f.o, F.u) * -s < -0.5 or np.dot(f.o, F.v) * -t < -0.5:
                    f.wall(0, f.L, 65.7, 68.9, **TAN)
    portal(S, F)


def portal(S, F):
    """Entrance of the old store on North Watkins Street."""
    b, d = S.main, S.fine
    E, v0, v1, TOP = 207.7, 48.1, 63.15, 12.05
    f = S.face(F(E, v0), F(E, v1), Y)
    L = f.L
    m = L / 2
    way = shapely.box(m - 3.88, -0.6, m + 3.88, 9.55)
    f.cut(shapely.box(0, -1.5, L, TOP), [way], 1.7, **TAN)
    f.blocks([(m - 3.88, m + 3.88, 9.55, 9.75)], 0.05, -1.7, faces="fb", **TRIM)
    for v, a, c in ((v0, 200.0, E), (v1, E, 200.0)):
        S.face(F(a, v), F(c, v), Y).wall(0, E - 200.0, -1.5, TOP, **TAN)
    lid(b, [F(200.0, v0), F(E, v0), F(E, v1), F(200.0, v1)], Y + TOP, **TRIM)
    f.run([(0, 0), (0.09, 0.0), (0.09, 0.24), (0, 0.28)], TOP - 0.2, **TRIM)
    g = f.sub(m - 3.88, m + 3.88, -1.7)
    n = g.L / 2
    g.wall(0, g.L, -1.5, 9.55, **DEEP)
    for s in (n - 2.01, n + 2.01):
        g.pane(s - 1.25, s + 1.25, 6.7, 9.35, 0.03, (4, 4), **(STEEL | dict(bar=0.07, frame=(48, 38, 32), use=CIVIC, level=0.014)))
        g.pane(s - 1.25, s + 1.25, 0.05, 5.45, 0.03, (4, 4), **(FRONT | dict(frame=(48, 38, 32), level=0.009)))
        g.blocks([(s - 1.3, s + 1.3, 6.5, 6.7), (s - 1.3, s + 1.3, 5.5, 5.7)], 0.16, 0.0, faces="ftb", fine=True, **TRIM)
    for a, c in ((0, 0.5), (n - 0.36, n + 0.36), (g.L - 0.5, g.L)):
        g.blocks([(a, c, -0.6, 9.55)], 0.45, 0.0, faces="flr", **TAN)
        g.blocks([(a, c, 8.25, 9.55)], 0.6, 0.0, faces="flrb", fine=True, **TRIM)
        g.blocks([(a + (c - a) * q, a + (c - a) * q + 0.1, 8.4, 9.35) for q in (0.1, 0.4, 0.7)], 0.68, 0.6, faces="flrtb", fine=True, **TRIM)
    g.text("495", n, 5.6, 0.26, 0.46, "montserrat", fine=True, weight=600, color=(40, 36, 32), mat=PAINT, depth=0.03)
    for i, w in enumerate(("CROSSTOWN", "CONCOURSE")):
        f.text(w, m, 10.78 - 0.54 * i, 0.37, 0.02, "montserrat", fine=True, weight=500, spacing=0.12, wide=3.75, color=(38, 34, 32), mat=METAL, depth=0.06)
    for s in (m - 5.78, m + 5.78):  # bronze lanterns
        f.blocks([(s - 0.2, s + 0.2, 4.6, 6.25)], 0.32, 0.0, faces="flrtb", color=(34, 30, 28), mat=METAL)
        f.blocks([(s - 0.13, s + 0.13, 4.8, 6.0)], 0.335, 0.32, faces="f", color=(255, 236, 204), mat=LAMP, light=1.4, prog=WITH_LAMPS)
        for x, faces in ((s - 0.2, "l"), (s + 0.2, "r")):
            f.blocks([(x - 0.01, x + 0.01, 4.8, 6.0)], 0.26, 0.06, faces=faces, fine=True, color=(255, 236, 204), mat=LAMP, light=1.4, prog=WITH_LAMPS)
    # Attic over it: stepped piers at the sides, four square windows between carved strips in the middle.
    a = f.sub(0.35, L - 0.35, -0.42)
    k = a.L / 2
    a.blocks([(0.0, a.L, TOP, 14.4)], 0.0, -3.0, faces="flrt", **TAN)
    a.blocks([(k - 6.1, k + 6.1, 14.4, 15.2)], 0.0, -1.0, faces="flrtb", **TAN)
    a.run([(0, 0), (0.07, 0.0), (0.07, 0.16), (0, 0.2)], 15.1, k - 6.1, k + 6.1, **TRIM)
    a.blocks([(x, y, TOP, 14.35) for x, y in ((0.0, 1.55), (1.85, k - 3.85), (k + 3.85, a.L - 1.85), (a.L - 1.55, a.L))], 0.14, 0.0, faces="flrt", **TAN)
    a.blocks([(x, y, 14.35, 14.52) for x, y in ((0.0, 1.55), (1.85, k - 3.85), (k + 3.85, a.L - 1.85), (a.L - 1.55, a.L))], 0.18, 0.0, faces="flrtb", fine=True, **TRIM)
    for s in (k - 3.2, k - 1.16, k + 1.16, k + 3.2):
        a.pane(s - 0.54, s + 0.54, 12.3, 13.1, 0.03, (1, 1), **(STEEL | dict(bar=0.07, use=OFFICE)))
    a.blocks([(k - 2.42, k - 1.88, TOP, 15.5), (k + 1.88, k + 2.42, TOP, 15.5), (k - 0.38, k + 0.38, TOP, 15.65)], 0.22, 0.0, faces="flrt", **TRIM)
    for s in (k - 2.15, k, k + 2.15):
        for y in np.arange(12.5, 15.3, 0.56):
            a.sheet(shapely.Point(s, y).buffer(0.18, quad_segs=2).difference(shapely.Point(s, y).buffer(0.09, quad_segs=2)), 0.27, 0.22, fine=True, **TRIM)


def younger(S, F):
    """Theatre, pool hall and pool north of the long house."""
    b, d = S.main, S.fine
    hall = F.rect(112.0, 66.0, 137.0, 112.0)
    clad = dict(color=(120, 124, 126), mat=CLADDING)
    for f in S.faces(hall, Y):
        f.wall(0, f.L, -3.5, 9.6, **clad)
        f.wall(0, f.L, -3.5, 1.2, 0.05, color=(108, 104, 98), mat=CONCRETE)
    deck(b, ccw(hall), Y + 9.3, Y + 9.8, 0.3, dict(color=(158, 164, 168), mat=METAL), clad, BLACK)
    foyer = [F(130.0, 112.0), F(130.0, 116.0), F(141.0, 116.0), F(141.0, 73.0), F(137.0, 73.0), F(137.0, 112.0)]
    for f in S.faces(foyer, Y):
        f.wall(0, f.L, -3.5, 0.3, color=(108, 104, 98), mat=CONCRETE)
        n = max(1, int(f.L / 1.5))
        f.pane(0, f.L, 0.3, 5.2, 0.0, (n, 1), **(FRONT | dict(level=0.012, use=CIVIC)))
        f.wall(0, f.L, 5.2, 6.4, **BLACK)
    deck(b, ccw(foyer), Y + 6.2, Y + 6.45, 0.2, ROOF, BLACK, BLACK)
    link = F.rect(139.5, 73.0, 152.4, 90.0)
    for f in S.faces(link, Y):
        f.wall(0, f.L, -3.0, 9.9, **TAN)
    deck(b, ccw(link), Y + 9.7, Y + 10.0, 0.3, ROOF, TAN, TRIM)
    pool = F.rect(36.0, 78.0, 68.0, 114.0)
    for f in S.faces(pool, Y):
        f.wall(0, f.L, -4.0, 6.4, color=(150, 150, 146), mat=CLADDING)
        n = int(f.L / 5)
        for c in f.row(f.L / n):
            f.pane(c - 1.6, c + 1.6, -1.6, 1.4, 0.03, (3, 1), **(FRONT | dict(use=CIVIC, level=0.01)))
    deck(b, ccw(pool), Y + 6.0, Y + 6.5, 0.3, ROOF, dict(color=(150, 150, 146), mat=CLADDING), BLACK)
    at = lambda q: GROUND.many(np.asarray(q) + S.origin)
    yard = shapely.Polygon(F.rect(36.5, 56.0, 72.5, 78.0))
    water = shapely.Polygon(F.rect(45.0, 60.5, 68.0, 71.0))
    y = float(np.median(at(np.asarray(yard.exterior.coords)))) + 0.3
    carpet(b, yard.difference(water), S.origin, 0.0, 12.0, height=lambda q: np.full(len(q), y), rim=True, color=(136, 122, 108), mat=CONCRETE)
    lid(b, water, y - 0.1, color=(70, 156, 184), mat=POOL)
    rail(d, [F(36.5, 56.0), F(72.5, 56.0), F(72.5, 78.0)], y, 1.8, 0.0, 0.02, 3.0, 0.06, color=(40, 44, 46))
    # Platform roof on the north side.
    r = F.rect(0, 50.0, 121.0, 53.8)
    lid(b, r, Y + 3.5, color=(96, 98, 98), mat=METAL)
    under(b, r, Y + 3.25, color=(66, 62, 56), mat=METAL, light=0.001, prog=WITH_LAMPS)
    S.face(F(121.0, 53.8), F(0, 53.8), Y).blocks([(0, 121.0, 3.1, 3.56)], 0.02, 0.0, faces="flrb", **BLACK)
    n = S.face(F(25 * G, 50), F(0, 50), Y)
    n.wall(0, n.L, -3.0, 5.6, **DEEP)
    for k in range(25):
        c = G * (k + 0.5)
        n.pane(c - 1.9, c + 1.9, 0.6, 3.0, 0.03, (4, 1), **(FRONT | dict(level=0.008, use=OFFICE)))
    for k in range(20):
        p = F(3 + G * k, 53.5)
        d.beam(up(p, Y - 1.0), up(p, Y + 3.3), 0.14, 0.14, up=(1, 0, 0), **BLACK)
    return hall, foyer, link, pool


def garage(S, F):
    """Parking house behind three rows of rough precast blades, and its brick stair with the hexagons."""
    b, d = S.main, S.fine
    P = S.frame(4010.6, 748.9, -6.81)
    U0, V0, U1, V1 = 6.5, -58.6, 146.9, 1.2
    ring = P.rect(U0, V0, U1, V1)
    raw = dict(color=(134, 126, 112), mat=CONCRETE)
    y0 = -2.6
    for i, f in enumerate(S.faces(ring, Y)):
        n = max(1, int(round(f.L / 9.1)))
        f.wall(0, f.L, -4.5, y0, **raw)
        part = dict(w=f.L / n - 0.5, h=2.0, lift=0.3, recess=0.0, deck=True, use=PARKING, level=0.011, cool=0.75)
        f.win(0, f.L, y0, 9.2, 4, n, part, out=-0.35, **raw)
        f.blocks([(0, f.L, 8.4, 9.9)], 0.0, -0.35, faces="fb", **raw)
        # Long hexagons, broad in the middle, hung in three staggered rows.
        s = f.row(1.32, 0.4, f.L - 0.4)
        blade = lambda x, m: shapely.Polygon([(x - 0.17, m - 1.72), (x + 0.17, m - 1.72), (x + 0.5, m - 0.45), (x + 0.5, m + 0.45), (x + 0.17, m + 1.72), (x - 0.17, m + 1.72), (x - 0.5, m + 0.45), (x - 0.5, m - 0.45)])
        for k, m in enumerate((1.1, 4.95, 8.75)):
            x = s + (0.33 if k % 2 else -0.33)
            T = np.array([[f.at(q + a, m + h, 0.42) for a, h in ((-0.17, -1.72), (0.17, -1.72), (0.5, -0.45), (0.5, 0.45), (0.17, 1.72), (-0.17, 1.72), (-0.5, 0.45), (-0.5, -0.45))] for q in x])
            tone = np.random.default_rng(7 + i * 3 + k).uniform(0.86, 1.1, len(x))
            col = np.asarray(raw["color"])[None] * tone[:, None]
            quads(b, np.concatenate([T[:, [7, 0, 1, 2]], T[:, [7, 2, 3, 6]], T[:, [6, 3, 4, 5]]]), color=np.tile(col, (3, 1)), mat=CONCRETE)
            B = T - f.away * 0.34
            for a, c in ((1, 2), (2, 3), (3, 4), (5, 6), (6, 7), (7, 0)):
                quads(d, np.stack([B[:, a], T[:, a], T[:, c], B[:, c]], 1)[:, ::-1], color=col * 0.9, mat=CONCRETE, ao=0.8)
            f.blocks([(0, f.L, m - 0.12, m + 0.12)], 0.08, -0.35, faces="ftb", fine=True, **raw)
    ramp = dict(color=(132, 134, 134), mat=CONCRETE)
    c = lambda u, v, h: up(P(u, v), Y + h)
    quads(b, [[c(U0, V0, 9.8), c(33, V0, 9.8), c(33, V1, 9.8), c(U0, V1, 9.8)], [c(33, -29, 9.8), c(U1, -29, 8.3), c(U1, V1, 8.3), c(33, V1, 9.8)], [c(33, V0, 6.9), c(U1, V0, 8.3), c(U1, -29, 8.3), c(33, -29, 6.9)]], **ramp)
    quads(b, [[c(33, -29, 6.9), c(33, V0, 6.9), c(33, V0, 9.8), c(33, -29, 9.8)][::-1], [c(33, -29, 6.9), c(U1, -29, 8.3), c(U1, -29, 8.32), c(33, -29, 9.8)]], **raw)
    for u in (22, 44, 66, 91, 113, 135):
        for v in (-13.5, -43.3):
            y = 9.8 if u < 33 else (9.8 - 1.5 * (u - 33) / 113 if v > -29 else 6.9 + 1.4 * (u - 33) / 113)
            d.beam(c(u, v, y), c(u, v, y + 5.0), 0.14, 0.14, up=(1, 0, 0), **BLACK)
            d.box(c(u, v, y + 5.0), (1.5, 0.1, 0.4), yaw=P.heading, color=(255, 240, 214), mat=LAMP, light=1.6, prog=WITH_LAMPS)
    for u0, v0, u1, v1, h in ((130.4, -4.2, 146.9, 1.3, 12.9), (141.4, -59.6, 146.9, -53.6, 12.9), (6.0, -59.6, 11.6, -53.4, 13.0), (6.0, -4.0, 11.6, 1.2, 13.0)):
        r = grow(ccw(P.rect(u0, v0, u1, v1)), 0.5)
        walls(b, r, Y - 4.0, Y + h, **TAN)
        lid(b, r, Y + h, **TRIM)
    f = S.face(P(147.4, -4.7), P(147.4, 1.8), Y)
    m = 1.6
    for k, ch in enumerate("YOURS"):
        y = 11.55 - 2.14 * k
        hexa = shapely.Polygon([(m - 0.32, y - 1.05), (m + 0.32, y - 1.05), (m + 0.72, y - 0.35), (m + 0.72, y + 0.35), (m + 0.32, y + 1.05), (m - 0.32, y + 1.05), (m - 0.72, y + 0.35), (m - 0.72, y - 0.35)])
        f.sheet(hexa, 0.22, 0.0, color=(176, 34, 28), mat=PAINT, light=0.02, prog=WITH_LAMPS)
        f.text(ch, m, y - 0.38, 0.76, 0.23, "montserrat", weight=600, depth=0.02, curve=3, color=(240, 238, 232), mat=PAINT, light=0.4, prog=WITH_LAMPS)
    S.place("crosstown-garage", "Crosstown Concourse garage", "Four decks behind blades of rough concrete; the red hexagons on its stairs spell YOURS.", ring, Y - 2.6, Y + 12.9)
    return P


def plaza(S, F, P):
    """Concrete square with a dark pool, three pergolas and the big orange name."""
    b, d = S.main, S.fine
    at = lambda q: GROUND.many(np.asarray(q) + S.origin)
    pale, dark = dict(color=(142, 138, 128), mat=CONCRETE), dict(color=(104, 101, 95), mat=CONCRETE)
    square = shapely.Polygon([P(167.0, 1.5), P(214.0, 1.5), P(214.0, -8.0), P(206.0, -40.0), P(206.0, -63.5), P(167.0, -63.5)])
    pool = shapely.Polygon(P.rect(185.0, -58.0, 197.5, -27.5))
    bands = [shapely.Polygon([P(u, v) for u, v in q]) for q in (((177, 1.5), (184, 1.5), (184, -12), (180, -12)), ((192, -5), (198.5, -5), (198.5, -17), (193, -17)), ((206, 1.5), (212, 1.5), (212, -8), (206, -8)), ((200, -13), (205, -11), (205, -26), (199, -25)), ((168, -20), (173, -20), (173, -26), (168, -26)), ((168, -44), (173, -44), (177, -58), (168, -58)), ((200, -38), (206, -38), (206, -50), (200, -50)))]
    bands = shapely.union_all(bands).intersection(square).difference(pool)
    carpet(b, square.difference(pool).difference(bands), S.origin, 0.22, 12.0, height=at, rim=True, **pale)
    carpet(b, bands, S.origin, 0.22, 12.0, height=at, **dark)
    y = float(np.median(at(np.asarray(pool.exterior.coords)))) + 0.16
    lid(b, pool, y, color=(18, 22, 24), mat=POOL)
    for i, u in enumerate((186.5, 192.0, 197.0, 202.0)):  # rings round the cypresses
        for v in (-31.5, -39.0, -46.5, -54.0):
            p = P(u, v)
            turned(b, p, [(1.25, y - 0.2), (1.25, y + 0.42), (1.1, y + 0.42), (1.1, y + 0.3), (0.0, y + 0.34)], 12, color=(150, 146, 136), mat=CONCRETE)
            turned(d, p, [(1.09, y + 0.33), (0.0, y + 0.37)], 12, color=(38, 38, 40), mat=STONE, grain=6)
    for v in (-2.0, -16.3, -30.4):
        g = float(at([P(172, v)])[0]) + 0.2
        for u, w in ((166.6, 0), (171.2, 0), (175.8, 0), (180.0, 0)):
            for q in (v - 2.9, v + 2.9):
                b.beam(up(P(u, q), g), up(P(u, q), g + 3.3), 0.16, 0.16, up=(1, 0, 0), **BLACK)
        lid(b, P.rect(166.3, v - 3.3, 176.0, v + 3.3), g + 3.5, color=(120, 128, 136), mat=METAL)
        under(b, P.rect(166.3, v - 3.3, 176.0, v + 3.3), g + 3.3, color=(130, 116, 96), mat=WOOD, light=0.0011, prog=WITH_LAMPS)
        walls(b, P.rect(166.3, v - 3.3, 176.0, v + 3.3), g + 3.3, g + 3.5, **BLACK)
        for u in np.arange(176.6, 180.4, 0.6):
            d.beam(up(P(u, v - 3.3), g + 3.4), up(P(u, v + 3.3), g + 3.4), 0.08, 0.2, **BLACK)
        for q in (v - 3.2, v + 3.2):
            d.beam(up(P(176.0, q), g + 3.4), up(P(180.3, q), g + 3.4), 0.1, 0.2, **BLACK)
        for u in (169.0, 173.0):
            d.box(up(P(u, v), g + 0.42), (2.6, 0.1, 0.6), yaw=P.heading, color=(128, 98, 70), mat=WOOD)
            d.box(up(P(u, v), g + 0.2), (2.0, 0.4, 0.4), yaw=P.heading, **pale)
    # The name in two rows of orange boxes, the letters cut out of them.
    a, c = P(194.0, -61.6), P(206.0, -61.6)
    g = float(at([a])[0]) + 0.2
    f = S.face(a, c, g)
    f.blocks([(0, f.L, -0.6, 0.95)], 0.55, -0.55, faces="flrt", color=(134, 129, 118), mat=CONCRETE)
    w, s0 = 0.84, 3.6
    orange = dict(color=(186, 62, 22), mat=PAINT)
    for row, word in enumerate(("CONCOURSE", "CROSSTOWN")):
        for k, ch in enumerate(word):
            x, y = s0 + k * w, 0.97 + row * w
            box = shapely.box(x + 0.012, y + 0.012, x + w - 0.012, y + w - 0.012)
            g_, wide = letters(ch, 0.56, "montserrat", 800, curve=3)
            q = shapely.affinity.translate(g_, x + w / 2 - (g_.bounds[0] + g_.bounds[2]) / 2, y + w / 2 - 0.28)
            f.sheet(box.difference(q), 0.36, 0.02, fine=True, side=dict(color=(150, 48, 18)), **orange)
            f.sheet(q, 0.03, fine=True, color=(222, 218, 206), mat=PAINT, light=0.03, prog=WITH_LAMPS)
    f.blocks([(s0, s0 + 9 * w, 0.97, 0.97 + 2 * w)], 0.02, -0.04, faces="ftlr", **orange)
    quads(b, [[f.at(s0 + 9 * w, 0.95, -0.04), f.at(s0, 0.95, -0.04), f.at(s0, 0.97 + 2 * w, -0.04), f.at(s0 + 9 * w, 0.97 + 2 * w, -0.04)]], **orange)
    S.place("crosstown-plaza", "Crosstown plaza", "The square south of the old plant, with a shallow pool, cypresses and the name cut out of orange boxes.", list(square.exterior.coords)[:-1], g - 0.3, g + 3.0, clear=False)


def build(S):
    F = S.frame(4075.65, 768.44, -6.81)
    S.on(Y)
    west_block(S, F)
    for u0, v0, u1, v1 in ((7.5, 25.2, 36.8, 30.6), (91.0, 25.5, 116.0, 31.0)):
        skylight(S, F, u0, v0, u1, v1, 38.3, 0.6)
    for k in range(4):
        skylight(S, F, 54.8, 14.0 + 6.3 * k, 67.5, 18.6 + 6.3 * k, 38.3, 1.9)
    for k in range(5):
        skylight(S, F, 128.4, 13.2 + 6.5 * k, 148.0, 17.9 + 6.5 * k, 38.3, 1.9)
    east_block(S, F)
    podium(S, F)
    tower(S, F)
    hall, foyer, link, pool = younger(S, F)
    P = garage(S, F)
    plaza(S, F, P)
    ring = [F(-118.3, SOUTH), F(147.6, SOUTH), F(147.6, STREET[0]), F(PODIUM, STREET[0]), F(PODIUM, 48.1), F(207.7, 48.1), F(207.7, 63.15), F(PODIUM, 63.15), F(PODIUM, STREET[1]), F(152.4, STREET[1]), F(152.4, 50), F(-42.5, 50), F(-118.3, 24.8)]
    S.place("crosstown-concourse", "Crosstown Concourse", "Sears built its store and mail order plant here in 180 days in 1927; empty from 1993, it reopened on 19 August 2017 with flats, clinics, studios and shops.", ring, Y - 1, Y + 69.0)
    S.place("crosstown-theater", "Crosstown Theater", "Stage with 417 seats, built with the rebirth of the old Sears plant.", F.rect(112.0, 66.0, 141.0, 116.0), Y - 1, Y + 9.8)
    for r in (link, pool, F.rect(-119, 0, 152.4, 6), F.rect(0, 49.5, 152.4, 54), F.rect(36, 56, 73, 78), P.rect(166, -34, 181, 2)):
        S.clear(r)
