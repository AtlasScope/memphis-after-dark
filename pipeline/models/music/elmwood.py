"""Elmwood Cemetery: the one-lane bridge with its iron arch, the Gothic cottage of about 1880 with its bell, and the chapel.

Plans and heights from the lidar of 2017 and OpenStreetMap; the niches, piers and ironwork of the bridge after the National
Register's photographs of 1977, colours after newer ones. The gravestones stand in stones.py.
"""
from scipy.interpolate import PchipInterpolator

from .kit import *  # noqa: F403

Z = lambda h: 88.0 + h - NAVD  # measured heights are kept in metres above 88 m NAVD88
STONE_ = dict(color=(188, 184, 172), mat=MATTE)
IRON = dict(color=(26, 26, 28), mat=PAINT)
RED = dict(color=(104, 44, 39), mat=CORRUGATED)
WHITE = dict(color=(212, 209, 200), mat=PAINT)
BOARDS = dict(color=(128, 124, 124), mat=WOOD)
BRICKS = dict(color=(114, 74, 61), mat=BRICK)
WARM = dict(use=HOUSE, level=0.012, cool=0.0)

ROAD = PchipInterpolator(*np.array([(-14, 8.5), (-11, 8.8), (-8, 9.05), (-5, 9.33), (-2, 9.64), (1, 9.93), (4, 10.16), (7, 10.35), (10, 10.46), (13, 10.51), (16, 10.5), (19, 10.39), (22, 10.2), (25, 10.0), (28, 9.73), (31, 9.45), (34, 9.18), (37, 8.95), (40, 8.72), (44, 8.45)]).T)
WEST = PchipInterpolator([-6.4, -1, 29, 37.3], [-2.75, -2.3, -2.3, -2.6])
EAST = PchipInterpolator([-6.4, -1, 29, 37.3], [2.75, 3.0, 3.0, 3.95])
SOUTH_FACE, NORTH_FACE = -1.5, 27.0  # where the abutments stand
EDGES = (-4.6, 5.2)


def under_side(v):
    """The flat arch below the deck."""
    m, h = (SOUTH_FACE + NORTH_FACE) / 2, (NORTH_FACE - SOUTH_FACE) / 2
    return 9.42 - 1.5 * ((np.asarray(v, float) - m) / h) ** 2


def sweep(b, line, y, profile, **look):
    """A section drawn along a line that rises and falls. profile: closed ring of (out, up)."""
    pr = np.asarray(profile, float)
    mid = pr.mean(0)
    rows = [np.stack([(q := offset(line, o))[:, 0], y + h, -q[:, 1]], 1) for o, h in pr]
    core = np.stack([(q := offset(line, mid[0]))[:, 0], y + mid[1], -q[:, 1]], 1)
    core = (core[:-1] + core[1:]) / 2
    for lo, hi in zip(rows, rows[1:] + rows[:1]):
        k = np.stack([lo[:-1], lo[1:], hi[1:], hi[:-1]], 1)
        facing(b, k, k.mean(1) - core, **look)
    return b


def parapet(S, b, line, n):
    """Solid railing with a row of sunk panels on both sides under a rounded coping. line: a function of v giving u."""
    v = np.linspace(-6.35, 37.25, n + 1)
    p = np.stack([line(v), v], 1)
    y = Z(ROAD(v))
    a, c = p[:-1], p[1:]
    t = (c - a) / np.linalg.norm(c - a, axis=1, keepdims=True)
    T, TOP, LOW, HIGH, DEEP, RIB = 0.36, 1.62, 0.52, 1.24, 0.1, 0.09
    for side in (-1, 1):
        o_ = np.stack([t[:, 1], -t[:, 0]], 1) * side
        away = np.stack([o_[:, 0], 0 * o_[:, 0], -o_[:, 1]], 1)
        q = lambda s, h, o: np.stack([a[:, 0] + (c - a)[:, 0] * s + o_[:, 0] * o, y[:-1] + (y[1:] - y[:-1]) * s + h, -(a[:, 1] + (c - a)[:, 1] * s + o_[:, 1] * o)], 1)
        r = lambda s0, s1, h0, h1, o: np.stack([q(s0, h0, o), q(s1, h0, o), q(s1, h1, o), q(s0, h1, o)], 1)
        for box in ((0, 1, -0.6, LOW), (0, 1, HIGH, TOP), (0, RIB, LOW, HIGH), (1 - RIB, 1, LOW, HIGH)):
            facing(b, r(*box, T), away, **STONE_)
        facing(b, r(RIB, 1 - RIB, LOW, HIGH, T - DEEP), away, ao=0.8, **STONE_)
        for h, way, ao in ((LOW, UP, 0.9), (HIGH, -UP, 0.5)):
            facing(b, np.stack([q(RIB, h, T), q(1 - RIB, h, T), q(1 - RIB, h, T - DEEP), q(RIB, h, T - DEEP)], 1), way, ao=ao, **STONE_)
        along = np.stack([t[:, 0], 0 * t[:, 0], -t[:, 1]], 1)
        for s, way in ((RIB, 1), (1 - RIB, -1)):
            facing(b, np.stack([q(s, LOW, T), q(s, LOW, T - DEEP), q(s, HIGH, T - DEEP), q(s, HIGH, T)], 1), along * way, ao=0.7, **STONE_)
    sweep(b, p, y, [(-0.44, TOP), (-0.44, TOP + 0.1), (-0.24, TOP + 0.2), (0.24, TOP + 0.2), (0.44, TOP + 0.1), (0.44, TOP)], **STONE_)


def pier(S, p, ground, top, w=1.42):
    b, d = S.on(ground)
    H = top - ground
    F = S.frame(S.origin[0] + p[0], S.origin[1] + p[1])
    ring = F.rect(-w / 2, -w / 2, w / 2, w / 2)
    h = lambda k: ground + k * H
    prism(b, grow(ring, 0.17), ground - 0.6, h(0.24), **STONE_)
    run(b, ring, [(0.13, 0.0), (0.0, 0.13)], h(0.24), True, **STONE_)
    for f in S.faces(ring, 0.0):
        panel = shapely.box(w * 0.3, h(0.35), w * 0.7, h(0.61))
        f.cut(shapely.box(0, h(0.24), w, h(0.72)), [panel], 0.08, **STONE_)
        f.wall(w * 0.3, w * 0.7, h(0.35), h(0.61), -0.08, ao=0.85, **STONE_)
    run(b, ring, [(0.0, 0.0), (0.09, 0.03), (0.09, 0.15 * H), (0.17, 0.17 * H), (0.26, 0.205 * H), (0.26, 0.24 * H), (0.12, 0.28 * H)], h(0.72), True, **STONE_)
    lid(b, grow(ring, 0.12), h(1.0), **STONE_)


def spiral(c, r, a0, turn, n=9, end=0.22):
    """Points of a scroll that winds inwards about c. a0: where it starts, turn: degrees it runs, both counter-clockwise."""
    a = np.radians(a0 + turn * np.linspace(0, 1, n))
    k = r * np.linspace(1, end, n)
    return np.stack([c[0] + k * np.cos(a), c[1] + k * np.sin(a)], 1)


def strip(points, w=0.024):
    return shapely.LineString(points).buffer(w / 2, cap_style="flat", join_style="mitre", mitre_limit=2.0)


def panel(w, h, tiers):
    """Wrought iron filling of a post's side: pairs of C scrolls back to back."""
    out, k = [], h / tiers
    for i in range(tiers):
        y = i * k
        c = np.concatenate([spiral((0.15 * w / 0.5, y + k - 0.10), 0.085, 180, -400)[::-1], spiral((0.15 * w / 0.5, y + 0.10), 0.085, 180, 400)])
        out += [strip(c), strip(c * [-1, 1] + [w, 0])]
    return shapely.union_all(out)


def name_arch(S, y):
    """Iron arch with the name, on two cages of scrollwork that stand on the piers at the bridge's north end."""
    b, d = S.on(Z(8.8))
    v, xs, tall, half = 38.0, (-2.6, 3.95), 1.58, 0.27
    middle = sum(xs) / 2
    for x in xs:
        for i in (-1, 1):
            for j in (-1, 1):
                b.beam((x + i * half, y, -v + j * half), (x + i * half, y + tall, -v + j * half), 0.045, 0.045, up=(1, 0, 0), **IRON)
                a = np.array([(1.0, 0.0), (1.25, 0.16), (0.9, 0.34), (0.3, 0.46), (0.0, 0.66)])
                d.tube([(x + i * half * k, y + tall + h, -v + j * half * k) for k, h in a], 0.013, sides=4, **IRON)
        for h in (0.02, tall):
            for i in (-1, 1):
                b.beam((x - half, y + h, -v + i * half), (x + half, y + h, -v + i * half), 0.05, 0.05, **IRON)
                b.beam((x + i * half, y + h, -v - half), (x + i * half, y + h, -v + half), 0.05, 0.05, **IRON)
        ball(d, (x, v), y + tall + 0.7, 0.05, 6, 4, **IRON)
        g = panel(2 * half, tall, 3)
        for right, at in (((-1, 0, 0), (x + half, y, -v - half)), ((1, 0, 0), (x - half, y, -v + half)), ((0, 0, 1), (x - half, y, -v - half)), ((0, 0, -1), (x + half, y, -v + half))):
            plate(d, g, at, right, depth=0.0, back=True, **IRON)
    # Two parallel rails that swing up to the plate with the name. Seen from the north, so x runs to the west.
    span = (xs[1] - xs[0]) / 2 - half
    rise = lambda x: 0.36 * 0.5 * (1 + np.cos(np.pi * np.clip(np.abs(x) / 2.35, 0, 1)))
    at, right = (middle, y + tall - 0.04, -v), (-1, 0, 0)
    x = np.linspace(-span, span, 41)
    band = lambda x, lo, hi: shapely.Polygon(np.concatenate([np.stack([x, rise(x) + lo], 1), np.stack([x, rise(x) + hi], 1)[::-1]]))
    for lo in (0.0, -0.38):
        plate(b, band(x, lo - 0.02, lo + 0.02), at, right, depth=0.02, back=True, **IRON)
    board = np.linspace(-1.28, 1.28, 17)
    plate(b, band(board, -0.38, 0.0), at, right, depth=0.02, back=True, **IRON)
    shapes, w = lettering("ELMWOOD", "jost", 600, 0.25, 0.085, 2)
    turned_ = []
    for g in shapes:
        m = g.centroid.x - w / 2
        slope = np.degrees(np.arctan((rise(m + 0.01) - rise(m - 0.01)) / 0.02))
        g = shapely.affinity.rotate(shapely.affinity.translate(g, -w / 2, -0.315), slope, origin=(m, -0.19))
        turned_.append(shapely.affinity.translate(g, 0, float(rise(m))))
    plate(b, shapely.union_all(turned_), (at[0], at[1], at[2] - 0.024), right, depth=0.006, color=(214, 212, 204), mat=PAINT)
    g, w = letters("CEMETERY", 0.155, "jost", 500, 0.05, 2)
    plate(d, shapely.affinity.translate(g, -w / 2, -0.24), at, right, depth=0.012, back=True, color=(206, 204, 196), mat=PAINT)
    curls = [strip([(-0.75, -0.33), (0.75, -0.33)])] + [strip(np.concatenate([[(s * 0.75, -0.33)], spiral((s * 1.05, -0.34), 0.07, 90, -s * 380)]) if s > 0 else np.concatenate([[(s * 0.75, -0.33)], spiral((s * 1.05, -0.34), 0.07, 90, 380)])) for s in (-1, 1)]
    for s in (-1, 1):
        curls += [strip(np.concatenate([[(s * 0.56, 0.31)], spiral((s * 0.47, 0.42), 0.09, 270 if s > 0 else 270, s * 400)])), strip(np.concatenate([[(s * 0.4, 0.34)], spiral((s * 0.2, 0.5), 0.13, 0 if s > 0 else 180, s * 400)])),
                  strip(np.concatenate([[(s * 0.12, 0.62)], spiral((s * 0.07, 0.74), 0.07, 270, s * 380)])),
                  strip([(s * (span - 0.02), -0.12), (s * 1.6, -0.12 + float(rise(1.6))), (s * 1.6, -0.26 + float(rise(1.6))), (s * (span - 0.02), -0.26)], 0.02)]
    plate(d, shapely.union_all(curls), at, right, depth=0.0, back=True, **IRON)


def lantern(d, p, y, h=0.95):
    """Six-sided iron lantern on curved feet; its panes were missing when it was last described."""
    for k in range(4):
        a = np.radians(45 + 90 * k)
        d.tube([up((p[0] + r * np.cos(a), p[1] + r * np.sin(a)), y + z) for r, z in ((0.3, 0.0), (0.24, 0.14), (0.1, 0.24))], 0.018, sides=4, **IRON)
    turned(d, p, [(0.13, y + 0.22), (0.15, y + 0.27)], 6, soft=False, **IRON)
    for k in range(6):
        a = np.radians(60 * k)
        d.beam(up((p[0] + 0.15 * np.cos(a), p[1] + 0.15 * np.sin(a)), y + 0.27), up((p[0] + 0.29 * np.cos(a), p[1] + 0.29 * np.sin(a)), y + 0.27 + h * 0.5), 0.024, 0.024, **IRON)
    top = y + 0.27 + h * 0.5
    turned(d, p, [(0.27, top - 0.02), (0.34, top), (0.34, top + 0.03), (0.16, top + 0.2), (0.17, top + 0.25), (0.05, top + 0.36), (0.05, top + 0.42), (0.0, top + 0.52)], 6, soft=False, **IRON)


def bridge(S):
    b, d = S.on(Z(9.5))
    parapet(S, b, WEST, 27)
    parapet(S, b, EAST, 27)
    # Carriageway, footways outside the railings, edge beams and the arch below.
    v = np.linspace(-6.6, 38.6, 32)
    y = Z(ROAD(v))
    strip_ = lambda u0, u1, v, y: np.stack([np.stack([u0[:-1], y[:-1], -v[:-1]], 1), np.stack([u1[:-1], y[:-1], -v[:-1]], 1), np.stack([u1[1:], y[1:], -v[1:]], 1), np.stack([u0[1:], y[1:], -v[1:]], 1)], 1)
    facing(b, strip_(WEST(np.clip(v, -6.4, 37.3)) + 0.3, EAST(np.clip(v, -6.4, 37.3)) - 0.3, v, y + 0.02), UP, color=(92, 88, 82))
    v = np.linspace(-3.4, 29.6, 24)
    y = Z(ROAD(v))
    full = lambda x: np.full(len(v), float(x))
    walk = dict(color=(160, 156, 146), mat=CONCRETE)
    facing(b, strip_(full(EDGES[0]), WEST(v) - 0.3, v, y), UP, **walk)
    facing(b, strip_(EAST(v) + 0.3, full(EDGES[1]), v, y), UP, **walk)
    s = np.linspace(SOUTH_FACE, NORTH_FACE, 21)
    top, low = Z(ROAD(s)), Z(under_side(s))
    for u, way in ((EDGES[0], -1), (EDGES[1], 1)):
        out = np.array([way, 0, 0])
        face = lambda s, lo, hi: np.stack([np.stack([full_(s, u)[:-1], lo[:-1], -s[:-1]], 1), np.stack([full_(s, u)[1:], lo[1:], -s[1:]], 1), np.stack([full_(s, u)[1:], hi[1:], -s[1:]], 1), np.stack([full_(s, u)[:-1], hi[:-1], -s[:-1]], 1)], 1)
        full_ = lambda s, u: np.full(len(s), u)
        facing(b, face(s, low, top), out, **STONE_)
        for e in ((-3.4, SOUTH_FACE), (NORTH_FACE, 29.6)):
            e = np.array(e)
            facing(b, face(e, np.full(2, Z(1.4)), Z(ROAD(e))), out, **STONE_)
        for e in (-3.4, 29.6):
            facing(b, [[(u, Z(6.0), -e), (u - way * 1.9, Z(6.0), -e), (u - way * 1.9, Z(ROAD(e)), -e), (u, Z(ROAD(e)), -e)]], np.array([0, 0, 1.0 if e < 0 else -1.0]), **STONE_)
        # Wire fence at the edge of the footway.
        q = np.linspace(-3.2, 29.4, 12)
        for i, e in enumerate(q):
            d.beam((u - way * 0.08, Z(ROAD(e)), -e), (u - way * 0.08, Z(ROAD(e)) + 1.08, -e), 0.045, 0.045, up=(1, 0, 0), color=(96, 94, 90), mat=METAL)
            if i:
                for h in (0.55, 1.04):
                    d.beam((u - way * 0.08, Z(ROAD(q[i - 1])) + h, -q[i - 1]), (u - way * 0.08, Z(ROAD(e)) + h, -e), 0.022, 0.022, color=(96, 94, 90), mat=METAL)
    dark = dict(color=(128, 122, 110), mat=CONCRETE)
    facing(b, strip_(np.full(len(s), EDGES[0]), np.full(len(s), EDGES[1]), s, low), -UP, ao=0.45, **dark)
    for e, way in ((SOUTH_FACE, -1.0), (NORTH_FACE, 1.0)):
        facing(b, [[(EDGES[0], Z(1.4), -e), (EDGES[1], Z(1.4), -e), (EDGES[1], Z(under_side(e)), -e), (EDGES[0], Z(under_side(e)), -e)]], np.array([0, 0, way]), ao=0.6, **dark)
    # Piers at both ends, lanterns and open iron gates at the southern pair.
    for u in (-2.6, 3.95):
        pier(S, (u, 38.0), Z(8.75), Z(12.45))
    name_arch(S, Z(12.45))
    for u, inner in ((-2.85, -2.02), (2.8, 1.97)):
        pier(S, (u, -7.2), Z(8.95), Z(12.0), 1.3)
        lantern(d, (u, -7.2), Z(12.0))
        rail(d, [(inner, -6.3), (inner, -4.3)], lambda q: Z(ROAD(np.atleast_2d(q)[:, 1])) + 0.05, h=1.75, bars=0.12, thick=0.022, posts=0.05, post=2.0, rails=(0.04, 0.5, 0.97), color=IRON["color"])
    S.place("elmwood-bridge", "Elmwood Cemetery, entrance bridge", "One-lane arched bridge of about 1900 over the railway cut, with the cemetery's name in iron. Elmwood was founded in 1852; some 2,500 victims of the yellow fever of 1878 lie here in four public lots.",
            [(-5, -8.2), (5.5, -8.2), (5.5, 39), (-5, 39)], Z(3.0), Z(14.4))


def lace(L, pitch=0.42):
    """Carved bargeboard, along the slope from the eave, hanging down from y = 0."""
    n = max(2, int(round((L - 0.3) / pitch)))
    x = 0.15 + (np.arange(n) + 0.5) * (L - 0.3) / n
    dot = lambda a, y, r: shapely.Point(a, y).buffer(r, quad_segs=3)
    g = [shapely.box(0, -0.17, L, 0)] + [dot(a, -0.25, 0.17) for a in x] + [dot(a, -0.45, 0.05) for a in x]
    return shapely.union_all(g).difference(shapely.union_all([dot(a, -0.26, 0.085) for a in x]))


def opening(f, s, w, h0, h1, bars=True, trim=0.16, door=False, level=None):
    """Window or door in boarded walls: white surround, sash, and the white iron bars all windows here wear."""
    f.pane(s - w / 2, s + w / 2, h0, h1, 0.012, (2 if door else 0, 0 if door else 2), bar=0.032, frame=WHITE["color"], glass=(34, 34, 34), blinds=0.25, **(WARM | ({"level": level} if level else {})))
    a, c = s - w / 2, s + w / 2
    f.blocks([(a - trim, a, h0, h1), (c, c + trim, h0, h1), (a - trim - 0.04, c + trim + 0.04, h1, h1 + trim)] + ([] if door else [(a - trim - 0.04, c + trim + 0.04, h0 - 0.12, h0)]), 0.05, 0.0, **WHITE)
    if bars:
        n = max(3, int(round(w / 0.13)))
        f.blocks([(x - 0.011, x + 0.011, h0 + 0.03, h1 - 0.03) for x in a + (np.arange(n) + 0.5) * w / n], 0.085, 0.07, faces="flr", fine=True, **WHITE)
        f.blocks([(a, c, h - 0.012, h + 0.012) for h in (h0 + 0.12, (h0 + h1) / 2, h1 - 0.12)], 0.09, 0.075, faces="ftb", fine=True, **WHITE)


def cottage(S):
    G, FL, EAVE, RIDGE = Z(8.35), Z(9.45), Z(13.35), Z(18.4)
    b, d = S.on(G)
    H = S.frame(2803.3, -2315.2, -5.5)
    R = S.frame(*(np.array(S.origin) + H(0, 0)), 84.5)  # ridge along the first axis
    X, W, L = 3.2, 6.4, 8.3
    pitched(b, R, 0, L, -X, X, EAVE, RIDGE, ends=0.45, eaves=0.36, thick=0.09, roof=RED, trim=WHITE, gable=(BOARDS, BOARDS))
    ring = H.rect(-X, 0, X, L)
    south, east, north, west = S.faces(ring, 0.0)
    walls(b, ring, G - 1.2, FL - 0.12, **BRICKS)
    walls(b, ring, FL - 0.12, EAVE, **BOARDS)
    for s in (1.15, 3.1):
        opening(west, s, 0.85, FL + 0.5, FL + 2.2)
    opening(west, 4.8, 1.0, FL, FL + 2.25, door=True, level=0.014)
    opening(west, 6.85, 1.25, FL + 0.5, FL + 2.2)
    west.blocks([(5.6, 6.0, FL + 1.35, FL + 1.85)], 0.04, 0.0, color=(70, 48, 34), mat=PAINT)
    for f in (west, north):
        f.blocks([(0, f.L, FL + 2.36, FL + 2.5), (0, f.L, FL - 0.2, FL - 0.02)], 0.035, 0.0, faces="ftb", **WHITE)
        f.blocks([(0, 0.13, FL, EAVE - 0.4), (f.L - 0.13, f.L, FL, EAVE - 0.4)], 0.04, 0.0, faces="flr", **WHITE)
    # Carved boards on both gables, pendants at their tops, and the spire on the north end of the ridge.
    k = (RIDGE - EAVE) / X
    run_, rise = X + 0.36, (X + 0.36) * k
    slope = np.hypot(run_, rise)
    g = lace(slope)
    for u in (-0.49, L + 0.49):
        for s in (-1, 1):
            foot = np.array(R.at(u, s * run_, EAVE - 0.36 * k + 0.06))
            top = np.array(R.at(u, 0, RIDGE + 0.06))
            along = (top - foot) / slope
            side = np.array(R.at(1, 0, 0)) - np.array(R.at(0, 0, 0))
            outward = np.cross(side, along)
            outward *= np.sign(outward[1])
            plate(d, g, foot, along, outward, depth=0.0, back=True, **WHITE)
        c = R(u, 0)
        turned(d, c, [(0.0, RIDGE - 1.15), (0.09, RIDGE - 1.05), (0.05, RIDGE - 0.9), (0.05, RIDGE - 0.1)], 8, **WHITE)
    turned(b, R(L + 0.3, 0), [(0.11, RIDGE), (0.11, RIDGE + 0.4), (0.19, RIDGE + 0.5), (0.08, RIDGE + 0.62), (0.09, RIDGE + 0.85), (0.0, RIDGE + 1.75)], 8, color=RED["color"], mat=PAINT)
    ch = [(0.42, 0.34, -0.9, 0.55), (0.48, 0.40, 0.55, 0.68), (0.33, 0.27, 0.68, 1.45), (0.41, 0.34, 1.45, 1.75), (0.3, 0.24, 1.75, 1.95)]
    for hu, hv, y0, y1 in ch:
        prism(b, H.rect(-hu - 0.05, 0.75 - hv, hu - 0.05, 0.75 + hv), RIDGE + y0, RIDGE + y1, True, y0 > 0.5, **BRICKS)
    bay(S, H, G, FL)
    porch(S, H, G, FL)
    wing(S, H, G, FL)
    vault_and_bell(S, H, G)
    hedge(b, [H(-6.75, 6.2), H(-6.75, -2.9)], G + 0.1, h=1.3, w=1.25, color=(34, 46, 28))
    lamp_post(S, H(-5.9, -5.6), G - 0.1)
    lamp_post(S, H(-9.6, 9.4), G + 0.1)
    S.place("elmwood-office", "Elmwood Cemetery office", "Gothic cottage of about 1880 with carved bargeboards. The bay and the brick vault for the burial records were added about 1900; the bell hangs above the vault.", [H(-6, -5.6), H(17, -5.8), H(17, 11.8), H(-2.4, 11.8), H(-6, 6.3)], G, Z(18.5))


def lamp_post(S, p, y):
    b, d = S.on(y)
    turned(d, p, [(0.16, y), (0.16, y + 0.14), (0.09, y + 0.3), (0.065, y + 0.5), (0.05, y + 2.35), (0.09, y + 2.42), (0.07, y + 2.5)], 8, **IRON)
    turned(b, p, [(0.09, y + 2.5), (0.17, y + 2.82)], 6, soft=False, color=(255, 222, 176), mat=LAMP, light=1.6, prog=WITH_LAMPS)
    turned(d, p, [(0.20, y + 2.8), (0.2, y + 2.84), (0.08, y + 3.0), (0.03, y + 3.04), (0.0, y + 3.16)], 6, soft=False, **IRON)


def bay(S, H, G, FL):
    """Five-sided waiting room before the south gable."""
    b, d = S.on(G)
    y1 = Z(13.0)
    line = [H(-3.2, 0), H(-3.2, -3.0), H(-1.45, -5.4), H(1.45, -5.4), H(3.2, -3.0), H(3.2, 0)]
    for i, (p, q) in enumerate(zip(line, line[1:])):
        f = S.face(p, q, 0.0)
        f.wall(0, f.L, G - 1.2, FL - 0.15, **BRICKS)
        f.wall(0, f.L, FL - 0.15, y1, **BOARDS)
        f.blocks([(0, f.L, FL - 0.2, FL - 0.02), (0, f.L, FL + 2.28, FL + 2.42), (0, f.L, y1 - 0.24, y1)], 0.035, 0.0, faces="ftb", **WHITE)
        f.blocks([(-0.02, 0.13, FL, y1), (f.L - 0.13, f.L + 0.02, FL, y1)], 0.045, 0.0, faces="flr", **WHITE)
        if 0 < i < 4:
            opening(f, f.L / 2, 1.2, FL + 0.84, FL + 2.12)
    roof_over(b, H, [(-3.2, 0.3), (-3.2, -3.0), (-1.45, -5.4), (1.45, -5.4), (3.2, -3.0), (3.2, 0.3)], [(0, 0.3), (0, -2.3)], y1, Z(14.98), 0.36)


def roof_over(b, H, line, ridge, eave, top, out):
    """Low hipped roof over a bay: eaves follow the line, slopes run to the end of the ridge."""
    e = offset([H(*p) for p in line], out)
    r = [np.array(up(H(*p), top)) for p in ridge]
    pts = [np.array(up(p, eave + 0.08)) for p in e]
    n = len(pts) - 1
    for i in range(n):
        a = r[0] if i == 0 else r[1]
        c = r[0] if i == n - 1 else r[1]
        q = [pts[i], pts[i + 1], c, a]
        facing(b, [q], UP, **RED)
        low = [p - UP * 0.2 for p in q[:2]]
        mid = (pts[i] + pts[i + 1]) / 2 - (r[1] + UP * 0)
        facing(b, [[low[0], low[1], pts[i + 1], pts[i]]], mid * [1, 0, 1], **WHITE)
    inner = [np.array(up(H(*p), eave - 0.12)) for p in line]
    facing(b, [[pts[i] - UP * 0.2, pts[i + 1] - UP * 0.2, inner[i + 1], inner[i]] for i in range(n)], -UP, ao=0.55, **WHITE)


def porch(S, H, G, FL):
    """Porch along the west side whose braces meet in pointed arches, with steps at both ends."""
    b, d = S.on(G)
    x0, x1, y0, y1 = -5.75, -3.2, -2.9, 6.2
    top = Z(12.38)
    boards = dict(color=(120, 118, 116), mat=WOOD)
    prism(b, H.rect(x0, y0, x1, y1), G - 0.6, FL, color=(168, 164, 156), mat=WOOD)
    lid(b, H.rect(x0 - 0.05, y0 - 0.05, x1, y1 + 0.05), FL + 0.01, **boards)
    roof = H.rect(x0 - 0.35, y0 - 0.35, x1, y1 + 0.35)
    facing(b, [[H.at(x0 - 0.35, y0 - 0.35, top + 0.08), H.at(x0 - 0.35, y1 + 0.35, top + 0.08), H.at(x1, y1 + 0.35, top + 0.42), H.at(x1, y0 - 0.35, top + 0.42)]], UP, **RED)
    walls(b, roof, top - 0.18, top + 0.08, skip=[1], **WHITE)
    under(b, roof, top - 0.18, **WHITE)
    post_at = np.linspace(y1 - 0.12, y0 + 0.12, 4)
    high = top - 0.18
    front = S.face(H(x0 + 0.1, y1 - 0.12), H(x0 + 0.1, y0 + 0.12), FL)
    ends = [S.face(H(x1, y1 - 0.12), H(x0 + 0.1, y1 - 0.12), FL), S.face(H(x0 + 0.1, y0 + 0.12), H(x1, y0 + 0.12), FL)]
    hh = high - FL
    for f, n in ((front, 3), (ends[0], 1), (ends[1], 1)):
        f.blocks([(0, f.L, hh - 0.24, hh)], 0.08, -0.08, faces="flb", **WHITE)
        f.blocks([(0, f.L, hh - 0.24, hh)], -0.08, -0.081, faces="f", **WHITE)
        w = f.L / n
        for i in range(n):
            m = (i + 0.5) * w
            for s in (-1, 1):
                a = m + s * w / 2
                q = [(a, 1.72), (a - s * 0.05, 2.1), (a - s * 0.22, 2.38), (a - s * 0.5, 2.56), (m + s * 0.02, hh - 0.2)]
                g = shapely.LineString(smooth(q, 0.18)).buffer(0.055, cap_style="flat", join_style="mitre")
                f.sheet(g, 0.045, -0.045, **WHITE)
                flatten(b, g, lambda k: f.at(k[:, 0], k[:, 1], -0.045), -f.away, turn=True, **WHITE)
    for y in post_at:
        square(b, H(x0 + 0.1, y), FL, high, H.heading)
    rail(d, [H(x0 + 0.1, y0 + 0.12), H(x0 + 0.1, y1 - 0.12)], FL, h=0.8, bars=0.15, thick=0.045, post=20, posts=0.04, rails=(0.12, 1.0), color=WHITE["color"])
    for y, s in ((y0, -1), (y1, 1)):
        a, c = H(-4.5, y + s * 2.1), H(-4.5, y)
        stairs(b, a, c, G, FL, 1.75, color=(112, 104, 98))
        for x in (-5.42, -3.58):
            p, q = H(x, y + s * 2.1), H(x, y)
            drop = lambda k, p=p, q=q: G + (FL - G) * np.clip(np.linalg.norm(np.atleast_2d(k) - p, axis=1) / 2.1, 0, 1)
            rail(d, [p, q], drop, h=0.82, bars=0.17, thick=0.045, post=2.1, posts=0.1, rails=(0.12, 1.0), color=WHITE["color"])


def square(b, p, y0, y1, yaw):
    """Porch post: stout to breast height, a moulded cap, slender above."""
    for w, a, c in ((0.24, 0.0, 0.16), (0.19, 0.16, 1.22), (0.27, 1.22, 1.3), (0.31, 1.3, 1.36), (0.24, 1.36, 1.5), (0.15, 1.5, y1 - y0)):
        b.box(up(p, y0 + (a + c) / 2), (w, c - a, w), yaw=yaw, skip=("-y",) if a < 0.1 else (), **WHITE)


def wing(S, H, G, FL):
    """Flat-roofed rooms and the lower east wing with a bay of its own."""
    b, d = S.on(G)
    y1 = Z(12.55)
    ring = H.rect(3.2, -3.2, 10.2, 11.3)
    walls(b, ring, G - 1.2, FL - 0.15, **BRICKS)
    walls(b, ring, FL - 0.15, y1, **BOARDS)
    deck(b, ring, Z(12.4), y1, 0.2, dict(color=(178, 176, 170), mat=MATTE), WHITE)
    south, _, north, _ = S.faces(ring, 0.0)
    opening(south, 1.6, 0.95, FL, FL + 2.15, door=True)
    opening(south, 4.2, 0.95, FL + 0.6, FL + 2.1)
    for s in (1.8, 5.0):
        opening(north, s, 0.95, FL + 0.6, FL + 2.1)
    run(b, [H(3.2, -3.2), H(10.2, -3.2)], [(0, 0), (0.12, 0.05), (0.12, 0.22), (0, 0.22)], y1 - 0.2, **WHITE)
    stairs(b, H(4.8, -5.0), H(4.8, -3.2), G, FL, 1.3, color=(150, 146, 138), mat=CONCRETE)
    x0, x1, v0, v1 = 10.2, 16.7, -3.6, 9.2
    ring = H.rect(x0, v0, x1, v1)
    walls(b, ring, G - 1.2, FL - 0.15, skip=[0], **BRICKS)
    walls(b, ring, FL - 0.15, Z(13.1), skip=[0], **BOARDS)
    _, east, back, _ = S.faces(ring, 0.0)
    for s in east.row(3.2):
        opening(east, s, 0.95, FL + 0.6, FL + 2.1)
    R = S.frame(*(np.array(S.origin) + H((x0 + x1) / 2, 0)), 84.5)
    w = (x1 - x0) / 2
    pitched(b, R, v0, v1, -w, w, Z(13.1), Z(14.9), ends=0.0, eaves=0.36, thick=0.09, roof=RED, trim=WHITE, gable=(None, BOARDS))
    line = [(x0, v0), (x0 + 1.5, v0 - 2.1), (x1 - 1.5, v0 - 2.1), (x1, v0)]
    pts = [H(*p) for p in line]
    for p, q in zip(pts, pts[1:]):
        f = S.face(p, q, 0.0)
        f.wall(0, f.L, G - 1.2, FL - 0.15, **BRICKS)
        f.wall(0, f.L, FL - 0.15, Z(13.0), **BOARDS)
        f.blocks([(0, f.L, FL + 2.28, FL + 2.42), (0, f.L, Z(12.78), Z(13.0))], 0.035, 0.0, faces="ftb", **WHITE)
        f.blocks([(-0.02, 0.13, FL, Z(13.0)), (f.L - 0.13, f.L + 0.02, FL, Z(13.0))], 0.045, 0.0, faces="flr", **WHITE)
        opening(f, f.L / 2, 1.2, FL + 0.84, FL + 2.12)
    m = (x0 + x1) / 2
    roof_over(b, H, line, [(m, v0), (m, v0)], Z(13.0), Z(14.95), 0.36)


def vault_and_bell(S, H, G):
    """Brick strongroom for the burial records with an iron frame on its roof that carries the bell."""
    b, d = S.on(G)
    ring = H.rect(-2.4, 8.3, 2.5, 11.8)
    top = Z(13.4)
    walls(b, ring, G - 1.0, top, **BRICKS)
    deck(b, ring, top - 0.12, top, 0.25, dict(color=(96, 90, 84), mat=MATTE), dict(color=(104, 72, 60), mat=BRICK))
    look = dict(color=(120, 42, 36), mat=PAINT)
    c, y = (0.1, 10.05), lambda h: top + h
    P = lambda i, j, h: H.at(c[0] + i * (1.12 - 0.075 * h), c[1] + j * (1.12 - 0.075 * h), y(h))
    TOP = 4.9
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        b.beam(P(i, j, 0), P(i, j, TOP), 0.11, 0.11, up=(1, 0, 0), **look)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for p, q in zip(corners, corners[1:] + corners[:1]):
        for h in (0.15, 3.7, TOP):
            b.beam(P(*p, h), P(*q, h), 0.09, 0.13, **look)
        b.beam(P(*p, 0.2), P(*q, 3.6), 0.05, 0.05, **look)
        b.beam(P(*q, 0.2), P(*p, 3.6), 0.05, 0.05, **look)
    m = H(*c)
    b.beam(H.at(c[0] - 0.75, c[1], y(TOP + 0.05)), H.at(c[0] + 0.75, c[1], y(TOP + 0.05)), 0.14, 0.14, **look)
    turned(b, m, [(0.52, y(3.95)), (0.47, y(4.02)), (0.36, y(4.2)), (0.31, y(4.5)), (0.27, y(4.72)), (0.12, y(4.85)), (0.0, y(4.88))], 14, color=(66, 60, 52), mat=METAL)
    lid(b, arc(m, 0.5, 0, 360, 12)[:-1], y(3.96), color=(30, 28, 26))
    for a in range(12):  # the wheel that swings it
        q = [H.at(c[0] + 0.62, c[1] + 0.55 * np.cos(np.radians(30 * k)), y(4.6) + 0.55 * np.sin(np.radians(30 * k))) for k in (a, a + 1)]
        d.beam(q[0], q[1], 0.05, 0.05, **look)
    for h in np.arange(0.4, 3.6, 0.36):
        d.beam(H.at(c[0] - 0.2, c[1] - 0.75, y(h)), H.at(c[0] + 0.2, c[1] - 0.75, y(h)), 0.03, 0.03, **look)
    for s in (-0.2, 0.2):
        d.beam(H.at(c[0] + s, c[1] - 0.75, y(0)), H.at(c[0] + s, c[1] - 0.75, y(3.7)), 0.04, 0.04, up=(1, 0, 0), **look)


def pointed(s, w, y0, spring, apex, steps=7):
    """A window with a pointed head."""
    h = apex - spring
    r = (w * w / 4 + h * h) / w
    a = np.linspace(0, np.arcsin(min(h / r, 1.0)), steps + 1)
    right = np.stack([s - w / 2 + 2 * r - r - (r - w) + (r * np.cos(a) - r) - 0 * a, spring + r * np.sin(a)], 1)
    right[:, 0] = s + w / 2 - r + r * np.cos(a)
    left = np.stack([2 * s - right[:, 0], right[:, 1]], 1)[::-1]
    return shapely.Polygon(np.concatenate([[[s - w / 2, y0], [s + w / 2, y0]], right, left[1:]]))


def tracery(s, w, y0, spring, apex, lights=3, rail_=None, bar=0.07, frame=0.1, steps=7):
    """White wood between the panes: uprights that fork into arches parallel to the head."""
    g = pointed(s, w, y0, spring, apex, steps)
    h = apex - spring
    r = (w * w / 4 + h * h) / w
    a = np.linspace(0, np.pi / 2, 12)
    lines = []
    for i in range(1, lights):
        x = s - w / 2 + i * w / lights
        lines += [shapely.LineString([(x, y0), (x, spring)]), shapely.LineString(np.stack([x + r - r * np.cos(a), spring + r * np.sin(a)], 1)), shapely.LineString(np.stack([x - r + r * np.cos(a), spring + r * np.sin(a)], 1))]
    if rail_:
        lines.append(shapely.LineString([(s - w / 2, rail_), (s + w / 2, rail_)]))
    wood = shapely.union_all([k.buffer(bar / 2, cap_style="flat", join_style="mitre") for k in lines]).intersection(g)
    return g, shapely.union_all([wood, g.difference(g.buffer(-frame, join_style="mitre"))]).buffer(0)


def battens(f, wall, look, step=0.62):
    """Thin upright laths over the joints of the boards, and the level joints between them."""
    x0, y0, x1, y1 = wall.bounds
    laths = [shapely.box(x - 0.028, y0, x + 0.028, y1) for x in np.arange(x0 + step / 2, x1, step)]
    f.sheet(shapely.union_all(laths).intersection(wall.buffer(-0.02)), 0.022, 0.0, fine=True, **look)


def chapel(S):
    """Chapel in the cottage's manner: pointed windows with branching bars under a steep red roof."""
    C = S.frame(2754.35, -2314.9, 7.9)
    G = float(np.median([S.ground(C(x, y)) for x, y in ((-6, 0), (0, -1), (6, 0), (6, 6), (-6, 6))]))
    b, d = S.on(G)
    X, L, EAVE, RIDGE = 5.8, 13.0, Z(13.3), Z(19.1)
    green = dict(color=(112, 126, 112), mat=MATTE)
    natural = dict(color=(168, 146, 108), mat=WOOD)
    glass = dict(frame=(200, 198, 190), glass=(26, 28, 28), blinds=0.0, use=CHURCH, level=0.008, cool=0.0)
    R = S.frame(*(np.array(S.origin) + C(0, 0)), 97.9)
    pitched(b, R, 0, L, -X, X, EAVE, RIDGE, ends=1.15, eaves=0.9, thick=0.12, roof=RED, trim=natural)
    ring = C.rect(-X, 0, X, L)
    south, east, north, west = S.faces(ring, G)
    ev, rd = EAVE - G, RIDGE - G
    c = south.L / 2
    outer, wood = tracery(c, 4.4, 0.3, 4.7, 7.3, 1, None, frame=0.09)
    gap = pointed(c, 3.45, 0.3, 4.6, 6.75)
    inner, forks = tracery(c, 2.3, 0.3, 4.35, 5.9, 3, 2.75)
    band = outer.difference(gap)
    rim = band.difference(band.buffer(-0.08, join_style="mitre"))
    ticks = [shapely.LineString([(c + 1.0 * np.cos(a) * 1.2, 4.6 + 1.2 * np.sin(a)), (c + 3.4 * np.cos(a), 4.6 + 3.4 * np.sin(a))]).buffer(0.035) for a in np.radians((20, 45, 66, 82, 98, 114, 135, 160))]
    rim = shapely.union_all([rim, shapely.union_all(ticks).intersection(band), shapely.box(c - 2.2, 2.71, c + 2.2, 2.79).intersection(band)])
    sides = [tracery(c + s * 3.95, 2.25, 0.3, 3.0, 4.5, 3, 2.75) for s in (-1, 1)]
    eye = shapely.Point(c, 8.75).buffer(0.66, quad_segs=5)
    south.cut(gable_shape(south.L, -1.0, ev, rd), [band, inner, *[g for g, _ in sides], eye], 0.16, **green)
    battens(south, gable_shape(south.L, 0.0, ev, rd).difference(shapely.union_all([outer, *[g for g, _ in sides], eye.buffer(0.1)])), green)
    south.pane(0.5, south.L - 0.5, 0.1, 4.75, -0.16, bar=0.0, **glass)
    south.pane(c - 2.3, c + 2.3, 4.75, 9.5, -0.16, bar=0.0, **glass)
    for g in (rim, forks, *[w for _, w in sides], eye.difference(eye.buffer(-0.12))):
        south.sheet(g, 0.03, -0.06, **WHITE)
    # Sides: a row of the same windows, close together; low annexes behind.
    for f, along in ((east, False), (west, True)):
        n, w, step = 4, 1.55, 1.86
        S0 = [0.95 + step * i for i in range(n)]
        S0 = [f.L - s for s in S0] if along else S0
        got = [tracery(s, w, 0.35, 2.8, 3.95, 3, 2.75, 0.06, 0.08, 5) for s in S0]
        f.cut(shapely.box(0, -1.0, f.L, ev), [g for g, _ in got], 0.14, **green)
        lo, hi = min(S0) - 0.9, max(S0) + 0.9
        f.pane(lo, hi, 0.2, 4.05, -0.14, bar=0.0, **glass)
        battens(f, shapely.box(0, 0.0, f.L, ev - 0.3).difference(shapely.union_all([g for g, _ in got])), green)
        for _, g in got:
            f.sheet(g, 0.03, -0.05, **WHITE)
    north.sheet(gable_shape(north.L, -1.0, ev, rd), 0.0, **green)
    north.pane(c - 0.95, c + 0.95, 0.1, 2.3, 0.02, (2, 0), bar=0.08, **glass)
    for (x0, y0, x1, y1), low, high, turn in (((-9.4, 8.0, -X, 11.5), 12.2, 14.3, 0), ((X, 7.6, 9.0, 13.0), 11.9, 13.4, 1)):
        ring = C.rect(x0, y0, x1, y1)
        walls(b, ring, G - 1.0, Z(low), **green)
        eaves = C.rect(x0 - 0.35, y0 - 0.35, x1 + 0.35, y1 + 0.35)
        q = [np.array(up(p, Z(low))) for p in ccw(eaves)]
        m = [np.array(C.at((x0 + x1) / 2 + s, (y0 + y1) / 2, Z(high))) for s in ((1.6, -1.6) if turn == 0 else (0.4, -0.4))]
        # A small hipped roof; corners of the plan run south-west, south-east, north-east, north-west.
        i = int(np.argmin([k[0] - k[2] for k in q]))
        q = q[i:] + q[:i]
        for p in ([q[0], q[1], m[0], m[1]], [q[1], q[2], m[0], m[0]], [q[2], q[3], m[1], m[0]], [q[3], q[0], m[1], m[1]]):
            facing(b, [p], UP, **RED)
        walls(b, eaves, Z(low) - 0.16, Z(low), **natural)
        under(b, eaves, Z(low) - 0.16, **natural)
    # Crossed struts in the open gable and curved brackets at the front corners.
    P = lambda x, y, h: C.at(x, y, G + h)
    k = (rd - ev) / X
    at = lambda x: rd - abs(x) * k - 0.24
    for s in (-1, 1):
        b.beam(P(-s * 5.7, -0.93 - 0.05 * (s + 1), at(5.7)), P(s * 1.75, -0.93 - 0.05 * (s + 1), at(1.75)), 0.1, 0.2, **natural)
    for f, s in ((south, 0.0), (south, south.L)):
        way = -1 if s == 0 else 1
        g = shapely.Polygon([(s, ev - 1.9)] + [(s + way * 0.95 * (1 - np.cos(a)), ev - 1.9 + 1.25 * np.sin(a)) for a in np.linspace(0, np.pi / 2, 7)] + [(s + way * 0.95, ev - 0.5), (s, ev)])
        f.sheet(g, 0.02, -0.16, **green)
        flatten(b, g, lambda q: f.at(q[:, 0], q[:, 1], -0.16), -f.away, turn=True, **green)
    hedge(b, [C(-6.2, -1.7), C(7.0, -1.7), C(7.0, 7.0)], G, h=0.95, w=0.9, color=(34, 46, 28))
    S.place("elmwood-chapel", "Elmwood Cemetery chapel", "Chapel beside the entrance, built in the manner of the old cottage across the drive.", grow(C.rect(-9.4, -1.2, 9.0, 13.0), 0.3), G, RIDGE)


def build(S):
    bridge(S)
    cottage(S)
    chapel(S)
    b, d = S.on(Z(8.6))
    p = (-7.5, -15.0)  # iron planter beside the drive
    y = S.ground(p)
    urn(d, p, y, 1.25, 12, plant=(60, 78, 44), color=(30, 30, 30), mat=PAINT)
