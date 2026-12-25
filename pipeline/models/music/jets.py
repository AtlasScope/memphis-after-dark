"""The two aircraft of Elvis Presley beside the boulevard: Lisa Marie (Convair 880) and Hound Dog II (Lockheed JetStar).

Where they stand comes from the aerial photograph of June 2025, their heights from the lidar of 2017, their shape from the
makers' published sizes (39.4 x 36.6 m and 18.4 x 16.6 m), livery and lettering from photographs of 2008 and 2010.
"""
from scipy.interpolate import PchipInterpolator

from .graceland import IRON, WHITE
from .kit import *  # noqa: F403

SKIN = dict(color=(222, 222, 218), mat=CARPAINT)
BLUE = dict(color=(24, 46, 98), mat=CARPAINT)
RED_ = dict(color=(158, 34, 34), mat=CARPAINT)
GREY = dict(color=(150, 152, 154), mat=PAINT)
RUBBER_ = dict(color=(26, 26, 27), mat=RUBBER)
CANVAS = (22, 44, 78)
TAN = dict(color=(166, 152, 130), mat=WOOD, grain=0.8)


class Hull:
    """A fuselage in a frame whose u runs from the nose to the tail: x metres behind the nose, h metres above its axis, side 1 or -1 of v.

    stations: rows of (x, height of the middle, half height, half width)."""

    def __init__(self, F, y, stations):
        self.F, self.y, self.s = F, y, np.asarray(stations, float)
        self.f = PchipInterpolator(self.s[:, 0], self.s[:, 1:])

    def size(self, x):
        return np.moveaxis(self.f(x), -1, 0)

    def points(self, x, angle, off=0.0):
        """Scene points and normals; angle: 0 at the side, 90 on top, -90 below; side by the sign of the cosine."""
        x, a = np.broadcast_arrays(np.asarray(x, float), np.asarray(angle, float))
        c, rh, rw = self.size(x)
        dx = 0.05
        c1, h1, w1 = self.size(np.clip(x + dx, 0, self.s[-1, 0]))
        c0, h0, w0 = self.size(np.clip(x - dx, 0, self.s[-1, 0]))
        v, h = rw * np.cos(a), c + rh * np.sin(a)
        slope = ((c1 - c0) * np.sin(a) + (h1 - h0) * np.sin(a) ** 2 + (w1 - w0) * np.cos(a) ** 2) / (2 * dx)
        n = np.stack([-slope, np.cos(a) / np.maximum(rw, 1e-3) * rh, np.sin(a)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        t, w = np.array(self.F(1, 0)) - self.F(0, 0), np.array(self.F(0, 1)) - self.F(0, 0)
        base = np.asarray(self.F(0, 0), float)
        q = base + (x + off * n[..., 0])[..., None] * t + (v + off * n[..., 1])[..., None] * w
        p = np.stack([q[..., 0], self.y + h + off * n[..., 2], -q[..., 1]], -1)
        d = n[..., 0, None] * t + n[..., 1, None] * w
        return p, np.stack([d[..., 0], n[..., 2], -d[..., 1]], -1)

    def angle(self, x, h):
        """Angle at which the skin has height h above the axis at station x."""
        c, rh, _ = self.size(np.asarray(x, float))
        return np.arcsin(np.clip((h - c) / np.maximum(rh, 1e-3), -1, 1))

    def band(self, b, x, a0, a1, n, side, **look):
        """Skin between two angles that may change along x."""
        t = np.linspace(0, 1, n + 1)[:, None]
        a = np.asarray(a0) * (1 - t) + np.asarray(a1) * t
        a = a if side > 0 else np.pi - a
        P, N = self.points(np.broadcast_to(x, a.shape), a)
        skin(b, P, N, **look)

    def patch(self, b, shape, x0, side, off=0.012, step=0.35, **look):
        """A flat drawing (metres along, height) laid on the skin; read from left to right on either side."""
        g = shapely.segmentize(shape, step)
        s = -1 if side > 0 else 1

        def place(q):
            x = x0 + s * q[:, 0]
            a = self.angle(x, q[:, 1])
            return self.points(x, a if side > 0 else np.pi - a, off)[0]

        w = np.array(self.F(0, side)) - self.F(0, 0)
        flatten(b, g, place, np.array([w[0], 0.12, -w[1]]), **look)


def plane_wing(b, F, y, rows, side, top=(206, 208, 208), under_=(168, 170, 172), n=7, tip=True):
    """Wing or tailplane. rows: (out, x of leading edge, chord, height, thickness) from root to tip."""
    k = np.concatenate([np.linspace(1, 0, n) ** 1.6, (np.linspace(0, 1, n) ** 1.6)[1:]])
    thick = 0.5 * np.sqrt(np.clip(k, 0, 1)) * (1 - k) * 2.6 * 0.77
    sgn = np.concatenate([np.full(n, 1.0), np.full(n - 1, -1.0)])
    P = np.array([[up(F(x + c * q, side * o), y + h + t * z * s * (1.0 if s > 0 else 0.7)) for q, z, s in zip(k, thick, sgn)] for o, x, c, h, t in rows])
    for part, color, up_side in ((P[:, :n], top, 1), (P[:, n - 1 :], under_, -1)):
        N = np.cross(np.gradient(part, axis=1), np.gradient(part, axis=0))
        N *= np.where(N[..., 1:2] * up_side < 0, -1, 1)
        skin(b, part, N, color=color, mat=CARPAINT)
    if tip:
        e = P[-1]
        quads(b, [[e[i], e[i + 1], e[len(e) - 2 - i], e[len(e) - 1 - i]][:: 1 if side < 0 else -1] for i in range(n - 1)], color=top, mat=CARPAINT)
    return P


def fin(b, F, y, rows, color=(222, 222, 218), v=0.0):
    """Upright tail. rows: (height, x of leading edge, chord, thickness) from foot to top."""
    k = np.array([0.0, 0.06, 0.25, 0.6, 1.0])
    z = np.array([0.0, 0.6, 1.0, 0.7, 0.05])
    for s in (-1, 1):
        P = np.array([[up(F(x + c * q, v + s * t * w / 2), y + h) for q, w in zip(k, z)] for h, x, c, t in rows])
        w = np.array(F(0, s)) - F(0, 0)
        N = np.broadcast_to(np.array([w[0], 0.0, -w[1]]), P.shape).copy()
        t = np.array(F(1, 0)) - F(0, 0)
        N += np.array([t[0], 0, -t[1]]) * np.array([-1.2, -0.35, 0.0, 0.08, 0.1])[None, :, None]
        skin(b, P, N, color=color, mat=CARPAINT)
    h, x, c, t = rows[-1]
    lid(b, [F(x, v), F(x + c * 0.3, v + t / 2), F(x + c, v), F(x + c * 0.3, v - t / 2)], y + h, color=color, mat=CARPAINT)


def nacelle(b, F, y, x, v, h, length, r, mouth=(150, 104, 28), trim=True):
    P = lambda d, z=0.0: up(F(x + d, v), y + h + z)
    b.tube([P(0), P(length * 0.12), P(length * 0.45), P(length * 0.8), P(length)], [r * 0.82, r, r * 1.02, r * 0.86, r * 0.62], sides=14, color=(216, 216, 212), mat=CARPAINT)
    b.tube([P(-0.012), P(0.02)], [r * 0.8, r * 0.8], sides=14, color=mouth, mat=PAINT)
    b.tube([P(length - 0.02), P(length + 0.35)], [r * 0.5, r * 0.36], sides=10, color=(70, 68, 66), mat=METAL)
    if trim:
        b.tube([P(length * 0.17), P(length * 0.2)], [r * 1.02, r * 1.025], sides=14, caps=False, **RED_)
        b.tube([P(length * 0.2), P(length * 0.27)], [r * 1.025, r * 1.03], sides=14, caps=False, **BLUE)


def wheels(b, F, y, x, v, r, w, axles=(0.0,), pair=0.34):
    for a in axles:
        for s in (-pair, pair):
            c, k = np.array(F(x + a, v + s)), np.array(F(0, 1)) - F(0, 0)
            p, q = up(c - k * w / 2, y + r), up(c + k * w / 2, y + r)
            b.tube([p, q], r, sides=14, smooth=True, **RUBBER_)
            b.tube([up(c - k * (w / 2 + 0.012), y + r), up(c + k * (w / 2 + 0.012), y + r)], r * 0.55, sides=10, color=(190, 190, 186), mat=PAINT)


def bolt(k=1.0):
    """The lightning flash of the band's motto."""
    p = [(0.12, 1.0), (-0.16, 0.42), (0.0, 0.46), (-0.12, 0.06), (0.02, 0.1), (-0.06, -0.3), (0.2, 0.24), (0.06, 0.22), (0.22, 0.6), (0.06, 0.56), (0.24, 1.0)]
    return shapely.affinity.scale(shapely.Polygon(p), k, k, origin=(0, 0))


def tail_art(S, F, y, x, h, v, k=1.0):
    """Flag, letters and flash on both sides of a fin."""
    gold = dict(color=(120, 96, 52), mat=PAINT)
    for s in (-1, 1):
        a, c = F(x + 1.6, s * v), F(x - 1.6, s * v)
        f = Face(S.main, S.fine, *((a, c) if s > 0 else (c, a)), y, S.close)
        m = f.L / 2
        for ch, dx, dy in (("T", -0.42, 0.0), ("C", 0.0, 0.3), ("B", 0.42, 0.0)):
            f.text(ch, m + dx * k, h + dy * k, 0.42 * k, 0.012, "libre-franklin", fine=True, weight=700, depth=0.0, curve=3, **gold)
        f.sheet(shapely.affinity.translate(bolt(1.05 * k), m - 0.04 * k, h - 0.92 * k), 0.012, fine=True, **gold)
        w, t = 1.15 * k, 0.62 * k
        x0, y0 = m - w / 2, h + 1.2 * k
        f.blocks([(x0, x0 + w, y0 + i * t / 7, y0 + (i + 1) * t / 7) for i in range(0, 7, 2)], 0.012, faces="f", fine=True, color=(158, 34, 40), mat=PAINT)
        f.blocks([(x0, x0 + w, y0 + i * t / 7, y0 + (i + 1) * t / 7) for i in range(1, 7, 2)], 0.012, faces="f", fine=True, color=(220, 220, 216), mat=PAINT)
        f.blocks([(x0, x0 + w * 0.42, y0 + t * 0.45, y0 + t)], 0.016, faces="f", fine=True, color=(28, 42, 92), mat=PAINT)


def stairs_up(S, F, u, v0, v1, y, top, w=1.5):
    """Open steel stairs with a blue canvas roof, from v0 on the ground to v1 at a cabin door `top` metres up (v0 < v1)."""
    b, d = S.main, S.fine
    head = v1 - 1.9
    P = lambda s, v, h: up(F(u + s, v), y + h)
    for s in (-w / 2, w / 2):
        b.beam(P(s, v0, 0.1), P(s, head, top), 0.08, 0.3, **GREY)
        b.beam(P(s, head, top), P(s, v1, top), 0.08, 0.2, **GREY)
        d.beam(P(s, v0, 1.1), P(s, head, top + 1.0), 0.05, 0.05, **GREY)
        d.beam(P(s, head, top + 1.0), P(s, v1, top + 1.0), 0.05, 0.05, **GREY)
        for v in (head, v1 - 0.3):
            b.beam(P(s, v, 0), P(s, v, top), 0.1, 0.1, up=(1, 0, 0), **GREY)
        b.beam(P(s, head, 0.15), P(s, v1 - 0.3, top - 0.2), 0.06, 0.06, **GREY)
    n = 14
    for i in range(n):
        d.box(np.array(P(0, v0 + (head - v0) * (i + 0.5) / n, 0.1 + (top - 0.1) * (i + 1) / n)), (w, 0.04, 0.3), yaw=F.heading, **GREY)
    b.box(np.array(P(0, (head + v1) / 2, top)), (w, 0.08, v1 - head), yaw=F.heading, **GREY)
    G = S.frame(*(np.array(F(u, 0)) + S.origin), np.degrees(np.arctan2(F.v[1], F.v[0])))
    cloth = dict(color=CANVAS, mat=MATTE)
    vault(b, G, v0, head, w * 0.62, y + 2.3, y + top + 2.4, 0.55, 8, (False, False), 0.55, **cloth)
    vault(b, G, head, v1 + 0.5, w * 0.76, y + top + 3.2, y + top + 3.2, 0.95, 8, (True, True), 1.1, **cloth)


def lisa_marie(S):
    b, d = S.main, S.fine
    F = S.frame(3148.5, -10878.35, 180.0)  # u runs from the nose to the tail
    y = Z_ = S.ground(F(20, 0)) + 0.1
    S.on(y)
    axis = 3.55
    H = Hull(F, y + axis, [(0, -0.62, 0.03, 0.03), (0.25, -0.6, 0.34, 0.33), (0.8, -0.53, 0.66, 0.64), (1.7, -0.4, 1.02, 0.97), (2.8, -0.22, 1.36, 1.28), (4.0, -0.07, 1.62, 1.48), (5.6, 0.0, 1.76, 1.6), (7.5, 0, 1.78, 1.63),
                           (25.5, 0, 1.78, 1.63), (28.6, 0.16, 1.6, 1.48), (31.7, 0.5, 1.2, 1.12), (34.5, 0.86, 0.8, 0.72), (36.8, 1.14, 0.42, 0.36), (37.85, 1.25, 0.14, 0.12)])
    x = np.concatenate([[0, 0.12, 0.3, 0.6, 0.9, 1.15, 1.4, 1.7, 2.0, 2.3, 2.6, 3.0, 3.4, 3.9, 4.5, 5.6, 7.0], np.linspace(10, 25.5, 6), np.linspace(27.0, 37.85, 9)])
    # Edges of the blue band: over the windows, below them, and how it spreads over the nose.
    hi = np.interp(x, [0, 1.0, 2.4, 3.4, 4.6, 8, 26, 32.2, 37.85], [-0.35, 0.25, 0.62, 0.78, 0.86, 0.86, 0.86, 1.12, 1.33])
    lo = np.interp(x, [0, 0.9, 1.4, 2.0, 2.6, 3.4, 4.4, 8, 26, 32.2, 37.85], [-3, -2.2, -1.4, -0.72, -0.25, 0.08, 0.22, 0.28, 0.28, 0.72, 1.18])
    line = np.interp(x, [0, 1, 26, 37.85], [0.03, 0.07, 0.07, 0.03])
    for side in (1, -1):
        A = [np.full(len(x), -np.pi / 2), H.angle(x, lo - line), H.angle(x, lo), H.angle(x, hi), H.angle(x, hi + line), np.full(len(x), np.pi / 2)]
        for i, (n, look) in enumerate(((6, SKIN), (1, RED_), (2, BLUE), (1, RED_), (5, SKIN))):
            H.band(b, x, A[i], np.maximum(A[i + 1], A[i]), n, side, **look)
        # Windows, doors, name, number.
        row = [shapely.box(0, 0.43, 0.2, 0.73)]
        for k in range(38):
            q = 8.2 + 0.51 * k
            if 15.4 < q < 16.2:
                continue
            H.patch(d, row[0], q + (0.1 if side > 0 else -0.1), side, 0.014, 1.0, color=(150, 156, 160) if k % 3 else (70, 76, 84), mat=GLASS)
        for q, w, h0, h1 in ((5.1, 0.92, -0.92, 1.02), (29.6, 0.85, -0.45, 1.25)):
            g = shapely.box(-w / 2, h0, w / 2, h1).buffer(-0.12).buffer(0.12, quad_segs=3)
            H.patch(d, g.difference(g.buffer(-0.035)), q, side, 0.016, 0.3, color=(96, 98, 102), mat=PAINT)
        name, w = letters("Lisa Marie", 0.42, "damion", curve=3)
        H.patch(d, shapely.affinity.translate(name, -w / 2, -0.78), 3.35, side, 0.014, 0.3, color=(32, 74, 118), mat=PAINT)
        number, w = letters("N880EP", 0.3, "barlow-condensed", 700, 0.03, curve=2)
        H.patch(d, shapely.affinity.translate(number, -w / 2, 0.22), 32.6, side, 0.014, 0.4, color=(40, 44, 60), mat=PAINT)
        s = 1 if side > 0 else -1
        for q in ([(-0.95, 0.80), (-0.42, 0.70), (-0.42, 1.24), (-0.70, 1.22)], [(-0.36, 0.69), (0.16, 0.64), (0.22, 1.02), (-0.36, 1.24)], [(0.22, 0.63), (0.62, 0.52), (0.62, 0.76), (0.28, 1.0)]):
            g = shapely.Polygon([(-s * a, h) for a, h in q])
            H.patch(b, shapely.geometry.polygon.orient(g), 2.62, side, 0.02, 0.3, color=(24, 28, 32), mat=GLASS)
    # Windscreen.
    for a0, a1 in ((52, 87), (93, 128)):
        P = H.points(np.array([[1.95, 1.95], [2.75, 2.9]]), np.radians([[a0, a1], [a0 + 2 if a0 < 90 else a0, a1 if a0 < 90 else a1 - 2]]), 0.03)[0]
        facing(b, [P[0, 0], P[0, 1], P[1, 1], P[1, 0]], np.array([1.0, 1.0, 0]), color=(24, 28, 32), mat=GLASS)
    wing = lambda s: [(0.9, 11.5, 10.45, 2.42, 1.0), (5.6, 15.2, 6.75, 2.9, 0.68), (8.4, 17.4, 5.9, 3.2, 0.5), (17.6, 24.7, 3.15, 3.75, 0.26), (18.2, 25.4, 2.4, 3.8, 0.1)]
    tail = [(0.3, 32.3, 4.9, 4.55, 0.36), (6.6, 36.9, 2.1, 4.85, 0.14)]
    for s in (-1, 1):
        plane_wing(b, F, y, wing(s), s)
        plane_wing(b, F, y, tail, s)
        for v, nose in ((6.75, 12.5), (12.65, 16.8)):
            h = np.interp(v, [6.0, 17.6], [2.85, 3.75])
            nacelle(b, F, y, nose, s * v, h - 1.05, 4.5, 0.62)
            edge_ = np.interp(v, [0.9, 8.4, 17.6], [11.5, 17.4, 24.7])
            fin(b, F, y, [(h - 0.5, nose + 1.0, 4.0, 0.2), (h + 0.05, edge_ + 0.15, 3.2, 0.2)], v=s * v)
        wheels(b, F, y - 0.05, 20.4, s * 2.9, 0.5, 0.36, (-0.6, 0.6))
        b.beam(up(F(20.4, s * 2.9), y + 0.5), up(F(20.2, s * 2.7), y + 2.6), 0.26, 0.26, up=(1, 0, 0), **GREY)
        b.beam(up(F(19.8, s * 2.9), y + 0.5), up(F(21.0, s * 2.9), y + 0.5), 0.2, 0.2, **GREY)
        d.beam(up(F(20.4, s * 2.9), y + 1.0), up(F(18.6, s * 2.2), y + 2.4), 0.1, 0.1, **GREY)
    wheels(b, F, y - 0.05, 4.3, 0.0, 0.42, 0.26)
    b.beam(up(F(4.3, 0), y + 0.4), up(F(4.0, 0), y + 2.0), 0.2, 0.2, up=(1, 0, 0), **GREY)
    d.beam(up(F(4.3, 0), y + 0.9), up(F(5.6, 0), y + 2.0), 0.09, 0.09, up=(1, 0, 0), **GREY)
    prism(b, [F(u, v) for u, v in ((3.5, -0.8), (5.2, -0.8), (5.2, 0.8), (3.5, 0.8))], y - 0.2, y + 0.06, color=(150, 142, 126), mat=CONCRETE)
    fin(b, F, y, [(axis + 0.9, 28.4, 1.2, 0.1), (axis + 1.75, 30.8, 5.8, 0.42), (axis + 7.75, 35.3, 2.25, 0.2)])
    tail_art(S, F, y, 34.9, axis + 4.0, 0.19, 0.86)
    # Two covered stairs on the north side.
    for u in (5.05, 29.6):
        stairs_up(S, F, u, -8.6, -1.75, y, 2.5)
    ring = [F(-0.3, 0), F(1, 1), F(11.5, 1.8), F(25.0, 18.3), F(27.9, 18.3), F(22, 2), F(32.5, 1.5), F(36.9, 6.6), F(39.1, 6.6), F(38, 0), F(39.1, -6.6), F(36.9, -6.6), F(32.5, -1.5), F(22, -2), F(27.9, -18.3), F(25.0, -18.3), F(11.5, -1.8), F(1, -1)]
    S.place("lisa-marie", "Lisa Marie", "Convair 880 of 1958, bought by Elvis Presley in April 1975 and named after his daughter. Beside the boulevard since February 1984.", ring, y, y + 11.4)


def hound_dog(S):
    b, d = S.main, S.fine
    F = S.frame(3133.1, -10855.2, 181.0)
    y = S.ground(F(9, 0)) + 0.1
    S.on(y)
    axis = 1.76
    H = Hull(F, y + axis, [(0, -0.42, 0.02, 0.02), (0.3, -0.4, 0.2, 0.2), (1.0, -0.32, 0.42, 0.42), (2.1, -0.16, 0.7, 0.7), (3.1, 0.02, 0.98, 0.92), (4.4, 0.06, 1.1, 1.06), (6.0, 0, 1.08, 1.08), (11.5, 0, 1.08, 1.08),
                           (14.0, 0.14, 0.86, 0.84), (16.2, 0.4, 0.5, 0.46), (17.9, 0.6, 0.16, 0.14)])
    x = np.array([0, 0.12, 0.3, 0.6, 1.0, 1.3, 1.6, 2.1, 2.6, 3.1, 3.6, 4.1, 4.6, 5.6, 8.0, 10.0, 11.5, 13, 14.5, 16.2, 17.9])
    hi = np.interp(x, [0, 1.0, 2.0, 3.0, 4.2, 5.2, 11, 17.9], [0.2, 0.6, 0.7, 0.62, 0.5, 0.46, 0.46, 0.66])
    lo = np.interp(x, [0, 1.6, 2.6, 3.6, 4.6, 5.6, 11, 17.9], [-3, -2.2, -1.0, -0.4, -0.05, 0.02, 0.02, 0.5])
    line = np.interp(x, [0, 1, 11, 17.9], [0.02, 0.05, 0.05, 0.02])
    for side in (1, -1):
        A = [np.full(len(x), -np.pi / 2), H.angle(x, lo - line), H.angle(x, lo), H.angle(x, hi), H.angle(x, hi + line), np.full(len(x), np.pi / 2)]
        for i, (n, look) in enumerate(((5, SKIN), (1, RED_), (2, BLUE), (1, RED_), (4, SKIN))):
            H.band(b, x, A[i], np.maximum(A[i + 1], A[i]), n, side, **look)
        for k in range(5):
            H.patch(d, shapely.box(-0.17, 0.12, 0.17, 0.42).buffer(-0.05).buffer(0.05, quad_segs=2), 6.1 + 0.95 * k, side, 0.014, 0.5, color=(150, 156, 160), mat=GLASS)
        g = shapely.box(-0.42, -0.7, 0.42, 0.8)
        if side > 0:
            H.patch(b, g, 4.6, side, 0.016, 0.25, color=(132, 130, 120), mat=METAL)
        s = 1 if side > 0 else -1
        for q in ([(-0.5, 0.52), (-0.05, 0.50), (-0.05, 0.92), (-0.4, 0.9)], [(0.0, 0.50), (0.5, 0.42), (0.35, 0.74), (0.0, 0.92)]):
            H.patch(b, shapely.geometry.polygon.orient(shapely.Polygon([(-s * a, h) for a, h in q])), 3.0, side, 0.02, 0.3, color=(24, 28, 32), mat=GLASS)
    P = H.points(np.array([[2.35, 2.35], [2.95, 2.95]]), np.radians([[50, 130], [56, 124]]), 0.025)[0]
    facing(b, [P[0, 0], P[0, 1], P[1, 1], P[1, 0]], np.array([1.0, 1.0, 0]), color=(24, 28, 32), mat=GLASS)
    for s in (-1, 1):
        plane_wing(b, F, y, [(0.6, 7.4, 4.0, 0.98, 0.42), (7.9, 11.4, 1.5, 1.2, 0.14), (8.2, 11.8, 1.0, 1.21, 0.05)], s)
        P = lambda q, h=0.0, s=s: up(F(q, s * 4.4), y + 1.08 + h)  # slipper tanks
        b.tube([P(6.6), P(7.3), P(8.6), P(11.2), P(13.0), P(13.9)], [0.04, 0.34, 0.46, 0.44, 0.22, 0.04], sides=12, **SKIN)
        b.tube([P(10.9, -0.01), P(12.3, -0.01), P(13.4, -0.01)], [0.45, 0.33, 0.14], sides=12, caps=False, **BLUE)
        for v in (1.5, 2.3):
            nacelle(b, F, y, 11.6, s * v, axis + 0.1, 2.6, 0.38, (30, 30, 32), False)
        plane_wing(b, F, y, [(0.15, 14.9, 2.2, 3.4, 0.2), (3.85, 16.9, 1.1, 3.48, 0.08)], s)
        wheels(b, F, y - 0.05, 9.4, s * 1.75, 0.34, 0.2, pair=0.18)
        b.beam(up(F(9.4, s * 1.75), y + 0.3), up(F(9.2, s * 1.6), y + 1.0), 0.12, 0.12, up=(1, 0, 0), **GREY)
        number, w = letters("N777EP", 0.36, "archivo-black", None, 0.03, 2)
        a, c = F(14.0, s * 2.7), F(11.7, s * 2.7)
        g = Face(b, d, *((a, c) if s > 0 else (c, a)), y, S.close)
        g.sheet(shapely.affinity.translate(shapely.affinity.scale(number, 0.86, 0.86, origin=(0, 0)), 0.45, axis - 0.04), 0.0, fine=True, color=(26, 34, 62), mat=PAINT)
    wheels(b, F, y - 0.05, 3.9, 0.0, 0.27, 0.16, pair=0.16)
    b.beam(up(F(3.9, 0), y + 0.3), up(F(3.8, 0), y + 1.0), 0.12, 0.12, up=(1, 0, 0), **GREY)
    fin(b, F, y, [(axis + 0.5, 12.6, 0.8, 0.08), (axis + 0.95, 13.8, 4.2, 0.26), (axis + 4.2, 15.7, 2.4, 0.16)])
    tail_art(S, F, y, 16.2, axis + 2.35, 0.16, 0.62)
    # Blue canvas over the cabin door and the covered way to the east.
    cloth = dict(color=CANVAS, mat=MATTE)
    G = S.frame(3126.4, -10854.1, 0.0)
    vault(b, G, 0.0, 7.4, 2.65, y + 3.55, y + 3.55, 1.1, 8, (True, True), 0.55, **cloth)
    R = S.frame(3132.9, -10853.1, -34.7)
    vault(b, R, 0.0, 12.4, 1.45, y + 3.55, y + 2.65, 0.95, 8, (True, True), 0.45, **cloth)
    for F_, line, top in ((G, [(u, v) for u in (0.2, 3.7, 7.1) for v in (-2.5, 2.5) if u or v > 0], 3.6), (R, [(u, v) for u in (4.2, 8.2, 12.2) for v in (-1.35, 1.35)], 3.0)):
        for q in line:
            if not (F_ is G and q[1] < 0 and q[0] < 3):  # the wing stands there
                b.beam(up(F_(*q), y - 0.3), up(F_(*q), y + top), 0.08, 0.08, up=(1, 0, 0), **IRON)
    # Board walls beside the steps to the cabin and round the machines behind the tail.
    prism(b, [F(u, v) for u, v in ((-1.2, -2.0), (4.2, -2.0), (4.2, -1.85), (-1.2, -1.85))], y - 0.2, y + 2.0, **TAN)
    ring = S.local([(3115.2, -10862.3), (3119.2, -10862.3), (3119.2, -10859.7), (3115.2, -10859.7)])
    for f in S.faces(ring, y):
        f.wall(0, f.L, -0.3, 1.95, 0.0, **(TAN | dict(mat=WOOD)))
        f.blocks([(0, f.L, 1.85, 1.98)], 0.03, -0.12, **TAN)
    S.place("hound-dog-ii", "Hound Dog II", "Lockheed JetStar, bought by Elvis Presley in September 1975 while the larger aircraft was being fitted out.", [F(-0.2, 0), F(3, 1.1), F(7, 1.2), F(11, 8.4), F(13, 8.4), F(12, 1.3), F(18, 3.7), F(18, -3.7), F(12, -1.3), F(13, -8.4), F(11, -8.4), F(7, -1.2), F(3, -1.1)], y, y + 6.1)


def ground(S):
    """Asphalt under the aircraft, white picket fences, the flat pavilion behind and the new shelter for the shuttle.

    Fences and paving as in the picture of 2025, aircraft and pavilion after the lidar of 2017."""
    b, d = S.main, S.fine
    at = lambda q: GROUND.many(np.asarray(q) + S.origin)
    paint = dict(color=(206, 204, 196), mat=PAINT)
    apron = [(3111.2, -10863.9), (3156.2, -10865.4), (3159.0, -10868.6), (3160.4, -10874.6), (3158.9, -10879.6), (3154.4, -10885.6), (3149.7, -10888.7), (3153.9, -10895.7), (3112.5, -10895.7), (3111.2, -10884.0)]
    for ring, color in ((apron, (74, 71, 68)), ([(3117.4, -10841.7), (3143.2, -10856.6), (3143.2, -10863.9), (3111.2, -10863.9), (3110.4, -10850.4)], (118, 107, 92)), ([(3105.6, -10866.0), (3111.2, -10866.0), (3111.2, -10884.0), (3112.0, -10890.0), (3105.6, -10890.0)], (112, 107, 99))):
        carpet(b, shapely.Polygon(S.local(ring)).buffer(0), S.origin, 0.16, 6.0, height=at, skirt=0.4, color=color, mat=CONCRETE, grain=0.3)
    for line in ([(3113.4, -10864.6), (3152.6, -10864.8)], [(3113.4, -10891.8), (3149.4, -10891.9)], [(3113.3, -10865.4), (3113.3, -10891.4)]):
        ribbon(d, S.local(line), 0.12, at, 0.19, **paint)
    white = WHITE | dict(color=(214, 214, 208))
    for line in ([(3118.4, -10836.6), (3117.4, -10841.9), (3110.2, -10850.4), (3110.1, -10877.0), (3111.4, -10884.0), (3112.5, -10895.8), (3113.7, -10895.8), (3117.0, -10911.6)], [(3117.4, -10841.9), (3120.0, -10842.4), (3125.0, -10845.6), (3133.0, -10850.6), (3141.2, -10855.0), (3147.4, -10858.8)],
                 [(3148.6, -10843.3), (3151.0, -10852.0), (3157.0, -10865.4), (3165.9, -10873.0), (3165.9, -10920.6), (3155.0, -10923.6), (3148.0, -10911.6), (3119.6, -10917.6)]):
        rail(d, S.local(line), at, 1.6, 0.16, 0.026, 2.4, 0.07, (0.12, 0.9), **white)
    ring = S.local([(3118.5, -10835.9), (3141.3, -10851.3), (3153.2, -10833.2), (3141.0, -10824.8), (3137.5, -10831.3), (3135.7, -10831.6), (3125.6, -10825.0)])
    y = float(np.mean(at(ring)))
    for i, f in enumerate(S.faces(ring, y)):
        f.wall(0, f.L, -1.0, 4.9, 0.0, **TAN)
        f.run([(0, 0), (0.12, 0.05), (0.12, 0.4), (0, 0.42)], 4.5, **(TAN | dict(color=(136, 124, 106))))
        if i == 0:  # a porch toward the aircraft
            f.pane(7.0, 17.5, 0.1, 2.6, 0.03, (5, 1), bar=0.06, frame=(60, 56, 50), glass=(28, 30, 32), shop=True, use=SHOP, level=0.0115, cool=0.2)
            roof = [f.plan(s, o) for s, o in ((5.2, 0.0), (19.4, 0.0), (19.4, 2.85), (5.2, 2.85))]
            prism(b, ccw(roof), y + 3.35, y + 3.7, bottom=True, **(TAN | dict(color=(136, 124, 106))))
            for s in np.linspace(5.5, 19.1, 6):
                b.beam(up(f.plan(s, 2.6), y - 0.6), up(f.plan(s, 2.6), y + 3.4), 0.14, 0.14, up=(1, 0, 0), **TAN)
    deck(b, ring, y + 4.75, y + 5.05, 0.25, dict(color=(206, 204, 198)), TAN)
    S.clear(ring)
    # The shelter by the entrance is newer than the survey, so its height is estimated.
    ring = S.local([(3102.4, -10914.4), (3116.7, -10911.9), (3120.3, -10924.9), (3105.3, -10928.1)])
    y = float(np.mean(at(ring)))
    prism(b, ring, y + 3.6, y + 3.95, bottom=True, **(white | dict(mat=PAINT)))
    for p in grow(ring, -0.7):
        b.beam(up(p, y - 0.4), up(p, y + 3.6), 0.26, 0.26, up=(1, 0, 0), color=(150, 146, 138), mat=STONE)
    for k in (0.33, 0.67):
        for i in (0, 2):
            r = grow(ring, -0.7)
            p = r[i] + (r[(i + 1) % 4] - r[i]) * k
            b.beam(up(p, y - 0.4), up(p, y + 3.6), 0.26, 0.26, up=(1, 0, 0), color=(150, 146, 138), mat=STONE)
    c = np.mean(ring, 0)
    lamp(d, c, y + 3.55, 0.14, 1.2, (255, 226, 190))
    vault(b, S.frame(3117.2, -10914.7, 13.5), 0.0, 7.4, 1.7, y + 2.7, y + 2.7, 1.0, 8, (True, True), 0.3, color=CANVAS, mat=MATTE)


def build(S):
    lisa_marie(S)
    hound_dog(S)
    ground(S)
