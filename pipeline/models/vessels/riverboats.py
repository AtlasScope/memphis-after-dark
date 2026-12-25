"""The Memphis Riverboats and their floating landing at the cobblestones.

The Island Queen is built after photographs of 2010 and 2011 and her outline in the NAIP photograph of June 2025, which
also shows the blue canopies she has got since; the Memphis Queen III after a photograph taken at night from Beale Street
Landing. The Memphis Showboat never leaves; of her only the outline and a few features are known. The landing is
measured in the NAIP photograph. The photographs were looked at, nothing was copied from them.
"""

import numpy as np

from mesh_format import GLASS, MATTE, METAL, PAINT, WOOD

from guests import person
from parts import (CAP, DARK, DECK, GREY, HOUSE, HULL, INSTRUMENTS, PLATE, RIBS, ROOF, STACK, TRIM, WALKED, WHITE, Vessel, at, board, door, edges, frame_on, lamp, lifering, on_wall, plating, quad,
                   rail, ring_of, slab, solid, staff, stair, window)

RED, BLUE, BLACK, BARREL = (172, 30, 36), (62, 92, 120), (26, 27, 29), (28, 92, 168)
TIMBER, PALE, ROOF_RED = (97, 83, 70), (206, 206, 198), (146, 72, 76)


def boat_hull(b, stations, low=-0.8, slot=None, white=None):
    """A hull through (forward, half width, height of the deck). `slot`: forward from, forward to, half width of the opening for
    the wheel. `white`: height where a white boat's dark foot ends, how far her bulwark stands above the deck, and how much
    narrower she is at the foot of her bow."""
    rows = [np.array(s, float) for s in stations]
    if b.lod == 2:
        rows = [rows[0], rows[2], rows[-4], rows[-1]]
    start, end = rows[0][0], max(r[0] for r in rows)
    first = end - 8
    dark = {"color": BLACK, "mat": PLATE, "part": HULL}
    pale = {"color": WHITE, "mat": PAINT}

    def foot(r):
        ahead = r[0] - (r[0] - first) * 0.16 if r[0] > first else r[0]
        return ahead, r[1] * (0.93 - (white[2] * max(0.0, (r[0] - start) / (end - start)) ** 2 if white else 0.0))

    def side(p, q):
        """The plates between two pairs of points, each pair (low, high) as (starboard, forward, up)."""
        if not white:
            quad(b, [p[0], q[0], q[1], p[1]], **dark)
            return
        cut = lambda u, v: tuple(np.array(u) + (np.array(v) - u) * (white[0] - u[2]) / (v[2] - u[2]))  # noqa: E731
        above = lambda v: (v[0], v[1], v[2] + white[1])  # noqa: E731
        c, d = cut(*p), cut(*q)
        quad(b, [p[0], q[0], d, c], **dark)
        quad(b, [c, d, q[1], p[1]], **pale)
        quad(b, [p[1], q[1], above(q[1]), above(p[1])], **pale)
        if b.lod == 0:
            quad(b, [q[1], p[1], above(p[1]), above(q[1])], **pale)

    for a, c in zip(rows, rows[1:]):
        (na, ha), (nc, hc) = foot(a), foot(c)
        for s in (1, -1):
            ends = ((s * ha, na, low), (s * a[1], a[0], a[2])), ((s * hc, nc, low), (s * c[1], c[0], c[2]))
            side(*(ends if s > 0 else ends[::-1]))
        inner = slot[2] if slot and a[0] < slot[1] - 0.1 and a[0] > slot[0] - 0.1 else 0.0
        for s in (1, -1):
            p = [(s * inner, a[0], a[2]), (s * a[1], a[0], a[2]), (s * c[1], c[0], c[2]), (s * inner, c[0], c[2])]
            quad(b, p if s > 0 else p[::-1], color=GREY, mat=WALKED, part=DECK)
            if inner:
                p = [(s * inner, a[0], low), (s * inner, c[0], low), (s * inner, c[0], c[2]), (s * inner, a[0], a[2])]
                quad(b, p[::-1] if s > 0 else p, **dark)
    a, z = rows[0], rows[-1]
    side(((-foot(a)[1], a[0], low), (-a[1], a[0], a[2])), ((foot(a)[1], a[0], low), (a[1], a[0], a[2])))
    side(((foot(z)[1], foot(z)[0], low), (z[1], z[0], z[2])), ((-foot(z)[1], foot(z)[0], low), (-z[1], z[0], z[2])))


def lace(b, pts, y, deep=0.3, step=0.44, color=WHITE, part=HOUSE):
    """Sawn trim under an edge: a strip with teeth, seen from both sides."""
    if b.lod:
        if b.lod == 1:
            for a, c in zip(pts, pts[1:]):
                plating(b, a, c, y - deep * 0.6, y, part=part, color=color, high=1.0)
        return
    for a, c in zip(pts, pts[1:]):
        size = np.hypot(c[0] - a[0], c[1] - a[1])
        n = max(1, round(size / step))
        q = [on_wall(a, c, 0, y, 0.01), on_wall(a, c, size, y, 0.01), on_wall(a, c, size, y - deep * 0.45, 0.01), on_wall(a, c, 0, y - deep * 0.45, 0.01)]
        b.flat(q, [(0, 3, 2, 1), (0, 1, 2, 3)], color=color, mat=PAINT, part=part)
        for k in range(n):
            t = [on_wall(a, c, size * (k + 0.06) / n, y - deep * 0.45, 0.01), on_wall(a, c, size * (k + 0.94) / n, y - deep * 0.45, 0.01), on_wall(a, c, size * (k + 0.5) / n, y - deep, 0.01)]
            b.flat(t, [(0, 2, 1), (0, 1, 2)], color=color, mat=PAINT, part=part)


def balusters(b, pts, y, h=1.05, gap=0.3, color=WHITE, part=HOUSE):
    """White railing with close uprights."""
    if b.lod == 0:
        rail(b, pts, y, h=h, gap=gap, color=color, part=part, thick=0.036)
    elif b.lod == 1:
        rail(b, pts, y, h=h, gap=1.1, color=color, part=part, thick=0.05)


def stack(b, e, n, y0, y1, r, bands=(), crown=RED):
    """A tall chimney with painted bands and a crown of petals."""
    b.tube([at(e, n, y0), at(e, n, y1)], r, sides=(14, 7, 4)[b.lod], color=BLACK, mat=PAINT, part=STACK)
    if b.lod == 2:
        return
    for y in bands:
        b.tube([at(e, n, y), at(e, n, y + 0.12)], r * 1.03, sides=14 if b.lod == 0 else 7, caps=False, color=RED, mat=PAINT, part=TRIM)
    b.lathe([(r, 0), (r * 1.22, 0.1), (r * 1.22, 0.3), (r * 0.98, 0.36)], center=at(e, n, y1 - 0.05), sides=14 if b.lod == 0 else 7, color=BLACK, mat=PAINT, part=STACK)
    k = 8 if b.lod == 0 else 4
    for i in range(k):
        u, d = 2 * np.pi * i / k, np.pi / k
        petal = [(u - d * 0.8, 0.95, 0.3), (u + d * 0.8, 0.95, 0.3), (u + d * 0.95, 1.5, 0.66), (u, 2.0, 1.0), (u - d * 0.95, 1.5, 0.66)]
        b.flat([at(e + np.cos(v) * r * k_, n + np.sin(v) * r * k_, y1 + h) for v, k_, h in petal], [(0, 1, 2, 3, 4), (4, 3, 2, 1, 0)], color=crown, mat=PAINT, part=CAP)


def benches(b, rows, half, y, aisle=0.45, color=WHITE):
    """Rows of white benches that look forward."""
    if b.lod == 2:
        return
    for n in rows:
        for s in (-1, 1):
            e, w = s * (half + aisle) / 2, half - aisle
            solid(b, e, n, y + 0.36, w, 0.4, 0.07, skip=() if b.lod == 0 else ("-y",), color=color)
            if b.lod == 0:
                solid(b, e, n - 0.22, y + 0.46, w, 0.05, 0.4, skip=(), color=color)
                for k in (-0.4, 0.4):
                    solid(b, e + k * w, n, y, 0.05, 0.36, 0.36, color=GREY)


def cabin(b, ring, y0, y1, count, sill, high, lit, share=0.84, frame=WHITE, skip=(), dark=False):
    """Plated walls with a band of windows. `count`: windows along the long sides; short sides get as many as fit."""
    long = max(frame_on(a, c)[2] for a, c in edges(ring))
    for k, (a, c) in enumerate(edges(ring)):
        plating(b, a, c, y0, y1)
        _, _, size = frame_on(a, c)
        if k in skip or size < 1.2:
            continue
        n = max(1, round(count * size / long))
        for i in range(n):
            window(b, a, c, size * (i + 0.5) / n, sill, size / n * share, high, 0.0 if dark else lit, frame=frame, frame_part=HOUSE, rim=0.05)


def wheelhouse(b, half, back, front, y, sill, head, top, over=0.35, roof=TRIM, roof_color=RED):
    """The pilothouse: panes all round, kept dark at night, under a flat roof."""
    base = ring_of(half, back, front, 0.25)
    for a, c in edges(base):
        plating(b, a, c, y, sill)
        plating(b, a, c, head, top - 0.05)
        _, _, size = frame_on(a, c)
        n = max(1, round(size / 0.95))
        for i in range(n):
            u, v = size * (i + 0.06) / n, size * (i + 0.94) / n
            b.flat([on_wall(a, c, u, sill, -0.03), on_wall(a, c, v, sill, -0.03), on_wall(a, c, v, head, -0.03), on_wall(a, c, u, head, -0.03)], [(0, 1, 2, 3)], color=(36, 44, 50), mat=GLASS, light=INSTRUMENTS, prog=8)
            if b.lod < 2:
                b.beam(on_wall(a, c, size * i / n, sill), on_wall(a, c, size * i / n, head), 0.1, 0.07, up=(1, 0, 0), color=WHITE, mat=PAINT, part=HOUSE)
    slab(b, ring_of(half + over, back - over, front + over * 1.4, 0.35), top, lip=0.16, top=roof, edge=HOUSE, color=roof_color, edge_color=WHITE)


def riders(name, lod):
    """The guests on the open deck of the Island Queen when she sails."""
    b = Vessel(name, lod)
    rng = np.random.default_rng(1983)
    coats = [(52, 74, 120), (150, 44, 48), (208, 206, 196), (70, 92, 70), (58, 58, 62), (190, 150, 80), (120, 96, 130), (36, 60, 84)]

    def put(e, n, y, yaw, seated=True):
        coat, cap = coats[int(rng.integers(8))], coats[int(rng.integers(8))]
        if lod == 0:
            person(b, e, n, y, coat, seated=seated, yaw=yaw, cap=cap)
        else:
            tall = 0.62 if seated else 1.35
            solid(b, e, n, y, 0.42, 0.28, tall, color=coat, mat=MATTE)
            solid(b, e, n, y + tall, 0.2, 0.2, 0.26, color=cap, mat=MATTE)

    for row in ISLAND_ROWS:
        for e in (-2.6, -1.95, -1.3, 1.0, 1.65, 2.3):
            if rng.random() < 0.62:
                put(e + rng.uniform(-0.12, 0.12), row + 0.03, 6.28, rng.uniform(-0.5, 0.5))
    for e, n, yaw in ((-3.05, 6.9, -1.4), (3.0, -2.9, 1.7), (2.95, 5.9, 1.3), (-3.0, 5.6, -1.7)):  # at the rail
        put(e, n, 5.87, yaw, seated=False)
    b.marks = {}
    return b


ISLAND_ROWS = tuple(np.arange(-2.3, 4.6, 1.02))


def island(name, lod):
    """The Island Queen: 31 m, one long glazed saloon, two open decks above it, the pilothouse on posts between the tallest stacks of the harbor."""
    b = Vessel(name, lod)
    boat_hull(b, [(-15.5, 3.7, 1.16), (-14.7, 4.4, 1.08), (-11.4, 4.55, 0.96), (3, 4.55, 0.86), (8, 4.5, 0.95), (11, 4.0, 1.08), (13.2, 2.9, 1.2), (14.8, 1.55, 1.32), (15.5, 0.4, 1.4)], slot=(-14.7, -11.4, 3.3))
    lower, upper, sun, bridge = 0.9, 3.25, 5.85, 8.2
    # Saloon: a band of dark panes from end to end.
    front = [(4.3, -6.3), (4.3, 9.0), (3.5, 10.5), (-3.5, 10.5), (-4.3, 9.0), (-4.3, -6.3)]
    for k, (a, c) in enumerate(zip(front, front[1:] + front[:1])):
        plating(b, a, c, lower - 0.1, upper - 0.1)
        _, _, size = frame_on(a, c)
        if k in (0, 4):
            for i in range(15):
                window(b, a, c, size * (i + 0.5) / 15, lower + 0.62, size / 15 * 0.86, 1.14, 0.010, frame=WHITE, frame_part=HOUSE, rim=0.045)
    a, c = front[2], front[3]
    for s in (1.0, 6.0):  # the doors of the foredeck
        door(b, a, c, s, lower + 0.12, w=0.92, h=2.0, color=WHITE)
    for s in (2.8, 4.2):
        window(b, a, c, s, lower + 0.75, 0.7, 1.1, 0.010, frame=DARK)
    aft = ring_of(3.25, -11.2, -6.3)
    for k, (a, c) in enumerate(edges(aft)):
        plating(b, a, c, lower - 0.1, upper - 0.1)
        if k in (0, 2):
            window(b, a, c, 1.5 if k == 0 else 3.4, lower + 0.8, 0.8, 1.0, 0.008, frame=WHITE, frame_part=HOUSE)
            door(b, a, c, 3.3 if k == 0 else 1.6, lower)
    # Promenade deck, sun deck and the platform of the pilothouse, each with its red line and white lace.
    deck2 = [(4.6, -11.7), (4.6, 8.9), (3.7, 10.8), (-3.7, 10.8), (-4.6, 8.9), (-4.6, -11.7)]
    slab(b, deck2, upper, lip=0.1, top=DECK)
    lace(b, [*deck2, deck2[0]], upper - 0.1)
    balusters(b, [(p[0] * 0.985, p[1] * 0.992) for p in [*deck2, deck2[0]]], upper)
    deck3 = ring_of(3.35, -3.4, 8.9)
    slab(b, deck3, sun, lip=0.1, top=DECK)
    lace(b, [*deck3, deck3[0]], sun - 0.1, deep=0.24)
    balusters(b, [(3.27, -3.3), (3.27, 8.8), (0.5, 8.8)], sun)
    balusters(b, [(-1.1, 8.8), (-3.27, 8.8), (-3.27, -3.3)], sun)
    balusters(b, [(-2.3, -3.3), (2.3, -3.3)], sun)
    plat = ring_of(4.5, 4.2, 9.2)
    slab(b, plat, bridge, lip=0.1, top=HOUSE)
    balusters(b, [*[(p[0] * 0.985, 6.7 + (p[1] - 6.7) * 0.97) for p in plat], (plat[0][0] * 0.985, 4.28)], bridge, h=0.95, gap=0.42)
    house = ring_of(1.35, -3.6, 1.6)
    cabin(b, house, upper, sun - 0.12, 3, upper + 0.95, 0.95, 0.008, share=0.55, skip=(1, 3))
    # Blue canopies over the after half of the promenade and along its sides, open where the stairs come up to the sun deck.
    cloth = {"color": BLUE, "mat": MATTE, "part": ROOF}
    side = [(3.35, -3.35, 5.74), (4.75, -3.35, 5.62), (4.75, 7.6, 5.62), (3.35, 7.6, 5.74)]
    flat = lambda e0, e1, n0, n1: [(e0, n0, 5.62), (e1, n0, 5.62), (e1, n1, 5.62), (e0, n1, 5.62)]  # noqa: E731
    after = [flat(-4.75, 4.75, -11.9, -3.35)] if lod else [flat(-4.75, 4.75, -11.9, -6.1), flat(-4.75, -3.3, -6.1, -3.35), flat(-2.2, 2.2, -6.1, -3.35), flat(3.3, 4.75, -6.1, -3.35)]
    for p in (*after, side, [(-e, n, y) for e, n, y in side][::-1]):
        quad(b, p, **cloth)
        quad(b, [(e, n, y - 0.03) for e, n, y in p][::-1], **cloth, ao=0.5)
    if lod < 2:
        for s in (-1, 1):
            # The side canopies rise toward the sun deck; a gore closes the step to the flat one astern of them.
            quad(b, [(s * 3.35, -3.36, 5.6), (s * 4.75, -3.36, 5.6), (s * 4.75, -3.36, 5.625), (s * 3.35, -3.36, 5.745)][::s], **cloth)
    if lod == 0:
        for s in (-1, 1):  # frame around the opening
            hole = [(s * 2.2, -6.1), (s * 3.3, -6.1), (s * 3.3, -3.45), (s * 2.2, -3.45)]
            for a, c in edges(hole):
                b.beam(at(*a, 5.6), at(*c, 5.6), 0.07, 0.13, color=WHITE, mat=PAINT, part=HOUSE)
    hem = [(4.76, -11.9), (4.76, 7.6), (-4.76, 7.6), (-4.76, -11.9), (4.76, -11.9)]
    for a, c in ((hem[0], hem[1]), (hem[2], hem[3]), (hem[3], hem[4])):
        plating(b, a, c, 5.36, 5.63, part=ROOF, color=BLUE, mat=MATTE, low=1, high=1)
    if lod < 2:
        white = {"color": WHITE, "mat": PAINT, "part": HOUSE}
        for s in (-1, 1):
            for n in (-11.5, -8.8, -6.1, -3.4, -0.7, 2.0, 4.7, 7.4):
                b.beam(at(s * 4.42, n, upper), at(s * 4.42, n, 5.6), 0.09, 0.09, up=(1, 0, 0), **white)
            for n in (4.35, 9.0):  # the platform stands on posts from the promenade up
                b.beam(at(s * 4.38, n, upper), at(s * 4.38, n, bridge - 0.1), 0.11, 0.11, up=(1, 0, 0), **white)
            for n in (-3.2, 0.9, 4.4, 8.7):
                b.beam(at(s * 3.2, n, upper), at(s * 3.2, n, sun - 0.1), 0.1, 0.1, up=(1, 0, 0), **white)
            for n in (4.4, 8.7):
                b.beam(at(s * 2.1, n, sun), at(s * 2.1, n, bridge - 0.1), 0.1, 0.1, up=(1, 0, 0), **white)
        for s in (-1, 1):
            stair(b, (s * 2.0, 13.0), (s * 2.0, 10.9), 1.1, upper, w=0.9, color=WHITE, part=HOUSE)
            stair(b, (s * 3.85, -9.8), (s * 3.85, -6.5), lower, upper, w=0.85, color=WHITE, part=HOUSE)
            stair(b, (s * 2.75, -6.6), (s * 2.75, -3.5), upper, sun, w=0.85, color=WHITE, part=HOUSE)
        stair(b, (-0.3, 10.5), (-0.3, 8.9), upper, sun, w=0.9, color=WHITE, part=HOUSE)
        stair(b, (0.3, 2.2), (0.3, 4.3), sun, bridge, w=0.8, color=WHITE, part=HOUSE)
    wheelhouse(b, 1.62, 5.0, 8.3, bridge, 9.25, 10.35, 10.85, roof=HOUSE, roof_color=WHITE)
    for s in (-1, 1):
        stack(b, s * 2.85, 9.55, upper, 13.9, 0.3, bands=(5.85, 8.2, 11.1))
    benches(b, ISLAND_ROWS, 2.95, sun)
    balusters(b, [(3.9, 10.9), (2.75, 13.1), (1.4, 14.7), (0.35, 15.3), (-0.35, 15.3), (-1.4, 14.7), (-2.75, 13.1), (-3.9, 10.9)], 1.24)
    if lod < 2:
        b.beam(at(-2.85, 9.55, 11.5), at(2.85, 9.55, 11.5), 0.05, 0.05, color=BLACK, mat=PAINT)
        b.tube([at(0, 7.6, 10.85), at(0, 7.6, 11.65)], 0.035, sides=5, color=WHITE, mat=PAINT)  # carries the masthead light
        b.tube([at(0, 14.7, 1.3), at(0, 14.7, 8.2)], [0.06, 0.035], sides=6, color=WHITE, mat=PAINT)
        solid(b, 0, -7.0, sun - 0.2, 0.55, 0.55, 1.9, color=(176, 180, 180))
        for s in (-1, 1):
            for n in (9.0, 1.6, -6.3, -10.6):  # timber that takes the rubbing of the lock and the landing
                b.beam(at(s * 4.72, n, -0.3), at(s * 4.72, n, 3.75), 0.2, 0.24, up=(1, 0, 0), color=TIMBER, mat=WOOD)
    if lod == 0:
        lifering(b, (2.75, 13.1), (1.4, 14.7), 1.0, 1.85)
        b.beam(at(0.9, 8.6, 11.0), at(0.9, 9.0, 11.35), 0.26, 0.26, caps=True, color=GREY, mat=METAL)
        for s in (-1, 1):
            b.tube([at(s * 0.3, 7.6, 11.05), at(s * 0.3, 8.7, 11.1)], [0.05, 0.12], sides=8, color=(200, 180, 90), mat=METAL)
            for k in range(2):  # the blue barrels beside the wheel
                b.lathe([(0.27, 0), (0.29, 0.1), (0.29, 0.8), (0.25, 0.88), (0, 0.9)], center=at(s * 3.92, -12.0 - k * 0.72, 1.0), sides=12, color=BARREL, mat=PAINT)
        b.tube([at(-1.0, 5.6, 10.9), at(-1.0, 5.6, 12.6)], 0.02, sides=4, color=WHITE, mat=PAINT)
    # The wheel hangs in a slot of the hull.
    for s in (-1, 1):
        b.beam(at(s * 3.0, -11.2, 1.9), at(s * 3.0, -14.9, 1.55), 0.16, 0.3, color=BLACK, mat=PAINT)
    board(b, (-2.6, -11.78), (2.6, -11.78), upper + 0.2, 0.7, 0.42)
    for a, c in (((4.68, -2.2), (4.68, 2.6)), ((-4.68, 2.6), (-4.68, -2.2))):
        board(b, a, c, upper + 0.22, 0.56, 0.36)
    for s in (-1, 1):
        for n in (-9, -4.6, 0.6, 5.6):
            lamp(b, s * 3.9, n, 5.5, 0.07, 1, 0.2, 0.14)
        for n in (-1.6, 6.6):
            lamp(b, s * 2.6, n, bridge - 0.22 if n > 0 else 5.55, 0.05, 1, 0.2, 0.12)
        lamp(b, s * 2.6, 11.0, upper - 0.3, 0.10, 0, 0.2, 0.14)
    b.marks = {"side": (1.7, 7.4, 10.4), "stern": (0, -11.9, 5.2), "mast": (0, 7.6, 11.7), "search": [(0.9, 8.8, 11.2)], "wash": -16.5, "wheel": (0.0, -13.1, 1.72, 0.76), "flag": staff(b, 0.0, -11.3, upper, 9.1, 1.0)}
    return b


def grille(b, a, c, s, y, r=0.27):
    """A black cast ornament on a white wall: two rings and four spokes."""
    if b.lod:
        return
    spot = lambda u, k, out=0.012: on_wall(a, c, s + np.cos(u) * k, y + np.sin(u) * k, out)  # noqa: E731
    kw = {"color": BLACK, "mat": PAINT}
    for inner, outer, n in ((r * 0.82, r, 12), (r * 0.3, r * 0.44, 8)):
        t = np.linspace(0, 2 * np.pi, n + 1)
        for u, v in zip(t, t[1:]):
            b.flat([spot(u, inner), spot(u, outer), spot(v, outer), spot(v, inner)], [(0, 1, 2, 3)], **kw)
    for u in np.arange(4) * np.pi / 4 + np.pi / 8:
        w = 0.05
        b.flat([spot(u - w, r), spot(u + w, r), spot(u + np.pi - w, r), spot(u + np.pi + w, r)], [(0, 1, 2, 3)], **kw)


def queen(name, lod):
    """The Memphis Queen III: a closed saloon with cast grilles over an open veranda, a roofed deck with chairs, the wheel hung out behind."""
    b = Vessel(name, lod)
    boat_hull(b, [(-12.3, 4.2, 0.72), (-11.4, 4.45, 0.7), (-6, 4.5, 0.66), (2, 4.5, 0.64), (7.5, 4.45, 0.68), (10.6, 4.0, 0.78), (13.0, 2.9, 0.9), (14.7, 1.5, 1.0), (15.5, 0.4, 1.06)])
    main, upper, sun, top = 0.66, 2.78, 5.0, 7.2
    # Main deck: an open veranda forward, then plain siding, then rooms out to the edge.
    inner = ring_of(2.9, -1.9, 9.6)
    cabin(b, inner, main, upper - 0.1, 9, main + 0.95, 0.95, 0.010, share=0.8, frame=DARK)
    for s in (-1, 1):
        a, c = ((s * 3.62, -1.9), (s * 3.62, 2.6)) if s > 0 else ((s * 3.62, 2.6), (s * 3.62, -1.9))
        plating(b, a, c, main, upper - 0.1)
        for p, q in (((3.62, 2.6), (2.9, 2.6)),) if s > 0 else (((-2.9, 2.6), (-3.62, 2.6)),):
            plating(b, p, q, main, upper - 0.1)
    rooms = ring_of(4.36, -12.2, -1.9)
    for k, (a, c) in enumerate(edges(rooms)):
        plating(b, a, c, main - 0.05, upper - 0.1)
        if k not in (0, 2):
            continue
        s = lambda n: n + 12.2 if k == 0 else -1.9 - n  # noqa: E731,B023
        door(b, a, c, s(-2.7), main, color=(222, 222, 216))
        window(b, a, c, s(-6.4), main + 0.95, 0.95, 0.9, 0.010, frame=DARK)
        for n in (-8.4, -9.45, -10.5):
            window(b, a, c, s(n), main + 0.98, 0.92, 0.86, 0.010, frame=DARK)
            grille(b, a, c, s(n), main + 0.5)
        board(b, *(((4.36, -5.7), (4.36, -3.3)) if k == 0 else ((-4.36, -3.3), (-4.36, -5.7))), main + 0.35, 1.5, 0.36)
        if lod == 0:
            solid(b, (4.45 if k == 0 else -4.45), -11.5, main + 1.0, 0.3, 0.8, 0.55, color=(168, 172, 172))
    # The saloon on the second deck and the cabin behind the stairs.
    for ring, count in ((ring_of(4.36, -2.6, 9.1, 0.5), 11), (ring_of(4.36, -12.2, -5.8), 6)):
        for a, c in edges(ring):
            plating(b, a, c, upper, sun - 0.1)
            _, _, size = frame_on(a, c)
            if size < 2:
                continue
            n = max(1, round(count * size / (11.7 if count == 11 else 6.4)))
            for i in range(n):
                u = size * (i + 0.5) / n
                window(b, a, c, u, upper + 0.98, size / n * 0.76, 0.96, 0.012, frame=DARK)
                grille(b, a, c, u, upper + 0.52)
    middle = ring_of(3.4, -5.9, -2.5)
    for a, c in edges(middle):
        plating(b, a, c, upper, sun - 0.1)
    deck2 = [(4.5, -12.3), (4.5, 9.4), (3.6, 11.2), (-3.6, 11.2), (-4.5, 9.4), (-4.5, -12.3)]
    slab(b, deck2, upper, lip=0.08, top=DECK, edge_color=BLACK)
    lace(b, [*deck2, deck2[0]], upper - 0.08, deep=0.26, color=BLACK, part=TRIM)
    deck3 = [(4.55, -12.3), (4.55, 9.0), (-4.55, 9.0), (-4.55, -12.3)]
    slab(b, deck3, sun, lip=0.08, top=ROOF, edge_color=BLACK)
    lace(b, [*deck3, deck3[0]], sun - 0.08, deep=0.26, color=BLACK, part=TRIM)
    balusters(b, [(4.4, 9.2), (3.5, 11.05), (0.7, 11.05)], upper)
    balusters(b, [(-0.7, 11.05), (-3.5, 11.05), (-4.4, 9.2)], upper)
    balusters(b, [(4.45, -3.6), (4.45, 8.9), (-4.45, 8.9), (-4.45, -3.6)], sun)
    if lod < 2:
        rail(b, [(4.45, -4.6), (4.45, -12.2), (-4.45, -12.2), (-4.45, -4.6)], sun, h=0.95, gap=0.32 if lod == 0 else 1.2, color=BLACK, part=TRIM)
    canopy = ring_of(4.5, -3.5, 6.5)
    slab(b, canopy, top, lip=0.1, top=ROOF, edge_color=BLACK)
    lace(b, [*canopy, canopy[0]], top - 0.1, deep=0.22, color=BLACK, part=TRIM)
    if lod < 2:
        for s in (-1, 1):
            for n in (-3.2, 0.0, 3.2, 6.2):
                b.beam(at(s * 4.3, n, sun), at(s * 4.3, n, top - 0.1), 0.1, 0.1, up=(1, 0, 0), color=WHITE, mat=PAINT, part=HOUSE)
            for n in (9.4, 7.0, 4.8, 2.6, 0.4, -1.8):
                b.beam(at(s * 4.3, n, main), at(s * 4.3, n, upper - 0.1), 0.1, 0.1, up=(1, 0, 0), color=WHITE, mat=PAINT, part=HOUSE)
            if lod == 0:  # plank rail along the veranda
                for y in (0.18, 0.38, 0.58, 0.78, 0.98):
                    b.beam(at(s * 4.4, -1.9, main + y), at(s * 4.4, 9.4, main + y), 0.04, 0.12, color=WHITE, mat=PAINT, part=HOUSE)
            stair(b, (s * 1.9, 13.0), (s * 1.9, 11.2), 0.9, upper, w=0.95, color=WHITE, part=HOUSE)
            stair(b, (s * 3.95, -5.6), (s * 3.95, -3.2), upper, sun, w=0.8, color=WHITE, part=HOUSE)
    benches(b, np.arange(-2.4, 5.6, 1.6), 3.4, sun, aisle=1.1)
    wheelhouse(b, 1.45, 2.0, 4.6, top, 8.05, 8.95, 9.35)
    for s in (-1, 1):
        stack(b, s * 2.6, 7.3, sun, 12.4, 0.3, crown=BLACK)
        solid(b, s * 2.2, -13.6, 0.3, 0.3, 3.3, 0.45, skip=(), color=WHITE, part=HOUSE)
        b.beam(at(s * 3.3, -12.2, 2.5), at(s * 3.3, -14.2, 1.3), 0.16, 0.2, color=WHITE, mat=PAINT, part=HOUSE)
    balusters(b, [(4.2, 10.0), (2.75, 12.9), (1.35, 14.6), (0.35, 15.2), (-0.35, 15.2), (-1.35, 14.6), (-2.75, 12.9), (-4.2, 10.0)], 0.86)
    if lod < 2:
        solid(b, 0, -3.9, sun, 0.55, 0.5, 2.7, color=(196, 192, 176))
        b.tube([at(0.0, -12.0, sun), at(0.0, -12.0, 10.2)], [0.05, 0.03], sides=6, color=GREY, mat=PAINT)
        b.tube([at(0, 3.4, 9.35), at(0, 3.4, 10.15)], 0.035, sides=5, color=WHITE, mat=PAINT)  # carries the masthead light
        b.tube([at(0, 14.4, 0.95), at(0, 14.4, 6.6)], [0.05, 0.03], sides=6, color=WHITE, mat=PAINT)
    if lod == 0:
        lifering(b, (-1.35, 14.6), (-2.75, 12.9), 1.1, 1.45)
        for s in (-1, 1):
            for n in (7.8, 1.2, -4.0, -8.2):
                b.beam(at(s * 4.62, n, -0.2), at(s * 4.62, n, 1.3), 0.16, 0.2, up=(1, 0, 0), color=(30, 28, 26), mat=WOOD)
    # White floods under the eaves, as in the photograph; the light behind the panes is warm.
    for s in (-1, 1):
        for n, y in ((8.6, upper), (7.9, upper), (4.3, upper), (-5.0, sun), (-9.0, sun)):
            lamp(b, s * 4.0, n, y - 0.3, 0.12, 0, 0.2, 0.15)
        lamp(b, s * 3.4, 1.4, top - 0.25, 0.06, 1, 0.2, 0.12)
    lamp(b, 0, 10.6, sun - 0.3, 0.10, 0, 0.2, 0.15)
    b.marks = {"side": (1.6, 3.2, 8.3), "stern": (0, -12.4, 4.6), "mast": (0, 3.4, 10.2), "search": [(0.6, 4.2, 9.6)], "wash": -16.0, "wheel": (0.0, -14.0, 1.25, 0.72), "flag": staff(b, 0.0, -7.2, sun, 4.4, 0.8)}
    return b


def showboat(name, lod):
    """The Memphis Showboat, a party barge dressed as a riverboat: broad, two closed decks, a roof to dance on."""
    b = Vessel(name, lod)
    boat_hull(b, [(-15.2, 6.2, 0.8), (-14.0, 6.35, 0.8), (-6, 6.35, 0.8), (4, 6.35, 0.8), (11.6, 6.3, 0.82), (13.2, 5.8, 0.86), (14.3, 4.6, 0.92), (14.9, 3.2, 0.96), (15.2, 2.0, 1.0)])
    main, upper, roof = 0.8, 3.55, 6.25
    for y0, y1, half, front, count in ((main, upper, 6.0, 11.4, 15), (upper, roof, 5.75, 10.6, 14)):
        cabin(b, ring_of(half, -14.0, front, 0.6), y0, y1 - 0.1, count, y0 + 0.95, 1.15, 0.010, share=0.72, frame=DARK)
    deck2 = ring_of(6.35, -14.6, 12.9, 1.2)
    slab(b, deck2, upper, lip=0.1, top=DECK)
    lace(b, [*deck2, deck2[0]], upper - 0.1, step=0.6)
    deck3 = ring_of(6.35, -14.6, 11.4, 0.6)
    slab(b, deck3, roof, lip=0.1, top=ROOF, color=(168, 170, 168))
    lace(b, [*deck3, deck3[0]], roof - 0.1, step=0.6)
    balusters(b, [(6.2, 9.6), (6.2, 11.7), (5.0, 12.75), (-5.0, 12.75), (-6.2, 11.7), (-6.2, 9.6)], upper, gap=0.4)
    balusters(b, [(p[0] * 0.985, -1.6 + (p[1] + 1.6) * 0.99) for p in [*deck3, deck3[0]]], roof, gap=0.4)
    balusters(b, [(6.1, 11.6), (5.6, 13.1), (4.4, 14.2), (-4.4, 14.2), (-5.6, 13.1), (-6.1, 11.6)], 0.9, gap=0.4)
    house = ring_of(1.7, 5.6, 9.0, 0.3)
    cabin(b, house, roof, roof + 2.5, 3, roof + 1.2, 0.95, 0.0, share=0.8, dark=True)
    slab(b, ring_of(2.05, 5.2, 9.4, 0.3), roof + 2.62, lip=0.14, top=TRIM, color=RED)
    if lod < 2:
        for k, (e, n) in enumerate([(-1.7, 9.2), (0, 9.2), (1.7, 9.2), (1.9, 7.3), (1.9, 5.4), (0, 5.3), (-1.9, 5.4), (-1.9, 7.3)]):
            along = k in (3, 7)
            p = [at(e - (0 if along else 0.55), n - (0.55 if along else 0), roof + 2.62), at(e + (0 if along else 0.55), n + (0.55 if along else 0), roof + 2.62), at(e, n, roof + 3.7)]
            b.flat(p, [(0, 1, 2), (2, 1, 0)], color=(206, 208, 206), mat=METAL)
        for s in (-1, 1):
            stair(b, (s * 3.4, 14.4), (s * 3.4, 12.7), main, upper, w=1.0, color=WHITE, part=HOUSE)
            stair(b, (s * 5.0, 12.4), (s * 5.0, 9.4), upper, roof, w=1.0, color=WHITE, part=HOUSE)
            b.beam(at(s * 3.4, -14.2, 2.6), at(s * 3.4, -17.6, 1.7), 0.2, 0.3, color=WHITE, mat=PAINT, part=HOUSE)
    for s in (-1, 1):
        stack(b, s * 3.6, 9.6, roof, 11.6, 0.34, bands=(8.4,))
        for n in (-11, -5.5, 0, 5.5, 10):
            lamp(b, s * 6.0, n, upper - 0.3, 0.08, 1, 0.2, 0.14)
    solid(b, -2.6, -11.6, roof, 2.6, 1.7, 1.3, color=(206, 208, 206))
    board(b, (6.02, -4.0), (6.02, 4.0), main + 0.12, 0.7, 0.45)
    board(b, (-6.02, 4.0), (-6.02, -4.0), main + 0.12, 0.7, 0.45)
    b.marks = {"wheel": (0.0, -17.0, 1.7, 0.95), "flag": staff(b, 0.0, -14.2, roof, 4.6, 0.9)}
    return b


def little(name, lod):
    """The Memphis Queen II of 1955, smallest and oldest of the fleet: one saloon, an open deck under a blue roof, the pilothouse on top."""
    b = Vessel(name, lod)
    boat_hull(b, [(-10.6, 3.9, 0.8), (-9.8, 4.2, 0.8), (-5, 4.25, 0.78), (2, 4.25, 0.78), (6.4, 4.15, 0.84), (8.6, 3.5, 0.94), (9.8, 2.4, 1.02), (10.6, 1.0, 1.1)])
    main, upper, roof = 0.8, 3.2, 5.55
    cabin(b, ring_of(3.25, -8.6, 5.6, 0.4), main, upper - 0.1, 11, main + 0.85, 1.05, 0.010, share=0.74, frame=DARK)
    deck2 = [(3.75, -9.2), (3.75, 6.6), (2.9, 8.0), (-2.9, 8.0), (-3.75, 6.6), (-3.75, -9.2)]
    slab(b, deck2, upper, lip=0.1, top=DECK)
    lace(b, [*deck2, deck2[0]], upper - 0.1)
    balusters(b, [(p[0] * 0.985, p[1] * 0.99) for p in [*deck2, deck2[0]]], upper, gap=0.36)
    top = ring_of(3.65, -9.1, 6.2, 0.3)
    slab(b, top, roof, lip=0.14, top=ROOF, color=BLUE)
    lace(b, [*top, top[0]], roof - 0.14, deep=0.22)
    if lod < 2:
        for s in (-1, 1):
            for n in (-8.9, -6.0, -3.1, -0.2, 2.9, 6.0):
                b.beam(at(s * 3.5, n, upper), at(s * 3.5, n, roof - 0.12), 0.09, 0.09, up=(1, 0, 0), color=WHITE, mat=PAINT, part=HOUSE)
            stair(b, (s * 1.7, 9.6), (s * 1.7, 7.9), 0.95, upper, w=0.9, color=WHITE, part=HOUSE)
            solid(b, s * 2.1, -11.6, 0.4, 0.28, 2.4, 0.36, skip=(), color=WHITE, part=HOUSE)
    benches(b, np.arange(-7.6, 4.6, 1.5), 3.2, upper, aisle=1.0)
    wheelhouse(b, 1.35, 0.6, 3.2, roof, roof + 1.0, roof + 1.95, roof + 2.35, roof=HOUSE, roof_color=WHITE)
    for s in (-1, 1):
        stack(b, s * 2.3, 4.7, roof, 9.4, 0.22, crown=BLACK)
    balusters(b, [(3.7, 7.0), (3.3, 8.7), (2.25, 9.7), (0.9, 10.4), (-0.9, 10.4), (-2.25, 9.7), (-3.3, 8.7), (-3.7, 7.0)], 0.95, gap=0.36)
    board(b, (3.27, -2.2), (3.27, 1.8), upper - 0.62, 0.46, 0.32)
    board(b, (-3.27, 1.8), (-3.27, -2.2), upper - 0.62, 0.46, 0.32)
    for s in (-1, 1):
        for n in (-7, -2, 3):
            lamp(b, s * 3.0, n, roof - 0.3, 0.06, 1, 0.2, 0.13)
    b.marks = {"wheel": (0.0, -12.0, 1.1, 0.55), "flag": staff(b, 0.0, -8.6, roof, 3.0, 0.7)}
    return b


def yacht(name, lod):
    """The long white motor yacht that shares the landing: 33 m, a high bow, a band of windows and one plain roof."""
    b = Vessel(name, lod)
    rows = [(-16.0, 3.1, 1.5), (-15.0, 3.45, 1.5), (-6, 3.6, 1.65), (4, 3.55, 2.0), (9, 3.1, 2.4), (13, 1.9, 2.85), (16.2, 0.25, 3.3)]
    boat_hull(b, rows, white=(0.42, 0.35, 0.3))
    cabin(b, ring_of(2.95, -13.6, 6.2, 0.6), 1.5, 4.0, 13, 2.45, 0.95, 0.006, share=0.86, frame=DARK)
    slab(b, [(3.4, -15.6), (3.4, 6.4), (2.6, 8.4), (-2.6, 8.4), (-3.4, 6.4), (-3.4, -15.6)], 4.1, lip=0.14, top=HOUSE, edge=HOUSE)
    cabin(b, ring_of(2.55, -9.5, 5.6, 0.6), 4.1, 6.3, 9, 4.95, 0.9, 0.0, share=0.88, frame=DARK, dark=True)
    slab(b, [(3.25, -15.2), (3.25, 6.0), (2.5, 7.4), (-2.5, 7.4), (-3.25, 6.0), (-3.25, -15.2)], 6.4, lip=0.16, top=HOUSE, edge=HOUSE)
    if lod < 2:
        rail(b, [(3.3, -9.6), (3.3, -15.5), (-3.3, -15.5), (-3.3, -9.6)], 4.1, part=0, color=WHITE, gap=0.9)
        rail(b, [(3.0, 9.6), (1.85, 13.1), (0.2, 16.0), (-0.2, 16.0), (-1.85, 13.1), (-3.0, 9.6)], 2.7, part=0, color=WHITE, gap=0.9, h=0.8)
        for s in (-1, 1):
            for n in (-15.0, -12.3):
                b.beam(at(s * 3.1, n, 4.1), at(s * 3.1, n, 6.3), 0.09, 0.09, up=(1, 0, 0), color=WHITE, mat=PAINT)
        b.tube([at(0, 1.0, 6.4), at(0, 1.0, 9.6)], [0.07, 0.04], sides=6, color=WHITE, mat=PAINT)
        b.beam(at(-1.0, 1.0, 8.3), at(1.0, 1.0, 8.3), 0.08, 0.08, color=WHITE, mat=PAINT)
    b.marks = {}
    return b


def flybridge(name, lod):
    """A motor yacht of 19 m with an open upper bridge and a pulpit over the bow, after the outline of the one at the landing."""
    b = Vessel(name, lod)
    rows = [(-9.3, 2.35, 1.25), (-8.6, 2.6, 1.25), (-3, 2.7, 1.35), (2.5, 2.6, 1.6), (5.6, 2.0, 1.85), (8.0, 1.05, 2.1), (9.6, 0.16, 2.3)]
    boat_hull(b, rows, low=-0.7, white=(0.3, 0.28, 0.35))
    # The saloon: white below, one dark sweep of glass, and a raked windshield.
    low, high = ring_of(2.12, -5.4, 4.4, 1.0), ring_of(1.98, -5.4, 3.0, 0.8)
    for k, ((a, c), (p, q)) in enumerate(zip(edges(low), edges(high), strict=True)):
        plating(b, a, c, 1.35, 2.35, part=0)
        quad(b, [(*a, 2.35), (*c, 2.35), (*q, 3.4), (*p, 3.4)], color=(40, 50, 56), mat=GLASS, light=0.008 if k in (0, 5) else 0.0, prog=2)
        if lod < 2:
            for t in (0.0, 0.34, 0.67) if frame_on(a, c)[2] > 2 else (0.0,):
                f, g = [x + (y - x) * t for x, y in zip(a, c)], [x + (y - x) * t for x, y in zip(p, q)]
                b.beam(at(*f, 2.35), at(*g, 3.4), 0.13 if t else 0.2, 0.07, up=(1, 0, 0), color=WHITE, mat=PAINT)
    solid(b, 0, 5.35, 1.6, 2.5, 2.3, 0.62, color=WHITE)
    solid(b, 0, 5.5, 2.22, 0.75, 0.75, 0.05, color=(36, 44, 50), mat=GLASS)
    # The upper bridge reaches aft over the cockpit.
    slab(b, ring_of(2.4, -8.3, 3.3, 0.9, 0.3), 3.55, lip=0.2, top=0, edge=0, soffit=0, color=(196, 192, 180), edge_color=WHITE)
    front = [(2.2, -3.2), (2.2, 1.7), (1.4, 2.7), (-1.4, 2.7), (-2.2, 1.7), (-2.2, -3.2)]
    for a, c in zip(front, front[1:]):
        for p in ([(*a, 3.55), (*c, 3.55), (*c, 4.3), (*a, 4.3)],):
            quad(b, p, color=WHITE, mat=PAINT)
            quad(b, p[::-1], color=WHITE, mat=PAINT)
    slab(b, ring_of(1.75, -3.3, 1.5, 0.5, 0.3), 5.75, lip=0.14, top=0, edge=0, soffit=0, color=WHITE, edge_color=WHITE)
    if lod < 2:
        a, c = (1.35, 2.72), (-1.35, 2.72)
        quad(b, [(*a, 4.3), (*c, 4.3), (-1.25, 2.4, 4.72), (1.25, 2.4, 4.72)], color=(36, 44, 50), mat=GLASS)
        for e in (-1.6, 1.6):
            for n in (-3.0, 1.0):
                b.beam(at(e, n, 3.55), at(e, n * 0.9, 5.65), 0.07, 0.07, up=(1, 0, 0), color=WHITE, mat=PAINT)
        solid(b, 0.55, 1.5, 3.55, 1.0, 0.55, 1.05, color=WHITE)
        for e, n, w, l, h in ((0.55, 0.55, 0.6, 0.55, 0.55), (-0.75, 0.6, 0.6, 0.55, 0.55), (-1.6, -1.6, 0.6, 2.3, 0.45), (0.6, -2.7, 1.8, 0.6, 0.45)):
            solid(b, e, n, 3.55, w, l, h, color=(204, 196, 178), mat=MATTE)
        rail(b, [(2.25, -3.3), (2.25, -8.1), (-2.25, -8.1), (-2.25, -3.3)], 3.55, h=0.9, part=0, color=(204, 206, 208), gap=1.1)
        rail(b, [(2.45, 2.2), (1.95, 5.5), (1.05, 7.9), (0.3, 10.2), (-0.3, 10.2), (-1.05, 7.9), (-1.95, 5.5), (-2.45, 2.2)], 2.2, h=0.9, part=0, color=(204, 206, 208), gap=1.0)
        for e in (-2.2, 2.2):
            b.beam(at(e, -8.0, 1.25), at(e, -8.0, 3.4), 0.08, 0.08, up=(1, 0, 0), color=WHITE, mat=PAINT)
        b.tube([at(0, -1.0, 5.75), at(0, -1.0, 6.5)], 0.05, sides=6, color=WHITE, mat=PAINT)
        b.lathe([(0.32, 0), (0.34, 0.12), (0.24, 0.24), (0.0, 0.27)], center=at(0, -0.2, 5.78), sides=12 if lod == 0 else 6, color=WHITE, mat=PAINT)
        for e in (-0.9, 0.9):
            b.beam(at(e, -2.4, 5.75), at(e * 1.2, -4.2, 9.4), 0.03, 0.03, up=(1, 0, 0), color=WHITE, mat=PAINT)
    # Pulpit, swimming platform, and the covered tender that hangs at the stern.
    solid(b, 0, 10.05, 2.42, 0.5, 1.5, 0.12, skip=(), color=WHITE)
    solid(b, 0, -9.95, 0.28, 4.3, 1.3, 0.12, skip=(), color=(168, 150, 124))
    for w, l, y, h in ((3.4, 1.15, 0.5, 0.4), (3.0, 0.8, 0.9, 0.22)):
        solid(b, 0, -9.9, y, w, l, h, skip=(), color=(58, 84, 112), mat=MATTE)
    if lod == 0:
        door(b, (-1.2, -5.42), (1.2, -5.42), 1.2, 1.3, color=(204, 206, 208))
        for s in (-1, 1):
            for n in (-6.8, -1.2, 3.0):  # fenders
                b.tube([at(s * 2.86, n, 0.35), at(s * 2.86, n, 1.05)], 0.14, sides=8, color=(36, 56, 100), mat=PAINT)
                b.beam(at(s * 2.8, n, 1.05), at(s * 2.7, n, 1.7), 0.02, 0.02, up=(1, 0, 0), color=PALE)
        solid(b, 0, -7.0, 1.25, 3.0, 0.7, 0.45, color=(204, 196, 178), mat=MATTE)
    lamp(b, 0, -6.4, 3.3, 0.05, 0, 0.12, 0.1)
    b.marks = {}
    return b


def gable(b, e0, e1, n0, n1, eave, ridge, color=ROOF_RED, over=0.35):
    """A ribbed metal roof over a rectangle, its ridge along the barge, white underneath."""
    e0, e1, n0, n1 = e0 - over, e1 + over, n0 - over, n1 + over
    m = (e0 + e1) / 2
    for p in ([(m, n0, ridge), (e1, n0, eave), (e1, n1, eave), (m, n1, ridge)], [(e0, n0, eave), (m, n0, ridge), (m, n1, ridge), (e0, n1, eave)]):
        quad(b, p, color=color, mat=RIBS)
        if b.lod < 2:
            quad(b, [(x, n, y - 0.07) for x, n, y in p][::-1], color=WHITE, mat=PAINT, ao=0.4)
    for p in ([(e0, n0, eave), (e1, n0, eave), (m, n0, ridge)], [(e1, n1, eave), (e0, n1, eave), (m, n1, ridge)]):
        b.flat([at(*q) for q in p], [(0, 1, 2)], color=WHITE, mat=PAINT)


def pontoon_deck(b, e, n, w, l, deck, low=-0.5, color=(101, 108, 113), side=(52, 50, 50)):
    """A barge deck, slate grey as the aerial photographs show the landing."""
    solid(b, e, n, low, w, l, deck - low - 0.01, skip=("-y", "+y"), color=side, mat=PLATE)
    quad(b, [(e - w / 2, n - l / 2, deck), (e + w / 2, n - l / 2, deck), (e + w / 2, n + l / 2, deck), (e - w / 2, n + l / 2, deck)], color=color, mat=WALKED)


def table_at(b, e, n, y):
    """A table with a bench on either side."""
    solid(b, e, n, y + 0.68, 0.72, 1.7, 0.06, skip=(), color=(196, 190, 174), mat=WOOD)
    for d in (-0.62, 0.62):
        solid(b, e + d, n, y + 0.4, 0.26, 1.7, 0.05, skip=(), color=(196, 190, 174), mat=WOOD)
    for d in (-0.6, 0.6):
        solid(b, e, n + d, y, 1.2, 0.07, 0.68, color=GREY)


def rooms(b, w, e, s, n, y0, y1, step=2.4, doors=(1, 3), lit=0.010):
    """Plain white rooms on a barge."""
    for k, (a, c) in enumerate(edges([(w, s), (e, s), (e, n), (w, n)])):
        plating(b, a, c, y0, y1, part=0)
        _, _, size = frame_on(a, c)
        count = max(1, round(size / step))
        for i in range(count):
            if k in (1, 3) and i in doors:
                door(b, a, c, size * (i + 0.5) / count, y0)
            else:
                window(b, a, c, size * (i + 0.5) / count, y0 + 0.9, 1.1, 0.95, lit, frame=DARK)


def landing_long(name, lod, old=False):
    """The long barge of the landing, 44 m, forward toward the end where people come aboard. Its cabins stand on the left side: until
    2024 two short ones, now a single red roof with tables under it."""
    b = Vessel(name, lod)
    posts = {"color": WHITE, "mat": PAINT}
    pontoon_deck(b, 0, 0, 8.5, 44.0, 1.1, low=-0.7, color=(101, 108, 113) if old else (122, 128, 131))
    if old:
        for s, n in ((8.0, 21.0), (-11.4, 1.8)):
            gable(b, -4.0, -0.3, s, n, 3.7, 4.5)
            rooms(b, -3.8, -0.5, s + 0.2, n - 0.2, 1.1, 3.7)
    else:
        gable(b, -3.85, 0.95, -19.25, 17.85, 3.75, 4.75)
        rooms(b, -3.45, 0.25, -2.75, 9.25, 1.1, 3.8)
        solid(b, -1.25, 3.05, 4.35, 1.5, 5.4, 0.95, color=PALE)
        if lod < 2:
            for n in np.arange(-18.95, 17.85, 4.08):
                for e in (-3.85, 1.05):
                    b.beam(at(e, n, 1.1), at(e, n, 3.72), 0.11, 0.11, up=(1, 0, 0), **posts)
            quad(b, [(3.95, -19.75, 3.25), (3.95, -1.75, 3.25), (1.15, -1.75, 3.65), (1.15, -19.75, 3.65)], color=(214, 214, 208), mat=MATTE)
            quad(b, [(1.15, -19.75, 3.62), (1.15, -1.75, 3.62), (3.95, -1.75, 3.22), (3.95, -19.75, 3.22)], color=(214, 214, 208), mat=MATTE, ao=0.6)
            for n in np.arange(-19.55, -0.75, 4.4):
                b.beam(at(3.85, n, 1.1), at(3.85, n, 3.25), 0.07, 0.07, up=(1, 0, 0), **posts)
    if lod < 2:
        rail(b, [(1.2, 21.85), (4.05, 21.85), (4.05, 14.0)], 1.1, part=0, color=WHITE, gap=0.6)
        rail(b, [(4.05, 6.0), (4.05, -21.8), (-4.05, -21.8), (-4.05, 21.85), (-1.4, 21.85)], 1.1, part=0, color=WHITE, gap=0.6)
    if lod == 0:
        if not old:
            for n in np.arange(-17.75, -4.2, 2.7):
                table_at(b, 2.5, n, 1.1)
                table_at(b, -1.2, n, 1.1)
        for e, n, h in ((-2.9, 11.8, 1.9), (-3.0, 13.4, 1.2), (-2.8, 15.2, 1.5), (-3.1, 19.6, 1.0)):
            solid(b, e, n, 1.1, 0.9, 1.2, h, color=(180, 184, 184))
        lifering(b, (0.25 if not old else -0.5, 9.0), (0.25 if not old else -0.5, 10.6), 0.8, 2.6)
    for n in np.arange(-16.75, 18, 7.0):
        lamp(b, 0.5, n, 3.55, 0.10, 1, 0.12, 0.2)
    b.marks = {}
    return b


def landing_walk(name, lod):
    """The walkway the bows lie at, a float, and the second barge with rooms under a red gable. Forward toward its head at the long barge."""
    b = Vessel(name, lod)
    pontoon_deck(b, 0, -13.75, 4.8, 27.5, 0.75)
    pontoon_deck(b, 0, -31.1, 7.0, 7.0, 0.8)
    pontoon_deck(b, 0.7, -48.7, 6.7, 28.0, 1.0, low=-0.7)
    if lod < 2:
        rail(b, [(2.3, -0.3), (2.3, -14.6)], 0.78, part=0, color=WHITE, gap=0.7)
        rail(b, [(2.3, -17.8), (2.3, -27.6), (3.35, -27.8), (3.35, -34.4)], 0.78, part=0, color=WHITE, gap=0.7)
        rail(b, [(3.85, -58.6), (3.85, -62.5), (-2.45, -62.5), (-2.45, -58.6)], 1.0, part=0, color=WHITE, gap=0.7)
        for n in (-5, -15, -25):
            b.beam(at(2.35, n, 0.75), at(2.35, n, 2.65), 0.06, 0.06, up=(1, 0, 0), color=GREY, mat=PAINT)
    rooms(b, -2.15, 3.55, -57.8, -35.4, 1.0, 3.5, step=2.6, doors=(1, 5), lit=0.008)
    gable(b, -2.15, 3.55, -57.8, -35.4, 3.5, 4.7, color=(148, 80, 82))
    if lod == 0:
        for n in np.arange(-25.5, 0, 5.2):  # bollards and boxes along the walkway
            solid(b, -1.8, n, 0.75, 0.34, 0.34, 0.6, color=(40, 40, 42))
            solid(b, 1.8, n + 2.4, 0.75, 0.8, 1.3, 0.7, color=(196, 198, 192))
        for e, n in ((-1.0, -60.0), (2.0, -60.8), (0.6, -59.4)):
            solid(b, e, n, 1.0, 0.9, 0.9, 0.8, color=(118, 98, 74), mat=WOOD)
    for n in (-5, -15, -25):
        lamp(b, 2.2, n, 2.6, 0.06, 0, 0.12, 0.14)
    for n in (-37.5, -47, -56):
        lamp(b, -2.4, n, 3.35, 0.08, 1, 0.12, 0.16)
    b.marks = {}
    return b


def landing_work(name, lod):
    """The old deck barge full of gear nearest to the stones: planks, a red and white roof at its far end, a skiff on deck."""
    b = Vessel(name, lod)
    pontoon_deck(b, 0, 0, 8.0, 36.8, 1.15, low=-0.6, color=TIMBER, side=(104, 66, 48))
    for (n0, n1), color in (((9.6, 18.0), PALE), ((-1.8, 9.0), (152, 80, 78))):
        for a, c in edges([(-3.6, n0), (3.6, n0), (3.6, n1), (-3.6, n1)]):
            plating(b, a, c, 1.15, 3.3, part=0, color=(212, 208, 198))
        gable(b, -3.6, 3.6, n0, n1, 3.3, 3.95, color=color, over=0.2)
    if lod < 2:
        for e, n, w, l, h, color in ((-1.6, -5.0, 1.8, 3.6, 0.7, (232, 232, 226)), (1.8, -11.6, 1.5, 4.4, 1.5, (70, 78, 84)), (-2.0, -15.4, 1.6, 1.4, 1.1, (150, 60, 44)), (2.2, -16.2, 1.2, 1.6, 0.9, (120, 116, 104)), (0.0, -8.6, 1.2, 1.2, 1.3, (56, 60, 62))):
            solid(b, e, n, 1.15, w, l, h, color=color)
        rail(b, [(3.8, -2.2), (3.8, -18.2), (-3.8, -18.2), (-3.8, -2.2)], 1.15, part=0, color=(150, 152, 150), gap=1.8)
    lamp(b, 0, -2.1, 3.4, 0.08, 1, 0.12, 0.16)
    b.marks = {}
    return b


def landing_shed(name, lod):
    """A small float with a red-roofed shed and a skiff, tied between the pleasure boats."""
    b = Vessel(name, lod)
    pontoon_deck(b, 0, 0, 4.3, 16.5, 0.6)
    rooms(b, -1.25, 1.25, -2.9, 8.0, 0.6, 2.7, step=2.7, doors=(2,), lit=0.0)
    gable(b, -1.25, 1.25, -2.9, 8.0, 2.7, 3.35, color=(148, 70, 76))
    if lod < 2:
        simple = [(-1.05, -7.6), (1.05, -7.6), (1.05, -4.9), (0.35, -3.7), (-0.35, -3.7), (-1.05, -4.9)]
        for a, c in edges(simple):
            quad(b, [(*a, 0.75), (*c, 0.75), (c[0] * 1.12, c[1], 1.35), (a[0] * 1.12, a[1], 1.35)], color=WHITE, mat=PAINT)
        b.flat([at(e, n, 1.1) for e, n in simple], [tuple(range(6))], color=(190, 184, 168), mat=PAINT)
        for e in (-2.0, 2.0):
            for n in (-7.8, 0.0, 7.8):
                solid(b, e, n, 0.6, 0.22, 0.22, 0.35, color=(40, 40, 42))
    b.marks = {}
    return b


GANGWAY = 15.5


def gangway(name, lod):
    """The bridge from the landing to the stones: white trusses, hinged at the barge; the page tilts it with the river."""
    b = Vessel(name, lod)
    L = GANGWAY
    quad(b, [(-0.95, 0, 0.06), (0.95, 0, 0.06), (0.95, L, 0.06), (-0.95, L, 0.06)], color=(150, 146, 138), mat=WALKED)
    quad(b, [(-0.95, L, 0.0), (0.95, L, 0.0), (0.95, 0, 0.0), (-0.95, 0, 0.0)], color=(120, 118, 112), mat=PAINT, ao=0.5)
    # It rolls up and down the stones on two wheels; a yellow plate leads down to them.
    quad(b, [(-0.8, L - 0.1, 0.05), (0.8, L - 0.1, 0.05), (0.8, L + 2.2, -0.24), (-0.8, L + 2.2, -0.24)], color=(206, 176, 62), mat=WALKED)
    for s in (-1, 1):
        b.tube([at(s * 1.0, L - 0.6, -0.3), at(s * 1.2, L - 0.6, -0.3)], 0.3, sides=(12, 6, 4)[lod], color=(34, 34, 36), mat=MATTE)
    for s in (-1, 1):
        kw = {"color": WHITE, "mat": PAINT}
        for y in (0.03, 1.12) if lod < 2 else (0.5,):
            b.beam(at(s, 0, y), at(s, L, y), 0.09, 0.12 if lod < 2 else 0.9, **kw)
        if lod < 2:
            n = 10 if lod == 0 else 5
            for k in range(n + 1):
                b.beam(at(s, L * k / n, 0.03), at(s, L * k / n, 1.12), 0.07, 0.07, up=(1, 0, 0), **kw)
                if k < n and lod == 0:
                    b.beam(at(s, L * k / n, 0.05 if k % 2 else 1.08), at(s, L * (k + 1) / n, 1.08 if k % 2 else 0.05), 0.05, 0.05, **kw)
    b.marks = {}
    return b
