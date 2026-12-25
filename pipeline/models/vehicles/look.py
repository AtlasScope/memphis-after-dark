"""python3 -m models.vehicles.look out.png name [name ...]: pictures of the models for judging them, see preview.py."""
import sys

import numpy as np

from . import preview, build


def views(b, length, height, paint=(0.30, 0.015, 0.02), size=(620, 360), small=False):
    d = max(length, 4.4) * 1.02
    y = height * 0.5
    if small:
        return [preview.picture(b, e, (0, y, 0), size=size, fov=30, paint=paint) for e in ((d * 0.95, 1.6 + height * 0.2, -d * 1.0), (d * 1.42, 1.1, 0.0), (d * 0.8, 1.9 + height * 0.3, d * 1.05))]
    return [
        preview.picture(b, (d * 0.95, 1.55, -d * 1.05), (0, y, 0), size=size, fov=32, paint=paint),
        preview.picture(b, (d * 1.45, 1.1, 0.0), (0, y, 0), size=size, fov=30, paint=paint),
        preview.picture(b, (-d * 0.85, 1.9, d * 1.1), (0, y, 0), size=size, fov=32, paint=paint),
        preview.picture(b, (d * 0.55, d * 0.95, -d * 0.75), (0, y, 0), size=size, fov=34, paint=paint),
    ]


if __name__ == "__main__":
    out, names = sys.argv[1], sys.argv[2:]
    colours = [(0.30, 0.015, 0.02), (0.62, 0.63, 0.64), (0.02, 0.05, 0.16), (0.02, 0.02, 0.022), (0.35, 0.36, 0.37)]
    pics = []
    for i, n in enumerate(names):
        b, info = build.make(n)
        t = sum(len(x) for x in b.i)
        print(n, t, "triangles", info["size"])
        many = len(names) > 2
        pics += views(b, info["size"][0], info["size"][2], colours[i % 5], size=(430, 250) if many else (620, 360), small=many)
    preview.sheet(pics, out, across=3 if len(names) > 2 else 2)
