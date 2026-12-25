"""Tyres and rims. A wheel is built around its own axle at the height of its radius; `part` lets the shader turn it."""
import numpy as np

from mesh_format import MATTE, METAL, PAINT, RUBBER

SILVER, DARK, BLACK = (150, 152, 154), (64, 66, 69), (14, 14, 15)


def ring(r, x, n, phase=0.0):
    a = np.linspace(0, 2 * np.pi, n + 1) + phase
    return np.stack([np.full(n + 1, x), r * np.cos(a), r * np.sin(a)], 1)


def turned(b, profile, center, sides, side, **kw):
    """Surface of revolution about the axle. profile: (radius, x outwards) from the outer face inwards."""
    pr = np.asarray(profile, float)
    pos, nrm, tri = [], [], []
    n = 0
    for (r0, x0), (r1, x1) in zip(pr[:-1], pr[1:]):
        a, c = ring(r0, side * x0, sides), ring(r1, side * x1, sides)
        d = np.array([x1 - x0, r1 - r0])
        d /= max(np.hypot(*d), 1e-9)
        ang = np.linspace(0, 2 * np.pi, sides + 1)
        # Outside lies to the left of the direction from the outer face over the tread to the inner face
        nn = np.stack([np.full(sides + 1, d[1] * side), -d[0] * np.cos(ang), -d[0] * np.sin(ang)], 1)
        k = np.arange(sides)
        t = np.stack([np.stack([k, k + 1, k + sides + 2], 1), np.stack([k, k + sides + 2, k + sides + 1], 1)], 1).reshape(-1, 3)
        P = np.vstack([a, c])
        face = np.cross(P[t[0, 1]] - P[t[0, 0]], P[t[0, 2]] - P[t[0, 0]])
        if face @ nn[0] < 0:
            t = t[:, ::-1]
        pos.append(P)
        nrm.append(np.vstack([nn, nn]))
        tri.append(t + n)
        n += len(P)
    b.add(np.concatenate(pos) + np.asarray(center, float), np.concatenate(nrm), np.concatenate(tri), **kw)


def wheel(b, x, z, r, width, part, lod=0, style="five", rim=None, color=SILVER, dual=False, back=0.0):
    """x: middle of the tyre, positive on the right. rim: radius of the rim."""
    side = 1 if x > 0 else -1
    c = (x, r, z)
    rim = rim or r * 0.70
    h = width / 2
    if lod >= 2:
        a = np.linspace(0, 2 * np.pi, 7)[:-1]
        p = np.stack([np.full(6, side * h), r * np.cos(a), r * np.sin(a)], 1) + np.asarray(c, float)
        t = [(0, k, k + 1) for k in range(1, 5)]
        t = t if side < 0 else [q[::-1] for q in t]
        nn = np.cross(p[t[0][1]] - p[t[0][0]], p[t[0][2]] - p[t[0][0]])
        if nn[0] * side < 0:
            t = [q[::-1] for q in t]
        b.add(p, np.tile([side, 0, 0], (6, 1)), t, color=(30, 30, 31), mat=RUBBER, part=0)
        return
    if lod == 1:
        turned(b, [(rim, h * 0.95), (r * 0.985, h * 0.9), (r, -h * 0.8)], c, 10, side, color=(24, 24, 25), mat=RUBBER, part=part)
        a = np.linspace(0, 2 * np.pi, 9)[:-1]
        p = np.stack([np.full(8, side * h * 0.93), rim * 1.02 * np.cos(a), rim * 1.02 * np.sin(a)], 1) + np.asarray(c, float)
        t = [(0, k, k + 1) for k in range(1, 7)]
        nn = np.cross(p[1] - p[0], p[2] - p[0])
        b.add(p, np.tile([side, 0, 0], (8, 1)), t if nn[0] * side > 0 else [q[::-1] for q in t], color=tuple(int(v * 0.55) for v in color), mat=PAINT, part=part)
        return
    tyre = [(rim, h * 0.80), (rim + (r - rim) * 0.35, h), (r * 0.97, h * 0.92), (r, h * 0.70), (r, -h * 0.72), (rim, -h * 0.9)]
    turned(b, tyre, c, 20, side, color=(24, 24, 25), mat=RUBBER, part=part)
    if dual:
        inner = (x - side * (width + 0.04), r, z)
        turned(b, tyre[2:], inner, 14, side, color=(22, 22, 23), mat=RUBBER, part=part)
    # Lip and barrel of the rim, then the dark drum behind the spokes
    turned(b, [(rim * 0.93, h * 0.72), (rim, h * 0.80)], c, 20, side, color=color, mat=PAINT, part=part)
    deep = h * (0.72 - (0.95 if style != "steel" else 0.5))
    turned(b, [(rim * 0.90, deep), (rim * 0.93, h * 0.72)], c, 16, side, color=tuple(int(v * 0.45) for v in color), mat=PAINT, part=part, ao=0.6)
    turned(b, [(0.0, deep), (rim * 0.90, deep)], c, 12, side, color=(26, 25, 24), mat=MATTE, part=part, ao=0.5)
    turned(b, [(0.0, deep + 0.02), (rim * 0.62, deep + 0.02)], c, 12, side, color=(92, 88, 84), mat=METAL, part=part, ao=0.7)  # brake disc
    face = h * 0.70
    if style in ("hub", "steel"):
        # Pressed steel: a dish with a ring of holes, painted white or silver, and the hub in the middle
        dish = [(0.0, face * 0.78), (rim * 0.30, face * 0.78), (rim * 0.36, face * 0.34), (rim * 0.70, face * 0.30), (rim * 0.93, face)]
        turned(b, dish, c, 24, side, color=color, mat=PAINT, part=part)
        for k in range(10):
            a = 2 * np.pi * (k + 0.5) / 10
            m = np.array([side * (face * 0.33 + 0.004), rim * 0.56 * np.cos(a), rim * 0.56 * np.sin(a)]) + c
            e = np.linspace(0, 2 * np.pi, 7)[:-1]
            p = m + np.stack([np.zeros(6), np.cos(e) * rim * 0.085, np.sin(e) * rim * 0.085], 1)
            t = [(0, q, q + 1) for q in range(1, 5)]
            nn = np.cross(p[1] - p[0], p[2] - p[0])
            t = t if nn[0] * side > 0 else [q[::-1] for q in t]
            b.add(p, np.tile([side, 0, 0], (6, 1)), t, color=(16, 16, 17), mat=MATTE, part=part)
        for k in range(8 if style == "hub" else 5):
            a = 2 * np.pi * k / (8 if style == "hub" else 5)
            m = np.array([side * (face * 0.80), rim * 0.24 * np.cos(a), rim * 0.24 * np.sin(a)]) + c
            b.box(m, (0.03, 0.026, 0.026), color=(120, 120, 122), mat=METAL, part=part)
        return
    n = dict(five=5, ten=10, split=7, mesh=9)[style]
    for k in range(n):
        for twin in (-1, 1) if style in ("split", "five") else (0,):
            a = 2 * np.pi * k / n + twin * (0.115 if style == "five" else 0.075)
            a1 = 2 * np.pi * k / n + twin * (0.20 if style == "five" else 0.13)
            w0, w1 = (0.036, 0.030) if n <= 7 else (0.026, 0.024)
            u0, u1 = np.array([0, np.cos(a), np.sin(a)]), np.array([0, np.cos(a1), np.sin(a1)])
            v0, v1 = np.array([0, -np.sin(a), np.cos(a)]), np.array([0, -np.sin(a1), np.cos(a1)])
            X = np.array([side, 0, 0])
            p = np.array([X * face * 0.66 + u0 * rim * 0.14 - v0 * w0, X * face * 0.66 + u0 * rim * 0.14 + v0 * w0, X * face * 1.0 + u1 * rim * 0.95 + v1 * w1, X * face * 1.0 + u1 * rim * 0.95 - v1 * w1])
            q = p - X * 0.035
            v = np.vstack([p, q]) + c
            faces = [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (3, 2, 6, 7), (0, 3, 7, 4)]
            mid = v.mean(0)
            good = []
            for f in faces:
                m = v[list(f)]
                nn = np.cross(m[1] - m[0], m[2] - m[0])
                good.append(f if nn @ (m.mean(0) - mid) > 0 else f[::-1])
            b.flat(v, good, color=color, mat=PAINT, part=part)
    turned(b, [(0.0, face * 0.80), (rim * 0.15, face * 0.76), (rim * 0.20, face * 0.55)], c, 12, side, color=color, mat=PAINT, part=part)


def well(b, x0, x1, z, r, R, lod=0):
    """Dark inside of a wheel arch, from the skin of the body inwards."""
    if lod >= 2:
        return
    n = 10 if lod == 0 else 5
    a = np.linspace(-0.12, np.pi + 0.12, n + 1)
    pts = np.stack([np.zeros(n + 1), r + R * np.sin(a), z + R * np.cos(a)], 1)
    for k in range(n):
        p, q = pts[k], pts[k + 1]
        v = np.array([[x0, p[1], p[2]], [x0, q[1], q[2]], [x1, q[1], q[2]], [x1, p[1], p[2]]])
        nn = np.cross(v[1] - v[0], v[2] - v[0])
        f = (0, 1, 2, 3) if nn @ (np.array([0, r, z]) - v.mean(0)) > 0 else (3, 2, 1, 0)
        b.flat(v, [f], color=BLACK, mat=MATTE, ao=0.35)
    # Its inner wall
    c = np.array([x1, r, z])
    ring_ = np.stack([np.full(n + 1, x1), pts[:, 1], pts[:, 2]], 1)
    s = 1 if x0 > 0 else -1
    for k in range(n):
        v = np.array([c, ring_[k], ring_[k + 1]])
        nn = np.cross(v[1] - v[0], v[2] - v[0])
        b.flat(v, [(0, 1, 2) if nn[0] * s > 0 else (2, 1, 0)], color=BLACK, mat=MATTE, ao=0.3)
