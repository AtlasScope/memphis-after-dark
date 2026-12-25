"""Memphis Art Museum on the bluff at Union Avenue, open since 6 December 2026: the brick box on its sloping foot.

Axes and heights are explained in artparts.py. The plan follows an aerial of late 2026 that was fitted to lidar roof corners
around it (error under a metre); heights are scaled from photographs taken from the river and the street. No drawing was
available. The foot, the court, the street side, the roof and the paving have modules of their own.
"""
import numpy as np
from shapely.geometry import box

from . import artcourt, artfoot, artfront, artroof
from .artparts import *

# Strips of windows in the north wall: from, to, sill, head; panes in groups of eight between piers of timber.
STRIPS = ((-28.4, 24.3, 4.4, 6.0), (-18.9, 40.6, 0.85, 2.45))
GROUP, PERIOD, FIRST = 7.85, 9.43, 1.67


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


def strips(b, fine):
    """Two long recesses in the north wall, one above the other but shifted; returns their holes in the wall's own metres."""
    d = 0.62
    pane = b.glazing(bay=GROUP / 8, storey=1.6, w=GROUP / 8 - 0.05, h=1.52, recess=0.04, frame=BRONZE, glass=(38, 36, 33), mirror=0.16, blinds=0.15, level=0.013, cool=0.35, use=OFFICE)
    wood = dict(color=(176, 124, 78), mat=WOOD)
    holes = []
    for u0, u1, y0, y1 in STRIPS:
        holes.append(box(U - u1, y0, U - u0, y1))
        for q in ([(u1, V, y0), (u0, V, y0), (u0, V - d, y0), (u1, V - d, y0)], [(u1, V - d, y1), (u0, V - d, y1), (u0, V, y1), (u1, V, y1)],
                  [(u1, V, y0), (u1, V - d, y0), (u1, V - d, y1), (u1, V, y1)], [(u0, V - d, y0), (u0, V, y0), (u0, V, y1), (u0, V - d, y1)]):
            quad(b, [up(p[:2], p[2]) for p in q], color=(196, 178, 154), mat=MATTE, ao=0.65)
        at = u0
        for k in range(-4, 6):
            a, c = max(FIRST + k * PERIOD, u0), min(FIRST + k * PERIOD + GROUP, u1 - 0.8)
            if c - a < 1.0:
                continue
            if a > at:
                boards(b, (a, V - d), (at, V - d), box(0, y0, a - at, y1), color=wood["color"], ao=0.75)
            face(b, (c, V - d), (a, V - d), y0, y1, part=pane, rows=1, cols=round((c - a) / GROUP * 8), color=BRONZE, mat=PAINT)
            for i in range(1, round((c - a) / GROUP * 8)):  # slender fins before the panes
                post(fine, (a + (c - a) * i / round((c - a) / GROUP * 8), V - d + 0.1), y0, y1, 0.05, 0.16, color=wood["color"], ao=0.8)
            at = c
        boards(b, (u1, V - d), (at, V - d), box(0, y0, u1 - at, y1), color=wood["color"], ao=0.75)
    return shapely.unary_union(holes)


def box_(b, fine):
    """The upper box: ribbed brick all round over a pale lip, open to Front Street below a deep brick band."""
    v0, v1 = artfront.GATE
    ribbed(b, (-U, V), (-U, -V), box(0, UNDER, 2 * V, TOP).difference(shapely.unary_union(windows(b))))
    ribbed(b, (U, V), (-U, V), box(0, UNDER, 2 * U, TOP).difference(strips(b, fine)))
    ribbed(b, (-U, -V), (U, -V), box(0, UNDER, 2 * U, TOP))
    front = shapely.unary_union([box(0, SOFFIT, 2 * V, TOP), box(0, UNDER, 0.8, SOFFIT), box(2 * V - 0.7, UNDER, 2 * V, SOFFIT)])
    ribbed(b, (U, -V), (U, V), front.difference(box(V + v0, UNDER, V + v1, TOP + 1)))
    sweep(b, rect(-U, -V, U, V), [(0.0, 0.0), (0.012, 0.0), (0.012, 0.14), (0.0, 0.14)], UNDER, color=(226, 214, 196), mat=MATTE)
    # coping of white metal
    sweep(b, rect(-U, -V, U, V), [(0.0, -0.1), (0.05, -0.1), (0.05, 0.06), (-0.5, 0.06), (-0.5, -0.12)], TOP, color=COPING, mat=PAINT)
    inner = grow(rect(-U, -V, U, V), -0.45)
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        face(b, q, p, GARDEN - 0.4, TOP, color=(190, 186, 178), mat=MATTE, ao=0.8)


def corners(fine):
    """At the corners the courses show their ends, a hand's breadth of teeth against the sky."""
    tooth = dict(color=(192, 176, 154), mat=MATTE)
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
        d = UNDER - y - h / 2
        for s in (-1, 1):
            fine.box((EDGE_U - d * WEST_LEAN + 0.01, y + h * 0.56, -s * (EDGE_V + d * LEAN - 0.01)), (0.12, w, 0.12), **tooth)


def build():
    b, fine = MeshBuilder("artmuseum"), MeshBuilder("artmuseum-fine")
    b.ground = fine.ground = -1.5
    artfoot.build(b, fine)
    box_(b, fine)
    corners(fine)
    artcourt.build(b, fine)
    artfront.build(b, fine)
    artroof.build(b, fine)
    return b, fine
