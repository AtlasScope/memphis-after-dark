"""Rebuilds the music places, parks, fairgrounds and marks beyond downtown: python pipeline/models/music/build.py [area ...]

Every area is published by itself so that it loads only when somebody comes near. Reads the ground from MAD_RAW; plans and
measurements stand in the modules.
"""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mesh_format import save_area, save_replaced  # noqa: E402
from music.kit import Sheet  # noqa: E402

CLOSE = 45.0  # metres within which wires, grilles and handwriting are drawn

# Published area: distance at which it loads (None: at once), distance of the fine work, sheets (name, east, north, modules).
AREAS = {
    "music": (5200.0, 260.0, [("sun-studio", 2027, -640, ["sun"])]),
    "music.stax": (4200.0, 260.0, [("stax", 2585, -3245, ["stax"])]),
    "music.graceland": (4200.0, 240.0, [("graceland", 3340, -10990, ["graceland", "garden", "gate"]), ("graceland-west", 3165, -10910, ["gate.west", "jets"])]),
    "music.complex": (4200.0, 240.0, [("graceland-complex", 2930, -10990, ["complex"])]),
    "music.guesthouse": (4200.0, 240.0, [("guest-house", 3360, -10600, ["guesthouse"])]),
    "music.crosstown": (None, 300.0, [("crosstown", 4130, 780, ["crosstown"])]),
}


def triangles(b):
    return sum(len(i) for i in b.i)


def draw(name, east, north, parts):
    S = Sheet(name, east, north)
    for part in parts:
        module, _, what = part.partition(".")
        before = [triangles(b) for b in (S.main, S.fine, S.close)]
        getattr(importlib.import_module("music." + module), what or "build")(S)
        m, f, c = (triangles(b) - n for b, n in zip((S.main, S.fine, S.close), before))
        print(f"{part:18s} main {m:7d}  fine {f:7d}  close {c:7d} triangles", flush=True)
    return S


def build(only=()):
    plans = []
    for area, (reach, near, sheets) in AREAS.items():
        if only and area not in only:
            continue
        meshes, places = [], []
        for row in sheets:
            S = draw(*row)
            at = (row[1], 0.0, row[2])
            meshes += [{"mesh": S.main, "at": at}, {"mesh": S.fine, "at": at, "fine": True, "near": near}, {"mesh": S.close, "at": at, "fine": True, "near": CLOSE}]
            places += S.places
            plans += S.plans
        save_area(area, [m for m in meshes if m["mesh"].count], places, near=near, reach=reach)
    if not only:
        save_replaced("music", plans)


if __name__ == "__main__":
    build(set(sys.argv[1:]))
