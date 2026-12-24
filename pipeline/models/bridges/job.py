"""Runs the builders and writes what the app reads: bridges.bin, crossings.json and bridge_extents.json."""
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np

from . import crossings, deso, extents, mud, old
from . import lines as L
from .kit import *
from .site import Site
from .under import Ground

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def collect():
    first = Site()
    first.ground = Ground()
    sites = {"deso": first, "old": Site(first), "mud": Site(first)}
    deso.build(first)
    old.build(sites["old"])
    mud.build(sites["mud"])
    return first, sites


def main(args):
    t = time.time()
    out = REPO / "public" / "data" / "models"
    first, sites = collect()
    lamps = [x for s in sites.values() for x in s.lamps]
    rec = first.steel.merged()
    for i, key in enumerate(("p0", "p1")):
        rec["lamp"][:, i] = lamp_light(rec[key], lamps)
    table, steel, bars = pack_steel(rec, first.steel.zones)
    blobs = {"steel": steel}
    head = {"bars": bars, "blocks": table, "step": STEP, "solids": {}, "uv": UV_STEP}
    parts = {k: (s.solid, True) for k, s in sites.items()}
    parts["tram"] = (mud.tram(first.paints), False)
    for name, (solid, lit) in parts.items():
        m = solid.merged()
        lamp = lamp_code(lamp_light(m["pos"], lamps, unit(m["nrm"]))) if lit else np.zeros(len(m["pos"]))
        high = m["pos"][:, 1] - first.ground.many(m["pos"][:, 0], m["pos"][:, 2]) if lit else np.full(len(lamp), 25.0)
        cells, v, i, nv, ni = pack_solid(m, lamp, high)
        blobs[name + "_v"], blobs[name + "_i"] = v, i
        head["solids"][name] = {"vertices": nv, "indices": ni, "cells": cells}
    head["zones"] = [[z[4], z[3]] for z in first.steel.zones]
    head["frame"] = {"origin": L.uv(0, 0, 0).tolist(), "along": list(L.AXIS), "across": list(L.SIDE)}
    head["paints"] = first.paints.rows
    head["paintNames"] = first.paints.names
    head["layouts"] = first.layouts.rows
    head["lights"] = [x for s in sites.values() for x in s.lights]
    head["signs"] = [x for s in sites.values() for x in s.signs]
    try:
        from . import signs

        head["atlas"], blobs["atlas"] = signs.atlas([x[0] for x in head["signs"]])
    except ImportError:
        pass
    out.mkdir(parents=True, exist_ok=True)
    raw, packed = write_file(out / "bridges.bin", head, blobs)
    size = crossings.build(REPO / "src" / "city" / "crossings.json")
    extents.build(HERE.parent / "bridge_extents.json")
    tri = {k: v["indices"] // 3 for k, v in head["solids"].items()}
    print(f"bridges.bin {packed / 1e6:.2f} MB ({raw / 1e6:.2f} MB unpacked), {bars} bars in {len(table)} blocks, solid triangles {tri}")
    print("bars by level of detail", dict(sorted(Counter(rec["cls"].tolist()).items())), "lights", dict(Counter(x[0] for x in head["lights"])), f"crossings.json {size / 1e3:.0f} kB, {time.time() - t:.0f} s")
