"""Two more houses of Adams Avenue, on its south side: the red brick house of 1886 that Noland Fontaine gave his daughter, and
the white-columned Pillow-McIntyre House. Plans and heights from the 2017 survey, fronts from photographs of 1977 to 2026.

Both look north, so their frames are turned round: +u runs west and +v south, and the street front is side "s"."""
import numpy as np
import shapely

import planting
from kit import *  # noqa: F403
from victorian import block, chimney, pane, windows

IRON = {"color": (26, 27, 29), "mat": PAINT}


def dentils(f, face, s0, s1, y, h=0.12, out=0.1, w=0.09, step=0.19, back=0.0, **kw):
    """Row of small blocks below a cornice."""
    n = max(1, int(round(abs(s1 - s0) / step)))
    for k in range(n):
        s = s0 + (s1 - s0) * (k + 0.5) / n
        face.pier(f, s - w / 2, s + w / 2, y, y + h, out, back, **kw)


def surround(b, face, s, y, w, h, band=0.1, out=0.05, arch=True, **kw):
    """White frame all round a window: the opening w x h stays free."""
    r = w / 2
    shape = lambda k: shapely.box(-r - k, -k if k else 0, r + k, h - r if arch else h + k).union(shapely.Point(0, h - r).buffer(r + k, quad_segs=6) if arch else shapely.box(0, 0, 0.01, 0.01))
    return plate(b, shape(band).difference(shape(0)), face.at(s, y), face.right, depth=out, side=kw.get("color"), **kw)


def barge(b, f, face, mid, half, foot, slope, out, cut, dots=0, **trim):
    """Boards under the edge of a gable roof, with buttons along them. foot: height of their lower tips.

    cut: right half of their inner edge from the bottom up, as (metres from the middle, metres below the point).
    """
    top = half * slope
    outer = shapely.Polygon([(-half, 0), (half, 0), (0, top)])
    edge = [(x, top - d) for x, d in cut]
    inner = shapely.Polygon([(edge[0][0], -1), *edge, *[(-x, k) for x, k in edge[::-1]], (-edge[0][0], -1)])
    plate(b, outer.difference(inner), face.at(mid, foot, out), face.right, depth=0.1, side=trim["color"], **trim)
    for k in (-1, 1):  # the underside of the roof between the boards and the wall, painted like them
        a, c = face.plan(mid + k * half, out), face.plan(mid + k * half, 0.0)
        m, n = face.plan(mid, out), face.plan(mid, 0.0)
        q = [up(a, foot), up(m, foot + top), up(n, foot + top), up(c, foot)]
        b.flat(q, [(0, 1, 2, 3), (3, 2, 1, 0)], **(trim | {"ao": 0.6}))
    for k in range(dots):
        s = (k + 0.7) / (dots + 0.4) * half
        for m in (-1, 1):
            plate(f, shapely.Point(0, 0).buffer(0.07, quad_segs=2), face.at(mid + m * s, foot + (half - s) * slope - 0.17, out + 0.1), face.right, depth=0.035, side=trim["color"], **trim)


def turned_post(b, p, y0, y1, r=0.1, sides=10, yaw=0.0, **kw):
    """Turned wooden post: square foot, vase, slim shaft, ringed neck, square head."""
    h = y1 - y0
    x, z = float(p[0]), -float(p[1])
    b.box((x, y0 + h * 0.11, z), (r * 2.7, h * 0.22, r * 2.7), yaw=yaw, **kw)
    b.lathe([(r * 1.25, h * 0.22), (r * 1.55, h * 0.27), (r * 0.8, h * 0.33), (r * 1.1, h * 0.4), (r * 0.85, h * 0.7), (r * 1.45, h * 0.73), (r * 0.9, h * 0.76), (r * 1.3, h * 0.83)], center=(x, y0, z), sides=sides, **kw)
    b.box((x, y0 + h * 0.91, z), (r * 2.7, h * 0.18, r * 2.7), yaw=yaw, **kw)


def balustrade(b, f, a, c, y, h=0.8, step=0.2, posts=(True, True), balls=False, **kw):
    """White balusters between two rails, with square posts at the ends."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    yaw = -float(np.arctan2(*(c - a)[::-1]))
    for k in (0.1, h - 0.05):
        b.beam(up(a, y + k), up(c, y + k), 0.11, 0.09, **kw)
    n = max(1, int(np.hypot(*(c - a)) / step))
    for k in range(n):
        q = up(a + (c - a) * (k + 0.5) / n, y)
        f.lathe([(0.035, 0.12), (0.055, h * 0.35), (0.028, h * 0.55), (0.04, h - 0.1)], center=q, sides=6, **kw)
    for p, on in ((a, posts[0]), (c, posts[1])):
        if on:
            b.box(up(p, y + h / 2 + 0.04), (0.2, h + 0.08, 0.2), yaw=yaw, **kw)
            if balls:
                ball(f, up(p, y + h + 0.2), 0.13, sides=10, **kw)


def urn(f, p, y, r=0.24, h=0.75, plant=None, **kw):
    f.lathe([(r * 0.7, 0), (r * 0.7, h * 0.12), (r * 0.3, h * 0.2), (r * 0.3, h * 0.35), (r * 0.8, h * 0.5), (r * 0.9, h * 0.8), (r * 1.15, h), (r * 0.9, h)], center=up(p, y), sides=12, **kw)
    if plant:
        q = np.array(up(p, y + h))
        for i, a in enumerate(np.arange(22) * 2.4):  # fronds of a fern, bent over by their own weight
            long_, lift = r * (1.3 + 0.35 * (i % 4)), 0.5 - 0.07 * (i % 5)
            d, s = np.array([np.cos(a), 0, np.sin(a)]), np.array([-np.sin(a), 0, np.cos(a)])
            line = [(q + d * long_ * t + (0, lift * np.sin(2.3 * t) * (1 - 0.55 * t) - 0.16 * t**3, 0), w) for t, w in ((0.0, 0.012), (0.3, 0.05), (0.65, 0.045), (1.0, 0.004))]
            tone = np.asarray(plant, float) * (0.75 + 0.2 * (i % 4))
            for (m0, w0), (m1, w1) in zip(line, line[1:]):
                f.flat([m0 - s * w0, m0 + s * w0, m1 + s * w1, m1 - s * w1], [(0, 1, 2, 3), (3, 2, 1, 0)], color=tone, mat=PLANTING)


def two_skins(b, rect, y, h, over, white, tiles, wall=None):
    """A gable roof with a dark skin of shingles on white boards, so that its edges read as both."""
    gable(b, rect, y - 0.1, h, over=over, thick=0.1, wall=wall, **white)
    gable(b, rect, y, h, over=over + 0.04, thick=0.09, **tiles)


def mollie(S):
    """Mollie Fontaine Taylor House: red brick, red clay arches, and white gables cut and studded like lace."""
    F = S.frame(2007.0, -76.0, 180 - 18.9)
    g = level(80.8)
    b, f = S.on(g)
    y = lambda k: g + k
    brick = {"color": (158, 80, 69), "mat": BRICK}
    clay = {"color": (172, 80, 60), "mat": STONE}
    dark = {"color": (138, 56, 44), "mat": STONE}
    white = {"color": (228, 222, 210), "mat": PAINT}
    tiles = {"color": (122, 120, 124), "mat": CORRUGATED}
    stone = {"color": (176, 168, 154), "mat": STONE}
    win = windows(b, (230, 226, 216), seed=0.27, level=0.010)
    MID = -1.625  # the middle of the front wing
    # Walls. The big window of the wing is a real opening under its arch.
    low, half, spring, rise = 2.2, 1.42, 3.95, 0.9
    hole = arch_shape(MID + 4.25, half * 2, y(low), y(spring + rise), rise=rise, steps=14)
    cut_wall(b, *Face(F, "s", -9.7).span(-4.25, 1.0), g - 1.5, y(10.0), [hole], depth=0.26, behind={"part": b.glazing(bay=2.84, storey=2.65, w=2.84, h=2.65, recess=0.0, bar=0.0, frame=(20, 20, 20), glass=(26, 30, 32), mirror=0.12, blinds=0.35, use=CIVIC, level=0.010, cool=0.0, seed=0.61), "rows": 1, "cols": 1, **white}, reveal=clay, **brick)
    block(b, F, -4.25, -9.7, 1.0, -7.9, g - 1.5, y(10.0), "e", **brick)
    block(b, F, -4.25, -9.7, 1.0, -2.8, g - 1.5, y(10.0), "w", **brick)
    block(b, F, 1.0, -7.9, 5.3, -2.8, g - 1.5, y(9.7), "se", **brick)
    block(b, F, 5.3, -2.8, 5.75, 2.4, g - 1.5, y(10.0), "sen", **brick)
    block(b, F, -5.8, -2.8, -4.25, 2.4, g - 1.5, y(10.0), "swn", **brick)
    block(b, F, -4.25, -2.8, 5.3, 2.4, g - 1.5, y(10.1), "n", **brick)
    block(b, F, -4.6, 2.4, 4.3, 10.7, g - 1.5, y(8.35), "enw", **brick)
    # Roofs: a steep one along the house with a white gable to the street, a lower wing before it, gables to both sides.
    two_skins(b, [F(*p) for p in ((5.3, -5.2), (5.3, 2.4), (-4.3, 2.4), (-4.3, -5.2))], y(10.0), 4.1, 0.55, white, tiles, (brick["color"], BRICK))
    two_skins(b, [F(*p) for p in ((1.0, -9.7), (1.0, -5.0), (-4.25, -5.0), (-4.25, -9.7))], y(9.95), 2.52, 0.55, white, tiles, (clay["color"], BRICK))
    two_skins(b, [F(*p) for p in ((0.5, -2.8), (5.75, -2.8), (5.75, 2.4), (0.5, 2.4))], y(9.95), 2.1, 0.5, white, tiles, (brick["color"], BRICK))
    two_skins(b, [F(*p) for p in ((-5.8, -2.8), (0.5, -2.8), (0.5, 2.4), (-5.8, 2.4))], y(9.95), 2.1, 0.5, white, tiles, (brick["color"], BRICK))
    two_skins(b, [F(*p) for p in ((4.3, 2.4), (4.3, 10.7), (-4.6, 10.7), (-4.6, 2.4))], y(8.35), 2.45, 0.45, white, tiles, (brick["color"], BRICK))
    slope = 4.1 / 4.8
    e0, e1, front_, back = y(9.586), y(9.586 + 3.29 * slope), -8.49, -5.2
    b.flat([up(F(-4.89, front_), e0), up(F(5.89, front_), e0), up(F(2.6, back), e1), up(F(-1.6, back), e1)], [(0, 1, 2, 3)], **tiles)
    b.flat([up(F(5.89, front_), e0), up(F(5.89, back), e0), up(F(2.6, back), e1)], [(0, 1, 2)], **tiles)
    faces = {"wing": Face(F, "s", -9.7, brick), "front": Face(F, "s", -7.9, brick), "gable": Face(F, "s", -5.2, white), "west": Face(F, "e", 5.75, brick), "side": Face(F, "e", 5.3, brick), "east": Face(F, "w", -5.8, brick), "wall": Face(F, "w", -4.25, brick)}
    wing, face, gab = faces["wing"], faces["front"], faces["gable"]
    # Eaves of the west part: white boards with a row of blocks.
    for q, s0, s1 in ((face, 1.0, 5.85), (faces["side"], -8.45, -2.8)):
        q.ledge(b, s0, s1, y(9.2), y(9.56), 0.55, **white)
        q.ledge(b, s0, s1, y(8.9), y(9.2), 0.07, **white)
        dentils(f, q, s0 + 0.1, s1 - 0.1, y(9.26), 0.16, 0.6, w=0.16, step=0.62, **white)
    # The wing's gable: white boards, a lattice in a ring, three attic windows between panels of red tile.
    k = 2.52 / 2.625
    barge(b, f, wing, MID, 3.17, y(9.95 - 0.1 - 0.55 * k), k, 0.56, [(1.99, 2.5), (0.62, 1.06), (0.24, 0.54)], dots=13, **white)
    wing.ledge(b, -4.25, 1.0, y(9.28), y(9.54), 0.34, **white)
    wing.ledge(b, -4.25, 1.0, y(8.96), y(9.28), 0.07, **white)
    dentils(f, wing, -3.4, 0.15, y(9.1), 0.15, 0.2, w=0.1, step=0.2, **white)
    for s0, s1, s in ((-4.8, -3.5, -4.05), (0.25, 1.55, 0.8)):
        wing.ledge(b, s0, s1, y(9.06), y(9.52), 0.62, **white)
        brackets(b, wing, s, s, y(9.06), 1, h=0.85, out=0.5, w=0.26, **white)
    attic = win(0.5, 0.76)
    plate(b, shapely.box(-1.18, 0, 1.18, 1.32), wing.at(MID, y(9.54), 0.0), wing.right, depth=0.05, side=white["color"], **white)
    for s in (-0.72, 0.0, 0.72):
        pane(b, Face(F, "s", -9.76, white), MID + s, y(9.62), 0.5, 0.76, attic)
    wing.ledge(b, MID - 1.3, MID + 1.3, y(10.78), y(10.95), 0.26, **white)
    dentils(f, wing, MID - 1.1, MID + 1.1, y(10.6), 0.14, 0.16, w=0.08, step=0.17, **white)
    for s in (-1.1, -0.36, 0.36, 1.1):
        wing.pier(f, MID + s - 0.07, MID + s + 0.07, y(9.6), y(10.78), 0.12, **white)
    wheel = lambda r: shapely.Point(0, 0).buffer(r, quad_segs=8)
    middle = lambda out: wing.at(MID, y(11.39), out)
    plate(b, wheel(0.43), middle(0.02), wing.right, depth=0.06, color=(84, 72, 66), mat=PAINT)
    plate(b, wheel(0.43).difference(wheel(0.3)), middle(0.02), wing.right, depth=0.15, side=white["color"], **white)
    bars = shapely.union_all([shapely.affinity.rotate(shapely.box(-0.5, d - 0.02, 0.5, d + 0.02), t, origin=(0, 0)) for t in (45, -45) for d in np.arange(-0.27, 0.28, 0.108)])
    plate(f, bars.intersection(wheel(0.31)), middle(0.05), wing.right, depth=0.08, **white)
    # Tile panels: rows of small flowers pressed in clay.
    for s in np.arange(-2.5, 2.51, 0.17):
        for h in np.arange(0.1, 1.5, 0.17):
            if 1.24 < abs(s) and h < (2.62 - abs(s)) * k + 0.15:
                f.box(wing.at(MID + s, y(9.6 + h), 0.012), (0.1, 0.1, 0.03), yaw=F.heading, skip=("-y",), **dark)
    # Second floor of the wing: two round-headed windows under one double arch of clay.
    arched = win(0.95, 2.08, 1.0)
    for s in (-0.82, 0.82):
        pane(b, wing, MID + s, y(6.42), 0.95, 2.08, arched)
        surround(b, wing, MID + s, y(6.42), 0.95, 2.08, 0.1, 0.07, **white)
        hood(b, Face(F, "s", -9.7), MID + s, y(6.42), 1.16, 2.19, band=0.24, out=0.12, sill=False, **clay)
        for t in np.linspace(0.15, np.pi - 0.15, 9):
            c = np.array([np.cos(t), np.sin(t)]) * 0.7
            plate(f, shapely.affinity.rotate(shapely.box(-0.07, -0.07, 0.07, 0.07), np.degrees(t)), wing.at(MID + s + c[0], y(6.42 + 2.19 - 0.58 + c[1]), 0.12), wing.right, depth=0.03, **dark)
    wing.ledge(b, MID - 1.5, MID + 1.5, y(6.2), y(6.36), 0.14, **white)
    for s0, s1 in ((-4.25, -3.27), (0.02, 1.0)):
        wing.ledge(b, s0, s1, y(7.64), y(7.92), 0.05, **clay)
        for s in np.arange(s0 + 0.14, s1, 0.24):
            wing.pier(f, s - 0.07, s + 0.07, y(7.7), y(7.86), 0.08, **dark)
    for q, s0, s1 in ((wing, -4.25, 1.0), (faces["wall"], -9.7, -2.8), (faces["side"], -7.9, -2.8), (faces["west"], -2.8, 2.4), (faces["east"], -2.8, 2.4)):
        q.ledge(b, s0, s1, y(5.64), y(5.82), 0.05, **clay)
        q.ledge(b, s0, s1, y(1.2), y(1.5), 0.08, **stone)
    # The great arch of the parlour window: panels of leaves in clay, blocks at its feet, a carved head on the keystone.
    ellipse = lambda a, c: shapely.affinity.scale(shapely.Point(0, 0).buffer(1, quad_segs=12), a, c)
    at = wing.at(MID, y(spring))
    band_ = ellipse(half + 0.48, rise + 0.48).difference(ellipse(half, rise)).intersection(shapely.box(-3, 0, 3, 3))
    plate(b, band_, at, wing.right, depth=0.1, side=clay["color"], **clay)
    for t in np.radians([10, 25, 40, 55, 69, 111, 125, 140, 155, 170]):
        c = (np.cos(t) * (half + 0.24), np.sin(t) * (rise + 0.24))
        turn = np.degrees(np.arctan2(np.sin(t) / (rise + 0.24), np.cos(t) / (half + 0.24)))
        plate(f, shapely.affinity.rotate(shapely.box(-0.15, -0.15, 0.15, 0.15), turn), np.add(at, np.array(wing.right) * c[0] + np.array([0, c[1], 0]) - np.array([F.v[0], 0, -F.v[1]]) * 0.1), wing.right, depth=0.03, side=dark["color"], **dark)
    for s in (-1, 1):
        c = MID + s * (half + 0.24)
        wing.pier(b, c - 0.34, c + 0.34, y(3.8), y(3.97), 0.2, **clay)
        wing.pier(b, c - 0.27, c + 0.27, y(3.4), y(3.8), 0.14, **dark)
    wing.pier(b, MID - 0.26, MID + 0.26, y(4.78), y(5.66), 0.22, **clay)
    f.lathe([(0.0, -0.24), (0.1, -0.2), (0.15, -0.04), (0.14, 0.1), (0.08, 0.2), (0.0, 0.23)], center=wing.at(MID, y(5.22), 0.22), sides=10, **clay)
    # White frame of the parlour window: three lights, three panes of leaded glass above.
    whole = shapely.box(-half, low - spring, half, 0.0).union(ellipse(half, rise).intersection(shapely.box(-3, 0, 3, 3)))
    lights = [shapely.box(s0, low - spring + 0.12, s1, -0.18) for s0, s1 in ((-1.27, -0.68), (-0.48, 0.48), (0.68, 1.27))]
    over = [shapely.box(s0, 0.02, s1, 2).intersection(ellipse(half - 0.14, rise - 0.14)) for s0, s1 in ((-1.27, -0.68), (-0.48, 0.48), (0.68, 1.27))]
    plate(b, whole.difference(shapely.union_all([*lights, *over])), wing.at(MID, y(spring), -0.24), wing.right, depth=0.1, **white)
    for p in over:
        plate(b, p, wing.at(MID, y(spring), -0.25), wing.right, depth=0.02, color=(74, 66, 58), mat=GLASS)
        for r, c in ((0.62, (150, 128, 84)), (0.4, (96, 122, 112)), (0.2, (150, 82, 60))):
            m = shapely.affinity.translate(ellipse(0.5 * r, 0.62 * r), p.centroid.x, 0.04).intersection(p.buffer(-0.03))
            if not m.is_empty:
                plate(f, m.difference(m.buffer(-0.025)), wing.at(MID, y(spring), -0.225), wing.right, depth=0.012, color=c, mat=GLASS)
    # Gable of the main roof: boards, a wheel with one small blue window.
    k, top = slope, y(13.99)
    barge(b, f, gab, 0.5, 5.35, y(10.0 - 0.1 - 0.55 * k), k, 0.56, [(1.75, 2.0), (0.72, 1.12), (0.35, 0.68)], **white)
    plate(b, shapely.Polygon([(-2.3, 0), (2.3, 0), (0, 2.3 * k)]), gab.at(0.5, top - 2.3 * k), gab.right, depth=0.05, **white)
    plate(b, wheel(0.6).difference(shapely.box(-0.26, -0.26, 0.26, 0.26)), gab.at(0.5, top - 1.46, 0.05), gab.right, depth=0.12, side=white["color"], **white)
    plate(b, shapely.box(-0.26, -0.26, 0.26, 0.26), gab.at(0.5, top - 1.46, 0.05), gab.right, depth=0.03, color=(70, 104, 150), mat=GLASS)
    for m in range(9):
        s = 0.35 + m * 0.23
        for a in (-1, 1):
            plate(f, shapely.Point(0, 0).buffer(0.07, quad_segs=2), gab.at(0.5 + a * s, top - s * k - 0.17, 0.66), gab.right, depth=0.035, side=white["color"], **white)
    for a in (-1, 1):
        gab.pier(f, 0.5 + a * 0.84 - 0.08, 0.5 + a * 0.84 + 0.08, top - 1.75, top - 1.2, 0.5, **white)
    # The two side gables, plainer.
    k = 2.1 / 2.6
    for q in (faces["west"], faces["east"]):
        barge(b, f, q, -0.2, 3.08, y(9.95 - 0.1 - 0.5 * k), k, 0.51, [(2.1, 2.2), (0.6, 0.94), (0.3, 0.6)], dots=10, **white)
        q.ledge(b, -2.8, 2.4, y(9.2), y(9.46), 0.3, **white)
        dentils(f, q, -2.6, 2.2, y(9.02), 0.16, 0.18, w=0.1, step=0.24, **white)
        for s in (-1.35, 0.95):
            pane(b, q, s, y(6.42), 0.95, 2.08, arched)
            hood(b, q, s, y(6.42), 1.0, 2.1, band=0.2, out=0.08, **clay)
            pane(b, q, s, y(2.2), 0.95, 2.5, win(0.95, 2.5))
            hood(b, q, s, y(2.2), 0.95, 2.5, "flat", band=0.16, out=0.08, **clay)
        pane(b, q, -0.2, y(9.85), 0.6, 0.9, win(0.6, 0.9))
        surround(b, q, -0.2, y(9.85), 0.6, 0.9, 0.12, 0.06, arch=False, **white)
    for q, s in ((faces["wall"], -6.2), (faces["side"], -5.2)):
        pane(b, q, s, y(6.42), 0.9, 2.08, win(0.9, 2.08, 1.0))
        hood(b, q, s, y(6.42), 0.95, 2.1, band=0.2, out=0.08, **clay)
        pane(b, q, s, y(2.2), 0.9, 2.5, win(0.9, 2.5))
        hood(b, q, s, y(2.2), 0.9, 2.5, "flat", band=0.16, out=0.08, **clay)
    for q, where in ((Face(F, "w", -4.6, brick), (4.2, 6.6, 9.0)), (Face(F, "e", 4.3, brick), (4.2, 6.6, 9.0)), (Face(F, "n", 10.7, brick), (-2.8, 0.0, 2.6))):
        for s in where:
            for h, tall in ((2.3, 2.2), (5.9, 1.9)):
                pane(b, q, s, y(h), 0.9, tall, win(0.9, tall))
                hood(b, q, s, y(h), 0.9, tall, "flat", band=0.12, out=0.06, **clay)
    # Porch in the corner beside the wing: a golden oak door between leaded windows, turned columns in pairs, a small pediment.
    floor, P0, P1, V = 1.75, 0.95, 6.0, -11.0
    entry, side = Face(F, "s", V), Face(F, "e", P1)
    front(b, [F(P0, -9.7), F(P0, V), F(P1, V), F(P1, -7.0), F(5.3, -7.0)], g - 1.5, y(floor), **{"color": (150, 140, 124), "mat": STONE})
    ledge(b, [F(P0, V), F(P1, V), F(P1, -7.0)], y(floor - 0.12), y(floor + 0.03), 0.06, **stone)
    lid(b, [F(*p) for p in ((P0, V), (P1, V), (P1, -7.0), (5.3, -7.0), (5.3, -7.9), (P0, -7.9))], y(floor), color=(128, 122, 114), mat=STONE)
    line = [F(P0, -9.7), F(P0, V), F(P1, V), F(P1, -7.0), F(5.3, -7.0)]
    ledge(b, line, y(4.95), y(5.42), 0.0, 0.24, rear=True, **white)
    ledge(b, line, y(5.42), y(5.7), 0.34, **white)
    lid(b, [F(*p) for p in ((P0 - 0.2, V - 0.2), (P1 + 0.2, V - 0.2), (P1 + 0.2, -7.0), (5.3, -7.0), (5.3, -7.9), (P0, -7.9))], y(5.72), color=(120, 112, 108), mat=METAL)
    b.flat([up(F(*p), y(4.96)) for p in ((P0, -7.9), (P1, -7.9), (P1, V), (P0, V))], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(196, 200, 196), mat=PAINT, ao=0.45)
    dentils(f, entry, P0, P1, y(5.3), 0.12, 0.1, w=0.1, step=0.24, **white)
    dentils(f, side, V, -7.0, y(5.3), 0.12, 0.1, w=0.1, step=0.24, **white)
    posts = [(1.12, V + 0.16), (1.85, V + 0.16), (4.75, V + 0.16), (5.86, V + 0.16), (5.86, -9.2), (5.86, -7.2)]
    for p in posts:
        turned_post(b, F(*p), y(floor), y(4.95), 0.1, yaw=F.heading, **white)
    spans = [(entry, 1.12, 1.85), (entry, 1.85, 4.75), (entry, 4.75, 5.86), (side, V + 0.16, -9.2), (side, -9.2, -7.2)]
    for q, s0, s1 in spans:
        for h in (4.55, 4.93):
            b.beam(q.at(s0, y(h), -0.16), q.at(s1, y(h), -0.16), 0.07, 0.07, **white)
        n = int((s1 - s0) / 0.13)
        for m in range(1, n):
            f.box(q.at(s0 + (s1 - s0) * m / n, y(4.74), -0.16), (0.045, 0.34, 0.045), yaw=F.heading, **white)
        for s, a in ((s0, 1), (s1, -1)):  # small scrolls beside the heads of the columns
            plate(f, shapely.Polygon([(0, 0), (0, -0.42), (a * 0.1, -0.3), (a * 0.36, 0)]), q.at(s + a * 0.12, y(4.53), -0.18), q.right, depth=0.04, side=white["color"], **white)
    for q, s0, s1 in spans[2:]:
        for h in (0.14, 0.82):
            b.beam(q.at(s0, y(floor + h), -0.16), q.at(s1, y(floor + h), -0.16), 0.1, 0.08, **white)
        n = int((s1 - s0) / 0.17)
        for m in range(1, n):
            f.lathe([(0.03, 0.16), (0.05, 0.36), (0.025, 0.52), (0.035, 0.8)], center=q.at(s0 + (s1 - s0) * m / n, y(floor), -0.16), sides=6, **white)
    # The pediment over the steps.
    gable(b, [F(*p) for p in ((4.75, V - 0.1), (4.75, -9.0), (1.75, -9.0), (1.75, V - 0.1))], y(5.72), 0.95, over=0.25, thick=0.14, wall=(white["color"], PAINT), **white)
    # Door, side windows, lanterns.
    oak = {"color": (166, 112, 46), "mat": WOOD}
    back_ = {"color": (118, 74, 28), "mat": WOOD}
    d = 3.2
    plate(b, shapely.box(-0.85, 0, 0.85, 3.05).difference(shapely.box(-0.56, 0, 0.56, 2.9)), face.at(d, y(floor)), face.right, depth=0.14, side=white["color"], **white)
    plate(b, shapely.box(-0.56, 0, 0.56, 2.42), face.at(d, y(floor)), face.right, depth=0.05, **oak)
    plate(b, shapely.box(-0.56, 2.42, 0.56, 2.52), face.at(d, y(floor)), face.right, depth=0.1, **white)
    plate(b, shapely.box(-0.52, 2.55, 0.52, 2.88), face.at(d, y(floor)), face.right, depth=0.03, color=(44, 46, 46), mat=GLASS)
    for a in (-1, 1):
        plate(b, shapely.box(-0.13, 1.25, 0.13, 2.2), face.at(d + a * 0.28, y(floor)), face.right, depth=0.07, color=(40, 42, 42), mat=GLASS)
        plate(f, shapely.box(-0.19, 0.14, 0.19, 0.6).difference(shapely.box(-0.13, 0.2, 0.13, 0.54)), face.at(d + a * 0.28, y(floor)), face.right, depth=0.075, **back_)
        plate(f, shapely.Point(0, 0.88).buffer(0.17, quad_segs=5).difference(shapely.Point(0, 0.88).buffer(0.1, quad_segs=5)), face.at(d + a * 0.28, y(floor)), face.right, depth=0.075, **back_)
        plate(f, shapely.box(-0.17, 1.21, 0.17, 2.24).difference(shapely.box(-0.13, 1.25, 0.13, 2.2)), face.at(d + a * 0.28, y(floor)), face.right, depth=0.08, **back_)
        # Narrow windows with leaded glass in white frames, and an iron lantern on the wall between.
        s = d + a * 1.35
        pane(b, face, s, y(2.45), 0.42, 1.95, win(0.42, 1.95, 0.0, (0.14, 0.24)))
        surround(b, face, s, y(2.45), 0.42, 1.95, 0.14, 0.07, arch=False, **white)
        o = np.array(face.at(d + a * 0.98, y(3.75), 0.16))
        f.lathe([(0.0, -0.24), (0.05, -0.2), (0.09, -0.12)], center=o, sides=6, **IRON)
        f.lathe([(0.08, -0.12), (0.11, 0.12)], center=o, sides=6, color=(255, 206, 140), mat=LAMP, light=0.9, prog=WITH_LAMPS)
        f.lathe([(0.14, 0.12), (0.1, 0.17), (0.03, 0.24), (0.0, 0.32)], center=o, sides=6, **IRON)
        f.beam(face.at(d + a * 0.98, y(3.95), 0.0), face.at(d + a * 0.98, y(3.95), 0.18), 0.03, 0.03, **IRON)
    # Balcony over the porch under a hood of brown standing-seam metal.
    top = 5.75
    post_ = F(2.05, -9.2)
    turned_post(b, post_, y(top), y(8.3), 0.11, yaw=F.heading, **white)
    turned_post(b, F(4.4, -9.2), y(top), y(8.3), 0.11, yaw=F.heading, **white)
    balustrade(b, f, F(2.05, -9.2), F(4.4, -9.2), y(top), 0.95, step=0.16, posts=(False, False), **white)
    balustrade(b, f, F(1.05, -9.2), F(2.05, -9.2), y(top), 0.95, step=0.16, posts=(False, False), **white)
    balustrade(b, f, F(4.4, -9.2), F(4.4, -7.95), y(top), 0.95, step=0.16, posts=(False, False), **white)
    pane(b, face, d - 0.2, y(6.2), 0.85, 2.0, win(0.85, 2.0, 1.0))
    surround(b, face, d - 0.2, y(6.2), 0.85, 2.0, 0.16, 0.07, **white)
    copper = {"color": (122, 78, 70), "mat": METAL}
    roofed = [F(1.0, -9.45), F(4.6, -9.45), F(4.6, -7.9)]
    front(b, roofed, y(8.32), y(8.74), **white)
    b.flat([up(F(*p), y(8.32)) for p in ((1.0, -7.9), (4.6, -7.9), (4.6, -9.45), (1.0, -9.45))], [(0, 1, 2, 3), (3, 2, 1, 0)], **(white | {"ao": 0.5}))
    ledge(b, roofed, y(8.3), y(8.42), 0.08, **white)
    dentils(f, Face(F, "s", -9.45), 1.1, 4.5, y(8.46), 0.12, 0.07, w=0.12, step=0.42, **white)
    b.flat([up(F(1.0, -9.55), y(8.74)), up(F(4.68, -9.55), y(8.74)), up(F(4.3, -9.1), y(9.18)), up(F(1.0, -9.1), y(9.18))], [(0, 1, 2, 3)], **copper)
    b.flat([up(F(4.68, -9.55), y(8.74)), up(F(4.68, -7.85), y(8.74)), up(F(4.3, -7.85), y(9.18)), up(F(4.3, -9.1), y(9.18))], [(0, 1, 2, 3)], **copper)
    lid(b, F.rect(1.0, -9.1, 4.3, -7.85), y(9.18), **copper)
    for s in np.arange(1.35, 4.4, 0.55):
        f.beam(F.at(s, -9.55, y(8.77)), F.at(min(s, 4.3), -9.1, y(9.21)), 0.035, 0.05, **copper)
    # Stone steps with iron handrails, posts with urns at their head.
    n, run, low_ = 13, 0.3, -0.55
    for m in range(n):
        h = low_ + (floor - low_) * (n - m) / n
        b.box(F.at(3.3, V - run * (m + 0.5), y((h - 1.2) / 2)), (1.7, h + 1.2, run), yaw=F.heading, **stone)
    for a in (-1, 1):
        u = 3.3 + a * 1.0
        b.box(F.at(u, V - 0.2, y((floor - 1.0) / 2)), (0.42, floor + 1.0, 0.42), yaw=F.heading, **stone)
        turned_post(f, F(u, V - 0.2), y(floor), y(floor + 0.95), 0.1, sides=8, yaw=F.heading, **white)
        urn(f, F(u, V - 0.2), y(floor + 0.95), 0.13, 0.34, **white)
        foot, head = V - run * n, V - 0.35
        p, q = F.at(u - a * 0.1, foot, y(low_ + 0.9)), F.at(u - a * 0.1, head, y(floor + 0.9))
        f.tube([p, q], 0.025, sides=5, **IRON)
        for t in (0.0, 0.33, 0.66):
            f.beam(np.add(p, np.subtract(q, p) * t), np.add(p, np.subtract(q, p) * t) - (0, 0.95, 0), 0.03, 0.03, up=(1, 0, 0), **IRON)
        front_cheek = [F(u + 0.12, V), F(u + 0.12, foot), F(u - 0.12, foot), F(u - 0.12, V)]
        b.prism(shapely.Polygon(ccw(front_cheek)), y(low_ - 0.8), y(low_ + 0.12), **stone)
    # Two red chimneys, and the iron fence on its wall of grey blocks along the pavement.
    chimney(b, F, 4.6, -4.7, y(9.5), y(13.3), 0.6, 0.85, color=(150, 76, 66), cap=(140, 70, 60))
    chimney(b, F, -3.9, -5.6, y(9.8), y(13.2), 0.85, 0.6, color=(150, 76, 66), cap=(140, 70, 60))
    chimney(b, F, -0.5, 9.2, y(9.4), y(12.4), 0.85, 0.6, color=(150, 76, 66), cap=(140, 70, 60))
    for s0, s1 in ((-8.6, 2.5), (4.1, 8.6)):
        post(b, F(s0, -16.4), F(s1, -16.4), y(-2.4), y(-0.95), 0.0, 0.4, rear=True, color=(138, 134, 126), mat=STONE)
        fence(f, [F(s0, -16.2), F(s1, -16.2)], y(-0.95), h=1.15, color=IRON["color"], step=0.15, posts=2.2)
    for s in (2.5, 4.1):
        b.box(F.at(s, -16.2, y(-0.9)), (0.4, 2.6, 0.4), yaw=F.heading, color=(138, 134, 126), mat=STONE)
    planting.mollie(S, F)
    S.place("vv-mollie", "Mollie Fontaine Taylor House", "Begun in 1886 as Noland Fontaine’s wedding present to his daughter Mollie, across the street from his own house. Later a lounge that opens a few nights a year.", F.rect(-5.8, -11.0, 6.0, 10.7), g, y(14.3))


def pillow(S):
    """Pillow-McIntyre House: a temple front of four tall columns before pink walls, with a wing of the 20th century."""
    F = S.frame(2083.0, -131.0, 180 - 9.0)
    g = level(83.5)
    b, f = S.on(g)
    y = lambda k: g + k
    pink = {"color": (186, 136, 130), "mat": BRICK}
    white = {"color": (236, 234, 228), "mat": PAINT}
    tiles = {"color": (84, 86, 90), "mat": MATTE}
    red = {"color": (142, 80, 66), "mat": BRICK}
    win = windows(b, (238, 236, 230), glass=(30, 36, 40), seed=0.83, level=0.010)
    sash, short = win(1.15, 2.75), win(1.15, 2.2)
    M, L, R = -2.35, -7.45, 2.75  # middle and sides of the old house
    block(b, F, L, -8.5, R, -1.0, g - 1.5, y(10.0), "sew", **pink)
    front(b, [F(R, -1.0), F(L, -1.0)], y(8.6), y(10.0), **pink)
    block(b, F, L, -1.0, 2.6, 7.6, g - 1.5, y(9.0), "wne", **pink)
    block(b, F, R, -7.5, 9.1, 7.4, g - 2.8, y(9.0), "senw", **pink)
    block(b, F, L, 7.6, -1.1, 13.7, g - 1.5, y(8.6), "enw", **pink)
    block(b, F, L + 0.2, 13.7, -1.5, 20.6, g - 1.5, y(3.9), "enw", **pink)
    # Roofs: the old house has its ridge along the street, the portico's roof runs into it.
    gable(b, F.rect(L, -8.5, R, -1.0), y(9.75), 1.35, over=0.1, thick=0.14, wall=(pink["color"], BRICK), **tiles)
    gable(b, [F(*p) for p in ((R, -13.35), (R, -5.0), (L, -5.0), (L, -13.35))], y(9.2), 1.62, over=0.42, thick=0.1, **white)
    gable(b, [F(*p) for p in ((R, -13.35), (R, -5.0), (L, -5.0), (L, -13.35))], y(9.3), 1.62, over=0.46, thick=0.08, **tiles)
    gable(b, [F(*p) for p in ((2.6, -1.4), (2.6, 7.6), (L, 7.6), (L, -1.4))], y(8.95), 1.0, over=0.25, thick=0.14, wall=(pink["color"], BRICK), **tiles)
    hip(b, F.rect(R, -7.5, 9.1, 7.4), y(9.0), 1.5, over=0.1, **tiles)
    gable(b, [F(*p) for p in ((-1.1, 7.6), (-1.1, 13.7), (L, 13.7), (L, 7.6))], y(8.6), 0.95, over=0.25, thick=0.14, wall=(pink["color"], BRICK), **tiles)
    gable(b, [F(*p) for p in ((-1.5, 13.7), (-1.5, 20.6), (L + 0.2, 20.6), (L + 0.2, 13.7))], y(3.9), 1.1, over=0.25, thick=0.14, wall=(pink["color"], BRICK), **tiles)
    # Raised gable ends of the old house with their pairs of chimneys.
    for u0, u1 in ((L - 0.02, L + 0.38), (R - 0.38, R + 0.02)):
        for v0, v1, h in ((-8.52, -7.0, 10.6), (-7.0, -5.9, 11.1), (-5.9, -3.6, 11.65), (-3.6, -2.5, 11.1), (-2.5, -0.98, 10.6)):
            b.prism(shapely.Polygon(ccw(F.rect(u0, v0, u1, v1))), y(9.4), y(h), **pink)
        for v in (-7.3, -2.2):
            chimney(b, F, (u0 + u1) / 2, v, y(10.4), y(12.7), 0.62, 1.15, color=(206, 188, 178), cap=(214, 204, 194))
    for u, v in ((1.9, 5.0),):
        chimney(b, F, u, v, y(8.8), y(11.2), 0.7, 1.1, color=(206, 188, 178), cap=(214, 204, 194))
    # Portico: brick floor, four fluted columns, entablature and pediment with blocks under every edge.
    floor, V = 0.75, -13.35
    front(b, [F(L, -8.5), F(L, V - 0.35), F(R, V - 0.35), F(R, -8.5)], g - 1.2, y(floor), **red)
    lid(b, F.rect(L, V - 0.35, R, -8.5), y(floor), color=(148, 92, 76), mat=BRICK)
    ledge(b, [F(L, -8.5), F(L, V - 0.35), F(R, V - 0.35), F(R, -8.5)], y(floor - 0.12), y(floor + 0.02), 0.05, color=(196, 188, 176), mat=STONE)
    for k in (-1.5, -0.5, 0.5, 1.5):
        fluted(b, f, F(M + k * 3.2, V + 0.3), y(floor), y(8.0), 0.4, F.heading, **white)
    for s in (L + 0.35, R - 0.35):  # flat piers where the entablature meets the wall
        Face(F, "s", -8.5).pier(b, s - 0.32, s + 0.32, y(floor), y(8.0), 0.12, **white)
    line = [F(L, -8.5), F(L, V), F(R, V), F(R, -8.5)]
    ledge(b, line, y(8.0), y(8.42), 0.0, 0.7, rear=True, **white)
    ledge(b, line, y(8.42), y(8.86), 0.05, 0.7, rear=True, **white)
    ledge(b, line, y(8.86), y(9.2), 0.42, 0.0, **white)
    b.flat([up(F(*p), y(8.02)) for p in ((L, -8.5), (R, -8.5), (R, V), (L, V))], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(214, 214, 208), mat=PAINT, ao=0.45)
    north, west, east = Face(F, "s", V), Face(F, "e", R), Face(F, "w", L)
    for q, s0, s1 in ((north, L, R), (west, V, -8.5), (east, V, -8.5)):
        dentils(f, q, s0, s1, y(8.7), 0.15, 0.16, w=0.13, step=0.25, **white)
    slope = 1.62 / 5.1
    plate(b, shapely.Polygon([(-5.1, 0), (5.1, 0), (0, 1.62)]), F.at(M, V, y(9.2)), north.right, depth=0.02, color=(226, 224, 218), mat=PAINT)
    for k in range(1, 21):
        s = k * 0.24
        for a in (-1, 1):
            f.box(north.at(M + a * s, y(9.2 + 1.62 - s * slope - 0.14), 0.2), (0.13, 0.13, 0.36), yaw=F.heading, **white)
    # Three bays under the portico: the door is in the western one.
    wall = Face(F, "s", -8.5, pink)
    door = 1.15
    for s in (M - 3.5, M):
        pane(b, wall, s, y(1.35), 1.15, 2.75, sash)
        surround(b, wall, s, y(1.35), 1.15, 2.75, 0.13, 0.06, arch=False, **white)
        hood(b, wall, s, y(1.35), 1.2, 2.85, "flat", band=0.14, out=0.12, **white)
    for s in (M - 3.5, M, door):
        pane(b, wall, s, y(5.2), 1.15, 2.2, short)
        surround(b, wall, s, y(5.2), 1.15, 2.2, 0.13, 0.06, arch=False, **white)
        hood(b, wall, s, y(5.2), 1.2, 2.3, "flat", band=0.12, out=0.12, **white)
    plate(b, shapely.box(-1.1, 0, 1.1, 3.35).difference(shapely.box(-0.75, 0, 0.75, 3.0)), wall.at(door, y(floor)), wall.right, depth=0.2, side=white["color"], **white)
    wall.ledge(b, door - 1.3, door + 1.3, y(floor + 3.35), y(floor + 3.62), 0.34, **white)
    plate(b, shapely.box(-0.75, 0, 0.75, 3.0), wall.at(door, y(floor)), wall.right, depth=0.02, color=(36, 38, 40), mat=GLASS)
    plate(b, shapely.box(-0.48, 0, 0.48, 2.25), wall.at(door, y(floor)), wall.right, depth=0.07, color=(52, 42, 38), mat=WOOD)
    for h in (2.25, 2.95):
        plate(b, shapely.box(-0.75, h, 0.75, h + 0.08), wall.at(door, y(floor)), wall.right, depth=0.09, **white)
    for s in (-0.55, 0.55):
        plate(b, shapely.box(-0.05, 0, 0.05, 3.0), wall.at(door + s, y(floor)), wall.right, depth=0.09, **white)
    o = np.array(F.at(door, -10.6, y(6.6)))
    f.beam(o, o + (0, 1.4, 0), 0.03, 0.03, up=(1, 0, 0), **IRON)
    f.lathe([(0.0, -0.4), (0.12, -0.32), (0.2, -0.24)], center=o, sides=6, **IRON)
    f.lathe([(0.18, -0.24), (0.24, 0.24)], center=o, sides=6, color=(255, 214, 158), mat=LAMP, light=1.1, prog=WITH_LAMPS)
    f.lathe([(0.29, 0.24), (0.18, 0.34), (0.04, 0.42), (0.0, 0.5)], center=o, sides=6, **IRON)
    for m in range(5):
        h = floor * (5 - m) / 5
        b.box(F.at(door, V - 0.35 - 0.34 * (m + 0.5), y((h - 0.8) / 2)), (2.6, h + 0.8, 0.34), yaw=F.heading, **red)
    carpet(b, F.rect(door - 0.9, -26.5, door + 0.9, V - 2.0), Drawn(), S.origin, 0.04, 2.0, color=(140, 84, 70), mat=BRICK)
    # West wing: cornice, a pair of windows above a broad one.
    w = Face(F, "s", -7.5, pink)
    ring = [F(R, -7.5), F(9.1, -7.5), F(9.1, 7.4), F(R, 7.4)]
    ledge(b, ring, y(8.05), y(8.5), 0.06, **white)
    ledge(b, ring, y(8.5), y(8.72), 0.36, **white)
    ledge(b, ring, y(8.72), y(9.05), 0.14, 0.2, rear=True, **white)
    for q, s0, s1 in ((w, R, 9.1), (Face(F, "e", 9.1), -7.5, 7.4)):
        dentils(f, q, s0, s1, y(8.34), 0.14, 0.18, w=0.12, step=0.25, **white)
    pair, broad = win(1.95, 2.1, 0.0, (0.98, 1.05)), win(2.75, 2.4, 0.0, (0.92, 1.7))
    c = 5.75
    pane(b, w, c, y(5.3), 1.95, 2.1, pair)
    surround(b, w, c, y(5.3), 1.95, 2.1, 0.15, 0.07, arch=False, **white)
    pane(b, w, c, y(1.35), 2.75, 2.4, broad)
    surround(b, w, c, y(1.35), 2.75, 2.4, 0.15, 0.07, arch=False, **white)
    for q, where in ((Face(F, "e", 9.1, pink), (-5.0, -1.7, 1.6, 4.9)), (Face(F, "w", L, pink), (-6.9, -3.0, 1.5, 5.4)), (Face(F, "w", L, pink), (9.6, 11.9)), (Face(F, "n", 7.4, pink), (4.4, 7.2)), (Face(F, "e", -1.1, pink), (9.6, 11.9))):
        for s in where:
            for h in (1.4, 5.2):
                pane(b, q, s, y(h), 1.15, 2.2, short)
                surround(b, q, s, y(h), 1.15, 2.2, 0.12, 0.06, arch=False, **white)
    S.place("vv-pillow", "Pillow-McIntyre House", "A Greek Revival house of about 1850, bought in 1873 by General Gideon Pillow. Its white columns went back up in 2020 after repair.", F.rect(L, V - 0.4, 9.1, 20.6), g, y(11.7))


def fluted(b, f, p, y0, y1, r, heading, flutes=20, **kw):
    """Tall column with flutes and a leafy capital. The flutes are real grooves in the fine mesh, laid over a plain shaft."""
    x, z = float(p[0]), -float(p[1])
    b.box((x, y0 + 0.14, z), (r * 2.9, 0.28, r * 2.9), yaw=heading, **kw)
    b.lathe([(r * 1.32, 0.28), (r * 1.36, 0.38), (r * 1.2, 0.46), (r * 1.22, 0.56), (r * 1.02, 0.64)], center=(x, y0, z), sides=20, **kw)
    top = y1 - y0 - 1.05
    shaft = [(r * 0.97, 0.64), (r * 0.97, top * 0.35), (r * 0.82, top)]
    b.lathe(shaft, center=(x, y0, z), sides=20, **kw)
    for k in range(flutes):
        a = 2 * np.pi * (k + 0.5) / flutes
        d = np.array([np.cos(a), 0, np.sin(a)])
        s = np.array([-d[2], 0, d[0]])
        for (r0, h0), (r1, h1) in zip(shaft, shaft[1:]):
            q = [np.array([x, y0 + h, z]) + d * (q_ + 0.035) + s * e * q_ * 0.055 for q_, h, e in ((r0, h0, -1), (r0, h0, 1), (r1, h1, 1), (r1, h1, -1))]
            f.flat(q, [(3, 2, 1, 0)], **kw)
            for e in (-1, 1):
                w = [np.array([x, y0 + h, z]) + d * (q_ + o) + s * e * q_ * 0.055 for q_, h, o in ((r0, h0, 0.0), (r0, h0, 0.035), (r1, h1, 0.035), (r1, h1, 0.0))]
                f.flat(w, [(0, 1, 2, 3) if e < 0 else (3, 2, 1, 0)], **(kw | {"ao": 0.75}))
    # Capital: a bell, two rings of leaves, scrolls below the corners of the slab.
    b.lathe([(r * 0.82, top), (r * 0.96, top + 0.05), (r * 0.84, top + 0.1), (r * 0.88, top + 0.5), (r * 1.18, top + 0.86)], center=(x, y0, z), sides=16, **kw)
    b.box((x, y1 - 0.08, z), (r * 2.75, 0.16, r * 2.75), yaw=heading, **kw)
    for ring_, (h, n) in enumerate(((top + 0.1, 8), (top + 0.42, 8))):
        for k in range(n):
            a = 2 * np.pi * (k + 0.5 * ring_) / n + heading
            d = np.array([np.cos(a), 0, np.sin(a)])
            s = np.array([-d[2], 0, d[0]]) * r * 0.3
            c = np.array([x, y0 + h, z])
            rows = [c + d * r * 0.92, c + d * r * 1.02 + (0, 0.26, 0), c + d * r * 1.32 + (0, 0.36, 0), c + d * r * 1.36 + (0, 0.27, 0)]
            wide = (0.9, 1.0, 0.7, 0.35)
            for (p0, w0), (p1, w1) in zip(zip(rows, wide), zip(rows[1:], wide[1:])):
                f.flat([p0 - s * w0, p0 + s * w0, p1 + s * w1, p1 - s * w1], [(3, 2, 1, 0), (0, 1, 2, 3)], **kw)
    for k in range(4):
        a = heading + np.pi / 4 + k * np.pi / 2
        q = np.array([x, y1 - 0.3, z]) + np.array([np.cos(a), 0, np.sin(a)]) * r * 1.5
        f.box(q, (0.2, 0.26, 0.2), yaw=a, **kw)


def build(S):
    mollie(S)
    pillow(S)
