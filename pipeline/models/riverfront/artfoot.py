"""What the art museum's box stands on: sloping brick towards the river and along both sides, and in the north two bays for deliveries.

Slopes, cuts and doors of the north side were read off a photograph of the building site whose camera was solved on the box
(error under 0.3 metres), the light and the wide mouth off a photograph from the river, the outer edge at the pavement off an
aerial of late 2026. The eastern bay shows only its outline in those pictures: its doors are a guess.
"""
import numpy as np
from shapely.geometry import Polygon, box

from .artparts import *

RUN_U, RUN_V = (UNDER - FOOT) * WEST_LEAN, (UNDER - FOOT) * LEAN
BAYS = ((-37.4, -34.9, -19.1, -17.8), (-1.4, -0.2, 17.0, 15.8))  # each: west edge under the box and at the foot, east edge likewise
SHUTTER, LINING = (156, 150, 140), dict(color=(184, 166, 142), mat=MATTE, ao=0.6)
slope = lambda y: EDGE_V + (UNDER - y) * LEAN  # v of the sloping north side at height y


def cut(bay, y):
    """West and east edge of a bay at height y."""
    k = (UNDER - y) / (UNDER - FOOT)
    w0, w1, e0, e1 = bay
    return w0 + (w1 - w0) * k, e0 + (e1 - e0) * k


def slopes(b):
    """Three planes of ribbed brick; the western one has the terrace's mouth in it, the northern one the bays."""
    k = np.hypot(1, WEST_LEAN)
    t = lambda y: (y - FOOT) * k
    mouth = Polygon([(-15.85, t(UNDER) + 0.01), (-15.0, t(-5.02)), (15.0, t(-5.02)), (15.85, t(UNDER) + 0.01)])
    wide = EDGE_V + RUN_V
    sheet(b, Polygon([(-wide, 0), (wide, 0), (EDGE_V, t(UNDER)), (-EDGE_V, t(UNDER))]).difference(mouth), (EDGE_U - RUN_U, FOOT, 0), (0, 0, 1), (WEST_LEAN, 1, 0), uv=courses(BONDED), **brick)
    T, middle, long = (UNDER - FOOT) * np.hypot(1, LEAN), (EDGE_U + U - 1.0) / 2, (U - 1.0 - EDGE_U) / 2
    holes = shapely.union_all([Polygon([(middle - e0, T + 0.01), (middle - w0, T + 0.01), (middle - w1, -0.01), (middle - e1, -0.01)]) for w0, w1, e0, e1 in BAYS])
    for s in (-1, 1):
        g = Polygon([(-long, 0), (long + RUN_U, 0), (long, T), (-long, T)] if s > 0 else [(-long - RUN_U, 0), (long, 0), (long, T), (-long, T)])
        sheet(b, g.difference(holes) if s > 0 else g, (middle, FOOT, -s * wide), (-s, 0, 0), (0, 1, s * LEAN), uv=courses(BONDED), **brick)
    under(b, box(-U, -V, U, V).difference(box(EDGE_U + 0.05, 0.05 - EDGE_V, U - 1.05, EDGE_V - 0.05)), UNDER, color=(172, 160, 144), mat=MATTE, ao=0.6, light=0.0004, prog=WITH_POWER)


def light_line(b):
    """The concealed lamp that draws one line across the river front, and the amber it throws on the brick below."""
    for s in (-1, 1):
        a, c = sorted((s * 15.95, s * (EDGE_V - 0.4)))
        b.box((EDGE_U - 0.12, UNDER - 0.16, (a + c) / 2), (0.12, 0.09, c - a), color=(255, 232, 196), mat=LAMP, light=0.09, prog=WITH_POWER)
        rows = ((0.02, 0.0045), (0.35, 0.0022), (0.9, 0.0007), (2.1, 0.00006))
        for (d0, k0), (d1, k1) in zip(rows, rows[1:]):
            q = [(EDGE_U - 0.03 - d * WEST_LEAN, UNDER - d, e) for d, e in ((d1, a), (d1, c), (d0, c), (d0, a))]
            quad(b, q, uv=[(e + 100, BONDED) for e in (a, c, c, a)], light=[k1, k1, k0, k0], prog=WITH_POWER, **(brick | dict(color=(214, 192, 164))))


def cheeks(b, bay, v, y0, y1):
    """The two side walls of a bay from its back wall at v out to the sloping brick, from y0 up to y1."""
    for k in (0, 1):
        lo, hi = cut(bay, y0)[k], cut(bay, y1)[k]
        q = [up((lo, slope(y0)), y0), up((lo, v), y0), up((hi, v), y1), up((hi, max(v, slope(y1))), y1)]
        quad(b, q if k == 0 else q[::-1], **LINING)


def canopy(b, fine, bay, y0, v1, y1, thick=0.2):
    """A roof of standing seams between the cut edges, from under the box at y0 down to v1 at height y1."""
    (w0, e0), (w1, e1) = cut(bay, y0), cut(bay, y1)
    v0, metal = slope(y0), dict(color=(118, 124, 130), mat=PAINT)
    seamed(b, fine, (w0, v0), (e0, v0), (e1, v1), (w1, v1), y0, y1, color=(158, 166, 174))
    face(b, (e1, v1), (w1, v1), y1 - thick, y1 - 0.003, **metal)
    for u0, u1, way in ((w0, w1, 1), (e0, e1, -1)):
        q = [up((u1, v1), y1 - thick), up((u0, v0), y0 - thick), up((u0, v0), y0), up((u1, v1), y1)]
        quad(b, q[::way], **metal)
    q = [up((w0, v0), y0 - thick), up((w1, v1), y1 - thick), up((e1, v1), y1 - thick), up((e0, v0), y0 - thick)]
    quad(b, q[::-1], ao=0.6, light=0.0009, prog=WITH_POWER, **metal)


def doors(b, v, y1, bay, openings, y0=FOOT):
    """The wall at the back of a bay, ribbed brick up to y1 with openings (west, east, head, kind) in it."""
    w, e = cut(bay, y0)[0] - 0.4, cut(bay, y0)[1] + 0.4
    if cut(bay, y1)[1] > e:
        w, e = cut(bay, y1)
    p, q = (e, v), (w, v)
    ribbed(b, p, q, box(0, y0, e - w, y1).difference(shapely.union_all([box(e - u1, y0 - 1 if kind != "slats" else head - 1.15, e - u0, head) for u0, u1, head, kind in openings])), light=0.0007, prog=WITH_POWER)
    for u0, u1, head, kind in openings:
        foot = head - 1.15 if kind == "slats" else y0
        back = dict(shutter=dict(color=SHUTTER, mat=CORRUGATED), glass=dict(color=(30, 32, 34), mat=GLASS), door=dict(color=(96, 92, 86), mat=PAINT), slats=dict(color=(58, 56, 54), mat=PAINT))[kind]
        recess(b, p, q, e - u1, e - u0, foot, head, 0.28, LINING, ao=0.7, **back)
        if kind == "slats":
            for y in np.arange(foot + 0.08, head, 0.115):
                b.box(((u0 + u1) / 2, y, -(v - 0.1)), (u1 - u0, 0.02, 0.12), color=(112, 106, 98), mat=PAINT, skip=("+x", "-x"))
        if kind == "glass":
            for u in np.linspace(u0, u1, 3):
                b.box((u, (foot + head) / 2, -(v - 0.22)), (0.07, head - foot, 0.08), color=(66, 62, 58), mat=PAINT, skip=("+y", "-y"))


def bays(b, fine):
    west, east = BAYS
    # west, beside Riverside Drive: the roof carries the slope on down to a wall with two shutters, slim posts before it
    canopy(b, fine, west, UNDER - 0.03, 42.0, -4.45)
    under(b, box(*[cut(west, -4.65)[0], 40.95, cut(west, -4.65)[1], 42.0]), -4.65, color=(110, 114, 118), mat=PAINT, ao=0.5)
    doors(b, 41.0, -4.6, west, ((-23.2, -18.9, -5.3, "shutter"), (-29.8, -26.9, -5.3, "shutter"), (-34.4, -33.3, -6.85, "door")))
    cheeks(b, west, 41.0, FOOT, -4.62)
    for u in (-21.8, -25.6, -32.4):
        b.box((u, (FOOT - 4.6) / 2, -41.85), (0.16, -4.6 - FOOT, 0.16), color=(118, 124, 130), mat=PAINT, skip=("+y", "-y"))
    # east, further up the slope: a flat canopy over a recess three metres high
    back = 37.6
    canopy(b, fine, east, UNDER - 0.03, 41.3, -1.75, thick=0.14)
    doors(b, back, UNDER, east, ((0.4, 7.6, -1.2, "slats"), (3.0, 6.6, -2.6, "shutter"), (10.4, 12.6, -2.35, "glass"), (14.0, 15.0, -2.35, "door")))
    cheeks(b, east, back, FOOT, UNDER)
    under(b, box(cut(east, UNDER)[0], back, cut(east, UNDER)[1], EDGE_V), UNDER - 0.01, color=(172, 160, 144), mat=MATTE, ao=0.45)
    for bay, v, y, us in ((west, 41.12, -4.95, (-16.9, -25.05, -31.6)), (east, back + 0.12, -1.5, (9.0, 13.3))):
        for u in us:
            if cut(bay, y)[0] < u < cut(bay, y)[1]:
                b.box((u, y, -v), (0.3, 0.12, 0.16), color=(255, 232, 200), mat=LAMP, light=0.5, prog=WITH_LAMPS)


def build(b, fine):
    slopes(b)
    light_line(b)
    bays(b, fine)
