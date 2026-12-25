"""The Guest House at Graceland, the hotel of 2016 north of the house (HBG Design).

Plan and heights from the points of the lidar of 2017, looks and night light from two photographs of the builder's:
stone and white columns below, five floors of pale brick or white boards between white piers with dark louvres, a grey
gabled roof over the middle, a white arcade before the door. What the photographs do not show repeats what they show.
"""
from .kit import *  # noqa: F403

BRICK_ = dict(color=(136, 122, 107), mat=BRICK)
BOARDS = dict(color=(196, 196, 191), mat=WOOD, grain=0.8)
WHITE = dict(color=(212, 211, 205), mat=PAINT)
ROCK = dict(color=(146, 128, 102), mat=STONE, grain=1.5)
LOUVRE = dict(color=(26, 30, 31), mat=WOOD, grain=2.0)
SHINGLE = dict(color=(58, 62, 68), mat=WOOD, grain=0.7)
FLAT = dict(color=(178, 177, 172), mat=MATTE)
PAVE = dict(color=(142, 131, 113), mat=CONCRETE)
WINDOW_ = dict(w=1.5, h=1.8, lift=0.75, recess=0.14, mull=(0.5, 0.45), bar=0.028, frame=(214, 213, 207), glass=(26, 31, 36), blinds=0.35, use=HOTEL, level=0.0095, cool=0.05)
SHOPPY = dict(frame=(206, 204, 196), glass=(28, 30, 32), shop=True, use=HOTEL, level=0.0095, cool=0.0)
Y = 27.6  # the forecourt
# Eaves of the porches on the drive side, from north to south, in metres south and east of the middle of the front.
PORCH = [(-46.6, -17.1), (-26.1, -17.1), (-26.1, -4.1), (-9.7, -4.1), (-9.7, -6.2), (9.6, -6.2), (9.6, -4.1), (15.7, -4.1), (15.7, -7.2), (25.7, -7.2), (25.7, -12.8), (42.4, -12.8), (42.4, -4.4)]
E0, FLOOR = 5.5, 3.08  # top of the ground floor, height of a floor
GLOW = dict(prog=LAMPLIGHT)


def lift_light(n, low, high):
    """Light of an upright strip lit from its foot: brighter below, for n faces of four corners."""
    return np.tile([low, low, high, high], n)


def side(f, h0, rows, s0=0.0, s1=None, wall=BRICK_, bay=8.8, top=True, eave=21.9, lit=True, seed=1):
    """One front: white piers between dark louvres, two windows between them on every floor, a white top floor with shutters.

    h0: foot of the lowest of `rows` floors; the uppermost gets the white wall when `top` is set. eave: top of the entablature."""
    s1 = f.L if s1 is None else s1
    n = max(1, int(round((s1 - s0) / bay)))
    B = (s1 - s0) / n
    P, V = 1.0, 0.85  # pier, louvre strip
    h1 = h0 + rows * FLOOR
    low = h1 - FLOOR if top else h1
    for k in range(n):
        a, c = s0 + k * B, s0 + (k + 1) * B
        g0, g1 = a + P / 2 + V, c - P / 2 - V
        f.win(g0, g1, h0, low, rows - 1 if top else rows, 2, WINDOW_ | dict(seed=seed), **wall)
        f.blocks([(a + P / 2, g0, h0, low), (g1, c - P / 2, h0, low)], 0.03, 0.0, faces="f", **LOUVRE)
        if top:
            f.win(a + P / 2, c - P / 2, low, h1, 1, 2, WINDOW_ | dict(seed=seed + 7), **WHITE)
            q = (c - a - P) / 2
            for m in (a + P / 2 + q / 2, a + P / 2 + 1.5 * q):
                f.blocks([(m - 0.75 - 0.52, m - 0.8, low + 0.72, low + 2.58), (m + 0.8, m + 0.75 + 0.52, low + 0.72, low + 2.58)], 0.05, 0.0, faces="f", **LOUVRE)
    x = np.clip(s0 + np.arange(n + 1) * B, s0 + P / 2, s1 - P / 2)
    piers = [(q - P / 2, q + P / 2, h0, h1) for q in x]
    f.blocks(piers, 0.26, 0.0, faces="f", **WHITE, **(GLOW | dict(light=lift_light(len(piers), 0.0026, 0.0004)) if lit else {}))
    f.blocks(piers, 0.26, 0.0, faces="lr", **WHITE)
    f.blocks([(q - P / 2 - 0.07, q + P / 2 + 0.07, h, h + t) for q in x for h, t in ((h0, 0.45), (low - 0.1, 0.24), (h1 - 0.2, 0.2))], 0.34, 0.0, faces="flrtb", fine=True, **WHITE)
    if top:
        f.run([(0, 0), (0.1, 0), (0.18, 0.12), (0.18, 0.22), (0, 0.22)], low - 0.1, s0, s1, **WHITE)
    f.blocks([(s0, s1, h1, eave - 0.55)], 0.06, 0.0, faces="ft", **WHITE)
    f.run([(0, 0), (0.12, 0.0), (0.2, 0.14), (0.62, 0.2), (0.62, 0.42), (0.76, 0.55), (0.0, 0.55)], eave - 0.55, s0, s1, **WHITE)
    if eave > 20:
        f.studs(f.row(0.8, s0, s1), 0.24, eave - 0.72, eave - 0.36, 0.5, faces="fb", **WHITE)


def block(S, ring, base, foot, rows, eave, roof=None, wall=BOARDS, only=None, lit=(), top=True, coping=0.0):
    """A wing: fronts by side(), stone below `foot`, flat roof."""
    r = ccw(ring)
    F = S.faces(r, Y)
    for i, f in enumerate(F):
        if only is not None and i not in only:
            continue
        if f.L < 4:
            f.wall(0, f.L, base, eave, **wall)
            continue
        side(f, foot, rows, wall=wall, eave=eave, lit=i in lit, seed=3 + i, top=top)
    if roof is not None:
        deck(S.main, r, Y + roof, Y + eave, 0.35, FLAT, WHITE, WHITE)
    return F


def middle(S, F):
    """Six floors under the gabled roof."""
    b, d = S.main, S.fine
    ring = F.rect(-21.9, 0.7, 21.6, 22.4)
    G = S.faces(ring, Y)
    for i, f in enumerate(G):
        o = np.dot(f.o, F.v)
        if abs(o) > 0.9:
            side(f, E0, 5, wall=BRICK_, bay=9.0, eave=22.3, seed=20 + i)
        else:
            f.wall(0, f.L, 15.0, 22.3, **BOARDS)
    look = dict(roof=SHINGLE, trim=WHITE)
    pitched(b, F, -21.9, 21.6, 0.7, 22.4, Y + 22.3, Y + 29.5, vr=11.5, ends=0.4, eaves=0.7, thick=0.2, gable=(BOARDS, BOARDS), **look)
    for u, v in ((-22.1, 8.8),):
        c = F(u, v)
        b.box(up(c, Y + 27.2), (2.6, 10.6, 1.3), yaw=F.heading + np.pi / 2, **WHITE)
        b.box(up(c, Y + 32.6), (2.9, 0.35, 1.6), yaw=F.heading + np.pi / 2, **WHITE)
    # Machines sunk into the east slope.
    for u in np.arange(-18, 20, 5.2):
        b.box(up(F(u, 18.4), Y + 25.6), (3.0, 1.8, 2.2), yaw=F.heading, color=(168, 170, 170), mat=METAL)
    return ring


def low_roof(S, F, line, y0, y1, depth, **look):
    """Shingled lean-to along a line of frame points, from its eave y0 up to y1, `depth` metres to the left of the walk."""
    p = [np.array(F(*q)) for q in line]
    a, c = offset(p, 0.0), offset(p, -depth)
    quads(S.main, np.stack([[up(q, Y + h) for q in r] for r, h in ((a[:-1], y0), (a[1:], y0), (c[1:], y1), (c[:-1], y1))], 1), **SHINGLE)
    run(S.main, p, [(-0.5, -0.42), (0.0, -0.42), (0.0, -0.05), (0.08, 0.02), (0.0, 0.04)], Y + y0, **WHITE)
    under_ = np.stack([[up(q, Y + y0 - 0.4) for q in r] for r in (c[:-1], c[1:], a[1:], a[:-1])], 1)
    facing(S.main, under_, (0, -1, 0), ao=0.6, light=0.0011, **WHITE, **GLOW)


def porch(S, F, line, twin=0.0, step=4.4, inset=0.45, h=3.7, w=0.42):
    """White square columns under the eave along a line, singly or in pairs."""
    P, Q = [], []
    for a, c in zip(line, line[1:]):
        a, c = np.asarray(a, float), np.asarray(c, float)
        L = np.hypot(*(c - a))
        t = (c - a) / L
        o = np.array([-t[1], t[0]])
        n = max(1, int(round(L / step)))
        for k in range(n + 1):
            for x in ((-twin / 2, twin / 2) if twin else (0.0,)):
                P.append(a + t * np.clip(L * k / n + x, inset, L - inset) + o * inset)
    for p in P:
        c = F(*p)
        S.main.box(up(c, Y + h / 2 - 0.15), (w, h + 0.3, w), yaw=F.heading, light=rising(Y, Y + h, 0.0008, 0.0018), **GLOW, **WHITE)
        S.fine.box(up(c, Y + 0.12), (w + 0.16, 0.36, w + 0.16), yaw=F.heading, **WHITE)
        S.fine.box(up(c, Y + h - 0.2), (w + 0.14, 0.16, w + 0.14), yaw=F.heading, **WHITE)


def ground_floor(S, F):
    """Lobby, restaurant and porches: stone walls with tall glazed doors behind white columns."""
    b, d = S.main, S.fine
    lobby = [(-45.4, 23.1), (-45.4, -13.0), (-27.2, -13.0), (-27.2, 0.2), (16.8, 0.2), (16.8, -3.1), (26.8, -3.1), (26.8, -8.7), (41.3, -8.7), (41.3, 2.5), (42.1, 2.5), (42.1, 20.5), (21.6, 20.5), (21.6, 22.4), (-21.9, 22.4), (-21.9, 23.1)]
    ring = [F(u, v) for u, v in lobby]
    for f in S.faces(ring, Y):
        f.wall(0, f.L, -1.5, E0, **ROCK)
        n = int((f.L - 1.2) / 4.4)
        for k in range(n):
            s = f.L * (k + 0.5) / n
            f.blocks([(s - 1.62, s + 1.62, 0, 3.12)], 0.05, 0.0, faces="flrt", **WHITE)
            f.pane(s - 1.5, s + 1.5, 0.05, 3.0, 0.07, (4, 1), bar=0.07, **SHOPPY)
            f.blocks([(s - 1.5, s + 1.5, 2.3, 2.38)], 0.1, 0.07, faces="ftb", fine=True, **WHITE)
        d_ = [f.L * (k + 0.5) / n + f.L / n / 2 for k in range(n - 1)] if n > 1 else []
        f.blocks([(x - 0.13, x + 0.13, 2.0, 2.65) for x in d_], 0.2, 0.0, faces="flrtb", fine=True, color=(28, 28, 28), mat=PAINT)
        f.blocks([(x - 0.09, x + 0.09, 2.06, 2.55) for x in d_], 0.215, 0.2, faces="f", fine=True, color=(255, 214, 150), mat=LAMP, light=2.2, prog=WITH_LAMPS)
    flat = shapely.Polygon([(-60.0, 12.0)] + [(-60.0, PORCH[0][1])] + PORCH[1:-1] + [(PORCH[-1][0], 12.0)]).buffer(-4.55, join_style="mitre").intersection(shapely.box(-45.4, -20, 50, 3))
    lid(b, [F(u, v) for u, v in ccw(flat)], Y + 5.6, **FLAT)
    # Porch on the front side: the walk goes from north to south, the house on its left.
    low_roof(S, F, PORCH, 4.2, 5.95, 4.6)
    for line in ([PORCH[0], (-40.0, -17.1)], [(-28.0, -17.1), *PORCH[1:5], (-3.9, -6.2)], [(3.6, -6.2), *PORCH[5:11], (28.6, -12.8)], [(39.8, -12.8), *PORCH[11:]]):
        porch(S, F, line)
    east = [(21.6, 28.1), (-30.2, 28.1)]
    low_roof(S, F, east, 4.1, 5.7, 5.7)
    porch(S, F, east, 0.75, 8.8, w=0.5)
    # Gabled stone pavilions with a round-headed window to the drive.
    for u0, u1, v, ridge in ((-39.8, -28.2, -17.6, 7.2), (28.8, 39.6, -13.2, 7.0)):
        f = S.face(F(u0, v), F(u1, v), Y)
        m = f.L / 2
        hole = shapely.box(m - 1.9, 0.5, m + 1.9, 2.75).union(shapely.affinity.scale(shapely.Point(m, 3.15).buffer(1.9, quad_segs=8), 1, 0.92, origin=(m, 3.15)).intersection(shapely.box(0, 3.1, f.L, 9)))
        f.cut(gable_shape(f.L, -1.5, 4.25, ridge - 0.1), list(hole.geoms), 0.2, **ROCK)
        g = f.sub(0, f.L, -0.18)
        g.pane(m - 1.9, m + 1.9, 0.5, 2.75, 0.0, (6, 3), bar=0.035, **SHOPPY)
        fan = shapely.affinity.scale(shapely.Point(m, 3.15).buffer(1.9, quad_segs=8), 1, 0.92, origin=(m, 3.15)).intersection(shapely.box(0, 3.1, f.L, 9))
        g.sheet(fan, 0.0, color=(40, 38, 34), mat=GLASS, light=0.0035, prog=WITH_LAMPS)
        rays = shapely.union_all([shapely.LineString([(m, 3.15), (m + 2.1 * np.cos(a), 3.15 + 2.0 * np.sin(a))]).buffer(0.035) for a in np.radians(np.arange(22.5, 180, 22.5))] + [shapely.Point(m, 3.15).buffer(0.95).boundary.buffer(0.035)]).intersection(fan)
        g.sheet(rays, 0.03, fine=True, **WHITE)
        f.sheet(hole.buffer(0.16, join_style="mitre").difference(hole), 0.06, 0.0, **WHITE)
        pitched(b, S.frame(*(np.array(F(u0, v)) + S.origin), np.degrees(np.arctan2(F.v[1], F.v[0]))), 0.0, 1.9, -(u1 - u0), 0.0, Y + 4.25, Y + ridge, ends=0.3, eaves=0.4, thick=0.16, roof=SHINGLE, trim=WHITE, gable=(None, BOARDS), attic=Y + 3.6)
        S.face(F(u0, v + 4.6), F(u0, v), Y).wall(0, 4.6, -1.5, 4.3, **ROCK)
        S.face(F(u1, v), F(u1, v + 4.6), Y).wall(0, 4.6, -1.5, 4.3, **ROCK)
    return ring


def arcade(S, F):
    """White porte-cochere: arches left and right, a pediment on paired columns in the middle, floodlit at night."""
    b, d = S.main, S.fine
    lit = dict(light=rising(Y, Y + 5.2, 0.0008, 0.0021), **GLOW)
    v0, v1, w, half = -26.2, -12.2, 10.9, 2.9
    paint = WHITE | lit
    for sgn, v in ((1, v0), (-1, v1)):
        f = S.face(F(-w, v), F(w, v), Y) if sgn > 0 else S.face(F(w, v), F(-w, v), Y)
        m, hole = f.L / 2, []
        for k in range(3):
            for s in (1.4 + 2.65 * k, f.L - 1.4 - 2.65 * k):
                hole.append(arch_hole(s, 0.95, 3.1, 0.95))
        for a, c in ((0.0, m - half), (m + half, f.L)):
            wall_ = shapely.box(a, -0.6, c, 5.2)
            f.cut(wall_, [h for h in hole if a < h.centroid.x < c], 0.55, **paint)
            f.run([(0, 0), (0.1, 0.0), (0.16, 0.1), (0.36, 0.2), (0.36, 0.42), (0, 0.42)], 5.2, a, c, **WHITE)
            f.studs(f.row(0.32, a, c), 0.14, 5.05, 5.24, 0.13, faces="flrb", **WHITE)
        for h in hole:
            ring_ = h.buffer(0.14, join_style="mitre").difference(h).intersection(shapely.box(0, 2.2, f.L, 9))
            f.sheet(ring_, 0.05, 0.0, fine=True, **WHITE)
        S_ = [s for h in hole for s in (h.bounds[0], h.bounds[2])]
        f.blocks([(s - 0.28, s + 0.28, 2.95, 3.15) for s in S_], 0.07, 0.0, faces="flrtb", fine=True, **WHITE)
        if sgn < 0:
            continue
        # Middle bay with its pediment.
        g = f.sub(m - half, m + half, 1.1)
        for s in (0.42, 1.2, g.L - 1.2, g.L - 0.42):
            Stamp(column, 5.0, 0.29, "tuscan", 14, paint).put(b, [g.at(s, 0.0, -0.45)], g.right, g.away)
        g.blocks([(0, g.L, 5.0, 5.95)], 0.0, -0.95, faces="flrtb", **paint)
        g.run([(0, 0), (0.12, 0), (0.3, 0.16), (0.3, 0.3), (0, 0.3)], 5.95, **WHITE)
        g.studs(g.row(0.3), 0.14, 5.78, 5.96, 0.12, faces="flrb", **WHITE)
        tri = shapely.Polygon([(0, 6.2), (g.L, 6.2), (g.L, 6.65), (g.L / 2, 8.3), (0, 6.65)])
        g.sheet(tri, -0.12, **paint)
        crest = shapely.affinity.scale(shapely.Point(g.L / 2, 7.1).buffer(0.42), 1.25, 1.0)
        g.sheet(crest.difference(crest.buffer(-0.12)), 0.0, -0.12, fine=True, **WHITE)
    # Ends with a wide opening for the cars.
    for sgn, u in ((-1, -w), (1, w)):
        f = S.face(F(u, v1), F(u, v0), Y) if sgn < 0 else S.face(F(u, v0), F(u, v1), Y)
        n = [arch_hole(f.L * 0.27, f.L * 0.2, 3.3, 0.9), arch_hole(f.L * 0.73, f.L * 0.2, 3.3, 0.9)]
        f.cut(shapely.box(0, -0.6, f.L, 5.2), n, 0.55, **paint)
        f.run([(0, 0), (0.1, 0.0), (0.16, 0.1), (0.36, 0.2), (0.36, 0.42), (0, 0.42)], 5.2, **WHITE)
    r = F.rect(-w, v0, w, v1)
    under(b, grow(ccw(r), -0.3), Y + 4.9, **(WHITE | dict(light=0.0021, **GLOW)))
    deck(b, r, Y + 5.3, Y + 5.62, 0.3, FLAT, WHITE, WHITE)
    T = S.frame(*(np.array(F(0, v0 - 1.1)) + S.origin), np.degrees(np.arctan2(F.v[1], F.v[0])))
    pitched(b, T, 0.0, 17.6, -half, half, Y + 6.65, Y + 8.35, ends=0.3, eaves=0.35, thick=0.14, roof=SHINGLE, trim=WHITE, gable=(None, BOARDS))
    for s in (-1, 1):
        b.beam(up(T(0.9, s * (half - 0.15)), Y + 5.8), up(T(17.6, s * (half - 0.15)), Y + 5.8), 0.3, 1.8, **WHITE)
    pitched(b, T, 17.6, 24.0, -half, half, Y + 4.25, Y + 5.6, ends=0.0, eaves=0.3, thick=0.12, roof=SHINGLE, trim=WHITE)
    under(b, [T(15.1, -half), T(24.0, -half), T(24.0, half), T(15.1, half)], Y + 4.15, **(WHITE | dict(light=0.0024, **GLOW)))
    for u in (-7.4, 0.0, 7.4):
        for v in (-22.6, -15.8):
            lamp(d, F(u, v), Y + 4.55, 0.2, 3.0, (255, 228, 190))
    S.place("guest-house-portico", "Porte-cochere of the Guest House", "Its gable on white columns repeats the front of the house down the road.", r, Y, Y + 8.2, clear=False)
    return r


def arch_hole(s, half, spring, rise):
    a = np.linspace(0, np.pi, 11)
    return shapely.Polygon([(s - half, -0.6), (s + half, -0.6), *[(s + half * np.cos(t), spring + rise * np.sin(t)) for t in a]]).buffer(0)


def wings(S, F):
    b, d = S.main, S.fine
    north = F.ring((-44.3, 2.5), (-21.9, 2.5), (-21.9, 20.6), (-34.0, 20.6), (-34.0, 23.1), (-44.3, 23.1))
    block(S, north, 5.0, E0, 5, 21.9, 21.05, lit=range(6))
    south = F.rect(21.6, 2.5, 42.1, 20.5)
    block(S, south, 5.0, E0, 5, 21.9, 21.05, lit=range(4))
    # Stone stair tower in the corner of the court.
    t = F.rect(-40.0, 20.6, -30.1, 27.3)
    for f in S.faces(t, Y):
        f.win(0, f.L, 0.0, 18.5, 6, 1, WINDOW_ | dict(seed=51), **ROCK)
        f.wall(0, f.L, 18.5, 22.4, **WHITE)
        f.wall(0, f.L, -1.5, 0.0, **ROCK)
        f.run([(0, 0), (0.12, 0), (0.3, 0.2), (0.3, 0.4), (0, 0.4)], 22.1, **WHITE)
    deck(b, ccw(t), Y + 22.0, Y + 22.5, 0.3, FLAT, WHITE, WHITE)
    ne = S.local([(3356.2, -10564.6), (3368.7, -10564.6), (3368.7, -10566.6), (3403.3, -10566.6), (3403.3, -10564.6), (3415.8, -10564.6), (3415.8, -10557.8), (3418.8, -10557.8), (3418.8, -10548.7),
                  (3415.8, -10548.7), (3415.8, -10547.0), (3403.3, -10547.0), (3403.3, -10545.2), (3368.7, -10545.2), (3368.7, -10547.2), (3356.2, -10547.2)])
    W = S.frame(3343.4, -10664.8, -30.3)
    se = W.rect(0.4, -0.4, 76.2, 21.1)
    for ring, seed in ((ne, 60), (se, 70)):
        for i, f in enumerate(S.faces(ring, Y)):
            f.wall(0, f.L, -7.5, 0.0, **ROCK)
            f.run([(0, 0), (0.12, 0.04), (0.12, 0.2), (0, 0.24)], 3.2, **WHITE)
            if f.L < 4:
                f.wall(0, f.L, 0.0, 3.4, **ROCK)
                f.wall(0, f.L, 3.4, 18.4, **BOARDS)
                continue
            f.win(0, f.L, 0.0, 3.4, 1, max(1, round(f.L / 4.4)), WINDOW_ | dict(seed=seed), **ROCK)
            side(f, 3.4, 4, wall=BOARDS, eave=18.4, lit=False, seed=seed + i)
        deck(b, ccw(ring), Y + 17.95, Y + 18.4, 0.35, FLAT, WHITE, WHITE)
    for ring, n in ((S.local([(3357.0, -10565.0), (3418.0, -10565.0), (3418.0, -10547.0), (3357.0, -10547.0)]), 7), (se, 9)):
        r = ccw(ring)
        for k in range(n):
            for q in (0.3, 0.7):
                p = r[0] * (1 - q) * (1 - (k + 0.5) / n) + r[1] * (1 - q) * ((k + 0.5) / n) + r[2] * q * ((k + 0.5) / n) + r[3] * q * (1 - (k + 0.5) / n)
                d.box(up(p, Y + 18.25), (0.9, 0.6, 0.9), color=(160, 160, 156), mat=METAL)
    link = S.local([(3342.5, -10644.0), (3346.6, -10644.0), (3354.6, -10654.8), (3346.6, -10659.0)])
    for f in S.faces(link, Y):
        f.win(0, f.L, 0.0, 15.4, 5, max(1, round(f.L / 3.6)), WINDOW_ | dict(seed=81), **BOARDS)
        f.wall(0, f.L, -1.5, 0.0, **ROCK)
        f.run([(0, 0), (0.3, 0.2), (0.3, 0.4), (0, 0.4)], 17.2, **WHITE)
        f.wall(0, f.L, 15.4, 17.3, **WHITE)
    deck(b, ccw(link), Y + 17.3, Y + 17.6, 0.3, FLAT, WHITE, WHITE)
    foot = [(3335.0, -10644.0), (3335.0, -10650.6), (3335.9, -10656.6), (3339.2, -10660.3), (3344.8, -10660.0)]  # porch at the foot of the link
    c, p = np.mean(S.local(foot), 0), S.local(foot)
    under(b, ccw(p), Y + 4.0, **(WHITE | dict(light=0.0011, **GLOW)))
    low_roof(S, S.frame(*S.origin), [tuple(q) for q in p], 4.1, 5.7, 3.4)
    lid(b, [q + (c - q) * 0.42 for q in p] + [S.local([(3344.0, -10650.0)])[0]], Y + 5.62, **FLAT)
    for q in p[1:]:
        b.box(up(q + (c - q) / np.hypot(*(c - q)) * 0.5, Y + 1.8), (0.42, 4.0, 0.42), **WHITE)
    for u in (-42.0, -37.0, 26.0, 31.0, 36.0):
        b.box(up(F(u, 11.0), Y + 21.8), (3.2, 1.5, 2.2), yaw=F.heading, color=(168, 170, 170), mat=METAL)
    return north, south, ne, se


def halls(S):
    """Ballroom and theatre on the north side: plain walls with white piers."""
    b, d = S.main, S.fine
    ball_ = S.local([(3289.5, -10540.0), (3289.5, -10512.1), (3293.9, -10512.1), (3293.9, -10509.2), (3314.2, -10509.2), (3314.2, -10514.5), (3360.0, -10514.5), (3360.0, -10542.3), (3312.6, -10542.3), (3312.6, -10540.0)])
    for f in S.faces(ball_, Y):
        f.wall(0, f.L, -4.5, 8.3, **BOARDS)
        f.wall(0, f.L, -4.5, 1.1, 0.06, **ROCK)
        x = f.row(6.4)
        f.blocks([(s - 0.4, s + 0.4, 1.1, 7.7) for s in x], 0.14, 0.0, faces="flr", **WHITE)
        f.run([(0, 0), (0.1, 0), (0.34, 0.24), (0.34, 0.5), (0, 0.5)], 7.8, **WHITE)
    deck(b, ccw(ball_), Y + 8.0, Y + 8.35, 0.35, FLAT, WHITE, WHITE)
    kitchen = S.local([(3320.3, -10504.7), (3363.3, -10504.7), (3363.3, -10513.8), (3369.0, -10513.8), (3369.0, -10542.3), (3360.0, -10542.3), (3360.0, -10514.5), (3320.3, -10514.5)])
    for f in S.faces(kitchen, Y):
        f.wall(0, f.L, -6.6, 5.6, **BOARDS)
    deck(b, ccw(kitchen), Y + 5.1, Y + 5.7, 0.3, FLAT, WHITE, WHITE)
    for e in np.arange(3330.0, 3362.0, 6.0):
        b.box(up(S.local([(e, -10509.4)])[0], Y + 6.0), (3.6, 1.9, 4.2), color=(160, 162, 162), mat=METAL)
    foyer = S.local([(3289.4, -10540.4), (3294.0, -10542.0), (3300.9, -10542.9), (3305.0, -10545.2), (3307.2, -10549.0), (3307.2, -10555.6), (3318.5, -10555.6), (3335.0, -10558.0), (3356.0, -10558.0), (3356.0, -10542.3), (3312.6, -10542.3), (3312.6, -10540.0)])
    for f in S.faces(foyer, Y):
        f.wall(0, f.L, -1.5, 5.6, **ROCK)
        n = int(f.L / 3.4)
        for k in range(n):
            s = f.L * (k + 0.5) / n
            f.pane(s - 1.3, s + 1.3, 0.1, 3.3, 0.04, (2, 2), bar=0.07, **SHOPPY)
        f.run([(0, 0), (0.1, 0), (0.3, 0.2), (0.3, 0.42), (0, 0.42)], 5.2, **WHITE)
    deck(b, ccw(foyer), Y + 5.4, Y + 5.65, 0.3, FLAT, WHITE, WHITE)
    return ball_, kitchen, foyer


def court(S, F):
    """Oval lawn, pool and terraces behind the house; paving before the door."""
    b, d = S.main, S.fine
    at = lambda q: GROUND.many(np.asarray(q) + S.origin)
    L = lambda pts: S.local(pts)
    c = L([(3377.4, -10600.5)])[0]
    oval = lambda r, q: shapely.Polygon(arc(c, r, 0, 360, 40, q)[:-1])
    deck_ = shapely.Polygon(L([(3394.6, -10574.6), (3420.0, -10574.2), (3420.0, -10622.4), (3400.0, -10622.4), (3392.6, -10617.0), (3390.4, -10610.0), (3391.6, -10590.0), (3394.4, -10584.0)]))
    pool = shapely.Polygon(L([(3398.7, -10590.7), (3407.0, -10590.7), (3407.0, -10613.8), (3398.7, -10613.8)]))
    walk = shapely.Polygon(L([(3360.6, -10568.0), (3364.8, -10568.0), (3364.8, -10628.0), (3360.6, -10628.0)])).union(shapely.Polygon(L([(3360.6, -10571.0), (3395.0, -10571.6), (3395.0, -10574.6), (3360.6, -10574.0)]))).union(shapely.Polygon(L([(3356.0, -10625.4), (3390.0, -10625.4), (3390.0, -10628.2), (3356.0, -10628.2)])))
    stone = oval(12.4, 17.4).difference(oval(10.6, 15.6)).union(shapely.Polygon(L([(3387.0, -10596.8), (3393.0, -10596.8), (3393.0, -10604.2), (3387.0, -10604.2)])).difference(oval(10.6, 15.6)))
    y = float(np.median(at(np.asarray(deck_.exterior.coords)))) + 0.25
    level = lambda q: np.full(len(q), y - 0.2)
    carpet(b, deck_.difference(pool), S.origin, 0.2, 8.0, height=level, rim=True, **PAVE)
    carpet(b, walk.difference(deck_).difference(oval(12.4, 17.4)), S.origin, 0.22, 8.0, height=at, rim=True, **PAVE)
    carpet(b, stone.difference(deck_), S.origin, 0.24, 6.0, height=at, rim=True, color=(118, 114, 106), mat=STONE, grain=1.4)
    carpet(b, oval(10.6, 15.6), S.origin, 0.2, 6.0, height=at, color=(86, 98, 50), mat=TURF)
    lid(b, pool, y - 0.12, color=(70, 150, 176), mat=POOL)
    edge(d, pool, lambda q, o: np.stack([q[:, 0], np.full(len(q), y - 0.5 + o), -q[:, 1]], 1), 0.0, 0.5, color=(150, 176, 180), mat=PAINT)
    lid(d, pool.buffer(0.35, join_style="mitre").difference(pool), y + 0.02, color=(176, 170, 156), mat=STONE)
    r = L([(3410.0, -10575.6), (3419.4, -10575.6), (3419.4, -10586.2), (3410.0, -10586.2)])
    T = S.frame(3410.0, -10586.2, 0.0)
    for p in ((0.3, 0.3), (9.1, 0.3), (0.3, 10.3), (9.1, 10.3), (4.7, 0.3), (4.7, 10.3)):
        b.box(up(T(*p), y + 1.4), (0.36, 2.8, 0.36), **WHITE)
    pitched(b, T, 0.0, 9.4, 0.0, 10.6, y + 2.8, y + 5.0, ends=0.5, eaves=0.6, roof=SHINGLE, trim=WHITE, gable=(BOARDS, BOARDS))
    S.face(T(1.2, 3.0), T(8.2, 3.0), y).blocks([(0, 7.0, 0, 1.1)], 0.0, -4.0, faces="flrt", **ROCK)
    for k in range(7):  # sunshades and loungers
        for e in (3396.6, 3410.4):
            p = L([(e, -10591.6 - 3.4 * k)])[0]
            if k % 2 == 0:
                turned(b, p, [(1.35, y + 2.2), (0.0, y + 2.8)], 8, soft=False, color=(206, 204, 196), mat=MATTE)
                turned(b, p, [(0.0, y + 2.76), (1.35, y + 2.18)], 8, soft=False, color=(120, 118, 112), mat=MATTE)
                d.beam(up(p, y), up(p, y + 2.75), 0.05, 0.05, up=(1, 0, 0), color=(190, 190, 186), mat=METAL)
            d.box(up((p[0], p[1] - 1.5), y + 0.3), (1.9, 0.08, 0.62), color=(196, 194, 188), mat=MATTE)
            d.box(up((p[0], p[1] - 1.5), y + 0.14), (1.7, 0.1, 0.5), color=(120, 118, 112), mat=PAINT)
    rail(d, L([(3420.0, -10574.2), (3420.0, -10622.4), (3400.0, -10622.4), (3392.6, -10617.0), (3390.4, -10610.0)]), y, 1.4, 0.13, 0.018, 2.4, 0.06, color=(30, 32, 34))
    for ring in ([(3387.4, -10645.8), (3409.4, -10645.8), (3409.4, -10663.4), (3387.4, -10663.4)],):
        line = L(ring[::-1])
        g = shapely.LineString(line).buffer(0.2, cap_style="flat", join_style="mitre")
        top = float(at(line).max()) + 1.1
        prism(b, g.exterior.coords[:-1], top - 3.0, top, **WHITE)
        carpet(b, shapely.Polygon(L(ring)).buffer(-0.2), S.origin, 0.2, 8.0, height=at, rim=True, color=(86, 98, 50), mat=TURF)
    # Floor of the arcade and the walk to the door.
    front = shapely.Polygon([F(u, v) for u, v in ((-11.4, -27.6), (11.4, -27.6), (11.4, -4.6), (-11.4, -4.6))]).union(shapely.Polygon([F(u, v) for u, v in ((-26.1, -5.0), (25.7, -5.0), (25.7, 0.2), (-26.1, 0.2))]))
    carpet(b, front, S.origin, 0.22, 8.0, height=at, rim=True, color=(128, 112, 96), mat=STONE, grain=2.0)
    for q in ((-9.0, -7.0), (9.0, -7.0)):
        urn(d, F(*q), Y + 0.1, 1.0, 10, (40, 60, 34), **WHITE)


def build(S):
    F = S.frame(3332.2, -10602.3, -90.0)
    S.on(Y)
    middle(S, F)
    ground_floor(S, F)
    arcade(S, F)
    north, south, ne, se = wings(S, F)
    rings = [F.rect(-46.4, -17.8, 42.8, 23.2), ne, se, F.rect(-11.2, -27.8, 11.2, -11.0), *halls(S)]
    S.place("guest-house-graceland", "The Guest House at Graceland", "Hotel with 450 rooms, opened in October 2016; its middle repeats the gable, stone and columns of the house down the road.", F.ring((-45.0, 1.8), (-22.0, 1.8), (-22.0, 0.0), (22.0, 0.0), (22.0, 1.8), (42.8, 1.8), (42.8, 21.2), (22.0, 21.2), (22.0, 23.1), (-22.0, 23.1), (-22.0, 21.0), (-30.0, 21.0), (-30.0, 27.4), (-40.0, 27.4), (-40.0, 23.8), (-45.0, 23.8)), Y, Y + 29.8, clear=False)
    for r in rings:
        S.clear(r)
    court(S, F)
