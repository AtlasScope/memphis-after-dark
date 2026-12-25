"""St Mary's Catholic Church, 155 Market Avenue: a brick Gothic church of 1870 with the friary across its west end.

Plan, eaves, ridges and the tower from the lidar; windows, buttresses, portal and belfry measured in the photographs of
the National Register nomination (January 1974), which show the north side and the east front. The spire was lost in the
1950s. The south side repeats the north one. The friary's north front was white in 1974; nobody has looked since.
"""
from brickwork import *

RED = (150, 104, 88)
LIME = (202, 194, 178)
PALE = (226, 220, 208)
SLATE = (110, 111, 116)
B = dict(color=RED, mat=BRICK)
W, E, S, N = -14.6, 20.4, 2.4, 21.2
MID, EAVE, RIDGE = 11.8, 11.7, 18.9


def nave(m, f):
    bay = (E - 2.6 - W) / 7
    at = [bay * (k + 0.5) for k in range(7)]
    for (a, c), north in (((E - 2.6, N), (W, N)), True), (((W, S), (E - 2.6, S)), False):
        n = axes(a, c)[2]
        holes = [lancet(s, 1.55, 2.9 if not (north and i == 5) else 6.9, 9.1, 4) for i, s in enumerate(at)]
        door = lancet(at[5], 1.7, 0.5, 4.5, 4)
        pierced(m, a, c, shapely.box(0, FOOT, n, EAVE), holes + ([door] if north else []), 0.38, **B)
        q, right = on_wall(a, c, 0, 0)
        for i, h in enumerate(holes):
            sheet(m, h, q, right, (0, 1, 0), -0.38, color=(96, 90, 84), mat=GLASS, light=0.0032, prog=WITH_LAMPS)
            stained(f, h, q, right, -0.33, 0.004, (0.52, 0.7), seed=40 + i + 10 * north)
            sheet(f, h.buffer(0.2, join_style="mitre").difference(h).intersection(shapely.box(0, 6.6, n, 11)), q, right, (0, 1, 0), 0.07, 0.0, **B)
            sheet(f, shapely.box(at[i] - 1.0, h.bounds[1] - 0.28, at[i] + 1.0, h.bounds[1]), q, right, (0, 1, 0), 0.1, 0.0, color=LIME)
        if north:
            portal(m, f, a, c, at[5], 1.7, 0.5, 4.5, 0.9)
        buttress(m, a, c, [bay * k for k in range(1, 7)], 0.62, [(6.6, 0.72), (9.9, 0.4)], FOOT, LIME, **B)
        wall(m, a, c, FOOT, 1.4, out=0.14, **B)
        rails(m, a, c, [1.4], 0.16, 0.2, color=LIME, ends=False)
        # A pale board under the eaves, and the broad gutter behind the parapet.
        rails(m, a, c, [10.3], 1.4, 0.12, ends=False, color=PALE, mat=PAINT)
        rails(m, a, c, [EAVE], 0.18, 0.3, back=0.1, ends=False, color=PALE, mat=PAINT)
    for v0, v1 in ((S, S + 1.85), (N - 1.85, N)):
        lid(m, rect(W, v0, E - 2.6, v1), EAVE + 0.1, color=PALE)
    R = dict(color=SLATE, mat=MATTE)
    up3 = lambda u, v, y: up((u, v), y)
    m.flat([up3(W, S + 1.7, EAVE), up3(E - 2.6, S + 1.7, EAVE), up3(E - 2.6, MID, RIDGE), up3(W, MID, RIDGE)], [(0, 1, 2, 3)], **R)
    m.flat([up3(W, N - 1.7, EAVE), up3(E - 2.6, N - 1.7, EAVE), up3(E - 2.6, MID, RIDGE), up3(W, MID, RIDGE)], [(3, 2, 1, 0)], **R)
    m.tube([up3(1.2, MID, RIDGE - 0.4), up3(1.2, MID, RIDGE + 0.7)], 0.42, 8, color=(120, 124, 128), mat=METAL)


def portal(m, f, a, c, s, w, y0, y1, out):
    """Door in a pointed surround of stone that stands before the wall."""
    q, right = on_wall(a, c, 0, 0)
    hole = lancet(s, w, y0, y1, 4)
    sheet(m, lancet(s, w + 1.2, FOOT, y1 + 1.0, 4).difference(hole), q, right, (0, 1, 0), out * 0.5, 0.0, color=LIME, mat=STONE)
    sheet(m, hole, q, right, (0, 1, 0), -0.38, color=(112, 70, 54), mat=WOOD)
    sheet(f, shapely.box(s - 0.03, y0, s + 0.03, y1 - 0.5).union(shapely.box(s - w / 2, 2.7, s + w / 2, 2.8)), q, right, (0, 1, 0), -0.32, None, color=(70, 44, 36), mat=PAINT)


def east_front(m, f):
    """The gabled front with the tower in its middle."""
    a, c = (E, S), (E, N)
    n = N - S
    q, right = on_wall(a, c, 0, 0)
    for flip, t0 in ((False, 8.1 - S), (True, N - 14.6)):  # the tower stands a little south of the middle
        slope = (15.4 - 11.9) / t0
        left = Polygon([(0, FOOT), (t0, FOOT), (t0, 15.4), (0, 11.9)])
        g = shapely.transform(left, lambda p: np.stack([n - p[:, 0], p[:, 1]], 1)) if flip else left
        s = n - 2.9 if flip else 2.9
        low, high = lancet(s, 2.2, 1.7, 5.1, 5), lancet(s, 1.15, 9.2, 11.8, 4)
        pierced(m, a, c, g, [low, high], 0.36, **B)
        for k, h in enumerate((low, high)):
            sheet(m, h, q, right, (0, 1, 0), -0.36, color=(76, 80, 84), mat=GLASS, light=0.003, prog=WITH_LAMPS)
            sheet(f, h.buffer(0.24, join_style="mitre").difference(h), q, right, (0, 1, 0), 0.07, 0.0, **B)
            sheet(f, h.difference(h.buffer(-0.09, join_style="mitre")).union(shapely.box(s - 0.04, h.bounds[1], s + 0.04, h.bounds[3] - 0.2)).intersection(h), q, right, (0, 1, 0), -0.28, -0.36, color=PALE, mat=PAINT)
            sheet(f, shapely.box(h.bounds[0] - 0.25, h.bounds[1] - 0.26, h.bounds[2] + 0.25, h.bounds[1]), q, right, (0, 1, 0), 0.12, 0.0, color=LIME)
        x0, x1 = (0.0, t0) if not flip else (n, n - t0)
        p, r = up((E - 0.1, S + x0), 12.05), up((E - 0.1, S + x1), 15.55)
        m.beam(p, r, 0.75, 0.22, caps=True, color=LIME, mat=MATTE)
        s = 0.5 if not flip else n - 0.5
        ribs(m, a, c, [s], FOOT, 12.4, 1.15, 0.5, back=0.6, **B)
        m.box(up((E, S + s), 12.7), (1.3, 0.6, 1.3), color=LIME, mat=MATTE)
        m.lathe([(0.62, 13.0), (0.0, 14.1)], center=up((E, S + s), 0), sides=4, smooth=False, color=LIME, mat=MATTE)
        buttress(m, a, c, [s], 1.15, [(6.0, 1.25)], FOOT, LIME, **B)
        # The bay behind the front, lower than the nave.
        v = S if not flip else N
        ends = ((E - 2.6, v), (E, v)) if not flip else ((E, v), (E - 2.6, v))
        wall(m, *ends, FOOT, 12.0, **B)
        w = lambda u, k: up((u, S + (k if not flip else n - k)), 11.88 + slope * k)
        quad = [w(E - 2.6, 0), w(E, 0), w(E, t0), w(E - 2.6, t0)]
        m.flat(quad if not flip else quad[::-1], [(0, 1, 2, 3)], color=SLATE, mat=MATTE)
        # The bay's roof is flatter than the nave's, so it shows an edge above the nave's foot.
        k = t0 if not flip else n - t0
        step = [up((E - 2.6, v), 11.4), w(E - 2.6, 0), w(E - 2.6, t0), up((E - 2.6, S + k), 11.4)]
        m.flat(step[::-1] if flip else step, [(0, 1, 2, 3)], color=RED, mat=MATTE)
    wall(m, a, c, FOOT, 1.3, out=0.12, **B)


def tower(m, f):
    u0, u1, v0, v1 = 16.2, 22.4, 8.1, 14.6
    ring = rect(u0, v0, u1, v1)
    w = v1 - v0
    top = 26.4
    for i in range(4):
        a, c = side(ring, i)
        n = axes(a, c)[2]
        q, right = on_wall(a, c, 0, 0)
        low = FOOT if i == 1 else 11.0
        belfry = lancet(n / 2, 1.75, 20.6, 24.4, 5)
        holes = [belfry]
        if i == 1:
            great, door = lancet(n / 2, 2.8, 10.7, 17.1, 6), lancet(n / 2, 2.9, 0.4, 8.4, 6)
            holes += [great, door]
        pierced(m, a, c, shapely.box(0, low, n, top), holes, 0.5, **B)
        sheet(m, belfry, q, right, (0, 1, 0), -0.5, color=(70, 68, 66), mat=MATTE, ao=0.6)
        for k in range(12):
            y = 20.75 + k * 0.26
            sheet(f, shapely.box(0, y, n, y + 0.12).intersection(belfry), q, right, (0, 1, 0), -0.18, None, color=(196, 188, 172), mat=PAINT)
        head = belfry.intersection(shapely.box(0, 22.9, n, 30))
        sheet(m, head.difference(shapely.union_all([lancet(n / 2 + d, 0.6, 22.5, 23.9, 4) for d in (-0.44, 0.44)])), q, right, (0, 1, 0), -0.1, -0.3, color=PALE, mat=PAINT)
        sheet(m, belfry.buffer(0.34, join_style="mitre").difference(belfry.buffer(0.08, join_style="mitre")).intersection(shapely.box(0, 23.0, n, 26)), q, right, (0, 1, 0), 0.16, 0.0, color=LIME)
        # Corbelled band under the belfry stage.
        arcade(f, a, c, 18.7, 19.9, step=0.72, rise=0.7, out=0.2, steps=3, **B)
        rails(m, a, c, [19.9], 0.3, 0.28, color=LIME)
        # Battlements between the corner piers.
        wall(m, a, c, top, 27.3, **B)
        inner = [np.asarray(p) - axes(a, c)[1] * 0.45 for p in (a, c)]
        wall(m, inner[1], inner[0], top, 27.3, **B)
        for s in (n / 2 - 1.35, n / 2, n / 2 + 1.35):
            blk_on(m, a, c, s, 0.72, 27.3, 28.1, 0.45, **B)
            blk_on(m, a, c, s, 0.86, 28.1, 28.26, 0.55, skip=(), color=LIME)
    # Where the tower stands out in front of the church its sides come down to the ground.
    wall(m, (E - 0.5, v0), (u1, v0), FOOT, 11.0, **B)
    wall(m, (u1, v1), (E - 0.5, v1), FOOT, 11.0, **B)
    lid(m, grow(ring, -0.4), 26.9, color=TAR)
    lid(m, Polygon(ring, [grow(ring, -0.46)]), 27.3, color=LIME)
    # Eight-sided piers at the corners, each with a stone cap.
    for u, v in ring:
        cu, cv = u + (0.25 if u < 19 else -0.25), v + (0.25 if v < 11 else -0.25)
        m.lathe([(0.78, FOOT if u > 19 else 12.0), (0.78, 28.6)], center=(cu, 0, -cv), sides=8, smooth=False, **B)
        m.lathe([(0.78, 28.6), (0.92, 28.6), (0.92, 28.95), (0.42, 29.3), (0.42, 29.7), (0.0, 30.1)], center=(cu, 0, -cv), sides=8, smooth=False, color=LIME)
    # East face: buttresses with stone caps, the traceried window and the deep portal.
    a, c = side(ring, 1)
    q, right = on_wall(a, c, 0, 0)
    buttress(m, a, c, [0.55, w - 0.55], 1.1, [(7.2, 1.35), (13.9, 0.7)], FOOT, LIME, **B)
    great, door = lancet(w / 2, 2.8, 10.7, 17.1, 6), lancet(w / 2, 2.9, 0.4, 8.4, 6)
    sheet(m, great, q, right, (0, 1, 0), -0.5, color=(76, 80, 84), mat=GLASS, light=0.0035, prog=WITH_LAMPS)
    bars = [shapely.box(w / 2 - 0.47 - 0.05, 10.7, w / 2 - 0.47 + 0.05, 15.2), shapely.box(w / 2 + 0.47 - 0.05, 10.7, w / 2 + 0.47 + 0.05, 15.2)]
    bars += [lancet(w / 2 + d, 0.93, 13.6, 15.4, 4).exterior.buffer(0.05) for d in (-0.93, 0, 0.93)]
    bars += [shapely.Point(w / 2 + d, y).buffer(r, 5).exterior.buffer(0.05) for d, y, r in ((0, 16.25, 0.36), (-0.48, 15.7, 0.26), (0.48, 15.7, 0.26))]
    bars += [great.difference(great.buffer(-0.12, join_style="mitre"))]
    sheet(f, shapely.union_all(bars).intersection(great), q, right, (0, 1, 0), -0.36, -0.5, color=PALE, mat=PAINT)
    for h, d in ((great, 0.3), (door, 0.45)):
        ring_ = h.buffer(d, join_style="mitre").difference(h.buffer(0.06, join_style="mitre")).intersection(shapely.box(0, (h.bounds[1] + h.bounds[3]) / 2, w, 30))
        sheet(m, ring_, q, right, (0, 1, 0), 0.2, 0.0, color=LIME)
    rails(m, a, c, [10.2], 0.42, 0.3, color=LIME)
    # The portal: brick orders stepping back, a niche with a figure over the doors.
    inner = lancet(w / 2, 2.1, 0.4, 7.4, 6)
    sheet(m, door.difference(inner), q, right, (0, 1, 0), -0.32, -0.7, color=(136, 88, 72), mat=BRICK)
    niche = lancet(w / 2, 0.8, 4.9, 6.5, 4)
    sheet(m, inner.difference(niche), q, right, (0, 1, 0), -0.7, -1.0, color=(172, 150, 124), mat=MATTE)
    sheet(m, niche, q, right, (0, 1, 0), -1.0, color=(110, 92, 80), mat=MATTE, ao=0.6)
    leaf = shapely.union_all([shapely.box(w / 2 - 0.98, 0.4, w / 2 - 0.04, 3.1), shapely.box(w / 2 + 0.04, 0.4, w / 2 + 0.98, 3.1)])
    sheet(m, leaf, q, right, (0, 1, 0), -0.64, -0.72, color=(118, 78, 62), mat=WOOD)
    hinges = shapely.union_all([shapely.box(w / 2 + s * 0.98 - (0 if s < 0 else 0.62), y, w / 2 + s * 0.98 + (0.62 if s < 0 else 0), y + 0.07) for s in (-1, 1) for y in (0.75, 1.55, 2.6)])
    sheet(f, hinges, q, right, (0, 1, 0), -0.61, None, color=(38, 36, 36), mat=PAINT)
    import figures

    p, r = on_wall(a, c, w / 2, 4.95, -0.8)
    figures.place(f, "virtue-a", (p[0], -p[2], 4.95), (1, 0), 0.72, 1100, color=(214, 206, 190), mat=MATTE)
    for k in range(2):  # two steps and iron rails
        blk(m, u1, u1 + 1.5 - k * 0.4, v0 + 1.3, v1 - 1.3, FOOT, 0.2 + k * 0.2, skip="wb", color=(176, 170, 160), mat=CONCRETE)


def blk_on(b, a, c, s, w, y0, y1, d, skip=("-y",), **kw):
    """A block on top of a wall, its outer face with the wall's."""
    t, o, _ = axes(a, c)
    p = np.asarray(a, float) + t * s - o * d / 2
    return b.box(up(p, (y0 + y1) / 2), (w, y1 - y0, d), yaw=-float(np.arctan2(-t[1], t[0])), skip=skip, **kw)


def friary(m, f):
    """The wing across the west end: hipped slate roofs over two and three storeys of brick."""
    W0, W1, S0, N0 = -22.4, -9.8, -17.0, 22.3
    cell = m.glazing(3.3, 3.7, 1.05, 2.1, lift=0.1, recess=0.16, mull=(0, 1.05), bar=0.05, frame=(222, 218, 208), use=FLATS, arch=0.0, blinds=0.6, seed=0.12)
    eave, ridge, um = 9.6, 14.2, -16.1
    for a, c, n in (((W0, N0), (W0, S0), 12), ((W1, S0), (W1, S), 6)):
        wall(m, a, c, FOOT, 1.0, **B)
        wall(m, a, c, 1.0, 8.4, part=cell, cols=n, rows=2, **B)
        wall(m, a, c, 8.4, eave, **B)
        rails(f, a, c, [eave - 0.35], 0.35, 0.28, color=PALE, mat=PAINT)
    U = lambda u, v, y: up((u, v), y)
    R = dict(color=SLATE, mat=MATTE)
    o = 0.45
    # The high roof over the choir stands between v0 and v1; the lower one runs into it from the south.
    top, half = 20.2, 8.6
    v0, v1 = MID - half, MID + half
    base = eave + 0.9
    slope(m, [(W0 - o, v0, eave - 0.1), (W0 - o, S0 - 0.3, eave - 0.1), (um, S0 - 0.3, ridge), (um, v0, ridge)], **R)
    foot = eave - 0.1 + (ridge - eave + 0.1) * o / (um - W0 + o)
    m.flat([U(W0, v0, foot), U(um, v0, ridge), U(um, v0 + 3.4, ridge), U(W0, v0 + 3.4, foot)], [(0, 1, 2, 3)], **R)
    slope(m, [(W1 + o, S0 - 0.3, eave - 0.1), (W1 + o, S, eave - 0.1), (um, S, ridge), (um, S0 - 0.3, ridge)], **R)
    at = lambda u: eave - 0.1 + (ridge - eave + 0.1) * (W1 + o - u) / (W1 + o - um)
    m.flat([U(um, S, ridge), U(W, S, at(W)), U(W, v0 + 3.4, at(W)), U(um, v0 + 3.4, ridge)], [(0, 1, 2, 3)], **R)
    # Where the lower roof stands above the nave's.
    wall(m, (W, S), (W, v0 + 3.4), 9.4, at(W), color=RED, mat=MATTE)
    m.flat([U(-12.55, S, EAVE), U(W, S, EAVE), U(W, S, at(W) - 0.05)], [(0, 1, 2)], color=RED, mat=MATTE)
    # South end: gable, then a lower lean-to.
    gable = Polygon([(0, FOOT), (W1 - W0, FOOT), (W1 - W0, eave), (um - W0, ridge), (0, eave)])
    pierced(m, (W0, S0), (W1, S0), gable, [], **B)
    low = rect(W0, -24.6, W1, S0)
    for i in (0, 1, 3):
        a, c = side(low, i)
        wall(m, a, c, FOOT, 1.0, **B)
        wall(m, a, c, 1.0, 4.4, part=cell, cols=4 if i == 0 else 2, rows=1, **B)
    slope(m, [(W0 - o, -24.9, 4.2), (W1 + o, -24.9, 4.2), (W1 + o, S0, 9.2), (W0 - o, S0, 9.2)], **R)
    for u, i in ((W0, 1), (W1, 0)):
        tri = [U(u, -24.6, 4.4), U(u, S0, 4.4), U(u, S0, 9.1)]
        m.flat(tri if u == W1 else tri[::-1], [(0, 1, 2)], **B)
    # The high roof over the choir, hipped to the west, and what closes the walls under it.
    wall(m, (W0, v1), (W0, v0), eave, base, **B)
    wall(m, (W, v1), (W0, v1), 9.4, base, **B)
    wall(m, (W, N), (W, N0), FOOT, 9.45, color=PALE, mat=PAINT)
    wall(m, (W, N), (W, N - 4.0), 9.0, EAVE + 0.1, **B)
    lid(m, rect(W0, v1, W, N0), 9.42, color=(150, 148, 144))
    m.flat([U(W0, v0, base), U(W, v0, base), U(W, MID, top), U(-17.2, MID, top)], [(0, 1, 2, 3)], **R)
    m.flat([U(W0, v1, base), U(W, v1, base), U(W, MID, top), U(-17.2, MID, top)], [(3, 2, 1, 0)], **R)
    m.flat([U(W0, v1, base), U(W0, v0, base), U(-17.2, MID, top)], [(0, 1, 2)], **R)
    m.flat([U(W, v0, base), U(W, v1, base), U(W, MID, top)], [(0, 1, 2)], **B)
    # North front: a tall gable with carved edges over three pointed windows, and a dormer beside it.
    a, c = (W, N0), (W0, N0)
    n = W - W0
    kw = dict(color=PALE, mat=PAINT)
    front = Polygon([(0, FOOT), (n, FOOT), (n, 9.4), (n - 0.6, 9.4), (n - 3.3, 14.2), (n - 6.0, 9.4), (0, 9.4)])
    mid = n - 3.3
    wins = [lancet(mid + d, 0.95, 5.3, 8.6, 4) for d in (-1.6, 1.6)] + [lancet(1.0, 0.9, 5.3, 8.0, 4)]
    niche = lancet(mid, 0.9, 5.6, 9.4, 4)
    door = arch_shape(mid, 2.0, 0.3, 3.6, steps=8)
    low_w = [arch_shape(1.0, 1.0, 1.2, 3.4, steps=6)]
    pierced(m, a, c, front, [*wins, niche, door, *low_w], 0.3, **kw)
    q, right = on_wall(a, c, 0, 0)
    for h in (*wins, *low_w):
        sheet(m, h, q, right, (0, 1, 0), -0.3, color=(60, 62, 66), mat=GLASS, light=0.003, prog=WITH_LAMPS)
        sheet(f, h.difference(h.buffer(-0.08, join_style="mitre")), q, right, (0, 1, 0), -0.22, -0.3, color=(236, 232, 222), mat=PAINT)
    sheet(m, niche, q, right, (0, 1, 0), -0.3, color=(190, 184, 174))
    sheet(m, door, q, right, (0, 1, 0), -0.3, color=(96, 70, 58), mat=WOOD)
    for s0, y0, s1, y1 in ((n - 6.0, 9.4, mid, 14.2), (mid, 14.2, n - 0.6, 9.4)):
        t = lambda s, y: up((W - s, N0 + 0.1), y)
        m.beam(t(s0, y0 + 0.1), t(s1, y1 + 0.1), 0.5, 0.22, caps=True, **kw)
        for k in range(1, 6):
            p = t(s0 + (s1 - s0) * k / 6, y0 + (y1 - y0) * k / 6 + 0.35)
            f.box(p, (0.24, 0.3, 0.24), **kw)
    slope(m, [(W - n + 0.6, N0, 9.4), (W - n + 0.6, MID, 9.4), (W - mid, MID, 14.2), (W - mid, N0, 14.2)], **R)
    slope(m, [(W - n + 6.0, MID, 9.4), (W - n + 6.0, N0, 9.4), (W - mid, N0, 14.2), (W - mid, MID, 14.2)], **R)
    # Low house between friary and garden.
    shed = rect(-4.4, -9.0, 8.0, S)
    high = lambda v: 7.6 + (v + 9.2) * 2.6 / (S + 9.2)
    for i in (0, 1, 3):
        a, c = side(shed, i)
        m.flat([U(*a, FOOT), U(*c, FOOT), U(*c, high(c[1]) - 0.05), U(*a, high(a[1]) - 0.05)], [(0, 1, 2, 3)], **B)
    slope(m, [(-4.6, -9.2, 7.6), (8.2, -9.2, 7.6), (8.2, S, 10.2), (-4.6, S, 10.2)], **R)


def build(m, f):
    nave(m, f)
    east_front(m, f)
    tower(m, f)
    friary(m, f)
    body = [(-22.4, -24.6), (-9.8, -24.6), (-9.8, 2.4), (20.4, 2.4), (20.4, 8.1), (22.4, 8.1), (22.4, 14.6), (20.4, 14.6), (20.4, 21.2), (-14.6, 21.2), (-14.6, 22.3), (-22.4, 22.3)]
    return dict(places={"stmary": (body, 29.0)}, extra=[rect(-4.4, -9, 8, 2.4)])
