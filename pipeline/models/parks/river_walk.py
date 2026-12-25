"""The Memphis Flyway of June 2026: a walk on leaning steel columns that swings out over the willows and ends in a loop.

Plan, heights, the northern girder and the outer columns are measured in three photographs, see ground_detail/flyway.py, which
also draws the floor of the deck close up. Read off the same pictures: thin round bars that cross between the edge and a broad
timber cap, a dark steel edge with a rusty lip, plate girders with stiffeners, columns of H section on two blocks of concrete,
broken limestone, drift logs and nest boxes below. The two bundles of columns nearer to the street are mostly hidden in them
and built after the one at the river. Lamps under the caps are a guess, and kept faint.
"""
import flyway as plan

from .kit import *

STEEL, LIP = (58, 42, 36), (112, 66, 44)
BARS, TIMBER = (38, 35, 33), (186, 156, 124)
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


def few(p, slack=0.007):
    """Which points of a line in space are needed so that it stays within `slack` metres: many in the bends, few between."""
    keep = np.zeros(len(p), bool)
    todo = [(0, len(p) - 1)]
    while todo:
        a, c = todo.pop()
        keep[[a, c]] = True
        if c - a < 2:
            continue
        t = (p[c] - p[a]) / max(np.linalg.norm(p[c] - p[a]), 1e-9)
        q = p[a + 1 : c] - p[a]
        away = np.linalg.norm(q - (q @ t)[:, None] * t, axis=1)
        if away.max() > slack or c - a > 7:
            k = a + 1 + int(away.argmax()) if away.max() > slack else (a + c) // 2
            todo += [(a, k), (k, c)]
    return np.flatnonzero(keep)


def rail(b, f, site, line, closed, lean, edge):
    """Steel edge, cap and bars along one line of caps; edge: how far the steel hangs below the deck."""
    cap, out = smooth(line, closed, 0.6)
    way = np.stack([out[:, 0], np.zeros(len(out)), -out[:, 1]], 1)
    foot = cap - out * lean
    y = plan.level(foot) - NAVD
    at = lambda p, h: np.stack([p[:, 0] - site.e, y + h - site.y, site.n - p[:, 1]], 1)
    kw = dict(closed=closed, mat=PAINT)
    c = few(at(cap, 0))
    sweep(b, at(foot, 0)[c], way[c], [(0.03, -edge), (0.03, 0.03), (-0.02, 0.03), (-0.02, -0.03)], color=STEEL, **kw)
    sweep(b, at(foot, 0)[c], way[c], [(-0.08, -edge - 0.035), (0.085, -edge - 0.035), (0.085, -edge), (0.03, -edge)], color=LIP, **kw)
    # The cap leans in, so that arms lie well on it
    corners = (-0.093, 0.026), (-0.093, -0.019), (0.093, 0.019), (0.093, 0.064)
    top = at(cap, HIGH - 0.045)[c]
    sweep(b, top, way[c], [corners[3], corners[0]], closed=closed, wide=0.72, color=TIMBER, mat=WOOD)
    sweep(b, top, way[c], corners, closed=closed, wide=0.72, color=TIMBER, mat=WOOD, ao=0.8)
    # Round bars in a zigzag, two to each point of the edge; one of them runs down over the steel to the lip
    low, high = at(foot + out * 0.045, -0.02), at(cap, HIGH - 0.03)
    if closed:
        low, high = np.concatenate([low, low[:1]]), np.concatenate([high, high[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(high, axis=0), axis=1))]
    n = int(round(s[-1] / 0.105))
    k = np.arange(n + 1) * s[-1] / n
    p, q = (np.stack([np.interp(k, s, v[:, i]) for i in range(3)], 1) for v in (low, high))
    toe = p + (p - q) * (edge - 0.02) / (HIGH - 0.01)
    kw = dict(sides=3, caps=False, color=BARS, mat=PAINT)
    for i in range(n):
        f.tube([toe[i], q[i]], 0.0105, **kw)
        f.tube([p[i + 1], q[i]], 0.0105, **kw)


def floor(b, site, area, h, below=False, **kw):
    """Flat face over an outline at the slope of the deck, h metres from its surface."""
    t = shapely.get_parts(shapely.constrained_delaunay_triangles(area))
    p = shapely.get_coordinates(t).reshape(-1, 4, 2)[:, :3].reshape(-1, 2)
    v = np.stack([p[:, 0] - site.e, plan.level(p) - NAVD + h - site.y, site.n - p[:, 1]], 1)
    tri = np.arange(len(p)).reshape(-1, 3)
    up_ = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])[:, 1] > 0
    tri = np.where((up_ == below)[:, None], tri[:, ::-1], tri)
    b.add(v, np.tile([0, -1.0 if below else 1.0, 0], (len(v), 1)), tri, uv=p - p.min(0), **kw)


def joist(b, a, c, wide, deep, thick=0.04, **kw):
    """Beam of H section between two points, its web upright."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = (c - a) / np.linalg.norm(c - a)
    side = np.cross(t, [0, 1.0, 0])
    side /= np.linalg.norm(side)
    n = np.cross(side, t)
    for o in (-1, 1):
        s = n * o * (deep - thick) / 2
        b.beam(a + s, c + s, wide, thick, up=n, **kw)
    b.beam(a, c, thick * 0.7, deep - thick * 2, up=n, **kw)


def columns(b, site):
    under = lambda e, n, h=-0.78: np.array(site.p(e, n, float(plan.level((e, n))[0]) - NAVD + h))
    kw = dict(color=STEEL, mat=PAINT)

    def block(e, n, turn, size, high):
        """Block of concrete, narrower at the top, sunk into the stones. Returns the height of its top."""
        g = ground((e, n))
        a = np.radians(turn)
        x, z = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
        ring = lambda k, y: [site.p(*(np.array([e, n]) + x * i * size[0] / 2 * k + z * j * size[1] / 2 * k), y) for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        v = [*ring(1.0, g - 0.7), *ring(0.62, g + high)]
        c = np.mean(v, 0)
        for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
            m = [v[i] for i in q]
            toward(b, m, np.mean(m, 0) - c, color=CAST, mat=CONCRETE)
        return g + high

    def column(foot, top, wide=0.58, deep=0.55):
        a, c = np.array(site.p(*foot)), np.asarray(top, float)
        t = (c - a) / np.linalg.norm(c - a)
        joist(b, a - t * 0.2, c + t * 0.12, wide, deep, **kw)
        b.beam(a - t * 0.10, a - t * 0.03, wide + 0.18, deep + 0.18, caps=True, **kw)

    # At the river
    for (e, n), high in zip(plan.PADS[2:], (1.25, 1.25)):
        block(e, n, 18, (1.9, 1.7), high)
    block(*plan.COLUMNS[0][:2], 80, (1.3, 1.2), 0.35)
    for e, n, high, e1, n1 in plan.COLUMNS:
        column((e, n, ground((e, n)) + high), under(e1, n1))
    # Under the walk
    north, south, _ = plan.girders()
    for (e, n), *heads in plan.BUNDLES:
        y = block(e, n, 90, (2.6, 1.7), 0.55)
        for x, o in zip(heads, (0.22, -0.22, 0.0)):
            p, q = (line[np.argmin(np.abs(line[:, 0] - x))] for line in (north, south))
            top = p if o > 0 else q if o < 0 else (p + q) / 2
            column((e + (0.3 if x > e else -0.3), n + o * 2, y), under(*top), 0.42, 0.42)
            if o == 0:
                h = float(plan.level(top)[0]) - NAVD - 0.50
                joist(b, site.p(*p, h), site.p(*q, h), 0.36, 0.56, ao=0.6, **kw)


def girders(b, f, site, deck):
    """Three plate girders with their stiffeners, beams across between them, and brackets out to the edges."""
    kw = dict(color=STEEL, mat=PAINT)
    lines = plan.girders()
    away = []
    for line in lines:
        d = np.gradient(line, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        out = np.stack([-d[:, 1], d[:, 0]], 1)
        away.append(out)
        y = plan.level(line) - NAVD
        path = np.stack([line[:, 0] - site.e, y - site.y, site.n - line[:, 1]], 1)
        way = np.stack([out[:, 0], np.zeros(len(out)), -out[:, 1]], 1)
        k = few(path)
        sweep(b, path[k], way[k], [(-0.016, -0.17), (-0.016, -0.75), (-0.20, -0.75), (-0.20, -0.785), (0.20, -0.785), (0.20, -0.75), (0.016, -0.75), (0.016, -0.17)], ao=0.7, **kw)
        for i in range(2, len(line), 4):
            p, q, h = line[i], out[i], y[i]
            for o in (-1, 1):
                v = [site.p(*(p + q * o * a), h + c) for a, c in ((0.016, -0.17), (0.016, -0.75), (0.19, -0.75), (0.19, -0.17))]
                quad(f, v, both=True, ao=0.6, **kw)
        for i, o in ((0, -1), (-1, 1)):
            v = [site.p(*(line[i] + out[i] * a), y[i] + c) for a, c in ((-0.20, -0.17), (-0.20, -0.785), (0.20, -0.785), (0.20, -0.17))]
            toward(b, v, np.array([d[i][0], 0, -d[i][1]]) * o, ao=0.7, **kw)
    # Beams across, at right angles to the walk; in the loop from the outer edge to the opening
    hole = shapely.Polygon(plan.VOID)
    inside = deck.buffer(-0.04)
    for line, out in zip(lines, away):
        first = line is lines[0]
        for p, o in zip(line[2::4], out[2::4]):
            rib = shapely.LineString([p - o * 4.6, p + o * 4.6]).intersection(inside)
            for g in shapely.get_parts(rib):
                if g.length < 1.0 or g.distance(shapely.Point(p)) > 0.3:
                    continue
                if not first and line is lines[1] and hole.distance(shapely.Point(p)) > 3.5:
                    continue  # the walk's beams run from edge to edge and are drawn once
                a, c = shapely.get_coordinates(g)[[0, -1]]
                h = [float(plan.level(q)[0]) - NAVD - 0.29 for q in (a, c)]
                f.beam(site.p(*a, h[0]), site.p(*c, h[1]), 0.09, 0.24, ao=0.55, **kw)
    # Where the walk forks, a deep beam on the heads of two columns
    fork = np.mean([q[3:] for q in (plan.COLUMNS[0], plan.COLUMNS[2])], 0)
    a, c = (line[np.argmin(np.linalg.norm(line - fork, axis=1))] for line in lines[:2])
    y = float(plan.level(fork)[0]) - NAVD - 0.50
    joist(b, site.p(*a, y), site.p(*c, y), 0.5, 0.56, ao=0.6, **kw)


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
        m = MeshBuilder("nest")  # a row of five boxes under one lid, on a round pole with two struts
        pine = dict(color=(150, 118, 88), mat=WOOD)
        m.tube([(0, -0.4, 0), (0, h - 0.02, 0)], [0.10, 0.08], sides=7, caps=False, color=(84, 68, 56), mat=MATTE)
        m.box((0, h + 0.09, 0), (0.64, 0.17, 0.26), **pine)
        m.box((0, h + 0.19, 0.01), (0.70, 0.025, 0.34), color=(196, 176, 150), mat=WOOD)
        for o in (-1, 1):
            m.beam((0, h - 0.42, -0.05), (o * 0.27, h + 0.01, -0.05), 0.05, 0.05, up=(0, 0, 1), **pine)
        for i in range(5):
            x = -0.25 + 0.125 * i
            quad(m, [(x + 0.042, h + 0.045, -0.131), (x - 0.042, h + 0.045, -0.131), (x - 0.042, h + 0.13, -0.131), (x + 0.042, h + 0.13, -0.131)], color=(20, 17, 15), mat=MATTE)
        place(b, m, e, n, ground((e, n)), (100, 80, 20)[k], site)


def panel(f, site):
    """Board about the birds on a stand at the rail, with a plain bird for its picture."""
    e, n, turn = plan.PANEL
    m = MeshBuilder("birds")
    dark, pale = dict(color=(44, 58, 62), mat=PAINT), dict(color=(204, 206, 196), mat=PAINT)
    for x in (-0.28, 0.28):
        m.beam((x, 0, 0), (x, 0.88, 0), 0.04, 0.04, up=(1, 0, 0), color=BARS, mat=PAINT)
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
        floor(b, site, part, -0.16, below=True, color=STEEL, mat=PAINT, ao=0.5)
    outer, inner = plan.rails()
    rail(b, f, site, outer, False, plan.LEAN, 0.15)
    rail(b, f, site, inner, True, plan.LEAN * 0.4, 0.36)
    # Posts where the rails begin at the street and where two lengths of them meet
    for line, inwards in ((plan.LEFT, 1), (plan.RIGHT, -1)):
        g = shapely.LineString(line)
        for s in (0.0, *plan.JOINTS):
            p, q = (np.array(g.interpolate(s + d).coords[0]) for d in (0.0, 0.1))
            d = (q - p) / np.linalg.norm(q - p)
            to = np.array([d[1], -d[0]]) * -inwards
            y = float(plan.level(p)[0]) - NAVD
            f.beam(site.p(*(p + to * plan.LEAN), y - 0.15), site.p(*p, y + HIGH - 0.03), 0.05 if s else 0.10, 0.025 if s else 0.05, up=(d[0], 0, -d[1]), caps=True, color=STEEL, mat=PAINT)
    girders(b, f, site, deck)
    columns(b, site)
    approach(b, site)
    clearing(b, f, site)
    panel(f, site)
    for e, n, y, de, dn in plan.lamps():
        f.box(site.p(e, n, y), (0.05, 0.022, 0.34), yaw=np.arctan2(de, dn), color=(255, 190, 120), mat=LAMP, light=0.15, prog=WITH_LAMPS)
