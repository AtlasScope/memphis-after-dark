"""St. Peter of 1852-55 and the friars' house beside it, on Adams Avenue.

Drawn after a photograph of 1979 in the National Register file. Its camera was worked out from the survey of 2017, so the
tracery, the arches and the courses stand where they really are; what no photograph shows is kept plain.
"""
import numpy as np
import shapely

from .churches import PLAIN, STAINED, stained
from .kit import *  # noqa: F403
from .site import rect

WALL, TRIM = stone(221, 214, 201), stone(232, 228, 218)  # stucco scored like stone, painted
HOUSE_, BACK = brick(222, 215, 202), brick(216, 208, 194)  # painted brick
SLATE, SHADE, COPPER = matte(82, 86, 98), matte(48, 48, 52), paint(120, 160, 144)
FLAT = matte(214, 212, 206)
TOWERS = ((-17.86, -28.3), 3.55), ((1.38, -28.6), 3.6)
AXIS = -8.2  # of the church, in its own axes
SASH = dict(frame=(232, 230, 222), use=FLATS, blinds=0.5)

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


def _trefoiled(m, foot, top, arm, half, bar, knob):
    """Cross whose arms end in trefoils."""
    ends = [((m, top), (0, 1)), ((m - half, arm), (-1, 0)), ((m + half, arm), (1, 0))]
    dots = [shapely.Point(x - knob * (0.2 * a + q * c), y - knob * (0.2 * c + q * a)).buffer(knob * 0.62, quad_segs=2) for (x, y), (a, c) in ends for q in (-0.85, 0.85)]
    dots += [shapely.Point(x + knob * 0.7 * a, y + knob * 0.7 * c).buffer(knob * 0.62, quad_segs=2) for (x, y), (a, c) in ends]
    return shapely.union_all([shapely.box(m - bar / 2, foot, m + bar / 2, top), shapely.box(m - half, arm - bar / 2, m + half, arm + bar / 2), *dots]).simplify(0.01)


def _brow(c, half, h0, h1):
    """Flat pointed arch: steep where it leaves its neighbour, almost level at the point."""
    k = np.linspace(0, 1, 7)
    x, y = 2 * k * (1 - k) * 0.75 * half + (1 - k) ** 2 * half, 2 * k * (1 - k) * 0.62 * (h1 - h0) + k**2 * (h1 - h0)
    side = np.stack([x, h0 + y], 1)
    return shapely.Polygon([(c - half, h0 - 0.2), (c + half, h0 - 0.2), *(side + [c, 0]), *(side[-2::-1] * [-1, 1] + [c, 0])])


def _star(b):
    """Pierced opening of the parapet: four points with hollow sides."""
    r = [0.27 if k % 2 == 0 else 0.115 for k in range(8)]
    b.flat([(0, 0, 0.012)] + [(q * np.cos(k * np.pi / 4), q * np.sin(k * np.pi / 4), 0.012) for k, q in enumerate(r)], [(0, 1 + k, 1 + (k + 1) % 8) for k in range(8)], **matte(70, 68, 66))


def _slot(b):
    """Cross with lobed ends cut through the parapet of the house."""
    g = _trefoiled(0.0, 0.0, 0.6, 0.42, 0.14, 0.115, 0.058)
    flatten(b, g.simplify(0.012), lambda q: np.stack([q[:, 0], q[:, 1], np.full(len(q), 0.012)], 1), np.array([0, 0, 1.0]), **matte(58, 56, 54))


def _corbel(b):
    """One arch of the corbel table under the top floor, as deep as the wall below it lies back."""
    r, deep = 0.185, 0.31
    round_ = [(-r * np.cos(a), 0.08 + r * np.sin(a)) for a in np.linspace(0, np.pi, 7)]
    out = [(-0.27, 0.1), (-0.235, 0.0), (-r, 0.0), *round_, (r, 0.0), (0.235, 0.0), (0.27, 0.1), (0.27, 0.5), (-0.27, 0.5)]
    flatten(b, shapely.Polygon(out), lambda q: np.stack([q[:, 0], q[:, 1], np.full(len(q), deep)], 1), np.array([0, 0, 1.0]), **TRIM)
    q = [(*k, deep) for k in out[:-2]]
    for a, c in zip(q, q[1:]):
        b.flat([(a[0], a[1], 0.0), (c[0], c[1], 0.0), c, a], [(0, 1, 2, 3)], **(TRIM | {"ao": 0.45}))
    b.flat([(-r, 0.0, 0.012), (r, 0.0, 0.012), *[(x, y, 0.012) for x, y in round_[::-1]]], [tuple(range(9))], **(TRIM | {"ao": 0.3}))


STAR, SLOT, CORBEL = Stamp(_star), Stamp(_slot), Stamp(_corbel)
GLOBE = Stamp(lambda b: b.lathe([(0.0, -0.15), (0.12, -0.08), (0.15, 0.02), (0.1, 0.13), (0.0, 0.17)], sides=8, color=(255, 232, 196), mat=LAMP, light=1.6, prog=WITH_LAMPS))


def _drip(f, shape, wide, out, spring):
    """Hood that keeps the rain off a pointed opening: only over the arch, with short returns at its feet."""
    f.hood(shape, wide, out, above=spring, **TRIM)
    x0, _, x1, _ = shape.bounds
    f.blocks([(x0 - wide - 0.12, x0 - 0.02, spring - 0.12, spring), (x1 + 0.02, x1 + wide + 0.12, spring - 0.12, spring)], out, 0.0, fine=True, **TRIM)


def _tower(p, c, r, door):
    """Eight sides with a stepped rib at every corner. door: direction of the side with the small entrance."""
    b = p.b
    ring = ngon(c, r, 8, np.pi / 8)
    for f in p.faces(ring):
        behind = f.o[1] > 0.5 and abs(f.o[0]) < 0.9
        m, w = f.L / 2, f.L
        bell, low = gothic(m, 1.05, 20.8, 24.0, 0.95, 5), gothic(m, 1.3, 4.1, 8.85, 1.2, 5)
        gem = shapely.Polygon([(m, 16.4), (m + 0.72, 17.5), (m, 18.6), (m - 0.72, 17.5)])
        eye = shapely.Polygon([(m + x * 0.71, y) for x, y in ((-1, 11.62), (1, 11.62), (0.86, 12.2), (0.48, 12.68), (0, 12.98), (-0.48, 12.68), (-0.86, 12.2))])
        f.cut([bell] if behind else [bell, low, gem, eye], 12 if behind else -1.5, 25.4, 0.32, reveal=TRIM, **WALL)
        f.sheet(bell, -0.3, **SHADE)
        f.blocks([(m - 0.52, m + 0.52, y, y + 0.06) for y in np.arange(20.95, 23.9, 0.2)], -0.12, -0.3, faces="ftb", fine=True, **matte(104, 102, 98))
        _drip(f, bell, 0.16, 0.16, 23.05)
        f.blocks([(m - 0.7, m + 0.7, 20.64, 20.8)], 0.12, -0.3, **TRIM)
        if not behind:
            f.sheet(gem, -0.3, **SHADE)
            f.hood(gem, 0.1, 0.07, **TRIM)
            f.sheet(eye, -0.3, **PLAIN)
            _drip(f, eye, 0.16, 0.16, 11.62)
            f.sheet(low, -0.3, **PLAIN)
            f.sheet(tracery(m, 1.3, 4.1, 8.85, 2, 1.2, 0.09, (5.6, 7.0), 5), -0.2, -0.3, **TRIM)
            _drip(f, low, 0.16, 0.16, 7.6)
            f.blocks([(m - 0.8, m + 0.8, 3.94, 4.1)], 0.12, -0.3, **TRIM)
        if np.dot(f.o, door) > 0.95:
            g = f.low(m, 1.0)
            f.sheet(gothic(m, 1.15, g, 3.15, 0.8, 4), 0.03, **paint(66, 48, 38))
            f.hood(gothic(m, 1.15, g, 3.15, 0.8, 4), 0.18, 0.14, above=g, **TRIM)
            f.blocks([(m - 0.85 - 0.1 * k, m + 0.85 + 0.1 * k, g - 1, g + 0.36 - 0.17 * k) for k in range(2)], [0.7, 1.05], 0.0, faces="flrt", **stone(186, 180, 168))
        # Parapet: on every side a pointed merlon with three blind lancets, between the square tops of the ribs.
        top = shapely.Polygon([(0, 25.4), (w, 25.4), (w, 26.75), (w * 0.75, 26.75), (w * 0.5, 27.95), (w * 0.25, 26.75), (0, 26.75)])
        f.sheet(top, 0.1, -0.28, **TRIM)
        flatten(b, top, lambda q: f.at(q[:, 0], q[:, 1], -0.28), -f.away, True, **TRIM)
        f.sheet(gothic(m, 0.44, 25.75, 27.0, steps=3), 0.115, fine=True, **SHADE)
        for x in (w * 0.22, w * 0.78):
            f.sheet(gothic(x, 0.22, 25.75, 26.45, steps=2), 0.115, fine=True, **SHADE)
        f.run([(0, 0), (0.16, 0.1), (0.16, 0.2), (0.44, 0.34), (0.44, 0.5), (0.1, 0.62)], 24.85, caps=False, **TRIM)
    for q in ring:
        o = np.subtract(q, c) / r
        t = np.array([-o[1], o[0]]) * 0.39
        if o[1] > 0.8:
            continue
        g = p.face(np.array(q) - t, np.array(q) + t)
        for h0, h1, out in ((-1.5, 4.0, 0.7), (4.0, 13.0, 0.5), (13.0, 19.9, 0.35), (19.9, 25.1, 0.2)):
            g.blocks([(0, g.L, h0, h1)], out, -0.3, faces="flr", **WALL)
            quads(b, [[g.at(-0.04, h1, out + 0.05), g.at(g.L + 0.04, h1, out + 0.05), g.at(g.L + 0.04, h1 + 0.55, out - 0.14), g.at(-0.04, h1 + 0.55, out - 0.14)]], **TRIM)
        g.blocks([(0.02, g.L - 0.02, 25.35, 27.6)], 0.18, -0.3, faces="flrt", **TRIM)
    lid(b, ring, 26.5, **matte(120, 116, 110))


def _front(p):
    """Between the towers: the door, the great window, a row of niches and a pierced parapet, all held by two slim piers."""
    b, d = p.b, p.d
    S = p.face((-14.9, -29.7), (-1.6, -29.7))
    L, m = S.L, AXIS + 14.9
    g, floor = S.low(m, 2.5), 1.55
    foot = S.lowest(0, L) - 1
    # The storey of the door stands a little forward.
    F = S.sub(0, L, 0.4)
    door = gothic(m, 3.5, floor, 6.5, 2.15, 8)
    F.cut([door], foot, 7.45, 1.0, reveal=TRIM, **WALL)
    F.hood(door, 0.4, 0.2, above=5.0, **TRIM)
    F.blocks([(m + e * 1.95 - 0.17, m + e * 1.95 + 0.17, 4.78, 5.04) for e in (-1, 1)], 0.28, 0.0, **TRIM)
    F.sheet(door, -1.0, **tone(TRIM, 0.96))
    F.blocks([(m - 1.75, m + 1.75, 4.78, 4.96)], -0.88, -1.0, **paint(74, 68, 62))
    F.blocks([(m + x - 0.012, m + x + 0.012, 4.98, 6.35 - 0.62 * abs(x)) for x in np.arange(-1.5, 1.6, 0.25)], -0.985, faces="f", fine=True, **matte(150, 146, 138))
    for e in (-1, 1):
        c = m + e * 0.84
        F.blocks([(c - 0.8, c + 0.8, floor, 4.76)], -0.93, -1.0, **paint(238, 236, 230))
        F.blocks([(c + x - 0.13, c + x + 0.13, floor + 1.25, 4.52) for x in (-0.44, 0, 0.44)], -0.92, faces="f", color=(38, 42, 48), mat=GLASS)
        F.blocks([(c + x - 0.15, c + x + 0.15, floor + 0.22, floor + 1.0) for x in (-0.44, 0, 0.44)], -0.915, faces="f", fine=True, **paint(214, 211, 204))
    S.run([(0.4, 0), (0.56, 0.1), (0.56, 0.22), (0.04, 0.55)], 7.3, caps=False, **TRIM)
    # Wall with the window and the niches cut into it.
    great = gothic(m, 3.1, 8.1, 16.95, 2.95, 9)
    niches = [(x, 0.6, 19.0) for x in (-5.7, -4.75, -3.72, -1.8, 1.8, 3.72, 4.75, 5.7)] + [(0.0, 0.68, 19.05), (-0.9, 0.36, 18.72), (0.9, 0.36, 18.72)]
    holes = [gothic(m + x, w, 17.5, top, steps=4) for x, w, top in niches]
    S.cut([great, *holes], 7.3, 19.3, 0.55, reveal=TRIM, **WALL)
    stained(S, m, 3.1, 8.1, 16.95, -0.54, 4, 2.95, 0.035)
    bars = shapely.union_all([shapely.LineString([(m + x, y) for x, y in q]).buffer(0.032 if i > len(BARS) - 4 else 0.055, cap_style="flat", join_style="mitre") for i, q in enumerate(BARS)])
    S.sheet(bars.intersection(great).simplify(0.008), -0.4, -0.53, **TRIM)
    S.hood(great, 0.36, 0.18, above=14.0, **TRIM)
    S.blocks([(m + e * 1.73 - 0.17, m + e * 1.73 + 0.17, 13.75, 14.04) for e in (-1, 1)], 0.26, 0.0, **TRIM)
    S.blocks([(m - 1.6, m + 1.6, 7.86, 8.1)], 0.1, -0.5, faces="ft", **TRIM)
    S.wall(0.3, L - 0.3, 17.4, 19.1, -0.3, **tone(WALL, 0.9))
    for (x, w, top), q in zip(niches, holes):
        S.hood(q, 0.1, 0.1, above=18.0 if w > 0.5 else 17.95, fine=True, **TRIM)
        if w < 0.5:
            S.sheet(q, -0.28, **SHADE)
    for e in (-1, 1):
        S.sheet(_trefoiled(m + e * 4.45, 11.6, 13.85, 13.3, 0.5, 0.12, 0.13), 0.012, **matte(64, 62, 60))
    # Pierced parapet on a wall a metre and a half thick.
    S.wall(0, L, 19.3, 20.7, **WALL)
    S.run([(0, 0), (0.18, 0.08), (0.18, 0.2), (0, 0.3)], 19.2, caps=False, **TRIM)
    S.blocks([(0, L, 20.38, 20.5)], 0.12, 0.0, faces="ftb", **TRIM)
    S.blocks([(0, L, 20.52, 20.7)], 0.2, -1.5, faces="ftb", **TRIM)
    STAR.press(d, S, [m + x for x in (-5.6, -4.56, -3.6, -1.72, -0.8, 0.8, 1.72, 3.6, 4.56, 5.6)], 19.95, 0.0)
    p.face((-1.6, -28.2), (-14.9, -28.2)).wall(0, L, 15.0, 20.7, **tone(WALL, 0.92))
    for s in (m - 2.75, m + 2.75):
        for h0, h1, o in ((foot, 7.45, 0.98), (7.45, 17.2, 0.76), (17.2, 21.3, 0.6)):
            S.blocks([(s - 0.25, s + 0.25, h0, h1)], o, -0.14 if h0 > 17 else 0.0, faces="flr", **WALL)
        S.blocks([(s - 0.31, s + 0.31, 17.12, 17.4), (s - 0.31, s + 0.31, 7.4, 7.75)], [0.86, 1.04], 0.0, **TRIM)
        c = S.plan(s, 0.22)
        for k in range(8):  # small gables round the foot of the spirelet
            a = np.pi / 4 * k + np.array([-1, 1, 0]) * np.pi / 8
            q = [up((c[0] + r * np.cos(t), c[1] + r * np.sin(t)), h) for t, r, h in zip(a, (0.64, 0.64, 0.54), (21.3, 21.3, 22.05))]
            b.flat(q, [(0, 1, 2)], **TRIM)
            i = [up((c[0] + r * np.cos(t), c[1] + r * np.sin(t)), h) for t, r, h in zip(a * 0.55 + a[2] * 0.45, (0.632, 0.632, 0.585), (21.34, 21.34, 21.78))]
            d.flat(i, [(0, 1, 2)], **SHADE)
        cone(b, c, [(0.3, 21.12), (0.64, 21.3), (0.52, 21.4), (0.09, 23.4), (0.15, 23.47), (0.05, 23.58), (0.13, 23.75), (0.0, 23.98)], 8, **TRIM)
    # Cross on a shield-shaped console.
    S.sheet(shapely.Polygon([(m, 19.62), (m + 0.44, 20.35), (m + 0.44, 21.1), (m - 0.44, 21.1), (m - 0.44, 20.35)]), 0.34, 0.0, **TRIM)
    S.blocks([(m - 0.52, m + 0.52, 21.1, 21.28)], 0.42, -1.3, **TRIM)
    screen(p, S.sub(0, L, -0.35), _trefoiled(m, 21.2, 23.8, 22.95, 0.78, 0.2, 0.17), 0.2, **TRIM)
    # Steps between white cheek walls, iron rails, two lamps with three globes each.
    n = 5
    F.blocks([(m - 1.95, m + 1.95, g - 1, floor - (floor - g) * k / n) for k in range(n)], [0.55 + 0.36 * k for k in range(n)], -1.0, faces="flrt", **stone(188, 182, 170))
    for e in (-1, 1):
        s = m + e * 2.15
        G = p.face(F.plan(s - 0.18 * e, 0.0), F.plan(s - 0.18 * e, 2.6)) if e < 0 else p.face(F.plan(s - 0.18 * e, 2.6), F.plan(s - 0.18 * e, 0.0))
        side = [(0, g - 1), (2.6, g - 1), (2.6, g + 0.45), (2.1, g + 0.5), (0, floor + 0.55)]
        q = side if e < 0 else [(2.6 - x, y) for x, y in side]
        screen(p, G.sub(0, G.L, 0.36), shapely.Polygon(q), 0.36, **TRIM)
        for a, c in zip(side[2:], side[3:]):
            t = [F.plan(s + 0.2, a[0]), F.plan(s + 0.2, c[0]), F.plan(s - 0.2, c[0]), F.plan(s - 0.2, a[0])]
            quads(b, [[up(t[0], a[1]), up(t[1], c[1]), up(t[2], c[1]), up(t[3], a[1])]], **TRIM)
        F.blocks([(s - 0.18, s + 0.18, g - 1, g + 0.45)], 2.6, 2.5, faces="f", **TRIM)
        railing(d, [(*F.plan(m + e * 1.8, 0.1), floor), (*F.plan(m + e * 1.8, 2.3), g + 0.08)], 0.92, 0.8, "bars", (32, 32, 34))
        q = F.plan(m + e * 3.1, 2.7)
        y = p.low(*q)
        d.tube([up(q, y), up(q, y + 0.5), up(q, y + 2.5)], [0.1, 0.06, 0.045], sides=6, **paint(34, 34, 36))
        for k, h in ((-0.42, 2.42), (0.0, 2.6), (0.42, 2.42)):
            d.beam(up((q[0] + k, q[1]), y + 2.2), up((q[0] + k, q[1]), y + h), 0.04, 0.04, up=(1, 0, 0), **paint(34, 34, 36))
            GLOBE.press(d, F, [m + e * 3.1 + k], y + h + 0.15, 2.7)
        d.beam(up((q[0] - 0.42, q[1]), y + 2.2), up((q[0] + 0.42, q[1]), y + 2.2), 0.04, 0.04, **paint(34, 34, 36))


def _ridge(b, profile, v0, v1, along="v", **look):
    """Roof with the same section everywhere. profile: [(place, height)...] across it, from low to high places."""
    pt = (lambda a, h, c: up((a, c), h)) if along == "v" else (lambda a, h, c: up((c, a), h))
    q = [[pt(*r, v0), pt(*s, v0), pt(*s, v1), pt(*r, v1)] for r, s in zip(profile, profile[1:])]
    return quads(b, q if along == "v" else [k[::-1] for k in q], **look)


def _body(p):
    """Nave with nearly flat aisle roofs, short transepts, the raised choir and its eight-sided end."""
    b = p.b
    u0, u1, eave = -18.55, 2.3, 15.9
    _ridge(b, [(u0 - 0.4, 15.85), (-15.1, 16.2), (AXIS, 20.7), (-1.3, 16.2), (u1 + 0.4, 15.85)], -28.3, 5.2, **SLATE)
    for f in (p.face((u0, -5.1), (u0, -25.4)), p.face((u1, -25.4), (u1, -5.1))):
        g = f.lowest(0, f.L)
        n, w = 4, f.L / 4
        f.wall(0, f.L, g - 1, eave, **WALL)
        for k in range(n):
            lancet(f, w * (k + 0.5), 1.9, 4.6, 12.6, TRIM, STAINED, 2, hood=(0.22, 0.12), bar=0.1, rails=(6.6, 8.6), steps=5)
        for k in range(n + 1):
            for h0, h1, o in ((g - 1, 5.2, 0.85), (5.2, 10.4, 0.68), (10.4, 15.0, 0.55)):
                f.blocks([(w * k - 0.36, w * k + 0.36, h0, h1)], o, 0.0, faces="flr", **WALL)
                quads(b, [[f.at(w * k - 0.4, h1, o + 0.04), f.at(w * k + 0.4, h1, o + 0.04), f.at(w * k + 0.4, h1 + 0.5, o - 0.2), f.at(w * k - 0.4, h1 + 0.5, o - 0.2)]], **TRIM)
            c = f.plan(w * k, 0.18)
            prism(b, c, 0.42, 15.3, 16.35, 4, turn=np.pi / 4, **TRIM)
            prism(b, c, 0.42, 16.35, 17.0, 4, top=0, turn=np.pi / 4, **TRIM)
        f.studs(f.row(0.7), 0.3, eave - 0.6, eave - 0.2, 0.2, 0.0, **TRIM)
        f.blocks([(0, f.L, eave - 0.2, eave + 0.02)], 0.32, 0.0, faces="ftb", **TRIM)
    # Transepts: level shoulders, a small steep roof along the middle, a gable with a cross.
    vm, v0, v1 = -0.85, -5.2, 4.0
    for a, c, end in ((-23.1, u0, -1), (u1, 6.9, 1)):
        v1 = 4.0 if end < 0 else 3.1
        _ridge(b, [(v0, 15.8), (-2.8, 16.3)], a, c, "u", **SLATE)
        _ridge(b, [(1.1, 16.3), (v1, 15.8)], a, c, "u", **SLATE)
        far, near = (AXIS - 4.1, AXIS - 6.8) if end < 0 else (AXIS + 4.1, AXIS + 6.8)
        x = a if end < 0 else c
        for v_, turn in ((-2.8, False), (1.1, True)):
            q = [up((x, v_), 16.3), up((near, v_), 16.3), up((far, vm), 18.0), up((x, vm), 18.0)]
            quads(b, [q[::-1] if turn != (end < 0) else q], **SLATE)
        f = p.face((a, v1), (a, v0)) if end < 0 else p.face((c, v0), (c, v1))
        at = lambda v_: (v1 - v_) if end < 0 else (v_ - v0)
        s, e_ = at(vm), 2.25
        head = shapely.Polygon([(0, -1.5), (f.L, -1.5), (f.L, 17.0), (s + e_, 17.0), (s, 19.3), (s - e_, 17.0), (0, 17.0)])
        screen(p, f, head, 0.5, **WALL)
        lancet(f, s, 2.6, 6.2, 13.8, TRIM, STAINED, 3, hood=(0.26, 0.14), bar=0.11, rails=(8.2, 10.0))
        for q in (0.4, f.L - 0.4):
            f.blocks([(q - 0.4, q + 0.4, -1.5, 14.6)], 0.5, 0.0, faces="flrt", **WALL)
            f.blocks([(q - 0.45, q + 0.45, 17.0, 17.3)], 0.12, -0.6, faces="flrtb", **TRIM)
        for q, r in ((0.8, s - e_), (s + e_, f.L - 0.8)):
            f.blocks([(q, r, 17.0, 17.14)], 0.1, -0.6, faces="flrtb", **TRIM)
        for e in (-1, 1):
            b.beam(f.at(s + e * e_, 17.05, -0.25), f.at(s, 19.4, -0.25), 0.72, 0.18, up=(0, 1, 0), **TRIM)
        cross(b, tuple(f.at(s, 19.35, -0.25)), 1.25, TRIM, 0.62, 0.14, f.t)
        for g in (p.face((a, v0), (c, v0)), p.face((c, v1), (a, v1))):
            g.wall(0, g.L, -1.5, 15.85, **WALL)
            g.blocks([(0, g.L, 15.7, 15.88)], 0.2, 0.0, faces="ftb", **TRIM)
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


def _house_front(p, S):
    """Three storeys of pointed arches towards Adams Avenue; s runs from the west corner."""
    b, d = p.b, p.d
    L = S.L
    foot = S.lowest(0, L) - 1
    # Corner piers step out downwards; between them the wall lies back.
    back, e0, e1 = -0.32, 1.02, L - 0.86
    for q, r in ((0.0, e0), (e1, L)):
        S.wall(q, r, 6.95, 10.6, **HOUSE_)
        for h0, h1, o in ((foot, 3.1, 0.62), (3.95, 6.2, 0.34)):
            S.blocks([(q, r, h0, h1)], o, back, faces="flr", **HOUSE_)
        for h, o0, o1 in ((3.1, 0.7, 0.34), (6.2, 0.42, 0.0)):
            quads(b, [[S.at(q, h, o0), S.at(r, h, o0), S.at(r, h + 0.82, o1), S.at(q, h + 0.82, o1)]], **TRIM)
            S.blocks([(q, r, h - 0.2, h)], o0, 0.0, faces="flrb", **TRIM)
            for x in (q, r):
                tri = [S.at(x, h, 0.0), S.at(x, h, o0), S.at(x, h + 0.82, o1), S.at(x, h + 0.82, 0.0)]
                b.flat(tri if x == r else tri[::-1], [(0, 1, 2, 3)], **TRIM)
        S.blocks([(q, r, 6.95, 10.6)], 0.0, back, faces="lr", **HOUSE_)
    B = S.sub(0, L, back)
    # Ground floor: four pointed windows and the porch, each arch on its own short column.
    c0 = [2.23, 4.33, 6.93, 9.55, 11.64]
    wide = [1.27, 1.27, 2.22, 1.27, 1.27]
    tops = [4.65, 4.65, 5.13, 4.65, 4.65]
    feet = [1.62, 1.62, 0.75, 1.62, 1.62]
    holes = []
    for c, w, top, h in zip(c0, wide, tops, feet):
        g = gothic(c, w, h, top, (top - 3.45) * 1.0, 6)
        holes.append(shapely.union_all([g, shapely.Polygon([(c - w / 2 - 0.13, h), (c + w / 2 + 0.13, h), (c + w / 2 + 0.02, 2.35), (c + w / 2, 3.0), (c - w / 2, 3.0), (c - w / 2 - 0.02, 2.35)])]))
    B.cut(holes, foot, 5.6, 0.5, e0, e1, reveal=TRIM, **HOUSE_)
    for i, (c, w, top, g) in enumerate(zip(c0, wide, tops, holes)):
        B.hood(gothic(c, w, 3.45, top, top - 3.45, 6), 0.42, 0.1, above=3.5, **TRIM)
        B.hood(gothic(c, w, 3.45, top, top - 3.45, 6), 0.09, 0.17, above=3.5, fine=True, **TRIM)
        B.hood(gothic(c, w + 0.7, 3.45, top + 0.38, top - 3.1, 6), 0.13, 0.27, above=4.25, **TRIM)
        for h0, h1, o in ((2.98, 3.14, 0.16), (3.24, 3.55, 0.22)):
            B.blocks([(q, r, h0, h1) for q, r in ((c - w / 2 - 0.43, c - w / 2 + 0.03), (c + w / 2 - 0.03, c + w / 2 + 0.43))], o, -0.42, **TRIM)
        if i != 2:
            B.pane(c - w / 2 - 0.1, c + w / 2 + 0.1, 1.62, 4.65, -0.46, (2, 2), bar=0.085, color=HOUSE_["color"], **SASH)
            quads(b, [[B.at(c - w / 2 - 0.2, 1.36, 0.1), B.at(c + w / 2 + 0.2, 1.36, 0.1), B.at(c + w / 2 + 0.12, 1.66, -0.44), B.at(c - w / 2 - 0.12, 1.66, -0.44)]], **TRIM)
            B.blocks([(c - w / 2 - 0.2, c + w / 2 + 0.2, 1.22, 1.36)], 0.1, 0.0, **TRIM)
    B.blocks([(c + e * (w / 2 + 0.42) - 0.11, c + e * (w / 2 + 0.42) + 0.11, 4.2, 4.38) for c, w in zip(c0, wide) for e in (-1, 1)], 0.31, 0.0, fine=True, **TRIM)
    c = c0[2]
    B.hollow(c - 1.24, c + 1.24, 0.75, 5.15, 2.0, "lrb", ao=0.5, **tone(HOUSE_, 0.8))
    I = B.sub(0, L, -2.0)
    I.wall(c - 1.3, c + 1.3, 0.75, 5.2, ao=0.3, **tone(HOUSE_, 0.7))
    I.sheet(gothic(c, 1.35, 0.77, 3.5, 0.95), 0.02, **paint(74, 50, 38))
    I.sheet(gothic(c, 0.8, 1.7, 3.1, 0.6), 0.03, color=(150, 120, 78), mat=GLASS, light=0.012, prog=WITH_LAMPS)
    I.hood(gothic(c, 1.35, 0.77, 3.5, 0.95), 0.16, 0.08, above=0.8, ao=0.35, **tone(TRIM, 0.8))
    g = B.low(c, 1.6)
    B.blocks([(c - 1.35 - 0.1 * k, c + 1.35 + 0.1 * k, g - 1, 0.75 - (0.75 - g) * k / 4) for k in range(4)], [0.4 + 0.34 * k for k in range(4)], -2.0, faces="flrt", **stone(186, 180, 168))
    # String course that climbs over the porch.
    line = [(e0, 5.6), (c - 1.62, 5.6), (c, 6.2), (c + 1.62, 5.6), (e1, 5.6)]
    for q, r in zip(line, line[1:]):
        for o, h0, h1 in ((0.16, 0.0, 0.14), (0.26, 0.14, 0.3)):
            quads(b, [[B.at(q[0], q[1] + h0, o), B.at(r[0], r[1] + h0, o), B.at(r[0], r[1] + h1, o), B.at(q[0], q[1] + h1, o)], [B.at(q[0], q[1] + h1, o), B.at(r[0], r[1] + h1, o), B.at(r[0], r[1] + h1 + 0.06, 0.0), B.at(q[0], q[1] + h1 + 0.06, 0.0)],
                      [B.at(q[0], q[1] + h0, 0.0), B.at(r[0], r[1] + h0, 0.0), B.at(r[0], r[1] + h0, o), B.at(q[0], q[1] + h0, o)]], ao=np.array([1.0, 1.0, 0.55]), **TRIM)
    # First floor: windows under flat arches between piers with a double moulding and a spreading foot.
    B.sheet(shapely.Polygon([(e0, 5.55), *[(x, y) for x, y in line[1:4]], (e1, 5.55), (e1, 5.95), (e0, 5.95)]).buffer(0), -0.01, **HOUSE_)
    c1, w1 = [2.19, 4.29, 6.9, 9.54, 11.58], [1.22, 1.22, 1.96, 1.22, 1.22]
    arcs = [arch_shape(q, w, 6.45, 9.42, 0.34, 6) for q, w in zip(c1, w1)]
    B.cut(arcs, 5.6, 10.0, 0.42, e0, e1, reveal=TRIM, **HOUSE_)
    for q, w, g in zip(c1, w1, arcs):
        B.pane(q - w / 2, q + w / 2, 6.45, 9.42, -0.4, (2, 2), bar=0.085 if w < 1.5 else 0.11, color=HOUSE_["color"], arch=0.23 if w < 1.5 else 0.15, **SASH)
        quads(b, [[B.at(q - w / 2, 6.3, 0.12), B.at(q + w / 2, 6.3, 0.12), B.at(q + w / 2, 6.55, -0.38), B.at(q - w / 2, 6.55, -0.38)]], **TRIM)
        n = 7
        for k in range(n):  # raised bricks fan out over the arch
            a = np.pi * (0.24 + 0.52 * k / (n - 1))
            x, y = q + np.cos(a) * w * 0.68, 9.02 + np.sin(a) * 0.78
            B.blocks([(x - 0.07, x + 0.07, y - 0.035, y + 0.035)], 0.05, 0.0, fine=True, **TRIM)
    edges = [e0, *[x for q, w in zip(c1, w1) for x in (q - w / 2, q + w / 2)], e1]
    piers = [(edges[k] + 0.03, edges[k + 1] - 0.03) for k in range(0, len(edges), 2)]
    for h0, h1, o in ((5.95, 6.25, 0.24), (6.25, 6.75, 0.16), (7.88, 8.05, 0.12), (8.12, 8.42, 0.2)):
        B.blocks([(q, r, h0, h1) for q, r in piers], o, 0.0, faces="flrtb", **TRIM)
    for h0, o0, o1 in ((6.75, 0.16, 0.04), (8.42, 0.2, 0.02)):
        for q, r in piers:
            quads(b, [[B.at(q, h0, o0), B.at(r, h0, o0), B.at(r, h0 + 0.24, o1), B.at(q, h0 + 0.24, o1)]], **TRIM)
    # Corbel table and the band on which the top floor stands.
    B.wall(e0, e1, 10.0, 10.6, **HOUSE_)
    n = 22
    CORBEL.press(d, B, e0 + (np.arange(n) + 0.5) * (e1 - e0) / n, 10.0, 0.0, 0.99)
    S.blocks([(0, L, 10.55, 10.72)], 0.08, back, faces="flrtb", **TRIM)
    S.blocks([(0, L, 10.72, 10.95)], 0.2, 0.0, faces="flrtb", **TRIM)


def _loggia(p, f, axes, niches, s0, s1, foot=10.95):
    """Top storey: deep pointed arches on columns that spread at the foot, under a parapet with cross-shaped slots.

    axes: (middle, width between columns) of the arches with windows; niches: the same for the narrow blind ones.
    """
    d = p.d
    holes, outer = [], []
    for c, w in (*axes, *niches):
        blind = (c, w) in niches
        a, top, spring = w / 2 - 0.19, 13.85 if blind else 14.32, 12.9 if blind else 12.8
        g = gothic(c, 2 * a, spring - 0.3, top, top - spring, 6)
        holes.append(shapely.union_all([g, shapely.Polygon([(c - a + 0.12, foot + 0.2), (c + a - 0.12, foot + 0.2), (c + a - 0.02, foot + 0.95), (c + a, spring), (c - a, spring), (c - a + 0.02, foot + 0.95)])]))
        outer.append(_brow(c, w / 2, 14.06, 14.34 if blind else 14.76))
    f.cut(holes, foot, 15.1, 0.5, s0, s1, reveal=TRIM, **HOUSE_)
    crowns = shapely.union_all([*outer, shapely.box(s0, 13.6, s1, 13.95)]).difference(shapely.union_all(holes)).intersection(shapely.box(s0, 13.55, s1, 15))
    f.sheet(crowns, 0.1, 0.0, **TRIM)
    # A roll over every arch; neighbours meet in a valley above the columns.
    inner_ = [_brow(c, w / 2 - 0.12, 13.98, 14.2 if (c, w) in niches else 14.6) for c, w in (*axes, *niches)]
    roll = shapely.union_all(outer).difference(shapely.union_all(inner_)).intersection(shapely.box(s0, 13.98, s1, 15))
    f.sheet(roll, 0.3, 0.1, **TRIM)
    for g in holes:
        f.hood(g, 0.07, 0.17, above=13.0, fine=True, **TRIM)
    for (c, w), g in zip((*axes, *niches), holes):
        if (c, w) in niches:
            f.sheet(g, -0.3, **tone(HOUSE_, 0.94))
        else:
            f.wall(c - w / 2 + 0.05, c + w / 2 - 0.05, foot + 0.1, 14.4, -0.45, **tone(HOUSE_, 0.93))
            f.sheet(arch_shape(c, 0.98, foot + 0.24, 13.72, 0.46, 7), -0.44, color=(236, 233, 226), mat=PAINT)
            f.pane(c - 0.42, c + 0.42, foot + 0.3, 13.64, -0.425, (2, 2), bar=0.07, color=(236, 233, 226), arch=0.85, **SASH)
        f.blocks([(c - w / 2 + 0.05, c + w / 2 - 0.05, foot, foot + 0.2)], 0.06, -0.5, faces="ft", **TRIM)
    ends = sorted({round(c + e * w / 2, 3) for c, w in (*axes, *niches) for e in (-1, 1)})
    inner = [x for x in ends if s0 + 0.2 < x < s1 - 0.2]
    for h0, h1, o, k in ((12.55, 12.68, 0.1, 0.25), (12.74, 12.98, 0.17, 0.29)):
        f.blocks([(max(x - k, s0), min(x + k, s1), h0, h1) for x in ends], o, -0.3, **TRIM)
    # Parapet
    f.wall(s0, s1, 15.1, 16.9, **HOUSE_)
    f.blocks([(s0, s1, 15.14, 15.3), (s0, s1, 16.42, 16.55)], 0.1, 0.0, faces="ftb", **TRIM)
    f.blocks([(s0, s1, 16.62, 16.9)], 0.14, -0.3, faces="flrtb", **TRIM)
    posts = [s0 + 0.2, *inner, s1 - 0.2]
    f.blocks([(x - 0.2, x + 0.2, 14.1, 17.0) for x in posts], 0.22, 0.0, faces="flrt", **HOUSE_)
    f.blocks([(x - 0.25, x + 0.25, 16.98, 17.1) for x in posts], 0.28, -0.35, **TRIM)
    SLOT.press(d, f, [c + e * 0.42 for c, _ in axes for e in (-1, 0, 1)] + [c for c, _ in niches], 15.54, 0.0)


def _priory(p):
    """The house of the friars and the wings behind it."""
    b, d = p.b, p.d
    ring = rect(7.5, -32.8, 21.25, -18.2)
    S, E, N, W = p.faces(ring)
    _house_front(p, S)
    step = 1.89
    first = 1.21
    _loggia(p, S, [(first + step * (k + 0.5), step) for k in range(6)], [(first - 0.52, 1.04), (first + 6 * step + 0.52, 1.04)], 0.0, S.L)
    # The top storey and its parapet turn the corners for one wide bay.
    for f, s0, s1, c in ((E, 0.0, 3.1, 1.55), (W, W.L - 3.1, W.L, W.L - 1.55)):
        _loggia(p, f, [(c, 2.3)], [], s0, s1)
        f.blocks([(s0, s1, 10.55, 10.72)], 0.08, 0.0, faces="flrtb", **TRIM)
        f.blocks([(s0, s1, 10.72, 10.95)], 0.2, 0.0, faces="flrtb", **TRIM)
    win = sash(1.0, 2.05, arch=0.2, recess=0.2, **SASH)
    for f, a, c, cols in ((E, 3.1, E.L, 4), (W, 0.0, W.L - 3.1, 4)):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 1.2, **BACK)
        f.win(a, c, 1.2, 10.8, 2, cols, win, **BACK)
        f.win(a, c, 10.8, 14.6, 1, cols, win, **BACK)
        q, r = (0.0, 3.1) if f is E else (f.L - 3.1, f.L)
        f.wall(q, r, 1.2, 10.6, **BACK)
        f.wall(a, c, 14.6, 15.3, **BACK)
        slope = lambda s: 16.75 - 0.095 * (s if f is E else f.L - s)
        f.sheet(shapely.Polygon([(a, 15.3), (c, 15.3), (c, slope(c)), (a, slope(a))]), 0.0, -0.3, **BACK)
        for x in ((a + c) / 2 - 0.6, c - 1.2) if f is E else ((a + c) / 2 + 0.6, a + 1.2):  # chimneys on the side walls
            f.blocks([(x - 0.55, x + 0.55, 15.0, 17.1)], 0.02, -0.55, **BACK)
            f.blocks([(x - 0.62, x + 0.62, 17.1, 17.3)], 0.09, -0.62, **TRIM)
        f.blocks([(x - 0.3, x + 0.3, 14.75, 15.0) for x in np.linspace(a + 1.4, c - 1.4, cols)], 0.01, faces="f", fine=True, **SHADE)
    N.wall(0, N.L, -1.5, 15.3, **BACK)
    r0 = grow(ccw(ring), -0.3)
    x0, y0, x1, y1 = np.min(r0, 0)[0], np.min(r0, 0)[1], np.max(r0, 0)[0], np.max(r0, 0)[1]
    quads(b, [[up((x0, y0), 16.5), up((x1, y0), 16.5), up((x1, y1), 15.1), up((x0, y1), 15.1)]], **FLAT)
    f = p.face((x1, y0), (x0, y0))
    f.wall(0, f.L, 16.3, 16.95, **HOUSE_)
    equipment(d, rect(9.5, -27, 19.5, -20), 15.5, 3, 0.7, big=False)
    # Wing behind, the gable with the chapel, the north block under its long slate slope.
    win2 = sash(1.05, 1.75, recess=0.18, **SASH)
    r = (12.3, -18.2, 21.2, -2.0)
    for f in p.faces(r):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 0.8, **BACK)
        f.win(0, f.L, 0.8, 9.7, 3, max(2, int(f.L / 3.0)), win2, **BACK)
        f.wall(0, f.L, 9.7, 10.4, **BACK)
    roof(b, rect(*r), 9.9, 10.4, 0.25, FLAT["color"], BACK, TRIM)
    u0, u1, v0, v1 = 8.9, 22.2, -2.0, 10.5
    gable(b, u0, v0, u1, v1, 11.35, 18.4, "u", lip=0.3, over=0.25, **COPPER)
    for f in p.faces((u0, v0, u1, v1)):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 0.8, **BACK)
        f.win(0, f.L, 0.8, 11.35, 3, 4, win2, **BACK)
    for f, s in ((p.face((u1, v0), (u1, v1)), 1), (p.face((u0, v1), (u0, v0)), -1)):
        f.sheet(shapely.Polygon([(0, 11.35), (f.L, 11.35), (f.L / 2, 18.35)]), 0.0, **BACK)
    f = p.face((u1, v0), (u1, v1))  # three tall lights of the chapel in the east gable
    m = f.L / 2 + 0.1
    g = arch_shape(m, 3.5, 11.9, 15.9, 1.75, 10)
    f.sheet(g, 0.02, **STAINED)
    f.hood(g, 0.22, 0.12, above=11.9, **TRIM)
    f.sheet(shapely.union_all([shapely.box(m + x - 0.09, 11.9, m + x + 0.09, 16) for x in (-0.6, 0.6)] + [shapely.box(m - 2, y - 0.05, m + 2, y + 0.05) for y in (12.9, 14.1)]).intersection(g), 0.05, **TRIM)
    house(b, rect(17.4, -3.3, 19.2, -0.5), 9.0, 18.9, BACK, (150, 146, 140), 0.2)
    house(b, rect(2.3, 3.1, 8.9, 8.6), -1.5, 14.6, BACK, FLAT["color"], 0.35)
    house(b, rect(6.9, 2.9, 8.9, 6.2), 14.0, 16.4, BACK, FLAT["color"], 0.2)
    u0, u1, v0, v1 = -6.3, 22.0, 12.0, 33.0
    S2, E2, N2, W2 = p.faces((u0, v0, u1, v1))
    for f, n in ((E2, 6), (N2, 8), (W2, 6), (S2, 8)):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 0.6, **BACK)
        top = 6.8 if f is W2 else 10.6
        f.win(0, f.L, 0.6, top, 2 if f is W2 else 3, n, win2, **BACK)
        f.wall(0, f.L, top, 7.2 if f is W2 else 11.5, **BACK)
    for f, turn in ((S2, False), (N2, True)):  # sides of the slope
        s = lambda q: q - u0 if not turn else u1 - q
        f.sheet(shapely.Polygon([(s(u0), 7.2), (s(1.9), 13.2), (s(4.3), 11.5), (s(u0 + 5.6), 11.5)][:: -1 if turn else 1]).buffer(0), 0.01, **BACK)
    quads(b, [[up((u0 - 0.2, v1 + 0.1), 7.1), up((u0 - 0.2, v0 - 0.1), 7.1), up((1.9, v0 - 0.1), 13.2), up((1.9, v1 + 0.1), 13.2)], [up((1.9, v1), 13.2), up((1.9, v0), 13.2), up((4.4, v0), 11.2), up((4.4, v1), 11.2)]], **SLATE)
    roof(b, rect(3.6, v0, u1, v1), 11.2, 11.55, 0.3, (150, 150, 152), BACK, TRIM)
    equipment(d, rect(7, v0 + 2, u1 - 2, v1 - 2), 11.2, 5, 1.0, big=False)
    # Iron fence along the pavement.
    y = [p.low(q, -35.2) for q in (6.9, 13.0, 22.0)]
    for q, r, h0, h1 in ((6.9, 13.0, y[0], y[1]), (15.8, 22.0, y[1], y[2])):
        railing(d, [(q, -35.2, h0), (r, -35.2, h1)], 1.15, 1.9, "bars", (28, 28, 30))
        for x, h in ((q, h0), (r, h1)):
            b.box(up((x, -35.2), h + 0.55), (0.16, 1.5, 0.16), **paint(28, 28, 30))
            prism(b, (x, -35.2), 0.13, h + 1.3, h + 1.55, 4, top=0, turn=np.pi / 4, **paint(28, 28, 30))


def stpeter(p):
    """Twin eight-sided towers, one great window with flowing tracery, and the friars' house with its three rows of arches."""
    s = np.sqrt(0.5)
    _tower(p, *TOWERS[0], (s, -s))
    _tower(p, *TOWERS[1], (-s, -s))
    _front(p)
    _body(p)
    _priory(p)
    p.place([(-22.0, -32.4), (5.5, -32.6), (5.5, -25.0), (6.9, -5.2), (6.9, 3.1), (2.3, 5.9), (-2.7, 9.8), (-6.4, 11.15), (-10.0, 11.15), (-24.9, 11.5), (-24.9, 4.8), (-23.1, 4.0), (-23.1, -5.2), (-19.2, -25.0)], 28)
    p.place((7.5, -33.0, 22.2, 33), 18, "St. Peter Priory", "Home of the Dominican friars who have served the parish since 1846.", "stpeter-priory", "Footprint and heights measured, front redrawn from photographs of about 1979")
