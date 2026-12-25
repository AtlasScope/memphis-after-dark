"""The Egyptian gate of the Memphis Zoo of 1990 with its Avenue of the Animals.

Plan and heights from the lidar of 2017 and the aerial photograph of 2025, proportions from three photographs. The
painted signs, figures and animals are drawn afresh in the manner of the originals, they are not copies.
"""
from .kit import *  # noqa: F403

Y = 79.4 - NAVD
SAND = dict(color=(158, 131, 101), mat=MATTE)
SAND2 = dict(color=(146, 119, 90), mat=MATTE)
CAP = dict(color=(168, 143, 112), mat=MATTE)
GREY = dict(color=(142, 135, 122), mat=CONCRETE)
WHITE = dict(color=(170, 166, 154), mat=PAINT)
POLE = dict(color=(118, 40, 32), mat=PAINT)
JADE = dict(color=(48, 132, 112), mat=PAINT)
RED, TEAL, GOLD, INK, BLUE, PALE = (118, 42, 33), (44, 124, 106), (190, 150, 66), (48, 38, 32), (52, 92, 122), (206, 202, 190)
MIX = (RED, TEAL, GOLD, INK, RED, TEAL)
TOP, LEAN = 11.25, 0.128  # height of the pylons below the cornice, how far the fronts lean back per metre
WEST, EAST = (-28.0, 7.05, -7.75, 35.5), (6.75, 7.05, 27.6, 35.5)  # the houses behind the gate


class Lean(Face):
    """A front that leans back with the batter of the pylons."""

    def at(self, s, h, out=0.0):
        return super().at(s, h, np.asarray(out, float) - LEAN * np.asarray(h, float))


def soft(points, step=6.0):
    """A closed outline through control points in hundredths, feet flat on the ground."""
    g = shapely.Polygon(smooth(np.asarray(points, float), step, closed=True)).buffer(0)
    g = g.intersection(shapely.box(-50, 0, 260, 200))
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda q: q.area)
    return shapely.affinity.scale(g.simplify(0.5), 0.01, 0.01, origin=(0, 0))


# Outlines of animals looking to the right, one unit per metre of a metre-high beast; second entry: legs of the far side.
ANIMALS = {
    "crocodile": (soft([(-4, 38), (3, 29), (10, 20), (22, 14), (40, 15), (60, 20), (84, 24), (110, 22), (126, 23), (140, 19), (156, 14), (170, 11), (172, 7), (156, 5), (140, 5), (128, 4), (123, -2), (112, -2), (109, 5), (90, 4), (70, 4), (65, -2), (54, -2), (51, 5), (36, 5), (20, 7), (8, 13), (0, 23)]), None),
    "gorilla": (soft([(20, -3), (15, 14), (13, 30), (18, 46), (28, 60), (42, 73), (56, 83), (66, 91), (75, 98), (85, 98), (93, 92), (95, 84), (99, 76), (97, 68), (91, 64), (94, 54), (98, 40), (101, 22), (104, 8), (112, -2), (93, -2), (88, 12), (84, 28), (78, 40), (68, 41), (56, 35), (47, 30), (44, 18), (46, 7), (53, -2)]),
                soft([(56, -3), (52, 16), (54, 34), (66, 38), (64, 18), (70, -3)])),
    "hippopotamus": (soft([(12, -4), (11, 20), (7, 38), (9, 58), (18, 74), (34, 82), (56, 84), (78, 81), (94, 78), (99, 85), (105, 80), (114, 76), (124, 70), (134, 66), (140, 58), (137, 46), (128, 40), (116, 40), (106, 38), (100, 30), (99, 14), (99, -4), (84, -4), (83, 14), (77, 22), (60, 19), (42, 20), (32, 20), (29, 10), (29, -4)]),
                     soft([(36, -4), (37, 12), (42, 26), (54, 26), (51, 12), (52, -4)]).union(soft([(66, -4), (66, 12), (68, 28), (82, 28), (80, 12), (81, -4)]))),
    "elephant": (soft([(18, -4), (17, 18), (14, 35), (8, 48), (7, 62), (13, 77), (25, 87), (41, 92), (58, 93), (74, 90), (84, 88), (92, 94), (102, 93), (110, 87), (115, 77), (118, 66), (124, 60), (132, 62), (138, 70), (141, 80), (143, 91), (149, 90), (148, 78), (144, 64), (137, 53), (127, 49), (118, 51), (112, 54), (106, 50), (100, 48), (98, 40), (99, 28), (100, 12), (100, -4), (84, -4), (84, 14), (82, 28), (77, 36), (64, 34), (50, 35), (43, 36), (38, 26), (37, 12), (37, -4)]),
                 soft([(44, -4), (43, 16), (46, 40), (60, 40), (59, 16), (61, -4)]).union(soft([(66, -4), (67, 16), (68, 40), (82, 40), (80, 16), (82, -4)]))),
    "rhinoceros": (soft([(14, -4), (13, 20), (8, 38), (11, 56), (22, 68), (42, 73), (62, 72), (78, 76), (90, 72), (100, 66), (106, 73), (111, 62), (122, 55), (131, 52), (139, 70), (142, 51), (145, 42), (138, 34), (124, 34), (112, 36), (103, 36), (98, 26), (97, 12), (97, -4), (82, -4), (82, 14), (76, 24), (56, 22), (39, 24), (32, 14), (31, -4)]),
                   soft([(38, -4), (39, 14), (42, 28), (54, 28), (52, 14), (54, -4)]).union(soft([(64, -4), (64, 14), (66, 28), (78, 28), (76, 14), (78, -4)]))),
    "lion": (shapely.union_all([soft([(20, -4), (16, 16), (10, 32), (8, 50), (12, 62), (24, 68), (44, 66), (64, 66), (75, 71), (80, 83), (90, 91), (102, 91), (110, 85), (114, 76), (122, 70), (122, 62), (114, 58), (109, 51), (106, 43), (108, 30), (112, 14), (119, -2), (104, -2), (98, 14), (92, 28), (84, 36), (62, 34), (43, 36), (36, 26), (34, 12), (37, -2)]),
                                 shapely.LineString([(0.1, 0.58), (0.0, 0.5), (-0.06, 0.36), (-0.05, 0.2)]).buffer(0.022, quad_segs=2), shapely.Point(-0.06, 0.17).buffer(0.045, quad_segs=2)]),
             soft([(42, -2), (42, 14), (46, 38), (58, 38), (54, 14), (57, -2)]).union(soft([(76, -2), (80, 16), (80, 38), (92, 38), (91, 16), (90, -2)]))),
}


def signs():
    """Small signs in the manner of hieroglyphs, each within one unit; returns shapes."""
    L = lambda *p, w=0.05: shapely.LineString(p).buffer(w, quad_segs=1)
    P = shapely.Polygon
    U = shapely.union_all
    dot = lambda x, y, r, q=2: shapely.Point(x, y).buffer(r, quad_segs=q)
    lens = P([(0, 0.5), (0.25, 0.66), (0.5, 0.71), (0.75, 0.66), (1, 0.5), (0.75, 0.36), (0.5, 0.31), (0.25, 0.36)])
    bird = P([(0.08, 0.12), (0.36, 0.36), (0.42, 0.66), (0.5, 0.88), (0.64, 0.97), (0.76, 0.9), (0.92, 0.8), (0.77, 0.78), (0.76, 0.56), (0.66, 0.36), (0.5, 0.26), (0.3, 0.18)])
    return [
        U([bird, L((0.55, 0.28), (0.55, 0.03), (0.72, 0.03), w=0.028)]),
        U([dot(0.5, 0.78, 0.2), P([(0.3, 0.72), (0.7, 0.72), (0.78, 0.4), (0.62, 0.12), (0.34, 0.12), (0.24, 0.42)]), L((0.42, 0.12), (0.42, 0.0), w=0.03), L((0.58, 0.12), (0.58, 0.0), w=0.03)]),
        L((0.0, 0.35), (0.12, 0.6), (0.25, 0.35), (0.38, 0.6), (0.5, 0.35), (0.62, 0.6), (0.75, 0.35), (0.88, 0.6), (1.0, 0.35), w=0.055),
        lens.difference(dot(0.5, 0.51, 0.1, 1)),
        U([P([(0.4, 0.02), (0.6, 0.02), (0.62, 0.45), (0.6, 0.8), (0.5, 0.98), (0.4, 0.8), (0.38, 0.45)])]),
        U([dot(0.5, 0.74, 0.22).difference(dot(0.5, 0.74, 0.11, 1)), P([(0.44, 0.0), (0.56, 0.0), (0.54, 0.56), (0.46, 0.56)]), P([(0.18, 0.36), (0.82, 0.36), (0.82, 0.5), (0.18, 0.5)])]),
        dot(0.5, 0.5, 0.3).difference(dot(0.5, 0.5, 0.15, 1)),
        P([(0.1, 0.3), (0.9, 0.3), (0.84, 0.52), (0.68, 0.68), (0.5, 0.73), (0.32, 0.68), (0.16, 0.52)]),
        L((0.02, 0.3), (0.2, 0.46), (0.42, 0.3), (0.66, 0.44), (0.86, 0.66), (0.98, 0.58), w=0.06),
        P([(0.2, 0.0), (0.8, 0.0), (0.8, 0.14), (0.46, 0.16), (0.5, 0.95), (0.26, 0.95), (0.3, 0.2)]),
        U([dot(0.52, 0.84, 0.12), P([(0.4, 0.72), (0.64, 0.72), (0.68, 0.36), (0.9, 0.3), (0.88, 0.1), (0.2, 0.1), (0.24, 0.3)]), L((0.6, 0.62), (0.86, 0.66), w=0.04)]),
        P([(0.05, 0.32), (0.95, 0.32), (0.95, 0.46), (0.7, 0.46), (0.7, 0.62), (0.58, 0.62), (0.58, 0.46), (0.05, 0.46)]),
    ]


SIGNS = signs()


def write(f, s0, s1, h, size, seed, step=None, out=0.03, upright=False):
    """A row (or, upright, a column) of painted signs."""
    r = np.random.default_rng(seed)
    step = step or size * 1.12
    x = s0
    while x + size <= s1 + 1e-6:
        g = SIGNS[r.integers(len(SIGNS))]
        if r.random() < 0.5:
            g = shapely.affinity.scale(g, -1, 1, origin=(0.5, 0.5))
        k = size * r.uniform(0.85, 1.0)
        a, c = (h, x) if upright else (x, h)
        f.sheet(shapely.affinity.affine_transform(g, [k, 0, 0, k, a + (size - k) / 2, c]), out, fine=True, color=np.array(MIX[r.integers(len(MIX))]) * r.uniform(0.9, 1.1), mat=MATTE)
        x += step


def figures(f, s, h, tall, flip):
    """Queen, king and a bird-headed god with a staff, painted flat; s: middle of the group."""
    P = shapely.Polygon
    L = lambda *p, w=0.05: shapely.LineString(p).buffer(w, quad_segs=1, cap_style="flat")
    skin_, pale = (112, 52, 36), (150, 108, 72)

    def person(x, body, dress, crown, look=1):
        k = lambda *p: [(x + look * a, c) for a, c in p]
        out = [(P(k((-0.13, 1.16), (0.17, 1.16), (0.1, 0.86), (-0.06, 0.86))), body), (P(k((-0.05, 1.16), (0.05, 1.16), (0.05, 1.27), (-0.04, 1.27))), body),
               (P(k((-0.07, 1.25), (0.07, 1.25), (0.13, 1.33), (0.06, 1.42), (-0.08, 1.41))), body)]
        if dress == "long":
            out.append((P(k((-0.09, 1.08), (0.12, 1.08), (0.09, 0.86), (0.13, 0.6), (0.12, 0.06), (-0.12, 0.06), (-0.1, 0.6), (-0.06, 0.86))), PALE))
            out.append((P(k((-0.12, 0.06), (0.2, 0.06), (0.2, 0.0), (-0.12, 0.0))), body))
        else:
            out += [(P(k((-0.1, 0.62), (0.0, 0.62), (-0.03, 0.05), (0.08, 0.0), (-0.12, 0.0))), body), (P(k((0.05, 0.62), (0.17, 0.62), (0.2, 0.05), (0.33, 0.0), (0.11, 0.0))), body),
                    (P(k((-0.09, 0.9), (0.11, 0.9), (0.24, 0.52), (-0.13, 0.56))), PALE), (P(k((-0.09, 0.93), (0.12, 0.93), (0.12, 0.88), (-0.09, 0.88))), GOLD)]
        out.append((P(k((-0.13, 1.16), (0.17, 1.16), (0.11, 1.08), (-0.08, 1.08))), TEAL))
        out += [(L(*k((0.12, 1.12), (0.27, 0.95), (0.42, 1.08)), w=0.032), body), (L(*k((-0.1, 1.12), (-0.13, 0.9), (0.02, 0.76)), w=0.032), body)]
        return out + [(P(k(*c)), col) for c, col in crown]

    group = person(-1.0, pale, "long", [([(-0.12, 1.2), (-0.02, 1.28), (0.0, 1.4), (0.08, 1.42), (0.02, 1.52), (-0.13, 1.46)], BLUE), ([(-0.05, 1.5), (0.03, 1.5), (0.07, 1.86), (-0.01, 1.92), (-0.08, 1.84)], TEAL)])
    group += person(-0.35, skin_, "kilt", [([(-0.1, 1.38), (0.09, 1.38), (0.05, 1.52), (0.02, 1.98), (-0.06, 2.0), (-0.1, 1.6)], GOLD), ([(-0.11, 1.36), (0.1, 1.36), (0.1, 1.42), (-0.11, 1.42)], RED)])
    group += person(1.0, skin_, "kilt", [([(0.02, 1.36), (0.2, 1.3), (0.06, 1.28)], GOLD), ([(-0.12, 1.2), (0.0, 1.26), (0.0, 1.44), (-0.12, 1.42)], TEAL), ([(-0.14, 1.52), (0.0, 1.46), (0.16, 1.52), (0.08, 1.7), (0.0, 1.62), (-0.07, 1.7)], GOLD)], -1)
    group += [(shapely.box(0.27, 0.0, 0.3, 1.5), GOLD), (P([(0.22, 1.5), (0.36, 1.5), (0.4, 1.62), (0.28, 1.58)]), GOLD)]
    k = tall / 2.0
    for i, (g, c) in enumerate(group):
        g = g.buffer(0) if not g.is_valid else g
        f.sheet(shapely.affinity.affine_transform(g, [k * flip, 0, 0, k, s, h]), 0.03 + 0.004 * (i % 14), fine=True, color=c, mat=MATTE)
    for x in (0.12, 0.44, 0.62):
        a, c = s + flip * k * x, h + tall * 0.1
        write(f, c, c + tall * 0.62, min(a, a - flip * 0.3), 0.26, int(17 + 50 * x), 0.33, upright=True)


def herd(f, s0, s1, h, high, which, color, seed=0):
    """A row of the same animal, one behind the other."""
    g = ANIMALS[which][0].simplify(0.03)
    x0, _, x1, y1 = g.bounds
    k = high / y1
    n = max(2, int((s1 - s0) / ((x1 - x0) * k * 0.72)))
    step = (s1 - s0 - (x1 - x0) * k) / (n - 1)
    for i in range(n):
        f.sheet(shapely.affinity.affine_transform(g, [k, 0, 0, k, s0 + i * step - x0 * k, h]), 0.025 + 0.005 * i, fine=True, color=np.array(color) * (0.9 + 0.12 * (i % 2)), mat=MATTE)


def lines(f, s0, s1, H, fine=True):
    """Cut joints between the pictures, drawn as thin dark bands."""
    f.blocks([(s0, s1, h - 0.02, h + 0.02) for h in H], 0.02, 0.0, faces="f", fine=fine, color=(104, 84, 64), mat=MATTE)


def pylon(S, Z, u0, u1, flip):
    """One tower with sloping sides; flip: 1 when its outer end is on the left."""
    b, d = S.main, S.fine
    side = 0.2 * TOP
    outer, inner = (u0, u1) if flip > 0 else (u1, u0)
    v0, v1 = -1.0, 3.7
    lo = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    t0, t1 = u0 + side * 0.6, u1 - side * 0.6
    hi = [(t0, v0 + LEAN * TOP), (t1, v0 + LEAN * TOP), (t1, v1 - LEAN * TOP), (t0, v1 - LEAN * TOP)]
    base = [(p[0] + (p[0] - q[0]) * 1.2 / TOP, p[1] + (p[1] - q[1]) * 1.2 / TOP) for p, q in zip(lo, hi)]
    f = Lean(S.main, S.fine, Z(u0, v0), Z(u1, v0), Y, S.close)
    # The front with its low service door near the gate.
    m = (inner - flip * 3.6) - u0
    g = shapely.Polygon([(-0.24, -1.2), (u1 - u0 + 0.24, -1.2), (t1 - u0, TOP), (t0 - u0, TOP)])
    f.cut(g, [shapely.box(m - 0.62, 0.0, m + 0.62, 2.35)], depth=0.6, **SAND, light=0.0011, prog=WITH_LAMPS)
    f.blocks([(m - 0.62, m + 0.62, 0.0, 2.35)], -0.6, faces="f", color=(32, 30, 28), mat=PAINT)
    P = lambda q, h: Z.at(q[0], q[1], Y + h)
    n = np.array(Z.at(0, 1, 0)) - np.array(Z.at(0, 0, 0))
    r = np.array(Z.at(1, 0, 0)) - np.array(Z.at(0, 0, 0))
    for i, j, toward in ((1, 2, r), (2, 3, n), (3, 0, -r)):
        facing(b, [P(base[i], -1.2), P(base[j], -1.2), P(hi[j], TOP), P(hi[i], TOP)], toward, **SAND)
    ring = [Z(*q) for q in hi]
    run(b, ring, [(0.0, 0.0), (0.1, 0.03), (0.14, 0.1), (0.1, 0.17), (0.02, 0.2), (0.05, 0.42), (0.16, 0.62), (0.42, 0.74), (0.42, 0.95), (0.0, 0.95)], Y + TOP, closed=True, **CAP)
    lid(b, ring, Y + TOP + 0.9, color=(150, 142, 130), mat=MATTE)
    q = [(s, s + 0.2, TOP + 0.34, TOP + 0.62) for s in f.row(0.42, t0 - u0, t1 - u0)]
    f.blocks(q, 0.34, 0.1, faces="flr", fine=True, **SAND2)
    # Pictures: two rows of signs under the cornice, the figures at the outer end, rows of animals towards the gate.
    a, c = t0 - u0 + 0.35, t1 - u0 - 0.35
    lines(f, a, c, (11.0, 10.2, 9.35))
    write(f, a + 0.1, c, 10.3, 0.62, 3 if flip > 0 else 4)
    write(f, a + 0.1, c, 9.48, 0.62, 5 if flip > 0 else 6)
    L = u1 - u0
    X = lambda s: s if flip > 0 else L - s  # counted from the outer end
    rng = lambda p, q: (min(X(p), X(q)), max(X(p), X(q)))
    s0, s1 = rng(1.75, 13.6)
    lines(f, s0, s1, (7.55, 3.3, 2.75, 2.2))
    figures(f, X(4.1), 3.4, 3.9, flip)
    for row, (which, color) in enumerate((("gorilla", INK), ("lion", GOLD), ("hippopotamus", RED), ("crocodile", TEAL), ("elephant", INK))):
        for p, q in ((7.5, 9.6), (10.9, 12.6)):
            i, j = rng(p, q)
            herd(f, i, j, 3.45 + 0.82 * (4 - row), 0.62 if which != "crocodile" else 0.32, which, color)
    write(f, s0 + 0.1, s1, 2.82, 0.42, 9, 0.52)
    write(f, s0 + 0.1, s1, 2.28, 0.4, 10, 0.52)
    # Red flagpoles standing free before the wall on jade brackets.
    for s in (X(10.2), X(14.35)):
        o = 0.75
        p = f.plan(s, o)
        post(b, p, Y - 0.3, Y + 16.6, 0.105, 8, **POLE)
        ball(b, p, Y + 16.75, 0.2, 8, 6, color=(200, 170, 90), mat=METAL)
        top = f.at(s, 9.0, 0.0)
        b.box((np.array(up(p, Y + 9.0)) + top) / 2 * [1, 1, 1], (0.75, 0.26, 0.42), yaw=Z.heading, **JADE)
        b.beam(np.array(up(p, Y + 9.0)), top, 0.16, 0.2, **JADE)
        turned(d, p, [(0.2, Y - 0.1), (0.2, Y + 0.3), (0.13, Y + 0.4)], 8, **GREY)
    return f


def gate(S, Z):
    """The lower wall between the towers with its three portals."""
    b, d = S.main, S.fine
    f = S.face(Z(-8.8, -0.6), Z(8.0, -0.6), Y)
    M, H = f.L / 2, 7.55
    doors = [M - 4.65, M, M + 4.65]
    holes = [shapely.box(x - 1.32, -1.2, x + 1.32, 5.75) for x in doors]
    f.cut(shapely.box(0, -1.2, f.L, H), holes, depth=3.4, **SAND, light=0.0014, prog=WITH_LAMPS)
    k = S.face(Z(8.0, 2.95), Z(-8.8, 2.95), Y)
    k.cut(shapely.box(0, -1.2, k.L, H), [shapely.box(k.L - x - 1.32, -1.2, k.L - x + 1.32, 5.75) for x in doors], depth=0.05, **SAND)
    r = [Z(-8.8, -0.6), Z(8.0, -0.6), Z(8.0, 2.95), Z(-8.8, 2.95)]
    run(b, r[:2], [(0.0, 0.0), (0.09, 0.03), (0.12, 0.09), (0.09, 0.15), (0.02, 0.18), (0.05, 0.36), (0.14, 0.52), (0.36, 0.62), (0.36, 0.78), (0.0, 0.78)], Y + H, **CAP)
    run(b, r[2:], [(0.0, 0.0), (0.05, 0.36), (0.36, 0.62), (0.36, 0.78), (0.0, 0.78)], Y + H, **CAP)
    lid(b, r, Y + H + 0.74, color=(150, 142, 130), mat=MATTE)
    f.blocks([(s, s + 0.19, H + 0.3, H + 0.54) for s in f.row(0.4)], 0.29, 0.08, faces="flr", fine=True, **SAND2)
    f.text("MEMPHIS ZOO AND AQUARIUM", M, 6.62, 0.42, 0.02, "cabin", fine=False, wide=9.6, weight=700, depth=0.03, spacing=0.05, color=(84, 130, 142), mat=PAINT, curve=2)
    # Signs over and between the portals, wings of the protecting vultures in the upper corners.
    lines(f, 0.5, f.L - 0.5, (7.4, 6.45, 1.55))
    write(f, 3.6, f.L - 3.6, 5.95, 0.4, 21, 0.5)
    for i, x in enumerate((0.75, 1.55, M - 2.95, M - 2.05, M + 1.65, M + 2.5, f.L - 2.05, f.L - 1.25)):
        write(f, 1.7, 5.7, x, 0.55, 30 + i, 0.64, upright=True)
    for s, k in ((0.55, 1), (f.L - 0.55, -1)):
        for j in range(7):
            y = 7.3 - 0.13 * j
            reach_ = 2.9 - 0.3 * j
            g = shapely.Polygon([(s, y), (s + k * reach_, y - 0.03), (s + k * (reach_ - 0.15), y - 0.12), (s, y - 0.12)])
            f.sheet(g, 0.03 + 0.004 * j, fine=True, color=(TEAL, GOLD, BLUE)[j % 3], mat=MATTE)
        f.sheet(shapely.Polygon([(s, 7.3), (s + k * 0.55, 7.0), (s + k * 0.5, 6.4), (s, 6.1)]), 0.07, fine=True, color=TEAL, mat=MATTE)
    # Jade gates, folded open during the day, closed on Christmas Eve.
    for x in doors:
        f.blocks([(x - 1.32, x + 1.32, h, h + 0.09) for h in (0.12, 1.5, 2.55)] + [(x + s - 0.05, x + s + 0.05, 0.05, 2.7) for s in (-1.27, -0.05, 0.05, 1.27)], -0.9, -0.98, faces="flrtb", **JADE)
        s = x - 1.2 + np.arange(20) * 0.1265
        f.blocks([(q - 0.014, q + 0.014, 0.2, 2.56) for q in s], -0.92, -0.95, faces="flr", fine=True, **JADE)
    for x in doors:
        S.close.box(f.at(x, 5.7, -1.7), (0.4, 0.08, 0.4), yaw=Z.heading, color=(255, 214, 160), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    for x in (M - 6.9, M + 6.9):
        f.blocks([(x - 0.45, x + 0.45, 0.95, 1.5)], 0.06, 0.0, fine=True, color=(96, 78, 52), mat=METAL)


def animals(S, Z):
    """White cut-out beasts on concrete plinths, six on either side of the way to the gate, all looking to its middle."""
    b, d = S.main, S.fine
    order = (("crocodile", 1.05), ("gorilla", 2.25), ("hippopotamus", 2.2), ("elephant", 3.2), ("rhinoceros", 2.25), ("lion", 2.35))
    for s, u in ((1, -11.5), (-1, 10.7)):
        for k, (which, high) in enumerate(order):
            v = -7.4 - 6.0 * k
            y = S.ground(Z(u, v))
            near, far = ANIMALS[which]
            x0, _, x1, y1 = near.bounds
            g = high / y1
            L = max((x1 - x0) * g + 0.5, 3.4)
            P = lambda a, c, h: Z.at(u + a, v + c, y + h)
            rows = [(L / 2 + 0.3, 0.85, -0.5), (L / 2 + 0.3, 0.85, 0.12), (L / 2 + 0.05, 0.62, 0.62), (L / 2 + 0.2, 0.74, 0.72), (L / 2 + 0.2, 0.74, 0.88)]
            for (a0, c0, h0), (a1, c1, h1) in zip(rows, rows[1:]):
                q0, q1 = ([P(-a, -c, h), P(a, -c, h), P(a, c, h), P(-a, c, h)] for a, c, h in ((a0, c0, h0), (a1, c1, h1)))
                for i in range(4):
                    j = (i + 1) % 4
                    mid = np.array(P(0, 0, h0))
                    facing(b, [q0[i], q0[j], q1[j], q1[i]], (np.array(q0[i]) + q0[j]) / 2 - mid, **GREY)
            a, c, h = rows[-1]
            facing(b, [P(-a, -c, h), P(a, -c, h), P(a, c, h), P(-a, c, h)], UP, **GREY)
            right = (np.array(Z.at(s, 0, 0)) - np.array(Z.at(0, 0, 0)))
            m = (x0 + x1) / 2
            put = lambda shape: shapely.affinity.affine_transform(shape, [g, 0, 0, g, -m * g, 0])
            out = np.cross(right, UP)
            at = np.array(P(0, 0, 0.86))
            plate(b, put(near), at + out * 0.02, right, depth=0.2, side=dict(ao=0.85), back=True, **WHITE)
            if far is not None:
                plate(b, put(far), at - out * 0.2, right, depth=0.2, side=dict(ao=0.8), back=True, **WHITE)
            if which == "elephant":
                ear = soft([(76, 86), (90, 88), (97, 76), (94, 60), (86, 52), (77, 58), (72, 72)])
                tusk = shapely.LineString([(1.06, 0.56), (1.16, 0.46), (1.27, 0.47)]).buffer(0.02, quad_segs=2)
                for z in (0.22, -0.28):
                    plate(b, put(ear), at + out * z, right, depth=0.08, side=dict(ao=0.85), back=True, **WHITE)
                    plate(d, put(tusk), at + out * z, right, depth=0.06, side=dict(ao=0.85), back=True, **WHITE)
            eye = {"crocodile": (1.28, 0.2), "gorilla": (0.9, 0.86), "hippopotamus": (1.12, 0.7), "elephant": (1.05, 0.78), "rhinoceros": (1.13, 0.55), "lion": (1.06, 0.78)}[which]
            plate(d, put(shapely.Point(eye).buffer(0.014, quad_segs=2)), at + out * 0.22, right, depth=0.005, color=INK, mat=MATTE)


def court(S, Z, A):
    """The two houses behind the gate, the avenue between them and the brick square before it. A: frame of the paving."""
    b, d = S.main, S.fine
    for ring in (WEST, EAST):
        r = ccw(Z.rect(*ring))
        walls(b, r, Y - 1.5, Y + 7.2, **SAND)
        run(b, r, [(0.0, 0.0), (0.09, 0.03), (0.09, 0.14), (0.02, 0.17), (0.05, 0.36), (0.14, 0.52), (0.36, 0.62), (0.36, 0.8), (0.0, 0.8)], Y + 7.2, closed=True, **CAP)
        deck(b, r, Y + 7.6, Y + 8.0, 0.4, roof=dict(color=(92, 92, 90), mat=MATTE), wall=CAP)
        for f in S.faces(r, Y):
            n = max(3, int(round(f.L / 4.4)))
            x = np.linspace(0.6, f.L - 0.6, n + 1)
            f.blocks([(q - 0.45, q + 0.45, 0.0, 7.2) for q in x], 0.14, 0.0, faces="flr", **SAND2)
            for i, (p, q) in enumerate(zip(x, x[1:])):
                if i % 2 == 0:
                    f.pane(p + 1.1, q - 1.1, 0.15, 3.0, 0.02, mull=(2, 1), frame=(60, 52, 44), glass=(26, 30, 32), use=SHOP, level=0.006, cool=0.1, bar=0.06, blinds=0.1)
            f.blocks([(0, f.L, 0.0, 0.5), (0, f.L, 5.0, 5.12)], 0.05, 0.0, faces="ft", fine=True, **SAND2)
    carpet(b, Z.rect(-7.75, 3.0, 6.75, 46.0), S.origin, 0.13, 6.0, holes=[A.rect(-2.9, 23.6, 1.3, 36.4)], rim=True, color=(150, 106, 78), mat=BRICK)
    y = S.ground(A(-0.8, 30.0)) + 0.35
    prism(b, A.rect(-2.9, 23.6, 1.3, 36.4), y - 0.9, y, top=False, **GREY)
    lid(b, A.rect(-2.9, 23.6, 1.3, 36.4), y, holes=[A.rect(-2.4, 24.1, 0.8, 35.9)], **GREY)
    lid(b, A.rect(-2.4, 24.1, 0.8, 35.9), y - 0.12, color=(38, 78, 98), mat=POOL)
    square = [A(u, v) for u, v in ((-24.0, -2.0), (22.8, -2.0), (22.8, -12.0), (21.0, -30.0), (21.5, -44.0), (-14.0, -46.0), (-19.5, -34.0), (-21.5, -16.0))]
    carpet(b, square, S.origin, 0.13, 8.0, rim=True, color=(120, 92, 79), mat=BRICK)
    at = lambda q: GROUND.many(np.asarray(q, float) + np.asarray(S.origin))
    for v in np.arange(-8.0, -44.0, -6.0):
        ribbon(d, [A(-13.8, v + 3.0), A(13.4, v + 3.0)], 0.35, at, 0.16, step=6.0, color=(96, 66, 58), mat=BRICK)
    for u in (-8.2, 7.4):
        ribbon(d, [A(u, -2.4), A(u, -44.0)], 0.35, at, 0.155, step=6.0, color=(96, 66, 58), mat=BRICK)


def build(S):
    Z, way = S.frame(5984, 555, 16.45), S.frame(5984, 555, 15.5)
    S.on(Y)
    pylon(S, Z, -24.0, -7.8, 1)
    pylon(S, Z, 7.0, 23.0, -1)
    gate(S, Z)
    animals(S, way)
    court(S, Z, way)
    S.place("memphis-zoo-gate", "Memphis Zoo, Egyptian gate", "Entrance of 1990 in the form of a temple gate, a play on the city's name. Its painted signs tell of the zoo and name its animals; the way to it is lined with white cut-out beasts. The zoo goes back to 1906 and to Natch, a bear kept on a chain in Overton Park.",
            Z.rect(-24.2, -1.3, 23.2, 4.0), Y, Y + 12.2)
    S.place("memphis-zoo-court", "Memphis Zoo, Avenue of the Animals", "The two houses behind the gate frame the first court of the zoo.", Z.rect(-28.2, 6.9, 27.8, 35.7), Y, Y + 8.0, basis="inferred", clear=False)
    S.clear(Z.rect(*WEST))
    S.clear(Z.rect(*EAST))
