"""Rebuilds the towers of downtown and Court Square: python pipeline/models/towers/build.py [building ...]

Everything comes from the tables in this package, only the ground under Court Square from MAD_RAW/ground. With names of
buildings nothing is published: they are built and their triangles counted.
"""
import importlib
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1])]

from mesh_format import MeshBuilder, save_area, save_replaced  # noqa: E402
from towers import fhorizon  # noqa: E402
from towers.parts import POINTS  # noqa: E402
from towers.survey import SITES  # noqa: E402

# Meshes that are drawn at any distance -> the buildings in them.
MAIN = {
    "towers_north": ("n100main", "rj", "indigo_rv", "lincoln", "omp"),
    "towers_south": ("courtsq", "exchange", "goodwyn", "ibank", "sterick", "fhorizon"),
}
# Fine work: neighbours together, and how near it appears.
FINE = {
    "towers_north_fine": (620.0, ("n100main", "rj", "indigo_rv")),
    "towers_square_fine": (260.0, ("courtsq",)),
    "towers_court_fine": (560.0, ("lincoln", "exchange", "goodwyn", "ibank")),
    "towers_second_fine": (680.0, ("sterick", "fhorizon", "omp")),
}
# First Horizon draws a tree and a bell with its windows in December (month * 100 + day, Memphis time).
DECEMBER = (1201, 1231)


def middle(keys):
    """East and north in the middle of a group, so that its coordinates stay small and exact."""
    e, n = [SITES[k][0] for k in keys], [SITES[k][1] for k in keys]
    return (float(round((min(e) + max(e)) / 2)), 0.0, float(round((min(n) + max(n)) / 2)))


def triangles(b):
    return sum(len(i) for i in b.i)


def build(only=()):
    rows = [{"mesh": MeshBuilder(name), "at": middle(keys), "of": keys} for name, keys in MAIN.items()]
    rows += [{"mesh": MeshBuilder(name), "at": middle(keys), "of": keys, "fine": True, "near": near} for name, (near, keys) in FINE.items()]
    places, plans = [], []
    for key, (e, n, _, _) in SITES.items():
        if only and key not in only:
            continue
        start = time.time()
        main, fine = MeshBuilder(key), MeshBuilder(key + " fine")
        p, r = importlib.import_module("towers." + key).build(main, fine, (e, n))
        places += p
        plans += r
        for row in rows:
            if key in row["of"]:
                row["mesh"].merge(fine if row.get("fine") else main, offset=(e - row["at"][0], 0, row["at"][2] - n))
        print(f"{key:10s} main {triangles(main):7d}  fine {triangles(fine):7d} triangles  {time.time() - start:5.1f} s", flush=True)
    if only:
        return
    for row in rows:
        print(f"{row['mesh'].name:22s} {triangles(row['mesh']):7d} triangles, {len(row['mesh'].presets)} window patterns")
    save_area("towers", rows, places, lamps=[{"tint": kind, "candela": candela, "at": at} for (kind, candela), at in POINTS.items()])
    save_replaced("towers", plans)
    e, n = SITES["fhorizon"][:2]
    # An area of its own: it loads and shows only while the season lasts.
    save_area("towers.december", [{"mesh": fhorizon.december((e, n)), "at": (e, 0.0, n), "fine": True, "near": 9000.0}], season=DECEMBER)


if __name__ == "__main__":
    build(set(sys.argv[1:]))
