"""Parts of the port: grain silos and steel bins, belt bridges on trestles, bucket towers, loading spouts, landings, cranes, stockpiles.

Every part takes the Works it belongs to. Positions are east and north in metres, heights are heights in the scene, headings
run clockwise from north in radians. River landings are floats, so they lie on the water of the scene (RIVER).
"""
import numpy as np
import shapely

from kit import (ALU, CLADDING, CONC, CONCRETE, CORRUGATED, DARK, GALV, GRATE, GLASS, MATTE, OLD_CONC, PAINT, POOL, RUST, SHEET, STEEL, YELLOW, bars, boxes,
                 capsules, level, offset, quads, shell, tubes)

RIVER = 3.35
SHEET_PILE = (120, 92, 74)


def way(heading):
    """Unit vectors along and to the right of a heading."""
    d = np.array([np.sin(heading), np.cos(heading)])
    return d, np.array([d[1], -d[0]])


def P(w, q):
    q = np.asarray(q, float)
    return w.p(q[..., 0], q[..., 1], q[..., 2])


# Belt bridges and towers ----------------------------------------------------------------------------
def truss(w, a, c, wide, tall, color=(136, 140, 140), deck=GRATE, b=None, step=2.6):
    """Walkway or open belt bridge: four chords with uprights and diagonals, and a floor. Ends are (east, north, height)."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a
    k = max(2, int(round(float(np.linalg.norm(d)) / step)))
    o = np.array([d[1], -d[0], 0]) / np.linalg.norm(d[:2]) * wide / 2
    s = a + d * np.linspace(0, 1, k + 1)[:, None]
    lift = np.array([0, 0, tall])
    b = b or w.b
    A, C, W = [], [], []
    for g in (o, -o):
        for z in (0 * lift, lift):
            A.append(s[:1] + g + z), C.append(s[-1:] + g + z), W.append(np.full(1, 0.16))
        A.append(s + g), C.append(s + g + lift), W.append(np.full(k + 1, 0.1))
        flip = (np.arange(k) % 2 == 0)[:, None]
        A.append(np.where(flip, s[:-1] + g, s[:-1] + g + lift)), C.append(np.where(flip, s[1:] + g + lift, s[1:] + g)), W.append(np.full(k, 0.1))
    bars(b, P(w, np.concatenate(A)), P(w, np.concatenate(C)), np.concatenate(W), color=color)
    if deck is not None:
        quads(b, [[P(w, s[0] - o), P(w, s[-1] - o), P(w, s[-1] + o), P(w, s[0] + o)]], color=deck, both=True)
    return s


def lattice(w, e, n, wide, deep, y0, y1, heading=0.0, step=4.5, leg=0.28, color=STEEL, b=None, taper=1.0, floors=True, both=False):
    """Open tower on four legs with crossed bracing; taper: width at the top against the foot."""
    d, o = way(heading)
    k = max(1, int(round((y1 - y0) / step)))
    y = np.linspace(y0, y1, k + 1)
    f = np.linspace(1, taper, k + 1)
    m = np.array([e, n])
    q = np.stack([np.concatenate([(m + (o * i * wide / 2 + d * j * deep / 2) * f[:, None]), y[:, None]], 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    b = b or w.b
    bars(b, P(w, q[:, 0]), P(w, q[:, -1]), leg, color=color)
    A, C = [], []
    for i in range(4):
        a, c = q[i], q[(i + 1) % 4]
        A.append(a[1:]), C.append(c[1:])
        flip = (np.arange(k) % 2 == 0)[:, None]
        A.append(np.where(flip, a[:-1], a[1:])), C.append(np.where(flip, c[1:], c[:-1]))
        if both:
            A.append(np.where(flip, a[1:], a[:-1])), C.append(np.where(flip, c[:-1], c[1:]))
    bars(b, P(w, np.concatenate(A)), P(w, np.concatenate(C)), leg * 0.6, color=color)
    if floors:
        for z in range(1, k + 1):
            quads(b, [P(w, q[:, z])], color=GRATE, both=True, ao=0.8)
        w.rails([tuple(q[i % 4, -1]) for i in range(5)])
    return q


def bridge(w, a, c, wide=2.6, tall=2.6, skin=None, bents=24.0, color=STEEL, feet=None, lamps=30.0, tint="led", first=0.5, b=None, pipes=0):
    """Belt bridge from a to c, open (a truss) or in a sheet metal skin, on trestles down to the ground or the river bed."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a
    L = float(np.linalg.norm(d[:2]))
    h = float(np.arctan2(d[0], d[1]))
    b = b or w.b
    o = np.array([d[1], -d[0]]) / L
    if skin is None:
        truss(w, a, c, wide, tall, color=color, b=b, step=3.4)
        lift = np.array([0, 0, 0.9])
        quads(b, [[P(w, a + lift - (*o * wide * 0.3, 0)), P(w, c + lift - (*o * wide * 0.3, 0)), P(w, c + lift + (*o * wide * 0.3, 0)), P(w, a + lift + (*o * wide * 0.3, 0))]], color=(58, 56, 54), both=True)
    else:
        # A gable tube of sheet metal, its joints as rings of a slightly other tone.
        k = max(1, int(L / 18))
        t = np.linspace(0, 1, k + 1)
        ring = [(-1, 0), (-1, 0.82), (0, 1.0), (1, 0.82), (1, 0)]
        q = np.stack([a + d * t[:, None] + np.stack([np.full(k + 1, x * wide / 2 * o[0]), np.full(k + 1, x * wide / 2 * o[1]), np.full(k + 1, z * tall)], 1) for x, z in ring], 1)
        Q = [[P(w, q[i, j]), P(w, q[i + 1, j]), P(w, q[i + 1, (j + 1) % 5]), P(w, q[i, (j + 1) % 5])] for i in range(k) for j in range(5)]
        tone = w.rng.uniform(0.92, 1.05, k)
        quads(b, Q, color=np.array([np.array(skin) * tone[i] * (0.7 if j == 4 else 1.0) for i in range(k) for j in range(5)]), mat=CORRUGATED)
        quads(b, [[P(w, q[0, 0]), P(w, q[0, 1]), P(w, q[0, 3]), P(w, q[0, 4])], [P(w, q[-1, 4]), P(w, q[-1, 3]), P(w, q[-1, 1]), P(w, q[-1, 0])]], color=skin, both=True)
        bars(w.m, P(w, a + d * t[:, None] - (0, 0, 0.12)), P(w, a + d * t[:, None] - (0, 0, 0.12)) + np.array([o[0], 0, -o[1]]) * 0.01, 0.1, color=color)
    k = max(1, int(round(L / bents)))
    A, C = [], []
    for i in range(k):
        q = a + d * (i + first) / k
        y0 = (feet if feet is not None else float(level(q[0], q[1]))) - 0.6
        H = q[2] - y0
        if H < 1.2:
            continue
        s = wide / 2 + H * 0.09
        u = np.array([d[0], d[1]]) / L * 1.2 * min(1.0, H / 14)
        lo = [np.array([q[0], q[1]]) + o * x * s + u * z for x in (-1, 1) for z in (-1, 1)]
        hi = [np.array([q[0], q[1]]) + o * x * wide / 2 for x in (-1, 1) for z in (-1, 1)]
        for l, t in zip(lo, hi):
            A.append((*l, y0)), C.append((*t, q[2]))
        n = max(1, int(H / 5.5))
        for z in range(n):
            f0, f1 = z / n, (z + 1) / n
            g = lambda i, f: (*(lo[i] * (1 - f) + hi[i] * f), y0 + H * f)
            for i0, i1 in ((0, 2), (1, 3)) if H > 12 else ((0, 2),):
                A.append(g(i0, f1)), C.append(g(i1, f1))
                A.append(g(i0, f0) if z % 2 else g(i1, f0)), C.append(g(i1, f1) if z % 2 else g(i0, f1))
    if A:
        bars(b, P(w, np.array(A)), P(w, np.array(C)), 0.2, color=color)
    if lamps:
        for t in np.arange(0.5, L / lamps) * lamps / L:
            q = a + d * t
            w.lamp(q[0] + o[0] * wide * 0.4, q[1] + o[1] * wide * 0.4, q[2] + (tall + 0.4 if skin is None else -0.5), tint, 260)
    w.block(shapely.LineString([a[:2], c[:2]]).buffer(wide / 2), min(a[2], c[2]) + tall, 0.35)
    if skin is not None or L > 60:
        bars(w.f, P(w, a + (0, 0, tall / 2)), P(w, c + (0, 0, tall / 2)), wide * 0.8, tall * 0.7, color=skin or color)


def spout(w, e, n, y, reach=9.0, color=(150, 152, 150), b=None):
    """Loading spout hanging into a barge: a cone, telescopic tubes and the skirt at their end that holds the dust back."""
    b = b or w.b
    at = w.p(e, n, 0)
    shell(b, at, [(0.35, y - reach * 0.55), (0.35, y), (0.9, y + 1.0)], 8, color=color, mat=PAINT)
    shell(b, at, [(0.95, y - reach), (0.95, y - reach + 0.9), (0.45, y - reach + 1.5), (0.45, y - reach * 0.55)], 8, color=(96, 92, 84), mat=PAINT)


# Grain ----------------------------------------------------------------------------------------------
def silos(w, e, n, heading, along, across, r, top, gallery=(6.0, 5.0), color=(186, 180, 166), gap=0.0, house=None, base=None, windows=True):
    """Slip-formed concrete silos in rows, their slab, the gallery over them and, if there is one, the tall headhouse.

    heading runs along the longer side; house: (place along in metres from the middle, length, width, height above ground, storeys).
    """
    d, o = way(heading)
    y0 = float(level(e, n)) if base is None else base
    m = np.array([e, n])
    s = 2 * r + gap
    for i in range(along):
        for j in range(across):
            q = m + d * (i - (along - 1) / 2) * s + o * (j - (across - 1) / 2) * s
            shell(w.b, w.p(*q, 0), [(r, y0 - 1), (r, y0 + 5), (r, y0 + top * 0.5), (r, y0 + top)], 18, color=color, mat=CONCRETE, stain=0.05, seed=i * 7 + j)
    if across > 1:  # the pockets between the cylinders are closed with short walls
        for j in range(across - 1):
            q = m + o * (j - (across - 2) / 2) * s
            boxes(w.b, w.p(*q, y0 + top / 2 - 0.2), (s * 0.7, top - 0.4, s * (along - 1) + 0.6), heading=heading, color=tuple(c * 0.9 for c in color), mat=CONCRETE)
    L, W = s * along, s * across
    ring = w.rect(e, n, L + 0.5, W + 0.5, heading)
    w.b.prism(shapely.Polygon(w.here(ring)), y0 + top, y0 + top + 0.7, color=tuple(c * 0.96 for c in color), mat=CONCRETE)
    w.block(shapely.Polygon(ring), y0 + top)
    boxes(w.f, w.p(e, n, y0 + top / 2 - 0.3), (W - 1.2, top - 0.6, L - 1.2), heading=heading, color=color)
    if gallery:
        gw, gh = gallery
        block(w, *m, L * 0.98, gw, y0 + top + 0.7, y0 + top + 0.7 + gh, heading, color=tuple(c * 0.98 for c in color), storeys=1 if windows else 0)
        for t in np.linspace(-0.45, 0.45, max(2, int(L / 24))):
            w.lamp(*(m + d * t * L + o * (gw / 2 + 0.3)), y0 + top + gh * 0.8, "led", 420)
    ring_ = [(*q, y0 + top + 0.7) for q in np.array(ring)[[0, 1, 2, 3, 0]]]
    w.rails(ring_, mid=False)
    if house:
        t, l, wd, hh, st = house
        block(w, *(m + d * t), l, wd, y0 - 0.5, y0 + hh, heading, color=color, storeys=st)
    return y0


def block(w, e, n, length, width, y0, y1, heading, color=(186, 180, 166), storeys=3, mat=CONCRETE, lit=0.12, roof=(120, 116, 108)):
    """Plain industrial block with rows of steel sash windows, a parapet and a lamp over the roof door."""
    ring = w.rect(e, n, length, width, heading)
    poly = shapely.Polygon(w.here(ring))
    w.b.prism(poly, y0, y1, color=color, mat=mat, top=False)
    w.b.prism(poly, y1 - 0.6, y1 - 0.45, color=roof, mat=MATTE)
    w.block(shapely.Polygon(ring), y1)
    boxes(w.f, w.p(e, n, (y0 + y1) / 2 - 0.3), (width - 0.7, y1 - y0 - 0.6, length - 0.7), heading=heading, color=color)
    if not storeys:
        return
    H = (y1 - y0) / storeys
    d, o = way(heading)
    m = np.array([e, n])
    M, S, K = [], [], []
    for face, run, out, off in ((1, length, o, width), (-1, length, -o, width), (2, width, d, length), (-2, width, -d, length)):
        t = d if abs(face) == 1 else o
        k = max(1, int(run / 4.6))
        for i in range(k):
            for z in range(storeys):
                q = m + out * (off / 2 + 0.01) + t * ((i - (k - 1) / 2) * run / k)
                M.append(w.p(*q, y0 + H * (z + 0.56)))
                S.append((run / k * 0.46, min(1.7, H * 0.4), 0.06) if abs(face) == 2 else (0.06, min(1.7, H * 0.4), run / k * 0.46))
                K.append(w.rng.random() < lit)
    K = np.array(K)
    M, S = np.array(M), np.array(S)
    for on, col in ((False, (34, 38, 40)), (True, (90, 82, 60))):
        if (K == on).any():
            boxes(w.m if len(M) > 80 else w.b, M[K == on], S[K == on], heading=heading, color=col, mat=GLASS if not on else PAINT)


def bins(w, rows, wall, rise=None, color=(176, 180, 180), base=None, ribs=True, cap=None):
    """Corrugated steel grain bins with their upright stiffeners; rows: (east, north, radius)."""
    for e, n, r in rows:
        w.tank(e, n, r, wall, "cone", rise if rise is not None else r * 0.52, color=color, top_color=cap or color, base=base, stair=False, girder=False, stain=0.02)
        y0 = float(level(e, n)) if base is None else base
        k = int(r * 5)
        a = np.arange(k) * 2 * np.pi / k
        c = np.stack([e + (r + 0.06) * np.cos(a), n + (r + 0.06) * np.sin(a)], 1)
        if ribs:
            tubes(w.m, w.p(*c.T, y0), w.p(*c.T, y0 + wall), 0.07, sides=3, color=tuple(v * 0.92 for v in color), mat=PAINT)
        ang = float(w.rng.uniform(0, 6))
        out = (np.cos(ang), np.sin(ang))
        w.ladder(e + (r + 0.15) * out[0], n + (r + 0.15) * out[1], out, y0, y0 + wall)


def leg(w, e, n, top, heading=0.0, wide=4.2, base=None, color=GALV, head=4.0, step=4.6):
    """Bucket elevator: two casings inside an open tower, the head with its drive and the spouts fanning out under it."""
    y0 = float(level(e, n)) if base is None else base
    d, o = way(heading)
    lattice(w, e, n, wide, wide, y0 - 0.3, y0 + top - head, heading, step=step, color=color)
    m = np.array([e, n])
    for s in (-0.7, 0.7):
        boxes(w.b, w.p(*(m + d * s), y0 + (top - 1) / 2), (0.75, top - 1, 0.55), heading=heading, color=(168, 172, 172))
    boxes(w.b, w.p(e, n, y0 + top - 1.2), (1.3, 2.4, 2.8), heading=heading, color=(158, 164, 166))
    w.lamp(e, n, y0 + top + 0.8, "led", 500)
    w.lamp(*(m + o * wide / 2), y0 + top - head + 2.2, "led", 420)
    w.block(shapely.Point(e, n).buffer(wide / 2), y0 + top - head, 0.4)
    boxes(w.f, w.p(e, n, y0 + top / 2), (wide * 0.6, top - 1, wide * 0.6), heading=heading, color=tuple(c * 0.8 for c in color))
    return y0 + top


def chutes(w, a, ends, r=0.32, color=(166, 168, 164)):
    """Spouts from one point to several."""
    A = np.repeat(np.asarray(a, float)[None], len(ends), 0)
    tubes(w.b, P(w, A), P(w, np.array(ends, float)), r, sides=6, color=color, mat=PAINT)


# River ----------------------------------------------------------------------------------------------
def cell(w, e, n, r, top, color=SHEET_PILE):
    """Mooring cell: a ring of steel sheet piles filled with stone; top in the scene."""
    shell(w.b, w.p(e, n, 0), [(r, -9), (r, 3.0), (r, 7.0), (r, top)], 16, color=color, mat=CORRUGATED, stain=0.12, seed=int(abs(e)))
    shell(w.b, w.p(e, n, 0), [(r, top), (r + 0.15, top), (r + 0.15, top + 0.45), (r - 0.2, top + 0.45), (0.02, top + 0.5)], 16, color=CONC, mat=CONCRETE, smooth=False)
    tubes(w.b, w.p(e, n, top + 0.4), w.p(e, n, top + 1.5), 0.3, sides=6, color=DARK, mat=PAINT)


def dolphins(w, E, N, top, r=0.45, batter=0.12, color=(74, 62, 54)):
    """Clusters of piles that lean together, with a cap: what tows are moored to where there is no cell."""
    A, C, R = [], [], []
    for e, n in zip(E, N):
        for i in range(4):
            a = i * np.pi / 2 + e
            u = np.array([np.cos(a), np.sin(a)])
            A.append((e + u[0] * (0.7 + batter * 12), n + u[1] * (0.7 + batter * 12), -8)), C.append((e + u[0] * 0.55, n + u[1] * 0.55, top))
            R.append(r * 0.6)
    tubes(w.b, P(w, np.array(A)), P(w, np.array(C)), np.array(R), sides=6, color=color, mat=PAINT)
    shell_ = np.array([w.p(e, n, top) for e, n in zip(E, N)])
    boxes(w.b, shell_, (1.6, 0.7, 1.6), color=(86, 80, 72))


def float_(w, a, c, wide, high=1.7, color=RUST, house=None, rails=True, rake=2.6, lamps=3, tint="led", deck=None):
    """Landing barge moored for good: a flat steel hull with raked ends, bollards, perhaps a deck house. Returns its frame."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    L = float(np.linalg.norm(c - a))
    d = (c - a) / L
    o = np.array([d[1], -d[0]])
    m = (a + c) / 2
    h = float(np.arctan2(d[0], d[1]))
    y = RIVER
    prof = [(-L / 2, high), (-L / 2, high * 0.35), (-L / 2 + rake, -1.1), (L / 2 - rake, -1.1), (L / 2, high * 0.35), (L / 2, high)]
    pt = lambda t, s, z: w.p(*(m + d * t + o * s), y + z)
    Q = [[pt(*p0[:1], -wide / 2, p0[1]), pt(*p1[:1], -wide / 2, p1[1]), pt(*p1[:1], wide / 2, p1[1]), pt(*p0[:1], wide / 2, p0[1])] for p0, p1 in zip(prof, prof[1:] + prof[:1])]
    quads(w.b, Q[:-1], color=color, both=True)
    quads(w.b, Q[-1:], color=deck or tuple(v * 0.82 for v in color), both=True)
    for s in (-1, 1):
        q = [pt(t, s * wide / 2, z) for t, z in prof]
        quads(w.b, [[q[0], q[1], q[4], q[5]], [q[1], q[2], q[3], q[4]]], color=color, both=True)
    t = np.arange(-L / 2 + 3, L / 2 - 2, 11.0)
    B = np.array([(*(m + d * x + o * s * (wide / 2 - 0.5)), y + high) for x in t for s in (-1, 1)])
    tubes(w.m, P(w, B), P(w, B + (0, 0, 0.55)), 0.22, sides=6, color=DARK, mat=PAINT)
    if house:
        t, l, wd, hh, col = house
        q = m + d * t
        boxes(w.b, w.p(*q, y + high + hh / 2), (wd, hh, l), heading=h, color=col)
        boxes(w.b, w.p(*q, y + high + hh + 0.06), (wd + 0.5, 0.12, l + 0.5), heading=h, color=tuple(v * 0.8 for v in col))
        k = max(1, int(l / 3))
        X = np.array([w.p(*(q + d * ((i - (k - 1) / 2) * l / k) + o * s * (wd / 2)), y + high + hh * 0.62) for i in range(k) for s in (-1, 1)])
        boxes(w.m, X, (0.08, hh * 0.3, l / k * 0.5), heading=h, color=(40, 44, 48), mat=GLASS)
        w.lamp(*(q + o * (wd / 2 + 0.2)), y + high + hh + 0.4, "ledWarm", 260)
    if rails:
        w.rails([(*(m + o * s * (wide / 2 - 0.15) + d * x), y + high) for s, x in ((-1, 1 - L / 2), (-1, L / 2 - 1), (1, L / 2 - 1), (1, 1 - L / 2), (-1, 1 - L / 2))], color=(180, 176, 160), mid=False)
    for x in np.linspace(-L / 2, L / 2, lamps + 2)[1:-1]:
        q = m + d * x + o * (wide / 2 - 0.6)
        tubes(w.b, w.p(*q, y + high), w.p(*q, y + high + 7.5), 0.09, sides=5, color=GALV, mat=PAINT, r1=0.06)
        w.lamp(*q, y + high + 7.6, tint, 700)
    return m, d, o, h, y + high


# Heaps ----------------------------------------------------------------------------------------------
def heap(w, e, n, rx, ry, h, heading=0.0, color=(120, 112, 100), seed=1, b=None, k=22, rings=5):
    """Stockpile: a cone or a ridge with an uneven foot, as a loader and the rain leave it."""
    g = np.random.default_rng(seed)
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    d, o = way(heading)
    wob = 1 + 0.1 * np.sin(a * 2 + g.uniform(0, 6)) + 0.07 * np.sin(a * 5 + g.uniform(0, 6)) + g.uniform(-0.05, 0.05, k)
    m = np.array([e, n])
    short = min(rx, ry)
    P_, C = [], []
    for i, t in enumerate(np.linspace(0, 1, rings + 1)[:-1]):
        # The crest is as long as the pile is longer than wide.
        ex = np.cos(a) * (short * (1 - t) + 0.0) * wob + np.sign(np.cos(a)) * np.maximum(rx - short, 0) * np.minimum(1, np.abs(np.cos(a)) * 1.6)
        ey = np.sin(a) * (short * (1 - t)) * wob + np.sign(np.sin(a)) * np.maximum(ry - short, 0) * np.minimum(1, np.abs(np.sin(a)) * 1.6)
        q = m + ex[:, None] * o + ey[:, None] * d
        z = h * (1 - (1 - t) ** 1.12) + g.uniform(-0.03, 0.03, k) * h * (t > 0)
        P_.append(w.p(*q.T, level(q[:, 0], q[:, 1]) - 0.15 + z))
        C.append(np.array(color) * (0.94 + 0.12 * g.random((k, 1))) * (0.96 + 0.06 * t))
    P_.append(w.p(*np.repeat(m[None], k, 0).T, level(e, n) + h)), C.append(np.repeat(np.array(color, float)[None] * 1.02, k, 0))
    V, K = np.concatenate(P_), np.concatenate(C)
    j, l = np.arange(k), (np.arange(k) + 1) % k
    T = np.concatenate([np.concatenate([np.stack([j, l, l + k], 1), np.stack([j, l + k, j + k], 1)]) + i * k for i in range(rings)])
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    T[f[:, 1] < 0] = T[f[:, 1] < 0][:, ::-1]
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    N = np.zeros_like(V)
    for i in range(3):
        np.add.at(N, T[:, i], f)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    (b or w.b).add(V, N, T, color=np.clip(K, 0, 255), mat=MATTE)
    w.block(shapely.Point(e, n).buffer(short * 0.5), float(level(e, n)) + h * 0.6, 0.5)


# Cranes ---------------------------------------------------------------------------------------------
def jib(w, a, c, wide=1.4, end=0.5, color=YELLOW, b=None, step=1.8):
    """Lattice boom from a to c, square in section and slimmer at both ends."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a
    L = float(np.linalg.norm(d))
    u = d / L
    s = np.cross(u, (0, 0, 1.0) if abs(u[2]) < 0.98 else (0, 1.0, 0))
    s /= np.linalg.norm(s)
    v = np.cross(s, u)
    k = max(4, int(L / step))
    t = np.linspace(0, 1, k + 1)
    f = np.minimum(1, np.minimum(t / 0.12, (1 - t) / 0.2) * (1 - end) + end) * wide / 2
    q = np.stack([a + d * t[:, None] + (s * i + v * j) * f[:, None] for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    b = b or w.b
    A, C, W = [], [], []
    for i in range(4):
        cut = [0, max(1, int(k * 0.12)), max(2, int(k * 0.8)), k]
        A.append(q[i, cut[:-1]]), C.append(q[i, cut[1:]]), W.append(np.full(3, 0.11))
        n = q[(i + 1) % 4]
        flip = (np.arange(k) % 2 == 0)[:, None]
        A.append(np.where(flip, q[i, :-1], n[:-1])), C.append(np.where(flip, n[1:], q[i, 1:])), W.append(np.full(k, 0.06))
    bars(b, P(w, np.concatenate(A)), P(w, np.concatenate(C)), np.concatenate(W), color=color)


def crane(w, e, n, y, heading, boom=30.0, angle=55.0, tower=0.0, color=YELLOW, crawler=False, size=1.0, hook=0.5):
    """Lattice boom crane, on a pedestal or on crawlers, parked with its boom at the given angle."""
    d, o = way(heading)
    m = np.array([e, n])
    if tower:
        shell(w.b, w.p(e, n, 0), [(1.5 * size, y), (1.5 * size, y + tower)], 14, color=(150, 152, 148), mat=PAINT)
        w.deck(e, n, y + tower - 1.0, 1.5 * size, 2.6 * size)
    if crawler:
        for s in (-1, 1):
            boxes(w.b, w.p(*(m + o * s * 2.1 * size), y + 0.6 * size), (0.9 * size, 1.2 * size, 6.2 * size), heading=heading, color=(46, 44, 42))
        tower = 1.4 * size
    Y = y + tower
    boxes(w.b, w.p(*(m - d * 1.4 * size), Y + 1.3 * size), (3.2 * size, 2.4 * size, 6.4 * size), heading=heading, color=color)
    boxes(w.b, w.p(*(m + d * 1.2 * size + o * 1.9 * size), Y + 1.4 * size), (1.1 * size, 2.0 * size, 1.7 * size), heading=heading, color=(60, 70, 76), mat=GLASS)
    r = np.radians(angle)
    foot = np.array([*(m + d * 1.8 * size), Y + 0.8 * size])
    tip = foot + np.array([*(d * np.cos(r)), np.sin(r)]) * boom
    jib(w, foot, tip, 1.4 * size, color=color)
    top = np.array([*(m - d * 2.6 * size), Y + 7.5 * size])
    A = [np.array([*(m - d * 0.4 * size + o * s * size), Y + 2.4 * size]) for s in (-1, 1)] + [np.array([*(m - d * 4.4 * size + o * s * size), Y + 2.4 * size]) for s in (-1, 1)]
    bars(w.b, P(w, np.array(A)), P(w, np.repeat(top[None], 4, 0)), 0.2 * size, color=color)
    end = np.array([tip[0], tip[1], tip[2] - boom * hook])
    tubes(w.m, P(w, np.array([top, top, tip])), P(w, np.array([tip, foot + (tip - foot) * 0.72, end])), 0.05, sides=3, color=(60, 58, 56), mat=PAINT)
    boxes(w.m, w.p(*end), (0.7, 1.2, 0.5), color=YELLOW)
    w.lamp(*foot[:2], foot[2] + 2.0, "led", 420)
    w.block(shapely.Point(e, n).buffer(3 * size), Y + 2.4 * size)
    bars(w.f, P(w, foot), P(w, tip), 0.8 * size, color=color)
    return tip


__all__ = ["RIVER", "SHEET_PILE", "way", "P", "truss", "lattice", "bridge", "spout", "silos", "block", "bins", "leg", "chutes", "cell", "dolphins", "float_", "heap", "jib", "crane",
           "ALU", "CLADDING", "POOL", "SHEET", "OLD_CONC", "capsules", "offset"]
