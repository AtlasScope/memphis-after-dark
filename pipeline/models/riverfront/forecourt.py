"""Small things in front of the lodge: nested shopping carts, a board and two rocks in the planting bed, signs on the pavement.

Same axes as pyramid.py. Placed with the drone photograph of February 2026 on the surveyed ground (0.2 to 0.4 m). What is
written on the boards cannot be read there, so they stay without words.
"""
import numpy as np

from .kit import *

IRON = (34, 42, 38)


def carts(fine, a, c, count):
    """Two rows of carts pushed into each other, from the front pair at a to the last pair at c, both (u, v, ground)."""
    a, c = np.array(a, float), np.array(c, float)
    d = c - a
    long = np.linalg.norm(d[:2])
    d /= long
    o = np.array([d[1], -d[0], 0.0])  # to the right, looking along the row
    at = lambda s, x, h: up((a + d * s + o * x)[:2], (a + d * s)[2] + h)
    for row in (-0.36, 0.36):
        # the baskets nest so tightly that they read as one dark body, higher at the handles than at the nose
        ends = [[at(s, row + k * w, h) for k, w, h in ((-1, 0.2, 0.42), (1, 0.2, 0.42), (1, 0.27, h1), (-1, 0.27, h1))] for s, h1 in ((0.0, 0.86), (long, 0.9))]
        p = ends[0] + ends[1]
        fine.flat(p, [(0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7), (1, 0, 4, 5)], color=IRON, mat=PAINT, ao=0.7)
        for k in range(count):
            s = long * (k + 0.5) / count
            fine.beam(at(s, row - 0.27, 0.99), at(s, row + 0.27, 0.99), 0.05, 0.04, color=(196, 202, 198), mat=PAINT)
            for x in (-0.24, 0.24):
                fine.beam(at(s, row + x, 0.86), at(s, row + x, 0.99), 0.025, 0.025, color=IRON, mat=PAINT)
                fine.beam(at(s + 0.05, row + x, 0.1), at(s - 0.02, row + x, 0.46), 0.025, 0.03, color=IRON, mat=PAINT)
                fine.box(at(s + 0.05, row + x, 0.07), (0.13, 0.13, 0.05), yaw=float(np.arctan2(d[1], d[0])) * -1, color=(24, 24, 24), mat=RUBBER)


def rock(fine, c, size, height, color, seed):
    """A half sunk boulder: a lumpy dome with broken faces."""
    rng = np.random.default_rng(seed)
    rings = []
    for f, h in ((1.0, -0.25), (1.05, 0.3), (0.78, 0.8), (0.3, 1.0)):
        a = (np.arange(9) + rng.uniform(-0.25, 0.25, 9)) * 2 * np.pi / 9
        r = f * rng.uniform(0.84, 1.12, 9)
        rings.append([up((c[0] + size[0] * k * np.cos(t), c[1] + size[1] * k * np.sin(t)), c[2] + height * (h + rng.uniform(-0.07, 0.07))) for k, t in zip(r, a)])
    p = [q for ring in rings for q in ring] + [up(c[:2], c[2] + height * 1.02)]
    faces = [(i * 9 + k, i * 9 + (k + 1) % 9, i * 9 + 9 + (k + 1) % 9, i * 9 + 9 + k) for i in range(3) for k in range(9)]
    fine.flat(p, faces + [(27 + k, 27 + (k + 1) % 9, 36) for k in range(9)], color=color, mat=CONCRETE)


def board(fine, c, heading, wide, tall, foot, face, frame=IRON):
    """An upright board with a frame on both sides; heading is where its front looks, in degrees from east towards north."""
    n = np.array([np.cos(np.radians(heading)), np.sin(np.radians(heading))])
    t = np.array([-n[1], n[0]])
    q = lambda x, y, z: up(np.array(c[:2]) + t * x + n * y, c[2] + z)
    fine.beam(q(0, 0, foot), q(0, 0, foot + tall), wide, 0.07, up=(n[0], 0, -n[1]), caps=True, color=frame, mat=PAINT)
    for s in (1, -1):
        x = s * (wide / 2 - 0.04)
        fine.flat([q(-x, 0.04 * s, foot + 0.04), q(x, 0.04 * s, foot + 0.04), q(x, 0.04 * s, foot + tall - 0.04), q(-x, 0.04 * s, foot + tall - 0.04)], [(0, 1, 2, 3)], color=face, mat=PAINT)
    if foot > 0.2:
        fine.beam(q(0, 0, -0.4), q(0, 0, foot + 0.1), 0.08, 0.08, color=frame, mat=PAINT)


def easel(fine, c, heading, face):
    """A folding sign on the pavement: two leaning leaves."""
    n = np.array([np.cos(np.radians(heading)), np.sin(np.radians(heading))])
    t = np.array([-n[1], n[0]])
    q = lambda x, y, z: up(np.array(c[:2]) + t * x + n * y, c[2] + z)
    for s in (1, -1):
        for m, y0, col in ((0.0, 0.0, IRON), (0.05, 0.006, face)):
            x = s * (0.32 - m)
            z0, z1 = 0.03 + 2 * m, 1.08 - m
            lean = lambda z: s * (0.3 - 0.25 * z / 1.08 + y0)
            for back in ((False, True) if m == 0 else (False,)):
                p = [q(-x, lean(z0), z0), q(x, lean(z0), z0), q(x, lean(z1), z1), q(-x, lean(z1), z1)]
                fine.flat(p[::-1] if back else p, [(0, 1, 2, 3)], color=col, mat=PAINT)


def draw(b, fine):
    carts(fine, (21.6, -86.1, -1.02), (20.35, -80.4, -0.98), 22)
    rock(fine, (15.0, -90.8, -0.9), (0.95, 0.5), 0.42, (186, 170, 146), 4)
    rock(fine, (17.6, -91.9, -0.95), (1.05, 0.75), 0.6, (158, 116, 88), 9)
    board(fine, (16.21, -91.89, -0.93), -75.0, 0.62, 0.95, 1.0, (222, 212, 164))
    b.lathe([(0.0, -0.08), (0.12, 0.0), (0.0, 0.1)], up((16.21, -91.89), 1.1), sides=8, color=(92, 62, 40), mat=PAINT)
    board(fine, (25.14, -96.03, -1.14), 170.0, 0.9, 1.15, 0.0, (150, 118, 82), (108, 82, 58))
    easel(fine, (12.79, -92.1, -1.1), -100.0, (72, 104, 138))
    easel(fine, (11.18, -99.13, -1.32), -80.0, (196, 200, 200))


def build():
    b, fine = MeshBuilder("forecourt"), MeshBuilder("forecourt-fine")
    b.ground = fine.ground = -1.0
    draw(b, fine)
    return b, fine
