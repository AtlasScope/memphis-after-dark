"""Shelby County Courthouse, 1909, by James Gamble Rogers: a stone palace round a garden court.

Fourteen Ionic columns between two gabled porches face Adams Avenue. The sculptor J. Massey Rhind carved the six seated
figures beside the steps and the six standing ones over the north front. Column spacing, storey heights and the porch
come from a photograph solved against the lidar; roof heights and eaves are lidar. The south, east and west fronts are
symmetrical about u = 0.
"""
import numpy as np
import shapely

from classic import *
from figures import place as figure
from figures import place_both, throne
from flags import fly, hung, united_states

STONE_C = (200, 200, 192)
WORN = (172, 172, 164)  # the base courses have weathered darker
FIGURE, CHAIR = (212, 210, 203), (190, 190, 184)  # the figures washed pale by rain, their chairs greyer
BRICK_C = (202, 184, 152)
SLATE = (118, 121, 124)
ROOF = (184, 190, 194)
CREAM = (214, 208, 188)
BRONZE = (52, 44, 36)
S = dict(color=STONE_C, mat=STONE)
P = dict(color=STONE_C, mat=MATTE)
W = dict(color=WORN, mat=STONE)

HALF, SOUTH, NORTH = 38.2, -35.65, 36.55  # wall planes
PORCH = 5.85  # half the width of a gabled porch
FLOOR, ORDER, HEAD, EAVE = 3.60, 4.68, 13.61, 15.95
PARAPET, ROOF_Y = 17.90, 16.90
BAY = 3.546
BELT = [(0.12, 0), (0.24, 0.05), (0.24, 0.28), (0.05, 0.42)]
LEDGE = [(0.12, -0.4), (0.26, -0.34), (0.26, -0.12), (0.0, 0.0)]


def windows(m):
    kw = dict(use=CIVIC, frame=CREAM, glass=(30, 34, 36), blinds=0.45, cool=0.4)
    return {
        "low": m.glazing(BAY, ORDER_LOW, 1.70, 3.15, lift=0.17, recess=0.30, mull=(0.85, 2.35), bar=0.06, **kw),
        "high": m.glazing(BAY, ORDER_HIGH, 1.70, 2.50, lift=-0.05, recess=0.30, mull=(0.85, 1.75), bar=0.06, **kw),
        "slim": m.glazing(BAY, ORDER_LOW, 1.30, 3.00, lift=0.10, recess=0.32, mull=(0.65, 1.5), bar=0.05, **kw),
        "slim2": m.glazing(BAY, ORDER_HIGH, 1.30, 2.75, lift=0.05, recess=0.32, mull=(0.65, 1.38), bar=0.05, **kw),
        "cellar": m.glazing(BAY, 1.5, 1.25, 0.62, lift=0.0, recess=0.35, mull=(0.31, 0), bar=0.03, **kw),
        "yard": m.glazing(3.3, 4.7, 1.45, 2.7, lift=0.1, recess=0.2, mull=(0.72, 1.35), bar=0.05, **kw),
    }


SPLIT = 9.05  # between the two rows of windows
ORDER_LOW, ORDER_HIGH = SPLIT - FLOOR, HEAD - SPLIT


def beam_and_cornice(m, line, y=HEAD, **kw):
    """The three stepped bands, the frieze and the cornice over the columns."""
    course(m, line, BED, y, **(P | kw))
    return course(m, line, CROWN, y, **(P | kw))


def porch(low, stairs):
    """One gabled porch facing south, its front wall in the plane v = 0 and its middle at u = 0.

    low: height of the ground in front. stairs: the porch is an entrance with steps; otherwise a balustrade closes it.
    """
    m, f = pair("porch")
    w, inn, back = PORCH, 3.80, 2.60
    foot = low + FOOT
    # Blocks left and right of the opening, on a tall base.
    for s in (-1, 1):
        a, c = sorted((s * w, s * inn))
        ring = rect(a, 0, c, 1.6)
        for i in range(4):
            if i == 2:
                continue
            wall(m, *side(ring, i), ORDER, HEAD, **S)
        line = [(a, 1.6), (a, 0), (c, 0), (c, back)] if s < 0 else [(a, back), (a, 0), (c, 0), (c, 1.6)]
        skirt(m, line, foot, ORDER, 0.12, **W)
        course(m, line, [(0.20, 0), (0.24, 0.10), (0.20, 0.24), (0.08, 0.34), (0.0, 0.40)], ORDER, **P)
        course(m, line, [(0.0, -0.40), (0.24, -0.34), (0.28, -0.12), (0.20, 0.0)], ORDER, **W)
        course(m, line, [(0.12, 0), (0.24, 0.05), (0.24, 0.28), (0.10, 0.42)], 2.0, **W)
        # A narrow pilaster frames the opening.
        e = inn * s
        pil = [(e - 0.62 * (s < 0), 0), (e + 0.62 * (s > 0), 0)]
        ribs(m, *pil, [0.31], ORDER, HEAD - 0.55, 0.62, 0.10, **P)
        rails(m, *pil, [HEAD - 0.55], 0.14, 0.16, **P)
        rails(m, *pil, [HEAD - 0.20], 0.20, 0.20, **P)
        wall(m, *((e, back), (e, 0)) if s > 0 else ((e, 0), (e, back)), FLOOR, HEAD, **(S | {"ao": 0.62}))
    # The space behind the columns, a coffered ceiling and the door.
    wall(m, (-inn, back), (inn, back), FLOOR, HEAD, **(S | {"ao": 0.6}))
    lid(m, rect(-inn, -0.35, inn, back), FLOOR, color=(196, 194, 186), mat=STONE, ao=0.7)
    soffit(m, rect(-inn, 0.0, inn, back), HEAD - 0.02, color=(188, 187, 178), ao=0.42)
    for k in range(4):
        f.box(up((-2.85 + 1.9 * k, 1.3), HEAD - 0.10), (0.22, 0.18, 2.5), skip=("+y",), color=STONE_C, ao=0.45)
    door(m, f, back)
    # Two columns in the opening, on plinths.
    for x in (-2.44, 2.44):
        blk(m, x - 0.80, x + 0.80, -0.02, 1.35, FLOOR, ORDER, **W)
        ionic(m, f, (x, 0.60), ORDER, HEAD, 0.575, **P)
    if stairs:
        wall(m, (-inn, -0.02), (inn, -0.02), foot, FLOOR, **W)
    else:
        wall(m, (-inn, -0.02), (inn, -0.02), foot, FLOOR + 0.05, part=m.glazing(2.44, 3.0, 1.2, 1.5, recess=0.35, mull=(0.6, 0.75), frame=CREAM, use=CIVIC), cols=3, rows=2, **W)
        for x0, x1 in ((-inn, -3.24), (-1.64, 1.64), (3.24, inn)):
            blk(m, x0, x1, 0.25, 0.60, FLOOR, ORDER - 0.05, **W)
    # Beam, frieze, cornice, gable.
    line = [(-w, 1.7), (-w, 0), (w, 0), (w, 1.7)]
    beam_and_cornice(m, line)
    dentils(f, (-w, 0), (w, 0), HEAD + 1.42, d=0.22, **P)
    for s in (-1, 1):
        dentils(f, *(((-w, 1.6), (-w, 0)) if s < 0 else ((w, 0), (w, 1.6))), HEAD + 1.42, d=0.22, **P)
        wreath(f, (2.44 * s, HEAD + 1.04, 0.02), (1, 0, 0), 0.37, **P)
    lid(m, rect(-w, 0.0, w, 1.7), EAVE, **P)
    x, y1 = w + 0.72, EAVE + 2.55
    rake = lambda drop, inset=0.0: [(-x + inset, EAVE - 0.1), (x - inset, EAVE - 0.1), (x - inset, EAVE + 0.10), (0, y1 - drop), (-x + inset, EAVE + 0.10)]
    outer, middle, inner = blob(rake(0)), blob([(-x + 1.0, EAVE - 0.1), (x - 1.0, EAVE - 0.1), (0, y1 - 0.34)]), blob([(-x + 1.75, EAVE - 0.1), (x - 1.75, EAVE - 0.1), (0, y1 - 0.62)])
    o, r, t = (0, 0, 0), (1, 0, 0), (0, 1, 0)
    sheet(m, outer.difference(middle), o, r, t, front=0.70, back=0.0, **P)
    sheet(m, middle.difference(inner), o, r, t, front=0.42, back=0.0, **(P | {"ao": 0.9}))
    sheet(m, inner, o, r, t, front=0.04, color=(196, 195, 186), ao=0.78)
    figure(f, "pediment", (0, -0.05, EAVE + 0.02), (0, -1), 1.17, 5000, color=FIGURE)
    slope = np.degrees(np.arctan2(2.45, x))
    for s in (-1, 1):  # the short roof behind the gable
        v = [(s * x, EAVE + 0.10, 0.70), (0, y1, 0.70), (0, y1, -1.75), (s * x, EAVE + 0.10, -1.75)]
        m.flat(v, [(3, 2, 1, 0)] if s > 0 else [(0, 1, 2, 3)], color=SLATE, mat=MATTE)
        a, c = (s * x, EAVE + 0.10, 0.70), (s * 0.45, y1 - 0.15, 0.70)
        antefixes(f, *((a, c) if s < 0 else (c, a)), 0.44, 0.34, 0.42, **P)
        a, c = (s * (w + 0.72), EAVE, 0.70), (s * (w + 0.72), EAVE, -1.7)
        antefixes(f, *((c, a) if s < 0 else (a, c)), 0.44, 0.34, 0.42, **P)
        corner = palmette(0.9, 1.0, 5)
        sheet(f, corner, (s * (x - 0.42), EAVE + 0.12, 0.62), r, t, front=0.08, back=-0.16, **P)
    sheet(f, palmette(1.25, 1.25, 7), (0, y1 - 0.12, 0.50), r, t, front=0.10, back=-0.14, **P)
    figure(f, "helmet", (0, -0.86, y1 + 0.10), (0, -1), 1.9, 900, color=FIGURE)
    # The tall block the gable leans on.
    a = w + 0.15
    ring = rect(-a, 1.65, a, 2.35)
    for i in range(4):
        wall(m, *side(ring, i), EAVE - 0.05, 18.60, **S)
    sweep(m, ring, [(0.0, 0), (0.12, 0.02), (0.12, 0.22), (0.0, 0.26)], 18.60, **P)
    lid(m, ring, 18.86, **P)
    ribs(m, *side(ring, 0), [0.6, 2 * a - 0.6], EAVE, 18.6, 1.2, 0.18, **S)
    if stairs:
        approach(m, f, low)
    return m, f


def door(m, f, v):
    """The entrance: bronze leaves and a lattice in a carved frame under a crest, a window above."""
    a, c = (-3.8, v), (3.8, v)
    at = lambda x, y, out=0.0: ((x, y, -(v - out)), (1, 0, 0))
    frame = blob([(-1.75, FLOOR), (1.75, FLOOR), (1.75, 9.40), (-1.75, 9.40)]).difference(shapely.box(-1.09, FLOOR - 1, 1.09, 8.05))
    sheet(m, frame, *at(0, 0), (0, 1, 0), front=0.22, back=0.0, **P)
    sheet(f, frame.buffer(-0.16, join_style="mitre"), *at(0, 0), (0, 1, 0), front=0.29, back=0.2, **P)
    leaf = m.glazing(1.09, 3.3, 0.72, 2.7, recess=0.05, mull=(0.36, 0.9), frame=BRONZE, use=CIVIC, level=0.022, cool=0.0, blinds=0)
    wall(m, (-1.09, v), (1.09, v), FLOOR, 6.90, out=0.03, part=leaf, cols=2, rows=1, color=BRONZE, mat=METAL)
    wall(m, (-1.09, v), (1.09, v), 6.90, 8.05, out=0.02, color=(70, 60, 48), mat=METAL, light=0.010, prog=WITH_POWER)
    for k in range(9):
        f.box((-0.98 + 0.245 * k, 7.47, -v + 0.05), (0.05, 1.1, 0.04), color=BRONZE, mat=METAL)
    for k in range(4):
        f.box((0, 7.05 + 0.28 * k, -v + 0.05), (2.16, 0.05, 0.04), color=BRONZE, mat=METAL)
    rails(m, (-1.95, v), (1.95, v), [9.40], 0.34, 0.42, **P)
    crest = blob([(-1.7, 0), (1.7, 0), (1.55, 0.32), (1.0, 0.42), (0.62, 0.72), (0.40, 1.05), (-0.40, 1.05), (-0.62, 0.72), (-1.0, 0.42), (-1.55, 0.32)])
    sheet(m, crest, *at(0, 9.74), (0, 1, 0), front=0.20, back=0.0, **P)
    sheet(f, palmette(0.95, 1.05, 9), *at(0, 10.45), (0, 1, 0), front=0.27, back=0.05, **P)
    for s in (-1, 1):
        sheet(f, palmette(0.40, 0.45, 5), *at(1.55 * s, 9.74), (0, 1, 0), front=0.30, back=0.05, **P)
        scroll(f, (0.95 * s, 10.02, -(v - 0.21)), (s, 0, 0), 0.24, hand=s, out=0.05, **P)
    top = m.glazing(1.98, 2.3, 1.80, 2.2, recess=0.25, mull=(0.6, 1.5), bar=0.06, frame=CREAM, use=CIVIC)
    wall(m, (-0.99, v), (0.99, v), 10.35, 12.65, out=0.01, part=top, cols=1, rows=1, **P)
    # The lantern in the porch.
    f.beam((0, HEAD - 0.1, -1.2), (0, 9.0, -1.2), 0.03, 0.03, color=BRONZE, mat=METAL)
    hang = dict(center=(0, 8.1, -1.2), sides=12)
    spun(m, [(0.0, 0.06), (0.10, 0.065), (0.18, 0.11), (0.24, 0.19), (0.275, 0.30), (0.288, 0.42), (0.29, 0.62)], color=(255, 226, 180), mat=LAMP, light=2.6, prog=WITH_POWER, **hang)
    f.lathe([(0.0, -0.06), (0.05, -0.03), (0.05, 0.03), (0.12, 0.05), (0.12, 0.09)], color=BRONZE, mat=METAL, **hang)
    f.lathe([(0.29, 0.56), (0.325, 0.56), (0.325, 0.66), (0.24, 0.74), (0.16, 0.86), (0.05, 0.92), (0.04, 1.0)], color=BRONZE, mat=METAL, **hang)
    for k in np.arange(6) * np.pi / 3:
        f.tube([(r * np.cos(k), 8.1 + y, -1.2 + r * np.sin(k)) for r, y in ((0.12, 0.05), (0.262, 0.2), (0.297, 0.38), (0.302, 0.6))], 0.014, sides=4, color=BRONZE, mat=METAL)


def approach(m, f, low):
    """Steps between two pedestals. The seated figures are set by the caller, every porch has its own pair."""
    stairs(m, (0, -4.55), (0, -0.55), low, FLOOR, 7.6, color=(186, 183, 174), mat=STONE)
    wall(m, (-3.8, -0.55), (3.8, -0.55), low, FLOOR, **W)
    lid(m, rect(-3.8, -0.55, 3.8, 0.0), FLOOR, color=(186, 183, 174), mat=STONE)
    for s in (-1, 1):
        u0, u1 = sorted((3.95 * s, 5.60 * s))
        ring = rect(u0, -4.15, u1, 0.0)
        for i in (0, 1, 3):
            wall(m, *side(ring, i), low - 1.5, 3.45, **W)
        sweep(m, ring, [(0.0, 0), (0.10, 0.03), (0.10, 0.16), (0.0, 0.20)], 3.45, **W)
        lid(m, ring, 3.65, **W)
        blk(m, u0 + 0.10, u1 - 0.10, -4.0, -1.2, 3.65, SEAT, **P)


SEAT, TALL = 4.15, 1.72  # height of the figures' feet, and how much larger than life they are


def seated(m, f, name, at, facing):
    """A figure on its throne."""
    at = (*np.asarray(at, float), SEAT)
    place_both(m, f, name, at, facing, TALL, 1000, 13000, color=FIGURE)
    throne(m, f, at, facing, TALL, CHAIR)


def long_wall(m, f, a, c, low, bays, g, cellar=True):
    """The west, east and north fronts: two rows of windows between flat pilasters on a high base."""
    t, o, n = axes(a, c)
    step = BAY
    margin = (n - bays * step) / 2
    wall(m, a, c, low + FOOT, -0.4, 0.12, **W)
    wall(m, a, c, -0.4, 2.0, 0.12, part=g["slim2"], cols=bays, rows=1, margin=margin, **W)
    wall(m, a, c, 2.0, ORDER - 1.18, 0.05, part=g["cellar"], cols=bays, rows=1, margin=margin, **W)
    wall(m, a, c, ORDER - 1.18, ORDER, 0.12, **W)
    course(m, [a, c], BELT, 2.0, **W)
    course(m, [a, c], LEDGE, ORDER, **W)
    wall(m, a, c, FLOOR + 1.08, SPLIT, part=g["slim"], cols=bays, rows=1, margin=margin, **S)
    wall(m, a, c, SPLIT, HEAD, part=g["slim2"], cols=bays, rows=1, margin=margin, **S)
    at = [margin + step * k for k in range(bays + 1)]
    ribs(m, a, c, at, ORDER, HEAD, 1.05, 0.20, top=False, **S)
    ribs(f, a, c, at, ORDER, ORDER + 0.42, 1.20, 0.28, **P)
    ribs(f, a, c, at, HEAD - 0.42, HEAD, 1.18, 0.27, foot=True, **P)
    sill = [margin + step * (k + 0.5) for k in range(bays)]
    ribs(f, a, c, sill, 9.95, 10.12, 1.62, 0.16, foot=True, **P)


def colonnade_south(m, f, g):
    """Fourteen columns before a gallery over a basement."""
    x, back = PORCH_U - PORCH, SOUTH + 3.25
    a, c = (-x, SOUTH), (x, SOUTH)
    col = [BAY * (k - 6.5) for k in range(14)]
    wall(m, a, c, FOOT + 1.0, 2.0, 0.14, **W)
    wall(m, a, c, 2.0, 3.5, 0.05, part=g["cellar"], cols=13, rows=1, margin=x - 6.5 * BAY, **W)
    course(m, [a, c], [(0.14, 0), (0.24, 0.05), (0.24, 0.20), (0.05, 0.30)], 1.95, **W)
    course(m, [a, c], [(0.05, 0), (0.28, 0.08), (0.28, 0.20), (0.0, 0.24)], 3.42, **W)
    lid(m, rect(-x, SOUTH, x, back), FLOOR + 0.05, color=(190, 188, 180), mat=STONE, ao=0.6)
    for k, u in enumerate(col):
        blk(m, u - 0.80, u + 0.80, SOUTH - 0.12, SOUTH + 1.40, FLOOR, ORDER, **W)
        ionic(m, f, (u, SOUTH + 0.55), ORDER, HEAD, 0.575, **P)
    rows = [(col[i] + 0.80, col[i + 1] - 0.80) for i in range(13)] + [(-x, col[0] - 0.80), (col[-1] + 0.80, x)]
    for u0, u1 in rows:  # stone panels pierced by a chain of flowers
        blk(m, u0, u1, SOUTH + 0.18, SOUTH + 0.44, FLOOR, ORDER - 0.10, **W)
        if u1 - u0 > 1.5:
            step = (u1 - u0 - 0.2) / 4
            flower = blob([(np.cos(q) * r, np.sin(q) * r) for q, r in zip(np.arange(8) * np.pi / 4, [0.24, 0.09] * 4)])
            for k in range(4):
                p = ((u0 + u1) / 2 + (k - 1.5) * step, (FLOOR + ORDER) / 2, -(SOUTH + 0.18) + 0.012)
                sheet(f, flower, p, (1, 0, 0), (0, 1, 0), color=(66, 66, 62), ao=0.5)
    # Back wall of the gallery and its pilasters.
    a2, c2 = (-x, back), (x, back)
    kw = S | {"ao": 0.66}
    wall(m, a2, c2, FLOOR, SPLIT, part=g["low"], cols=13, rows=1, margin=x - 6.5 * BAY, **kw)
    wall(m, a2, c2, SPLIT, HEAD, part=g["high"], cols=13, rows=1, margin=x - 6.5 * BAY, **kw)
    ribs(m, a2, c2, [u + x for u in col], FLOOR, HEAD, 0.95, 0.22, top=False, **kw)
    course(f, [a2, c2], [(0, 0), (0.06, 0.02), (0.06, 0.40), (0.14, 0.46), (0, 0.5)], 13.08, **kw)
    for s in (-1, 1):
        wall(m, *(((-x, SOUTH), (-x, back)) if s < 0 else ((x, back), (x, SOUTH))), FLOOR, HEAD, **kw)
    soffit(m, rect(-x, SOUTH + 0.05, x, back), HEAD + 0.02, color=(184, 183, 174), ao=0.40)
    for u in col:
        f.box(up((u, SOUTH + 1.9), HEAD - 0.10), (0.5, 0.26, 2.7), skip=("+y",), color=STONE_C, ao=0.45)
    beam_and_cornice(m, [a, c])
    dentils(f, a, c, HEAD + 1.42, d=0.22, **P)
    for s in (-1, 1):
        wreath(f, (col[-1] * s, HEAD + 1.04, -SOUTH + 0.02), (1, 0, 0), 0.37, **P)
    for k in range(18):  # lions' heads that spout the rain
        u = -x + 1.4 + k * (2 * x - 2.8) / 17
        f.box(up((u, SOUTH - 0.74), EAVE - 0.14), (0.24, 0.26, 0.26), color=(120, 118, 110))


PORCH_U = 31.05


def north_front(m, f, g):
    """The middle of the Washington Avenue side: engaged columns, and six figures against the attic."""
    w, v = 9.25, 38.45
    a, c = (w, v), (-w, v)
    low = -2.3
    sides = [((w, NORTH), a), (c, (-w, NORTH))]
    cols = [w - 0.80 - k * (2 * w - 1.6) / 5 for k in range(6)]
    part = m.glazing((2 * w - 1.6) / 5, ORDER_LOW, 1.6, 3.0, lift=0.10, recess=0.32, mull=(0.8, 1.5), bar=0.05, frame=CREAM, use=CIVIC)
    part2 = m.glazing((2 * w - 1.6) / 5, ORDER_HIGH, 1.6, 2.75, lift=0.05, recess=0.32, mull=(0.8, 1.38), bar=0.05, frame=CREAM, use=CIVIC)
    base = m.glazing((2 * w - 1.6) / 5, 4.3, 1.9, 3.0, lift=-0.6, recess=0.4, mull=(0.95, 2.3), bar=0.06, frame=BRONZE, use=CIVIC, level=0.022)
    line = [(w, NORTH), a, c, (-w, NORTH)]
    skirt(m, line, low + FOOT, low, 0.12, **W)
    skirt(m, line, 2.0, ORDER, 0.12, **W)
    wall(m, (w + 0.12, v), (-w - 0.12, v), low, 2.0, 0.12, part=base, cols=5, rows=1, margin=0.92, **W)
    wall(m, a, c, ORDER, SPLIT, part=part, cols=5, rows=1, margin=0.8, **S)
    wall(m, a, c, SPLIT, HEAD, part=part2, cols=5, rows=1, margin=0.8, **S)
    for p, q in sides:
        wall(m, p, q, ORDER, HEAD, **S)
    wall(m, (w, NORTH), (w, v + 0.12), low, 2.0, 0.12, **W)
    wall(m, (-w, v + 0.12), (-w, NORTH), low, 2.0, 0.12, **W)
    course(m, line, [(0.12, 0), (0.24, 0.05), (0.24, 0.28), (0.10, 0.42)], 2.0, **W)
    course(m, line, [(0.12, -0.3), (0.26, -0.24), (0.26, -0.05), (0.0, 0.0)], ORDER, **W)
    for u in cols:
        ionic(m, f, (u, v + 0.10), ORDER, HEAD, 0.55, sides=20, sees=(-1,), **P)
        blk(m, u - 0.72, u + 0.72, v, v + 0.90, low, ORDER, **W)
        blk(m, u - 0.62, u + 0.62, v - 0.2, v + 0.62, HEAD, EAVE - 0.55, skip="st", **P)
    beam_and_cornice(m, line)
    dentils(f, a, c, HEAD + 1.42, d=0.22, **P)
    lid(m, rect(-w, NORTH, w, v), EAVE, **P)
    # Attic: a wall on three sides that hides the cooling units.
    ring = rect(-9.4, 34.0, 9.0, 37.5)
    for i in (1, 2, 3):
        wall(m, *side(ring, i), EAVE - 0.1, 19.6, **S)
    inner = rect(-8.7, 34.0, 8.3, 36.8)
    for i in (1, 2, 3):
        p, q = side(inner, i)
        wall(m, q, p, ROOF_Y - 0.2, 19.79, **S)
    for u0, u1 in ((-9.4, -8.7), (8.3, 9.0)):
        wall(m, (u0, 34.0), (u1, 34.0), ROOF_Y - 0.2, 19.79, **S)
    crown = [(9.0, 34.0), (9.0, 37.5), (-9.4, 37.5), (-9.4, 34.0)]
    course(m, crown, [(0, 0), (0.12, 0.02), (0.12, 0.20), (0.0, 0.24)], 19.55, **P)
    lid(m, shapely.Polygon(rect(-9.4, 34.0, 9.0, 37.5)).difference(shapely.Polygon(rect(-8.7, 33.0, 8.3, 36.8))), 19.79, **P)
    for k, u in enumerate(cols):
        blk(m, u - 0.55, u + 0.55, 37.62, 38.72, EAVE, EAVE + 0.32, **P)
        place_both(m, f, "virtue-" + "abcacb"[k], (u, 38.2, EAVE + 0.32), (0, 1), 1.88, 500, 4000, color=FIGURE)
    for u in (-3.6, 3.4):
        blk(m, u - 1.4, u + 1.4, 30.4, 35.4, ROOF_Y, 21.9, color=(196, 198, 196), mat=PAINT)
        for v2 in (31.8, 34.0):
            m.lathe([(0.95, 0), (0.95, 0.35), (0.8, 0.35), (0.3, 0.1)], center=up((u, v2), 21.9), sides=12, color=(80, 82, 84), mat=PAINT)


def corner(m, f, line, low=-2.1):
    """Plain stretch of wall between two porches, round one corner of the building."""
    skirt(m, line, low + FOOT, ORDER, 0.12, **W)
    skirt(m, line, ORDER, HEAD, **S)
    course(m, line, BELT, 2.0, **W)
    course(m, line, LEDGE, ORDER, **W)
    beam_and_cornice(m, line)
    for a, c in zip(line, line[1:]):
        dentils(f, a, c, HEAD + 1.42, d=0.22, **P)


def court(m, f, g):
    """The garden court, of yellow brick, with low roofs in its corners."""
    hole = shapely.union_all([shapely.box(-14.6, -10.8, 14.6, 15.8), shapely.box(-20.8, -16.3, -9.4, -8.6), shapely.box(9.4, -16.3, 20.8, -8.6), shapely.box(-20.8, 11.0, -8.2, 22.8), shapely.box(8.0, 11.0, 20.8, 22.8)])
    garden = shapely.Polygon([(-14.6, -4.4), (-8.2, -10.8), (8.2, -10.8), (14.6, -4.4), (14.6, 9.4), (8.2, 15.8), (-8.2, 15.8), (-14.6, 9.4)])
    r = np.asarray(shapely.geometry.polygon.orient(hole).exterior.coords)[:-1]
    for p, q in zip(np.roll(r, -1, 0), r):  # seen from inside the court
        n = np.linalg.norm(q - p)
        y0 = -2.5
        cols = max(1, int(n / 3.3))
        wall(m, p, q, y0, 0.2, color=BRICK_C, mat=BRICK, ao=0.62)
        wall(m, p, q, 0.2, 14.3, part=g["yard"] if n > 3 else 0, cols=cols, rows=3, margin=max(0, (n - cols * 3.3) / 2) if n > 3 else 0, color=BRICK_C, mat=BRICK, ao=0.78)
        wall(m, p, q, 14.3, ROOF_Y + 0.35, color=BRICK_C, mat=BRICK)
        wall(m, q, p, ROOF_Y - 0.1, ROOF_Y + 0.47, color=(214, 214, 208))
        for y in (4.6, 9.3, 14.3):
            rails(f, p, q, [y], 0.22, 0.08, color=(222, 212, 186), mat=STONE, ao=0.8)
        rails(m, p, q, [ROOF_Y + 0.35], 0.12, 0.30, color=(222, 220, 212))
    low = hole.difference(garden)
    lid(m, low, 2.2, color=(168, 166, 160))
    ring = np.asarray(shapely.geometry.polygon.orient(garden).exterior.coords)[:-1]
    for p, q in zip(np.roll(ring, -1, 0), ring):
        if abs(p[0] - q[0]) > 0.1 and abs(p[1] - q[1]) > 0.1:
            wall(m, p, q, -2.5, 2.5, color=BRICK_C, mat=BRICK, ao=0.7)
    lid(m, garden, -2.18, color=(96, 104, 66), mat=PLANTING, ao=0.7)
    path = shapely.union_all([shapely.box(-14.6, 1.7, 14.6, 3.3), shapely.box(-0.8, -10.8, 0.8, 15.8), shapely.Point(0, 2.5).buffer(3.0, 4)])
    lid(m, path.intersection(garden), -2.12, color=(176, 170, 158), mat=STONE, ao=0.75)
    return hole


def roofs(m, f, hole):
    w = HALF
    ring = [(-w, SOUTH), (w, SOUTH), (w, NORTH), (-w, NORTH)]
    outer = shapely.Polygon(ring).buffer(-0.62, join_style="mitre")
    lid(m, outer.difference(hole), ROOF_Y, color=ROOF)
    skirt(m, [(0, SOUTH), *ring[1:], ring[0], (0, SOUTH)], EAVE - 0.1, PARAPET, 0.14, **S)
    for i in range(4):
        a, c = side(ring, i)
        t, o, n = axes(a, c)
        p, q = np.asarray(a) - o * 0.62 + t * 0.62, np.asarray(c) - o * 0.62 - t * 0.62
        wall(m, q, p, ROOF_Y, PARAPET, color=(198, 198, 190), ao=0.85)
    cap(m, grow(ring, 0.20), PARAPET, 0.90, **P)
    sweep(f, ring, [(0.14, -0.30), (0.22, -0.26), (0.22, 0.0), (0.0, 0.02)], PARAPET, **P)
    # What stands on the roof.
    blk(m, -9.0, 8.0, -26.0, -22.5, ROOF_Y, 17.95, color=(206, 208, 206))
    lid(m, rect(-8.6, -25.7, 7.6, -22.8), 17.97, color=(122, 136, 142), mat=GLASS)
    for u, v in ((-29.5, -28.7), (32.0, -28.7)):
        m.flat([up(p, ROOF_Y + 0.05) for p in rect(u - 1.2, v - 1.2, u + 1.2, v + 1.2)] + [up((u, v), ROOF_Y + 1.1)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], color=(150, 166, 172), mat=GLASS)
    for u, v in ((-30, 4), (-26, 20), (24, -8), (31, 6), (30, 21), (-17, 28), (14, 28), (-31, -14), (18, -22)):
        blk(m, u - 0.6, u + 0.6, v - 0.6, v + 0.6, ROOF_Y, ROOF_Y + 0.7, color=(214, 214, 210), mat=PAINT)
    equipment(f, rect(-36, -21, -23, 24), ROOF_Y, seed=5, density=0.5, big=False)
    equipment(f, rect(23, -21, 36, 24), ROOF_Y, seed=8, density=0.5, big=False)
    # The flag on a stayed white pole: foot from the lidar, height and size of the cloth from a photograph.
    p, white = (0.1, -33.3), dict(color=(222, 224, 224), mat=PAINT)
    m.tube([up(p, ROOF_Y), up(p, 26.0), up(p, 33.7)], [0.13, 0.11, 0.07], sides=8, smooth=True, **white)
    spun(f, [(0.0, 33.68), (0.11, 33.74), (0.03, 33.84), (0.02, 34.28), (0.13, 34.38), (0.13, 34.48), (0.0, 34.60)], up(p, 0.0), sides=8, color=(70, 66, 54), mat=METAL)
    for a in (0.5, 0.5 + 2 * np.pi / 3, 0.5 + 4 * np.pi / 3):
        f.tube([up((p[0] + 2.4 * np.cos(a), p[1] + 2.4 * np.sin(a)), ROOF_Y), up(p, 19.5)], [0.045, 0.045], sides=5, **white)
    fly(f, united_states(), hung(p, 33.5, 5.49, 3.66, -0.7, droop=0.17), columns=14)


def walk(m, f, u0, u1, v0, v1, top, foot, run, steps_at):
    """Paved approach from the pavement of the street up to the terrace, between two sweeping walls."""
    stairs(m, ((u0 + u1) / 2, v0 - run), ((u0 + u1) / 2, v0), foot, top, u1 - u0, color=(188, 185, 176), mat=STONE)
    m.flat([up((u0, v0), top), up((u1, v0), top), up((u1, v1), steps_at), up((u0, v1), steps_at)], [(0, 1, 2, 3)], color=(186, 182, 172), mat=STONE)
    for s, u in ((-1, u0), (1, u1)):
        # Plan of the wall: straight along the walk, then swinging outwards at the street.
        k = np.linspace(0, 1, 9)
        line = [(u + s * (0.40 + 1.55 * q**2.2), v1 + 0.6 + (v0 - run - 0.2 - v1 - 0.6) * q) for q in k]
        high = [2.75 - (2.75 - foot - 1.05) * float(np.clip((q - 0.48) / 0.42, 0, 1)) ** 1.0 for q in k]
        for i in range(8):
            (p, q), (h0, h1) = (np.array(line[i]), np.array(line[i + 1])), high[i:i + 2]
            t = (q - p) / np.linalg.norm(q - p)
            o = np.array([t[1], -t[0]]) * 0.42
            low = foot - 1.6
            v = [up(p - o, low), up(q - o, low), up(q - o, h1), up(p - o, h0), up(p + o, low), up(q + o, low), up(q + o, h1), up(p + o, h0)]
            m.flat(v, [(1, 0, 3, 2), (4, 5, 6, 7), (3, 7, 6, 2)], **W)
        p = np.array(line[-1])
        blk(m, p[0] - 0.65, p[0] + 0.65, p[1] - 1.0, p[1] + 0.2, foot - 1.6, foot + 1.15, **W)
        p = np.array(line[0]) + [0, 0.35]
        blk(m, p[0] - 0.62, p[0] + 0.62, p[1] - 0.62, p[1] + 0.62, 0.4, 2.95, **W)
        lamp_post(m, tuple(p), 2.95, 2.5, globe=0.27, kcd=5.0, color=(24, 25, 26))


def low_walls(m):
    """The low stone walls along the sidewalks, which hold the lawns and rail off the sunken yards: from corner to corner, and
    the height of the top at both ends, after the lidar."""
    w, x, y, s, n = 0.23, -49.25, 48.95, -55.15, 40.1
    for a, c, y0, y1 in (((x + w, s), (-41.1, s), 1.90, 1.90), ((-21.4, s), (20.8, s), 0.98, 0.98), ((40.6, s), (y - w, s), 0.16, 0.16),
                         ((x, s - w), (x, -36.3), 1.90, 1.90), ((x, -20.0), (x, n + w), 1.26, -0.68), ((x + w, n), (-10.6, n), -0.68, -1.17),
                         ((10.6, n), (y - w, n), -1.40, -1.88), ((y, s - w), (y, -34.4), 0.16, -0.28), ((y, -21.8), (y, n + w), -1.15, -1.88)):
        a, c = np.array(a), np.array(c)
        t = (c - a) / np.linalg.norm(c - a)
        o = np.array([t[1], -t[0]])
        for half, low, high, style in ((w, -3.6, -0.11, W), (w + 0.03, -0.11, 0.0, P)):
            e = (half - w) * t * (abs(t[1]) > 0.5)  # the coping of the long sides covers the corners
            p = [up(q + k * half * o, (h + z) if z > -3 else -4.2) for z in (low, high) for q, h, k in ((a - e, y0, 1), (c + e, y1, 1), (c + e, y1, -1), (a - e, y0, -1))]
            m.flat(p, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), *([(3, 2, 1, 0)] if style is P else [])], **style)


def lawn_sign(m, f):
    """The county's sign by the crossing, turned towards it. Size, place and words from a photograph whose camera was found."""
    turn = np.radians(18)
    r = np.array([np.cos(turn), 0, np.sin(turn)])  # along the words
    out = np.cross(r, (0, 1, 0))
    at = np.array([-46.1, 0, 52.1])
    box = lambda b, x0, x1, y0, y1, d, back=0.0, **kw: b.box(at + r * (x0 + x1) / 2 + (0, (y0 + y1) / 2, 0) - out * (back + d / 2), (x1 - x0, y1 - y0, d), yaw=turn, **kw)
    brown = dict(color=(97, 83, 67), mat=PAINT)
    box(m, -0.93, 0.93, 2.12, 3.01, 0.24, **brown)
    box(m, -0.80, 0.84, 1.90, 2.11, 0.18, 0.03, **(brown | {"color": (74, 63, 50)}))
    for x in (-0.52, 0.58):
        box(f, x - 0.025, x + 0.025, 1.45, 1.90, 0.12, 0.05, skip=("-y",), **(brown | {"color": (60, 51, 42)}))
    gold = dict(color=(214, 192, 154), mat=PAINT)
    for words, cap, low, wide in (("JUDGE D'ARMY BAILEY COURTHOUSE", 0.112, 2.335, 1.74), ("140 ADAMS", 0.10, 2.19, 0.54)):
        shapes, n = lettering(words, "libre-franklin", 500, cap, 0.0, 2)
        g = shapely.affinity.translate(shapely.affinity.scale(shapely.union_all(shapes), wide / n, 1, origin=(0, 0)), -wide / 2)
        sheet(f, g, at + (0, low, 0), r, (0, 1, 0), 0.035, -0.01, **gold)
    seal = at + (0, 2.71, 0) - r * 0.02
    disc(f, seal, r, 0.18, 0.035, **gold)
    ring = shapely.Point(0, 0).buffer(0.135, 8).difference(shapely.Point(0, 0).buffer(0.125, 8))
    # The photograph does not resolve the seal; the plough, sheaf, cotton and boat of the state's own stand in for it.
    marks = [ring, shapely.box(-0.105, -0.004, 0.105, 0.004), *(shapely.Polygon(p) for p in (
        [(-0.092, 0.016), (-0.050, 0.016), (-0.040, 0.040), (-0.058, 0.032), (-0.082, 0.062)], [(-0.018, 0.012), (0.018, 0.012), (0.010, 0.042), (0.026, 0.084), (-0.026, 0.084), (-0.010, 0.042)],
        [(0.056, 0.012), (0.064, 0.012), (0.064, 0.034), (0.088, 0.050), (0.074, 0.068), (0.048, 0.068), (0.034, 0.050), (0.056, 0.034)],
        [(-0.080, -0.050), (0.070, -0.050), (0.056, -0.072), (-0.066, -0.072)], [(-0.052, -0.046), (0.040, -0.046), (0.040, -0.030), (-0.052, -0.030)], [(-0.036, -0.028), (-0.022, -0.028), (-0.022, -0.012), (-0.036, -0.012)]))]
    sheet(f, shapely.union_all(marks), seal, r, (0, 1, 0), 0.05, color=(150, 128, 92), mat=PAINT)


def build(m, f):
    g = windows(m)
    colonnade_south(m, f, g)
    grand, plain = porch(1.95, True), porch(-2.2, False)
    x = 39.75
    for part, u, v, turn in ((grand, -PORCH_U, -37.1, 0), (grand, PORCH_U, -37.1, 0), (grand, -x, -28.2, -90), (plain, x, -28.2, 90), (plain, -x, 30.5, -90), (plain, x, 30.5, 90)):
        turned(m, part[0], u, v, turn)
        turned(f, part[1], u, v, turn)
    for name, u, v, d in (("authority", -PORCH_U - 4.78, -39.55, (0, -1)), ("liberty", -PORCH_U + 4.78, -39.55, (0, -1)), ("justice", PORCH_U - 4.78, -39.55, (0, -1)), ("wisdom", PORCH_U + 4.78, -39.55, (0, -1)), ("peace", -42.2, -28.2 - 4.78, (-1, 0)), ("prosperity", -42.2, -28.2 + 4.78, (-1, 0))):
        seated(m, f, name, (u, v), d)
    e, n0, n1, s0 = HALF, 30.5 - PORCH, 30.5 + PORCH, -28.2 + PORCH
    long_wall(m, f, (-e, n0), (-e, s0), -2.1, 13, g)
    long_wall(m, f, (e, s0), (e, n0), -2.1, 13, g)
    for s, a, c in ((1, (e, NORTH), (9.25, NORTH)), (-1, (-9.25, NORTH), (-e, NORTH))):
        long_wall(m, f, a, c, -2.6, 8, g)
        beam_and_cornice(m, [(e, n1), a, c] if s > 0 else [a, c, (-e, n1)])
        dentils(f, a, c, HEAD + 1.42, d=0.22, **P)
        # A hand's breadth of wall is left between the corner and the porch beside it.
        turn = [(e, n1), (e, NORTH), (e - 0.05, NORTH)] if s > 0 else [(0.05 - e, NORTH), (-e, NORTH), (-e, n1)]
        skirt(m, turn, -2.6 + FOOT, ORDER, 0.12, **W)
        skirt(m, turn[:2] if s > 0 else turn[1:], ORDER, HEAD, **S)
    for a, c in (((-e, n0), (-e, s0)), ((e, s0), (e, n0))):
        beam_and_cornice(m, [a, c])
        dentils(f, a, c, HEAD + 1.42, d=0.22, **P)
        antefixes(f, up(np.array(a) + axes(a, c)[1] * 0.7, EAVE), up(np.array(c) + axes(a, c)[1] * 0.7, EAVE), 0.62, 0.36, 0.40, **P)
    p = PORCH_U + PORCH
    corner(m, f, [(-e, -28.2 - PORCH), (-e, SOUTH), (-p, SOUTH)])
    corner(m, f, [(p, SOUTH), (e, SOUTH), (e, -28.2 - PORCH)])
    north_front(m, f, g)
    hole = court(m, f, g)
    roofs(m, f, hole)
    walk(m, f, 23.4, 38.0, -50.6, -41.7, 1.72, -0.35, 4.8, 1.98)
    walk(m, f, -38.6, -24.0, -54.0, -41.7, 1.62, 1.0, 1.3, 1.98)
    # Steps of the Second Street side.
    stairs(m, (-49.6, -28.1), (-46.3, -28.1), 0.85, 1.90, 14.6, color=(188, 185, 176), mat=STONE)
    lid(m, rect(-46.3, -35.4, -44.2, -20.8), 1.98, color=(186, 182, 172), mat=STONE)
    for v in (-20.4, -35.9):
        blk(m, -45.6, -43.6, v - 0.42, v + 0.42, -2.6, 2.75, **W)
        blk(m, -49.4, -45.6, v - 0.42, v + 0.42, -2.6, 2.25, **W)
        lamp_post(m, (-44.6, v), 2.75, 2.5, globe=0.27, kcd=5.0, color=(24, 25, 26))
    low_walls(m)
    lawn_sign(m, f)
    outline = [(-40.4, -41.4), (40.4, -41.4), (40.4, 39.1), (-40.4, 39.1)]
    return dict(places={"courthouse": (outline, 19.0)})
