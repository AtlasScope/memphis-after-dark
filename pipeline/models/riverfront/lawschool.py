"""The former customs house, court house and post office on the bluff: opened 1885, enlarged 1903 and 1930, law school since 2010.

Axes: u eastwards to Front Street, v northwards along it, heights above 82.5 m NAVD88. Plan, roof levels and the footbridge
come from the 2017 lidar, the river side from an aerial photograph of February 2026, the eleven bays of paired columns on
Front Street were counted in the 2025 imagery. The order's exact height is an estimate from the storeys of the river side.
"""
import numpy as np
import shapely
from shapely.geometry import Polygon

from .convention import letters
from .kit import *

CENTER, GROUND = (495.8, 74.9, -18.1), 82.5
LIMESTONE, MARBLE, BRONZE = (207, 200, 188), (228, 226, 221), (92, 72, 50)
SLOPE, TOP = (96, 102, 108), (84, 87, 94)
BASE, STRING, FLOOR2, FLOOR3, ORDER, WALLTOP, PARAPET = 6.3, 7.0, 7.0, 12.6, 16.4, 18.1, 19.1
PLINTH = 0.7
SILL = 8.1  # top of the pedestals and balustrades under the second-floor windows
lime, white = dict(color=LIMESTONE, mat=STONE), dict(color=MARBLE, mat=STONE)
PANE = dict(frame=(222, 220, 214), glass=(40, 46, 46), mirror=0.12, blinds=0.45)

NORTH = [(-21.8, 27.0), (22.6, 27.0), (22.6, 43.7), (-21.8, 43.7)]
SOUTH = [(-21.8, -43.7), (22.6, -43.7), (22.6, -27.0), (-21.8, -27.0)]
FRONT = 21.2       # face of the colonnade and its entablature
BACK = 19.2        # wall behind the columns
RIVER = -18.4      # river face of the middle block
MIDDLE = [(RIVER, -18.6), (0.0, -18.6), (0.0, 18.6), (RIVER, 18.6)]
ROOF = [(-21.8, -43.7), (22.6, -43.7), (22.6, -27.0), (FRONT, -27.0), (FRONT, 27.0), (22.6, 27.0), (22.6, 43.7), (-21.8, 43.7), (-21.8, 27.0), (5.5, 27.0), (5.5, 18.6),
        (-3.0, 18.6), (-3.0, -18.6), (5.5, -18.6), (5.5, -27.0), (-21.8, -27.0)]


def patterns(b):
    """Window patterns by name: bay widths are stretched to the wall they are used on."""
    door = PANE | dict(frame=BRONZE, blinds=0.1)
    return dict(
        arch=b.glazing(4.55, BASE - PLINTH, 2.0, 3.7, lift=-0.1, recess=0.75, mull=(1.0, 1.3), bar=0.1, arch=1.0, level=0.012, cool=0.1, use=SCHOOL, **PANE),
        front=b.glazing(4.9, BASE - PLINTH, 2.6, 4.6, lift=-0.1, recess=0.8, mull=(1.3, 1.5), bar=0.14, arch=1.0, level=0.02, cool=0.0, use=SCHOOL, shop=True, **door),
        second=b.glazing(4.55, 4.5, 1.95, 4.1, lift=-0.05, recess=0.5, mull=(0.97, 1.36), bar=0.1, level=0.015, cool=0.4, use=SCHOOL, **PANE),
        third=b.glazing(4.55, 3.8, 1.95, 2.45, lift=0.35, recess=0.5, mull=(0.95, 1.2), bar=0.09, level=0.015, cool=0.4, use=SCHOOL, **PANE),
        wide=b.glazing(7.44, STRING, 3.7, 5.3, lift=-0.4, recess=0.8, mull=(1.23, 2.6), bar=0.16, arch=1.0, level=0.017, cool=0.0, use=SCHOOL, shop=True, **PANE),
        pair=b.glazing(2.45, 5.2, 1.5, 3.5, lift=0.05, recess=0.6, mull=(0, 1.7), bar=0.08, arch=1.0, level=0.015, cool=0.2, use=SCHOOL, **PANE),
        triple=b.glazing(1.75, 4.0, 1.2, 2.5, lift=0.15, recess=0.5, mull=(0, 1.25), bar=0.08, level=0.015, cool=0.2, use=SCHOOL, **PANE))


def base(b, fine, w, p, q, bays, kw, margin, part="arch", r=1.32, spring=3.85):
    """Ground floor on a granite plinth: banded stone, windows in deep arches, a strong belt course on top."""
    granite = dict(color=(204, 200, 190), mat=CONCRETE)
    length = float(np.linalg.norm(q - p))
    t = (q - p) / length
    o = np.array([t[1], -t[0]])
    face(b, p, q, -1.5, PLINTH, **granite)
    face(b, p, q, PLINTH, BASE, part=w[part], cols=bays, rows=1, margin=margin, **kw)
    face(b, p, q, BASE, FLOOR2, **kw)
    b.beam(up(p, BASE + 0.18), up(q, BASE + 0.18), 0.26, 0.36, **kw)
    b.beam(up(p, BASE + 0.53), up(q, BASE + 0.53), 0.86, 0.34, **kw)
    bay = (length - 2 * margin) / bays
    dark = dict(color=(122, 112, 96), mat=MATTE)
    for y in np.arange(PLINTH + 0.46, BASE - 0.2, 0.46):  # joints between the bands stop at the arches
        half = r if y < spring else np.sqrt(max(0.0, r * r - (y - spring) ** 2)) if y < spring + r else -0.35
        x = np.concatenate([[0.0], *[(margin + (k + 0.5) * bay - half - 0.12, margin + (k + 0.5) * bay + half + 0.12) for k in range(bays)], [length]]).reshape(-1, 2) if half > 0 else [(0.0, length)]
        for x0, x1 in x:
            e, f = p + t * x0 + o * 0.02, p + t * x1 + o * 0.02
            quad(fine, [up(e, y), up(f, y), up(f, y + 0.045), up(e, y + 0.045)], **dark)
    a = np.linspace(0, np.pi, 9)
    for k in range(bays):
        c = p + t * (margin + (k + 0.5) * bay)
        arc = [c - t * r + o * 0.04] + [c - t * r * np.cos(x) + o * 0.04 for x in a] + [c + t * r + o * 0.04]
        fine.tube([up(q_, y) for q_, y in zip(arc, [PLINTH, *(spring + r * np.sin(a)), PLINTH])], 0.09, sides=4, **kw)


def stone_wall(b, fine, w, p, q, bays, kw=lime, low=0.0, margin=1.3):
    """Three storeys: banded base, then two floors between pilasters that stand on pedestals with balustrades."""
    p, q = np.array(p, float), np.array(q, float)
    t = (q - p) / np.linalg.norm(q - p)
    o = np.array([t[1], -t[0]])
    if low < BASE:
        base(b, fine, w, p, q, bays, kw, margin)
        face(b, p, q, FLOOR2, SILL, **kw)
    face(b, p, q, SILL, FLOOR3, part=w["second"], cols=bays, rows=1, margin=margin, **kw)
    face(b, p, q, FLOOR3, ORDER, part=w["third"], cols=bays, rows=1, margin=margin, **kw)
    face(b, p, q, ORDER, PARAPET, **kw)
    if low >= BASE:
        return
    e, f = p + t * margin, q - t * margin
    bay = np.linalg.norm(f - e) / bays
    piers(b, e, f, SILL, ORDER, bays, w=0.95, d=0.24, foot=0.4, **kw)
    piers(b, e, f, FLOOR2, SILL, bays, w=1.25, d=0.34, **kw)
    for k in range(bays):
        c = e + t * (k + 0.5) * bay + o * 0.2
        turn = float(np.arctan2(-t[1], t[0]))
        fine.box(up(c, SILL - 0.08), (bay - 1.25, 0.16, 0.3), yaw=turn, **kw)
        fine.box(up(c, FLOOR2 + 0.1), (bay - 1.25, 0.2, 0.3), yaw=turn, **kw)
        for d in np.linspace(-0.5, 0.5, 8) * (bay - 1.5):
            fine.lathe([(0.06, 0.0), (0.105, 0.24), (0.045, 0.56), (0.08, 0.8)], up(c + t * d, FLOOR2 + 0.18), sides=4, **kw)
        fine.box(up(c - o * 0.17, FLOOR3 + 0.42), (1.9, 0.62, 0.08), yaw=turn, **kw)
        for d in (-0.6, 0.0, 0.6):  # carved scrolls, read as relief
            x = c + t * d - o * 0.13
            fine.tube([up(x, FLOOR3 + 0.42), up(x + o * 0.06, FLOOR3 + 0.42)], [0.24, 0.13], sides=6, **kw)


def colonnade_front(b, fine, w):
    """Front Street: eleven bays of paired columns two storeys high over an arcade of bronze windows and doors."""
    v0, v1, n = -27.0, 27.0, 11
    a, c = np.array((FRONT, v0)), np.array((FRONT, v1))
    base(b, fine, w, a, c, n, lime, 0.0, "front", 1.56, 4.1)
    face(b, (BACK, v0), (BACK, v1), FLOOR2, FLOOR3, part=w["second"], cols=n, rows=1, **(lime | dict(ao=0.75)))
    face(b, (BACK, v0), (BACK, v1), FLOOR3, ORDER, part=w["third"], cols=n, rows=1, **(lime | dict(ao=0.65)))
    floor(b, rect(BACK, v0, FRONT, v1), FLOOR2, **lime)
    under(b, rect(BACK, v0, FRONT, v1), ORDER, **(lime | dict(ao=0.5)))
    for v, s in ((v0, 1), (v1, -1)):
        p, q = (FRONT + 1.5, v), (BACK, v)
        face(b, *((q, p) if s < 0 else (p, q)), FLOOR2, ORDER, **(lime | dict(ao=0.7)))
    for k in range(n + 1):
        v = v0 + k * (v1 - v0) / n
        for d in (-0.68, 0.68):
            if k in (0, n) and d * (1 if k == 0 else -1) < 0:
                continue
            column(b, (FRONT - 0.62, v + d), FLOOR2, ORDER, r=0.47, style="corinthian", sides=12, **lime)
    face(b, a, c, ORDER, PARAPET, **lime)
    for k in range(n):  # stone balustrades between the pedestals
        v = v0 + (k + 0.5) * (v1 - v0) / n
        fine.box((FRONT - 0.62, FLOOR2 + 0.95, -v), (0.3, 0.16, 3.2), **lime)
        for d in np.linspace(-1.4, 1.4, 8):
            fine.lathe([(0.10, 0.0), (0.13, 0.25), (0.06, 0.6), (0.1, 0.88)], (FRONT - 0.62, FLOOR2, -(v + d)), sides=6, **lime)
    letters(fine, "UNITED STATES CUSTOM HOUSE   COURT HOUSE   AND POST OFFICE", ((FRONT, 0.0), (0.0, 1.0)), ORDER + 0.14, ORDER + 0.74, -20.0, 20.0, depth=0.05, color=BRONZE, mat=METAL)


def ends(b, fine, w):
    """The two wings: three bays to the street and to the river, ten along the side streets."""
    for wing in (NORTH, SOUTH):
        r = ccw(wing)
        for i in range(4):
            p, q = r[i], r[(i + 1) % 4]
            d = q - p
            inside = abs(d[0]) > 1 and abs(p[1]) < 30
            if inside:  # wall to the court: above the court floor only
                x0, x1 = -21.8, 5.5
                e, f = ((x0, p[1]), (x1, p[1])) if d[0] > 0 else ((x1, p[1]), (x0, p[1]))
                stone_wall(b, fine, w, e, f, 6, low=8.0, margin=0.6)
                stub = ((FRONT, p[1]), (22.6, p[1])) if d[0] > 0 else ((22.6, p[1]), (FRONT, p[1]))
                face(b, *stub, -1.5, PARAPET, **lime)
                k = ((x0, p[1]), (-19.4, p[1])) if d[0] > 0 else ((-19.4, p[1]), (x0, p[1]))
                face(b, *k, -1.5, 8.0, **lime)
            else:
                stone_wall(b, fine, w, p, q, 10 if abs(d[0]) > 1 else 3)
        for q in r:  # double corners
            b.box((q[0], (FLOOR2 + ORDER) / 2, -q[1]), (0.5, ORDER - FLOOR2, 0.5), skip=("+y", "-y"), **lime)


def middle(b, fine, w):
    """River side of the oldest part: five bays, arches below, pairs of arched windows, triplets, and a glazed roof edge."""
    n, width = 5, 37.2 / 5
    top, bottom = 18.6, -18.6
    face(b, (RIVER, top), (RIVER, bottom), -1.5, 0.0, **white)
    face(b, (RIVER, top), (RIVER, bottom), 0.0, STRING, part=w["wide"], cols=n, rows=1, **white)
    face(b, (RIVER, top), (RIVER, bottom), STRING, 7.6, **white)
    face(b, (RIVER, top), (RIVER, bottom), 12.8, 13.0, **white)
    for k in range(n):
        v = top - (k + 0.5) * width
        for y0, y1, part, cols, half in ((7.6, 12.8, w["pair"], 2, 2.45), (13.0, 17.0, w["triple"], 3, 2.62)):
            face(b, (RIVER, v + half), (RIVER, v - half), y0, y1, part=part, cols=cols, rows=1, **white)
            face(b, (RIVER, v + width / 2), (RIVER, v + half), y0, y1, **white)
            face(b, (RIVER, v - half), (RIVER, v - width / 2), y0, y1, **white)
        for d in (-1.22, 1.22):  # hood mouldings
            t = np.linspace(0, np.pi, 9)
            fine.tube([(RIVER - 0.06, 11.25 + 0.95 * np.sin(x), -(v + d) + 0.95 * np.cos(x)) for x in t], 0.11, sides=5, **white)
        t = np.linspace(0, np.pi, 13)
        fine.tube([(RIVER - 0.08, 3.95 + 2.15 * np.sin(x), -v + 2.15 * np.cos(x)) for x in t], 0.16, sides=5, **white)
    face(b, (RIVER, top), (RIVER, bottom), 17.0, PARAPET + 0.2, **white)
    for y, h, d in ((STRING + 0.2, 0.42, 0.5), (12.9, 0.34, 0.4)):
        b.beam((RIVER, y, -top), (RIVER, y, -bottom), d, h, **white)
    fine.beam((RIVER, 10.9, -top), (RIVER, 10.9, -bottom), 0.14, 0.18, **white)
    for v, s in ((top, -1), (bottom, 1)):  # the sides in the courts
        p, q = ((5.5, v), (RIVER, v)) if s < 0 else ((RIVER, v), (5.5, v))
        face(b, p, q, 7.8, 12.8, part=w["second"], cols=6, rows=1, **white)
        face(b, p, q, 12.8, 16.8, part=w["third"], cols=6, rows=1, **white)
        face(b, p, q, 16.8, PARAPET + 0.2, **white)
    ring_ = ccw(MIDDLE)
    cornice(b, ring_, 17.5, h=0.9, out=0.75, brackets=0.93, fine=fine, **white)
    # Steep glass runs round three sides between the parapet and the flat roof, further back towards the courts.
    r1, r2 = (ccw(rect(RIVER + 0.8 + d, bottom + 1.9 + d, 0.8, top - 1.9 - d)) for d in (0.0, 1.5))
    floor(b, Polygon(ring_).difference(Polygon(r1)), PARAPET + 0.2, **white)
    glass = dict(color=(56, 110, 102), mat=PAINT)  # green glass, seen as a colour from the river
    rib = dict(color=(222, 226, 222), mat=PAINT)
    low, sill, high = PARAPET + 0.2, 20.1, 22.1
    for i in range(4):
        p, q = r1[i], r1[(i + 1) % 4]
        a, c = r2[i], r2[(i + 1) % 4]
        if p[0] > -2 and q[0] > -2:
            face(b, p, q, 20.0, high, **lime)
            continue
        quad(b, [up(p, low), up(q, low), up(q, sill), up(p, sill)], uv=[(0, 0), (1, 0), (1, 1), (0, 1)], color=(34, 48, 48), mat=GLASS)
        quad(b, [up(p, sill), up(q, sill), up(c, high), up(a, high)], uv=[(0, 0), (1, 0), (1, 1), (0, 1)], light=0.004, prog=WITH_POWER, **glass)
        m = int(round(np.linalg.norm(q - p) / 1.45))
        for k in range(m + 1):
            f = k / m
            e, g = p + (q - p) * f, a + (c - a) * f
            (b if k % 4 == 0 else fine).beam(up(e, sill), up(g, high), 0.1, 0.16, **rib)
            fine.beam(up(e, low), up(e, sill), 0.1, 0.12, **rib)
        b.beam(up(p, sill), up(q, sill), 0.16, 0.16, **rib)
    floor(b, r2, high, color=TOP, mat=MATTE, ao=0.95)
    walls(b, [(-9.4, -5.0), (-1.6, -5.0), (-1.6, 13.2), (-9.4, 13.2)], 20.0, 26.7, color=(206, 202, 192), mat=CLADDING)
    flat_roof(b, [(-9.4, -5.0), (-1.6, -5.0), (-1.6, 13.2), (-9.4, 13.2)], 26.4, parapet=0.4, color=(150, 150, 148), wall=(206, 202, 192), wall_mat=PAINT)
    walls(b, [(-9.4, -12.4), (-1.6, -12.4), (-1.6, -5.0), (-9.4, -5.0)], 22.0, 25.2, color=(168, 172, 170), mat=LATTICE)
    for v in (-10.2, -7.0):
        b.box((-5.2, 24.55, -v), (5.0, 5.1, 2.7), color=(186, 190, 188), mat=PAINT)
    for u, v, y, w_, d in ((2.2, -10.4, 26.3, 2.6, 3.6), (0.0, -8.8, 23.5, 1.8, 6.4), (2.2, -6.8, 21.7, 2.4, 1.6), (2.0, 9.8, 21.5, 2.6, 5.6), (1.0, 0.0, 22.2, 1.2, 2.0)):
        b.box((u, (y + 20.0) / 2, -v), (w_, y - 20.0, d), color=(190, 192, 188), mat=PAINT)
    floor(b, rect(0.8, -18.6, 5.5, 18.6), 20.25, color=TOP, mat=MATTE)


def courts(b, fine, w):
    """Two raised courts, open to the river above a single-storey link with one wide arch."""
    for v0, v1 in ((18.6, 27.0), (-27.0, -18.6)):
        face(b, (-19.4, v1), (-19.4, v0), -1.5, 0.0, **white)
        face(b, (-19.4, v1), (-19.4, v0), 0.0, STRING, part=w["wide"], cols=1, rows=1, **white)
        face(b, (-19.4, v1), (-19.4, v0), STRING, 9.0, **white)
        b.beam((-19.4, STRING + 0.2, -v1), (-19.4, STRING + 0.2, -v0), 0.5, 0.42, **white)
        face(b, (-18.9, v0), (-18.9, v1), 8.0, 9.0, **(white | dict(ao=0.8)))
        floor(b, rect(-19.4, v0, -18.9, v1), 9.0, **white)
        floor(b, rect(-18.9, v0, 5.5, v1), 8.0, color=(206, 190, 160), mat=CONCRETE, ao=0.7)
        face(b, (5.5, v1), (5.5, v0), 8.0, FLOOR3 + 0.6, part=w["second"], cols=2, rows=1, **lime)
        face(b, (5.5, v1), (5.5, v0), FLOOR3 + 0.6, ORDER + 0.6, part=w["third"], cols=2, rows=1, **lime)
        face(b, (5.5, v1), (5.5, v0), ORDER + 0.6, PARAPET, **lime)
        # rooflight over the rooms below, ridge across the court
        u0, u1, x0, x1, eave, ridge = (-12.0, -5.6, v0 + 0.8, v1 - 0.4, 9.0, 10.0) if v0 < 0 else (-10.6, -7.0, v0 + 0.8, v1 - 0.6, 9.0, 9.6)
        m = (u0 + u1) / 2
        walls(b, rect(u0, x0, u1, x1), 8.0, eave, **(lime | dict(mat=PAINT)))
        pane = dict(color=(78, 104, 104), mat=GLASS, light=0.004, prog=WITH_POWER)
        quad(b, [up((u0, x1), eave), up((u0, x0), eave), up((m, x0), ridge), up((m, x1), ridge)], **pane)
        quad(b, [up((u1, x0), eave), up((u1, x1), eave), up((m, x1), ridge), up((m, x0), ridge)], **pane)
        for x, y in (((u0, x0), (u1, x0)), ((u1, x1), (u0, x1))):
            b.flat([up(x, eave), up(y, eave), up((m, x[1]), ridge)], [(0, 1, 2)], **pane)
        for x in np.linspace(x0, x1, 5):
            for u in (u0, u1):
                fine.beam(up((u, x), eave), up((m, x), ridge), 0.08, 0.1, color=(224, 224, 218), mat=PAINT)
        for y in (12.35, 17.2):  # white slabs across the mouth of the court
            b.box((-18.0, y, -(v0 + v1) / 2), (1.5, 0.28, v1 - v0), **(white | dict(mat=PAINT)))
        for k in range(4):
            u, v = (-16.2, -14.2, -3.2, 1.8)[k], (v0 + v1) / 2 + (1.6 if k % 2 else -1.6)
            fine.lathe([(0.5, 0.72), (0.5, 0.76), (0.0, 0.77)], (u, 8.0, -v), sides=12, color=(96, 98, 100), mat=PAINT)
            fine.lathe([(0.05, 0.0), (0.05, 0.72)], (u, 8.0, -v), sides=6, color=(96, 98, 100), mat=PAINT)


def roof(b):
    """Low metal slopes behind the parapet, then a wide flat top with skylights and fans."""
    back = [(FRONT - 1.4, v) if u == FRONT else (u, v) for u, v in ROOF]  # a wide gutter behind the balustrade of the front
    outer, inner, foot, top = ccw(ROOF), grow(ROOF, -0.6), grow(back, -0.6), grow(back, -4.2)
    low, high = 17.75, 20.25
    floor(b, Polygon(outer).difference(Polygon(inner)), PARAPET, **lime)
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        face(b, q, p, low, PARAPET, **(lime | dict(ao=0.7)))
    floor(b, Polygon(inner).difference(Polygon(foot)), low, color=SLOPE, mat=METAL, ao=0.7)
    for i in range(len(foot)):
        j = (i + 1) % len(foot)
        n = np.linalg.norm(foot[j] - foot[i])
        quad(b, [up(foot[i], low), up(foot[j], low), up(top[j], high), up(top[i], high)], uv=[(0, 0), (n, 0), (n, 4.2), (0, 4.2)], color=SLOPE, mat=METAL)
    floor(b, top, high, color=TOP, mat=MATTE)
    for u, v, w_, d in ((-6.4, 35.4, 3.0, 3.4), (-2.0, 35.0, 2.6, 2.6), (3.0, 31.6, 3.2, 1.8), (-8.0, -33.6, 3.6, 3.0), (1.2, -35.2, 2.8, 3.2), (5.6, -34.6, 2.8, 2.6), (13.8, 17.6, 1.6, 2.6), (8.8, 0.2, 5.0, 4.6)):
        b.box((u, 21.0, -v), (w_, 1.2, d), color=(206, 206, 200), mat=PAINT)
    b.box((11.6, 20.9, 9.4), (2.6, 1.6, 5.6), color=(176, 178, 178), mat=PAINT)
    b.box((12.2, 21.4, 14.4), (3.6, 2.7, 4.6), color=(176, 178, 178), mat=PAINT)
    equipment(b, rect(7, -26, 16, -18), high, seed=4, density=1.8, big=False)
    equipment(b, rect(7, 6, 16, 26), high, seed=9, density=1.2, big=False)


def terrace(b, fine):
    """River terrace: a thin canopy on posts, the curved white stair, rows of rusted steel plates along the edge."""
    pale = dict(color=(232, 231, 226), mat=PAINT)
    b.box((-20.9, 4.15, -3.0), (4.6, 0.24, 40.0), **pale)
    glass = b.glazing(2.5, 3.6, 2.4, 3.4, mull=(1.2, 0), mirror=0.2, blinds=0.1, level=0.016, cool=0.1, use=SCHOOL, frame=(46, 46, 48), glass=(26, 30, 32), shop=True)
    face(b, (-19.0, 22.6), (-19.0, -13.0), 0.0, 3.9, part=glass, rows=1, color=(120, 120, 118), mat=PAINT)
    for v, p, q in ((-13.0, -19.0, -15.0), (22.6, -15.0, -19.0)):
        face(b, (p, v), (q, v), -0.5, 4.03, color=(120, 120, 118), mat=PAINT)
    for v in np.arange(-16.4, 23, 4.9):
        b.lathe([(0.09, 0.0), (0.09, 4.04)], (-22.9, 0, -v), sides=8, **pale)
    # Stair in a quarter turn beside the south court.
    n, mid, r0, r1 = 14, np.array((-20.4, -13.8)), 1.6, 3.4
    for k in range(n):
        a0, a1 = np.pi * (1.0 + 0.62 * k / n), np.pi * (1.0 + 0.62 * (k + 1) / n)
        y = 0.22 * (k + 1)
        ring_ = [mid + r * np.array((np.cos(a), np.sin(a))) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))]
        fine.prism(Polygon(ring_), y - 0.5, y, bottom=True, **pale)
    for r in (r0, r1):
        t = np.linspace(0, 1, 15)
        lo = [mid + r * np.array((np.cos(np.pi * (1 + 0.62 * x)), np.sin(np.pi * (1 + 0.62 * x)))) for x in t]
        for side in (1, -1):
            for i in range(14):
                p, q, x, z = lo[i], lo[i + 1], t[i], t[i + 1]
                pts = [up(p, 3.08 * x - 0.3), up(q, 3.08 * z - 0.3), up(q, 3.08 * z + 1.05), up(p, 3.08 * x + 1.05)]
                quad(b, pts if side > 0 else pts[::-1], **pale)
    rust = dict(color=(104, 50, 38), mat=METAL)
    seedy = np.random.default_rng(1885)
    for v0, v1 in ((7.4, 20.2), (-16.4, -4.2)):
        for v in np.arange(v0, v1, 1.22):
            h = 1.15 + 0.35 * seedy.random()
            b.box((-38.6, h / 2 - 0.1, -v), (3.0 + 0.5 * seedy.random(), h + 0.2, 0.16), **rust)
    for v0, v1 in ((-20.0, -6.0), (-2.0, 6.0), (21.5, 34.0)):
        railing(fine, [(-43.6, v0, 0.0), (-43.6, v1, 0.0)], h=1.05, post=2.0, kind="rails", color=(60, 60, 62))


def street_side(b, fine):
    """Steps to the doors, and the scrolled white iron fence that stayed from the first building."""
    grey = dict(color=(170, 168, 162), mat=CONCRETE)
    b.box((26.4, 0.35, 0.0), (9.2, 1.2, 17.0), **grey)
    stairs(b, (33.2, 0.0), (31.0, 0.0), -0.2, 0.95, 10.0, **grey)
    rough = dict(color=(172, 158, 134), mat=STONE)
    paint = dict(color=(230, 230, 226), mat=PAINT)
    for v in (-36.0, 36.0):
        b.box((24.6, 0.0, -v), (2.6, 1.0, 5.0), **grey)
        stairs(b, (27.2, v), (25.9, v), -0.3, 0.5, 4.4, **grey)
        for s in (-1, 1):
            y = v + s * 3.2
            b.box((26.0, 0.3, -y), (5.2, 1.5, 0.7), **rough)
            b.box((26.0, 1.14, -y), (5.4, 0.22, 0.9), **paint)
            for u in np.arange(23.6, 28.8, 0.82):
                fine.beam((u, 1.25, -y), (u, 2.15, -y), 0.07, 0.07, **paint)
                fine.lathe([(0.06, 0.0), (0.02, 0.3)], (u, 2.15, -y), sides=5, **paint)
            for h in (1.42, 2.0):
                fine.beam((23.5, h, -y), (28.6, h, -y), 0.05, 0.05, **paint)
            for u in np.arange(24.0, 28.4, 0.82):
                a = np.linspace(0, 3.4 * np.pi, 16)
                fine.tube([(u + (0.27 - 0.021 * x) * np.cos(x), 1.71 + (0.27 - 0.021 * x) * np.sin(x), -y) for x in a], 0.018, sides=4, **paint)


def footbridge(b, fine):
    """Truss bridge for walkers over Court Avenue, from the terrace to the park beyond; metres along it from its south end."""
    a, c = np.array((466.10, 121.20)), np.array((490.35, 176.10))
    length = float(np.linalg.norm(c - a))
    t = (c - a) / length
    o = np.array([t[1], -t[0]])
    at = lambda s, d, y: up(a + t * s + o * d, y)
    green = dict(color=(158, 184, 168), mat=PAINT)
    s0, s1, n, half = 1.6, 59.4, 20, 1.55
    deck = lambda s: 82.24 + 0.0035 * s - GROUND
    quad(b, [at(-1.0, half - 0.1, deck(0)), at(length + 0.6, half - 0.1, deck(length)), at(length + 0.6, -half + 0.1, deck(length)), at(-1.0, -half + 0.1, deck(0))], uv=[(0, 0), (length, 0), (length, 3), (0, 3)], color=(164, 160, 150), mat=CONCRETE)
    quad(b, [at(-1.0, -half, deck(0) - 0.3), at(length + 0.6, -half, deck(length) - 0.3), at(length + 0.6, half, deck(length) - 0.3), at(-1.0, half, deck(0) - 0.3)], color=(86, 98, 90), mat=PAINT, ao=0.6)
    for x0, x1 in ((-1.0, s0), (s1, length + 0.6)):  # the slab shows its sides where the trusses end
        for d in (-half + 0.1, half - 0.1):
            q = [at(x0, d, deck(x0) - 0.3), at(x1, d, deck(x1) - 0.3), at(x1, d, deck(x1)), at(x0, d, deck(x0))]
            quad(b, q if d > 0 else q[::-1], color=(150, 146, 138), mat=CONCRETE)
    ss = np.linspace(s0, s1, n + 1)
    for d in (-half, half):
        for y, w_, h in ((-0.12, 0.22, 0.36), (3.1, 0.2, 0.24)):
            b.beam(at(s0, d, deck(s0) + y), at(s1, d, deck(s1) + y), w_, h, **green)
        for k, s in enumerate(ss):
            b.beam(at(s, d, deck(s) - 0.1), at(s, d, deck(s) + 3.1), 0.14, 0.14, **green)
            if k < n:
                y0, y1 = (0.0, 3.05) if k % 2 == 0 else (3.05, 0.0)
                b.beam(at(s, d, deck(s) + y0), at(ss[k + 1], d, deck(ss[k + 1]) + y1), 0.13, 0.13, **green)
        for y in (0.35, 0.62, 0.9, 1.15):
            fine.beam(at(s0, d * 0.94, deck(s0) + y), at(s1, d * 0.94, deck(s1) + y), 0.04, 0.05, **green)
    for k, s in enumerate(ss):
        b.beam(at(s, -half, deck(s) + 3.12), at(s, half, deck(s) + 3.12), 0.12, 0.12, **green)
        if k < n:
            e = ss[k + 1]
            fine.beam(at(s, -half, deck(s) + 3.12), at(e, half, deck(e) + 3.12), 0.07, 0.07, **green)
            fine.beam(at(s, half, deck(s) + 3.12), at(e, -half, deck(e) + 3.12), 0.07, 0.07, **green)
    for s, foot in ((26.5, 73.6), (50.0, 75.0)):
        y1 = deck(s) - 0.3
        p = [a + t * (s + x) + o * d for x, d in ((-0.4, -1.5), (0.4, -1.5), (0.4, 1.5), (-0.4, 1.5))]
        walls(b, ccw(p), foot - GROUND - 0.6, y1, color=(188, 184, 174), mat=CONCRETE)


def build():
    b, fine = MeshBuilder("lawschool"), MeshBuilder("lawschool-fine")
    b.ground = fine.ground = 0.3
    w = patterns(b)
    ends(b, fine, w)
    colonnade_front(b, fine, w)
    middle(b, fine, w)
    courts(b, fine, w)
    outer = shapely.union_all([Polygon(NORTH), Polygon(SOUTH), shapely.box(5.5, -27.5, FRONT, 27.5)])
    cornice(b, np.asarray(shapely.geometry.polygon.orient(outer).exterior.coords)[:-1], WALLTOP - 0.95, h=0.95, out=0.8, brackets=1.0, fine=fine, **lime)
    roof(b)
    terrace(b, fine)
    street_side(b, fine)
    return b, fine


def build_bridge():
    b, fine = MeshBuilder("lightway"), MeshBuilder("lightway-fine")
    b.ground = fine.ground = -0.3
    footbridge(b, fine)
    return b, fine
