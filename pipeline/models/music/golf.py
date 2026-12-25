"""The golf clubhouse in Overton Park: a brick cottage with a hipped roof, a great chimney and a gabled porch, and the pins of the course.

Walls, eaves, ridges and the chimney are measured in lidar. Porch, windows and the timbered gable follow a photograph taken during the
restoration of 2022 and an old postcard; terrace, walks and awnings follow imagery of June 2025. The north side is reconstructed.
"""
from .kit import *  # noqa: F403

TURN = -40.0
WALL = dict(color=(98, 67, 60), mat=BRICK)
CAST = dict(color=(166, 158, 142), mat=MATTE)
SLATE = dict(color=(70, 74, 79), mat=MATTE)
CREAM = dict(color=(178, 168, 146), mat=PAINT)
TIMBER = dict(color=(46, 36, 31), mat=PAINT)
PAVED = dict(color=(158, 146, 122), mat=CONCRETE)
MULCH = dict(color=(74, 52, 40), mat=MATTE)
CANVAS = (34, 96, 90)
GLASS_ = dict(frame=(172, 164, 146), glass=(26, 29, 33), use=CIVIC, level=0.011, cool=0.1, blinds=0.25)
IRON = dict(color=(30, 31, 32), mat=METAL)
E, R = 3.9, 8.6  # eaves and ridge over the ground before the porch
FLOOR = 0.96  # the terrace

GREENS = ((6159.2, -135.7), (6251.5, 20.1), (6131.5, -75.8), (6178.3, -235.1), (6156.1, 91.9), (6308.9, -262.7))


def window(f, c, w, holes, h0=1.36, h1=3.42, lights=2, rise=None, seed=1, deep=0.2, **more):
    """Casements in a pale frame; the band of stone round the house is their sill."""
    g = shapely.box(c - w / 2, h0, c + w / 2, h1) if rise is None else arch_shape(c, w, h0, h1, rise)
    f.pane(c - w / 2, c + w / 2, h0, h1, -deep, mull=(lights, 3), bar=0.05, seed=seed, **(GLASS_ | more))
    for s in (c - w / 2, c + w / 2 - 0.09):
        f.blocks([(s, s + 0.09, h0, h1)], -deep + 0.07, -deep, faces="flr", fine=True, **CREAM)
    f.blocks([(c - w / 2, c + w / 2, h1 - 0.09, h1)] + [(c - 0.045, c + 0.045, h0, h1)] * (lights > 1), -deep + 0.07, -deep, faces="flrb", fine=True, **CREAM)
    holes.append(g)


def roofs(S, F, Y):
    b, d = S.main, S.fine
    P = lambda u, v, h: F.at(u, v, Y + h)
    p, q, t = P(-2.3, 1.0, R), P(7.0, 1.0, R), P(7.0, 4.3, R - 0.1)
    A, B, C, D = P(-7.7, -4.4, E), P(12.4, -4.4, E), P(12.4, 8.9, E), P(-7.7, 6.4, E)
    e = 4.55  # eaves of the little wing at the back
    r0, r1 = P(2.4, 1.2, 8.35), P(2.4, 8.3, 8.35)
    slopes = [(A, B, q, p), (D, A, p, p), (B, C, t, q), (D, p, q, P(7.0, 6.4, E)), (t, C, P(7.0, 8.9, E), t),
              (P(0.5, 10.0, e), P(0.5, 3.0, e), r0, r1), (P(4.3, 10.0, e), P(4.3, 3.0, e), r0, r1), (P(0.5, 10.0, e), P(4.3, 10.0, e), r1, r1)]
    facing(b, slopes, UP, **SLATE)
    for ring, y in (([(-7.7, -4.4), (12.4, -4.4), (12.4, 8.9), (4.3, 8.9), (4.3, 6.4), (-7.7, 6.4)], E), ([(0.5, 5.0), (4.3, 5.0), (4.3, 10.0), (0.5, 10.0)], e)):
        q_ = F.ring(*ring)
        walls(b, q_, Y + y - 0.17, Y + y, **CREAM)
        under(b, q_, Y + y - 0.17, **CREAM)
    for line in ([p, q, t], [r0, r1], [A, p, D], [B, q], [C, t], [P(0.5, 10.0, e), r1, P(4.3, 10.0, e)]):
        d.tube(np.array(line) + [0, 0.01, 0], 0.07, sides=5, color=(62, 66, 71), mat=MATTE)
    # Flat dormer at the back and a small one that looks at the course.
    box = F.rect(4.1, 3.0, 7.9, 8.75)
    walls(b, box, Y + E, Y + 6.85, color=(78, 80, 82), mat=WOOD)
    deck(b, box, Y + 6.78, Y + 6.95, 0.16, dict(color=(52, 54, 58), mat=MATTE), CREAM, CREAM)
    f = S.face(F(7.9, 8.75), F(4.1, 8.75), Y)
    for s in f.row(1.25):
        f.pane(s - 0.45, s + 0.45, 5.35, 6.55, 0.02, mull=(1, 2), bar=0.05, seed=9, **GLASS_)
        f.blocks([(s - 0.52, s - 0.45, 5.28, 6.62), (s + 0.45, s + 0.52, 5.28, 6.62), (s - 0.52, s + 0.52, 6.55, 6.62), (s - 0.52, s + 0.52, 5.28, 5.35)], 0.06, 0.0, fine=True, **CREAM)
    f = S.face(F(1.05, 7.35), F(1.05, 6.05), Y)
    f.wall(0, 1.3, 5.2, 6.75, **CREAM)
    f.pane(0.25, 1.05, 5.62, 6.5, 0.02, mull=(2, 2), bar=0.05, seed=9, **GLASS_)
    for v in (7.35, 6.05):
        facing(b, [P(1.05, v, 5.2), P(2.1, v, 5.2), P(2.1, v, 6.75), P(1.05, v, 6.75)], np.array(P(0, v - 6.7, 0)) - P(0, 0, 0), **SLATE)
    facing(b, [P(0.9, 7.48, 6.72), P(0.9, 5.92, 6.72), P(2.2, 5.92, 7.15), P(2.2, 7.48, 7.15)], UP, **SLATE)
    walls(d, F.ring((0.9, 5.92), (1.7, 5.92), (1.7, 7.48), (0.9, 7.48)), Y + 6.6, Y + 6.74, **CREAM)


def chimney(S, F, Y):
    b = S.main
    box = lambda e, y0, y1, **k: prism(b, F.rect(3.6 - e, -0.35 - e, 5.1 + e, 2.25 + e), Y + y0, Y + y1, bottom=True, **k)
    box(0.0, 5.0, 10.65, **WALL)
    box(0.07, 10.65, 10.82, **WALL)
    box(-0.14, 10.8, 12.35, **WALL)
    for i, (y0, y1) in enumerate(((12.35, 12.47), (12.47, 12.6), (12.6, 12.86))):
        box(-0.07 + 0.08 * i, y0, y1, **WALL)
    box(0.13, 12.86, 12.98, **CAST)
    for v in (-0.05, 0.6, 1.25, 1.9):
        prism(S.fine, F.rect(4.1, v - 0.18, 4.6, v + 0.18), Y + 12.9, Y + 13.12, color=(96, 60, 46), mat=MATTE)


def timbers(S, F, Y):
    """The half-timbered gable on the east side."""
    G = S.face(F(12.44, 1.55), F(12.44, 7.35), Y)  # stands on the eave, in front of the main roof
    m, base, top = G.L / 2, E - 0.05, 6.62
    G.sheet(shapely.Polygon([(0, base), (G.L, base), (m, top)]), 0.02, **CREAM)
    k = (top - base) / m
    roof = lambda s: base + (m - abs(s - m)) * k
    G.blocks([(0.0, G.L, base, base + 0.2)], 0.1, 0.02, faces="ftb", **TIMBER)
    y = base + 1.05
    G.blocks([(m - (top - y) / k, m + (top - y) / k, y, y + 0.14)], 0.08, 0.02, faces="ftb", **TIMBER)
    for s in (m - 1.95, m - 1.3, m - 0.62, m + 0.62, m + 1.3, m + 1.95):
        G.blocks([(s - 0.065, s + 0.065, base + 0.2, min(y, roof(s) - 0.05))], 0.08, 0.02, faces="flr", **TIMBER)
    for s in (m - 0.62, m, m + 0.62):
        G.blocks([(s - 0.06, s + 0.06, y + 0.14, roof(s) - 0.1)], 0.08, 0.02, faces="flr", **TIMBER)
    G.pane(m - 0.55, m + 0.55, y + 0.14, y + 0.95, 0.04, mull=(2, 1), bar=0.05, seed=9, **GLASS_)
    pitched(S.main, F, 7.4, 12.44, 1.55, 7.35, Y + E, Y + 6.66, vr=4.45, ends=0.42, eaves=0.18, roof=SLATE, trim=CREAM)


def porch(S, F, Y):
    """Gabled brick porch with sloping piers, an arch and a stone shield."""
    b, d = S.main, S.fine
    f = S.face(F(-1.25, -6.5), F(2.45, -6.5), Y)
    m = f.L / 2
    t = np.linspace(0, 1, 7)
    swoop = [(1.12 - 0.72 * a, 5.3 + 1.35 * a ** 1.7) for a in t]
    half = [(1.85, -1.0), (1.85, 0.4), (1.5, 4.5), (1.5, 5.12), (1.12, 5.12), *swoop, (0.4, 6.72), (0.0, 7.05)]
    shape = shapely.Polygon([(m + x, y) for x, y in half] + [(m - x, y) for x, y in half[-2::-1]])
    arch = arch_shape(m, 1.55, FLOOR, 3.62)
    f.cut(shape, [arch], 0.45, **WALL)
    g = shape.difference(arch)
    flatten(b, g, lambda q: f.at(q[:, 0], q[:, 1], -0.45), -f.away, turn=True, **WALL)
    edge(b, shape, lambda q, z: f.at(q[:, 0], q[:, 1], z), -0.45, 0.0, **WALL)
    f.sheet(arch_shape(m, 2.0, 2.85, 3.85).difference(arch_shape(m, 1.55, 2.0, 3.62)), 0.035, 0.0, color=(84, 50, 42), mat=MATTE)
    for s in (-1, 1):  # coping
        f.blocks([tuple(sorted((m + s * 1.08, m + s * 1.56))) + (5.1, 5.22)], 0.06, -0.51, **CAST)
        q = np.array([(m + s * x, y) for x, y in half[4:]])
        strip = shapely.LineString(q).buffer(0.055, cap_style="flat", join_style="mitre")
        f.sheet(strip, 0.06, -0.51, **CAST)
    f.sheet(shapely.Polygon([(m - 0.27, 5.05), (m + 0.27, 5.05), (m + 0.27, 5.6), (m, 5.92), (m - 0.27, 5.6)]), 0.07, 0.0, **CAST)
    f.sheet(shapely.Polygon([(m, 5.14), (m + 0.17, 5.35), (m + 0.17, 5.62), (m - 0.17, 5.62), (m - 0.17, 5.35)]), 0.1, 0.07, fine=True, **CAST)
    for a, c in (((2.15, -6.05), (2.15, -3.9)), ((-0.95, -3.9), (-0.95, -6.05))):
        g = S.face(F(*a), F(*c), Y)
        hole = arch_shape(g.L / 2, 1.25, 1.45, 3.3, 0.35)
        g.cut(shapely.box(0, -1.0, g.L, 4.2), [hole], 0.35, **WALL)
        flatten(b, shapely.box(0, FLOOR, g.L, 4.2).difference(hole), lambda q, g=g: g.at(q[:, 0], q[:, 1], -0.35), -g.away, turn=True, ao=0.7, **WALL)
        g.blocks([(g.L / 2 - 0.72, g.L / 2 + 0.72, 1.33, 1.45)], 0.06, -0.41, **CAST)
    c = np.array(F(0.6, -4.0)) + S.origin
    pitched(b, S.frame(*c, TURN + 90), -2.1, 4.6, -1.55, 1.55, Y + 4.05, Y + 6.5, ends=0.0, eaves=0.25, roof=SLATE, trim=CREAM)
    under(b, F.rect(-0.9, -6.1, 2.1, -3.9), Y + 4.1, color=(150, 140, 120), mat=PAINT)
    p = F(0.6, -5.2)
    d.tube([up(p, Y + 4.1), up(p, Y + 3.5)], 0.012, sides=4, **IRON)
    turned(d, p, [(0.05, Y + 3.18), (0.12, Y + 3.22), (0.14, Y + 3.48)], 6, color=(255, 206, 140), mat=LAMP, light=0.9, prog=WITH_LAMPS)
    turned(d, p, [(0.17, Y + 3.48), (0.03, Y + 3.62)], 6, **IRON)


def terrace(S, F, Y):
    """Laid out anew in 2022 and 2023: a paved court with low brick walls, round steps before the porch, beds and walks."""
    b, d = S.main, S.fine
    ring = [(-15.5, -4.75), (-14.2, -6.2), (-1.25, -6.2), (-1.25, -3.8), (-7.1, -3.8), (-7.1, 5.9), (-3.6, 5.9), (-3.6, 8.8), (-15.5, 8.8)]
    prism(b, F.ring(*ring), Y - 1.0, Y + FLOOR, top=PAVED, bottom=None, **WALL)
    lid(b, F.rect(-0.95, -6.5, 2.15, -3.8), Y + FLOOR + 0.02, color=(112, 78, 64), mat=BRICK)
    for line in ([(-3.6, 8.65), (-15.35, 8.65), (-15.35, -4.7), (-14.13, -6.05), (-1.35, -6.05)],):
        q = np.array([F(*p) for p in line])
        run(b, q[::-1], [(0.16, -0.05), (0.16, 0.42), (-0.16, 0.42), (-0.16, -0.05)], Y + FLOOR, **WALL)
        run(b, q[::-1], [(0.0, 0.42), (0.21, 0.42), (0.21, 0.5), (-0.21, 0.5), (-0.21, 0.42), (0.0, 0.42)], Y + FLOOR, **CAST)
    for i in range(5):  # round steps
        turned(b, F(0.6, -6.5), [(2.5 + 0.36 * i, Y - 0.8), (2.5 + 0.36 * i, Y + FLOOR - 0.17 * i), (0.0, Y + FLOOR - 0.17 * i)], 28, 180 + TURN, 360 + TURN, **(PAVED | dict(mat=MATTE)))
    lay = lambda q, lift, **k: carpet(b, F.ring(*q), S.origin, lift, 4.0, **k)
    a = np.radians(np.linspace(180, 360, 25))
    moon = np.stack([0.6 + 5.3 * np.cos(a), -6.6 + 5.3 * np.sin(a)], 1)
    lay([(-20.0, -7.9), (-20.2, -10.2), (-3.2, -10.2), *moon[7:18], (4.6, -10.0), (16.0, -10.0), (16.0, -7.7), (5.6, -7.6), (4.2, -6.6), (-3.2, -6.6), (-4.6, -7.9)], 0.09, rim=True, **PAVED)
    lay([(8.6, -7.0), (16.2, -7.0), (17.4, -4.2), (15.6, -4.6), (8.6, -4.9)], 0.09, rim=True, **PAVED)
    lay([(-0.9, -11.7), (2.1, -11.7), (2.1, -17.7), (-0.9, -17.7)], 0.07, rim=True, color=(118, 80, 68), mat=BRICK)
    lay([(-4.4, 9.2), (1.9, 9.8), (1.9, 12.1), (-2.0, 12.1), (-4.0, 11.0)], 0.08, rim=True, **PAVED)
    r = np.random.default_rng(1926)
    for u0, v0, u1, v1, n in ((-14.0, -7.7, -4.6, -6.4, 17), (-15.0, 8.95, -5.4, 10.8, 18), (4.4, -7.3, 8.4, -4.7, 12), (8.6, -4.8, 12.3, -4.1, 8), (12.3, -3.8, 13.4, 8.4, 12)):
        lay([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], 0.06, **MULCH)
        for u, v, k in zip(r.uniform(u0 + 0.4, u1 - 0.4, n), r.uniform(v0 + 0.35, v1 - 0.35, n), r.uniform(0.26, 0.5, n)):
            p = F(u, v)
            y = float(S.ground(p)) + 0.05
            g = np.array([[50, 66, 40], [62, 74, 44], [92, 84, 52]][r.integers(3)]) * r.uniform(0.85, 1.1)
            shrub(d, p, y, k, k * 1.6, int(1e4 * k), tuple(g), 34, 1.2)
    for u, v in ((-13.0, 6.2), (-12.8, 2.4), (-13.0, -1.6), (-9.0, 7.4), (-9.6, -5.0)):  # iron tables and chairs
        c = F(u, v)
        turned(d, c, [(0.02, Y + FLOOR + 0.7), (0.46, Y + FLOOR + 0.7), (0.46, Y + FLOOR + 0.73), (0.0, Y + FLOOR + 0.73)], 12, **IRON)
        d.tube([up(c, Y + FLOOR), up(c, Y + FLOOR + 0.7)], 0.035, sides=5, **IRON)
        for k in range(4):
            z = np.radians(k * 90 + 20 + u * 17)
            o = np.array(c) + 0.82 * np.array([np.cos(z), np.sin(z)])
            d.box(up(o, Y + FLOOR + 0.44), (0.42, 0.03, 0.42), yaw=np.pi / 2 - z, **IRON)
            e = np.array(c) + 1.02 * np.array([np.cos(z), np.sin(z)])
            d.box(up(e, Y + FLOOR + 0.66), (0.4, 0.42, 0.025), yaw=np.pi / 2 - z, **IRON)
            for s in (-1, 1):
                for o_ in (o, e):
                    q = np.array(o_) + 0.18 * s * np.array([-np.sin(z), np.cos(z)])
                    d.tube([up(q, Y + FLOOR), up(q, Y + FLOOR + 0.44)], 0.012, sides=3, **IRON)


def build(S):
    F = S.frame(6254, -149, TURN)
    Y = 81.65 - NAVD
    b, d = S.on(Y)
    ring = F.ring((-7.2, -3.9), (12.0, -3.9), (12.0, 8.5), (4.2, 8.5), (4.2, 9.6), (0.9, 9.6), (0.9, 5.95), (-7.2, 5.95))
    south, east, shop, _, end, door, north, west = S.faces(ring, Y)
    tops = {id(end): 4.5, id(door): 4.5}
    plan = {id(f): [] for f in (south, east, shop, end, door, north, west)}
    for u, w, n in ((6.55, 1.35, 2), (9.75, 0.95, 1), (-3.2, 1.9, 3), (-5.9, 0.95, 1), (3.7, 0.95, 1)):
        window(south, u + 7.2, w, plan[id(south)], lights=n, seed=2 + n)
    for v, w in ((-2.3, 0.95), (0.4, 0.95), (3.1, 1.1), (5.85, 1.1)):
        window(east, v + 3.9, w, plan[id(east)], lights=1, seed=3)
    for s, w in ((1.5, 1.5), (6.3, 1.5)):
        window(shop, s, w, plan[id(shop)], seed=5)
    window(end, 1.65, 1.35, plan[id(end)], seed=6)
    window(door, 0.95, 0.8, plan[id(door)], lights=1, seed=6)
    for s in (4.5, 6.8):
        window(north, s, 1.35, plan[id(north)], seed=7)
    for f, s, w, rise in ((west, 2.0, 1.75, None), (west, 4.9, 1.75, None), (west, 7.8, 1.75, None), (shop, 3.9, 1.7, None), (north, 1.8, 1.0, None), (door, 2.65, 1.05, 0.5), (south, 7.8, 1.15, 0.55)):
        # glazed doors at terrace height
        h = FLOOR if f in (west, north, south) else 0.25
        window(f, s, w, plan[id(f)], h, h + (2.4 if rise is None else 2.55), lights=2 if w > 1.2 else 1, rise=rise, seed=8, deep=0.24, blinds=0.0)
    for f in (south, east, shop, end, door, north, west):
        f.cut(shapely.box(0, -1.6, f.L, tops.get(id(f), E)), plan[id(f)], 0.24, **WALL)
        doors = [g.bounds for g in plan[id(f)] if g.bounds[1] < 1.3]
        g = shapely.box(0, 1.22, f.L, 1.36).difference(shapely.union_all([shapely.box(q[0], 0, q[2], 5) for q in doors]) if doors else shapely.Polygon())
        f.blocks([(p.bounds[0], p.bounds[2], 1.22, 1.36) for p in getattr(g, "geoms", [g]) if not p.is_empty], 0.06, 0.0, faces="flrtb", **CAST)
    S.face(F(4.2, 8.5), F(4.2, 9.6), Y).wall(0, 1.1, -1.5, 4.5, **WALL)
    roofs(S, F, Y)
    chimney(S, F, Y)
    timbers(S, F, Y)
    porch(S, F, Y)
    terrace(S, F, Y)
    # Awnings: over the terrace, the golf shop and two doors.
    for f, s0, s1, h, out, drop in ((west, 0.4, 9.5, 3.62, 2.65, 0.62), (shop, 0.1, 7.7, 3.55, 2.55, 0.6), (north, 0.5, 3.1, 3.6, 1.7, 0.62), (south, 3.0, 5.0, 3.72, 0.95, 0.42)):
        f.awning(s0, s1, h, out, drop, CANVAS, 0.2)
        if out > 2:
            for s in np.linspace(s0 + 0.08, s1 - 0.08, 4):
                q = f.plan(s, out - 0.05)
                d.tube([up(q, float(S.ground(q))), up(q, Y + h - drop)], 0.03, sides=5, **IRON)
    for f, s in ((shop, 2.75), (shop, 5.05), (north, 0.95), (door, 1.75), (west, 3.45), (west, 6.35)):
        q = f.plan(s, 0.14)
        f.blocks([(s - 0.04, s + 0.04, 2.5, 2.75)], 0.12, 0.0, fine=True, **IRON)
        lamp(d, q, Y + 2.85, 0.1, 0.8)
    for e, n in GREENS:  # pins
        q = np.array([e, n], float) - S.origin
        y = float(S.ground(q))
        b.tube([up(q, y - 0.1), up(q, y + 2.15)], 0.012, sides=4, color=(214, 206, 120), mat=PAINT)
        flag(b, q, y + 2.13, 0.5, 0.34, 2.4 + e * 0.01, stripes=((214, 214, 210), (214, 214, 210)), canton=(214, 214, 210))
    S.place("overton-golf", "Overton Park golf clubhouse", "The Abe Goodman clubhouse, built of brick in 1926. The park's nine-hole course was laid out anew in 2022, and work to restore the house began in the same year.",
            F.ring((-15.6, -6.3), (12.6, -6.3), (12.6, 11.2), (-15.6, 8.9)), Y, Y + 13.1)
