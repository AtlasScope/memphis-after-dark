"""The repair of 2021 on the north tie girder of the east arch, in stages the app shows by date.

Known: the place of the fracture (WJE report of October 2021); a platform hung from the bridge deck (Kiewit); two 30-foot
plates on both sides of the girder, done by May 25; eight 3-inch rods between weldments in June and July; permanent plates
bolted over the place, which are still there. The outline of the platform follows a photograph; details are a
reconstruction."""
import numpy as np

from .kit import *

# Middle of the tie girder where it tore, and its section: 26 by 32 inches
AT = np.array([-130.0, 37.11, -912.03])
WIDE, DEEP = 26 * FT / 12, 32 * FT / 12
X, T = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
WEST, EAST = -174.7, -71.8
FLOOR = 34.6


def paints(p):
    p.add("new_plate", [122, 112, 102], rough=0.6, metal=0.3, rust=0.25, chalk=0.0)
    p.add("lift_orange", [214, 98, 24], rough=0.5, rust=0.05, chalk=0.1)
    p.add("machine_white", [214, 214, 208], rough=0.5, rust=0.05, chalk=0.1)
    p.add("plank", [156, 128, 92], rough=0.95, rust=0.0, chalk=0.2)


def at(dx, dy, dz):
    return AT + np.array([dx, dy, dz])


def platform(s):
    z = AT[2]
    # Walkways left and right of the girder and a floor below it, in lengths of one panel
    x = np.arange(WEST, EAST - 0.1, 5.715)
    n = len(x)
    line = lambda y, dz: (np.stack([x, np.full(n, y), np.full(n, z + dz)], 1), np.stack([x + 5.65, np.full(n, y), np.full(n, z + dz)], 1))
    s.bars(*line(FLOOR, 0), T, 4.4, 0.06, paint="plank", pat=(PLAIN, TIES, PLAIN), period=0.25, cls=MINOR)
    for dz in (-2.2, 2.2):
        s.bars(*line(FLOOR - 0.2, dz), T, 0.15, 0.3, shape=IBEAM, paint="galvanised", cls=MINOR)
        s.bars(*line(FLOOR + 0.6, dz), T, 0.03, 1.15, shape=SCREEN, pat=(MESH,) * 3, period=1.9, paint="galvanised", cls=FINE)
        # Rods up to outriggers on the deck
        foot = np.stack([x, np.full(n, FLOOR - 0.2), np.full(n, z + dz)], 1)
        s.bars(foot, foot + UP * 7.4, T, 0.03, 0.03, shape=ROUND, paint="galvanised", cls=MINOR)
    a = np.stack([x, np.full(n, FLOOR - 0.35), np.full(n, z - 2.4)], 1)
    s.bars(a, a + T * 4.8, X, 0.12, 0.2, shape=IBEAM, paint="galvanised", cls=FINE)
    b = np.stack([x, np.full(n, FLOOR + 7.2), np.full(n, z - 2.5)], 1)
    s.bars(b, b + T * 7.5, X, 0.2, 0.3, shape=IBEAM, paint="lift_orange", cls=MINOR)
    # Two stair towers from the deck down to the floor
    for x0 in (-148.0, -112.0):
        c = np.array([[x0 + i, 0, z - 2.6 - 2.2 * j] for i in (0, 2.6) for j in (0, 1)])
        s.bars(c + UP * (FLOOR - 0.3), c + UP * 44.2, X, 0.06, 0.06, shape=ROUND, paint="galvanised", cls=MINOR)
        for k, y in enumerate(np.arange(FLOOR, 43.5, 2.0)):
            for j in (0, 1):
                w = z - 2.6 - 2.2 * j
                s.bars([[x0, y, w]], [[x0 + 2.6, y, w]], UP, 0.05, 0.05, shape=ROUND, paint="galvanised", cls=FINE)
                s.bars([[x0, y, w]], [[x0 + 2.6, y + 2, w]], UP, 0.05, 0.05, shape=ROUND, paint="galvanised", cls=FINE)
            lo, hi = (x0, x0 + 2.6) if k % 2 else (x0 + 2.6, x0)
            s.bars([[lo, y, z - 3.7]], [[hi, y + 2, z - 3.7]], T, 0.9, 0.08, paint="galvanised", pat=(PLAIN, TIES, PLAIN), period=0.28, cls=FINE)
    # Two boom lifts and a row of generators and tool boxes in the closed westbound lanes
    road = 42.85
    for x0, lean in ((-141.0, 1), (-118.0, -1)):
        base = np.array([x0, road, z + 8.5])
        s.bars([base - X * 1.7 + UP * 0.75], [base + X * 1.7 + UP * 0.75], T, 2.4, 0.7, paint="lift_orange", cls=MINOR)
        for i in (-1.25, 1.25):
            for j in (-1.1, 1.1):
                h = base + X * i + T * j + UP * 0.45
                s.bars([h - T * 0.18], [h + T * 0.18], UP, 0.9, 0.9, shape=ROUND, paint="lamp_head", cls=MINOR)
        t = base + UP * 1.7
        s.bars([t - X * 1.2 * lean], [t + X * 0.9 * lean], T, 1.7, 1.0, paint="lift_orange", cls=MINOR)
        k = t + UP * 0.7 + X * 9 * lean + UP * 7.5 - T * 3
        s.bars([t + UP * 0.4], [k], T, 0.32, 0.36, paint="lift_orange", cls=MINOR)
        s.bars([k], [k - T * 5.5 + UP * 0.6], X, 0.26, 0.3, paint="machine_white", cls=MINOR)
        q = k - T * 6.4 + UP * 0.2
        s.bars([q - X * 1.1], [q + X * 1.1], T, 0.95, 1.05, shape=BARS, pat=(POSTS, NONE, PLAIN), period=1.1, paint="lift_orange", cls=MINOR)
    for x0, long, high, paint in ((-133.5, 3.6, 2.1, "machine_white"), (-127.0, 4.2, 2.3, "lift_orange"), (-106.0, 6.0, 2.5, "machine_white"), (-97.0, 3.2, 1.7, "machine_white")):
        p = np.array([x0, road + 0.35 + high / 2, z + 7.2])
        s.bars([p], [p + X * long], T, 2.1, high, paint=paint, cls=MINOR)


def splice(s):
    """Phase one: two 30-foot plates, one on each side, drawn against the girder with some 450 bolts."""
    for side in (-1, 1):
        p = at(0, 0, side * (WIDE / 2 + 0.03))
        s.bars([p - X * 4.57], [p + X * 4.57], T, 0.05, 0.76, paint="new_plate", pat=(BOLTS, PLAIN, PLAIN), cls=MINOR)


def rods(s):
    """Phase two: eight rods, 3 inches thick, between steel weldments on both sides of the tear."""
    for end in (-1, 1):
        for side in (-1, 1):
            p = at(end * 6.4, 0, side * (WIDE / 2 + 0.34))
            s.bars([p - X * 0.7], [p + X * 0.7], T, 0.6, 0.74, paint="new_plate", pat=(BOLTS, BOLTS, BOLTS), cls=MINOR)
    for side in (-1, 1):
        for dy in (-0.24, -0.08, 0.08, 0.24):
            p = at(0, dy, side * (WIDE / 2 + 0.36))
            s.bars([p - X * 7.6], [p + X * 7.6], T, 0.076, 0.076, shape=ROUND, paint="galvanised", cls=MINOR)


def cover(s):
    """What stayed: plates over all four sides, painted, with bolts from end to end."""
    for side in (-1, 1):
        p = at(0, 0, side * (WIDE / 2 + 0.025))
        s.bars([p - X * 5.2], [p + X * 5.2], T, 0.05, 0.74, paint="m_fresh", pat=(BOLTS, PLAIN, PLAIN), cls=MINOR)
        q = at(0, side * (DEEP / 2 + 0.025), 0)
        s.bars([q - X * 5.2], [q + X * 5.2], T, 0.6, 0.05, paint="m_fresh", pat=(PLAIN, BOLTS, BOLTS), cls=MINOR)


STAGES = {"platform": platform, "splice": splice, "rods": rods, "cover": cover}


def build(site, along, across, channel):
    paints(site.paints)
    for name, stage in STAGES.items():
        site.steel.zone([AT[0] - 60, 0, AT[2]], along, across, name, channel)
        stage(site.steel)
