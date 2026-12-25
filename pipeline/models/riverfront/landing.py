"""The building above the Mud Island marina: a flat-roofed range along the road, two halls whose roofs rise from the harbour,
and the long stair down the bank to the covered docks.

Plan and heights are fitted to the 2017 lidar (both roof planes within 8 cm, slope 0.336); the slots high in the west walls,
the roof plant and the domes are read in the June 2025 imagery. No photograph of its walls was found: their windows and
doors are guessed. Drawn in axes of its own, in metres: s along the road towards the south, t towards the harbour.
"""
import numpy as np
from shapely.geometry import Polygon, box

from .kit import *
from .skin import lay, soil

Y = lambda z: z - NAVD
ROAD, HARBOUR, ZERO = np.array((0.453, -0.892)), np.array((0.892, 0.453)), np.array((207.0, 621.2))
FLAT, HIGH, SLOPE, LINE = 76.4, 81.45, 0.336, 1.6  # roof deck, upper edge of the halls, their fall, the line that edge stands on
STEEP = float(np.hypot(1, SLOPE))
FLOOR = 71.8  # of the range, a step above the road
PALE = (204, 192, 172)
WALL = dict(color=(178, 158, 134), mat=CONCRETE)
RAIL = dict(h=1.1, post=2.4, kind="rails", color=(136, 126, 110))

RANGE = [(0, LINE), (0, -16.4), (28.4, -16.4), (28.4, -7.5), (39.2, -7.5), (39.2, -16.4), (65, -16.4), (65, -5), (52, -5), (52, LINE), (37, LINE), (37, 7.4), (31, 7.4), (31, LINE)]
NORTH = [(-5.7, LINE), (31, LINE), (30.7, 14.8), (6.5, 14.8)]
SOUTH = [(37, LINE), (54.7, LINE), (55, 3.2), (43.9, 13.8), (37.2, 13.7)]
STAIR, FALL = np.array((235.6, 598.6)), np.array((0.8944, 0.4472))  # where the stair down the bank starts, and which way it runs


def at(s, t):
    return ZERO + ROAD * s + HARBOUR * t


def plan(points):
    return [tuple(at(*p)) for p in points]


OUTLINE = [tuple(p) for p in shapely.union_all([Polygon(plan(r)).buffer(0.05, join_style="mitre") for r in (RANGE, NORTH, SOUTH)]).exterior.coords[:-1]]


def build(b, fine):
    office = b.glazing(3.2, FLAT - FLOOR, 1.7, 1.7, lift=0.1, recess=0.18, mull=(0.85, 0), frame=(90, 86, 80), glass=(46, 54, 60), mirror=0.25, blinds=0.4, level=0.012, use=OFFICE)
    wide = b.glazing(3.4, 6.0, 2.7, 3.3, lift=-0.5, recess=0.25, mull=(1.35, 1.65), frame=(90, 86, 80), glass=(46, 58, 66), mirror=0.35, blinds=0.15, level=0.014, use=CIVIC)
    slot = b.glazing(2.0, 2.4, 1.92, 2.32, recess=0.05, frame=(70, 70, 70), glass=(34, 40, 46), mirror=0.3, blinds=0.0, level=0.012, use=CIVIC)
    for (s0, t0), (s1, t1) in zip(RANGE, RANGE[1:] + RANGE[:1]):
        if t0 == t1 == LINE:
            continue  # stands inside a hall
        p, q = at(s0, t0), at(s1, t1)
        part = wide if t0 == t1 == 7.4 else 0 if t0 > -5 and s0 != 52 else office
        face(b, p, q, Y(68.6), Y(FLOOR), **WALL)
        face(b, p, q, Y(FLOOR), Y(FLAT), part=part, margin=0.9 if part == office else 0.2, **WALL)
    flat_roof(b, plan(RANGE), Y(FLAT), parapet=0.55, color=(124, 126, 120), wall=WALL["color"], wall_mat=CONCRETE, coping=PALE)
    hall(b, NORTH, [(6.0, 22.4)], slot, wide)
    hall(b, SOUTH, [(38.4, 42.4), (49.8, 53.6)], slot, wide)
    plant(b, fine)
    bank_stair(b, fine)


def hall(b, ring, slots, slot, harbour):
    """A hall under one roof plane. Its high wall looks over the flat roof through slots, its low wall at the harbour."""
    top = lambda t: Y(HIGH - SLOPE * (t - LINE))
    for (s0, t0), (s1, t1) in zip(ring, ring[1:] + ring[:1]):
        p, q = at(s0, t0), at(s1, t1)
        if t0 == t1 == LINE:
            cut_wall(b, p, q, Y(68.6), top(LINE), [box(a - s0, Y(78.2), c - s0, Y(80.6)) for a, c in slots], 0.35, behind=dict(part=slot, color=(84, 82, 80), mat=PAINT), **WALL)
        elif abs(t0 - t1) < 0.5:
            face(b, p, q, Y(67.0), Y(70.9), **WALL)
            face(b, p, q, Y(70.9), top(max(t0, t1)), part=harbour, margin=0.6, **WALL)
        else:
            along, low = float(np.hypot(*(q - p))), Y(67.0)
            quad(b, [up(p, low), up(q, low), up(q, top(t1)), up(p, top(t0))], uv=[(0, 0), (along, 0), (along, top(t1) - low), (0, top(t0) - low)], **WALL)
    # The roof: sheet metal with standing seams down the slope. Its edges stand a foot out on every side.
    lid = Polygon(ring).buffer(0.35, join_style="mitre")
    start, along = up(at(0, LINE), top(LINE)), np.array(up(ROAD, 0))
    rise = up(-HARBOUR, SLOPE)
    turned = shapely.affinity.affine_transform(lid, [-1, 0, 0, -STEEP, 0, LINE * STEEP])
    sheet(b, turned, start, -along, rise, front=0.3, back=0.0, side=dict(color=(106, 102, 96), mat=PAINT), uv=lambda q: np.stack(seam(q[:, 0] + 80, 2 - q[:, 1]), 1), color=(140, 141, 141), mat=MIRROR)
    below = shapely.affinity.affine_transform(lid.difference(Polygon(ring)), [1, 0, 0, -STEEP, 0, LINE * STEEP])
    sheet(b, below, start, along, rise, color=(150, 138, 122), mat=PAINT, ao=0.6)


def plant(b, fine):
    """Air handlers in a row before the high walls, and the domes between them."""
    rng = np.random.default_rng(8)
    for e, n, size in ((206.9, 612.9, 2.6), (209.3, 607.9, 2.3), (215.5, 597.6, 2.9), (218.3, 592.4, 2.9), (220.2, 587.0, 2.4), (223.0, 581.2, 2.0), (224.4, 577.9, 2.1)):
        h = 1.4 + rng.uniform(0, 0.4)
        b.box((e, Y(FLAT) + 0.1 + h / 2, -n), (size, h, size * 0.85), yaw=0.47, color=(176, 184, 176), mat=CORRUGATED)
        fine.lathe([(size * 0.34, Y(FLAT) + 0.1 + h), (size * 0.32, Y(FLAT) + 0.35 + h), (size * 0.26, Y(FLAT) + 0.22 + h), (0, Y(FLAT) + 0.22 + h)], (e, 0, -n), sides=12, color=(120, 126, 124), mat=METAL)
    for e, n in ((208.2, 616.4), (202.8, 613.6), (208.0, 604.3), (209.7, 601.0), (222.1, 590.3), (221.4, 583.4), (220.5, 570.9), (206.0, 591.0)):
        fine.lathe([(0.62, Y(FLAT)), (0.62, Y(FLAT) + 0.35), (0.42, Y(FLAT) + 0.62), (0, Y(FLAT) + 0.72)], (e, 0, -n), sides=10, color=(226, 228, 224), mat=PAINT)


def bank_stair(b, fine):
    """Two metres of concrete steps sunk into the bank, 10 m down to where the covered docks begin, and the ramp beside them."""
    left = np.array((-FALL[1], FALL[0]))
    spot = lambda s, o: STAIR + FALL * s + left * o
    ground = soil((230, 590, 280, 625))
    line = [(1.6, 70.5), (4.6, 68.6), (13.0, 65.95), (14.4, 65.95), (24.0, 62.85), (25.4, 62.85), (34.4, 60.0), (37.6, 60.0)]
    stone = dict(color=(176, 168, 154), mat=CONCRETE)
    for (s0, h0), (s1, h1) in zip(line, line[1:]):
        n = max(1, round((h0 - h1) / 0.165))
        for k in range(n):
            a, c = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
            y, low = Y(h0 + (h1 - h0) * k / n), Y(h0 + (h1 - h0) * (k + 1) / n)
            into = b if h0 == h1 else fine
            quad(into, [up(spot(a, 1.5), y), up(spot(a, -0.5), y), up(spot(c, -0.5), y), up(spot(c, 1.5), y)], **stone)
            if h0 > h1:
                quad(into, [up(spot(c, -0.5), low), up(spot(c, 1.5), low), up(spot(c, 1.5), y), up(spot(c, -0.5), y)], **stone)
        if h0 > h1:  # from afar the flight is a slope just under its steps
            quad(b, [up(spot(s0, 1.5), Y(h0) - 0.17), up(spot(s0, -0.5), Y(h0) - 0.17), up(spot(s1, -0.5), Y(h1) - 0.17), up(spot(s1, 1.5), Y(h1) - 0.17)], **stone)
    rim = lambda s, side: 0.18 + max(float(ground(*spot(s, 0.5 + side * o))) for o in (1.0, 1.3, 1.9))  # the bank beside the cut
    for side in (-1, 1):  # low walls that hold the bank back, a rail on each
        for s0, s1 in zip(np.arange(1.6, 34, 2.4), np.arange(4.0, 38, 2.4)):
            box_between(b, [spot(s, 0.5 + side * o) for s, o in ((s0, 1.0), (s1, 1.0), (s1, 1.25), (s0, 1.25))], (rim(s0, side), rim(s1, side)), 2.2, stone)
        railing(fine, [(*spot(s, 0.5 + side * 1.12), rim(s, side)) for s in np.arange(1.6, 36, 4.8)], **RAIL)
    railing(fine, [(*spot(s, -4.0), float(ground(*spot(s, -4.0)))) for s in np.arange(0.6, 36, 4.8)], **RAIL)
    lay(b, Polygon([spot(0.4, -0.8), spot(0.4, -3.9), spot(36, -3.9), spot(36, -0.8)]), ground, lift=0.05, color=(166, 154, 136), mat=CONCRETE, cell=1.0)


def box_between(b, ring, top, deep, look):
    """A wall whose top slopes along its length. ring: near side out and back, top: heights at both ends."""
    r = ring if Polygon(ring).exterior.is_ccw else [ring[1], ring[0], ring[3], ring[2]]
    h = top if r is ring else top[::-1]
    y = [h[0], h[1], h[1], h[0]]
    quad(b, [up(p, t) for p, t in zip(r, y)], **look)
    for k in range(4):
        m = (k + 1) % 4
        quad(b, [up(r[k], y[k] - deep), up(r[m], y[m] - deep), up(r[m], y[m]), up(r[k], y[k])], **look)
