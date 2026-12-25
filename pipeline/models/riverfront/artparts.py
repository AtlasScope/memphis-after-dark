"""What the modules of the art museum share: its axes, its materials and the way its walls are put up.

Axes: u towards Front Street, v north, origin in the middle of the roof, heights above the gallery floor (82.2 m NAVD88).
"""
import numpy as np
from shapely.geometry import box

from .kit import *

U, V = 43.0, 40.5  # half the roof, east to west and north to south
TOP, SOFFIT, UNDER, FOOT = 7.9, 2.8, -0.9, -10.6
GARDEN = 7.72
TERRACE = -3.85  # floor of the wide mouth towards the river
LEAN = 0.67  # metres outwards per metre down in the sloping base
BRICK_FACE = (222, 206, 184)  # the pattern takes a fifth of it away
TIMBER, PALE_TIMBER = (186, 126, 72), (206, 158, 106)
BRONZE, COPING = (74, 64, 54), (222, 226, 228)
NAVY = (34, 46, 74)
CONCRETE_ = (170, 164, 152)

brick = dict(color=BRICK_FACE, mat=MIRROR)
STACKED, BONDED = 1750.0, 1770.0  # the two ways the ribbed bricks lie, see solid.frag.glsl


def courses(way=STACKED):
    """uv of ribbed brick on a flat shape: metres along it, and the mark of the pattern. Its courses follow the height."""
    return lambda q: np.stack([q[:, 0] + 100, np.full(len(q), way)], 1)


def ribbed(b, a, c, shape, way=STACKED, **kw):
    """Ribbed brick from plan point a to c, left to right from outside; shape in metres along it and in height."""
    r = np.array([c[0] - a[0], 0, -(c[1] - a[1])], float)
    return sheet(b, shape, (a[0], 0, -a[1]), r, (0, 1, 0), uv=courses(way), **(brick | kw))


def step(b, u0, u1, v0, v1, y0, y1, faces="eswn", cap=True, **kw):
    """A block of ribbed brick with a smooth top, for steps and benches."""
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for k, side in enumerate("senw"):
        if side in faces:
            p, q = ring[k], ring[(k + 1) % 4]
            ribbed(b, p, q, box(0, y0, np.hypot(q[0] - p[0], q[1] - p[1]), y1), **kw)
    if cap:
        floor(b, box(u0, v0, u1, v1), y1, color=(214, 200, 180), mat=CONCRETE)


def boards(b, p, q, shape, joint=None, color=TIMBER, **kw):
    """Upright boards on the wall from plan point p to q, left to right as seen; joint: height where they are cut."""
    r = np.array([q[0] - p[0], 0, -(q[1] - p[1])], float)
    cuts = [(-50.0, 50.0)] if joint is None else [(-50.0, joint - 0.007), (joint + 0.007, 50.0)]
    for k, (y0, y1) in enumerate(cuts):
        part = shape.intersection(box(-1.0, y0, 500.0, y1))
        sheet(b, part, (p[0], 0, -p[1]), r, (0, 1, 0), uv=lambda s: np.stack([s[:, 1] + 60 + 31 * k, s[:, 0] + 3], 1), color=color, mat=WOOD, **kw)
    if joint is not None:
        sheet(b, shape.intersection(box(-1.0, joint - 0.007, 500.0, joint + 0.007)), (p[0], 0, -p[1]), r, (0, 1, 0), -0.012, color=(52, 36, 24), mat=MATTE)


def recess(b, p, q, x0, x1, y0, y1, depth, lining, **back):
    """An opening in the wall from p to q, set back by `depth`: jambs and head in `lining`, at its end a wall with `back`."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    t = (q - p) / np.linalg.norm(q - p)
    inward = np.array([-t[1], t[0]]) * depth
    a, c = p + t * x0, p + t * x1
    face(b, a, a + inward, y0, y1, **lining)
    face(b, c + inward, c, y0, y1, **lining)
    quad(b, [up(a, y1), up(c, y1), up(c + inward, y1), up(a + inward, y1)][::-1], **lining)
    face(b, a + inward, c + inward, y0, y1, **back)
    return a, c, t, inward


def post(b, at, y0, y1, w, color=PALE_TIMBER, **kw):
    """A square glued post, its grain upright."""
    u, v, h = at[0], at[1], w / 2
    ring = [(u - h, v - h), (u + h, v - h), (u + h, v + h), (u - h, v + h)]
    for k in range(4):
        p, q = ring[k], ring[(k + 1) % 4]
        x = 7.0 * k + 0.03
        quad(b, [up(p, y0), up(q, y0), up(q, y1), up(p, y1)], uv=[(y0 + 40, x), (y0 + 40, x + w), (y1 + 40, x + w), (y1 + 40, x)], color=color, mat=WOOD, **kw)


def garden_chair(b, at, y, turn, **kw):
    """The navy chair of the museum's yards: slats for seat and back, thin round legs, no arms."""
    c, s = np.cos(turn), np.sin(turn)
    p = lambda x, z, h: (at[0] + c * x - s * z, y + h, -(at[1] + s * x + c * z))
    for x in (-0.13, 0.02, 0.17):
        b.box(p(x, 0, 0.45), (0.13, 0.018, 0.4), yaw=-turn, **kw)
    for z in (-0.2, 0.2):
        b.beam(p(0.27, 1.12 * z, 0.0), p(0.2, z, 0.44), 0.024, 0.024, **kw)
        b.beam(p(-0.29, 1.12 * z, 0.0), p(-0.2, z, 0.45), 0.024, 0.024, **kw)
        b.beam(p(-0.2, z, 0.43), p(-0.29, z, 0.84), 0.024, 0.024, caps=True, **kw)
        b.beam(p(-0.2, z, 0.43), p(0.2, z, 0.43), 0.024, 0.024, **kw)
    for h in (0.64, 0.78):
        x = -0.2 - 0.22 * (h - 0.43)
        b.beam(p(x, -0.21, h), p(x, 0.21, h), 0.016, 0.11, **kw)


def seats(b, at, y, rng, square=False, count=4, table=(20, 22, 26)):
    """A small table with chairs round it, some as their last guest left them."""
    kw = dict(color=table, mat=PAINT)
    u, v = at
    if square:
        b.box((u, y + 0.735, -v), (0.72, 0.025, 0.72), yaw=float(rng.normal(0, 0.05)), **kw)
    else:
        b.lathe([(0.39, 0.72), (0.4, 0.735), (0.39, 0.75), (0.0, 0.75)], (u, y, -v), sides=18, **kw)
    b.beam((u, y + 0.03, -v), (u, y + 0.73, -v), 0.06, 0.06, up=(1, 0, 0), **kw)
    for a in (0.3, 0.3 + np.pi / 2):
        d = (0.27 * np.cos(a), 0.27 * np.sin(a))
        b.beam((u - d[0], y + 0.03, -(v - d[1])), (u + d[0], y + 0.03, -(v + d[1])), 0.045, 0.03, caps=True, **kw)
    first = rng.integers(4)
    for k in range(count):
        t, d = (k + first) * np.pi / 2 + rng.normal(0, 0.1), rng.uniform(0.56, 0.78)
        garden_chair(b, (u + d * np.cos(t), v + d * np.sin(t)), y, t + np.pi + rng.normal(0, 0.18), color=NAVY, mat=PAINT)


__all__ = [n for n in list(globals()) if not n.startswith("__")]
