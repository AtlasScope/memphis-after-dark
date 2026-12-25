"""Runs the builders and writes what the app reads: bridges.bin, crossings.json and bridge_extents.json."""
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np
import shapely

from . import crossings, deso, extents, i55, mud, old, repair, signs, tram
from . import lines as L
from .kit import *
from .shade import shade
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
    i55.build(sites["old"])
    mud.build(sites["mud"])
    return first, sites


def main(args):
    t = time.time()
    out = REPO / "public" / "data" / "models"
    first, sites = collect()
    lamps = [x for s in sites.values() for x in s.lamps]
    plan = extents.build(HERE.parent / "bridge_extents.json")
    decks = shapely.union_all([shapely.Polygon(d["polygon"]).buffer(0.3) for d in plan["decks"] if d["on"] == "structure"])
    shapely.prepare(decks)
    rec = first.steel.merged()
    for i, share in enumerate((0.15, 0.85)):  # the very ends lie hidden in other members
        rec["lamp"][:, i] = lamp_light(rec["p0"] + (rec["p1"] - rec["p0"]) * share, lamps, decks)
    # Bars without lights carry the direction of the lamps in the place of the show, on the Mud Island bridge only
    elsewhere = np.array([z[4] != "mud" for z in first.steel.zones])[rec["zone"]]
    rec["show"][elsewhere & (rec["group"] == DARK)] = 0
    meshes = {k: s.solid.merged() for k, s in sites.items()}
    rec["layer"] = old.layers(rec, first)
    rec["open"], sky = shade(rec, list(meshes.values()), first.paints)
    sky = dict(zip(meshes, sky))
    meshes["repair"] = repair.vehicles(first.paints).merged()
    meshes["tram"] = tram.car(first.paints).merged()
    table, steel, bars = pack_steel(rec, first.steel.zones)
    blobs = {"steel": steel}
    head = {"bars": bars, "blocks": table, "step": STEP, "solids": {}, "uv": UV_STEP}
    for name, m in meshes.items():
        still = name != "tram"  # its cars move: no light, ground or shade of a place on them
        lamp = lamp_code(lamp_light(m["pos"], lamps, decks, unit(m["nrm"]))) if still else np.zeros(len(m["pos"]))
        high = m["pos"][:, 1] - first.ground.many(m["pos"][:, 0], m["pos"][:, 2]) if still else np.full(len(lamp), 25.0)
        light = sky.get(name, np.full(len(lamp), 0.75))
        ball = m["mat"][:, 0] & 15 == GLOBE  # they turn toward the eye: the same light at all 33 corners
        light[ball], lamp[ball] = np.repeat(light[ball].reshape(-1, 33).mean(1), 33), 0
        cells, v, i, nv, ni = pack_solid(m, lamp, high, light)
        blobs[name + "_v"], blobs[name + "_i"] = v, i
        head["solids"][name] = {"vertices": nv, "indices": ni, "cells": cells}
    head["zones"] = [[z[4], z[3]] for z in first.steel.zones]
    head["frame"] = {"origin": L.uv(0, 0, 0).tolist(), "along": list(L.AXIS), "across": list(L.SIDE)}
    head["paints"] = first.paints.rows
    head["paintNames"] = first.paints.names
    head["layouts"] = first.layouts.rows
    head["lights"] = [x for s in sites.values() for x in s.lights]
    head["signs"] = [x for s in sites.values() for x in s.signs]
    head["atlas"], blobs["atlas"] = signs.atlas([x[0] for x in head["signs"]])
    out.mkdir(parents=True, exist_ok=True)
    raw, packed = write_file(out / "bridges.bin", head, blobs)
    size = crossings.build(REPO / "src" / "city" / "crossings.json")
    tri = {k: v["indices"] // 3 for k, v in head["solids"].items()}
    print(f"bridges.bin {packed / 1e6:.2f} MB ({raw / 1e6:.2f} MB unpacked), {bars} bars in {len(table)} blocks, solid triangles {tri}")
    print("bars by level of detail", dict(sorted(Counter(rec["cls"].tolist()).items())), "lights", dict(Counter(x[0] for x in head["lights"])), f"crossings.json {size / 1e3:.0f} kB, {time.time() - t:.0f} s")
