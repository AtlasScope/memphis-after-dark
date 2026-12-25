"""Small models of which many stand about. The power transformer of every substation is typical for 30 to 100 MVA, not a
survey of any single one; the panels are a table of seven solar modules. Where they stand is from OpenStreetMap and from
photographs."""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
for p in (HERE.parent, HERE.parent.parent):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from common import OUT  # noqa: E402
from mesh_format import CARPAINT, CONCRETE, PAINT, MeshBuilder, save_bundle  # noqa: E402

GREY, FIN, BROWN = (142, 150, 152), (120, 129, 132), (112, 74, 60)


def transformer():
    b = MeshBuilder("transformer")
    b.ground = 0.0
    low = lambda p: np.clip(0.5 + 0.5 * p[:, 1] / 2.0, 0.5, 1)
    b.box((0, 0.2, 0), (6.4, 0.5, 9.6), color=(160, 157, 148), mat=CONCRETE, skip=("-y",))
    b.box((0, 2.3, 0), (2.9, 3.7, 5.6), color=GREY, mat=PAINT, ao=low, skip=("-y",))
    b.box((0, 4.2, 0), (3.2, 0.16, 5.9), color=GREY, mat=PAINT)
    for s in (-1, 1):
        for k in range(8):
            z = -2.45 + k * 0.7
            b.box((s * 2.0, 2.35, z), (0.95, 2.9, 0.22), color=FIN, mat=PAINT, ao=0.75)
        for y in (0.95, 3.75):
            b.beam((s * 2.0, y, -2.6), (s * 2.0, y, 2.6), 0.2, 0.2, color=GREY, mat=PAINT)
        for k in range(3):
            c = (s * 2.5, 2.3, -1.75 + k * 1.75)
            b.tube([c, (c[0] + s * 0.16, c[1], c[2])], 0.6, sides=10, color=(66, 70, 72), mat=PAINT)
    b.tube([(-1.5, 5.25, 3.3), (1.5, 5.25, 3.3)], 0.52, sides=12, color=GREY, mat=PAINT)
    for x in (-1.1, 1.1):
        b.beam((x, 4.2, 3.0), (x, 5.0, 3.3), 0.14, 0.14, color=GREY, mat=PAINT)
    # High voltage bushings lean outwards at one end, low voltage ones stand at the other
    for x in (-1.0, 0.0, 1.0):
        a, e = np.array([x, 4.25, -1.0]), np.array([x * 1.8, 6.7, -1.9])
        pts = [a + (e - a) * t for t in np.linspace(0, 1, 12)]
        b.tube(pts, [0.24 if i % 2 else 0.13 for i in range(12)], sides=7, color=BROWN, mat=PAINT)
        b.tube([e, e + (e - a) * 0.1], 0.05, sides=4, color=(176, 178, 176), mat=PAINT)
        q = np.array([x * 1.05, 4.25, 1.3])
        b.tube([q + (0, h, 0) for h in np.linspace(0, 1.0, 6)], [0.17 if i % 2 else 0.1 for i in range(6)], sides=6, color=BROWN, mat=PAINT)
    b.box((1.0, 1.7, -3.05), (1.2, 1.9, 0.5), color=(196, 198, 194), mat=PAINT)
    return b


def panels(width=1.65, length=6.6, modules=7):
    """Solar modules side by side on their tube. The posts are not part of it, because the table leans and may follow the
    sun (src/world/gridSolar.ts). The cells take the colour that the page gives to each copy."""
    b = MeshBuilder("panels")
    # The cells stand well clear of their frame: far from the middle of the map a page knows places to two millimetres
    b.box((0, -0.02, 0), (width, 0.04, length), color=(160, 164, 168), mat=PAINT)
    b.box((0, -0.11, 0), (0.13, 0.13, length), color=(158, 163, 164), mat=PAINT)
    x, h = width / 2 - 0.025, length / modules / 2 - 0.02
    for k in range(modules):
        z = -length / 2 + (k + 0.5) * length / modules
        b.flat([(-x, 0.03, z - h), (-x, 0.03, z + h), (x, 0.03, z + h), (x, 0.03, z - h)], [(0, 1, 2, 3)], color=(40, 52, 92), mat=CARPAINT)
    return b


def build():
    save_bundle(OUT / "models" / "grid.units.bin", [transformer(), panels()])


if __name__ == "__main__":
    build()
