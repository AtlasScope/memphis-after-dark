"""Many simple solids at once: bars, pipes, plates, shells. A refinery is made of tens of thousands of them, and adding
them one by one through MeshBuilder would take minutes.

Points are arrays in the builder's own space (x east, y up, z south). Colours may be one for all or one per solid.
"""
import numpy as np

from mesh_format import CLADDING, METAL, PAINT


def _each(color, n, k):
    """One colour per solid, repeated for its k corners."""
    c = np.asarray(color, float)
    return np.broadcast_to(c, (n * k, 3)) if c.ndim == 1 else np.repeat(c, k, 0)


def _axes(A, C, up):
    d = C - A
    L = np.linalg.norm(d, axis=1, keepdims=True)
    d = d / np.maximum(L, 1e-9)
    ref = np.broadcast_to(np.asarray(up, float), d.shape).copy()
    ref[np.abs((d * ref).sum(1)) > 0.97] = (1.0, 0.0, 0.03)
    s = np.cross(d, ref)
    s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9)
    return d, s, np.cross(s, d), L[:, 0]


def bars(b, A, C, w=0.3, h=None, color=(120, 126, 130), mat=PAINT, up=(0, 1, 0), ao=1.0, caps=False):
    """Straight members of width w and depth h from A[i] to C[i]."""
    A, C = np.asarray(A, float).reshape(-1, 3), np.asarray(C, float).reshape(-1, 3)
    n = len(A)
    if not n:
        return b
    h = w if h is None else h
    d, s, u, L = _axes(A, C, up)
    hw, hh = np.broadcast_to(np.asarray(w, float), (n,))[:, None] / 2, np.broadcast_to(np.asarray(h, float), (n,))[:, None] / 2
    pos, nrm, uv = [], [], []
    for a, c, na, half in ((s, u, s, hh), (u, -s, u, hw), (-s, -u, -s, hh), (-u, s, -u, hw)):
        wide = hw if na is s or half is hh else hh
        o, t = a * wide, c * half
        pos += [A + o - t, C + o - t, C + o + t, A + o + t]
        nrm += [na] * 4
        z = np.zeros(n)
        uv += [np.stack([z, z], 1), np.stack([L, z], 1), np.stack([L, 2 * half[:, 0]], 1), np.stack([z, 2 * half[:, 0]], 1)]
    k = 16
    if caps:
        for end, q in ((A, -d), (C, d)):
            x = s if q is d else -s
            pos += [end - x * hw - u * hh, end + x * hw - u * hh, end + x * hw + u * hh, end - x * hw + u * hh]
            nrm += [q] * 4
            uv += [np.zeros((n, 2))] * 4
        k = 24
    P, N, T = (np.stack(v, 1).reshape(-1, v[0].shape[1]) for v in (pos, nrm, uv))
    one = np.concatenate([np.array([(0, 1, 2), (0, 2, 3)]) + 4 * f for f in range(k // 4)])
    tri = (one[None] + np.arange(n)[:, None, None] * k).reshape(-1, 3)
    # Which way the corners run depends on the frame; turn those that look inwards.
    e = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    wrong = (e * N[tri[:, 0]]).sum(1) < 0
    tri[wrong] = tri[wrong][:, ::-1]
    return b.add(P, N, tri, color=_each(color, n, k), mat=mat, uv=T, ao=ao)


def tubes(b, A, C, r=0.1, sides=6, color=(178, 180, 178), mat=METAL, ao=1.0, r1=None):
    """Straight round pipes without ends. r1: radius at C where it differs."""
    A, C = np.asarray(A, float).reshape(-1, 3), np.asarray(C, float).reshape(-1, 3)
    n = len(A)
    if not n:
        return b
    d, s, u, L = _axes(A, C, (0, 1, 0))
    r = np.broadcast_to(np.asarray(r, float), (n,))
    r1 = r if r1 is None else np.broadcast_to(np.asarray(r1, float), (n,))
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    o = np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * u[:, None]
    P = np.concatenate([A[:, None] + o * r[:, None, None], C[:, None] + o * r1[:, None, None]], 1).reshape(-1, 3)
    N = np.concatenate([o, o], 1).reshape(-1, 3)
    j, k = np.arange(sides), (np.arange(sides) + 1) % sides
    one = np.concatenate([np.stack([j, k, k + sides], 1), np.stack([j, k + sides, j + sides], 1)])
    tri = (one[None] + np.arange(n)[:, None, None] * 2 * sides).reshape(-1, 3)
    e = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    wrong = (e * N[tri[:, 0]]).sum(1) < 0
    tri[wrong] = tri[wrong][:, ::-1]
    uv = np.concatenate([np.stack([np.outer(r, a), np.zeros((n, sides))], 2), np.stack([np.outer(r, a), np.broadcast_to(L[:, None], (n, sides))], 2)], 1).reshape(-1, 2)
    return b.add(P, N, tri, color=_each(color, n, 2 * sides), mat=mat, uv=uv, ao=ao)


def quads(b, Q, color=(160, 164, 164), mat=PAINT, both=False, ao=1.0, light=0.0, prog=0):
    """Flat plates with corners Q[i] = 4 points, counter-clockwise from the side that is seen."""
    Q = np.asarray(Q, float).reshape(-1, 4, 3)
    n = len(Q)
    if not n:
        return b
    N = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
    m = np.linalg.norm(N, axis=1, keepdims=True)
    N = N / np.maximum(m, 1e-9)
    e, f = np.linalg.norm(Q[:, 1] - Q[:, 0], axis=1), np.linalg.norm(Q[:, 3] - Q[:, 0], axis=1)
    z = np.zeros(n)
    uv = np.stack([np.stack([z, z], 1), np.stack([e, z], 1), np.stack([e, f], 1), np.stack([z, f], 1)], 1).reshape(-1, 2)
    tri = (np.array([(0, 1, 2), (0, 2, 3)])[None] + np.arange(n)[:, None, None] * 4).reshape(-1, 3)
    b.add(Q.reshape(-1, 3), np.repeat(N, 4, 0), tri, color=_each(color, n, 4), mat=mat, uv=uv, ao=ao, light=light, prog=prog)
    if both:
        b.add(Q.reshape(-1, 3), -np.repeat(N, 4, 0), tri[:, ::-1], color=_each(color, n, 4), mat=mat, uv=uv, ao=ao, light=light, prog=prog)
    return b


def boxes(b, M, size, heading=0.0, color=(180, 180, 176), mat=PAINT, ao=1.0, floor=False, light=0.0, prog=0):
    """Boxes about the middles M with sizes (along x, up, along z), turned by a heading; without undersides unless `floor`."""
    M = np.asarray(M, float).reshape(-1, 3)
    n = len(M)
    if not n:
        return b
    S = np.broadcast_to(np.asarray(size, float), (n, 3)) / 2
    h = np.broadcast_to(np.asarray(heading, float), (n,))
    X, Z = np.stack([np.cos(h), 0 * h, np.sin(h)], 1) * S[:, :1], np.stack([-np.sin(h), 0 * h, np.cos(h)], 1) * S[:, 2:]
    Y = np.array([0, 1.0, 0]) * S[:, 1:2]
    q = [
        [M - X + Z - Y, M + X + Z - Y, M + X + Z + Y, M - X + Z + Y],
        [M + X - Z - Y, M - X - Z - Y, M - X - Z + Y, M + X - Z + Y],
        [M + X + Z - Y, M + X - Z - Y, M + X - Z + Y, M + X + Z + Y],
        [M - X - Z - Y, M - X + Z - Y, M - X + Z + Y, M - X - Z + Y],
        [M - X + Z + Y, M + X + Z + Y, M + X - Z + Y, M - X - Z + Y],
    ]
    if floor:
        q.append([M - X - Z - Y, M + X - Z - Y, M + X + Z - Y, M - X + Z - Y])
    c = np.asarray(color, float)
    for f in q:
        quads(b, np.stack(f, 1), color=c, mat=mat, ao=ao, light=light, prog=prog)
    return b


def shell(b, at, profile, sides=24, color=(178, 180, 178), mat=CLADDING, ao=1.0, stain=0.0, seed=1, arc=(0.0, 2 * np.pi), smooth=True):
    """Solid of revolution about the vertical through at = (x, y, z), profile [(radius, height)...] from bottom to top.

    stain: how much the tone changes round the shell, which is what makes painted steel look used. Corners are shared
    between rings of the same slope, so a shell with many rings for lamp light to fall on stays small.
    """
    pr = np.asarray(profile, float)
    a = np.linspace(arc[0], arc[1], sides + 1)
    rng = np.random.default_rng(seed)
    tone = 1 + stain * (np.interp(np.linspace(0, 1, sides + 1), np.linspace(0, 1, 13), np.r_[(q := rng.uniform(-1, 1, 12)), q[0]]) + 0.6 * np.r_[(q := rng.uniform(-1, 1, sides)), q[0]])
    at = np.asarray(at, float)
    seg = np.diff(pr, axis=0)
    m = np.hypot(seg[:, 0], seg[:, 1])
    keep = m > 1e-9
    nn = np.stack([seg[:, 1], -seg[:, 0]], 1) / np.maximum(m, 1e-9)[:, None]
    ca, sa = np.cos(a), np.sin(a)
    P, N, T, tri, count = [], [], [], [], 0
    k = 0
    while k < len(seg):
        if not keep[k]:
            k += 1
            continue
        e = k
        while e + 1 < len(seg) and keep[e + 1] and nn[e + 1] @ nn[e] > (0.8 if smooth else 0.9999):
            e += 1
        rows = range(k, e + 2)
        for i in rows:
            q = nn[max(i - 1, k)] + nn[min(i, e)]
            q /= np.linalg.norm(q)
            P.append(np.stack([pr[i, 0] * ca, np.full_like(ca, pr[i, 1]), pr[i, 0] * sa], 1))
            N.append(np.stack([q[0] * ca, np.full_like(ca, q[1]), q[0] * sa], 1))
            T.append(np.stack([a * max(pr[k:e + 2, 0].max(), 0.1), np.full_like(a, pr[i, 1] - pr[0, 1])], 1))
        j = np.arange(sides)
        w = sides + 1
        for i in range(e - k + 1):
            o = count + i * w
            tri += [np.stack([o + j, o + j + w, o + j + w + 1], 1), np.stack([o + j, o + j + w + 1, o + j + 1], 1)]
        count += (e - k + 2) * w
        k = e + 1
    if not count:
        return b
    P = np.concatenate(P) + at
    col = np.clip(np.asarray(color, float)[None] * np.tile(tone, count // (sides + 1))[:, None], 0, 255)
    return b.add(P, np.concatenate(N), np.concatenate(tri), color=col, mat=mat, uv=np.concatenate(T), ao=ao)


def pipe(b, pts, r, sides=7, color=(178, 180, 178), mat=METAL, bend=None, ao=1.0):
    """Round pipe along points with real elbows."""
    q = np.asarray(pts, float)
    out = [q[0]]
    for a, c, e in zip(q, q[1:], q[2:]):
        la, le = np.linalg.norm(a - c), np.linalg.norm(e - c)
        k = min(bend or r * 2.6, la * 0.48, le * 0.48)
        s, t = c + (a - c) / la * k, c + (e - c) / le * k
        out += [(1 - x) ** 2 * s + 2 * x * (1 - x) * c + x * x * t for x in ((0, 0.35, 0.7, 1) if r > 0.45 else (0, 0.5, 1))]
    out.append(q[-1])
    return b.tube(out, r, sides=sides, caps=False, color=color, mat=mat, ao=ao)


def offset(line, t):
    """A line of (east, north) points moved t metres to its left, with mitred corners."""
    p = np.asarray(line, float)
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    a, c = np.r_[n[:1], n], np.r_[n, n[-1:]]
    return p + (a + c) * t / np.maximum(1 + (a * c).sum(1, keepdims=True), 0.3)


def capsules(b, A, C, r, sides=8, bulge=0.36, color=(178, 180, 178), mat=PAINT, ao=1.0):
    """Round vessels lying or standing from A to C with domed ends, four rings each: the small change of a refinery."""
    A, C = np.asarray(A, float).reshape(-1, 3), np.asarray(C, float).reshape(-1, 3)
    n = len(A)
    if not n:
        return b
    d, s, u, L = _axes(A, C, (0, 1, 0))
    r = np.broadcast_to(np.asarray(r, float), (n,))[:, None]
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    o = np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * u[:, None]
    P, N = [], []
    for end, k, tip, lean in ((A, 0.06, -bulge, -4.0), (A, 1.0, 0.0, -0.25), (C, 1.0, 0.0, 0.25), (C, 0.06, bulge, 4.0)):
        P.append(end[:, None] + o * (r * k)[:, None] + (d * r * tip)[:, None])
        v = o + d[:, None] * lean
        N.append(v / np.linalg.norm(v, axis=2, keepdims=True))
    P, N = np.concatenate(P, 1).reshape(-1, 3), np.concatenate(N, 1).reshape(-1, 3)
    j, k = np.arange(sides), (np.arange(sides) + 1) % sides
    one = np.concatenate([np.concatenate([np.stack([j, k, k + sides], 1), np.stack([j, k + sides, j + sides], 1)]) + i * sides for i in range(3)])
    tri = (one[None] + np.arange(n)[:, None, None] * 4 * sides).reshape(-1, 3)
    e = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    wrong = (e * N[tri].mean(1)).sum(1) < 0
    tri[wrong] = tri[wrong][:, ::-1]
    return b.add(P, N, tri, color=_each(color, n, 4 * sides), mat=mat, ao=ao)
