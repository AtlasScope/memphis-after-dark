"""What guards a street where rails cross it: mast with crossbuck, bell and red lamps, and arms of several lengths.

The mast stands at the origin, facing the traffic that comes towards -z (it faces +z); the street lies to its left, at -x.
"""

import numpy as np
import shapely

from kit import FRAME, IRON, LETTER, RAIL, SKIN, Stock, lamp
from mesh_format import LAMP, MATTE, METAL, PAINT, RUBBER

ARMS = (4, 5, 6, 7, 8, 9, 10, 12)  # lengths there are, metres
RED, BLACK, SILVER = (255, 38, 28), (24, 24, 25), (176, 178, 178)


def lamps(m, z, y, half=0.38):
    """A pair of red lamps on a crossbar, with black discs behind them and hoods above."""
    for k, x in enumerate((-half, half)):
        for s in (-1, 1) if m.lod == 0 else (1,):
            zz = z + s * 0.13
            m.cylinder((x, y, zz - s * 0.03), (x, y, zz), 0.30, 16 if m.lod == 0 else 8, True, color=BLACK, mat=PAINT)
            lamp(m, (x, y, zz + s * 0.02), 0.15, s, RED, 5.0, 11 + k)
            if m.lod == 0:
                ang = np.linspace(-0.2, np.pi + 0.2, 9)
                a = [(x + 0.17 * np.cos(t), y + 0.17 * np.sin(t), zz) for t in ang]
                b = [(x + 0.17 * np.cos(t), y + 0.17 * np.sin(t), zz + s * (0.10 + 0.20 * max(0, np.sin(t)))) for t in ang]
                for flip in (False, True):
                    m.skin([a, b], crease=40, flip=flip, color=BLACK, mat=PAINT)
        m.lamps.append(["red", x, y, z + 0.18, 1, k])
        m.lamps.append(["red", x, y, z - 0.18, -1, k])
    m.beam((-half, y, z), (half, y, z), 0.05, 0.05, part=RAIL, mat=METAL)


def mast(name, lod):
    m = Stock(name, lod)
    n = 10 if lod == 0 else 6
    m.lathe([(0.24, 0.0), (0.24, 0.10), (0.10, 0.22), (0.065, 0.24), (0.060, 4.35), (0.0, 4.42)], (0, 0, 0), n, part=RAIL, mat=METAL)
    # Two boards crossed at right angles, white with black letters.
    for a in (np.pi / 4, -np.pi / 4):
        c, s = np.cos(a), np.sin(a)
        half, h = 0.61, 0.115
        z = 0.10 if a > 0 else 0.085
        v = np.array([(-half, -h), (half, -h), (half, h), (-half, h)]) @ np.array([[c, s], [-s, c]])
        for f in (1, -1):
            q = np.array([(x, 3.85 + y, z * f) for x, y in v])
            uv = [(8 - half, 8 - h), (8 + half, 8 - h), (8 + half, 8 + h), (8 - half, 8 + h)]
            m.add(q if f > 0 else q[::-1], np.tile([0, 0, f], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=uv if f > 0 else uv[::-1], color=(226, 226, 222), mat=68 if lod < 2 else PAINT)
            m.g[-1][:, 3] = 1 if a > 0 else 2
    lamps(m, 0.0, 2.75)
    if lod == 0:
        m.lathe([(0.0, 4.42), (0.10, 4.45), (0.16, 4.56), (0.13, 4.62), (0.0, 4.64)], (0, 0, 0), 10, part=RAIL, mat=METAL)  # bell
    return m


def machine(name, lod):
    """The box that lifts the arm, halfway up the mast."""
    m = Stock(name, lod)
    m.box((0.0, 1.12, -0.24), (0.52, 0.66, 0.34), part=RAIL, mat=METAL)
    if lod == 0:
        m.box((0.0, 1.12, -0.42), (0.40, 0.50, 0.02), part=RAIL, mat=METAL)
        m.cylinder((-0.30, 1.12, -0.24), (0.30, 1.12, -0.24), 0.07, 8, True, part=RAIL, mat=IRON)
    return m


def arm(long):
    def build(name, lod):
        """Lowered it lies along -x from its axle at the origin; the counterweights stand on the other side."""
        m = Stock(name, lod)
        for s in (-1, 1) if lod == 0 else (0,):
            m.beam((0.9, 0.0, s * 0.27), (0.0, 0.0, s * 0.27), 0.05, 0.12, part=RAIL, mat=METAL)
            m.box((0.80, 0.0, s * 0.27), (0.36, 0.34, 0.09 if lod == 0 else 0.4), part=RAIL, mat=IRON)
            m.beam((0.0, 0.0, s * 0.27), (-0.9, 0.0, 0.0), 0.05, 0.10, part=RAIL, mat=METAL)
        n = int(long / 0.41) if lod < 2 else 1
        for k in range(n):
            a, b = -0.8 - (long - 0.8) * k / n, -0.8 - (long - 0.8) * (k + 1) / n
            m.box(((a + b) / 2, 0, 0), (abs(a - b), 0.115, 0.04), skip=("+x", "-x"), color=(196, 28, 28) if k % 2 == 0 else (226, 226, 222), mat=PAINT)
        # Three red lamps: the one at the tip stays on, the others take turns.
        for k, x in enumerate((-long + 0.12, -0.62 * long, -0.32 * long)):
            m.box((x, 0.12, 0), (0.09, 0.14, 0.12), color=BLACK, mat=PAINT)
            for s in (-1, 1) if lod < 2 else ():
                lamp(m, (x, 0.13, s * 0.065), 0.05, s, RED, 3.0, (10, 11, 12)[k])
            m.lamps += [["red", x, 0.13, 0.09, 1, (2, 0, 1)[k]], ["red", x, 0.13, -0.09, -1, (2, 0, 1)[k]]]
        return m

    return build


SIGNALS = {"mast": mast, "machine": machine, **{f"arm{n}": arm(n) for n in ARMS}}
