"""Rebuilds the government quarter, the Pinch and Uptown: python pipeline/models/civic/build.py [name ...]"""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kit import MeshBuilder, Group, pair, save_area, save_replaced  # noqa: E402

GROUPS = [
    ("civic-core", 870, 480, ["cityhall", "federal", "mainstreet", "courthouse", "adams", "archives", "firstpres", "reserve", "firstumc", "plaza"]),
    ("justice", 1240, 560, ["poplar", "stmary", "crowne", "barry", "lauderdale"]),
    ("pinch", 1010, 1140, ["pinch", "mata"]),
    ("uptown", 1130, 1750, ["greyhound", "kent", "flats"]),
    ("snuff", 1290, 2220, ["snuff", "silos", "soul", "burkle"]),
    ("grind", 1360, 2860, ["grindcity", "amp", "grain"]),
]


def build(only=()):
    groups = []
    for name, e, n, keys in GROUPS:
        g = Group(name, e, n)
        for key in keys:
            if only and key not in only:
                continue
            m, f = pair(key)
            info = importlib.import_module(key).build(m, f)
            g.put(key, m, f, **info)
            print(f"{key:12s} main {sum(len(i) for i in m.i):7d}  fine {sum(len(i) for i in f.i):7d} triangles")
        groups.append(g)
    return groups


if __name__ == "__main__":
    groups = [g for g in build(set(sys.argv[1:])) if g.main.count]
    lamps = {}
    for g in groups:
        for kind, at in g.lamps.items():
            lamps.setdefault(kind, []).extend(at)
    save_area("civic", [m for g in groups for m in g.meshes()], [p for g in groups for p in g.places], lamps=[{"tint": t, "candela": c, "at": at} for (t, c), at in lamps.items()])
    if len(sys.argv) == 1:
        save_replaced("civic", [r for g in groups for r in g.plans])
