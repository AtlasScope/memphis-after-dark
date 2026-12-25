"""Two school houses by the Memphis architect B. C. Alsup: Central High School (1911) and the first building of the university (1912).

Masses and heights come from lidar. Central High's street front follows the photographs of the National Register (1982), the
university's front a photograph of 2020 and postcards of 1913 to 1922. Sides and backs are reconstructed in the same rhythm.
"""
from .brooks import balustrade, baluster
from .kit import *  # noqa: F403

BRICK_ = dict(color=(104, 69, 59), mat=BRICK)
TRIM = dict(color=(172, 164, 146), mat=MATTE)
ASHLAR = dict(color=(168, 160, 142), mat=STONE)
SASH = dict(frame=(150, 146, 134), glass=(26, 30, 36), use=SCHOOL, level=0.012, cool=0.8, blinds=0.6)
WHITE_ROOF = dict(color=(170, 168, 162), mat=MATTE)
IRON = dict(color=(34, 34, 35), mat=METAL)


def bank(f, c, n, h0, h1, holes, w=1.15, post=0.27, deep=0.26, rows=2, look=TRIM, teeth=True, brick=False, seed=1):
    """n sash windows side by side: stone posts between them and one lintel, or brick between them and one long lintel."""
    W = n * w + (n - 1) * post
    a, z = c - W / 2, c + W / 2
    s = a + np.arange(n) * (w + post)
    f.win(a - post / 2, z + post / 2, h0, h1, 1, n, dict(w=w - 0.04, h=h1 - h0 - 0.04, recess=0.0, mull=(0, (h1 - h0) / rows), bar=0.036, seed=seed) | SASH, out=-deep, **(BRICK_ if brick else look))
    holes += [shapely.box(x, h0, x + w, h1) for x in s] if brick else [shapely.box(a, h0, z, h1)]
    f.blocks([(a - 0.3, z + 0.3, h1, h1 + 0.28), (a - 0.24, z + 0.24, h0 - 0.18, h0)], [0.05, 0.1], 0.0, faces="ftb", **look)
    if not brick:
        f.blocks([(x - post, x, h0, h1) for x in s[1:]], -0.04, -deep, faces="flr", fine=True, **look)
        f.blocks([(a - 0.17, a, h0, h1), (z, z + 0.17, h0, h1)], 0.03, 0.0, faces="flr", **look)
    if teeth and not brick:
        y = np.arange(h0 + 0.12, h1 - 0.3, 0.84)
        f.blocks([(x0, x1, q, q + 0.36) for q in y for x0, x1 in ((a - 0.36, a - 0.17), (z + 0.17, z + 0.36))], 0.03, 0.0, faces="flr", fine=True, **look)


def shell(S, ring, y0, roof, top, look=BRICK_, coping=TRIM, thick=0.3, lid_=WHITE_ROOF, skip=()):
    """Plain block: walls, flat roof and parapet; heights above sea level."""
    walls(S.main, ring, y0 - NAVD, top - NAVD, skip=skip, **look)
    deck(S.main, ring, roof - NAVD, top - NAVD, thick, lid_, look, coping)


# Central High School --------------------------------------------------------------------------------------------------
ROWS = ((4.05, 7.6), (8.7, 11.9), (13.4, 16.6))
MID, HALF, FRONT, DEEP = -0.9, 3.15, -37.0, -35.4  # the entrance bay: its middle along the front, half its width, two lines of the plan


def portal(S, F, Y):
    """Doric doorway of cast stone with its pediment, the steps and the lanterns."""
    b, d = S.main, S.fine
    f = S.face(F(FRONT - 0.12, MID + 3.3), F(FRONT - 0.12, MID - 3.3), Y)
    m, floor = 3.3, 1.05
    arch = arch_shape(m, 3.9, floor, 5.95)
    f.cut(shapely.box(0.35, floor - 0.2, 6.25, 6.6), [arch], 1.1, 0.4, **TRIM)
    f.blocks([(0.35, 6.25, floor - 0.2, 6.6)], 0.4, 0.0, faces="lr", **TRIM)
    f.sheet(arch_shape(m, 4.75, 3.9, 6.37).difference(arch_shape(m, 3.9, 3.0, 5.95)), 0.47, 0.4, **TRIM)
    f.blocks([(m - 0.27, m + 0.27, 5.85, 6.6)], 0.56, 0.4, **TRIM)
    for s in (m - 2.35, m + 2.35):
        disk = shapely.Point(s, 6.05)
        f.sheet(disk.buffer(0.27, quad_segs=5).difference(disk.buffer(0.18, quad_segs=5)), 0.45, 0.4, fine=True, **TRIM)
    # Engaged columns on pedestals.
    at = [m - 2.62, m + 2.62]
    f.blocks([(s - 0.52, s + 0.52, -0.6, 1.95) for s in at] + [(s - 0.6, s + 0.6, 1.95, 2.1) for s in at] + [(s - 0.6, s + 0.6, 0.0, 0.35) for s in at], 1.22, 0.0, faces="flrt", **TRIM)
    Stamp(column, 4.5, 0.33, "tuscan", 14, TRIM).put(b, [f.at(s, 2.1, 0.78) for s in at], f.right, f.away)
    k = np.arange(40)
    ring = np.stack([np.cos(k * np.pi / 20), np.sin(k * np.pi / 20)], 1) * np.where(k % 2, 0.345, 0.312)[:, None]
    for s in at:
        walls(d, ring + np.array(f.plan(s, 0.78)), Y + 3.2, Y + 6.05, **TRIM)
    # Entablature, pediment.
    f.blocks([(0.2, 6.4, 6.6, 6.95), (0.24, 6.36, 6.95, 7.5)], [1.12, 1.06], 0.0, faces="flrb", **TRIM)
    f.text("CENTRAL HIGH SCHOOL", m, 7.07, 0.3, 1.07, "cinzel", wide=4.4, weight=700, align="center", depth=0.02, color=(112, 104, 90), mat=MATTE)
    for s in (0.72, 5.88):
        f.sheet(shapely.Point(s, 7.22).buffer(0.2, quad_segs=5).difference(shapely.Point(s, 7.22).buffer(0.12, quad_segs=5)), 1.1, 1.06, fine=True, **TRIM)
    run(b, [f.plan(0.2, 0.0), f.plan(0.2, 1.06), f.plan(6.4, 1.06), f.plan(6.4, 0.0)], moulding("classical", 0.36, 0.34), Y + 7.5, **TRIM)
    f.studs(f.row(0.24, 0.3, 6.3), 0.12, 7.5, 7.6, 1.16, 1.06, faces="flr", **TRIM)
    base, peak = 7.86, 9.12
    tri = lambda e, h: shapely.Polygon([(m - 3.44 + e, base + h), (m + 3.44 - e, base + h), (m, peak - (0.0 if not e else 0.24))])
    f.sheet(tri(0.62, 0.05), 0.86, **(TRIM | dict(ao=0.8)))
    f.sheet(tri(0, 0).difference(tri(0.62, 0.0)), 1.38, -0.1, **TRIM)
    for g in (shapely.Point(m, 8.25).buffer(0.27, quad_segs=5), shapely.box(m - 0.62, 8.03, m + 0.62, 8.14), shapely.box(m - 0.42, 8.14, m + 0.42, 8.3)):
        f.sheet(g, 0.98, 0.86, fine=True, **TRIM)
    # Doors under a fanlight.
    back = -0.62
    glass = arch.intersection(shapely.box(0, floor + 2.95, 9, 7))
    f.sheet(glass, back, color=(24, 27, 32), mat=GLASS, light=0.0012, prog=WITH_POWER)
    wood = dict(color=(150, 146, 134), mat=PAINT)
    f.blocks([(m - 0.72, m - 0.6, floor + 2.95, 5.82), (m + 0.6, m + 0.72, floor + 2.95, 5.82)], back + 0.1, back, faces="flr", **wood)
    f.blocks([(m - 1.95, m + 1.95, floor + 2.62, floor + 2.95)], back + 0.22, back, faces="ftb", **wood)
    f.sheet(shapely.Polygon([(m - 1.05, floor + 2.95), (m + 1.05, floor + 2.95), (m, floor + 3.42)]), back + 0.24, back, **wood)
    f.wall(m - 1.95, m + 1.95, floor, floor + 2.62, back, **wood)
    for i in range(4):
        x = m - 1.46 + i * 0.973
        f.pane(x - 0.27, x + 0.27, floor + 0.45, floor + 2.3, back + 0.03, bar=0.05, **(SASH | dict(blinds=0.0, level=0.008)))
        f.blocks([(x + 0.43, x + 0.54, floor, floor + 2.62)], back + 0.12, back, faces="flr", fine=True, **wood)
    lid(b, [f.plan(m - 3.0, 1.9), f.plan(m + 3.0, 1.9), f.plan(m + 1.95, -0.65), f.plan(m - 1.95, -0.65)], Y + floor, color=(142, 138, 128), mat=CONCRETE)
    stairs(b, f.plan(m, 3.6), f.plan(m, 1.9), Y + 0.1, Y + floor, 5.6, color=(146, 142, 132), mat=CONCRETE)
    for s in (m - 3.15, m + 3.15):
        prism(b, [f.plan(s - 0.35, 3.7), f.plan(s + 0.35, 3.7), f.plan(s + 0.35, 1.2), f.plan(s - 0.35, 1.2)], Y - 1.0, Y + 1.2, **TRIM)


def bay(S, F, Y, cants, f):
    """Middle of the front: stone below, brick with stone windows above, a stepped gable on top."""
    b, d = S.main, S.fine
    m = f.L / 2
    for g in (*cants, f):
        g.cut(shapely.box(0, -1.5, g.L, 7.75), [arch_shape(m, 3.9, 1.0, 5.95)] if g is f else [], 0.0, 0.08, **ASHLAR)
    holes = []
    bank(f, m, 3, 9.6, 11.75, holes, seed=4)
    bank(f, m, 3, 13.15, 16.3, holes, seed=5)
    f.cut(shapely.box(0, 7.75, f.L, 19.1), holes, 0.26, **BRICK_)
    f.blocks([(m - 2.2, m + 2.2, 12.03, 12.97)], 0.02, 0.0, faces="flr", **TRIM)
    for k, g in enumerate(cants):
        holes = []
        bank(g, g.L / 2, 1, 9.6, 11.75, holes, w=1.0, seed=6 + k)
        bank(g, g.L / 2, 1, 13.15, 16.3, holes, w=1.0, seed=8 + k)
        g.cut(shapely.box(0, 7.75, g.L, 19.1), holes, 0.26, **BRICK_)
        s = g.L / 2
        g.blocks([(s - 0.09, s + 0.09, 3.6, 4.5)], 0.3, 0.08, **IRON)
        g.blocks([(s - 0.17, s + 0.17, 4.5, 4.58)], 0.6, 0.2, **IRON)
        lamp(b, g.plan(s, 0.42), Y + 4.82, 0.2, 1.6, sides=8)
    # Its walls rise above the roof; the gable stands in front.
    up_ = F.ring((DEEP, MID + 4.65), (FRONT, MID + HALF), (FRONT, MID - HALF), (DEEP, MID - 4.65), (-26.4, MID - 4.65), (-26.4, MID + 4.65))
    walls(b, up_, Y + 18.4, Y + 21.6, **BRICK_)
    deck(b, up_, Y + 21.2, Y + 21.6, 0.3, WHITE_ROOF, BRICK_, TRIM)
    t = np.linspace(0, np.pi, 9)
    steps = [(-HALF, 19.0), (HALF, 19.0), (HALF, 22.15), (2.45, 22.15), (2.45, 22.8), (1.7, 22.8), (1.7, 23.35), (1.2, 23.35)]
    top = [(1.2 * np.cos(a), 23.35 + 1.05 * np.sin(a)) for a in t[1:-1]]
    g = shapely.Polygon(np.array(steps + top + [(-x, y) for x, y in steps[:1:-1]]) + [m, 0])
    f.sheet(g, 0.02, -0.38, **BRICK_)
    flatten(b, g, lambda q: f.at(q[:, 0], q[:, 1], -0.38), -f.away, turn=True, **BRICK_)
    for x0, x1, y in ((2.45, HALF + 0.08, 22.15), (1.7, 2.53, 22.8), (1.2, 1.78, 23.35)):
        f.blocks([(m + x0, m + x1, y, y + 0.14), (m - x1, m - x0, y, y + 0.14)], 0.12, -0.46, **TRIM)
    arc_ = lambda r: np.array([(m + r * 1.2 * np.cos(a), 23.35 + r * 1.05 * np.sin(a)) for a in t])
    f.sheet(shapely.Polygon(np.concatenate([arc_(1.12), arc_(0.98)[::-1]])), 0.12, -0.46, **TRIM)
    f.blocks([(m - 1.15, m + 1.15, 20.4, 21.05)], 0.06, 0.0, faces="flrtb", **TRIM)
    for e in (shapely.Point(m, 22.75).buffer(0.62, quad_segs=6), shapely.box(m - 0.95, 22.2, m + 0.95, 22.42), shapely.box(m - 0.75, 22.42, m + 0.75, 22.95)):
        f.sheet(e, 0.1, 0.0, fine=True, **TRIM)
    portal(S, F, Y)


def central(S):
    F = S.frame(3650, -1228, -1.55)
    Y = 91.5 - NAVD
    b, d = S.on(Y)
    TOP = 19.1
    plan = [(-39.3, -29.6), (16.8, -29.6), (16.8, -10.2), (1.8, -10.2), (1.8, -17.3), (-16.2, -17.3), (-16.2, -10.2), (-13.2, -10.2), (-13.2, 8.1), (-17.4, 8.1), (-17.4, 13.2), (1.7, 13.2), (1.7, 8.1),
            (16.8, 8.1), (16.8, 27.4), (-39.3, 27.4), (-39.3, 18.4), (DEEP, 18.4), (DEEP, MID + 4.65), (FRONT, MID + HALF), (FRONT, MID - HALF), (DEEP, MID - 4.65), (DEEP, -20.2), (-39.3, -20.2)]
    ring = F.ring(*plan)
    side = S.faces(ring, Y)
    south, north = side[0], side[14]
    north_pav, _, left, cant_n, front, cant_s, right, _, south_pav = side[15:24]

    def elevation(f, banks, doors=()):
        """banks: (middle, lights) of the window groups on every floor."""
        holes = list(doors)
        for i, (c, n) in enumerate(banks):
            bank(f, c, n, 0.5, 2.65, holes, w=0.92, post=0.5, brick=True, seed=20 + i % 3)
            for r, (h0, h1) in enumerate(ROWS):
                bank(f, c, n, h0, h1, holes, w=1.3 if n == 1 else 1.15, seed=1 + (i + r) % 3)
        f.cut(shapely.box(0, -1.5, f.L, TOP), holes, 0.26, **BRICK_)

    pair = lambda c: [(c - 0.93, 1), (c + 0.93, 1)]
    elevation(left, pair(2.72) + [(9.75, 5)])
    elevation(right, [(4.9, 5)] + pair(11.93))
    for f in (north_pav, south_pav):
        elevation(f, [(f.L / 2, 3)])
    for f in (south, north):
        elevation(f, [(s, 5) for s in f.L * np.array([0.1, 0.3, 0.5, 0.7, 0.9])])
    for f in (side[1], side[13]):
        holes = []
        for c in (5.3, 14.2):
            for r, (h0, h1) in enumerate(ROWS[1:]):
                bank(f, c, 5, h0, h1, holes, seed=1 + r)
        f.cut(shapely.box(0, 5.0, f.L, TOP), holes, 0.26, **BRICK_)
    for i in (16, 22):
        side[i].wall(0, side[i].L, -1.5, TOP, **BRICK_)
    for i in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12):  # towards the two light courts and over the auditorium
        f = side[i]
        n = int(f.L / 2.6)
        if n and i not in (2, 7, 12):
            f.win(0, f.L, 3.0, 17.0, 3, n, dict(w=1.5, h=2.9, recess=0.15, mull=(0, 1.45), seed=3) | SASH, **BRICK_)
            f.wall(0, f.L, 17.0, TOP, **BRICK_)
        else:
            f.wall(0, f.L, 3.0, TOP, **BRICK_)
    bay(S, F, Y, (cant_n, cant_s), front)
    line = [F(*p) for p in plan[14:24] + plan[:2]]
    for h, k, tall, out in ((3.1, "band", 0.22, 0.1), (7.72, "plain", 0.36, 0.2), (17.0, "plain", 0.3, 0.16)):
        run(b, line, moulding(k, tall, out), Y + h, **TRIM)
    deck(b, ring, Y + 18.65, Y + TOP, 0.35, WHITE_ROOF, BRICK_, TRIM)
    # Auditorium between the courts, the courts' floors and the stairs in them.
    shell(S, F.rect(-13.15, -10.1, 17.4, 8.0), 90.0, 106.3, 106.7)
    for v0, v1, u in ((8.1, 13.2, -17.4), (-17.3, -10.2, -16.2)):
        lid(b, F.rect(u, v0, 1.8, v1), Y + 3.4, **WHITE_ROOF)
        for u0, u1, top in ((-6.6, -2.0, 98.5), (-2.0, 1.65, 103.0)):
            prism(b, F.rect(u0, v0 + 0.1, u1, v1 - 0.1), Y + 3.0, top - NAVD, **BRICK_)
    prism(b, F.rect(15.7, -15.0, 18.0, -12.7), Y + 7.0, 114.4 - NAVD, **BRICK_)
    # Later halls behind.
    plain = dict(color=(114, 78, 65), mat=BRICK)
    shell(S, F.ring((16.8, -21.5), (21.6, -21.5), (21.6, -29.2), (30.8, -29.2), (30.8, 29.6), (16.8, 29.6)), 88.0, 99.2, 99.6, plain)
    shell(S, F.rect(30.8, -18.2, 82.0, 15.6), 86.0, 103.7, 104.1, plain)
    shell(S, F.rect(30.8, 15.6, 82.4, 28.2), 86.0, 98.0, 98.5, plain)
    shell(S, F.rect(30.8, -46.4, 80.6, -18.2), 86.0, 91.2, 91.6, plain)
    shell(S, F.rect(21.6, -34.5, 53.2, -29.2), 88.0, 95.6, 96.1, plain)
    shell(S, F.rect(17.8, -67.3, 56.4, -34.5), 86.0, 101.6, 102.3, plain)
    shell(S, F.rect(-10.6, -66.4, 11.9, -33.6), 88.0, 100.9, 101.4, plain)
    shell(S, F.rect(-8.8, -33.6, 5.8, -29.6), 88.0, 100.8, 101.2, plain)
    shell(S, F.rect(-5.0, -33.6, 1.3, -29.6), 100.0, 109.1, 110.7, plain)
    for a, c, h0, h1 in (((30.8, 28.2), (82.4, 28.2), 1.6, 5.6), ((17.8, -67.3), (56.4, -67.3), 5.0, 8.4), ((82.0, -18.2), (82.0, 15.6), 7.2, 10.8)):
        f = S.face(*((F(*c), F(*a)) if a[1] > 0 and a[1] == c[1] else (F(*a), F(*c))), Y)
        n = int(f.L / 6)
        f.win(1.0, f.L - 1.0, h0 - 0.4, h1 + 0.4, 1, n, dict(w=4.6, h=h1 - h0, recess=0.12, mull=(1.15, 1.8), seed=6) | SASH, out=0.02, **plain)
    S.place("central-high", "Central High School", "Built in 1911 to a design by B. C. Alsup and still a public high school. For many years it was the city's only one besides the technical school.",
            F.ring((-40.8, -29.8), (16.8, -29.8), (30.8, -29.8), (30.8, 29.8), (16.8, 29.8), (-40.8, 27.6)), Y, Y + 24.4)
    S.clear(F.ring((-10.8, -67.6), (56.6, -67.6), (56.6, -46.6), (80.8, -46.6), (82.6, 28.4), (16.6, 29.6), (16.6, -29.6), (-10.8, -29.4)))


# The university's first building ---------------------------------------------------------------------------------------
TERRA = dict(color=(186, 178, 156), mat=MATTE)
CAMPUS = dict(color=(130, 90, 72), mat=BRICK)
GROOVE = dict(color=(66, 38, 32), mat=MATTE)
PALE = dict(frame=(182, 180, 172), glass=(26, 30, 36), use=SCHOOL, level=0.012, cool=0.8, blinds=0.6)
DARK_ROOF = dict(color=(62, 68, 78), mat=MATTE)
WALK = dict(color=(160, 148, 126), mat=CONCRETE)


def entablature(S, line, Y, h, closed=False, frieze=0.55, tall=1.0, out=1.3, course=0.45):
    """Terra-cotta architrave, brick frieze (the wall itself), terra-cotta cornice and the pale course over it."""
    run(S.main, line, moulding("band", 0.55, 0.09), Y + h, closed, **TERRA)
    y = Y + h + 0.55 + frieze
    run(S.main, line, [(0, 0), (0.18, 0.02), (0.3, 0.18), (0.62, 0.3), (out - 0.2, 0.36), (out - 0.2, 0.62), (out, tall - 0.06), (out, tall), (0.12, tall + 0.1), (0.1, tall + course), (0.0, tall + course)], y, closed, **TERRA)


def banded(f, s0, s1, h0, h1, out=0.0):
    """Brick pier with a sunken joint every seven courses."""
    y = np.arange(h0 + 0.5, h1 - 0.1, 0.6)
    f.blocks([(s0, s1, q, q + 0.07) for q in y], out + 0.004, out, faces="f", fine=True, **GROOVE)


def wide_window(f, c, h0, h1, holes, w=2.75, seed=1, rows=3, sill=True):
    """Pale frame with a broad middle light and a transom."""
    f.pane(c - w / 2, c + w / 2, h0, h1, -0.22, mull=(3, 2 if rows > 1 else 1), bar=0.09, seed=seed, **PALE)
    holes.append(shapely.box(c - w / 2, h0, c + w / 2, h1))
    if sill:
        f.blocks([(c - w / 2 - 0.12, c + w / 2 + 0.12, h0 - 0.18, h0)], 0.12, 0.0, faces="ftb", **TERRA)


def wing(f, middles, w=2.75, skip=(), piers=True, blank=False):
    """Three floors of windows between brick strips with pale caps, below the entablature at 12.6 m."""
    holes = []
    for i, c in enumerate(middles):
        if i in skip:
            continue
        wide_window(f, c, 1.3, 3.2, holes, w, 11 + i % 3, 1)
        wide_window(f, c, 5.1, 7.9, holes, w, 14 + i % 3)
        wide_window(f, c, 9.5, 12.2, holes, w, 17 + i % 3)
    f.cut(shapely.box(0, -1.5, f.L, 16.2), holes, 0.22, **CAMPUS)
    m = np.sort(np.asarray(middles, float))
    s = np.concatenate([[m[0] - w / 2 - 0.75], (m[1:] + m[:-1]) / 2, [m[-1] + w / 2 + 0.75]])
    half = np.minimum(0.62, np.concatenate([[9], np.diff(m), [9]]) / 2 - w / 2 - 0.12) if len(m) > 1 else 0.5
    half = np.broadcast_to(np.maximum(half, 0.2), s.shape)
    if piers:
        keep = [(a - h, a + h) for a, h in zip(s, half) if a - h > 0.05 and a + h < f.L - 0.05]
        f.blocks([(a, c, 3.95, 12.2) for a, c in keep], 0.12, 0.0, faces="flr", **CAMPUS)
        f.blocks([(a - 0.05, c + 0.05, 12.2, 12.6) for a, c in keep] + [(a - 0.03, c + 0.03, 3.95, 4.3) for a, c in keep], 0.18, 0.0, faces="flrb", **TERRA)


def temple(S, F, u0, u1, v, Y):
    """Front of an end pavilion: two columns before a blind brick panel between banded piers."""
    b, d = S.main, S.fine
    f = S.face(F(u0, v), F(u1, v), Y)
    L, p = f.L, 1.95
    f.cut(shapely.box(0, -1.5, L, 16.2), [shapely.box(p, 3.95, L - p, 12.6)], 1.25, **CAMPUS)
    f.wall(p, L - p, 3.95, 12.6, -1.25, **(CAMPUS | dict(ao=0.75)))
    lid(b, [f.plan(p, 0), f.plan(L - p, 0), f.plan(L - p, -1.25), f.plan(p, -1.25)], Y + 3.95, **TERRA)
    under(b, [f.plan(p, 0), f.plan(L - p, 0), f.plan(L - p, -1.25), f.plan(p, -1.25)], Y + 12.6, **TERRA)
    f.blocks([(p, p + 0.42, 3.95, 12.6), (L - p - 0.42, L - p, 3.95, 12.6)], -0.12, -1.25, faces="flr", **TERRA)
    Stamp(column, 8.65, 0.5, "tuscan", 16, TERRA).put(b, [f.at(s, 3.95, -0.62) for s in (p + 1.25, L - p - 1.25)], f.right, f.away)
    for s0, s1 in ((0, p), (L - p, L)):
        banded(f, s0, s1, 3.95, 12.6)


def tiger(f, c, w, h0, h1, seed, eye=None):
    """One of the banners with the tiger's face: strokes of fur running out from the nose, the eye on two of them."""
    r = np.random.default_rng(seed)
    f.sheet(shapely.box(c - w / 2, h0, c + w / 2, h1), 0.0, color=(38, 58, 92), mat=PAINT)
    flatten(f.b, shapely.box(c - w / 2, h0, c + w / 2, h1), lambda q: f.at(q[:, 0], q[:, 1], -0.01), -f.away, turn=True, color=(60, 80, 110), mat=PAINT)
    side = np.sign(c - f.L / 2)
    n = 520
    x, y = r.uniform(c - w / 2 + 0.12, c + w / 2 - 0.12, n), r.uniform(h0 + 0.15, h1 - 0.15, n)
    X = np.abs(x - f.L / 2)  # both halves of the face mirror each other
    q = np.stack([X - 1.6, y - 6.0], 1)
    R = np.hypot(*q.T)
    a = np.arctan2(q[:, 1], q[:, 0]) + 0.22 * np.sin(R * 1.7)
    band = np.sin(a * 11 + R * 1.15)
    far = np.clip((X - 6.5) / 4.0, 0, 1)
    tone = np.where(band[:, None] > 0.05, [[12, 13, 18]], np.array([206, 212, 216]) * (1 - far[:, None]) + np.array([52, 120, 178]) * far[:, None])
    tone = np.where((np.abs(band) < 0.22)[:, None], [[46, 104, 160]], tone) * r.uniform(0.82, 1.08, n)[:, None]
    e = None
    if eye:
        e = (f.L / 2 + side * eye[0], eye[1])
        away = np.hypot((x - e[0]) * 0.8, (y - e[1]) * 1.35) > 0.72
        x, y, a, R, tone = x[away], y[away], a[away], R[away], tone[away]
    L, t = r.uniform(0.22, 0.42, len(x)), r.uniform(0.035, 0.075, len(x))
    dx, dy = np.cos(a) * side, np.sin(a)
    clip = lambda s, h: f.at(np.clip(s, c - w / 2, c + w / 2), np.clip(h, h0, h1), np.linspace(0.004, 0.02, len(x)))
    P = np.stack([clip(x - dx * L + dy * t, y - dy * L - dx * t), clip(x + dx * L, y + dy * L), clip(x + dx * L * 0.96 - dy * t * 0.3, y + dy * L * 0.96), clip(x - dx * L - dy * t, y - dy * L + dx * t)], 1)
    facing(f.d, P, f.away, color=np.clip(tone, 0, 255), mat=PAINT)
    if e:
        almond = lambda k: shapely.affinity.rotate(shapely.Point(e[0] - side * 0.5 * k, e[1]).buffer(1.0 * k, quad_segs=8).intersection(shapely.Point(e[0] + side * 0.5 * k, e[1]).buffer(1.0 * k, quad_segs=8)), 90 + side * 24, origin=e)
        for g, o, tint in ((almond(0.95), 0.024, (10, 12, 16)), (almond(0.76), 0.03, (188, 204, 212)), (shapely.Point(e).buffer(0.36, quad_segs=6).intersection(almond(0.76)), 0.036, (38, 150, 196)), (shapely.Point(e).buffer(0.13, quad_segs=5), 0.042, (8, 10, 14)),
                           (shapely.Point(e[0] - 0.12, e[1] + 0.12).buffer(0.05, quad_segs=3), 0.046, (232, 240, 244))):
            f.sheet(g, o, color=tint, mat=PAINT)


STEP = 0.4  # how far the corner piers of the middle stand before its columns


def loggia(S, F, Y):
    """Middle pavilion: six columns before a deep porch, the entrance below, the banners between the columns."""
    b, d = S.main, S.fine
    H, V = 16.95, -32.8
    f = S.face(F(-H, V), F(H, V), Y)
    m, L, pier, floor, top = H, 2 * H, 2.55, 3.95, 14.7
    a0, a1, back = pier, L - pier, -3.3
    # The base with its door and four windows in pale frames.
    door, holes = shapely.box(m - 1.05, 0.12, m + 1.05, 3.02), []
    spots = [m - 10.0, m - 5.0, m + 5.0, m + 10.0]
    holes = [door] + [shapely.box(s - 1.08, 0.12, s + 1.08, 3.02) for s in spots]
    f.cut(shapely.union_all([shapely.box(pier, -1.5, L - pier, floor), shapely.box(pier, top, L - pier, 20.0)]), holes, 0.45, **CAMPUS)
    for s in [m] + spots:
        g = shapely.box(s - 1.45, 0.0, s + 1.45, 3.42).difference(shapely.box(s - 1.08, -1, s + 1.08, 3.02))
        f.sheet(g, 0.1, 0.0, **TERRA)
        f.blocks([(s - 1.6, s + 1.6, 3.42, 3.58)], 0.22, 0.0, **TERRA)
    for i, s in enumerate(spots):
        f.pane(s - 1.08, s + 1.08, 0.85, 3.02, -0.4, mull=(3, 1), bar=0.07, seed=30 + i, **PALE)
        f.pane(s - 1.08, s + 1.08, 0.12, 0.85, -0.4, bar=0.07, seed=30 + i, **PALE)
    f.pane(m - 1.05, m + 1.05, 2.25, 3.02, -0.4, bar=0.06, seed=40, **PALE)
    f.wall(m - 1.05, m + 1.05, 0.12, 2.25, -0.4, color=(190, 190, 186), mat=PAINT)
    for s in (m - 0.5, m + 0.5):
        f.pane(s - 0.3, s + 0.3, 0.42, 2.08, -0.38, bar=0.04, seed=41, **(PALE | dict(blinds=0.0)))
    f.blocks([(pier, L - pier, 3.55, floor)], 0.14, 0.0, faces="ftb", **TERRA)
    # Porch.
    walls_ = S.face(F(-H + pier, V - back), F(H - pier, V - back), Y)
    W = walls_.L
    bays = [W / 2 + 5.0 * k for k in range(-2, 3)]
    lamps = [f.at(m + 5.0 * k, top - 0.05, -1.5) for k in range(-2, 3)]
    holes = []
    for i, c in enumerate(bays):
        for h0, h1, seed in ((floor + 0.1, 7.2, 21), (9.0, 10.85, 22), (12.45, 14.1, 23)):
            wide_window(walls_, c, h0, h1, holes, 2.35, seed, 1 + (h1 - h0 > 2.5), h0 > 5)
    walls_.cut(shapely.box(0, floor, W, top), holes, 0.22, **(CAMPUS | dict(ao=0.7)))
    for c in bays:  # the ceiling lamps' light, without the windows
        walls_.lit(c - 2.5, c - 1.3, floor, top, lamps, 260.0, 0.004, 1.6, **(CAMPUS | dict(ao=0.7)))
        walls_.lit(c + 1.3, c + 2.5, floor, top, lamps, 260.0, 0.004, 1.6, **(CAMPUS | dict(ao=0.7)))
    lid(b, [f.plan(a0, 0), f.plan(a1, 0), f.plan(a1, back), f.plan(a0, back)], Y + floor, **WALK)
    under(b, [f.plan(a0, 0), f.plan(a1, 0), f.plan(a1, back), f.plan(a0, back)], Y + top, color=(150, 142, 124), mat=PAINT)
    f.hollow(a0, a1, floor, top, -back, sides="lr", **CAMPUS)
    f.blocks([(a0, a0 + 0.55, floor, top), (a1 - 0.55, a1, floor, top)], 0.02, -1.1, faces="flr", **TERRA)
    for q in lamps:
        turned(b, (q[0], -q[2]), [(0.0, Y + top - 0.08), (0.24, Y + top - 0.07), (0.26, Y + top)], 10, color=(255, 236, 205), mat=LAMP, light=2.2, prog=WITH_LAMPS)
    at = [m + 2.5 * k for k in (-5, -3, -1, 1, 3, 5)]
    Stamp(column, top - floor, 0.63, "tuscan", 20, TERRA).put(b, [f.at(s, floor, -0.72) for s in at], f.right, f.away)
    post = Stamp(baluster)
    for k in range(-2, 3):
        c = m + 5.0 * k
        balustrade(f, post, floor, c - 1.5, c + 1.5, [c - 1.35, c + 1.35], 0.3 if k == 0 else 0.1, 1.0, TERRA, 0.15)
    f.blocks([(m - 1.7, m + 1.7, 3.58, floor)], 0.42, 0.1, **TERRA)
    for s0, s1 in ((0, pier), (L - pier, L)):
        g = S.face(f.plan(s0, STEP), f.plan(s1, STEP), Y)
        g.wall(0, pier, -1.5, 20.0, **CAMPUS)
        banded(g, 0, pier, floor, top)
    for s in (m - 7.5, m - 2.5, m + 2.5, m + 7.5):  # lanterns
        f.blocks([(s - 0.05, s + 0.05, 2.35, 2.95)], 0.3, 0.0, **IRON)
        c = f.plan(s, 0.32)
        turned(b, c, [(0.08, Y + 2.2), (0.15, Y + 2.3), (0.2, Y + 2.75)], 6, color=(255, 214, 150), mat=LAMP, light=0.5, prog=WITH_LAMPS)
        turned(b, c, [(0.23, Y + 2.75), (0.05, Y + 2.98), (0.0, Y + 3.08)], 6, **IRON)
    # Banners between the columns, as they hung in 2020: the tiger's face and the letters of the university.
    g = S.face(f.plan(0, -0.55), f.plan(L, -0.55), Y)
    for k in (-2, -1, 1, 2):
        tiger(g, m + 5.0 * k, 3.5, 6.7, 13.05, 70 + abs(k), (5.0, 9.9) if abs(k) == 1 else None)
    g.sheet(shapely.box(m - 1.75, 6.7, m + 1.75, 13.05), 0.0, -0.01, color=(28, 56, 122), mat=PAINT)
    white = dict(color=(214, 216, 218), mat=PAINT, depth=0.0, align="center")
    g.text("U", m, 10.25, 2.35, 0.012, "cinzel", weight=600, **white)
    g.text("of", m, 9.25, 0.6, 0.012, "alegreya", weight=500, **white)
    g.text("M", m, 7.2, 1.9, 0.012, "cinzel", wide=2.7, weight=600, **white)


def plaza(S, F, Y):
    """Steps, stone benches and hedges before the door and the round emblem in the paving."""
    b, d = S.main, S.fine
    T = 0.28
    prism(b, F.rect(-16.6, -43.0, 16.6, -32.6), Y - 1.2, Y + T, **WALK)
    lid(b, F.rect(-3.9, -42.9, 3.9, -33.0), Y + T + 0.012, color=(98, 100, 98), mat=CONCRETE)
    for i in range(4):
        prism(b, F.rect(-16.6, -43.36 - 0.36 * i, 16.6, -43.0 - 0.36 * i), Y - 1.2, Y + T - 0.15 * (i + 1), **WALK)
    for u in (-3.9, 3.9):
        d.tube([up(F(u, -42.6), Y + T), up(F(u, -42.6), Y + T + 0.9), up(F(u, -44.5), Y + 0.45), up(F(u, -44.5), Y - 0.5)], 0.025, sides=5, color=(150, 150, 148), mat=METAL)
    for u in (-13.2, -7.2, 7.2, 13.2):
        hedge(b, [F(u - 2.4, -40.6), F(u + 2.4, -40.6)], Y + T, 0.62, 1.1)
        b.box(F.at(u, -42.1, Y + T + 0.4), (2.9, 0.12, 0.5), yaw=F.heading, **TERRA)
        for k in (-1.0, 1.0):
            b.box(F.at(u + k, -42.1, Y + T + 0.17), (0.3, 0.38, 0.42), yaw=F.heading, **TERRA)
    for u in (-10.3, 9.9):  # round brick beds of two trees
        c = F(u, -50.2)
        turned(b, c, [(3.5, Y - 1.2), (3.5, Y + 0.05), (3.5, Y + 0.1)], 28, color=CAMPUS["color"], mat=BRICK)
        turned(b, c, [(3.5, Y + 0.1), (3.1, Y + 0.1)], 28, color=(150, 92, 74), mat=MATTE)
        turned(b, c, [(3.1, Y + 0.1), (2.6, Y + 0.34), (1.4, Y + 0.4), (0.0, Y + 0.3)], 20, color=(44, 60, 36), mat=PLANTING, mark=LEAFY)
    # Paved court and the broad walk it opens on, traced from the aerial photograph of June 2025.
    court = S.local([(11101.6, -2922.0), (11101.4, -2936.0), (11100.0, -2939.5), (11096.0, -2941.8), (11080.0, -2942.1), (11075.0, -2941.0), (11071.5, -2937.0), (11070.4, -2930.0), (11070.5, -2921.5),
                     (11066.0, -2921.5), (11065.8, -2936.0), (11062.5, -2940.6), (11056.0, -2941.6), (11056.0, -2949.6), (11098.0, -2950.2), (11155.4, -2951.2), (11155.4, -2944.0), (11141.0, -2943.6), (11137.5, -2941.2), (11135.4, -2937.5), (11134.9, -2930.0), (11134.9, -2922.0)])
    carpet(b, court, S.origin, 0.06, 4.0, **WALK)
    # Emblem of 5.2 m, flush with the paving: an eye drawn in three greys round a brass plate.
    c = F(0.0, -52.3)
    ground = float(S.ground(c)) + 0.09
    disk = lambda r, q=10: shapely.Point(0, 0).buffer(r, quad_segs=q)
    lens = lambda r, k, a: shapely.affinity.rotate(shapely.Point(0, k).buffer(r, quad_segs=10).intersection(shapely.Point(0, -k).buffer(r, quad_segs=10)), a, origin=(0, 0))
    put = lambda y: (lambda q: np.stack([c[0] + q[:, 0], np.full(len(q), y), -(c[1] + q[:, 1])], 1))
    turned(b, c, [(2.7, ground - 0.04), (2.7, ground)], 40, color=(60, 66, 76), mat=CONCRETE)
    for i, (g, tint) in enumerate(((disk(2.7), (66, 73, 84)), (disk(2.5).difference(disk(2.42)), (108, 116, 126)), (lens(2.9, 1.5, 0).difference(lens(2.75, 1.6, 0)), (122, 130, 138)), (lens(2.75, 1.6, 0).difference(disk(1.25)), (84, 92, 103)),
                                   (disk(1.32).difference(disk(1.2)), (130, 138, 146)), (lens(1.45, 0.8, 90).difference(lens(1.3, 0.8, 90)), (128, 136, 144)), (shapely.box(-0.62, -0.42, 0.62, 0.42), (152, 112, 52)))):
        flatten(b if i in (0, 2, 6) else d, g, put(ground + 0.004 * i), UP, color=tint, mat=METAL if i == 6 else CONCRETE)
    p = F(0.4, -72.0)
    y = float(S.ground(p))
    mast(b, p, y - 0.3, y + 22.0, 0.11, (196, 196, 194))
    flag(b, p, y + 21.4, 3.6, 2.2)
    flag(b, p, y + 18.8, 2.4, 1.5, stripes=((166, 28, 44), (166, 28, 44)), canton=(28, 44, 98))


def normal(S):
    """The Administration Building, begun as the West Tennessee State Normal School."""
    F = S.frame(11119.75, -2890.05, -1.75)
    Y = 94.5 - NAVD
    b, d = S.on(Y)
    A, B, C, V0, V1, N = 47.35, 37.1, 27.7, -30.4, -25.0, -5.0  # half widths and lines of the plan
    ring = F.ring((-A, V0), (-B, V0), (-B, V1), (B, V1), (B, V0), (A, V0), (A, 1.3), (C, 1.3), (C, N), (-C, N), (-C, 1.3), (-A, 1.3))
    side = S.faces(ring, Y)
    for u0, u1 in ((-A, -B), (B, A)):
        temple(S, F, u0, u1, V0, Y)
    for i in (1, 3):
        side[i].wall(0, side[i].L, -1.5, 16.2, **CAMPUS)
    for a, c in ((-B, -16.95), (16.95, B)):
        wing(S.face(F(a, V1), F(c, V1), Y), [3.55 + 4.35 * k for k in range(4)])
    seven = [2.95, 6.95, 10.95, 15.85, 20.75, 24.75, 28.75]
    for f in (side[5], side[11]):  # the ends, their stair window and portal in the middle
        wing(f, seven, 2.3, skip=(3,))
        c = seven[3]
        f.blocks([(c - 1.35, c + 1.35, 4.6, 12.2)], 0.1, 0.0, faces="flrtb", **TERRA)
        f.pane(c - 0.9, c + 0.9, 5.0, 11.8, 0.12, mull=(3, 5), bar=0.08, seed=50, **PALE)
        f.sheet(arch_shape(c, 4.4, -0.3, 3.9), 0.75, 0.0, **TERRA)
        f.sheet(arch_shape(c, 2.6, 0.0, 3.1), 0.77, color=(30, 32, 36), mat=GLASS, light=0.0015, prog=WITH_LAMPS)
        for s0, s1 in ((0, 1.35), (f.L - 1.35, f.L)):
            banded(f, s0, s1, 3.95, 12.6)
    for i, n in ((6, 4), (7, 1), (8, 11), (9, 1), (10, 4)):
        f = side[i]
        wing(f, f.row(f.L / n), 2.4, piers=False)
    run(b, ring, moulding("band", 0.4, 0.14), Y + 3.55, True, **TERRA)
    entablature(S, ring, Y, 12.6, True, tall=1.0)
    deck(b, ring, Y + 13.0, Y + 16.2, 0.4, DARK_ROOF, CAMPUS, TERRA)
    mid = F.ring((-16.95, -32.8 - STEP), (-14.4, -32.8 - STEP), (-14.4, -32.8), (14.4, -32.8), (14.4, -32.8 - STEP), (16.95, -32.8 - STEP), (16.95, -17.3), (10.55, -17.3), (10.55, -21.0), (-10.55, -21.0), (-10.55, -17.3), (-16.95, -17.3))
    M = S.faces(mid, Y)
    for f in (M[1], M[3]):
        f.wall(0, f.L, -1.5, 20.0, **CAMPUS)
    for f in (M[5], M[11]):  # its sides: small windows in the part that stands before the wings
        s = [2.8, 5.4] if f is M[5] else [f.L - 2.8, f.L - 5.4]
        holes = []
        for c in s:
            for h0, h1 in ((1.3, 3.0), (5.3, 7.3), (9.2, 11.0), (12.4, 13.8)):
                f.pane(c - 0.45, c + 0.45, h0, h1, -0.2, mull=(1, 2), bar=0.06, seed=51, **PALE)
                holes.append(shapely.box(c - 0.45, h0, c + 0.45, h1))
                f.blocks([(c - 0.55, c + 0.55, h0 - 0.14, h0)], 0.1, 0.0, faces="ftb", fine=True, **TERRA)
        f.cut(shapely.box(0, -1.5, f.L, 20.0), holes, 0.2, **CAMPUS)
        banded(f, *((0, 7.8) if f is M[5] else (f.L - 7.8, f.L)), 3.95, 14.7)
    for i in (6, 7, 8, 9, 10):
        M[i].wall(0, M[i].L, 12.0, 20.0, **CAMPUS)
    loggia(S, F, Y)
    for q in ([F(-16.95, -25.0), F(-16.95, -32.8 - STEP), F(-14.4, -32.8 - STEP), F(-14.4, -32.8)], [F(14.4, -32.8), F(14.4, -32.8 - STEP), F(16.95, -32.8 - STEP), F(16.95, -25.0)]):
        run(b, q, moulding("band", 0.4, 0.14), Y + 3.55, **TERRA)
    entablature(S, mid, Y, 14.7, True, frieze=0.9, tall=1.0, out=1.35, course=1.15)
    deck(b, mid, Y + 17.5, Y + 20.0, 0.4, DARK_ROOF, CAMPUS, TERRA)
    # Hipped skylight on the main roof, the auditorium with its stage house, the wings of a later time.
    hip_ = [F.at(u, v, Y + h) for u, v, h in ((-6.7, -16.9, 13.0), (6.5, -16.9, 13.0), (6.5, -7.7, 13.0), (-6.7, -7.7, 13.0), (-2.2, -12.3, 15.2), (2.0, -12.3, 15.2))]
    glass = dict(color=(120, 132, 138), mat=GLASS)
    facing(b, [[hip_[i] for i in q] for q in ((0, 1, 5, 4), (1, 2, 5, 5), (2, 3, 4, 5), (3, 0, 4, 4))], UP, **glass)
    for v0, v1, u0, u1, roof, top in ((-4.2, 20.2, -11.8, 11.4, 108.9, 109.5), (20.2, 33.4, -11.9, 11.5, 113.5, 114.2), (33.4, 42.95, -6.3, 9.1, 106.4, 106.9)):
        q = F.rect(u0, v0, u1, v1)
        shell(S, q, 93.0, roof, top, CAMPUS, TERRA, 0.35, DARK_ROOF)
    for u, k in ((11.45, 1), (-11.85, -1)):
        f = S.face(*((F(u, -3.0), F(u, 20.0)) if k > 0 else (F(u, 20.0), F(u, -3.0))), Y)
        for c in f.row(4.4):
            for h0, h1 in ((1.6, 3.6), (6.2, 9.6)):
                f.pane(c - 1.2, c + 1.2, h0, h1, 0.03, mull=(2, 2), bar=0.09, seed=52, **PALE)
                f.blocks([(c - 1.35, c + 1.35, h0 - 0.18, h0), (c - 1.35, c + 1.35, h1, h1 + 0.2)], 0.1, 0.0, faces="ftb", **TERRA)
    light_roof = WHITE_ROOF
    for u0, u1 in ((-48.4, -28.6), (32.2, 47.75)):
        q = F.rect(u0, 6.2, u1, 25.4)
        part = b.glazing(3.4, 4.2, 2.1, 2.2, recess=0.15, mull=(1.05, 1.1), bar=0.07, seed=8, **PALE)
        walls(b, q, Y - 1.5, Y + 13.8, part=part, cols=None, rows=None, **CAMPUS)
        deck(b, q, Y + 13.2, Y + 13.8, 0.35, light_roof, CAMPUS, TERRA)
        prism(b, F.rect(u0 + 7.5, 1.3, u0 + 11.0, 6.2), Y - 1.5, Y + 12.6, color=(70, 78, 86), mat=GLASS)
    shell(S, F.rect(-27.6, -5.0, -14.0, 1.0), 93.0, 98.2, 98.6, CAMPUS)
    plaza(S, F, Y)
    S.place("uofm-administration", "University of Memphis, Administration Building", "Begun in 1911 for the West Tennessee State Normal School, which opened here in 1912 and became the University of Memphis.",
            F.ring((-48.5, -31.6), (48.5, -31.6), (48.5, 25.6), (11.6, 43.2), (-11.9, 43.2), (-48.6, 25.6)), Y, Y + 20.0)
