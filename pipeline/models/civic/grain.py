"""Bunge's grain house at 1079 North Second Street: a hanging roof 65 m long over heaped grain, and the lifts at both ends.

All heights from lidar (2017), the towers' plans in steps of half a metre; frames, spouts and colours after the aerial of June
2025, in which the tall parts lean and show their eastern fronts. Doors and ladders are reconstructed. Zero is 73 m above sea
level; the ground lies between 1 m below and 5 m above it.
"""
from town import *

SHEET, WHITE = dict(color=(208, 211, 212), mat=CORRUGATED), dict(color=(222, 222, 217), mat=CORRUGATED)
STEEL, RUST = dict(color=(172, 178, 182), mat=METAL), dict(color=(142, 106, 90), mat=METAL)
# Half of the roof's section: metres from the middle, height.
SAG = [(33.5, 9.6), (30.0, 10.8), (27.0, 12.1), (24.0, 13.6), (21.0, 15.4), (18.0, 17.6), (15.0, 20.2), (12.0, 23.1), (9.6, 26.1), (8.4, 27.3)]
W, E_, LID = -29.9, 34.6, 27.3


def clad(m, ring, y0, y1, lid_=RUST, style=WHITE, under=False):
    """A tower or a house on it, in sheet metal with a steel edge along its top."""
    ring = [tuple(p) for p in ccw(ring)]
    for i in range(len(ring)):
        wall(m, ring[i], ring[(i + 1) % len(ring)], y0, y1, **style)
    course(m, ring + ring[:1], [(0.0, y1 - 0.3), (0.12, y1 - 0.3), (0.12, y1 + 0.05), (0.0, y1 + 0.05)], **STEEL)
    lid(m, ring, y1, **lid_)
    if under:
        soffit(m, ring, y0, **STEEL)


def frame(m, r, y0, y1, levels=3, w=0.28):
    """An open tower of steel: posts, floors of beams, braces."""
    pts = [r[0], r[1], r[2], r[3]]
    for u, v in pts:
        m.beam((u, y0, -v), (u, y1, -v), w, w, **STEEL)
    h = (y1 - y0) / levels
    for k in range(levels):
        for i in range(4):
            a, c = pts[i], pts[(i + 1) % 4]
            y = y0 + (k + 1) * h
            m.beam((a[0], y, -a[1]), (c[0], y, -c[1]), w * 0.8, w * 0.8, **STEEL)
            p, q = (a, c) if k % 2 else (c, a)
            m.beam((p[0], y - h, -p[1]), (q[0], y, -q[1]), w * 0.45, w * 0.45, **STEEL)


def gallery(m, a, c, y0, y1, w, h, legs=(), foot=LID, **kw):
    """A covered conveyor from a, underside at y0, to c, underside at y1, on pairs of legs."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    m.beam((a[0], y0 + h / 2, -a[1]), (c[0], y1 + h / 2, -c[1]), w, h, caps=True, **(WHITE | kw))
    _, o, _ = axes(a, c)
    for s in legs:
        p, y = a + (c - a) * s, y0 + (y1 - y0) * s
        ends = [p + o * d * w * 0.5 for d in (-1, 1)]
        for q in ends:
            m.beam((q[0], foot, -q[1]), (q[0], y, -q[1]), 0.18, 0.18, **STEEL)
        for k, (p0, p1) in enumerate((ends, ends[::-1])):
            m.beam((p0[0], foot + (y - foot) * k / 2, -p0[1]), (p1[0], foot + (y - foot) * (k + 1) / 2, -p1[1]), 0.09, 0.09, **STEEL)


def hall(m, f):
    """The hanging roof on both sides of a level deck, low walls with buttresses, upright ends."""
    for s in (-1, 1):
        k = 0.0 if s < 0 else -0.25
        for (v0, h0), (v1, h1) in zip(SAG, SAG[1:]):
            h0, h1 = h0 + k, h1 + (k if h1 < LID else 0)
            q = [up((W, s * v0), h0), up((E_, s * v0), h0), up((E_, s * v1), h1), up((W, s * v1), h1)]
            m.flat(q if s < 0 else q[::-1], [(0, 1, 2, 3)], ao=0.96, **SHEET)
        a, c = ((W, -33.5), (E_, -33.5)) if s < 0 else ((E_, 33.5), (W, 33.5))
        wall(m, a, c, -3.0, 9.6 + k, color=(186, 184, 176), mat=CONCRETE)
        ribs(m, a, c, grid(1.0, 63.5, 9), -3.0, 9.2, 0.6, 1.1, color=(176, 174, 166), mat=CONCRETE)
    lid(m, rect(W, -8.4, E_, 8.4), LID, color=(156, 138, 120), mat=METAL)
    north = [(v, h - (0.25 if h < LID else 0)) for v, h in SAG]
    for a, c, right, left in (((E_, 0.0), (E_, 1.0), north, SAG), ((W, 0.0), (W, -1.0), SAG, north)):
        shape = Polygon([(-33.5, -3.0), (33.5, -3.0)] + right + [(-v, h) for v, h in left[::-1]])
        sheet(m, shape, *on_wall(a, c, 0.0, 0.0), (0, 1, 0), **SHEET)
    for s in (-1, 1):
        railing(f, [(W, s * 8.2, LID), (E_, s * 8.2, LID)], h=1.1, post=3.2, kind="bars", step=9.0, color=(150, 140, 120))
        for u in grid(-18.0, 26.0, 8):
            f.lathe([(0.55, LID), (0.55, 28.6), (0.8, 28.6), (0.02, 29.1)], (u, 0.0, -6.4 * s), sides=8, smooth=False, color=(178, 170, 156), mat=METAL)
    # Along the deck the grain travels on a covered belt; an open tower hands it over from the western lift.
    gallery(m, (-10.6, 0.0), (33.2, 0.0), 36.2, 29.8, 2.6, 2.5, legs=grid(0.06, 0.96, 9))
    gallery(m, (15.0, -5.0), (33.2, -5.0), 28.9, 28.9, 1.3, 1.2, legs=(0.1, 0.5, 0.9))
    frame(m, rect(-16.8, -3.8, -10.6, 3.8), LID, 40.4)
    blk(m, -16.2, -11.2, -2.4, 2.4, 35.9, 40.4, skip="", **WHITE)
    for v in (-2.2, 0.0, 2.2):
        m.tube([(-22.8, 37.6, -v), (-20.4, 33.0, -v * 0.6), (-16.4, 37.8, -v * 0.4)], [0.35] * 3, sides=6, **STEEL)


def lifts(m, f):
    """The western lift, 56 m tall, with sheds for the railway at its foot, and the eastern one."""
    tower = shapely.union_all([Polygon(rect(-38.1, -4.9, -26.1, 7.0)), Polygon(rect(-34.0, -7.0, -26.1, 7.9))])
    clad(m, [tuple(p) for p in tower.exterior.coords[:-1]], -3.0, 48.3)
    for r, y in ((rect(-38.0, -1.0, -32.2, 4.0), 56.1), (rect(-37.9, 4.0, -33.0, 6.9), 52.5), (rect(-32.2, -0.9, -29.9, 4.0), 52.3)):
        clad(m, r, 48.3, y, lid_=STEEL)
    # A hoist on the roof.
    for a, c in (((-37.8, 0.0), (-39.6, 1.5)), ((-37.8, 3.4), (-39.6, 1.5))):
        m.beam((a[0], 56.1, -a[1]), (c[0], 57.8, -c[1]), 0.22, 0.22, caps=True, color=(222, 222, 217), mat=PAINT)
    clad(m, rect(-26.1, -4.6, -22.9, 4.6), LID, 39.1, lid_=STEEL)
    for a, c, at in (((-34.0, -7.0), (-26.1, -7.0), (1.4, 6.4)), ((-26.1, -7.0), (-26.1, 7.9), (2.0, 13.0)), ((-38.1, 7.0), (-38.1, -4.9), (3.0, 9.0))):
        ribs(f, a, c, at, LID if a[0] == c[0] == -26.1 else 12.0, 47.6, 0.45, 0.2, **STEEL)
    pane = m.glazing(2.4, 6.0, 1.1, 1.5, recess=0.06, mull=(0.55, 0.75), frame=(150, 150, 146), use=WAREHOUSE, level=0.004)
    wall(m, (-26.07, 4.7), (-26.07, 7.1), LID + 2, LID + 20, part=pane, cols=1, rows=3, **WHITE)
    wall(m, (-38.13, 4.4), (-38.13, 2.0), 12.0, 48.0, part=pane, cols=1, rows=6, **WHITE)
    grey = dict(color=(178, 178, 172), mat=METAL)
    for r, y in ((rect(-43.4, -4.7, -38.1, 3.9), 10.2), (rect(-43.4, -9.8, -36.2, -4.7), 7.2), (rect(-43.4, 3.9, -38.1, 7.0), 7.0)):
        clad(m, r, -3.0, y, lid_=grey)
    blk(m, -47.0, -43.4, -9.8, 7.0, 3.0, 3.4, skip="", **STEEL)
    for v in (-9.4, -4.0, 1.4, 6.6):
        blk(m, -46.8, -46.6, v - 0.1, v + 0.1, -3.0, 3.0, **STEEL)
    clad(m, rect(33.0, -5.0, 43.0, 4.9), -3.0, 36.1)
    clad(m, rect(33.0, -7.0, 39.0, -5.0), 0.0, 31.9)
    clad(m, rect(38.9, 4.9, 43.0, 8.9), -3.0, 33.9)
    clad(m, rect(39.0, -5.0, 41.1, 4.9), 36.1, 39.4, lid_=STEEL)
    clad(m, rect(39.4, -4.9, 45.0, -2.0), 39.4, 42.5, lid_=STEEL, under=True)
    clad(m, rect(43.0, -5.8, 47.9, -1.0), 36.0, 39.1, lid_=STEEL, under=True)
    for v in (-5.4, -1.4):
        m.beam((43.0, 30.6, -v), (47.6, 36.0, -v), 0.25, 0.25, caps=True, **STEEL)


def lorries(m, f):
    """Bins over the lorries' lanes, the spouts that fill them, belts from the pits."""
    for v in (0.0, 0.95):
        m.tube([(45.4, 40.4, 3.4 - v), (54.0, 28.4, 3.1 - v), (60.2, 21.8, 2.0 - v), (65.6, 15.6, 0.9 - v), (65.8, 12.6, 0.8 - v)], [0.3] * 5, sides=6, color=(214, 216, 216), mat=METAL)
    clad(m, rect(49.9, -5.0, 54.0, 1.9), 3.0, 16.4, lid_=STEEL)
    clad(m, rect(49.7, -4.8, 53.0, 0.9), 16.4, 24.0, lid_=STEEL)
    frame(m, rect(48.2, -3.0, 52.0, -0.5), 24.0, 28.4, levels=1)
    lid(m, rect(48.2, -3.0, 52.0, -0.5), 28.4, **STEEL)
    soffit(m, rect(48.2, -3.0, 52.0, -0.5), 28.3, **STEEL)
    clad(m, rect(52.0, -7.1, 59.9, 2.0), -3.0, 4.0, lid_=dict(color=(196, 200, 204), mat=METAL))
    clad(m, rect(62.4, -3.1, 67.1, 2.0), 5.2, 12.5, lid_=STEEL, under=True)
    for u in (62.6, 66.9):
        for v in (-2.9, 1.8):
            m.beam((u, -4.0, -v), (u, 5.2, -v), 0.3, 0.3, **STEEL)
    blue = dict(color=(160, 170, 182), mat=METAL)
    gallery(m, (44.6, 6.0), (53.4, 47.0), 2.2, 1.6, 1.4, 1.2, legs=grid(0.05, 0.95, 6), foot=-2.0, **blue)
    gallery(m, (53.4, 47.0), (39.0, 67.0), 1.6, 1.4, 1.4, 1.2, legs=grid(0.1, 0.9, 3), foot=-2.0, **blue)
    clad(m, rect(33.0, 65.8, 39.2, 75.4), -4.0, 8.9, lid_=STEEL)


def build(m, f):
    hall(m, f)
    lifts(m, f)
    lorries(m, f)
    for u, v, y in ((-38.6, 7.3, 9.6), (43.3, 6.0, 8.4), (61.0, 2.2, 5.4), (-43.6, -10.0, 5.6)):
        f.box((u, y, -v), (0.35, 0.14, 0.35), color=(255, 214, 150), mat=LAMP, light=6.0, prog=WITH_POWER)
    return dict(places={"grain": (rect(-38.1, -33.5, 43.0, 33.5), 56.2)}, extra=[rect(-47.0, -10.0, -38.1, 7.2), rect(43.0, -7.4, 67.3, 2.4), rect(32.6, 65.4, 39.6, 75.8)])
