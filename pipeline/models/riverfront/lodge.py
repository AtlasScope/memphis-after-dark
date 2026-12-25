"""Big Cypress Lodge at the Pyramid's south foot: log gable, medallion, signs, and the porch over the drive.

Same axes as pyramid.py. Roof and ridge are lidar of 2017 (ridge 17.92 m, slope 0.50). Posts, beams, windows, signs and
colours were measured in a drone photograph of February 2026 whose camera was solved on lidar corners around the lodge
(0.1 to 0.3 m); the west side of the ground floor stands behind the porch there and mirrors the east side.
"""
import numpy as np
from shapely.geometry import Point, Polygon, box

from . import stonework
from .badge import badge
from .kit import *

LOG = (142, 104, 84)
LOG_END = (150, 114, 98)
SIDING = (124, 96, 76)
EDGE_ = (74, 58, 48)  # weathered fascia along the slopes
ROOF = (76, 108, 86)
MULLION = (104, 116, 106)
FRONT, LIP, RIDGE, K, HALF = -79.6, -81.1, 17.9, 0.5, 30.5
POSTS = (6.1, 13.85, 19.8, 23.4)
BASE = -2.6

top = lambda u: RIDGE - K * abs(u)
under = lambda u: top(u) - 0.35
AT = (0, 0, -FRONT)
RIGHT = (1, 0, 0)


def part_of(a, c, z0, z1=30.0):
    """The front between two posts and two heights, cut off by the roof."""
    a, c = min(a, c), max(a, c)
    g = Polygon([(a, BASE), (c, BASE), (c, under(c)), *([(0, under(0))] if a < 0 < c else []), (a, under(a))])
    return g.intersection(box(a, z0, c, z1))


def roofs(b, fine):
    """Two green slopes that run back into the steel, dark edges over long logs, purlins that look out below."""
    roof = dict(color=ROOF, mat=CORRUGATED)

    def slope(s, reach, v0, v1):
        n = reach * np.hypot(1, K)
        q = [(0, RIDGE, -v0), (s * reach, top(reach), -v0), (s * reach, top(reach), -v1), (0, RIDGE, -v1)]
        uv = [(0, 0), (0, n), (v1 - v0, n), (v1 - v0, 0)]
        quad(b, q if s > 0 else q[::-1], uv=uv if s > 0 else uv[::-1], **roof)
        quad(b, [(p[0], p[1] - 0.3, p[2]) for p in (q[::-1] if s > 0 else q)], color=(150, 122, 94), mat=WOOD, ao=0.9)

    for s in (-1, 1):
        slope(s, HALF, LIP, -73.6)
        slope(s, 14.2, -73.6, -69.0)
        slope(s, 11.4, -69.0, -64.0)
        slope(s, 5.0, -64.0, -62.3)
        b.beam((0, RIDGE - 0.05, -LIP), (s * HALF, top(HALF) - 0.05, -LIP), 0.12, 0.42, caps=True, color=EDGE_, mat=WOOD)
        b.beam((0, RIDGE - 0.42, -LIP - 0.1), (s * HALF, top(HALF) - 0.42, -LIP - 0.1), 0.1, 0.3, caps=True, color=(96, 70, 54), mat=WOOD)
        log(b, [(0, RIDGE - 0.82, -LIP - 0.4), (s * HALF, top(HALF) - 0.82, -LIP - 0.4)], 0.27, sides=8, color=LOG)
        for u in (6.1, 13.9, 19.8, 25.9):
            log(b, [(s * u, top(u) - 0.8, -LIP + 0.6), (s * u, top(u) - 0.8, -FRONT)], 0.36, sides=8, color=LOG_END)
        b.beam((s * HALF, top(HALF) - 0.16, -LIP), (s * HALF, top(HALF) - 0.16, 73.6), 0.2, 0.36, caps=True, color=(40, 62, 54), mat=PAINT)
        snow_guards(fine, s, -80.4, -74.2, 0.36 * HALF, HALF - 0.5, top)
    log(b, [(0, RIDGE - 0.85, -LIP + 0.6), (0, RIDGE - 0.85, -FRONT)], 0.36, sides=8, color=LOG_END)


def snow_guards(fine, s, v0, v1, u0, u1, height):
    """Rows of small black cleats, staggered, that keep snow from sliding off onto people."""
    k = np.hypot(1, K)
    n = np.array([s * K, 1, 0]) / k
    q, faces = [], []
    for i, u in enumerate(np.arange(u0, u1, 0.62)):
        for v in np.arange(v0 + 0.42 * (i % 2), v1, 0.84):
            c = np.array([s * u, height(u), -v]) + n * 0.06
            d, e = np.array([s, -K, 0]) / k * 0.055, np.array([0, 0, -0.09])
            m = len(q)
            q += [c - d + e, c + d + e, c + d - e, c - d - e]
            faces.append((m, m + 1, m + 2, m + 3) if s < 0 else (m + 3, m + 2, m + 1, m))
    fine.flat(q, faces, color=(26, 34, 32), mat=PAINT)


def front(b, fine):
    """The gable: posts and beams of peeled logs, siding in the middle and the corners, glass between."""
    # Behind a whole field of glass lies one hall, so a field is one window with many bars. The seed makes all of them
    # evenly bright and warm; the level is what the panes have in a photograph of August 2024.
    def hall(w, n, h, rows, level):
        return b.glazing(bay=w * n, storey=h * rows, w=w * n, h=h * rows, mull=(w, h), bar=0.03, recess=0.08, frame=MULLION, glass=(28, 27, 25), mirror=0.03, blinds=0.0, level=level, cool=0.0, use=SHOP, shop=True, seed=0.02)
    high, mid, low, wide = hall(1.32, 6, 2.03, 5, 0.0045), hall(1.32, 6, 2.3, 3, 0.0045), hall(1.24, 6, 1.62, 4, 0.0065), hall(1.24, 10, 1.62, 4, 0.0065)
    plain = dict(color=SIDING, ao=0.92)

    def glass(g, part, u, z):
        """Glass in a part of the front; (u, z) is where its grid of bars starts. Behind the logs around it is plain board."""
        w, h = b.presets[part - 1][:2]
        cell = box(u, z, u + w, z + h)
        sheet(b, g.intersection(cell), AT, RIGHT, (0, 1, 0), uv=lambda q: np.stack([q[:, 0] - u, q[:, 1] - z], 1), color=MULLION, mat=PAINT, part=part)
        sheet(b, g.difference(cell), AT, RIGHT, (0, 1, 0), color=MULLION, mat=PAINT)

    logs(b, part_of(-6.1, 6.1, 3.7), AT, RIGHT, **plain)
    glass(part_of(-6.1, 6.1, -1.15, 3.7), wide, -6.2, -1.15)
    for s in (-1, 1):
        start = lambda u, bay: u if s > 0 else -u - bay * 6
        glass(part_of(s * 6.1, s * 13.85, 7.6), high, start(6.47, 1.32), 7.85 - 2.03)
        glass(part_of(s * 6.1, s * 13.85, 4.6, 7.6), mid, start(6.47, 1.32), 4.88)
        glass(part_of(s * 6.1, s * 13.85, -0.7, 4.6), low, start(6.47, 1.24), -0.7)
        glass(part_of(s * 13.85, s * 19.8, 7.6), high, start(14.2, 1.32), 7.85 - 2.03)
        logs(b, part_of(s * 13.85, s * 19.8, 4.6, 7.6), AT, RIGHT, **plain)
        glass(part_of(s * 13.85, s * 19.8, -0.7, 4.6), low, start(14.17, 1.24), -0.7)
        if s > 0:
            logs(b, part_of(19.8, 23.4, 4.6), AT, RIGHT, **plain)
        else:
            glass(part_of(-23.4, -19.8, 4.6), mid, -23.4 + 0.2, 4.88)
        glass(part_of(s * 19.8, s * 23.4, -0.7, 4.6), low, start(20.1, 1.24), -0.7)
        glass(part_of(s * 23.7, s * 26.3, 0.6, 3.85), low, start(23.75, 1.24), 0.6)
        logs(b, part_of(s * 23.4, s * 29.6, BASE).difference(box(*sorted((s * 23.7, s * 26.3))[:1], 0.6, max(s * 23.7, s * 26.3), 3.85)), AT, RIGHT, **plain)
        logs(b, Polygon([(0, BASE), (-FRONT - 73.8, BASE), (-FRONT - 73.8, under(29.6)), (0, under(29.6))]), (s * 29.6, 0, -FRONT if s > 0 else 73.8), (0, 0, -s), **plain)
        u0, u1 = sorted((s * 6.1, s * 23.4))
        sheet(b, box(u0, BASE, u1, -0.7), AT, RIGHT, (0, 1, 0), color=stonework.MEAN, mat=MATTE)
        stonework.rubble(fine, [(u0, -1.9, -FRONT), (u1, -1.9, -FRONT), (u1, -0.78, -FRONT), (u0, -0.78, -FRONT)], 70 + s)
        # sills catch the light under every row of windows
        for u0, u1, z in ((6.45, 13.5, 7.83), (6.45, 13.5, 4.93), (14.2, 18.4, 7.83), (14.2, 19.45, -0.72), (20.15, 23.05, -0.72)):
            fine.box((s * (u0 + u1) / 2, z, 0.05 - FRONT), (u1 - u0, 0.1, 0.16), color=(158, 150, 136), mat=PAINT)

    wood = dict(color=LOG)
    for s in (-1, 1):
        for u in POSTS[:3]:
            log(b, [(s * u, BASE, 0.22 - FRONT), (s * u, under(u) - 0.25, 0.22 - FRONT)], 0.33, sides=9, **wood)
        for u, z in ((POSTS[3], 4.7), (11.55, 4.45)):
            log(b, [(s * u, BASE, 0.22 - FRONT), (s * u, z - 0.25, 0.22 - FRONT), (s * u, z, 0.22 - FRONT)], [0.33, 0.33, 0.2], sides=9, **wood)
    beams = [(-6.1, 6.1, 9.85)] + [(s * u0, s * u1, z) for s in (-1, 1) for u0, u1, z in ((6.1, 13.85, 7.45), (13.85, 18.9, 7.45), (6.1, 13.85, 4.55), (13.85, 19.8, 4.55), (19.8, 24.9, 4.55))]
    for u0, u1, z in beams:  # they taper where they butt into the posts
        u0, u1 = min(u0, u1), max(u0, u1)
        log(b, [(u0 + 0.26, z, 0.24 - FRONT), (u0 + 0.62, z, 0.24 - FRONT), (u1 - 0.62, z, 0.24 - FRONT), (u1 - 0.26, z, 0.24 - FRONT)], [0.2, 0.31, 0.31, 0.2], sides=9, **wood)
    for s in (-1, 1):  # a log follows the porch roof down the wall
        log(b, [(s * 6.4, 6.95, 0.2 - FRONT), (s * 10.4, 4.82, 0.2 - FRONT)], 0.24, sides=8, **wood)


# The bald cypress of the medallion, traced from the drone photograph; metres from the middle of the disc.
TRUNK = [(-0.13, 1.0), (-0.17, 0.2), (-0.22, -0.5), (-0.25, -1.1), (-0.32, -1.5), (-0.55, -1.85), (-0.95, -2.25), (-0.72, -2.32), (-0.42, -2.02), (-0.38, -2.32), (-0.22, -2.34), (-0.15, -1.95),
         (-0.02, -2.34), (0.12, -2.34), (0.12, -1.95), (0.42, -2.34), (0.62, -2.34), (0.36, -1.9), (0.85, -2.26), (1.15, -2.24), (0.62, -1.86), (0.4, -1.5), (0.24, -1.0), (0.17, -0.5), (0.15, 0.2), (0.12, 1.0)]
LEAVES = [
    [(-0.8, 1.85), (-0.4, 2.0), (0.0, 2.15), (0.3, 2.2), (0.5, 2.05), (1.0, 1.8), (1.15, 1.2), (1.25, 0.8), (1.15, 0.65), (0.5, 0.7), (0.1, 1.05), (-0.3, 1.0), (-0.95, 1.1), (-0.9, 1.3), (-0.6, 1.42), (-0.8, 1.6)],
    [(-1.3, 0.78), (-0.8, 0.95), (-0.2, 0.92), (-0.2, 0.6), (-0.6, 0.42), (-1.0, 0.36), (-1.1, 0.55)],
    [(-0.8, 0.18), (-0.3, 0.32), (-0.2, 0.05), (-0.2, -0.12), (-0.75, -0.14)],
    [(-0.2, -0.24), (-0.8, -0.25), (-1.3, -0.35), (-1.75, -0.65), (-1.5, -0.8), (-1.1, -0.7), (-0.6, -0.64), (-0.2, -0.46)],
    [(0.18, 0.65), (1.0, 0.6), (1.4, 0.66), (1.65, 0.55), (1.5, 0.4), (1.1, 0.35), (0.18, 0.4)],
    [(0.18, 0.35), (1.2, 0.3), (1.8, 0.05), (1.93, -0.05), (1.8, -0.2), (1.1, -0.2), (0.2, -0.3)],
    [(0.2, -0.33), (0.8, -0.3), (1.5, -0.3), (1.95, -0.42), (1.95, -0.52), (1.6, -0.62), (1.1, -0.6), (0.7, -0.5)],
    [(0.6, -0.55), (1.1, -0.65), (1.7, -0.7), (1.9, -0.8), (1.9, -0.95), (1.7, -1.08), (1.3, -1.05), (0.95, -0.85)],
]


def medallion(b, fine):
    """A cypress in bronze inside a gold ring with a row of pearls, and the name below it."""
    c = (0, 13.75, 0.04 - FRONT)
    disc = lambda r, n=12: Point(0, 0).buffer(r, quad_segs=n)
    lay = lambda m, g, f, back=None, **kw: sheet(m, g, c, RIGHT, (0, 1, 0), f, back, mat=PAINT, **kw)
    lay(b, disc(2.28).difference(disc(2.08)), 0.28, 0.0, color=(232, 212, 160), side=(150, 118, 74))
    lay(b, disc(2.08), 0.16, color=(150, 124, 98))
    rng = np.random.default_rng(5)
    crowns, lights = [], []
    for ring in LEAVES:
        g = Polygon(ring).buffer(0)
        x0, y0, x1, y1 = g.bounds
        p = rng.uniform((x0, y0), (x1, y1), (int(g.envelope.area * 46), 2))
        p = p[shapely.contains_xy(g, p[:, 0], p[:, 1])]
        crowns.append(shapely.unary_union([Point(q).buffer(r, quad_segs=1) for q, r in zip(p, rng.uniform(0.07, 0.15, len(p)))]))
        lights += [shapely.affinity.rotate(shapely.affinity.scale(Point(q + (-0.02, 0.03)).buffer(r, quad_segs=1), 1.5, 0.6), a) for q, r, a in zip(p[::2], rng.uniform(0.045, 0.075, len(p)), rng.uniform(-40, 40, len(p)))]
    tree = shapely.unary_union([Polygon(TRUNK).buffer(0), *crowns]).simplify(0.015)
    knees = [Polygon([(x - 0.07, -1.8), (x + 0.07, -1.8), (x + 0.045, y), (x - 0.03, y + 0.04)]) for x, y in ((-0.62, -1.35), (-0.45, -1.1), (0.55, -1.1), (0.72, -1.05), (0.84, -1.35))]
    lay(b, shapely.unary_union([tree, *knees]).buffer(0), 0.3, 0.16, color=(92, 74, 56), side=(44, 34, 26))
    lay(fine, shapely.unary_union(lights).intersection(tree.buffer(-0.02)).simplify(0.01), 0.315, color=(182, 162, 126))
    lay(fine, Polygon(TRUNK).buffer(0).buffer(-0.035), 0.315, color=(176, 154, 122))
    beads = [Point(1.96 * np.cos(a), 1.96 * np.sin(a)).buffer(0.042, quad_segs=2) for a in np.linspace(0, 2 * np.pi, 89)[:-1]]
    lay(fine, shapely.unary_union([g for g in beads if g.disjoint(tree)]), 0.2, color=(236, 222, 186))
    for s, x, y0, y1 in (("BIG CYPRESS", 3.78, 10.8, 11.4), ("LODGE", 1.9, 10.3, 10.7)):
        for g in word(s, "rye", 400, -x, x, y0, y1):
            sheet(b, g, (0, 0, 0.32 - FRONT), RIGHT, (0, 1, 0), 0.08, 0.0, color=(212, 186, 146), side=(58, 44, 34), mat=PAINT)


def signboards(b, fine):
    """White River Fly Shop to the left of the porch, Wahlburgers Wild to the right."""
    z = 1.2 - FRONT
    lit = dict(light=0.012, prog=WITH_POWER)
    c = (-16.6, 5.68, z)
    lay = lambda m, g, f, back=None, **kw: sheet(m, g, c, RIGHT, (0, 1, 0), f, back, **{**dict(mat=PAINT), **kw})
    board = Polygon([(-2.68, 0.0), (-2.42, -0.74), (2.42, -0.74), (2.68, 0.0), (2.42, 0.74), (-2.42, 0.74)])
    arch = Polygon([(1.42 * np.cos(a), 0.7 + 1.14 * np.sin(a)) for a in np.linspace(np.pi, 0, 17)])
    lay(b, arch.buffer(0.1), 0.02, -0.12, color=(44, 40, 36), side=(36, 34, 32))
    lay(b, arch, 0.03, color=(228, 230, 226), **lit)
    lay(b, board, 0.1, -0.1, color=(30, 34, 32), side=(24, 28, 26))
    lay(b, board.buffer(-0.09), 0.12, color=(236, 238, 230), **lit)
    lay(b, box(-2.25, -0.98, 2.25, -0.8), 0.08, -0.06, color=(222, 222, 212), side=(60, 60, 54))
    trout = Polygon([(-1.32, 1.56), (-1.05, 1.76), (-0.6, 1.87), (-0.1, 1.95), (0.3, 1.93), (0.6, 1.72), (0.8, 1.38), (0.95, 0.72), (0.38, 0.7), (0.26, 0.96), (-0.1, 1.1), (-0.32, 1.02), (-0.36, 1.16), (-0.8, 1.32), (-1.25, 1.36), (-1.05, 1.47)])
    lay(b, trout, 0.2, 0.03, color=(126, 118, 92), side=(70, 64, 50))
    lay(fine, trout.intersection(Polygon([(-1.3, 1.3), (-0.9, 1.45), (-0.3, 1.36), (0.2, 1.12), (0.62, 0.7), (0.2, 0.6), (-0.6, 1.0)])), 0.21, color=(206, 200, 178))
    rng = np.random.default_rng(3)
    spots = [Point(p).buffer(0.028, quad_segs=1) for p in rng.uniform((-1.0, 1.2), (0.9, 1.95), (90, 2)) if trout.buffer(-0.06).contains(Point(p)) and p[1] > 1.5 - 0.35 * max(p[0], 0)]
    lay(fine, shapely.unary_union(spots), 0.212, color=(58, 54, 44))
    for s, x0, x1 in (("White", -2.22, -0.12), ("River", 0.14, 2.22)):
        for g in word(s, "source-serif-4", 800, x0, x1, -0.5, 0.52):
            lay(b, g, 0.15, color=(26, 66, 48))
    for g in word("Fly Shop", "yellowtail", 400, -1.1, 1.15, -1.66, -0.92):
        lay(fine, g, 0.12, 0.02, color=(212, 168, 88), side=(96, 70, 40))
    c = (17.0, 6.05, z)
    green = dict(prog=WITH_POWER)
    lay(b, box(-2.72, -1.14, 2.72, 1.14), 0.12, -0.12, color=(16, 122, 58), side=(12, 40, 26), light=0.0012, **green)
    rim = box(-2.62, -1.04, 2.62, 1.04)
    lay(fine, rim.difference(rim.buffer(-0.035)), 0.13, color=(120, 226, 120), light=0.004, **green)
    lay(b, Point(0, 1.25).buffer(0.9, quad_segs=9), 0.18, -0.12, color=(84, 214, 92), side=(14, 60, 32), light=0.003, **green)
    lay(b, Point(0, 1.25).buffer(0.74, quad_segs=9), 0.19, color=(30, 160, 72), light=0.0016, **green)
    for s, font, weight, x0, x1, y0, y1 in (("w", "kaushan-script", 400, -0.42, 0.42, 0.9, 1.62), ("wahlburgers", "inter", 600, -2.2, 2.2, -0.36, 0.5), ("wild", "inter", 600, -0.72, 0.72, -0.98, -0.42)):
        for g in word(s, font, weight, x0, x1, y0, y1):
            lay(b, g, 0.21, color=(242, 246, 238), light=0.016, **green)


def porch(b, fine):
    """The porch over the drive: a lower gable on battered fieldstone piers, OUTDOOR WORLD in white letters."""
    v0, v1, ridge, half = -103.0, -80.4, 9.35, 10.1
    top = lambda u: ridge - K * abs(u)
    lamps = [(u, -v) for v in (-101.2, -95.0, -87.5) for u in (-4.2, 4.2)]
    glow_ = lambda pos: 0.0003 + sum(0.0011 * np.exp(-((pos[:, 0] - u) ** 2 + (pos[:, 2] - z) ** 2) / 7.0) for u, z in lamps)
    for s in (-1, 1):
        q = [(0, ridge, -v0), (s * half, top(half), -v0), (s * half, top(half), -v1), (0, ridge, -v1)]
        w = half * np.hypot(1, K)
        uv = [(0, 0), (0, w), (v1 - v0, w), (v1 - v0, 0)]
        quad(b, q if s > 0 else q[::-1], uv=uv if s > 0 else uv[::-1], color=ROOF, mat=CORRUGATED)
        # its ceiling of pale boards, in the light of the lamps that hang there
        U, V = np.meshgrid(np.linspace(0, half, 5), np.linspace(v0, v1, 9), indexing="ij")
        P = np.stack([s * U, top(U) - 0.2, -V], -1).reshape(-1, 3)
        grid = [(i * 9 + j, i * 9 + 9 + j, i * 9 + 10 + j, i * 9 + 1 + j) for i in range(4) for j in range(8)]
        tri = [t for g in grid for t in ((g[0], g[1], g[2]), (g[0], g[2], g[3]))]
        b.add(P, np.tile(np.array([-s * K, -1, 0]) / np.hypot(1, K), (len(P), 1)), [t[::-1] if s > 0 else t for t in tri], uv=np.stack([V.ravel() - v0, U.ravel() * np.hypot(1, K)], 1), color=(168, 142, 110), mat=WOOD, light=glow_, prog=WITH_LAMPS)
        b.beam((0, ridge - 0.05, -v0), (s * half, top(half) - 0.05, -v0), 0.12, 0.4, caps=True, color=EDGE_, mat=WOOD)
        log(b, [(0, ridge - 0.65, -v0 - 0.35), (s * half, top(half) - 0.65, -v0 - 0.35)], 0.26, sides=8, color=LOG)
        b.beam((s * half, top(half) - 0.16, -v0), (s * half, top(half) - 0.16, -v1), 0.16, 0.36, caps=True, color=(40, 62, 54), mat=PAINT)
        for u in (4.6, 9.2):
            log(b, [(s * u, top(u) - 0.55, -v0 + 0.5), (s * u, top(u) - 0.55, -v1)], 0.27, sides=8, color=LOG_END)
        snow_guards(fine, s, v0 + 0.6, v1 - 0.4, 4.2, half - 0.4, top)
        for v in np.arange(v0 + 2.0, v1 - 1.0, 3.55):  # rafter ends below the eaves
            log(b, [(s * (half - 2.4), top(half - 2.4) - 0.52, -v), (s * (half + 0.1), top(half + 0.1) - 0.52, -v)], 0.2, sides=7, color=LOG_END)
        for k, v in enumerate((-100.2, -91.6, -83.0)):  # piers taper upwards, a log post stands on each
            p = (s * 8.3, -v)
            stonework.pier(b, fine, p, 1.2, 0.82, -2.4, 2.6, seed=11 + 3 * s + k, ground=-1.9)
            log(b, [(p[0], 2.5, p[1]), (p[0], top(8.3) - 0.4, p[1])], 0.36, sides=9, color=LOG)
    log(b, [(0, ridge - 0.5, -v0 + 0.6), (0, ridge - 0.5, -v1)], 0.3, sides=8, color=LOG_END)
    # stacked logs close the gable three and a half metres back; the letters stand on the lowest
    v, low = -99.1, 3.42
    panel = Polygon([(-8.4, low), (8.4, low), (8.4, top(8.4) - 0.3), (0, ridge - 0.3), (-8.4, top(8.4) - 0.3)])
    for r in (1, -1):
        sheet(b, panel, (0, 0, -v), (r, 0, 0), (0, 1, 0), 0.08, color=(92, 64, 50), mat=WOOD, ao=0.7)
    for y in np.arange(low + 0.02, ridge - 0.75, 0.27):
        u = min((ridge - 0.45 - y) / K, 8.4)
        log(b, [(-u, y, -v), (u, y, -v)], 0.16, sides=8, color=LOG, ao=0.85)
    lit = dict(color=(240, 238, 230), mat=PAINT, light=0.03, prog=WITH_POWER)
    for s, x0, x1 in (("Outdoor", -5.88, 0.6), ("World", 1.37, 5.97)):
        for g in word(s, "vollkorn", 800, x0, x1, 3.5, 5.02):
            sheet(b, g, (0, 0, 0.08 - v), RIGHT, (0, 1, 0), 0.24, 0.0, side=(120, 118, 112), **lit)
    badge(b, fine, (0.2, 6.35, 0.08 - v), RIGHT, 3.36)
    for u, z in lamps:
        y = top(u) - 1.55
        b.lathe([(0.0, y), (0.2, y + 0.06), (0.24, y + 0.3), (0.12, y + 0.5), (0.0, y + 0.5)], (u, 0, z), sides=8, color=(255, 214, 150), mat=LAMP, light=1.2, prog=WITH_LAMPS)
        fine.tube([(u, y + 0.5, z), (u, top(u) - 0.3, z)], 0.02, sides=4, caps=False, color=(40, 36, 34), mat=PAINT)
    # a fishing float turns in the wind on a little green box
    m = (0, 0, 101.8)
    b.box((0, 9.62, m[2]), (1.05, 0.9, 1.05), color=ROOF, mat=PAINT)
    b.flat([(-0.6, 10.07, m[2] + 0.6), (0.6, 10.07, m[2] + 0.6), (0.6, 10.07, m[2] - 0.6), (-0.6, 10.07, m[2] - 0.6), (0, 10.3, m[2])], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], color=ROOF, mat=PAINT)
    b.lathe([(0.0, 10.25), (0.12, 10.3), (0.3, 10.55), (0.33, 10.72)], m, sides=10, color=(238, 236, 228), mat=PAINT)
    b.lathe([(0.33, 10.72), (0.3, 10.92), (0.12, 11.12), (0.0, 11.16)], m, sides=10, color=(196, 40, 34), mat=PAINT)
    fine.tube([(0, 11.1, m[2]), (0, 12.9, m[2]), (0, 14.0, m[2])], [0.05, 0.04, 0.02], sides=5, color=(206, 206, 200), mat=PAINT)
    fine.lathe([(0.0, 12.68), (0.13, 12.76), (0.13, 12.88), (0.0, 12.96)], m, sides=8, color=(210, 206, 196), mat=PAINT)


def chimney(b, fine):
    """Fieldstone chimney on the right-hand slope with its iron cap, and a leaping fish over the gable."""
    b.box((9.2, 14.6, 72.2), (2.7, 4.6, 2.4), color=stonework.MEAN, mat=MATTE)
    ring = [(7.85, 73.4), (10.55, 73.4), (10.55, 71.0), (7.85, 71.0)]
    for k, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        stonework.rubble(fine, [(p[0], 12.5, p[1]), (q[0], 12.5, q[1]), (q[0], 16.88, q[1]), (p[0], 16.88, p[1])], 90 + k)
    b.box((9.2, 17.0, 72.2), (3.0, 0.22, 2.7), color=(134, 124, 110), mat=MATTE)
    b.box((9.2, 17.55, 72.2), (2.3, 0.75, 2.0), color=(58, 50, 46), mat=METAL)
    b.flat([(7.8, 17.95, 73.5), (10.6, 17.95, 73.5), (10.6, 17.95, 70.9), (7.8, 17.95, 70.9), (9.2, 18.7, 72.2)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], color=(52, 46, 44), mat=METAL)
    v = 1.0 - FRONT
    b.flat([(-0.6, RIDGE - 0.2, v + 0.6), (0.6, RIDGE - 0.2, v + 0.6), (0.6, RIDGE - 0.2, v - 0.6), (-0.6, RIDGE - 0.2, v - 0.6), (0, RIDGE + 0.9, v)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], color=ROOF, mat=PAINT)
    fine.tube([(0, RIDGE + 0.8, v), (0, RIDGE + 4.6, v)], 0.045, sides=5, color=(40, 38, 36), mat=PAINT)
    fish = Polygon([(-0.9, 0.05), (-0.55, 0.25), (0.0, 0.32), (0.5, 0.18), (0.8, 0.42), (0.75, 0.0), (0.85, -0.35), (0.5, -0.1), (0.0, -0.25), (-0.5, -0.18)])
    for r in ((0.8, 0, 0.6), (-0.8, 0, -0.6)):
        sheet(fine, fish if r[0] > 0 else shapely.affinity.scale(fish, -1, 1, origin=(0, 0)), (0, RIDGE + 3.4, v), r, (0, 1, 0), 0.02, color=(44, 40, 38), mat=PAINT)


def draw(b, fine):
    roofs(b, fine)
    front(b, fine)
    medallion(b, fine)
    signboards(b, fine)
    porch(b, fine)
    chimney(b, fine)


def build():
    b, fine = MeshBuilder("lodge"), MeshBuilder("lodge-fine")
    b.ground = fine.ground = -1.0
    draw(b, fine)
    return b, fine
