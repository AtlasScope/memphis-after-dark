"""Lamps under the roofs of the parks and along the Memphis Flyway, and the light they throw on the floor below them.

The light maps of the city hold only lamps under the open sky: they cannot know that a roof lies between a lamp and the
ground, or that a floor hangs twelve metres in the air. So the floors of the parks carry the light of these lamps
themselves, in the vertices. Places in metres east and north, heights those of the scene. How strong the lamps are is judged
from photographs taken at dusk; that the Flyway has any is likely, not confirmed.
"""
import functools

import numpy as np
import shapely

import flyway
import hall

GAUGE_ZERO = 56.092

# Sunset Canopy: coffers in rows from the north and columns from the river, six of them open to the sky
C = 4.185
ROWS = {0: (3, 5), 1: (3, 5), 2: (3, 7), **{r: (0, 8) for r in range(3, 10)}, 10: (2, 6), 11: (4, 6), 12: (4, 6)}
OPEN = [(1, 4), (4, 1), (4, 7), (8, 1), (8, 7), (11, 5)]
CELLS = {(r, c) for r, (a, z) in ROWS.items() for c in range(a, z + 1)}
LIT = [(r, c) for r, c in sorted(CELLS) if (r * 5 + c * 3) % 8 in (0, 3) and (r, c) not in OPEN]
FRAME = (-290.6, -916.5, 113.0 - 90.0)  # middle, and the heading of the own -z axis
COURT = 14.80  # scene height of the court


def coffer(r, c):
    """Middle of a coffer on the axes of the roof: x towards the bluff, z against the way north along it."""
    return np.array([(c - 4) * C, (r - 6) * C])


def canopy():
    e0, n0, turn = FRAME
    a = np.radians(turn)
    out = []
    for cells, h, cd in ((LIT, 9.0, 1500.0), (OPEN, 8.2, 900.0)):
        for r, c in cells:
            x, z = coffer(r, c)
            out.append((e0 + x * np.cos(a) - z * np.sin(a), n0 - x * np.sin(a) - z * np.cos(a), COURT + h, cd))
    return out


def soffit(u):
    """Height of the ceiling in the hall at Beale Street Landing, NAVD88: the rim of the roof hangs lower the higher it stands."""
    h = hall.edges(u)[2]
    return h - min(1.55, 0.60 * max(h - hall.beside(0, u), 0.05)) - 0.17


def ceiling():
    """Small lamps let into that ceiling, on the axes of the hall."""
    r, s = (lambda u: hall.edges(u)[0]), (lambda u: hall.edges(u)[1])
    return [(u, v) for u in np.arange(10, 31, 3.4) for v in np.arange(r(u) + 3, s(u) - 2, 3.4)]


@functools.cache
def every():
    """(n, 4): east, north, height, candela straight down."""
    rows = canopy()
    rows += [(*hall.at(u, v), soffit(u) - GAUGE_ZERO, 330.0) for u, v in ceiling()]
    rows += [(e, n, y, 22.0) for e, n, y, *_ in flyway.lamps()]
    return np.array(rows)


def lux(p, y):
    """Thousands of lux on level ground at points (n, 2) of scene height y. The lamps shine down, and little to the sides."""
    lamps = every()
    out = np.zeros(len(p))
    w, s = np.min(p, 0) - 16
    e, n = np.max(p, 0) + 16
    for le, ln, ly, cd in lamps[(lamps[:, 0] > w) & (lamps[:, 0] < e) & (lamps[:, 1] > s) & (lamps[:, 1] < n)]:
        h = ly - y
        d2 = (p[:, 0] - le) ** 2 + (p[:, 1] - ln) ** 2 + h**2
        c = np.clip(h, 0, None) / np.sqrt(d2)
        out += np.where(h < 14, cd * c**2.5 / d2, 0.0)
    return out / 1000


@functools.cache
def roofs():
    """Where the floor carries so much of that light that it is cut into small pieces."""
    e0, n0, turn = FRAME
    a = np.radians(turn)
    turned = lambda p: np.stack([e0 + p[:, 0] * np.cos(a) - p[:, 1] * np.sin(a), n0 - p[:, 0] * np.sin(a) - p[:, 1] * np.cos(a)], 1)
    timber = shapely.union_all([shapely.transform(shapely.box(*(coffer(*q) - C / 2), *(coffer(*q) + C / 2)), turned) for q in CELLS])
    room = shapely.MultiPoint([hall.at(u, v) for u, v in ceiling()]).convex_hull
    return shapely.union(timber.buffer(4.0), room.buffer(4.0))
