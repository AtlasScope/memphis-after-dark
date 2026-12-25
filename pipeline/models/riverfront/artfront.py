"""The museum's side on Front Street: the recess under the canopy, the lobby through which one looks into the court, the rooms
behind the long windows, and the brick steps to sit on.

Placed after photographs of November and December 2026, one of them with a solved camera. The lobby and the rooms are real
spaces behind frames without panes, because clear glass by day hardly shows; what hangs and stands in the rooms is invented.
"""
import numpy as np
from shapely import affinity  # noqa: F401  (shapely.affinity is used below)
from shapely.geometry import LineString, Point, Polygon, box

from .artcourt import DOORS, EAST, NORTH, SOUTH, lamplit
from .artparts import *
from .plants import leafy

GATE = (-10.1, 10.2)  # the recess, south and north
BACK, FRONT = U - 7.9, U + 4.35  # its doors, and the outer edge of its canopy
GLASS_ = U - 0.45  # line of the long windows
JOIN, POSTS = 3.05, (-2.9, 4.75)  # height where the boards are cut, the two tall posts
STREET = lambda v: float(np.interp(v, (-44, -26, -20, -14, -2, 10, 22, 28, 34, 40, 46), (-0.16, -0.24, -0.35, -0.62, -0.8, -0.98, -1.2, -1.5, -1.72, -1.88, -2.1)))
SILL, FRAME = dict(color=(214, 212, 206), mat=PAINT), dict(color=(132, 126, 118), mat=PAINT)
glow = lambda k: dict(light=k, prog=WITH_POWER)


def bars(b, p, q, y0, y1, bay, levels=(), wide=0.06, deep=0.14, fins=0.0, **kw):
    """An open frame from plan point p to q: uprights every `bay`, level bars at head, foot and `levels`; fins: depth of the timber behind each upright."""
    p, q, kw = np.asarray(p, float), np.asarray(q, float), FRAME | kw
    L = np.linalg.norm(q - p)
    n = max(1, round(L / bay))
    along = abs(p[0] - q[0]) < 1e-6  # runs north and south
    for k in range(n + 1):
        m = p + (q - p) * k / n
        b.box((m[0], (y0 + y1) / 2, -m[1]), (deep, y1 - y0, wide) if along else (wide, y1 - y0, deep), skip=("+y", "-y"), **kw)
        if fins:
            post(b, (m[0] - deep / 2 - fins / 2, m[1]), y0, y1, fins, 0.11, ao=0.85, **glow(0.003))
    for y in (y0 + wide / 2, y1 - wide / 2, *levels):
        b.beam(up(p, y), up(q, y), deep * 0.9, wide, **kw)


def recess_(b, fine):
    """Timber on both sides, two tall posts, a ceiling of polished metal that runs out into the canopy."""
    v0, v1 = GATE
    deep = U - BACK
    lit = glow(0.004)
    p, q = (U, v0), (BACK, v0)
    doors = ((3.15, 3.95), (4.8, 5.8))
    boards(b, p, q, box(0, 0, deep, HIGH).difference(shapely.unary_union([box(x0, -1, x1, 2.95) for x0, x1 in doors])), joint=JOIN, **lit)
    for x0, x1 in doors:
        recess(b, p, q, x0, x1, 0.0, 2.95, 0.35, dict(color=(140, 92, 52), mat=WOOD, ao=0.6), color=(22, 22, 24), mat=GLASS)
    # the north side: boards hang down to the brick's lower edge, below it the wall stands a step further back
    boards(b, (BACK, v1), (U, v1), box(0, SOFFIT, deep, HIGH), **lit)
    under(b, box(BACK, v1, U, v1 + 0.9), SOFFIT, color=TIMBER, mat=WOOD, **lit)
    boards(b, (BACK, v1 + 0.9), (U, v1 + 0.9), box(0, 0, deep, SOFFIT), **lit)
    boards(b, (U - 0.06, v1 + 0.9), (U - 0.06, v1 + 1.85), box(0, 0, 0.95, SOFFIT), **lit)
    boards(b, (U - 0.06, v0 - 0.62), (U - 0.06, v0), box(0, 0, 0.62, SOFFIT), **lit)
    floor(b, box(BACK, v0, U + 1.2, v1 + 0.9), 0.0, color=(214, 200, 180), mat=CONCRETE, **glow(0.0012))
    for v in POSTS:
        post(b, (U - 0.6, v), 0.0, HIGH, 0.5, **lit)
    # polished sheets, 0.92 by 2.54 metres; a hand wider than the room, so that no light falls through its edges
    under(b, box(BACK - 0.05, v0 - 0.05, U, v1 + 0.05).union(box(U, v0, FRONT, v1)), HIGH, uv=sheets(0.92, 2.54, BACK, 0.4), color=(172, 126, 84), mat=MIRROR, ao=0.8, **glow(0.0018))
    # the canopy thins out over the pavement: standing seams on top, a gutter near its dark edge; polished ends mirror the brick
    lip = HIGH + 0.16
    seamed(b, fine, (U - 0.3, v1), (U - 0.3, v0), (FRONT, v0), (FRONT, v1), TOP + 0.05, lip)
    drop = (TOP + 0.05 - lip) / (FRONT - U + 0.3)
    b.beam((FRONT - 0.78, lip + 0.78 * drop + 0.05, -v0), (FRONT - 0.78, lip + 0.78 * drop + 0.05, -v1), 0.09, 0.07, color=(52, 54, 58), mat=PAINT)
    b.box((FRONT, HIGH + 0.1, -(v0 + v1) / 2), (0.05, 0.13, v1 - v0), color=(34, 34, 36), mat=PAINT)
    b.box((FRONT, HIGH + 0.01, -(v0 + v1) / 2), (0.06, 0.05, v1 - v0), color=(206, 200, 190), mat=PAINT)
    for v, s in ((v0, -1), (v1, 1)):
        q = [(U, HIGH, -v), (FRONT, HIGH, -v), (FRONT, lip, -v), (U, TOP, -v)]
        quad(b, q if s < 0 else q[::-1], uv=[(x * 0.45 + 100, STACKED) for x in ((0, 4.35, 4.35, 0) if s < 0 else (0, 4.35, 4.35, 0)[::-1])], **(brick | dict(color=(226, 214, 192))))
    # a plank on blocks along the uppermost step
    for a, c in ((v0 - 0.3, POSTS[0] - 0.4), (POSTS[0] + 0.4, POSTS[1] - 0.4)):
        b.box((U + 0.85, 0.15, -(a + c) / 2), (0.4, 0.07, c - a), color=(214, 164, 114), mat=WOOD)
        for v in np.arange(a + 0.5, c, 1.5):
            fine.box((U + 0.85, 0.06, -v), (0.2, 0.12, 0.17), color=(196, 134, 84), mat=WOOD, skip=("-y",))
    for u, v in ((U - 3.3, v0 + 3.6), (U - 3.3, v0 + 6.4), (U - 4.6, v1 - 7.2), (U - 3.3, v1 - 2.8)):  # opal domes on thin rods
        b.lathe([(0.0, 0.03), (0.27, 0.0), (0.28, 0.05), (0.25, 0.2), (0.17, 0.32), (0.04, 0.4)], (u, 3.55, -v), sides=14, color=(255, 240, 216), mat=LAMP, **glow(0.4))
        b.beam((u, 3.95, -v), (u, HIGH, -v), 0.02, 0.02, up=(1, 0, 0), color=(30, 30, 32), mat=PAINT)


def lobby(b, fine):
    """From the street doors through to the porch at the court, one tall room lined with timber."""
    v0, v1 = GATE
    low, dim = glow(0.0035), dict(ao=0.45)
    over = box(DOORS - EAST, 0, BACK - EAST, HIGH).union(box(0, 3.0, BACK - EAST, HIGH))
    floor(b, box(DOORS, v0, BACK, v1), 0.0, color=(188, 180, 168), mat=CONCRETE, ao=0.45, **glow(0.0016))
    under(b, box(EAST, v0, BACK, v1), HIGH, color=(168, 114, 68), mat=WOOD, ao=0.4, **low)
    boards(b, (EAST, v1), (BACK, v1), over, joint=2.75, **dim, **low)
    boards(b, (BACK, v0), (EAST, v0), shapely.affinity.scale(over, -1, 1, origin=((BACK - EAST) / 2, 0)), joint=2.75, **dim, **low)
    floor(b, box(EAST, v0, DOORS + 0.2, v1), 3.02, color=(120, 90, 62), mat=MATTE, ao=0.4)
    face(b, (DOORS + 0.2, v0), (DOORS + 0.2, v1), 2.98, 3.3, color=PALE_TIMBER, mat=WOOD, ao=0.5, **low)
    bars(b, (BACK, v0), (BACK, v1), 0.0, HIGH, 1.7, (2.6,), color=(74, 66, 58))
    b.box((BACK + 0.12, 3.2, -(v0 + v1 + 0.9) / 2), (0.4, 0.5, v1 + 0.9 - v0), color=TIMBER, mat=WOOD, **glow(0.004))
    bars(b, (EAST, NORTH), (EAST, SOUTH), 3.5, HIGH, 1.6, color=(74, 66, 58))
    bars(b, (DOORS, NORTH), (DOORS, SOUTH), 0.0, 3.0, 1.6, color=(74, 66, 58))
    for v in (v0 + 6.1, v0 + 9.5):  # door leaves in timber frames
        for y0, y1 in ((0.0, 0.25), (2.3, 2.6)):
            b.box((BACK, (y0 + y1) / 2, -(v + 0.85)), (0.1, y1 - y0, 1.7), color=TIMBER, mat=WOOD)
        for e in (0.0, 0.85, 1.7):
            b.box((BACK, 1.3, -(v + e)), (0.1, 2.6, 0.12), color=TIMBER, mat=WOOD, skip=("+y", "-y"))
    face(b, (BACK, v1), (BACK, v1 + 0.95), 0.0, SOFFIT, color=(22, 22, 24), mat=GLASS)
    # behind the upper panes hangs a wide quilted cloth the colour of embers, low in the south and highest a third along
    x = np.array([0, 1.2, 2.6, 4.2, 5.6, 7.2, 8.8, 10.4, 12.2, 14.0, 16.0, 17.6])
    top = np.array([3.7, 3.95, 4.3, 4.85, 5.0, 4.75, 4.3, 4.05, 4.2, 4.6, 4.75, 4.4])
    s = np.linspace(0, 17.6, 45)
    hem = np.interp(s, x, top) + 0.04 * np.sin(5 * s)
    for side, u in ((1, BACK - 0.9), (-1, BACK - 0.94)):
        for y0, k in ((0.0, 0.74), (0.42, 0.9), (0.72, 1.0)):  # three bands, darker towards the floor
            low_, high = 3.1 + (hem - 3.1) * y0, 3.1 + (hem - 3.1) * {0.0: 0.42, 0.42: 0.72, 0.72: 1.0}[y0]
            cloth = Polygon([*zip(s, low_), *zip(s[::-1], high[::-1])])
            if side < 0:
                cloth = shapely.affinity.scale(cloth, -1, 1, origin=(8.8, 0))
            tone = tuple(np.array((224, 96, 40) if side > 0 else (150, 74, 44)) * k)
            sheet(b, cloth, (u, 0, -v0 - (0 if side > 0 else 17.6)), (0, 0, -side), (0, 1, 0), uv=leafy, color=tone, mat=PLANTING, **glow(0.006))
    b.box((26.4, 0.55, -5.2), (1.0, 1.1, 5.2), color=PALE_TIMBER, mat=WOOD, **low)
    b.box((26.4, 1.12, -5.2), (1.2, 0.06, 5.4), color=(216, 208, 196), mat=STONE)
    for u in (23.4, 28.4):
        for v in (-7.0, -1.0, 5.6):
            fine.lathe([(0.0, 0.02), (0.15, 0.0), (0.16, 0.05), (0.02, 0.24)], (u, 4.0, -v), sides=10, color=(255, 236, 206), mat=LAMP, **glow(0.5))
            fine.beam((u, 4.2, -v), (u, HIGH, -v), 0.015, 0.015, up=(1, 0, 0), color=(30, 30, 32), mat=PAINT)
    face(b, (BACK - 0.01, v0 + 4.0), (BACK - 0.01, v0 + 5.4), 0.1, 2.55, color=(26, 26, 28), mat=GLASS)
    b.text("55", (BACK + 0.02, 2.05, -(v0 + 4.7)), right=(0, 0, -1), cap=0.24, font="barlow", weight=600, depth=0.01, color=(236, 232, 224))


def picture(b, at, w, h, kind, rng):
    """An invented painting, w by h metres, its left edge at `at` on a wall that looks east; `kind` picks one of five ways to fill it."""
    u, y, v = at
    paper = [(226, 214, 190), (214, 196, 164), (196, 204, 202), (232, 222, 204), (52, 52, 58)][kind % 5]
    b.box((u, y, -(v + w / 2)), (0.05, h + 0.08, w + 0.08), color=(118, 88, 60) if kind % 2 else (44, 40, 38), mat=PAINT)
    lay = lambda shape, tone, k: sheet(b, shape.intersection(box(0, 0, w, h)), (u + 0.025 + 0.003 * k, y - h / 2, -v), (0, 0, -1), (0, 1, 0), color=tone, mat=MATTE, ao=0.8, light=0.008, prog=WITH_POWER)
    lay(box(0, 0, w, h), paper, 1)
    s = np.linspace(0, w, 13)
    if kind % 5 == 0:  # a wide river under a late sky
        for k, (y1, tone) in enumerate(((0.62, (206, 156, 112)), (0.5, (150, 110, 104)), (0.42, (74, 82, 78)), (0.36, (128, 142, 150)), (0.16, (92, 84, 66)))):
            lay(Polygon([(0, 0), *zip(s, h * (y1 + 0.018 * np.sin(3.1 * s + 2 * k))), (w, 0)]), tone, 2 + k)
    elif kind % 5 == 1:  # a quilt of triangles
        n, m = 5, max(3, round(5 * h / w))
        for i in range(n):
            for j in range(m):
                a, c, dx, dy = w * i / n, h * j / m, w / n, h / m
                lay(Polygon([(a, c), (a + dx, c), (a + dx * ((i + j) % 2), c + dy)]), [(150, 62, 46), (60, 82, 100), (190, 142, 72), (92, 104, 82)][(i * 2 + j) % 4], 2)
    elif kind % 5 == 2:  # discs that overlap
        for k, (x, z, r, tone) in enumerate(((0.36, 0.55, 0.34, (62, 90, 116)), (0.62, 0.42, 0.27, (196, 110, 70)), (0.56, 0.7, 0.16, (222, 196, 140)))):
            lay(Point(w * x, h * z).buffer(h * r, quad_segs=8), tone, 2 + k)
    elif kind % 5 == 3:  # somebody's portrait, seen from too far away to know who
        lay(box(0, 0, w, h), (128, 118, 96), 2)
        lay(shapely.affinity.scale(Point(w / 2, 0).buffer(1, quad_segs=8), 0.36 * w, 0.46 * h), (56, 62, 78), 3)
        lay(shapely.affinity.scale(Point(w * 0.5, h * 0.6).buffer(1, quad_segs=8), 0.13 * h, 0.18 * h), (120, 76, 54), 4)
        lay(shapely.affinity.scale(Point(w * 0.5, h * 0.72).buffer(1, quad_segs=8), 0.14 * h, 0.09 * h), (34, 28, 26), 5)
    else:  # pale strokes on a dark ground
        for k in range(7):
            x = w * (0.1 + 0.13 * k)
            lay(LineString([(x, h * rng.uniform(0.08, 0.3)), (x + w * 0.05, h * 0.5), (x - w * 0.02, h * rng.uniform(0.7, 0.93))]).buffer(0.02 + 0.02 * rng.random()), [(206, 196, 170), (170, 140, 96)][k % 2], 2)


def rooms(b, fine):
    """The long windows on both sides of the recess, timber fins and posts and pale rooms behind them."""
    rng = np.random.default_rng(5511)
    for v0, v1 in ((-V + 0.8, GATE[0] - 0.62), (GATE[1] + 1.85, V - 0.7)):
        back = GLASS_ - 6.2
        ribbed(b, (U, v0), (U, v1), box(0, STREET(v1) - 1.0, v1 - v0, 0.0))
        b.box((U - 0.12, 0.02, -(v0 + v1) / 2), (0.3, 0.06, v1 - v0), **SILL)
        floor(b, box(GLASS_ - 0.1, v0, U, v1), 0.0, color=(206, 192, 172), mat=CONCRETE)
        under(b, box(GLASS_ - 0.1, v0, U, v1), SOFFIT, color=(176, 160, 138), mat=MATTE, ao=0.6)
        n = round((v1 - v0) / 1.63)
        bars(b, (GLASS_, v0), (GLASS_, v1), 0.0, SOFFIT, (v1 - v0) / n, fins=0.3)
        floor(b, box(back, v0, GLASS_, v1), 0.01, uv=lambda q: q[:, ::-1] + 60, color=(176, 132, 88), mat=WOOD, ao=0.5, **glow(0.002))
        pale = dict(color=(236, 226, 206), mat=MATTE)
        under(b, box(back, v0, GLASS_, v1), SOFFIT, ao=0.6, **pale, **glow(0.004))
        face(b, (back, v0), (back, v1), 0.0, SOFFIT, ao=0.8, **pale, **glow(0.011))
        face(b, (GLASS_, v0), (back, v0), 0.0, SOFFIT, ao=0.8, **pale, **glow(0.008))
        face(b, (back, v1), (GLASS_, v1), 0.0, SOFFIT, ao=0.8, **pale, **glow(0.008))
        for k in range(3, n, 4):
            post(b, (GLASS_ - 1.0, v0 + (v1 - v0) * (k + 0.3) / n), 0.0, SOFFIT, 0.62, ao=0.7, **glow(0.003))
        # pictures on the back wall, a few things on plinths
        v, k = v0 + 2.0, 0 if v0 < 0 else 3
        while v < v1 - 3.0:
            w, h = rng.uniform(1.0, 2.3), rng.uniform(1.0, 1.6)
            picture(b, (back + 0.03, 1.6, v), w, h, k, rng)
            k += 1
            if rng.random() < 0.45:
                at = (back + 2.8 + rng.uniform(0, 1.2), v + w + 0.6)
                fine.box((at[0], 0.5, -at[1]), (0.55, 1.0, 0.55), color=(236, 232, 224), mat=MATTE, ao=0.8)
                fine.lathe([(0.1, 1.0), (0.19, 1.22), (0.11, 1.45), (0.16, 1.6), (0.0, 1.66)], (at[0], 0, -at[1]), sides=12, color=((120, 74, 50), (52, 66, 74), (190, 176, 150))[rng.integers(3)], mat=PAINT, ao=0.8)
            v += w + rng.uniform(0.9, 2.2)
        for m in np.arange(v0 + 1.5, v1 - 1, 3.1):
            fine.box((back + 1.6, SOFFIT - 0.05, -m), (0.12, 0.08, 1.4), color=(255, 238, 210), mat=LAMP, **glow(0.6))


def steps(b, fine):
    """The gallery floor is level and Front Street falls to the north: wide brick steps, more of them the further down."""
    foot = STREET(V) - 0.9
    # north of the entrance four long benches that reach a little further south the lower they lie, a single low one to the south
    for k in range(4):
        step(b, U - 0.02, U + 0.9 * (4 - k), GATE[1] + 0.9 - 0.75 * (3 - k), V - 0.05, foot, -0.42 * (4 - k), faces="esn")
    step(b, U - 0.02, U + 0.9, -V + 0.05, GATE[0] - 0.02, -1.3, -0.34, faces="esn")
    for k in range(1, 7):
        step(b, U + 1.0, U + 1.2 + 0.36 * k, GATE[0], GATE[1] + 0.6 - 0.004 * k, -2.0, -0.165 * k, faces="esn")
    step(b, U - 0.1, U + 1.2, GATE[0], GATE[1] + 0.9, -2.0, 0.0, faces="esn", cap=False)
    # a guard rail closes the long steps where the north side drops away
    fine_rail = [(U + 0.2, V - 0.3, -0.42), (U + 3.4, V - 0.3, -1.68)]
    railing(fine, fine_rail, h=0.95, post=0.8, kind="bars", color=(96, 98, 100))
    # pale stone cubes on a dark band of paving keep cars off the pavement
    stone = dict(color=(224, 214, 196), mat=MATTE)
    corner = lambda r: ccw(np.asarray(box(-r, -r, r, r).buffer(-0.09).buffer(0.09, quad_segs=2).exterior.coords)[:-1])
    for u, v in [(U + 4.4, 13.7 + 2.543 * k) for k in range(10)] + [(49.1, 40.66), (50.9, 42.6), (50.77, 7.5), (52.3, 5.7)]:
        y = STREET(v) - 0.05
        rows = ((0.21, 0.0), (0.21, 0.06), (0.27, 0.075), (0.28, 0.12), (0.28, 0.4), (0.25, 0.46), (0.19, 0.485))
        for (r0, y0), (r1, y1) in zip(rows, rows[1:]):
            a, c = corner(r0) + (u, v), corner(r1) + (u, v)
            for i in range(len(a)):
                j = (i + 1) % len(a)
                quad(fine, [up(a[i], y + y0), up(a[j], y + y0), up(c[j], y + y1), up(c[i], y + y1)], **stone)
        b.box((u, y + 0.24, -v), (0.36, 0.488, 0.36), **stone)


def build(b, fine):
    recess_(b, fine)
    lobby(b, fine)
    rooms(b, fine)
    steps(b, fine)
