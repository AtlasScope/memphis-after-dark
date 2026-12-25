"""Greenbelt Landing at the north end of Mud Island, where river cruise boats have tied up since it was rebuilt in October 2026.

Where the two ramps and the asphalt lie was read from Sentinel-2 scenes of October to December 2026 (ten metres a pixel)
and the photograph of June 2025; the city published what was built. Lamps, signs and most anchor blocks are placed by eye.
"""
import numpy as np

from kit import *  # noqa: F403

SLAB = {"color": (212, 208, 198), "mat": CONCRETE}
ROCK = (138, 132, 122)


def heights(line, ground, origin, top, foot, level_run):
    """Ramp profile in scene heights: flat for level_run metres, then an even fall, never under the ground it lies on."""
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    y = np.interp(s, [0, level_run, s[-1]], [level(top), level(top), level(foot)])
    return np.maximum(y, ground(np.asarray(line) + origin) + 0.12)


def ramp(S, ground, start, end, half, top, foot, level_run, seed):
    """Concrete ramp for boarding stages, with broken rock along both sides."""
    b, f = S.main, S.fine
    a, c = (np.asarray(p) for p in S.local([start, end]))
    n = int(np.hypot(*(c - a)) / 3.0)
    line = a + (c - a) * np.linspace(0, 1, n + 1)[:, None]
    y = heights(line, ground, S.origin, top, foot, level_run)
    t = (c - a) / np.hypot(*(c - a))
    o = np.array([-t[1], t[0]])  # to the left going down
    skirt = {"color": ROCK, "mat": STONE}
    for i in range(n):
        p, q = line[i], line[i + 1]
        b.flat([up(p + o * half, y[i]), up(p - o * half, y[i]), up(q - o * half, y[i + 1]), up(q + o * half, y[i + 1])], [(0, 1, 2, 3)], **SLAB)
        for side in (1, -1):
            v = [up(p + o * side * half, y[i]), up(q + o * side * half, y[i + 1])]
            low = ground(np.array([p, q]) + o * side * (half + 3.2) + S.origin) - 0.8
            v += [up(q + o * side * (half + 3.2), min(low[1], y[i + 1] - 0.3)), up(p + o * side * (half + 3.2), min(low[0], y[i] - 0.3))]
            b.flat(v, [(0, 3, 2, 1) if side < 0 else (0, 1, 2, 3)], **skirt)
        if i % 2 == 0:  # joints between the poured slabs
            f.flat([up(p + o * half, y[i] + 0.015), up(p - o * half, y[i] + 0.015), up(p - o * half + t * 0.05, y[i] + 0.01), up(p + o * half + t * 0.05, y[i] + 0.01)], [(0, 1, 2, 3)], color=(128, 124, 116))
    rng = np.random.default_rng(seed)
    for i in range(n * 5):
        k = rng.uniform(0.1, n - 0.01)
        side = 1 if i % 2 else -1
        out = rng.uniform(0.25, 3.4)
        p = line[int(k)] + (line[int(k) + 1] - line[int(k)]) * (k % 1) + o * side * (half + out)
        h = float(np.interp(k, range(n + 1), y))
        g = float(ground([p + S.origin])[0])
        rock(f, up(p, max(g, h - 0.35 * out - 0.1)), rng.uniform(0.3, 0.75), rng)


def rock(b, at, r, rng):
    """One stone of the bank: a broken block with five uneven sides and a sloping top, cheap enough for hundreds."""
    n = 5
    a = (np.arange(n) + rng.uniform(-0.28, 0.28, n)) * 2 * np.pi / n + rng.uniform(0, 6)
    wide, high = r * rng.uniform(0.75, 1.2, n), r * rng.uniform(0.45, 0.85, n)
    low = np.stack([np.cos(a) * wide, np.full(n, -0.3 * r), np.sin(a) * wide], 1)
    top = np.stack([np.cos(a) * wide * 0.66, high, np.sin(a) * wide * 0.66], 1)
    shade = rng.uniform(0.82, 1.16)
    faces = [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)] + [tuple(range(2 * n - 1, n - 1, -1))]
    b.flat(np.concatenate([low, top]) + at, faces, color=tuple(int(k * shade) for k in ROCK), mat=STONE)


def lamp(S, p, y, heading, h=8.5):
    """Square steel post with a flat LED head."""
    b, f = S.main, S.fine
    dark = {"color": (44, 46, 48), "mat": PAINT}
    b.box(up(p, y + 0.3), (0.55, 0.9, 0.55), **SLAB)
    b.beam(up(p, y + 0.7), up(p, y + h), 0.13, 0.13, caps=True, **dark)
    d = np.array([np.cos(heading), np.sin(heading)])
    b.beam(up(p, y + h - 0.05), up(p + d * 1.5, y + h + 0.05), 0.34, 0.1, up=(0, 1, 0), caps=True, **dark)
    f.box(up(p + d * 1.15, y + h - 0.045), (0.5, 0.04, 0.26), yaw=heading, color=(255, 236, 208), mat=LAMP, light=7.0, prog=WITH_LAMPS)


def anchor(S, p, ground):
    """Buried concrete block with a steel post for the mooring lines."""
    p = np.asarray(S.local([p])[0])
    y = float(ground([p + S.origin])[0])
    S.main.box(up(p, y - 0.1), (3.6, 1.0, 3.6), yaw=0.55, **SLAB)
    S.fine.lathe([(0.26, 0.0), (0.26, 0.55), (0.4, 0.62), (0.4, 0.78), (0.0, 0.84)], center=up(p, y + 0.4), sides=10, color=(206, 168, 42), mat=PAINT)
    S.fine.tube([up(p + (np.cos(a) * 0.42 + 0.9, np.sin(a) * 0.12), y + 0.42 + 0.34 * np.sin(a)) for a in np.linspace(0, np.pi, 8)], 0.05, sides=5, color=(96, 88, 80), mat=METAL)


def build(S):
    survey = Terrain("r1_4m")
    ground = survey.patch(200, 3650, 360, 4120)
    here = lambda points: S.local(points)
    # Asphalt of the car and coach park, laid again in 2026.
    lot = here([(284, 3840.5), (313, 3840.5), (311, 3900), (308.5, 3950), (307, 3992), (301, 4010), (299, 4046), (305, 4072), (287, 4078), (279, 4052), (279.5, 4010), (280, 3905)])
    carpet(S.main, lot, survey, S.origin, lift=0.14, step=6.0, color=(74, 74, 78), mat=CONCRETE)
    pad = here([(273, 3841), (313.5, 3841), (313.5, 3822.5), (290, 3822.5), (276, 3829)])
    carpet(S.main, pad, survey, S.origin, lift=0.16, step=5.0, **SLAB)
    ramp(S, ground, (286, 3836.5), (243, 3771), 6.0, 67.75, 56.2, 4.0, 5)
    ramp(S, ground, (283, 4076), (231, 3989), 5.5, 68.0, 56.2, 34.0, 6)
    paint = {"color": (232, 232, 226), "mat": PAINT}
    at = lambda e, n: up(S.local([(e, n)])[0], float(ground([(e, n)])[0]) + 0.17)
    for n in np.arange(3850, 3990, 2.75):  # stalls along both sides
        for e in (float(np.interp(n, [3840, 3905, 3992], [285.5, 281.2, 280.8])), float(np.interp(n, [3840, 3900, 3992], [306.6, 305.0, 301.0]))):
            S.fine.flat([at(e, n), at(e + 5.4, n), at(e + 5.4, n + 0.1), at(e, n + 0.1)], [(0, 1, 2, 3)], **paint)
    blue = {"color": (24, 78, 158), "mat": PAINT}
    for k in range(4):  # places for wheelchair users beside the pad
        e, n = 291.0 + 4.6 * k, 3842.2
        S.fine.flat([at(e, n), at(e + 0.12, n), at(e + 0.12, n + 5.4), at(e, n + 5.4)], [(0, 1, 2, 3)], **blue)
        S.fine.flat([at(e + 1.0, n + 1.6), at(e + 2.3, n + 1.6), at(e + 2.3, n + 2.9), at(e + 1.0, n + 2.9)], [(0, 1, 2, 3)], **blue)
        for j in range(5):
            m = n + 0.4 + 1.0 * j
            S.fine.flat([at(e + 3.2, m), at(e + 4.5, m + 0.6), at(e + 4.5, m + 0.72), at(e + 3.2, m + 0.12)], [(0, 1, 2, 3)], **blue)
        p = at(e + 1.65, 3841.2)
        S.fine.beam(p, (p[0], p[1] + 2.0, p[2]), 0.05, 0.05, color=(150, 152, 154), mat=METAL)
        S.fine.box((p[0], p[1] + 1.75, p[2]), (0.32, 0.46, 0.03), **blue)
    for e, n, a in ((277.4, 3866, 0.0), (277.2, 3901, 0.0), (277.4, 3936, 0.0), (277.6, 3971, 0.0), (276.8, 4006, 0.0), (276.0, 4041, 0.0), (270.5, 3843.5, -0.9), (315.2, 3826, 3.1), (290.5, 4080.5, -1.8)):
        lamp(S, np.asarray(S.local([(e, n)])[0]), float(ground([(e, n)])[0]), a)
    # Two old blocks are in the photograph of 2025; the project added more upstream.
    for p in ((289, 3798.5), (283.5, 3767), (268.5, 3884), (268.0, 3932), (267.5, 3980)):
        anchor(S, p, ground)
    ring = here([(243, 3765), (315, 3818), (311, 3990), (306, 4078), (283, 4082), (226, 3989), (262, 3960), (264, 3850), (238, 3775)])
    S.place("mi-landing", "Greenbelt Landing", "River cruise boats tie up here, not downtown. It reopened on October 28, 2026 with a repaired ramp and a second one upstream.", ring, level(56), level(69))
