"""The Scimitar Building, 1902: a marble newspaper house with round corners at Madison and B.B. King, now a hotel.

Both street fronts are measured in a photograph of July 2023 whose camera was solved from the survey, to a few centimetres.
On Third Street s runs from the north-west corner to the south; on Madison `M(x)` turns metres from that corner into places
on the north side, whose left end is the far one.
"""
import numpy as np
import shapely
from shapely import box, union_all

from .kit import *  # noqa: F403
from .site import rect

MARBLE, TRIM = stone(198, 189, 171), stone(205, 197, 180)
ROUGH = stone(192, 183, 163)
WORN = stone(150, 144, 131)  # the top of the cornice, black with a century of rain
CARVED = stone(178, 171, 155)
FRAME = (24, 26, 34)
BRONZE = paint(52, 66, 60)
IRON = paint(28, 29, 32)
GLASS_ = dict(frame=FRAME, use=HOTEL, blinds=0.45)
PALE = brick(196, 184, 160)

U0, V0, U1, V1 = -8.3, -23.2, 6.85, 23.25
CORNER = 2.71  # metres from the corner at which a round bay meets the wall
EDGE = 14.1  # where the finished marble of the Madison front ends
SILLS, TALL = (8.09, 12.17, 16.02), 2.36  # windows of the second to fourth floors
FIFTH, CROWN = (19.87, 22.07), 22.44  # sill and top of the arched windows, foot of the dentils
TOP = 24.85
PAIRS = {7.21: (0.84, 1.17), 15.77: (0.84, 1.17), 19.74: (0.84, 1.17), 22.81: (0.625, 0.84), 25.88: (0.84, 1.17), 29.84: (0.84, 1.17), 38.41: (0.84, 1.17)}
BOWS = (11.5, 34.12)
LEDGE = [(0, 0), (0.15, 0.24), (0.15, 0.34), (0, 0.38)]  # its fillets are only drawn from near
FILLETS = ((0.055, 0.05), (0.105, 0.135), (0.15, 0.245))
COURSE = [(0, 0), (0.14, 0.12), (0.14, 0.25), (0, 0.3)]


def rambler(p):
    """Marble above, bronze and glass round the corner below; the plain sides are pale brick."""
    S, E, N, W = p.faces((U0, V0, U1, V1))
    M = lambda x: N.L - x
    n = len(p.b.uv)
    _floors(W, PAIRS, BOWS, CORNER - 0.05, W.L - CORNER + 0.05)
    _floors(N, {M(6.8): (0.84, 1.13)}, (M(11.4),), M(EDGE), M(CORNER) + 0.05)
    for f, turn, middles in ((W, 180, BOWS), (N, 90, (M(11.4),))):
        for c in middles:
            _bow(p, f, c, turn)
    for v, turn in ((V1 - 1.5, 135), (V0 + 1.5, 225)):
        _corner(p, (U0 + 1.5, v), turn)
    _crown(W, 1.6, W.L - 1.6, [4.97, 9.36, 13.6, 21.24, 24.3, 31.9, 36.1, 40.5])
    _crown(N, M(EDGE), M(1.6), [M(9.2), M(4.57)])
    for f, places in ((W, ((7.21, 1), (22.81, 2), (38.41, 1))), (N, ((M(6.8), 2),))):
        for c, k in places:
            BALCONET.press(p.d, f, [c], SILLS[k] - 0.14, 0.0)
    _over_madison(N, M(6.9))
    _over_door(p, W)
    _gable(p, W)
    small_stones(p.b, 1.5, n)
    _toothing(p, N, M(EDGE))
    _base(p, W, S)
    _door(p, W)
    _shop(p, W, N, M)
    _sign(p, W)
    _plain_sides(p, S, E)
    p.place((U0, V0, U1, V1), 28)


def _floors(f, pairs, bows, a0, a1):
    """The flat wall of the four upper floors between a0 and a1; pairs: {middle: (half their distance, width)}."""
    low, step = 7.33, 3.95
    solid, edge = [], a0
    for c in sorted([*pairs, *bows]):
        half, wide = pairs.get(c, (0.84, 1.17))
        q, r = c - 2 * half, c + 2 * half
        if c in pairs:
            f.win(q, r, low, low + 3 * step, 3, 2, sash(wide, TALL, recess=0.22, bar=0.085, **GLASS_), **MARBLE)
            f.blocks([(c - half - wide / 2 - 0.12, c + half + wide / 2 + 0.12, h - 0.14, h) for h in SILLS], 0.08, 0.0, faces="flrtb", fine=True, **TRIM)
            solid.append((edge, q, low, low + 3 * step))
            edge = r
        else:
            solid.append((edge, c - 1.5, low, low + 3 * step))  # a little way in behind the bow
            edge = c + 1.5
    solid.append((edge, a1, low, low + 3 * step))
    f.blocks(solid, 0.0, faces="f", **MARBLE)
    # Fifth floor: arched windows in a wall that runs on above the bows.
    y0, y1 = low + 3 * step, CROWN
    lift = sum(FIFTH) / 2 - (y0 + y1) / 2
    solid, edge = [], a0
    for c in sorted([*pairs, *bows]):
        half, wide = pairs.get(c, (0.84, 1.17))
        f.win(c - 2 * half, c + 2 * half, y0, y1, 1, 2, sash(wide, FIFTH[1] - FIFTH[0], recess=0.22, bar=0.085, arch=1.0, lift=lift, **GLASS_), **MARBLE)
        solid.append((edge, c - 2 * half, y0, y1))
        edge = c + 2 * half
        for x in (c - half, c + half):
            hole = arch_shape(x, wide, *FIFTH, steps=10)
            f.sheet(hole.difference(hole.buffer(-0.085, join_style="mitre")).intersection(box(x - 1, FIFTH[1] - wide / 2 - 0.05, x + 1, 30)), 0.008, fine=True, color=FRAME, mat=PAINT)
            # The stones of the arch: joints that lean outwards.
            rays = [shapely.LineString([(x + (wide / 2 + r0) * np.cos(t), FIFTH[1] - wide / 2 + (wide / 2 + r0) * np.sin(t)) for r0 in (0.03, 0.5)]).buffer(0.011, cap_style="flat") for t in np.radians([25, 52, 78, 102, 128, 155])]
            f.sheet(shapely.MultiPolygon(rays), 0.004, fine=True, **tone(MARBLE, 0.6))
    solid.append((edge, a1, y0, y1))
    f.blocks(solid, 0.0, faces="f", **MARBLE)
    # Courses between the bows: the line under the second floor and the triple ledge under the fifth.
    cuts = [a0, *[x for c in sorted(bows) for x in (c - 1.5, c + 1.5)], a1]
    for q, r in zip(cuts[::2], cuts[1::2]):
        f.run(COURSE, 7.7, q, r, **TRIM)
        f.run(LEDGE, 19.26, q, r, **TRIM)
        for out, h in FILLETS:
            f.run([(out - 0.03, 0.0), (out + 0.025, 0.0), (out + 0.025, 0.05), (out - 0.01, 0.055)], 19.26 + h, q, r, fine=True, **TRIM)


def _bow(p, f, c, turn):
    """Shallow bow from the second to the fourth floor with two windows in its curve, on a carved basket."""
    r, half = 2.37, 40.8
    g = Round(p.b, p.d, f.plan(c, 0.58 - r), r, turn - half, turn + half, 13.6)
    s = lambda deg: np.radians(deg + half) * r
    holes = [g.window(s(a), s(e), h, h + TALL, GLASS_ | dict(blinds=0.0), sill=TRIM) for h in SILLS for a, e in ((-35.6, -6.1), (6.1, 35.6))]
    g.sheet(box(0, 7.95, g.L, 19.3).difference(union_all(holes)), 0.0, -0.17, rim=False, **MARBLE)
    _bands(p, g)
    lid(p.b, [g.plan(x, 0.17) for x in g.lines] + [f.plan(c + 1.5, -0.05), f.plan(c - 1.5, -0.05)], 19.63, **TRIM)
    for x, y in ((s(-20.8), 0), (s(20.8), 0)):  # plain panels between the floors
        g.sheet(union_all([box(x - 0.5, h + TALL + 0.55, x + 0.5, h + TALL + 0.57) for h in SILLS[:2]]), 0.004, fine=True, **tone(MARBLE, 0.7))
    _basket(p, g.c, turn, half, r, 7.02, 7.72)


def _bands(p, g):
    """The two courses of the front carried round a bay."""
    g.band(COURSE, 7.7, **TRIM)
    g.band(LEDGE, 19.26, **TRIM)
    near = Round(p.d, p.d, g.c, g.r, np.degrees(g.a0), np.degrees(g.a0 + g.L / g.r), 7.0)
    for out, h in FILLETS:
        near.band([(out - 0.03, 0.0), (out + 0.025, 0.0), (out + 0.025, 0.05), (out - 0.01, 0.055)], 19.26 + h, **TRIM)


def _corner(p, c, turn):
    """Round bay at a corner from the second floor to a drum above the roof."""
    r, half = 1.93, 84.0
    g = Round(p.b, p.d, c, r, turn - half, turn + half, 14.0)
    s = lambda deg: np.radians(deg + half) * r
    holes = []
    for a, e in ((-66.5, -37.5), (-18.5, 18.5), (37.5, 66.5)):
        holes += [g.window(s(a), s(e), h, h + TALL, GLASS_ | dict(blinds=0.0), sill=TRIM) for h in SILLS]
        holes.append(g.window(s(a), s(e), *FIFTH, GLASS_ | dict(blinds=0.0), arch=True))
    g.sheet(box(0, 7.95, g.L, CROWN + 0.3).difference(union_all(holes)), 0.0, -0.17, rim=False, **MARBLE)
    _bands(p, g)
    # Dentils, blocks and the great ring of the cornice, then the plain drum.
    g.band([(0.06, 0.0), (0.06, 0.26)], CROWN, **TRIM)
    for k in np.arange(0.12, g.L, 0.2):
        g.sheet(box(k, CROWN + 0.02, k + 0.09, CROWN + 0.25), 0.064, fine=True, **tone(MARBLE, 0.36))
    g.band([(0.06, 0.0), (0.12, 0.04), (0.12, 0.3), (0.5, 0.34), (0.5, 0.52)], CROWN + 0.26, **TRIM)
    g.band([(0.5, 0.0), (0.57, 0.1), (0.6, 0.3), (-0.1, 0.42)], CROWN + 0.78, **WORN)
    for x in g.row(0.72):
        t = Face(p.b, p.d, g.plan(x - 0.01), g.plan(x + 0.01))
        t.blocks([(-0.12, 0.14, CROWN + 0.3, CROWN + 0.58)], 0.44, 0.1, faces="flrb", fine=True, **TRIM)
    cone(p.b, c, [(1.85, CROWN + 1.1), (1.85, 25.1), (1.9, 25.12), (1.9, 25.2), (0, 25.26)], 24, **tone(MARBLE, 0.94))
    for deg in (-76, -28, 28, 76):
        x = s(deg)
        t = Face(p.b, p.d, g.plan(x - 0.05), g.plan(x + 0.05))
        FESTOON.press(p.d, t, [0.05], 21.2, 0.02, 1.05)
        LION.press(p.d, t, [0.05], 22.2, 0.03)
    _basket(p, c, turn, half + 12, r, 7.02, 7.72)


def _basket(p, c, turn, half, r, y0, y1):
    """The carved bowl under a bay: bands of leaves that swell out from a flat foot. It ends inside the wall."""
    profile = np.array([(0.46, 0.0), (0.74, 0.16), (0.96, 0.66), (1.04, 1.0)]) * [r, y1 - y0] + [0, y0]
    a = np.radians(np.linspace(turn - half, turn + half, 17))
    for k, ((r0, h0), (r1, h1)) in enumerate(zip(profile, profile[1:])):
        for odd in (0, 1):
            i = np.arange(odd, len(a) - 1, 2)
            q = [np.stack([c[0] + rr * np.cos(a[j]), np.full(len(j), h), -(c[1] + rr * np.sin(a[j]))], 1) for rr, h, j in ((r0, h0, i), (r0, h0, i + 1), (r1, h1, i + 1), (r1, h1, i))]
            quads(p.b, np.stack(q, 1), ao=0.78 + 0.08 * k, **tone(CARVED, 1.04 if (odd + k) % 2 else 0.88))
    # Scrolls of leaves standing out of the bowl, in two rows.
    n = int(round(half / 5.5))
    for k in range(-n, n + 1):
        t = np.radians(turn + k * (half - 5) / n)
        q, w = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)])
        at = lambda rr, h, x: up(np.asarray(c) + q * rr * r + w * x, y0 + h * (y1 - y0))
        x, turned_ = 0.075 * r / 1.93, 1 if k % 2 else -1
        for foot, tip, wide, k1 in ((0.05, 0.52, 1.0, 1.0), (0.42, 0.97, 1.25, 1.16)):
            bulge = lambda h: float(np.interp(h, [0.0, 0.16, 0.66, 1.0], [0.46, 0.74, 0.96, 1.04])) + 0.035
            mid = (foot + tip) / 2
            p.d.flat([at(bulge(foot), foot, turned_ * x), at(bulge(mid) + 0.03, mid, x * 1.5 * wide), at(bulge(tip), tip, -turned_ * x), at(bulge(mid) + 0.01, mid, -x * 1.5 * wide)], [(0, 1, 2, 3)], **tone(CARVED, k1))


def _crown(f, a0, a1, festoons):
    """Dentils, blocks, cornice and the plain parapet of one side."""
    b = CROWN
    f.wall(a0, a1, b, b + 0.8, 0.0, **MARBLE)
    crest(f, b, "dentil", 0.07, 0.27, 0.2, 0.11, a0, a1, TRIM, 0.09)
    f.run([(0.0, -0.05), (0.05, -0.03), (0.05, 0.0), (0.0, 0.0)], b, a0, a1, fine=True, **TRIM)
    ends = (a0 > 1.3, True)  # on Madison it turns the corner
    f.run([(0.07, 0.0), (0.12, 0.04), (0.12, 0.3), (0.5, 0.34), (0.5, 0.52)], b + 0.26, a0, a1, caps=ends, **TRIM)
    f.run([(0.5, 0.0), (0.57, 0.1), (0.6, 0.3), (0, 0.42)], b + 0.78, a0, a1, caps=ends, **WORN)
    f.studs(f.row(0.85, a0 + (1.1 if a0 > 1.3 else 0.1), a1 - 1.1), 0.26, b + 0.3, b + 0.58, 0.44, 0.1, "flrb", **TRIM)
    f.wall(a0, a1, b + 1.1, TOP - 0.1, 0.0, **tone(MARBLE, 0.95))
    f.run([(0, 0), (0.05, 0.02), (0.05, 0.1), (-0.3, 0.12)], TOP - 0.1, a0, a1, **TRIM)
    FESTOON.press(f.d, f, festoons, 21.22, 0.0)


def _over_madison(f, c):
    """Moulded frame and cartouche round the second-floor windows over the way in from Madison."""
    a, e, h = c - 1.8, c + 1.8, 10.95
    f.blocks([(a, a + 0.32, 8.0, h - 0.5), (e - 0.32, e, 8.0, h - 0.5), (c - 0.2, c + 0.2, 8.0, h - 0.5), (a, e, h - 0.48, h - 0.2)], 0.09, 0.0, faces="flrt", **TRIM)
    f.run([(0.0, 0), (0.1, 0.03), (0.22, 0.12), (0.22, 0.2), (0, 0.24)], h - 0.2, a - 0.05, e + 0.05, **TRIM)
    CARTOUCHE.press(f.d, f, [c], h + 0.05, 0.12, 0.62)
    f.studs([a + 0.16, e - 0.16], 0.2, h - 0.86, h - 0.66, 0.13, 0.09, **CARVED)


def _over_door(p, f):
    """Little pedimented frame with slim columns round the narrow windows above the entrance."""
    a, e, h = 20.8, 24.56, 10.3
    m = (a + e) / 2
    f.blocks([(a + 0.22, e - 0.22, h - 0.3, h)], 0.24, 0.0, faces="flrb", **TRIM)
    f.run([(0.24, 0), (0.3, 0.04), (0.38, 0.2), (0.38, 0.27), (0, 0.3)], h, a, e, **TRIM)
    gable_ = shapely.Polygon([(a + 0.3, h + 0.27), (e - 0.3, h + 0.27), (m, 11.2)])
    f.sheet(gable_, 0.2, **CARVED)
    for s in (-1, 1):  # raking cornice, dark with rain
        foot, top = m + s * (e - a) / 2, 11.36
        q = [(foot, h + 0.27), (m, top), (m, top - 0.2), (foot - s * 0.42, h + 0.27)]
        f.sheet(shapely.Polygon(q), 0.38, 0.2, **WORN)
    ROSE.press(f.d, f, [m - 0.55, m, m + 0.55], [h + 0.45, h + 0.62, h + 0.45], 0.2, [0.7, 1.0, 0.7])
    for x in (a + 0.45, m, e - 0.45):
        q = f.plan(x, 0.17)
        cone(p.b, q, [(0.13, 7.98), (0.13, 8.12), (0.085, 8.16), (0.075, h - 0.62), (0.14, h - 0.4), (0.15, h - 0.3)], 8, **TRIM)


def _gable(p, f):
    """The scrolled gable with a great cartouche on the parapet over the entrance."""
    m = 22.8
    half = [(0, 25.0), (1.4, 25.02), (1.5, 25.12), (1.55, 25.28), (1.72, 25.36), (1.95, 25.34), (2.15, 25.2), (2.45, 25.02), (2.9, 24.92), (3.7, TOP)]
    shape = shapely.Polygon([(m - 3.7, TOP - 0.02), (m + 3.7, TOP - 0.02), *[(m + x, y) for x, y in half[::-1]], *[(m - x, y) for x, y in half]])
    f.sheet(shape, 0.0, -0.3, **MARBLE)
    back = p.face(f.plan(f.L, -0.3), f.plan(0.0, -0.3))
    back.sheet(shapely.affinity.scale(shape, -1, 1, origin=(f.L / 2, 0)), 0.0, **MARBLE)
    for s in (-1, 1):
        f.sheet(shapely.Point(m + s * 1.8, 25.12).buffer(0.2, quad_segs=3), 0.06, 0.0, fine=True, **tone(TRIM, 0.94))
    CARTOUCHE.press(p.b, f, [m], 24.42, 0.04, 1.2)


def _toothing(p, f, s):
    """The far end on Madison: rough stones and a bracket still wait for a neighbour that was never built."""
    side = p.face(f.plan(s, -0.75), f.plan(s, 0.0))
    side.wall(0, side.L, f.low(s) - 1, 7.33, **ROUGH)
    side.wall(0, side.L, 7.33, TOP, **MARBLE)
    p.face((U1, V1 - 0.75), f.plan(s, -0.75)).wall(0, s, f.low(s) - 1, TOP, **PALE)
    side.run([(0.07, 0.0), (0.12, 0.04), (0.12, 0.3), (0.5, 0.34), (0.5, 0.52)], CROWN + 0.26, 0, side.L, caps=(True, False), **TRIM)
    side.run([(0.5, 0.0), (0.57, 0.1), (0.6, 0.3), (0, 0.42)], CROWN + 0.78, 0, side.L, caps=(True, False), **WORN)
    f.blocks([(s - 0.02, s + 0.26, 12.3, CROWN)], 0.09, 0.0, faces="flr", **TRIM)
    stones = [(s - 0.8, s, h, h + 0.34) for h in np.arange(5.62, 9.6, 0.5)]
    f.blocks(stones, 0.0, -0.5, faces="flbt", **ROUGH)
    f.blocks([(s - 0.7, s, q[3], q[3] + 0.16) for q in stones], -0.1, -0.5, faces="fl", **ROUGH)
    for k, q in enumerate(stones):
        f.rubble(q[2], q[3], s0=q[0], s1=q[1], seed=k, course=0.34, wide=(0.35, 0.5), high=0, thin=0, **ROUGH)
    f.blocks([(s - 0.95, s, 12.0, 12.24), (s - 1.15, s, 5.34, 5.56)], 0.12, -0.5, **TRIM)
    for w, h0, h1 in ((0.62, 11.0, 12.0), (0.8, 5.05, 5.34)):
        f.sheet(shapely.Polygon([(s - 0.18, h0), (s, h0), (s, h1), (s - w, h1), (s - w * 0.8, h1 - (h1 - h0) * 0.35), (s - 0.3, h1 - (h1 - h0) * 0.6)]), 0.04, -0.45, **CARVED)


def _base(p, W, S):
    """Rock-faced basement and grooved ground floor of the southern half, with its tall narrow windows."""
    a0, a1 = 25.25, W.L
    low = W.lowest(a0, a1)
    W.wall(19.9, 20.12, W.low(20) - 1, 7.72, 0.0, **MARBLE)
    n = len(p.b.uv)
    lower = {27.03: 0.97, 29.2: 0.97, 30.9: 0.97, 33.36: 0.97, 35.14: 0.97, 37.61: 0.9, 39.36: 0.94}
    foot = lambda x: -0.35 if x > 32 else 0.35
    holes = [box(x - w / 2, foot(x), x + w / 2, 2.0) for x, w in lower.items()]
    W.cut(holes, low - 1.0, 3.34, 0.3, a0, a1 + 0.1, 0.1, reveal=tone(ROUGH, 0.8), **ROUGH)
    W.blocks([(a0, a1, low - 1, 3.34)], 0.1, 0.0, faces="r", **ROUGH)
    turn = CORNER + 0.3  # the same round the corner, as far as the brick
    S.wall(-0.1, turn, low - 1, 3.34, 0.1, **ROUGH)
    craggy(p.b, n, (0.72, 0.74))
    for f, q, r in ((W, a0, a1), (S, -0.1, turn)):
        f.blocks([(q, r, 3.34, 3.36)], 0.1, 0.0, faces="ft", **ROUGH)
    n = len(p.b.uv)
    upper = {26.9: 1.1, 29.2: 0.97, 30.9: 1.14, 33.36: 1.12, 35.14: 0.93, 37.61: 0.83, 39.36: 0.94, 43.35: 2.1}
    tall = [box(x - w / 2, 3.36, x + w / 2, 6.74) for x, w in upper.items()]
    W.cut(tall, 3.36, 7.02, 0.32, a0, a1, 0.0, reveal=tone(MARBLE, 0.85), **MARBLE)
    S.wall(0, turn, 3.36, 7.02, **MARBLE)
    grooved(p.b, n, 0.41)
    W.blocks([(x - w / 2, x + w / 2, 3.36, 3.36) for x, w in upper.items()], 0.0, -0.32, faces="t", **tone(MARBLE, 0.85))
    # Plain above; at the corner a shelf for the bowl of the round bay.
    W.wall(a0, a1 - CORNER + 0.42, 7.02, 7.72, **MARBLE)
    S.wall(CORNER - 0.42, CORNER, 7.02, 7.72, **MARBLE)
    lid(p.b, [W.plan(a1), S.plan(CORNER), W.plan(a1 - CORNER)], 7.02, **MARBLE)
    for x, w in upper.items():
        W.pane(x - w / 2, x + w / 2, 3.36, 6.74, -0.3, (1, 2), bar=0.09, **(GLASS_ | dict(use=OFFICE, blinds=0.6)), color=FRAME)
    for x, w in lower.items():
        W.pane(x - w / 2, x + w / 2, foot(x), 2.0, -0.18, (1, 2), bar=0.08, **(GLASS_ | dict(use=OFFICE, blinds=0.6)), color=FRAME)


def _door(p, W):
    """The hotel's door on Third Street: a stone bay with a deep round arch, a flat black canopy on rods."""
    b, d = p.b, p.d
    a, e, m, out = 20.1, 25.3, 22.75, 0.35
    g = W.low(m, 1.0)
    n = len(b.uv)
    hole = arch_shape(m, 2.9, g + 0.02, 5.94, steps=16)
    W.cut([hole], g - 1.2, 7.72, 0.85, a, e, out, reveal=tone(TRIM, 0.92), **TRIM)
    W.blocks([(a, e, g - 1.2, 7.72)], out, 0.0, faces="lr", **TRIM)
    grooved(b, n, 0.41)
    # Rings of the arch, keystone with a shield, impost and framed panels beside the door.
    W.hood(hole, 0.12, out + 0.05, above=4.5, back=out, **TRIM)
    wedge = shapely.Polygon([(m - 1.2, 5.68), (m + 1.2, 5.68), (m + 0.85, 6.67), (m - 0.85, 6.67)]).difference(hole.buffer(0.12))
    W.sheet(wedge, out + 0.02, out, fine=True, **TRIM)
    CONSOLE.press(d, W, [m], 5.96, out + 0.02, 0.78)
    CARTOUCHE.press(d, W, [m], 6.9, out + 0.02, 0.6)
    for q, r in ((a, m - 1.45), (m + 1.45, e)):
        W.run([(0, 0), (0.05, 0.03), (0.09, 0.12), (0.09, 0.2), (0, 0.22)], 4.34, q, r, out=out, fine=True, **TRIM)
        W.blocks([(q + 0.12, r - 0.12, g + 0.3, 4.26)], out + 0.012, out, faces="f", fine=True, **TRIM)
        W.blocks([(q + 0.22, q + 0.27, g + 0.6, 4.1), (r - 0.27, r - 0.22, g + 0.6, 4.1), (q + 0.22, r - 0.22, g + 0.55, g + 0.6), (q + 0.22, r - 0.22, 4.1, 4.15)], out + 0.03, out + 0.012, fine=True, **tone(TRIM, 0.9))
    W.run([(out, 0), (out + 0.06, 0.03), (out + 0.12, 0.12), (out + 0.24, 0.2), (out + 0.24, 0.3), (0, 0.36)], 7.66, a - 0.02, e + 0.02, **TRIM)
    # Glass in the arch, doors under it.
    inside = GLASS_ | dict(use=HOTEL, blinds=0.0, level=0.03)
    W.pane(m - 1.45, m + 1.45, 2.75, 5.94, out - 0.83, (2, 2), bar=0.09, **inside, color=FRAME)
    W.pane(m - 1.45, m + 1.45, g + 0.02, 2.75, out - 0.83, (2, 1), bar=0.12, **(inside | dict(shop=True, use=HOTEL + ONE_ROOM, seed=LOBBY)), color=FRAME)
    W.blocks([(m - 1.45, m + 1.45, g - 1.2, g + 0.02)], out, out - 0.85, faces="ft", **tone(ROUGH, 0.9))
    W.blocks([(m - 0.1, m - 0.05, g + 0.9, g + 1.6), (m + 0.05, m + 0.1, g + 0.9, g + 1.6)], out - 0.76, out - 0.82, faces="flrtb", fine=True, **metal(190, 186, 176))
    W.blocks([(24.22, 24.24, 1.2, 1.62)], 0.12, -0.3, faces="l", fine=True, **IRON)
    W.number("179", m, 2.86, out - 0.8, 0.2)
    cs, ce, ch, reach = 19.35, 25.5, 2.45, 1.75
    W.blocks([(cs, ce, ch, ch + 0.3)], reach, out, soft=0.5, **IRON)
    W.sheet(box(cs + 0.05, ch - 0.004, ce - 0.05, ch), reach, fine=True, **IRON)
    under = W.sub(cs, ce, out)
    under.blocks([(0.1, under.L - 0.1, ch - 0.02, ch)], reach - out - 0.06, 0.05, faces="b", soft=0.9, fine=True, **paint(206, 176, 120))
    letters(W, "HOTEL", m - 0.4, ch + 0.06, 0.18, paint(236, 236, 230), "montserrat", 0.12, weight=600, out=reach + 0.01, depth=0.01, fine=True)
    side = p.face(W.plan(cs, 0.0), W.plan(cs, reach))  # the name again on the end that faces Madison
    letters(side, "HOTEL", side.L - 0.62, ch + 0.06, 0.18, paint(236, 236, 230), "montserrat", 0.12, weight=600, out=0.01, depth=0.01, fine=True)
    for x in (cs + 0.45, ce - 0.45):
        d.beam(W.at(x, ch + 0.3, reach - 0.2), W.at(x, 5.0, out if a < x < e else 0.0), 0.035, 0.035, **IRON)
        d.box(W.at(x, ch + 0.36, reach - 0.2), (0.12, 0.12, 0.12), **IRON)
    p.lamp(*W.plan(m, 1.0), 2.3, 260.0, "ledWarm")


def _shop(p, W, N, M):
    """Bronze and glass round the corner: show windows, a canopy hung with bulbs, the name standing on it, a row of lights above."""
    b, d = p.b, p.d
    end, far = 19.9, 13.5  # how far it runs along Third Street and Madison
    foot, under, top, light = 1.08, 3.9, 4.28, 5.94
    corner = (U0, V1)
    line = [N.plan(M(far)), corner, W.plan(end)]
    glass = dict(frame=FRAME, use=SHOP + ONE_ROOM, shop=True, level=0.03, blinds=0.0, bar=0.004, recess=0.0, seed=TABLES)
    # Stone foot down to the pavement, dark piers, glass between them.
    for f, a, e in ((W, 0.0, end), (N, M(far), M(9.35)), (N, M(5.4), M(0.0))):
        g = f.lowest(a, e)
        f.blocks([(a, e, g - 1.0, foot)], 0.0, -0.3, faces="flrt", **tone(TRIM, 0.95))
    piers = [(W, q) for q in ((0.0, 0.79), (4.63, 5.23), (9.3, 9.93), (13.61, 14.32), (19.55, end))] + [(N, (M(e), M(a))) for a, e in ((0.0, 0.76), (4.7, 5.4), (9.35, 9.6), (13.3, far))]
    for f, (a, e) in piers:
        f.blocks([(a, e, foot, under)], -0.06, -0.3, faces="flr", **IRON)
    panes = [(W, 0.79, 4.63), (W, 5.23, 9.3), (W, 9.93, 13.61), (W, 14.32, 19.55), (N, M(13.3), M(9.6)), (N, M(4.7), M(0.76))]
    for f, a, e in panes:
        f.win(a, e, foot, under, 1, 1, glass | dict(w=e - a, h=under - foot), out=-0.24, color=FRAME, mat=PAINT)
        f.along(a)
    bars = {W: (2.7, 7.25, 11.75, 16.1, 18.0), N: (M(11.5), M(2.7))}
    for f, S in bars.items():
        f.studs(S, 0.08, foot, under, -0.15, -0.24, "flr", False, **IRON)
    for f, a, e in panes:
        f.blocks([(a, e, foot, foot + 0.12), (a, e, 3.2, 3.27)], -0.15, -0.24, faces="ftb", **IRON)
    # Way in from Madison: a deep porch, dark, with doors at its back.
    a, e = M(9.35), M(5.4)
    g = N.low((a + e) / 2, 0.5)
    N.sub(0, N.L, -0.06).hollow(a, e, g - 0.02, under, 2.14, sides="lrt", **IRON)
    N.blocks([(a, e, g - 1, g + 0.03)], 0.0, -2.2, faces="ft", **stone(120, 118, 112))
    N.win(a, e, g + 0.03, under, 1, 2, glass | dict(w=(e - a) / 2, h=under - g - 0.03, bar=0.07, mull=((e - a) / 4, 0)), out=-2.2, color=FRAME, mat=PAINT)
    N.along(a)
    for f, a, e in ((W, 0.0, end), (N, M(far), M(0.0))):  # closed above the glass, where the canopy hides it only from above
        f.blocks([(a, e, under, top)], -0.02, -0.3, faces="fb", **IRON)
    # Canopy with its mitred corner, bulbs along the edge.
    run(b, line, [(0.0, 0.05), (1.5, 0.05), (1.5, 0.0), (1.7, 0.0), (1.7, 0.2), (1.76, 0.24), (1.76, 0.38), (0, 0.4)], under, **IRON)
    for f, a, e in ((W, -1.6, end), (N, M(far), N.L + 1.6)):
        BULBS.press(d, f, f.row(0.33, a, e), under - 0.05, 1.6)
        crest(f, under + 0.03, "arch", 1.708, 0.15, 0.17, 0.07, a, e, IRON, 0.03)
        hang = (a + 3.0, a + 7.3, a + 11.6, a + 15.9, a + 20.4) if f is W else (a + 0.6, a + 4.2, a + 8.0, a + 11.7)
        for s in hang:
            d.beam(f.at(s, top, 1.62), f.at(s, 5.86, 0.06), 0.03, 0.03, **IRON)
    letters(W, "HOTEL NAPOLEON", 9.32, top + 0.05, 0.575, paint(240, 240, 236), "montserrat", 0.28, weight=600, out=1.66, depth=0.08, fine=True)
    letters(N, "HOTEL NAPOLEON", M(7.6), top + 0.05, 0.575, paint(240, 240, 236), "montserrat", 0.28, weight=600, out=1.66, depth=0.08, fine=True)
    for f, x in ((W, 9.32), (N, M(7.6))):
        f.blocks([(x - 4.1, x + 4.1, top + 0.02, top + 0.06)], 1.66, 1.58, fine=True, **IRON)
    # Transom lights between bronze bars, bronze cornice.
    above = glass | dict(shop=False, use=OFFICE, level=0.02, blinds=0.0)
    for f, a, e, S in ((W, 0.0, end, (0.12, 1.9, 3.0, 4.8, 6.25, 7.9, 9.45, 10.75, 12.2, 13.8, 15.0, 16.5, 18.0, 19.78)),
                       (N, M(far), M(0.0), [M(x) for x in (13.38, 12.1, 10.2, 9.1, 7.8, 6.1, 4.8, 2.9, 1.75, 0.12)])):
        k = max(1, int(round((e - a) / 5)))
        f.win(a, e, top, light, 1, k, above | dict(w=(e - a) / k, h=light - top), out=-0.2, color=FRAME, mat=PAINT)
        f.studs(S, 0.13, top, light, 0.0, -0.2, "flr", False, **BRONZE)
        f.blocks([(a, e, top, top + 0.12), (a, e, light - 0.1, light)], -0.02, -0.2, faces="ftb", **BRONZE)
    run(b, line, [(-0.2, 0.0), (0.06, 0.0), (0.06, 0.2), (0.14, 0.26), (0.14, 0.4), (0.42, 0.5), (0.42, 0.62), (0.5, 0.7), (0.5, 0.78), (0, 0.84)], light, **BRONZE)
    crest(W, light + 0.27, "dentil", 0.15, 0.12, 0.16, 0.08, 0.0, end, BRONZE, 0.05)
    crest(N, light + 0.27, "dentil", 0.15, 0.12, 0.16, 0.08, M(far), M(0.0), BRONZE, 0.05)
    # Plain stone from there to the second floor; at the corner it is a shelf for the bowl.
    n = len(b.uv)
    for f, q, r in ((W, CORNER, end), (N, M(EDGE), M(CORNER))):
        f.wall(q, r, light + 0.8, 7.72, 0.0, **MARBLE)
    W.wall(0, CORNER, light + 0.8, 7.02, **MARBLE)
    N.wall(M(CORNER), N.L, light + 0.8, 7.02, **MARBLE)
    lid(b, [corner, W.plan(CORNER), N.plan(M(CORNER))], 7.02, **MARBLE)
    small_stones(b, 1.5, n)
    N.wall(M(EDGE), M(far), N.lowest(0, 2) - 1, light + 0.8, **TRIM).blocks([(M(far), M(far), N.lowest(0, 2) - 1, light + 0.8)], 0.0, -0.3, faces="r", **TRIM)
    for f, q in ((W, CORNER - 0.42), (N, M(CORNER))):  # the wall goes on for a hand's breadth beside the bowl
        f.wall(q, q + 0.42, 7.02, 7.72, **MARBLE)


def _sign(p, W):
    """Round sign with the hotel's monogram, square to Third Street."""
    b = p.b
    s, h, reach, r = 5.3, 9.25, 1.2, 0.86
    a, c = W.plan(s, 0.0), W.plan(s, 2.4)
    disc = shapely.affinity.scale(shapely.Point(reach, h).buffer(r, quad_segs=6), 1.0, 1.24)
    ear = shapely.Polygon([(reach + 0.3, h + 0.7), (reach + 0.98, h + 0.62), (reach + 0.9, h + 1.0), (reach + 0.55, h + 1.12)])
    disc = union_all([disc, ear]).buffer(0)
    for sgn, (q, e) in ((-1, (a, c)), (1, (c, a))):
        t = W.t * 0.13 * sgn
        f = Face(b, p.d, np.add(q, t), np.add(e, t))
        shape = disc if sgn < 0 else shapely.affinity.scale(disc, -1, 1, origin=(f.L / 2, 0))
        x = reach if sgn < 0 else f.L - reach
        f.sheet(shape, 0.0, -0.26 if sgn < 0 else None, **IRON)
        ring = shapely.affinity.scale(shapely.Point(x, h).buffer(r - 0.1, quad_segs=6), 1.0, 1.24)
        f.sheet(ring.difference(ring.buffer(-0.055)), 0.012, fine=True, color=(238, 238, 232), mat=PAINT, light=0.15, prog=WITH_POWER)
        f.text("HN", x, h - 0.4, 0.8, 0.015, "montserrat", weight=500, wide=1.2, depth=0.02, color=from_photo(240, 240, 234), mat=PAINT, light=0.2, prog=WITH_POWER)
    for y in (8.68, 10.16):
        b.beam(W.at(s, y, 0), W.at(s, y, 0.9), 0.07, 0.07, **IRON)


def _plain_sides(p, S, E):
    """Pale brick to the south and east, fire escapes, the roof."""
    b, d = p.b, p.d
    s0, south = CORNER + 0.3, 0.7  # the brick of the south side stands 0.7 m in front of the marble corner
    A = p.face((U0 + s0, V0 - south), (U1, V0 - south))
    S.wall(CORNER - 0.05, s0, 7.02, TOP, **MARBLE)
    p.face((U0 + s0, V0), (U0 + s0, V0 - south)).wall(0, south, A.lowest(0, 1) - 1, TOP, **PALE)
    side = p.face((U1, V0 - south), (U1, V1 - 0.75))
    for f, cols in ((A, 4), (side, 12)):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 2.6, **PALE)
        f.win(0, f.L, 2.6, 22.7, 5, cols, sash(1.0, 1.9, arch=0.25, frame=(70, 68, 64), use=HOTEL, blinds=0.5), **PALE)
        f.wall(0, f.L, 22.7, TOP, **PALE)
        f.blocks([(x - 0.35, x + 0.35, 0, TOP - 1) for x in np.linspace(0.4, f.L - 0.4, 3 if f is A else 7)], 0.16, 0.0, faces="flrt", **tone(PALE, 0.96))
    ladder(A, 3.2, 3.6, 5.0, 21.4, 4.02)
    ladder(A, 9.6, 3.6, 5.0, 21.4, 4.02)
    ring = [(U0 + 1.5, V0), (U0 + s0, V0), (U0 + s0, V0 - south), (U1, V0 - south), (U1, V1 - 0.75), (U0 + EDGE, V1 - 0.75), (U0 + EDGE, V1), (U0 + 1.5, V1), (U0, V1 - 1.5), (U0, V0 + 1.5)]
    roof(b, ring, 23.6, TOP, 0.32, (224, 224, 220), PALE, TRIM)
    house(b, rect(-3.2, -3, 6.4, 5.5), 23.5, 28, PALE)
    house(b, rect(0.2, -16.5, 3.2, -13), 23.5, 26, PALE)
    equipment(d, rect(-6.5, 7, 5.6, 20), 23.6, 15, 1.1, big=False)


# Ornaments -----------------------------------------------------------------------------------------------------------
def _balconet(b):
    """Iron balconet of four lyres on a thin stone shelf, a carved shield below it; 3.6 m wide."""
    w, z = 1.82, 0.46
    b.box((0, -0.05, z / 2), (2 * w, 0.1, z), skip=("-z",), **TRIM)
    b.box((0, 0.02, z / 2 + 0.03), (2 * w + 0.08, 0.05, z + 0.06), skip=("-z",), **TRIM)
    b.flat([(-1.3, -0.1, 0.3), (-0.45, -0.62, 0.1), (0.45, -0.62, 0.1), (1.3, -0.1, 0.3)], [(0, 1, 2, 3)], **tone(CARVED, 0.82))
    b.lathe([(0.0, 0.0), (0.2, 0.06), (0.28, 0.28), (0.24, 0.5), (0.0, 0.56)], sides=8, center=(0, -0.76, 0.14), **CARVED)
    for s in (-1, 1):  # leaves that sweep out from the shield under the shelf
        for x, y, r in ((0.42, -0.4, 0.2), (0.75, -0.27, 0.15), (1.02, -0.2, 0.1)):
            b.flat([(s * (x - r), y - r * 0.5, 0.17), (s * x, y - r, 0.2), (s * (x + r), y + r * 0.3, 0.3), (s * x, y + r * 0.6, 0.26)][::s], [(0, 1, 2, 3)], **tone(CARVED, 1.08))
    cell = 2 * w / 4 - 0.02
    for k in range(5):  # spears
        x = -w + 0.05 + k * cell
        b.beam((x, 0.04, z - 0.02), (x, 0.78, z - 0.02), 0.03, 0.03, **IRON)
        b.flat([(x - 0.05, 0.76, z), (x, 0.7, z + 0.03), (x + 0.05, 0.76, z), (x, 0.92, z)], [(0, 1, 2, 3)], **IRON)
    for k in range(4):
        c = -w + 0.05 + (k + 0.5) * cell
        for s in (-1, 1):
            curve = [(0.05, 0.08), (0.2, 0.16), (0.27, 0.32), (0.18, 0.46), (0.14, 0.6), (0.24, 0.72), (0.34, 0.66), (0.3, 0.56)]
            b.tube([(c + s * x, y, z + 0.02) for x, y in curve], 0.02, sides=3, **IRON)
        b.flat([(c - 0.09, 0.3, z), (c, 0.12, z + 0.03), (c + 0.09, 0.3, z), (c, 0.5, z)], [(0, 1, 2, 3)], **IRON)
    b.beam((-w + 0.05, 0.07, z), (w - 0.05, 0.07, z), 0.025, 0.03, **IRON)
    for x in (-w + 0.05, w - 0.05):
        for y in (0.07, 0.55):
            b.beam((x, y, 0), (x, y, z), 0.025, 0.03, **IRON)


def _festoon(b):
    """Bunch of leaves and fruit hung from a mask, 1.3 m tall."""
    leaf = lambda x, y, r, z, k: b.flat([(x - r, y, z), (x, y - r, z + 0.05), (x + r, y, z), (x, y + r, z + 0.05)], [(0, 1, 2, 3)], **tone(CARVED, k))
    for i, (y, r) in enumerate(((1.0, 0.17), (0.78, 0.15), (0.58, 0.13), (0.4, 0.11), (0.23, 0.08), (0.1, 0.05))):
        leaf(0.03 * (-1) ** i, y, r, 0.1, 1.1 if i % 2 else 0.86)
    for s in (-1, 1):
        for x, y, r, k in ((0.2, 1.06, 0.15, 0.9), (0.36, 0.95, 0.12, 1.12), (0.42, 1.16, 0.12, 0.84), (0.5, 1.02, 0.09, 1.05), (0.24, 0.8, 0.09, 0.8)):
            leaf(s * x, y, r, 0.05, k)
        b.flat([(s * 0.12, 0.98, 0.03), (s * 0.3, 0.6, 0.03), (s * 0.36, 0.66, 0.03), (s * 0.2, 1.04, 0.03)][::s], [(0, 1, 2, 3)], **tone(CARVED, 0.95))
    b.lathe([(0.0, 0.0), (0.12, 0.05), (0.16, 0.18), (0.12, 0.31), (0.0, 0.36)], sides=6, center=(0, 0.96, 0.06), **CARVED)


def _lion(b):
    """Lion's head over a bunch of leaves."""
    b.lathe([(0.0, 0.0), (0.13, 0.05), (0.2, 0.2), (0.17, 0.36), (0.0, 0.42)], sides=8, center=(0, -0.16, 0.08), **TRIM)
    b.box((0, -0.02, 0.26), (0.13, 0.13, 0.12), skip=("-z",), **TRIM)
    for x in (-0.075, 0.075):
        b.box((x, 0.09, 0.27), (0.05, 0.035, 0.02), skip=("-z",), **tone(CARVED, 0.45))
    b.box((0, -0.07, 0.325), (0.09, 0.03, 0.01), skip=("-z",), **tone(CARVED, 0.45))


def _cartouche(b):
    """Egg-shaped shield with a thick rim under a shell, a scroll at each shoulder and leaves at its foot; 1.35 m tall."""
    half = [(0.0, 0.0), (0.17, 0.12), (0.31, 0.34), (0.39, 0.6), (0.4, 0.84), (0.32, 1.02), (0.17, 1.12)]
    line = np.array([*half, (0.0, 1.15), *[(-x, y) for x, y in half[:0:-1]]])
    middle = np.array([0.0, 0.64])
    rows = [np.column_stack([middle + (line - middle) * k, np.full(len(line), z)]) for k, z in ((1.17, 0.0), (1.1, 0.17), (0.92, 0.2), (0.84, 0.08))]
    for lo, hi, k in zip(rows, rows[1:], (0.8, 1.06, 0.66)):
        quads(b, np.stack([lo, np.roll(lo, -1, 0), np.roll(hi, -1, 0), hi], 1), **tone(TRIM, k))
    n = len(line)
    b.flat(np.concatenate([rows[-1], [[0, 0.7, 0.22]]]), [(i, (i + 1) % n, n) for i in range(n)], **CARVED)
    fan = np.radians(np.linspace(12, 168, 8))
    for k, (a, c) in enumerate(zip(fan, fan[1:])):  # the shell
        b.flat([(0, 1.08, 0.2), (0.36 * np.cos(a), 1.08 + 0.3 * np.sin(a), 0.1), (0.36 * np.cos(c), 1.08 + 0.3 * np.sin(c), 0.1)], [(0, 1, 2)], **tone(TRIM, 0.86 if k % 2 else 1.06))
    for e in (-1, 1):
        t = np.linspace(-0.9, 5.2, 11)
        r = np.interp(t, (-0.9, 5.2), (0.26, 0.05))
        b.tube([(e * (0.62 - q * np.cos(a)), 0.86 + q * np.sin(a), 0.1) for a, q in zip(t, r)], np.linspace(0.075, 0.035, 11), sides=4, **TRIM)
        for x, y, a, size, k in ((0.2, 0.2, 12, 0.5, 1.05), (0.12, 0.12, -14, 0.42, 0.85), (0.3, 0.38, 34, 0.42, 0.9), (0.4, 0.58, 58, 0.3, 1.04)):
            leaf(b, x, y, a, size, 0.05, e, **tone(TRIM, k))


def _console(b):
    """Leafy bracket on the keystone, thicker above; 0.8 m tall."""
    w0, w1, y1 = 0.13, 0.21, 0.8
    quads(b, [[(-w0, 0, 0.05), (w0, 0, 0.05), (w1, y1, 0.24), (-w1, y1, 0.24)], [(-w1, y1, 0), (-w0, 0, 0), (-w0, 0, 0.05), (-w1, y1, 0.24)],
              [(w0, 0, 0), (w1, y1, 0), (w1, y1, 0.24), (w0, 0, 0.05)], [(-w1, y1, 0.24), (w1, y1, 0.24), (w1, y1, 0), (-w1, y1, 0)]], **TRIM)
    for e in (-1, 1):
        for y, a, size in ((0.62, -62, 0.34), (0.42, -68, 0.3), (0.24, -74, 0.24), (0.7, 20, 0.2)):
            leaf(b, 0.03, y, a, size, 0.07 + 0.22 * y, e, **tone(CARVED, 0.9 if size > 0.29 else 1.1))


BALCONET, FESTOON, LION, CARTOUCHE, CONSOLE = (Stamp(f) for f in (_balconet, _festoon, _lion, _cartouche, _console))
ROSE = Stamp(rosette, 0.26, 6, 0.07, (190, 184, 168))
BULBS = Stamp(lambda b: b.lathe([(0.0, -0.05), (0.045, 0.0), (0.0, 0.05)], sides=4, color=(255, 224, 170), mat=LAMP, light=1.4, prog=WITH_POWER))
