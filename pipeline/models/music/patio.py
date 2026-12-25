"""What stands on the flagstones by Graceland's pool: white iron seats, tables, jars of flowers and a fountain figure.

Shapes and colours after photographs of the visitors' walk; places after the aerial photograph of June 2025, in which only the
seats on the east side and the diving board can be told apart. The rest stands where the photographs show it, by eye.
"""
from .kit import *  # noqa: F403
from .sculpture import blob, boy, stand

ENAMEL = dict(color=(214, 214, 208), mat=PAINT)
CLAY = dict(color=(52, 40, 34), mat=MATTE)
LEAVES = ((66, 102, 70), (104, 134, 92), (146, 162, 122))


def pad(b, at, c, size, **look):
    """A cushion: a box with soft edges. at: turns (forward, right, up) into a scene point."""
    t, k = np.meshgrid(np.linspace(-np.pi, np.pi, 17), np.linspace(-np.pi / 2, np.pi / 2, 7))
    soft = lambda v: np.sign(v) * np.abs(v) ** 0.38
    n = np.stack([soft(np.cos(k)) * soft(np.cos(t)), soft(np.cos(k)) * soft(np.sin(t)), soft(np.sin(k))], -1)
    away = np.stack([np.cos(k) * np.cos(t), np.cos(k) * np.sin(t), np.sin(k)], -1) / np.asarray(size)
    return skin(b, at(np.asarray(c) + n * np.asarray(size)), at(away) - at(np.zeros(3)), **look)


def lounge(b, close, p, y, heading, seats=1, seed=1):
    """An armchair or a sofa of white iron with thick cushions, a pattern of large leaves on them. It looks towards `heading`."""
    at, g = stand(p, y, heading, 1.0), np.random.default_rng(seed)
    half = 0.33 * seats
    iron = lambda *line, r=0.013: b.tube(at(line), r, sides=5, **ENAMEL)
    for s in (-half - 0.03, half + 0.03):
        iron((0.36, s, 0.0), (0.37, s, 0.34), (0.35, s, 0.50), (0.27, s, 0.585), (0.10, s, 0.605), (-0.33, s, 0.60))  # front leg and arm in one bend
        iron((-0.44, s, 0.0), (-0.34, s, 0.30), (-0.40, s, 0.62), (-0.46, s * 0.985, 0.84))
        iron((-0.34, s, 0.29), (0.37, s, 0.33))
    iron((0.37, -half - 0.03, 0.33), (0.37, half + 0.03, 0.33))
    iron((-0.46, -half - 0.02, 0.84), (-0.475, -half + 0.05, 0.885), (-0.475, half - 0.05, 0.885), (-0.46, half + 0.02, 0.84))
    for s in np.linspace(-half, half, 4 * seats + 1):  # straps under the cushions, seen from behind
        iron((-0.345, s, 0.31), (-0.462, s, 0.87), r=0.007)
    cloth = dict(color=(206, 206, 186), mat=MATTE)
    for k in range(seats):
        s = -half + 0.33 + 0.66 * k
        pad(b, at, (0.03, s, 0.405), (0.335, 0.318, 0.072), **cloth)
        lean = np.array([-0.21, 0.0, 0.98])  # the back leans
        back = lambda q: at(np.array([-0.315, s, 0.655]) + np.asarray(q)[..., :1] * np.array([0.98, 0, 0.21]) + np.asarray(q)[..., 1:2] * np.array([0, 1.0, 0]) + np.asarray(q)[..., 2:] * lean)
        pad(b, back, (0, 0, 0), (0.068, 0.318, 0.235), **cloth)
        for turn, spot in ((lambda q: at((0.03 + q[0], s + q[1], 0.4795)), (0.27, 0.25)), (lambda q: back((0.0705, q[1], q[0])), (0.18, 0.25))):
            for i in range(16):
                c, a, l = g.uniform(-1, 1, 2) * spot, g.uniform(0, 2 * np.pi), g.uniform(0.06, 0.10)
                d, w = np.array([np.cos(a), np.sin(a)]) * l, np.array([-np.sin(a), np.cos(a)]) * l * 0.36
                tone = LEAVES[g.integers(0, 3)]
                q = [turn(np.clip(c + v, -np.array(spot) - 0.03, np.array(spot) + 0.03)) for v in (-d, -d * 0.45 + w, d * 0.35 + w * 0.8, d, d * 0.35 - w * 0.8, -d * 0.45 - w)]
                facing(close, [q[:4], [q[0], q[3], q[4], q[5]]], turn(np.zeros(2)) - at((-0.15, s, 0.2)), color=tone, mat=MATTE)
    return b


def table(b, p, y, turn=0.0, round_=True, h=0.43):
    """A low table of white iron with a grey top."""
    at = stand(p, y, turn, 1.0)
    ring = [(0.44 * np.cos(a), 0.44 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 21)] if round_ else [(-0.36, -0.36), (0.36, -0.36), (0.36, 0.36), (-0.36, 0.36), (-0.36, -0.36)]
    feet = [(0.31 * i, 0.31 * k) for i, k in ((1, 1), (1, -1), (-1, 1), (-1, -1))] if round_ else [(0.35 * i, 0.35 * k) for i, k in ((1, 1), (1, -1), (-1, 1), (-1, -1))]
    for z, r in ((h, 0.014), (h - 0.09, 0.008)):
        b.tube(at([(*q, z) for q in ring]), r, sides=5, caps=False, **ENAMEL)
    top = at([(*q, h + 0.004) for q in ring[:-1]])
    flatten(b, shapely.Polygon(top[:, [0, 2]] * (1, -1)), lambda q: np.stack([np.asarray(q)[:, 0], np.full(len(q), y + h + 0.004), -np.asarray(q)[:, 1]], 1), UP, color=(168, 174, 172), mat=PAINT)
    # Zigzag of the frieze between the two rings.
    k = np.concatenate([np.linspace(q, r, 5 if not round_ else 2)[:-1] for q, r in zip(np.array(ring[:-1]), np.array(ring[1:]))] + [np.array(ring[-1:])])
    b.tube(at([(*q, h - 0.09 * (i % 2)) for i, q in enumerate(k)]), 0.005, sides=3, caps=False, **ENAMEL)
    for u, v in feet:
        b.tube(at([(u, v, h - 0.05), (u * 0.93, v * 0.93, h * 0.45), (u * 1.05, v * 1.05, 0.0)]), 0.011, sides=5, **ENAMEL)
    return b


def flowers(b, close, p, y, r, h, seed, tones=((176, 34, 60), (206, 196, 204), (126, 52, 120))):
    """A mound of small leaves with blossoms on it."""
    shrub(b, p, y, r, h, seed, (78, 100, 50), 60, 0.62)
    g = np.random.default_rng(seed)
    n = g.normal(size=(28, 3)) * (1, 0.7, 1) + (0, 0.45, 0)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    c = np.array(up(p, y + h * 0.36)) + n * (r, h * 0.66, r) * g.uniform(0.98, 1.1, (28, 1))
    side = np.cross(n, g.normal(size=(28, 3)))
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    other, s = np.cross(n, side), g.uniform(0.022, 0.034, (28, 1))
    tone = np.asarray(tones, float)[g.integers(0, len(tones), 28)] * g.uniform(0.8, 1.15, (28, 1))
    facing(close, np.stack([c - side * s, c - other * s, c + side * s, c + other * s], 1), n, color=np.clip(tone, 0, 255), mat=MATTE)
    return b


def jar(b, close, p, y, seed=1, tall=False):
    """Brown clay full of flowers: the tall jar has a foot and a shoulder, the others are plain pots."""
    if tall:
        turned(b, p, [(0.17, y), (0.17, y + 0.05), (0.135, y + 0.09), (0.15, y + 0.2), (0.235, y + 0.42), (0.262, y + 0.52), (0.25, y + 0.59), (0.215, y + 0.62), (0.235, y + 0.66), (0.2, y + 0.655), (0.0, y + 0.62)], 16, **CLAY)
        return flowers(b, close, p, y + 0.6, 0.33, 0.36, seed)
    turned(b, p, [(0.135, y), (0.16, y + 0.12), (0.205, y + 0.3), (0.215, y + 0.36), (0.19, y + 0.37), (0.0, y + 0.33)], 14, **CLAY)
    return flowers(b, close, p, y + 0.31, 0.27, 0.32, seed)


def vase(b, p, y, seed=1):
    """A slender black vase with a clipped cushion of green, on either side of the steps to the garden."""
    turned(b, p, [(0.18, y), (0.18, y + 0.04), (0.09, y + 0.09), (0.075, y + 0.17), (0.12, y + 0.27), (0.165, y + 0.42), (0.155, y + 0.52), (0.115, y + 0.6), (0.14, y + 0.64), (0.0, y + 0.62)], 14, color=(30, 30, 31), mat=PAINT)
    return shrub(b, p, y + 0.6, 0.29, 0.32, seed, (92, 112, 56), 150, 0.42)


def fountain_boy(b, p, y, heading):
    """A boy with a fish on a round basin, of dark cast stone."""
    look = dict(color=(48, 42, 38), mat=STONE, grain=0.3)
    turned(b, p, [(0.27, y), (0.28, y + 0.05), (0.2, y + 0.09), (0.18, y + 0.14), (0.27, y + 0.2), (0.315, y + 0.3), (0.31, y + 0.34), (0.27, y + 0.345), (0.0, y + 0.31)], 18, **look)
    boy(b, p, y + 0.33, 0.58, heading, **look)
    at = stand(p, y + 0.33, heading, 0.58)
    # The fish stands on its head beside him, its tail under his elbow.
    b.tube(at([(0.13, -0.10, 0.06), (0.15, -0.15, 0.16), (0.12, -0.21, 0.28), (0.05, -0.25, 0.39), (0.01, -0.23, 0.48)]), np.array([0.065, 0.115, 0.095, 0.050, 0.022]) * 0.58, sides=10, **look)
    return blob(b, at, (0.0, -0.22, 0.54), (0.020, 0.085, 0.055), 8, 5, **look)


def board(b, f, long=3.0):
    """Diving board on two bent pipes. f: a face along it, seen from its side; the pool lies at the far end."""
    f.blocks([(0.0, long, 0.42, 0.465)], 0.24, -0.24, **ENAMEL)
    for s, h in ((0.22, 0.42), (1.25, 0.42)):
        q = [np.array(up(f.plan(s + lean, o), f.base + z)) for o, z, lean in ((-0.31, 0.0, -0.12), (-0.31, h * 0.75, -0.03), (-0.27, h - 0.015, 0.0), (0.27, h - 0.015, 0.0), (0.31, h * 0.75, -0.03), (0.31, 0.0, -0.12))]
        b.tube(q, 0.022, sides=7, color=(120, 114, 104), mat=METAL)
    return b
