"""Chairs and tables that people sit at in courts and on terraces."""
import numpy as np


def chair(b, at, y, turn, arms=True, **kw):
    """A metal garden chair on splayed legs. turn: the way it faces, counter-clockwise from the u axis."""
    c, s = np.cos(turn), np.sin(turn)
    p = lambda x, z, h: (at[0] + c * x - s * z, y + h, -(at[1] + s * x + c * z))
    b.box(p(0.01, 0, 0.445), (0.42, 0.03, 0.43), yaw=-turn, **kw)
    for z in (-0.2, 0.2):
        b.beam(p(0.25, 1.12 * z, 0.0), p(0.19, z, 0.65 if arms else 0.44), 0.03, 0.03, **kw)
        b.beam(p(-0.27, 1.12 * z, 0.0), p(-0.19, z, 0.45), 0.03, 0.03, **kw)
        b.beam(p(-0.19, z, 0.43), p(-0.27, z, 0.86), 0.03, 0.03, caps=True, **kw)
        if arms:
            b.beam(p(-0.24, z, 0.655), p(0.21, z, 0.655), 0.045, 0.025, caps=True, **kw)
    for h in (0.62, 0.79):
        x = -0.19 - 0.186 * (h - 0.43)
        b.beam(p(x, -0.2, h), p(x, 0.2, h), 0.02, 0.12, **kw)


def round_table(b, at, y, radius, sides=18, **kw):
    """A round table on one leg with a flat foot."""
    r = radius
    b.lathe([(0.62 * r, 0.0), (0.62 * r, 0.02), (0.035, 0.045), (0.035, 0.715), (r - 0.01, 0.715), (r, 0.73), (r - 0.01, 0.745), (0.0, 0.745)], (at[0], y, -at[1]), sides=sides, **kw)
