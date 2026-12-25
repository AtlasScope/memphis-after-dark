"""The playground of river animals: plain originals in the spirit of the real ones, standing where those stand.

Places come from the aerial picture and the architects' plan, sizes from children and parents in photographs. The shapes are
new drawings: an otter that hugs a hollow trunk, a second one stretched out before it, a sturgeon, a striped salamander one can
crawl through, reeds, a rope walk between three slatted towers, shade sails and steps of sandstone.
"""
from .kit import *

TRUNK = [(112, 62, 46), (98, 56, 44), (126, 72, 50), (84, 60, 54)]
FUR, FUR_DARK = (184, 174, 158), (48, 46, 44)
YELLOW, SLATE = (190, 150, 44), (84, 84, 84)
TUBE = (182, 188, 192)


def spline(points, n):
    """Smooth line through a few control points; every row may carry more than three numbers."""
    p = np.asarray(points, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    m = len(p) - 3
    for t in np.linspace(0, m, n):
        k = min(int(t), m - 1)
        u = t - k
        a, b, c, d = p[k:k + 4]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def body(b, spine, sides=12, color=FUR, mat=MATTE, up_=(0, 1, 0), planks=None, squash=1.0, caps=True, skip=None):
    """A rounded body along a spine of rows (x, y, z, half width, half height).

    planks: function (along 0..1, plank number) -> colour; the body is then drawn in flat boards with dark gaps.
    skip: function (along, angle) -> True where the body is open.
    """
    s = np.asarray(spine, float)
    c, w, h = s[:, :3], np.maximum(s[:, 3], 0.01), np.maximum(s[:, 4], 0.01)
    t = np.gradient(c, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    side = np.cross(t, up_)
    bad = np.linalg.norm(side, axis=1) < 0.15
    side[bad] = side[~bad][0] if (~bad).any() else (1, 0, 0)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    top = np.cross(side, t)
    ang = np.linspace(0, 2 * np.pi, sides + 1)
    n = len(s)
    ring = np.array([[c[i] + side[i] * np.cos(a) * w[i] + top[i] * np.sin(a) * h[i] for a in ang] for i in range(n)])
    if planks is None:
        nrm = np.array([[side[i] * np.cos(a) / w[i] + top[i] * np.sin(a) / h[i] for a in ang] for i in range(n)])
        nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
        tri = []
        for i in range(n - 1):
            for j in range(sides):
                if skip and skip((i + 0.5) / (n - 1), (ang[j] + ang[j + 1]) / 2):
                    continue
                p, q = i * (sides + 1) + j, (i + 1) * (sides + 1) + j
                tri += [(p, q + 1, p + 1), (p, q, q + 1)]
        shade = lambda v: np.clip(0.62 + 0.35 * (v[:, 1] - c[:, 1].min()) / max(np.ptp(c[:, 1]) + h.max(), 0.1) + 0.25, 0.4, 1)
        b.add(ring.reshape(-1, 3), nrm.reshape(-1, 3), tri, color=color, mat=mat, ao=shade)
    else:
        for i in range(n - 1):
            for j in range(sides):
                if skip and skip((i + 0.5) / (n - 1), (ang[j] + ang[j + 1]) / 2):
                    continue
                g = 0.05
                m = lambda r, k: ring[r, j] * (1 - k) + ring[r, j + 1] * k
                L = np.linalg.norm(ring[i + 1, j] - ring[i, j])
                quad(b, [m(i, g), m(i + 1, g), m(i + 1, 1 - g), m(i, 1 - g)], uv=[(2.6 * j + i * 0.4, 0.022), (2.6 * j + i * 0.4 + min(L, 0.38), 0.022), (2.6 * j + i * 0.4 + min(L, 0.38), 0.118), (2.6 * j + i * 0.4, 0.118)], color=planks((i + 0.5) / (n - 1), j), mat=WOOD)
        inner = c[:, None, :] + (ring - c[:, None, :]) * 0.93
        for i in range(n - 1):
            for j in range(sides):
                if skip and skip((i + 0.5) / (n - 1), (ang[j] + ang[j + 1]) / 2):
                    continue
                quad(b, [inner[i, j], inner[i, j + 1], inner[i + 1, j + 1], inner[i + 1, j]], both=True, color=(58, 46, 36), mat=MATTE, ao=0.45)
    if caps:
        for i, sign in ((0, -1), (n - 1, 1)):
            r = ring[i][:-1]
            f = [(k, (k + 1) % sides, sides) for k in range(sides)]
            q = np.concatenate([r, [c[i] + t[i] * sign * min(w[i], h[i]) * 0.35]])
            for x in f:
                v = q[list(x)]
                m = np.cross(v[1] - v[0], v[2] - v[0])
                if np.dot(m, t[i] * sign) < 0:
                    v = v[::-1]
                    m = -m
                if np.linalg.norm(m) > 1e-9:
                    b.add(v, np.tile(m / np.linalg.norm(m), (3, 1)), [(0, 1, 2)], color=color if planks is None else planks(0.0 if sign < 0 else 1.0, 0), mat=mat)
    return ring


def ball(b, center, size, sides=12, rows=7, **kw):
    a = np.linspace(-np.pi / 2, np.pi / 2, rows)
    x, y, z = size
    ang = np.linspace(0, 2 * np.pi, sides + 1)
    pos = np.array([[np.cos(q) * np.cos(p) * x, np.sin(q) * y, np.cos(q) * np.sin(p) * z] for q in a for p in ang])
    nrm = pos / np.array([x * x, y * y, z * z])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    tri = []
    for i in range(rows - 1):
        for j in range(sides):
            p, q = i * (sides + 1) + j, (i + 1) * (sides + 1) + j
            tri += [(p, q, q + 1), (p, q + 1, p + 1)]
    b.add(pos + np.asarray(center, float), nrm, tri, **kw)


def slots(f, ring, rows, color=FUR_DARK):
    """Short dark slits in the coat, the light holes of a hollow animal."""
    n, m = len(ring), ring.shape[1] - 1
    for i, j, L in rows:
        a, c = ring[i % n, j % m], ring[min(i % n + 1, n - 1), j % m]
        d = c - a
        w = ring[i % n, (j + 1) % m] - a
        w = w / np.linalg.norm(w)
        out = np.cross(d, w)
        out /= np.linalg.norm(out)
        mid = (a + ring[i % n, (j + 1) % m]) / 2 * 0.5 + (c + ring[min(i % n + 1, n - 1), (j + 1) % m]) / 2 * 0.5 + out * 0.02
        d = d / np.linalg.norm(d) * L / 2
        q = [mid - d - w * 0.035, mid - d + w * 0.035, mid + d + w * 0.035, mid + d - w * 0.035]
        quad(f, q, both=True, color=color)


def trunk(b, f, h, r, flare, boards=18, crown=True, door=None, deck=None, seed=1):
    """Hollow slatted tower with a flared foot. door: (heading, y0, y1, width) of an opening; deck: height of its floor."""
    rng = np.random.default_rng(seed)
    ys = [-0.2, 0.35, 0.9, 1.7, 2.8, h]
    rs = [r + flare, r + flare * 0.72, r + flare * 0.38, r + flare * 0.12, r, r * 0.97]
    for k in range(boards):
        a0, a1 = 2 * np.pi * (k + 0.05) / boards, 2 * np.pi * (k + 0.95) / boards
        mid = (a0 + a1) / 2
        col = np.array(TRUNK[rng.integers(len(TRUNK))]) * rng.uniform(0.9, 1.12)
        hh = h + rng.uniform(-0.12, 0.10)
        for (y0, r0), (y1, r1) in zip(zip(ys, rs), zip(ys[1:], rs[1:])):
            y1 = min(y1, hh) if y1 < h else hh
            cuts = [(y0, y1)]
            if door:
                off = (np.degrees(mid) - door[0] + 180) % 360 - 180
                if abs(np.radians(off)) * r < door[3] / 2:
                    cuts = [c for c in ((y0, min(y1, door[1])), (max(y0, door[2]), y1)) if c[1] - c[0] > 0.02]
            for a, c in cuts:
                ra, rc = np.interp([a, c], ys, rs)
                p = lambda q, y, rr: (np.sin(q) * rr, y, -np.cos(q) * rr)
                v = [p(a0, a, ra), p(a0, c, rc), p(a1, c, rc), p(a1, a, ra)]
                w = (a1 - a0) * r
                m = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
                if np.dot(m, (np.sin(mid), 0, -np.cos(mid))) < 0:
                    v = v[::-1]
                quad(b, v, uv=[(2.6 * k + a * 0.35, 0.022), (2.6 * k + c * 0.35, 0.022), (2.6 * k + c * 0.35, 0.118), (2.6 * k + a * 0.35, 0.118)][:: 1 if m is not None else 1], color=col, mat=WOOD)
                t = 0.045
                inn = [np.array(x) * [(rr - t) / rr, 1, (rr - t) / rr] for x, rr in zip([p(a0, a, ra), p(a0, c, rc), p(a1, c, rc), p(a1, a, ra)], (ra, rc, rc, ra))]
                if np.dot(np.cross(inn[1] - inn[0], inn[2] - inn[0]), (np.sin(mid), 0, -np.cos(mid))) > 0:
                    inn = inn[::-1]
                quad(b, inn, color=col * 0.55, mat=MATTE, ao=0.6)
    for y in (1.75, h * 0.62, h - 0.35):
        rr = np.interp(y, ys, rs) - 0.09
        a = np.linspace(0, 2 * np.pi, 17)
        f.tube(np.stack([np.cos(a) * rr, np.full(17, y), np.sin(a) * rr], 1), 0.04, sides=5, caps=False, color=(40, 42, 46), mat=PAINT)
    if deck:
        b.lathe([(0.0, deck - 0.1), (r - 0.06, deck - 0.1), (r - 0.06, deck), (0.0, deck)], sides=12, color=(96, 70, 54), mat=MATTE)
    if crown:
        a = np.linspace(0, 2 * np.pi, 19)
        f.tube(np.stack([np.cos(a) * r * 1.0, np.full(19, h + 0.42), np.sin(a) * r * 1.0], 1), 0.035, sides=6, caps=False, color=(72, 52, 46), mat=PAINT)
        for q in a[:-1]:
            f.beam((np.cos(q) * r, h - 0.1, np.sin(q) * r), (np.cos(q) * r, h + 0.42, np.sin(q) * r), 0.03, 0.03, up=(1, 0, 0), color=(72, 52, 46), mat=PAINT)


def slide(b, f, a, way, drop, length):
    """Closed steel tube that starts at a, leaves along `way` and runs out just above the ground."""
    d = np.array([way[0], 0, way[1]], float)
    d /= np.linalg.norm(d)
    side = np.array([-d[2], 0, d[0]])
    a = np.asarray(a, float)
    pts = spline([a, a + d * 1.2 - [0, 0.15, 0], a + d * length * 0.45 + side * 0.9 - [0, drop * 0.42, 0], a + d * length * 0.80 + side * 0.6 - [0, drop * 0.93, 0], a + d * length + side * 0.1 - [0, drop, 0]], 22)
    b.tube(pts[:-2], 0.42, sides=14, caps=False, color=TUBE, mat=METAL)
    for p, q in zip(pts[2:-3:4], pts[3:-2:4]):
        t = (q - p) / np.linalg.norm(q - p)
        f.tube([p - t * 0.05, p + t * 0.05], 0.47, sides=14, color=(150, 156, 160), mat=METAL)
    # Open end: the lower half of the tube
    for i in range(len(pts) - 3, len(pts) - 1):
        for k in range(7):
            u0, u1 = np.pi + k * np.pi / 7, np.pi + (k + 1) * np.pi / 7
            o = lambda q, u: q + side * np.cos(u) * 0.42 + np.array([0, np.sin(u) * 0.42, 0])
            quad(b, [o(pts[i], u0), o(pts[i], u1), o(pts[i + 1], u1), o(pts[i + 1], u0)], both=True, color=TUBE, mat=METAL)
    for t in (9, 14):
        p = pts[t]
        for s in (-1, 1):
            b.tube([p + side * s * 0.45, [p[0] + side[0] * s * 0.75, -0.2, p[2] + side[2] * s * 0.75]], 0.05, sides=6, color=(64, 70, 74), mat=PAINT)


def fur(t, j):
    """The otters are built of pale boards, no two quite alike."""
    return tuple(np.array(FUR) * (0.90 + 0.14 * ((j * 5 + int(t * 17) * 3) % 7) / 6))


def face(b, f, ring, eye, ear, nose, way):
    """Eyes, ears, nose and whiskers on the last boards of a body with 16 sides; way: where the head points."""
    for j in (14, 10):
        ball(f, ring[eye][j], (0.055, 0.065, 0.055), sides=8, rows=5, color=(24, 22, 22))
        ball(b, ring[ear][j], (0.10, 0.11, 0.08), sides=8, rows=5, color=(142, 134, 122))
    ball(b, ring[nose][:-1].mean(0) + np.array(way) * 0.05, (0.17, 0.12, 0.13), sides=10, rows=6, color=(58, 60, 64))
    side = ring[nose][0] - ring[nose][8]
    side /= np.linalg.norm(side)
    for s, j in ((1, 0), (-1, 8)):
        for k in (-1, 0, 1):
            root = ring[nose][j]
            f.tube([root, root + side * s * 0.34 + np.array([0, 0.07 * k, 0]) - np.array(way) * 0.10], 0.007, sides=3, caps=False, color=(46, 44, 42))


def paw(b, at, way):
    """A broad flat foot with three toes."""
    w = np.array(way, float) / np.linalg.norm(way)
    s = np.cross((0, 1, 0), w)
    ball(b, at, (0.24, 0.11, 0.24), sides=10, rows=5, color=FUR)
    for k in (-1, 0, 1):
        ball(b, np.asarray(at) + w * 0.20 + s * 0.14 * k, (0.085, 0.07, 0.085), sides=7, rows=5, color=(150, 142, 130))


def slits(f, ring, first, last, seed):
    """The light holes of a hollow animal: dark slits in every second board, set off from row to row."""
    rng = np.random.default_rng(seed)
    n = ring.shape[1] - 1
    slots(f, ring, [(i, j, rng.uniform(0.26, 0.40)) for i in range(first, last) for j in range(n) if (i + j) % 2 == 0 and rng.random() < 0.72])


def otter(b, f):
    """Stands 4.5 metres tall and holds on to the trunk, which is on its -z side, its nose up against the wood."""
    s = spline([(0, -0.15, 0.55, 0.95, 0.85), (0, 0.7, 0.62, 1.08, 1.0), (0, 1.6, 0.55, 1.0, 0.92), (0, 2.5, 0.35, 0.78, 0.70), (0, 3.2, 0.18, 0.58, 0.54), (0, 3.75, 0.0, 0.55, 0.50), (0, 4.18, -0.28, 0.50, 0.44), (0, 4.42, -0.68, 0.32, 0.27), (0, 4.50, -0.98, 0.17, 0.14)], 19)
    ring = body(b, s, sides=16, up_=(0, 0, -1), planks=fur)
    slits(f, ring, 1, 12, 4)
    face(b, f, ring, 15, 13, 18, (0, 0.25, -1))
    for x in (-1, 1):
        body(b, spline([(x * 0.62, 2.55, 0.05, 0.25, 0.25), (x * 0.92, 2.35, -0.62, 0.22, 0.22), (x * 0.86, 2.62, -1.25, 0.18, 0.18), (x * 0.60, 2.85, -1.62, 0.16, 0.13)], 8), sides=10)
        ball(b, (x * 0.56, 2.90, -1.70), (0.20, 0.22, 0.12), sides=9, rows=5, color=FUR)
        body(b, spline([(x * 0.62, 0.40, 0.25, 0.42, 0.38), (x * 0.82, 0.26, -0.35, 0.34, 0.25), (x * 0.86, 0.13, -0.85, 0.24, 0.12)], 7), sides=10)
        paw(b, (x * 0.87, 0.10, -1.0), (x * 0.12, 0, -1))
    body(b, spline([(0, 0.40, 1.2, 0.48, 0.38), (0.35, 0.24, 2.2, 0.36, 0.24), (1.1, 0.17, 2.9, 0.25, 0.16), (2.0, 0.14, 3.1, 0.09, 0.07)], 10), sides=10)


def resting_otter(b, f):
    """Lies stretched out, head up towards -z, seven metres with its tail."""
    s = spline([(0.36, 1.34, -3.42, 0.15, 0.12), (0.35, 1.38, -3.12, 0.30, 0.25), (0.33, 1.38, -2.72, 0.46, 0.40), (0.28, 1.12, -2.25, 0.46, 0.43), (0.18, 0.86, -1.7, 0.54, 0.50), (0.0, 0.66, -0.9, 0.68, 0.60), (-0.15, 0.64, 0.2, 0.76, 0.63), (0.1, 0.56, 1.3, 0.63, 0.53), (0.6, 0.35, 2.3, 0.36, 0.30), (1.4, 0.24, 3.2, 0.24, 0.18), (2.4, 0.2, 3.7, 0.10, 0.09)], 26)
    # The body runs away from the nose, so the face is worked on the rings in reverse
    ring = body(b, s, sides=16, planks=fur)
    slits(f, ring, 9, 19, 9)
    turned = np.roll(ring[:, :-1], 0, axis=1)
    head = np.concatenate([turned, turned[:, :1]], axis=1)[::-1]
    head = np.stack([head[:, (16 - j) % 16] for j in range(17)], axis=1)
    face(b, f, head, 22, 20, 25, (0.05, 0.05, -1))
    for x in (-1, 1):
        body(b, spline([(x * 0.50, 0.62, -1.35, 0.26, 0.26), (x * 0.92, 0.32, -1.80, 0.20, 0.18), (x * 0.95, 0.13, -2.40, 0.18, 0.10)], 6), sides=10)
        paw(b, (x * 0.95, 0.09, -2.55), (0, 0, -1))
        body(b, spline([(x * 0.45, 0.50, 1.5, 0.28, 0.28), (x * 0.95, 0.26, 1.35, 0.22, 0.18), (x * 1.18, 0.12, 0.9, 0.17, 0.10)], 6), sides=10)
        paw(b, (x * 1.20, 0.09, 0.78), (x * 0.2, 0, -1))


def sturgeon(b, f):
    """Seven and a half metres of river fish on three short posts; its head points to -z."""
    pale, dark = (206, 208, 206), (112, 126, 138)
    s = spline([(0, 1.05, -3.7, 0.10, 0.08), (0, 1.10, -3.1, 0.34, 0.26), (0, 1.18, -2.2, 0.62, 0.55), (0.05, 1.24, -1.0, 0.76, 0.74), (0.18, 1.22, 0.4, 0.66, 0.68), (0.45, 1.14, 1.7, 0.42, 0.46), (0.85, 1.15, 2.8, 0.20, 0.26), (1.15, 1.25, 3.4, 0.10, 0.18)], 22)
    top = lambda t, j: dark if 2 <= j <= 5 else pale
    body(b, s, sides=16, planks=lambda t, j: tuple(np.array(dark if 2 <= j <= 5 else pale) * (0.92 + 0.14 * ((j * 7 + int(t * 21) * 3) % 5) / 4)))
    for k in range(4, 19, 2):  # bony plates along the back
        x, y, z, w, h = s[k]
        b.flat([(x - 0.09, y + h - 0.03, z - 0.16), (x + 0.09, y + h - 0.03, z - 0.16), (x, y + h + 0.20, z + 0.10), (x - 0.09, y + h - 0.03, z + 0.18), (x + 0.09, y + h - 0.03, z + 0.18)], [(0, 1, 2)[::-1], (0, 2, 3)[::-1], (1, 4, 2)[::-1], (3, 2, 4)[::-1]], color=(150, 160, 168))
    e = s[-1]
    for q in ([(0, 0.05, -0.2), (0.25, 1.15, 0.9), (0.32, 0.95, 1.15), (0.12, 0.0, 0.35)], [(0, 0.0, -0.1), (0.12, 0.0, 0.35), (0.2, -0.62, 0.75), (0.15, -0.66, 0.6)]):
        quad(b, [e[:3] + np.array(p) for p in q], both=True, color=dark)
    for x in (-1, 1):
        quad(b, [(x * 0.62, 1.0, -1.7), (x * 0.68, 1.02, -1.0), (x * 1.45, 0.66, -0.55), (x * 1.35, 0.62, -0.95)], both=True, color=(150, 160, 168))
        ball(f, (x * 0.36, 1.36, -2.85), (0.05, 0.07, 0.07), sides=8, rows=5, color=(26, 26, 28))
        f.tube([(x * 0.12, 0.98, -3.3), (x * 0.16, 0.62, -3.42)], 0.02, sides=5, color=pale)
    for z, x in ((-2.0, 0.0), (0.0, 0.1), (1.7, 0.45)):
        b.tube([(x, -0.2, z), (x, 0.9, z)], 0.11, sides=8, color=(48, 112, 122), mat=PAINT)


def salamander(b, f):
    """Curled round the reeds: six metres, hollow, striped yellow and slate, mouth open towards -z."""
    s = spline([(0, 1.25, -2.9, 0.95, 0.62), (0, 1.35, -2.1, 1.02, 0.72), (0.05, 1.15, -1.1, 0.74, 0.62), (0.1, 0.95, 0.0, 0.88, 0.72), (0.5, 0.80, 1.2, 0.84, 0.68), (1.5, 0.62, 2.2, 0.66, 0.54), (2.8, 0.46, 2.5, 0.46, 0.38), (4.0, 0.34, 2.0, 0.30, 0.25), (4.7, 0.26, 1.1, 0.16, 0.14)], 30)
    stripe = lambda t, j: tuple(np.array(SLATE if (int(t * 16.0 + (j % 16) * 0.12) % 3 == 0) else YELLOW) * (0.88 + 0.2 * ((j * 5 + int(t * 29) * 3) % 7) / 6))
    # The mouth is open in front, and children climb out between the ribs of its back
    body(b, s, sides=16, planks=stripe, caps=False, skip=lambda t, a: (t < 0.10 and 0.25 < (a % (2 * np.pi)) / np.pi < 0.75 and False) or (0.42 < t < 0.50 and 0.28 < (a % (2 * np.pi)) / np.pi < 0.72))
    lip = s[0]
    a = np.linspace(0, 2 * np.pi, 21)
    f.tube(np.stack([lip[0] + np.cos(a) * 0.98, lip[1] + np.sin(a) * 0.65, np.full(21, lip[2] - 0.03)], 1), 0.05, sides=6, caps=False, color=(92, 70, 52), mat=MATTE)
    for x in (-1, 1):
        ball(b, (x * 0.70, 2.02, -2.2), (0.20, 0.20, 0.20), sides=10, rows=6, color=(74, 74, 76), mat=PAINT)
    b.beam((0.0, 1.02, -2.7), (-0.5, 0.18, -5.0), 0.34, 0.16, caps=True, color=(196, 108, 58), mat=PAINT)
    for x, z, bend in ((-0.9, -1.0, -0.8), (1.0, -0.8, 0.8), (-0.8, 1.2, -0.9), (1.3, 1.0, 0.7)):
        body(b, spline([(x * 0.6, 0.75, z, 0.24, 0.22), (x + bend * 0.5, 0.45, z - 0.25, 0.20, 0.18), (x + bend * 0.8, 0.06, z - 0.7, 0.22, 0.10)], 6), sides=8, color=YELLOW)
    for x, z in ((0.0, -2.2), (0.1, -0.2)):
        b.tube([(x, -0.2, z), (x, 0.8, z)], 0.10, sides=8, color=(48, 130, 134), mat=PAINT)


REEDS = [((168, 178, 74), 3.4), ((214, 214, 196), 3.9), ((132, 158, 72), 2.8), ((168, 178, 74), 2.3), ((214, 214, 196), 3.0), ((132, 158, 72), 3.7)]


def reeds(b, site, places, seed):
    rng = np.random.default_rng(seed)
    for k, (e, n) in enumerate(places):
        col, h = REEDS[(k * 5 + seed) % len(REEDS)]
        h *= rng.uniform(0.85, 1.1)
        y = ground((e, n))
        lean = rng.uniform(-0.18, 0.18, 2)
        p = [site.p(e + lean[0] * t + 0.05 * np.sin(t * 7 + k), n + lean[1] * t + 0.05 * np.cos(t * 5 + k), y + h * t) for t in np.linspace(0, 1, 6)]
        b.tube(p[1:], [0.085, 0.082, 0.078, 0.072, 0.055], sides=7, color=col, mat=PAINT)
        b.tube([p[0], p[1]], [0.09, 0.086], sides=7, caps=False, color=(44, 122, 130), mat=PAINT)


def sail(b, f, site, corners, sag=0.16, color=(178, 92, 98)):
    """Cloth stretched between masts: corners are (east, north, height above the ground)."""
    y = ground(np.mean([c[:2] for c in corners], 0))
    P = [np.array(site.p(c[0], c[1], y + c[2])) for c in corners]
    P = P if len(P) == 4 else P + [P[-1]]
    n = 9
    mid = np.mean(P, 0)
    g = np.zeros((n, n, 3))
    for i in range(n):
        for j in range(n):
            u, v = i / (n - 1), j / (n - 1)
            q = (P[0] * (1 - u) + P[1] * u) * (1 - v) + (P[3] * (1 - u) + P[2] * u) * v
            edge = 4 * max(u * (1 - u) * (1 - 2 * v) ** 6, v * (1 - v) * (1 - 2 * u) ** 6)
            q = q + (mid - q) * sag * edge
            g[i, j] = q
    for i in range(n - 1):
        for j in range(n - 1):
            quad(b, [g[i, j], g[i + 1, j], g[i + 1, j + 1], g[i, j + 1]], both=True, color=color, mat=MATTE)
    for c, p in zip(corners, P):
        out = p - mid
        out[1] = 0
        out /= max(np.linalg.norm(out), 1e-6)
        foot = p + out * 0.9
        foot[1] = y - site.y - 0.3
        tip = p + out * 0.35 + np.array([0, 0.35, 0])
        b.tube([foot, tip], [0.11, 0.08], sides=8, color=(36, 38, 42), mat=PAINT)
        f.tube([p, tip - np.array([0, 0.2, 0])], 0.02, sides=4, caps=False, color=(150, 154, 156), mat=METAL)


def rope_walk(b, f, a, c, planks_=11, sag=0.45):
    """Hanging steps between two decks, with ropes up to a beam above."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = c - a
    L = np.linalg.norm(d)
    side = np.cross(d / L, (0, 1, 0))
    rope = (30, 30, 32)
    hi = np.array([0, 2.5, 0])
    b.beam(a + hi, c + hi, 0.16, 0.16, caps=True, color=(66, 60, 56), mat=PAINT)
    pts = [a + d * t - np.array([0, sag * 4 * t * (1 - t), 0]) for t in np.linspace(0, 1, planks_ + 2)]
    for k, p in enumerate(pts[1:-1]):
        t = d / L
        f.beam(p - side * 0.45, p + side * 0.45, 0.20, 0.055, up=(0, 1, 0), caps=True, color=(136, 84, 52), mat=WOOD)
        for s in (-1, 1):
            q = p + side * 0.42 * s
            f.beam(q, a + d * ((k + 1) / (planks_ + 1)) + hi + side * 0.06 * s, 0.022, 0.022, color=rope)
    for s in (-1, 1):
        for p, q in zip(pts, pts[1:]):
            f.beam(p + side * 0.42 * s, q + side * 0.42 * s, 0.03, 0.03, color=rope)


def bent_pole(h=7.0, reach=2.7, color=(34, 37, 40)):
    """Dark pole whose upper third leans out over the playground (towards -z) with three aimed lamps at its tip."""
    b = MeshBuilder("bent")
    k = [(0, -0.2, 0), (0, h * 0.72, 0), (0, h * 0.80, -reach * 0.12), (0, h, -reach)]
    b.tube(spline(k, 9), [0.10, 0.10, 0.095, 0.09, 0.085, 0.08, 0.075, 0.07, 0.065], sides=7, color=color, mat=PAINT)
    for i, z in enumerate((0.0, 0.45, 0.9)):
        p = np.array([0.16 * (-1) ** i, h - 0.10 - 0.22 * z, -reach + z * 0.8])
        q = p + np.array([0.10 * (-1) ** i, -0.30, -0.10])
        b.tube([p, q], [0.08, 0.10], sides=7, color=color, mat=PAINT)
        n = (q - p) / np.linalg.norm(q - p)
        b.tube([q, q + n * 0.012], 0.085, sides=7, color=(255, 232, 196), mat=LAMP, light=9.0, prog=WITH_LAMPS)
    return b


def climber(b, f):
    """Round net climber: a ring on posts with ropes to a mast."""
    a = np.linspace(0, 2 * np.pi, 25)
    ring = np.stack([np.cos(a) * 1.9, np.full(25, 1.9), np.sin(a) * 1.9], 1)
    b.tube(ring, 0.06, sides=6, caps=False, color=(54, 92, 130), mat=PAINT)
    b.tube([(0, -0.2, 0), (0, 3.9, 0)], [0.10, 0.08], sides=8, color=(54, 92, 130), mat=PAINT)
    for k in range(0, 24, 4):
        x, _, z = ring[k]
        b.tube([(x, -0.2, z), (x, 1.9, z)], 0.055, sides=6, color=(54, 92, 130), mat=PAINT)
    for k in range(0, 24, 2):
        f.beam((0, 3.8, 0), ring[k], 0.018, 0.018, color=(40, 40, 44))
        f.beam((0, 0.3, 0), ring[k], 0.018, 0.018, color=(40, 40, 44))
    for t in (0.35, 0.65):
        r2 = np.stack([np.cos(a) * 1.9 * t, np.full(25, 3.8 - 1.9 * t), np.sin(a) * 1.9 * t], 1)
        f.tube(r2, 0.010, sides=4, caps=False, color=(40, 40, 44))


def swings(b, f, count=3):
    """Swing frame of dark steel, three seats."""
    w = count * 1.9
    for s in (-1, 1):
        for z in (-1.3, 1.3):
            b.tube([(s * w / 2, 3.1, 0), (s * (w / 2 + 0.35), -0.2, z)], 0.06, sides=7, color=(44, 50, 58), mat=PAINT)
    b.tube([(-w / 2 - 0.1, 3.1, 0), (w / 2 + 0.1, 3.1, 0)], 0.065, sides=8, color=(44, 50, 58), mat=PAINT)
    for k in range(count):
        x = (k - (count - 1) / 2) * 1.8
        f.box((x, 0.55, 0), (0.5, 0.04, 0.2), color=(28, 28, 30))
        for s in (-0.24, 0.24):
            f.beam((x + s, 0.56, 0), (x + s, 3.08, 0), 0.016, 0.016, up=(0, 0, 1), color=(130, 134, 138), mat=METAL)


def boulders(b, site, e0, n0, e1, n1, rows, per, seed, rise=0.0, size=(1.5, 0.45, 0.62)):
    """Sandstone blocks laid in rows between two corners. rise: how much higher every further row to the right stands."""
    rng = np.random.default_rng(seed)
    d = np.array([e1 - e0, n1 - n0], float)
    L = np.linalg.norm(d)
    t = d / L
    s = np.array([t[1], -t[0]])
    head = float(np.degrees(np.arctan2(t[0], t[1])))
    for r in range(rows):
        for k in range(per):
            if rng.random() < 0.12:
                continue
            p = np.array([e0, n0]) + t * L * (k + 0.5 + rng.uniform(-0.1, 0.1)) / per + s * (r * size[2] * 1.15 + rng.uniform(-0.05, 0.05))
            top = size[1] * rng.uniform(0.85, 1.1) + rise * r
            q = site.on(*p, top / 2 - 0.12)
            block(b, q, (size[0] * rng.uniform(0.8, 1.15), top + 0.12, size[2] * rng.uniform(0.9, 1.25)), head - 90 + rng.uniform(-3, 3), seed=seed * 100 + r * 20 + k)


def handrail(f, site, line, h=0.8, post=2.6, color=(150, 156, 158)):
    """Low galvanised rail along the planting beds."""
    for e, n, _ in along(line, post):
        a = site.on(e, n, -0.1)
        f.beam(a, (a[0], a[1] + h + 0.1, a[2]), 0.045, 0.045, up=(1, 0, 0), color=color, mat=METAL)
    g = shapely.LineString(line)
    n = max(2, int(g.length / 1.6))
    c = shapely.get_coordinates(shapely.line_interpolate_point(g, np.linspace(0, g.length, n)))
    y = ground(c)
    f.tube([site.p(*p, v + h) for p, v in zip(c, y)], 0.024, sides=5, color=color, mat=METAL)


def wood_fence(f, site, line, h=1.05, post=2.2, wires=4):
    """Round timber posts with thin steel cables, along the lawns and the main walk."""
    p = along(line, post)
    last = None
    for k, (e, n, _) in enumerate(p):
        a = np.array(site.on(e, n, 0.0))
        f.tube([a - [0, 0.2, 0], a + [0, h, 0]], [0.075, 0.068], sides=6, color=(112, 90, 68), mat=MATTE)
        if last is not None:
            for w in range(wires):
                y = 0.18 + (h - 0.32) * w / (wires - 1)
                f.beam(last + [0, y, 0], a + [0, y, 0], 0.012, 0.012, color=(120, 124, 126), mat=METAL)
        last = a


def stand(b, part, site, e, n, turn, lift=0.03, scale=1.0):
    place(b, part, e, n, ground((e, n)) + lift, turn, site, scale)


def build(site):
    b, f = MeshBuilder("play"), MeshBuilder("play-fine")

    def animal(make, e, n, turn, scale=1.0):
        p, q = MeshBuilder("a"), MeshBuilder("af")
        make(p, q)
        stand(b, p, site, e, n, turn, scale=scale)
        stand(f, q, site, e, n, turn, scale=scale)

    # Trunk with the long slide, and the otters
    tower = lambda p, q: (trunk(p, q, 6.9, 0.98, 0.55, door=(95, 4.5, 6.3, 1.1), deck=4.4, seed=4), slide(p, q, (0.9, 5.05, 0.0), (1.0, -0.12), 4.7, 11.6))
    animal(tower, -224.5, -888.3, 0)
    animal(otter, -226.75, -888.55, 86)
    animal(resting_otter, -222.6, -882.6, 78)
    animal(sturgeon, -246.4, -914.6, 292)
    animal(salamander, -257.6, -949.8, 20)
    # Three towers joined by hanging steps
    spots = [(-255.0, -955.0, 7.4), (-261.4, -957.9, 8.3), (-257.1, -963.6, 6.7)]
    for k, (e, n, h) in enumerate(spots):
        p, q = MeshBuilder("t"), MeshBuilder("tf")
        o = spots[(k + 1) % 3]
        trunk(p, q, h, 1.05, 0.7, boards=20, deck=3.1, door=(np.degrees(np.arctan2(o[0] - e, o[1] - n)) % 360, 3.1, 5.1, 1.15), seed=31 + k)
        stand(b, p, site, e, n, 0)
        stand(f, q, site, e, n, 0)
    for k in range(2):
        (e0, n0, _), (e1, n1, _) = spots[k], spots[k + 1]
        d = np.array([e1 - e0, n1 - n0])
        d /= np.linalg.norm(d)
        y = ground((e0, n0)) + 3.1
        rope_walk(b, f, site.p(e0 + d[0] * 1.05, n0 + d[1] * 1.05, y), site.p(e1 - d[0] * 1.05, n1 - d[1] * 1.05, y), planks_=8)
    reeds(b, site, [(-254.2, -946.2), (-255.0, -945.2), (-253.4, -947.6), (-259.8, -944.6), (-261.6, -947.2), (-262.0, -950.6), (-254.4, -951.8), (-256.2, -943.8)], 3)
    reeds(b, site, [(-234.6, -921.6), (-235.6, -923.0), (-233.9, -923.8), (-234.4, -925.8), (-236.4, -926.4), (-233.2, -927.6), (-235.4, -928.4), (-237.2, -921.0)], 5)
    reeds(b, site, [(-216.4, -889.6), (-217.8, -891.0), (-219.6, -879.8), (-227.6, -880.4), (-229.0, -882.0), (-220.8, -878.6), (-229.4, -884.2)], 8)
    p, q = MeshBuilder("c"), MeshBuilder("cf")
    climber(p, q)
    stand(b, p, site, -235.4, -902.6, 0)
    stand(f, q, site, -235.4, -902.6, 0)
    p, q = MeshBuilder("s"), MeshBuilder("sf")
    swings(p, q)
    stand(b, p, site, -270.6, -991.6, 25)
    stand(f, q, site, -270.6, -991.6, 25)
    # Shade over the smallest children's yard
    sail(b, f, site, [(-226.0, -896.2, 4.6), (-217.4, -894.0, 6.4), (-219.8, -903.4, 3.9)])
    sail(b, f, site, [(-218.6, -893.6, 5.2), (-209.4, -897.0, 6.0), (-215.4, -905.8, 4.0)])
    sail(b, f, site, [(-226.6, -902.0, 5.4), (-218.0, -904.6, 4.2), (-223.6, -911.6, 6.2)])
    # Climbing steps of sandstone in the slopes towards the street
    boulders(b, site, -247.0, -951.0, -241.0, -941.0, 5, 7, 61, rise=0.36)
    boulders(b, site, -211.0, -905.0, -206.5, -898.0, 4, 5, 62, rise=0.36)
    boulders(b, site, -290.5, -962.0, -281.5, -961.0, 2, 6, 63, rise=0.3)
    for e, n, s in ((-288.0, -969.5, 1.5), (-284.2, -972.6, 1.2), (-280.6, -968.8, 1.7), (-291.0, -973.6, 1.1), (-277.8, -973.2, 1.3), (-286.0, -975.6, 0.9)):
        boulder(b, site.on(e, n, s * 0.32), (s * 1.5, s, s * 1.15), int(-e * 10), color=SANDSTONE)
    # Poles that lean over the yards from the side of the street, and rails along the blue track
    for e, n, t in ((-196.6, -893.8, 262), (-203.0, -913.0, 275), (-217.6, -921.6, 280), (-231.0, -939.0, 288), (-243.0, -959.0, 290), (-256.0, -975.8, 300), (-268.4, -1003.8, 310), (-186.5, -873.0, 230)):
        stand(b, bent_pole(), site, e, n, t)
    for line in ([(-206.6, -870.6), (-203.2, -876.8), (-206.8, -884.2), (-209.0, -889.2)], [(-190.0, -870.5), (-188.8, -880.0), (-193.6, -890.2), (-201.4, -899.0)], [(-236.0, -897.6), (-243.0, -902.4), (-251.0, -905.0), (-256.0, -911.0), (-257.6, -921.0), (-255.4, -931.4)], [(-268.6, -944.4), (-272.2, -953.0), (-276.6, -961.0)]):
        handrail(f, site, line)
    # Long pale benches where the parents sit
    for e0, n0, e1, n1 in ((-264.6, -937.9, -253.0, -936.4), (-276.4, -967.6, -275.8, -971.6), (-279.4, -991.2, -279.0, -994.6)):
        bench(b, site, e0, n0, e1, n1)
    return b, f


def bench(b, site, e0, n0, e1, n1, h=0.46, w=0.52, color=(190, 184, 172), lift=0.0):
    """Precast bench with a shadow gap at its foot."""
    d = np.array([e1 - e0, n1 - n0], float)
    L = float(np.linalg.norm(d))
    head = np.radians(np.degrees(np.arctan2(d[0], d[1])))
    m = ((e0 + e1) / 2, (n0 + n1) / 2)
    x, y, z = site.on(*m, lift)
    b.box((x, y + h * 0.60, z), (w, h * 0.80, L), yaw=head, color=color, mat=CONCRETE)
    b.box((x, y + h * 0.10, z), (w * 0.72, h * 0.30, L - 0.3), yaw=head, color=(70, 68, 64), ao=0.5, skip=("+y", "-y"))
