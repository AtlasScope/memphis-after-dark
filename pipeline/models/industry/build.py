"""Everything industrial round Memphis: the refinery, the port on President's Island, mills, elevators, works and yards.

    python pipeline/models/industry/build.py            all of it
    python pipeline/models/industry/build.py refinery   only one part

Each part becomes its own area with its own reach, so that nobody downloads the steel mill who stays on Beale Street.
What all parts look like from afar goes into `industry.skyline`, one light mesh that is there from the start.
"""
import importlib
import json
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent.parent)]

from common import OUT  # noqa: E402
from kit import MeshBuilder, lamp_list  # noqa: E402
from mesh_format import save_area, save_replaced  # noqa: E402

# Part: module and the distance from its middle within which it is fetched
PARTS = {"refinery": ("refinery", 5200), "island": ("island", 5200), "mill": ("mill", 4800), "steel": ("steel", 5000), "works": ("works", 4800), "bank": ("bank", 5200)}
KEEP = HERE.parent.parent / ".cache/industry"  # what single parts leave behind for the shared files


def one(part):
    module, reach = PARTS[part]
    sites = importlib.import_module(module).build()
    meshes = [m for w in sites for m in w.finish()]
    places = [p for w in sites for p in w.places]
    save_area(f"industry.{part}", meshes, places, reach=reach, lamps=lamp_list(sites))
    KEEP.mkdir(parents=True, exist_ok=True)
    far = [(w.f, tuple(w.o)) for w in sites if w.f.count]
    (KEEP / f"{part}.pkl").write_bytes(pickle.dumps({"far": far, "plans": [p for w in sites for p in w.plans]}))
    tri = {k: sum(len(i) for w in sites for i in getattr(w, k).i) for k in "bmdf"}
    print(f"{part}: {tri} triangles, {sum(len(w.lamps) for w in sites)} lamps")


def shared():
    """The light mesh of all parts and the list of buildings that are modelled here."""
    rows = {p.stem: pickle.loads(p.read_bytes()) for p in sorted(KEEP.glob("*.pkl"))}
    groups = {}
    for part, r in rows.items():
        for b, (e, n) in r["far"]:
            groups.setdefault("north" if n > 1500 else "south", []).append((b, e, n))
    meshes = []
    for name, parts in groups.items():
        e0, n0 = (round(sum(p[i] for p in parts) / len(parts)) for i in (1, 2))
        m = MeshBuilder(f"industry.skyline.{name}")
        for b, e, n in parts:
            m.merge(b, (e - e0, 0, n0 - n))
        meshes.append({"mesh": m, "at": (e0, 0, n0)})
    save_area("industry.skyline", meshes)
    save_replaced("industry", [p for r in rows.values() for p in r["plans"]])


if __name__ == "__main__":
    for part in sys.argv[1:] or PARTS:
        one(part)
    shared()
    size = {p.name: p.stat().st_size for p in sorted((OUT / "models").glob("industry.*"))}
    print(json.dumps(size, indent=1), sum(size.values()))
