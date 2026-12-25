"""Mud Island Amphitheatre, 1982: five thousand seats in a grassed mound that open to the harbour and the skyline.

The bowl itself is part of the ground. Here are the benches, the control house on the rim, the decks and walls round it,
the stage with its roof and the two lighting towers. Plan points are (east, north) read off the June 2025 imagery, heights
come from the 2017 lidar.
"""
import numpy as np
from shapely.geometry import Polygon

from .kit import *

CONC, DARK, PALE = (186, 165, 136), (118, 102, 84), (206, 188, 160)
STEEL = (74, 58, 46)
conc = dict(color=CONC, mat=CONCRETE)
steel = dict(color=STEEL, mat=PAINT)
Y = lambda z: z - NAVD

# Blocks of benches: the four corners (first and last seat of the top row, then of the bottom row), rows, what stands there.
BLOCKS = [
    ([(118.4, 353.4), (129.2, 358.8), (125.6, 343.4), (136.0, 347.4)], 10, "bench"),
    ([(104.1, 335.8), (117.3, 353.1), (119.3, 327.9), (126.4, 340.4)], 17, "bench"),
    ([(121.7, 327.0), (129.2, 337.6), (134.4, 319.8), (139.8, 325.4)], 14, "bench"),
    ([(131.2, 337.2), (138.5, 339.4), (139.6, 326.2), (142.6, 330.2)], 10, "bench"),
    ([(97.6, 315.4), (105.0, 332.6), (113.6, 313.8), (118.2, 327.0)], 16, "chair"),
    ([(116.4, 313.2), (120.8, 325.4), (131.8, 311.2), (133.8, 319.0)], 15, "chair"),
    ([(98.4, 293.4), (96.4, 313.6), (114.2, 296.4), (113.8, 311.7)], 18, "stripe"),
    ([(116.8, 298.6), (116.4, 311.6), (132.2, 302.8), (131.4, 310.0)], 15, "stripe"),
    ([(118.0, 291.6), (117.2, 297.0), (133.0, 297.4), (132.5, 301.0)], 14, "bench"),
    ([(103.4, 282.6), (99.8, 292.2), (116.2, 287.6), (111.0, 295.4)], 14, "chair"),
]
STRIPES = [(222, 212, 192), (222, 158, 84), (206, 196, 172), (116, 156, 150), (226, 184, 110)]
RIM = [(119.6, 379), (113.4, 365.6), (109.8, 356.2), (96.2, 349.2), (92.6, 340.4)]
RIM_SOUTH = [(88.4, 312.6), (83.2, 309), (87.6, 299.6), (91.6, 291.4), (98.2, 278.6), (116.4, 287.2)]
RIM_EAST = [(125.2, 389), (121.4, 375), (130, 360), (135.8, 347.6)]
QUAY = [(154.5, 389), (154.6, 341), (160.6, 330), (168.8, 313.2), (162.6, 294.2), (135.2, 280.4), (124, 266), (108.6, 241)]
HOUSE = [(91.9, 317.5), (99.6, 319.0), (102.6, 328.4), (100.6, 335.2), (97.4, 336.2)]
ROOF = [(136.0, 291.8), (151.5, 299.8), (155.6, 315.8), (148.6, 331.6), (146.6, 326.0), (142.2, 320.4), (139.6, 313.6), (137.6, 305.6), (137.0, 299.6)]


def parapet(b, line, soil, h=1.05, w=0.3, foot=1.6, **kw):
    """A low solid wall along a line that follows the ground, mitred at its corners."""
    line, rows = np.asarray(line, float), []
    d = np.diff(line, axis=0)
    long = np.linalg.norm(d, axis=1)
    side = np.stack([d[:, 1], -d[:, 0]], 1) / long[:, None] * w / 2
    mid = side[:-1] + side[1:]
    corner = np.concatenate([side[:1], mid * (w / 2) ** 2 / np.sum(mid * side[1:], 1, keepdims=True), side[-1:]])
    for i, n in enumerate(np.maximum(long // 8, 1).astype(int)):
        rows += [(line[i] + d[i] * k / n, side[i] if k else corner[i]) for k in range(n)]
    rows = [(p, o, float(soil(*p))) for p, o in [*rows, (line[-1], corner[-1])]]
    kw = dict(uv=[(0, 0), (6, 0), (6, 2), (0, 2)]) | conc | kw
    for (a, o, ya), (c, q, yc) in zip(rows, rows[1:]):
        quad(b, [up(a + o, ya - foot), up(c + q, yc - foot), up(c + q, yc + h), up(a + o, ya + h)], **kw)
        quad(b, [up(c - q, yc - foot), up(a - o, ya - foot), up(a - o, ya + h), up(c - q, yc + h)], **kw)
        quad(b, [up(a + o, ya + h), up(c + q, yc + h), up(c - q, yc + h), up(a - o, ya + h)], color=PALE, mat=CONCRETE)
    for (p, o, y), s in ((rows[0], 1), (rows[-1], -1)):
        quad(b, [up(p - o * s, y - foot), up(p + o * s, y - foot), up(p + o * s, y + h), up(p - o * s, y + h)], **kw)


def bench(fine, g, h, yg, yh, out, color, width=0.34):
    """One length of seat on its step: the top and both edges."""
    o = out * width / 2
    top = [up(g + o, yg + 0.45), up(h + o, yh + 0.45), up(h - o, yh + 0.45), up(g - o, yg + 0.45)]
    quad(fine, top, color=color, mat=PAINT)
    quad(fine, [up(g + o, yg + 0.33), up(h + o, yh + 0.33), up(h + o, yh + 0.45), up(g + o, yg + 0.45)], color=color, mat=PAINT)
    quad(fine, [up(h - o, yh + 0.33), up(g - o, yg + 0.33), up(g - o, yg + 0.45), up(h - o, yh + 0.45)], color=color, mat=PAINT, ao=0.8)
    for p, y, s in ((g, yg, 1), (h, yh, -1)):
        quad(fine, [up(p - o * s, y + 0.33), up(p + o * s, y + 0.33), up(p + o * s, y + 0.45), up(p - o * s, y + 0.45)], color=color, mat=PAINT, ao=0.9)


def curb(fine, g, h, yg, yh, out, ends, top):
    """The concrete sill under a bench, set back from its front edge. ends: does it stop at g, does it stop at h; top: does
    it show between single seats."""
    near, far, kw = out * 0.09, out * -0.15, dict(color=(142, 122, 98), mat=CONCRETE)
    quad(fine, [up(g + near, yg - 0.25), up(h + near, yh - 0.25), up(h + near, yh + 0.34), up(g + near, yg + 0.34)], ao=0.7, **kw)
    quad(fine, [up(h + far, yh - 0.25), up(g + far, yg - 0.25), up(g + far, yg + 0.34), up(h + far, yh + 0.34)], ao=0.6, **kw)
    if top:
        quad(fine, [up(g + near, yg + 0.34), up(h + near, yh + 0.34), up(h + far, yh + 0.34), up(g + far, yg + 0.34)], **kw)
    for p, y, a, c, stop in ((g, yg, far, near, ends[0]), (h, yh, near, far, ends[1])):
        if stop:
            quad(fine, [up(p + a, y - 0.25), up(p + c, y - 0.25), up(p + c, y + 0.34), up(p + a, y + 0.34)], ao=0.75, **kw)


def seats(fine, soil):
    """Rows of plastic benches on concrete steps, laid over the slope of the bowl."""
    stage_ = np.array((145.0, 314.0))
    for corners, rows, kind in BLOCKS:
        a, c, d, e = [np.array(p) for p in corners]
        for k in range(rows):
            s = k / max(1, rows - 1)
            p, q = a + (d - a) * s, c + (e - c) * s
            t = (q - p) / np.linalg.norm(q - p)
            if np.dot(np.array([t[1], -t[0]]), stage_ - (p + q) / 2) < 0:
                p, q, t = q, p, -t
            out = np.array([t[1], -t[0]])
            long = np.linalg.norm(q - p)
            n = max(1, int(round(long / 6)))
            color = STRIPES[(k * 3 + k // 4) % len(STRIPES)] if kind == "stripe" else (222, 206, 178) if (k % 5) else (214, 188, 172)
            for i in range(n):
                g, h = p + (q - p) * i / n, p + (q - p) * (i + 1) / n
                yg, yh = float(soil(*g)), float(soil(*h))
                m = max(1, int(long / n / 1.15)) if kind == "chair" else 1
                for j in range(m):  # single seats show as a broken line
                    u, w = (j + 0.12) / m if m > 1 else 0, (j + 0.88) / m if m > 1 else 1
                    bench(fine, g + (h - g) * u, g + (h - g) * w, yg + (yh - yg) * u, yg + (yh - yg) * w, out, color, 0.42 if m > 1 else 0.34)
                curb(fine, g, h, yg, yh, out, (i == 0, i == n - 1), m > 1)


def truss(b, a, c, depth, n, w=0.18, up_=(0, 1, 0)):
    """A flat lattice girder between two points of its top chord."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    d = np.asarray(up_, float) * depth
    b.beam(a, c, w * 1.2, w * 1.2, **steel)
    b.beam(a - d, c - d, w * 1.2, w * 1.2, **steel)
    for k in range(n):
        p, q = a + (c - a) * k / n, a + (c - a) * (k + 1) / n
        b.beam(p, p - d, w, w, up=(1, 0, 0), **steel)
        b.beam(*((p, q - d) if k % 2 else (p - d, q)), w, w, **steel)
    b.beam(c, c - d, w, w, up=(1, 0, 0), **steel)


def light_tower(b, fine, foot, tip, y0, top):
    """Four posts in a square carrying a lattice arm with lamps towards the stage."""
    foot, tip = np.array(foot, float), np.array(tip, float)
    t = (tip - foot) / np.linalg.norm(tip - foot)
    s = np.array([-t[1], t[0]])
    posts = [foot + t * i * 1.5 + s * j * 1.4 for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for p in posts:
        b.beam(up(p, y0 - 1), up(p, top), 0.3, 0.3, up=(1, 0, 0), **steel)
    levels = np.linspace(y0, top, 6)
    for lo, hi in zip(levels, levels[1:]):
        for p, q in zip(posts, posts[1:] + posts[:1]):
            fine.beam(up(p, lo), up(q, hi), 0.14, 0.14, **steel)
            b.beam(up(p, hi), up(q, hi), 0.18, 0.18, **steel)
    for j in (-1.4, 1.4):
        truss(b, up(foot + s * j, top), up(tip + s * j, top), 2.0, 7)
    for k in range(6):
        m = foot + t * (4 + k * 1.2)
        fine.beam(up(m - s * 1.4, top - 2.0), up(m + s * 1.4, top - 2.0), 0.12, 0.12, **steel)
        for j in (-0.8, 0.2, 1.1):
            fine.box(up(m + s * j, top - 2.45), (0.34, 0.5, 0.34), color=(30, 30, 32), mat=PAINT)


def control_house(b, fine):
    lo, hi = Y(80.9), Y(88.85)
    walls(b, HOUSE, lo - 3.0, hi + 0.35, **conc)
    ring = ccw(HOUSE)
    flat_roof(b, ring, hi, parapet=0.35, color=(120, 116, 108), wall=CONC, wall_mat=CONCRETE, coping=PALE)
    f = Frame(94.65, 326.85, 73.61)  # middle of the back wall, u along it to the north
    at = lambda u, y, d=0.0: f.at(u, d, y)
    right, upward = np.subtract(f.at(-1, 0, 0), f.at(0, 0, 0)), (0, 1, 0)
    glass = b.glazing(1.7, 1.4, 1.66, 1.36, recess=0.25, bar=0.05, frame=(80, 74, 66), glass=(60, 78, 92), mirror=0.5, blinds=0.0, level=0.008, use=CIVIC)
    pane = lambda u0, u1, y0, y1, part, **kw: b.wall((at(u0, 0, 0.04)[0], at(u0, 0, 0.04)[2]), (at(u1, 0, 0.04)[0], at(u1, 0, 0.04)[2]), y0, y1, part=part, **kw)
    pane(4.2, -4.2, lo + 4.45, lo + 5.85, glass, color=(66, 58, 50))
    for u, color in ((7.8, (110, 118, 124)), (3.5, (62, 44, 34)), (1.9, (112, 122, 130)), (-0.1, (112, 122, 130)), (-1.6, (112, 122, 130)), (-3.7, (118, 126, 132)), (-7.6, (96, 106, 116))):
        sheet(b, shapely.box(-0.5, 0, 0.5, 2.15), at(u, lo, 0.0), right, upward, 0.03, color=color, mat=PAINT)
        sheet(fine, shapely.box(-0.62, 0, 0.62, 2.28).difference(shapely.box(-0.5, 0, 0.5, 2.15)), at(u, lo, 0.0), right, upward, 0.05, back=0.0, color=PALE, mat=CONCRETE)
    mark = shapely.union_all([Polygon([(-0.75, 0), (0.75, 0), (0.42, 0.75), (-0.42, 0.75)]), Polygon([(-0.36, 0.7), (0.36, 0.7), (0.14, 1.5), (-0.14, 1.5)])])
    sheet(b, mark, at(0.2, lo + 6.1, 0.0), right, upward, 0.05, back=0.0, color=(206, 84, 38), mat=PAINT)
    for u, v in ((6.6, -2.4), (-0.6, -4.6), (-5.4, -4.6)):
        fine.lathe([(0.45, 0), (0.45, 0.5), (0.3, 0.8), (0, 0.85)], f.at(u, v, hi + 0.35), sides=10, color=(176, 150, 120), mat=METAL)


def decks(b, fine, soil):
    """The rim round the control house, half a storey hung out over a lower deck, and the straight stair up the mound."""
    y = Y(80.9)
    upper = [(88.4, 312.8), (92.4, 317.0), (97.8, 336.6), (96.8, 340.6), (92.4, 340.2), (87.6, 334.6), (85.6, 327.6), (85.6, 318.6)]
    r = ccw(upper)
    walls(b, r, y - 1.55, y + 1.05, skip=[int(np.argmin(np.linalg.norm((r + np.roll(r, -1, 0)) / 2 - q, axis=1))) for q in ((95.1, 326.8), (90.4, 314.9), (97.3, 338.6))], **conc)
    floor(b, Polygon(r), y + 0.02, color=(168, 150, 128), mat=CONCRETE)
    b.prism(Polygon(r), y - 1.55, y - 1.5, bottom=True, top=False, color=DARK, mat=CONCRETE, ao=0.4)
    inner = grow(r, -0.3)
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        if p[0] < 90 or q[0] < 90:
            b.wall((q[0], -q[1]), (p[0], -p[1]), y, y + 1.05, color=CONC, mat=CONCRETE, ao=0.8)
    lower = [(82.4, 339.4), (80.4, 331.6), (80.4, 322.0), (84.8, 318.0), (90.4, 318.8), (94.4, 337.4), (90.0, 341.0)]
    z = Y(77.35)
    walls(b, lower, z - 5, z + 1.0, **conc)
    floor(b, Polygon(lower), z, color=(158, 140, 118), mat=CONCRETE, ao=0.75)
    i2 = grow(lower, -0.3)
    for p, q in zip(i2, np.roll(i2, -1, 0)):
        b.wall((q[0], -q[1]), (p[0], -p[1]), z, z + 1.0, color=CONC, mat=CONCRETE, ao=0.6)
    for e, n in ((87.4, 333), (86.4, 326), (87.4, 319.6)):
        b.box((e, (z + y - 1.55) / 2, -n), (0.9, y - 1.55 - z, 0.9), yaw=0.29, color=CONC, mat=CONCRETE, ao=0.7)
    # stair: solid sides, steps between them
    a, c = np.array((72.4, 336.6)), np.array((81.4, 333.8))
    ya, yc = float(soil(*a)) + 0.05, z
    stairs(b, a, c, ya, yc, 2.6, color=(174, 156, 132), mat=CONCRETE)
    t = (c - a) / np.linalg.norm(c - a)
    s = np.array([-t[1], t[0]])
    for j in (-1.5, 1.5):
        p, q = a + s * j - t * 0.6, c + s * j
        o = s * 0.18
        for g, h, yg, yh, k in ((p, q, ya, yc, -1), (q, p, yc, ya, 1)):
            quad(b, [up(g + o * k, yg - 1.6), up(h + o * k, yh - 1.6), up(h + o * k, yh + 1.1), up(g + o * k, yg + 1.1)], uv=[(0, 0), (9, 0), (9, 2.7), (0, 2.7)], **conc)
        quad(b, [up(p - o, ya + 1.1), up(q - o, yc + 1.1), up(q + o, yc + 1.1), up(p + o, ya + 1.1)], color=PALE, mat=CONCRETE)
        quad(b, [up(p + o, ya - 1.6), up(p - o, ya - 1.6), up(p - o, ya + 1.1), up(p + o, ya + 1.1)], **conc)


def stage(b, fine):
    """Stage, back rooms and the roof that slopes away towards the harbour on brown lattice girders."""
    y = Y(70.55)
    plinth = [(135.6, 294), (151, 300.4), (155, 316), (148.6, 330), (143.6, 324.6), (139.4, 317), (137.0, 306)]
    slab(b, plinth, y - 1.2, y + 1.25, color=(124, 106, 88), mat=CONCRETE)
    floor(b, Polygon(plinth), y + 1.26, color=(70, 58, 50), mat=WOOD)
    height = lambda p: Y(80.69) - 0.227 * (p[0] - 145.0) + 0.073 * (p[1] - 312.0)  # plane fitted to the lidar, 6 cm rms
    r = ccw(ROOF)
    top = shapely.Polygon(r)
    for lift, face, color, mat in ((0.0, 1, (126, 130, 134), CORRUGATED), (-0.35, -1, (66, 54, 46), MATTE)):
        import mapbox_earcut as earcut
        flat = np.asarray(shapely.geometry.polygon.orient(top).exterior.coords)[:-1]
        k = earcut.triangulate_float64(flat, np.array([len(flat)], np.uint32)).reshape(-1, 3)
        p, q, s = flat[k[:, 0]], flat[k[:, 1]], flat[k[:, 2]]
        cw = (q[:, 0] - p[:, 0]) * (s[:, 1] - p[:, 1]) - (q[:, 1] - p[:, 1]) * (s[:, 0] - p[:, 0]) < 0
        k = np.where(cw[:, None] == (face > 0), k[:, ::-1], k)
        b.add([up(v, height(v) + lift) for v in flat], np.tile([0.227 * face, face, 0.073 * face], (len(flat), 1)), k, uv=np.stack([flat[:, 1] - 280, flat[:, 0] - 130], 1), color=color, mat=mat, ao=1.0 if face > 0 else 0.5)
    for p, q in zip(r, np.roll(r, -1, 0)):
        quad(b, [up(p, height(p) - 0.35), up(q, height(q) - 0.35), up(q, height(q) + 0.12), up(p, height(p) + 0.12)], color=(146, 118, 92), mat=PAINT)
    # white panels along the front edge
    front = [np.array(p, float) for p in ROOF[4:]] + [np.array(ROOF[0], float)]
    for p, q in zip(front, front[1:]):
        o = np.array([1.0, -0.25]) * 2.5
        pts = [up(p + o * 0.12, height(p + o * 0.12) + 0.14), up(q + o * 0.12, height(q + o * 0.12) + 0.14), up(q + o, height(q + o) + 0.14), up(p + o, height(p + o) + 0.14)]
        quad(b, pts, color=(226, 222, 210), mat=PAINT)
        truss(b, up(p, height(p) - 0.35), up(q, height(q) - 0.35), 2.1, max(2, int(np.linalg.norm(q - p) / 2.4)), 0.2)
    for p, q in (((151.0, 301.4), (154.8, 316)), ((154.8, 316), (148.4, 330)), ((138.6, 305), (152.6, 306.6)), ((141, 314.6), (154.4, 315)), ((143.8, 322), (152, 322.6))):
        truss(b, up(p, height(p) - 0.35), up(q, height(q) - 0.35), 1.5, 6, 0.18)
    for p, w in (((139.6, 298), 1.5), ((151.6, 303.6), 1.3), ((153.2, 315.4), 1.3), ((148.6, 326.6), 1.5), ((146, 310.6), 0.5), ((142, 317.6), 0.5)):
        h = height(p) - 0.4
        b.box(up(p, (y - 1 + h) / 2), (w, h - y + 1, w), yaw=0.29, **(conc if w > 1 else steel))
    back = [(149.4, 304.6), (152.6, 315.6), (149.2, 323.2), (146.6, 322.2), (149.2, 314.8), (146.4, 305.6)]
    walls(b, back, y, y + 5.2, color=(150, 132, 108), mat=CONCRETE)
    slab(b, back, y + 5.2, y + 5.4, color=(126, 112, 94), mat=CONCRETE)
    for n in (307.5, 311.5, 317.5):
        b.box((151.6 if n < 316 else 151.4, y + 2.9, -n), (0.3, 3.0, 2.6), yaw=-0.25, color=(80, 66, 54), mat=PAINT)


def build(soil):
    """soil: scene height of the drawn ground at (east, north)."""
    b, fine = MeshBuilder("amphitheatre"), MeshBuilder("amphitheatre-fine")
    b.ground = fine.ground = Y(71)
    seats(fine, soil)
    control_house(b, fine)
    decks(b, fine, soil)
    for line in (RIM, RIM_SOUTH, RIM_EAST):
        parapet(b, line, soil)
    parapet(b, QUAY, soil, h=1.0, foot=2.6)
    # gate house where the path along the crest meets the rim
    slab(b, [(113.2, 365.6), (124.2, 362.4), (124.8, 365.0), (113.8, 368.4)], Y(83.1), Y(83.6), bottom=True, color=(168, 118, 84), mat=CONCRETE)
    for e, n in ((113.8, 367.0), (118.6, 365.6), (124.0, 363.8)):
        b.box((e, Y(81.8), -n), (0.5, 2.8, 2.4), yaw=0.29, **conc)
    stage(b, fine)
    light_tower(b, fine, (142.4, 346.0), (129.4, 339.6), Y(71.3), Y(85.4))
    light_tower(b, fine, (122.8, 283.6), (114.4, 296.0), Y(72.2), Y(85.5))
    for (e, n), size, turn in (((143.4, 346.4), (6.4, 1.6, 2.4), -0.2), ((124.0, 283.0), (4.2, 1.6, 3.0), 0.5)):
        fine.box((e, float(soil(e, n)) + 0.8, -n), size, yaw=turn, color=(34, 128, 116), mat=MATTE)
    return b, fine
