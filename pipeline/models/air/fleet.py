"""Packs all aircraft and ramp vehicles into one file, with the joints of their moving parts.

    python3 pipeline/models/air/build.py fleet
"""

import numpy as np

from common import OUT
from models.vessels.fleet_format import save_fleet

from . import airframe, heli, parts as p, ramp, words
from .specs import SPECS

# What drives a part, see src/world/air/Fleet.ts
GEAR, FLAPS, SPOILERS, REVERSE, DOOR, SPIN = range(6)
TURN, SLIDE, ROUND, FOLD = range(4)
FIXED = ("c172", "pa28", "c208", "c408")


def joints(s):
    """(part, kind, driver, pivot, axis times angle or path) for one aircraft; right side only, the page mirrors them."""
    out = []
    w = airframe.Wing(s.wing, s.gear)
    for k, (a, b) in enumerate(s.flaps[:2]):
        p0, p1 = w.at(a, s.flap_from, False), w.at(b, s.flap_from, False)
        d = (p1 - p0) / np.linalg.norm(p1 - p0)
        chord = float(w.at(a, 1.0)[2] - w.at(a, 0.0)[2])
        pivot = p0 + np.array([0, -0.085 * chord, 0.02 * chord])
        out.append([p.FLAP_IN + k, TURN, FLAPS, *pivot, *(d * np.radians(36))])
    if s.flaps:
        a, b = s.flaps[0][0], s.flaps[-1][1]
        p0, p1 = w.at(a, 0.625, True), w.at(b, 0.625, True)
        d = (p1 - p0) / np.linalg.norm(p1 - p0)
        out.append([p.SPOILER, TURN, SPOILERS, *p0, *(-d * np.radians(52))])
    if s.id not in FIXED:
        for x, r, _, _, pair, _, top, z in s.legs:
            if x < 1.0:
                out.append([p.CENTRE_GEAR, FOLD, GEAR, 0, top, z, 1.55, 0, 0])
            elif not any(j[0] == p.MAIN_GEAR for j in out):
                # Wide bodies fold their legs inwards, high wings into the body.
                out.append([p.MAIN_GEAR, FOLD, GEAR, x, top, z, 0, 0, -1.45])
        out.append([p.NOSE_GEAR, FOLD, GEAR, 0, s.nose_wheel[3], -s.base, 1.6, 0, 0])
    for e in s.engines:
        part = p.SLEEVE_TAIL if e.get("tail") else p.SLEEVE
        if not any(j[0] == part for j in out):
            out.append([part, SLIDE, REVERSE, 0, 0, 0, 0, 0, 0.36 * (e["back"] - e["sleeve"]) + 0.12])
    for e in s.props:
        out.append([p.SPIN, ROUND, SPIN, e["x"], e["y"], e["z"] - s.gear, 0, 0, 1])
    if s.cargo:
        a, c, low, high = s.cargo
        t = airframe.Tube(airframe.fuselage_rows(s), s.gear)
        big = t.at(np.full(181, t.wide), np.linspace(0, np.pi, 181))
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(big, axis=0), axis=1))]
        phi = np.interp(arc[90] - high, arc, np.linspace(0, np.pi, 181))
        h = t.at(np.array([(a + c) / 2]), np.array([phi]))[0]
        out.append([p.CARGO_DOOR, TURN, DOOR, -h[0], h[1], h[2], 0, 0, -1.95])
    return [[round(float(v), 4) for v in j] for j in out]


def about(s):
    """Sizes the page needs: where the wing begins and ends, how the sill of the cargo door lies, propeller discs."""
    tip = s.wing[-1]
    d = {"root": s.body[0] / 2, "span": tip[0], "tail": round(s.stab[0][1] - s.gear - 1.0, 2), "joints": joints(s), "body": [s.body[1] / 2, s.body[2]]}
    # The straight part of the fin, carried down to its foot: the page draws the rudder and the airlines' patterns along it.
    i = int(np.argmax(np.diff([f[0] for f in s.fin])))
    a, high = s.fin[i], s.fin[i + 1]
    k = (s.fin[0][0] - a[0]) / (high[0] - a[0])
    low = [a[j] + (high[j] - a[j]) * k for j in range(3)]
    d["fin"] = [round(float(v), 2) for v in (low[0], low[1] - s.gear, low[2] - s.gear, high[0], high[1] - s.gear, high[2] - s.gear)]
    if s.props:
        d["props"] = [[e["x"], e["y"], round(e["z"] - s.gear, 2), e["r"]] for e in s.props]
    if s.cargo:
        a, c, low, _ = s.cargo
        t = airframe.Tube(airframe.fuselage_rows(s), s.gear)
        big = t.at(np.full(181, t.wide), np.linspace(0, np.pi, 181))
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(big, axis=0), axis=1))]
        phi = np.interp(arc[90] - low, arc, np.linspace(0, np.pi, 181))
        h = t.at(np.array([(a + c) / 2]), np.array([phi]))[0]
        d["sill"] = [round(float(-h[0]), 2), round(float(h[1]), 2), round(float(h[2]), 2)]
    d["door"] = [round(-s.body[0] / 2, 2), round(s.body[2] - 0.35, 2), round((s.doors[0][0] + s.doors[0][1]) / 2 - s.gear, 2)] if s.doors else None
    return d


def build():
    meshes, models = [], {}
    rows = [(s.id, (lambda s: lambda lod: airframe.build(s, lod))(s), about(s)) for s in SPECS]
    rows.append(("ec30", heli.build, {"root": 9, "span": 10, "tail": 99, "joints": [[p.SPIN, ROUND, SPIN, 0, 3.24, 0, 0, 1, 0]], "rotor": [0, 3.24, 0, 5.345], "body": [1.05, 1.5], "fin": [1.0, 6.45, 7.4, 3.34, 6.9, 7.5]}))
    for name, make, info in rows:
        for lod, coarse in (("fine", 1 / 400), ("mid", 1 / 200), ("far", 1 / 50)):
            for m in make(lod):
                meshes.append((m.name, m, coarse))
        models[name] = info
    moving = {
        "loader": [[p.FLAP_IN, SLIDE, FLAPS, 0, 0, 0, 0, 5, 0], [p.FLAP_OUT, SLIDE, SPOILERS, 0, 0, 0, 0, 5, 0]],
        "sock": [[p.FLAP_OUT, TURN, FLAPS, 0, 5.35, -0.12, -1.3, 0, 0]],
    }
    for name, make in ramp.ALL.items():
        meshes.append((f"{name}@0", make(), 1 / 200))
        if name in ramp.FAR:
            meshes.append((f"{name}@1", ramp.far(name, ramp.FAR[name]), 1 / 50))
        models[name] = {"root": 99, "span": 100, "tail": 99, "joints": moving.get(name, [])}
    save_fleet(OUT / "models" / "air.fleet.bin", meshes, {"models": models, "words": words.packed()})
    return meshes


def report(meshes):
    for name, m, _ in meshes:
        print(f"  {name:16} {m.count:6} vertices")
