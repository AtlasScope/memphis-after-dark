"""Rebuilds every vessel, barge and floating dock: python pipeline/models/vessels/build.py

Writes public/data/models/vessels.bin: the meshes, up to three levels of detail each, and in its head the paint, the
lamps and where running lights and wakes belong. Read by src/world/Vessels.ts. Also lists the outlines of the docks in
pipeline/models/replaced/vessels.json for pipeline/buildings.py.
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[0]), str(HERE.parents[1])]

import barges  # noqa: E402
import boats  # noqa: E402
import guests  # noqa: E402
import riverboats  # noqa: E402
from common import OUT  # noqa: E402
from fleet_format import save_fleet  # noqa: E402
from liveries import DRAW, LIVERIES  # noqa: E402
from mesh_format import save_replaced  # noqa: E402
from river_places import DOCKS  # noqa: E402

MODELS = {
    **{name: boats.towboat for name in boats.SPECS},
    "hopper_rake": lambda n, lod: barges.hopper(n, lod, True),
    "hopper_box": lambda n, lod: barges.hopper(n, lod, False),
    "lids_rake": lambda n, lod: barges.lids(n, lod, True),
    "lids_box": lambda n, lod: barges.lids(n, lod, False),
    "coal": lambda n, lod: barges.pile(n, lod, 3),
    "stacked": barges.stacked,
    "tank": barges.tank,
    "deck": barges.flat_barge,
    "stone": lambda n, lod: barges.pile(n, lod, 11, (-24.0, 24.0), 3.9, 6.0, 3.2, 2.0, 2.76),
    "crane": barges.crane,
    "lashing": barges.lashing,
    "island": riverboats.island,
    "riders": riverboats.riders,
    "queen": riverboats.queen,
    "showboat": riverboats.showboat,
    "little": riverboats.little,
    "yacht": riverboats.yacht,
    "flybridge": riverboats.flybridge,
    "wheel": guests.wheel,
    "viking": guests.viking,
    "tender": guests.tender,
    "dredge": guests.dredge,
    "pontoon": guests.pontoon,
    "jon": guests.jon,
    "cruiser": guests.cruiser,
    "party": guests.party,
    "houseboat": guests.houseboat,
    "buoy_red": guests.buoy(True),
    "buoy_green": guests.buoy(False),
    "searchlight": guests.searchlight,
    "cover_mud": guests.covered(73, 25, (166, 170, 173)),
    "cover_harbor": guests.covered(76, 25, (188, 196, 178), (92, 160, 136)),
    "fingers": guests.fingers,
    "landing_old": lambda n, lod: riverboats.landing_long(n, lod, True),
    "landing_long": riverboats.landing_long,
    "landing_walk": riverboats.landing_walk,
    "landing_work": riverboats.landing_work,
    "landing_shed": riverboats.landing_shed,
    "gangway": riverboats.gangway,
    "supply": guests.supply,
    "drift": guests.drift,
    "driftlet": guests.drift,
    "driftmat": guests.drift,
    "flag": guests.flag,
}
# Models whose middle or far level would be the same mesh again.
SAME = {"jon": (0, 0, 0), "party": (0, 0, 2), "cover_mud": (0, 0, 2), "cover_harbor": (0, 0, 2), "fingers": (0, 0, 2), "searchlight": (0, 1, 1), "wheel": (0, 1, 2), "crane": (0, 1, 2), "drift": (0, 1, 1), "driftlet": (0, 1, 1), "driftmat": (0, 1, 1), "flag": (0, 1, 1), "riders": (0, 1, 1)}


def tidy(value):
    """Numbers rounded to a centimetre, however deep they sit."""
    if isinstance(value, (tuple, list)):
        return [tidy(v) for v in value]
    return round(float(value), 2)


def dock_plans():
    """Outlines of the floating docks: maps show their roofs as buildings, which would be built a second time on top of them."""
    half = {"cover_mud": (17, 41), "cover_harbor": (17, 43), "fingers": (38, 44), "supply": (10, 64)}
    for model, e, n, heading, scale in DOCKS:
        w, long = (v * scale for v in half[model])
        s, c = np.sin(np.radians(heading)), np.cos(np.radians(heading))
        yield [(e + x * c + y * s, n - x * s + y * c) for x, y in ((-w, -long), (w, -long), (w, long), (-w, long))]


def main():
    built, about = [], {}
    for name, make in MODELS.items():
        levels = SAME.get(name, (0, 1, 2))
        first = None
        for lod in sorted(set(levels)):
            mesh = make(name, lod)
            built.append((f"{name}@{lod}", mesh, (0.005, 0.02, 0.04)[lod]))
            first = first or mesh
        about[name] = {"levels": list(levels), "lamps": tidy(first.lamps), "marks": {k: tidy(v) for k, v in getattr(first, "marks", {}).items()}}
    rows = list(LIVERIES)
    paint = [[list(LIVERIES[r].get(k, (0, 0, 0))) for k in range(1, 16)] for r in rows]
    save_fleet(OUT / "models" / "vessels.bin", built, {"models": about, "paint": paint, "rows": rows, "draw": DRAW})
    save_replaced("vessels", dock_plans())


if __name__ == "__main__":
    main()
