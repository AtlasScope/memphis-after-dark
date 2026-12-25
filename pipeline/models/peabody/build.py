"""Rebuilds the Peabody, ballpark and arena district: python pipeline/models/peabody/build.py [group ...]

Needs MAD_RAW for the ground (ground/r0_1m.tif) and the open typefaces of the signs. Everything measured is in sites.json and
in the modules beside this file; the parked cars borrow their bodies from models/vehicles. Writes public/data/models/peabody.*
and models/replaced/peabody.json; with group names it only builds those and publishes nothing, to see whether they still work
and what they cost.
"""
import importlib
import json
import sys

from kit import *
from kit import SITES

import diamond
import mesh_format

# name, metres within which the fine work shows, what lights its SHOW parts, "module: buildings"
GROUPS = [
    ("peabody-union", 650, None, "hotel: hotel; lodging: holiday_inn; cotton: barboro_flats van_vleet; offices: tower; mall: mall"),
    ("peabody-river", 650, None, "autozone: autozone_hq autozone_garage; offices: waterford; mainstreet: pembroke gayoso_main majestic; corner: fifty station; cotton: cotton_exchange cotton_row gayoso_house"),
    ("peabody-ballpark", 700, "ballpark", "ballpark: ballpark; lodging: canopy_hilton doubletree garden_inn; garage: place_garage"),
    ("peabody-forum", 700, "arena", "arena: fedexforum forum_garage rock_n_soul; logistics: fedex_logistics; lodging: westin hampton; memorial: mlk_reflection_park"),
    ("peabody-south", 500, None, "memorial: st_patrick clayborn_temple i_am_a_man_plaza"),
]


def triangles(b):
    return sum(len(i) for i in b.i)


def lifted(b):
    """uv are stored from zero up. Walls that start deeper than most move up by 7.2 m, whole courses of every kind of masonry."""
    for k, (p, uv) in enumerate(zip(b.p, b.uv)):
        if not p[0, 3]:  # not those with a window pattern, theirs count from the corner of a bay
            b.uv[k] = uv + 7.2 * np.ceil(np.maximum(0, -uv.min(0)) / 7.2)
    return b


def gather(name, parts):
    """All buildings of a group in one main and one fine mesh round their common middle."""
    sites = []
    for part in parts.split(";"):
        module, names = part.split(":")
        for n in names.split():
            sites.append(getattr(importlib.import_module(module.strip()), n)())
    centre = np.mean([s.frame.c for s in sites], 0).round()
    main, fine = MeshBuilder(name), MeshBuilder(f"{name}-near")
    for s in sites:
        at = (s.frame.c[0] - centre[0], s.y0, centre[1] - s.frame.c[1])
        for whole, own in ((main, s.b), (fine, s.d)):
            if own.count:
                whole.merge(lifted(own), at, s.frame.heading)
        print(f"  {s.id:22s} {triangles(s.b):7d} main {triangles(s.d):7d} fine {len(s.b.presets):4d} window patterns")
    print(f"{name}: {triangles(main)} main, {triangles(fine)} fine, {len(main.presets)} window patterns, within {max(np.hypot(*(s.frame.c - centre)) for s in sites):.0f} m")
    return sites, centre, main, fine


def build(only=()):
    meshes, places, plans, fences, marks = [], [], [], [], {}
    for name, near, show, parts in GROUPS:
        if only and name not in only:
            continue
        sites, centre, main, fine = gather(name, parts)
        at = (centre[0], 0.0, centre[1])
        meshes.append({"mesh": main, "at": at})
        meshes.append({"mesh": fine, "at": at, "fine": True, "near": near})
        if show:  # which programme lights the parts marked SHOW: src/city/gameNights.ts knows when
            marks |= {main.name: {"show": show}, fine.name: {"show": show}}
        for s in sites:
            places += s.places
            plans += s.plans
            fences += s.fences
            for own, within, when in s.guests:
                m = MeshBuilder(own.name).merge(own, (s.frame.c[0] - centre[0], s.y0, centre[1] - s.frame.c[1]), s.frame.heading)
                meshes.append({"mesh": m, "at": at, "fine": True, "near": within})
                marks[m.name] = {"show": when, "during": True} if isinstance(when, str) else {"hours": when}
    return meshes, places, plans, fences, marks


def publish(meshes, places, plans, fences, marks):
    """fences, marks: what src/world/Landmarks.ts has to know beyond save_area(), of the area and of its meshes."""
    save_area("peabody", meshes, places)
    path = mesh_format.OUT / "models" / "peabody.area.json"
    info = json.loads(path.read_text())
    for m in info["meshes"]:
        m |= marks.get(m["name"], {})
    info["fences"] = fences
    path.write_text(json.dumps(info, separators=(",", ":"), ensure_ascii=False))
    save_replaced("peabody", plans)
    missing = set(SITES) - {p["id"] for p in places}
    if missing:
        print("no place for", ", ".join(sorted(missing)))


def holidays():
    """The rink and the lights on the field of the ballpark: an area of its own, peabody.diamond, because it has a season."""
    S = Site("autozone_park")
    at = (S.frame.c[0], S.y0, S.frame.c[1])
    lit, frame = diamond.garden(True)
    parts = [(diamond.garden(False)[0].b, 700, {"hours": diamond.LIT[::-1]}), (lit.b, 700, {"hours": diamond.LIT}), (diamond.bulbs(lit), 3000, {"hours": diamond.LIT, "bulbs": 0.5}), (diamond.visitors(lit, frame), 260, {"hours": diamond.OPEN})]
    meshes = [{"mesh": MeshBuilder(b.name).merge(b, (0, 0, 0), S.frame.heading), "at": at, "fine": True, "near": near} for b, near, _ in parts]
    bodies, legs = diamond.skaters()
    ice = shapely.box(*(diamond.RINK - (30, 15)), *(diamond.RINK + (42, 15)))
    place = {"id": "deck-the-diamond", "name": "Deck the Diamond", "basis": "reconstructed", "base": S.y0 + diamond.GRASS, "top": S.y0 + 21.6, "ring": [S.frame(*q) for q in ice.exterior.coords[:-1]],
             "detail": "From November 21 to January 3 people skate here on 9,600 square feet of ice and walk among figures of light. Where each piece stands is a guess."}
    save_area("peabody.diamond", meshes + [{"mesh": b, "at": at, "fine": True} for b in bodies + legs], [place], season=diamond.SEASON)
    path = mesh_format.OUT / "models" / "peabody.diamond.area.json"
    info = json.loads(path.read_text())
    info["meshes"] = [m | extra for m, (_, _, extra) in zip(info["meshes"], parts)]
    c, along = np.array(S.frame(*diamond.RINK)), np.subtract(S.frame(1, 0), S.frame(0, 0))
    info["rink"] = {"at": [round(float(v), 2) for v in (c[0], S.y0 + diamond.ICE, c[1])], "turn": round(float(np.arctan2(along[1], along[0])), 4), "size": [diamond.LONG, diamond.WIDE], "count": 46, "near": 320, "hours": diamond.OPEN, "hip": diamond.HIP, "bodies": [b.name for b in bodies], "legs": [b.name for b in legs]}
    path.write_text(json.dumps(info, separators=(",", ":"), ensure_ascii=False))


if __name__ == "__main__":
    result = build(sys.argv[1:])
    print(f"together {sum(triangles(m['mesh']) for m in result[0] if not m.get('fine'))} main, {sum(triangles(m['mesh']) for m in result[0] if m.get('fine'))} fine")
    if not sys.argv[1:]:
        publish(*result)
        holidays()
