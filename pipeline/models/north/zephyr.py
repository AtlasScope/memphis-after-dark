"""The roundabout where Willis Avenue reaches Harbor Town, with James Russell's steel sculpture "Zephyr" of 2008 in its middle.

Heights of the raised bed come from the 2017 lidar, the plan from the photograph of June 2025. The steel was drawn after
photographs from four sides; how deep it is, which none of them shows well, is estimated.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator

from kit import *  # noqa: F403

# Height, left edge, right edge and half depth in metres, seen from the south-west with the tip a little right of the middle.
SWORD = [(0.0, 0.25, 0.78, 0.36), (0.4, 0.09, 0.53, 0.34), (0.75, -0.06, 0.31, 0.32), (1.06, -0.22, 0.14, 0.30), (1.72, -0.37, -0.03, 0.28), (2.5, -0.41, 0.0, 0.25), (3.05, -0.36, 0.09, 0.21), (3.5, -0.25, 0.13, 0.17), (4.0, -0.13, 0.14, 0.12), (4.6, -0.01, 0.145, 0.07), (5.1, 0.07, 0.14, 0.035), (5.5, 0.125, 0.135, 0.004)]
WING = [(0.0, -0.86, -0.04, 0.34), (0.4, -0.80, -0.15, 0.33), (0.8, -0.76, -0.26, 0.31), (1.06, -0.75, -0.33, 0.30), (1.5, -0.77, -0.42, 0.27), (1.72, -0.80, -0.46, 0.25), (1.95, -0.69, -0.46, 0.22), (2.3, -0.56, -0.44, 0.17), (2.7, -0.46, -0.40, 0.10), (2.95, -0.41, -0.385, 0.03)]


def blade(b, F, y, table, crease, twist, steps=44):
    """One arm of the sculpture: a four-sided bar whose section changes on the way up. Smooth along its length, sharp at the edges."""
    t = np.array(table)
    h = np.linspace(0, t[-1, 0], steps)
    left, right, deep = (PchipInterpolator(t[:, 0], t[:, k])(h) for k in (1, 2, 3))
    mid, half = (left + right) / 2, (right - left) / 2
    turn = np.radians(twist) * h / 5.5
    rows = []
    for u, v in ((-half, np.zeros_like(h)), (half * crease, -deep), (half, np.zeros_like(h)), (-half * crease, deep)):
        c, s = np.cos(turn), np.sin(turn)
        rows.append(np.array([F.at(m + a * i - o * j, a * j + o * i, y + k) for m, a, o, i, j, k in zip(mid, u, v, c, s, h)]))
    for k in range(4):
        p, q = rows[k], rows[(k + 1) % 4]
        along_ = np.gradient((p + q) / 2, axis=0)
        n = np.cross(q - p, along_)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        tri = [f for i in range(steps - 1) for f in ((i, i + steps, i + steps + 1), (i, i + steps + 1, i + 1))]
        # One place in the pattern of the sheets for every corner: the Pyramid's joints do not belong here.
        b.add(np.concatenate([p, q]), np.concatenate([n, n]), tri, uv=np.full((2 * steps, 2), (0.8, 1.65)), color=(214, 217, 220), mat=MIRROR)


def build(S):
    b, f = S.main, S.fine
    F = S.frame(363.4, 1593.0, -45.0)
    g = 16.7  # outer edge of the bed; the survey has the ground there
    S.on(g)
    c = F.at(0, 0, 0)
    ring = lambda profile, sides=56, to=b, **kw: to.lathe(profile, center=c, sides=sides, **kw)
    pale = {"color": (208, 203, 192), "mat": CONCRETE}
    ring([(12.45, g - 0.4), (12.45, g + 0.2), (12.2, g + 0.2)], **pale)
    ring([(12.2, g + 0.12), (9.5, g + 0.42), (6.1, g + 0.62)], color=(118, 88, 70))
    k = len(b.uv)
    ring([(6.1, g + 0.3), (6.1, g + 1.72)], color=(146, 136, 124), mat=BRICK)
    for i in range(k, len(b.uv)):  # split blocks of 40 by 14 centimetres
        b.uv[i] = b.uv[i] * 0.54
    ring([(6.2, g + 1.72), (6.2, g + 1.84), (5.75, g + 1.84), (5.75, g + 1.7)], color=(176, 168, 154), mat=STONE)
    ring([(5.75, g + 1.76), (3.0, g + 1.94), (1.3, g + 2.0)], sides=40, color=(122, 94, 74))
    top = g + 2.45
    ring([(1.39, g + 1.7), (1.39, top - 0.03), (1.36, top), (0.0, top)], sides=36, color=(186, 181, 170), mat=CONCRETE)
    blade(b, F, top, SWORD, 0.3, 16.0)
    blade(b, F, top, WING, -0.35, -8.0)
    rng = np.random.default_rng(2008)

    def shrub(r, a, size, y):
        bush(f, (c[0] + r * np.cos(a), -c[2] + r * np.sin(a)), y - 0.05, size, rng)

    # Clipped evergreens: two thick quarters outside the wall, a row behind its coping.
    for start in (95.0, 282.0):
        for r, n in ((7.4, 9), (9.0, 11), (10.6, 12)):
            for i in range(n):
                shrub(r + rng.uniform(-0.25, 0.25), np.radians(start + 80 * (i + 0.5) / n + rng.uniform(-2, 2)), rng.uniform(0.62, 0.9), g + 0.55 - 0.1 * (r - 7.4))
    for start, n in ((35.0, 7), (215.0, 7)):
        for i in range(n):
            shrub(4.75 + rng.uniform(-0.15, 0.15), np.radians(start + 105 * (i + 0.5) / n), rng.uniform(0.48, 0.66), g + 1.8)
    # Tufts of tall grass, straw-coloured from the first frost to spring.
    for _ in range(64):
        a, r = rng.uniform(0, 2 * np.pi), rng.uniform(1.9, 4.0)
        p = np.array([c[0] + r * np.cos(a), g + 1.86, c[2] + r * np.sin(a)])
        for _ in range(9):
            t, lean, h = rng.uniform(0, 2 * np.pi), rng.uniform(0.12, 0.5), rng.uniform(0.6, 1.2)
            d, w = np.array([np.cos(t), 0, np.sin(t)]), np.array([-np.sin(t), 0, np.cos(t)]) * 0.035
            v = [p - w, p + w, p + d * lean * 0.45 + (0, h * 0.62, 0) + w * 1.2, p + d * lean * 0.45 + (0, h * 0.62, 0) - w * 1.2, p + d * lean + (0, h, 0)]
            f.flat(v, [(0, 1, 2, 3), (3, 2, 1, 0), (3, 2, 4), (4, 2, 3)], color=(192 + int(rng.integers(-14, 14)), 164, 116), mat=PLANTING)
    # Pansies, which flower through a Memphis winter: a low carpet of leaves with the flowers standing just above it.
    def bed(n, lift, size, tone, lean):
        a, r = np.radians(rng.choice((185.0, 5.0), n) + rng.uniform(0, 85, n)), rng.uniform(10.5, 11.95, n)
        at = np.stack([c[0] + r * np.cos(a), g + 0.15 + 0.11 * (12.2 - r) + rng.uniform(0, lift, n), c[2] - r * np.sin(a)], 1)
        out = rng.normal(0, lean, (n, 3)) + (0, 1, 0)
        sprays(f, at, out / np.linalg.norm(out, axis=1, keepdims=True), tone, size, rng)

    bed(3200, 0.07, 0.13, (62, 88, 42), 0.35)
    bed(2000, 0.12, 0.08, (232, 188, 40), 0.55)
    circle = [(c[0] + 12.3 * np.cos(a), -c[2] + 12.3 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
    S.place("mi-zephyr", "Zephyr", "Polished steel, 18 feet high, made by James Russell in 2008 for the roundabout at the entrance to Harbor Town.", circle, g, top + 5.5)
