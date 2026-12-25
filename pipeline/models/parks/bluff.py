"""On and under the bluff south of the park: the Memphis Flyway of 2026, the arched footbridge, Ashburn-Coppock, Martyrs Park.

The Flyway is younger than every survey: its line comes from OpenStreetMap, its shape from photographs, its height from the
street it starts at and the grade a wheelchair can take. The footbridge and the overlook are in the aerial picture.
"""
from .figures import bronze
from .kit import *
from .play import handrail, spline, stand, wood_fence
import tom_lee  # noqa: E402

CORTEN, CORTEN_DARK = (92, 62, 48), (58, 42, 36)
PICKET = (40, 38, 36)
RAILWOOD = (150, 112, 80)
LIMESTONE, CAP = (152, 142, 122), (118, 112, 103)
FENCE = (34, 34, 34)


def offset(line, d):
    """The same line moved d metres to the right, point by point."""
    p = np.asarray(line, float)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    return p + np.stack([t[:, 1], -t[:, 0]], 1) * d


def picket_rail(b, f, site, line, ys, out, h=1.12, lean=0.22):
    """Pickets that lean outwards under a broad timber rail, over a deep steel edge. out: +1 when outside is to the right."""
    p = np.asarray(line, float)
    ys = np.asarray(ys, float)
    q = offset(p, out * lean)
    e = offset(p, out * 0.05)
    n = len(p)
    P = lambda a, i, y: np.array(site.p(a[i][0], a[i][1], y))
    way = lambda i: np.array([q[i][0] - p[i][0], 0, -(q[i][1] - p[i][1])])
    for i in range(n - 1):
        v = [P(e, i, ys[i] - 0.62), P(e, i + 1, ys[i + 1] - 0.62), P(e, i + 1, ys[i + 1] + 0.12), P(e, i, ys[i] + 0.12)]
        m = np.cross(v[1] - v[0], v[2] - v[0])
        quad(b, v if np.dot(m, way(i)) > 0 else v[::-1], color=CORTEN, mat=PAINT)
        w = [P(p, i, ys[i]), P(p, i + 1, ys[i + 1]), P(p, i + 1, ys[i + 1] + 0.12), P(p, i, ys[i] + 0.12)]
        m = np.cross(w[1] - w[0], w[2] - w[0])
        quad(b, w[::-1] if np.dot(m, way(i)) > 0 else w, color=CORTEN, mat=PAINT)
        a, c = P(q, i, ys[i] + h), P(q, i + 1, ys[i + 1] + h)
        b.beam(tuple(a), tuple(c), 0.27, 0.065, color=RAILWOOD, mat=WOOD)
        L = np.linalg.norm(c - a)
        k = max(1, int(round(L / 0.125)))
        for j in range(k):
            t = (j + 0.5) / k
            lo, hi = P(p, i, ys[i] + 0.1) * (1 - t) + P(p, i + 1, ys[i + 1] + 0.1) * t, a * (1 - t) + c * t
            f.beam(tuple(lo), tuple(hi - [0, 0.03, 0]), 0.017, 0.04, up=tuple(c - a), color=PICKET, mat=PAINT)
    return q


# Middle of the walk from the street to the loop, and the outline and opening of the loop, metres east and north
WALK = [(-612.0, -1457.7), (-615.6, -1455.3), (-619.8, -1453.3), (-627.6, -1452.0), (-635.6, -1451.4), (-642.6, -1449.6), (-649.2, -1445.9), (-654.6, -1441.8)]
LOOP = [(-655.3, -1444.3), (-662.7, -1448.1), (-670.4, -1448.1), (-676.1, -1445.4), (-677.2, -1439.7), (-676.1, -1434.7), (-670.9, -1432.0), (-663.4, -1431.0), (-658.4, -1432.7), (-654.3, -1436.5)]
START, END = 77.66, 75.7  # NAVD88 heights of the deck: a hand above the path it leaves, level round the loop


def flyway(b, f, site):
    line = spline(WALK, 34)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    y = START + (END - START) * np.clip(s / s[-1], 0, 1) - NAVD
    half = 1.95
    end = END - NAVD
    loop = shapely.Polygon(LOOP).buffer(2.5, quad_segs=6)
    loop = loop.buffer(6).buffer(-6)
    hole = shapely.Polygon([(-660.6, -1442.6), (-672.6, -1443.4), (-672.4, -1438.6), (-664.6, -1435.0)]).buffer(-0.8).buffer(0.8, quad_segs=4)
    # Deck of the walk, then the loop
    l, r = offset(line, -half), offset(line, half)
    tone = (164, 158, 148)
    for i in range(len(line) - 1):
        P = lambda a, k, d=0.0: site.p(*a[k], y[k] + d)
        quad(b, [P(l, i), P(r, i), P(r, i + 1), P(l, i + 1)], uv=[(0, s[i]), (2 * half, s[i]), (2 * half, s[i + 1]), (0, s[i + 1])], color=tone, mat=CONCRETE)
        quad(b, [P(l, i + 1, -0.6), P(r, i + 1, -0.6), P(r, i, -0.6), P(l, i, -0.6)], color=CORTEN_DARK, mat=PAINT, ao=0.5)
    walk = shapely.Polygon(np.concatenate([l, r[::-1]])).buffer(0)
    deck = loop.difference(hole)
    local = shapely.affinity.translate(deck, -site.e, -site.n)
    b.prism(local, end - 0.60 - site.y, end + 0.004 - site.y, bottom=True, color=tone, mat=CONCRETE)
    # Rails: both sides of the walk until it meets the loop, round the loop, round the opening
    for side, edge in ((-1, l), (1, r)):
        keep = [i for i in range(len(edge)) if not loop.buffer(-0.02).contains(shapely.Point(edge[i]))]
        picket_rail(b, f, site, edge[keep], y[keep], side)
    ring = shapely.get_coordinates(shapely.segmentize(loop.simplify(0.05).exterior, 1.6))
    if loop.exterior.is_ccw:
        ring = ring[::-1]
    far = [not walk.buffer(0.05).contains(shapely.Point(p)) for p in ring[:-1]]
    first = next(i for i in range(len(far)) if far[i] and not far[i - 1])
    run_ = []
    for k in range(len(far)):
        i = (first + k) % len(far)
        if not far[i]:
            break
        run_.append(ring[i])
    picket_rail(b, f, site, run_, np.full(len(run_), end), -1)  # clockwise ring: outside is to the left
    inner = shapely.get_coordinates(shapely.segmentize(hole.exterior, 1.4))
    if not hole.exterior.is_ccw:
        inner = inner[::-1]
    picket_rail(b, f, site, inner, np.full(len(inner), end), 1, lean=0.10)
    # Raking props in pairs and the ribs over them
    def prop(p, tops, r=0.17):
        g = site.on(*p, -0.6)
        for q, h in tops:
            b.tube([g, site.p(*q, h - 0.55)], r, sides=8, caps=False, color=CORTEN_DARK, mat=PAINT)
    for t in (0.30, 0.52, 0.74):
        i = int(t * (len(line) - 1))
        prop(line[i], [(l[i], y[i]), (r[i], y[i]), (line[max(i - 4, 0)], y[max(i - 4, 0)]), (line[min(i + 4, len(line) - 1)], y[min(i + 4, len(line) - 1)])])
    prop((-657.0, -1443.0), [((-655.2, -1446.2), end), ((-655.6, -1437.6), end), ((-662.4, -1447.4), end)], 0.20)
    prop((-668.6, -1441.4), [((-675.6, -1446.6), end), ((-677.8, -1437.4), end), ((-668.6, -1448.8), end), ((-671.2, -1430.8), end)], 0.22)
    prop((-663.6, -1436.4), [((-660.0, -1431.2), end), ((-666.4, -1430.2), end), ((-657.0, -1434.6), end)], 0.20)
    # Warm lamps let into the edge, one every few metres
    for a, k in ((l, 1), (r, -1)):
        for i in range(2, len(line) - 4, 4):
            x, yy, z = site.p(*(a[i] + (line[i] - a[i]) * 0.02), y[i] + 0.10)
            b.box((x, yy, z), (0.10, 0.05, 0.10), color=(255, 206, 150), mat=LAMP, light=1.6, prog=WITH_LAMPS)
    # A threshold of concrete lets the walk down to the path along the street
    a, c = np.array([(-609.9, -1459.1)]), np.array(line[0])
    d = (c - a[0]) / np.linalg.norm(c - a[0])
    n = np.array([d[1], -d[0]]) * (half + 0.1)
    low = ground(a[0]) + 0.05
    quad(b, [site.p(*(a[0] - n), low), site.p(*(a[0] + n), low), site.p(*(c + n), y[0]), site.p(*(c - n), y[0])], color=tone, mat=CONCRETE)
    for s_ in (-1, 1):
        q = [a[0] + n * s_, c + n * s_]
        toward(b, [site.p(*q[0], low - 0.6), site.p(*q[1], y[0] - 0.8), site.p(*q[1], y[0]), site.p(*q[0], low)], (n[0] * s_, 0, -n[1] * s_), color=tone, mat=CONCRETE)
    # Bed of pale broken stone and drift logs in the clearing below
    rng = np.random.default_rng(612)
    bed = shapely.Polygon(tom_lee.FLYWAY_BED)
    rubble(f, site, bed, 7.0, 612, low=0.10, high=0.26, colors=[(168, 166, 160), (150, 148, 144), (178, 175, 168)])
    for e, n, turn, length in ((-637.0, -1439.0, 20, 5.2), (-629.4, -1440.6, 74, 4.4), (-645.6, -1439.6, 118, 6.0), (-623.0, -1444.0, 150, 3.4), (-641.8, -1436.4, 95, 4.6), (-649.6, -1450.6, 48, 5.6), (-633.4, -1436.8, 8, 3.8)):
        d = np.array([np.sin(np.radians(turn)), np.cos(np.radians(turn))]) * length / 2
        b.tube([site.on(e - d[0], n - d[1], 0.16), site.on(e, n, 0.17), site.on(e + d[0], n + d[1], 0.13)], [0.25, 0.21, 0.13], sides=7, color=(78, 66, 56), mat=WOOD)


def acorn(b, x, y, z, k=1.0, color=(38, 36, 34)):
    """Globe in the shape of an acorn on a short neck, as along the bluff."""
    b.lathe([(0.07 * k, 0.0), (0.05 * k, 0.12 * k), (0.12 * k, 0.17 * k)], center=(x, y, z), sides=8, color=color, mat=PAINT)
    b.lathe([(0.11 * k, 0.17 * k), (0.21 * k, 0.36 * k), (0.19 * k, 0.58 * k), (0.07 * k, 0.78 * k), (0.0, 0.84 * k)], center=(x, y, z), sides=10, color=(255, 192, 104), mat=LAMP, light=3.0, prog=WITH_LAMPS)


def footbridge(b, f, site):
    """Steel bridge of the Bluff Walk over Riverside Drive: arched deck, high mesh sides held apart by beams overhead, a row of globes on each."""
    a, c = np.array([-637.1, -1536.9]), np.array([-602.2, -1540.5])
    L = float(np.linalg.norm(c - a))
    d = (c - a) / L
    s = np.array([d[1], -d[0]])
    n = 14
    t = np.linspace(0, 1, n + 1)
    y = np.interp(t, [0, 1], [85.85, 85.65]) + 0.85 * (1 - (2 * t - 1) ** 2) - NAVD
    w, lean, high = 1.68, 0.20, 3.05  # the lidar meets the beams overhead 3 m above the deck, 3.8 m wide
    P = lambda k, o, h: site.p(*(a + d * L * t[k] + s * o), y[k] + h)
    dark = dict(color=(52, 44, 38), mat=PAINT)
    for k in range(n):
        quad(b, [P(k, -w, 0), P(k, w, 0), P(k + 1, w, 0), P(k + 1, -w, 0)], uv=[(L * t[k], 0), (L * t[k], 2 * w), (L * t[k + 1], 2 * w), (L * t[k + 1], 0)], color=(150, 142, 128), mat=CONCRETE)
        quad(b, [P(k + 1, -w, -0.34), P(k + 1, w, -0.34), P(k, w, -0.34), P(k, -w, -0.34)], color=(40, 34, 30), mat=PAINT, ao=0.5)
        for o in (-1, 1):
            e = [P(k, o * (w + 0.05), -0.42), P(k + 1, o * (w + 0.05), -0.42), P(k + 1, o * (w + 0.05), 0.12), P(k, o * (w + 0.05), 0.12)]
            quad(b, e if o > 0 else e[::-1], both=True, **dark)
            # Mesh between the posts, rails to hold on to, and the top beam
            v = [P(k, o * w, 0.15), P(k + 1, o * w, 0.15), P(k + 1, o * (w + lean), high), P(k, o * (w + lean), high)]
            quad(b, v, both=True, uv=[(6 * t[k], 0), (6 * t[k + 1], 0), (6 * t[k + 1], 6), (6 * t[k], 6)], color=(74, 66, 58), mat=LATTICE)
            b.beam(P(k, o * (w + lean), high), P(k + 1, o * (w + lean), high), 0.12, 0.12, **dark)
            for h in (0.78, 0.98):
                b.beam(P(k, o * (w - 0.10), h), P(k + 1, o * (w - 0.10), h), 0.05, 0.05, **dark)
    for k in range(0, n + 1):
        for o in (-1, 1):
            b.beam(P(k, o * w, -0.1), P(k, o * (w + lean), high + 0.05), 0.11, 0.11, up=(d[0], 0, -d[1]), **dark)
            if k % 4 != 2:
                acorn(b, *P(k, o * (w + lean), high + 0.05), 0.9)
        b.beam(P(k, -(w + lean), high), P(k, w + lean, high), 0.16 if k in (0, n) else 0.09, 0.16 if k in (0, n) else 0.11, up=(0, 1, 0), **dark)
    # Arch below, from the foot of the bank on either side of the road
    for o in (-1, 1):
        pts = []
        for q in np.linspace(0.10, 0.80, 12):
            u = (q - 0.10) / 0.70
            h = np.interp(q, t, y) - 0.5 - 2.7 * (2 * u - 1) ** 4
            pts.append(site.p(*(a + d * L * q + s * o * (w - 0.1)), h))
        for p, q in zip(pts, pts[1:]):
            b.beam(p, q, 0.22, 0.34, **dark)
        for q in np.linspace(0.12, 0.78, 9):
            i = (q - 0.10) / 0.70
            h = np.interp(q, t, y)
            b.beam(site.p(*(a + d * L * q + s * o * (w - 0.1)), h - 0.55 - 2.7 * (2 * i - 1) ** 4), site.p(*(a + d * L * q + s * o * (w - 0.1)), h - 0.35), 0.12, 0.12, up=(1, 0, 0), **dark)
    # Approaches of concrete, a little above the ground at either end
    for end, way, far, level in ((0, -1, 5.6, 85.30), (n, 1, 3.4, 85.52)):
        m0 = a + d * L * t[end]
        m1 = m0 + d * way * far
        e0, e1 = [(site.p(*(m0 - s * 1.7), y[end]), site.p(*(m0 + s * 1.7), y[end])), (site.p(*(m1 - s * 1.7), level - NAVD), site.p(*(m1 + s * 1.7), level - NAVD))]
        v = [e0[0], e0[1], e1[1], e1[0]]
        quad(b, v if way > 0 else v[::-1], color=(150, 142, 128), mat=CONCRETE)
        for o, (p0, p1) in enumerate(zip(e0, e1)):
            q = [p0, p1, (p1[0], p1[1] - 1.6, p1[2]), (p0[0], p0[1] - 1.6, p0[2])]
            quad(b, q, both=True, color=(150, 142, 130), mat=CONCRETE)
    # Piers and low wings of squared limestone at both ends
    for end, back in ((0, -1), (n, 1)):
        for o in (-1, 1):
            m = a + d * L * t[end] + s * o * (w + 0.55) + d * back * 0.1
            turn = float(np.degrees(np.arctan2(d[0], d[1])))
            x, yy, z = site.p(*m, y[end] - 0.3)
            for hgt, size in ((0.0, 0.95), (1.5, 0.82)):
                b.box((x, yy - 0.4 + hgt * 0.5 + 0.55, z), (size, 1.9 if hgt == 0 else 1.1, size), yaw=np.radians(turn), color=LIMESTONE, mat=STONE)
            b.box((x, yy + 1.42, z), (1.04, 0.12, 1.04), yaw=np.radians(turn), color=CAP, mat=STONE)
            q = m + s * o * 1.6 + d * back * 0.4
            x, yy, z = site.p(*q, y[end] - 0.1)
            b.box((x, yy, z), (0.46, 1.1, 2.4), yaw=np.radians(turn) + np.pi / 2, color=LIMESTONE, mat=STONE)
            b.box((x, yy + 0.6, z), (0.56, 0.11, 2.5), yaw=np.radians(turn) + np.pi / 2, color=CAP, mat=STONE)


def stone_wall(b, site, line, y0, y1, thick=0.46, seed=1, closed=False):
    """Wall of squared limestone of many sizes under a darker cap, drawn stone by stone on both faces."""
    rng = np.random.default_rng(seed)
    p = np.asarray(line, float)
    if closed:
        p = np.concatenate([p, p[:1]])
    for a, c in zip(p, p[1:]):
        L = float(np.linalg.norm(c - a))
        d = (c - a) / L
        o = np.array([d[1], -d[0]]) * thick / 2
        turn = np.arctan2(d[0], d[1])
        x, yy, z = site.p(*((a + c) / 2), (y0 + y1) / 2)
        b.box((x, yy, z), (thick - 0.05, y1 - y0, L + thick * 0.6), yaw=turn, color=np.array(LIMESTONE) * 0.62, mat=STONE)
        b.box((site.p(*((a + c) / 2), 0)[0], y1 - site.y + 0.05, z), (thick + 0.12, 0.10, L + thick * 0.9), yaw=turn, color=CAP, mat=STONE)
        for side in (-1, 1):
            h = max(y0, y1 - 1.35)
            while h < y1 - 0.05:
                hh = min(rng.choice([0.16, 0.24, 0.31]), y1 - h)
                u = 0.0
                while u < L - 0.05:
                    uu = min(u + rng.uniform(0.28, 0.72), L)
                    if L - uu < 0.2:
                        uu = L
                    g, r = 0.012, rng.uniform(0.0, 0.025)
                    A, B = a + d * (u + g) + o * side * (1 + r * 4), a + d * (uu - g) + o * side * (1 + r * 4)
                    v = [site.p(*A, h + g), site.p(*B, h + g), site.p(*B, h + hh - g), site.p(*A, h + hh - g)]
                    if side < 0:
                        v = v[::-1]
                    m = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
                    if np.dot(m, [o[0] * side, 0, -o[1] * side]) < 0:
                        v = v[::-1]
                    quad(b, v, color=np.clip(np.array(LIMESTONE) * rng.uniform(0.82, 1.14) * (1, rng.uniform(0.97, 1.0), rng.uniform(0.9, 1.0)), 0, 255), mat=MATTE)
                    u = uu
                h += hh


def overlook(b, f, site):
    """Ashburn-Coppock: many-sided stone terrace on the edge of the bluff, floor of brown exposed concrete."""
    floor = 84.0 - NAVD
    ring = [(-644.2, -1510.4), (-643.4, -1507.3), (-637.6, -1501.4), (-633.4, -1502.6), (-632.5, -1507.4), (-634.4, -1511.4), (-638.2, -1513.6)]
    g = shapely.Polygon(ring + [(-640.6, -1514.8)])
    b.prism(shapely.affinity.translate(g, -site.e, -site.n), floor - 3.0 - site.y, floor + 0.35 - site.y, color=(118, 100, 84), mat=CONCRETE)
    stone_wall(b, site, ring, floor - 0.2, floor + 1.45, seed=5)
    stone_wall(b, site, [(-640.4, -1511.0), (-638.0, -1509.6), (-636.2, -1506.0)], floor, floor + 1.1, seed=6)
    m = MeshBuilder("sign")
    m.lathe([(0.0, 0.0), (0.42, 0.0), (0.42, 0.06), (0.0, 0.06)], sides=14, color=(150, 146, 138), mat=CONCRETE)
    t = np.linspace(0, 2 * np.pi, 21)[:-1]
    oval = np.stack([np.cos(t) * 0.17, np.sin(t) * 0.70 + 0.76], 1)
    m.prism(shapely.Polygon(oval), 0, 0.05, bottom=True, color=(132, 62, 76), mat=PAINT)
    post = MeshBuilder("post")
    post.merge(m)
    b2 = MeshBuilder("sign2")
    b2.lathe([(0.0, 0.0), (0.42, 0.0), (0.42, 0.06), (0.0, 0.06)], sides=14, color=(150, 146, 138), mat=CONCRETE)
    front = [(x, yy + 0.04) for x, yy in oval]
    for z, sgn in ((0.03, 1), (-0.03, -1)):
        pts = np.array([(x, yy, z) for x, yy in front])
        tri = [(0, i, i + 1) for i in range(1, len(pts) - 1)]
        b2.add(pts, np.tile([0, 0, sgn], (len(pts), 1)), tri if sgn > 0 else [q[::-1] for q in tri], color=(132, 62, 76), mat=PAINT)
    for i in range(len(front)):
        j = (i + 1) % len(front)
        quad(b2, [(*front[i], 0.03), (*front[i], -0.03), (*front[j], -0.03), (*front[j], 0.03)], color=(112, 52, 64), mat=PAINT)
    boards = MeshBuilder("boards")
    for word, x, yy, ang, wide in (("ASHBURN", -0.25, 1.98, -14, 1.55), ("-COPPOCK", 0.12, 1.60, 7, 1.62), ("PARK", 0.62, 1.22, -24, 0.86)):
        a = np.radians(ang)
        r, u = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
        c = np.array([x, yy, 0.045])
        v = [c - r * wide / 2 - u * 0.19, c + r * wide / 2 - u * 0.19, c + r * wide / 2 + u * 0.19, c - r * wide / 2 + u * 0.19]
        quad(boards, v, both=True, color=(222, 221, 216), mat=PAINT)
        boards.text(word, tuple(c - u * 0.10 + [0, 0, 0.004]), right=tuple(r), up=tuple(u), cap=0.205, font="archivo-black", align="center", depth=0.004, color=(20, 20, 22), mat=PAINT)
        boards.text(word, tuple(c - u * 0.10 - [0, 0, 0.004]), right=tuple(-r), up=tuple(u), cap=0.205, font="archivo-black", align="center", depth=0.004, color=(20, 20, 22), mat=PAINT)
    stand(b, b2, site, -628.5, -1522.5, 205)
    stand(f, boards, site, -628.5, -1522.5, 205)


def rail_and_lamps(b, f, site, line, gap=26.0, offset_=1.7, lamps=True, h=1.07):
    """Black iron rail on the river side of the Bluff Walk with a lamp every few steps on the other."""
    p = np.asarray(line, float)
    edge = offset(p, offset_)
    pts = shapely.get_coordinates(shapely.segmentize(shapely.LineString(edge), 2.4))
    y = ground(pts)
    railing(f, [(*(q - (site.e, site.n)), v - site.y) for q, v in zip(pts, y)], h=h, post=2.4, step=0.24, color=FENCE)
    if lamps:
        for e, n, head in along(p, gap, offset=-offset_ - 0.4):
            m = MeshBuilder("lamp")
            m.lathe([(0.16, 0), (0.16, 0.5), (0.07, 0.62), (0.055, 3.4)], sides=8, color=(38, 62, 52), mat=PAINT)
            acorn(m, 0, 3.4, 0, 0.9, (38, 62, 52))
            stand(b, m, site, e, n, 0)


def martyrs(b, f, site):
    """Memorial to those who stayed in the yellow fever of 1878. Two concrete fins under a lintel; between them people in three
    tiers. The figures are new and plainer than those of the sculptor."""
    e0, n0 = -965.5, -1811.5
    y0 = 84.1 - NAVD
    m, q = MeshBuilder("monument"), MeshBuilder("figures")
    conc = dict(color=(178, 172, 160), mat=CONCRETE)
    m.lathe([(2.3, -0.4), (2.3, 0.45), (2.1, 0.55), (0.0, 0.55)], sides=28, **conc)
    for s in (-1, 1):
        lo, hi = 0.50, 0.50  # the fins widen upwards and outwards
        a = [(s * lo, -0.40), (s * (lo + 0.52), -0.40), (s * (lo + 0.52), 0.40), (s * lo, 0.40)]
        c = [(s * hi, -0.55), (s * (hi + 0.86), -0.55), (s * (hi + 0.86), 0.55), (s * hi, 0.55)]
        for k in range(4):
            j = (k + 1) % 4
            v = [(a[k][0], 0.5, a[k][1]), (a[j][0], 0.5, a[j][1]), (c[j][0], 5.1, c[j][1]), (c[k][0], 5.1, c[k][1])]
            nrm = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
            mid = np.mean(v, 0) - np.array([s * (lo + 0.35), 0, 0])
            quad(m, v if np.dot(nrm, [mid[0], 0, mid[2]]) > 0 else v[::-1], uv=[(0, 0), (0.9, 0), (0.9, 4.6), (0, 4.6)], **conc)
    m.box((0, 5.42, 0), (3.05, 0.64, 1.45), **conc)
    rng = np.random.default_rng(1878)
    k = 0
    for tier, (base, count) in enumerate(((0.55, 4), (2.05, 3), (3.45, 3))):
        for i in range(count):
            x = (i - (count - 1) / 2) * (0.92 / count) + rng.uniform(-0.03, 0.03)
            bronze(q, f"tall{(k * 2 + tier) % 5}", 520, at=(x, base, 0.16 * (-1) ** i), scale=0.86 - 0.05 * tier, turn=rng.uniform(-35, 35) + (180 if i % 2 else 0), color=(62, 50, 40))
            k += 1
        if tier:
            m.box((0, base - 0.03, 0), (0.98, 0.06, 0.34), color=(58, 48, 40), mat=PAINT)
    stand(b, m, site, e0, n0, 330)
    stand(b, q, site, e0, n0, 330)
    for k in range(5):
        a = np.radians(60 + k * 60)
        t = MeshBuilder("seat")
        t.box((0, 0.42, 0), (1.7, 0.06, 0.45), color=(34, 34, 36), mat=PAINT)
        t.box((0, 0.72, 0.24), (1.7, 0.36, 0.05), color=(34, 34, 36), mat=PAINT)
        for x in (-0.7, 0.7):
            t.box((x, 0.2, 0.05), (0.07, 0.42, 0.42), color=(34, 34, 36), mat=PAINT)
        stand(b, t, site, e0 + 7.2 * np.sin(a), n0 + 7.2 * np.cos(a), 60 + k * 60 + 180)
    for a in (0.6, 2.4):
        p = (e0 + 9.0 * np.cos(a + 3.4), n0 + 9.0 * np.sin(a + 3.4))
        x, y, z = site.on(*p, 0.18)
        b.box((x, y, z), (0.24, 0.30, 0.24), color=(46, 74, 56), mat=PAINT)
        b.box((x, y + 0.16, z), (0.18, 0.02, 0.18), color=(255, 220, 170), mat=LAMP, light=6.0, prog=WITH_LAMPS)


def build(site):
    b, f = MeshBuilder("bluff"), MeshBuilder("bluff-fine")
    flyway(b, f, site)
    footbridge(b, f, site)
    overlook(b, f, site)
    martyrs(b, f, site)
    for line in ([(-540.1, -1352.8), (-554.2, -1373.2), (-587.6, -1413.7)], [(-640.8, -1513.1), (-656.4, -1527.7), (-661.5, -1537.1)]):
        rail_and_lamps(b, f, site, line)
    # Tables on the terrace at the southern end of Tom Lee Park
    from .pavilions import picnic

    t = picnic(2.4, top=(150, 118, 86))
    for e, n, turn in ((-607.3, -1354.2, 20), (-607.4, -1357.4, 20), (-607.6, -1360.6, 20), (-620.0, -1370.0, 60)):
        stand(b, t, site, e, n, turn)
    return b, f
