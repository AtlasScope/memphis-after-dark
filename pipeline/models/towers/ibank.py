"""One Commerce Square, 1973: a thick egg-crate of precast concrete with deep-set dark glass, and a red disc with a white i.

The depth is the building: every window lies 0.85 m behind the face, over a sloping sill that catches the sun.
Bays and storeys from photographs of 2016 and 2026, heights and roof from lidar.
"""
import numpy as np
import shapely

from arch import cut_wall, flag
from mesh_format import CHURCH, CONCRETE, CORRUGATED, HOSPITAL, MATTE, METAL, OFFICE, PAINT, PLANTING, STONE

from .parts import Site, beacon, dish, parapet, ribbon

FACE, SILL, SOFFIT, STAIN = (203, 194, 181), (214, 208, 197), (166, 160, 149), (172, 164, 152)
PANE = (14, 15, 18)
S, ROW0, LAST = 3.715, 106.34, 25
ROW = lambda k: ROW0 - k * S
HALF, BACK, DEEP = 0.86, 0.85, 1.5  # DEEP: recess of the tallest row
LIP = 1.44                 # height of the level bands; above them the sill leans back to the glass
TOP, HEAD = 121.9, 112.75  # parapet, and the edge over the taller top row
HIGH = (109.27, 111.4)     # glass of that row
U0, V0, U1, V1 = -15.9, -23.0, 18.7, 20.3
WIDE = [(1.21 + 5.84 * i + 0.37, 1.21 + 5.84 * (i + 1) - 0.37) for i in range(7)]  # openings of the long sides
SHORT = [(1.4, 12.4), (13.45, 21.15), (22.2, 33.2)]                                    # and of the short ones


LATE = (0, 1, 7, 15)  # rows with light far into the evening, besides the tallest one: the top three in 2022, single ones in 2026
PALE = (2, 3, 4)      # rows with something pale behind the whole width of their glass, in February 2026


def windows(b):
    kw = dict(frame=(44, 44, 46), glass=PANE, blinds=0.04, mirror=0.03, bar=0.03, recess=0.03, use=OFFICE)
    # A cell is as high as a storey, though only its lower part shows between the spandrels: lower cells would be averaged
    # too early with distance, and every window of the tower would glow a little. Lamps and blinds change from opening to opening.
    part = lambda h, seed, **look: ribbon(b, 1.275, S, h + 0.6, panes=4, lift=(h - S) / 2, seed=seed, **(kw | look))
    late = dict(use=HOSPITAL, cool=0.0)  # lit two times out of three until ten at night, in a warmer white
    return {
        "pane": part(2 * HALF, 0.81, use=CHURCH),  # hardly ever lit in the evening, as photographs of 2015 and 2022 show it
        "pale": part(2 * HALF, 0.84, use=CHURCH, glass=(112, 107, 97), blinds=0.0, mirror=0.0),
        "late": part(2 * HALF, 0.82, **late),
        "top": part(HIGH[1] - HIGH[0], 0.83, **late),
        "hall": ribbon(b, 1.23, 8.0, 8.4, across=2.6, seed=0.85, **(kw | dict(blinds=0.0, level=0.03))),
    }


def crate(b, w, g, openings):
    """Piers, spandrels and glass of one side."""
    concrete = dict(color=FACE, mat=CONCRETE)
    L = w.length
    edges = [0.0, *[q for o in openings for q in o], L]
    foot = ROW(LAST) - HALF
    # Unbroken uprights between the openings.
    for a, c in zip(edges[::2], edges[1::2]):
        ends = "TB" + ("L" if a == 0 else "") + ("R" if c == L else "")
        w.boxes(b, [(a, c, foot, HEAD, -BACK, 0)], skip=ends, **concrete)
        w.boxes(b, [(a, c, ROW(0) + HALF, HEAD, -DEEP, -BACK)], skip="F" + ends, ao=0.6, **concrete)
    a, c = (np.array(q) for q in zip(*openings))
    k = np.arange(LAST)
    s0, z = [q.ravel() for q in np.meshgrid(a, ROW(k + 1) + HALF, indexing="ij")]
    s1, _ = [q.ravel() for q in np.meshgrid(c, k, indexing="ij")]
    w.moulds(b, s0, s1, z, [(-BACK, 0), (0, 0)], ends=False, color=SOFFIT, mat=CONCRETE, ao=0.5)
    w.moulds(b, s0, s1, z, [(0, 0), (0, LIP)], ends=False, **concrete)
    w.moulds(b, s0, s1, z, [(0, LIP), (-BACK, S - 2 * HALF)], ends=False, color=SILL, mat=CONCRETE)
    # The top row is taller and lies under a slanting head.
    w.moulds(b, a, c, ROW(0) + HALF, [(-BACK, 0), (0, 0)], ends=False, color=SOFFIT, mat=CONCRETE, ao=0.5)
    w.moulds(b, a, c, ROW(0) + HALF, [(0, 0), (0, 1.4)], ends=False, **concrete)
    w.moulds(b, a, c, ROW(0) + HALF, [(0, 1.4), (-DEEP, HIGH[0] - ROW(0) - HALF)], ends=False, color=STAIN, mat=CONCRETE)
    w.moulds(b, a, c, HIGH[1], [(-DEEP, 0), (0, HEAD - HIGH[1])], ends=False, color=FACE, mat=CONCRETE)
    for p, q in openings:
        n = max(1, round((q - p) / 2.55)) / 2
        for k in range(LAST + 1):
            w.wall(b, p, q, ROW(k) - HALF, ROW(k) + HALF, d=-BACK, part=g["late" if k in LATE else "pale" if k in PALE else "pane"], cols=n, rows=2 * HALF / S, color=(60, 60, 62), mat=PAINT)
        w.wall(b, p, q, *HIGH, d=-DEEP, part=g["top"], cols=n, rows=(HIGH[1] - HIGH[0]) / S, color=(60, 60, 62), mat=PAINT)
    # Blank band and its joints.
    streaked(b, w)
    joints = [(p + q) / 2 for p, q in zip(edges[2:-1:2], edges[1:-1:2])] if len(openings) > 3 else np.linspace(0, L, 6)[1:-1]
    w.boxes(b, [(x - 0.03, x + 0.03, HEAD, TOP, 0, 0.012) for x in joints], skip="LRTB", color=(158, 152, 143))
    w.boxes(b, [(0, L, 115.0, 115.05, 0, 0.012)], skip="LRTB", color=(158, 152, 143))


def streaked(b, w):
    """The blank band under the roof, with the dark runs that half a century of rain has drawn on it from the edge down."""
    rng = np.random.default_rng(int(w.length * 10) + ord(w.site.key[0]))
    n = int(w.length / 0.8)
    s, z = np.linspace(0, w.length, n + 1), np.array([HEAD, HEAD + 4.5, TOP])
    run = np.convolve(rng.uniform(0, 1, n + 3), (0.25, 0.5, 0.25), "valid") ** 2
    tone = np.stack([np.ones(n + 1), 1 - 0.14 * run, 0.9 - 0.3 * run], 1)
    q = np.concatenate([w.pts(s, h) for h in z])
    k = np.concatenate([np.arange(n) + j * (n + 1) for j in range(2)])
    tri = np.concatenate([np.stack([k, k + 1, k + n + 2], 1), np.stack([k, k + n + 2, k + n + 1], 1)])
    uv = np.stack([np.tile(s, 3), np.repeat(z - HEAD + HEAD % 7.2, n + 1)], 1)
    b.add(q, np.tile(w.out, (len(q), 1)), tri, color=np.array(FACE) * tone.T.reshape(-1, 1), mat=CONCRETE, uv=uv)


def disc(b, w):
    """The bank's mark: red disc with a white i, and the word beside it in dark slab letters."""
    s, z, r = 14.7, 118.8, 3.9
    dot = shapely.Point(0, 2.05).buffer(0.78, quad_segs=8)
    stem = shapely.Polygon([(-1.0, 0.92), (0.72, 0.92), (0.72, -2.05), (1.15, -2.05), (1.15, -2.85), (-1.05, -2.85), (-1.05, -2.05), (-0.55, -2.05), (-0.55, 0.2), (-1.0, 0.2)])
    letter = shapely.union_all([dot, stem])
    disk = shapely.Point(0, 0).buffer(r, quad_segs=14)
    w.plate(b, disk.difference(letter), 0.0, 0.42, at=((s, z),), color=(188, 32, 30), side=(130, 24, 23), mat=PAINT, light=0.005)
    w.plate(b, letter, 0.0, 0.42, at=((s, z),), color=(246, 244, 240), mat=PAINT, light=0.02)
    w.text(b, "bank", 20.35, 115.75, 3.85, d=0.05, font="roboto-slab", weight=700, align="left", spacing=-0.05, depth=0.3, side=(40, 38, 38), color=(58, 55, 54), mat=PAINT)


def shaft(b, fine, s, g):
    for side, w in s.faces(U0, V0, U1, V1).items():
        crate(b, w, g, WIDE if side in "WE" else SHORT)
        if side in "WE":
            disc(b, w)


def roof(b, fine, s):
    """Behind the parapet: a sunken court with cooling towers, the brown lift house and its thicket of aerials."""
    pit = (-12.4, 8.6, 14.0, 17.4)
    hole = shapely.Polygon(s.ring((pit[0], pit[1]), (pit[2], pit[1]), (pit[2], pit[3]), (pit[0], pit[3])))
    ring = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
    b.prism(s.polygon(*ring).difference(hole), s.y(119.49), s.y(119.5), color=(156, 152, 144), mat=MATTE, ao=0.85)
    b.prism(hole, s.y(113.39), s.y(113.4), color=(96, 94, 90), ao=0.4)
    for w in s.faces(*pit).values():
        p, r = w.plan(w.length), w.plan(0)
        b.wall((p[0], -p[1]), (r[0], -r[1]), s.y(113.4), s.y(119.5), color=(150, 146, 138), mat=CONCRETE, ao=0.6)
    parapet(b, s, ring, 119.5, TOP - 119.5, thick=1.2, color=(190, 185, 176), mat=CONCRETE, coping=(204, 199, 190))
    metal = dict(color=(122, 132, 131), mat=CORRUGATED)
    for u0, u1, n in ((-11.4, -0.8, 4), (1.0, 13.0, 5)):
        s.box(b, u0, 10.6, u1, 14.9, 113.4, 122.3, **metal)
        s.box(b, u0 - 0.1, 10.5, u1 + 0.1, 15.0, 122.1, 122.35, color=(170, 178, 176), mat=PAINT)
        for u in np.linspace(u0, u1, 2 * n + 1)[1::2]:
            b.lathe([(1.14, 0), (1.14, 0.55), (1.0, 0.85), (0.9, 0.85), (0.9, 0.3), (0.0, 0.3)], center=s.at(u, 12.75, 122.3), sides=16, color=(158, 166, 164), mat=PAINT)
    house = (-4.4, -14.1, 6.4, -0.6)
    s.box(b, *house, 119.5, 123.0, color=(108, 90, 78), mat=CORRUGATED)
    s.box(b, house[0] - 0.15, house[1] - 0.15, house[2] + 0.15, house[3] + 0.15, 122.9, 123.4, color=(206, 204, 198), mat=PAINT)
    for u0, u1 in ((-12.3, -5.6), (6.0, 12.6)):
        s.box(b, u0, 1.3, u1, 4.8, 119.5, 121.7, color=(178, 174, 166), mat=CONCRETE)
    white = dict(color=(232, 234, 234), mat=PAINT)
    p = s.at(-0.2, -0.4, 0)
    b.lathe([(0.75, 0), (0.75, 1.6), (1.0, 1.7), (1.0, 3.4), (0.7, 3.7), (0, 3.9)], center=(p[0], s.y(123.4), p[2]), sides=12, **white)
    rng = np.random.default_rng(73)
    spots = [(-3.6, -1.4, 131.8), (-3.2, -3.2, 128.8), (-2.4, -1.2, 130.6), (-0.9, -5.0, 131.2), (0.6, -7.2, 129.2), (1.6, -2.0, 131.9), (2.2, -9.0, 130.0), (3.4, -4.4, 128.4), (4.6, -6.2, 126.8), (5.6, -12.0, 131.4), (-3.8, -8.2, 127.6), (0.2, -12.6, 126.4)]
    for i, (u, v, top) in enumerate(spots):
        p = s.at(u, v, 0)
        mesh = b if i % 3 == 0 else fine
        mesh.tube([(p[0], s.y(123.3), p[2]), (p[0], s.y(top), p[2])], [0.09, 0.035], sides=5, color=(214, 216, 216) if i % 2 else (128, 116, 104), mat=PAINT)
    for u, v, z, r in ((-3.9, -5.4, 124.6, 1.0), (1.2, -0.9, 124.4, 0.8), (3.6, -1.0, 124.8, 0.9), (5.9, -9.8, 125.0, 1.3), (-1.8, -13.6, 124.4, 0.8)):
        dish(fine, s.at(u, v, 123.3), s.at(u, v, z), r, rng.uniform(0, 2 * np.pi))
    # Striped posts with red lamps at the corners.
    for u, v in ((U0 + 0.6, V0 + 0.6), (U1 - 0.6, V0 + 0.6), (U1 - 0.6, V1 - 0.6), (U0 + 0.6, V1 - 0.6)):
        p = s.at(u, v, 0)
        for i in range(4):
            fine.lathe([(0.2, 0.0), (0.2, 0.3)], center=(p[0], s.y(TOP + 0.3 * i), p[2]), sides=8, color=(190, 44, 40) if i % 2 == 0 else (236, 236, 232), mat=PAINT)
        beacon(b, s, u, v, TOP + 1.2)


def base(b, fine, s, g):
    """Below the last windows the wall runs down in long wedges to two storeys of small windows and the tall entrances."""
    foot, bottom = ROW(LAST) - HALF, -1.6
    concrete = dict(color=FACE, mat=CONCRETE)
    behind = dict(part=g["hall"], color=(52, 52, 54), mat=PAINT)
    for side, w in s.faces(U0, V0, U1, V1).items():
        spans = WIDE if side in "WE" else SHORT
        for p, q in spans:
            w.moulds(b, p, q, 9.4, [(0, 0), (-BACK, foot - 9.4)], ends=False, color=SILL, mat=CONCRETE)
        edges = [0.0, *[q for o in spans for q in o], w.length]
        w.boxes(b, [(p, q, 9.4, foot, -BACK, 0) for p, q in zip(edges[::2], edges[1::2])], skip="TB", **concrete)
        holes, low = [], 1.5
        for i, (p, q) in enumerate(spans):
            m = (p + q) / 2
            half = min(1.8, (q - p) * 0.36) if side in "WE" else (q - p) * 0.36
            if side == "W" and 2 <= i <= 4:
                holes.append(shapely.box(m - 1.9, s.y(bottom), m + 1.9, s.y(7.5)))
            elif side == "E" and i % 3 == 1:
                holes.append(shapely.box(m - 2.0, s.y(bottom), m + 2.0, s.y(3.6)))
            else:
                holes += [shapely.box(m - half, s.y(z), m + half, s.y(z + 2.4)) for z in (low, 5.2)]
        cut_wall(b, w.plan(0), w.plan(w.length), s.y(bottom), s.y(9.4), holes, depth=0.9, behind=behind, **concrete)
        if side == "W":
            for i in (2, 3, 4):  # dark bands across the entrances
                m = sum(WIDE[i]) / 2
                w.boxes(b, [(m - 1.9, m + 1.9, 3.7, 5.0, -0.85, -0.6)], skip="B", color=(74, 72, 70), mat=METAL)
            m = sum(WIDE[3]) / 2
            w.text(fine, "ONE COMMERCE SQUARE", m, 4.2, 0.26, d=-0.59, font="montserrat", weight=600, depth=0.02, color=(214, 210, 202))
            w.plate(b, shapely.Point(0, 0).buffer(0.55, quad_segs=6), 0, 0.12, at=((1.6, 4.45),), color=(204, 40, 34), mat=PAINT, light=0.005)
            w.text(fine, "i", 1.6, 4.17, 0.55, d=0.12, font="roboto-slab", weight=900, depth=0.01, color=(246, 244, 240), light=0.02)
            w.text(b, "independent bank", 2.5, 4.2, 0.62, d=0.02, font="roboto-slab", weight=700, align="left", depth=0.1, color=(58, 56, 56), mat=PAINT)


def plaza(b, fine, s):
    """Sunken forecourt on Main Street behind walls of black granite."""
    dark, floor = dict(color=(44, 44, 46), mat=STONE), -0.68
    ground = [(-26.6, V0), (U0, V0), (U0, 19.6), (-26.6, 19.6)]
    b.prism(s.polygon(*ground), s.y(floor - 0.3), s.y(floor), color=(92, 88, 84), mat=STONE)
    for u, v in ((-24.0, 4.0), (-21.0, 1.0), (-24.2, -3.0), (-19.0, -6.0), (-22.0, -10.0), (-18.6, 9.0)):
        b.prism(s.polygon((u - 1.0, v), (u, v - 1.0), (u + 1.0, v), (u, v + 1.0)), s.y(floor), s.y(floor + 0.012), color=(156, 150, 142), mat=STONE)
    s.box(b, -27.1, -20.5, -26.5, 19.9, -1.2, 1.55, **dark)
    s.box(b, -27.1, 19.4, -21.4, 20.0, -1.2, 1.75, **dark)
    s.box(b, -17.2, 19.4, U0, 20.0, -1.2, 1.75, **dark)
    n = 13
    for k in range(n):  # steps from Union side of the block down to the court
        s.box(b, -21.4, 19.6 - 0.34 * (k + 1), -17.2, 19.6 - 0.34 * k, floor - 0.1, 1.2 - (1.2 - floor) * (k + 1) / n, color=(70, 70, 72), mat=STONE)
    # Stair down to the garage, in a wedge of black stone.
    p = [(-26.0, 13.0), (-21.8, 13.0), (-21.8, 18.6), (-26.0, 18.6)]
    b.prism(s.polygon(*p).difference(s.polygon((-25.2, 13.7), (-22.6, 13.7), (-22.6, 17.9), (-25.2, 17.9))), s.y(floor), s.y(1.6), **dark)
    b.prism(s.polygon((-25.2, 13.7), (-22.6, 13.7), (-22.6, 17.9), (-25.2, 17.9)), s.y(floor), s.y(floor + 0.02), color=(20, 20, 20))
    green = dict(color=(74, 84, 52), mat=PLANTING)
    for u, v in ((-23.6, 10.0), (-20.4, 9.4)):
        b.prism(s.polygon((u - 1.4, v - 1.4), (u + 1.4, v - 1.4), (u + 1.4, v + 1.4), (u - 1.4, v + 1.4)), s.y(floor), s.y(floor + 0.35), **dark)
        b.prism(s.polygon((u - 1.2, v - 1.2), (u + 1.2, v - 1.2), (u + 1.2, v + 1.2), (u - 1.2, v + 1.2)), s.y(floor + 0.3), s.y(floor + 0.7), **green)
    for u, v in ((-18.4, 13.0), (-18.9, 4.6), (-18.4, -2.4), (-23.4, -7.2), (-18.6, -11.4), (-22.8, -14.6)):
        c = s.at(u, v, floor)
        b.lathe([(0.75, 0), (0.95, 0.75), (0.8, 0.75), (0.8, 0.62), (0, 0.62)], center=c, sides=14, color=(176, 170, 160), mat=CONCRETE)
        b.lathe([(0.85, 0.65), (0.8, 1.05), (0.35, 1.3), (0, 1.32)], center=c, sides=9, **green)
    b.prism(s.polygon((-26.3, -4.0), (-24.9, -4.0), (-24.9, 11.6), (-26.3, 11.6)), s.y(floor), s.y(0.25), **green)
    for v in (-19.0, -15.6):
        s.box(b, -21.6, v - 0.25, -19.4, v + 0.25, floor + 0.38, floor + 0.5, skip=(), color=(120, 92, 66), mat=PAINT)
        for u in (-21.2, -19.8):
            s.box(b, u - 0.1, v - 0.2, u + 0.1, v + 0.2, floor, floor + 0.38, **dark)
    for v, look in ((7.2, {}), (-1.0, dict(stripes=((196, 30, 46),), canton=(196, 30, 46)))):
        p = s.f(-22.4, v)
        b.tube([(p[0], s.y(floor), -p[1]), (p[0], s.y(17.4), -p[1])], [0.13, 0.06], sides=8, color=(186, 188, 188), mat=METAL)
        b.lathe([(0.3, 0), (0.3, 0.5), (0.14, 0.6)], center=(p[0], s.y(floor), -p[1]), sides=10, **dark)
        b.lathe([(0.0, 0), (0.14, 0.14), (0, 0.28)], center=(p[0], s.y(17.4), -p[1]), sides=8, color=(200, 170, 90), mat=METAL)
        flag(fine, p, s.y(17.1), w=3.0, h=1.9, heading=0.5, **look)
        if look:  # three white stars in a blue ring
            at = (p[0] + np.cos(0.5) * 1.5, s.y(16.1), -(p[1] + np.sin(0.5) * 1.5) + 0.12)
            fine.lathe([(0.0, -0.02), (0.5, 0.0), (0.0, 0.02)], center=at, sides=12, color=(28, 48, 110))


def build(b, fine, origin):
    s = Site("ibank", origin)
    s.start(b, fine)
    g = windows(b)
    shaft(b, fine, s, g)
    roof(b, fine, s)
    base(b, fine, s, g)
    plaza(b, fine, s)
    ring = [(U0, V0), (U1, V0), (U1, V1), (U0, V1)]
    detail = "1973, Roy P. Harrover and Associates, 30 floors. Built for the National Bank of Commerce; the red disc is the sign of Independent Bank."
    return [s.place("One Commerce Square", detail, ring, 123.0)], [s.world.ring(*ring)]
