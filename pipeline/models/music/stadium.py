"""Simmons Bank Liberty Stadium as it stands since September 2026: the bowl of 1965 with the new west tower.

Rows, rim, press box, boards and low buildings from the lidar of 2017. The west tower was measured in a photograph of 2026
whose camera was found from the lines of the field (error 3 pixels, about 0.1 m); its plan from the aerial photograph of June
2025, when its steel stood; its street side from the published drawings, because no photograph of it was found.
u runs along the field to the south-east, v to the north-east, heights count from the field.
"""
from .kit import *  # noqa: F403

FIELD = 88.79 - NAVD
# Radius every ten degrees from +u: front of the upper stand (8.5 m above the field), and the outer rim.
FRONT = [84.7, 84.5, 83.2, 80.8, 77.1, 72.1, 66.7, 62.1, 59.2, 58.3, 59.6, 62.8, 67.0, 71.4, 75.1, 77.9, 79.7, 80.7, 80.5, 79.1, 76.5, 73.3, 69.4, 64.8, 59.9, 55.6, 53.0, 52.2, 53.2, 56.0, 60.8, 66.7, 72.2, 76.8, 80.6, 83.4]
RIM = [94.9, 96.1, 98.8, 102.3, 105.2, 106.9, 107.3, 106.9, 106.3, 106.0, 105.9, 106.0, 105.8, 104.7, 102.3, 98.9, 95.3, 92.5, 91.5, 92.1, 93.9, 96.0, 97.9, 99.5, 100.7, 101.9, 103.0, 103.8, 104.0, 103.7, 102.9, 102.0, 100.8, 99.2, 97.2, 95.5]
# Height of the rows by the distance behind that front.
RISE = [(-19.0, 1.4), (-4.5, 6.5), (-4.49, 6.5), (-1.8, 6.5), (-1.79, 7.7), (0, 8.5), (3.4, 10), (7.6, 12), (12.2, 14), (16.4, 16), (20.6, 18), (24.6, 20), (28.9, 22), (32.7, 24), (36.7, 26), (40.5, 28), (43.0, 29.2), (48.0, 31.3), (56.0, 34.0)]
# Stairs with their openings to the lower gangway, metres east and north of (7529, -2648); then the upper openings on the east.
DOORS = [(-25.1, 73.8), (-9.5, 74.8), (6.2, 70.2), (20.9, 61.9), (28.8, 51.8), (38.9, 37.6), (48.5, 24.2), (58.6, 10), (65, -1.6), (69.6, -18.1), (68.7, -33.7), (63.2, -47.5), (52.1, -59.5), (41.1, -68.7),
         (28.2, -74.2), (14.4, -75.1), (5.6, -74.2), (-4.9, -71.5), (-68.7, 17.2), (-68.7, 27.9), (-65.6, 37.6), (-60.6, 49), (-52.3, 60.6), (-39.8, 68.7)]
UPPER = [(24.6, 87.7), (40.2, 81.2), (51.2, 66.5), (63.2, 54.5), (74.2, 40.7), (81.6, 25.1), (91.7, 8.6), (93.5, -8)]
N = 56  # bays of the outer ring
CUT = (317.0, 586.5)  # the upper stand runs between these directions, the west tower stands in the gap
WORDS = [(270.0, "UNIVERSITY OF MEMPHIS"), (90.0, "MEMPHIS TIGERS")]  # on the field walls below the long stands
WHITE = dict(color=(198, 196, 188), mat=MATTE)
STAND = dict(color=(150, 148, 142), mat=CONCRETE)
RAW = dict(color=(134, 129, 118), mat=CONCRETE)
HALO = dict(color=(170, 168, 162), mat=MATTE)
NAVY = dict(color=(20, 40, 96), mat=PAINT)
CHAIR = dict(color=(28, 62, 158), mat=PAINT)
RAIL = dict(color=(44, 74, 128), mat=PAINT)
PANEL = dict(color=(88, 92, 95), mat=CLADDING)
SIDE = dict(color=(122, 128, 133), mat=CLADDING)
SMOKE = dict(color=(62, 65, 68), mat=PAINT)
BLOCKS = dict(color=(66, 64, 62), mat=BRICK, grain=0.4)
BLACK = dict(color=(18, 19, 21), mat=PAINT)
STEEL = dict(color=(190, 192, 190), mat=PAINT)
LINE = dict(color=(206, 208, 202), mat=PAINT)
GAME = dict(prog=SHOW)


def polar(table, a):
    x = np.arange(-2, 39) * 10.0
    from scipy.interpolate import CubicSpline

    return CubicSpline(x, np.take(table, np.arange(-2, 39) % 36))(np.asarray(a, float) % 360.0)


class Oval:
    """The front of the upper stand as a closed line: s metres along it, t metres outwards. Rows are its parallels."""

    def __init__(self):
        a = np.radians(np.arange(0, 720, 0.5))
        r = polar(FRONT, np.degrees(a))
        self.p = np.stack([r * np.cos(a), r * np.sin(a)], 1)
        self.s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(self.p, axis=0).T))])
        g = np.gradient(self.p, axis=0)
        g /= np.linalg.norm(g, axis=1, keepdims=True)
        self.n = np.stack([g[:, 1], -g[:, 0]], 1)
        self.L = self.s[720]
        t = np.arange(0, 62, 0.1)
        q = self.p[:, None] + self.n[:, None] * t[None, :, None]
        out = np.hypot(q[..., 0], q[..., 1]) >= polar(RIM, np.degrees(np.arctan2(q[..., 1], q[..., 0])))
        self.r = t[np.argmax(out, 1)]

    def _at(self, table, s):
        s = np.asarray(s, float)
        if table.ndim == 1:
            return np.interp(s, self.s, table)
        return np.stack([np.interp(s, self.s, table[:, k]) for k in range(2)], -1)

    def at(self, s, t):
        s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float))
        return self._at(self.p, s) + self._at(self.n, s) * t[..., None]

    def rim(self, s):
        """Distance from the front to the rim."""
        return self._at(self.r, s)

    def of(self, angle):
        """Place along the line in a direction from the middle of the field, degrees; may go once more round."""
        return float(np.interp(angle, np.arange(0, 720, 0.5), self.s))

    def near(self, u, v):
        d = np.hypot(*(self.p[:720] - [u, v]).T)
        return float(self.s[np.argmin(d)])


def height(t):
    a = np.array(RISE)
    return np.interp(t, a[:, 0], a[:, 1])


class Bowl:
    """The stadium's frame: plan points u, v and heights above the field to scene points."""

    def __init__(self, S):
        self.S, self.F, self.o = S, S.frame(7524.5, -2648.5, -53.8), Oval()

    def __call__(self, q):
        """Plan points of the field to plan points of the sheet."""
        q = np.asarray(q, float)
        a = np.asarray([self.F(0, 0), self.F(1, 0), self.F(0, 1)], float)
        return a[0] + q[..., :1] * (a[1] - a[0]) + q[..., 1:2] * (a[2] - a[0])

    def up(self, q, h):
        q = self(q)
        return np.stack([q[..., 0], np.broadcast_to(np.asarray(h, float) + FIELD, q.shape[:-1]), -q[..., 1]], -1)

    def row(self, s, t, h):
        return self.up(self.o.at(s, t), h)

    def face(self, p, q):
        a, c = self(np.array([p, q], float))
        return self.S.face(tuple(a), tuple(c), FIELD)

    def toward(self, p, q, r):
        """The side between two points that is seen from a third."""
        f = self.face(p, q)
        return f if np.array(f.o) @ (np.asarray(self(np.asarray(r, float))) - f.a) > 0 else self.face(q, p)

    def ring(self, pts):
        return [tuple(x) for x in self(np.asarray(pts, float))]

    def strip(self, b, s0, s1, t0, t1, h0, h1, n=1, limit=True, rows=0.0, **look):
        """A band along the stand between two rows, cut off at the rim. rows: metres between the lines of its material."""
        s = np.linspace(s0, s1, n + 1)
        out, uv = [], []
        for a, c in zip(s, s[1:]):
            ta = tc = t1
            if limit:
                ra, rc = float(self.o.rim(a)), float(self.o.rim(c))
                if max(ra, rc) <= t0:
                    continue
                if min(ra, rc) < t0:  # only a part of this piece lies inside the rim
                    k = (t0 - ra) / (rc - ra)
                    a, c = (a, a + (c - a) * k) if ra > rc else (a + (c - a) * k, c)
                    ra, rc = float(self.o.rim(a)) + 1e-3, float(self.o.rim(c)) + 1e-3
                ta, tc = min(t1, max(ra, t0)), min(t1, max(rc, t0))
            f = lambda t: h0 + (h1 - h0) * (t - t0) / (t1 - t0)
            out.append([self.row(a, t0, h0), self.row(a, ta, f(ta)), self.row(c, tc, f(tc)), self.row(c, t0, h0)])
            if rows:
                g, o = 0.28 / rows, np.floor(t0 / rows) * rows
                uv.append([((t0 - o) * g, 0.0), ((ta - o) * g, 0.0), ((tc - o) * g, c - a), ((t0 - o) * g, c - a)])
        if out:
            quads(b, np.array(out), uv=uv or None, **look)

    def riser(self, b, s0, s1, t, h0, h1, n=1, toward=-1, limit=True, **look):
        """An upright band along a row; toward -1: it faces the field."""
        s = np.linspace(s0, s1, n + 1)
        out = []
        for a, c in zip(s, s[1:]):
            if limit:
                ra, rc = float(self.o.rim(a)), float(self.o.rim(c))
                if max(ra, rc) <= t:
                    continue
                if min(ra, rc) < t:
                    k = (t - ra) / (rc - ra)
                    a, c = (a, a + (c - a) * k) if ra > rc else (a + (c - a) * k, c)
            p, q = (c, a) if toward < 0 else (a, c)
            out.append([self.row(p, t, h0), self.row(q, t, h0), self.row(q, t, h1), self.row(p, t, h1)])
        if out:
            quads(b, np.array(out), **look)


def turf(S, B):
    b, d = S.main, S.fine
    h = 0.16
    lawn = [tuple(B.o.at(s, -15.0)) for s in np.linspace(0, B.o.L, 90, endpoint=False)]
    lid(b, B.ring(lawn), FIELD + h, color=(38, 62, 28), mat=MATTE)  # artificial, so not TURF, which turns to straw in winter
    q = lambda u0, u1, v0, v1, k=0.0: B.up(np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]), h + k)
    X, V = 54.864, 24.384
    for s in (-1, 1):
        a, c = sorted((s * 45.72, s * X))
        quads(b, [q(a, c, -V, V, 0.02)], color=(22, 58, 112), mat=MATTE)
    w = 1.83
    for r in ((-X - w, X + w, V, V + w), (-X - w, X + w, -V - w, -V), (-X - w, -X, -V, V), (X, X + w, -V, V)):
        quads(b, [q(*r, 0.03)], **LINE)
    quads(b, [q(4.572 * k - 0.09, 4.572 * k + 0.09, -V, V, 0.035) for k in range(-10, 11)], **LINE)
    # Marks at every yard, numbers with their arrows, benches of the teams.
    y = 0.9144
    k = np.array([i for i in range(-49, 50) if i % 5])
    for v in (-V + 0.3, -6.096, 6.096, V - 0.3 - 0.61):
        quads(d, [q(y * i - 0.05, y * i + 0.05, v, v + 0.61, 0.035) for i in k], **LINE)
    quads(d, [q(4.572 * i - 0.61, 4.572 * i + 0.61, v - 0.05, v + 0.05, 0.036) for i in range(-9, 10) for v in (-6.096, 6.096)], **LINE)
    way = lambda u, v: B.up(np.array([(u, v)], float), 0)[0] - B.up(np.array([(0.0, 0.0)]), 0)[0]
    for i in range(-4, 5):
        for sg, v in ((1, -V + 7.3), (-1, V - 7.3)):
            for ch, off in zip(str(50 - 10 * abs(i)), (-1.15, 1.15)):
                d.text(ch, B.up(np.array([(9.144 * i + sg * off, v)]), h + 0.04)[0], right=way(sg, 0), up=way(0, sg), cap=1.83, font="alfa-slab-one", depth=0.0, curve=3, color=LINE["color"], mat=PAINT)
    # The words on the end zones read from the middle of the field.
    for s in (-1, 1):
        b.text("MEMPHIS", B.up(np.array([(s * (45.72 + 2.2), 0.0)]), h + 0.05)[0], right=way(0, -s), up=way(s, 0), cap=4.8, font="alfa-slab-one", depth=0.0, curve=2, spacing=1.0, color=(204, 206, 204), mat=PAINT)
    # A block letter in the middle.
    for cap, col, k in ((9.6, (206, 208, 204), 0.045), (8.4, (22, 58, 118), 0.055)):
        g, wide = letters("M", cap, "alfa-slab-one", curve=2)
        g = shapely.affinity.translate(g.buffer(0.0), -wide / 2, -cap / 2)
        flatten(b, g, lambda z: B.up(np.stack([-z[:, 0], -z[:, 1]], 1), h + k), UP, color=col, mat=PAINT)
    # Goal posts.
    for s in (-1, 1):
        g = dict(color=(206, 200, 40), mat=PAINT)
        x = s * (X + 1.9)
        b.beam(B.up(np.array([(x, 0)]), 0)[0], B.up(np.array([(x, 0)]), 2.6)[0], 0.18, 0.18, **g)
        b.beam(B.up(np.array([(x, 0)]), 2.55)[0], B.up(np.array([(s * X, 0)]), 3.05)[0], 0.18, 0.18, **g)
        b.beam(B.up(np.array([(s * X, -2.82)]), 3.05)[0], B.up(np.array([(s * X, 2.82)]), 3.05)[0], 0.16, 0.16, **g)
        for v in (-2.82, 2.82):
            b.beam(B.up(np.array([(s * X, v)]), 3.05)[0], B.up(np.array([(s * X, v)]), 13.7)[0], 0.12, 0.12, **g)
    for sv in (-1, 1):
        for u0 in (-14.0, 2.0):
            f = B.face((u0, sv * (V + 5.0)), (u0 + 12.0, sv * (V + 5.0))) if sv < 0 else B.face((u0 + 12.0, sv * (V + 5.0)), (u0, sv * (V + 5.0)))
            f.blocks([(0, 12, 0.5, 0.62), (0, 12, 0.85, 1.15)], [0.35, -0.05], [-0.1, -0.12], fine=True, **RAIL)


def inner(s_angle):
    """Distance of the field wall from the front of the upper stand: the east side starts lower and further in."""
    e = max(0.0, np.sin(np.radians(s_angle)))
    return -16.6 - 2.0 * e ** 1.5


def openings(B):
    """Along the front of the upper stand: both its ends, the stairs with their openings, the openings of the upper ring."""
    first, last = B.o.of(CUT[0]), B.o.of(CUT[1])

    def along(e, n):
        x, y = np.asarray(B.S.local([(7529 + e, -2648 + n)])[0]) - np.asarray(B.F(0, 0))
        a = np.radians(-53.8)
        return B.o.near(x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a))

    doors = [along(*q) for q in DOORS]
    return first, last, sorted(s if s >= first - 1 else s + B.o.L for s in doors), [along(*q) for q in UPPER]


def stands(S, B):
    b, d, o = S.main, S.fine, B.o
    ang = lambda s: np.degrees(np.arctan2(*(o.at(s, 0.0)[::-1]))) % 360
    first, last, doors, upper = openings(B)
    cuts = [first, *doors, last]
    T = [t for t, _ in RISE if t >= -1.79 and t < 55]
    low, high = dict(color=(112, 122, 140), mat=CORRUGATED), dict(color=(150, 154, 158), mat=CORRUGATED)
    steps = dict(color=(142, 141, 136), mat=CONCRETE)
    plank = lambda t: dict(color=(104, 122, 156), mat=PAINT) if t < 15 else dict(color=(158, 163, 168), mat=METAL)
    HALF = 1.45
    # Upper stand, one field between two stairs at a time.
    for i, (s0, s1) in enumerate(zip(cuts, cuts[1:])):
        n = max(2, int(np.ceil((s1 - s0) / 6.2)))
        g0, g1 = (HALF if i else 0.5), (HALF if i < len(cuts) - 2 else 0.5)
        for t0, t1 in zip(T, T[1:]):
            a, c = (s0, s1) if t0 >= 3.4 else (s0 + g0, s1 - g1)
            B.strip(b, a, c, t0, t1, height(t0) - 0.42, height(t1) - 0.42, n, rows=0.8, **(low if t0 < 14 else high))
        B.riser(b, s0 + g0, s1 - g1, -1.8, 6.4, 7.5, n, **WHITE)
        t = -1.8
        while t < 52:
            hh = float(height(t + 1e-3))
            before = float(height(t - 0.8)) if t > -1.7 else 6.5
            a, c = (s0 + g0, s1 - g1) if t < 3.3 else (s0, s1)
            if float(np.max(o.rim(np.linspace(a, c, 5)))) <= t:
                break
            B.strip(d, a, c, t, t + 0.8, hh, hh, n, **steps)
            B.riser(d, a, c, t, before, hh, n, ao=0.7, **steps)
            p0, p1 = max(a, s0 + 0.65), min(c, s1 - 0.65)
            if t > -1.7:
                B.strip(d, p0, p1, t - 0.3, t + 0.02, hh + 0.05, hh + 0.05, n, **plank(t))
                B.riser(d, p0, p1, t - 0.3, hh - 0.04, hh + 0.05, n, **plank(t))
            t += 0.8
    # Lower stand and the gangway above it, all the way round.
    k = int(o.L / 6.0)
    ss = np.linspace(0, o.L, k + 1)
    for a, c in zip(ss, ss[1:]):
        g = ang((a + c) / 2)
        t0 = inner(g)
        chairs = 62 < g < 118 or 238 < g < 302
        tone = dict(color=(30, 58, 138), mat=CORRUGATED) if chairs else dict(color=(98, 106, 124), mat=CORRUGATED)
        B.strip(b, a, c, t0, -4.5, height(t0) - 0.4, 6.1, 1, limit=False, rows=0.8, **tone)
        B.strip(b, a, c, -4.5, -1.5, 6.5, 6.5, 1, limit=False, **STAND)
        B.riser(b, a, c, -4.5, 5.9, 6.5, 1, limit=False, **STAND)
        top = float(height(t0)) + (0.55 if not (45 < g < 135) else 0.35)
        banner = 239 < g < 301 or 66 < g < 114
        B.riser(b, a, c, t0 - 0.02, -0.2, top, 1, limit=False, **(NAVY if banner else dict(color=(150, 151, 150), mat=PAINT) if g < 200 or g > 340 else WHITE))
        B.riser(b, a, c, t0 + 0.2, float(height(t0)) - 0.3, top, 1, toward=1, limit=False, **STAND)
        B.strip(b, a, c, t0 - 0.02, t0 + 0.2, top, top, 1, limit=False, **STAND)
        t = -4.5 - 0.8
        while t > t0 + 0.9:
            hh = float(height(t))
            B.strip(d, a, c, t, t + 0.8, hh, hh, 1, limit=False, **steps)
            B.riser(d, a, c, t, hh - 0.32, hh, 1, limit=False, ao=0.7, **steps)
            if chairs:
                B.riser(d, a + 0.06, c - 0.06, t + 0.62, hh + 0.38, hh + 0.88, 1, limit=False, **(CHAIR | dict(mat=CORRUGATED, grain=0.56)))
                B.strip(d, a + 0.06, c - 0.06, t + 0.2, t + 0.62, hh + 0.45, hh + 0.4, 1, limit=False, **CHAIR)
                B.riser(d, a + 0.06, c - 0.06, t + 0.2, hh + 0.33, hh + 0.45, 1, limit=False, **CHAIR)
            else:
                B.strip(d, a + 0.06, c - 0.06, t - 0.28, t + 0.02, hh + 0.05, hh + 0.05, 1, limit=False, color=(56, 72, 116), mat=PAINT)
                B.riser(d, a + 0.06, c - 0.06, t - 0.28, hh - 0.04, hh + 0.05, 1, limit=False, color=(56, 72, 116), mat=PAINT)
            t -= 0.8
    # Stairs of the lower stand, rails along the gangway.
    for s in np.arange(0, o.L, o.L / 40):
        t0 = inner(ang(s))
        B.strip(d, s - 0.6, s + 0.6, t0, -4.5, height(t0) + 0.12, 6.62, 1, limit=False, color=(170, 170, 164), mat=CONCRETE)
    for h, w in ((1.05, 0.05), (0.55, 0.035)):
        for a, c in zip(ss, ss[1:]):
            d.beam(B.row(a, -4.4, 6.5 + h), B.row(c, -4.4, 6.5 + h), w, w, **RAIL)
    for s in np.arange(0, o.L, 2.6):
        d.beam(B.row(s, -4.4, 6.5), B.row(s, -4.4, 7.55), 0.045, 0.045, caps=False, **RAIL)
    # Openings to the gangway: cheeks, dark mouth, blue board with its number.
    for i, s in enumerate(doors):
        mouth(S, B, s, -1.8, 4.4, 6.5, 100 + (i + 14) % 24 + 1)
    for s in upper:
        crown(S, B, s, 20.6)
    # Both ends of the upper stand towards the tower: raw concrete stairs in section, a rail on top.
    for s, side in ((first, 1), (last, -1)):
        r = float(o.rim(s))
        p, q = o.at(s, -1.8), o.at(s, r + 0.3)
        f = B.face(p, q) if side > 0 else B.face(q, p)
        x = np.array([-1.8, *[t for t in T if -1.0 < t < r], r + 0.3])
        z = height(x) - 0.05
        g = shapely.Polygon([*zip(x + 1.8, z), (r + 2.1, z[-1] - 2.2), (6.0, 6.5), (0, 6.2)])
        if side < 0:
            g = shapely.affinity.affine_transform(g, [-1, 0, 0, 1, f.L, 0])
        f.sheet(g.buffer(0), 0.25, -0.5, **RAW)
        for h, w in ((1.0, 0.05), (0.5, 0.035)):
            for a, c in zip(x, x[1:]):
                d.beam(B.row(s, a, float(height(a)) + h), B.row(s, c, float(height(c)) + h), w, w, **RAIL)
    # The rim: a wall behind the last row, white towards the field.
    m = 108
    e = np.linspace(first, last, m + 1)
    wall = lambda s: float(height(o.rim(s))) + 1.25 + 0.65 * abs(np.cos(np.radians(ang(s))))
    rows = []
    for a, c in zip(e, e[1:]):
        ra, rc, za, zc = float(o.rim(a)), float(o.rim(c)), wall(a), wall(c)
        rows.append([B.row(c, rc, zc - 2.6), B.row(a, ra, za - 2.6), B.row(a, ra, za), B.row(c, rc, zc)])
        quads(b, [[B.row(a, ra, za), B.row(a, ra + 0.4, za), B.row(c, rc + 0.4, zc), B.row(c, rc, zc)]], **HALO)
    quads(b, np.array(rows), **WHITE)
    return wall


def mouth(S, B, s, t0, t1, floor, number):
    b, d, w = S.main, S.fine, 1.3
    o = B.o
    x = np.linspace(t0, t1, 4)
    for side in (-1, 1):
        p, q = o.at(s + side * w, t0), o.at(s + side * w, t1)
        top = [(k - t0, float(height(k + 0.01)) + 0.85) for k in x]
        top[0] = (0.0, floor + 1.7)
        g = shapely.Polygon([(0, floor - 0.1), (t1 - t0, floor - 0.1), *top[::-1]])
        f = B.face(p, q)
        f.sheet(g, 0.0, -0.18, **WHITE)
        B.face(q, p).sheet(shapely.affinity.affine_transform(g, [-1, 0, 0, 1, t1 - t0, 0]), 0.18, **WHITE)
    B.strip(b, s - w, s + w, t0 - 0.1, t1, floor, floor, 1, limit=False, **STAND)
    h = float(height(t1)) + 0.95
    f = B.toward(o.at(s - w, t1), o.at(s + w, t1), o.at(s, t0))
    f.wall(0, f.L, floor, floor + 2.3, 0.0, color=(14, 15, 17), mat=PAINT, light=0.0015, prog=WITH_LAMPS)
    f.blocks([(0, f.L, floor + 2.3, h)], 0.25, 0.0, faces="ftb", **NAVY)
    f.text(str(number), f.L / 2, h - 0.75, 0.42, 0.26, "montserrat", weight=700, fine=True, depth=0.0, color=(214, 216, 214), mat=PAINT, curve=2)


def crown(S, B, s, t):
    """An opening of the upper ring on the east side: a white box with a blue board that looks over the rows."""
    o, w = B.o, 1.5
    h = float(height(t))
    f = B.toward(o.at(s - w, t + 3.4), o.at(s + w, t + 3.4), o.at(s, t))
    top = float(height(t + 3.4))
    f.wall(0.2, f.L - 0.2, h + 0.2, top + 1.0, 0.45, color=(16, 17, 19), mat=PAINT)
    f.blocks([(0, f.L, top + 0.6, top + 1.9)], 0.5, -0.3, faces="flrtb", **NAVY)
    for x0, x1 in ((0, 0.2), (f.L - 0.2, f.L)):
        f.blocks([(x0, x1, h + 0.1, top + 1.2)], 3.0, 0.0, faces="flrt", **WHITE)


def halo(S, B, wall):
    """The ring outside: the smooth band on top, columns with arches, slanting beams under the rows."""
    b, d, o = S.main, S.fine, B.o
    a = np.arange(N + 1) * 360.0 / N + 180.0 / N  # the middle of a bay lies on the axis of the tower
    R = lambda k: float(polar(RIM, k)) + 0.45
    P = lambda k, out=0.0: np.array([(R(k) + out) * np.cos(np.radians(k)), (R(k) + out) * np.sin(np.radians(k))])
    # Height of the band: over the west tower's bays it goes on as the old rim did.
    def top(k):
        q = P(k, -0.45)
        s = o.near(*q)
        t = float(np.hypot(*(q - o.at(s, 0.0))))
        return float(height(t)) + 1.25 + 0.65 * abs(np.cos(np.radians(k)))

    fine = np.arange(1, 2 * N + 2) * 180.0 / N
    z = np.array([top(k) for k in fine])
    z = np.convolve(np.concatenate([z[-5:-1], z, z[1:5]]), np.hanning(9) / np.hanning(9).sum(), "same")[4:-4]
    BAND = 3.3
    out, cap, low = [], [], []
    for i in range(2 * N):
        p, q = P(fine[i]), P(fine[i + 1])
        pi, qi = P(fine[i], -1.6), P(fine[i + 1], -1.6)
        ph, qh = P(fine[i], -0.45), P(fine[i + 1], -0.45)
        out.append([B.up(p, z[i] - BAND), B.up(q, z[i + 1] - BAND), B.up(q, z[i + 1]), B.up(p, z[i])])
        cap.append([B.up(p, z[i]), B.up(q, z[i + 1]), B.up(qh, z[i + 1]), B.up(ph, z[i])])
        low.append([B.up(pi, z[i] - BAND), B.up(qi, z[i + 1] - BAND), B.up(q, z[i + 1] - BAND), B.up(p, z[i] - BAND)])
        if 236 < fine[i] < 307:  # behind the band stands no row here
            out.append([B.up(qh, z[i + 1] - BAND), B.up(ph, z[i] - BAND), B.up(ph, z[i]), B.up(qh, z[i + 1])])
    quads(b, np.array(out), **HALO)
    quads(b, np.array(cap), **HALO)
    quads(b, np.array(low), ao=0.55, **HALO)
    for i in range(N):
        k0, k1 = a[i], a[i + 1]
        mid = (k0 + k1) / 2
        west = 241 < mid < 299
        p, q = P(k0, -0.35), P(k1, -0.35)
        f = B.face(p, q)
        z0, z1 = z[2 * i] - BAND, z[2 * i + 2] - BAND
        g0 = S.ground(tuple(B((p + q) / 2))) - FIELD
        foot = 14.3 if 52 < mid < 126 else g0
        room = min(z0, z1) - foot
        rise = min(3.9, room * 0.42)
        crown_ = min(z0, z1) - 0.5
        spring = crown_ - rise
        w = 1.35 if west else 1.1
        x = np.linspace(0, np.pi, 13)
        c, r = f.L / 2, f.L / 2 - w / 2
        arch = shapely.Polygon([(w / 2, spring - 9), *zip(c - r * np.cos(x), spring + rise * np.sin(x)), (f.L - w / 2, spring - 9)])
        body = shapely.Polygon([(0, spring - 0.3), (f.L, spring - 0.3), (f.L, z1 + 0.1), (0, z0 + 0.1)])
        look = dict(color=(172, 171, 166), mat=MATTE) if west else RAW
        g = body.difference(arch)
        f.sheet(g, 0.0, -0.7, **look)
        f2 = B.face(q, p)
        f2.sheet(shapely.affinity.affine_transform(g, [-1, 0, 0, 1, f.L, 0]), 0.7, ao=0.7, **look)
        f.blocks([(-w / 2, w / 2, g0 - 1.5, spring + 0.7)], 0.05, -1.15, faces="flrtb", **look)
        if west:
            glaze(S, B, f, w, g0, spring, crown_, rise, arch, i, abs(mid - 270) < 1)
        else:
            # A slanting beam under the rows, and the back wall of the concourse.
            s = o.near(*P(k0, -0.45))
            t = float(o.rim(s))
            b.beam(B.row(s, t - 0.2, z0 + BAND - 4.2), B.row(s, 3.0, 8.0), 0.6, 1.3, **RAW)
        if not west:
            s0, s1 = o.near(*p), o.near(*q)
            if s1 < s0:
                s1 += o.L
            r0 = float(o.rim(s0))
            for t0, t1 in ((2.0, r0 * 0.5), (r0 * 0.5, r0)):
                quads(b, [[B.row(s0, t0, float(height(t0)) - 0.9), B.row(s0, t1, float(height(t1)) - 0.9), B.row(s1, t1, float(height(t1)) - 0.9), B.row(s1, t0, float(height(t0)) - 0.9)]], color=(96, 92, 86), mat=CONCRETE, ao=0.6)
            t = min(5.0, r0 - 3.0)
            B.riser(b, s0, s1, t, 0.5, float(height(t)) - 0.8, 1, toward=1, limit=False, color=(98, 100, 102), mat=CONCRETE, ao=0.75, light=0.0012, prog=WITH_LAMPS)
    return z


def glaze(S, B, f, w, g0, spring, crown_, rise, arch, i, middle):
    """A bay of the west side: glass under the arch, upright metal below, an open ground floor."""
    s0, s1 = w / 2, f.L - w / 2
    mid = (g0 + spring) / 2 + 1.0
    door = g0 + 4.6
    n = 6
    glass = dict(frame=(70, 74, 78), glass=(30, 38, 44), use=CIVIC, level=0.011, cool=0.3, blinds=0.0, mirror=0.25)
    f.pane(s0, s1, mid, spring, -0.75, mull=(n, max(2, int((spring - mid) / 1.7))), bar=0.07, color=(70, 74, 78), mat=PAINT, cell=(i, 0), **glass)
    head = arch.intersection(shapely.box(0, spring - 1e-3, f.L, 99))
    f.sheet(head, -0.76, color=(34, 42, 48), mat=GLASS)
    for k in range(1, n):
        x = s0 + (s1 - s0) * k / n
        y = spring + rise * np.sqrt(max(0.0, 1 - ((x - f.L / 2) / (f.L / 2 - w / 2)) ** 2))
        f.blocks([(x - 0.04, x + 0.04, spring, y)], -0.7, -0.76, faces="flr", fine=True, color=(70, 74, 78), mat=PAINT)
    f.blocks([(s0, s1, spring - 0.06, spring + 0.06)], -0.7, -0.76, faces="ftb", fine=True, color=(70, 74, 78), mat=PAINT)
    f.wall(s0, s1, door, mid, -0.8, color=(142, 144, 145), mat=CORRUGATED)
    f.blocks([(s0, s1, door - 0.4, door), (s0, s1, mid - 0.15, mid + 0.15)], -0.55, -0.8, faces="ftb", color=(70, 74, 78), mat=PAINT)
    if middle:
        f.blocks([(s0 + 0.2, s1 - 0.2, door + 0.4, mid + 3.4)], -0.35, -0.7, faces="flrtb", **NAVY)
        f.text("M", f.L / 2, door + 2.6, 5.4, -0.34, "alfa-slab-one", depth=0.03, color=(206, 208, 206), mat=PAINT, curve=2, light=0.0016, prog=WITH_LAMPS)
        f.text("WELCOME TO MEMPHIS FOOTBALL", f.L / 2, door + 1.0, 0.62, -0.34, "archivo-black", wide=f.L - 2.6, depth=0.02, color=(206, 208, 206), mat=PAINT, curve=2)
        f.blocks([(s0, s1, door - 0.9, door - 0.5)], 3.2, -0.8, color=(196, 196, 192), mat=PAINT)
        f.wall(s0, s1, door - 0.95, door - 0.9, 0.0, color=(200, 200, 196), mat=PAINT)
    else:
        f.win(s0, s1, g0 - 0.3, door - 0.4, 1, 3, dict(w=2.9, h=3.6, lift=0.2, recess=0.1, mull=(0.97, 2.5), bar=0.07, shop=True) | (glass | dict(level=0.012)), out=-1.4, color=(82, 80, 77), mat=BRICK, grain=0.4)


def tower(S, B):
    """The west tower: club levels with four balconies under a canopy with a slot of lamps, over the open plaza."""
    b, d = S.main, S.fine
    PLAZA = 6.62
    # Front line with a slight sweep, the back along the old ring.
    sweep = lambda u: -72.6 + 2.6 * (np.asarray(u, float) / 47.0) ** 2
    U = np.linspace(-43, 43.4, 9)
    front = np.stack([U, sweep(U)], 1)
    back = np.array([(47.6, -84.5), (36, -90.0), (24, -93.6), (8, -96.0), (-8, -95.8), (-22, -92.8), (-34, -88.0), (-46.2, -81.8)])
    plan = [(-46.4, -72.4), *[tuple(x) for x in np.stack([U, sweep(U) - 4.2], 1)], (47.8, -72.4), *[tuple(x) for x in back]]
    ring = lambda pts: B.ring(pts)
    # Plaza between the lower stand and the tower, seen through to the street.
    o = B.o
    edge = [tuple(o.at(s, -1.6)) for s in np.linspace(o.of(228), o.of(315), 14)]
    rim = [((float(polar(RIM, k)) - 5.5) * np.cos(np.radians(k)), (float(polar(RIM, k)) - 5.5) * np.sin(np.radians(k))) for k in np.linspace(307, 236, 16)]
    floor = ring([*edge, *rim])
    lid(b, floor, FIELD + PLAZA, color=(150, 147, 140), mat=CONCRETE)
    for p, q in zip(rim, rim[1:]):
        f = B.toward(p, q, (0.0, -300.0))
        f.wall(0, f.L, 0.0, PLAZA, 0.0, **RAW)
    gate, top_ = B.ring([(0.0, -102.8), (0.0, -98.4)])
    g = S.ground(gate)
    stairs(b, gate, top_, g + 0.05, FIELD + PLAZA + 0.01, 10.0, color=(158, 155, 147), mat=CONCRETE)
    quads(d, [B.up(np.array([(u - 0.05, -48.0), (u + 0.05, -48.0), (u + 0.05, -72.0), (u - 0.05, -72.0)]), PLAZA + 0.02) for u in np.arange(-40, 42, 6.0)], color=(118, 115, 108), mat=CONCRETE)
    # Ground floor: dark block walls at both sides, columns and daylight in the middle.
    for u0, u1 in ((-47.6, -16.0), (15.5, 46.6)):
        f = B.face((u1, -75.5), (u0, -75.5))
        f.wall(0, f.L, PLAZA - 0.5, 12.3, 0.0, **BLOCKS)
        n = 3
        for k in range(n):
            x = f.L * (k + 0.5) / n
            f.blocks([(x - 2.4, x + 2.4, PLAZA, PLAZA + 2.6)], 0.06, 0.0, faces="flrt", color=(28, 29, 31), mat=PAINT)
            f.pane(x - 2.3, x + 2.3, PLAZA + 0.05, PLAZA + 2.5, 0.08, mull=(4, 1), bar=0.06, color=(60, 62, 64), mat=PAINT, frame=(60, 62, 64), glass=(26, 30, 32), use=SHOP, level=0.012, shop=True, blinds=0.0)
        x = u0 if u0 > 0 else u1
        f = B.toward((x, -75.5), (x, -99.0), (0.0, -87.0))
        f.wall(0, f.L, PLAZA - 2.5, 12.3, 0.0, **BLOCKS)
    under(b, ring([(-47, -72.6), *rim[::-1], (47, -72.6)]), FIELD + 12.0, color=(70, 72, 74), mat=PAINT, light=0.0013, prog=WITH_LAMPS)
    for u in (-13.0, -4.5, 4.5, 13.0):
        for v in (-75.0, -84.0, -94.0):
            prism(b, ring([(u - 0.45, v - 0.45), (u + 0.45, v - 0.45), (u + 0.45, v + 0.45), (u - 0.45, v + 0.45)]), FIELD + PLAZA - 2, FIELD + 12.0, color=(112, 112, 110), mat=CONCRETE)
    # Storeys, one short straight piece after another so that they follow the sweep.
    glass = dict(frame=(176, 178, 178), glass=(30, 40, 46), use=CIVIC, level=0.010, cool=0.25, blinds=0.12, mirror=0.2)
    P = front[::-1]
    for i, (p, q) in enumerate(zip(P, P[1:])):
        f = B.face(p, q)
        L = f.L
        f.blocks([(0, L, 12.0, 17.15)], 0.0, -0.8, faces="ftb", color=(14, 15, 17), mat=PAINT)
        f.wall(0.0, L, 12.15, 17.0, 0.02, color=(10, 11, 13), mat=SCREEN, light=0.02, **GAME)
        f.text(("TIGERS", "MEMPHIS")[i % 2], L / 2, 13.5, 2.1, 0.03, "archivo-black", wide=L - 1.6, fine=True, color=(10, 12, 16), mat=PAINT, depth=0.01, curve=2)
        # floors: height, depth of the slab's edge, solid front above it
        for h0, h1, out in ((17.6, 19.5, 0.5), (23.1, 23.8, 0.1), (26.6, 28.5, 0.5), (31.7, 33.1, 0.7)):
            f.blocks([(0, L, h0, h1)], out, -4.2, faces="ftb", soft=0.5, **(SMOKE if h0 > 31 else dict(color=(104, 107, 109), mat=PAINT)))
        f.pane(0, L, 19.5, 23.1, -4.2, mull=(0, 0), color=(92, 97, 101), mat=PAINT, **(glass | dict(level=0.008)))
        f.wall(0, L, 21.6, 23.1, -4.15, color=(92, 97, 101), mat=PAINT)
        for h0, h1 in ((23.8, 26.6), (28.5, 31.7), (33.1, 36.5)):
            f.pane(0, L, h0, h1, -4.2, mull=(8, 1), bar=0.09, color=(170, 172, 172), mat=PAINT, cell=(i * 1, int(h0)), **glass)
        # Balustrades and seats behind them.
        for h, k in ((19.5, 0.45), (23.8, 0.05), (28.5, 0.45), (33.1, 0.65)):
            f.blocks([(0, L, h, h + 0.95)], k, k - 0.02, faces="f", fine=True, color=(70, 82, 90), mat=GLASS)
            d.beam(f.at(0, h + 1.0, k), f.at(L, h + 1.0, k), 0.05, 0.05, **STEEL)
            f.blocks([(0.2, L - 0.2, h + 0.3, h + 0.85)], [k - 0.8], [k - 1.3], faces="ft", fine=True, **(CHAIR | dict(mat=CORRUGATED, grain=0.56)))
        f.blocks([(L / 2 - 0.25, L / 2 + 0.25, h0, h1) for h0, h1 in ((19.5, 23.1), (23.8, 26.6), (28.5, 31.7))], -1.4, -1.9, faces="flr", color=(72, 78, 84), mat=PAINT)
        # Canopy: soffit, leaning front with the slot, back to the roof.
        J = [(-4.4, 36.5), (1.6, 36.45), (3.0, 36.9), (4.3, 40.2)]
        K = [(4.55, 41.65), (5.2, 43.55), (4.9, 43.75), (-4.4, 42.4)]
        for M in (J, K):
            for (o0, y0), (o1, y1) in zip(M, M[1:]):
                n_ = y1 - y0 < 0.2 and y1 < 37
                quads(b, [[f.at(0, y0, o0), f.at(L, y0, o0), f.at(L, y1, o1), f.at(0, y1, o1)]], **(SMOKE | dict(ao=0.6, light=0.0011, prog=WITH_LAMPS) if n_ else PANEL))
        quads(b, [[f.at(0, 40.2, 4.3), f.at(L, 40.2, 4.3), f.at(L, 40.35, -1.0), f.at(0, 40.35, -1.0)], [f.at(0, 41.5, -1.0), f.at(L, 41.5, -1.0), f.at(L, 41.65, 4.55), f.at(0, 41.65, 4.55)]], ao=0.7, **PANEL)
        f.blocks([(s - 0.05, s + 0.05, 40.2, 41.7) for s in f.row(4.6)], 4.3, 4.1, faces="flr", fine=True, **SMOKE)
        for s in f.row(2.3):
            f.blocks([(s - 0.42, s + 0.42, 40.95, 41.3)], 4.6, 4.05, faces="flrtb", fine=True, color=(60, 62, 64), mat=PAINT)
            f.blocks([(s - 0.38, s + 0.38, 40.98, 41.27)], 4.62, 4.61, faces="f", fine=True, color=(226, 230, 232), mat=LAMP, light=22.0, **GAME)
        f.studs(f.row(2.4), 0.16, 36.47, 36.5, 0.9, 0.75, faces="b", color=(255, 236, 206), mat=LAMP, light=2.5, prog=WITH_LAMPS)
    # Wings of the canopy and the piers under them.
    for s in (-1, 1):
        u0, u1, u2 = s * (43.2 if s > 0 else 43.0), s * (47.8 if s > 0 else 46.4), s * (50.4 if s > 0 else 51.6)
        v0 = float(sweep(u0))
        tip, root = (u2, v0 + 4.6), (u0, v0 + 5.0)
        P3 = lambda p, h: B.up(np.array(p, float), h)
        top = [P3(root, 43.75), P3(tip, 44.4), P3((u1 + s * 1.4, v0 - 20.0), 43.4), P3((u0, v0 - 20.0), 42.6)]
        facing(b, top, UP, **PANEL)
        away = B.up(np.array([(s * 1.0, 0.0)]), 0)[0] - B.up(np.array([(0.0, 0.0)]), 0)[0]
        ahead = B.up(np.array([(0.0, 1.0)]), 0)[0] - B.up(np.array([(0.0, 0.0)]), 0)[0]
        facing(b, [P3(root, 41.65), P3(tip, 42.9), P3(tip, 44.4), P3(root, 43.65)], ahead, **PANEL)
        facing(b, [P3(tip, 42.9), P3((u1 + s * 0.4, v0 - 20.0), 38.6), P3((u1 + s * 1.4, v0 - 20.0), 43.4), P3(tip, 44.4)], away, **PANEL)
        facing(b, [P3(root, 41.65), P3(tip, 42.9), P3((u1 + s * 0.4, v0 - 20.0), 38.6), P3((u0, v0 - 20.0), 38.6)], -UP, ao=0.6, **SMOKE)
        facing(b, [P3((u0, v0 + 1.6), 36.45), P3((u0, v0 + 4.4), 40.2), P3((u0, v0 - 4.4), 40.2), P3((u0, v0 - 4.4), 36.5)], away, **PANEL)
        facing(b, [P3((u0, v0 - 4.4), 40.2), P3((u0, v0 + 4.4), 40.2), P3((u0, v0 + 5.2), 43.6), P3((u0, v0 - 4.4), 42.4)], away, **PANEL)
        # Pier and the leaning end wall behind it.
        f = B.face((u1, v0 + 0.4), (u0, v0 + 0.4)) if s > 0 else B.face((u0, v0 + 0.4), (u1, v0 + 0.4))
        f.wall(0, f.L, PLAZA - 0.5, 39.9, 0.0, **SIDE)
        f.wall(0, f.L, 39.9, 42.0, -0.2, **SMOKE)
        e = (47.6, -84.5) if s > 0 else (-46.2, -81.8)
        prof = [(PLAZA - 3.0, 0.0), (12.0, 0.0), (30.0, 0.9), (36.0, 1.6), (39.5, 1.2), (43.2, 1.9)]
        pts = [(u1, v0 + 0.4), (e[0] + s * 0.6, v0 - 8.0), (e[0], e[1])]
        for (h0, o0), (h1, o1) in zip(prof, prof[1:]):
            for p, q in zip(pts, pts[1:]):
                facing(b, [P3((p[0] + s * o0, p[1]), h0), P3((q[0] + s * o0, q[1]), h0), P3((q[0] + s * o1, q[1]), h1), P3((p[0] + s * o1, p[1]), h1)], away, **SIDE)
        # Footbridge to the old stand.
        t = B.o.of(CUT[0] if s > 0 else CUT[1])
        x = B.o.at(t, 22.0)
        g = [(u1 - s * 1.0, -73.5), (u1 - s * 1.0, -76.0), (float(x[0]), float(x[1]) - 1.2), (float(x[0]), float(x[1]) + 1.3)]
        prism(b, ring(g), FIELD + 18.6, FIELD + 19.3, bottom=True, **SMOKE)
        for a_, c_ in ((g[0], g[3]), (g[1], g[2])):
            for h in (0.55, 1.05):
                d.beam(P3(a_, 19.3 + h), P3(c_, 19.3 + h), 0.05, 0.05, **STEEL)
    # Street side above the ring: ribbed metal with one long row of windows.
    walls_ = [(p, q) for p, q in zip(back, back[1:])]
    line = B.ring(back)
    if np.array(B.face(back[0], back[1]).o) @ (np.asarray(B((0.0, -300.0))) - np.asarray(B((0.0, 0.0)))) < 0:
        line = line[::-1]
    run(b, line, [(0.0, 0.0), (1.5, 4.3), (0.9, 4.3), (0.9, 1.5)], FIELD + 39.0, ao=1.0, **SIDE)
    for i, (p, q) in enumerate(walls_):
        f = B.toward(p, q, (0.0, -300.0))
        f.wall(0, f.L, 12.0, 30.0, 0.0, **SIDE)
        if 1 < i < len(walls_) - 2:
            f.wall(0, f.L, 30.0, 34.2, 0.0, **SIDE)
            f.pane(0, f.L, 34.2, 36.4, 0.0, mull=(9, 1), bar=0.07, color=(80, 84, 87), mat=PAINT, **(glass | dict(level=0.011)))
            f.blocks([(0, f.L, 33.9, 34.2), (0, f.L, 36.4, 36.7)], 0.3, 0.0, faces="ftb", **SMOKE)
            f.wall(0, f.L, 36.7, 39.0, 0.0, **SIDE)
        else:
            f.wall(0, f.L, 30.0, 39.0, 0.0, **SIDE)
    roof = [*[tuple(x) for x in np.stack([U, sweep(U) - 4.0], 1)], *[tuple(x) for x in back]]
    lid(b, ring(roof), FIELD + 41.6, color=(176, 176, 170), mat=MATTE)
    for u0, u1, v0, v1, h in ((-30, -20, -88, -82, 2.4), (-14, -4, -91, -84, 2.8), (4, 16, -91, -84, 2.2), (22, 31, -88, -82, 2.6), (-3, 3, -82, -78.5, 3.2)):
        prism(b, ring([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]), FIELD + 41.6, FIELD + 41.6 + h, color=(150, 152, 152), mat=METAL)
    S.place("liberty-stadium-tower", "West tower of Liberty Stadium", "Finished in 2026 with club rooms, suites and an open plaza at the level of the lower gangway. It replaced the press box and the middle of the west stand.", ring(plan), FIELD + PLAZA, FIELD + 43.7, clear=False)


def plaza(S, B):
    """Bars, tables and parasols between the tower and the lower stand, which photographs of 2026 show as a plan only."""
    d = S.fine
    for u, v in ((-28, -61), (0, -60), (28, -61)):
        r = B.ring([(u - 5, v - 1.6), (u + 5, v - 1.6), (u + 5, v + 1.6), (u - 5, v + 1.6)])
        prism(d, r, FIELD + 6.6, FIELD + 7.75, color=(52, 74, 122), mat=PAINT)
        prism(d, grow(ccw(r), 0.7), FIELD + 9.3, FIELD + 9.75, bottom=True, color=(178, 180, 178), mat=PAINT)
        for du in (-4.6, 4.6):
            for dv in (-1.3, 1.3):
                post(d, B.ring([(u + du, v + dv)])[0], FIELD + 7.7, FIELD + 9.3, 0.07, 6, **STEEL)
    for i, (u, v) in enumerate([(u, v) for u in (-40, -35, -18, -13, 13, 18, 36, 41) for v in (-55, -66)]):
        p = B.ring([(u, v)])[0]
        post(d, p, FIELD + 6.6, FIELD + 9.2, 0.04, 6, **STEEL)
        turned(d, p, [(1.7, FIELD + 8.7), (0.05, FIELD + 9.35)], 8, soft=False, color=(204, 206, 206) if i % 3 else (30, 58, 130), mat=MATTE)
        turned(d, p, [(1.7, FIELD + 8.69), (0.05, FIELD + 9.3)], 8, soft=False, inside=True, ao=0.6, color=(170, 172, 172), mat=MATTE)
        turned(d, p, [(0.45, FIELD + 7.32), (0.45, FIELD + 7.36), (0, FIELD + 7.36)], 10, color=(200, 200, 196), mat=PAINT)


def pressbox(S, B):
    """The long white box on the east rim, reglazed in 2026, with its lift tower."""
    b, d = S.main, S.fine
    F0 = np.array([(47.0, 89.6), (36.0, 95.6), (24.6, 99.7), (12.0, 102.2), (0.0, 102.7), (-10.0, 101.9), (-20.0, 99.9), (-31.0, 96.2), (-41.6, 90.5)])
    BK = np.array([(-48.4, 98.0), (-40, 103.5), (-32.7, 106.9), (-20, 110.4), (-7.4, 112.6), (12.4, 111.8), (24.0, 110.0), (34.1, 107.6), (44.1, 103.4), (52.6, 97.2)])
    H0, H1 = 34.0, 43.7
    white = dict(color=(202, 202, 197), mat=PAINT)
    line = dict(color=(92, 94, 98), mat=PAINT)
    glass = dict(frame=(40, 44, 48), glass=(34, 46, 50), use=CIVIC, level=0.009, cool=0.3, blinds=0.1, mirror=0.3)
    for k, pts in enumerate((F0, BK)):
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            f = B.toward(p, q, (0.0, 0.0) if k == 0 else (0.0, 200.0))
            L = f.L
            if k == 0:
                for a, c in ((H0, 35.3), (38.0, 40.0), (42.6, H1)):
                    f.wall(0, L, a, c, 0.0, **white)
                f.pane(0, L, 35.3, 38.0, -0.15, mull=(max(2, 2 * int(L / 2.6)), 0), bar=0.07, color=(40, 44, 48), mat=PAINT, cell=(i, 0), **glass)
                f.pane(0, L, 40.0, 42.6, -0.15, mull=(max(2, 2 * int(L / 2.6)), 0), bar=0.07, color=(40, 44, 48), mat=PAINT, cell=(i, 1), **glass)
                f.blocks([(0, L, 38.75, 38.95), (0, L, 43.0, 43.2), (0, L, 34.6, 34.75)], 0.02, 0.0, faces="f", **line)
                f.blocks([(0, L, 35.2, 35.3), (0, L, 38.0, 38.1), (0, L, 39.9, 40.0), (0, L, 42.6, 42.7)], 0.05, -0.15, faces="ftb", **line)
            else:
                n = max(1, int(round(L / 9.0)))
                f.wall(0, L, H0, H1, 0.0, **white)
                f.blocks([(0, L, 38.7, 39.0), (0, L, 42.8, 43.1), (0, L, 34.5, 34.8), (0, L, 40.9, 41.05)], 0.02, 0.0, faces="f", **line)
                for s in f.row(L / n):
                    for h in (36.0, 40.0 + 0.9):
                        f.blocks([(s - 0.65, s + 0.65, h, h + 1.4)], 0.03, 0.0, faces="f", color=(34, 38, 42), mat=GLASS)
    for p, q in ((F0[0], BK[-1]), (BK[0], F0[-1])):
        f = B.toward(p, q, (np.sign(p[0]) * 90.0, 97.0))
        f.wall(0, f.L, H0, H1, 0.0, **white)
        f.blocks([(0, f.L, 38.7, 39.0), (0, f.L, 43.0, 43.2), (0, f.L, 34.6, 34.8)], 0.02, 0.0, faces="f", **line)
    plan = B.ring([*F0, *BK])
    lid(b, plan, FIELD + H1, color=(190, 190, 184), mat=MATTE)
    under(b, plan, FIELD + H0, color=(150, 150, 146), mat=MATTE)
    prism(b, B.ring([(-6, 104), (11, 104), (11, 110), (-6, 110)]), FIELD + H1, FIELD + 45.7, color=(186, 186, 180), mat=MATTE)
    # Piers and posts under the box.
    for u0, u1, v0, v1 in ((-45.5, -40.0, 93.0, 99.5), (42.0, 47.5, 94.0, 100.5)):
        prism(b, B.ring([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]), FIELD + 20.0, FIELD + H0, color=(176, 175, 169), mat=MATTE)
    for i, p in enumerate(F0[1:-1]):
        q = p + (np.array([0.0, 0.0]) - p) / np.hypot(*p) * -1.2
        post(b, B.ring([q])[0], FIELD + 27.0, FIELD + H0, 0.28, 8, color=(196, 196, 190), mat=PAINT)
    # Lift tower with the lamps on its roof.
    grey = dict(color=(92, 94, 97), mat=CONCRETE)
    r = B.ring([(-3.6, 112.0), (8.8, 112.0), (8.8, 121.0), (-3.6, 121.0)])
    g = S.ground(r[0])
    walls(b, r, g - 1.5, FIELD + 52.2, **grey)
    deck(b, r, FIELD + 51.0, FIELD + 52.2, 0.3, roof=dict(color=(150, 150, 146), mat=MATTE), wall=grey)
    f = B.toward((8.8, 121.0), (-3.6, 121.0), (2.6, 200.0))
    f.blocks([(4.1, 8.3, 28.6, 43.4)], 1.4, 0.0, **grey)
    for h in (29.4, 34.2, 39.0):
        f.pane(4.4, 8.0, h, h + 3.6, 1.42, mull=(3, 3), bar=0.09, color=(120, 122, 124), mat=PAINT, frame=(120, 122, 124), glass=(30, 34, 38), use=CIVIC, level=0.006, blinds=0.0)
    f.blocks([(1.6, 10.8, 12.0, 21.0)], 0.12, 0.0, faces="flrt", color=(178, 180, 180), mat=PAINT)
    f.blocks([(1.9, 10.5, 12.3, 20.7)], 0.14, 0.12, faces="f", **NAVY)
    f.text("M", 6.2, 13.6, 5.8, 0.15, "alfa-slab-one", depth=0.02, color=(204, 206, 204), mat=PAINT, curve=2)
    bank(S, B, (2.6, 116.0), 52.0, 61.3)
    S.place("liberty-stadium-press-box", "East press box", "Two storeys above the last row of the east stand, with new windows since 2026.", plan, FIELD + H0, FIELD + H1, clear=False)


def bank(S, B, p, foot, top):
    """A mast with a square of floodlights that look at the field."""
    b, d = S.main, S.fine
    q = B.ring([p])[0]
    post(b, q, FIELD + foot, FIELD + top - 0.5, 0.3, 8, **STEEL)
    v = -np.asarray(p, float) / np.hypot(*p)
    side = np.array([-v[1], v[0]])
    P = lambda s, h, o=0.0: B.up(np.asarray(p) + side * s + v * o, h)
    for h in (top - 0.4, top - 1.6, top - 2.8, top - 5.0, top - 6.2):
        b.beam(P(-4.0, h, 0.35), P(4.0, h, 0.35), 0.12, 0.12, **STEEL)
        for s in np.linspace(-3.6, 3.6, 7):
            a = P(s, h + 0.4, 0.6)
            n = (P(0, 0, 1) - P(0, 0, 0)) * 0.86 - UP * 0.5
            r = np.cross(n, UP)
            r /= np.linalg.norm(r)
            w = np.cross(r, n)
            c = [a - r * 0.36 - w * 0.36, a + r * 0.36 - w * 0.36, a + r * 0.36 + w * 0.36, a - r * 0.36 + w * 0.36]
            facing(d, c, n, color=(228, 232, 234), mat=LAMP, light=30.0, **GAME)
            facing(d, [x - n * 0.25 for x in c], -n, color=(80, 82, 84), mat=PAINT)


def boards(S, B):
    b, d = S.main, S.fine
    # Behind the south-east end: four white frames carry the large board.
    f = B.toward((105.4, 20.2), (105.4, -14.8), (0.0, 0.0))
    g = B.toward((108.4, 20.2), (108.4, -14.8), (200.0, 0.0))
    f.blocks([(0, f.L, 21.6, 35.4)], 0.0, -3.0, faces="flrtb", color=(30, 31, 34), mat=PAINT)
    g.wall(0, g.L, 21.6, 35.4, 0.02, color=(150, 152, 152), mat=CORRUGATED)
    # A game night's picture: dark shapes in front of the glowing surface, a strip of figures below it.
    f.wall(1.2, f.L - 1.2, 25.6, 34.8, 0.03, color=(9, 10, 12), mat=SCREEN, light=0.12, **GAME)
    dark = dict(color=(10, 12, 16), mat=PAINT, depth=0.02, curve=2, fine=True)
    f.text("LIBERTY STADIUM", f.L / 2, 31.4, 1.9, 0.04, "archivo-black", wide=f.L - 6.0, **dark)
    f.text("MEMPHIS", f.L / 2, 27.2, 3.0, 0.04, "archivo-black", wide=f.L - 6.0, **dark)
    lit_ = dict(color=(9, 10, 12), mat=SCREEN, light=0.2, depth=0.02, curve=2, fine=True, **GAME)
    for x, word in ((5.2, "HOME"), (f.L / 2, "QTR 1"), (f.L - 5.2, "VISITORS")):
        f.text(word, x, 23.1, 1.25, 0.03, "barlow-condensed", weight=700, **lit_)
    head = shapely.Polygon([(-0.6, 35.3), (f.L + 0.6, 35.3), (f.L + 0.2, 38.6), (-0.4, 38.0)])
    f.sheet(head, 0.5, -0.4, color=(196, 198, 198), mat=PAINT)
    g.sheet(shapely.affinity.affine_transform(head, [-1, 0, 0, 1, f.L, 0]), -2.6, color=(150, 152, 152), mat=PAINT)
    lit = dict(light=0.02, prog=WITH_LAMPS)
    L = f.L
    f.text("Simmons Bank", L / 2 + 1.0, 36.9, 0.95, 0.51, "montserrat", weight=700, depth=0.05, color=(34, 34, 38), mat=PAINT, curve=2)
    f.blocks([(L / 2 - 6.0, L / 2 - 4.9, 36.85, 37.95)], 0.55, 0.5, faces="f", color=(150, 28, 36), mat=PAINT)
    f.text("LIBERTY", L / 2 - 3.6, 35.6, 0.85, 0.51, "montserrat", weight=600, depth=0.05, color=(30, 60, 128), mat=PAINT, curve=2)
    f.text("STADIUM", L / 2 + 3.9, 35.6, 0.85, 0.51, "montserrat", weight=600, depth=0.05, color=(30, 60, 128), mat=PAINT, curve=2)
    star = shapely.Polygon([((0.55 if k % 2 == 0 else 0.22) * np.sin(k * np.pi / 5) + L / 2 + 0.1, (0.55 if k % 2 == 0 else 0.22) * np.cos(k * np.pi / 5) + 36.0) for k in range(10)])
    f.sheet(star, 0.53, color=(30, 60, 128), mat=PAINT)
    for x in (4.2, L - 4.2):
        f.text("Fed", x - 0.1, 36.4, 1.15, 0.51, "open-sans", weight=800, align="right", depth=0.05, color=(66, 32, 120), mat=PAINT, curve=2)
        f.text("Ex", x, 36.4, 1.15, 0.51, "open-sans", weight=800, align="left", depth=0.05, color=(204, 78, 28), mat=PAINT, curve=2)
    for x in (9.0, L - 9.0):
        f.sheet(shapely.Polygon([(x - 0.5, 35.35), (x + 0.1, 35.35), (x + 0.9, 38.1), (x + 0.3, 38.1)]), 0.52, color=(34, 82, 152), mat=PAINT)
    for v in (-12.0, -2.5, 7.0, 16.5):
        for du in (105.9, 108.0):
            b.beam(B.up(np.array([(du, v)]), 1.5)[0], B.up(np.array([(du, v)]), 21.7)[0], 0.55, 0.55, **STEEL)
        for k in range(6):
            h0, h1 = 3.0 + 3.1 * k, 6.1 + 3.1 * k
            p, q = (105.9, 108.0) if k % 2 else (108.0, 105.9)
            d.beam(B.up(np.array([(p, v)]), h0)[0], B.up(np.array([(q, v)]), h1)[0], 0.18, 0.18, **STEEL)
    for v0, v1 in ((-12.0, -2.5), (7.0, 16.5)):
        d.beam(B.up(np.array([(107.0, v0)]), 14.0)[0], B.up(np.array([(107.0, v1)]), 21.0)[0], 0.25, 0.25, **STEEL)
        d.beam(B.up(np.array([(107.0, v1)]), 14.0)[0], B.up(np.array([(107.0, v0)]), 21.0)[0], 0.25, 0.25, **STEEL)
    # A small board on the opposite rim.
    f = B.toward((-91.2, -4.0), (-91.2, 10.6), (0.0, 0.0))
    f.blocks([(0, f.L, 15.2, 19.8)], 0.0, -0.8, color=(150, 152, 152), mat=PAINT)
    f.wall(0.4, f.L - 0.4, 15.6, 19.4, 0.02, color=(9, 10, 12), mat=SCREEN, light=0.16, **GAME)
    for s in (1.5, f.L / 2, f.L - 1.5):
        f.blocks([(s - 0.15, s + 0.15, 12.0, 15.3)], -0.2, -0.5, faces="flrb", **STEEL)


def names(S, B, z):
    """Raised letters on the west side of the ring, one piece of the band after another, and on the field walls."""
    R = lambda k: float(polar(RIM, k)) + 0.45
    P = lambda k: np.array([R(k) * np.cos(np.radians(k)), R(k) * np.sin(np.radians(k))])
    a = np.arange(1, 2 * N + 2) * 180.0 / N
    i = int(np.argmin(np.abs(a - 270)))
    p, q = P(a[i - 1]), P(a[i + 1])
    f = B.face(p, q)
    h = (z[i - 1] + z[i + 1]) / 2 - 3.3
    big = dict(depth=0.12, mat=PAINT, curve=3, side=(60, 62, 66))
    f.text("Simmons Bank", f.L / 2 + 0.7, h + 1.75, 1.05, 0.2, "montserrat", weight=700, color=(40, 40, 44), **big)
    f.blocks([(f.L / 2 - 5.6, f.L / 2 - 4.4, h + 1.7, h + 2.9)], 0.3, 0.1, color=(150, 28, 36), mat=PAINT)
    f.text("LIBERTY   STADIUM", f.L / 2, h + 0.35, 0.95, 0.2, "montserrat", weight=600, color=(34, 72, 150), light=0.12, prog=WITH_LAMPS, **big)
    star = shapely.Polygon([((0.6 if k % 2 == 0 else 0.24) * np.sin(k * np.pi / 5) - 0.1 + f.L / 2, (0.6 if k % 2 == 0 else 0.24) * np.cos(k * np.pi / 5) + h + 0.8) for k in range(10)])
    f.sheet(star, 0.3, 0.1, color=(34, 72, 150), mat=PAINT, light=0.12, prog=WITH_LAMPS)
    # Words on the field walls: every letter turns with the wall.
    for angle, words in WORDS:
        o, t = B.o, inner(angle)
        top, west = float(height(t)), angle > 180
        cap = 1.5 if west else 0.95
        middle = o.of(angle)
        glyphs = [letters(ch, cap, "montserrat", 800, curve=2) if ch != " " else (None, cap * 0.45) for ch in words]
        wide = sum(w + cap * 0.1 for _, w in glyphs)
        turn = 1 if np.allclose(B.toward(o.at(middle - 1, t), o.at(middle + 1, t), (0.0, 0.0)).a, B(o.at(middle - 1, t))) else -1
        x = -wide / 2
        for g, w in glyphs:
            if g is not None:
                q = B.toward(o.at(middle + turn * (x + w / 2) - 0.2, t - 0.05), o.at(middle + turn * (x + w / 2) + 0.2, t - 0.05), (0.0, 0.0))
                q.sheet(shapely.affinity.translate(g, q.L / 2 - w / 2, 0.35 if west else 0.3), 0.0, fine=True, color=(206, 208, 206), mat=PAINT)
            x += w + cap * 0.1


def around(S, B):
    """Terrace on the east, low buildings and the ring wall at the foot, as the lidar shows them."""
    b, d = S.main, S.fine
    rim = [(47.0, 100.0), (30.0, 106.5), (15.0, 109.0), (0.0, 109.6), (-20.0, 107.5), (-44.0, 98.5), (-59.7, 87.7)]
    rim = [(60.5, 91.0), *rim]
    outer_ = [(-66.7, 93.4), (-50.4, 106.3), (-32.4, 114.8), (-21.7, 117.0), (0.0, 119.4), (29.8, 117.0), (49.3, 108.9), (71.9, 92.3), (66.1, 86.1)]
    ring = ccw(B.ring([*rim, *outer_]))
    slab = dict(color=(160, 152, 134), mat=CONCRETE)
    white = dict(color=(196, 195, 189), mat=MATTE)
    prism(b, ring, FIELD + 13.5, FIELD + 14.3, bottom=True, **slab)
    for p, q in zip(outer_, outer_[1:]):
        f = B.toward(p, q, (0.0, 400.0))
        f.blocks([(0, f.L, 14.0, 16.5)], 0.12, -0.12, faces="ft", **white)
        B.toward(p, q, (0.0, 0.0)).blocks([(0, f.L, 14.3, 16.5)], 0.12, 0.0, faces="f", **white)
        f.blocks([(0, f.L, 15.75, 16.25)], 0.14, 0.12, faces="f", **(NAVY | dict(color=(34, 66, 132))))
        n = max(1, int(round(f.L / 9.0)))
        for s in f.row(f.L / n):
            g = S.ground(f.plan(s)) - FIELD
            f.blocks([(s - 0.6, s + 0.6, g - 1.5, 13.6)], -0.3, -1.4, faces="flrb", **RAW)
            f.blocks([(s - 0.6, s + 0.6, 12.6, 13.6)], -0.3, -8.0, faces="lrb", **RAW)
        g = S.ground(f.plan(f.L / 2)) - FIELD
        f.wall(0, f.L, g - 1.0, 13.6, -6.5, color=(92, 94, 98), mat=CONCRETE, light=0.0012, prog=WITH_LAMPS)
        f.blocks([(0, f.L, g + 2.9, g + 3.5)], -5.9, -6.5, faces="ftb", **(NAVY | dict(color=(34, 66, 132))))
    # Low buildings under the south stand and small roofs at the ends.
    tan = dict(color=(150, 142, 126), mat=CONCRETE)
    for pts, h in (([(92.6, -31.8), (84.6, -54.5), (74.6, -70.0), (81.8, -77.8), (93.0, -64.3), (104.0, -38.3), (104.2, -35.4), (97.1, -30.8)], 9.0),
                   ([(58.4, -90.0), (64.7, -98.8), (80.8, -85.2), (70.6, -80.5)], 9.4),
                   ([(95.8, -16.0), (101.5, -16.0), (101.5, 1.5), (97.0, 15.0), (94.6, 15.0)], 9.0),
                   ([(102.5, -27.5), (109.5, -27.5), (109.5, -17.5), (100.0, -17.5)], 10.0),
                   ([(-92.8, 18.9), (-96.7, 3.3), (-97.2, -14.3), (-95.1, -19.0), (-92.6, -17.0), (-92.8, -0.1)], 9.0)):
        r = B.ring(pts)
        low = min(S.ground(p) for p in r) - 1.5
        walls(b, r, low, FIELD + h, **tan)
        deck(b, r, FIELD + h - 0.5, FIELD + h, 0.3, roof=dict(color=(158, 158, 152), mat=MATTE), wall=tan)
        for f in S.faces(r, FIELD):
            if f.L > 7:
                g = S.ground(f.plan(f.L / 2)) - FIELD
                f.studs(f.row(7.0), 2.6, g, g + 2.6, 0.04, 0.0, faces="f", fine=False, color=(40, 44, 50), mat=PAINT)


def build(S):
    B = Bowl(S)
    S.on(FIELD + 4.4)
    turf(S, B)
    wall = stands(S, B)
    z = halo(S, B, wall)
    tower(S, B)
    plaza(S, B)
    pressbox(S, B)
    boards(S, B)
    names(S, B, z)
    around(S, B)
    k = np.arange(0, 360, 6.0)
    ring = B.ring([((float(polar(RIM, a)) + 1.5) * np.cos(np.radians(a)), (float(polar(RIM, a)) + 1.5) * np.sin(np.radians(a))) for a in k])
    S.place("liberty-stadium", "Simmons Bank Liberty Stadium", "Opened on 16 September 1965 as Memphis Memorial Stadium. Home of the Memphis Tigers and of the Liberty Bowl, rebuilt from 2024 to 2026 for 226.5 million dollars; 45,632 seats.",
            ring, FIELD, FIELD + 34.0)
    S.clear(B.ring([(-68, 94), (-50, 108), (-21, 119), (10, 124), (50, 111), (74, 92), (66, 84), (-60, 84)]), 0)
    S.clear(B.ring([(92.6, -28), (74, -68), (56, -88), (64, -101), (84, -86), (112, -60), (112, 24), (100, 24)]), 0)
