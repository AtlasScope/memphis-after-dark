"""Cotton Row: the five old fronts on the east side of Front Street between Monroe and Union.

Axes: u away from Front Street, v northwards along it, heights above 81.0 m NAVD88. Party walls, roof falls and skylights come
from the 2017 lidar; window groups, arches and colours of the upper floors were measured in an aerial photograph of
February 2026 whose camera was solved. The shopfronts are hidden there by trees and by the art museum, so they are guessed.
"""
import numpy as np
import shapely
from shapely.geometry import Polygon

from .kit import *

CENTER, GROUND = (478.0, -190.0, -18.1), 81.0
WEST, EAST = -10.3, 33.4
STONE_GREY, CONCRETE_WHITE = (174, 156, 133), (222, 218, 206)
ORANGE_BRICK, ROSE_BRICK, DARK_BRICK, PALE_STONE = (158, 102, 80), (158, 112, 96), (114, 90, 80), (202, 195, 180)
LOTS = dict(white=(108.7, 131.0), arches=(92.6, 108.7), tall=(58.2, 80.6), narrow=(50.2, 58.2), corner=(34.4, 50.2))
ENDS = dict(white=28.5, arches=EAST, tall=EAST, narrow=EAST, corner=EAST)  # the tavern on Monroe Avenue begins behind the first
ROOF = dict(color=(214, 211, 204), mat=MATTE)
OLD = dict(use=WAREHOUSE, cool=0.0)


def front(b, v1, s0, s1, y0, y1, **kw):
    """A piece of a west front: s0 to s1 metres from its northern end v1."""
    face(b, (WEST, v1 - s0), (WEST, v1 - s1), y0, y1, **kw)


def shell(b, lot, foot, top, back, fall, side, rear, stories=3, parapet=0.7):
    """Side and rear walls with a roof that falls to the alley, seen above the neighbours."""
    v0, v1 = LOTS[lot]
    kw = dict(color=side, mat=BRICK)
    for v, s in ((v0, 1), (v1, -1)):
        p, q = ((WEST, v), (back, v)) if s > 0 else ((back, v), (WEST, v))
        a, c = (top, top - fall) if s > 0 else (top - fall, top)
        n = back - WEST
        quad(b, [up(p, -1.5), up(q, -1.5), up(q, c + parapet), up(p, a + parapet)], uv=[(0, 0), (n, 0), (n, c + parapet + 1.5), (0, a + parapet + 1.5)], **kw)
        w = v + 0.35 * s
        p, q = ((back, w), (WEST, w)) if s > 0 else ((WEST, w), (back, w))
        a, c = (top - fall, top) if s > 0 else (top, top - fall)
        quad(b, [up(p, a), up(q, c), up(q, c + parapet), up(p, a + parapet)], uv=[(0, 0), (n, 0), (n, parapet), (0, parapet)], **kw)
        e, f = ((WEST, v), (back, v)), ((WEST, w), (back, w))
        pts = [up(e[0], top + parapet), up(e[1], top - fall + parapet), up(f[1], top - fall + parapet), up(f[0], top + parapet)]
        quad(b, pts if s > 0 else pts[::-1], color=(150, 144, 134), mat=CONCRETE)
    part = b.glazing(3.6, 4.2, 1.2, 2.1, recess=0.25, mull=(0.6, 1.05), frame=(120, 112, 100), glass=(30, 32, 34), blinds=0.3, arch=0.35, level=0.007, **OLD)
    face(b, (back, v0), (back, v1), -1.5, foot, **(kw | dict(color=rear)))
    face(b, (back, v0), (back, v1), foot, top - fall + 0.1, part=part, rows=stories, margin=0.6, **(kw | dict(color=rear)))
    pts = [up((WEST, v0), top), up((back, v0), top - fall), up((back, v1), top - fall), up((WEST, v1), top)]
    quad(b, pts, uv=[(0, 0), (n, 0), (n, v1 - v0), (0, v1 - v0)], **ROOF)
    face(b, (WEST + 0.4, v1), (WEST + 0.4, v0), top - 0.1, top + parapet, **(kw | dict(ao=0.7)))


def shopfronts(b, v1, length, foot, top, bays, stone, glass_color=(24, 28, 30), lit=0.02, seed=0.2):
    """Glass between piers under a beam. The seed picks what stands behind it: 0.2 and 0.8 curtains, 0.45 and 0.65 goods."""
    part = b.glazing(length / bays, top - foot, length / bays - 0.9, top - foot - 0.75, lift=-0.1, recess=0.45, mull=((length / bays - 0.9) / 3, 2.5), bar=0.08, frame=(58, 56, 52), glass=glass_color, mirror=0.15, blinds=0.15, level=lit, shop=True, seed=seed, **OLD)
    front(b, v1, 0, length, foot - 2.5, foot, **stone)
    front(b, v1, 0, length, foot, top, part=part, cols=bays, rows=1, **stone)


def white(b, fine):
    """Concrete front of 1936 at the corner of Monroe: three floors of wide steel windows."""
    v0, v1 = LOTS["white"]
    back, end = 14.6, ENDS["white"]
    kw = dict(color=CONCRETE_WHITE, mat=CONCRETE)
    part = b.glazing(5.57, 4.1, 3.8, 2.25, lift=0.15, recess=0.3, mull=(0.95, 0.75), bar=0.05, frame=(64, 68, 66), glass=(34, 44, 42), mirror=0.25, blinds=0.35, level=0.013, cool=0.4, use=OFFICE)
    shop = b.glazing(5.57, 4.0, 4.2, 2.9, lift=-0.2, recess=0.4, mull=(1.4, 2.2), bar=0.06, frame=(58, 60, 58), glass=(26, 30, 30), mirror=0.2, blinds=0.1, level=0.02, shop=True, use=OFFICE, seed=0.8)
    for p, q, n in (((back, v1), (WEST, v1), 4), ((WEST, v1), (WEST, v0), 4)):
        face(b, p, q, -1.5, 0.0, **kw)
        face(b, p, q, 0.0, 3.9, part=shop, cols=n, rows=1, **kw)
        face(b, p, q, 3.9, 10.9, part=part, cols=n, rows=2, **kw)
        face(b, p, q, 10.9, 11.25, **kw)
        piers(b, p, q, 0.0, 11.9, n, w=1.0, d=0.18, **kw)
        length = float(np.linalg.norm(np.subtract(q, p)))
        t = np.subtract(q, p) / length
        o = np.array([t[1], -t[0]])
        for k in range(int(length / 0.7)):  # small blocks along the parapet
            c = np.array(p) + t * (k + 0.5) * 0.7 + o * 0.05
            fine.box(up(c, 12.7), (0.34, 0.26, 0.12), yaw=float(np.arctan2(-t[1], t[0])), **kw)
    face(b, (back, v0), (back, v1), 8.8, 11.25, color=(170, 160, 146), mat=BRICK)
    ring_ = [(WEST, v0), (back, v0), (back, v1), (WEST, v1)]
    flat_roof(b, ring_, 11.25, parapet=1.75, thick=0.3, color=(212, 210, 204), wall=CONCRETE_WHITE, wall_mat=CONCRETE, coping=(210, 206, 196), out=0.05)
    low = [(back, v0), (end, v0), (end, v1), (back, v1)]
    side = b.glazing(4.7, 4.3, 3.2, 2.2, recess=0.3, mull=(0.8, 0.75), bar=0.05, frame=(64, 68, 66), glass=(34, 44, 42), mirror=0.2, blinds=0.35, level=0.012, cool=0.4, use=OFFICE)
    face(b, (end, v1), (back, v1), -1.5, 0.2, **kw)
    face(b, (end, v1), (back, v1), 0.2, 9.0, part=side, cols=3, rows=2, **kw)
    face(b, (end, v0), (end, v1), -1.5, 9.0, color=(170, 160, 146), mat=BRICK)
    flat_roof(b, low, 8.95, parapet=0.7, thick=0.3, color=(206, 203, 196), wall=CONCRETE_WHITE, wall_mat=CONCRETE, coping=(210, 206, 196), out=0.04)
    for u, v, s in ((0.0, 123.0, 2.6), (5.6, 123.4, 2.4), (5.2, 117.4, 2.6)):
        b.box((u, 12.2, -v), (s, 1.8, s), yaw=0.6, color=(196, 198, 196), mat=PAINT)
    b.box((11.3, 12.2, -111.1), (6.2, 4.4, 2.8), color=(196, 190, 178), mat=CONCRETE)  # stair head
    b.box((18.4, 9.9, -114.0), (3.0, 1.9, 2.4), color=(196, 198, 196), mat=PAINT)


def arches(b, fine):
    """Red brick front with two wide arches under a stepped parapet and round turrets at the corners; empty since long."""
    v0, v1 = LOTS["arches"]
    length = v1 - v0
    brick, stone = dict(color=ORANGE_BRICK, mat=BRICK), dict(color=PALE_STONE, mat=STONE)
    dark = b.glazing(1.45, 1.6, 1.38, 1.5, bar=0.09, recess=0.05, frame=PALE_STONE, glass=(28, 40, 38), mirror=0.2, blinds=0.1, level=0.0, **OLD)
    shell(b, "arches", 0.3, 15.15, EAST, 2.4, DARK_BRICK, (140, 106, 92))
    shopfronts(b, v1, length, 0.0, 4.5, 4, stone, lit=0.0)
    row = b.glazing(1.95, 3.6, 1.3, 2.2, recess=0.35, mull=(0, 1.1), bar=0.08, frame=(96, 90, 80), glass=(24, 28, 28), blinds=0.3, level=0.0, **OLD)
    front(b, v1, 0, length, 4.5, 8.3, part=row, cols=8, rows=1, color=(178, 166, 148), mat=STONE)
    front(b, v1, 0, length, 8.3, 9.4, **brick)
    b.beam((WEST - 0.06, 8.3, -v1), (WEST - 0.06, 8.3, -v0), 0.4, 0.36, **stone)
    b.beam((WEST - 0.06, 9.5, -v1), (WEST - 0.06, 9.5, -v0), 0.5, 0.3, **stone)
    wide = [arch_shape(s, 4.3, 9.75, 12.8, rise=2.15) for s in (2.65, length - 3.35)]
    mid = [shapely.box(s - 0.85, 9.75, s + 0.85, 12.5) for s in (6.35, 8.75)]
    cut_wall(b, (WEST, v1), (WEST, v0), 9.4, 14.3, wide + mid, depth=0.45, behind=dict(part=dark, color=PALE_STONE, mat=PAINT), **brick)
    for s in (2.65, length - 3.35):
        t = np.linspace(0, np.pi, 17)
        arc = [(WEST - 0.05, 9.75, -(v1 - s + 2.32))] + [(WEST - 0.05, 10.65 + 2.32 * np.sin(a), -(v1 - s + 2.32 * np.cos(a))) for a in t] + [(WEST - 0.05, 9.75, -(v1 - s - 2.32))]
        b.tube(arc, 0.2, sides=5, **stone)
        for a in np.linspace(0, np.pi, 8)[1:-1]:  # the fan
            fine.beam((WEST + 0.3, 10.65, -(v1 - s)), (WEST + 0.3, 10.65 + 2.1 * np.sin(a), -(v1 - s) - 2.1 * np.cos(a)), 0.09, 0.09, **stone)
        fine.beam((WEST + 0.3, 10.65, -(v1 - s) - 2.1), (WEST + 0.3, 10.65, -(v1 - s) + 2.1), 0.12, 0.12, **stone)
    front(b, v1, 0, length, 14.3, 15.35, color=(172, 164, 152), mat=STONE)
    b.box((-7.6, 15.25, -(v0 + v1) / 2), (4.6, 0.6, length - 1.0), **ROOF)
    b.beam((WEST - 0.12, 14.6, -v1), (WEST - 0.12, 14.6, -v0), 0.6, 0.28, color=(172, 164, 152), mat=STONE)
    for k in range(7):  # stepped crest
        s = 1.2 + k * (length - 2.4) / 6
        h = 0.3 + 0.3 * (k == 3) + 0.1 * (k % 2 == 0)
        b.box((WEST + 0.18, 15.35 + h / 2, -(v1 - s)), (0.36, h, 1.5), color=(172, 164, 152), mat=STONE)
        fine.lathe([(0.0, 0.0), (0.2, 0.06), (0.2, 0.22), (0.0, 0.5)], (WEST + 0.18, 15.35 + h, -(v1 - s)), sides=8, color=(172, 164, 152), mat=STONE)
    for v in (v1 - 0.45, v0 + 0.45):
        b.lathe([(0.1, 8.9), (0.52, 9.7), (0.52, 15.5), (0.62, 15.6), (0.62, 15.9), (0.0, 17.0)], (WEST - 0.05, 0, -v), sides=12, color=(150, 118, 100), mat=BRICK)
    b.box((-4.4, 16.4, -106.2), (4.4, 3.2, 3.8), color=(150, 96, 78), mat=BRICK)
    equipment(b, [(2, v0 + 1), (30, v0 + 1), (30, v1 - 1), (2, v1 - 1)], 14.2, seed=8, density=0.8, big=False)


def tall(b, fine):
    """Grey stone front: an arcade of nine arches in threes, groups of five narrow windows above, a deep blank attic."""
    v0, v1 = LOTS["tall"]
    length = v1 - v0
    stone = dict(color=STONE_GREY, mat=STONE)
    shell(b, "tall", 0.8, 19.4, EAST, 1.15, DARK_BRICK, (134, 102, 90), stories=4, parapet=0.8)
    shopfronts(b, v1, length, 0.6, 5.7, 6, stone, lit=0.02, seed=0.45)
    slim = b.glazing(1.22, 4.2, 0.86, 3.3, recess=0.45, mull=(0, 1.65), bar=0.07, frame=(182, 176, 162), glass=(34, 42, 40), mirror=0.2, blinds=0.5, level=0.011, **OLD)
    arch = b.glazing(2.25, 7.3, 1.55, 6.35, lift=0.1, recess=0.5, mull=(0.78, 1.59), bar=0.09, frame=(182, 176, 162), glass=(30, 36, 36), mirror=0.2, blinds=0.4, arch=1.0, level=0.012, **OLD)
    centers = [4.25, 11.25, 18.25]
    for y0, y1, part, cols, w in ((6.1, 13.4, arch, 3, 6.75), (13.4, 17.6, slim, 5, 6.1)):
        s = 0.0
        for c in centers:
            front(b, v1, s, c - w / 2, y0, y1, **stone)
            front(b, v1, c - w / 2, c + w / 2, y0, y1, part=part, cols=cols, rows=1, **stone)
            s = c + w / 2
        front(b, v1, s, length, y0, y1, **stone)
    front(b, v1, 0, length, 5.7, 6.1, **stone)
    front(b, v1, 0, length, 17.6, 20.2, **stone)
    for y, h, d in ((5.9, 0.4, 0.5), (13.5, 0.26, 0.3), (17.7, 0.22, 0.24), (18.95, 0.3, 0.42), (19.95, 0.46, 0.75)):
        b.beam((WEST - 0.04, y, -v1), (WEST - 0.04, y, -v0), d, h, **stone)
    spring = 12.25
    for c in centers:
        for k in (-1, 0, 1):
            v = v1 - (c + 2.25 * k)
            half = [(0.7 * np.cos(a), 0.7 * np.sin(a)) for a in np.linspace(0, np.pi, 9)]
            sheet(b, Polygon(half), (WEST, spring, -v), (0, 0, 1), (0, 1, 0), 0.02, back=-0.3, color=PALE_STONE, mat=STONE)
            for a in np.linspace(0.15, np.pi - 0.15, 7):
                fine.beam((WEST - 0.04, spring + 0.04, -v), (WEST - 0.06, spring + 0.02 + 0.66 * np.sin(a), -v + 0.66 * np.cos(a)), 0.05, 0.07, color=(176, 168, 152), mat=STONE)
            t = np.linspace(0, np.pi, 11)
            fine.tube([(WEST - 0.05, spring + 0.92 * np.sin(a), -v + 0.92 * np.cos(a)) for a in t], 0.1, sides=4, **stone)
    for u, w in ((-4.0, 1.5), (3.6, 1.5), (9.4, 1.5)):  # windows of the side wall, closed with pale boards
        for y in (4.4, 10.2, 15.4):
            b.box((u, y, -v1 - 0.01), (w, 2.9 if y > 15 else 2.4, 0.06), color=(168, 158, 146), mat=PAINT)
    for u, v, w, d, h in ((7.4, 67.9, 4.0, 3.6, 4.8), (12.2, 67.8, 5.4, 3.4, 4.6), (29.2, 70.0, 6.2, 4.6, 4.8), (-1.6, 70.0, 9.6, 6.4, 1.4), (10.0, 71.8, 9.4, 3.0, 1.7), (20.4, 69.8, 6.0, 5.4, 0.9), (5.6, 76.7, 1.7, 1.5, 1.5), (11.4, 76.7, 1.8, 1.7, 1.5), (15.6, 76.7, 1.7, 1.5, 1.5), (22.0, 76.8, 2.6, 1.5, 1.5)):
        b.box((u, 18.8 + h / 2, -v), (w, h, d), color=(190, 188, 180), mat=PAINT)
    equipment(b, [(-8, v0 + 1), (26, v0 + 1), (26, v0 + 6), (-8, v0 + 6)], 18.8, seed=21, density=1.6, big=False)
    equipment(b, [(-4, v1 - 6), (26, v1 - 6), (26, v1 - 1), (-4, v1 - 1)], 18.8, seed=22, density=1.6, big=False)


def narrow(b, fine):
    """Two old houses at the Union end: a narrow one with a metal cornice, and the corner with its north-facing skylights."""
    v0, v1 = LOTS["narrow"]
    brick = dict(color=ORANGE_BRICK, mat=BRICK)
    shell(b, "narrow", 1.0, 15.45, EAST, 3.15, DARK_BRICK, (142, 108, 94))
    shopfronts(b, v1, v1 - v0, 1.0, 5.2, 3, dict(color=(120, 84, 72), mat=BRICK), lit=0.018, seed=0.8)
    pane = dict(frame=(214, 208, 196), glass=(60, 66, 68), mirror=0.1, blinds=0.7, recess=0.25, level=0.01, **OLD)
    two = b.glazing(0.98, 3.5, 0.86, 2.0, lift=0.1, mull=(0, 1.0), bar=0.07, **pane)
    front(b, v1, 0, v1 - v0, 5.2, 6.8, **brick)
    for y0 in (6.8, 10.3):
        s = 0.0
        for a, c, n in ((0.45, 2.41, 2), (2.55, 5.49, 3), (5.63, 7.59, 2)):
            front(b, v1, s, a, y0, y0 + 3.5, **brick)
            front(b, v1, a, c, y0, y0 + 3.5, part=two, cols=n, rows=1, **brick)
            s = c
        front(b, v1, s, v1 - v0, y0, y0 + 3.5, **brick)
    front(b, v1, 0, v1 - v0, 13.8, 16.0, **brick)
    b.beam((WEST - 0.2, 15.75, -v1 + 0.1), (WEST - 0.2, 15.75, -v0 - 0.1), 0.7, 0.55, color=(78, 70, 68), mat=PAINT)
    for u, w in ((2.0, 2.2), (15.4, 3.0)):
        b.box((u, 15.4 - 0.0726 * (u - WEST), -54.2), (w, 1.1, 2.0), color=(74, 66, 62), mat=PAINT)
    v0, v1 = LOTS["corner"]
    rose = dict(color=ROSE_BRICK, mat=BRICK)
    shell(b, "corner", 1.3, 16.4, EAST, 1.6, ROSE_BRICK, (146, 112, 98))
    shopfronts(b, v1, v1 - v0, 1.3, 5.8, 5, rose, lit=0.0)
    slim = b.glazing(2.257, 4.35, 1.05, 3.0, lift=0.05, mull=(0, 1.5), bar=0.08, arch=0.3, frame=(196, 186, 170), glass=(36, 38, 38), mirror=0.1, blinds=0.5, recess=0.35, level=0.0, **OLD)
    front(b, v1, 0, v1 - v0, 5.8, 14.5, part=slim, cols=7, rows=2, **rose)
    front(b, v1, 0, v1 - v0, 14.5, 17.05, **rose)
    face(b, (WEST, v0 - 0.03), (EAST, v0 - 0.03), 5.8, 14.5, part=slim, cols=19, rows=2, **rose)
    face(b, (WEST, v0 - 0.03), (EAST, v0 - 0.03), 1.3, 5.8, part=b.glazing(4.37, 4.5, 2.6, 2.7, recess=0.35, mull=(0.87, 1.8), bar=0.08, frame=(70, 66, 60), glass=(26, 28, 28), blinds=0.4, level=0.0, **OLD), cols=10, rows=1, **rose)
    for p, q in (((WEST, v1), (WEST, v0)), ((WEST, v0), (EAST, v0))):
        d = np.subtract(q, p) / np.linalg.norm(np.subtract(q, p))
        o = np.array([d[1], -d[0]]) * 0.12
        fall = 1.6 if p[0] != q[0] else 0.0
        b.beam(up(np.add(p, o), 16.95), up(np.add(q, o), 16.95 - fall), 0.4, 0.34, color=(120, 84, 72), mat=BRICK)
        b.beam(up(np.add(p, o * 0.6), 5.75), up(np.add(q, o * 0.6), 5.75), 0.24, 0.24, color=(186, 176, 160), mat=STONE)
        n = int(np.linalg.norm(np.subtract(q, p)) / 1.1)
        for k in range(n):
            f = (k + 0.5) / n
            c = np.array(p) + np.subtract(q, p) * f + o * 0.9
            fine.box(up(c, 16.4 - fall * f), (0.28, 0.75, 0.24), yaw=float(np.arctan2(-d[1], d[0])), color=(110, 76, 66), mat=BRICK)
    b.box((10.1, 17.0, -48.7), (5.4, 3.3, 3.8), **rose)
    # Classing rooms needed even light: glass to the north, a slope to the south.
    glass = b.glazing(1.5, 2.3, 1.44, 2.2, bar=0.06, recess=0.03, frame=(150, 152, 150), glass=(70, 84, 88), mirror=0.35, blinds=0.0, level=0.0, **OLD)
    for u0, u1 in ((-6.6, 8.3), (12.6, 27.0), (28.6, 32.8)):
        y = lambda u: 16.4 - 1.6 * (u - WEST) / (EAST - WEST)
        lo, hi, vn, vs = y((u0 + u1) / 2) - 0.2, y((u0 + u1) / 2) + 3.45, 46.4, 39.9
        face(b, (u1, vn), (u0, vn), lo, hi, part=glass, rows=1, color=(150, 152, 150), mat=PAINT)
        quad(b, [up((u0, vs), lo), up((u1, vs), lo), up((u1, vn), hi), up((u0, vn), hi)], uv=[(0, 0), (u1 - u0, 0), (u1 - u0, 7.3), (0, 7.3)], color=(206, 203, 196), mat=MATTE)
        for u, s in ((u0, 1), (u1, -1)):
            tri = [up((u, vn), lo), up((u, vs), lo), up((u, vn), hi)]
            quad(b, tri if s > 0 else tri[::-1], uv=[(0, 0), (6.9, 0), (0, 2.4)], color=(168, 160, 148), mat=PAINT)


def build():
    b, fine = MeshBuilder("cottonrow"), MeshBuilder("cottonrow-fine")
    b.ground = fine.ground = 0.6
    white(b, fine)
    arches(b, fine)
    tall(b, fine)
    narrow(b, fine)
    return b, fine
