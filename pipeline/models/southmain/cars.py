"""Two parked cars of the years around 1960 for the court of the Lorraine: bodies lofted from a few sections.

They stand for the kind of car that is parked there and carry neither a make nor a badge. Points of a car are (a, w, y):
metres forward from the tail, metres to the right of the middle, height.
"""
import numpy as np

from mesh_format import CARPAINT, RUBBER
from southmain.kit import GLASS, MATTE, METAL, PAINT, quads

CHROME = dict(color=(188, 190, 192), mat=METAL)
TINT = dict(color=(30, 36, 38), mat=GLASS)


class Car:
    def __init__(self, b, tail, nose, y):
        """tail, nose: the middle of both ends in the plan; y: height of the ground."""
        self.b, self.y = b, y
        self.o = np.asarray(tail, float)
        d = np.asarray(nose, float) - self.o
        self.L = float(np.hypot(*d))
        self.f = d / self.L
        self.r = np.array([self.f[1], -self.f[0]])

    def at(self, q):
        q = np.asarray(q, float)
        e = self.o + q[..., :1] * self.f + q[..., 1:2] * self.r
        return np.stack([e[..., 0], self.y + q[..., 2], -e[..., 1]], -1)

    def skin(self, rows, **look):
        """Smooth sheet through rows of points, each row running from the right side over the top to the left."""
        p = self.at(rows)
        da, dm = np.gradient(p, axis=0), np.gradient(p, axis=1)
        n = np.cross(da, dm)
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
        k, m = p.shape[:2]
        i = (np.arange(k - 1)[:, None] * m + np.arange(m - 1)).ravel()
        self.b.add(p.reshape(-1, 3), n.reshape(-1, 3), np.concatenate([np.stack([i, i + m, i + m + 1], 1), np.stack([i, i + m + 1, i + 1], 1)]), **look)

    def body(self, table, **look):
        """table: rows of (a, half width and height at the sill, at the widest line, at the shoulder, height of the middle)."""
        rows = []
        for a, w0, y0, w1, y1, w2, y2, top in table:
            half = [(w0, y0), (w1, y1), (w2, y2), (w2 * 0.86, y2 + (top - y2) * 0.4 + 0.012), (w2 * 0.45, top), (0, top)]
            rows.append([(a, w, y) for w, y in half] + [(a, -w, y) for w, y in half[-2::-1]])
        rows = np.array(rows, float)
        self.skin(rows, **look)
        for row, turn in ((rows[0], False), (rows[-1], True)):
            q = self.at(row)
            self.b.flat(q[::-1] if turn else q, [(0, i, i + 1) for i in range(1, len(q) - 1)], **look)

    def plates(self, faces, **look):
        quads(self.b, [self.at(f) for f in faces], **look)

    def both(self, face, **look):
        """The same plate on the right side and mirrored on the left."""
        q = np.asarray(face, float)
        self.plates([q, (q * (1, -1, 1))[::-1]], **look)

    def bar(self, p, q, w, h, **look):
        self.b.beam(self.at(p), self.at(q), w, h, caps=True, **look)

    def wheels(self, A, w, r=0.35, cover=()):
        """Tyres with white walls and bright caps; cover: axles whose wheels stand behind a skirt."""
        t = np.linspace(0, 2 * np.pi, 17)
        c, s = np.cos(t), np.sin(t)
        for a in A:
            for i in (1, -1):
                ring = lambda k, d: np.stack([a + k * c, np.full(17, i * (w + d)), r + k * s], 1)
                band = lambda p, q: np.stack([p[:-1], p[1:], q[1:], q[:-1]], 1)[:, :: -i]
                low = ring(r, -0.19)
                self.plates(band(low, ring(r, 0.0)), color=(34, 34, 35), mat=RUBBER)
                if a in cover:
                    continue
                arch = np.stack([a + 0.43 * c[:9], np.full(9, i * (w + 0.004)), r + 0.43 * s[:9]], 1)
                self.b.flat(self.at(arch[:: -i]), [(0, k, k + 1) for k in range(1, 8)], color=(26, 26, 27), mat=MATTE)
                self.plates(band(ring(r, 0.012), ring(r * 0.78, 0.014)), color=(36, 36, 37), mat=RUBBER)
                self.plates(band(ring(r * 0.78, 0.014), ring(r * 0.62, 0.014)), color=(206, 204, 198), mat=RUBBER)
                hub = ring(r * 0.62, 0.016)[:-1]
                self.b.flat(self.at(np.concatenate([[(a, i * (w + 0.05), r)], hub])), [((0, 1 + k, 1 + (k + 1) % 16) if i < 0 else (0, 1 + (k + 1) % 16, 1 + k)) for k in range(16)], **CHROME)


def finned(b, tail, nose, y):
    """White hardtop with lime green on its fins, low and long."""
    c = Car(b, tail, nose, y)
    L = c.L
    white = dict(color=(214, 215, 211), mat=CARPAINT)
    green = dict(color=(104, 168, 52), mat=CARPAINT)
    k = L / 5.5
    c.body([(a * k, *q) for a, *q in (
        (0.0, 0.84, 0.44, 0.94, 0.62, 0.86, 0.80, 0.80), (0.14, 0.90, 0.34, 0.99, 0.62, 0.90, 0.90, 0.92), (1.35, 0.93, 0.27, 1.0, 0.62, 0.92, 0.96, 0.99),
        (2.7, 0.94, 0.26, 1.0, 0.62, 0.90, 0.98, 1.0), (3.75, 0.94, 0.26, 1.0, 0.62, 0.90, 0.97, 1.0), (4.9, 0.92, 0.29, 0.99, 0.62, 0.90, 0.92, 0.95),
        (5.35, 0.90, 0.36, 0.97, 0.62, 0.88, 0.87, 0.89), (5.5, 0.84, 0.44, 0.92, 0.60, 0.84, 0.76, 0.77))], **white)
    # Fins from the doors to the tail: green on top and on their flanks above a chrome strip, twin lamps in their ends.
    a0, a1, y0, y1 = 2.75 * k, 0.02, 0.985, 1.16
    c.both([(a1, 0.985, 0.78), (a0, 0.93, 0.95), (a0, 0.90, y0), (a1, 0.93, y1)], **green)
    for i in (1, -1):
        c.bar((a1, i * 0.995, 0.77), (a0, i * 0.94, 0.945), 0.025, 0.04, **CHROME)
    c.both([(a1, 0.93, y1), (a0, 0.90, y0), (a0, 0.86, y0), (a1, 0.70, y1 - 0.02)], **green)
    c.both([(a1, 0.70, y1 - 0.02), (a0, 0.86, y0), (a0, 0.84, y0 - 0.02), (a1, 0.62, 0.90)], **green)
    c.both([(a1, 0.62, 0.90), (a1, 0.985, 0.78), (a1, 0.93, y1), (a1, 0.70, y1 - 0.02)], **CHROME)
    for i in (1, -1):
        for h in (0.93, 1.05):
            c.bar((-0.10, i * 0.82, h), (0.02, i * 0.82, h), 0.09, 0.09, color=(150, 24, 24), mat=PAINT)
    glasshouse(c, k, dict(rear=1.42, side=1.78, front=3.32, nose=3.78, roof=(2.0, 2.2, 3.0, 3.16)), white, pillar=0.13)
    c.wheels((1.12 * k, 4.18 * k), 0.985)
    for a in (-0.03, L + 0.03):
        c.bar((a, -0.96, 0.47), (a, 0.96, 0.47), 0.09, 0.15, **CHROME)
    c.plates([[(L + 0.004, 0.7, 0.55), (L + 0.004, -0.7, 0.55), (L + 0.004, -0.7, 0.72), (L + 0.004, 0.7, 0.72)][::-1]], **CHROME)
    for i in (1, -1):
        c.bar((0.6, i * 1.005, 0.66), (4.9 * k, i * 1.005, 0.70), 0.02, 0.05, **CHROME)
    return c


def formal(b, tail, nose, y):
    """White two-door with a cream vinyl roof, square and wide, upright lamps at the corners of its long tail."""
    c = Car(b, tail, nose, y)
    L = c.L
    k = L / 5.7
    white = dict(color=(214, 215, 212), mat=CARPAINT)
    vinyl = dict(color=(196, 188, 166), mat=MATTE)
    c.body([(a * k, *q) for a, *q in (
        (0.0, 0.90, 0.40, 0.99, 0.60, 0.97, 0.86, 0.82), (0.1, 0.94, 0.33, 1.01, 0.60, 0.98, 0.93, 0.88), (1.6, 0.96, 0.27, 1.01, 0.60, 0.95, 0.94, 0.95),
        (3.7, 0.96, 0.27, 1.01, 0.60, 0.94, 0.94, 0.97), (5.3, 0.95, 0.30, 1.01, 0.60, 0.96, 0.92, 0.95), (5.62, 0.94, 0.36, 1.0, 0.60, 0.96, 0.88, 0.89), (5.7, 0.90, 0.42, 0.98, 0.60, 0.95, 0.80, 0.80))], **white)
    glasshouse(c, k, dict(rear=1.72, side=1.9, front=3.35, nose=3.95, roof=(2.15, 2.4, 3.05, 3.25)), vinyl, pillar=0.62)
    c.wheels((1.25 * k, 4.4 * k), 0.995, cover=(1.25 * k,))
    for i in (1, -1):
        c.bar((-0.06, i * 0.945, 0.40), (-0.06, i * 0.945, 0.95), 0.13, 0.12, **CHROME)
        c.bar((-0.13, i * 0.945, 0.46), (-0.13, i * 0.945, 0.90), 0.05, 0.03, color=(72, 20, 22), mat=PAINT)
        c.bar((-0.135, i * 0.945, 0.50), (-0.135, i * 0.945, 0.63), 0.06, 0.03, color=(168, 26, 28), mat=PAINT)
        c.bar((0.3, i * 1.016, 0.52), (L - 0.3, i * 1.016, 0.52), 0.02, 0.04, **CHROME)
    c.bar((-0.05, -0.86, 0.50), (-0.05, 0.86, 0.50), 0.1, 0.22, **CHROME)
    c.bar((L + 0.04, -0.98, 0.48), (L + 0.04, 0.98, 0.48), 0.1, 0.2, **CHROME)
    c.plates([[(L + 0.004, 0.62, 0.60), (L + 0.004, -0.62, 0.60), (L + 0.004, -0.62, 0.80), (L + 0.004, 0.62, 0.80)][::-1]], **CHROME)
    c.plates([[(-0.105, 0.17, 0.44), (-0.105, -0.17, 0.44), (-0.105, -0.17, 0.60), (-0.105, 0.17, 0.60)]], color=(200, 200, 196), mat=PAINT)
    return c


def glasshouse(c, k, at, roof, pillar):
    """Windows and roof of a car. at: places of the lower and upper corners along the car; pillar: width of the rear one."""
    y0, y1 = 0.985, 1.36
    base = [(at["rear"] * k, 0.60), (at["side"] * k, 0.84), (at["front"] * k, 0.85), (at["nose"] * k, 0.60)]
    top = [(at["roof"][0] * k, 0.52), (at["roof"][1] * k, 0.66), (at["roof"][2] * k, 0.67), (at["roof"][3] * k, 0.50)]
    lo, hi = [(a, w, y0) for a, w in base], [(a, w, y1) for a, w in top]
    m = lambda q: (q[0], -q[1], q[2])
    c.plates([[m(lo[0]), lo[0], hi[0], m(hi[0])], [lo[3], m(lo[3]), m(hi[3]), hi[3]]], **TINT)  # rear and front screens
    c.both([lo[0], lo[1], hi[1], hi[0]], **roof)
    c.both([lo[2], lo[3], hi[3], hi[2]], **TINT)
    mix = lambda p, q, t: tuple(np.array(p) + (np.array(q) - p) * t)
    t = pillar / (lo[2][0] - lo[1][0])
    a, b = mix(lo[1], lo[2], t), mix(hi[1], hi[2], t * 0.8)
    c.both([lo[1], a, b, hi[1]], **roof)
    c.both([a, lo[2], hi[2], b], **TINT)
    rows = []
    for (a, w), lift in zip([top[0], top[1], ((top[1][0] + top[2][0]) / 2, 0.67), top[2], top[3]], (0.0, 0.035, 0.06, 0.045, 0.0)):
        rows.append([(a, w * s, y1 + lift * (1 - abs(s) ** 2.4) + 0.012 * (abs(s) < 0.99)) for s in (1, 0.8, 0.4, 0, -0.4, -0.8, -1)])
    c.skin(np.array(rows), **roof)
    for q in ((lo[2], hi[2]), (lo[3], hi[3])):
        for s in (1, -1):
            c.bar(*[(x, w * s * 1.005, h) for x, w, h in q], 0.04, 0.04, **CHROME)
    for s in (1, -1):
        c.bar(*[(x, w * s * 1.01, h) for x, w, h in (lo[1], lo[2])], 0.02, 0.035, **CHROME)
