"""Smaller things on Mud Island: the MEMPHIS letters, the kiosk by the Gulf pool, the emblem in the lawn, the ring of flags
at the southern point, a stone frame on the pool terrace and the landing building above the marina.

Plan points are (east, north) from the June 2025 imagery, heights from the 2017 lidar unless a comment says otherwise.
"""
import numpy as np
import shapely
from shapely.geometry import Polygon

from . import emblem
from .kit import *
from .plants import leafy, mound
from .skin import lay

Y = lambda z: z - NAVD
PALE = (206, 192, 168)

# Plans, for pointing at things and for taking the plain city buildings away
SIGN = [(104.6, 45), (106.4, 45), (106.4, 62), (104.6, 62)]
KIOSK = [(60.5, 129), (66, 135), (83, 132), (86, 126), (80, 109), (73, 108.5)]
LANDING = [(192, 612), (206, 627), (222, 622.6), (239, 591), (234, 570.5), (221.6, 565), (204.6, 587.8)]


def curve(points, n=5):
    """A smooth closed outline: points marked with a third value True are corners, the others are passed in a curve."""
    out = []
    k = len(points)
    for i, p in enumerate(points):
        a, b, c, d = [np.array(points[(i + j) % k][:2], float) for j in (-1, 0, 1, 2)]
        out.append(b)
        if len(p) > 2 and len(points[(i + 1) % k]) > 2:
            continue
        for t in np.arange(1, n) / n:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return Polygon(out).buffer(0)


def letters(b):
    """MEMPHIS in ten foot letters, white in front, every one with sides of its own colour. Drawn after a photograph."""
    C = True
    m = lambda x: Polygon([(x, 553), (x + 34, 553), (x + 38, 474), (x + 74, 553), (x + 83, 553), (x + 115, 478), (x + 117, 553), (x + 152, 553), (x + 152, 390), (x + 114, 390), (x + 79, 476), (x + 38, 390), (x + 2, 390)])
    e = Polygon([(389, 553), (488, 553), (486, 519), (426, 524), (426, 488), (466, 490), (466, 454), (426, 456), (426, 421), (488, 426), (492, 390), (389, 390)])
    p = curve([(672, 390, C), (672, 553, C), (708, 553, C), (708, 508, C), (740, 492), (764, 458), (770, 424), (752, 397), (716, 389, C)]).difference(curve([(706, 424, C), (706, 490, C), (724, 470), (734, 446), (730, 426), (718, 420)]))
    h = Polygon([(778, 553), (816, 553), (816, 487), (860, 487), (860, 553), (900, 553), (898, 390), (862, 390), (862, 457), (816, 457), (816, 390), (780, 390)])
    i = Polygon([(914, 553), (956, 553), (954, 388), (916, 388)])
    s = curve([(1070, 397, C), (1036, 387), (1002, 390), (974, 406), (966, 430), (978, 458), (1006, 486), (1026, 506), (1024, 518), (1008, 522), (964, 514, C), (964, 553, C), (1010, 556), (1048, 553), (1070, 534), (1070, 508), (1052, 478), (1020, 444), (1010, 428), (1020, 420), (1052, 424, C)])
    y = float(Y(70.62))
    size = 1 / 55
    colors = [(38, 142, 116), (226, 178, 52), (92, 172, 204), (216, 178, 104), (214, 88, 48), (176, 44, 42), (150, 78, 62)]
    at = np.array([105.5, y + 0.16, -53.5])
    for shape, color in zip([m(219), e, m(500), p, h, i, s], colors):
        shape = shapely.affinity.affine_transform(shape, [size, 0, 0, -size, -645 * size, 553 * size])
        sheet(b, shape, at, (0, 0, 1), (0, 1, 0), 0.27, back=-0.27, side=color, color=(232, 234, 232), mat=PAINT)
        sheet(b, shapely.affinity.scale(shape, -1, 1, origin=(0, 0)), at, (0, 0, -1), (0, 1, 0), 0.27, color=(232, 234, 232), mat=PAINT)
    b.box((105.5, y - 0.12, -53.45), (1.3, 0.56, 16.6), color=(66, 68, 70), mat=CONCRETE)


def kiosk(b, fine):
    """Food stand by the Gulf pool: lobed white roofs with a dark cleft, a blue-grey metal skirt, shutters below."""
    y = Y(70.75)
    west = [(62.4, 129.2), (63.4, 131.6), (66.8, 133.6), (69.6, 132.4), (71.4, 129.0), (70.6, 126.6), (74.6, 119.4), (77.8, 111.6), (74.6, 110.2), (70.4, 114.0)]
    east = [(71.8, 128.4), (75.4, 129.2), (79.6, 131.0), (82.8, 130.2), (84.4, 126.8), (83.6, 122.6), (79.4, 120.2), (78.4, 117.2), (79.6, 114.4), (78.4, 111.2), (76.6, 112.4), (74.0, 119.4), (71.0, 126.4)]
    whole = shapely.union_all([Polygon(west).buffer(0.4), Polygon(east).buffer(0.4)]).buffer(-0.4)
    skirt = whole.buffer(1.7, join_style="mitre", mitre_limit=1.4).simplify(0.4)
    inner = np.asarray(shapely.geometry.polygon.orient(whole.simplify(0.15)).exterior.coords)[:-1]
    shutter = b.glazing(2.4, 3.0, 1.9, 1.5, lift=1.0, recess=0.1, bar=0.05, frame=(120, 124, 128), glass=(92, 100, 106), mirror=0.12, blinds=0.6, level=0.003, use=SHOP)
    walls(b, inner, y - 1.4, y + 2.9, part=shutter, margin=0.4, color=(176, 160, 138), mat=CONCRETE)
    out = np.asarray(shapely.geometry.polygon.orient(skirt).exterior.coords)[:-1]
    line = shapely.geometry.polygon.orient(whole).exterior
    top = np.asarray([line.interpolate(line.project(shapely.Point(p))).coords[0] for p in out])
    for i in range(len(out)):
        j = (i + 1) % len(out)
        quad(b, [up(out[i], y + 2.5), up(out[j], y + 2.5), up(top[j], y + 3.75), up(top[i], y + 3.75)], uv=[(0, 0), (3, 0), (3, 1.9), (0, 1.9)], color=(112, 128, 142), mat=CORRUGATED)
        quad(b, [up(out[i], y + 2.42), up(out[j], y + 2.42), up(out[j], y + 2.5), up(out[i], y + 2.5)], color=(96, 106, 118), mat=PAINT)
    under(b, skirt, y + 2.42, color=(150, 146, 138), mat=PAINT, ao=0.5)
    floor(b, whole.union(Polygon(top).buffer(0)), y + 3.6, color=(112, 128, 142), mat=PAINT, ao=0.7)  # closes the cleft between the lobes
    for ring, h in ((west, 3.95), (east, 4.45)):
        flat_roof(b, ring, y + h - 0.3, parapet=0.3, thick=0.25, color=(224, 224, 218), wall=(150, 116, 92), wall_mat=METAL, coping=(168, 124, 96))
        walls(b, ring, y + 3.4, y + h, color=(150, 116, 92), mat=METAL)
    for e, n, s in ((68.8, 122.6, 1.7), (69.6, 119.4, 2.1)):
        fine.box((e, y + 4.4, -n), (s, 1.1, s * 0.8), yaw=0.5, color=(176, 178, 176), mat=CORRUGATED)
    # Four red mesh tables on the bricks beside it
    for e, n in ((82.5, 113.5), (86.0, 117.0), (84.6, 121.6), (88.0, 125.2)):
        table(fine, e, n, Y(70.75))


def table(b, e, n, y):
    b.lathe([(0.55, 0.70), (0.55, 0.74), (0.0, 0.75)], (e, y, -n), sides=12, color=(150, 52, 46), mat=PAINT)
    b.tube([(e, y, -n), (e, y + 0.72, -n)], 0.05, sides=6, color=(120, 40, 36), mat=PAINT)
    for k in range(4):
        t = k * np.pi / 2 + 0.6
        c = (e + 0.95 * np.cos(t), y, -n + 0.95 * np.sin(t))
        b.lathe([(0.2, 0.43), (0.2, 0.46), (0.0, 0.47)], c, sides=8, color=(150, 52, 46), mat=PAINT)
        b.tube([c, (c[0], y + 0.44, c[2])], 0.03, sides=5, color=(120, 40, 36), mat=PAINT)


def lawn(fine, ground):
    """The park's emblem in the grass, read from the bluff: letters in pale outline, RIVER PARK filled in red."""
    right, away = np.array((-0.44, 0.898)), np.array((-0.898, -0.44))
    origin, size = np.array((152.4, 218.2)), 27.6
    move = lambda g: shapely.affinity.affine_transform(g, [right[0] * size, away[0] * size, right[1] * size, away[1] * size, *origin])
    pale = [emblem.hull(), emblem.boat(), emblem.words()]
    line = shapely.union_all([move(g).boundary.buffer(0.17, quad_segs=1, join_style="mitre") for g in pale])
    lay(fine, line.simplify(0.03), ground, color=(182, 184, 164), mat=CONCRETE, cell=5.0)
    lay(fine, move(emblem.park()).buffer(0.08), ground, color=(186, 112, 94), mat=MATTE, cell=5.0)


def frame_bed(b, ground):
    """A square frame of pale stone in the promenade, brown inside."""
    c = np.array([(152.5, 163.5), (158.5, 152), (150.5, 148), (144.5, 160)])
    y = float(max(ground(*p) for p in c)) + 0.0
    slab(b, c, y - 0.6, y + 0.42, color=PALE, mat=CONCRETE)
    slab(b, grow(ccw(c), -0.55), y - 0.6, y + 0.45, color=(132, 104, 82), mat=CONCRETE)
    slab(b, grow(ccw(c), -2.4), y - 0.6, y + 0.5, color=(196, 184, 160), mat=CONCRETE)


POLES = [((55.3, -70.3), 23.4), ((58.8, -72.9), 25.2), ((54.0, -74.1), 23.2), ((61.7, -75.9), 23.2), ((56.5, -79.0), 23.6), ((60.1, -80.2), 23.4), ((58.2, -76.4), 23.2)]


def flags(b, fine):
    """Seven flags over the southern point stood for the nations that ruled this river. What flies there now is not known,
    so only the flags of the country, the state and the city are shown and the other poles are bare."""
    y = Y(72.85)
    bed = [(56.0, -70.4), (60.4, -71.2), (63.0, -74.8), (62.2, -79.4), (57.2, -79.6), (55.4, -75.4)]
    slab(b, bed, y - 0.5, y + 0.42, color=(150, 126, 104), mat=CONCRETE)
    floor(b, Polygon(grow(ccw(bed), -0.3)), y + 0.44, color=(70, 78, 46), mat=PLANTING, uv=leafy)
    rng = np.random.default_rng(4)
    for k in range(22):
        e, n = rng.uniform((56.4, -79), (62, -71.4))
        if Polygon(grow(ccw(bed), -0.7)).contains(shapely.Point(e, n)):
            r = rng.uniform(0.45, 0.8)
            mound(fine, (e, n), y + 0.4, r, 1.35 * r, [(62, 78, 42), (96, 96, 48), (52, 68, 44)][k % 3], rng)
    for e, n in ((56.2, -69.6), (60.8, -70.9), (54.6, -74.4), (64.0, -76.6), (57.3, -80.0), (62.1, -81.0), (60.2, -85.4)):
        c = np.array((59.2, -75.5))
        yaw = float(np.arctan2(e - c[0], -(n - c[1])))
        b.box((e, y + 0.1, -n), (0.85, 1.4, 1.4), yaw=yaw + np.pi / 2, color=(206, 198, 178), mat=STONE)
        b.box((e, y + 0.86, -n), (0.97, 0.12, 1.52), yaw=yaw + np.pi / 2, color=(212, 205, 186), mat=STONE)
        fine.box((e, y + 0.94, -n), (0.7, 0.04, 1.1), yaw=yaw + np.pi / 2, color=(70, 60, 50), mat=METAL)
    for k, ((e, n), h) in enumerate(POLES):
        b.tube([(e, y - 0.3, -n), (e, y + h * 0.4, -n), (e, y + h, -n)], [0.17, 0.13, 0.06], sides=8, color=(26, 26, 28), mat=PAINT)
        b.lathe([(0.0, -0.2), (0.14, -0.14), (0.2, 0.0), (0.14, 0.14), (0.0, 0.2)], (e, y + h + 0.15, -n), sides=10, color=(206, 208, 210), mat=METAL)
        if k == 1:
            flag(b, (e, n), y + h - 0.3, 3.6, 2.2, heading=0.45)
        elif k == 3:
            tennessee(b, e, n, y + h - 0.3, 2.7, 1.8, heading=0.5)
    # west side: retaining wall, the plaza stands two metres above the path
    rim = [(50.4, -58.9), (47.3, -70.6), (48.9, -75.0), (53.6, -84.6), (65.0, -88.2), (66.6, -83.0)]
    for p, q in zip(rim, rim[1:]):
        a, c = np.array(p, float), np.array(q, float)
        t = (c - a) / np.linalg.norm(c - a)
        o = np.array([-t[1], t[0]]) * -0.2  # outside lies to the right of the walk from north to south
        b.wall((p[0] + o[0], -(p[1] + o[1])), (q[0] + o[0], -(q[1] + o[1])), Y(69.2), y + 0.62, color=(148, 124, 100), mat=CONCRETE)
        b.wall((q[0] - o[0], -(q[1] - o[1])), (p[0] - o[0], -(p[1] - o[1])), Y(69.2), y + 0.62, color=(148, 124, 100), mat=CONCRETE)
        b.beam(up(a, y + 0.66), up(c, y + 0.66), 0.5, 0.1, color=(172, 150, 122), mat=CONCRETE)
    stairs(b, (67.2, -91.0), (69.4, -82.6), Y(70.9), y, 2.0, color=(128, 104, 84), mat=CONCRETE)
    for s in (-1.2, 1.2):
        t = np.array((0.253, 0.967))
        o = np.array((-t[1], t[0])) * s
        b.beam(up(np.add((67.0, -91.8), o), Y(70.9) + 0.35), up(np.add((69.4, -82.4), o), y + 0.55), 0.34, 1.5, color=(196, 170, 138), mat=CONCRETE)
        railing(fine, [(67.0 + o[0], -91.8 + o[1], Y(70.9) + 1.0), (69.4 + o[0], -82.4 + o[1], y + 1.2)], h=0.35, post=1.6, kind="rails", color=(214, 214, 210))
    # shelter north of the ring
    for e, n in ((51.6, -61.2), (54.4, -62.0)):
        b.box((e, y + 1.2, -n), (0.16, 2.4, 0.16), yaw=0.29, color=(40, 36, 34), mat=PAINT)
    b.box((53.0, y + 2.5, 61.6), (4.4, 0.2, 2.2), yaw=0.29, color=(46, 42, 40), mat=PAINT)


def tennessee(b, e, n, top, w, h, heading):
    """State flag: red, a blue disc with three white stars."""
    flag(b, (e, n), top, w, h, heading, stripes=((176, 30, 44),), canton=None)
    along = np.array([np.cos(heading), 0, -np.sin(heading)])
    for side in (1, -1):
        out = np.cross(along * side, (0, 1, 0))
        mid = np.array([e, top - h * 0.55, -n]) + along * w * 0.47 + out * 0.08
        for r, front, color in ((0.29 * h, 0.03, (236, 236, 236)), (0.26 * h, 0.04, (24, 44, 104))):
            sheet(b, shapely.Point(0, 0).buffer(r, quad_segs=5), mid, along * side, (0, 1, 0), front, color=color, mat=PAINT)
        for a in (90, 210, 330):
            sheet(b, star(0.1 * h), mid + (along * side * np.cos(np.radians(a)) + np.array((0, 1, 0)) * np.sin(np.radians(a))) * 0.13 * h, along * side, (0, 1, 0), 0.05, color=(236, 236, 236), mat=PAINT)


def star(r):
    return Polygon([((r if k % 2 == 0 else r * 0.4) * np.sin(k * np.pi / 5), (r if k % 2 == 0 else r * 0.4) * np.cos(k * np.pi / 5)) for k in range(10)])


def landing(b, fine):
    """The building above the marina: a flat-roofed block at the road, two mono-pitch roofs that rise from the harbour."""
    glass = b.glazing(3.0, 3.6, 1.9, 1.5, lift=1.0, recess=0.15, mull=(2, 0), frame=(90, 86, 80), glass=(54, 62, 68), mirror=0.3, blinds=0.4, level=0.012, use=OFFICE)
    wide = b.glazing(2.6, 3.6, 2.2, 2.5, lift=0.6, recess=0.2, mull=(1, 0), frame=(90, 86, 80), glass=(54, 66, 74), mirror=0.4, blinds=0.25, level=0.014, use=CIVIC)
    wall = dict(color=(176, 152, 124), mat=CONCRETE)
    g = Y(72.0)
    block = [(192.6, 612.6), (205.2, 619.6), (221.6, 594.4), (216.6, 591.8), (205.4, 588.6)]
    walls(b, block, g - 1.5, Y(80.0), part=glass, margin=1.0, **wall)
    flat_roof(b, block, Y(79.6), parapet=0.4, color=(128, 128, 120), wall=(168, 146, 118), wall_mat=CONCRETE, coping=PALE)
    link = [(216.6, 591.8), (221.6, 594.4), (229.0, 582.0), (233.8, 571.6), (222.4, 566.0), (214.4, 580.6)]
    walls(b, link, g - 1.5, Y(80.0), part=glass, margin=1.0, **wall)
    flat_roof(b, link, Y(79.6), parapet=0.4, color=(134, 134, 126), wall=(168, 146, 118), wall_mat=CONCRETE, coping=PALE)
    for low, hi in (([(233.6, 600.4), (220.6, 621.8)], [(222.4, 594.6), (206.2, 626.2)]), ([(231.4, 575.4), (238.2, 590.6)], [(228.8, 574.4), (225.4, 588.4)])):
        a, c = [np.array(p) for p in low]
        d, e = [np.array(p) for p in hi]
        y0, y1 = Y(80.3), Y(84.6)
        quad(b, [up(a, y0), up(c, y0), up(e, y1), up(d, y1)], uv=[(0, 0), (22, 0), (22, 12), (0, 12)], color=(134, 134, 134), mat=CORRUGATED)
        b.wall((a[0], -a[1]), (c[0], -c[1]), g - 3.5, y0, part=wide, margin=0.6, **wall)
        b.wall((e[0], -e[1]), (d[0], -d[1]), g - 3, y1, **wall)
        for p, q, yp, yq in ((c, e, y0, y1), (d, a, y1, y0)):
            quad(b, [up(p, g - 3), up(q, g - 3), up(q, yq), up(p, yp)], uv=[(0, 0), (9, 0), (9, 9), (0, 9)], **wall)
        for p, q, yp, yq in ((a, c, y0, y0), (c, e, y0, y1), (e, d, y1, y1), (d, a, y1, y0)):
            fine.beam(up(p, yp + 0.05), up(q, yq + 0.05), 0.4, 0.3, color=(98, 92, 86), mat=PAINT)
    rng = np.random.default_rng(8)
    for e, n, s in ((210.6, 612.6, 2.8), (212.8, 607.8, 2.6), (218.4, 597.4, 3.0), (221.8, 592.4, 3.0), (223.6, 587.4, 2.6), (226.6, 580.8, 2.2), (227.8, 577.8, 2.2)):
        fine.box((e - 1.4, Y(80.4), -n), (s, 1.5 + rng.uniform(0, 0.4), s * 0.9), yaw=0.5, color=(170, 178, 172), mat=CORRUGATED)
    # gangway from the bank down towards the docks: the fixed part on posts
    a, c = np.array((233.0, 599.6)), np.array((262.0, 612.0))
    b.beam(up(a, Y(72.2)), up(c, Y(69.6)), 2.0, 0.25, color=(156, 140, 118), mat=WOOD)
    for s in (0.35, 0.7, 1.0):
        p = a + (c - a) * s
        b.box(up(p, Y(66.4)), (0.4, 7, 0.4), color=(120, 104, 86), mat=WOOD)
    railing(fine, [(*a, Y(72.3)), (*c, Y(69.7))], h=1.05, post=2.2, kind="rails", color=(150, 140, 122))
