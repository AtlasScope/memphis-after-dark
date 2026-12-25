"""St. Peter of 1852-55 on Adams Avenue: twin eight-sided towers, one great window between them, a low and wide nave.

Drawn after a photograph of 1979 in the National Register file and one of 2015. Both cameras were worked out together from
the survey of 2017, so whatever shows in both has a measured place: arches, courses, tracery, steps. Its colour is that of
the aerial picture of 2025, for the church has been painted since. The east side, which no photograph shows, repeats the west.
"""
import numpy as np
import shapely

from .churches import PLAIN, STAINED, stained
from .kit import *  # noqa: F403
from .priory import FLAT, IRON, SLATE, TRIM, fence, priory, trefoiled
from .site import rect

WALL = stone(221, 214, 201)  # stucco scored like courses of stone, painted
STEP, DOOR, GILT = stone(208, 205, 198), paint(50, 45, 42), paint(206, 152, 62)
TOWERS = ((-17.86, -28.3), 3.55), ((1.38, -28.6), 3.6)
AXIS = -8.2  # ridge of the nave, in the church's own axes
MIDDLE, FRONT = -8.36, -28.9  # the front between the towers: its middle and its wall
FOOT = 1.9  # top of the rough stones on which everything stands

# Bars of the great window: distance from its axis and height, traced on the photograph. Its pattern is not symmetrical.
BARS = (
    [(-0.78, 8.1), (-0.78, 13.61), (-0.75, 14.73)], [(0.0, 8.1), (0.0, 14.06), (0.02, 14.76)], [(0.76, 8.1), (0.75, 14.04), (0.77, 14.65)],
    [(-1.47, 13.87), (-1.38, 14.06), (-1.27, 14.18), (-1.14, 14.28)], [(-0.78, 13.95), (-0.95, 14.16), (-1.14, 14.3), (-1.29, 14.5), (-1.36, 14.7), (-1.42, 14.98)],
    [(-0.74, 14.02), (-0.63, 14.17), (-0.5, 14.26), (-0.34, 14.33), (-0.19, 14.5), (-0.08, 14.67), (0.02, 14.79)], [(-0.02, 13.97), (-0.1, 14.14), (-0.19, 14.24), (-0.34, 14.33)],
    [(0.04, 13.97), (0.13, 14.12), (0.24, 14.22), (0.38, 14.31)], [(0.73, 13.95), (0.63, 14.12), (0.53, 14.23), (0.38, 14.32), (0.23, 14.52), (0.13, 14.67), (0.02, 14.79)],
    [(0.78, 14.01), (0.86, 14.13), (0.97, 14.23), (1.13, 14.35), (1.28, 14.48), (1.38, 14.61), (1.46, 14.85)], [(1.47, 13.9), (1.41, 13.99), (1.32, 14.17), (1.24, 14.26), (1.13, 14.35)],
    [(-0.75, 14.71), (-0.89, 14.92), (-0.99, 15.15), (-1.04, 15.38), (-1.06, 15.65), (-1.03, 15.95)], [(-0.75, 14.71), (-0.6, 14.89), (-0.47, 15.09), (-0.39, 15.3), (-0.35, 15.59)],
    [(0.02, 14.76), (-0.04, 14.96), (-0.12, 15.17), (-0.21, 15.37), (-0.34, 15.61)], [(0.02, 14.76), (0.1, 14.98), (0.19, 15.21), (0.28, 15.37), (0.39, 15.54)],
    [(0.77, 14.64), (0.64, 14.85), (0.52, 15.07), (0.45, 15.3), (0.41, 15.57)], [(0.77, 14.64), (0.89, 14.84), (1.02, 15.03), (1.09, 15.25), (1.1, 15.51), (1.07, 15.95)],
    [(-0.35, 15.61), (-0.42, 15.82), (-0.49, 16.04), (-0.59, 16.21), (-0.75, 16.45)], [(-0.31, 15.63), (-0.13, 15.57), (0.07, 15.55), (0.27, 15.58), (0.41, 15.67), (0.51, 15.82), (0.6, 15.98), (0.72, 16.17), (0.85, 16.3)],
    [(-0.27, 15.67), (-0.23, 15.9), (-0.1, 16.05), (0.11, 16.13), (0.25, 16.25), (0.32, 16.41), (0.36, 16.7)], [(0.67, 16.08), (0.6, 16.25), (0.55, 16.55)],
    [(-1.6, 8.93), (1.6, 8.93)], [(-1.6, 9.95), (1.6, 9.95)], [(-1.6, 11.01), (1.6, 11.01)])



def _star(b):
    """Pierced opening of the parapet: four points with hollow sides, wider than tall."""
    r = [(0.29 if k % 4 == 0 else 0.2) if k % 2 == 0 else 0.1 for k in range(8)]
    b.flat([(0, 0, 0.012)] + [(q * np.cos(k * np.pi / 4), q * np.sin(k * np.pi / 4), 0.012) for k, q in enumerate(r)], [(0, 1 + k, 1 + (k + 1) % 8) for k in range(8)], **matte(70, 68, 66))


def _drop(b):
    """Bracket under the eaves: a short bar on a wider foot."""
    for x, y0, y1, o in ((0.085, 0.1, 0.42, 0.1), (0.17, 0.0, 0.11, 0.14)):
        b.box((0, (y0 + y1) / 2, o / 2), (2 * x, y1 - y0, o), skip=("-z",), **TRIM)


def _knob(b):
    """End of a hood: a small moulded stone."""
    b.lathe([(0.0, -0.2), (0.05, -0.16), (0.075, -0.08), (0.13, -0.03), (0.13, 0.03), (0.0, 0.05)], sides=6, **TRIM)


STAR, DROP, KNOB = Stamp(_star), Stamp(_drop), Stamp(_knob)
GLOBE = Stamp(lambda b: b.lathe([(0.0, 0.0), (0.07, 0.01), (0.13, 0.13), (0.135, 0.2), (0.1, 0.3), (0.045, 0.37), (0.02, 0.44), (0.0, 0.45)], sides=8, color=(255, 236, 206), mat=LAMP, light=1.6, prog=WITH_LAMPS))


def _drip(f, shape, wide, out, spring):
    """Hood that keeps the rain off a pointed opening: only over the arch, its feet end in small stones."""
    f.hood(shape, wide, out, above=spring, **TRIM)
    x0, _, x1, _ = shape.bounds
    KNOB.press(f.d, f, [x0 - wide / 2, x1 + wide / 2], spring, out - 0.09)


def _loft(f, rings, **look):
    """Sides of an opening that narrows inwards. rings: (shape, how far out), from the wall to the glass, all with as many corners."""
    q = [np.asarray(shapely.geometry.polygon.orient(g).exterior.coords)[:-1] for g, _ in rings]
    for (a, c), (o0, o1) in zip(zip(q, q[1:]), zip([o for _, o in rings], [o for _, o in rings][1:])):
        a1, c1 = np.roll(a, -1, 0), np.roll(c, -1, 0)
        quads(f.b, np.stack([f.at(a[:, 0], a[:, 1], o0), f.at(a1[:, 0], a1[:, 1], o0), f.at(c1[:, 0], c1[:, 1], o1), f.at(c[:, 0], c[:, 1], o1)], 1), ao=0.8, **look)


def _fork(m, half, foot, y0, y1, y2):
    """A bar that rises from foot to y0 and parts like a Y; its arms bend outwards as the arch does and meet it at y2."""
    k = np.linspace(0, 1, 6)
    arms = [[(m + e * half * t * t, y0 + 2 * t * (1 - t) * (y1 - y0) + t * t * (y2 - y0)) for t in k] for e in (-1, 1)]
    return [[(m, foot), (m, y0 + 0.02)], *arms]


def _bars(lines, wide, glass, frame=0.06):
    """Bars and the frame of a window as one shape."""
    bars = shapely.union_all([shapely.LineString(q).buffer(wide / 2, cap_style="flat", join_style="mitre") for q in lines])
    return bars.union(glass.difference(glass.buffer(-frame, join_style="mitre"))).intersection(glass)


def _rough(f, s0, s1, h0, out, top=FOOT):
    """Rock-faced stones of the foot with a moulding on top; from near every stone breaks forward in its own way."""
    rock = tone(WALL, 0.93)
    f.blocks([(s0, s1, h0 - 1.2, top)], out, -0.1, faces="flr", **rock)
    f.blocks([(s0 - 0.04, s1 + 0.04, top, top + 0.1)], out + 0.07, -0.1, faces="flrtb", **TRIM)
    quads(f.b, [[f.at(s0 - 0.04, top + 0.1, out + 0.07), f.at(s1 + 0.04, top + 0.1, out + 0.07), f.at(s1 + 0.04, top + 0.24, out - 0.12), f.at(s0 - 0.04, top + 0.24, out - 0.12)]], **TRIM)
    if s1 - s0 < 0.3 or top - h0 < 0.3:
        return
    rng = np.random.default_rng(int(1000 * abs(f.a[0]) + 7 * abs(f.a[1]) + 100 * s0))
    rows = max(1, int(round((top - h0) / 0.42)))
    n = max(1, int(round((s1 - s0) / 0.85)))
    p = []
    for k in range(rows):
        y0, y1 = h0 + (top - h0) * k / rows + 0.012, h0 + (top - h0) * (k + 1) / rows - 0.012
        cuts = np.linspace(s0, s1, n + 1) if k % 2 == 0 or n < 2 else np.array([s0, *(s0 + (np.arange(n) + 0.5) * (s1 - s0) / n), s1])
        for x0, x1 in zip(cuts, cuts[1:]):
            x0, x1, w = x0 + 0.012, x1 - 0.012, x1 - x0
            a, c, e, g = (x0, y0, 0.004), (x1, y0, 0.004), (x1, y1, 0.004), (x0, y1, 0.004)
            i, j = [(x0 + w * (q + rng.uniform(-0.1, 0.1)), y0 + (y1 - y0) * rng.uniform(0.3, 0.7), rng.uniform(0.03, 0.085)) for q in (0.3, 0.7)]
            p += [a, c, j, a, j, i, c, e, j, e, g, i, e, i, j, g, a, i]
    p = np.array(p)
    v = f.at(p[:, 0], p[:, 1], out + p[:, 2]).reshape(-1, 3, 3)
    m = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    m /= np.linalg.norm(m, axis=1, keepdims=True)
    f.d.add(v.reshape(-1, 3), np.repeat(m, 3, 0), np.arange(len(p)).reshape(-1, 3), uv=p[:, :2] - [min(s0, 0), min(h0, 0)], **rock)


def _weather(g, h, o0, o1):
    """Where a buttress draws in: two small stone slopes, one above the other."""
    m = (o0 + o1) / 2
    a, c = -0.03, g.L + 0.03
    g.blocks([(0, g.L, h, h + 0.47)], m, 0.0, faces="flr", **WALL)
    for y, q, r in ((h, o0 + 0.06, m), (h + 0.47, m + 0.06, o1)):
        g.blocks([(a, c, y - 0.08, y)], q, 0.0, faces="flrb", **TRIM)
        quads(g.b, [[g.at(a, y, q), g.at(c, y, q), g.at(c, y + 0.45, r), g.at(a, y + 0.45, r)]], **TRIM)
        for s, turn in ((a, False), (c, True)):
            tri = [g.at(s, y, r), g.at(s, y, q), g.at(s, y + 0.45, r)]
            g.b.flat(tri[::-1] if turn else tri, [(0, 1, 2)], **TRIM)


def _flight(p, f, m, floor, first, tread, half, wall_end, lamps=False, broad=None):
    """Steps between two walls that swing outwards and end in pedestals.

    first: depth of the landing; half: half the width of the landing and of every step below it; broad: half the width of the
    lowest step where it runs on in front of the pedestals.
    """
    b, n = p.b, len(half)
    ground = f.low(m, first + tread * n + 0.2)
    rise = (floor - ground) / n
    out = first + tread * np.arange(n)
    wide = np.array(half, float)
    if broad:
        wide[-1] = broad
    y = floor - rise * np.arange(n)
    f.blocks([(m - w, m + w, ground - 1.2, h) for w, h in zip(wide, y)], out, -0.6, faces="flrt", **STEP)
    f.blocks([(m - w, m + w, h - 0.045, h) for w, h in zip(wide, y)], out + 0.025, out, faces="flrtb", fine=True, **STEP)
    # The walls: steep at the door, level where they meet the pedestal.
    end = out[-2] if broad else out[-1]
    k = np.linspace(0, 1, 9)
    o = -0.05 + (end - 0.75 + 0.05) * k
    x = wall_end[0] + (wall_end[1] - 0.45 - wall_end[0]) * k**1.6
    top = floor + 0.42 - (floor + 0.42 - wall_end[2]) * (1 - (1 - k) ** 1.7)
    for e in (-1, 1):
        I, O = m + e * x, m + e * (x + 0.36)
        for s, turn in ((I, e < 0), (O, e > 0)):
            q = [np.stack([f.at(s[i], ground - 1, o[i]), f.at(s[i + 1], ground - 1, o[i + 1]), f.at(s[i + 1], top[i + 1], o[i + 1]), f.at(s[i], top[i], o[i])]) for i in range(len(k) - 1)]
            quads(b, [r[::-1] for r in q] if turn else q, **WALL)
        lo, hi = (I - 0.03, O + 0.03) if e > 0 else (O - 0.03, I + 0.03)
        quads(b, [[f.at(lo[i + 1], top[i + 1] + 0.06, o[i + 1]), f.at(hi[i + 1], top[i + 1] + 0.06, o[i + 1]), f.at(hi[i], top[i] + 0.06, o[i]), f.at(lo[i], top[i] + 0.06, o[i])] for i in range(len(k) - 1)], **TRIM)
        for s, turn in ((lo, True), (hi, False)):  # edge of the coping
            q = [[f.at(s[i], top[i] - 0.03, o[i]), f.at(s[i], top[i] + 0.06, o[i]), f.at(s[i + 1], top[i + 1] + 0.06, o[i + 1]), f.at(s[i + 1], top[i + 1] - 0.03, o[i + 1])] for i in range(len(k) - 1)]
            quads(p.d, q if not turn else [r[::-1] for r in q], **TRIM)
        c = m + e * wall_end[1]
        f.blocks([(c - 0.47, c + 0.47, ground - 1, wall_end[2] - 0.08)], end + 0.06, end - 0.86, faces="flrt", **WALL)
        f.blocks([(c - 0.53, c + 0.53, wall_end[2] - 0.08, wall_end[2] + 0.04)], end + 0.12, end - 0.92, faces="flrtb", **TRIM)
        if lamps:
            _standard(p, f, c, end - 0.4, wall_end[2] + 0.04)
    return ground


def _standard(p, f, s, out, y):
    """Iron lamp standard: one urn-shaped globe among three lower ones on curved arms."""
    d, q = p.d, f.plan(s, out)
    d.lathe([(0.23, 0.0), (0.23, 0.05), (0.13, 0.14), (0.1, 0.26), (0.055, 0.36), (0.042, 1.36), (0.07, 1.4), (0.045, 1.46), (0.045, 1.8), (0.09, 1.93), (0.0, 1.94)], center=up(q, y), sides=8, **IRON)
    for a in (np.pi / 2, np.pi * 7 / 6, np.pi * 11 / 6):
        t = np.array([np.cos(a), np.sin(a)])
        at = lambda r, h: up((q[0] + r * t[0], q[1] + r * t[1]), y + h)
        d.tube([at(0.03, 1.42), at(0.16, 1.44), at(0.27, 1.56), at(0.29, 1.78)], 0.022, sides=5, caps=False, **IRON)
        d.lathe([(0.03, 1.74), (0.085, 1.84), (0.0, 1.85)], center=at(0.29, 0.0), sides=6, **IRON)
        GLOBE.press(d, p.face((q[0] + 0.29 * t[0], q[1] + 0.29 * t[1]), (q[0] + 0.29 * t[0] + 1, q[1] + 0.29 * t[1])), 0.0, y + 1.84)
    GLOBE.press(d, p.face(q, (q[0] + 1, q[1])), 0.0, y + 1.93)


def _tower(p, c, r, door):
    """Eight sides with a stepped rib at every corner. door: direction of the side with the small entrance."""
    b = p.b
    ring = ngon(c, r, 8, np.pi / 8)
    for f in p.faces(ring):
        behind = f.o[1] > 0.5 and f.o[0] * (c[0] - AXIS) < 1  # against the nave
        entrance = np.dot(f.o, door) > 0.95
        m, w = f.L / 2, f.L
        g = f.lowest(0, w)
        # Every opening lies at the back of a splay with a hood round it: (glass, edge in the wall).
        eye = lambda a, y0, y1: shapely.Polygon([(m + x * a, y0 + y * (y1 - y0)) for x, y in ((-1, 0), (1, 0), (0.86, 0.39), (0.48, 0.77), (0, 1), (-0.48, 0.77), (-0.86, 0.39))])
        gem = lambda a, h: shapely.Polygon([(m, 17.25 - h), (m + a, 17.25), (m, 17.25 + h), (m - a, 17.25)])
        bell = gothic(m, 1.0, 20.76, 23.8, 0.95, 5), gothic(m, 1.3, 20.72, 24.0, 1.1, 5)
        low = gothic(m, 1.3, 4.45, 9.02, 1.65, 6), gothic(m, 1.62, 4.36, 9.24, 1.8, 6)
        leaf = gothic(m, 1.45, 2.13, 5.9, 0.98, 6), gothic(m, 1.78, 2.13, 6.1, 1.14, 6)
        round_, stone_ = (eye(0.76, 11.87, 13.1), eye(0.94, 11.79, 13.33)), (gem(0.68, 1.0), gem(0.86, 1.25))
        holes = [bell] if behind else [bell, stone_, round_, leaf if entrance else low]
        f.cut([k for _, k in holes], 12 if behind else -1.5, 25.6, 0.0, **WALL)
        if f.o[1] > 0.9:  # the side against the nave is wider than what the nave hides
            f.wall(0, w, -1.5, 12, **WALL)
        for k, edge in holes:
            _loft(f, [(edge, 0.0), (k, -0.17), (k, -0.32)], **TRIM)
        f.sheet(bell[0], -0.3, **matte(84, 82, 79))
        f.blocks([(m - 0.5, m + 0.5, y, y + 0.045) for y in np.arange(20.85, 23.75, 0.13)], -0.16, -0.3, faces="ftb", fine=True, **matte(168, 164, 156))
        _drip(f, bell[1], 0.1, 0.13, 22.95)
        f.blocks([(m - 0.72, m + 0.72, 20.56, 20.72)], 0.12, -0.3, **TRIM)
        if not behind:
            f.sheet(stone_[0], -0.3, **PLAIN)
            f.sheet(_bars([[(m - 0.36 * e, 17.25 - 0.525), (m + 0.36 * e, 17.25 + 0.525)] for e in (-1, 1)], 0.06, stone_[0]), -0.22, -0.3, **TRIM)
            roof_ = stone_[1].buffer(0.1, join_style="mitre").difference(stone_[1]).intersection(shapely.box(m - 2, 17.25, m + 2, 19))
            f.sheet(roof_, 0.13, 0.0, **TRIM)
            KNOB.press(p.d, f, [m - 0.92, m + 0.92], 17.22, 0.05)
            f.sheet(round_[0], -0.3, **PLAIN)
            f.sheet(_bars(_fork(m, 0.38, 11.8, 12.1, 12.55, 12.86), 0.055, round_[0]), -0.22, -0.3, fine=True, **TRIM)
            _drip(f, round_[1], 0.1, 0.13, 11.85)
        if entrance:
            f.sheet(leaf[0], -0.3, **DOOR)
            f.blocks([(m - 0.75, m + 0.75, 4.84, 4.96)], -0.24, -0.3, **DOOR)
            f.blocks([(m + x - 0.13, m + x + 0.13, y0, y1) for x in (-0.44, 0, 0.44) for y0, y1 in ((2.3, 3.0), (3.15, 4.7))], -0.275, -0.3, fine=True, **tone(DOOR, 1.25))
            _drip(f, leaf[1], 0.11, 0.12, 4.9)
            f.blocks([(m - 0.72, m - 0.68, 3.1, 3.5)], -0.2, -0.27, fine=True, color=(190, 186, 176), mat=METAL)
            _flight(p, f, m, 2.13, 0.5, 0.28, [0.8, 0.82, 0.92, 1.1, 1.35, 1.65], (0.86, 2.0, 1.88))
            q = m - 0.98
            railing(p.d, [(*f.plan(q, 0.15), 2.13), (*f.plan(q - 0.25, 1.1), 1.62), (*f.plan(q - 0.85, 1.95), 1.12)], 0.88, 0.9, "bars", IRON["color"])
        elif not behind:
            f.sheet(low[0], -0.3, **PLAIN)
            # Two lights under small ogees, and above them the bar between them forks to both sides of the arch.
            lines = _fork(m, 0.4, 4.4, 7.3, 8.0, 8.42) + [[(m - 0.7, 6.16), (m + 0.7, 6.16)]]
            lines += [[(m + e * 0.68, 7.13), (m + e * 0.55, 7.19), (m + e * 0.43, 7.28), (m + e * 0.33, 7.42), (m + e * 0.23, 7.28), (m + e * 0.11, 7.19), (m, 7.13)] for e in (-1, 1)]
            f.sheet(_bars(lines, 0.075, low[0]), -0.2, -0.3, **TRIM)
            _drip(f, low[1], 0.11, 0.13, 7.45)
            f.blocks([(m - 1.02, m + 1.02, 4.1, 4.22)], 0.16, 0.0, faces="flrtb", **TRIM)
            quads(b, [[f.at(m - 1.02, 4.22, 0.16), f.at(m + 1.02, 4.22, 0.16), f.at(m + 0.81, 4.37, 0.0), f.at(m - 0.81, 4.37, 0.0)]], **TRIM)
        # The rough foot, open where the steps come out.
        for s0, s1 in ((0.36, m - 0.84), (m + 0.84, w - 0.36)) if entrance else () if behind else ((0.36, w - 0.36),):
            _rough(f, s0, s1, g, 0.12)
        # Parapet: on every side a pointed merlon with three blind lancets, between the square tops of the ribs.
        top = shapely.Polygon([(0, 25.6), (w, 25.6), (w, 26.85), (w * 0.75, 26.85), (w * 0.5, 28.0), (w * 0.25, 26.85), (0, 26.85)])
        f.sheet(top, 0.1, -0.28, **TRIM)
        flatten(b, top, lambda q: f.at(q[:, 0], q[:, 1], -0.28), -f.away, True, **TRIM)
        f.sheet(gothic(m, 0.44, 25.9, 27.1, steps=3), 0.115, fine=True, **tone(WALL, 0.7))
        for x in (w * 0.22, w * 0.78):
            f.sheet(gothic(x, 0.22, 25.9, 26.55, steps=2), 0.115, fine=True, **tone(WALL, 0.7))
        f.run([(0, 0), (0.16, 0.1), (0.16, 0.2), (0.44, 0.34), (0.44, 0.5), (0.1, 0.62)], 25.08, **TRIM)
    for q in ring:
        o = np.subtract(q, c) / r
        t = np.array([-o[1], o[0]]) * 0.39
        if o[1] > 0.8 and o[0] * (c[0] - AXIS) < 0:
            continue
        g = p.face(np.array(q) - t, np.array(q) + t)
        tiers = ((-1.5, 4.0, 0.7), (4.0, 13.0, 0.5), (13.0, 19.75, 0.35), (19.75, 25.3, 0.2))
        for (h0, h1, out), above in zip(tiers, (*[k[2] for k in tiers[1:]], None)):
            g.blocks([(0, g.L, h0, h1)], out, -0.3, faces="flr", **WALL)
            if above is not None:
                _weather(g, h1, out, above)
        _rough(g, 0, g.L, g.lowest(0, g.L), 0.79)
        g.blocks([(0.02, g.L - 0.02, 25.6, 27.7)], 0.18, -0.3, faces="flrti", **TRIM)
    lid(b, ring, 26.6, **matte(120, 116, 110))


def _front(p):
    """Between the towers: the door, the great window, a row of niches and a pierced parapet, all held by two slim shafts."""
    b, d = p.b, p.d
    S = p.face((-14.9, FRONT), (-1.6, FRONT))
    L, m = S.L, MIDDLE + 14.9
    foot, floor = S.lowest(0, L) - 1, 2.15
    # The storey of the door stands a little forward. Its arch is flat and pointed; a broad plain band and a roll go round it.
    F = S.sub(0, L, 0.25)
    k = np.linspace(0, 1, 7)[1:-1, None]

    def arch(a, spring, r, low):
        """Four-centred arch: round at the sides, almost straight up to the point."""
        pts = np.array([(a, 0), (a, 0.7 * r), (0.4 * a, r - 0.24 * a), (0, r)])
        side = (1 - k) ** 3 * pts[0] + 3 * k * (1 - k) ** 2 * pts[1] + 3 * k**2 * (1 - k) * pts[2] + k**3 * pts[3] + [0, spring]
        return shapely.Polygon([(m - a, low), (m + a, low), (m + a, spring), *(side + [m, 0]), (m, spring + r), *(side[::-1] * [-1, 1] + [m, 0]), (m - a, spring)])

    door, band = arch(1.62, 5.2, 1.58, floor), arch(1.92, 5.3, 1.75, floor)
    F.cut([band], foot, 7.92, 0.0, **WALL)
    _loft(F, [(band, 0.0), (door, -0.22), (door, -0.8)], **TRIM)
    F.hood(band, 0.17, 0.17, above=5.45, **TRIM)
    KNOB.press(d, F, [m - 2.0, m + 2.0], 5.45, 0.09)
    F.sheet(door, -0.78, **DOOR)
    F.blocks([(m - 1.62, m + 1.62, 5.05, 5.22)], -0.64, -0.78, **DOOR)
    lift = tone(DOOR, 1.25)
    F.blocks([(m + x - 0.2, m + x + 0.2, 5.36, 6.55 - 0.62 * abs(x)) for x in (-1.12, -0.62, -0.2, 0.2, 0.62, 1.12)], -0.75, -0.78, fine=True, **lift)
    F.blocks([(m - 0.03, m + 0.03, floor, 5.05)], -0.72, -0.78, **DOOR)
    F.blocks([(m + e * x - 0.17, m + e * x + 0.17, y0, y1) for e in (-1, 1) for x in (0.32, 0.8, 1.28) for y0, y1 in ((floor + 0.2, floor + 0.95), (floor + 1.1, 4.9))], -0.75, -0.78, fine=True, **lift)
    F.blocks([(m + x, m + x + 0.05, floor + 0.95, floor + 1.45) for x in (-0.14, 0.09)], -0.68, -0.75, fine=True, color=(190, 186, 176), mat=METAL)
    S.run([(0.25, 0), (0.42, 0.09), (0.42, 0.2), (0.05, 0.36)], 7.9, caps=False, **TRIM)
    # Wall with the window and the niches cut into it. The window lies at the back of a broad splay.
    great, splay = gothic(m, 3.1, 8.34, 16.95, 2.95, 9), gothic(m, 3.6, 8.2, 17.2, 3.15, 9)
    niches = [(x, 0.6, 19.12) for x in (-5.82, -4.8, -3.77, -1.8, 1.8, 3.77, 4.8, 5.82)] + [(0.0, 0.7, 19.17), (-0.9, 0.36, 18.85), (0.9, 0.36, 18.85)]
    holes = [gothic(m + x, w, 17.93 if w < 0.5 else 17.55, top, steps=4) for x, w, top in niches]
    S.cut([splay], 7.9, 17.5, 0.0, **WALL)
    S.cut(holes, 17.5, 19.35, 0.32, reveal=TRIM, **WALL)
    _loft(S, [(splay, 0.0), (great, -0.24), (great, -0.55)], **TRIM)
    stained(S, m, 3.1, 8.34, 16.95, -0.54, 4, 2.95, 0.012)
    bars = shapely.union_all([shapely.LineString([(m + x, y) for x, y in q]).buffer(0.032 if i > len(BARS) - 4 else 0.055, cap_style="flat", join_style="mitre") for i, q in enumerate(BARS)])
    S.sheet(bars.intersection(great).simplify(0.008), -0.4, -0.53, **TRIM)
    S.hood(splay, 0.15, 0.17, above=14.25, **TRIM)
    KNOB.press(d, S, [m - 1.88, m + 1.88], 14.25, 0.09)
    S.wall(0.3, L - 0.3, 17.5, 19.3, -0.3, **tone(WALL, 0.92))
    for (x, w, top), q in zip(niches, holes):
        S.hood(q, 0.1, 0.1, above=18.3 if w > 0.5 else 18.28, fine=True, **TRIM)
        if w < 0.5:  # a bracket for a small figure
            S.blocks([(m + x - 0.24, m + x + 0.24, 17.8, 17.9), (m + x - 0.07, m + x + 0.07, 17.55, 17.8)], [0.14, 0.09], 0.0, fine=True, **TRIM)
    KNOB.press(d, S, [m + x for x in (-6.3, -5.31, -4.28, -3.28, 3.28, 4.28, 5.31, 6.3, -2.2, -1.25, -0.52, 0.52, 1.25, 2.2)], 18.32, 0.05, 0.55)
    for e in (-1, 1):
        S.sheet(trefoiled(m + e * 4.42, 11.68, 13.98, 13.28, 0.53, 0.14, 0.13), 0.09, 0.0, **GILT)
    # Pierced parapet on a wall as thick as a man is wide.
    S.wall(0, L, 19.35, 20.7, **WALL)
    S.run([(0, 0), (0.17, 0.07), (0.17, 0.17), (0, 0.26)], 19.27, caps=False, **TRIM)
    S.blocks([(0, L, 20.36, 20.46)], 0.1, 0.0, faces="ftb", **TRIM)
    S.blocks([(0, L, 20.52, 20.72)], 0.17, -0.85, faces="ftbi", **TRIM)
    STAR.press(d, S, [m + x for x in (-5.72, -4.74, -3.76, -1.83, -0.82, 0.82, 1.83, 3.76, 4.74, 5.72)], 20.03, 0.0)
    p.face((-1.6, FRONT + 0.72), (-14.9, FRONT + 0.72)).wall(0, L, 15.0, 20.7, **tone(WALL, 0.92))
    for s in (m - 2.695, m + 2.695):
        c = S.plan(s, 0.04)
        for r, h0, h1 in ((0.6, foot, 7.95), (0.52, 7.95, 17.5), (0.44, 17.5, 21.1)):
            prism(b, c, r, h0, h1, **WALL)
        for r, h, t in ((0.72, 7.9, 0.3), (0.6, 17.4, 0.22)):  # the string course and a roll go round the shaft
            spindle(b, c, [(r - 0.18, h - 0.08), (r, h), (r, h + t * 0.5), (r - 0.18, h + t)], **TRIM)
        for k_ in range(8):  # small gables round the foot of the spirelet
            a = np.pi / 4 * k_ + np.array([-1, 1, 0]) * np.pi / 8
            q = [up((c[0] + r * np.cos(t), c[1] + r * np.sin(t)), h) for t, r, h in zip(a, (0.7, 0.7, 0.56), (21.12, 21.12, 22.02))]
            b.flat(q, [(0, 1, 2)], **TRIM)
            i = [up((c[0] + r * np.cos(t), c[1] + r * np.sin(t)), h) for t, r, h in zip(a * 0.55 + a[2] * 0.45, (0.672, 0.672, 0.63), (21.2, 21.2, 21.7))]
            d.flat(i, [(0, 1, 2)], **tone(TRIM, 0.72))
        spindle(b, c, [(0.4, 20.95), (0.7, 21.12), (0.55, 21.3), (0.17, 23.4), (0.2, 23.45), (0.2, 23.53), (0.08, 23.6), (0.17, 23.76), (0, 23.97)], **TRIM)
    # Cross on a console with a shield.
    S.sheet(shapely.Polygon([(m, 19.9), (m + 0.13, 20.02), (m + 0.33, 20.62), (m + 0.33, 21.0), (m - 0.33, 21.0), (m - 0.33, 20.62), (m - 0.13, 20.02)]), 0.34, 0.0, **TRIM)
    S.sheet(trefoiled(m, 20.45, 20.93, 20.79, 0.12, 0.05, 0.04), 0.36, 0.34, fine=True, **TRIM)
    S.blocks([(m - 0.4, m + 0.4, 21.0, 21.15)], 0.42, -0.8, **TRIM)
    screen(p, S.sub(0, L, 0.02), trefoiled(m, 21.1, 23.86, 22.82, 1.02, 0.26, 0.24), 0.26, **TRIM)
    # Steps between curved walls, one rail on the axis of the door, a lamp standard on either pedestal.
    g = _flight(p, F, m, floor, 0.55, 0.29, [1.72, 1.74, 1.8, 1.92, 2.1, 2.3], (1.8, 2.68, 1.8), lamps=True, broad=3.55)
    railing(d, [(*F.plan(m + 0.36, -0.1), floor), (*F.plan(m + 0.36, 0.5), floor), (*F.plan(m + 0.36, 2.15), g + 0.1)], 0.88, 0.85, "bars", IRON["color"])
    for s0, s1 in ((0.0, m - 3.25), (m - 2.2, m - 2.12), (m + 2.12, m + 2.2), (m + 3.25, L)):
        _rough(F, s0, s1, F.lowest(s0, s1), 0.1)
    for s in (m - 2.695, m + 2.695):
        c = S.plan(s, 0.04)
        prism(b, c, 0.72, foot, FOOT, **tone(WALL, 0.93))
        spindle(b, c, [(0.72, FOOT), (0.8, FOOT + 0.02), (0.8, FOOT + 0.1), (0.6, FOOT + 0.24)], **TRIM)


def _ridge(b, profile, v0, v1, along="v", **look):
    """Roof with the same section everywhere. profile: [(place, height)...] across it, from low to high places."""
    pt = (lambda a, h, c: up((a, c), h)) if along == "v" else (lambda a, h, c: up((c, a), h))
    q = [[pt(*r, v0), pt(*s, v0), pt(*s, v1), pt(*r, v1)] for r, s in zip(profile, profile[1:])]
    return quads(b, q if along == "v" else [k[::-1] for k in q], **look)


def _window(f, c, w, h0, h1, rise, lights, spring, rails=(), band=0.24):
    """Traceried window at the back of a splay; returns the hole to cut for it."""
    g, splay = gothic(c, w, h0, h1, rise, 7), gothic(c, w + 2 * band, h0 - 0.12, h1 + band * 1.1, rise + band * 0.8, 7)
    _loft(f, [(splay, 0.0), (g, -0.2), (g, -0.42)], **TRIM)
    f.sheet(g, -0.4, **STAINED)
    f.sheet(tracery(c, w, h0, h1, lights, rise, 0.1, rails, 6).union(g.difference(g.buffer(-0.07, join_style="mitre"))), -0.3, -0.4, **TRIM)
    f.hood(splay, 0.14, 0.14, above=spring, **TRIM)
    KNOB.press(f.d, f, [c - w / 2 - band - 0.07, c + w / 2 + band + 0.07], spring, 0.06)
    f.blocks([(c - w / 2 - band - 0.1, c + w / 2 + band + 0.1, h0 - 0.28, h0 - 0.12)], 0.14, -0.05, **TRIM)
    return splay


def _eaves(f, s0, s1, brackets):
    """Under the gutter a row of drop brackets hangs over a string course."""
    f.run([(0, 0), (0.09, 0.05), (0.09, 0.13), (0, 0.18)], 14.36, s0, s1, caps=False, **TRIM)
    DROP.press(f.d, f, brackets, 14.95)
    f.run([(0, 0), (0.14, 0.12), (0.3, 0.2), (0.34, 0.34), (0.2, 0.36)], 15.5, s0, s1, caps=True, **TRIM)


def _transept(p, u0, u1, v0, v1, end):
    """Short arm with a stepped gable. end: -1 west, 1 east; u0 is where it leaves the nave, u1 the face of its gable."""
    b, mid = p.b, -0.6
    a, c = min(u0, u1), max(u0, u1)
    _ridge(b, [(v0 - 0.3, 15.82), (-2.8, 16.3)], a, c, "u", **SLATE)
    _ridge(b, [(1.4, 16.3), (v1 + 0.3, 15.82)], a, c, "u", **SLATE)
    far, near = (AXIS - 4.1, AXIS - 6.8) if end < 0 else (AXIS + 4.1, AXIS + 6.8)
    for v_, turn in ((-2.8, False), (1.4, True)):
        q = [up((u1, v_), 16.3), up((near, v_), 16.3), up((far, mid), 18.0), up((u1, mid), 18.0)]
        quads(b, [q if turn != (end < 0) else q[::-1]], **SLATE)
    f = p.face((u1, v1), (u1, v0)) if end < 0 else p.face((u1, v0), (u1, v1))
    s = v1 - mid if end < 0 else mid - v0
    L, g = f.L, f.lowest(0, f.L)
    glass = _window(f, s, 2.5, 5.65, 13.45, 2.7, 3, 10.9, (7.6, 9.4), 0.28)
    rose = shapely.Point(s, 15.88).buffer(0.44, quad_segs=5)
    f.cut([glass, rose], g - 1, 15.2 + 1.6, 0.25, reveal=TRIM, **WALL)
    f.sheet(rose, -0.24, **PLAIN)
    f.hood(rose, 0.13, 0.13, back=0.0, **TRIM)
    # The gable climbs to the cross in three steps with a coping on each; a raking course and small brackets lie below them.
    steps = [(0.0, 1.0, 19.2), (1.0, 1.5, 18.72), (1.5, 2.15, 17.62)]
    back = p.face(f.plan(L, -0.85), f.plan(0, -0.85))
    levels = [(s + e * q if e > 0 else s - r, s + e * r if e > 0 else s - q, h) for q, r, h in steps for e in (-1, 1)]
    levels += [(0.0, s - 2.15, 17.12), (s + 2.15, L, 17.12)]
    f.blocks([(q, r, 16.8, h) for q, r, h in levels], 0.0, -0.85, faces="flr", **WALL)
    back.blocks([(L - r, L - q, 15.8, h) for q, r, h in levels], 0.0, faces="f", **WALL)
    f.blocks([(0, L, 15.2, 17.0)], 0.0, -0.85, faces="lr", **WALL)
    f.blocks([(q - 0.06, r + 0.06, h - 0.02, h + 0.16) for q, r, h in levels], 0.1, -0.95, faces="flrtbi", **TRIM)
    for e in (-1, 1):
        b.beam(f.at(s + e * 0.45, 18.1, 0.05), f.at(s + e * 3.45, 15.0, 0.05), 0.12, 0.16, up=(0, 1, 0), caps=True, **TRIM)
    DROP.press(p.d, f, [s + e * x for e in (-1, 1) for x in (1.25, 1.9, 2.55)], [18.15, 17.05, 16.5] * 2)
    cross(b, tuple(f.at(s, 19.36, -0.42)), 1.2, TRIM, 0.62, 0.15, f.t)
    # Broad corner piers, drawn in once half way up.
    for q, r in ((0.0, 2.3), (L - 2.3, L)):
        r_ = min(r, s - 1.95) if q == 0 else r
        q_ = q if q == 0 else max(q, s + 1.95)
        f.blocks([(q_, r_, 9.2, 17.12)], 0.14, 0.0, faces="flr", **WALL)
        f.blocks([(q_, r_, g - 1, 9.0)], 0.4, 0.0, faces="flr", **WALL)
        f.blocks([(q_ - 0.03, r_ + 0.03, 8.95, 9.05)], 0.46, 0.0, faces="flrb", **TRIM)
        quads(b, [[f.at(q_ - 0.03, 9.05, 0.46), f.at(r_ + 0.03, 9.05, 0.46), f.at(r_ + 0.03, 9.6, 0.13), f.at(q_ - 0.03, 9.6, 0.13)]], **TRIM)
        _rough(f, q_, r_, g, 0.5)
    _rough(f, 2.3 if s > 4.25 else s - 1.95, max(L - 2.3, s + 1.95), g, 0.1)
    for h in (p.face((a, v0), (c, v0)), p.face((c, v1), (a, v1))):
        y = h.lowest(0, h.L)
        h.wall(0, h.L, y - 1, 15.85, **WALL)
        _eaves(h, 0.45 if h.o[1] * end < 0 else 0.0, h.L if h.o[1] * end < 0 else h.L - 0.45, h.row(0.88, 0.3, h.L - 0.1))
        _rough(h, 0, h.L, y, 0.1)
        s_ = h.L - 0.14 if (end < 0) == (h.o[1] < 0) else 0.14  # downpipe in the corner with the nave
        p.d.tube([h.at(s_, 15.6, 0.1), h.at(s_, 14.9, 0.1), h.at(s_, y, 0.1)], 0.06, sides=6, **paint(206, 200, 188))


def _body(p):
    """Nave with nearly flat aisle roofs, short transepts, the raised choir and its eight-sided end."""
    b = p.b
    u0, u1 = -18.3, 2.05
    _ridge(b, [(u0 - 0.34, 15.86), (-15.1, 16.2), (AXIS, 20.7), (-1.3, 16.2), (u1 + 0.34, 15.86)], FRONT + 0.7, 5.2, **SLATE)
    bays, piers = (-7.75, -13.0, -18.25, -23.5), (-10.4, -15.65, -20.9)
    for f, at in ((p.face((u0, -5.0), (u0, -25.4)), lambda v: -5.0 - v), (p.face((u1, -25.4), (u1, -5.0)), lambda v: v + 25.4)):
        g = f.lowest(0, f.L)
        f.cut([_window(f, at(v), 1.95, 4.6, 11.42, 2.35, 3, 9.35, (6.3, 8.0)) for v in bays], g - 1, 15.86, 0.0, **WALL)
        for v in piers:  # flat strips whose caps stand over the gutter
            s = at(v)
            f.blocks([(s - 0.39, s + 0.39, g - 1, 16.12)], 0.14, -0.4, faces="flr", **WALL)
            f.blocks([(s - 0.47, s + 0.47, 16.1, 16.42)], 0.24, -0.5, faces="flrtbi", **TRIM)
        edges = sorted([0.0, *[at(v) for v in piers], f.L])
        for q, r in zip(edges, edges[1:]):
            q, r = q + (0.39 if q > 0 else 0), r - (0.39 if r < f.L else 0)
            _eaves(f, q, r, q + (np.arange(4) + 0.5) * (r - q) / 4)
            _rough(f, q, r, g, 0.1)
        for v in piers:
            _rough(f, at(v) - 0.39, at(v) + 0.39, g, 0.24)
    _transept(p, u0, -22.85, -5.2, 4.0, -1)
    _transept(p, u1, 6.65, -5.2, 3.1, 1)
    # Ends of the aisles, the choir above them, and its end cut back at the corners under a small hipped roof.
    aisles = [(u0, 3.9), (u1, 3.9), (u1, 5.9), (0.9, 6.7), (-14.6, 6.8), (-16.8, 6.4), (-18.2, 5.4)]
    choir = [(-14.3, 5.2), (-2.0, 5.2), (-2.0, 8.0), (-14.1, 8.0)]
    end = [(-13.3, 7.9), (-2.7, 7.9), (-2.7, 9.8), (-4.1, 10.7), (-6.4, 11.15), (-10.0, 11.15), (-12.0, 10.7), (-13.2, 9.7)]
    for ring, y, top in ((aisles, 16.1, 16.85), (choir, 19.35, 19.55), (end, 19.5, 19.95)):
        for f in p.faces(ring):
            f.wall(0, f.L, -1.5, top, **WALL)
            f.blocks([(0, f.L, top - 0.18, top)], 0.12, 0.0, faces="ftb", **TRIM)
        roof(b, ring, y, top, 0.3, (138, 140, 148), WALL, TRIM)
    for f in p.faces(end)[2:]:
        if f.L > 1.5 and f.o[1] > 0.2:
            lancet(f, f.L / 2, 1.0 if f.L < 3 else 1.7, 9.6, 16.2, TRIM, STAINED, 1 if f.L < 3 else 2, hood=(0.18, 0.11), rails=(11.6, 13.4), steps=5)
    _ridge(b, [(-10.3, 19.4), (AXIS, 20.75), (-6.1, 19.4)], 5.2, 9.0, **SLATE)
    _ridge(b, [(-12.0, 19.7), (AXIS, 21.8), (-4.4, 19.7)], 8.9, 10.9, **SLATE)
    for v_, turn, h, w in ((10.9, True, 21.8, 3.8), (8.9, False, 21.8, 3.8), (5.2, False, 20.75, 2.1)):
        q = [up((AXIS - w, v_), 19.4 if w < 3 else 19.7), up((AXIS + w, v_), 19.4 if w < 3 else 19.7), up((AXIS, v_), h)]
        b.flat(q[::-1] if turn else q, [(0, 1, 2)], **WALL)
    house(b, rect(-24.9, 4.8, -13.4, 11.5), -1.5, 6.65, WALL, FLAT["color"], 0.5)
    house(b, rect(-2.6, 8.0, 1.4, 11.6), -1.5, 7.9, WALL, FLAT["color"], 0.4)
    house(b, [(-21.5, 11.4), (-9.0, 11.4), (-9.0, 21.0), (-17.5, 24.0)], -1.5, 4.4, WALL, FLAT["color"], 0.3)


def _score(b, start):
    """The stucco is scored in courses of forty centimetres, two thirds of what the shared stone has: pull its joints together."""
    for k in range(start, len(b.p)):
        n, c = b.n[k], b.c[k]
        on = (c[:, 3] == STONE) & (np.abs(n[:, 1]) < 0.2)
        if on.any():
            q = b.p[k]
            uv = np.stack([(q[:, 0] * n[:, 2] - q[:, 2] * n[:, 0]) * 1.5 + 72, q[:, 1] * 1.5 + 3], 1)
            b.uv[k] = np.where(on[:, None], uv, b.uv[k])


def stpeter(p):
    """Twin eight-sided towers, one great window with flowing tracery, and the friars' house with its three rows of arches."""
    s, start = np.sqrt(0.5), len(p.b.p)
    _tower(p, *TOWERS[0], (s, -s))
    _tower(p, *TOWERS[1], (-s, -s))
    _front(p)
    _body(p)
    _score(p.b, start)
    # The old iron fence goes round the corner with Third Street; it ends at the steps of the west tower.
    fence(p, [(-24.8, 4.6), (-24.8, -35.3), (-16.45, -35.3), (-15.75, -33.5)])
    q = p.face((-21.9, -33.5), (-20.8, -33.5))
    y = q.low(0.5, 0.0)
    q.blocks([(0.0, 0.06, y - 0.3, y + 2.4), (1.04, 1.1, y - 0.3, y + 2.4)], 0.03, -0.03, faces="flrt", fine=True, **paint(70, 70, 72))
    for g, turn in ((q, False), (p.face((-20.8, -33.5), (-21.9, -33.5)), True)):
        g.blocks([(0.0, 1.1, y + 0.9, y + 2.4)], 0.045, 0.03, faces="flrtb", fine=True, **paint(238, 238, 234))
        for words, h, cap in (("ST. PETER", 1.72, 0.13), ("CATHOLIC CHURCH", 1.52, 0.066)):
            g.text(words, 0.55, y + h, cap, 0.05, "cinzel", True, depth=0.004, color=from_photo(120, 40, 42), mat=PAINT)
    priory(p)
    p.place([(-22.0, -32.4), (5.5, -32.6), (5.5, -25.0), (6.9, -5.2), (6.9, 3.1), (2.3, 5.9), (-2.7, 9.8), (-6.4, 11.15), (-10.0, 11.15), (-24.9, 11.5), (-24.9, 4.8), (-23.1, 4.0), (-23.1, -5.2), (-19.2, -25.0)], 28)
    p.place((7.5, -33.0, 22.2, 33), 18, "St. Peter Priory", "Home of the Dominican friars who have served the parish since 1846.", "stpeter-priory", "Footprint and heights measured, front redrawn from photographs of 1979 and 2015")
