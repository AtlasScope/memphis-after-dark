"""Rust Hall in Overton Park, the folded roof of 1959 by Roy Harrover and Bill Mann, home of the Metal Museum since September 2026.

Plan, folds and heights from the lidar of 2017, the plan of the new workshop from the aerial photograph of June 2025, when
its steel stood; walls and screens from four photographs. The rear and the inner court are reconstructed, the height of
the workshop is estimated in one photograph.
"""
from .kit import *  # noqa: F403

Y = 82.7 - NAVD
WHITE = dict(color=(203, 201, 193), mat=MATTE)
UNDER = dict(color=(196, 192, 180), mat=MATTE)
ROOF = dict(color=(206, 206, 202), mat=MATTE)
BRICK_ = dict(color=(142, 116, 88), mat=BRICK)
BLOCK = dict(color=(118, 104, 90), mat=STONE, grain=1.6)
STEP = dict(color=(118, 92, 72), mat=CONCRETE)
BLACK = dict(color=(26, 27, 28), mat=PAINT)
RUST = dict(color=(104, 50, 30), mat=CLADDING)
GREY = dict(color=(118, 120, 122), mat=PAINT)
SEAM = dict(color=(116, 116, 114), mat=CORRUGATED)
DARK = dict(frame=(40, 42, 44), glass=(24, 28, 30), use=CIVIC, level=0.006, cool=0.25, blinds=0.1)
HIGH, LOW, THICK = 17.75, 16.72, 0.42  # ridges and valleys of the folds, thickness of the slab
V0, V1 = -29.3, 1.5
FOLDS = -1.0 + 3.5 * np.arange(17)  # ridge, valley, ridge ... along the building
VALLEYS = FOLDS[1::2]
HOLE = (20.0, 34.0, -22.0, -5.0)
FLOOR = 2.7


def top(u):
    """Height of the roof at a place along the building."""
    k = (np.asarray(u, float) + 1.0) / 7.0
    return LOW + (HIGH - LOW) * np.abs(2 * (k - np.floor(k)) - 1)


def folded_roof(S, R):
    b = S.main
    P = lambda u, v, h: R.at(u, v, Y + h)
    side = np.array(R.at(0, 1, 0)) - np.array(R.at(0, 0, 0))
    along = np.array(R.at(1, 0, 0)) - np.array(R.at(0, 0, 0))
    for u0, u1 in zip(FOLDS, FOLDS[1:]):
        h0, h1 = float(top(u0 + 1e-6)), float(top(u1 - 1e-6))
        spans = [(V0, V1)] if not (u0 > HOLE[0] - 0.1 and u1 < HOLE[1] + 0.1) else [(V0, HOLE[2]), (HOLE[3], V1)]
        for v0, v1 in spans:
            facing(b, [P(u0, v0, h0), P(u1, v0, h1), P(u1, v1, h1), P(u0, v1, h0)], UP, **ROOF)
            facing(b, [P(u0, v0, h0 - THICK), P(u1, v0, h1 - THICK), P(u1, v1, h1 - THICK), P(u0, v1, h0 - THICK)], -UP, ao=0.62, light=0.0012, prog=WITH_LAMPS, **UNDER)
            for v, s in ((v0, -1), (v1, 1)):
                facing(b, [P(u0, v, h0 - THICK), P(u1, v, h1 - THICK), P(u1, v, h1), P(u0, v, h0)], side * s, **WHITE)
                facing(S.fine, [P(u0, v + 0.03 * s, h0 - 0.12), P(u1, v + 0.03 * s, h1 - 0.12), P(u1, v + 0.03 * s, h1 + 0.02), P(u0, v + 0.03 * s, h0 + 0.02)], side * s, color=(172, 172, 168), mat=PAINT)
    for u, s, v0, v1 in ((FOLDS[0], -1, V0, V1), (FOLDS[-1], 1, V0, V1), (HOLE[0], 1, HOLE[2], HOLE[3]), (HOLE[1], -1, HOLE[2], HOLE[3])):
        facing(b, [P(u, v0, HIGH - THICK), P(u, v1, HIGH - THICK), P(u, v1, HIGH), P(u, v0, HIGH)], along * s, **WHITE)


def screen(f, s0, s1, h0=2.95, h1=13.4, col=1.05):
    """Concrete sun screen: upright ribs with rungs at two alternating distances."""
    n = max(2, int(round((s1 - s0) / col)))
    x = np.linspace(s0, s1, n + 1)
    w, d = 0.075, 0.36
    ribs = [(q - w, q + w, h0, h1) for q in x]
    rungs = []
    for i, (a, c) in enumerate(zip(x, x[1:])):
        h, k = h0, i % 2
        while h < h1 - 0.3:
            rungs.append((a + w, c - w, h, h + 0.13))
            h += (1.78, 1.12)[k % 2]
            k += 1
        rungs.append((a + w, c - w, h1 - 0.13, h1))
    f.blocks(ribs, 0.0, faces="f", **WHITE)
    f.blocks(rungs, -0.02, faces="f", **WHITE)
    f.blocks(ribs, 0.0, -d, faces="lrt", fine=True, **WHITE)
    f.blocks(rungs, -0.02, -d, faces="tb", fine=True, **WHITE)


def front(S, R, a, c, back):
    """One long side: columns under the valleys, screens between them, brick or glass far behind. back: seen from the workshop."""
    f = S.face(a, c, Y)
    X = (lambda u: 55.0 - u) if not back else (lambda u: u + 1.0)  # u to metres from the left end
    x = np.sort([float(X(u)) for u in VALLEYS])
    f.blocks([(q - 0.26, q + 0.26, FLOOR, LOW - THICK + 0.05) for q in x], 0.0, -0.6, faces="flr", **WHITE)
    g0, g1 = sorted((float(X(HOLE[0])), float(X(HOLE[1]))))
    edges = [0.4, *x, 55.6]
    for i, (p, q) in enumerate(zip(edges, edges[1:])):
        p, q = p + (0.36 if i else 0.0), q - (0.36 if q < 55 else 0.0)
        if q <= g0 + 0.6 or p >= g1 - 0.6:
            screen(f.sub(0, f.L, -0.12), p, q)
        elif p < g0:
            screen(f.sub(0, f.L, -0.12), p, g0 - 0.1)
        elif q > g1:
            screen(f.sub(0, f.L, -0.12), g1 + 0.1, q)
    # Floors as white bands, walls behind the galleries.
    for s0, s1 in ((1.3, g0), (g1, f.L - 1.3)):
        w = f.sub(s0, s1, -2.3)
        W = s1 - s0
        f.blocks([(s0, s1, h, h + 0.5) for h in (6.9, 11.6)], -0.62, -2.3, faces="ftb", **WHITE)
        n = max(2, int(round(W / 3.5)))
        w.win(0, W, FLOOR, 6.9, 1, n, dict(w=W / n - 0.3, h=3.7, lift=0.1, recess=0.12, mull=(1.15, 2.9), bar=0.06, seed=3) | DARK, **WHITE)
        for h in (7.4, 12.1):
            w.win(0, W, h, h + 4.2, 1, n, dict(w=1.0, h=3.3, lift=0.2, recess=0.1, mull=(0, 1.1), bar=0.06, seed=int(h)) | DARK, **BRICK_)
        # Brick up to the folds.
        u = np.concatenate([[s0], [float(X(k)) for k in FOLDS if s0 < float(X(k)) < s1], [s1]])
        u = np.sort(u)
        line = [(q - s0, float(top(55.0 - q if not back else q - 1.0)) - THICK) for q in u]
        w.sheet(shapely.Polygon([(0, 16.2), (W, 16.2), *line[::-1]]).buffer(0), 0.0, **BRICK_)
        for h in (7.4, 12.1):  # rails of the galleries
            for y in (0.35, 0.65, 0.98):
                S.fine.beam(f.at(s0, h + y, -0.75), f.at(s1, h + y, -0.75), 0.025, 0.03, **BLACK)
    # Bridge and terrace in the open middle.
    f.blocks([(g0 - 0.2, g1 + 0.2, 11.2, 12.55)], -0.7, -3.2, faces="ftb", **WHITE)
    f.blocks([(g0 - 0.2, g1 + 0.2, 6.9, 7.6)], -1.2, -6.6, faces="ftb", **WHITE)
    for y in (0.4, 0.7, 1.05):
        S.fine.beam(f.at(g0, 7.6 + y, -1.35), f.at(g1, 7.6 + y, -1.35), 0.03, 0.035, **BLACK)
    m = f.sub(g0, g1, -4.6)
    m.pane(0.0, m.L, FLOOR, 6.9, 0.0, mull=(8, 2), bar=0.07, color=(40, 42, 44), mat=PAINT, **(DARK | dict(level=0.011)))
    return f


def body(S, R):
    b = S.main
    a, c = R(FOLDS[-1], 0.95), R(FOLDS[0], 0.95)
    front(S, R, a, c, False)
    front(S, R, R(FOLDS[0], -28.75), R(FOLDS[-1], -28.75), True)
    for (u, s) in ((-1.0, -1), (55.0, 1)):  # narrow ends
        f = S.face(R(u - 0.42 * s, 0.6), R(u - 0.42 * s, -28.4), Y) if s < 0 else S.face(R(u - 0.42 * s, -28.4), R(u - 0.42 * s, 0.6), Y)
        for p, q in ((1.8, 7.4), (8.6, 14.2), (15.0, 20.6), (21.8, 27.4)):
            screen(f, p, q)
        f.blocks([(0.6, f.L - 0.6, h, h + 0.5) for h in (6.9, 11.6)], -0.45, -2.2, faces="ftb", **WHITE)
        w = f.sub(1.6, f.L - 1.6, -2.2)
        w.win(0, w.L, FLOOR, 6.9, 1, 7, dict(w=3.3, h=3.7, lift=0.1, recess=0.12, mull=(1.1, 2.9), bar=0.06, seed=9) | DARK, **WHITE)
        for h in (7.4, 12.1):
            w.win(0, w.L, h, h + 4.2, 1, 7, dict(w=1.0, h=3.3, lift=0.2, recess=0.1, mull=(0, 1.1), bar=0.06, seed=12) | DARK, **BRICK_)
        w.wall(0, w.L, 16.2, HIGH - THICK, 0.0, **BRICK_)
    # The court: glass walls on three floors round a roof terrace.
    for q0, q1 in ((R(HOLE[0], -26.0), R(HOLE[0], -2.0)), (R(HOLE[1], -2.0), R(HOLE[1], -26.0))):
        f = S.face(q0, q1, Y)
        for h in (7.4, 12.1):
            f.pane(0, f.L, h, h + 4.2, 0.0, mull=(14, 2), bar=0.06, color=(190, 188, 180), mat=PAINT, **DARK)
        f.blocks([(0, f.L, h, h + 0.5) for h in (6.9, 11.6)] + [(0, f.L, 16.2, 16.9)], 0.35, 0.0, faces="ftb", **WHITE)
    lid(b, R.rect(HOLE[0], -26.0, HOLE[1], -6.2), Y + 7.38, color=(152, 146, 134), mat=CONCRETE)
    prism(b, R.rect(23.4, -17.6, 30.6, -9.8), Y + 7.38, Y + 8.6, color=(96, 100, 104), mat=MATTE)
    for u in (23.5, 30.5):
        for v in (-22.3, -4.7):
            prism(b, R.rect(u - 0.24, v - 0.24, u + 0.24, v + 0.24), Y + FLOOR, Y + LOW - THICK + 0.05, **WHITE)


def podium(S, R):
    b, d = S.main, S.fine
    ring = [R(*p) for p in ((-26.5, -33.5), (61.5, -33.5), (61.5, 5.5), (-1.5, 5.5), (-7.0, 2.3), (-26.5, 2.3))]
    court = R.rect(-18.2, -25.2, -11.8, -2.0)
    r = ccw(ring)
    walls(b, r, Y - 3.6, Y + 3.0, **BLOCK)
    run(b, r, [(0, 0), (0.05, 0.0), (0.05, 0.16), (0, 0.17)], Y + 2.92, closed=True, **WHITE)
    deck(b, r, Y + FLOOR, Y + 3.08, 0.3, roof=dict(color=(164, 160, 150), mat=CONCRETE), wall=WHITE, holes=[court])
    c = ccw(court)
    for p, q in zip(np.roll(c, -1, 0), c):
        f = S.face(p, q, Y)
        f.pane(0.3, f.L - 0.3, -0.7, 2.4, 0.0, mull=(max(2, int(f.L / 1.4)), 1), bar=0.06, color=(196, 194, 186), mat=PAINT, **DARK)
        f.blocks([(0, f.L, 2.4, 3.05)], 0.02, 0.0, faces="ftb", **WHITE)
    lid(b, court, Y - 0.75, color=(58, 62, 40), mat=PLANTING)
    for u, v in [(-24.6, -30.5 + 4.2 * i) for i in range(8)] + [(-9.5, -31.5), (-15.0, -31.5), (3.0, 3.6), (9.0, 3.6), (40.0, 3.6), (52.0, 3.6)]:
        ball(b, R(u, v), Y + 2.75, 0.5, 8, 4, color=(196, 196, 192), mat=PAINT)
    # The wide stair between white cheeks.
    y0 = S.ground(R(27.5, 21.0)) - Y + 0.1
    n = 12
    for k in range(n):
        v = 21.0 - (21.0 - 6.6) * k / n
        prism(b, R.rect(24.0, 5.4, 31.0, v), Y - 0.8, Y + y0 + (FLOOR - y0) * (k + 1) / n, **STEP)
    for u in (23.82, 31.18):
        f = S.face(R(u, 5.4), R(u, 21.6), Y)
        g = shapely.Polygon([(0, -0.9), (16.2, -0.9), (16.2, y0 + 0.75), (3.2, FLOOR + 1.02), (0, FLOOR + 1.02)])
        f.sheet(g, 0.18, -0.18, **WHITE)
        S.face(R(u, 21.6), R(u, 5.4), Y).sheet(shapely.affinity.affine_transform(g, [-1, 0, 0, 1, 16.2, 0]), 0.18, **WHITE)
    for v0, v1, u0, u1 in ((6.3, 7.4, 1.0, 22.0), (6.3, 7.4, 33.0, 60.0)):
        hedge(b, [R(u0, v0), R(u1, v0)], lambda q: GROUND.many(np.asarray(q, float) + np.asarray(S.origin)), 0.85, 1.0, step=6.0)
    # A low sign on the lawn.
    f = S.face(R(16.0, 16.0), R(9.5, 16.0), S.ground(R(12.7, 16.0)))
    f.blocks([(0, 6.5, -0.4, 1.45)], 0.16, -0.16, faces="flrt", color=(34, 35, 37), mat=PAINT)
    f.text("METAL MUSEUM", 3.25, 0.55, 0.42, 0.17, "jost", weight=600, fine=False, wide=5.6, depth=0.02, color=(206, 204, 198), mat=PAINT, curve=2)
    S.face(R(9.5, 16.0), R(16.0, 16.0), f.base).blocks([(0, 6.5, -0.4, 1.45)], 0.16, faces="f", color=(34, 35, 37), mat=PAINT)


def workshop(S, R):
    """The new smithy and foundry: a long shed roof on grey steel with a leaning end over an open working court."""
    b, d = S.main, S.fine
    P = lambda u, v, h: R.at(u, v, Y + h)
    side = np.array(R.at(0, 1, 0)) - np.array(R.at(0, 0, 0))
    along = np.array(R.at(1, 0, 0)) - np.array(R.at(0, 0, 0))
    base = ccw(R.rect(-37.0, -60.0, 23.0, -33.5))
    walls(b, base, Y - 4.0, Y + 1.3, color=(146, 142, 132), mat=CONCRETE)
    lid(b, base, Y + 1.3, color=(150, 146, 136), mat=CONCRETE)
    u0, u1, v0, v1, h0, h1 = -37.0, 14.5, -58.5, -43.0, 6.3, 8.3
    for i in range(8):  # stepped sheets of the roof
        a, c = u0 + (u1 - u0 + 4.5) * i / 8, u0 + (u1 - u0 + 4.5) * (i + 1) / 8
        k = 0.05 * (i % 2)
        facing(b, [P(a, v0 - 0.8, h0 + k), P(c, v0 - 0.8, h0 + k), P(c, v1 + 0.6, h1 + k), P(a, v1 + 0.6, h1 + k)], UP, **SEAM)
    facing(b, [P(u0, v0 - 0.8, h0 - 0.4), P(u1 + 4.5, v0 - 0.8, h0 - 0.4), P(u1 + 4.5, v1 + 0.6, h1 - 0.4), P(u0, v1 + 0.6, h1 - 0.4)], -UP, ao=0.6, color=(120, 118, 114), mat=MATTE)
    for v, h, s in ((v0 - 0.8, h0, -1), (v1 + 0.6, h1, 1)):
        facing(b, [P(u0, v, h - 0.45), P(u1 + 4.5, v, h - 0.45), P(u1 + 4.5, v, h + 0.1), P(u0, v, h + 0.1)], side * s, **GREY)
    for u, s in ((u0, -1), (u1 + 4.5, 1)):
        facing(b, [P(u, v0 - 0.8, h0 - 0.45), P(u, v1 + 0.6, h1 - 0.45), P(u, v1 + 0.6, h1 + 0.1), P(u, v0 - 0.8, h0 + 0.1)], along * s, **GREY)
    # Walls: rust-red sheets below, glass at the open end, white under the high eave.
    f = S.face(R(u0, v0), R(u1, v0), Y)
    f.wall(0, f.L, 1.3, 3.4, **RUST)
    f.pane(0, f.L, 3.4, 6.0, -0.02, mull=(30, 1), bar=0.06, color=(60, 62, 64), mat=PAINT, **(DARK | dict(level=0.008)))
    f.blocks([(s - 0.12, s + 0.12, 0.0, 6.0) for s in np.linspace(0.12, f.L - 0.12, 9)], 0.3, 0.0, faces="flr", **GREY)
    f = S.face(R(u1, v0), R(u1, v1), Y)
    f.pane(0, f.L, 1.3, 6.2, 0.0, mull=(11, 2), bar=0.07, color=(60, 62, 64), mat=PAINT, **(DARK | dict(level=0.01)))
    f.sheet(shapely.Polygon([(0, 6.0), (f.L, 6.0), (f.L, 7.95), (0, 5.95)]).buffer(0), 0.0, **WHITE)
    f = S.face(R(u1, v1), R(u0, v1), Y)
    f.wall(0, f.L, 1.3, 7.9, color=(188, 186, 180), mat=MATTE)
    f = S.face(R(u0, v1), R(u0, v0), Y)
    f.sheet(shapely.Polygon([(0, 1.3), (f.L, 1.3), (f.L, 5.9), (0, 7.9)]), 0.0, **RUST)
    for v, h in ((v0 - 0.4, h0), (v1 + 0.3, h1)):
        for u in np.linspace(u0 + 0.3, u1 + 0.2, 9):
            b.beam(P(u, v, 1.0), P(u + 1.2, v, h - 0.3), 0.18, 0.26, up=(1, 0, 0), **GREY)
    prism(b, R.rect(-22.0, -42.2, 6.0, -35.4), Y + 1.3, Y + 5.5, **RUST)
    lid(b, grow(ccw(R.rect(-22.0, -42.2, 6.0, -35.4)), -0.25), Y + 5.52, color=(176, 172, 160), mat=MATTE)
    for u, h in ((-28.0, 2.3), (-25.0, 2.3)):
        prism(b, R.rect(u - 1.0, -41.0, u + 1.0, -38.5), Y + 1.3, Y + 1.3 + h, color=(70, 72, 74), mat=CORRUGATED)
    turned(b, R(17.5, -56.8), [(0.35, Y + 1.3), (0.35, Y + 9.6), (0.5, Y + 9.65), (0.5, Y + 9.9), (0.0, Y + 10.0)], 12, color=(168, 170, 170), mat=METAL)
    for p, q in ((R(15.2, -36.8), R(22.8, -36.8)), (R(22.8, -36.8), R(22.8, -54.2)), (R(22.8, -54.2), R(15.2, -54.2))):
        f = S.face(p, q, Y)
        for g in (f, S.face(q, p, Y)):
            g.blocks([(0, f.L, 1.3, 1.95)], 0.15, 0.0, faces="ft", color=(150, 146, 136), mat=CONCRETE)
        f.blocks([(0, f.L, 1.95, 2.03)], 0.22, -0.22, faces="flrtb", color=(156, 92, 44), mat=WOOD)


def build(S):
    R = S.frame(6045, 118.5, -58.5)
    S.on(Y + FLOOR)
    folded_roof(S, R)
    body(S, R)
    podium(S, R)
    workshop(S, R)
    S.place("rust-hall-metal-museum", "Metal Museum at Rust Hall", "Built in 1959 for the Memphis Academy of Art by Roy Harrover and Bill Mann: a folded concrete roof on tall columns behind sun screens. The college closed in 2020. The Metal Museum moved in on 5 September 2026 and added a smithy and a foundry.",
            R.rect(-26.5, -33.5, 61.5, 5.5), Y - 1.0, Y + HIGH)
    S.clear(R.rect(-37.0, -60.0, 23.0, -33.5))
    S.clear(R.rect(-39.5, -36.0, -26.0, 5.5))
