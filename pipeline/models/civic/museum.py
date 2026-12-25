"""The Fire Museum of Memphis beside its engine house: plain brick halls, a glazed bell tower on Adams Avenue with a neon
sign before it, and a brick-paved court behind an iron fence with the memorial to the city's fallen firefighters.

Halls, tower and canopies stand where the lidar of 2017 has them. Tower, sign, memorial, fence and flags are measured in
photographs of May 2018, one of whose cameras was found from the tower, the eaves and the fence, which the aerial of June
2025 still shows; the way in and the red canvas in one of 2023. Plan points are in the axes of adams.py, zero is 81.8 m
NAVD88.
"""
import numpy as np
import shapely

import figures
import rescuers  # noqa: F401  adds the memorial's figures
from classic import *
from flags import fitted, fly, hung, united_states
from shapely.affinity import rotate, scale, translate
from shapely.geometry import LineString
from town import equipment_on

BRICKS = dict(color=(198, 175, 158), mat=BRICK)
BUFF, CLAY = (186, 160, 126), (172, 146, 116)  # the memorial: its brick face and what is carved from it
PALE = dict(color=(216, 205, 186), mat=MATTE)
STEEL = dict(color=(132, 56, 58), mat=PAINT)  # the belfry
ALU = dict(color=(204, 208, 208), mat=PAINT)
IRON = dict(color=(24, 24, 26), mat=PAINT)
INK = (16, 16, 18)
CANVAS, VALANCE = (206, 74, 66), (164, 28, 30)
UP, EAST = (0, 1, 0), (0, 0, -1)  # along a wall that looks east, seen from the court
X0, X1, V0, V1 = -47.9, -30.7, -57.0, -11.0
T0, T1 = -35.1, -53.2  # west and north side of the bell tower
WALK = 0.28  # the concrete walk along the hall


def court(u, v):
    """Ground of the court, fitted to the terrain."""
    a, b = u + 18, v + 50
    return -0.360 - 0.01028 * a + 0.02285 * b + 0.00062 * a * b + 0.00052 * a * a


def painted(b, shape, at, right, front, paint, **kw):
    """A flat shape whose colour changes with its height: paint(y)."""
    r = np.asarray(right, float)
    out = np.cross(r, UP)
    for g in getattr(shape, "geoms", [shape]):
        if g.is_empty or g.geom_type != "Polygon" or g.area < 1e-6:
            continue
        flat, t = cut(g)
        p = np.asarray(at, float) + np.outer(flat[:, 0], r) + np.outer(flat[:, 1], UP) + out * front
        b.add(p, np.tile(out, (len(flat), 1)), t, uv=flat - flat.min(0), color=np.array([paint(y) for y in flat[:, 1]]), **kw)
    return b


def lettered(words, cap, font, weight=None, line=None, start=None, wide=None, spacing=0.0, curve=2):
    """The outline of some words. line(s): height of their feet, along which every letter turns. start: where they begin,
    otherwise their middle is at 0. wide: the width they are drawn out or pressed to."""
    shapes, n = lettering(words, font, weight, cap, spacing, curve)
    k = 1.0 if wide is None else wide / n
    x0 = start if start is not None else -n * k / 2
    out = []
    for g in shapes:
        g = translate(scale(g, k, 1, origin=(0, 0)), x0)
        if line is not None and not g.is_empty:
            c = (g.bounds[0] + g.bounds[2]) / 2
            g = translate(rotate(g, float(np.degrees(np.arctan2(line(c + 0.05) - line(c - 0.05), 0.1))), origin=(c, 0)), 0, line(c))
        out.append(g)
    return shapely.union_all(out)


def hall(m, f):
    # The bell tower stands in its south-east corner.
    ring = [(X0, V0), (T0, V0), (T0, T1), (X1, T1), (X1, V1), (X0, V1)]
    for i, top in enumerate((10.3, None, 9.6, 9.6, 9.6, 9.6)):
        if top:
            wall(m, *side(ring, i), -3.0, top, **BRICKS)
    roof_ = lambda u, v: 9.25 - (v + 56) * 0.0148
    lid(m, grow(ring, -0.3), roof_, color=(206, 204, 198))
    course(m, [(T0 + 0.2, T1), (X1, T1), (X1, V1), (X0, V1), (X0, V0 + 0.5)], [(0.04, 9.6), (0.04, 9.72), (-0.34, 9.72), (-0.34, 8.6)], color=(214, 208, 196), mat=CONCRETE)
    blk(m, X0, T0, V0, V0 + 0.5, 9.6, 10.3, skip="sbn", **BRICKS)
    wall(m, (T0, V0 + 0.5), (X0, V0 + 0.5), 9.0, 10.3, ao=0.8, **BRICKS)
    course(m, [(X0, V0), (T0, V0)], [(0.05, 10.3), (0.05, 10.42), (-0.55, 10.42), (-0.55, 10.3)], ends=(True, True), color=(214, 208, 196), mat=CONCRETE)
    lines = dict(color=(104, 90, 78), mat=MATTE)
    for a, c in (((X1, T1), (X1, V1)), ((X1, V1), (X0, V1)), ((X0, V1), (X0, V0))):
        n = axes(a, c)[2]
        rails(f, a, c, [8.98, 9.22], 0.06, 0.05, **lines)
        ribs(f, a, c, [n * k / round(n / 7.4) for k in range(1, round(n / 7.4))], -0.4, 8.95, 0.03, 0.012, top=False, **lines)  # joints for the brick to move
    equipment_on(m, [(-37.7, -14.4, 1.8, 2.0, 0.9), (-33.6, -16.0, 1.0, 1.6, 0.9), (-44.0, -18.8, 1.8, 1.7, 0.95), (-44.4, -23.0, 2.0, 1.6, 0.9), (-34.3, -22.6, 1.8, 2.2, 0.95), (-41.0, -30.4, 3.2, 2.2, 1.4), (-42.0, -40.5, 2.2, 2.8, 1.0)], roof_)
    # Adams Avenue: the opening beside the tower is in the photograph, the rest of this front is not.
    way = m.glazing(3.4, 3.3, 2.9, 2.75, lift=-0.2, recess=0.5, mull=(0.97, 2.1), frame=(58, 50, 44), use=WAREHOUSE, level=0.0)
    wall(m, (-39.2, V0), (-35.8, V0), -0.25, 3.05, 0.02, part=way, cols=1, rows=1, **BRICKS)
    # The court side: a downpipe and the two doors, one under the big canopy and one under the link to the engine house.
    f.tube([up((X1 + 0.12, -18.2), y) for y in (8.35, 0.1)], [0.07, 0.07], sides=6, color=(222, 220, 214), mat=PAINT)
    blk(f, X1, X1 + 0.32, -18.45, -17.95, 8.3, 8.75, skip="wb", color=(226, 224, 218), mat=PAINT)
    door = m.glazing(1.0, 2.35, 0.86, 2.15, lift=-0.05, recess=0.12, mull=(0, 1.0), frame=(52, 48, 46), use=WAREHOUSE, level=0.0)
    for v in (-31.6, -24.0):
        wall(m, (X1, v - 1.0), (X1, v + 1.0), 0.12, 2.47, 0.03, part=door, cols=2, rows=1, color=(70, 62, 58), mat=PAINT)


# Bell tower ----------------------------------------------------------------------------------------------------------
FOOT_, TOP = 2.63, 10.5
PANE = (TOP - FOOT_) / 5


def thanks(m, f):
    """The printed glass of the tower's east side: a firefighter in his gear, and words to the museum's donors."""
    at = (-31.0, FOOT_, 57.6)
    pane = lambda c, r: shapely.box(2.2 * c + 0.11, PANE * r + 0.11, 2.2 * c + 2.09, PANE * (r + 1) - 0.0)
    prints = shapely.union_all([pane(c, r) for c in (0, 1) for r in (1, 2, 3)])
    for c in (0, 1):
        sheet(m, pane(c, 4), at, EAST, UP, 0.03, color=(230, 233, 234), mat=PAINT)
    y0, y1 = PANE, PANE * 4
    sky = shapely.box(0, y0, 4.4, y1)
    sweep_ = blob([(1.70, 5.40), (2.27, 5.16), (2.72, 4.86), (2.44, 4.66), (2.84, 4.42), (2.62, 4.14), (3.35, 4.17), (3.70, 3.95), (4.40, 3.10), (4.40, y0 + 0.2), (4.05, 3.0), (3.66, 3.43), (3.35, 3.56), (3.03, 3.24), (2.56, 2.80), (2.26, 3.27), (1.50, 3.30)])
    man = {
        (58, 54, 60): blob([(0.60, 3.60), (1.72, 3.60), (1.98, 3.0), (2.02, y0), (1.72, y0), (1.80, 1.96), (1.66, 2.90), (0.95, 2.92), (0.70, 1.96), (0.72, y0), (0.28, y0), (0.36, 2.0)]),
        (176, 173, 96): blob([(0.98, 5.36), (1.28, 5.68), (1.58, 5.64), (1.72, 5.50), (1.82, 5.10), (1.78, 4.50), (1.36, 4.10), (1.74, 3.56), (0.58, 3.50), (0.64, 3.98), (0.86, 4.26), (0.88, 4.82), (0.70, 4.94)]),
        (74, 66, 62): shapely.union_all([blob([(0.62, 4.26), (0.90, 4.40), (1.72, 4.30), (1.76, 4.12), (0.90, 4.14)]), blob([(1.36, 4.10), (1.80, 4.44), (1.86, 3.60), (1.70, 3.56)])]),
        (212, 210, 180): shapely.union_all([shapely.box(0.60, 3.62, 1.70, 3.72), shapely.box(0.86, 4.66, 1.80, 4.76)]).intersection(blob([(0.98, 5.36), (1.72, 5.50), (1.82, 5.10), (1.78, 4.50), (1.36, 4.10), (1.74, 3.56), (0.58, 3.50), (0.64, 3.98), (0.86, 4.26), (0.88, 4.82)])),
        (150, 110, 88): blob([(1.02, 5.60), (1.30, 5.58), (1.36, 5.86), (1.06, 5.86)]),
        (48, 46, 50): blob([(0.94, 5.92), (1.02, 5.82), (1.24, 5.86), (1.34, 5.60), (1.64, 5.70), (1.56, 6.02), (1.38, 6.13), (1.12, 6.10)]),
    }
    over = shapely.union_all(list(man.values()))
    for color, g in (((150, 171, 177), sky.difference(sweep_.union(over))), ((120, 58, 66), sweep_.difference(over))):
        sheet(m, g.intersection(prints), at, EAST, UP, 0.03, color=color, mat=PAINT)
    done = shapely.Polygon()
    for color, g in reversed(man.items()):
        sheet(m, g.difference(done).intersection(prints), at, EAST, UP, 0.03, color=color, mat=PAINT)
        done = done.union(g)
    for words, x, y, cap, wide in (("A", 2.40, 5.70, 0.24, 0.17), ("BIG", 2.70, 5.67, 0.32, 1.14), ("THANKS", 2.54, 5.24, 0.24, 1.32), ("to our", 2.75, 4.30, 0.21, 0.62), ("HEROES", 2.36, 3.67, 0.37, 1.47), ("for", 2.38, 2.52, 0.22, 0.34), ("THEIR", 2.84, 2.46, 0.28, 0.98), ("SUPPORT", 2.46, 2.00, 0.36, 1.35)):
        script = words[0].islower()
        g = translate(lettered(words, cap, "eb-garamond" if script else "bevan", None, start=x, wide=wide), 0, y)
        sheet(f, g, at, EAST, UP, 0.055, color=(60, 62, 70) if words == "to our" else (240, 242, 242), mat=PAINT)


def tower(m, f):
    u0, u1, v0, v1 = T0, -31.0, -57.6, T1
    foot = shapely.box(u0, -58.15, u1, v1).buffer(-0.8).buffer(0.8, 4).union(shapely.box(u0, -56.0, u1, v1))
    m.prism(foot, -1.5, FOOT_, color=(170, 166, 154), mat=CONCRETE)
    sheet(f, shapely.box(-0.36, -0.2, 0.36, 0.2), (u1, 1.75, 56.4), EAST, UP, 0.05, 0.0, color=(66, 54, 44), mat=PAINT)
    glass = dict(recess=0.08, frame=(204, 208, 208), glass=(44, 52, 58), blinds=0.0, use=WAREHOUSE, level=0.0)
    ring = rect(u0, v0, u1, v1)
    for i, k in ((0, 3), (1, 2)):
        a, c = side(ring, i)
        n = axes(a, c)[2]
        part = m.glazing(n / k, PANE, n / k - 0.16, PANE - 0.16, **glass)
        wall(m, a, c, FOOT_, TOP, part=part, cols=k, rows=5, **ALU)
        ribs(m, a, c, [0.055, *[n * j / k for j in range(1, k)], n - 0.055], FOOT_, TOP, 0.11, 0.10, top=False, **ALU)
        rails(m, a, c, [FOOT_, *[FOOT_ + PANE * j - 0.055 for j in range(1, 5)], TOP - 0.11], 0.11, 0.08, **ALU)
    sheet(m, shapely.MultiPolygon([shapely.box(4.1 / 3 * j + 0.1, PANE * 4 + 0.1, 4.1 / 3 * (j + 1) - 0.1, PANE * 5 - 0.1) for j in range(3)]), (u0, FOOT_, -v0), (1, 0, 0), UP, 0.03, color=(230, 233, 234), mat=PAINT)
    for i, low in ((2, 9.0), (3, FOOT_)):
        wall(m, *side(ring, i), low, TOP, color=(228, 231, 232), mat=PAINT)
    thanks(m, f)
    white = dict(color=(232, 233, 230), mat=PAINT)
    blk(m, u0 - 0.06, u1 + 0.08, v0 - 0.08, v1 + 0.08, TOP, TOP + 0.16, skip="", **white)
    blk(m, u0 + 0.10, u1 - 0.42, v0 + 0.60, v1 - 0.52, TOP + 0.16, TOP + 0.50, **white)
    # The belfry, of painted steel, and its bell.
    us, vs, y0 = (-34.60, -31.62), (-56.72, -54.02), TOP + 0.50
    posts = [(us[0], vs[0]), (us[1], vs[0]), (us[1], vs[1]), (us[0], vs[1])]
    for p in posts:
        blk(m, p[0] - 0.11, p[0] + 0.11, p[1] - 0.11, p[1] + 0.11, y0, 13.9, skip="tb", **STEEL)
    for y in (12.66, 13.02):
        for p, q in zip(posts, posts[1:] + posts[:1]):
            m.beam(up(p, y), up(q, y), 0.09, 0.10, caps=True, **STEEL)
    for p in posts:  # struts under the roof's edge
        out = (p[0] + np.sign(p[0] + 33.1) * 0.45, p[1] + np.sign(p[1] + 55.4) * 0.45)
        f.beam(up(p, 12.9), up(out, 13.72), 0.07, 0.07, caps=True, **STEEL)
    tilt = lambda u: 14.20 + (u + 31.25) * 0.075
    plate = [(-35.15, -57.38), (-31.22, -57.38), (-31.22, -53.18), (-35.15, -53.18)]
    slope(m, [(*p, tilt(p[0])) for p in plate], thick=0.36, **STEEL)
    inner = grow(plate, -0.32)
    m.flat([up(p, tilt(p[0]) + 0.03) for p in inner], [(0, 1, 2, 3)], color=(214, 212, 206), mat=MATTE)
    m.flat([up(p, tilt(p[0]) - 0.39) for p in grow(plate, -0.05)], [(3, 2, 1, 0)], color=(206, 200, 198), mat=PAINT, light=0.0008, prog=WITH_LAMPS)
    for v in np.linspace(-57.0, -53.6, 8):
        f.beam(up((-35.05, v), tilt(-35.0) - 0.40), up((-31.3, v), tilt(-31.4) - 0.40), 0.05, 0.03, caps=True, color=(176, 168, 166), mat=PAINT)
    c, bronze = (-33.1, -55.25), dict(color=(78, 74, 66), mat=PAINT)
    spun(m, [(0.55, 11.74), (0.575, 11.77), (0.52, 11.90), (0.44, 12.05), (0.385, 12.25), (0.36, 12.42), (0.27, 12.53), (0.0, 12.57)], up(c, 0), **bronze)
    soffit(m, [(c[0] + 0.55 * np.cos(a), c[1] + 0.55 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)], 11.76, color=(26, 25, 24), mat=MATTE)
    f.beam(up((-34.6, c[1]), 12.66), up((-31.62, c[1]), 12.66), 0.12, 0.14, caps=True, **STEEL)
    ringed, u, iron = np.linspace(0, 2 * np.pi, 25), c[0] + 0.70, dict(color=(66, 62, 60), mat=PAINT)
    f.tube([up((u, c[1] + 0.60 * np.cos(a)), 11.98 + 0.60 * np.sin(a)) for a in ringed], [0.03] * 25, sides=6, **iron)
    for a in ringed[:-1:6]:
        f.beam(up((u, c[1]), 11.98), up((u, c[1] + 0.58 * np.cos(a + 0.4)), 11.98 + 0.58 * np.sin(a + 0.4)), 0.04, 0.03, **iron)
    for s in (-0.9, -0.35, 0.35, 0.9):  # rods from the yoke up to the roof
        f.beam(up((c[0], c[1] + 0.1 * s), 12.70), up((c[0], c[1] + 0.9 * s), 13.66), 0.045, 0.045, caps=True, **STEEL)
    for y in (13.35, 12.62, 11.85):  # floodlights and loudspeakers on the north-east post
        f.tube([up((us[1], vs[1] + 0.12), y), up((us[1] + 0.04, vs[1] + 0.30), y), up((us[1] + 0.10, vs[1] + 0.55), y - 0.10)], [0.03, 0.09, 0.15], sides=8, color=(60, 64, 66), mat=PAINT)


# The sign ------------------------------------------------------------------------------------------------------------
AXIS, PLANE = -58.93, -31.6
NEON = dict(mat=LIGHTBOX, prog=WITH_LAMPS)


def fire(y):
    """Colour of the flames: red at their foot, yellow at the tips."""
    t = np.clip((y - 5.6) / 2.1, 0, 1)
    return tuple(float(np.interp(t, (0, 0.5, 1), c)) for c in ((164, 216, 230), (40, 100, 178), (42, 44, 70)))


def dog():
    """The dalmatian in its fire helmet, looking to the right: colour and outline of every piece, front ones last."""
    o = lambda *p: scale(blob(p), 1.10, 1.28, origin=(0, 0))
    spot = lambda x, y, a, b, turn=0: scale(rotate(scale(shapely.Point(x, y).buffer(1, 3), a, b), turn), 1.10, 1.28, origin=(0, 0))
    face = o((-0.36, -0.02), (-0.31, 0.12), (-0.22, 0.28), (-0.02, 0.42), (0.20, 0.52), (0.44, 0.58), (0.53, 0.52), (0.67, 0.46), (0.74, 0.42), (0.745, 0.34), (0.64, 0.20), (0.50, 0.155), (0.34, 0.165), (0.25, 0.20), (0.30, 0.10), (0.40, 0.02), (0.46, -0.02))
    hat = o((-0.556, 0.02), (-0.52, -0.01), (-0.34, 0.22), (-0.28, 0.33), (0.02, 0.455), (0.28, 0.565), (0.52, 0.555), (0.625, 0.60), (0.60, 0.68), (0.40, 0.68), (0.18, 0.89), (0.05, 0.81), (-0.09, 0.725), (-0.21, 0.62), (-0.28, 0.47), (-0.33, 0.31), (-0.45, 0.16))
    ear = o((0.0, 0.45), (0.10, 0.51), (0.21, 0.43), (0.26, 0.33), (0.24, 0.25), (0.12, 0.31), (0.03, 0.37))
    nose = o((0.64, 0.445), (0.735, 0.43), (0.75, 0.36), (0.67, 0.345))
    mouth = o((0.71, 0.31), (0.60, 0.225), (0.46, 0.215), (0.46, 0.235), (0.59, 0.25), (0.69, 0.325))
    spots = [spot(*q) for q in ((-0.17, 0.24, 0.06, 0.04, 20), (-0.06, 0.18, 0.065, 0.03, -15), (0.07, 0.22, 0.05, 0.045), (0.13, 0.12, 0.065, 0.035, 30), (-0.21, 0.07, 0.06, 0.045, -20), (0.0, 0.05, 0.07, 0.035, 10), (0.24, 0.035, 0.05, 0.03), (-0.08, 0.34, 0.045, 0.03), (0.52, 0.32, 0.018, 0.015), (0.44, 0.30, 0.018, 0.015), (0.57, 0.38, 0.016, 0.014))]
    seam = [LineString(q) for q in ([(-0.13, 0.44), (-0.12, 0.56), (-0.04, 0.70)], [(0.10, 0.52), (0.09, 0.62), (0.12, 0.76)], [(-0.30, 0.31), (0.02, 0.475), (0.29, 0.585), (0.60, 0.615)])]
    seams = scale(shapely.union_all([s.buffer(0.011, 1) for s in seam]), 1.10, 1.28, origin=(0, 0)).intersection(hat)
    eye = spot(0.40, 0.505, 0.035, 0.022, 15)
    badge = spot(0.245, 0.735, 0.055, 0.065, 35)
    return [(INK, face.union(hat).buffer(0.035, 2)), ((238, 238, 232), face), ((176, 30, 38), hat), (INK, shapely.union_all([ear, nose, mouth, eye, seams, *spots]).intersection(face.union(hat))), ((222, 190, 176), badge)]


def flames(street):
    """The outline of the fire on one side of the pylon, drawn to the right."""
    if street:
        p = [(0.30, 5.40), (1.12, 5.40), (1.26, 5.72), (1.29, 6.12), (1.17, 5.95), (1.07, 6.00), (1.02, 6.22), (1.12, 6.52), (0.97, 6.42), (0.89, 6.55), (0.86, 6.85), (0.96, 7.16), (0.94, 7.62), (0.84, 7.38), (0.76, 7.44), (0.73, 7.70), (0.62, 8.08), (0.55, 7.80), (0.30, 7.60)]
    else:
        p = [(0.30, 5.40), (1.05, 5.40), (1.15, 5.72), (1.04, 6.24), (0.97, 6.02), (0.87, 6.12), (0.83, 6.46), (0.92, 6.82), (0.91, 7.30), (0.80, 7.06), (0.73, 7.14), (0.71, 7.44), (0.56, 7.90), (0.50, 7.55), (0.30, 7.35)]
    return blob(p)


def sign(m, f):
    """Six metres of painted steel and neon, alike on both sides but for the dog, which looks to the street on either."""
    at = (PLANE, 0.0, -AXIS)
    flat = dict(mat=PAINT)
    pylon = blob([(-0.61, 5.35), (0.61, 5.35), (0.45, 9.22), (-0.45, 9.22)])
    plate = blob([(-0.53, 5.50), (0.53, 5.50), (0.385, 9.08), (-0.385, 9.08)])
    arc = lambda y, rise=0.24: lambda x: y + rise * (1 - (x / 1.23) ** 2)
    xs = np.linspace(-1.23, 1.23, 13)
    band = blob([*[(x, arc(4.58)(x)) for x in xs], *[(x, arc(5.36)(x)) for x in xs[::-1]]])
    board = blob([(-0.87, 4.04), (0.87, 4.04), (0.80, 4.95), (-0.80, 4.95)])
    fires = shapely.union_all([flames(True), scale(flames(False), -1, 1, origin=(0, 0))]).difference(pylon)
    for right, s in (((0, 0, 1), 1), ((0, 0, -1), -1)):
        way = lambda g: scale(g, s, 1, origin=(0, 0)) if s < 0 else g
        both = lambda d: -d if s > 0 else None  # the edges are drawn once
        sheet(m, pylon, at, right, UP, 0.20, both(0.20), color=INK, **flat)
        sheet(m, plate, at, right, UP, 0.225, color=(184, 185, 184), **flat)
        sheet(m, way(fires), at, right, UP, 0.07, both(0.07), color=(212, 160, 62), **flat)
        painted(m, way(fires.buffer(-0.035)), at, right, 0.10, fire, light=0.0035, **NEON)
        for ch, y, cap in (("F", 8.27, 0.70), ("I", 7.42, 0.72), ("R", 6.55, 0.74), ("E", 5.65, 0.77)):
            g = translate(lettered(ch, cap, "alfa-slab-one", None, wide=0.50 + (8.3 - y) * 0.04), 0, y)
            sheet(m, g, at, right, UP, 0.31, 0.225, side=INK, color=INK, **flat)
            sheet(m, g.buffer(-0.022, join_style="mitre"), at, right, UP, 0.325, color=(142, 30, 42), light=0.008, **NEON)
            tube = g.buffer(-0.058, join_style="mitre").boundary.buffer(0.011, quad_segs=1, join_style="mitre", mitre_limit=2)
            sheet(f, tube, at, right, UP, 0.35, color=(255, 84, 70), light=0.030, **NEON)
        sheet(m, band, at, right, UP, 0.34, 0.20, side=(188, 150, 62), color=(196, 158, 66), **flat)
        sheet(m, band, at, [-k for k in right], UP, -0.20, color=INK, **flat)  # its back, seen past the pylon
        sheet(m, band.buffer(-0.055, join_style="mitre"), at, right, UP, 0.365, color=(178, 28, 34), **flat)
        name = lettered("MUSEUM", 0.50, "anton", None, line=arc(4.72), wide=2.12)
        sheet(f, translate(name, 0.028, -0.028).difference(name), at, right, UP, 0.385, color=INK, **flat)
        sheet(m, name, at, right, UP, 0.39, color=(240, 238, 232), light=0.012, **NEON)
        sheet(m, board, at, right, UP, 0.24, both(0.24), color=INK, **flat)
        for words, y, cap, wide in (("OF", 4.52, 0.17, 0.25), ("MEMPHIS", 4.14, 0.29, 1.36)):
            g = translate(lettered(words, cap, "josefin-sans", 300, wide=wide), 0, y)
            sheet(f, g.buffer(0.004), at, right, UP, 0.275, color=(236, 240, 250), light=0.030, **NEON)
        # Neon runs along the edge of the flames and up through them.
        edge = way(fires.buffer(-0.10)).boundary
        inside = way(shapely.union_all([LineString([(k * (0.70 + 0.05 * j + 0.05 * np.sin(y * 9 + j + k)), y) for y in np.arange(5.55 + 0.25 * j, 6.9 + 0.25 * j, 0.13)]) for k in (-1, 1) for j in range(2)])).intersection(way(fires.buffer(-0.05)))
        painted(f, edge.union(inside).buffer(0.013, quad_segs=1, cap_style="flat", join_style="mitre", mitre_limit=2), at, right, 0.14, lambda y: tuple(min(255.0, c * 1.12 + 26) for c in fire(y)), light=0.022, **NEON)
        # The dog is lit by its neighbours only.
        for k, (color, g) in enumerate(dog()):
            back = both(0.13) if k == 0 else None
            sheet(m if k < 4 else f, way(translate(g, 0.02, 9.22)), at, right, UP, 0.13 + 0.022 * k, back, color=color, mat=LIGHTBOX if k in (1, 2) else PAINT, **({"light": 0.0022, "prog": WITH_LAMPS} if k in (1, 2) else {}))
    blk(m, PLANE - 0.26, PLANE + 0.26, AXIS - 0.52, AXIS + 0.52, 9.10, 9.26, skip="", color=INK, mat=PAINT)
    for y in (8.90, 5.10):
        m.tube([up((PLANE, -57.6), y), up((PLANE, -58.6), y)], [0.055, 0.055], sides=8, **IRON)
        blk(f, PLANE - 0.16, PLANE + 0.16, -57.72, -57.6, y - 0.2, y + 0.2, **IRON)


# The memorial --------------------------------------------------------------------------------------------------------
LEFT = -52.26  # its left end seen from the court; s runs from there along the hall


def relief(b, name, s, y, out, size, count, flat=1.0, inward=0.0):
    """Sets a figure into the wall and leaves away what lies behind its face. flat: how far its depth is pressed."""
    v, n, t, free = figures.carved(name, count)
    v = (v - n * inward) * (1, 1, flat) * size
    n = n * (flat, flat, 1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    p = np.stack([X1 + out + v[:, 2], y + v[:, 1], -LEFT - s - v[:, 0]], 1)
    t = t[(p[t][:, :, 0] > X1 + 0.40).any(1)]
    used, t = np.unique(t, return_inverse=True)
    p, n, free, uv = p[used], np.stack([n[:, 2], n[:, 1], -n[:, 0]], 1)[used], free[used], v[used, :2]
    washed = np.round(np.clip(free * 1.25 - 0.10 + 0.12 * n[:, 1], 0, 1) * 10)[:, None] / 10
    b.add(p, n, t.reshape(-1, 3), ao=np.clip((0.75 + 0.25 * n[:, 1]) * (0.35 + 0.65 * free), 0.25, 1.0), uv=uv, color=np.asarray(CLAY) * (0.52 * (1 - washed) + 0.97 * washed), mat=MATTE)


def memorial(m, f):
    at = (X1, 0.0, -LEFT)
    crest = lambda s: 6.42 + 1.64 * np.clip((7.70 - s) / 6.0, 0, None) ** 3.2
    s = np.linspace(1.70, 7.70, 13)
    face = blob([(0.85, 0.15), (7.70, 0.15), *zip(s[::-1], crest(s[::-1])), (0.85, 7.52)])
    field = blob([(1.14, 0.15), (7.60, 0.15), *zip(s[::-1].clip(1.14, 7.60), crest(s[::-1]) - 0.28), (1.14, crest(1.7) - 0.18)])
    sheet(m, face.difference(field), at, EAST, UP, 0.50, 0.0, **PALE)
    sheet(m, field, at, EAST, UP, 0.42, color=BUFF, mat=BRICK)
    sheet(m, shapely.box(0.45, 0.15, 0.86, 5.52), at, EAST, UP, 0.42, 0.0, **PALE)
    sheet(m, shapely.box(0.0, 0.15, 0.46, 4.84), at, EAST, UP, 0.34, 0.0, **PALE)
    dark = dict(color=(104, 82, 62), mat=MATTE)
    for k in range(8):
        x = 1.90 + 0.727 * k
        sheet(f, shapely.box(x - 0.018, 2.4, x + 0.018, float(crest(x)) - 0.92), at, EAST, UP, 0.446, **dark)
    words = lettered("THE BELL RANG, AND WE ANSWERED...", 0.19, "cabin", 600, line=lambda x: float(crest(x)) - 0.66, start=1.42, wide=5.95)
    sheet(f, words, at, EAST, UP, 0.446, **dark)
    ruins(m, f, at)
    for name, x, y, out, size, flat in (("salute", 2.98, 2.18, 0.58, 1.63, 0.8), ("carried", 3.75, 2.34, 0.60, 1.58, 0.8), ("bearer", 4.58, 2.50, 0.60, 1.63, 0.8), ("nozzle", 5.98, 2.28, 0.54, 1.60, 0.8), ("mourner", 6.42, 1.84, 0.92, 1.72, 0.75)):
        relief(f, name, x, y, out, size, 4200, flat)
        relief(m, name, x, y, out, size, 420, flat, 0.030)
    relief(f, "dropped", 5.12, 2.02, 1.02, 1.72, 500, 0.8)
    # Beside it a pale board that the aerial shows; the photograph has these words at its place, in gold.
    sheet(m, shapely.box(7.95, 1.95, 12.0, 5.45), at, EAST, UP, 0.07, 0.0, color=(214, 206, 190), mat=STONE)
    sheet(f, shapely.box(7.95, 1.95, 12.0, 5.45).difference(shapely.box(8.05, 2.05, 11.9, 5.35)), at, EAST, UP, 0.11, 0.07, color=(182, 172, 154), mat=STONE)
    sheet(f, translate(lettered("IN MEMORIAM", 0.34, "cinzel", 600, wide=3.0), 9.98, 4.62), at, EAST, UP, 0.11, 0.07, color=(176, 136, 52), mat=METAL)


def ruins(m, f, at):
    """What the rescuers stand on: brickwork still standing below, broken pieces, timbers and a length of hose."""
    top = lambda x: np.interp(x, [1.14, 1.8, 2.5, 3.6, 4.6, 5.1, 6.2, 7.1, 7.60], [1.9, 2.4, 2.1, 2.25, 2.45, 1.95, 1.80, 2.1, 1.7])
    dice = np.random.default_rng(11)
    xs = np.linspace(1.14, 7.60, 15)
    for k, front in enumerate((0.62, 0.80, 0.96)):
        jag = (top(xs) - 0.10 - (0.0, 0.52, 1.02)[k] + dice.uniform(-0.12, 0.12, len(xs))).clip(0.35)
        steps = [q for x0, x1, h in zip(xs, xs[1:], jag) for q in ((x0, h), (x1, h))]
        sheet(m, blob([(1.14, 0.15), (7.60, 0.15), *steps[::-1]]), at, EAST, UP, front, front - 0.24, color=np.array(CLAY) * 0.86, mat=MATTE)
    P = lambda x, y, z: (X1 + z, y, -LEFT - x)
    lean = lambda x, y: 0.62 + 0.36 * np.clip((top(x) - y) / 1.1, 0, 1)
    tone = lambda lo=0.84, hi=1.04: np.array(CLAY) * dice.uniform(lo, hi)
    # Courses of the wall that still stands, broken off towards the left.
    stands = lambda x: np.interp(x, [2.9, 3.5, 4.2, 4.9, 5.7, 6.6, 7.6], [0.15, 0.75, 1.42, 1.15, 1.25, 1.02, 1.30])
    for r in range(8):
        y = 0.15 + 0.165 * r
        for x in np.arange(2.9 + 0.215 * (r % 2), 7.45, 0.43):
            if y + 0.16 < stands(x + 0.2) + dice.uniform(-0.12, 0.12):
                z = 1.0 + dice.uniform(-0.02, 0.025)
                f.box(P(min(x + 0.21, 7.4), y + 0.077, z), (0.13, 0.146, 0.41), skip=("-x",), color=tone(), mat=MATTE)
    # Timbers: from, to, width.
    for a, c, w in (((2.15, 1.72), (4.55, 2.44), 0.25), ((1.45, 1.70), (2.85, 1.98), 0.21), ((2.42, 0.82), (3.62, 1.62), 0.24), ((2.60, 0.52), (3.92, 1.36), 0.24), ((1.20, 0.98), (2.35, 0.72), 0.24), ((1.90, 1.38), (2.85, 1.78), 0.17), ((3.62, 1.72), (4.15, 1.25), 0.20),
                    ((1.22, 1.75), (1.75, 2.75), 0.19), ((2.28, 2.02), (2.36, 2.86), 0.17), ((1.30, 2.62), (2.05, 1.95), 0.15), ((6.92, 3.02), (7.22, 1.74), 0.18), ((7.40, 2.72), (6.98, 1.98), 0.14), ((6.45, 2.02), (6.88, 2.36), 0.17), ((6.70, 1.46), (7.48, 1.72), 0.20), ((6.30, 2.24), (6.42, 1.80), 0.18)):
        m.beam(P(*a, lean(*a) + 0.07), P(*c, lean(*c) + 0.05), w, w * 0.8, color=tone(0.90, 1.06), mat=MATTE, caps=True)
    # The ledge the seated one rests on, and loose bricks and splinters.
    for k in range(3):
        m.box(P(6.72 + 0.05 * (k % 2), 1.92 + 0.22 * k, 0.86), (0.62, 0.20, 0.92 - 0.10 * k), skip=("-x",), color=tone(), mat=MATTE)
    for k in range(190):
        x = dice.uniform(1.25, 7.5)
        y = dice.uniform(0.28, float(top(x)))
        if y < stands(x) - 0.05:
            continue
        a, n = dice.normal(0.1, 0.5), dice.uniform(0.10, 0.24)
        z = lean(x, y) + dice.uniform(-0.02, 0.05)
        d = np.array([np.cos(a) * n, np.sin(a) * n])
        f.beam(P(x - d[0], y - d[1], z), P(x + d[0], y + d[1], z + dice.uniform(-0.04, 0.04)), dice.uniform(0.10, 0.20), dice.uniform(0.09, 0.17), color=tone(0.80, 1.06), mat=MATTE, caps=True)
    # The hose, flat and pale, runs down over the wall.
    way = np.array([(4.52, 1.98), (4.50, 1.62), (4.56, 1.32), (4.74, 1.16), (5.05, 1.24), (5.50, 1.30), (5.72, 1.16), (5.88, 0.98), (6.35, 0.96), (6.85, 0.97), (7.10, 0.80), (7.48, 0.62)])
    turn = np.gradient(way, axis=0)
    turn /= np.linalg.norm(turn, axis=1, keepdims=True)
    side_ = np.stack([-turn[:, 1], turn[:, 0]], 1) * 0.075
    z = np.array([0.98, 1.04, 1.08, 1.12, 1.12, 1.12, 1.12, 1.12, 1.12, 1.12, 1.12, 1.10])
    for a, b_ in ((way + side_, way - side_),):
        p = [P(*q, h) for q, h in zip(a, z)] + [P(*q, h) for q, h in zip(b_, z)]
        n = len(way)
        f.flat(p, [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)] + [(i + 1, n + i + 1, n + i, i) for i in range(n - 1)], color=(214, 194, 162), mat=MATTE)


# The court -----------------------------------------------------------------------------------------------------------
def missing():
    """The black flag for prisoners of war and the missing: a head before a watch tower in a white disc."""
    disc = shapely.Point(0.72, 0.50).buffer(0.30, 8)
    head = shapely.union_all([shapely.Point(0.76, 0.52).buffer(0.13, 5), blob([(0.62, 0.24), (0.90, 0.24), (0.84, 0.44), (0.70, 0.44)]), shapely.box(0.50, 0.30, 0.55, 0.70), shapely.box(0.46, 0.60, 0.60, 0.70)])
    return 1.5, [(INK, shapely.box(0, 0, 1.5, 1)), ((228, 228, 224), disc), (INK, head.intersection(disc)), ((228, 228, 224), shapely.box(0.52, 0.06, 0.92, 0.13).union(shapely.box(0.42, 0.87, 1.02, 0.93)))]


def emblem():
    """The museum's own flag, its dog over a red ribbon."""
    ribbon = blob([(0.30, 0.12), (0.80, 0.05), (1.30, 0.12), (1.26, 0.32), (0.80, 0.25), (0.34, 0.32)])
    return 1.6, [((236, 236, 232), shapely.box(0, 0, 1.6, 1)), *[(color, fitted(g, 0.76, 0.33, 0.56)) for color, g in dog()], ((176, 34, 42), ribbon)]


def fence(f, u0, u1, v, y, tall=2.0, bay=2.78, step=0.127):
    """An iron fence with spear points along the street. y(u, v): the ground."""
    n = max(1, round((u1 - u0) / bay))
    line = lambda u, h: up((u, v), y(u, v) + h)
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        g = y(u, v)
        blk(f, u - 0.06, u + 0.06, v - 0.06, v + 0.06, g - 0.2, g + tall + 0.18, **IRON)
        blk(f, u - 0.085, u + 0.085, v - 0.085, v + 0.085, g + tall + 0.18, g + tall + 0.25, skip="", **IRON)
    for h in (0.16, tall - 0.42, tall - 0.18):
        f.beam(line(u0, h), line(u1, h), 0.035, 0.045, **IRON)
    for u in np.arange(u0 + step, u1 - 0.05, step):
        f.tube([line(u, 0.10), line(u, tall - 0.06)], [0.011, 0.011], sides=3, caps=False, **IRON)
        f.tube([line(u, tall - 0.08), line(u, tall - 0.02), line(u, tall + 0.12)], [0.010, 0.026, 0.002], sides=4, caps=False, **IRON)


def pot(m, f, p, y, seed, r=0.36, h=0.62):
    m.lathe([(0.24, 0.0), (0.30, 0.10), (0.38, 0.44), (0.43, 0.46), (0.43, 0.56), (0.36, 0.56), (0.34, 0.46), (0.0, 0.46)], center=up(p, y), sides=12, color=(188, 112, 84), mat=MATTE)
    bush(f, p, y + 0.40, r, h, seed=seed, sprays=int(40 * h))


def yard(m, f):
    # Red brick underfoot, and the walk along the hall.
    us, vs = np.linspace(-28.95, -7.0, 5), np.linspace(-60.2, -38.3, 5)
    tile = lambda i, j: up((us[i], vs[j]), court(us[i], vs[j]) + 0.07)
    paved = dict(color=(184, 154, 136), mat=BRICK)
    m.flat([tile(i, j) for i in range(5) for j in range(5)], [(5 * i + j, 5 * (i + 1) + j, 5 * (i + 1) + j + 1, 5 * i + j + 1) for i in range(4) for j in range(4)], **paved)
    skirt(m, [(us[0], vs[0]), (us[-1], vs[0]), (us[-1], vs[-1])], -1.0, -0.55, **paved)
    m.flat([up((-28.95, -38.3), court(-28.95, -38.3) + 0.07), up((-23.9, -38.3), court(-23.9, -38.3) + 0.07), up((-23.9, -21.0), 0.10), up((-28.95, -21.0), 0.12)], [(0, 1, 2, 3)], **paved)
    blk(m, X1, -28.95, -53.2, -26.6, -0.6, WALK, skip="wb", color=(204, 200, 190), mat=CONCRETE)
    y = lambda u, v: court(u, v) + 0.07
    fence(f, -25.5, -6.6, -55.9, y)
    fence(f, -30.95, -25.5, -55.9, y, bay=1.85)
    fence(f, X1 + 0.1, -24.0, -26.3, lambda u, v: 0.03, tall=1.9, bay=2.3)
    # Flags on the posts, and a red banner beside the gate.
    for k, design in enumerate((united_states(fine=False), missing(), emblem(), united_states(fine=False))):
        p = (-25.5 + 2.7 * k, -55.9)
        g = y(*p)
        f.tube([up(p, g + 2.1), up(p, g + 4.25)], [0.018, 0.014], sides=5, **IRON)
        fly(f, design, hung(p, g + 4.2, 1.42, 0.88, 0.35, wave=0.07, phase=1.7 * k), columns=8)
    sheet(f, shapely.box(0.12, 0.62, 2.2, 1.78), up((-25.5, -55.9), y(-25.5, -55.9)), (1, 0, 0), UP, 0.05, 0.03, color=(176, 48, 46), mat=PAINT)
    sheet(f, shapely.box(0.12, 0.62, 2.2, 0.86), up((-25.5, -55.9), y(-25.5, -55.9)), (1, 0, 0), UP, 0.065, color=(44, 40, 42), mat=PAINT)
    for k, p in enumerate(((-29.9, -52.7), (-29.6, -39.6), (-29.6, -36.2))):
        pot(m, f, p, WALK, 40 + k, *((0.62, 1.95) if k == 0 else ()))
    # A low planter before the tower.
    bed = rect(-34.3, -60.3, -29.9, -58.2)
    for i in range(4):
        wall(m, *side(bed, i), -1.0, 0.14, color=(190, 186, 176), mat=CONCRETE)
    cap(m, bed, 0.14, 0.24, color=(200, 196, 186), mat=CONCRETE)
    lid(m, grow(bed, -0.24), 0.05, color=(74, 62, 50))
    for k, u in enumerate((-33.4, -32.3, -31.6, -30.7)):
        bush(f, (u, -59.3 + 0.25 * (k % 2)), -0.02, 0.44, 0.52, seed=60 + k, sprays=24)
    # Red canvas: a tall half pyramid over the way in, a pitched roof across to the engine house.
    a, b_, c, e, peak = (X1, -32.65, 2.58), (-28.05, -32.65, 2.58), (-28.05, -30.55, 2.58), (X1, -30.55, 2.58), (X1, -31.6, 8.6)
    for tri in ((a, b_, peak), (b_, c, peak), (c, e, peak)):
        m.flat([up(p[:2], p[2]) for p in tri], [(0, 1, 2), (2, 1, 0)], color=CANVAS)
    out = np.array([0.0, 6.02, 0.0]) + np.array([0, 0, -1.05])  # up the street side, which leans to the wall's middle
    for words, h, cap_ in (("MUSEUM", 0.84, 0.36), ("ENTRANCE", 0.40, 0.31)):
        wide = 2.65 * (1 - (h + cap_) / 6.1) - 0.24
        sheet(f, translate(lettered(words, cap_, "cinzel", 800, wide=wide), 0.10 + wide / 2, h), up(a[:2], a[2]), (1, 0, 0), out, 0.03, color=(238, 234, 226), mat=PAINT)
    for lo, hi in ((-25.95, -23.75), (-21.55, -23.75)):
        m.flat([up((X1, lo), 2.95), up((-23.9, lo), 2.95), up((-23.9, hi), 3.85), up((X1, hi), 3.85)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(184, 66, 72))
        m.flat([up((X1, lo), 2.52), up((-23.9, lo), 2.52), up((-23.9, lo), 2.95), up((X1, lo), 2.95)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=VALANCE)
    for p in ((-29.7, -25.85), (-27.0, -25.85), (-24.3, -25.85), (-29.7, -21.65), (-24.3, -21.65)):
        blk(m, p[0] - 0.05, p[0] + 0.05, p[1] - 0.05, p[1] + 0.05, 0.0, 2.95, skip="tb", **IRON)
    sheet(f, shapely.box(-0.21, -0.21, 0.21, 0.21), (-23.9 + 0.47, 1.85, 38.0), (1, 0, 0), UP, 0.215, 0.18, color=INK, mat=PAINT)
    for words, h in (("BELZ", 0.03), ("PLAZA", -0.12)):
        sheet(f, translate(lettered(words, 0.085, "cinzel", 600), 0, h), (-23.9 + 0.47, 1.85, 38.0), (1, 0, 0), UP, 0.235, color=(226, 222, 210), mat=PAINT)


def museum(m, f):
    """The halls next door that hold the rest of the Fire Museum, and all that stands in its court."""
    hall(m, f)
    tower(m, f)
    sign(m, f)
    memorial(m, f)
    yard(m, f)
