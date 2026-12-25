"""Cannon Center for the Performing Arts, 2003, by LMN with Williamson Pounders and Pickering: the southern half of the
convention block, drawn in the axes and heights of convention.py.

Masses, roof levels and the fall of the auditorium roof come from the 2017 lidar, the stone piers of the south front, the
white bowed front on Main Street and the glass room on two columns from street photographs of May 2026.
"""
import mapbox_earcut as earcut
import numpy as np
import shapely
from shapely.geometry import Point, Polygon

from .convention import clad, letters
from .kit import *

STONE_TAN, SHELL, BRICK_RED = (204, 178, 136), (190, 191, 187), (138, 96, 84)
ROOF_WHITE, FASCIA = (216, 214, 208), (208, 208, 204)
WING, HOUSE, RING, BALLROOM, ARCADE = 14.5, 13.7, 18.05, 22.3, 6.4  # roof levels
SHELF = 2.12  # from shelf to shelf between the stone piers
DARK = dict(frame=(70, 74, 78), glass=(30, 38, 42), bar=0.05, recess=0.08)


def bow(v, out=0.0):
    """The front of the ballroom on Main Street, an arc of 63 metres radius."""
    return 10.4 + np.sqrt(63.0**2 - (np.asarray(v, float) + 92.2) ** 2) + out


def ballroom(b, fine):
    """White metal bowed out over a glass foyer, a deep splayed window cut into it."""
    v = np.linspace(-113.4, -71.2, 23)
    cut = (v > -88.0) & (v < -77.0)
    pts = [np.array((bow(k), k)) for k in v]
    for i in range(len(v) - 1):
        p, q = pts[i], pts[i + 1]
        open_ = cut[i] and cut[i + 1]
        if open_:
            clad(b, p, q, 5.9, 8.0, w=1.1, color=SHELL)
            clad(b, p, q, 20.8, BALLROOM, w=1.1, color=SHELL)
        else:
            clad(b, p, q, 5.9, BALLROOM, w=1.1, color=SHELL)
    inner = np.flatnonzero(cut)
    s, n = pts[inner[0]], pts[inner[-1]]
    deep = n + np.array((-3.6, 0.0))
    turn = deep + (s - deep) * 0.24
    slot = b.glazing(1.25, 12.8, 1.2, 12.6, mull=(0, 3.2), mirror=0.5, blinds=0.0, level=0.012, use=CIVIC, frame=(150, 158, 160), glass=(60, 88, 100), bar=0.05, recess=0.05)
    clad(b, s, turn, 8.0, 20.8, w=1.4, color=(150, 151, 148), ao=0.8)
    face(b, turn, deep, 8.0, 20.8, part=slot, cols=2, rows=1, color=(150, 156, 158), mat=PAINT)
    face(b, deep, n, 8.0, 20.8, color=(150, 151, 148), mat=PAINT, ao=0.7)
    rim = Polygon([s, *[pts[i] for i in inner], deep])
    under(b, rim, 20.8, color=(104, 106, 106), mat=PAINT, ao=0.6)
    floor(b, rim, 8.0, color=(170, 172, 170), mat=PAINT)

    ring_ = [(-2.7, -71.2), (-2.7, -113.4), *pts]
    walls(b, [(-2.7, -113.4), (pts[0][0], -113.4), (pts[-1][0], -71.2), (-2.7, -71.2)], WING - 0.5, BALLROOM, skip=(1,), color=(206, 206, 202), mat=PAINT)
    face(b, (61.0, -113.4), (pts[0][0], -113.4), 5.9, WING - 0.5, color=(206, 206, 202), mat=PAINT)
    flat_roof(b, ring_, BALLROOM - 0.4, parapet=0.4, color=ROOF_WHITE, wall=(206, 206, 202), wall_mat=PAINT, coping=(190, 192, 192))
    # white band over the doors, carrying the name
    lip = [np.array((bow(k, 0.75), k)) for k in v]
    for p, q in zip(lip, lip[1:]):
        clad(b, p, q, 5.9, 7.5, w=1.1, h=1.6, color=FASCIA)
    brim = Polygon([*lip, *pts[::-1]])
    floor(b, brim, 7.5, color=FASCIA, mat=PAINT)
    foyer = 63.6
    soffit = Polygon([*lip, (foyer, -71.2), (foyer, -113.4)])
    under(b, soffit, 5.9, color=(196, 196, 190), mat=PAINT, ao=0.55, light=0.0007, prog=WITH_POWER)
    for u in np.arange(foyer + 1.6, foyer + 14, 3.2):  # downlights
        for k in np.arange(-111.3, -72, 3.8):
            if soffit.buffer(-0.6).contains(Point(u, k)):
                under(b, Point(u, k).buffer(0.19, quad_segs=3), 5.88, color=(255, 230, 196), mat=LAMP, light=2.4)
    glass_hall(b, (foyer, -113.4), (foyer, -71.2), -0.3, 5.9, (1.6, 2.8), 0.024, (120, 122, 122), mirror=0.25, cool=0.6, **DARK)
    for k in np.linspace(-110.0, -74.5, 5):
        b.lathe([(0.52, -0.3), (0.52, 5.9)], (bow(k, -0.9), 0, -k), sides=16, color=(176, 176, 174), mat=PAINT, ao=0.8)
    kw = dict(color=(150, 152, 154), mat=METAL)
    for g in word("THE CANNON CENTER", "barlow", 500, 0.0, 15.0, 0.0, 0.74):
        x = g.centroid.x
        p, q = (np.array((bow(-105.3 + x + k, 0.62), -105.3 + x + k)) for k in (-0.4, 0.4))
        r = (q - p) / np.linalg.norm(q - p)
        sheet(fine, shapely.affinity.translate(g, -x, 0).simplify(0.01), up((p + q) / 2, 7.55), (r[0], 0, -r[1]), (0, 1, 0), 0.06, back=-0.06, **kw)


def plant_court(b):
    """Air handlers between the ballroom and the hall."""
    ring_ = rect(12.5, -123.4, 61.0, -113.4)
    floor(b, Polygon(ring_), RING, color=(168, 164, 156), mat=MATTE, ao=0.85)
    for u, v, w, d, h in ((18, -118, 5, 4.5, 2.4), (25.6, -118.4, 6.4, 5.4, 3.2), (33, -117.6, 5.2, 4, 2.2), (41.6, -118.6, 7.4, 4.6, 2.8), (50, -118, 5.2, 5, 2.4)):
        b.box((u, RING + h / 2, -v), (w, h, d), color=(182, 184, 184), mat=PAINT)
        b.lathe([(0.9, RING + h), (0.9, RING + h + 0.35), (0.0, RING + h + 0.3)], (u, 0, -v), sides=12, color=(90, 94, 98), mat=PAINT)


def auditorium(b, fine):
    """The hall itself: ribbed white metal under one tilted plane, brick below the lower roof."""
    high = lambda v: 34.1 + 0.1347 * (np.asarray(v) + 124.6)
    u = np.linspace(16.0, 57.0, 9)
    south = [np.array((k, -180.0 - 4.0 * (1 - ((k - 36.5) / 20.5) ** 2))) for k in u]
    ring_ = [*south, np.array((57.0, -123.4)), np.array((16.0, -123.4))]
    rib = dict(color=(212, 212, 208), mat=CORRUGATED)
    for p, q in zip(ring_, ring_[1:] + ring_[:1]):
        long = np.linalg.norm(q - p)
        quad(b, [up(p, RING - 0.3), up(q, RING - 0.3), up(q, high(q[1])), up(p, high(p[1]))], uv=[(0, 0), (long * 0.45, 0), (long * 0.45, 9), (0, 9)], **rib)
    top = Polygon(ring_)
    # ribs run down the slope
    flat = np.asarray(top.exterior.coords)[:-1]
    k = earcut.triangulate_float64(flat, np.array([len(flat)], np.uint32)).reshape(-1, 3)
    n = np.array((0, 1, 0.1347)) / np.hypot(1, 0.1347)
    b.add([up(p, high(p[1])) for p in flat], np.tile(n, (len(flat), 1)), k if _ccw(flat, k[0]) else k[:, ::-1], uv=np.stack([flat[:, 0] * 0.45 + 20, flat[:, 1] + 200], 1), color=ROOF_WHITE, mat=CORRUGATED)
    for p, q in zip(ring_, ring_[1:] + ring_[:1]):
        b.beam(up(p, high(p[1])), up(q, high(q[1])), 0.4, 0.45, color=(204, 206, 204), mat=PAINT)
    # lower roof on both sides
    for x0, x1 in ((12.5, 16.0), (57.0, 61.0)):
        floor(b, shapely.box(x0, -174.0, x1, -123.4), RING, color=ROOF_WHITE, mat=MATTE)
    brick = dict(color=BRICK_RED, mat=BRICK)
    face(b, (61.0, -188.0), (61.0, -113.4), ARCADE - 0.6, RING, **brick)
    face(b, (12.5, -113.4), (12.5, -174.0), HOUSE - 0.5, RING, color=(206, 206, 202), mat=PAINT)


def _ccw(p, t):
    a, c, d = p[t[0]], p[t[1]], p[t[2]]
    return (c[0] - a[0]) * (d[1] - a[1]) - (c[1] - a[1]) * (d[0] - a[0]) > 0


def arcade(b, fine):
    """Glazed walk along Main Street and the round canopy at the corner of Poplar."""
    glass_hall(b, (66.2, -174.0), (66.2, -113.4), -0.3, 5.3, (1.6, 2.7), 0.022, (128, 130, 128), mirror=0.25, cool=0.6, **DARK)
    plate = [(61.0, -174.0), (67.5, -174.0), (67.5, -113.4), (61.0, -113.4)]
    slab(b, plate, 5.3, ARCADE, bottom=True, color=FASCIA, mat=PAINT)
    for v in np.arange(-171, -114, 7.0):
        b.lathe([(0.3, -0.3), (0.3, 5.3)], (66.9, 0, -v), sides=12, color=(186, 186, 182), mat=PAINT)
    edge = [(61.0, -192.0), (64.0, -191.6), (66.6, -189.4), (68.4, -185.6), (69.2, -181.0), (68.8, -176.6), (67.5, -174.0), (61.0, -174.0)]
    slab(b, edge, 3.9, 4.62, bottom=True, color=(176, 178, 178), mat=PAINT, ao=0.9)
    under(b, Polygon(edge).buffer(-0.3), 3.88, color=(214, 212, 204), mat=PAINT, light=0.0008, prog=WITH_POWER)
    for u, v in ((62.8, -189.4), (62.8, -185.2), (62.8, -181.0), (62.8, -176.8), (65.8, -187.0), (66.2, -183.0), (66.2, -178.8)):  # downlights
        under(b, Point(u, v).buffer(0.19, quad_segs=3), 3.86, color=(255, 226, 186), mat=LAMP, light=2.4)
    for u, v in ((66.6, -186.6), (67.6, -178.4)):
        b.lathe([(0.26, -0.3), (0.26, 3.9)], (u, 0, -v), sides=12, color=(186, 186, 182), mat=PAINT)
    glass_hall(b, (61.0, -188.3), (61.0, -174.0), -0.5, ARCADE - 0.6, (1.6, 2.4), 0.026, (128, 130, 128), mirror=0.2, cool=0.6, **DARK)
    glass_hall(b, (61.0, -174.0), (66.2, -174.0), -0.5, 5.3, (1.6, 2.4), 0.026, (128, 130, 128), mirror=0.2, cool=0.6, **DARK)
    # screen on two posts at the corner
    for u in (67.4, 71.4):
        b.box((u, 3.2, 193.6), (0.3, 7.0, 0.3), color=(70, 74, 78), mat=PAINT)
    b.box((69.4, 6.3, 193.6), (5.4, 2.9, 0.5), color=(34, 36, 40), mat=PAINT)
    for z, nz in ((193.88, 1), (193.32, -1)):
        x = (66.9, 71.9) if nz > 0 else (71.9, 66.9)
        quad(b, [(x[0], 5.05, z), (x[1], 5.05, z), (x[1], 7.55, z), (x[0], 7.55, z)], uv=[(0, 0), (5, 0), (5, 2.5), (0, 2.5)], color=(120, 120, 120), mat=SCREEN, light=0.35, prog=WITH_POWER)


def stone(b, fine, p, q, y0, y1, hole=None):
    """Tan cast stone: a deep joint at every shelf of the windows, finer ones between them, two upright ones on a broad face.

    hole: an opening (along from p, height) that niche() lines.
    """
    p, q = np.asarray(p, float), np.asarray(q, float)
    long = np.linalg.norm(q - p)
    r = (q - p) / long
    shape = shapely.box(0, y0, long, y1)
    shape = shape.difference(hole) if hole is not None else shape
    lay = dict(right=(r[0], 0, -r[1]), upward=(0, 1, 0))
    uv = lambda s: np.stack([0.4 + 2.8 * s[:, 0] / long, (s[:, 1] - 4.0) * 2.4 / SHELF + 24.0], 1)
    sheet(b, shape, up(p, 0), uv=uv, color=STONE_TAN, mat=CONCRETE, **lay)
    lines = [shapely.box(0, y + d - h, long, y + d + h) for y in np.arange(4.0 - 2 * SHELF, y1, SHELF) for d, h in ((0.0, 0.022), (0.36, 0.009), (1.24, 0.009))]
    if long > 3:
        lines += [shapely.box(x - 0.009, y0, x + 0.009, y1) for x in (1.05, long - 1.05)]
    sheet(fine, shapely.union_all(lines).intersection(shape), up(p, 0), front=0.012, color=(122, 100, 72), mat=MATTE, **lay)


def niche(b, u0, u1, y0, y1, v, deep=1.3):
    """The hollow in a pier with a white column in it."""
    kw = dict(color=STONE_TAN, mat=MATTE, ao=0.65)
    face(b, (u0, v), (u0, v + deep), y0, y1, **kw)
    face(b, (u1, v + deep), (u1, v), y0, y1, **kw)
    face(b, (u0, v + deep), (u1, v + deep), y0, y1, color=(58, 62, 64), mat=PAINT, ao=0.6)
    floor(b, shapely.box(u0, v, u1, v + deep), y0, **kw)
    under(b, shapely.box(u0, v, u1, v + deep), y1, **kw)
    b.lathe([(0.42, y0), (0.42, y1)], ((u0 + u1) / 2, 0, -v - 0.55), sides=14, color=(200, 200, 196), mat=PAINT, ao=0.75)


def south_front(b, fine):
    """Poplar Avenue: tall stone piers, glass with grey shelves between them, a white roof lifting over a glass clerestory."""
    wall_, front, head = -188.3, -189.9, 12.6
    bay = b.glazing(1.25, 2.12, 1.2, 2.0, mirror=0.35, blinds=0.15, level=0.014, cool=0.4, use=CIVIC, **DARK)
    tall = b.glazing(1.25, 3.0, 1.2, 2.95, mirror=0.3, blinds=0.0, level=0.018, cool=0.3, use=CIVIC, **DARK)
    band_ = b.glazing(1.45, 5.6, 1.4, 5.4, mirror=0.4, blinds=0.0, level=0.016, cool=0.2, use=CIVIC, **DARK)
    x = [5.8, 14.2, 22.6, 31.0, 39.4, 47.8]
    piers_ = [(k, k + 4.7) for k in x] + [(56.2, 61.0)]
    for i, (u0, u1) in enumerate(piers_):
        hollow = None if i in (0, 6) else (1.35, 3.15)
        stone(b, fine, (u0, front), (u1, front), -0.5, head, hollow and shapely.box(hollow[0], 1.0, hollow[1], 4.3))
        if hollow:
            niche(b, u0 + hollow[0], u0 + hollow[1], 1.0, 4.3, front)
        stone(b, fine, (u1, front), (u1, wall_), -0.5, head)
        stone(b, fine, (u0, wall_ + (4.0 if i == 0 else 0)), (u0, front), -0.5, head)
        quad(b, [up((u0, front), head), up((u1, front), head), up((u1, wall_ + 1.2), head), up((u0, wall_ + 1.2), head)], color=(206, 182, 146), mat=MATTE)
        fine.box(((u0 + u1) / 2 - 0.2, 5.5, -front + 0.14), (0.24, 0.42, 0.28), color=(120, 122, 120), mat=PAINT)
        fine.box(((u0 + u1) / 2 - 0.2, 5.72, -front + 0.14), (0.2, 0.03, 0.22), color=(255, 226, 180), mat=LAMP, light=0.8, prog=WITH_POWER)
        c = (u0 + u1) / 2
        b.lathe([(0.45, head), (0.45, 19.2)], (c, 0, -wall_ - 0.4), sides=16, color=(226, 226, 222), mat=PAINT)
    for (_, u0), (u1, _) in zip(piers_, piers_[1:]):
        face(b, (u0, wall_), (u1, wall_), 1.0, 4.0, part=tall, cols=3, rows=1, color=(120, 122, 122), mat=PAINT)
        face(b, (u0, wall_), (u1, wall_), 4.0, 12.5, part=bay, cols=3, rows=4, color=(120, 122, 122), mat=PAINT)
        face(b, (u0, wall_ - 0.1), (u1, wall_ - 0.1), -0.5, 1.0, color=(150, 152, 150), mat=PAINT)
        for y in 4.0 + SHELF * np.arange(4):
            b.box(((u0 + u1) / 2, y, -wall_ + 0.5), (u1 - u0, 0.14, 1.1), color=(118, 120, 118), mat=PAINT)
        b.box(((u0 + u1) / 2, 12.25, -wall_ + 0.6), (u1 - u0, 0.7, 1.2), color=(168, 170, 168), mat=PAINT)
    # clerestory and the corner towards the glass room
    back = wall_ + 1.0
    face(b, (5.5, back), (61.0, back), head, 18.9, part=band_, rows=1, color=(130, 132, 132), mat=PAINT)
    face(b, (5.5, -174.0), (5.5, back), -0.5, 18.6, part=b.glazing(1.45, 3.2, 1.4, 3.1, mirror=0.35, blinds=0.0, level=0.016, cool=0.2, use=CIVIC, **DARK), color=(120, 122, 122), mat=PAINT)
    # roof: level towards the street, falling back to the hall, a bright edge all round
    y_in, y_out = 18.25, 19.75
    f, r, w, e = -192.9, -174.0, 2.6, 61.8
    fall = lambda p: y_in + (y_out - y_in) * (r - p[1]) / (r - f)
    top = [(w, f), (e, f), (e, r), (w + 2.9, r)]
    for part_ in shapely.get_parts(Polygon(top).difference(Polygon([(16, -174), (16, -180), *[(k, -180.0 - 4.0 * (1 - ((k - 36.5) / 20.5) ** 2)) for k in np.linspace(16, 57, 9)], (57, -174)]))):
        ring_ = ccw(part_)
        t = earcut.triangulate_float64(ring_, np.array([len(ring_)], np.uint32)).reshape(-1, 3)
        t = t if _ccw(ring_, t[0]) else t[:, ::-1]
        b.add([up(p, fall(p)) for p in ring_], np.tile([0, 1, 0], (len(ring_), 1)), t, color=ROOF_WHITE, mat=MATTE)
    lower = [(w, f), (e, f), (e, back), (w + 2.9, back), (w + 2.9, r)]
    p = np.array(lower)
    ring_ = p[::-1]
    t = earcut.triangulate_float64(ring_, np.array([len(ring_)], np.uint32)).reshape(-1, 3)
    t = t if not _ccw(ring_, t[0]) else t[:, ::-1]
    b.add([up(q, fall(q) - 0.95) for q in ring_], np.tile([0, -1, 0], (len(ring_), 1)), t, color=(214, 212, 206), mat=PAINT, ao=0.75, light=0.0014, prog=WITH_POWER)
    for p, q in (((w, f), (e, f)), ((e, f), (e, r)), ((w + 2.9, r), (w, f))):
        o0, o1 = np.array(p), np.array(q)
        long = np.linalg.norm(o1 - o0)
        quad(b, [up(o0, fall(o0) - 0.95), up(o1, fall(o1) - 0.95), up(o1, fall(o1)), up(o0, fall(o0))], uv=[(0, 0), (long * 0.4, 0), (long * 0.4, 2.6), (0, 2.6)], color=FASCIA, mat=CLADDING)
    sign = (56.4, front), (1, 0)
    letters(b, "THE CANNON CENTER", sign, 11.2, 11.7, 0.2, 4.4, font="barlow", weight=600, depth=0.14, color=(120, 122, 124), mat=METAL)


def west_wing(b, fine):
    """Tan wall and white roof edge along Front Street, a prow at its south end, the brick block with the name, the glass room."""
    pane = b.glazing(1.7, 2.1, 1.64, 2.0, mirror=0.35, blinds=0.1, level=0.012, use=CIVIC, **DARK)
    x, end = -20.3, -131.0
    holes = [shapely.box(s, 0.6, s + 4.2, 3.6) for s in (8.0, 20.0, 32.0, 44.0)]
    cut_wall(b, (x, -73.2), (x, end), -0.5, 10.4, holes, depth=1.6, behind=dict(part=b.glazing(1.4, 3.0, 1.35, 2.9, mirror=0.2, blinds=0.0, level=0.014, use=CIVIC, **DARK), color=(90, 92, 92), mat=PAINT), color=STONE_TAN, mat=CONCRETE)
    face(b, (x, -73.2), (x, end), 10.4, 12.6, part=pane, color=(150, 150, 146), mat=PAINT)
    stone(b, fine, (x, end), (-8.8, end), -0.5, 10.4)
    face(b, (x, end), (-8.8, end), 10.4, 12.6, part=pane, color=(150, 150, 146), mat=PAINT)
    roof = [(-21.3, -139.8), (-8.8, -140.6), (-8.8, -125.0), (12.5, -125.0), (12.5, -113.4), (-2.7, -113.4), (-2.7, -73.2), (-21.3, -73.2)]
    floor(b, Polygon(roof), WING, color=ROOF_WHITE, mat=MATTE)
    for p, q in ((roof[7], roof[0]), (roof[0], roof[1]), (roof[1], roof[2])):
        clad(b, p, q, 12.6, WING, w=2.4, h=1.9, color=FASCIA)
    under(b, Polygon([(-21.3, -139.8), (-8.8, -140.6), (-8.8, end), (x, end), (x, -73.2), (-21.3, -73.2)]), 12.6, color=(206, 204, 198), mat=PAINT, ao=0.6, light=0.0012, prog=WITH_POWER)
    b.lathe([(0.45, -0.5), (0.45, 12.6)], (-18.6, 0, 138.0), sides=16, color=(214, 214, 210), mat=PAINT)

    # the lower roof and what stands west of the hall
    floor(b, Polygon([(-8.8, -174.0), (12.5, -174.0), (12.5, -125.0), (-8.8, -125.0)]), HOUSE, color=ROOF_WHITE, mat=MATTE)
    face(b, (-8.8, -125.0), (12.5, -125.0), HOUSE, WING, color=FASCIA, mat=PAINT)
    brick = dict(color=BRICK_RED, mat=BRICK)
    face(b, (-8.8, -140.6), (-8.8, -155.6), -0.5, HOUSE, **brick)
    face(b, (-8.8, -131.0), (-8.8, -140.6), -0.5, HOUSE, **brick)
    block = [(-16.0, -175.6), (-8.8, -175.6), (-8.8, -155.6), (-16.0, -155.6)]
    walls(b, block, -0.5, HOUSE + 0.3, skip=(1,), **brick)
    face(b, (-8.8, -175.6), (-8.8, -174.0), -0.5, HOUSE + 0.3, **brick)
    flat_roof(b, block, HOUSE, parapet=0.35, color=ROOF_WHITE, wall=BRICK_RED, wall_mat=BRICK, coping=(150, 120, 110))
    bay = b.glazing(1.7, 3.4, 1.65, 3.3, mirror=0.4, blinds=0.0, level=0.014, use=CIVIC, frame=(96, 106, 106), glass=(48, 72, 72), bar=0.06, recess=0.05)
    b.box((-14.0, 5.4, 176.2), (3.6, 7.6, 1.4), color=(130, 138, 138), mat=PAINT)
    face(b, (-15.7, -176.95), (-12.3, -176.95), 1.8, 9.0, part=bay, cols=2, rows=2, color=(130, 138, 138), mat=PAINT)
    letters(fine, "THE CANNON CENTER", ((-16.0, -155.6), (0, -1)), 11.0, 11.8, 2.4, 17.4, font="barlow", weight=600, depth=0.22, color=(202, 204, 204), mat=METAL)

    # glass room over the entrance
    room = [(-6.6, -186.6), (5.5, -186.6), (5.5, -174.0), (-6.6, -174.0)]
    glass = b.glazing(1.73, 6.5, 1.67, 6.4, lift=0.0, mull=(0, 2.15), mirror=0.45, blinds=0.65, level=0.013, cool=0.1, use=CIVIC, frame=(70, 78, 80), glass=(56, 84, 84), bar=0.07, recess=0.06)
    walls(b, room, 7.4, 13.9, part=glass, skip=(1, 2), color=(80, 88, 90), mat=PAINT)
    slab(b, room, 13.9, 14.05, color=(196, 198, 196), mat=PAINT)
    under(b, Polygon(room), 7.4, color=(210, 206, 198), mat=PAINT, ao=0.6, light=0.006, prog=WITH_POWER)
    for u in (-4.6, 3.6):
        b.lathe([(0.62, 0.0), (0.62, 7.4)], (u, 0, 184.6), sides=18, color=(214, 212, 206), mat=PAINT)
    glass_hall(b, (-8.8, -174.0), (5.5, -174.0), 0.8, 7.4, (1.45, 2.4), 0.022, (96, 98, 98), mirror=0.2, cool=0.6, **DARK)
    b.box((-1.0, 1.0, 188.4), (12.5, 1.0, 0.5), yaw=0.06, color=(214, 186, 134), mat=CONCRETE)
    for u in np.arange(-26, 4, 2.6):
        fine.lathe([(0.08, 0.6), (0.08, 1.75), (0.0, 1.78)], (u, 0, 190.6 + 0.02 * u), sides=8, color=(190, 192, 194), mat=METAL)


def sculpture(b, fine):
    """The steel canopy on the corner of Front and Poplar: mirrored sheets rising to a cowl, a lattice of rods round them.

    Its rim and its height follow the lidar points (steel sheets returned few), the shape between them is a photograph's.
    """
    c, s = np.cos(np.radians(-18.2)), np.sin(np.radians(-18.2))
    to = lambda e, n: np.array([(e - 818.7) * c + (n - 791.7) * s, -(e - 818.7) * s + (n - 791.7) * c])
    rim = [(733.4, 622.0, 3.6), (735.0, 626.4, 3.8), (739.6, 628.4, 4.4), (744.6, 627.6, 5.0), (749.4, 628.0, 6.4), (753.6, 628.0, 7.0), (756.8, 625.6, 7.0), (755.6, 621.6, 6.8),
           (753.4, 619.0, 6.6), (749.4, 620.2, 6.2), (745.4, 620.8, 5.2), (742.6, 617.4, 4.0), (739.6, 616.2, 3.6), (735.6, 618.4, 3.5)]
    top = np.array((743.2, 622.4))
    a = np.array([[*to(e, n), h] for e, n, h in rim])
    m = len(a)
    k = 3  # points between two of the rim
    ring_ = []
    for i in range(m):
        p0, p1, p2, p3 = (a[(i + j) % m] for j in (-1, 0, 1, 2))
        for t in np.arange(k) / k:
            ring_.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t**3))
    ring_ = np.array(ring_)
    n = len(ring_)
    mid = to(*top)
    levels = np.linspace(0, 1, 9)
    grid = np.zeros((len(levels), n, 3))
    for j, t in enumerate(levels):  # 0 the rim, 1 the throat of the cowl
        r = (1 - t) ** 1.35 * 0.93 + 0.07
        plan = mid + (ring_[:, :2] - mid) * r
        h = ring_[:, 2] + (10.8 - ring_[:, 2]) * t**2.6 + 0.9 * np.sin(np.pi * min(1.0, t * 1.6)) * (t < 0.62)
        grid[j] = np.stack([plan[:, 0], h, -plan[:, 1]], 1)
    skin_from = 3
    for j in range(skin_from, len(levels) - 1):
        for i in range(n):
            q = [grid[j, (i + 1) % n], grid[j, i], grid[j + 1, i], grid[j + 1, (i + 1) % n]]
            if np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0]))[1] < 0:
                q = q[::-1]
            kw = dict(uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            quad(b, q, color=(212, 216, 220), mat=METAL, **kw)
            quad(b, [np.subtract(p, (0, 0.05, 0)) for p in q[::-1]], color=(150, 146, 138), mat=METAL, ao=0.6, **kw)
    rod = dict(color=(122, 114, 104), mat=METAL)
    for j in range(0, skin_from + 1):
        loop = [tuple(p) for p in grid[j]] + [tuple(grid[j, 0])]
        (b if j == 0 else fine).tube(loop, 0.05 if j == 0 else 0.022, sides=4, smooth=False, **rod)
    for i in range(0, n):
        fine.tube([tuple(grid[j, i]) for j in range(0, skin_from + 1)], 0.022, sides=4, smooth=False, **rod)
    # three trunks of the same lattice down to the pavement
    for e, w, foot, spread in ((750.8, 622.6, 0.9, 2.6), (738.0, 621.6, 0.8, 2.2), (744.4, 625.6, 0.7, 2.0)):
        p = to(e, w)
        near = np.argmin(np.linalg.norm(ring_[:, :2] - p, axis=1))
        h1 = ring_[near, 2] + 0.4
        q = 14
        ang = np.arange(q) / q * 2 * np.pi
        rows = [(foot + (spread - foot) * t**2.4, 0.6 + (h1 - 0.6) * t) for t in np.linspace(0, 1, 7)]
        for x in ang:
            fine.tube([(p[0] + np.cos(x + 0.25 * i) * r, y, -p[1] + np.sin(x + 0.25 * i) * r) for i, (r, y) in enumerate(rows)], 0.024, sides=4, smooth=False, **rod)
        for r, y in rows:
            fine.tube([(p[0] + np.cos(x) * r, y, -p[1] + np.sin(x) * r) for x in [*ang, 0.0]], 0.022, sides=4, smooth=False, **rod)
        b.lathe([(r * 0.62, y) for r, y in rows], (p[0], 0, -p[1]), sides=12, color=(196, 198, 200), mat=METAL)


def build():
    b, fine = MeshBuilder("cannon"), MeshBuilder("cannon-fine")
    b.ground = fine.ground = 1.0
    ballroom(b, fine)
    plant_court(b)
    auditorium(b, fine)
    arcade(b, fine)
    south_front(b, fine)
    west_wing(b, fine)
    sculpture(b, fine)
    return b, fine
