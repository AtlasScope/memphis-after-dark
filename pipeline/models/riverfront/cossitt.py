"""Cossitt Library: the glass hall behind white fins of 1959, reopened in 2023, and the red block kept from the first library.

Axes: u eastwards to Front Street, v northwards, heights above the sunken terrace at 79.6 m NAVD88. Plan and roofs from the
2017 lidar; fins, letters, doors and columns were placed along the front by perspective from a photograph of May 2022; the
river side of the red block (its windows stand 2, 2, 1, 2, 2) from an aerial photograph of February 2026.
"""
import numpy as np
from shapely.geometry import Polygon

from .kit import *

CENTER, GROUND = (463.6, 2.1, -18.1), 79.6
RED, SANDSTONE = (142, 94, 82), (114, 74, 64)
FIN, PALE = (218, 212, 204), (228, 226, 220)
BLUE = (62, 84, 112)
HALL = [(-2.8, -20.7), (27.3, -20.7), (27.3, 15.0), (5.2, 15.0), (5.2, 9.6), (0.0, 9.6), (0.0, -10.9), (-2.8, -10.9)]
OLD = [(-29.5, -10.9), (0.0, -10.9), (0.0, 16.1), (-29.5, 16.1)]
SOUTH, NORTH = -20.7, 15.0
EDGE, BASE, TOP = 27.3, 3.1, 11.2  # front of the overhang, its underside and its roof edge
at = lambda s: SOUTH + s * (NORTH - SOUTH)
paint = dict(color=PALE, mat=PAINT)


def patterned(b, p, q, y0, y1, **kw):
    """Pale brick laid open, every second one set back: the brick pattern drawn at twice its size."""
    n = float(np.linalg.norm(np.subtract(q, p)))
    k = 0.52
    quad(b, [up(p, y0), up(q, y0), up(q, y1), up(p, y1)], uv=[(0, y0 * k), (n * k, y0 * k), (n * k, y1 * k), (0, y1 * k)], color=(196, 186, 172), mat=BRICK, **kw)


def hall(b, fine):
    black = b.glazing(1.98, 2.36, 1.94, 2.32, mull=(0, 0), bar=0.05, recess=0.06, frame=(150, 146, 140), glass=(9, 10, 11), mirror=0.35, blinds=0.0, level=0.014, cool=0.0, use=CIVIC, shop=True)
    foot = b.glazing(1.98, 3.1, 1.94, 3.0, mull=(0, 1.05), bar=0.05, recess=0.06, frame=(70, 72, 74), glass=(14, 15, 16), mirror=0.3, blinds=0.0, level=0.02, cool=0.0, use=CIVIC, shop=True)
    # Upper floor: dark glass over a low open brick screen, half a metre behind the fins.
    x = EDGE - 0.75
    face(b, (x, SOUTH + 0.3), (x, NORTH - 0.3), BASE + 1.0, TOP - 0.55, part=black, cols=18, rows=3, color=(150, 146, 140), mat=PAINT, ao=0.8)
    patterned(b, (x, SOUTH + 0.3), (x, NORTH - 0.3), BASE + 0.1, BASE + 1.0, ao=0.7)
    n = 40
    for k in range(n + 1):
        v = SOUTH + 0.25 + k * (NORTH - SOUTH - 0.5) / n
        w0, d = 0.085, 0.42
        ring_ = [(EDGE - 0.02, v - 0.03), (EDGE - 0.02, v + 0.03), (EDGE - 0.24, v + w0), (EDGE - d, v + 0.03), (EDGE - d, v - 0.03), (EDGE - 0.24, v - w0)]
        walls(b, ccw(ring_), BASE + 0.22, TOP - 0.5, color=FIN, mat=PAINT)
        if k < n and k % 2 == 0:  # small floodlights at the head and foot of the fins
            m = v + 0.45
            fine.box((EDGE - 0.3, TOP - 0.72, -m), (0.16, 0.3, 0.16), color=(26, 26, 28), mat=PAINT)
            fine.box((EDGE - 0.22, BASE + 0.36, -m), (0.16, 0.28, 0.16), color=(26, 26, 28), mat=PAINT)
            fine.box((EDGE - 0.3, TOP - 0.88, -m), (0.11, 0.03, 0.11), color=(255, 226, 190), mat=LAMP, light=0.25, prog=WITH_POWER)
    b.box((EDGE - 0.35, BASE + 0.11, -(SOUTH + NORTH) / 2), (0.9, 0.24, NORTH - SOUTH + 0.1), **paint)
    ring_ = ccw(HALL)
    outer = grow(ring_, 0.12)
    walls(b, outer, TOP - 0.5, TOP, **paint)
    under(b, Polygon(outer).difference(Polygon(grow(ring_, -0.9))), TOP - 0.5, **(paint | dict(ao=0.6)))
    floor(b, Polygon(outer).difference(Polygon(grow(ring_, -0.4))), TOP, **paint)
    for p, q in zip(grow(ring_, -0.4), np.roll(grow(ring_, -0.4), -1, 0)):
        face(b, q, p, TOP - 0.3, TOP, **paint)
    floor(b, grow(ring_, -0.4), TOP - 0.28, color=(226, 224, 220), mat=MATTE)
    under(b, Polygon(HALL), BASE, color=(206, 202, 194), mat=MATTE, ao=0.45, light=0.0025, prog=WITH_POWER)
    # Side walls hang above the sunken ground floor.
    patterned(b, (EDGE - 0.5, NORTH), (5.2, NORTH), BASE, TOP - 0.5)
    patterned(b, (-2.8, SOUTH), (EDGE - 0.5, SOUTH), BASE, TOP - 0.5)
    patterned(b, (5.2, NORTH), (5.2, 9.6), 0.0, TOP - 0.5)
    patterned(b, (5.2, 9.6), (0.0, 9.6), 0.0, TOP - 0.5)
    patterned(b, (-2.8, -10.9), (-2.8, SOUTH), 0.0, TOP - 0.5)
    for v in (NORTH, SOUTH):
        b.box((EDGE - 0.24, (BASE + TOP) / 2 - 0.2, -v + (0.05 if v > 0 else -0.05)), (0.5, TOP - BASE - 0.5, 0.18), **paint)
    # Ground floor, from the south: stone, glass, stone, the doors, glass.
    w = 23.4
    stone = dict(color=(120, 82, 66), mat=STONE)
    cuts = [(SOUTH + 0.4, -18.5, 0), (-18.5, -14.6, 1), (-14.6, -9.7, 0), (-9.7, -7.0, 1), (-7.0, -3.2, 2), (-3.2, NORTH - 2.2, 1)]
    for a, c, kind in cuts:
        if kind == 1:
            face(b, (w, a), (w, c), -0.1, BASE, part=foot, rows=1, color=(70, 72, 74), mat=PAINT)
        elif kind == 0:
            face(b, (w + 0.05, a), (w + 0.05, c), -1.0, BASE, **stone)
            for v, s in ((a, 1), (c, -1)):
                p, q = (w, v), (w + 0.05, v)
                face(b, *((p, q) if s > 0 else (q, p)), -1.0, BASE, **stone)
        else:
            face(b, (w, a), (w, c), -0.1, BASE, part=b.glazing(1.9, 3.1, 1.86, 3.0, mull=(0.92, 2.2), bar=0.1, recess=0.06, frame=PALE, glass=(14, 15, 16), mirror=0.25, blinds=0.0, level=0.024, cool=0.0, use=CIVIC, shop=True), cols=2, rows=1, **paint)
    face(b, (w, NORTH - 2.2), (-0.0, NORTH - 2.2), -1.0, BASE, color=(150, 146, 138), mat=CONCRETE, ao=0.6)
    face(b, (-2.8, SOUTH + 0.4), (w, SOUTH + 0.4), -1.0, BASE, **stone)
    for s in (0.004, 0.177, 0.348, 0.517, 0.675, 0.832, 0.985):
        b.lathe([(0.33, -1.0), (0.33, BASE)], (26.3, 0, -at(s)), sides=16, color=BLUE, mat=CONCRETE)
    font = dict(font="josefin-sans", weight=700)
    frame = ((EDGE + 0.12, BASE + 0.3, -(at(0.402))), (0, 0, -1))
    sign = word("COSSITT LIBRARY", font["font"], font["weight"], 0.0, 7.6, 0.0, 0.86)
    for s in sign:
        sheet(b, s, frame[0], frame[1], (0, 1, 0), 0.0, color=(238, 238, 236), mat=PAINT, light=0.012, prog=WITH_POWER)
        sheet(fine, s.buffer(-0.035), frame[0], frame[1], (0, 1, 0), 0.02, color=(120, 124, 130), mat=PAINT)
    # Side door in the north wall with its ramp behind a solid dark balustrade.
    dark = dict(color=(58, 68, 68), mat=PAINT)
    b.box((22.6, BASE + 1.55, -NORTH - 0.12), (3.0, 2.9, 0.3), **dark)
    fine.box((22.6, BASE + 1.4, -NORTH - 0.29), (2.1, 2.3, 0.04), color=(46, 62, 76), mat=PAINT)
    b.box((21.4, BASE + 0.05, -NORTH - 0.9), (5.4, 0.14, 1.6), color=(150, 146, 138), mat=CONCRETE)
    b.box((21.4, BASE + 0.62, -NORTH - 1.7), (5.4, 1.35, 0.1), **dark)
    b.box((24.1, BASE + 0.62, -NORTH - 0.9), (0.1, 1.35, 1.6), **dark)
    for v, turn in ((NORTH + 1.75, 1), (NORTH + 1.65, -1)):
        p, q = (18.7, v), (14.9, v)
        quad(b, [up(p, BASE - 0.05), up(q, 2.5), up(q, 2.75), up(p, BASE + 1.3)][::turn], **dark)
    quad(b, [up((14.9, NORTH), 2.5), up((14.9, NORTH + 1.7), 2.5), up((18.7, NORTH + 1.7), BASE + 0.1), up((18.7, NORTH), BASE + 0.1)][::-1], color=(150, 146, 138), mat=CONCRETE)
    # Wall of the lane, two and a half metres above the terrace.
    b.box((16.5, 0.75, -NORTH - 2.35), (21.0, 3.5, 0.3), color=(168, 162, 150), mat=CONCRETE, ao=0.8)
    railing(fine, [(27.0, NORTH + 2.3, 2.5), (6.0, NORTH + 2.3, 2.5)], h=1.0, post=2.2, kind="bars", color=(64, 66, 66))


def roof(b):
    link = rect(0.0, 0.4, 7.2, 9.6)
    for i, (p, q) in enumerate(zip(link, link[1:] + link[:1])):
        patterned(b, p, q, TOP - 0.4, 13.7)
    flat_roof(b, link, 13.6, parapet=0.4, color=(228, 226, 222), wall=PALE, wall_mat=PAINT, coping=PALE, out=0.1)
    b.box((3.0, 11.9, 3.2), (4.8, 2.4, 3.4), color=(168, 172, 174), mat=PAINT)
    for u in (1.6, 4.4):
        b.lathe([(0.75, 13.1), (0.75, 13.5), (0.0, 13.45)], (u, 0, 3.2), sides=12, color=(70, 74, 78), mat=PAINT)
    b.box((12.6, 11.1, -4.0), (2.4, 0.9, 2.0), color=(214, 214, 210), mat=PAINT)


def old(b, fine):
    """Red block of three storeys above the bluff."""
    red = dict(color=RED, mat=BRICK)
    dark = dict(color=SANDSTONE, mat=STONE)
    pane = dict(frame=(214, 208, 196), glass=(26, 28, 30), mirror=0.1, recess=0.35, use=SCHOOL, level=0.012, cool=0.1)
    high = b.glazing(2.24, 5.1, 1.4, 3.0, lift=-0.25, mull=(0, 1.5), bar=0.09, arch=0.6, blinds=0.3, **pane)
    mid = b.glazing(2.24, 4.5, 1.4, 2.9, lift=-0.1, mull=(0, 1.45), bar=0.09, arch=1.0, blinds=0.3, **pane)
    low = b.glazing(2.24, 3.9, 1.4, 2.6, lift=0.1, mull=(0, 0), bar=0.09, blinds=0.95, **pane)
    rows = ((-0.1, 3.8, low), (3.8, 8.2, mid), (8.2, 13.2, high))
    groups = [(1.98, 4.22), (7.8, 10.05), (13.56,), (17.0, 19.24), (22.66, 24.9)]
    b.wall((-29.5, -16.1), (-29.5, 10.9), -1.5, -0.1, **red)
    for y0, y1, part in rows:
        s = 0.0
        for g in groups:
            a, c = g[0] - 1.12, g[-1] + 1.12
            face(b, (-29.5, 16.1 - s), (-29.5, 16.1 - a), y0, y1, **red)
            face(b, (-29.5, 16.1 - a), (-29.5, 16.1 - c), y0, y1, part=part, cols=len(g), rows=1, **red)
            s = c
        face(b, (-29.5, 16.1 - s), (-29.5, -10.9), y0, y1, **red)
        face(b, (-29.5, -10.9), (0.0, -10.9), y0, y1, part=part, cols=12, rows=1, margin=1.0, **red)
        face(b, (0.0, 16.1), (-29.5, 16.1), y0, y1, part=part, cols=12, rows=1, margin=1.0, **red)
    face(b, (-29.5, -10.9), (0.0, -10.9), -1.5, -0.1, **red)
    face(b, (0.0, 16.1), (-29.5, 16.1), -1.5, -0.1, **red)
    face(b, (0.0, -10.9), (0.0, 16.1), -1.0, 13.2, **red)
    ring_ = ccw(OLD)
    walls(b, ring_, 13.2, 14.3, **red)
    band(b, ring_, 3.72, h=0.26, out=0.1, **dark)
    band(b, ring_, 8.05, h=0.34, out=0.14, **dark)
    band(b, ring_, 13.15, h=0.3, out=0.12, **red)
    for i, (p, q) in enumerate(zip(ring_, np.roll(ring_, -1, 0))):  # corbels under the eaves
        n = int(np.linalg.norm(q - p) / 0.62)
        t = (q - p) / np.linalg.norm(q - p)
        o = np.array([t[1], -t[0]])
        for k in range(n):
            c = p + t * (k + 0.5) * np.linalg.norm(q - p) / n + o * 0.1
            fine.box(up(c, 13.72), (0.3, 0.5, 0.3), yaw=float(np.arctan2(-t[1], t[0])), skip=("+y",), **red)
    cornice(b, ring_, 13.95, h=0.55, out=0.45, style="plain", color=(52, 50, 50), mat=PAINT)
    flat_roof(b, ring_, 14.45, parapet=0.18, thick=0.4, color=(176, 178, 180), wall=(60, 58, 58), wall_mat=PAINT, coping=(84, 84, 86), out=0.3)
    b.box((-20.0, 16.6, -2.9), (8.2, 4.4, 4.6), color=(214, 220, 220), mat=CLADDING)
    b.box((-20.0, 18.86, -2.9), (8.5, 0.16, 4.9), color=(196, 200, 200), mat=PAINT)
    # Door in the middle of the river side, up two steps from the lawn.
    v = 16.1 - 13.56
    fine.box((-29.55, 1.35, -v), (0.12, 2.5, 1.3), color=(222, 218, 206), mat=PAINT)
    fine.box((-30.0, 0.1, -v), (1.2, 0.34, 2.2), color=(170, 164, 152), mat=CONCRETE)


def chair(b, p, turn, color):
    c, s = np.cos(turn), np.sin(turn)
    at_ = lambda x, z, y: (p[0] + c * x - s * z, y, -(p[1] + s * x + c * z))
    kw = dict(color=color, mat=PAINT)
    b.box(at_(0, 0, 0.45), (0.44, 0.04, 0.44), yaw=turn, **kw)
    b.box(at_(-0.21, 0, 0.72), (0.04, 0.2, 0.44), yaw=turn, **kw)
    for x, z in ((-0.2, -0.2), (-0.2, 0.2), (0.2, -0.2), (0.2, 0.2)):
        b.beam(at_(x * 1.1, z * 1.1, 0.0), at_(x, z, 0.64 if x > 0 else 0.8), 0.035, 0.035, **kw)
    for z in (-0.21, 0.21):
        b.beam(at_(-0.2, z, 0.64), at_(0.2, z, 0.64), 0.04, 0.03, **kw)


def terrace(b, fine):
    """Grey tables, orange-red and white chairs, the tall blue steel sculpture, benches."""
    rng = np.random.default_rng(1893)
    orange, cream = (214, 74, 38), (222, 218, 204)
    slab(b, rect(EDGE - 4.0, SOUTH, 36.5, 9.0), -0.6, 0.06, color=(192, 186, 174), mat=CONCRETE)
    spots = [(29.4, -17.2, 1), (32.4, -18.0, 0), (30.2, -14.4, 1), (33.4, -14.6, 1), (29.6, -11.4, 0), (32.8, -11.0, 1), (30.6, -8.2, 1), (34.0, -7.4, 0), (30.0, -5.0, 0), (33.0, -3.6, 1), (25.2, -16.5, 0), (25.0, -11.6, 0), (25.2, 4.4, 0), (25.2, 9.4, 0)]
    for i, (u, v, long) in enumerate(spots):
        turn = 0.16 * (rng.random() - 0.5) + (np.pi / 2 if i % 3 else 0.0)
        w = 1.9 if long else 0.85
        c, s = np.cos(turn), np.sin(turn)
        grey = dict(color=(74, 82, 90), mat=PAINT)
        fine.box((u, 0.79, -v), (w, 0.05, 0.8), yaw=turn, **grey)
        for e in ((-w * 0.32, w * 0.32) if long else (0.0,)):
            x, y = u + c * e, v + s * e
            fine.lathe([(0.28, 0.06), (0.05, 0.12), (0.05, 0.78)], (x, 0, -y), sides=8, **grey)
        for k, e in enumerate((-w / 4, w / 4) if long else (0.0,)):
            for side in (-1, 1):
                if rng.random() < 0.12:
                    continue
                d = side * (0.62 + 0.2 * rng.random())
                x, y = u + c * e - s * d, v + s * e + c * d
                chair(fine, (x, y), turn - side * np.pi / 2 + 0.5 * (rng.random() - 0.5), orange if (i + k + (side > 0)) % 2 else cream)
    steel = dict(color=(52, 132, 196), mat=PAINT)
    c0 = np.array((31.6, 13.6))
    b.lathe([(1.25, -0.4), (1.25, 0.1), (0.0, 0.1)], (c0[0], 0, -c0[1]), sides=20, color=(176, 170, 158), mat=CONCRETE)
    for k in range(13):
        a = k * 2.399963 + 0.4
        r0, h, lean, w = 0.18 + 0.5 * rng.random(), 2.5 + 1.5 * rng.random(), 0.25 + 0.7 * rng.random(), 0.3 + 0.28 * rng.random()
        d, n = np.array((np.cos(a), np.sin(a))), np.array((-np.sin(a), np.cos(a)))
        t = np.linspace(0, 1, 8)
        mid = [c0 + d * (r0 + lean * x * x - 0.2 * np.sin(np.pi * x)) for x in t]
        wide = [w * (0.55 + 0.75 * np.sin(np.pi * min(1.0, 0.15 + 0.8 * x))) * (0.35 if x > 0.99 else 1.0) for x in t]
        for i in range(7):
            p0, p1, w0, w1, y0, y1 = mid[i], mid[i + 1], wide[i] / 2, wide[i + 1] / 2, 0.1 + h * t[i], 0.1 + h * t[i + 1]
            pts = [up(p0 - n * w0, y0), up(p0 + n * w0, y0), up(p1 + n * w1, y1), up(p1 - n * w1, y1)]
            quad(b, pts, **steel)
            quad(b, pts[::-1], **steel)
    for u, v in ((35.2, -17.0), (35.2, -13.6)):
        fine.box((u, 0.46, -v), (0.55, 0.08, 1.9), color=(150, 134, 112), mat=WOOD)
        for z in (-0.8, 0.8):
            fine.box((u, 0.22, -v + z), (0.5, 0.44, 0.06), color=(150, 152, 154), mat=PAINT)


def build():
    b, fine = MeshBuilder("cossitt"), MeshBuilder("cossitt-fine")
    b.ground = fine.ground = 0.3
    hall(b, fine)
    roof(b)
    old(b, fine)
    terrace(b, fine)
    return b, fine
