"""Lists what gives off steam or hot air in the south-west of the city, for src/world/Plumes.ts.

    python -m colossus.plumes        (from pipeline/models, after colossus.publish)

Writes public/data/colossus/plumes.json. Places and heights of the towers: at Colossus 1 from the models, at the two TVA
power stations as models/grid/plants.py builds them, at the refinery and the steel mill from the aerial picture of June 2025
(fans) and the lidar survey of 2017 (heights). The survey has returns from the steam of three cooling towers and of the
refinery stack, which also steams in the picture. The second tower of the mill is younger than the survey and gets the height
of the machine house beside it. Speeds and temperatures of the air are typical values for each kind of machine, those of the
permanent turbines come from their permit.
"""
import json

import numpy as np

from . import machines, plan
from common import GAUGE_ZERO, OUT

# Neighbors: name, east, north, top (NAVD88), radius of one opening, openings, metres between them, heading, m/s, load, degrees
# at the opening on a day of zero, vapour pressure in hPa for chimneys, lux on the ground at night
NEIGHBORS = [
    ("tva-allen-tower", -7699.0, -8654.3, 82.8, 5.9, (8, 2), (18.25, 17.0), 5.4, 8, "allen", 32, None, 25),
    ("tva-allen-stack-1", -7756.2, -8624.7, 117.7, 3.6, (1, 1), (1, 1), 0, 18, "allen", 90, 85, 20),
    ("tva-allen-stack-2", -7760.5, -8669.7, 117.7, 3.6, (1, 1), (1, 1), 0, 18, "allen", 90, 85, 20),
    ("tva-southaven-tower", 2035.0, -16765.1, 99.4, 5.3, (12, 1), (14.817, 1), 0, 8, "southaven", 32, None, 25),
    ("tva-southaven-stack-1", 1982.6, -16717.6, 131.8, 2.7, (1, 1), (1, 1), 0, 18, "southaven", 90, 85, 20),
    ("tva-southaven-stack-2", 1982.6, -16772.1, 131.8, 2.7, (1, 1), (1, 1), 0, 18, "southaven", 90, 85, 10),
    ("tva-southaven-stack-3", 1982.6, -16826.6, 131.8, 2.7, (1, 1), (1, 1), 0, 18, "southaven", 90, 85, 10),
    ("steel-mill-tower", -9452, -10726, 75.2, 4.2, (2, 1), (12.3, 1), 90, 8, "always", 30, None, 30),
    ("steel-mill-tower-2", -9269.6, -10505, 76.5, 2.9, (1, 1), (1, 1), 0, 8, "always", 29, None, 30),
    ("steel-mill-tower-3", -9255.5, -10406.6, 78.0, 2.9, (1, 1), (1, 1), 0, 8, "always", 29, None, 30),
    ("refinery-tower-1", -2219.5, -6526.5, 82.0, 4.3, (2, 1), (12, 1), 0, 8, "always", 32, None, 40),
    ("refinery-tower-2", -2102.5, -6527.5, 86.5, 3.2, (2, 2), (10.8, 7.6), 90, 8, "always", 32, None, 40),
    ("refinery-tower-3", -2349, -6662, 82.0, 4.3, (2, 1), (13.2, 1), 0, 8, "always", 32, None, 40),
    ("refinery-tower-4", -2345.5, -6411.5, 88.0, 3.9, (2, 1), (14.8, 1), 0, 8, "always", 31, None, 40),
    ("refinery-stack", -2184, -6406, 122.0, 1.5, (1, 1), (1, 1), 0, 17, "always", 58, None, 40),
]


def steam(units):
    out = []
    by = {g["phase"]: g for g in machines.machines() if g["unit"] in ("tower_cell_large", "fan_small_evap")}
    for phase, rows, speed, warm, lux in (("c1_towers", 1, 8, 28, 45), ("c1_evap", 1, 7, 27, 45)):
        g = by[phase]
        a = np.asarray(g["at"], float)
        u = units[g["unit"]]
        c = a[:, [0, 2]].mean(0)
        axis = np.linalg.svd(a[:, [0, 2]] - c)[2][0]
        s = np.sort((a[:, [0, 2]] - c) @ axis)
        n = len(a) // rows
        gap = (s[-1] - s[0]) / (n - 1)
        across = (a[:, [0, 2]] - c) @ np.array([axis[1], -axis[0]])
        wide = float(across.max() - across.min()) if rows > 1 else 1.0
        out.append({"id": phase.replace("_", "-"), "at": [round(float(c[0]), 1), round(float(a[:, 1].mean() + u["size"][1]), 2), round(float(c[1]), 1)], "radius": u["fans"][0][3], "count": [n, rows],
                    "gap": [round(float(gap), 2), round(wide, 2)], "heading": round(float(np.degrees(np.arctan2(axis[0], axis[1]))) % 180, 1), "speed": speed, "load": "always", "phase": phase, "warm": warm, "dryBelow": 3, "lux": lux})
    for name, e, n, top, r, count, gap, heading, speed, load, warm, vapour, lux in NEIGHBORS:
        row = {"id": name, "at": [e, round(top - GAUGE_ZERO, 2), n], "radius": r, "count": count, "gap": gap, "heading": heading, "speed": speed, "load": load, "warm": warm, "lux": lux}
        phase = {"tva": "tva_" + name.split("-")[1]}.get(name.split("-")[0])
        out.append(row | ({"vapour": vapour} if vapour else {}) | ({"phase": phase} if phase else {}))
    return out


LOADS = {"one": "colossus1", "pe6000": "permanent", "pgm130": "permanent", "titan350": "permanent"}


def heat(units):
    out = []
    for g in machines.machines():
        u = units[g["unit"]]
        if not u.get("exhaust"):
            continue
        load = LOADS.get(g["site"]) or next((v for k, v in LOADS.items() if k in g["unit"]), "temporary")
        order = g.get("order", (np.arange(len(g["at"])) + 0.5) / len(g["at"]))
        for (e, y, n, turn), rank in zip(g["at"], order):
            a = np.radians(turn)
            for x, up, z, d, celsius, speed in u["exhaust"]:
                k = g.get("scale", 1)
                out.append({"at": [round(float(e + k * (x * np.cos(a) - z * np.sin(a))), 1), round(float(y + k * up), 1), round(float(n - k * (x * np.sin(a) + z * np.cos(a))), 1)], "radius": round(d / 2 * k, 2), "speed": speed, "celsius": celsius,
                            "load": load, "phase": g["phase"], "rank": round(float(rank), 3)})
    return out


def main():
    units = json.loads(plan.FILE.with_name("published").joinpath("units.json").read_text())
    out = {"steam": steam(units), "heat": heat(units)}
    path = OUT / "colossus" / "plumes.json"
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(path, len(path.read_bytes()), "bytes", len(out["steam"]), "steam", len(out["heat"]), "stacks")


if __name__ == "__main__":
    main()
