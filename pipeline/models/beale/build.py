"""Rebuilds Beale Street from Main to the Handy House: python pipeline/models/beale/build.py [module ...]

Needs MAD_RAW for the ground, and the streets of pipeline/roads.py in public/data (see paving.py). Everything measured in
photographs, lidar and imagery is in sites.json and signs.json beside this file. Writes public/data/models/beale.* and, on
a full run, models/replaced/beale.json, MAD_RAW/beale/lamps.json with the light that the signs throw on the ground, and
paved.json with the outlines of its floors, on which pipeline/surface.py lets no grass grow.
"""
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1])]

import numpy as np  # noqa: E402
import shapely  # noqa: E402

import kit  # noqa: E402
import neon  # noqa: E402
import paving  # noqa: E402
from mesh_format import BRICK, save_area, save_replaced  # noqa: E402

# name, origin (east, north), metres within which the fine work shows, modules
BLOCKS = [
    ("beale-west", (640, -565), 300, ["north", "south", "yard", "street"]),
    ("beale-east", (850, -605), 300, ["park", "east", "backs", "street"]),
    ("beale-end", (1010, -640), 300, ["church", "end"]),
]


def age(b):
    """Old brick is greyer and darker than the colours one reads off photographs in the sun."""
    for c in b.c:
        k = c[:, 3] == BRICK
        if k.any():
            v = c[k, :3]
            m = v.mean(1, keepdims=True)
            c[k, :3] = np.clip((v * 0.88 + m * 0.12) * 0.86, 0, 255)


def above_lamps(b):
    """Street lamps hang seven metres high and shine down, so nothing of theirs falls on a roof. The shader only knows how
    high a part stands over its ground: the ground under everything that lies above the lamps is put lower."""
    for p, n, g in zip(b.p, b.n, b.g):
        up = (g[:, 3] > 0) & (n[:, 1] > 0.6) & (p[:, 1] - (g[:, 3] / 2 - 32.5) > 7.4)
        g[up, 3] = np.maximum(g[up, 3] - 28, 1)


def build(only=()):
    floor = paving.Ground()
    blocks = []
    for name, origin, near, modules in BLOCKS:
        b = kit.Block(name, origin)
        b.near, b.floor = near, floor
        for m in modules:
            if (only and m not in only) or not (HERE / f"{m}.py").exists():
                continue
            print(m)
            importlib.import_module(m).build(b)
        if b.m.count:
            for part in (b.m, b.f):
                age(part)
                above_lamps(part)
            reach = max(float(np.abs(p[:, [0, 2]]).max()) for g in (b.m, b.f) for p in g.p)
            assert reach < 330, f"{name}: something stands {reach:.0f} m from its block"
            blocks.append(b)
    return blocks, floor


if __name__ == "__main__":
    only = set(sys.argv[1:])
    blocks, floor = build(only)
    meshes = []
    for b in blocks:
        at = (b.origin[0], 0.0, b.origin[1])
        meshes.append({"mesh": b.m, "at": at})
        if b.f.count:
            meshes.append({"mesh": b.f, "at": at, "fine": True, "near": b.near})
        print(f"{b.m.name}: {sum(len(i) for i in b.m.i)} triangles, {sum(len(i) for i in b.f.i)} fine, {len(b.m.presets)} window patterns")
    floor.cover(kit.FLOORS)
    neon.publish(floor)
    save_area("beale", meshes, [p for b in blocks for p in b.places])
    if not only:
        hard = shapely.get_parts(shapely.union_all(kit.HARD).simplify(0.1))
        rings = lambda p: [[[round(v, 1) for v in q] for q in r.coords[:-1]] for r in (p.exterior, *p.interiors)]
        (HERE / "paved.json").write_text(json.dumps([rings(p) for p in hard], separators=(",", ":")) + "\n")
        save_replaced("beale", [r for b in blocks for r in b.plans] + kit.SITES["gone"] + [s["ring"] for s in kit.SITE.values()])
