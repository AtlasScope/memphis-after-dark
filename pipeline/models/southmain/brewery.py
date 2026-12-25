"""The Tennessee Brewery of 1890 and what stands round it on the bluff.

Masses and steps are from the 2017 lidar, the street front from two photographs taken after the conversion (heights and
widths solved from the arches, whose size the passage and the people in it give).
"""
from mesh_format import CORRUGATED
from southmain.kit import *  # noqa: F403
from southmain.site import landmark

RED, DARKRED, GRANITE = brick(156, 84, 62), brick(122, 70, 56), stone(132, 135, 140)
SAND, SASH, RUST = stone(192, 172, 144), (226, 222, 208), paint(92, 52, 36)
GREEN = paint(62, 88, 78)


def frames(f, holes, out, wide=0.09):
    """White sash frames right behind the brick. The wide ones have a transom, three lights above it and two or three below."""
    for c, w, a, b, r in holes:
        q = arch_shape(c, w, a, b, r, 8) if r else box(c - w / 2, a, c + w / 2, b)
        spring = b - (r or 0)
        if w > 1.5:
            round_, y = r > 1, a + (b - a) * (0.5 if r > 1 else 0.667)
            bars = [box(c - w / 2, y - 0.07, c + w / 2, y + 0.07)]
            bars += [box(c + d * w / 4 - 0.06, a if round_ else y, c + d * w / 4 + 0.06, b) for d in (-1, 1)]
            bars += [] if round_ else [box(c - 0.065, a, c + 0.065, y)]
            cols, rows = 4, 4 if round_ else 6
        else:
            bars = [box(c - 0.05, a, c + 0.05, b), box(c - w / 2, spring - 0.06, c + w / 2, spring + 0.05)]
            if not r:
                bars = [box(c - w / 2, (a + b) / 2 - 0.04, c + w / 2, (a + b) / 2 + 0.04)]
            cols, rows = max(1, int(round(w / 0.45))), 2 * max(1, int(round((b - a) / 1.2)))
        f.sheet(shapely.union_all([q.difference(q.buffer(-wide)), *bars]).intersection(q), out, out - 0.06, fine=True, color=SASH, mat=PAINT)
        glass(f, c - w / 2, c + w / 2, a, b, out - 0.05, cols, rows, SASH, NIGHT, bar=0.026, use=FLATS, blinds=0.2)


def corbels(f, s0, s1, h, wall, step=0.62, tall=0.7, out=0.0):
    """Corbel table: a course on small round-ended brackets."""
    S = np.arange(s0 + step / 2, s1 - 0.05, step)
    f.studs(S, step * 0.45, h - tall, h, out + 0.2, out, faces="flrb", **wall)
    f.studs(S, step * 0.3, h - tall - 0.25, h - tall, out + 0.11, out, faces="flrb", **wall)
    f.blocks([(s0, s1, h, h + 0.24)], out + 0.26, out - 0.3, faces="flrtb", **wall)


def pillows(f, corners, out, look, seed=1, inset=0.16, lift=(0.03, 0.085)):
    """Rock-faced stones: every four-cornered block bulges out of its joints a few centimetres, each in its own way and tone. corners: (n, 4, 2) in (s, h)."""
    rng = np.random.default_rng(seed)
    q = np.asarray(corners, float).reshape(-1, 4, 2)
    n = len(q)
    k = rng.uniform(0.6, 1.4, (n, 4, 1)) * inset
    r = q + (q.mean(1)[:, None] - q) * k
    z = rng.uniform(*lift, (n, 4)) * rng.uniform(0.7, 1.2, (n, 1))
    a, b = f.at(q[..., 0], q[..., 1], np.full((n, 4), out)), f.at(r[..., 0], r[..., 1], out + z)
    c = np.asarray(look["color"], float) * rng.uniform(0.86, 1.13, (n, 1))
    j = [1, 2, 3, 0]
    edge = np.stack([a, a[:, j], b[:, j], b], 2).reshape(-1, 4, 3)
    quads(f.d, np.concatenate([edge, b]), color=np.repeat(np.concatenate([np.repeat(c, 4, 0) * 0.93, c]), 4, 0), mat=look["mat"])


def ashlar(f, field, out, look, course=0.42, seed=1):
    """Courses of rough blocks wherever they fit whole into a field of the wall."""
    rng = np.random.default_rng(seed)
    s0, h0, s1, h1 = field.bounds
    room = field.buffer(0.012)
    shapely.prepare(room)
    got = []
    for y in h1 - course * np.arange(1, int((h1 - max(h0, -1.7)) / course + 1.001)):
        s = s0 - rng.uniform(0.0, 0.8)
        while s < s1 - 0.15:
            w = rng.uniform(0.62, 1.2)
            a, b = max(s, s0) + 0.012, min(s + w, s1) - 0.012
            for a, b in ((a, b), (a, (a + b) / 2), ((a + b) / 2, b)):  # half a stone beside an arch
                if b - a > 0.22 and shapely.contains_properly(room, box(a, y + 0.012, b, y + course - 0.012)):
                    got.append([(a, y + 0.012), (b, y + 0.012), (b, y + course - 0.012), (a, y + course - 0.012)])
                    if b - a > 0.45 * w:
                        break
            s += w
    if got:
        pillows(f, got, out, look, seed)


def voussoirs(f, c, spring, r0, r1, n, out, look, seed=1):
    """The rough stones of a round arch."""
    a = np.pi * np.arange(n + 1) / n
    e = 0.012
    P = lambda r, x: np.stack([c + np.cos(x) * r, spring + np.sin(x) * r], -1)
    pillows(f, np.stack([P(r0 + e, a[:-1] + e / r0), P(r1 - e, a[:-1] + e / r1), P(r1 - e, a[1:] - e / r1), P(r0 + e, a[1:] - e / r0)], 1), out, look, seed)


def giant(f, c, foot, spring, r, h1, s0, s1, doors):
    """Half-round window or carriage door four and a half metres wide in rough granite voussoirs."""
    q = arch_shape(c, 2 * r, foot, spring + r, r, 14)
    ring = arch_shape(c, 2 * r + 1.9, -2.5, spring + r + 0.95, r + 0.95, 14)
    outer = box(s0, -2.5, s1, spring).union(ring)
    f.sheet(outer.difference(q), 0.12, -0.02, **GRANITE)
    voussoirs(f, c, spring, r, r + 0.95, 15, 0.12, GRANITE, int(c * 10))
    ashlar(f, box(s0, -2.5, s1, spring).difference(q), 0.12, GRANITE, seed=int(c * 10))
    p_ = shapely.Point(c, spring).buffer(r, 24)
    bars = [box(c - r, spring - 0.09, c + r, spring + 0.09), box(c - r, foot, c + r, foot + (0.95 if doors else 0.14))]
    # Four lights below the spring, five wedges round a half-round fan above it.
    bars += [box(c + x - e, foot, c + x + e, spring) for x, e in ((-r * 0.45, 0.09), (0.0, 0.055), (r * 0.45, 0.09))]
    bars += [spoke(c, spring, r * 0.45, r, np.pi * k / 5).buffer(0.075) for k in range(1, 5)]
    half = box(c - r, spring, c + r, spring + r)
    bars += [box(c - r, foot, c - r + 0.13, spring), box(c + r - 0.13, foot, c + r, spring), p_.difference(p_.buffer(-0.13)).intersection(half), shapely.Point(c, spring).buffer(r * 0.49, 14).difference(shapely.Point(c, spring).buffer(r * 0.41, 14)).intersection(half)]
    f.sheet(shapely.union_all(bars).intersection(q), -0.3, -0.38, fine=True, color=SASH, mat=PAINT)
    thin = [spoke(c, spring, 0.1, r * 0.43, np.pi * k / 5).buffer(0.02) for k in range(1, 5)]
    thin += [spoke(c, spring, r * 0.5, r, np.pi * (k + 0.5) / 5).buffer(0.02) for k in range(5)] + [shapely.Point(c, spring).buffer(r * 0.74, 14).difference(shapely.Point(c, spring).buffer(r * 0.74 - 0.04, 14))]
    f.sheet(shapely.union_all(thin).intersection(q).intersection(half), -0.32, fine=True, color=SASH, mat=PAINT)
    if doors:  # sunken fields of the panels under the panes
        f.blocks([(c + a + 0.12, c + b - 0.12, foot + 0.14, foot + 0.78) for a, b in ((-r, -r * 0.45), (-r * 0.45, 0), (0, r * 0.45), (r * 0.45, r))], -0.292, -0.3, faces="f", fine=True, **tone(dict(color=SASH, mat=PAINT), 0.88))
    glass(f, c - r, c + r, foot + (0.95 if doors else 0.1), spring, -0.4, 8, 2, SASH, NIGHT, bar=0.03, use=SHOP, level=0.015, blinds=0.0)
    glass(f, c - r, c + r, spring, spring + r, -0.4, 1, 1, SASH, NIGHT, bar=0.0, use=SHOP, level=0.015, blinds=0.0)
    return q


def spoke(c, y, r0, r1, a):
    """A spoke of a fan light."""
    return shapely.LineString([(c + np.cos(a) * r0, y + np.sin(a) * r0), (c + np.cos(a) * r1, y + np.sin(a) * r1)])


def star(f, s, h, out=0.06, r=0.42):
    """Cast-iron anchor plate in the shape of a clover."""
    g = shapely.union_all([shapely.Point(s + np.cos(a) * r * 0.55, h + np.sin(a) * r * 0.55).buffer(r * 0.34, 4) for a in np.arange(4) * np.pi / 2 + np.pi / 2] + [shapely.Point(s, h).buffer(r * 0.24, 4), box(s - 0.04, h - r * 1.2, s + 0.04, h)])
    f.sheet(g, out, 0.0, fine=True, **paint(36, 32, 30))


def brewhouse(f, L, pairs, ground):
    """Two storeys of tall windows under giant brick arches, a gallery of small ones, corbels and a raised middle."""
    w = 2.2
    centers = [c for q in pairs for c in q]
    giants = [((a + b) / 2, i) for i, (a, b) in enumerate(pairs)]
    if ground:
        lows = [arch_shape(c, 4.6, 0.6 if i == 0 else -1.0, 4.5, 2.3, 14) for c, i in giants]
        f.cut([g.buffer(0.3) for g in lows], -2.5, 6.0, 0.02, 0, L, 0.0, **RED)
        edges = [0.0, *[(a[1] + b[0]) / 2 for a, b in zip(pairs, pairs[1:])], L]
        for (c, i), s0, s1 in zip(giants, edges, edges[1:]):
            giant(f, c, 0.6 if i == 0 else -0.95, 2.2, 2.3, 6.0, s0, s1, i > 0)
            star(f, s1 - 0.4 if i == 0 else s1 - 1.0, 5.0)
    f.run([(0.0, 0.0), (0.16, 0.06), (0.2, 0.3), (0.34, 0.42), (0.34, 0.56), (0.0, 0.66)], 5.95, **SAND)
    # Giant arches: the wall in front, the windows in a second plane a hand's breadth deep.
    recess = [arch_shape(c, 2.95, 6.75, 15.45, 1.475, 10) for c in centers]
    f.cut(recess, 6.6, 16.2, 0.24, 0, L, 0.0, **RED)
    g = f.sub(0, L, -0.24)
    low = [(c, w, 6.95, 10.7, 0.5) for c in centers]
    high = [(c, w, 12.1, 15.0, 1.1) for c in centers]
    for c in centers:
        g.cut([arch_shape(c, w, 6.95, 10.7, 0.5, 8), arch_shape(c, w, 12.1, 15.0, 1.1, 10)], 6.6, 15.5, 0.22, c - 1.48, c + 1.48, 0.0, **RED)
        g.blocks([(c - 1.48, c + 1.48, 11.15, 11.45), (c - w / 2 - 0.1, c + w / 2 + 0.1, 11.95, 12.1), (c - 1.48, c + 1.48, 6.75, 6.95)], 0.09, faces="ftb", **SAND)
        q = arch_shape(c, 2.95, 6.75, 15.45, 1.475, 10)
        f.hood(q, 0.32, 0.07, above=14.0, **RED)
        f.hood(q.buffer(0.32), 0.14, 0.12, above=14.0, fine=True, **RED)
    frames(g, low + high, -0.2)
    for c in centers:
        o = shapely.Point(c, 14.15).buffer(0.62, 12)
        g.sheet(o.difference(o.buffer(-0.07)), -0.17, -0.2, fine=True, color=SASH, mat=PAINT)


def gallery(f, L, left, middle, right, mid):
    """Small windows below the parapet; the three in the middle carry terracotta fans under a triple arch."""
    rows = [(c, 0.95, 16.75, 19.1, 0) for c in (*left, *right)] + [(c, 0.95, 16.25, 18.2, 0) for c in middle]
    fans = [(c, 1.05, 18.45, 19.6, 0.52) for c in middle]
    f.cut([box(c - w / 2, a, c + w / 2, b) for c, w, a, b, _ in rows] + [arch_shape(c, w, a, b, r, 8) for c, w, a, b, r in fans], 16.2, 20.6, 0.22, 0, L, 0.0, **RED)
    frames(f, rows, -0.18)
    for c, w, a, b, r in fans:
        q = arch_shape(c, w, a, b, r, 8)
        f.sheet(q, -0.16, **paint(150, 62, 44))
        f.sheet(shapely.union_all([spoke(c, a + 0.4, 0.1, 0.5, x).buffer(0.05) for x in np.linspace(0.3, np.pi - 0.3, 6)]).intersection(q), -0.1, -0.16, fine=True, **paint(166, 78, 56))
        f.hood(q, 0.2, 0.1, above=b - r, **SAND)
    f.blocks([(0, L, 16.05, 16.25)], 0.1, faces="flrtb", **SAND)
    f.blocks([(c - 0.62, c + 0.62, 18.2, 18.42) for c in middle], 0.08, faces="flrtb", **SAND)
    for q in (left, right):
        f.blocks([(q[0] - 1.0, q[-1] + 1.0, 19.1, 19.35)], 0.07, faces="flrtb", **SAND)
    a, b = mid
    f.wall(a, b, 20.6, 23.4, 0.0, **RED)
    corbels(f, 0.0, a, 20.9, RED)
    corbels(f, b, L, 20.9, RED)
    corbels(f, a, b, 23.0, RED, 0.72, 1.0)
    f.blocks([(0, a, 20.6, 21.7), (b, L, 20.6, 21.7)], 0.02, -0.35, faces="flrt", **RED)
    f.blocks([(a - 0.15, a + 0.55, 15.9, 24.3), (b - 0.55, b + 0.15, 15.9, 24.3)], 0.16, -0.3, faces="flrtb", **RED)
    f.blocks([(a, b, 23.2, 23.9)], 0.05, -0.35, faces="flrt", **RED)
    f.blocks([(0, a, 21.7, 21.85), (b, L, 21.7, 21.85), (a - 0.2, a + 0.6, 24.3, 24.45), (b - 0.6, b + 0.2, 24.3, 24.45), (a + 0.6, b - 0.6, 23.9, 24.05)], 0.22, -0.4, faces="flrtb", **SAND)


def lane(f):
    """Foot of the south side: a low course of granite, three deep brick arches in two steps with a door or a small round-headed window."""
    L, centers = f.L, (4.2, 8.3, 12.4)
    big = [arch_shape(c, 3.0, -2.5, 4.75, 1.5, 12) for c in centers]
    f.cut(big, -2.5, 6.0, 0.24, 0, L, 0.0, **RED)
    base = box(0, -2.5, L, 0.35).difference(shapely.union_all(big))
    f.sheet(base, 0.1, 0.0, **GRANITE)
    ashlar(f, base, 0.1, GRANITE, seed=7)
    g, h = f.sub(0, L, -0.24), f.sub(0, L, -0.48)
    for c, kind in zip(centers, "dDw"):
        f.hood(arch_shape(c, 3.0, -2.5, 4.75, 1.5, 12), 0.26, 0.1, above=3.25, **RED)
        f.hood(arch_shape(c, 3.52, -2.5, 5.01, 1.76, 12), 0.1, 0.16, above=3.25, fine=True, **RED)
        f.blocks([(c + d * 1.76 - 0.3, c + d * 1.76 + 0.3, 3.05, 3.25) for d in (-1, 1)], 0.16, faces="flrtb", **tone(RED, 0.85))
        g.cut([arch_shape(c, 2.1, -2.5, 4.3, 1.05, 10)], -2.5, 4.8, 0.24, c - 1.52, c + 1.52, 0.0, **RED)
        if kind == "w":
            q = (c, 1.25, 2.3, 4.0, 0.62)
            h.cut([arch_shape(*q, 8)], -2.5, 4.35, 0.2, c - 1.07, c + 1.07, 0.0, **RED)
            frames(h, [q], -0.15)
            h.blocks([(c - 0.8, c + 0.8, 2.14, 2.3)], 0.12, faces="flrtb", **SAND)
        else:
            y = f.low(c) + 0.05
            q = (c, 2.1, 2.55, 4.3, 1.05)
            frames(h, [q], -0.05)
            h.blocks([(c - 1.05, c + 1.05, 2.4, 2.58)], 0.05, -0.05, faces="ftb", color=SASH, mat=PAINT)
            h.wall(c - 1.05, c + 1.05, y - 1.5, y + 0.05, 0.0, **SAND)
            door(h, c - 1.05, c + 1.05, y + 0.05, 2.4, -0.05, leaves=2, solid=paint(62, 58, 52) if kind == "d" else None, frame=SASH, use=FLATS)


@landmark("tennessee_brewery", "bluffs")
def tennessee_brewery(p):
    """u from the river to Tennessee Street, v north. Four parts in the street: brewhouse, tower, link, north range."""
    f = p.face((23.4, -25.8), (23.4, 23.6))
    a, t, k = 16.3, 25.2, 32.9
    A = f.sub(0, a)
    brewhouse(A, a, [(3.3, 6.75), (11.0, 14.1)], True)
    gallery(A, a, (2.45, 4.0), (7.45, 8.9, 10.35), (12.9, 14.3), (6.3, 11.6))
    south = p.face((8.2, -25.8), (23.4, -25.8))
    lane(south)
    brewhouse(south, south.L, [(2.2, 5.2), (9.6, 12.7)], False)
    gallery(south, south.L, (1.7, 3.2), (6.2, 7.6, 9.0), (11.8, 13.3), (5.0, 10.2))
    for s, x in ((a - 0.12, f), (0.25, A)):
        x.d.tube([x.at(s, -0.9, 0.36), x.at(s, 20.6, 0.36)], 0.075, sides=6, caps=False, **GREEN)
    roofs(p)
    tower(p, f, a, t)
    link(p, f, t, k)
    north(p, f, k, f.L)
    # The parts of the front stand in different planes: the narrow returns between them.
    for s, near_, far_ in ((a, 0.0, 0.2), (t, 0.2, -0.45), (k, -0.45, 0.0)):
        g = p.face(f.plan(s, near_), f.plan(s, far_))
        g.wall(0, g.L, -2.5, 22.5 if s == t else 20.8, 0.0, **RED)
    behind(p)
    p.place([(-23.4, -25.8), (23.4, -25.8), (23.4, 23.6), (-23.4, 23.6)], 33.8, basis="measured")


def roofs(p):
    """Flat roofs of the brewhouse with the glazed monitor in the middle."""
    white = dict(color=(206, 206, 200), mat=MATTE)
    lid(p.b, rect(8.2, -25.6, 23.2, -9.5), 20.7, **white)
    house(p.b, rect(8.4, -19.4, 23.1, -12.4), 20.7, 23.2, RED, (150, 160, 156), 0.05)
    lid(p.b, rect(9.6, -18.4, 22.6, -13.2), 23.35, color=(60, 104, 100), mat=GLASS, light=0.0016, prog=WITH_POWER)
    for u in np.arange(10.6, 22.6, 1.3):
        p.d.box(up((u, -15.8), 23.4), (0.08, 0.1, 5.2), skip=("-y",), **paint(188, 192, 188))
    for v in (-22.4, -12.3):
        p.b.box(up((15.8, v), 22.8), (15.0, 4.2, 0.4), skip=("-y",), **RED)
        p.b.box(up((15.8, v), 24.95), (15.2, 0.12, 0.55), **SAND)
    w = p.face((8.2, -9.5), (8.2, -25.8))
    w.wall(0, w.L, 10.0, 21.8, 0.0, **DARKRED)
    for v in (-24.0, -21.0, -10.8):
        for u in (11.0, 14.0, 18.0):
            unit(p, u, v, 1.0, 0.9, 20.7, 21.7)


def tower(p, f, a, t):
    """Main tower over the carriage passage, 31.5 metres, with corner turrets on corbels."""
    F = f.sub(a, t, 0.2)
    L = F.L
    m = L / 2
    x = (-1.95, 0.0, 1.95)
    way = arch_shape(m, 4.2, -2.5, 4.4, 2.1, 14)
    F.cut([way], -2.5, 7.0, 0.05, 0, L, 0.0, **RED)
    # Granite portal with its keystone, the cream cornice that steps up over it, the stone with the date.
    ring = arch_shape(m, 6.0, -2.5, 5.3, 3.0, 14)
    portal = box(m - 3.6, -2.5, m + 3.6, 5.5)
    F.sheet(portal.difference(way), 0.35, 0.0, **GRANITE)
    voussoirs(F, m, 2.3, 2.1, 3.0, 13, 0.35, GRANITE, 5)
    ashlar(F, portal.difference(ring.intersection(box(0, 2.3, L, 6))).difference(way), 0.35, GRANITE, seed=6)
    F.blocks([(m - 3.62, m - 2.08, 2.18, 2.34), (m + 2.08, m + 3.62, 2.18, 2.34)], 0.5, 0.0, faces="flrtb", **tone(GRANITE, 0.95))
    F.blocks([(m - 0.28, m + 0.28, 4.35, 5.5)], 0.46, 0.0, faces="flrtb", **tone(GRANITE, 1.12))
    F.run([(0.36, 0.0), (0.46, 0.06), (0.5, 0.3), (0.66, 0.4), (0.66, 0.56), (0.0, 0.66)], 5.5, m - 3.7, m + 3.7, **SAND)
    F.blocks([(m - 3.7, m - 2.9, 4.6, 5.5), (m + 2.9, m + 3.7, 4.6, 5.5)], 0.42, 0.0, faces="flrb", **SAND)
    scroll = poly([(m - 2.75, 6.1), (m + 2.75, 6.1), (m + 2.45, 6.45), (m + 2.05, 6.6), (m + 1.85, 7.0), (m + 1.85, 7.65), (m - 1.85, 7.65), (m - 1.85, 7.0), (m - 2.05, 6.6), (m - 2.45, 6.45)])
    F.sheet(scroll, 0.42, 0.0, **SAND)
    F.blocks([(m - 1.95, m + 1.95, 7.65, 7.85)], 0.55, 0.0, faces="flrtb", **SAND)
    F.text("1890", m, 6.62, 0.72, 0.42, "alfa-slab-one", wide=2.5, color=(150, 124, 92), mat=STONE, depth=0.09, curve=4)
    # Five rows of windows between flat corner piers.
    rows = [(m + d, 1.05, 7.75, 9.35, 0) for d in x] + [(m + d, 1.05, 9.7, 10.4, 0.42) for d in x]
    F.cut([box(c - w / 2, y0, c + w / 2, y1) if not r else arch_shape(c, w, y0, y1, r, 6) for c, w, y0, y1, r in rows], 7.0, 12.2, 0.25, 0, L, 0.0, **RED)
    frames(F, rows, -0.2)
    F.blocks([(m - 3.3, m + 3.3, 9.4, 9.62)], 0.08, faces="flrtb", **SAND)
    for d in x:
        F.hood(arch_shape(m + d, 1.05, 9.7, 10.9, 0.5, 8), 0.3, 0.09, above=10.4, **RED)
    F.blocks([(0, L, 12.2, 12.45)], 0.14, faces="flrtb", **SAND)
    G = F.sub(0, L, -0.22)
    G.wall(1.05, L - 1.05, 28.9, 30.9, 0.0, **RED)
    tall = [(m + d, 0.95, 13.0, 15.7, 0) for d in x] + [(m + d, 0.95, 17.7, 19.5, 0.47) for d in x] + [(m + d, 0.95, 21.4, 23.5, 0) for d in x] + [(m + d, 1.1, 25.3, 28.3, 0.55) for d in x]
    G.cut([box(c - w / 2, y0, c + w / 2, y1) if not r else arch_shape(c, w, y0, y1, r, 6) for c, w, y0, y1, r in tall], 12.4, 28.9, 0.2, 1.05, L - 1.05, 0.0, **RED)
    frames(G, tall, -0.16)
    for i, (s0, s1) in enumerate(((0.0, 1.05), (L - 1.05, L))):
        F.blocks([(s0, s1, 12.4, 30.9)], 0.0, -0.22, faces="fr" if i == 0 else "fl", **RED)
    G.blocks([(m + d - 0.62, m + d + 0.62, y - 0.18, y) for d in x for y in (13.0, 17.7, 21.4, 25.3)], 0.1, faces="flrtb", **SAND)
    G.blocks([(1.05, m - 2.55, 27.55, 27.8), (m - 1.4, m - 0.55, 27.55, 27.8), (m + 0.55, m + 1.4, 27.55, 27.8), (m + 2.55, L - 1.05, 27.55, 27.8)], 0.08, faces="ftb", **SAND)
    for d in x:
        G.hood(arch_shape(m + d, 0.95, 17.7, 19.5, 0.47, 6), 0.22, 0.07, above=19.0, **RED)
        G.hood(arch_shape(m + d, 1.1, 25.3, 28.3, 0.55, 6), 0.26, 0.08, above=27.75, **RED)
    # The other three sides rise clear of their neighbours; battlements and corner turrets all round.
    q = (8.4, -9.4, 23.6, -0.6)
    faces = p.faces(q)
    for i, g in enumerate(faces):
        if i != 1:
            low = (20.0, 0, 20.5, 17.0)[i]
            c = [g.L / 2 - 1.3, g.L / 2 + 1.3]
            h = [(s, 1.1, 25.3, 28.3, 0.55) for s in c]
            g.cut([arch_shape(s, w, y0, y1, r, 6) for s, w, y0, y1, r in h], low, 30.9, 0.22, 0, g.L, 0.0, **RED)
            frames(g, h, -0.18)
        corbels(g, 0.0, g.L, 30.8, RED, 0.62, 0.8)
        g.wall(0, g.L, 30.9, 31.5, 0.1, **RED)
        merlons(g, 0.9, g.L - 0.9, 31.5, 0.95, 0.6, 1.1, 0.12, -0.3, RED, SAND)
        g.blocks([(0.9, g.L - 0.9, 30.8, 31.52)], 0.12, -0.3, faces="ftb", **RED)
    lid(p.b, rect(*q), 31.3, color=(168, 164, 154), mat=MATTE)
    for u in (8.6, 23.4):
        for v in (-9.2, -0.8):
            prism(p.b, (u, v), 0.95, 29.5, 33.9, 8, **RED)
            cone(p.b, (u, v), [(0.25, 27.8), (0.95, 29.5)], 8, **RED)
            for j in range(8):
                e = (j + 0.5) * np.pi / 4
                p.b.box(up((u + np.cos(e) * 0.82, v + np.sin(e) * 0.82), 34.3), (0.36, 0.8, 0.36), yaw=e, skip=("-y",), **RED)
            prism(p.d, (u, v), 1.03, 33.4, 33.6, 8, **SAND)
    p.d.tube([up((23.2, -4.9), 31.9), up((23.2, -4.9), 39.4)], 0.05, sides=6, color=(190, 192, 192), mat=METAL)
    # The passage runs right through to the court; an iron gate halfway, lamps on its walls.
    v0, v1 = -5.0 - 2.1, -5.0 + 2.1
    for c0, c1 in (((8.4, v1), (23.6, v1)), ((23.6, v0), (8.4, v0))):
        g = p.face(c0, c1)
        S = np.array((0, 1.2, *[s + d for s in (4.0, 8.0, 12.0) for d in (-1.6, -0.7, 0.0, 0.7, 1.6)], g.L))
        H = np.array((-2.5, 0.2, 1.3, 2.2, 3.1, 4.4))
        s, h = (np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4) for q in np.meshgrid(S, H))
        near = np.abs(s[..., None] - np.array((4.0, 8.0, 12.0))).min(-1)
        quads(p.b, g.at(s, h), np.stack([s, h + 24.0], -1), light=(0.00006 + 0.0003 * np.exp(-((near / 1.0) ** 2 + ((h - 2.2) / 1.1) ** 2))).ravel(), prog=WARM, **DARKRED)
        sconce(g, (4.0, 8.0, 12.0), 2.0, IRON, 1.2, 0.35)
    flatten(p.b, box(8.4, v0, 23.6, v1), lambda q: np.stack([q[:, 0], np.full(len(q), 4.35), -q[:, 1]], 1), -UP, True, color=(120, 84, 66), mat=BRICK, light=0.00012, prog=WARM, ao=0.7)
    g = p.face((15.0, v0), (15.0, v1))
    g.blocks([(s, s + 0.03, -1.0, 2.6) for s in np.arange(0.05, 4.2, 0.16)] + [(0, 4.2, -0.9, -0.84), (0, 4.2, 1.2, 1.26), (0, 4.2, 2.5, 2.56)], 0.02, -0.02, faces="flrt", fine=True, **IRON)
    b = p.face((8.4, -0.6), (8.4, -9.4))
    b.cut([arch_shape(b.L / 2, 4.2, -2.5, 4.4, 2.1, 12)], -2.5, 17.0, 0.4, 0, b.L, 0.0, **RED)


def link(p, f, a, b):
    """Narrow bay between tower and north range."""
    v0, v1, white = -0.6, 7.3, dict(color=(206, 206, 200), mat=MATTE)
    quads(p.b, np.array([[up((8.6, v0), 22.3), up((23.4, v0), 21.7), up((23.4, v1), 21.7), up((8.6, v1), 22.3)]]), **white)
    g = p.face((8.4, v1), (8.4, v0))
    g.wall(0, g.L, -2.5, 1.0, 0.0, **DARKRED)
    g.win(0, g.L, 1.0, 21.0, 5, 2, dict(w=1.25, h=2.5, arch=0.9, recess=0.22, mull=(0.62, 0.62), bar=0.05, frame=SASH, use=FLATS, blinds=0.3), **DARKRED)
    g.wall(0, g.L, 21.0, 23.4, 0.0, **DARKRED)
    p.face((8.7, v0), (8.7, v1)).wall(0, v1 - v0, 22.2, 23.4, 0.0, **DARKRED)
    lid(p.b, rect(8.4, v0, 8.7, v1), 23.4, **SAND)
    p.face((23.2, v1), (23.2, v0)).wall(0, v1 - v0, 21.6, 22.55, 0.0, **DARKRED)
    for u, v in ((13.0, 2.2), (16.5, 2.2), (13.0, 5.0), (16.5, 5.0), (20.0, 3.6)):
        unit(p, u, v, 1.0, 0.9, 22.0, 23.1)
    F = f.sub(a, b, -0.45)
    L = F.L
    c = (1.95, 5.6)
    F.blocks([(0, L, -2.5, 2.2)], 0.1, faces="ft", **GRANITE)
    ashlar(F, box(0, -2.5, L, 2.2).difference(shapely.union_all([box(s - 0.84, -0.8, s + 0.84, 2.3) for s in c])), 0.1, GRANITE, seed=8)
    low = [(s, 1.45, 1.75, 3.9, 0.72) for s in c]
    F.cut([arch_shape(s, w, y0, y1, r, 8) for s, w, y0, y1, r in low], 2.2, 7.3, 0.25, 0, L, 0.0, **RED)
    frames(F, low, -0.2)
    for s in c:
        glass(F, s - 0.72, s + 0.72, -0.7, 1.55, 0.11, 2, 3, SASH, NIGHT, use=FLATS, blinds=0.2)
        F.hood(box(s - 0.72, -0.7, s + 0.72, 1.55), 0.1, 0.16, back=0.1, color=SASH, mat=PAINT)
        F.hood(arch_shape(s, 1.45, 1.75, 3.9, 0.72, 8), 0.24, 0.08, above=3.1, **RED)
    F.blocks([(0.35, 3.5, 5.05, 5.45), (4.0, 7.2, 5.05, 5.45)], 0.3, faces="flrtb", **SAND)
    star(F, 3.8, 6.4)
    x = (1.05, 2.7, 4.5, 6.1)
    two = [(s, 0.82, 7.75, 9.35, 0) for s in x] + [(s, 0.82, 9.7, 10.35, 0.34) for s in x]
    F.cut([box(s - w / 2, y0, s + w / 2, y1) if not r else arch_shape(s, w, y0, y1, r, 6) for s, w, y0, y1, r in two], 7.3, 12.2, 0.22, 0, L, 0.0, **RED)
    frames(F, two, -0.18)
    F.blocks([(0.4, 3.35, 7.5, 7.72), (3.85, 6.75, 7.5, 7.72), (0, L, 12.2, 12.45)], 0.12, faces="flrtb", **SAND)
    for s in (1.87, 5.3):
        F.hood(arch_shape(s, 2.7, 9.6, 11.2, 0.6, 8), 0.3, 0.08, above=10.7, **RED)
    three = [(s, 0.95, 13.0, 15.6, 0) for s in (2.6, 4.9)] + [(s, 0.95, 17.7, 19.5, 0.47) for s in (2.6, 4.9)]
    F.cut([box(s - w / 2, y0, s + w / 2, y1) if not r else arch_shape(s, w, y0, y1, r, 6) for s, w, y0, y1, r in three], 12.4, 21.0, 0.22, 0, L, 0.0, **RED)
    frames(F, three, -0.18)
    F.blocks([(s - 0.62, s + 0.62, y - 0.18, y) for s in (2.6, 4.9) for y in (13.0, 17.7)], 0.1, faces="flrtb", **SAND)
    for s in (2.6, 4.9):
        F.hood(arch_shape(s, 0.95, 17.7, 19.5, 0.47, 6), 0.24, 0.07, above=19.0, **RED)
    corbels(F, 0, L, 21.2, RED)
    F.blocks([(0, L, 21.0, 22.5)], 0.0, -0.35, faces="ft", **RED)
    F.blocks([(0, L, 20.85, 21.05)], 0.3, faces="flrtb", **SAND)
    merlons(F, 0.0, L, 22.5, 0.9, 0.55, 1.2, 0.0, -0.35, RED, SAND)
    F.d.tube([F.at(L - 0.12, -0.9, 0.2), F.at(L - 0.12, 21.2, 0.2)], 0.075, sides=6, caps=False, **GREEN)


def north(p, f, a, b):
    """Tall plain block of the old stock house, lighter bricks where its battlements were built up again."""
    F = f.sub(a, b)
    L = F.L
    m = L / 2
    two = (4.35, L - 4.35)
    base = box(0, -2.5, L, -0.1).union(box(two[1] - 1.3, -2.5, two[1] + 1.3, 1.7))
    F.sheet(base, 0.1, 0.0, **GRANITE)
    ashlar(F, base, 0.1, GRANITE, course=0.4, seed=9)
    holes = [(two[0], 1.55, 0.0, 3.3, 0.7), (two[1], 1.4, 1.75, 3.3, 0.7)] + [(s, 1.4, 5.1, 8.0, 0.3) for s in two] + [(s, 1.4, 10.7, 13.2, 0.7) for s in two]
    F.cut([arch_shape(s, w, y0, y1, r, 6) for s, w, y0, y1, r in holes], -2.5, 14.2, 0.24, 0, L, 0.0, **RED)
    frames(F, holes, -0.2)
    for s in two:
        for y, w in ((3.3, 1.55), (13.2, 1.4)):
            F.hood(arch_shape(s, w, y - 2, y, 0.7, 8), 0.3, 0.08, above=y - 0.7, **RED)
    F.blocks([(0, L, 4.2, 4.35), (0, L, 14.2, 14.5), (0, L, 18.85, 19.0)], 0.1, faces="flrtb", **SAND)
    row = [(c + d, 0.85, 15.4, 17.3, 0) for c in (5.0, m, L - 5.0) for d in (-0.75, 0.75)]
    pair_ = [(c + d, 0.95, 19.4, 21.6, 0) for c in (5.3, L - 5.3) for d in (-0.75, 0.75)] + [(c + d, 0.95, 23.2, 25.3, 0.4) for c in (5.3, L - 5.3) for d in (-0.75, 0.75)]
    F.cut([box(s - w / 2, y0, s + w / 2, y1) if not r else arch_shape(s, w, y0, y1, r, 6) for s, w, y0, y1, r in row + pair_], 14.4, 26.6, 0.22, 0, L, 0.0, **RED)
    frames(F, row + pair_, -0.18)
    F.blocks([(c - 1.4, c + 1.4, y - 0.18, y) for c in (5.0, m, L - 5.0) for y in (15.4,)] + [(c - 1.4, c + 1.4, y - 0.18, y) for c in (5.3, L - 5.3) for y in (19.4, 23.2)], 0.1, faces="flrtb", **SAND)
    new = brick(168, 104, 82)
    corbels(F, 0, L, 26.8, new, 0.8, 0.9)
    F.blocks([(0, L, 26.6, 27.5)], 0.02, -0.35, faces="flrt", **new)
    merlons(F, 1.3, L - 1.3, 27.5, 0.95, 0.65, 0.9, 0.1, -0.35, new, None)
    F.blocks([(0, 1.3, 25.6, 29.2), (L - 1.3, L, 25.6, 29.2), (m - 1.6, m + 1.6, 28.4, 29.3)], 0.16, -0.5, faces="flrtb", **new)
    q = (11.9, 7.2, 23.4, 23.6)
    for i, g in enumerate(p.faces(q)):
        if i != 1:
            g.wall(0, g.L, -2.0 if i == 2 else 20.0, 27.9, 0.0, **RED)
    lid(p.b, rect(*q), 27.2, color=(202, 202, 196), mat=MATTE)
    white = paint(168, 158, 142)
    g = p.faces(q)[2]
    g.sheet(poly([(0.0, 3.0), (g.L, 4.0), (g.L, 13.8), (0.0, 14.0)]), 0.02, **white)
    house(p.b, rect(8.3, 7.4, 11.9, 23.5), 18.0, 23.3, RED, (190, 188, 180), 0.2)
    for u, v in ((14, 11), (17, 11), (20, 11), (14, 19), (17, 19), (20, 19)):
        unit(p, u, v, 1.0, 0.9, 27.2, 28.2)


def behind(p):
    """The long north range, the blocks south of the court, the court with its rusted trusses."""
    wall = DARKRED
    win = dict(w=1.25, h=2.5, arch=0.9, recess=0.22, mull=(0.62, 0.62), bar=0.05, frame=SASH, use=FLATS, blinds=0.3)
    for ring, top, rows, cover in (((-20.5, 8.6, 8.3, 23.5), 21.5, 5, (206, 206, 200)), ((-9.0, -24.4, 3.9, -8.0), 17.8, 4, (206, 206, 200)), ((3.9, -22.8, 8.3, -15.2), 12.8, 3, (160, 158, 150)), ((5.4, -24.0, 8.3, -17.4), 16.8, 4, (206, 206, 200)), ((-23.4, 8.0, -20.5, 22.4), 17.8, 4, (170, 168, 160))):
        for f in p.faces(ring):
            n = max(1, int(f.L / 3.1))
            f.wall(0, f.L, -4.0, 0.4, 0.0, **wall)
            f.win(0, f.L, 0.4, top - 1.6, rows, n, win, **wall)
            f.wall(0, f.L, top - 1.6, top + 0.5, 0.0, **wall)
            f.blocks([(0, f.L, top - 0.3, top - 0.05), (0, f.L, top + 0.5, top + 0.62)], 0.12, -0.05, faces="flrtb", **wall)
        roof(p.b, rect(*ring), top, top + 0.6, 0.35, cover, wall, SAND)
    house(p.b, rect(-11.0, 12.0, 6.0, 13.0), 21.5, 22.4, paint(170, 172, 170), (180, 180, 176), 0.02)
    for u in np.arange(-17, 6, 3.4):
        for v in (15.5, 18.5):
            p.d.box(up((u, v), 22.0), (1.9, 0.9, 0.9), skip=("-y",), color=(108, 106, 102), mat=METAL)
    # Old boiler house by the river: a raised nave between two lean-to aisles, dark standing seams.
    seam = dict(color=(86, 70, 78), mat=METAL)
    gable(p.b, -23.0, -18.7, -9.0, -13.3, 12.6, 13.7, "u", over=0.3, wall=wall, **seam)
    for v0, v1, h0, h1 in ((-24.3, -18.7, 9.1, 10.2), (-13.3, -8.2, 10.2, 9.2)):
        quads(p.b, np.array([[up((-23.2, v0), h0), up((-8.9, v0), h0), up((-8.9, v1), h1), up((-23.2, v1), h1)]]), **seam)
    for f in p.faces((-23.0, -18.7, -9.0, -13.3)):
        f.wall(0, f.L, 9.0, 10.2, 0.0, **wall)
        f.win(0, f.L, 10.2, 12.6, 1, max(1, int(f.L / 2.7)), dict(w=1.5, h=1.3, recess=0.12, mull=(0.5, 0.65), bar=0.05, frame=SASH, use=FLATS, blinds=0.3), **wall)
    for f in p.faces((-23.0, -24.2, -9.0, -8.2)):
        f.wall(0, f.L, -4.0, 0.4, 0.0, **wall)
        f.win(0, f.L, 0.4, 9.1, 2, max(1, int(f.L / 3.4)), win | dict(w=1.7, h=2.9), **wall)
    for a, c, h0, h1 in (((-22.98, -8.2), (-22.98, -13.3), 9.2, 10.2), ((-22.98, -18.7), (-22.98, -24.2), 10.2, 9.1), ((-9.02, -13.3), (-9.02, -8.2), 10.2, 9.2), ((-9.02, -24.2), (-9.02, -18.7), 9.1, 10.2)):
        g = p.face(a, c)
        g.sheet(poly([(0, 9.0), (g.L, 9.0), (g.L, h1), (0, h0)]), 0.0, **wall)
    # Galleries of steel along the court side of the north range, roofed over the top floor.
    f = p.face((-20.4, 5.8), (8.3, 5.8))
    lid(p.b, rect(-20.4, 5.8, 8.3, 8.6), 18.25, color=(176, 176, 170), mat=METAL)
    for k in range(4):
        y = 4.6 + 4.2 * k
        f.blocks([(0, f.L, y - 0.24, y)], 0.0, -2.8, faces="ftb", **IRON)
        railing(p.d, [(*f.plan(s, -0.08), y) for s in (0, f.L)], 1.05, 2.4, "bars", (40, 42, 44), step=0.26)
    f.blocks([(0, f.L, 18.0, 18.27)], 0.1, -2.8, faces="fb", **IRON)
    f.blocks([(s - 0.09, s + 0.09, 0.2, 18.0) for s in np.linspace(0.1, f.L - 0.1, 9)], 0.0, -0.18, faces="flr", **IRON)
    # Court: high arcaded wall towards the river, four trusses that lost their roof, warm light from below.
    f = p.face((-23.2, 8.4), (-23.2, -8.0))
    c = [f.L / 2 - 4.6, f.L / 2, f.L / 2 + 4.6]
    for g, at in ((f, 0.0), (p.face((-22.8, -8.0), (-22.8, 8.4)), 0.0)):
        g.cut([arch_shape(s, 3.0, 0.2, 5.0, 1.5, 10) for s in c], -4.0, 7.0, 0.4, 0, g.L, at, light=lambda q: 0.0005 * np.clip(1.4 - q[:, 1] / 6, 0, 1), prog=WARM, **wall)
    lid(p.b, rect(-23.2, -8.0, -22.8, 8.4), 7.0, **SAND)
    lid(p.b, rect(-22.8, -8.0, 8.4, 8.6), 0.25, color=(150, 112, 92), mat=BRICK, light=0.00016, prog=WARM)
    for u in (-17.0, -10.5, -4.0, 2.5):
        a, b, mid = np.array([u, -7.9]), np.array([u, 8.5]), 0.3
        low, high = 8.6, 12.4
        p.b.beam(up(a, low), up(b, low), 0.16, 0.2, **RUST)
        p.b.beam(up(a, low), up((u, mid), high), 0.18, 0.22, **RUST)
        p.b.beam(up((u, mid), high), up(b, low), 0.18, 0.22, **RUST)
        for s in (0.17, 0.34, 0.5, 0.66, 0.83):
            q = a + (b - a) * s
            y = low + (high - low) * (1 - abs(s - 0.5) * 2)
            p.d.beam(up(q, low), up(q, y), 0.09, 0.09, **RUST)
            r = a + (b - a) * (s + (0.165 if s < 0.5 else -0.165))
            if abs(s - 0.5) > 0.01:
                p.d.beam(up(q, y), up(r, low), 0.07, 0.07, **RUST)
    for v, y in ((-3.6, 10.5), (4.3, 10.5), (0.3, 12.4)):
        p.b.beam(up((-17.0, v), y), up((2.5, v), y), 0.14, 0.16, **RUST)
    for x in (-13.7, -7.2, -0.7):
        for (v0, y0), (v1, y1) in (((-3.6, 10.5), (0.3, 12.4)), ((4.3, 10.5), (0.3, 12.4))):
            p.d.beam(up((x - 3.2, v0), y0), up((x + 3.2, v1), y1), 0.03, 0.03, **RUST)
            p.d.beam(up((x + 3.2, v0), y0), up((x - 3.2, v1), y1), 0.03, 0.03, **RUST)
    for u in (-17.0, -10.5, -4.0, 2.5):
        for v in (-7.75, 8.3):
            p.d.box(up((u, v), 2.4), (0.16, 0.4, 0.16), color=(255, 214, 160), mat=LAMP, light=2.4, prog=WITH_LAMPS)
    for u in np.arange(-20, 6, 5.2):
        p.b.box(up((u, 0.2), 0.55), (2.4, 0.6, 2.4), skip=("-y",), **DARKRED)
        p.b.box(up((u, 0.2), 1.05), (2.0, 0.5, 2.0), skip=("-y",), color=(58, 84, 42), mat=PLANTING)


@landmark("wash_house", "bluffs")
def wash_house(p):
    """Flats of 2018 north of the brewery: brick towards the street, a white grid of large windows towards river and north."""
    wall, white, cap = brick(134, 90, 74), paint(192, 190, 184), stone(196, 188, 172)
    top, y0, st = 20.5, 0.4, 3.25
    u0, u1, v0, v1 = -23.0, 23.6, -17.4, 17.8
    # Frame: centre (-266.2, -1177). The court lies open against the brewery's north wall.
    ring = [(u0, v0), (-4.9, v0), (-4.9, -4.4), (8.9, -4.4), (8.9, v0), (u1, v0), (u1, v1), (u0, v1)]
    small = dict(w=1.05, h=1.9, recess=0.16, mull=(0, 0.95), bar=0.06, frame=(206, 206, 200), use=FLATS, blinds=0.4)
    grid = dict(w=3.0, h=2.75, recess=0.3, mull=(1.0, 0.92), bar=0.07, frame=(28, 30, 32), use=FLATS, blinds=0.3)
    for f in p.faces(ring):
        east, north_, west = f.t[1] > 0.9 and f.plan(1)[0] > 20, f.t[0] < -0.9 and f.plan(1)[1] > 15, f.t[1] < -0.9 and f.plan(1)[0] < -20
        L = f.L
        if east:
            m = L / 2
            f.wall(0, L, -2.5, y0, 0.0, **wall)
            f.win(0, L, y0, y0 + 3 * st, 3, 9, small, **wall)
            f.win(0, L, y0 + 5 * st, top - 0.6, 1, 9, small, **wall)
            for s0, s1 in ((0, 9.2), (L - 9.2, L)):
                f.win(s0, s1, y0 + 3 * st, y0 + 5 * st, 2, 3 if s1 - s0 > 9 else 2, small, **wall)
            C = [m + 3.4 * k for k in (-2, -1, 0, 1, 2)]
            C = [m + (x - m) * 0.98 for x in C]
            rounds(f, C, 2.1, y0 + 4.55 * st, y0 + 3 * st, y0 + 5 * st, y0 + 3 * st + 0.4, 0.3, wall, dict(cols=2, rows=4, frame=(206, 206, 200), use=FLATS, blinds=0.2), ring=0.3, out=0.08, look=white, s0=9.2, s1=L - 9.2, imposts=False)
            f.blocks([(m + 3.33 * k - 1.3, m + 3.33 * k - 1.05, y0 + 3 * st + 0.2, y0 + 4.55 * st) for k in (-2, -1, 0, 1, 2)] + [(m + 3.33 * k + 1.05, m + 3.33 * k + 1.3, y0 + 3 * st + 0.2, y0 + 4.55 * st) for k in (-2, -1, 0, 1, 2)], 0.08, faces="flrtb", **white)
            f.wall(0, L, top - 0.6, top + 0.3, 0.0, **wall)
            for s in (0.0, 9.0, L - 10.2, L - 1.2):
                f.blocks([(s, s + 1.2, -2.5, top + 0.9)], 0.35, -0.4, faces="flrt", **wall)
                f.blocks([(s - 0.1, s + 1.3, top + 0.9, top + 1.15)], 0.47, -0.5, faces="flrtb", **cap)
            f.blocks([(0, L, y0 + 3 * st - 0.1, y0 + 3 * st + 0.12), (0, L, top + 0.3, top + 0.48)], 0.12, -0.05, faces="flrtb", **cap)
            f.blocks([(L * (k + 0.5) / 9 - 0.7, L * (k + 0.5) / 9 + 0.7, y0 + st * j + st / 2 + 0.95, y0 + st * j + st / 2 + 1.15) for k in range(9) for j in (0, 1, 2)], 0.05, faces="ftb", fine=True, **cap)
            canopy(f, m - 2.0, m + 2.0, 3.0, 1.8, 0.2, paint(40, 42, 44), rods=2, lamps=2)
        elif north_:
            f.wall(0, L, -4.0, y0, 0.0, **wall)
            f.win(0, 13.0, y0, top - 0.6, 6, 4, small, **wall)
            f.wall(0, 13.0, top - 0.6, top + 0.3, 0.0, **wall)
            f.win(13.0, L, y0, top - 0.6, 6, 9, grid, **white)
            f.wall(13.0, L, top - 0.6, top + 0.3, 0.0, **white)
            w = (L - 13.0) / 9
            f.blocks([(13.0 + w * k - 0.2, 13.0 + w * k + 0.2, -3.0, top + 0.3) for k in range(1, 10)] + [(13.0, L, y0 + (top - 0.6 - y0) * j / 6 - 0.14, y0 + (top - 0.6 - y0) * j / 6 + 0.14) for j in range(7)], 0.14, faces="flrtb", **white)
        elif west:
            f.wall(0, L, -5.0, y0, 0.0, **wall)
            f.win(0, L, y0, top - 0.6, 6, 8, grid | dict(w=2.6), **white)
            f.wall(0, L, top - 0.6, top + 0.3, 0.0, **white)
            for j in range(1, 6):
                for k in (0, 2, 4, 6):
                    s = L * k / 8 + 0.5
                    balcony(f, s, s + L / 8 + 1.0, y0 + (top - 0.6 - y0) * j / 6 + 0.1, 1.5, white, paint(44, 46, 48), "bars")
        else:
            f.wall(0, L, -3.0, y0, 0.0, **wall)
            f.win(0, L, y0, top - 0.6, 6, max(1, int(L / 3.2)), small | dict(w=1.5), **wall)
            f.wall(0, L, top - 0.6, top + 0.3, 0.0, **wall)
    roof(p.b, ring, top, top + 0.3, 0.3, (208, 210, 206), wall, cap)
    for u in np.arange(-19, 20, 2.4):
        for v in (9.0, 11.2):
            p.d.box(up((u, v), top + 0.5), (1.0, 0.9, 1.0), skip=("-y",), color=(112, 110, 106), mat=METAL)
    house(p.b, rect(10.5, 2.0, 15.5, 6.0), top, top + 2.6, wall, (190, 190, 184), 0.1)
    p.place(ring, top + 0.6)


@landmark("brewery_phase_2", "bluffs")
def brewery_phase_2(p):
    """Four plain floors of 2019 round a pool court, across the street from the brewery."""
    wall, pale, dark = brick(140, 98, 80), paint(176, 172, 162), paint(84, 88, 90)
    ring = rect(-40.6, -21.8, 40.6, 21.6)
    court = rect(-22.0, -8.0, 22.0, 7.4)
    top, y0, st = 16.8, 1.1, 3.75
    win = dict(w=1.75, h=1.9, recess=0.16, mull=(0.87, 0.95), bar=0.06, frame=(66, 70, 72), use=FLATS, blinds=0.4)
    for i, f in enumerate(p.faces(ring)):
        n = int(round(f.L / 6.6))
        w = f.L / n
        for k in range(n):
            a, b = w * k, w * (k + 1)
            bay = k % 2 == 0
            look = pale if bay else wall
            g = f.sub(a, b, 0.75) if bay else f.sub(a, b, 0.0)
            g.wall(0, g.L, -3.0, y0, 0.0, **wall)
            g.win(0, g.L, y0, top - 0.7, 4, 2, win, **look)
            g.wall(0, g.L, top - 0.7, top + (0.5 if bay else 0.0), 0.0, **look)
            if bay:
                g.blocks([(0, g.L, -3.0, top + 0.5)], 0.0, -0.75, faces="lr", **look)
                g.blocks([(-0.1, g.L + 0.1, top + 0.5, top + 0.65)], 0.12, -1.0, faces="flrtb", **dark)
            elif i in (0, 2, 3):
                for j in range(1, 4):
                    balcony(f, a + 0.3, b - 0.3, y0 + st * j - 0.05, 1.3, paint(120, 122, 122), paint(48, 50, 52), "bars")
    for a, b in zip(court, np.roll(court, 1, 0)):
        f = p.face(a, b)
        n = int(round(f.L / 3.3))
        f.wall(0, f.L, -1.0, y0, 0.0, **wall)
        f.win(0, f.L, y0, top - 0.7, 4, n, win, **pale)
        f.wall(0, f.L, top - 0.7, top, 0.0, **pale)
    lid(p.b, ring, top - 0.3, holes=[court], color=(208, 210, 206), mat=MATTE)
    lid(p.b, court, 0.3, holes=[rect(-9.0, -3.5, 7.0, 3.0)], color=(178, 170, 154), mat=CONCRETE)
    lid(p.b, rect(-9.0, -3.5, 7.0, 3.0), 0.2, color=(70, 184, 190), mat=POOL, light=0.0035, prog=WITH_POWER)
    for u in np.arange(-36, 37, 3.4):
        for v in (-15.0, 14.5):
            p.d.box(up((u, v), top + 0.1), (2.0, 0.9, 0.9), skip=("-y",), color=(112, 110, 106), mat=METAL)
    p.place(ring, top + 0.6)


@landmark("bottle_shop", "bluffs")
def bottle_shop(p):
    """Flats over shops in pale ribbed metal with dark balconies; the garage behind wears a screen of wooden slats."""
    metal_, block_, dark = dict(color=(172, 172, 166), mat=CORRUGATED), dict(color=(150, 140, 122), mat=STONE), paint(58, 62, 66)
    q = (-5.9, -18.8, 5.9, 18.8)
    top, y0, st = 15.0, 4.0, 3.55
    south, east, north_, west = p.faces(q)
    n = 5
    w = (west.L - 1.0) / n
    # Seen from Tennessee Street: v falls from left to right, the corner with Butler Avenue is on the right.
    for k in range(n):
        a, b = 0.5 + w * k, 0.5 + w * (k + 1)
        for j in range(3):
            y = y0 + st * j
            holes = [(a + 0.7, a + 1.5, y + 0.5, y + 2.7), (a + 2.5, a + 6.2, y + 0.08, y + 2.6)]
            opened(west, holes, y, y + st, 0.12, s0=a, s1=b, **metal_)
            glass(west, *holes[0], -0.1, 1, 2, dark["color"], use=FLATS, blinds=0.4)
            glass(west, *holes[1], -0.1, 4, 1, dark["color"], use=FLATS, blinds=0.3)
            wide = k == n - 1
            west.blocks([(a + 1.9, b + (0.4 if wide else -0.4), y - 0.42, y)], 1.55, 0.0, faces="flrtb", **dark)
            balcony(west, a + 1.9, b + (0.4 if wide else -0.4), y, 1.6, dark, dark, "bars", t=0.05)
        ends = (a + 1.9, b - 0.4)
        quads(west.b, [[west.at(ends[0], top - 0.35, 1.5), west.at(ends[1], top - 0.35, 1.5), west.at(ends[1], top - 0.75, 0.0), west.at(ends[0], top - 0.75, 0.0)][::-1], [west.at(ends[0], top - 0.25, 1.5), west.at(ends[1], top - 0.25, 1.5), west.at(ends[1], top - 0.65, 0.0), west.at(ends[0], top - 0.65, 0.0)]], **dark)
        west.blocks([(ends[0], ends[1], top - 0.36, top - 0.24)], 1.5, 1.45, faces="flr", **dark)
    west.wall(0, west.L, y0 + 3 * st, top + 0.4, 0.0, **metal_)
    west.wall(0, 0.5, y0, y0 + 3 * st, 0.0, **metal_)
    west.wall(west.L - 0.5, west.L, y0, y0 + 3 * st, 0.0, **metal_)
    doors = [(0.8 + w * k, 0.8 + w * (k + 1) - 0.6, 3.1, [("G", 1), ("D", 0.9), ("G", 1)], dict(depth=0.3, transom=0.6, frame=dark["color"], use=SHOP, level=0.021, blinds=0.0)) for k in range(4)]
    ground(west, doors, y0, block_, s1=west.L - 7.0)
    # Open corner with the way into the garage.
    for f, s0, s1 in ((west, west.L - 7.0, west.L), (south, 0.0, 7.5)):
        f.hollow(s0, s1, -1.5, 3.3, 4.0, sides="t", **dark)
        f.wall(s0, s1, 3.3, y0, 0.05, **dark)
        f.blocks([(x, x + 0.4, -1.5, 3.3) for x in np.linspace(s0, s1 - 0.4, 3)], 0.0, -0.4, faces="flr", **dark)
        c = (s0 + s1) / 2
        f.text("P  PARKING  >", c, 3.48, 0.34, 0.07, "barlow", weight=600, color=(238, 238, 234), mat=PAINT, light=0.1, prog=WITH_POWER, depth=0.02, curve=3)
        g = f.sub(s0, s1, -3.95)
        for a, c in ((-1.5, 0.4), (0.4, 1.6), (1.6, 2.5), (2.5, 3.3)):  # lamps in the ceiling graze the wall
            g.wall(0, g.L, a, c, 0.0, light=lambda q: 0.0001 + 0.0005 * np.exp((q[:, 1] - 3.3) / 1.0), prog=WARM, **block_)
        glass(g, 1.2, 3.6, -0.6, 2.6, 0.05, 2, 1, dark["color"], use=SHOP, level=0.021)
    disc = shapely.Point(0, 0).buffer(0.7, 16)
    f = Face(p.b, p.d, west.plan(west.L - 6.4, 0.2), west.plan(west.L - 6.4, 2.2))
    for g in (f, Face(p.b, p.d, west.plan(west.L - 6.34, 2.2), west.plan(west.L - 6.34, 0.2))):
        g.sheet(shapely.affinity.translate(disc, 1.0, 2.8), 0.05, 0.0, light=0.06, prog=WITH_POWER, **paint(226, 224, 216))
        g.text("TENNESSEE", 1.0, 3.0, 0.17, 0.06, "league-gothic", color=(40, 42, 44), mat=PAINT, depth=0.0, curve=2)
        g.text("BREWERY", 1.0, 2.58, 0.26, 0.06, "league-gothic", color=(40, 42, 44), mat=PAINT, depth=0.0, curve=2)
    # Butler Avenue side.
    holes = [(s, s + 1.7, y0 + st * j + 0.7, y0 + st * j + 2.7) for j in range(3) for s in (2.0,)] + [(s, s + 0.9, y0 + st * j + 0.8, y0 + st * j + 2.6) for j in range(3) for s in (6.6, 9.8)]
    opened(south, holes, y0, top + 0.4, 0.12, **metal_)
    hung(south, holes, -0.1, dark["color"], use=FLATS)
    south.wall(7.5, south.L, -1.5, y0, 0.0, **block_)
    for f in (east, north_):
        f.wall(0, f.L, -1.5, y0, 0.0, **block_)
        f.win(0, f.L, y0, y0 + 3 * st, 3, max(2, int(f.L / 4.2)), dict(w=1.7, h=1.9, recess=0.12, mull=(0.85, 0), bar=0.06, frame=dark["color"], use=FLATS, blinds=0.4), **metal_)
        f.wall(0, f.L, y0 + 3 * st, top + 0.4, 0.0, **metal_)
    roof(p.b, rect(*q), top, top + 0.4, 0.25, (208, 210, 206), metal_, paint(150, 152, 150))
    for v in np.arange(-15, 16, 5):
        unit(p, 1.5, v, 1.4, 1.2, top, top + 1.0)
    p.place(q, 15.4, basis="measured")


@landmark("brewery_garage", "bluffs")
def brewery_garage(p):
    """Parking decks behind the shops, their top deck in two ramps: up along the north half, down along the south half."""
    conc, deck = dict(color=(158, 154, 146), mat=CONCRETE), dict(color=(166, 162, 152), mat=CONCRETE)
    u0, u1, vs, vm, vn = -33.3, 35.0, -19.5, -1.3, 17.9
    west = -18.0
    tones = [(150, 104, 70), (128, 88, 60), (170, 126, 88), (112, 78, 56)]
    up_ = lambda u: float(np.interp(u, (west, u1 - 5), (11.55, 13.25)))
    down = lambda u: float(np.interp(u, (west, u1 - 8), (11.5, 9.95)))
    P = lambda u, v, h: up((u, v), h)
    corners = [(west, vs), (u1, vs), (u1, vn), (west, vn)]
    s, e, n, _ = [p.face(a, c) for a, c in zip(corners, corners[1:] + corners[:1])]
    # Long sides in pieces of one bay, each with its own height, so that decks and slats follow the ramps.
    for f, at in ((s, down), (n, up_)):
        k = int(round(f.L / 7.2))
        for j in range(k):
            a, b = f.L * j / k, f.L * (j + 1) / k
            u = f.plan((a + b) / 2)[0]
            t = at(u)
            f.wall(a, b, -3.0, t - 10.2, 0.0, **conc)
            f.win(a, b, t - 10.2, t, 3, 1, dict(w=6.6, h=2.2, lift=-0.1, recess=0.35, deck=True, use=PARKING), **conc)
            f.wall(a, b, t, t + 1.0, 0.0, **conc)
    e.wall(0, e.L, -3.0, 0.3, 0.0, **conc)
    e.win(0, e.L, 0.3, 9.9, 3, 5, dict(w=6.6, h=2.2, lift=0.1, recess=0.35, deck=True, use=PARKING), **conc)
    e.wall(0, vm - vs, 9.9, down(u1) + 1.0, 0.0, **conc)
    e.wall(vm - vs, e.L, 9.9, up_(u1) + 1.0, 0.0, **conc)
    # Ribbons of brown slats in front of the decks towards street and court.
    rng = np.random.default_rng(31)
    for f, at in ((s, down), (e, lambda u: 10.6)):
        top = min(at(f.plan(0.0)[0]), at(f.plan(f.L)[0])) + 0.9
        f.blocks([(a, a + 0.14, 3.2, top) for a in np.arange(0.2, f.L, 3.6)], 0.42, 0.28, faces="flr", **paint(70, 72, 74))
        f.win(0, f.L, 3.3, top, 18, int(f.L / 3.6), dict(w=3.5, h=0.13, recess=0.03, frame=tones[1], glass=(16, 16, 17), use=PARKING, deck=True), out=0.4, color=tones[1], mat=WOOD)
        for c in range(4):
            bars = []
            for j, y in enumerate(np.arange(3.3, top, 0.21)):
                x = 0.0
                while j % 4 == c and x < f.L:
                    m = rng.uniform(3.0, 9.0)
                    if rng.random() < 0.82:
                        bars.append((x, min(f.L, x + m), y, y + 0.09))
                    x += m
            f.blocks(bars, 0.5, 0.44, faces="ft", fine=True, color=tones[c], mat=WOOD)
    # Decks: level in the west, then the two ramps with a wall between them.
    cuts = np.linspace(west, u1, 8)
    quads(p.b, np.array([[P(a, v0, h(a)), P(b, v0, h(b)), P(b, v1, h(b)), P(a, v1, h(a))] for a, b in zip(cuts, cuts[1:]) for v0, v1, h in ((vs, vm, down), (vm, vn, up_))]), **deck)
    quads(p.b, np.array([[P(a, vm, down(a)), P(b, vm, down(b)), P(b, vm, up_(b) + 0.9), P(a, vm, up_(a) + 0.9)] for a, b in zip(cuts, cuts[1:])]), **conc)
    quads(p.b, np.array([[P(b, vm + 0.2, up_(b)), P(a, vm + 0.2, up_(a)), P(a, vm + 0.2, up_(a) + 0.9), P(b, vm + 0.2, up_(b) + 0.9)] for a, b in zip(cuts, cuts[1:])]), **conc)
    quads(p.b, np.array([[P(a, vm, up_(a) + 0.9), P(b, vm, up_(b) + 0.9), P(b, vm + 0.2, up_(b) + 0.9), P(a, vm + 0.2, up_(a) + 0.9)] for a, b in zip(cuts, cuts[1:])]), **conc)
    for v0, v1, h, look in ((vs, vs + 0.22, down, conc), (vn - 0.22, vn, up_, conc)):
        rim = [[P(a, v0, h(a) + 1.0), P(b, v0, h(b) + 1.0), P(b, v1, h(b) + 1.0), P(a, v1, h(a) + 1.0)] for a, b in zip(cuts, cuts[1:])]
        q = v1 if v0 == vs else v0
        inner = [[P(b, q, h(b)), P(a, q, h(a)), P(a, q, h(a) + 1.0), P(b, q, h(b) + 1.0)] if v0 == vs else [P(a, q, h(a)), P(b, q, h(b)), P(b, q, h(b) + 1.0), P(a, q, h(a) + 1.0)] for a, b in zip(cuts, cuts[1:])]
        quads(p.b, np.array(rim + inner), **look)
    g = p.face((u1 - 0.22, vn), (u1 - 0.22, vs))
    g.wall(0, vn - vm, up_(u1), up_(u1) + 1.0, 0.0, **conc)
    g.wall(vn - vm, g.L, down(u1), down(u1) + 1.0, 0.0, **conc)
    # West end: level, against the back of the flats; two stair houses.
    for i, f in enumerate(p.faces(rect(u0, vs, west, vn))):
        if i == 1:
            continue
        f.wall(0, f.L, -3.0, 0.9, 0.0, **conc)
        f.win(0, f.L, 0.9, 11.1, 3, max(2, int(f.L / 7.2)), dict(w=6.6, h=2.2, lift=0.1, recess=0.35, deck=True, use=PARKING), **conc)
        f.wall(0, f.L, 11.1, 12.5, 0.0, **conc)
        g = p.face(f.plan(f.L, -0.22), f.plan(0, -0.22))
        g.wall(0, g.L, 11.5, 12.5, 0.0, **conc)
        quads(p.b, [[f.at(0, 12.5, 0), f.at(f.L, 12.5, 0), f.at(f.L, 12.5, -0.22), f.at(0, 12.5, -0.22)]], **conc)
    lid(p.b, rect(u0, vs, west, vn), 11.55, **deck)
    house(p.b, rect(u0, vs + 0.1, -27.3, -11.2), 11.5, 16.7, brick(118, 72, 58), (150, 148, 142), 0.2)
    house(p.b, rect(32.1, 9.8, u1 - 0.1, vn - 0.1), 12.8, 16.9, brick(118, 72, 58), (150, 148, 142), 0.2)
    for u, v in ((-10.0, vm + 0.1), (4.0, vm + 0.1), (19.0, vm + 0.1)):
        t = up_(u) + 0.8
        mast(p.d, P(u, v, t), t, t + 4.6, 0.06, (90, 92, 94), None)
        p.lamp("led", 700, P(u, v, t + 4.4))
        for d in (-0.9, 0.9):
            p.d.box(P(u, v + d, t + 4.55), (0.5, 0.08, 0.9), color=(90, 92, 94), mat=METAL)
            p.d.box(P(u, v + d, t + 4.5), (0.4, 0.03, 0.8), color=(232, 236, 240), mat=LAMP, light=1.6, prog=WITH_LAMPS)
    p.place((u0, vs, u1, vn), 13.3, basis="measured")


def corner_tower(f, s0, w, y0, st, top, wall, trim, south):
    """Corner bay of the warehouse: narrow windows beside the white board, a stone foot, a parapet that rises in steps."""
    g = f.sub(s0, s0 + w)
    m = 1.75 if south else w - 1.75
    holes = [(m - 0.6, m + 0.6, y0 + st * j + 0.75, y0 + st * j + 3.35) for j in (1, 2, 3)]
    g.wall(0, w, y0, y0 + st - 0.1, 0.0, **trim)
    opened(g, holes, y0 + st - 0.1, top + 0.6, 0.2, **wall)
    hung(g, holes, -0.16, (52, 74, 62), cols=2, rows=3)
    sills(g, holes, trim)
    g.blocks([(0, w, y0 + st - 0.35, y0 + st)], 0.14, faces="flrtb", **trim)
    g.blocks([(0, w, top - 0.1, top + 0.7)], 0.08, faces="flrtb", **trim)
    q = [(0.0, 0.9), (1.5, 1.7)] if south else [(0.0, 1.7), (w - 1.5, 0.9)]
    parapet(g, stepped(w, top + 1.3, q), top + 0.6, wall, thick=0.45, cap=trim)
    if south:
        door(g, w / 2 - 0.62, w / 2 + 0.62, g.low(w / 2) + 0.05, 3.15, 0.02, (40, 62, 52), leaves=1)
        g.blocks([(w / 2 - 1.3, w / 2 - 0.66, -1.5, 3.9), (w / 2 + 0.66, w / 2 + 1.3, -1.5, 3.9), (w / 2 - 1.3, w / 2 + 1.3, 3.2, 3.9)], 0.16, faces="flrtb", **tone(trim, 1.12))
        g.blocks([(w / 2 - 1.5, w / 2 + 1.5, 3.9, 4.15)], 0.3, faces="flrtb", **tone(trim, 1.12))
        g.blocks([(w / 2 - 1.75, w / 2 + 1.75, 4.45, 5.0)], 0.05, faces="flrtb", fine=True, **tone(trim, 0.92))


@landmark("lofts_south_bluffs", "bluffs")
def lofts_south_bluffs(p):
    """Orgill Brothers' hardware warehouse, lofts since the 1990s: concrete frame, green factory windows, painted name."""
    red, buff, old = brick(144, 86, 66), stone(172, 160, 136), brick(112, 62, 52)
    green = (52, 74, 62)
    fac = dict(w=4.3, h=2.7, recess=0.22, mull=(0.54, 0.54), bar=0.045, frame=green, use=FLATS, blinds=0.2)
    # South part: four floors to the street, a cream storey set back above.
    q = (-27.0, -41.0, 27.1, 3.4)
    top, y0, st = 18.6, 1.6, 4.1
    for i, f in enumerate(p.faces(q)):
        if i == 2:
            continue
        n = int(round(f.L / 5.4))
        w = f.L / n
        a, c = (0.0, f.L - w) if i == 0 else (w, f.L) if i == 1 else (0.0, f.L)  # the corner bay stands up like a tower
        k0, k1 = round(a / w), round(c / w)
        f.wall(0, f.L, -3.0, y0, 0.0, **red)
        f.win(a, c, y0, y0 + 4 * st, 4, k1 - k0, fac, **red)
        f.wall(a, c, y0 + 4 * st, top + 0.6, 0.0, **red)
        f.blocks([(max(0, w * k - 0.32), min(f.L, w * k + 0.32), -2.0, y0 + 4 * st) for k in range(k0, k1 + 1)] + [(a, c, y0 + st * j - 0.2, y0 + st * j + 0.2) for j in range(5)], 0.08, faces="flrtb", **buff)
        f.blocks([(a, c, top + 0.6, top + 0.78)], 0.1, -0.35, faces="flrtb", **buff)
        if i == 0:
            f.text("ORGILL BROS. & CO.", f.L * 0.7, y0 + 4 * st + 0.45, 0.62, 0.012, "alegreya-sc", weight=700, spacing=0.08, color=(168, 132, 106), mat=PAINT, depth=0.0, curve=3)
        if i in (0, 1):
            corner_tower(f, c if i == 0 else 0.0, w, y0, st, top, red, buff, i == 0)
            # Raised loading dock under a sheet awning on brackets.
            s0, s1 = (1.0, c - 0.3) if i == 0 else (a + 0.3, f.L - 0.6)
            sheet_ = dict(color=(104, 122, 138), mat=METAL)
            f.blocks([(s0, s1, -2.0, 0.55)], 2.4, 0.0, faces="flrt", color=(150, 146, 136), mat=CONCRETE)
            quads(f.b, [[f.at(s0, 3.7, 2.9), f.at(s1, 3.7, 2.9), f.at(s1, 4.4, 0.05), f.at(s0, 4.4, 0.05)], [f.at(s0, 4.34, 0.05), f.at(s1, 4.34, 0.05), f.at(s1, 3.64, 2.9), f.at(s0, 3.64, 2.9)]], **sheet_)
            f.blocks([(s0, s1, 3.62, 3.74)], 2.92, 2.86, faces="fb", **sheet_)
            for s in np.arange(s0 + 0.4, s1, 5.4):
                f.d.beam(f.at(s, 3.66, 2.8), f.at(s, 2.6, 0.05), 0.07, 0.07, **IRON)
            railing(f.d, [(*f.plan(s, 2.35), 0.55) for s in (s0, s1 - 3.4)], 1.05, 1.8, "rails", (30, 32, 34))
    lid(p.b, rect(*q), top, color=(142, 144, 142), mat=MATTE)
    pent_ = (-19.4, -37.0, 21.6, 3.4)
    cream = paint(196, 186, 162)
    for i, f in enumerate(p.faces(pent_)):
        if i != 2:
            f.win(0, f.L, top, 23.0, 1, int(f.L / 4.4), dict(w=2.6, h=2.8, recess=0.12, mull=(0.87, 0.93), bar=0.06, frame=green, use=FLATS, blinds=0.3), **cream)
            f.wall(0, f.L, 23.0, 23.9, 0.0, **cream)
            f.blocks([(0, f.L, 23.75, 23.95)], 0.25, -0.2, faces="flrtb", **cream)
    lid(p.b, rect(*pent_), 23.6, color=(150, 150, 144), mat=MATTE)
    rng = np.random.default_rng(4)
    for k in range(9):
        p.b.box(up((-24 + 5.4 * k + rng.uniform(-0.6, 0.6), -39.2), top + 0.45), (2.2, 0.7, 0.7), skip=("-y",), color=(60, 84, 44), mat=PLANTING)
    house(p.b, rect(-8.0, -36.4, -4.2, -31.0), 23.6, 27.0, cream, (150, 150, 146), 0.15)
    # North part, older and taller.
    r = (-18.3, 3.4, 27.4, 41.4)
    h = 28.3
    seg = dict(w=1.9, h=2.5, arch=0.18, recess=0.22, mull=(0.63, 0.62), bar=0.05, frame=green, use=FLATS, blinds=0.35)
    for i, f in enumerate(p.faces(r)):
        n = int(round(f.L / 4.2))
        low = 18.0 if i == 0 else -3.0
        if i == 0:
            f.wall(0, f.L, 18.0, h + 0.7, 0.0, **old)
            f.text("ORGILL BROS. & CO.", f.L - 1.2, 25.7, 1.5, 0.012, "alegreya-sc", weight=700, align="right", spacing=0.06, color=(150, 118, 100), mat=PAINT, depth=0.0, curve=3)
            continue
        f.wall(0, f.L, low, 1.4, 0.0, **old)
        f.win(0, f.L, 1.4, 27.0, 6, n, seg, **old)
        f.wall(0, f.L, 27.0, h + 0.7, 0.0, **old)
        f.blocks([(0, f.L, 27.3, 27.5), (0, f.L, h + 0.7, h + 0.85)], 0.12, -0.05, faces="flrtb", **tone(old, 1.1))
        if i == 1:
            f.text("ORGILL BROTHERS", f.L / 2, 25.65, 0.85, 0.012, "alegreya-sc", weight=700, wide=18, color=(170, 150, 126), mat=PAINT, depth=0.0, curve=3)
    lid(p.b, rect(*r), h, color=(140, 142, 144), mat=MATTE)
    house(p.b, rect(5.0, 33.0, 10.6, 39.0), h, 31.2, old, (150, 150, 146), 0.2)
    equipment(p.b, ((-15, 8), (22, 8), (22, 30), (-15, 30)), h, 5, 0.6)
    # Cars park under a long sheet roof on posts, two metres off the west wall.
    tin = dict(color=(104, 122, 138), mat=METAL)
    roof_ = [((-26.4, 4.2), 4.2), ((-20.4, 4.2), 5.35), ((-20.4, 41.0), 5.35), ((-26.4, 41.0), 4.2)]
    p.b.flat([up(q, y) for q, y in roof_], [(0, 1, 2, 3)], **tin)
    p.b.flat([up(q, y - 0.16) for q, y in roof_], [(3, 2, 1, 0)], ao=0.6, **tin)
    quads(p.b, [[up(q0, y0_ - 0.16), up(q1, y1_ - 0.16), up(q1, y1_), up(q0, y0_)] for (q0, y0_), (q1, y1_) in zip(roof_, roof_[1:] + roof_[:1])], **tin)
    for v in np.linspace(4.8, 40.4, 8):
        for u, y in ((-25.6, 4.2), (-21.2, 5.05)):
            p.b.beam(up((u, v), p.low(u, v) - 0.3), up((u, v), y), 0.16, 0.16, up=(1, 0, 0), **IRON)
        p.b.beam(up((-26.2, v), 4.06), up((-20.6, v), 5.14), 0.14, 0.24, **IRON)
    # Two white boards at the corner of Tennessee Street and G.E. Patterson Avenue.
    south, east = p.faces(q)[0], p.faces(q)[1]
    for f, s in ((south, south.L - 1.5), (east, 1.5)):
        f.blocks([(s - 0.6, s + 0.6, 6.4, 14.0)], 0.32, 0.1, faces="flrtb", light=0.0035, prog=WITH_POWER, **paint(222, 222, 218))
        for k, ch in enumerate("LOFTS"):
            f.text(ch, s, 12.65 - 1.42 * k, 1.05, 0.33, "archivo-black", color=(26, 26, 28), mat=PAINT, depth=0.02, curve=3)
    p.place(q, 23.9, basis="measured")
    p.place(r, 29.0, id="orgill_north", basis="measured")


@landmark("emerge", "bluffs")
def emerge(p):
    """Warehouse of four floors with factory windows and a lift tower, offices since 2002."""
    wall, buff = brick(142, 92, 70), stone(172, 160, 138)
    ring = rect(-17.0, -20.3, 16.9, 20.3)
    top, y0, st = 17.4, 1.2, 4.0
    fac = dict(w=3.9, h=2.5, recess=0.2, mull=(0.65, 0.62), bar=0.05, frame=(64, 70, 72), use=OFFICE, blinds=0.2)
    for f in p.faces(ring):
        n = int(round(f.L / 5.2))
        w = f.L / n
        f.wall(0, f.L, -2.0, y0, 0.0, **wall)
        f.win(0, f.L, y0, y0 + 4 * st, 4, n, fac, **wall)
        f.wall(0, f.L, y0 + 4 * st, top + 0.5, 0.0, **wall)
        f.blocks([(max(0, w * k - 0.35), min(f.L, w * k + 0.35), -2.0, y0 + 4 * st) for k in range(n + 1)] + [(0, f.L, y0 + st * j - 0.2, y0 + st * j + 0.16) for j in range(5)], 0.08, faces="flrtb", **buff)
        f.blocks([(0, f.L, top + 0.5, top + 0.66)], 0.1, -0.3, faces="flrtb", **buff)
    roof(p.b, ring, top, top + 0.5, 0.3, (168, 170, 170), wall, buff)
    house(p.b, rect(-1.3, 10.8, 2.8, 20.3), top, 23.8, wall, (170, 170, 164), 0.2)
    house(p.b, rect(-5.1, 14.9, -1.3, 20.3), top, 21.5, wall, (170, 170, 164), 0.2)
    for u, v in ((-6.0, -3.6), (6.0, -3.6)):
        unit(p, u, v, 2.6, 2.2, top, top + 1.2)
    p.place(ring, 18.0, basis="measured")
