"""Rebuilds St. Jude, the medical district and two places on Mud Island: python pipeline/models/north/build.py [group ...]

Reads the survey from MAD_RAW and the outlines in plans.json. Groups: stjude, medical, harbor, landing. A run without
groups also writes pipeline/models/replaced/north.json, the outlines the general buildings leave free.
"""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from kit import Sheet, daylight_off, tended  # noqa: E402
from mesh_format import save_area, save_replaced  # noqa: E402

# Published area -> its sheets (name, east, north, what stands on it), how near the fine work appears, when it loads.
GROUPS = {
    "stjude": ("north", 520.0, None, [
        ("north-west", 1330, 1010, ["clinics", "lodging", "garages.offices", "garages.drug_plant", "garages.garage2", "grounds.forecourt"]),
        ("north-core", 1600, 960, ["hospital", "labs", "alsac", "grounds", "garages.offices305", "garages.event_hall"]),
        ("north-east", 1910, 1020, ["research", "garages.garage3", "garages.garage1", "garages.data_center", "sites"]),
    ]),
    "medical": ("north.medical", 520.0, None, [("north-medical", 2280, -40, ["victorian", "adams", "medical", "trauma", "health"])]),
    "harbor": ("north.harbor", 480.0, 4200.0, [("north-harbor", 510, 1880, ["harbor", "market", "commons", "zephyr"])]),
    "landing": ("north.landing", 420.0, 3600.0, [("north-landing", 275, 3920, ["landing"])]),
}


def triangles(b):
    return sum(len(i) for i in b.i)


def draw(name, east, north, parts):
    S = Sheet(name, east, north)
    for part in parts:
        module, _, what = part.partition(".")
        m, f = triangles(S.main), triangles(S.fine)
        getattr(importlib.import_module(module), what or "build")(S)
        print(f"{part:22s} main {triangles(S.main) - m:7d}  fine {triangles(S.fine) - f:7d} triangles", flush=True)
    for b in (S.main, S.fine):
        if b.count:
            daylight_off(b)
    return S


def build(only=()):
    plans = []
    for key, (area, near, reach, sheets) in GROUPS.items():
        if only and key not in only:
            continue
        meshes, places, lamps = [], [], {}
        for row in sheets:
            S = draw(*row)
            at = (row[1], 0.0, row[2])
            meshes += [{"mesh": S.main, "at": at}, {"mesh": S.fine, "at": at, "fine": True, "near": near}]
            places += S.places
            plans += S.plans
            for k, at in S.lamps.items():
                lamps.setdefault(k, []).extend(at)
        seen = [{"tint": t, "candela": c, "at": at} for (t, c), at in lamps.items()]
        save_area(area, [m for m in meshes if m["mesh"].count], places, near=near, reach=reach, lamps=seen, kept=tended())
    if not only:
        save_replaced("north", plans)


if __name__ == "__main__":
    build(set(sys.argv[1:]))
