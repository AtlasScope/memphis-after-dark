"""The Pink Palace: Clarence Saunders's house of rough pink marble, begun in 1922, and the museum hall of 1976 beside it.

Plan and heights from the lidar of 2017 and the aerial photograph of 2025; windows, gables, porch and stonework after the
photographs and the description in the National Register (1979). The rear and the ends of the house and the hall's openings
are reconstructed. All heights here are metres above 87 m NAVD88.
"""
from .brooks import baluster, balustrade
from .kit import *  # noqa: F403

Y0 = 87.0 - NAVD
TURN = -1.6
PINK = (150, 128, 120)
BODY = dict(color=(120, 101, 95), mat=STONE, grain=2.2)
SMOOTH = dict(color=(172, 150, 141), mat=MATTE)
PALE = dict(color=(196, 188, 178), mat=MATTE)
TILE = dict(color=(60, 82, 70), mat=CORRUGATED)
TILE_NEW = dict(color=(72, 104, 84), mat=CORRUGATED)
WHITE = dict(color=(212, 209, 200), mat=PAINT)
FLAGS = dict(color=(148, 126, 116), mat=STONE, grain=1.4)
PANES = dict(frame=(212, 209, 200), glass=(30, 33, 34), blinds=0.2, use=CIVIC, level=0.009, cool=0.05)
BUFF = dict(color=(126, 107, 86), mat=BRICK)
FRAME_ = dict(color=(174, 167, 152), mat=CONCRETE)
GRAVEL = dict(color=(126, 124, 120), mat=MATTE)

FRONT, CORNER, PORCH = -7.9, 6.55, -11.3  # the middle block: its front, half its width, the front of its porch
K = 0.345  # the wings come forward by this much for every metre they go out
APEX = (21.2, -5.5, 16.1)
EDGE, RIDGE = 11.75, 16.1
WALL_F = lambda u: -7.5 - K * (u - CORNER)  # front and back wall of a wing
WALL_B = lambda u: 6.65 - K * (u - CORNER)
EAVE_F = lambda u: -6.0 - K * u
EAVE_B = lambda u: 9.7 - K * u
END = (18.6, 29.2, -12.5, 0.6)  # the outer blocks


class Half:
    """The eastern (k = 1) or the western half of the house, which is its mirror image: all points are given for the eastern one."""

    def __init__(self, S, P, k):
        self.S, self.P, self.k = S, P, k

    def __call__(self, u, v):
        return self.P(self.k * u, v)

    def at(self, u, v, h):
        return self.P.at(self.k * u, v, Y0 + h)

    def face(self, a, c):
        """Elevation from a to c, outside to the right for the eastern half; and how to count along it from a."""
        p, q = self(*a), self(*c)
        if self.k > 0:
            return self.S.face(p, q, Y0), lambda s: s
        f = self.S.face(q, p, Y0)
        return f, lambda s: f.L - s

    def planes(self, b, polys, **look):
        for p in polys:
            p = [self.at(*q) for q in p]
            facing(b, [p + p[-1:] * (4 - len(p))], UP, **look)


def sash(f, s, w, h0, h1, n=1, deep=0.18):
    """n sash windows side by side, nine small panes over one; gives the opening."""
    k, m, o = w / n, h0 + (h1 - h0) * 0.5, -deep
    for i in range(n):
        a = s - w / 2 + i * k
        f.pane(a + 0.08, a + k - 0.08, m, h1 - 0.06, o + 0.03, (3, 3), bar=0.024, **PANES)
        f.pane(a + 0.08, a + k - 0.08, h0 + 0.06, m, o, bar=0.0, **PANES)
    x = s - w / 2 + np.arange(n + 1) * k
    f.blocks([(max(q - 0.09, x[0]), min(q + 0.09, x[-1]), h0, h1) for q in x], o + 0.1, o, faces="flr", **WHITE)
    f.blocks([(x[0], x[-1], h, h + 0.07) for h in (h0, m - 0.03, h1 - 0.07)], o + 0.07, o, faces="ftb", **WHITE)
    return shapely.box(x[0], h0, x[-1], h1)


def stonework(f, shape, holes, seed, rough=True, bands=True, ring=()):
    """Rough marble wall round its openings, with polished lintels and sills. ring: where other stones already lie."""
    f.cut(shape, holes, 0.2, **BODY)
    trim = []
    if bands:
        for q in holes:
            a, y0, c, y1 = q.bounds
            if len(q.exterior.coords) == 5:
                trim.append((a - 0.22, c + 0.22, y1, y1 + 0.26))
            if y0 > 3.6:
                trim.append((a - 0.1, c + 0.1, y0 - 0.14, y0))
        f.blocks(trim, 0.07, 0.0, **SMOOTH)
    if rough:
        off = [shapely.box(a, y0, c, y1) for a, c, y0, y1 in trim]
        rubble(f, shape.difference(shapely.union_all([q.buffer(0.01) for q in holes] + off + list(ring))), PINK, seed, rows=(0.17, 0.36), wide=(0.3, 1.0), out=(0.012, 0.06), tint=0.022)


def wedges(f, s, y, rx, ry, w, n, seed=1, fine=False, out=0.09):
    """The rough stones that ring an arch; gives the shape they cover."""
    r = np.random.default_rng(seed)
    a = np.linspace(0, np.pi, n + 1)
    for i in range(n):
        t = np.linspace(a[i] + 0.012, a[i + 1] - 0.012, 3)
        key = i == n // 2 and n % 2
        o = w * (1.25 if key else r.uniform(0.9, 1.06))
        g = np.concatenate([np.stack([s + rx * np.cos(t), y + ry * np.sin(t)], 1), np.stack([s + (rx + o) * np.cos(t), y + (ry + o) * np.sin(t)], 1)[::-1]])
        f.sheet(shapely.Polygon(g), out * r.uniform(0.7, 1.15), 0.0, fine=fine, color=np.array(PINK) * r.uniform(0.86, 1.2), mat=STONE, grain=0.5)
    e = np.linspace(0, np.pi, 24)
    return shapely.Polygon(np.concatenate([np.stack([s + (rx + w) * np.cos(e), y + (ry + w) * np.sin(e)], 1), np.stack([s + rx * np.cos(e), y + ry * np.sin(e)], 1)[::-1]]))


def dutch(c, y0, foot, body, shoulder, r):
    """Curved gable above the eaves: a flared foot, straight sides, a round head with a stone on top."""
    t = np.linspace(0, np.pi / 2, 5)
    flare = np.stack([foot - (foot - body) * np.sin(t), y0 + 0.9 * (foot - body) * 2.2 * (1 - np.cos(t))], 1)
    head = np.stack([r * np.cos(t := np.linspace(0, np.pi / 2 - 0.16, 7)), shoulder + r * np.sin(t)], 1)
    right = np.concatenate([[[foot, y0 - 0.6]], flare, [[body, shoulder], [r, shoulder]], head, [[head[-1, 0], shoulder + r + 0.14]]])
    return shapely.Polygon(np.concatenate([right * [1, 1], right[::-1] * [-1, 1]]) + [c, 0])


def eaves(H_, line, h):
    """White gutter and soffit along walls and the painted ends of the rafters below."""
    S = H_.S
    pts = [H_(*p) for p in line]
    if H_.k < 0:
        pts = pts[::-1]
    run(S.main, pts, [(0.0, -0.2), (0.52, -0.2), (0.52, -0.16), (0.61, -0.1), (0.63, 0.02), (0.55, 0.04)], Y0 + h, **WHITE)
    for p, q in zip(pts, pts[1:]):
        f = S.face(p, q, Y0)
        f.studs(f.row(0.62), 0.09, h - 0.33, h - 0.2, 0.5, faces="flrb", **WHITE)


def gabled(f, c, g, depth):
    """The part of a wall that rises as a curved gable, its thickness and the little tiled roof behind it."""
    edge(f.b, g, lambda q, o: f.at(q[:, 0], q[:, 1], o), -0.45, 0.0, **SMOOTH)
    flatten(f.b, g, lambda q: f.at(q[:, 0], q[:, 1], -0.45), -f.away, turn=True, **BODY)
    x0, foot, x1, _ = g.bounds  # closes the gap between its flared foot and the edge of the main roof
    f.wall(x0 - 0.1, x1 + 0.1, foot, foot + 1.6, out=-0.46, **TILE)
    edge(f.b, shapely.affinity.scale(g, 0.86, 0.95, origin=(c, g.bounds[1])), lambda q, o: f.at(q[:, 0], q[:, 1], o), -depth, -0.45, **TILE)


def chimney(S, F, u, v, h0, h1, w=1.1, d=0.8):
    """Stone stack with an arched cap."""
    b = S.main
    prism(b, F.rect(u - w / 2, v - d / 2, u + w / 2, v + d / 2), Y0 + h0, Y0 + h1 - 1.15, top=False, **BODY)
    prism(b, F.rect(u - w / 2 - 0.12, v - d / 2 - 0.12, u + w / 2 + 0.12, v + d / 2 + 0.12), Y0 + h1 - 1.15, Y0 + h1 - 1.0, bottom=True, **SMOOTH)
    f = S.face(F(u - w / 2, v - d / 2), F(u + w / 2, v - d / 2), Y0 + h1 - 1.0)
    t = np.linspace(0, np.pi, 9)
    outer = np.concatenate([[[0, 0]], np.stack([w / 2 - w / 2 * np.cos(t), 0.45 + 0.55 * np.sin(t)], 1), [[w, 0]]])
    inner = np.concatenate([[[w * 0.24, 0]], np.stack([w / 2 - w * 0.26 * np.cos(t), 0.42 + 0.26 * np.sin(t)], 1), [[w * 0.76, 0]]])
    g = shapely.Polygon(outer).difference(shapely.Polygon(inner))
    f.sheet(g, 0.0, -d, **BODY)
    flatten(b, g, lambda q: f.at(q[:, 0], q[:, 1], -d), -f.away, turn=True, **BODY)


def middle(S, P, stamp):
    """The middle block with its three arches, the porch before it and the balcony on top."""
    b, d = S.main, S.fine
    H = Half(S, P, 1)
    f = S.face(P(-CORNER, FRONT), P(CORNER, FRONT), Y0)
    c = f.L / 2
    g = dutch(c, 12.75, 1.95, 1.47, 15.25, 1.15)
    wall = shapely.box(0, 1.0, f.L, 12.75).union(g)
    tops = [arch_shape(c + x, 1.5, 8.15 if x == 0 else 8.95, 11.3) for x in (-2.96, 0, 2.96)]
    attic = arch_shape(c, 1.05, 13.65, 15.45)
    rings = [wedges(f, c + x, 10.55, 0.75, 0.75, 0.42, 9, seed=int(20 + x), fine=True, out=0.07) for x in (-2.96, 0, 2.96)] + [wedges(f, c, 14.92, 0.53, 0.53, 0.3, 7, seed=9, fine=True, out=0.05)]
    low = [shapely.box(c - 1.05, 3.2, c + 1.05, 6.5)] + [shapely.box(c + x - 0.85, 4.0, c + x + 0.85, 6.5) for x in (-3.0, 3.0)]
    for q in low[1:]:
        sash(f, (q.bounds[0] + q.bounds[2]) / 2, 1.7, 4.0, 6.5, 2)
    f.pane(c - 1.05, c + 1.05, 3.2, 6.5, -0.16, (4, 5), bar=0.035, **(PANES | dict(level=0.03, blinds=0.0)))
    for x, q in zip((-2.96, 0, 2.96), tops):
        a, y0, e, y1 = q.bounds
        f.pane(a, e, y0, 10.55, -0.17, (4, 4 if x else 1), bar=0.022, **PANES)
        f.pane(a, e, 10.55, y1, -0.17, bar=0.0, **PANES)
        t = np.radians((30, 60, 90, 120, 150))
        fan = [shapely.LineString([(c + x + 0.25 * np.cos(k), 10.55 + 0.25 * np.sin(k)), (c + x + 0.75 * np.cos(k), 10.55 + 0.75 * np.sin(k))]).buffer(0.018) for k in t]
        f.sheet(shapely.union_all([q.difference(q.buffer(-0.08)), shapely.box(a, 10.5, e, 10.6), shapely.box(c + x - 0.03, y0, c + x + 0.03, 10.55), *fan]), -0.1, -0.17, fine=True, **WHITE)
    f.pane(c - 0.53, c + 0.53, 13.65, 15.45, -0.17, (3, 2), bar=0.02, **PANES)
    f.sheet(attic.difference(attic.buffer(-0.07)), -0.1, -0.17, fine=True, **WHITE)
    stonework(f, wall, tops + [attic] + low, 3, ring=rings)
    gabled(f, c, g.intersection(shapely.box(-1, 12.75, 99, 99)), 3.7)
    for a, c_ in ((P(-CORNER, 8.6), P(-CORNER, FRONT)), (P(CORNER, FRONT), P(CORNER, 8.6))):
        S.face(a, c_, Y0).wall(0, 8.6 - FRONT, 9.0, 12.75, **BODY)
    for u in (-6.78, 6.78):
        post(b, P(u, -7.95), Y0 + 3.3, Y0 + 12.7, 0.06, 6, **WHITE)
    # Hipped roof, open in front where the gable stands.
    e, vf, vb, h0, h1 = 7.15, -8.5, 9.2, 12.95, 17.25
    rise = (h1 - h0) / (-2.4 - vf)
    on = lambda u, v: (u, v, h0 + rise * (v - vf))
    hip = lambda u: vf + (-2.4 - vf) * (e - abs(u)) / e
    top = [(0, -2.4, h1), (0, 3.2, h1)]
    H.planes(b, [[(-e, vf, h0), on(-1.95, vf), on(-1.95, hip(1.95))], [on(1.95, vf), (e, vf, h0), on(1.95, hip(1.95))], [on(-1.95, FRONT + 0.4), on(1.95, FRONT + 0.4), on(1.95, hip(1.95)), on(-1.95, hip(1.95))],
                 [on(-1.95, hip(1.95)), on(1.95, hip(1.95)), top[0]], [(-e, vf, h0), (-e, vb, h0), top[1], top[0]], [(e, vf, h0), (e, vb, h0), top[1], top[0]], [(-e, vb, h0), (e, vb, h0), top[1]]], **TILE)
    ball(b, P(0, -2.4), Y0 + h1 + 0.12, 0.16, 6, 4, **TILE)
    c0 = CORNER
    for line in ([(-c0, 8.6), (-c0, FRONT), (-1.95, FRONT)], [(1.95, FRONT), (c0, FRONT), (c0, 8.6), (-c0, 8.6)]):
        eaves(H, line, h0 - 0.02)
    back = S.face(P(c0, 8.6), P(-c0, 8.6), Y0)
    stonework(back, shapely.box(0, 1.0, back.L, 12.75), [sash(back, s, 1.0, 8.6, 11.0) for s in (1.1, back.L - 1.1)], 4, rough=False)
    turned(b, P(0, 8.6), [(4.3, Y0 + 7.4), (4.3, Y0 + 8.5)], 20, TURN, TURN + 180, ry=1.26, **BODY)
    part = b.glazing(**(PANES | dict(bay=2.4, storey=3.4, w=1.35, h=2.9, lift=0.25, recess=0.15, mull=(0.45, 0.58), bar=0.028)))
    turned(b, P(0, 8.6), [(4.3, Y0 + 8.5), (4.3, Y0 + 11.9)], 20, TURN, TURN + 180, part, 6, 1, ry=1.26, **BODY)
    turned(b, P(0, 8.6), [(4.3, Y0 + 11.9), (4.3, Y0 + 12.2), (4.45, Y0 + 12.25), (4.45, Y0 + 12.45), (4.3, Y0 + 12.5), (4.3, Y0 + 13.1), (4.38, Y0 + 13.1), (4.38, Y0 + 13.25), (3.95, Y0 + 13.25), (3.95, Y0 + 12.4)], 20, TURN, TURN + 180, ry=1.26, **SMOOTH)
    lid(b, [P(0, 8.6)] + [P(4.1 * np.cos(a), 8.6 + 5.2 * np.sin(a)) for a in np.linspace(0, np.pi, 17)], Y0 + 12.4, **GRAVEL)
    porch(S, P, stamp)


def porch(S, P, stamp):
    b, d = S.main, S.fine
    back, front, FL, SPRING, UP_ = 6.0, 4.7, 3.2, 6.05, 7.95
    line = [P(-back, FRONT), P(-front, PORCH), P(front, PORCH), P(back, FRONT)]
    for i, (p, q) in enumerate(zip(line, line[1:])):
        f = S.face(p, q, Y0)
        spots = [(f.L / 2 + x, 1.0) for x in (-2.66, 0, 2.66)] if i == 1 else [(f.L / 2, 0.42)]
        holes = [arch_shape(s, 2 * r, FL, SPRING + r) for s, r in spots]
        rings = [wedges(f, s, SPRING, r, r, 0.48, 11 if i == 1 else 7, seed=30 + i * 5 + j) for j, (s, r) in enumerate(spots)]
        wall = shapely.box(0, 1.2, f.L, UP_)
        imposts = []
        for s, r in spots:
            for k in (-1, 1):
                imposts.append((s + k * (r + 0.16) - 0.17, s + k * (r + 0.16) + 0.17, SPRING - 0.24, SPRING))
        f.blocks(imposts, 0.12, -0.6, faces="flrtb", **SMOOTH)
        f.cut(wall, holes, 0.62, **BODY)
        rubble(f, wall.difference(shapely.union_all([h.buffer(0.01) for h in holes] + rings + [shapely.box(a, y0, c, y1) for a, c, y0, y1 in imposts])), PINK, 40 + i, rows=(0.17, 0.36), wide=(0.3, 0.9), out=(0.02, 0.08), tint=0.022)
        flatten(b, wall.difference(shapely.union_all(holes)), lambda q: f.at(q[:, 0], q[:, 1], -0.62), -f.away, turn=True, ao=0.6, **BODY)
        f.blocks([(-0.05, f.L + 0.05, UP_, UP_ + 0.2)], 0.12, -0.6, faces="ftb", **SMOOTH)
        n = 7 if i == 1 else 2
        posts = np.linspace(0.3, f.L - 0.3, 2) if i != 1 else np.sort(np.concatenate([[0.3, f.L - 0.3], [f.L / 2 + k * x for k in (-1, 1) for x in (1.33, 3.9)]]))
        balustrade(f, stamp, UP_ + 0.18, 0, f.L, list(posts), out=0.0, tall=0.92, look=SMOOTH, wide=0.24)
    ring = [P(back - 0.3, FRONT), P(-back + 0.3, FRONT), P(-front + 0.1, PORCH + 0.1), P(front - 0.1, PORCH + 0.1)]
    lid(b, ring, Y0 + UP_ + 0.12, **FLAGS)
    under(b, ring, Y0 + 7.75, ao=0.6, **WHITE)
    lid(b, ring, Y0 + FL, **FLAGS)
    for i, h in enumerate((3.03, 2.86)):
        o = 0.42 * (i + 1)
        prism(b, [P(-front + 0.4, PORCH - o), P(front - 0.4, PORCH - o), P(front - 0.4, PORCH), P(-front + 0.4, PORCH)], Y0 + 1.5, Y0 + h, **PALE)
    lamp(b, P(0, -9.7), Y0 + 6.7, 0.17, 0.9)
    d.beam(up(P(0, -9.7), Y0 + 6.85), up(P(0, -9.7), Y0 + 7.75), 0.03, 0.03, up=(1, 0, 0), color=(40, 36, 32))


def dormer(H, s, back=False):
    """Hipped dormer on a wing; s: metres out from the middle block."""
    b = H.S.main
    t = np.array([1.0, -K]) / np.hypot(1, K)
    n = np.array([-t[1], t[0]])  # into the house
    deep = 13.64
    q = lambda x, y, h: H.at(*(np.array([CORNER, WALL_F(CORNER)]) + t * (s + x) + n * (deep - y if back else y)), h)
    into = np.array(q(0, 1, 0)) - np.array(q(0, 0, 0))
    out = np.array(q(1, 0, 0)) - np.array(q(0, 0, 0))
    w, e, y0, y1, eave, top = 1.15, 1.52, 0.4, 3.2, 13.95, 15.0
    look = dict(color=(66, 74, 64), mat=MATTE)
    facing(b, [[q(-w, y0, 12.2), q(w, y0, 12.2), q(w, y0, eave), q(-w, y0, eave)]], -into, **look)
    for k in (-1, 1):
        facing(b, [[q(k * w, y0, 12.2), q(k * w, y0, eave), q(k * w, y1, eave), q(k * w, y1, eave)]], out * k, **look)
        facing(b, [[q(k * e, 0, eave), q(k * e, 3.4, eave), q(0, 5.0, top), q(0, 1.55, top)]], UP, **TILE)
        facing(b, [[q(k * e, 0, eave - 0.18), q(k * e, 3.2, eave - 0.18), q(k * e, 3.2, eave), q(k * e, 0, eave)]], out * k, **WHITE)
    facing(b, [[q(-e, 0, eave), q(e, 0, eave), q(0, 1.55, top), q(0, 1.55, top)]], UP, **TILE)
    facing(b, [[q(-e, 0, eave - 0.18), q(e, 0, eave - 0.18), q(e, 0, eave), q(-e, 0, eave)]], -into, **WHITE)
    facing(b, [[q(-e, 0, eave - 0.18), q(e, 0, eave - 0.18), q(e, y0, eave - 0.18), q(-e, y0, eave - 0.18)]], -UP, ao=0.55, **WHITE)
    a, c = q(-0.8, y0 - 0.02, 12.75), q(0.8, y0 - 0.02, 12.75)
    if (H.k < 0) != back:
        a, c = c, a
    f = H.S.face((a[0], -a[2]), (c[0], -c[2]), Y0)
    f.blocks([(-0.1, 1.7, 12.66, 13.72)], 0.03, 0.0, **WHITE)
    for i in (0, 1):
        f.pane(0.03 + 0.8 * i, 0.77 + 0.8 * i, 12.74, 13.64, 0.035, (3, 2), bar=0.02, **PANES)


def garden_bay(H, f, s, stamp):
    """Curved bay with glazed doors at the outer end of a wing and a balcony on its roof."""
    b = H.S.main
    half, sag = 2.05, 0.95
    r = (half**2 + sag**2) / (2 * sag)
    a = np.radians(np.linspace(-1, 1, 6)) * np.degrees(np.arcsin(half / r))
    pts = [f.plan(s + r * np.sin(x), sag - r + r * np.cos(x)) for x in a]
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        g = H.S.face(p, q, Y0)
        lo, hi = 0.08, g.L - 0.08
        g.wall(0, g.L, 1.0, 3.5 if i == 2 else 4.4, **BODY)
        g.wall(0, g.L, 7.0, 8.0, **BODY)
        if i in (0, 4):
            g.wall(0, g.L, 4.4, 7.0, **BODY)
        else:
            y = 3.5 if i == 2 else 4.4
            g.blocks([(0, lo, y, 7.0), (hi, g.L, y, 7.0), (lo, hi, 5.9, 6.05), (lo, hi, 6.9, 7.0), (lo, hi, y, y + 0.08)], 0.03, -0.05, faces="flrtb", **WHITE)
            g.pane(lo, hi, 6.05, 6.9, -0.03, (4, 2), bar=0.02, **PANES)
            g.pane(lo, hi, y + 0.08, 5.9, -0.03, (2, 0), bar=0.045, **PANES)
        g.blocks([(0, g.L, 7.0, 7.25)], 0.05, 0.0, **SMOOTH)
        balustrade(g, stamp, 8.0, 0, g.L, [0.08, g.L - 0.08], tall=0.92, look=SMOOTH, wide=0.08)
    lid(b, [f.plan(s - half, -0.1)] + pts + [f.plan(s + half, -0.1)], Y0 + 8.05, **GRAVEL)


def half(S, P, k, stamp):
    """One wing with the block at its end and the rooms behind."""
    H = Half(S, P, k)
    b, d = S.main, S.fine
    u0, u1, v0, v1 = END
    # Front of the wing: a wide window under a blind arch, sash windows above, the round bay further out.
    f, at = H.face((CORNER, WALL_F(CORNER)), (u0, WALL_F(u0)))
    holes = [sash(f, at(3.35), 3.75, 4.6, 7.2, 3), sash(f, at(2.35), 2.85, 9.15, 11.0, 3), sash(f, at(6.15), 0.95, 9.25, 11.0), sash(f, at(10.0), 2.95, 9.15, 11.0, 3)]
    ring = wedges(f, at(3.35), 7.25, 2.05, 0.85, 0.4, 17, seed=50 + k, fine=True)
    stonework(f, shapely.box(0, 1.0, f.L, EDGE), holes, 60 + k, ring=[ring, shapely.box(min(at(7.9), at(12.1)), 1.0, max(at(7.9), at(12.1)), 8.0)])
    garden_bay(H, f, at(10.0), stamp)
    dormer(H, 6.3)
    dormer(H, 5.2, back=True)
    # The end block: its front with a small curved gable, the return towards the wing, the outer side.
    g, at = H.face((u0, v0), (u1, v0))
    c = at(5.3)
    gab = dutch(c, 11.75, 1.35, 1.0, 13.55, 0.8)
    eye = arch_shape(c, 0.78, 12.55, 13.85)
    holes = [sash(g, at(2.4), 1.0, 9.15, 10.95), sash(g, at(6.8), 2.9, 9.15, 10.95, 3), sash(g, at(5.95), 3.8, 4.4, 7.0, 3), eye]
    g.pane(c - 0.39, c + 0.39, 12.55, 13.85, -0.17, (2, 3), bar=0.02, **PANES)
    ring = [wedges(g, c, 13.46, 0.39, 0.39, 0.26, 7, seed=70 + k, fine=True, out=0.05)]
    stonework(g, shapely.box(0, 1.0, g.L, EDGE).union(gab), holes, 80 + k, ring=ring)
    gabled(g, c, gab.intersection(shapely.box(-1, 11.75, 99, 99)), 3.0)
    r, _ = H.face((u0, WALL_F(u0)), (u0, v0))
    r.wall(0, r.L, 1.0, EDGE, **BODY)
    side, at = H.face((u1, v0), (u1, v1))
    holes = [sash(side, at(s), w, lo, hi, n) for lo, hi in ((4.4, 7.0), (9.15, 10.95)) for s, w, n in ((2.4, 1.9, 2), (7.6, 1.0, 1), (10.8, 1.9, 2))]
    stonework(side, shapely.box(0, 1.0, side.L, EDGE), holes, 90 + k)
    # Behind: the back of the wing, two storeys and then one storey going north.
    x0, x1 = (17.9, 25.4) if k > 0 else (18.7, 26.4)
    m, w = (x0 + x1) / 2, (x1 - x0) / 2
    f, at = H.face((x0, WALL_B(x0)), (CORNER, WALL_B(CORNER)))
    holes = [sash(f, s, 1.9, lo, hi, 2) for lo, hi in ((4.4, 7.0), (9.15, 10.95)) for s in f.row(2.9)]
    stonework(f, shapely.box(0, 1.0, f.L, EDGE), holes, 1, rough=False)
    for a, c in (((u1, v1), (x1, v1)), ((x1, v1), (x1, 8.6)), ((x1, 8.6), (x0, 8.6)), ((x0, 8.6), (x0, WALL_B(x0)))):
        f, at = H.face(a, c)
        holes = [sash(f, s, min(1.8, f.L * 0.6), lo, hi, 2) for lo, hi in ((4.4, 7.0), (9.0, 10.7)) for s in f.row(3.2)] if f.L > 2.8 and a != (x1, 8.6) else []
        stonework(f, shapely.box(0, 1.0, f.L, 11.8), holes, 1, rough=False)
    turn = TURN + 90
    R = S.frame(*(np.array(S.origin) + H(m, 0)), turn)
    pitched(b, R, -4.0, 8.6, -w, w, Y0 + 11.85, Y0 + 14.35, eaves=0.6, ends=0.6, thick=0.1, roof=TILE, trim=WHITE, hip=(0.0, w))
    x0, x1, end, low, high = (16.6, 27.8, 27.6, 8.05, 11.6) if k > 0 else (17.5, 27.3, 27.0, 8.2, 11.3)
    m, w = (x0 + x1) / 2, (x1 - x0) / 2
    R = S.frame(*(np.array(S.origin) + H(m, 0)), turn)
    pitched(b, R, 8.6, end, -w, w, Y0 + low, Y0 + high, eaves=0.6, ends=0.5, thick=0.1, roof=TILE_NEW if k > 0 else TILE, trim=WHITE, gable=(BODY, BODY))
    for a, c in (((x1, 8.6), (x1, end)), ((x1, end), (x0, end)), ((x0, end), (x0, 8.6))):
        f, at = H.face(a, c)
        holes = [sash(f, s, 0.95, 4.2, 6.5) for s in f.row(3.1, 1.0)]
        stonework(f, shapely.box(0, 0.5, f.L, low), holes, 1, rough=False)
    # Roofs of wing and end block.
    a = APEX
    H.planes(b, [[(5.0, EAVE_F(5.0), EDGE), (17.9, EAVE_F(17.9), EDGE), a, (5.0, 1.85 - K * 5, RIDGE)], [(5.0, EAVE_B(5.0), EDGE), (18.0, EAVE_B(18.0), EDGE), a, (5.0, 1.85 - K * 5, RIDGE)],
                 [(17.9, EAVE_F(17.9), EDGE), (18.0, v0 - 0.6, EDGE), a], [(18.0, v0 - 0.6, EDGE), (u1 + 0.6, v0 - 0.6, EDGE), a], [(u1 + 0.6, v0 - 0.6, EDGE), (u1 + 0.6, v1 + 0.6, EDGE), a],
                 [(u1 + 0.6, v1 + 0.6, EDGE), (18.0, EAVE_B(18.0), EDGE), a]], **TILE)
    s0, s1 = END[0] + 5.3 - 1.35, END[0] + 5.3 + 1.35
    for line in ([(CORNER, WALL_F(CORNER)), (u0 - 0.05, WALL_F(u0 - 0.05))], [(u0, v0), (s0, v0)], [(s1, v0), (u1, v0), (u1, v1), (26.4, v1)], [(17.9, WALL_B(17.9)), (CORNER, WALL_B(CORNER))]):
        eaves(H, line, EDGE - 0.02)
    post(b, H(u0 - 0.2, v0 + 0.65), Y0 + 3.4, Y0 + EDGE - 0.2, 0.06, 6, **WHITE)
    F = S.frame(*(np.array(S.origin) + H(0, 0)), TURN)
    chimney(S, F, k * 15.3, -3.4, 14.5, 18.6)
    chimney(S, F, k * (u1 - 0.55), -6.8, 11.0, 18.4, 1.0, 1.3)


def terraces(S, P, stamp):
    b = S.main
    ring = [(-11.6, -13.7), (11.6, -13.7), (11.6, WALL_F(11.6)), (CORNER, FRONT), (-CORNER, FRONT), (-11.6, WALL_F(11.6))]
    prism(b, [P(*q) for q in ring], Y0 + 0.8, Y0 + 2.85, **FLAGS)
    for i in (1, 2):
        prism(b, P.rect(-6.4, -13.7 - 0.4 * i, 6.4, -13.6), Y0 + 0.8, Y0 + 2.85 - 0.16 * i, **PALE)
    for k in (-1, 1):
        H = Half(S, P, k)
        c, r = (16.7, -8.3), 7.3
        a = np.radians(np.linspace(-35.0, -134.0, 19))
        rim = [(c[0] + r * np.cos(t), c[1] + r * np.sin(t)) for t in a]
        floor = [H(*q) for q in rim + [(11.6, WALL_F(11.6)), (END[0], WALL_F(END[0])), (END[0], END[2]), (22.7, END[2])]]
        prism(b, floor, Y0 + 0.8, Y0 + 3.45, **FLAGS)
        for half_, lo, hi, look in ((0.17, 0.8, 4.3, BODY), (0.25, 4.3, 4.45, PALE)):
            prism(b, shapely.LineString([H(*q) for q in rim]).buffer(half_, cap_style="flat", join_style="mitre"), Y0 + lo, Y0 + hi, bottom=lo > 1, **look)
        for i in range(4):
            u = 11.6 - 0.36 * (4 - i)
            q = [H(u, -13.2), H(11.7, -13.2), H(11.7, -10.4), H(u, -10.4)]
            prism(b, q, Y0 + 2.8, Y0 + 2.85 + 0.15 * (i + 1), **PALE)
        f, at = H.face((7.2, -13.6), (11.5, -13.6))
        balustrade(f, stamp, 2.85, 0, f.L, [0.3, f.L / 2, f.L - 0.3], tall=0.9, look=SMOOTH, wide=0.24)
        hedge(b, [H(u, v) for u, v in ((22.9, -13.4), (28.8, -13.4))][:: k], Y0 + 1.9, h=1.0, w=1.1, color=(36, 52, 32))
    # Terrace over the ground floor behind, round the bow of the middle block.
    side = [(9.4, 6.5), (9.4, 10.3), (7.7, 10.3), (7.2, 12.3), (5.8, 14.6), (3.4, 16.9), (4.4, 19.2), (2.2, 19.9), (0.0, 20.1)]
    q = [P(u, v) for u, v in side] + [P(-u, v) for u, v in side[-2::-1]]
    walls(b, q, Y0 + 0.8, Y0 + 8.2, **BODY)
    deck(b, q, Y0 + 7.5, Y0 + 8.2, 0.35, FLAGS, SMOOTH, PALE)


def additions(S, P):
    """Two gabled rooms and the boiler's chimney on the east side, the small porch on the west wing's inner side."""
    b = S.main
    for v, half_, eave, ridge in ((19.9, 3.6, 8.5, 10.45), (7.6, 3.6, 8.5, 10.35)):
        F = S.frame(*(np.array(S.origin) + P(0, v)), TURN)
        pitched(b, F, 24.0, 32.6, -half_, half_, Y0 + eave, Y0 + ridge, eaves=0.55, ends=0.7, thick=0.1, roof=TILE_NEW, trim=WHITE, gable=(None, BODY))
        for f in S.faces(F.rect(24.0, -half_, 32.6, half_), Y0)[:3]:
            stonework(f, shapely.box(0, 0.5, f.L, eave), [sash(f, s, 0.95, 4.2, 6.5) for s in f.row(3.0)], 1, rough=False)
    ring = P.rect(27.0, 11.2, 31.6, 16.3)
    walls(b, ring, Y0 + 0.5, Y0 + 7.9, **BODY)
    deck(b, ring, Y0 + 7.7, Y0 + 7.9, 0.25, GRAVEL, WHITE)
    east = S.faces(ring, Y0)[1]
    for s in east.row(1.6):
        g = arch_shape(s, 1.15, 3.6, 6.7)
        east.sheet(g, 0.03, 0.0, **WHITE)
        east.pane(s - 0.45, s + 0.45, 3.7, 6.05, 0.04, (2, 4), bar=0.024, **PANES)
    prism(b, P.rect(27.5, 16.5, 29.1, 18.1), Y0 + 7.0, Y0 + 18.0, **BODY)
    prism(b, P.rect(27.35, 16.35, 29.25, 18.25), Y0 + 17.5, Y0 + 17.8, bottom=True, **SMOOTH)
    F = S.frame(*(np.array(S.origin) + P(-17.5, 15.5)), TURN)
    pitched(b, F, -1.0, 1.9, -1.5, 1.5, Y0 + 6.9, Y0 + 7.9, eaves=0.35, ends=0.35, thick=0.08, roof=TILE, trim=WHITE, gable=(None, WHITE))
    for v in (-1.15, 1.15):
        Stamp(column, 3.2, 0.17, "tuscan", 10, SMOOTH).put(b, F.at(1.5, v, Y0 + 3.7), (1, 0, 0), (0, 0, 1))
    prism(b, F.rect(0.0, -1.5, 1.9, 1.5), Y0 + 1.0, Y0 + 3.7, **PALE)
    stairs(b, F(4.1, 0), F(1.9, 0), Y0 + 2.3, Y0 + 3.7, 2.0, **PALE)


def build(S):
    P = S.frame(9116.3, -2142.0, TURN)
    S.on(Y0 + 2.2)
    stamp = Stamp(baluster)
    middle(S, P, stamp)
    for k in (1, -1):
        half(S, P, k, stamp)
    terraces(S, P, stamp)
    additions(S, P)
    ring = [(-29.8, -13.1), (-18, -13.1), (-6, PORCH - 0.5), (6, PORCH - 0.5), (18, -13.1), (29.8, -13.1), (29.8, 1.2), (33.2, 3.5), (33.2, 24), (28.4, 28), (16, 28), (16, 9.5), (10, 9.5), (4.5, 20), (-4.5, 20), (-10, 9.5), (-17, 9.5), (-17, 27.5), (-28, 27.5), (-29.8, 1.2)]
    S.place("pink-palace", "Pink Palace", "House of pink Georgia marble by Hubert T. McGee, begun in 1922 for Clarence Saunders, founder of Piggly Wiggly, who lost his fortune before it was finished. City museum since 1930.", [P(*q) for q in ring], Y0 + 2.0, Y0 + 17.4)


HALL = [(-24.3, 16.5), (-24.3, -0.4), (-27.9, -0.4), (-27.9, -12.2), (-25.2, -12.2), (-25.2, -26.0), (-22.7, -29.0), (-29.3, -35.9), (-25.2, -41.1), (-24.3, -43.3), (-24.3, -50.2), (-27.4, -51.5), (-27.4, -67.0), (-25.2, -69.5), (-25.2, -83.0),
        (10.4, -49.2), (10.4, -42.0), (13.5, -38.5), (13.5, -17.5), (14.3, -16.5), (14.3, 12.4), (21.1, 17.9), (20.8, 25.2), (12.2, 34.3), (12.4, 71.2), (-22.7, 71.8), (-22.8, 16.5)]


def museum(S):
    """The museum hall: buff brick without windows but for the frames beside the entrance under its white barrel vault."""
    M = S.frame(9180, -2170)
    b, d = S.on(Y0 + 1.0)
    ring = [M(*q) for q in HALL]
    n = len(ring)
    faces = [S.face(ring[(i + 1) % n], ring[i], Y0) for i in range(n)]  # the list runs clockwise seen from above
    if shapely.LinearRing(ring).is_ccw:
        faces = [S.face(ring[i], ring[(i + 1) % n], Y0) for i in range(n)]
    roof = 8.4
    for i, f in enumerate(faces):
        if i == 2:
            continue
        top = 9.0 if i in (0, 4, 5) else roof + 0.3
        openings = []
        if i in (0, 4):
            v = np.array([10.9, 6.9, 2.8]) if i == 0 else np.array([-14.4, -18.4, -22.3])
            s = np.abs(v - (HALL[i][1] if abs(f.at(0, 0)[2] + M(*HALL[i])[1]) < 1e-6 else HALL[i + 1][1]))
            openings = [shapely.box(x - 1.45, 3.6, x + 1.45, 7.9) for x in s]
            for q in openings:
                f.pane(q.bounds[0], q.bounds[2], 3.6, 7.9, -0.35, (3, 3), bar=0.045, frame=(120, 118, 112), glass=(28, 32, 34), blinds=0.1, use=CIVIC, level=0.006, cool=0.3)
                a, y0, c, y1 = q.buffer(0.42, join_style="mitre").bounds
                f.blocks([(a, a + 0.42, 2.9, y1), (c - 0.42, c, 2.9, y1), (a, c, y1 - 0.42, y1)], 0.14, 0.0, **FRAME_)
            f.blocks([(0, f.L, 0.5, 3.6)], 0.1, 0.0, faces="ft", **FRAME_)
        f.cut(shapely.box(0, -3.0, f.L, top), openings, 0.35, **BUFF)
        f.blocks([(0, f.L, top - 0.05, top + 0.12)], 0.06, -0.35, faces="ftb", color=(196, 194, 186), mat=PAINT)
    deck(b, ring, Y0 + roof, Y0 + roof + 0.35, 0.3, GRAVEL, BUFF)
    # Higher roof behind the entrance, the link to the house, the drum of the planetarium, machinery.
    high = [(-24.3, 16.5), (-20.5, 16.5), (-8.8, 4.5), (-8.8, -15.5), (-22.7, -29.0), (-25.2, -26.0), (-25.2, -12.2), (-24.3, -12.2), (-24.3, -0.4)]
    walls(b, [M(*q) for q in high], Y0 + roof, Y0 + 9.95, color=(150, 146, 138), mat=CLADDING)
    deck(b, [M(*q) for q in high], Y0 + 9.7, Y0 + 9.95, 0.25, GRAVEL, FRAME_)
    link = [(-34.8, 21.3), (-27.0, 21.3), (-24.5, 19.6), (-17.5, 19.6), (-16.5, 21.3), (-9.0, 21.3), (-9.0, 25.0), (-12.5, 27.5), (-24.0, 27.5), (-27.0, 25.0), (-34.8, 25.0)]
    q = [M(*p) for p in link]
    walls(b, q, Y0 + 1.0, Y0 + 11.5, **BUFF)
    deck(b, q, Y0 + 11.25, Y0 + 11.5, 0.25, GRAVEL, FRAME_)
    prism(b, [M(*p) for p in ((-29.0, 21.0), (-29.0, 17.4), (-24.3, 13.0), (-22.5, 16.5), (-22.5, 21.0))], Y0 + 1.0, Y0 + 8.1, **BUFF)
    turned(b, M(11.3, 22.6), [(6.3, Y0 + 8.4), (6.0, Y0 + 8.9), (4.8, Y0 + 9.5), (3.0, Y0 + 9.95), (1.2, Y0 + 10.15), (0.0, Y0 + 10.2)], 20, color=(168, 168, 164), mat=PAINT)
    steel = dict(color=(150, 152, 150), mat=METAL)
    for r, h in (((-9.6, 27.6, -4.4, 33.4), 12.6), ((-15.8, 1.0, -10.4, 4.4), 11.3), ((-15.8, -15.8, -10.4, -12.4), 11.5), ((5.5, 49.0, 9.0, 52.5), 9.7), ((9.0, 61.0, 12.0, 64.0), 9.9), ((-4.2, 60.0, 0.2, 66.0), 9.6)):
        prism(b, M.rect(*r), Y0 + 8.4, Y0 + h, **steel)
    b.beam(M.at(-7.0, 37.0, Y0 + 9.0), M.at(-7.0, 66.0, Y0 + 9.0), 0.9, 0.7, **steel)
    # Entrance: pairs of pale piers, a glazed arch between them, the vault running back over the lobby.
    f = faces[2]
    c, r = f.L / 2, 3.15
    w = r * 2
    f.blocks([(0, c - r, 1.0, 10.3), (c + r, f.L, 1.0, 10.3)], 0.0, -0.6, **FRAME_)
    for s in (0.0, c - r - 0.95, c + r, f.L - 0.95):
        f.blocks([(s, s + 0.95, 1.0, 10.3)], 0.45, 0.0, **FRAME_)
    arch = arch_shape(c, w, 2.7, 13.3, rise=1.75)
    f.sheet(arch_shape(c, w + 0.9, 2.7, 13.75, rise=1.95).difference(arch), 0.35, -1.0, **FRAME_)
    f.pane(c - r, c + r, 2.7, 6.0, -0.8, (6, 0), bar=0.05, frame=(150, 150, 146), glass=(24, 28, 30), blinds=0.0, use=CIVIC, level=0.02, cool=0.2)
    f.pane(c - r, c + r, 6.0, 11.55, -0.8, (6, 4), bar=0.05, frame=(150, 150, 146), glass=(24, 28, 30), blinds=0.0, use=CIVIC, level=0.012, cool=0.2)
    f.pane(c - r, c + r, 11.55, 13.3, -0.82, bar=0.0, frame=(150, 150, 146), glass=(24, 28, 30), blinds=0.0, use=CIVIC, level=0.012, cool=0.2)
    f.blocks([(c - r, c + r, 5.7, 6.0)], -0.3, -0.8, **FRAME_)
    V = S.frame(9180, -2176.3)
    vault(b, V, -27.6, -8.8, r, Y0 + 11.55, Y0 + 11.55, 1.75, 10, (False, True), 1.6, color=(222, 222, 218), mat=PAINT)
    S.place("pink-palace-hall", "Pink Palace, museum hall", "Exhibition hall built in 1976 beside the old house, with a planetarium and a giant screen theater.", ring, Y0 - 1.0, Y0 + 13.5)
    S.clear([M(*p) for p in link])
