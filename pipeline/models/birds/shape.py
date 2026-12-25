"""One mesh for everything that flies: the same corners in the same order, moved to where a kind has them.

All kinds share the index, so that one draw call can hold a pelican next to a swift. Model space: metres, +X right, +Y up,
-Z forward. Flying birds have the joints of their wings at the origin and hold them out flat: the beat, the bend at the
wrist and the bank are added in src/render/shaders/bird.fly.glsl. Birds at rest stand on y = 0 with folded wings.
"""
import numpy as np

SIDES = 10
STATIONS = 19  # bill 0-3, head 4-6, neck 7-10, trunk 11-18
SPAN = 6  # stations along the arm of a wing
AIRFOIL = np.array([0.0, 0.1, 0.38, 0.72, 1.0, 0.78, 0.42, 0.1])  # round the section: leading edge, over the top, trailing edge, back below
OVER = np.array([0, 1, 1, 1, 0, -1, -1, -1])
BLADES = 7  # primaries, the long feathers of the hand
RAYS = 7
BODY, WING, BLADE, TAIL, LEG, EYE, SHADE = range(7)

# How the tips of the primaries lie between the wrist and the wing tip: share of the way out, and share of the way back
POINTED = ([0.12, 0.28, 0.45, 0.61, 0.76, 0.90, 1.0], [0.96, 0.82, 0.66, 0.50, 0.33, 0.16, 0.0])
HALFWAY = ([0.15, 0.35, 0.55, 0.72, 0.86, 0.95, 1.0], [0.99, 0.92, 0.80, 0.63, 0.43, 0.22, 0.03])
ROUNDED = ([0.17, 0.4, 0.61, 0.79, 0.92, 0.985, 1.0], [1.0, 0.98, 0.90, 0.75, 0.55, 0.32, 0.1])

lerp = lambda a, b, t: a + (b - a) * t


class Corners:
    """Collects the corners of one kind in one pose, and the triangles once."""

    def __init__(self):
        self.p, self.part, self.s, self.t = [], [], [], []
        self.count = 0

    def add(self, pos, part, s=0.0, tri=()):
        pos = np.asarray(pos, float).reshape(-1, 3)
        self.p.append(pos)
        self.part.append(np.full(len(pos), part))
        self.s.append(np.broadcast_to(np.asarray(s, float), (len(pos),)))
        if len(tri):
            self.t.append(np.asarray(tri, int).reshape(-1, 3) + self.count)
        self.count += len(pos)

    def done(self):
        return np.concatenate(self.p), np.concatenate(self.part), np.concatenate(self.s), np.concatenate(self.t)


def spine(points):
    """Fills in between the given stations. points: {station: (z, y, half width, height above the axis, height below)}."""
    k = sorted(points)
    v = np.array([points[i] for i in k], float)
    out = np.zeros((STATIONS, 5))
    x = np.arange(STATIONS)
    for c in range(5):
        # Cubic through the given stations without overshooting, so that a neck bends smoothly
        d = np.diff(v[:, c]) / np.diff(k)
        m = np.concatenate([[d[0]], np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / (d[1:] + d[:-1] + 1e-12), 0) if c > 1 else (d[1:] + d[:-1]) / 2, [d[-1]]])
        for i in range(len(k) - 1):
            h = k[i + 1] - k[i]
            q = x[k[i] : k[i + 1] + 1]
            t = (q - k[i]) / h
            out[q, c] = (2 * t**3 - 3 * t**2 + 1) * v[i, c] + (t**3 - 2 * t**2 + t) * h * m[i] + (3 * t**2 - 2 * t**3) * v[i + 1, c] + (t**3 - t**2) * h * m[i + 1]
    return out


def around(line, k, psi, out=0.0):
    """A point on the skin at station k (may lie between two), psi radians from the back towards the right side."""
    k = np.clip(np.asarray(k, float), 0, STATIONS - 1)
    i = np.minimum(k.astype(int), STATIONS - 2)
    f = (k - i)[..., None]
    a = line[i] * (1 - f) + line[i + 1] * f
    t = np.gradient(line[:, :2], axis=0)
    t = t[i] * (1 - f) + t[i + 1] * f
    t = t / np.maximum(np.linalg.norm(t, axis=-1, keepdims=True), 1e-9)
    tz, ty = t[..., 0], t[..., 1]
    s, c = np.sin(psi), np.cos(psi)
    up = np.where(c > 0, a[..., 3], a[..., 4]) * c + out * c
    # The axis runs backwards (+z), so "up" is square to it: (y, z) = (tz, -ty)
    return np.stack([(a[..., 2] + out) * s, a[..., 1] + up * tz, a[..., 0] - up * ty], -1)


def tube(m, line):
    k, j = np.meshgrid(np.arange(STATIONS), np.arange(SIDES), indexing="ij")
    p = around(line, k.astype(float), j / SIDES * 2 * np.pi)
    a, b = (k[:-1] * SIDES + j[:-1]).ravel(), (k[:-1] * SIDES + (j[:-1] + 1) % SIDES).ravel()
    m.add(p.reshape(-1, 3), BODY, (k / (STATIONS - 1)).ravel(), np.concatenate([np.stack([a, a + SIDES, b], 1), np.stack([b, a + SIDES, b + SIDES], 1)]))


class Plan:
    """The outline of a wing held out flat. All lengths in metres, s from 0 at the shoulder to 1 at the tip."""

    def __init__(self, half, at, wrist, hand, chord, forward, back, tips, bend=1.5, slots=0.0, camber=0.09, thick=0.11):
        self.half, self.at, self.w, self.h = half, at, wrist, hand
        self.c0, self.c1, self.c2 = chord
        self.lead0, self.lead1, self.tip = -0.36 * self.c0, -0.36 * self.c0 - forward, -0.36 * self.c0 - forward + back
        self.tips, self.bend, self.slots, self.camber, self.thick = tips, bend, slots, camber, thick
        self.stations = np.array([0.0, wrist * 0.34, wrist * 0.68, wrist, lerp(wrist, hand, 0.5), hand])

    def lead(self, s):
        s = np.asarray(s, float)
        t = np.clip((s - self.w) / (1 - self.w), 0, 1)
        return np.where(s < self.w, lerp(self.lead0, self.lead1, np.clip(s / self.w, 0, 1) ** 0.85), self.lead1 + (self.tip - self.lead1) * t**self.bend)

    def chord(self, s):
        # Beyond the wrist only the bones of the hand are left, and the primaries take over
        return np.interp(s, [0, self.w * 0.6, self.w, self.h], [self.c0, lerp(self.c0, self.c1, 0.35), self.c1, self.c2 * 0.36])

    def blade(self, i):
        """Foot and tip of a primary as (s, z)."""
        q = i / (BLADES - 1)
        inner, outer = np.array([self.w * 0.97, self.lead1 + 0.5 * self.c1]), np.array([self.h * 0.98, float(self.lead(self.h * 0.98)) + 0.16 * self.c2])
        s, z = self.tips[0][i], self.tips[1][i]
        rear = self.lead1 + self.c1
        return lerp(inner, outer, q), np.array([self.w + (1 - self.w) * s, self.tip + (rear - self.tip) * z])


def wing(m, plan, side):
    s = np.repeat(plan.stations[:, None], 8, 1)
    c = np.tile(AIRFOIL, (SPAN, 1))
    chord, lead = plan.chord(plan.stations)[:, None], plan.lead(plan.stations)[:, None]
    fine = np.interp(plan.stations, [0, plan.w, plan.h], [1.0, 0.85, 0.45])[:, None]
    y = plan.camber * chord * 4 * c * (1 - c) * 0.55 + OVER * plan.thick * chord * fine * 0.5 * np.array([0, 0.85, 1.0, 0.5, 0, 0.35, 0.5, 0.6])
    p = np.stack([side * (plan.at + s * plan.half), y, lead + c * chord], -1).reshape(-1, 3)
    k, j = np.meshgrid(np.arange(SPAN - 1), np.arange(8), indexing="ij")
    a, b = (k * 8 + j).ravel(), (k * 8 + (j + 1) % 8).ravel()
    t = np.concatenate([np.stack([a, b, a + 8], 1), np.stack([b, b + 8, a + 8], 1)])
    m.add(p, WING, s.ravel(), t if side > 0 else t[:, ::-1])
    along = np.array([0.0, 0.42, 0.8, 1.0])
    ends = [plan.blade(i) for i in range(BLADES)]
    for i, (foot, tip) in enumerate(ends):
        d = (tip - foot) * [plan.half, 1]
        length = np.linalg.norm(d)
        d /= length
        across = np.array([-d[1], d[0]])  # towards the trailing edge and the body
        near = ends[i - 1] if i else ends[1]
        gap = lambda t: abs(np.dot((lerp(foot, tip, t) - lerp(near[0], near[1], t)) * [plan.half, 1], across))
        wide = np.array([max(gap(0.0) * 2.1, 0.12 * length), max(gap(0.42) * 1.75, 0.1 * length), gap(0.8) * lerp(2.0, 0.66, plan.slots), gap(0.8) * lerp(1.35, 0.3, plan.slots)]) / 2
        rows = []
        for t, h in zip(along, wide):
            q = foot * [plan.half, 1] + d * length * t - across * 0.05 * length * np.sin(np.pi * t)
            for e in (-1, 1):
                r = q + across * e * h
                rows.append([side * (plan.at + r[0]), 0.004 * plan.half * (BLADES / 2 - i) - 0.0015 * plan.half, r[1]])
        n = np.arange(3) * 2
        t = np.concatenate([np.stack([n, n + 1, n + 2], 1), np.stack([n + 1, n + 3, n + 2], 1)])
        m.add(rows, BLADE, np.repeat(lerp(foot[0], tip[0], along), 2), t if side > 0 else t[:, ::-1])


def tail(m, line, length, wide, shape, spread, lift=0.0, slope=0.0):
    """A fan. shape: how much longer the middle feathers are than the outer ones, negative for a fork; spread in degrees."""
    z, y, w, hu, _ = line[-1]
    r = np.linspace(-1, 1, RAYS)
    rows = []
    for t in (0.0, 0.55, 1.0):
        a = np.radians(spread) * r
        far = length * (1 - shape * np.abs(r) ** 1.4)
        x = r * w * 0.8 + np.sin(a) * far * t + r * wide * t * 0.5
        rows.append(np.stack([x, y + hu * 0.15 + (lift - slope * t) * length + 0.02 * length * (1 - r**2), z - 0.12 * length + np.cos(a) * far * t * 1.12], 1))
    k, j = np.meshgrid(np.arange(2), np.arange(RAYS - 1), indexing="ij")
    a = (k * RAYS + j).ravel()
    m.add(np.concatenate(rows), TAIL, np.repeat([0.0, 0.55, 1.0], RAYS), np.concatenate([np.stack([a, a + RAYS, a + 1], 1), np.stack([a + 1, a + RAYS, a + RAYS + 1], 1)]))


def leg(m, points, radius, foot, side):
    """points: hip, ankle joint, above the foot, foot, as (x, y, z); foot: length of the toes, or 0 when they are tucked away."""
    pts = np.asarray(points, float) * [side, 1, 1]
    ring = []
    for p, r in zip(pts, radius):
        ring += [p + np.array([np.cos(a) * r, 0, np.sin(a) * r]) for a in np.arange(4) * np.pi / 2 + 0.785]
    k, j = np.meshgrid(np.arange(3), np.arange(4), indexing="ij")
    a, b = (k * 4 + j).ravel(), (k * 4 + (j + 1) % 4).ravel()
    m.add(ring, LEG, np.repeat([0.0, 0.33, 0.66, 1.0], 4), np.concatenate([np.stack([a, b, a + 4], 1), np.stack([b, b + 4, a + 4], 1)]))
    c = pts[-1]
    toes = np.array([[0, 0.15, 0.1], [-0.62, 0, -0.75], [0.05, 0, -1.0], [0.62, 0, -0.7], [0, 0, 0.45]]) * foot * [side, 1, 1]
    m.add(c + toes, LEG, 1.0, [(0, 2, 1), (0, 3, 2), (0, 1, 4), (0, 4, 3)])


def eyes(m, line, station, psi, r):
    for side in (1, -1):
        c = around(line, np.array([station]), side * psi, r * 0.25)[0]
        m.add([c + [0, r, 0], c + [0, 0, -r], c + [0, -r, 0], c + [0, 0, r]], EYE, 0, [(0, 1, 2), (0, 2, 3)])


def shade(m, wide, long, at=0.0):
    m.add([[-wide, 0.004, at - long], [wide, 0.004, at - long], [wide, 0.004, at + long], [-wide, 0.004, at + long]], SHADE, 0, [(0, 2, 1), (0, 3, 2)])


def folded(m, line, side, front, rear, tip, low=1.5, high=0.2, out=0.004, slope=0.0):
    """A wing at rest: the arm lies across the flank, its flight feathers along the back, the primaries stick out behind.

    front, rear: stations between which the arm lies; tip: metres the longest primary reaches behind the tail end of the body;
    slope: how steeply the tail falls that they lie on.
    """
    s = np.repeat(np.linspace(0, 1, SPAN)[:, None], 8, 1)
    c = np.tile(AIRFOIL, (SPAN, 1))
    k = front + (0.1 * s + c * (0.94 - 0.18 * s)) * (rear - front)
    psi = high + (low - high) * np.clip(s * 1.05, 0, 1) ** 0.8 * (1 - 0.25 * c)
    bulge = out * (1 + 1.6 * np.sin(np.pi * np.clip(c * 0.9 + 0.05, 0, 1))) * np.where(OVER < 0, 0.2, 1.0)
    p = around(line, k, side * psi, bulge)
    n, j = np.meshgrid(np.arange(SPAN - 1), np.arange(8), indexing="ij")
    a, b = (n * 8 + j).ravel(), (n * 8 + (j + 1) % 8).ravel()
    t = np.concatenate([np.stack([a, b, a + 8], 1), np.stack([b, b + 8, a + 8], 1)])
    m.add(p.reshape(-1, 3), WING, s.ravel(), t if side > 0 else t[:, ::-1])
    end = line[-1]
    for i in range(BLADES):
        q = i / (BLADES - 1)
        rows = []
        for t in (0.0, 0.42, 0.8, 1.0):
            k0 = front + (rear - front) * lerp(0.45, 0.62, q)
            psi0 = lerp(0.8, 1.15, q)
            foot = around(line, np.array([k0]), side * psi0, out * 1.5)[0]
            back = np.array([side * end[2] * 0.35, end[1] + end[3] * 0.8 - (0.1 + slope) * abs(tip) * lerp(0.4, 1.0, q), end[0] + tip * lerp(0.25, 1.0, q)])
            mid = around(line, np.array([lerp(k0, STATIONS - 1.5, 0.6)]), side * 0.75, out * 2.2)[0]
            c0 = (1 - t) ** 2 * foot + 2 * t * (1 - t) * mid + t * t * back
            half = 0.012 * max(1.0, np.linalg.norm(back - foot) * 5) * [1.0, 1.1, 0.8, 0.25][int(round(t * 3.2)) if t < 1 else 3]
            for e in (-1, 1):
                rows.append(c0 + [side * out * 0.4 * e, half * e, half * 0.4 * e])
        n = np.arange(3) * 2
        t = np.concatenate([np.stack([n, n + 1, n + 2], 1), np.stack([n + 1, n + 3, n + 2], 1)])
        m.add(rows, BLADE, 1.0, t if side > 0 else t[:, ::-1])


def normals(p, tri, part):
    """Smooth inside each part, by the area of the faces around a corner; corners at the same place share it."""
    e = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
    n = np.zeros_like(p)
    for i in range(3):
        np.add.at(n, tri[:, i], e)
    _, same = np.unique(np.concatenate([np.round(p, 5), part[:, None]], 1), axis=0, return_inverse=True)
    whole = np.zeros((same.max() + 1, 3))
    single = np.isin(part, (BODY,))
    np.add.at(whole, same.ravel()[single], n[single])
    n[single] = whole[same.ravel()[single]]
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
