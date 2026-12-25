"""Memphis Art Museum on the bluff at Union Avenue, open since 6 December 2026: the brick box on its sloping foot.

Axes and heights are explained in artparts.py. The plan follows an aerial of late 2026 that was fitted to lidar roof corners
around it (error under a metre); heights are scaled from photographs taken from the river and the street. No drawing was
available. The court, the street side and the roof have modules of their own.
"""
import numpy as np
from shapely.geometry import Polygon, box

from . import artcourt, artfront, artroof
from .artcourt import MOUTH
from .artparts import *

EDGE_U, EDGE_V = -(U - 1.8), V - 1.75  # top of the sloping foot, west and north
RUN = (UNDER - FOOT) * LEAN


def foot(b):
    """The sloping brick foot towards the river with the wide mouth in it."""
    k = np.hypot(1, LEAN)
    T = (UNDER - FOOT) * k
    t = lambda y: (y - FOOT) * k
    mouth = Polygon([(-15.85, t(UNDER) + 0.01), (-15.1, t(-5.2)), (15.1, t(-5.2)), (15.85, t(UNDER) + 0.01)])
    half, wide = EDGE_V, EDGE_V + RUN
    sheet(b, Polygon([(-wide, 0), (wide, 0), (half, T), (-half, T)]).difference(mouth), (EDGE_U - RUN, FOOT, 0), (0, 0, 1), (LEAN, 1, 0), uv=courses(BONDED), **brick)
    long = (U - 1.0 - EDGE_U) / 2
    for s in (-1, 1):
        g = Polygon([(-long, 0), (long + RUN, 0), (long, T), (-long, T)] if s > 0 else [(-long - RUN, 0), (long, 0), (long, T), (-long, T)])
        sheet(b, g, ((EDGE_U + U - 1.0) / 2, FOOT, -s * wide), (-s, 0, 0), (0, 1, s * LEAN), uv=courses(BONDED), **brick)
    # underside of the box, and the concealed light that draws one line across the river front
    below = box(-U, -V, U, V).difference(box(EDGE_U + 0.05, -half + 0.05, U - 1.05, half - 0.05))
    under(b, below, UNDER, color=TIMBER, mat=WOOD, ao=0.7, light=0.0006, prog=WITH_POWER)
    for s in (-1, 1):
        a, c = sorted((s * 15.95, s * (half - 0.4)))
        b.box((EDGE_U - 0.1, UNDER - 0.05, (a + c) / 2), (0.12, 0.07, c - a), color=(255, 232, 196), mat=LAMP, light=0.09, prog=WITH_POWER)
        # and washes the brick under it in amber that is gone two metres down
        rows = ((0.02, 0.0045), (0.35, 0.0022), (0.9, 0.0007), (2.1, 0.00006))
        for (d0, k0), (d1, k1) in zip(rows, rows[1:]):
            q = [(EDGE_U - 0.03 - d * LEAN, UNDER - d, e) for d, e in ((d1, a), (d1, c), (d0, c), (d0, a))]
            quad(b, q, uv=[(e + 100, BONDED) for e in (a, c, c, a)], light=[k1, k1, k0, k0], prog=WITH_POWER, **(brick | dict(color=(230, 200, 160))))


def windows(b):
    """Two big windows towards the river, six lights wide with one transom, deep in the brick."""
    holes = [box(9.04, 0.34, 15.67, 5.42), box(2 * V - 15.58, 0.34, 2 * V - 8.95, 5.42)]
    pane = b.glazing(bay=1.105, storey=5.08, w=1.045, h=5.0, recess=0.05, frame=(52, 50, 46), glass=(40, 44, 46), mirror=0.2, blinds=0.08, level=0.016, cool=0.15, use=CIVIC)
    d = 0.45
    for h in holes:
        x0, y0, x1, y1 = h.bounds
        z0, z1 = -V + x0, -V + x1
        b.wall((-U + d, z0), (-U + d, z1), y0, y1, part=pane, rows=1, color=(52, 50, 46), mat=PAINT)
        b.box((-U + d - 0.03, y1 - 2.19, (z0 + z1) / 2), (0.1, 0.07, z1 - z0), color=(52, 50, 46), mat=PAINT)
        for q in ([(-U, y0, z0), (-U, y0, z1), (-U + d, y0, z1), (-U + d, y0, z0)], [(-U + d, y1, z0), (-U + d, y1, z1), (-U, y1, z1), (-U, y1, z0)],
                  [(-U, y0, z0), (-U + d, y0, z0), (-U + d, y1, z0), (-U, y1, z0)], [(-U + d, y0, z1), (-U, y0, z1), (-U, y1, z1), (-U + d, y1, z1)]):
            quad(b, q, color=(190, 170, 144), mat=MATTE, ao=0.65)
    return holes


def box_(b):
    """The upper box: ribbed brick all round over a pale lip, open to Front Street below a deep brick band."""
    v0, v1 = artfront.GATE
    ribbed(b, (-U, V), (-U, -V), box(0, UNDER, 2 * V, TOP).difference(shapely.unary_union(windows(b))))
    ribbed(b, (U, V), (-U, V), box(0, UNDER, 2 * U, TOP))
    ribbed(b, (-U, -V), (U, -V), box(0, UNDER, 2 * U, TOP))
    front = shapely.unary_union([box(0, SOFFIT, 2 * V, TOP), box(0, UNDER, 0.8, SOFFIT), box(2 * V - 0.7, UNDER, 2 * V, SOFFIT)])
    ribbed(b, (U, -V), (U, V), front.difference(box(V + v0, UNDER, V + v1, TOP + 1)))
    sweep(b, rect(-U, -V, U, V), [(0.0, 0.0), (0.012, 0.0), (0.012, 0.14), (0.0, 0.14)], UNDER, color=(226, 214, 196), mat=MATTE)
    # coping of white metal
    sweep(b, rect(-U, -V, U, V), [(0.0, -0.1), (0.05, -0.1), (0.05, 0.06), (-0.5, 0.06), (-0.5, -0.12)], TOP, color=COPING, mat=PAINT)
    inner = grow(rect(-U, -V, U, V), -0.45)
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        face(b, q, p, GARDEN - 0.02, TOP, color=(190, 186, 178), mat=MATTE, ao=0.8)


def corners(fine):
    """At the corners the courses show their ends, a hand's breadth of teeth against the sky."""
    tooth = dict(color=(206, 192, 172), mat=MATTE)
    h, w = 0.11, 0.075
    zero = 82.2 - NAVD  # the courses follow the height in the scene, see solid.frag.glsl
    level = lambda y0, y1: np.arange(np.ceil((y0 + zero) / h) * h, y1 + zero - h, h) - zero
    v0, v1 = artfront.GATE
    for y in level(UNDER + 0.14, TOP - 0.1):
        for u, v in ((-U, V), (-U, -V), (U, V), (U, -V)):
            fine.box((u - np.sign(u) * 0.02, y + h * 0.56, -(v - np.sign(v) * 0.02)), (0.09, w, 0.09), **tooth)
        if y > SOFFIT:
            for v in (v0 - 0.02, v1 + 0.02):
                fine.box((U - 0.02, y + h * 0.56, -v), (0.09, w, 0.09), **tooth)
    for y in level(FOOT, UNDER):
        d = (UNDER - y - h / 2) * LEAN
        for s in (-1, 1):
            fine.box((EDGE_U - d + 0.01, y + h * 0.56, -s * (EDGE_V + d - 0.01)), (0.12, w, 0.12), **tooth)


def build():
    b, fine = MeshBuilder("artmuseum"), MeshBuilder("artmuseum-fine")
    b.ground = fine.ground = -1.5
    foot(b)
    box_(b)
    corners(fine)
    artcourt.build(b, fine)
    artfront.build(b, fine)
    artroof.build(b, fine)
    return b, fine
