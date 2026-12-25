"""The strip along Tulane Road: gear on the walls of the electrical buildings, sheets over battery blocks, a row of toilets.

Read off the company's photograph of September 2026 through its camera. Only the west gable of the second building and the
north wall of the third are visible there; the same gear on the other buildings is assumed.
"""
import numpy as np

from . import yardstuff as yard
from .halls import on_wall, shade
from .kit import BLACK, GALV, pipe
from .steel import BRIGHT, CABLES
from arch import up
from mesh_format import MATTE, PAINT

ORANGE, BOARD = CABLES[0], (150, 116, 72)
NORTH, SOUTH, WEST = np.array([0, 1.0]), np.array([0, -1.0]), np.array([-1.0, 0])


def riser(b, fine, p, along, out, y0, y1, w=1.1, color=(48, 50, 53), reach=0.5):
    """Cables that climb a wall from a trench on a bright ladder and bend into it at the top."""
    yaw = float(np.arctan2(-along[1], along[0]))
    m = np.asarray(p, float) + out * (reach - 0.12)
    b.box(up(m, (y0 + y1) / 2), (w, y1 - y0, 0.24), yaw=yaw, color=color, mat=PAINT, skip=("-y",))
    b.box(up(np.asarray(p, float) + out * reach / 2, y1 + 0.02), (w, 0.26, reach + 0.1), yaw=yaw, color=color, mat=PAINT)
    for s in (-1, 1):
        q = m + along * s * (w / 2 + 0.04) + out * 0.06
        b.beam(up(q, y0), up(q, y1 + 0.18), 0.09, 0.16, up=(along[0], 0, -along[1]), color=BRIGHT, mat=GALV)
    for y in np.arange(y0 + 0.4, y1, 0.6):
        fine.box(up(m + out * 0.15, y), (w, 0.07, 0.06), yaw=yaw, color=BRIGHT, mat=GALV)


def duct(b, fine, p, along, out, y0, y1, reach=1.7):
    """Two fat black mains out of a wall and down into the ground, a ladder of pale steel beside them."""
    for s, r in ((-0.55, 0.36), (0.35, 0.36)):
        q = np.asarray(p, float) + along * s
        pipe(b, [up(q, y1), up(q + out * reach, y1), up(q + out * reach, y0 - 0.3)], r, sides=9, steps=4, color=BLACK, mat=PAINT)
    for d in (0.35, reach + 0.2):
        q = np.asarray(p, float) + along * 1.05 + out * d
        b.beam(up(q, y0 - 0.2), up(q, y1 + 0.5), 0.12, 0.12, up=(along[0], 0, -along[1]), color=(176, 180, 182), mat=GALV)
    a = np.asarray(p, float) + along * 1.05
    for k, y in enumerate(np.linspace(y0 + 0.4, y1 + 0.4, 6)):
        fine.beam(up(a + out * 0.35, y), up(a + out * (reach + 0.2), y + (0.5 if k % 2 else -0.4)), 0.07, 0.07, color=(176, 180, 182), mat=GALV)


def cabinet(b, fine, q, y, color=(44, 66, 54)):
    """Green transformer in its cabinet: two doors with handle and warning label to the west, cooling fins behind."""
    q = np.asarray(q, float)
    b.box(up(q, y + 0.85), (1.9, 1.7, 2.0), color=color, mat=PAINT, skip=("-y",))
    b.box(up(q, y + 1.74), (2.02, 0.09, 2.12), color=shade(color, 1.12), mat=PAINT, skip=("-y",))
    for k in range(9):
        b.box(up(q + [1.22, -0.8 + 0.2 * k], y + 0.86), (0.56, 1.2, 0.05), color=shade(color, 0.92), mat=PAINT)
    for h in (0.34, 1.38):
        b.box(up(q + [1.22, 0], y + h), (0.12, 0.12, 1.8), color=color, mat=PAINT)
    west = q + WEST * 0.95
    for d, w, y0, y1, c, mat in ((0.0, 0.035, 0.1, 1.62, (16, 22, 19), MATTE), (-0.97, 0.03, 0.1, 1.62, (16, 22, 19), MATTE), (0.97, 0.03, 0.1, 1.62, (16, 22, 19), MATTE), (0.16, 0.05, 0.7, 1.05, (170, 172, 170), GALV), (-0.45, 0.3, 1.1, 1.34, (226, 170, 30), PAINT), (0.5, 0.26, 1.12, 1.32, (228, 228, 224), PAINT)):
        on_wall(fine, west + SOUTH * d, SOUTH, w, y + y0, y + y1, out=0.012, color=c, mat=mat)
    for h in (0.1, 1.62):
        on_wall(fine, west, SOUTH, 1.96, y + h - 0.015, y + h + 0.015, out=0.012, color=(16, 22, 19), mat=MATTE)


def drape(b, e0, n0, e1, n1, y, color, hang=0.8, sag=0.35, seed=1, nx=6, ny=6):
    """A sheet thrown over cabinets: a wavy top with ragged edges that hang down."""
    rng = np.random.default_rng(seed)
    es, ns = np.linspace(e0, e1, nx), np.linspace(n0, n1, ny)
    v, edge = [], lambda i, m: i in (0, m - 1)
    for j, n in enumerate(ns):
        for i, e in enumerate(es):
            rim = edge(i, nx) or edge(j, ny)
            h = y - (hang * rng.uniform(0.35, 1.0) if rim else sag * rng.uniform(0, 1))
            v.append(up((e + rng.normal(0, 0.12), n + rng.normal(0, 0.12)), h))
    q = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    for k, f in enumerate(q):
        tone = shade(color, rng.uniform(0.86, 1.06))
        b.flat([v[i] for i in f], [(0, 1, 2), (0, 2, 3), (2, 1, 0), (3, 2, 0)], color=tone, mat=MATTE)


def building(b, fine, k, polygon, y):
    """Gear on one electrical building: risers and boards on the west gable, ducts on the wall towards the batteries."""
    (e0, n0), (e1, n1) = np.min(polygon, 0), np.max(polygon, 0)
    south = lambda d: np.array([e0, n0 + d])  # metres north of the south-western corner
    for d, h, w in ((23.6, 3.9, 1.1), (17.9, 4.3, 1.0), (11.1, 3.5, 1.2), (7.7, 3.5, 1.1)):
        riser(b, fine, south(d), SOUTH, WEST, y, y + h, w)
    riser(b, fine, south(20.0), SOUTH, WEST, y, y + 5.1, 0.75, ORANGE)
    # The orange cables go on in a trench towards the road
    m = south(20.0) + WEST * 7.0
    b.box(up(m, y + 0.02), (13.0, 0.16, 0.7), color=ORANGE, mat=PAINT, skip=("-y",))
    for s in (-0.55, 0.55):
        b.box(up(m + NORTH * s, y + 0.08), (13.0, 0.26, 0.09), color=BRIGHT, mat=GALV, skip=("-y",))
    b.box(up(south(5.5) + WEST * 0.4, y + 4.9), (0.8, 0.45, 1.5), color=(38, 34, 34), mat=PAINT)
    for s in (-0.3, 0.0, 0.3):
        fine.tube([up(south(5.5 + s) + WEST * 0.35, y), up(south(5.5 + s) + WEST * 0.35, y + 4.7)], 0.08, sides=5, color=(150, 92, 70), mat=PAINT)
    for d in (21.6, 13.0, 4.5):
        on_wall(fine, south(d), SOUTH, 1.3, y + 0.8, y + 1.8, out=0.05, color=BOARD, mat=MATTE)
    on_wall(fine, south(16.2), SOUTH, 1.5, y + 0.9, y + 2.3, out=0.07, color=(196, 200, 200), mat=PAINT)
    on_wall(fine, south(17.4), SOUTH, 0.7, y + 7.7, y + 8.2, out=0.06, color=(206, 208, 208), mat=PAINT)
    for d, h in ((21.0, 6.5), (18.6, 6.5), (20.0, 5.5)):
        fine.box(up(south(d) + WEST * 0.25, y + h), (0.3, 0.12, 1.4), color=(30, 31, 33), mat=PAINT)
    # Dark green transformer on its slab at the corner
    q = np.array([e0 - 3.4, n0 + 2.7])
    b.box(up(q, y + 0.1), (5.0, 0.3, 2.9), color=(172, 168, 158), mat=MATTE, skip=("-y",))
    cabinet(b, fine, q + [0.3, 0.1], y + 0.25)
    side, wall = (SOUTH, n0) if k < 3 else (NORTH, n1)
    for d in (10.7, 26.8, 37.2):
        duct(b, fine, (e1 - d, wall), np.array([1.0, 0.0]) if k < 3 else np.array([-1.0, 0.0]), side, y, y + 6.1)


SHEETS = [  # over and between battery blocks: west, south, east, north, height above sea level, colour, hang
    (1948.6, -16330.8, 1955.4, -16320.8, 92.75, (208, 212, 216), 1.0), (1940.6, -16325.4, 1949.4, -16320.8, 92.7, (204, 208, 213), 1.3), (1940.8, -16331.6, 1949.6, -16326.4, 92.8, (30, 66, 170), 1.2),
    (1938.8, -16323.4, 1943.6, -16320.8, 90.6, (30, 66, 170), 0.5), (1942.6, -16311.0, 1951.4, -16307.2, 92.5, (44, 48, 54), 1.8), (1997.2, -16308.9, 2000.0, -16306.2, 91.8, (26, 27, 30), 0.3),
    (1982.0, -16308.9, 1984.6, -16306.4, 91.8, (26, 27, 30), 0.3), (1967.2, -16308.9, 1970.2, -16306.3, 91.8, (26, 27, 30), 0.3),
    (1938.8, -16199.6, 1943.8, -16193.2, 92.6, (212, 215, 219), 1.4), (1943.6, -16245.4, 1950.6, -16242.4, 92.3, (74, 80, 90), 1.2), (1942.4, -16252.2, 1951.0, -16249.0, 92.3, (62, 64, 70), 1.6),
    (1941.5, -16375.3, 1949.8, -16372.9, 92.5, (210, 214, 218), 0.8), (1931.0, -16220.6, 1933.4, -16217.8, 91.6, (34, 62, 158), 0.3)]


def covers(b):
    from . import plan

    for k, (e0, n0, e1, n1, h, color, hang) in enumerate(SHEETS):
        drape(b, e0, n0, e1, n1, plan.y(h), color, hang, seed=70 + k)


def toilets(b):
    """Twenty-seven portable toilets between the batteries and the road."""
    N, R, T, B = (28, 40, 96), (164, 30, 34), (150, 120, 84), (38, 92, 150)
    for n0, row in ((-16222.9, (N, N, R, T, (150, 156, 160), B, B, T)), (-16235.9, (T, T, T, N, T, N, N, R, R, R, T, N, T, R, R, R, R, R, R))):
        for i, c in enumerate(row):
            yard.toilets(b, 1933.6, n0 - 0.6 - 1.21 * i, 90, colors=(c,))
