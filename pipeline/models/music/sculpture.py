"""Carved and cast figures, plants in pots and borders, and the lace of cast iron round a grave or a pool.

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


def boy(b, p, y, h=0.9, heading=0.0, **look):
    """A sturdy curly child on a round plinth, one hand on its hip, a bird held to its chest."""
    at = stand(p, y, heading, h)
    turned(b, p, [(0.17 * h, y), (0.175 * h, y + 0.025 * h), (0.155 * h, y + 0.05 * h), (0.0, y + 0.05 * h)], 14, **look)
    loft(b, at, ((0.40, 0.075, 0.070, -0.010, 0), (0.45, 0.118, 0.100, -0.008, 0), (0.53, 0.116, 0.106, 0.010, 0), (0.62, 0.102, 0.094, 0.012, 0), (0.70, 0.108, 0.078, 0.0, 0), (0.745, 0.094, 0.060, -0.004, 0),
                 (0.772, 0.050, 0.045, 0.0, 0), (0.81, 0.042, 0.042, 0.004, 0)), 16, **look)
    blob(b, at, (0.014, 0, 0.885), (0.082, 0.074, 0.092), 12, 8, **look)
    blob(b, at, (0.094, 0, 0.872), (0.014, 0.012, 0.016), 6, 4, **look)
    blob(b, at, (-0.014, 0, 0.908), (0.094, 0.090, 0.090), 14, 8, 0.08, **look)
    for s in (-1, 1):
        b.tube(at([(0.0, s * 0.058, 0.47), (0.014 + 0.012 * s, s * 0.080, 0.27), (-0.008, s * 0.076, 0.085)]), np.array([0.066, 0.048, 0.031]) * h, sides=8, **look)
        blob(b, at, (0.030, s * 0.084, 0.068), (0.052, 0.028, 0.024), 7, 4, **look)
    for line in ([(0.0, -0.108, 0.725), (-0.025, -0.205, 0.605), (0.062, -0.122, 0.505)], [(0.0, 0.108, 0.725), (0.012, 0.188, 0.605), (0.098, 0.058, 0.640)]):
        b.tube(at(line), np.array([0.037, 0.033, 0.024]) * h, sides=8, **look)
        blob(b, at, line[-1], (0.026, 0.026, 0.024), 6, 4, **look)
    return blob(b, at, (0.122, 0.012, 0.668), (0.030, 0.046, 0.030), 7, 5, **look)


def lion(b, p, y, heading, h=1.0, shield=0, **look):
    """A seated lion of painted stone with a mane of curls; shield: 1, its left paw rests on one that stands before it, -1 its right."""
    look = look or dict(color=(224, 222, 215), mat=PAINT)
    place, r = stand(p, y, heading, h), np.random.default_rng(7)
    hand = -1 if shield < 0 else 1
    at = lambda q: place(np.asarray(q, float) * (1, 1.2 * hand, 1))  # as broad as in the photographs
    tube = lambda line, radii, sides=8: b.tube(at(line), np.array(radii) * h, sides=sides, **look)
    lump = lambda c, size, sides=9, rings=6, **k: blob(b, at, c, size, sides, rings, **(look | k))

    def paw(x, s, z=0.028):
        for k in (-1.5, -0.5, 0.5, 1.5):
            lump((x - 0.006 * abs(k), s + 0.021 * k, z), (0.036, 0.0135, 0.028), 6, 4)
    tube([(-0.15, 0, 0.10), (-0.12, 0, 0.26), (-0.055, 0, 0.42), (0.005, 0, 0.56), (0.02, 0, 0.68)], (0.13, 0.155, 0.150, 0.135, 0.11), 14)
    for s in (-1, 1):
        lump((-0.115, s * 0.112, 0.17), (0.150, 0.078, 0.165), 14, 9)
        tube([(-0.07, s * 0.150, 0.045), (0.05, s * 0.156, 0.038), (0.10, s * 0.156, 0.030)], (0.048, 0.044, 0.036))
        paw(0.125, s * 0.156)
        if shield and s < 0:
            tube([(0.0, -0.105, 0.53), (0.0, -0.170, 0.405), (0.10, -0.158, 0.445), (0.185, -0.118, 0.560)], (0.085, 0.066, 0.050, 0.040), 10)
            paw(0.215, -0.105, 0.590)
        else:
            tube([(0.02, s * 0.088, 0.52), (0.080, s * 0.092, 0.33), (0.078, s * 0.088, 0.16), (0.085, s * 0.088, 0.04)], (0.088, 0.062, 0.046, 0.046), 10)
            paw(0.120, s * 0.088)
    # Head: skull, muzzle, chin, brows and ears; the mane is one mass with locks that hang down it and turn out at their ends.
    for c, size in (((0.100, 0, 0.822), (0.088, 0.084, 0.100)), ((0.188, 0, 0.806), (0.076, 0.050, 0.042)), ((0.252, 0, 0.828), (0.018, 0.026, 0.015)), ((0.176, 0, 0.752), (0.064, 0.036, 0.020)), ((0.150, 0, 0.862), (0.060, 0.024, 0.030))):
        lump(c, size, 12, 8)
    for s in (-1, 1):
        lump((0.206, s * 0.028, 0.788), (0.044, 0.028, 0.030))
        lump((0.146, s * 0.043, 0.876), (0.040, 0.028, 0.015))
        lump((0.170, s * 0.040, 0.850), (0.010, 0.011, 0.008), 6, 4, color=np.array(look["color"]) * 0.45)
        lump((0.036, s * 0.118, 0.936), (0.022, 0.030, 0.036))
    c, size = np.array([-0.005, 0, 0.712]), np.array([0.150, 0.158, 0.240])
    lump(c, size, 16, 11)
    for e in np.radians(np.linspace(80, -62, 11)):
        n = max(3, int(round(17 * np.cos(e))))
        for a in (np.arange(n) + r.uniform(0.2, 0.8)) * 2 * np.pi / n:
            o = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
            if o[0] > 0.56 and 0.08 < o[2] < 0.80:
                continue  # here the face looks out
            down = np.array([np.sin(e) * np.cos(a), np.sin(e) * np.sin(a), -np.cos(e)]) if o[2] < 0.96 else np.array([-1.0, 0, 0])
            side, q = np.cross(o, down) * r.choice((-1, 1)), c + o * size
            tube([q - down * 0.03 - o * 0.006, q + o * 0.013 + side * 0.012, q + down * 0.045 + o * 0.016 - side * 0.006, q + down * 0.085 + o * 0.010 + side * 0.014], (0.013, 0.027, 0.023, 0.005), 4)
    for a in np.linspace(0, 2 * np.pi, 17)[:-1]:  # hair round the face: it stands up a little and falls
        o, k = np.array([0, np.cos(a), np.sin(a)]), 0.6 + 0.4 * np.sin(a)
        q = np.array([0.098, 0, 0.822]) + o * (0.075, 0.074, 0.092)
        tube([q, q + o * 0.026 + (0.014, 0, 0), q + o * 0.046 * k - (0.004, 0, 0.034), q + o * 0.050 * k - (0.020, 0, 0.078)], (0.012, 0.024, 0.022, 0.006), 4)
    tube([(-0.24, 0, 0.05), (-0.27, 0.12, 0.035), (-0.16, 0.236, 0.032), (0.0, 0.238, 0.036)], (0.028, 0.022, 0.020, 0.020), 6)
    lump((0.035, 0.238, 0.040), (0.052, 0.030, 0.032), rough=0.1)
    if shield:
        a = np.radians(heading + 24 * hand)
        d, side = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        q = at((0.232, -0.105, 0.0))
        m = np.array([q[0], -q[2]])
        f = Face(b, b, m - side * 0.15 * h, m + side * 0.15 * h, y)
        plate = shapely.Polygon(np.array([(0, 0), (0.10, 0.13), (0.145, 0.27), (0.152, 0.40), (0.150, 0.53), (-0.150, 0.53), (-0.152, 0.40), (-0.145, 0.27), (-0.10, 0.13)]) * h + (0.15 * h, 0))
        f.sheet(plate, 0.018 * h, -0.022 * h, **look)
        f.sheet(plate.buffer(-0.030 * h).difference(plate.buffer(-0.040 * h)), 0.024 * h, 0.018 * h, **look)
        b.tube([up(m + side * k * h, y + 0.548 * h) for k in (-0.155, -0.05, 0.05, 0.155)], np.array([0.030, 0.026, 0.026, 0.030]) * h, sides=10, **look)
    return b


def bend(line, n=3):
    """A line through the given points without corners (Catmull and Rom), n pieces between two of them."""
    q = np.asarray(line, float)
    q = np.concatenate([[2 * q[0] - q[1]], q, [2 * q[-1] - q[-2]]])
    t = np.arange(n)[:, None] / n
    out = [0.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t**2 + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t**3) for i in range(1, len(q) - 2)]
    return np.concatenate([*out, q[-2:-1]])


def tulip(b, p, y, h=0.66, sides=20, **look):
    """White urn in the shape of a tulip on a domed foot."""
    look = look or dict(color=(224, 222, 215), mat=PAINT)
    line = ((0.235, 0.0), (0.225, 0.05), (0.15, 0.13), (0.07, 0.19), (0.06, 0.25), (0.10, 0.32), (0.165, 0.45), (0.195, 0.62), (0.225, 0.78), (0.285, 0.92), (0.345, 0.985), (0.33, 1.0), (0.24, 0.92))
    return turned(b, p, [(r * h, y + z * h) for r, z in line], sides, **look)


def settee(b, p, y, heading, w=1.25, **look):
    """Garden seat of white cast iron with a pierced back of fern leaves, from both sides."""
    look = look or dict(color=(224, 222, 215), mat=PAINT)
    a = np.radians(heading)
    d, t = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    at, half = stand(p, y, heading, 1.0), w / 2
    leaf = lambda x, z, turn, long, wide, k=2: shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(x, z).buffer(1, quad_segs=k), long, wide), turn, origin=(x, z))
    fan = lambda x, z, r, long, wide, n, a0=8, a1=172: [leaf(x + r * np.cos(np.radians(k)), z + r * np.sin(np.radians(k)), k, long, wide) for k in np.linspace(a0, a1, n)]
    s = np.linspace(0, w, 25)
    crown = 0.88 + 0.03 * np.cos(4 * np.pi * s / w) + 0.05 * np.exp(-((s - half) / 0.12) ** 2)
    back = shapely.Polygon([(0.04, 0.43), (w - 0.04, 0.43), *zip(s[::-1], crown[::-1])])
    holes = shapely.union_all([g for x in (0.24 * w, 0.76 * w) for g in fan(x, 0.47, 0.15, 0.062, 0.018, 9) + fan(x, 0.47, 0.30, 0.055, 0.020, 13, 10, 170)] + fan(half, 0.50, 0.14, 0.06, 0.020, 5, 45, 135) + [leaf(half, 0.82, 90, 0.06, 0.024)])
    lace = back.difference(holes.intersection(back.buffer(-0.022)))
    for flip in (False, True):
        q = [np.asarray(p) - d * 0.23 + t * k for k in (-half, half)]
        f = Face(b, b, *(q[::-1] if flip else q), y)
        f.sheet(shapely.affinity.scale(lace, -1, 1, origin=(half, 0)) if flip else lace, 0.006, None if flip else -0.006, **look)
    seat = shapely.box(-0.20, -half, 0.22, half)
    slots = shapely.union_all([leaf(x, k, 90 * (i % 2), 0.046, 0.018, 1) for i, x in enumerate(np.arange(-0.15, 0.2, 0.066)) for k in np.arange(-half + 0.08, half - 0.05, 0.1)])
    lay = lambda q, z=0.0: at(np.column_stack([q, np.full(len(q), 0.43 + z)]))
    for g, turn in ((seat.difference(slots), False), (seat, True)):
        flatten(b, g, lambda q: lay(np.asarray(q), -0.012 if turn else 0.0), -UP if turn else UP, turn=not turn, **look)
    # Apron, arms and bent legs.
    front = shapely.Polygon([(0, 0.44), (0, 0.27), *((x, 0.27 + 0.11 * np.sin(np.pi * x / w)) for x in np.linspace(0, w, 11)[1:-1]), (w, 0.27), (w, 0.44)]).difference(shapely.union_all([leaf(x, 0.405, 90, 0.020, 0.012, 1) for x in np.arange(0.06, w, 0.05)]))
    Face(b, b, *(np.asarray(p) + d * 0.22 + t * k for k in (-half, half)), y).sheet(front, 0.006, -0.006, **look)
    for k in (-half, half):
        for line, r in (([(-0.22, k, 0.66), (-0.05, k, 0.70), (0.14, k, 0.665), (0.205, k, 0.59), (0.17, k, 0.52), (0.11, k, 0.54), (0.115, k, 0.59)], 0.016), ([(0.16, k, 0.53), (0.21, k, 0.47), (0.19, k, 0.43)], 0.015), ([(-0.20, k, 0.45), (-0.08, k, 0.60), (0.06, k, 0.62), (0.10, k, 0.54), (0.02, k, 0.49), (-0.04, k, 0.54)], 0.011),
                        ([(0.21, k, 0.43), (0.235, k, 0.24), (0.215, k, 0.12), (0.265, k, 0.0)], 0.019), ([(-0.21, k, 0.43), (-0.225, k, 0.24), (-0.25, k, 0.12), (-0.30, k, 0.0)], 0.019)):
            b.tube(at(bend(line)), r, sides=5, **look)
    return b


def conifer(b, p, y, h=0.5, r=0.15, seed=1, color=(44, 64, 38)):
    """A young spruce, for urns in winter."""
    g = np.random.default_rng(seed)
    turned(b, p, [(r * 0.8, y), (r * 0.62, y + 0.35 * h), (0.0, y + 0.95 * h)], 9, color=np.array(color) * 0.6, mat=PLANTING, mark=LEAFY)
    n = 120
    z = 1 - np.sqrt(g.random(n))
    a = np.arange(n) * 2.39996
    d, side = np.stack([np.cos(a), 0 * a, -np.sin(a)], 1), np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    k = (r * (1 - 0.94 * z))[:, None]
    root = np.array(up(p, y)) + UP * (z * h)[:, None] + d * k * 0.6
    tip = root + d * k * g.uniform(0.4, 0.75, (n, 1)) + UP * g.uniform(0.0, 0.05, (n, 1)) * h / 0.5
    s = side * g.uniform(0.013, 0.022, (n, 1)) * h / 0.5
    return facing(b, np.stack([root - s, root + s, tip + s * 0.4, tip - s * 0.4], 1), d + UP * 0.6, color=np.array(color) * g.choice((0.8, 1.0, 1.2, 1.45), (n, 1)), mat=PLANTING, mark=LEAFY)


def lilyturf(b, shape, y, seed=1, dense=15, h=0.34, color=(46, 66, 36)):
    """Tufts of narrow leaves that arch over: the dark green border of walks here, summer and winter. y: a height or a function of plan points."""
    g = np.random.default_rng(seed)
    x0, y0, x1, y1 = shape.bounds
    q = np.column_stack([g.uniform(x0, x1, (n := int(dense * (x1 - x0) * (y1 - y0)))), g.uniform(y0, y1, n)])
    q = np.repeat(q[shapely.contains_xy(shape, q[:, 0], q[:, 1])], 6, axis=0)
    n = len(q)
    o = np.stack([q[:, 0], np.asarray(y(q), float) if callable(y) else np.full(n, float(y)), -q[:, 1]], 1)
    a, l = g.uniform(0, 2 * np.pi, n), h * g.uniform(0.75, 1.2, (n, 1))
    d, side = np.stack([np.cos(a), 0 * a, -np.sin(a)], 1), np.stack([np.sin(a), 0 * a, np.cos(a)], 1) * g.uniform(0.008, 0.013, (n, 1))
    mid, tip = o + d * l * 0.42 + UP * l * 0.82, o + d * l * 1.0 + UP * l * g.uniform(0.35, 0.7, (n, 1))
    # Each leaf is two triangles, widest where it bends; it shades like the clump it belongs to.
    P = np.stack([o, mid - side, mid + side, tip], 1).reshape(-1, 3)
    N = np.repeat((UP + d * 0.35)[:, None], 4, 1).reshape(-1, 3)
    tri = (np.arange(n)[:, None, None] * 4 + np.array([(0, 2, 1), (1, 2, 3)])[None]).reshape(-1, 3)
    q = P[tri]
    back = np.sum(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * N[tri[:, 0]], 1) < 0
    tri[back] = tri[back][:, ::-1]
    tone = np.repeat(np.array(color) * g.choice((0.75, 0.9, 1.05, 1.25, 1.5), (n, 1)), 4, 0)
    return b.add(P, N / np.linalg.norm(N, axis=1, keepdims=True), tri, color=tone, mat=PLANTING, uv=np.zeros((len(P), 2)) + LEAFY)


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


def spray(b, p, y, h, seed=1, streaks=20):
    """A jet of water: threads that rise together, break, turn over and fall as single drops."""
    r = np.random.default_rng(seed)
    look = dict(color=(222, 230, 236), mat=MATTE)
    for k in range(streaks):
        a, top, out = 2 * np.pi * (k + r.random()) / streaks, h * r.uniform(0.74, 1.0), h * r.uniform(0.08, 0.24)
        way = np.array([np.cos(a), np.sin(a)])
        at = lambda t: up(np.asarray(p) + way * out * t, y + top * (1 - (1 - min(t, 2.0)) ** 2))  # t: 0 at the nozzle, 1 at the top, 2 back at the water
        t = r.uniform(0, 0.03)
        while t < 1.93:
            long = 0.15 - 0.085 * t if t < 1.1 else 0.024
            b.tube([at(t), at(t + long)], [0.0034, 0.0014], sides=3, caps=False, **look)
            t += long + r.uniform(0.3, 1.0) * (0.01 + 0.09 * t)
    return b


def bouquet(b, p, y, color, r=0.13, seed=1, n=12):
    """Flowers that visitors leave: small cups of petals over their leaves."""
    g = np.random.default_rng(seed)
    c = np.array(up(p, y + 0.02))
    turned(b, p, [(0.4 * r, y), (0.8 * r, y + 0.5 * r), (0.55 * r, y + 0.95 * r), (0.0, y + 1.05 * r)], 7, color=(40, 54, 30), mat=PLANTING)

    def spread(n, low):
        v = g.normal(size=(n, 3)) * (1, 0.7, 1) + (0, low, 0)
        v /= np.linalg.norm(v, axis=1, keepdims=True)
        s = np.cross(v, g.normal(size=(n, 3)))
        s /= np.linalg.norm(s, axis=1, keepdims=True)
        return v, s, np.cross(v, s)
    m = n * 3 // 2
    v, s, o = spread(m, 0.3)
    q, l = c + v * (0.84 * r, 0.98 * r, 0.84 * r), r * g.uniform(0.22, 0.40, (m, 1))
    facing(b, np.stack([q - s * l, q - o * l * 0.35, q + s * l, q + o * l * 0.35], 1), v, color=np.array((58, 78, 40)) * g.choice((0.75, 0.95, 1.15, 1.35), (m, 1)), mat=PLANTING)
    v, s, o = spread(n, 0.95)
    q, l = c + v * (0.90 * r, 1.05 * r, 0.90 * r), r * g.uniform(0.19, 0.28, (n, 1))
    tone = np.clip(np.asarray(color) * g.choice((0.8, 0.92, 1.05, 1.16), (n, 1)), 0, 255)
    for k in range(3):  # wide petals about the middle of each blossom
        a0, a1, a2 = (2 * np.pi * (k + e) / 3 for e in (0.04, 0.5, 0.96))
        rim = lambda a, m: q + (s * np.cos(a) + o * np.sin(a)) * l * m + v * l * 0.35
        facing(b, np.stack([q, rim(a0, 0.85), rim(a1, 1.1), rim(a2, 0.85)], 1), v, color=tone * (0.84 + 0.09 * k), mat=MATTE)
    return b
