"""The friars' house of St. Peter on Adams Avenue: three rows of arches, each of another kind, and the wings behind them.

The front is drawn after a photograph of 1979, the west end after one of 2015, both with cameras worked out from the survey
of 2017; the east end follows the photograph of 1979. The rear wings are outlines and heights with plain windows.
"""
import numpy as np
import shapely

from .churches import STAINED
from .kit import *  # noqa: F403
from .site import rect

TRIM = stone(232, 228, 218)
HOUSE_, BACK = brick(222, 215, 202), brick(216, 208, 194)  # painted brick
SLATE, SHADE, COPPER = matte(82, 86, 98), matte(48, 48, 52), paint(120, 160, 144)
FLAT = matte(214, 212, 206)
IRON = paint(36, 33, 32)
SASH = dict(frame=(232, 230, 222), use=FLATS, blinds=0.5)


def trefoiled(m, foot, top, arm, half, bar, knob):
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


def _slot(b):
    """Cross with lobed ends cut through the parapet of the house."""
    g = trefoiled(0.0, 0.0, 0.6, 0.42, 0.14, 0.115, 0.058)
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


def _picket(b):
    """One bar of the fence with its leaf-shaped point."""
    b.lathe([(0.011, 0.3), (0.011, 1.06), (0.036, 1.13), (0.0, 1.24)], sides=4, **IRON)


def _lattice(b):
    for e in (-1, 1):
        b.beam((-0.12, 0.17 - 0.11 * e, 0), (0.12, 0.17 + 0.11 * e, 0), 0.018, 0.018, **IRON)


def _post(b):
    """Post of the fence: plinth, shaft, ball and a small cross."""
    for y0, y1, w in ((-0.4, 0.2, 0.3), (0.2, 1.14, 0.185), (0.24, 0.3, 0.24), (1.08, 1.15, 0.25), (1.15, 1.2, 0.18)):
        b.box((0, (y0 + y1) / 2, 0), (w, y1 - y0, w), skip=("-y",), **IRON)
    b.lathe([(0.05, 1.2), (0.085, 1.27), (0.03, 1.35), (0.0, 1.36)], sides=6, **IRON)
    g = trefoiled(0.0, 1.32, 1.6, 1.51, 0.075, 0.03, 0.03)
    for z, turn in ((0.014, False), (-0.014, True)):
        flatten(b, g, lambda q: np.stack([q[:, 0], q[:, 1], np.full(len(q), z)], 1), np.array([0, 0, -1.0 if turn else 1.0]), turn, **IRON)


SLOT, CORBEL, PICKET, LATTICE_, POST = Stamp(_slot), Stamp(_corbel), Stamp(_picket), Stamp(_lattice), Stamp(_post)


def fence(p, line, first=True):
    """Cast-iron fence along a line of the plan, as it stands round the church: pointed bars over a band of lattice, crosses on the posts."""
    d = p.d
    for a, c in zip(line, line[1:]):
        f = p.face(a, c)
        n = max(1, int(round(f.L / 2.1)))
        S = np.linspace(0, f.L, n + 1)
        POST.press(d, f, S if first else S[1:], np.array([f.low(s, 0.0) for s in (S if first else S[1:])]))
        first = False
        for q, r in zip(S, S[1:]):
            y0, y1 = f.low(q, 0.0), f.low(r, 0.0)
            for h, w in ((0.05, 0.05), (0.3, 0.045), (1.02, 0.04)):
                d.beam(f.at(q, y0 + h), f.at(r, y1 + h), w, 0.03, **IRON)
            for stamp, step in ((PICKET, 0.125), (LATTICE_, 0.25)):
                m = max(2, int(round((r - q - 0.2) / step)))
                x = q + 0.1 + (np.arange(m) + 0.5) * (r - q - 0.2) / m
                stamp.press(d, f, x, y0 + (y1 - y0) * (x - q) / (r - q))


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
                b.flat(tri if x == q else tri[::-1], [(0, 1, 2, 3)], **TRIM)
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
    holes, outer = [], []
    for c, w in (*axes, *niches):
        blind = (c, w) in niches
        a, top, spring = w / 2 - 0.19, 13.85 if blind else 14.32, 12.9 if blind else 12.8
        g = gothic(c, 2 * a, spring - 0.3, top, top - spring, 6)
        holes.append(shapely.union_all([g, shapely.Polygon([(c - a + 0.12, foot + 0.2), (c + a - 0.12, foot + 0.2), (c + a - 0.02, foot + 0.95), (c + a, spring), (c - a, spring), (c - a + 0.02, foot + 0.95)])]))
        outer.append(_brow(c, w / 2, 14.06, 14.34 if blind else 14.76))
    f.cut(holes, foot, 15.0, 0.5, s0, s1, reveal=TRIM, **HOUSE_)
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
            f.sheet(arch_shape(c, 0.98, foot + 0.24, 13.72, 0.46, 7), -0.44, color=from_photo(236, 233, 226), mat=PAINT)
            f.pane(c - 0.42, c + 0.42, foot + 0.3, 13.64, -0.425, (2, 2), bar=0.07, color=(236, 233, 226), arch=0.85, **SASH)
        f.blocks([(c - w / 2 + 0.05, c + w / 2 - 0.05, foot, foot + 0.2)], 0.06, -0.5, faces="ft", **TRIM)
    ends = sorted({round(c + e * w / 2, 3) for c, w in (*axes, *niches) for e in (-1, 1)})
    inner = [x for x in ends if s0 + 0.2 < x < s1 - 0.2]
    for h0, h1, o, k in ((12.55, 12.68, 0.1, 0.25), (12.74, 12.98, 0.17, 0.29)):
        f.blocks([(max(x - k, s0), min(x + k, s1), h0, h1) for x in ends], o, -0.3, **TRIM)
    _parapet(p, f, s0, s1, inner, [c + e * 0.25 for c, _ in axes for e in (-1, 1)] + [c for c, _ in niches])


def _parapet(p, f, s0, s1, posts, crosses):
    """Wall over the top storey, divided by slim piers and pierced with crosses."""
    f.wall(s0, s1, 15.0, 16.6, **HOUSE_)
    f.blocks([(s0, s1, 14.96, 15.1), (s0, s1, 16.1, 16.22)], 0.1, 0.0, faces="ftb", **TRIM)
    f.blocks([(s0, s1, 16.55, 16.78)], 0.14, -0.3, faces="flrtbi", **TRIM)
    posts = [s0 + 0.2, *posts, s1 - 0.2]
    f.blocks([(x - 0.2, x + 0.2, 14.1, 16.76) for x in posts], 0.22, 0.0, faces="flrt", **HOUSE_)
    f.blocks([(x - 0.25, x + 0.25, 16.76, 16.88) for x in posts], 0.28, -0.35, faces="flrtbi", **TRIM)
    SLOT.press(p.d, f, crosses, 15.34, 0.0)


def _gallery(p, f, at, wide):
    """The top storey turns each corner with one broad window under a flat pointed hood. at: metres from the front corner to a place on f."""
    c, turn = at(1.83), 1 if at(1) > at(0) else -1
    s0, s1 = sorted((at(0.0), at(wide)))
    hole = arch_shape(c, 2.89, 11.06, 13.86, 0.74, 8)
    f.cut([hole], 10.95, 15.0, 0.34, s0, s1, reveal=TRIM, **HOUSE_)
    white = (236, 233, 226)
    f.pane(c - 1.445, c + 1.445, 11.06, 13.86, -0.32, bar=0.1, color=white, **SASH)
    bars = [shapely.box(c + turn * x - w, h0, c + turn * x + w, h1) for x, w, h0, h1 in ((0.6, 0.065, 11, 14), (-0.73, 0.065, 11, 14), (-0.06, 0.03, 11.9, 14))]
    bars += [shapely.box(c - 1.5, h - 0.05, c + 1.5, h + 0.05) for h in (11.9, 12.73)]
    f.sheet(shapely.union_all(bars).intersection(hole), -0.24, -0.32, color=white, mat=PAINT)
    c1 = c + turn * 0.05
    brow = _brow(c1, 1.79, 13.95, 14.76)
    f.sheet(brow.difference(hole).intersection(shapely.box(s0, 13.4, s1, 15)), 0.1, 0.0, **TRIM)
    f.sheet(brow.difference(_brow(c1, 1.62, 13.9, 14.6)).intersection(shapely.box(s0, 13.95, s1, 15)), 0.3, 0.1, **TRIM)
    f.hood(hole, 0.08, 0.17, above=13.0, fine=True, **TRIM)
    for h0, h1, o in ((12.55, 12.68, 0.1), (12.74, 12.98, 0.17)):
        f.blocks([(max(s0, x - 0.34), min(s1, x + 0.34), h0, h1) for x in (c - 1.79, c + 1.79)], o, 0.0, **TRIM)
    f.blocks([(c - 1.5, c + 1.5, 10.95, 11.06)], 0.06, -0.34, faces="ft", **TRIM)
    _parapet(p, f, s0, s1, [at(1.15), at(2.72)], [at(x) for x in (0.62, 1.46, 1.89, 2.33, 3.22)])
    f.blocks([(s0, s1, 14.9, 16.6)], 0.0, -0.3, faces="i", **HOUSE_)
    for h0, h1, o in ((10.55, 10.72, 0.08), (10.72, 10.95, 0.2)):
        f.blocks([(s0, s1, h0, h1)], o, 0.0, faces="flrtb", **TRIM)


def _side(p, f, at):
    """A side wall of the house: the broad window of the front bay, a blind panel below it, then plain arched windows under a falling parapet."""
    wide, L = 3.72, f.L
    s0, s1 = sorted((at(0.0), at(wide)))
    q0, q1 = sorted((at(wide), at(L)))
    foot = f.lowest(0, L) - 1
    _gallery(p, f, at, wide)
    flip = lambda pts: shapely.Polygon([(at(x), h) for x, h in pts])
    panel = flip([(1.34, 9.8), (2.41, 9.8), (2.41, 7.25), (2.14, 6.5), (2.14, 5.75), (1.42, 5.75), (1.36, 6.5)])
    f.cut([panel], foot, 10.6, 0.09, s0, s1, **BACK)
    f.sheet(panel, -0.09, **tone(BACK, 0.94))
    for k in range(3):  # small pointed corbels over the panel
        x = 1.34 + 1.07 * (k + 0.5) / 3
        f.sheet(shapely.Polygon([(at(x) - 0.17, 9.74), (at(x) + 0.17, 9.74), (at(x), 10.05)]), 0.06, 0.0, fine=True, **TRIM)
    axes = [5.2, 8.05, 9.8, 12.6]
    top = [(at(x), arch_shape(at(x), 0.95, 10.85, 13.3, 0.24, 5)) for x in axes]
    mid = [(at(x), arch_shape(at(x), 0.95, 6.55, 9.4, 0.24, 5)) for x in axes]
    f.cut([g for _, g in top + mid], foot, 13.6, 0.22, q0, q1, reveal=BACK, **BACK)
    for x, g in top + mid:
        h0, h1 = g.bounds[1], g.bounds[3]
        f.pane(x - 0.475, x + 0.475, h0, h1, -0.2, (0, 2), bar=0.07, color=BACK["color"], **SASH)
        f.blocks([(x - 0.56, x + 0.56, h0 - 0.12, h0)], 0.07, -0.2, faces="flrtb", **TRIM)
    crown = lambda x: 16.25 - 0.068 * (x - wide)  # the parapet falls towards the rear
    band = lambda lo, hi: flip([(wide, crown(wide) - lo), (L, crown(L) - lo), (L, crown(L) - hi), (wide, crown(wide) - hi)]).buffer(0)
    f.sheet(shapely.Polygon([(at(wide), 13.6), (at(L), 13.6), (at(L), crown(L)), (at(wide), crown(wide))]).buffer(0), 0.0, -0.3, **BACK)
    for lo, hi, o in ((1.72, 1.6, 0.07), (0.8, 0.66, 0.1), (0.2, 0.0, 0.12)):
        f.sheet(band(lo, hi), o, 0.0 if lo > 0.3 else -0.34, **TRIM)
    a, c = sorted((at(wide), at(L)))
    rim = {at(wide): crown(wide), at(L): crown(L)}
    quads(f.b, [[f.at(c, 14.8, -0.34), f.at(a, 14.8, -0.34), f.at(a, rim[a], -0.34), f.at(c, rim[c], -0.34)]], **BACK)
    for x in axes:
        f.blocks([(at(x) - 0.26, at(x) + 0.26, crown(x) - 1.42, crown(x) - 0.98)], 0.01, faces="f", fine=True, **SHADE)
    for x in (6.6, 11.25):  # chimneys on the side walls
        f.blocks([(at(x) - 0.5, at(x) + 0.5, 15.0, crown(x) + 0.95)], 0.02, -0.55, faces="flri", **BACK)
        f.blocks([(at(x) - 0.58, at(x) + 0.58, crown(x) + 0.95, crown(x) + 1.13)], 0.1, -0.63, faces="flrtbi", **TRIM)


def priory(p):
    """The house of the friars and the wings behind it."""
    b, d = p.b, p.d
    ring = rect(7.5, -32.8, 21.25, -18.2)
    S, E, N, W = p.faces(ring)
    _house_front(p, S)
    step = 1.89
    first = 1.21
    _loggia(p, S, [(first + step * (k + 0.5), step) for k in range(6)], [(first - 0.52, 1.04), (first + 6 * step + 0.52, 1.04)], 0.0, S.L)
    _side(p, E, lambda x: x)
    _side(p, W, lambda x: W.L - x)
    N.wall(0, N.L, -1.5, 15.3, **BACK).blocks([(0, N.L, 15.2, 15.32)], 0.05, -0.32, faces="ftbi", **TRIM).blocks([(0, N.L, 15.0, 15.2)], 0.0, -0.32, faces="i", **BACK)
    r0 = grow(ccw(ring), -0.3)
    x0, y0, x1, y1 = np.min(r0, 0)[0], np.min(r0, 0)[1], np.max(r0, 0)[0], np.max(r0, 0)[1]
    quads(b, [[up((x0, y0), 16.5), up((x1, y0), 16.5), up((x1, y1), 15.1), up((x0, y1), 15.1)]], **FLAT)
    f = p.face((x1, y0), (x0, y0))
    f.wall(0, f.L, 16.3, 16.78, **HOUSE_)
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
    for f, n, top, head in ((E2, 6, 10.6, 11.55), (W2, 6, 6.8, 7.2)):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 0.6, **BACK)
        f.win(0, f.L, 0.6, top, 3 if f is E2 else 2, n, win2, **BACK)
        f.wall(0, f.L, top, head, **BACK)
    for f, turn in ((S2, False), (N2, True)):  # the ends show the slope of the roof
        s = lambda q: u1 - q if turn else q - u0
        foot = f.lowest(0, f.L) - 1
        q, r = sorted((s(1.9), s(u1)))
        f.wall(q, r, foot, 0.6, **BACK)
        f.win(q, r, 0.6, 10.6, 3, 6, win2, **BACK)
        f.wall(q, r, 10.6, 11.55, **BACK)
        f.sheet(shapely.Polygon([(s(u0), foot), (s(1.9), foot), (s(1.9), 13.2), (s(u0), 7.2)]).buffer(0), 0.0, **BACK)
        f.sheet(shapely.Polygon([(s(1.9), 11.5), (s(4.3), 11.5), (s(1.9), 13.2)]).buffer(0), 0.0, **BACK)
    plate(b, [up((u0 - 0.2, v1 + 0.1), 7.1), up((u0 - 0.2, v0 - 0.1), 7.1), up((1.9, v0 - 0.1), 13.2), up((1.9, v1 + 0.1), 13.2)], 0.12, **SLATE)
    quads(b, [[up((1.9, v1), 13.2), up((1.9, v0), 13.2), up((4.4, v0), 11.2), up((4.4, v1), 11.2)]], **SLATE)
    roof(b, rect(3.6, v0, u1, v1), 11.2, 11.55, 0.3, (150, 150, 152), BACK, TRIM)
    equipment(d, rect(7, v0 + 2, u1 - 2, v1 - 2), 11.2, 5, 1.0, big=False)
    # Iron fence along the pavement, with a gap before the porch.
    fence(p, [(1.7, -32.1), (1.7, -35.3), (13.2, -35.3)])
    fence(p, [(15.7, -35.3), (22.3, -35.3)])
