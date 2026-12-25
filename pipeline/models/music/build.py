"""Rebuilds the music places, parks, fairgrounds and marks beyond downtown: python pipeline/models/music/build.py [area ...]

Every area is published by itself so that it loads only when somebody comes near. Reads the ground from MAD_RAW; plans and
measurements stand in the modules.
"""
import importlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mesh_format import OUT, save_area, save_replaced  # noqa: E402
from music.kit import KEPT, Builder, Sheet  # noqa: E402
from music.mown import lawns, outlines  # noqa: E402

CLOSE = 45.0  # metres within which wires, grilles and handwriting are drawn
BULBS = 2500.0  # the same for strings of bulbs, and what each of them shines with
CANDELA = 0.45

# Published area: distance at which it loads (None: at once), distance of the fine work, sheets (name, east, north, modules).
AREAS = {
    "music": (5200.0, 260.0, [("sun-studio", 2027, -640, ["sun"])]),
    "music.stax": (4200.0, 260.0, [("stax", 2585, -3245, ["stax"])]),
    "music.graceland": (4200.0, 240.0, [("graceland", 3340, -10990, ["graceland", "garden", "gate"]), ("graceland-west", 3165, -10910, ["gate.west", "jets"])]),
    "music.graceland.xmas": (None, 320.0, [("graceland-xmas", 3345, -11002, ["gate.winter"])]),
    "music.complex": (4200.0, 240.0, [("graceland-complex", 2930, -10990, ["complex"])]),
    "music.guesthouse": (4200.0, 240.0, [("guest-house", 3360, -10600, ["guesthouse"])]),
    "music.crosstown": (None, 300.0, [("crosstown", 4130, 780, ["crosstown"])]),
    "music.overton": (4200.0, 240.0, [("overton-park", 5985, 20, ["shell", "brooks", "rusthall"]), ("overton-golf", 6245, -140, ["golf"]), ("overton-lake", 6130, 310, ["park.lake", "park.veterans"])]),
    "music.overton.crowd": (None, 240.0, [("shell-crowd", 5985, 20, ["crowd.lawn"])]),
    "music.zoo": (4200.0, 240.0, [("zoo-gate", 5984, 545, ["zoo"])]),
    "music.stadium": (None, 260.0, [("stadium", 7524, -2648, ["stadium"])]),
    "music.stadium.crowd": (None, 520.0, [("stadium-crowd", 7524, -2648, ["crowd.football"])]),
    "music.fairgrounds": (4200.0, 240.0, [("coliseum", 7258, -2955, ["coliseum"]), ("childrens-museum", 7585, -2210, ["cmom"])]),
    "music.trestle": (4200.0, 240.0, [("trestle", 6305, -2262, ["trestle"])]),
    "music.clark": (None, 300.0, [("clark-tower", 15335, -3600, ["clark"])]),
    "music.hilton": (None, 300.0, [("hilton", 17450, -4400, ["hilton"])]),
    "music.elmwood": (4200.0, 240.0, [("elmwood", 2785, -2295, ["elmwood", "stones.north"]), ("elmwood-south", 2760, -2700, ["stones.south"])]),
    "music.pinkpalace": (4200.0, 240.0, [("pink-palace", 9145, -2165, ["pinkpalace", "pinkpalace.museum"])]),
    "music.royal": (3600.0, 240.0, [("royal-studios", 1511, -3765, ["royal"])]),
    "music.central": (4200.0, 240.0, [("central-high", 3650, -1228, ["schools.central"])]),
    "music.campus": (4200.0, 240.0, [("campus", 11120, -2890, ["schools.normal"])]),
}
# Two small sheets that share one main mesh: a draw call less in every pass, while the fine work of each still comes and goes by itself.
SHARED = {"overton-lake": "overton-golf"}
SEASONS = {"music.graceland.xmas": (1119, 108)}  # first and last day as month and day: from the lighting ceremony to Elvis's birthday
# What lights the parts marked SHOW of a sheet: src/city/gameNights.ts knows when.
SHOWS = {"overton-park": "shell", "shell-crowd": "shell", "stadium": "stadium", "clark-tower": "crown"}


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


def light(area):
    """Names the programme that lights the SHOW parts of the area's meshes; a crowd is there only while it runs. Tells bulbs from meshes."""
    path = OUT / "models" / f"{area}.area.json"
    info = json.loads(path.read_text())
    for m in info["meshes"]:
        if m["name"].endswith("-bulbs"):
            m["bulbs"] = CANDELA
        for sheet, show in SHOWS.items():
            if m["name"].startswith(sheet):
                m["show"] = show
                if "-crowd" in m["name"]:
                    m["during"] = True
    path.write_text(json.dumps(info, separators=(",", ":"), ensure_ascii=False))


def build(only=()):
    plans = []
    for area, (reach, near, sheets) in AREAS.items():
        if only and area not in only:
            continue
        meshes, places, drawn = [], [], {}
        KEPT.clear()
        for row in sheets:
            S = drawn[row[0]] = draw(*row)
            at = (row[1], 0.0, row[2])
            if row[0] in SHARED:
                host = drawn[SHARED[row[0]]]
                host.main.merge(S.main, offset=(S.origin[0] - host.origin[0], 0.0, host.origin[1] - S.origin[1]))
                S.main = Builder(row[0])
            # No water near by: nothing here needs to be drawn once more for the river's mirror image.
            meshes += [{"mesh": S.main, "at": at, "reflect": False}, {"mesh": S.fine, "at": at, "fine": True, "near": near}, {"mesh": S.close, "at": at, "fine": True, "near": CLOSE},
                       {"mesh": S.bulbs, "at": at, "fine": True, "near": BULBS}]
            places += S.places
            plans += S.plans
        guest = area in SEASONS or area.endswith(".crowd")  # what comes and goes stands on ground that another area describes
        kept = [] if guest else outlines(KEPT + lawns(area, [row[1:3] for row in sheets]))
        save_area(area, [m for m in meshes if m["mesh"].count], places, near=near, reach=reach, season=SEASONS.get(area), kept=kept)
        light(area)
    if not only:
        save_replaced("music", plans)


if __name__ == "__main__":
    build(set(sys.argv[1:]))
