"""Carved and cast figures, and the lace of cast iron round a grave or a pool.

At the distance of a walk not a face but folds, sleeves, hair and hands tell a garden statue from a chess pawn. Sizes are
shares of the height of a figure; none of them is a portrait, their poses follow photographs.
"""
from .kit import *  # noqa: F403

IRONWORK = dict(color=(28, 30, 30), mat=PAINT)


def stand(p, y, heading, h):
    """Places points given in shares of the height h: forward, to the right, up. heading: degrees counter-clockwise from east."""
    a = np.radians(heading)
    axes = np.array([[np.cos(a), 0, -np.sin(a)], [np.sin(a), 0, np.cos(a)], UP])
    o = np.array(up(p, y), float)
    return lambda q: o + h * (np.asarray(q, float) @ axes)


def loft(b, at, rows, sides=20, seed=1, **look):
    """A draped body through oval rings. rows: (up, half width, half depth, forward, depth of the folds) from below."""
    R = np.asarray(rows, float)[:, :, None]
    t = np.linspace(-np.pi, np.pi, sides + 1)[:-1]  # the seam runs down the back
    fold = 1 + R[:, 4] * np.where(np.arange(sides) % 2, -1, 1) * np.random.default_rng(seed).uniform(0.3, 1.0, sides)
    P = at(np.stack([R[:, 3] + R[:, 2] * np.cos(t) * fold, R[:, 1] * np.sin(t) * fold, np.broadcast_to(R[:, 0], fold.shape)], -1))
    N = np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0))
    N *= np.sign(np.sum(N * (P - P.mean(1, keepdims=True))))
    close = lambda g: np.concatenate([g, g[:, :1]], 1)
    return skin(b, close(P), close(N), **look)


def blob(b, at, c, size, sides=10, rings=6, rough=0.0, seed=1, **look):
    """An egg about c with the half axes size: a head, a hand, and with rough its curls."""
    t, k = np.meshgrid(np.linspace(-np.pi, np.pi, sides + 1), np.linspace(-np.pi / 2, np.pi / 2, rings + 1))
    n = np.stack([np.cos(k) * np.cos(t), np.cos(k) * np.sin(t), np.sin(k)], -1)
    g = np.random.default_rng(seed).uniform(-rough, rough, t.shape)
    g[:, -1], g[0], g[-1] = g[:, 0], g[0, 0], g[-1, 0]
    P = at(np.asarray(c) + n * np.asarray(size) * (1 + g[..., None]))
    N = None if rough else at(n / np.asarray(size)) - at(np.zeros(3))
    if N is None:  # curls catch the light only with the slopes of the bumps
        q = P[:, :-1]
        N = np.cross(np.roll(q, -1, 1) - np.roll(q, 1, 1), np.gradient(q, axis=0))
        N *= np.sign(np.sum(N * (q - q.mean((0, 1)))))
        N[0], N[-1] = -UP, UP
        N = np.concatenate([N, N[:, :1]], 1)
    return skin(b, P, N, **look)


ROBE = ((0.0, 0.150, 0.135, 0.0, 0.11), (0.03, 0.140, 0.125, 0.0, 0.12), (0.20, 0.118, 0.108, 0.0, 0.10), (0.40, 0.102, 0.090, 0.004, 0.07), (0.54, 0.092, 0.078, 0.006, 0.045),
        (0.612, 0.076, 0.064, 0.004, 0.015), (0.632, 0.082, 0.070, 0.004, 0.01), (0.70, 0.090, 0.074, 0.006, 0.03), (0.77, 0.094, 0.066, 0.002, 0.03), (0.812, 0.086, 0.050, 0.0, 0.01),
        (0.838, 0.050, 0.036, 0.0, 0.0), (0.858, 0.030, 0.030, 0.002, 0.0), (0.885, 0.029, 0.031, 0.004, 0.0))
# Elbow, wrist and hand of the right arm, and the size of the hand.
POSES = {"down": ((-0.005, 0.128, 0.62), (0.055, 0.092, 0.515), (0.082, 0.078, 0.495), (0.026, 0.014, 0.018)),
         "pray": ((0.035, 0.118, 0.64), (0.085, 0.026, 0.735), (0.097, 0.009, 0.775), (0.012, 0.011, 0.036)),
         "wide": ((0.02, 0.19, 0.775), (0.06, 0.295, 0.800), (0.072, 0.338, 0.815), (0.018, 0.036, 0.011))}


def robed(b, p, y, h=1.7, heading=0.0, arms="down", face=None, **look):
    """A standing figure in a long robe with wide sleeves. arms: hanging, raised in prayer or spread wide under a cloak. face: colour of
    face and hands where it is painted; the hair then looks like a hood."""
    at = stand(p, y, heading, h)
    bare = look if face is None else look | dict(color=face)
    loft(b, at, ROBE, seed=int(h * 100), **look)
    blob(b, at, (0.008, 0, 0.928), (0.050, 0.043, 0.064), **bare)
    blob(b, at, (-0.010, 0, 0.941), (0.052, 0.050, 0.058), rough=0.05, **look)
    blob(b, at, (-0.024, 0, 0.868), (0.032, 0.050, 0.055), 8, 5, 0.08, **look)
    elbow, wrist, hand, size = POSES[arms]
    for s in (-1, 1):
        side = np.array([1, s, 1])
        b.tube(at(np.array([(0.0, 0.086, 0.79), elbow, wrist]) * side), np.array([0.033, 0.034, 0.046]) * h, sides=8, **look)
        blob(b, at, np.array(hand) * side, size, 6, 4, **bare)
        if arms == "wide":  # the cloak falls from the arm to the calf in deep folds
            top = np.array([(-0.035, 0.080, 0.800), (-0.018, 0.145, 0.765), (0.008, 0.205, 0.755), (0.045, 0.275, 0.770)])
            hem = np.array([(-0.045, 0.100, 0.07), (-0.030, 0.135, 0.16), (-0.004, 0.180, 0.34), (0.032, 0.235, 0.62)])
            k = np.linspace(0, 1, 5)[:, None, None]
            g = top * (1 - k) + hem * k
            g[..., 0] += np.array([-0.014, 0.014, -0.014, 0.014]) * k[..., 0]
            for turn in (False, True):
                skin(b, at(g * side), turn=turn, **look)
    return b


def kneeling(b, p, y, h=0.9, heading=0.0, **look):
    """An angel on its knees, hands joined, its tall wings folded behind it."""
    at = stand(p, y, heading, h)
    loft(b, at, ((0.0, 0.20, 0.31, -0.07, 0.06), (0.10, 0.19, 0.28, -0.07, 0.08), (0.22, 0.15, 0.175, -0.02, 0.08), (0.42, 0.115, 0.105, 0.01, 0.04), (0.52, 0.10, 0.085, 0.015, 0.01), (0.62, 0.115, 0.09, 0.02, 0.02),
                 (0.72, 0.105, 0.07, 0.015, 0.0), (0.765, 0.05, 0.045, 0.015, 0.0), (0.81, 0.04, 0.04, 0.02, 0.0)), seed=5, **look)
    blob(b, at, (0.030, 0, 0.885), (0.078, 0.066, 0.092), **look)
    blob(b, at, (0.0, 0, 0.902), (0.082, 0.078, 0.088), rough=0.07, **look)
    blob(b, at, (-0.030, 0, 0.80), (0.042, 0.072, 0.075), 8, 5, 0.1, **look)
    for s in (-1, 1):
        side = np.array([1, s, 1])
        b.tube(at(np.array([(0.01, 0.10, 0.70), (0.06, 0.14, 0.50), (0.13, 0.035, 0.60)]) * side), np.array([0.045, 0.045, 0.05]) * h, sides=7, **look)
        blob(b, at, (0.148, s * 0.013, 0.67), (0.018, 0.015, 0.058), 6, 4, **look)
        # Wing: a thin leaf upright behind the shoulder, broadest where it bends.
        t = np.linspace(-np.pi, np.pi, 9)
        rows = np.array([(-0.14, 0.10, 0.012), (-0.19, 0.28, 0.045), (-0.205, 0.50, 0.075), (-0.19, 0.72, 0.085), (-0.165, 0.90, 0.06), (-0.15, 1.02, 0.012)])
        g = np.stack([rows[:, :1] + rows[:, 2:] * np.cos(t), np.full((6, 9), 0.0) + s * (0.045 - 0.45 * (rows[:, :1] + 0.14)) + 0.014 * np.sin(t), np.broadcast_to(rows[:, 1:2], (6, 9))], -1)
        skin(b, at(g), at(np.broadcast_to(np.stack([0.15 * np.cos(t), np.sin(t), 0 * t], -1), g.shape)) - at(np.zeros(3)), **look)
    return b


def putto(b, p, y, h=0.9, heading=0.0, **look):
    """A curly child on a rock, hands on its belly."""
    at = stand(p, y, heading, h)
    loft(b, at, ((0.0, 0.18, 0.18, 0.0, 0.10), (0.05, 0.175, 0.165, 0.0, 0.14), (0.13, 0.13, 0.115, 0.0, 0.10), (0.15, 0.098, 0.078, 0.0, 0.03), (0.25, 0.105, 0.088, 0.0, 0.02), (0.35, 0.128, 0.105, -0.006, 0.0),
                 (0.45, 0.118, 0.108, 0.012, 0.0), (0.55, 0.108, 0.095, 0.008, 0.0), (0.62, 0.118, 0.084, 0.0, 0.0), (0.665, 0.070, 0.060, 0.0, 0.0), (0.71, 0.050, 0.050, 0.0, 0.0)), 14, 7, **look)
    blob(b, at, (0.012, 0, 0.805), (0.095, 0.086, 0.105), **look)
    blob(b, at, (-0.012, 0, 0.838), (0.110, 0.108, 0.105), 12, 7, 0.09, **look)
    for s in (-1, 1):
        b.tube(at([(0.0, s * 0.112, 0.605), (0.0, s * 0.168, 0.47), (0.095, s * 0.06, 0.41)]), np.array([0.036, 0.033, 0.026]) * h, sides=7, **look)
    return b


def strap(b, line, w=0.013):
    """A flat iron bar along a line in the plane of a fence, seen from both sides."""
    l, r = offset(line, w / 2), offset(line, -w / 2)
    k = np.stack([l[:-1], l[1:], r[1:], r[:-1]], 1)
    k = np.concatenate([k, np.zeros((*k.shape[:2], 1))], 2)
    return quads(b, np.concatenate([k, k[:, ::-1]]), **IRONWORK)


def lyre(b):
    """Four scrolls about a stem, 0.52 m high: every other panel of the fence."""
    for line in ([(0, 0.07), (0, 0.59)], [(-0.052, 0.225), (0.052, 0.225)], [(-0.052, 0.435), (0.052, 0.435)], [(0, 0.27), (0.03, 0.33), (0, 0.39), (-0.03, 0.33), (0, 0.27)]):
        strap(b, line)
    for s in (-1, 1):
        for h in (0.145, 0.515):
            strap(b, [(s * x, z) for x, z in arc((0.035, h), 0.031, 180, -100, 5)])


def knot(b):
    """A ring with four loops, the panel between two lyres."""
    for line in ([(0, 0.07), (0, 0.23)], [(0, 0.43), (0, 0.59)], arc((0, 0.33), 0.044, 0, 360, 8), *(arc((0.066 * x, 0.33 + 0.076 * z), 0.024, 0, 360, 5) for x, z in ((1, 0), (-1, 0), (0, 1), (0, -1)))):
        strap(b, line)


class Lace:
    """A low fence whose panels of cast iron alternate with plain bars, and square stands of the same work."""

    def __init__(self):
        self.stamps = Stamp(lyre), Stamp(knot)

    def fence(self, b, close, line, y, h=0.64):
        """b takes rails and bars, close the ornaments. The sides of the line should be about 0.66 m long."""
        line = [np.asarray(q, float) for q in line]
        rail(b, line, y, h, 0.165, 0.014, 5, 0.028, (0.1, 0.96), **IRONWORK)
        at, right = [], []
        for p, q in zip(line, line[1:]):
            L = np.hypot(*(q - p))
            m = max(1, int(round(L / 0.165)))
            for k in range(1, m, 2):
                at.append(up(p + (q - p) * k / m, y))
                right.append(np.array([(q - p)[0], 0, -(q - p)[1]]) / L)
        at, right = np.array(at), np.array(right)
        for i, s in enumerate(self.stamps):
            s.put(close, at[i::2], right[i::2], np.cross(right[i::2], UP), h / 0.64)

    def stand(self, b, close, p, y, turn, w=0.34, h=0.86):
        """A square stand for a bowl of plants."""
        a = np.radians(turn)
        t, n = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        ring = [np.asarray(p) + (t * i + n * k) * w / 2 for i, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for q in ring:
            b.beam(up(q, y - 0.05), up(q, y + h), 0.028, 0.028, up=(1, 0, 0), **IRONWORK)
        for q, r in zip(ring, ring[1:] + ring[:1]):
            for z in (0.08, h - 0.02):
                b.beam(up(q, y + z), up(r, y + z), 0.024, 0.024, **IRONWORK)
            v = np.array([(r - q)[0], 0, -(r - q)[1]]) / w
            self.stamps[0].put(close, [up((q + r) / 2, y - 0.02)], v, np.cross(v, UP), 1.42)
        prism(b, [np.asarray(p) + (q - np.asarray(p)) * 1.12 for q in ring], y + h, y + h + 0.03, **IRONWORK)


def spray(b, p, y, h, seed=1, streaks=8):
    """A jet of water: thin streaks that rise together, turn over and fall as single drops."""
    r = np.random.default_rng(seed)
    look = dict(color=(226, 233, 238), mat=MATTE)
    for k in range(streaks):
        a, top, out = 2 * np.pi * (k + r.random()) / streaks, h * r.uniform(0.78, 1.0), h * r.uniform(0.10, 0.24)
        way = np.array([np.cos(a), np.sin(a)])
        at = lambda t: up(np.asarray(p) + way * out * t, y + top * (1 - (1 - np.minimum(t, 2.0)) ** 2))  # t: 0 at the nozzle, 1 at the top, 2 back at the water
        b.tube([at(0.0), at(0.45), at(0.9)], [0.006, 0.0055, 0.0045], sides=3, caps=False, **look)
        for t in np.linspace(1.0, 1.93, 6) + r.uniform(-0.05, 0.05, 6):
            b.tube([at(t), at(t + 0.055)], [0.0065, 0.004], sides=3, caps=False, **look)
    return b


def bouquet(b, p, y, color, r=0.13, seed=1):
    """Flowers that visitors leave: a dome of blossoms over some green."""
    g = np.random.default_rng(seed)
    n = g.normal(size=(16, 3)) * (1, 0.6, 1) + (0, 0.9, 0)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    side = np.cross(n, g.normal(size=(16, 3)))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    other = np.cross(n, side)
    c = np.array(up(p, y + 0.04)) + n * (r, 1.15 * r, r)
    s = g.uniform(0.022, 0.034, (16, 1)) * r / 0.13
    tone = np.clip(np.asarray(color) * g.uniform(0.8, 1.15, (16, 1)), 0, 255)
    tone[::5] = (58, 76, 40)
    for q, m, t in zip(np.stack([c - side * s - other * s, c + side * s - other * s, c + side * s + other * s, c - side * s + other * s], 1), n, tone):
        facing(b, q, m, color=t, mat=MATTE)
    return turned(b, p, [(0.35 * r, y), (0.8 * r, y + 0.55 * r), (0.6 * r, y + 1.0 * r), (0.0, y + 1.15 * r)], 6, color=(52, 68, 38), mat=PLANTING)
