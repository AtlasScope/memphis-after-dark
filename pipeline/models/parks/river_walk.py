"""The Memphis Flyway of June 2026: a walk on leaning steel columns that swings out over the willows and ends in a loop.

Plan, heights and the outer columns are measured in two photographs, see ground_detail/flyway.py, which also draws the floor
of the deck close up. Read off the same pictures: pickets that lean outwards under a broad timber cap, a dark steel edge with
a rusty lip, columns as thick as a man on two blocks of concrete, broken limestone, drift logs and nest boxes below. The two
bundles of columns nearer to the street are hidden in them and built after the one at the river. Lamps under the caps are a
guess, and kept faint.
"""
import flyway as plan

from .kit import *

STEEL, LIP = (58, 42, 36), (112, 66, 44)
PICKET, TIMBER = (38, 35, 33), (150, 112, 80)
DECK, CAST = (164, 158, 148), (128, 124, 116)
HIGH = 1.07  # of the caps over the deck


def smooth(line, closed, step):
    """The measured line without the jitter of its points, at even steps, and the level way outwards (its left side) there."""
    from scipy.ndimage import gaussian_filter1d

    g = shapely.LineString(line if not closed else [*line, line[0]])
    n = int(round(g.length / step))
    p = shapely.get_coordinates(shapely.line_interpolate_point(g, np.linspace(0, g.length, n + 1)))
    q = gaussian_filter1d(p[:-1] if closed else p, 0.55 / step, axis=0, mode="wrap" if closed else "nearest")
    if not closed:
        q[0], q[-1] = p[0], p[-1]
    d = np.roll(q, -1, 0) - np.roll(q, 1, 0) if closed else np.gradient(q, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    return q, np.stack([-d[:, 1], d[:, 0]], 1)


def rail(b, f, site, line, closed, lean):
    """Steel edge, cap and pickets along one line of caps."""
    cap, out = smooth(line, closed, 0.9)
    way = np.stack([out[:, 0], np.zeros(len(out)), -out[:, 1]], 1)
    foot = cap - out * lean
    y = plan.level(foot) - NAVD
    at = lambda p, h: np.stack([p[:, 0] - site.e, y + h - site.y, site.n - p[:, 1]], 1)
    kw = dict(closed=closed, mat=PAINT)
    sweep(b, at(foot, 0), way, [(0.03, -0.35), (0.03, 0.06), (-0.02, 0.06), (-0.02, -0.03)], color=STEEL, **kw)
    sweep(b, at(foot, 0), way, [(-0.12, -0.41), (0.09, -0.41), (0.09, -0.35), (0.03, -0.35)], color=LIP, **kw)
    # The cap leans in, so that arms lie well on it
    a, c, d, e = (-0.088, -0.019), (0.088, 0.019), (0.088, 0.064), (-0.088, 0.026)
    top = at(cap, HIGH - 0.045)
    sweep(b, top, way, [d, e], closed=closed, wide=0.72, color=TIMBER, mat=WOOD)
    sweep(b, top, way, [e, a, c, d], closed=closed, wide=0.72, color=TIMBER, mat=WOOD, ao=0.8)
    # Pickets, and a stouter one every seventh pace
    low, high = at(foot, 0.05), at(cap, HIGH - 0.05)
    if closed:
        low, high = np.concatenate([low, low[:1]]), np.concatenate([high, high[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(high, axis=0), axis=1))]
    n = int(round(s[-1] / 0.112))
    for k in range(n + (0 if closed else 1)):
        t = s[-1] * k / n
        p, q = (np.array([np.interp(t, s, v[:, i]) for i in range(3)]) for v in (low, high))
        i = min(int(np.searchsorted(s, t, side="right")) - 1, len(s) - 2)
        stout = k % 21 == 0
        f.beam(p, q, 0.066 if stout else 0.044, 0.030 if stout else 0.012, up=high[i + 1] - high[i], color=PICKET, mat=PAINT)


def floor(b, site, area, h, below=False, **kw):
    """Flat face over an outline at the slope of the deck, h metres from its surface."""
    t = shapely.get_parts(shapely.constrained_delaunay_triangles(area))
    p = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
    v = np.stack([p[:, 0] - site.e, plan.level(p) - NAVD + h - site.y, site.n - p[:, 1]], 1)
    tri = np.arange(len(p)).reshape(-1, 3)
    up_ = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])[:, 1] > 0
    tri = np.where((up_ == below)[:, None], tri[:, ::-1], tri)
    b.add(v, np.tile([0, -1.0 if below else 1.0, 0], (len(v), 1)), tri, uv=p - p.min(0), **kw)


def columns(b, site):
    under = lambda e, n, h=-0.40: np.array(site.p(e, n, float(plan.level((e, n))[0]) - NAVD + h))
    kw = dict(color=STEEL, mat=PAINT)

    def block(e, n, turn, size, high):
        """Block of concrete, narrower at the top, sunk into the stones. Returns the middle of its top."""
        g = ground((e, n))
        a = np.radians(turn)
        x, z = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
        ring = lambda k, y: [site.p(*(np.array([e, n]) + x * i * size[0] / 2 * k + z * j * size[1] / 2 * k), y) for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        v = [*ring(1.0, g - 0.7), *ring(0.62, g + high)]
        c = np.mean(v, 0)
        for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
            m = [v[i] for i in q]
            toward(b, m, np.mean(m, 0) - c, color=CAST, mat=CONCRETE)
        return e, n, g + high

    def column(foot, top, w=0.44, d=0.58):
        a, c = np.array(site.p(*foot)), np.asarray(top, float)
        t = (c - a) / np.linalg.norm(c - a)
        b.beam(a - t * 0.25, c + t * 0.1, w, d, **kw)
        b.beam(a - t * 0.10, a - t * 0.02, w + 0.24, d + 0.24, caps=True, **kw)

    # At the river: one upright and three that lean, from two blocks
    south, north = plan.PADS[2], plan.PADS[3]
    e, n, y = block(*south, 18, (1.9, 1.7), 1.25)
    column((e + 0.2, n - 0.45, y), under(-681.5, -1475.6), 0.5, 0.5)
    column((e, n + 0.35, y), under(-683.5, -1463.3))
    e, n, y = block(*north, 18, (1.9, 1.7), 1.25)
    column((e + 0.2, n - 0.3, y), under(-672.7, -1474.4))
    column((e - 0.3, n - 0.2, y), under(-686.3, -1473.6))
    # Under the walk: two towards the street, one towards the river
    for (e, n), back, ahead in ((plan.PADS[0], 2.4, 5.4), (plan.PADS[1], 4.6, 5.2)):
        x, z, y = block(e, n, 90, (2.6, 1.5), 0.55)
        mid = lambda q: np.interp(-q, [-p[0] for p in plan.LEFT], [p[1] for p in plan.LEFT]) / 2 + np.interp(-q, [-p[0] for p in plan.RIGHT], [p[1] for p in plan.RIGHT]) / 2
        for s in (-1, 1):
            column((x + 0.3, z + 0.35 * s, y), under(e + back, mid(e + back) + 1.05 * s), 0.38, 0.44)
        column((x - 0.4, z, y), under(e - ahead, mid(e - ahead), -0.86), 0.38, 0.44)


def girders(b, site, deck):
    """Closed steel girder below the middle of the walk and round the loop, with ribs that carry the edges."""
    left, right = np.array(plan.LEFT), np.array(plan.RIGHT)
    k = (left[:, 0] > -670) & (right[:, 0] > -668.5)
    walk, away = smooth((left[k] + right[k]) / 2, False, 1.6)
    loop = shapely.Polygon(plan.VOID).buffer(1.75, quad_segs=5)
    ring = shapely.get_coordinates(shapely.orient_polygons(loop.simplify(0.05)).exterior)[:-1]
    ring, over = smooth(ring, True, 1.6)
    box = [(-0.62, -0.30), (-0.46, -0.92), (0.46, -0.92), (0.62, -0.30)]
    for line, out, closed in ((walk, away, False), (ring, over, True)):
        y = plan.level(line) - NAVD
        path = np.stack([line[:, 0] - site.e, y - site.y, site.n - line[:, 1]], 1)
        sweep(b, path, np.stack([out[:, 0], np.zeros(len(out)), -out[:, 1]], 1), box, closed=closed, color=STEEL, mat=PAINT, ao=0.62)
        for p, o, h in zip(line[::2], out[::2], y[::2]):
            rib = shapely.LineString([p - o * 3.4, p + o * 3.4]).intersection(deck.buffer(-0.05))
            for g in shapely.get_parts(rib):
                if g.length > 1.2 and g.distance(shapely.Point(p)) < 0.4:
                    a, c = shapely.get_coordinates(g)[[0, -1]]
                    b.beam(site.p(*a, h - 0.44), site.p(*c, h - 0.44), 0.10, 0.22, color=STEEL, mat=PAINT, ao=0.55)


def approach(b, site):
    """The floor runs on over a low wall to the path along the street: here its core and sides, the surface is in the ground sheet."""
    ring = plan.APPROACH
    y = lambda p: plan.approach_level(np.asarray(p, float), ground)
    g = shapely.Polygon(ring)
    for c in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.segmentize(g, 1.1))):
        p = shapely.get_coordinates(c)[:3]
        toward(b, [site.p(*q, h - 0.03) for q, h in zip(p, y(p))], (0, 1, 0), color=DECK, mat=CONCRETE)
    for a, c in ((ring[0], ring[3]), (ring[1], ring[2])):
        p = np.linspace(a, c, 5)
        h, low = y(p), ground(p) - 0.4
        for i in range(4):
            toward(b, [site.p(*p[i], low[i]), site.p(*p[i + 1], low[i + 1]), site.p(*p[i + 1], h[i + 1] + 0.005), site.p(*p[i], h[i] + 0.005)], (0, 0, 1 if a is ring[0] else -1), color=CAST, mat=CONCRETE)


def clearing(b, f, site):
    """What lies and stands under the walk: stone, trunks for the birds, posts with nest boxes."""
    for k, ring in enumerate(plan.STONES):
        rubble(f, site, shapely.Polygon(ring).buffer(-0.15), 2.6, 612 + k, low=0.13, high=0.34, colors=[(176, 175, 171), (156, 156, 154), (188, 184, 176), (140, 142, 144)])
    bark = [(98, 86, 74), (116, 104, 92), (84, 74, 64)]
    for k, (e0, n0, e1, n1, r) in enumerate(plan.LOGS):
        t = np.linspace(0, 1, 4)[:, None]
        p = np.array([e0, n0]) * (1 - t) + np.array([e1, n1]) * t
        p[1:3] += np.random.default_rng(k).normal(0, 0.12, (2, 2))
        timber(b, [site.on(*q, r * w * 0.8) for q, w in zip(p, (1.0, 0.95, 0.85, 0.7))], [r, r * 0.94, r * 0.82, r * 0.62], color=bark[k % 3], seed=k)
    for k, (e, n, h) in enumerate(plan.SNAGS):
        lean = np.random.default_rng(40 + k).normal(0, 0.10, 2) * h / 3
        timber(b, [site.on(e, n, -0.5), site.on(e + lean[0] * 0.5, n + lean[1] * 0.5, h * 0.55), site.on(e + lean[0], n + lean[1], h)], [0.17, 0.14, 0.09], color=bark[(k + 1) % 3], seed=30 + k)
    for k, (e, n, h) in enumerate(plan.BOXES):
        m = MeshBuilder("nest")
        m.box((0, h / 2 - 0.4, 0), (0.13, h, 0.13), skip=("-y",), color=(74, 60, 50), mat=PAINT)
        m.box((0, h - 0.02, 0), (0.44, 0.46, 0.36), color=(142, 112, 84), mat=WOOD)
        m.beam((0, h + 0.31, 0.32), (0, h + 0.20, -0.32), 0.64, 0.035, caps=True, color=(118, 96, 74), mat=WOOD)
        m.tube([(0, h + 0.05, -0.181), (0, h + 0.05, -0.186)], 0.045, sides=8, color=(18, 16, 15), mat=MATTE)
        place(b, m, e, n, ground((e, n)), 70 + 95 * k, site)


def panel(f, site):
    """Board about the birds on a stand at the rail, with a plain bird for its picture."""
    e, n, turn = plan.PANEL
    m = MeshBuilder("birds")
    dark, pale = dict(color=(44, 58, 62), mat=PAINT), dict(color=(204, 206, 196), mat=PAINT)
    for x in (-0.28, 0.28):
        m.beam((x, 0, 0), (x, 0.88, 0), 0.04, 0.04, up=(1, 0, 0), color=PICKET, mat=PAINT)
    P = lambda x, v, lift=0.0: (x, 0.95 + v * 0.55 + lift * 0.83, -v * 0.83 + lift * 0.55)
    quad(m, [P(-0.42, -0.26), P(0.42, -0.26), P(0.42, 0.26), P(-0.42, 0.26)], both=True, **dark)
    for shape in ([(-0.34, 0.02), (-0.18, 0.09), (-0.10, 0.05), (-0.14, 0.0)], [(-0.10, 0.05), (0.02, 0.19), (0.0, 0.04), (-0.05, -0.03)], [(-0.14, 0.0), (-0.05, -0.03), (0.06, 0.0), (0.0, 0.04)], [(0.0, 0.04), (0.06, 0.0), (0.12, 0.05), (0.08, 0.07)]):
        toward(m, [P(x, v, 0.004) for x, v in shape], (0, 0.83, 0.55), **pale)
    for k in range(4):
        x1 = 0.36 - 0.07 * (k % 2)
        quad(m, [P(0.16, -0.10 - 0.035 * k, 0.004), P(x1, -0.10 - 0.035 * k, 0.004), P(x1, -0.085 - 0.035 * k, 0.004), P(0.16, -0.085 - 0.035 * k, 0.004)], **pale)
    place(f, m, e, n, float(plan.level((e, n))[0]) - NAVD, turn, site)


def flyway(b, f, site):
    deck = plan.deck()
    street, river = (shapely.intersection(deck, shapely.box(w, -1500, e, -1440)) for w, e in ((-664.4, -600), (-720, -664.4)))
    for part in (street, river):
        floor(b, site, part, -0.03, color=DECK, mat=CONCRETE)
        floor(b, site, part, -0.32, below=True, color=STEEL, mat=PAINT, ao=0.5)
    outer, inner = plan.rails()
    rail(b, f, site, outer, False, plan.LEAN)
    rail(b, f, site, inner, True, plan.LEAN * 0.4)
    # Where the rails begin at the street
    for p, q in ((plan.LEFT[0], plan.LEFT[1]), (plan.RIGHT[0], plan.RIGHT[1])):
        y = float(plan.level(p)[0]) - NAVD
        inwards = 1 if p is plan.LEFT[0] else -1
        f.beam(site.p(p[0], p[1] + inwards * plan.LEAN, y - 0.35), site.p(*p, y + HIGH - 0.03), 0.10, 0.05, up=(1, 0, 0), caps=True, color=STEEL, mat=PAINT)
    girders(b, site, deck)
    columns(b, site)
    approach(b, site)
    clearing(b, f, site)
    panel(f, site)
    for e, n, y, de, dn in plan.lamps():
        f.box(site.p(e, n, y), (0.05, 0.022, 0.34), yaw=np.arctan2(de, dn), color=(255, 198, 134), mat=LAMP, light=0.9, prog=WITH_LAMPS)
