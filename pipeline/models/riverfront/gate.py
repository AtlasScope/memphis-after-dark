"""Front Street entrance of Mud Island River Park (Roy P. Harrover & Associates, 1982), the parking garage beside it and
the walkway over Front Street.

Plan and heights from the 2017 lidar: four concrete slabs, the bridge roof that ends in a cross bar between them, terraces
cut off at the corners. Storeys, openings and the sign from photographs taken at Front and Adams.
"""
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

from . import emblem
from .kit import *
from .skin import lay

E = Frame(646.1, 467.3, 26.3)  # u along the footbridge towards the city, v to the north-north-west
CONC, PALE, DARK = (182, 158, 124), (204, 184, 152), (96, 84, 70)
BRICK_RED = (118, 78, 66)
conc = dict(color=CONC, mat=CONCRETE)
Y = lambda z: z - NAVD

BODY = [(-19.3, -10), (4.6, -10), (10.7, -3.6), (10.7, 3.6), (4.6, 10), (-19.3, 10), (-24.2, 4.8), (-24.2, -4.8)]
SLABS = [(-19.2, -13.3, -10.4, -10.7), (-4.3, -13.3, 4.4, -10.7), (-19.2, 10.7, -10.4, 13.3), (-4.3, 10.7, 4.4, 13.3)]
DECKS = (84.15, 90.0)  # floors of the gallery and of the terrace


def ring(points):
    return ccw(E.ring(*points))


def inside(b, points, y0, y1, **kw):
    """The inner side of a parapet or an open floor."""
    r = ring(points)
    for p, q in zip(r, np.roll(r, -1, 0)):
        b.wall((q[0], -q[1]), (p[0], -p[1]), y0, y1, **kw)


def body(b, fine):
    glass = b.glazing(2.4, 3.2, 2.3, 2.5, lift=0.35, recess=0.3, bar=0.06, mull=(1, 0), frame=(60, 52, 46), glass=(34, 40, 44), mirror=0.35, blinds=0.1, level=0.010, use=CIVIC)
    r = ring(BODY)
    low = grow(r, -0.4)
    # Ground floor: solid concrete with a few wide windows, one storey more towards the river.
    for i, (p, q) in enumerate(zip(low, np.roll(low, -1, 0))):
        n = np.linalg.norm(q - p)
        b.wall((p[0], -p[1]), (q[0], -q[1]), Y(72.0), Y(79.5), color=CONC, mat=CONCRETE)
        b.wall((p[0], -p[1]), (q[0], -q[1]), Y(79.5), Y(82.6), part=glass if n < 12 else 0, margin=0.9, color=CONC, mat=CONCRETE)
    for z in DECKS:
        walls(b, r, Y(z) - 1.85, Y(z) + 1.0, **conc)
        b.prism(Polygon(r), Y(z) - 1.86, Y(z) - 1.85, top=False, bottom=True, color=DARK, mat=CONCRETE, ao=0.45)
        floor(b, Polygon(r), Y(z), color=BRICK_RED, mat=BRICK, ao=1.0 if z > 88 else 0.5)
        inside(b, np.array(BODY) * (0.985, 0.97), Y(z), Y(z) + 1.0, color=CONC, mat=CONCRETE, ao=0.85)
        sweep(b, r, [(0.0, 0.0), (0.04, 0.0), (0.04, 0.1), (-0.36, 0.1), (-0.36, 0.0)], Y(z) + 1.0, color=PALE, mat=CONCRETE)
    # Dark core behind the open gallery, columns at its edge
    core = [(-17, -6.4), (3.4, -6.4), (3.4, 6.4), (-17, 6.4)]
    walls(b, E.ring(*core), Y(DECKS[0]), Y(DECKS[1]) - 1.8, color=(120, 104, 84), mat=CONCRETE, ao=0.5)
    for u, v in ((-9.6, -9.3), (-5.2, -9.3), (7.6, -5.8), (9.6, 0), (7.6, 5.8), (-9.6, 9.3), (-5.2, 9.3), (-21.6, -6.4), (-21.6, 6.4)):
        for y0, y1 in ((Y(DECKS[0]), Y(DECKS[1]) - 1.8), (Y(77), Y(DECKS[0]) - 1.8)):
            b.box(E.at(u, v, (y0 + y1) / 2), (0.9, y1 - y0, 0.9), yaw=E.heading, **conc)
    for u0, v0, u1, v1 in SLABS:
        s = ring(rect(u0, v0, u1, v1))
        walls(b, s, Y(72.0), Y(94.2), **conc)
        flat_roof(b, s, Y(93.7), parapet=0.5, thick=0.3, color=(140, 96, 78), wall=CONC, wall_mat=CONCRETE, coping=PALE)


def roof(b, fine):
    """The bridge's roof runs in over the terrace and ends in a cross bar, on steel posts with lamps under it."""
    shape = shapely.union_all([box(-24.6, -3.9, 0, 4.1), box(-4.3, -10.7, 4.4, 10.7)])
    pts = Polygon(E.ring(*np.asarray(shape.exterior.coords)[:-1]))
    b.prism(pts, Y(93.35), Y(93.95), bottom=False, color=(74, 66, 58), mat=PAINT)
    floor(b, pts, Y(93.96), color=(140, 142, 144), mat=CORRUGATED)
    b.prism(pts, Y(93.3), Y(93.36), top=False, bottom=True, color=(96, 78, 62), mat=WOOD, ao=0.6)
    for u in (-22, -17.5, -13, -8.5, -4):
        for v in (-3.6, 3.8):
            b.box(E.at(u, v, Y(91.7)), (0.26, 3.4, 0.26), yaw=E.heading, color=(48, 42, 38), mat=PAINT)
    for u in (-3.9, 4.0):
        for v in (-8.4, -5.6, 5.6, 8.4):
            b.box(E.at(u, v, Y(91.7)), (0.26, 3.4, 0.26), yaw=E.heading, color=(48, 42, 38), mat=PAINT)
    for u in np.arange(-22, 4, 3.0):
        for v in (-2.0, 2.0) if u < -5 else (-8, -4, 0, 4, 8):
            fine.lathe([(0, -0.17), (0.12, -0.12), (0.17, 0), (0.12, 0.12), (0, 0.17)], E.at(u, v, Y(93.1)), sides=8, color=(250, 232, 204), mat=LAMP, light=1.0, prog=WITH_LAMPS)
    railing(fine, [(*E.ring((u, v))[0], Y(90)) for u, v in ((-4.3, -10), (-10.4, -10))], h=1.5, post=1.2, kind="rails", color=(60, 54, 50))


def bench(b):
    """A concrete seat winds over the brick terrace towards the city like the river it looks out on."""
    path = [(5.4, 8.4), (7.0, 7.4), (5.6, 6.2), (7.6, 5.4), (9.4, 4.4), (8.0, 3.2), (6.0, 3.6), (5.6, 1.8), (7.8, 1.2), (9.8, 0.4), (9.0, -1.2), (6.8, -0.8), (5.6, -2.2), (7.4, -3.2), (9.2, -4.2), (7.4, -5.4), (5.6, -5.0), (5.8, -7.0), (7.0, -7.8), (5.6, -9.0)]
    line = np.array(E.ring(*path))
    shape = ribbon(line, 0.62, smooth=2)
    shape = shape.simplify(0.05).intersection(Polygon(E.ring(*(np.array(BODY) * (0.94, 0.9)))))
    for g in getattr(shape, "geoms", [shape]):
        b.prism(g, Y(90.0), Y(90.45), color=(214, 200, 164), mat=CONCRETE)


def front(b, fine):
    """What people see from Front Street: the emblem on its slab, the dark red band over the doors, flags on the roof."""
    right, upward = np.subtract(E.at(1, 0, 0), E.at(0, 0, 0)), (0, 1, 0)
    at = E.at(0.45, -13.3, Y(84.35))
    size = 5.75
    grown = lambda g: shapely.affinity.scale(g, size, size, origin=(0, 0))
    red = dict(color=(156, 36, 28), mat=PAINT)
    sheet(b, grown(shapely.union_all([emblem.hull(), emblem.boat(), emblem.words()])), at, right, upward, 0.09, **red)
    sheet(fine, grown(emblem.whole()), at, right, upward, 0.1, back=0.0, **red)
    sheet(b, grown(emblem.park()), at, right, upward, 0.09, **red)
    # Entrance between the slabs
    door = b.glazing(1.5, 2.4, 1.42, 2.3, lift=0.03, recess=0.08, bar=0.06, mull=(0, 1), frame=(46, 38, 34), glass=(38, 42, 44), mirror=0.3, blinds=0.0, level=0.02, use=SHOP, shop=True)
    p, q = E.at(-10.4, -9.72, 0), E.at(-4.3, -9.72, 0)
    b.wall((p[0], p[2]), (q[0], q[2]), Y(78.95), Y(81.35), part=door, color=(70, 58, 50), mat=PAINT)
    band = E.at(-7.35, -10.02, Y(81.75))
    b.box(np.add(band, (0, 0.0, 0)), (6.1, 0.85, 0.3), yaw=E.heading, color=(92, 40, 42), mat=PAINT)
    b.text("Mud Island River Park", E.at(-7.35, -10.18, Y(81.6)), right, upward, 0.36, "alegreya", 800, depth=0.02, color=(236, 226, 210), mat=PAINT, spacing=0.02)
    for u in (-9.6, -8.1, -6.6, -5.1):
        b.lathe([(0, -0.24), (0.17, -0.17), (0.24, 0), (0.17, 0.17), (0, 0.24)], E.at(u, -10.55, Y(82.95)), sides=12, color=(250, 240, 220), mat=LAMP, light=1.2, prog=WITH_LAMPS)
        fine.beam(E.at(u, -10.0, Y(83.2)), E.at(u, -10.55, Y(83.2)), 0.05, 0.05, color=(50, 46, 42), mat=PAINT)
    flat = [(-12.6, -17.4), (-2.6, -17.4), (-2.6, -13.2), (-4.3, -13.2), (-4.3, -9.6), (-10.4, -9.6), (-10.4, -13.2), (-12.6, -13.2)]
    slab(b, E.ring(*flat), Y(77.4), Y(79.02), color=(150, 122, 104), mat=BRICK)
    for u, v, h in ((-15, -11.8, 5.2), (0.2, -11.8, 5.2), (-15, 11.8, 5.2), (0.2, 11.8, 5.2), (4.0, -11.8, 5.2)):
        e, n = E.ring((u, v))[0]
        b.tube([up((e, n), Y(94)), up((e, n), Y(94.2) + h)], [0.07, 0.045], sides=6, color=(56, 54, 54), mat=PAINT)
        fine.lathe([(0, -0.1), (0.1, 0), (0, 0.1)], up((e, n), Y(94.3) + h), sides=8, color=(206, 176, 96), mat=METAL)
        flag(b, (e, n), Y(94.1) + h, 1.8, 1.1, heading=0.35)


def walkway(b, fine, soil):
    """The bridge from the gallery over Front Street to the plaza of the civic centre: brick floor, solid parapets."""
    line = np.array([(655.6, 472.4), (669.4, 480.2), (690.0, 491.6), (703.6, 499.4)])
    z = np.array([85.0, 84.45, 83.75, 82.62])
    w = 2.75
    for k in range(3):
        a, c = line[k], line[k + 1]
        t = (c - a) / np.linalg.norm(c - a)
        s = np.array([-t[1], t[0]])
        ya, yc = Y(z[k]), Y(z[k + 1])
        long = np.linalg.norm(c - a)
        quad(b, [up(a - s * w, ya), up(c - s * w, yc), up(c + s * w, yc), up(a + s * w, ya)], uv=[(0, 0), (long, 0), (long, 5.5), (0, 5.5)], color=(158, 126, 110), mat=BRICK)
        full = s * (w + 0.18)
        quad(b, [up(a + full, ya - 1.25), up(c + full, yc - 1.25), up(c - full, yc - 1.25), up(a - full, ya - 1.25)], uv=[(0, 0), (long, 0), (long, 5.5), (0, 5.5)], color=(140, 122, 98), mat=CONCRETE, ao=0.5)
        for j in (-1, 1):
            o, i = s * j * (w + 0.18), s * j * (w - 0.12)
            p, q, yp, yq = (a, c, ya, yc) if j < 0 else (c, a, yc, ya)
            quad(b, [up(p + o, yp - 1.25), up(q + o, yq - 1.25), up(q + o, yq + 1.05), up(p + o, yp + 1.05)], uv=[(0, 0), (long, 0), (long, 2.3), (0, 2.3)], **conc)
            quad(b, [up(q + i, yq), up(p + i, yp), up(p + i, yp + 1.05), up(q + i, yq + 1.05)], uv=[(0, 0), (long, 0), (long, 1), (0, 1)], ao=0.8, **conc)
            quad(b, [up(p + o, yp + 1.05), up(q + o, yq + 1.05), up(q + i, yq + 1.05), up(p + i, yp + 1.05)], color=PALE, mat=CONCRETE)
    face = lambda x0, x1, lo, hi: b.wall((c[0] + s[0] * x0, -c[1] - s[1] * x0), (c[0] + s[0] * x1, -c[1] - s[1] * x1), yc + lo, yc + hi, **conc)
    full = w + 0.18
    face(-full, full, -1.25, 0.0)  # the end on the plaza
    face(-full, 0.12 - w, 0.0, 1.05)
    face(w - 0.12, full, 0.0, 1.05)
    # Pier in the middle of the street's far side and the abutment on the plaza
    for e, n, y in ((686.8, 489.8, 82.6),):
        g = float(soil(e, n))
        b.box((e, (g - 1 + Y(y)) / 2, -n), (1.2, Y(y) - g + 1, 5.0), yaw=-0.5, **conc)
    for k in range(6):
        t = (k + 0.5) / 6
        p = line[0] + (line[2] - line[0]) * t
        y = Y(z[0] + (z[2] - z[0]) * t)
        fine.box(up(p, y - 1.31), (0.5, 0.1, 0.5), color=(255, 226, 180), mat=LAMP, light=0.9, prog=WITH_LAMPS)


# The garage: outline, spine and heights of its two lanes at the south end, both sides of the step, the north end.
YARD = [(629.6, 478.2), (621.4, 494.4), (620.9, 500.6), (668.6, 639.4), (703.4, 627.4), (691.6, 590.4), (676.6, 551.4), (664.6, 508), (659.0, 489.6), (645.0, 483.4)]
SPINE = [(642.6, 505.0), (656.0, 546.8), (659.8, 558.6), (671.6, 596.0)]
SPOTS = [(648.0, 526.0), (653.4, 540.0), (657.2, 552.8), (661.6, 565.4), (666.0, 579.2), (671.0, 594.0), (679.4, 621.0)]


def garage(b, fine, soil):
    """Two lanes that climb past each other on either side of a spine, open to the railway side below."""
    a, c = np.array(SPINE[0]), np.array(SPINE[-1])
    t = (c - a) / np.linalg.norm(c - a)
    run = lambda e, n: ((np.asarray(e) - a[0]) * t[0] + (np.asarray(n) - a[1]) * t[1])
    long = float(np.linalg.norm(c - a))
    step = float(run(658.0, 552.6))
    west = lambda e, n: Y(np.interp(run(e, n), [0, step - 4.2, step - 4.1, long], [80.2, 78.7, 81.55, 80.05]))
    east = lambda e, n: Y(np.interp(run(e, n), [0, step + 4.4, step + 4.5, long], [80.2, 81.6, 78.35, 80.1]))
    yard = Polygon(YARD)
    far = np.array([-t[1], t[0]]) * 80
    side = Polygon([a - t * 60, c + t * 60, c + t * 60 + far, a - t * 60 + far])
    paint = dict(color=(170, 154, 130), mat=CONCRETE)
    for half, h, cut in ((yard.intersection(side), west, step - 4.15), (yard.difference(side), east, step + 4.45)):
        o = a + t * cut
        n = np.array([-t[1], t[0]]) * 90
        for back in (0, 1):  # each side of the step on its own, so that the step stays sharp
            q = Polygon([o - n, o + n, o + n + t * (200 if back else -200), o - n + t * (200 if back else -200)])
            piece = half.intersection(q)
            inward = 0.3 if back else -0.3
            at = lambda e, m, h=h, i=inward: np.maximum(h(np.asarray(e) + t[0] * i, np.asarray(m) + t[1] * i), soil(e, m) + 0.07)
            lay(b, piece, at, cell=4.0, **paint)
    ribs = b.glazing(8.4, 6.0, 7.6, 2.1, lift=2.6, recess=0.4, frame=CONC, glass=(20, 20, 20), mirror=0.02, blinds=0, level=0.006, use=PARKING, deck=True)
    r = ccw(YARD)
    top = lambda p: float(max(west(*p), Y(79.4)) if side.contains(shapely.Point(p)) else max(east(*p), Y(79.4)))
    for p, q in zip(r, np.roll(r, -1, 0)):
        n = max(1, int(np.linalg.norm(q - p) / 24))
        at = list(np.linspace(0, 1, n + 1))
        r0, r1 = float(run(*p)), float(run(*q))
        cut = step - 4.15 if side.contains(shapely.Point((p + q) / 2)) else step + 4.45
        if (r0 - cut) * (r1 - cut) < 0:  # the parapet steps where the lanes do
            at += [(cut - r0) / (r1 - r0) + e / abs(r1 - r0) for e in (-0.06, 0.06)]
        at.sort()
        for k0, k1 in zip(at, at[1:]):
            g, h = p + (q - p) * k0, p + (q - p) * k1
            westward = side.contains(shapely.Point((g + h) / 2)) and np.linalg.norm(q - p) > 60
            o = np.array([(q - p)[1], -(q - p)[0]]) / np.linalg.norm(q - p)
            yg, yh = top(g), top(h)
            base = min(float(soil(*g)), float(soil(*h))) - 1.0
            floor_ = min(yg, yh) - 0.7
            if westward and np.linalg.norm(h - g) > 2:
                b.wall((g[0], -g[1]), (h[0], -h[1]), floor_ - 6.0, floor_, part=ribs, color=CONC, mat=CONCRETE)
                base = floor_
            quad(b, [up(g, base), up(h, base), up(h, yh + 1.0), up(g, yg + 1.0)], uv=[(0, 0), (24, 0), (24, 3), (0, 3)], **conc)
            quad(b, [up(h - o * 0.25, yh - 2.6), up(g - o * 0.25, yg - 2.6), up(g - o * 0.25, yg + 1.0), up(h - o * 0.25, yh + 1.0)], ao=0.8, **conc)
            quad(b, [up(g, yg + 1.0), up(h, yh + 1.0), up(h - o * 0.25, yh + 1.0), up(g - o * 0.25, yg + 1.0)], color=PALE, mat=CONCRETE)
    # spine and the two steps
    for p, q in zip(SPINE, SPINE[1:]):
        hi = max(float(west(*np.add(p, q) / 2)), float(east(*np.add(p, q) / 2)))
        b.box(up(np.add(p, q) / 2, hi - 0.4), (float(np.linalg.norm(np.subtract(q, p))), 2.4, 0.3), yaw=float(np.arctan2(-(q[1] - p[1]), q[0] - p[0])), **conc)
    for cut, p in ((step - 4.15, (639.4, 554.1)), (step + 4.45, (676.5, 551.4))):
        m = a + t * cut
        d = np.subtract(p, m)
        b.box(up(np.add(p, m) / 2, Y(80.4)), (float(np.linalg.norm(d)), 3.7, 0.3), yaw=float(np.arctan2(-d[1], d[0])), **conc)
    for (e, n), size, z in (((667.0, 635.0), (4.6, 3.4, 5.4), 83.4), ((622.9, 500.2), (3.2, 3.2, 4.4), 83.3), ((632.0, 489.6), (5.2, 3.1, 5.2), 83.25), ((678.6, 548.6), (3.2, 5.2, 8.0), 84.6)):
        b.box((e, Y(z) - size[1] / 2, -n), size, yaw=0.33, **conc)
        fine.box((e, Y(z) + 0.05, -n), (size[0] + 0.3, 0.12, size[2] + 0.3), yaw=0.33, color=PALE, mat=CONCRETE)
    for e, n in SPOTS:
        y = max(float(west(e, n)), float(east(e, n))) + 0.8
        fine.tube([(e, y - 1, -n), (e, y + 7.0, -n)], [0.11, 0.07], sides=6, color=(70, 62, 56), mat=PAINT)
        for s in (-1, 1):
            q = np.array((e, n)) + np.array([-t[1], t[0]]) * s * 0.7
            fine.box(up(q, y + 7.0), (0.9, 0.16, 0.4), yaw=float(np.arctan2(-t[0], -t[1])), color=(60, 54, 50), mat=PAINT)
            fine.box(up(q, y + 6.9), (0.6, 0.05, 0.3), yaw=float(np.arctan2(-t[0], -t[1])), color=(255, 236, 206), mat=LAMP, light=6.0, prog=WITH_LAMPS)
    # Bay lines
    lines = []
    s = np.array([-t[1], t[0]])
    for d0, d1, u0, u1 in ((1.0, 5.4, 4, long + 14), (-5.4, -1.0, 4, long + 14), (15.4, 19.6, -2, long + 34), (-19.0, -15.0, 6, long + 8)):
        for u in np.arange(u0, u1, 2.75):
            p, q = a + t * u + s * d0, a + t * u + s * d1
            if yard.buffer(-0.6).contains(LineString([p, q])) and abs(u - step) > 7:
                h = west if d0 > 0 else east
                lines.append((p, q, h))
    for p, q, h in lines:
        o = t * 0.06
        quad(fine, [up(p - o, float(h(*p)) + 0.03), up(p + o, float(h(*p)) + 0.03), up(q + o, float(h(*q)) + 0.03), up(q - o, float(h(*q)) + 0.03)][:: 1 if np.dot(q - p, s) > 0 else -1], color=(218, 216, 206), mat=PAINT)


def build(soil):
    b, fine = MeshBuilder("gate"), MeshBuilder("gate-fine")
    b.ground = fine.ground = Y(78.6)
    body(b, fine)
    roof(b, fine)
    bench(fine)
    front(b, fine)
    walkway(b, fine, soil)
    garage(b, fine, soil)
    return b, fine
