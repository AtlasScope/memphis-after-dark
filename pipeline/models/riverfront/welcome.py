"""Tennessee State Welcome Center on Riverside Drive: green metal roofs round a white tower of 28 metres.

Plan and heights from the 2017 lidar, the look from an aerial photograph taken from the river in February 2026.
"""
import numpy as np
import shapely
from shapely.geometry import Polygon

from .kit import *

TURN = 24.3
W = Frame(464.2, 466.95, TURN)  # u along the north-west front, v to the north-north-west
GREEN, FASCIA = (178, 184, 170), (222, 224, 218)  # both checked against the photograph
BRICK = (150, 104, 92)
Y = lambda z: z - NAVD
roofing = dict(color=GREEN, mat=CORRUGATED)
trim = dict(color=FASCIA, mat=PAINT)


def side(k):
    """The four sides of the square: a frame each, u to the right seen from outside, v outwards."""
    return Frame(*W.c, TURN + 180 + 90 * k)


def slope(b, a, c, d, e, y0, y1, **kw):
    """Roof plane from its eave a, c to its upper edge d, e, ribs running down the slope."""
    a, c, d, e = [np.asarray(p, float) for p in (a, c, d, e)]
    t = (c - a) / np.linalg.norm(c - a)
    rise = np.hypot(np.dot(e - a, [-t[1], t[0]]), y1 - y0)
    uv = [((p - a) @ t, r) for p, r in ((a, 0), (c, 0), (d, rise), (e, rise))]
    quad(b, [up(a, y0), up(c, y0), up(d, y1), up(e, y1)], uv=[(u + 30, v) for u, v in uv], **kw)


def truss_gable(b, fine, f, at_u, v, y, half, rise, proud=0.0):
    """White king-post truss in a dark gable."""
    at = lambda u, h, o=0.0: f.at(at_u + u, v + o, y + h)
    right, upward = np.subtract(f.at(-1, 0, 0), f.at(0, 0, 0)), (0, 1, 0)
    tri = Polygon([(-half, 0), (half, 0), (0, rise)])
    sheet(b, tri, at(0, 0, 0.0), right, upward, 0.0, color=(58, 66, 62), mat=GLASS)
    w = 0.07 * half + 0.05
    bars = shapely.union_all([tri.difference(tri.buffer(-w * 1.3)), shapely.LineString([(0, 0), (0, rise)]).buffer(w / 2), shapely.LineString([(0, 0), (half * 0.5, rise * 0.5)]).buffer(w / 2), shapely.LineString([(0, 0), (-half * 0.5, rise * 0.5)]).buffer(w / 2)]).intersection(tri)
    sheet(b, bars, at(0, 0, 0.0), right, upward, 0.09, back=0.0, **trim)


def main(b, fine):
    small = b.glazing(0.9, 1.75, 0.74, 1.5, lift=0.12, recess=0.06, bar=0.07, mull=(0, 1), frame=(224, 226, 220), glass=(44, 56, 60), mirror=0.35, blinds=0.0, level=0.016, use=CIVIC)
    lower = b.glazing(1.5, 2.2, 1.3, 1.9, lift=0.12, recess=0.08, bar=0.08, mull=(1, 1), frame=(224, 226, 220), glass=(50, 60, 62), mirror=0.35, blinds=0.0, level=0.018, use=CIVIC)
    half, wall, eave, rise = 11.9, 10.7, Y(80.45), 0.622
    walls(b, W.rect(-wall, -wall, wall, wall), Y(72.4), Y(74.1), **trim)
    for k in range(4):
        f = side(k)
        # upper window band, skirt roof, lower windows between white posts
        a, c = f.at(wall, wall, 0), f.at(-wall, wall, 0)
        b.wall((a[0], a[2]), (c[0], c[2]), eave - 1.95, eave - 0.1, part=small, margin=0.35, **trim)
        b.wall((a[0], a[2]), (c[0], c[2]), Y(74.1), Y(76.9), part=lower, margin=0.4, **trim)
        b.wall((a[0], a[2]), (c[0], c[2]), Y(76.9), eave - 1.95, color=(150, 160, 146), mat=PAINT)
        p, q = f.ring((half + 1.2, half + 1.2), (-half - 1.2, half + 1.2))
        r, s = f.ring((-wall, wall), (wall, wall))
        slope(b, p, q, r, s, Y(76.3), eave - 1.95, **roofing)
        quad(b, [up(q, Y(76.12)), up(p, Y(76.12)), up(s, Y(76.9)), up(r, Y(76.9))], color=(196, 198, 190), mat=PAINT, ao=0.5)
        b.wall((p[0], -p[1]), (q[0], -q[1]), Y(76.12), Y(76.33), **trim)
        for u in np.arange(-wall - 0.6, wall + 0.7, (2 * wall + 1.2) / 8):
            e, n = f.ring((u, half + 0.9))[0]
            b.box((e, Y(75.1), -n), (0.2, 2.9, 0.2), yaw=f.heading, **trim)
        # main roof up to the tower
        t = 3.3
        slope(b, *f.ring((half, half), (-half, half), (-t, t), (t, t)), eave, eave + rise * (half - t), **roofing)
        p, q = f.ring((half, half), (-half, half))
        b.wall((p[0], -p[1]), (q[0], -q[1]), eave - 0.24, eave + 0.02, **trim)
        r, s = f.ring((-wall, wall), (wall, wall))
        quad(b, [up(q, eave - 0.24), up(p, eave - 0.24), up(s, eave - 0.1), up(r, eave - 0.1)], color=(200, 202, 196), mat=PAINT, ao=0.5)
        # triangular dormer half way up
        v = 8.6
        y = eave + (half - v) * rise
        truss_gable(b, fine, f, 0, v, y - 0.05, 1.55, 1.75)
        back = v - 1.75 / rise
        g = [f.at(1.85, v + 0.35, y - 0.25), f.at(-1.85, v + 0.35, y - 0.25), f.at(0, v + 0.35, y + 1.85), f.at(0, back, y + 1.85)]
        for one in ((g[0], g[2], g[3]), (g[2], g[1], g[3])):
            n = np.cross(np.subtract(one[1], one[0]), np.subtract(one[2], one[0]))
            one = one if n[1] > 0 else one[::-1]
            quad(b, [*one], uv=[(0, 0), (2, 0), (1, 2)], **roofing)
            quad(b, [np.subtract(q, (0, 0.05, 0)) for q in one[::-1]], color=(120, 128, 116), mat=PAINT, ao=0.6)
    return small


def tower(b, fine):
    """White panels, a cap of four gables with a mast."""
    t = 2.95
    top, ridge = Y(97.6), Y(101.45)
    walls(b, W.rect(-t, -t, t, t), Y(82.5), top, color=(232, 233, 230), mat=CLADDING)
    for y in (Y(86.2), Y(90.0), Y(93.8)):
        for k in range(4):
            f = side(k)
            fine.box(f.at(0, t, y), (2 * t, 0.07, 0.06), yaw=f.heading, color=(196, 198, 196), mat=PAINT)
    slab(b, W.rect(-t - 0.35, -t - 0.35, t + 0.35, t + 0.35), top, top + 0.22, bottom=True, **trim)
    o = t + 0.55
    for k in range(4):
        f = side(k)
        truss_gable(b, fine, f, 0, t + 0.12, top + 0.2, t + 0.2, 3.3)
        # each gable roof is two planes that meet the neighbours in the valleys
        y0, y1 = top + 0.15, ridge
        for s in (-1, 1):
            p = [f.at(s * o, o, y0), f.at(0, o, y1), f.at(0, 0, y1)]
            n = np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0]))
            p = p if n[1] > 0 else p[::-1]
            quad(b, p, uv=[(0, 0), (3, 0), (3, 3)], **roofing)
            quad(b, [np.subtract(q, (0, 0.05, 0)) for q in p[::-1]], color=(120, 128, 116), mat=PAINT, ao=0.6)
        for s in (-1, 1):
            fine.beam(f.at(s * o, o, y0), f.at(0, o, y1), 0.14, 0.26, **trim)
    b.tube([W.at(0, 0, ridge - 0.5), W.at(0, 0, Y(107.4))], [0.09, 0.04], sides=6, color=(208, 208, 204), mat=METAL)


def wings(b, fine):
    """Two brick wings with flat roofs and the glazed eight-sided entrance between them."""
    brick = dict(color=BRICK, mat=9)
    glass = b.glazing(3.4, 3.4, 1.3, 1.4, lift=1.0, recess=0.15, frame=(214, 214, 208), glass=(44, 52, 56), mirror=0.3, blinds=0.3, level=0.012, use=CIVIC)
    north = [(469.6, 482.6), (471.0, 488.4), (471.6, 494.2), (473.8, 492.0), (475.4, 486.2), (480.4, 477.8), (485.0, 466.6), (481.6, 463.4), (479.4, 462.0)]
    south = [(457.2, 445.0), (458.8, 451.8), (479.6, 461.2), (482.0, 456.4), (474.0, 452.8), (463.4, 446.4), (458.4, 443.8)]
    for w in (north, south):
        walls(b, w, Y(72.4), Y(77.85), part=glass, margin=1.2, **brick)
        flat_roof(b, w, Y(77.8), parapet=0.75, color=(224, 222, 218), wall=BRICK, wall_mat=9, coping=(214, 210, 200))
    for e, n in ((476.2, 477.8), (473.6, 482.0), (463.2, 451.6), (468.6, 454.2), (461.8, 448.2)):
        fine.box((e, Y(78.55), -n), (2.4, 1.4, 1.7), yaw=-0.42, color=(192, 194, 190), mat=CORRUGATED)
    o = Frame(485.9, 459.4, 24.3)
    eight = [(5.2 * np.cos(np.radians(22.5 + 45 * k)), 5.2 * np.sin(np.radians(22.5 + 45 * k))) for k in range(8)]
    door = b.glazing(1.9, 3.6, 1.75, 3.3, lift=0.1, recess=0.1, bar=0.07, mull=(1, 2), frame=(226, 228, 222), glass=(46, 56, 58), mirror=0.35, blinds=0, level=0.02, use=CIVIC)
    walls(b, o.ring(*eight), Y(72.6), Y(73.9), **trim)
    walls(b, o.ring(*eight), Y(73.9), Y(78.2), part=door, margin=0.1, **trim)
    r = np.array(o.ring(*(np.array(eight) * 1.17)))
    c = np.array((485.9, 459.4))
    for i in range(8):
        p, q = r[i], r[(i + 1) % 8]
        long = np.linalg.norm(q - p)
        quad(b, [up(p, Y(78.4)), up(q, Y(78.4)), up(c, Y(82.0))], uv=[(0, 0), (long, 0), (long / 2, 6)], **roofing)
        quad(b, [up(q, Y(78.18)), up(p, Y(78.18)), up(c, Y(78.18))], color=(206, 208, 202), mat=PAINT, ao=0.5)
        b.wall((p[0], -p[1]), (q[0], -q[1]), Y(78.18), Y(78.42), **trim)
    b.tube([up(c, Y(81.8)), up(c, Y(83.4))], [0.12, 0.03], sides=6, **trim)
    # low brick wall round the entrance court
    arc = [np.array((485.9 + 10.6 * np.cos(a), 459.4 + 10.6 * np.sin(a))) for a in np.radians(np.arange(-95, 60, 15))]
    for p, q in zip(arc, arc[1:]):
        p, q = p + (p - q) * 0.03, q + (q - p) * 0.03  # overlaps its neighbours, or the bend would gape
        b.beam(up(p, Y(74.05)), up(q, Y(74.05)), 0.4, 0.9, caps=True, **brick)
        b.beam(up(p, Y(74.54)), up(q, Y(74.54)), 0.5, 0.1, caps=True, color=(206, 200, 188), mat=CONCRETE)


def build(soil=None):
    b, fine = MeshBuilder("welcome"), MeshBuilder("welcome-fine")
    b.ground = fine.ground = Y(73.8)
    main(b, fine)
    tower(b, fine)
    wings(b, fine)
    return b, fine
