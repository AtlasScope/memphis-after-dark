"""Publishes the Colossus sites: mesh bundles and the list of what stands where.

    python -m colossus.publish [one two south units list]        (from pipeline/models; all of them without arguments)

    public/data/models/colossus.<site>.bin        the site in one mesh, for any distance
    public/data/models/colossus.<site>.fine.bin   zones of detail, drawn when the camera is near
    public/data/models/colossus.units.bin         machines, vehicles and lamp posts: fine, plain (.far) and plainest (.block)
    public/data/colossus/sites.json               phases, zones, groups of machines, fences, lamps, texts

src/world/Colossus.ts reads all of it, src/city/colossus.ts knows the dates of the phases and groups.
"""
import importlib
import json
import sys
from pathlib import Path

import numpy as np
import shapely

from . import blocks, halls, lamps, machines, picks, plan, routes, site as sites_, trucks, units, vehicles
from .heights import ground_at
from common import OUT
from mesh_format import MeshBuilder, save_bundle, save_replaced

SITES = ("one", "two", "south")
NAMES = {"one": ("colossus1", "water_recycling"), "two": ("colossus2",), "south": ("spam", "gun_range", "power_plant")}

# Metres between camera and the edge of a zone at which its detail begins to show
NEAR = {"halls": 620, "grounds": 420, "power": 560, "cooling": 460, "solar": 420, "water": 520, "macrohard": 560, "macroharder": 560, "minihard": 520, "strip": 380, "yard": 520, "substation": 560, "spam": 520, "rail": 480, "gun": 480, "plant": 520}

REPLACED = ["c1_north_hall", "c1_north_hall_west", "c1_middle_strip", "c1_south_hall", "c1_office", "c1_office_entry", "c1_dock_north", "c1_se_annex", "c1_sw_annex", "c1_pump_house", "c1_gate_canopy", "c1_south_building",
            "c2_macrohard", "c2_macroharder", "c2_shed_west", "c2_site_office", "spam_main", "spam_highbay", "spam_south", "spam_shop", "spam_shop_canopy", "pp_building_1", "pp_building_2", "pp_building_3", "pp_small_1", "pp_small_2", "pp_small_3",
            "pp_small_4", "pp_small_5"]


def code_ground(b, origin):
    """Writes the height of the ground below every vertex, so that dust and lamp light follow the slope of the yards."""
    p = np.concatenate([q[:, :3] for q in b.p])
    y = plan.y(ground_at(p[:, 0] + origin[0], origin[1] - p[:, 2]))
    code = np.clip(np.round((y + 32.5) * 2), 1, 255)
    k = 0
    for g in b.g:
        g[:, 3] = code[k : k + len(g)]
        k += len(g)


def build_site(name):
    m = importlib.import_module(f"colossus.{name}")
    halls.WALL_LAMPS.clear()
    s = m.build()
    phase = {id(b): when for (_, when), b in s.parts.items()}
    walls = [[name, phase[id(b)], round(float(p[0]), 1), round(float(p[1]), 1), round(float(y), 2), round(float(np.degrees(np.arctan2(o[0], o[1]))))] for b, p, o, y in halls.WALL_LAMPS]
    main, fine, zones = [], [], []
    for zone, b in s.meshes().items():
        code_ground(b, s.origin)
        (fine if zone else main).append(b)
        if zone:
            c, r = s.middle(zone)
            zones.append({"name": b.name, "near": NEAR[zone], "at": [round(float(c[0]), 1), round(float(c[1]), 1), round(float(-c[2]), 1)], "radius": round(r, 1)})
    routes.remember(name, main + fine, s.origin)
    save_bundle(OUT / "models" / f"colossus.{name}.bin", main)
    save_bundle(OUT / "models" / f"colossus.{name}.fine.bin", fine)
    return {"name": name, "origin": [float(v) for v in s.origin], "main": main[0].name, "zones": zones, "walls": walls}


def models():
    """Every repeated model as (name, function, reach of the fine version)."""
    for table in (units.MODELS, vehicles.MODELS, trucks.MODELS, blocks.LAMPS):
        for name, (make, near) in table.items():
            yield name, make, near


def build_units():
    out, info = [], {}
    for name, make, near in models():
        for suffix, fine in (("", True), (".far", False)):
            b = MeshBuilder(name + suffix)
            make(b, fine)
            out.append(b)
            if fine:
                p = np.concatenate([q[:, :3] for q in b.p])
                info[name] = {"near": near, "size": [round(float(v), 2) for v in (np.abs(p[:, 0]).max(), p[:, 1].max(), np.abs(p[:, 2]).max())], "low": round(float(p[:, 1].min()), 2)}
        if name in blocks.BLOCKS:
            b = MeshBuilder(name + ".block")
            blocks.BLOCKS[name](b, False)
            out.append(b)
        for key, table in (("fans", units.FANS), ("exhaust", units.EXHAUST)):
            if name in table:
                info[name][key] = [[round(float(v), 2) for v in row] for row in table[name]]
    save_bundle(OUT / "models" / "colossus.units.bin", out)
    return info


def packed(at, origin):
    """East and north from the origin of the site (5 cm), height (1 cm) and heading (0.1 degree) in one flat list."""
    a = np.asarray(at, float)
    q = np.stack([(a[:, 0] - origin[0]) * 20, a[:, 1] * 100, (a[:, 2] - origin[1]) * 20, np.mod(a[:, 3], 360) * 10], 1)
    return np.round(q).astype(int).reshape(-1).tolist()


def groups(origins):
    out, texts = [], []
    all_ = machines.machines() + machines.vehicles() + machines.people() + machines.poles()
    for g in all_:
        e = {"site": g["site"], "phase": g["phase"], "unit": g["unit"], "at": packed(g["at"], origins[g["site"]])}
        if "order" in g:
            e["order"] = [int(round(v * 1000)) for v in g["order"]]
        if "scale" in g:
            e["scale"] = g["scale"]
        if "tint" in g:
            e["tint"], e["paints"] = g["tint"], [[round(v, 3) for v in p] for p in g["paints"]]
        if "rank" in g:
            e["rank"] = [int(v * 255) for v in g["rank"]]
        t = picks.of_group(g["phase"], g["unit"])
        if t:
            t = {"title": t[0], "detail": t[1], "basis": t[2], "fact": t[3]}
            if t not in texts:
                texts.append(t)
            e["text"] = texts.index(t)
        out.append(e)
    return out, texts, all_


FENCES = [("one", "always", "c1_fence"), ("one", "always", "c1_fence_north"), ("one", "gw_site", "gw_fence"), ("two", "c2_works", "c2_fence_south"), ("south", "pp_west", "pp_fence")]


def fence_paths(name):
    """Course of a fence. The research file draws two of them straight across a drive: at the staff entrance of Colossus 1 the
    fence follows both lanes in to the gates (photograph of September 2026), at the water plant the entrance is left open."""
    o = plan.objects()
    paths = o[name].get("paths") or [o[name]["path"]]
    if name == "c1_fence":
        p = paths[0]
        k = next(i for i, q in enumerate(p) if q[0] > -8476 and q[1] > -9400)
        return [[*p[: k + 1], [-8512.2, -9389.3]], [[-8511.4, -9360.8], [-8472.2, -9364.2], *p[k + 1 :]]]
    if name == "gw_fence":
        rest = shapely.difference(shapely.LineString(paths[0]), shapely.LineString(o["gw_entrance"]["path"]).buffer(6.5))
        return [list(map(list, q.coords)) for q in shapely.get_parts(rest) if q.length > 3]
    return paths


def fences(origins):
    out = []
    for site, phase, name in FENCES:
        o = plan.objects()[name]
        for path in fence_paths(name):
            pts = plan.densify(path, 9.0)
            y = plan.y(ground_at(pts[:, 0], pts[:, 1]))
            q = np.stack([(pts[:, 0] - origins[site][0]) * 20, y * 100, (pts[:, 1] - origins[site][1]) * 20], 1)
            out.append({"site": site, "phase": phase, "height": o.get("height_m", 2.4), "at": np.round(q).astype(int).reshape(-1).tolist()})
    return out


def main(what):
    # What each step knows is kept beside the raw data, so that one site can be built again alone
    scratch = plan.FILE.with_name("published")
    scratch.mkdir(exist_ok=True)
    for name in SITES:
        if name in what:
            info = build_site(name)
            (scratch / f"{name}.json").write_text(json.dumps(info | {"phases": sites_.PHASES}))
            sites_.PHASES[:] = ["always"]
    if "units" in what:
        (scratch / "units.json").write_text(json.dumps(build_units()))
    if "list" not in what:
        return
    info = [json.loads((scratch / f"{n}.json").read_text()) for n in SITES]
    walls = [w for i in info for w in i.pop("walls")]
    lamps.write(walls)
    origins = {i["name"]: i["origin"] for i in info}
    list_, texts, all_ = groups(origins)
    place_texts, places = picks.places()
    owner = {s: n for n, names in NAMES.items() for s in names}
    for p in places:
        p["site"] = owner[p["site"]]
        p["text"] += len(texts)
    out = {"sites": info, "units": json.loads((scratch / "units.json").read_text()), "groups": list_, "fences": fences(origins), "routes": routes.rounds(all_, {n: [p for s, _, f in FENCES if s == n for p in fence_paths(f)] for n in SITES}), "lamps": lamps.published(origins, walls), "texts": texts + place_texts, "places": places}
    path = OUT / "colossus" / "sites.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    import gzip

    print(path, len(path.read_bytes()) // 1000, "KB,", len(gzip.compress(path.read_bytes())) // 1000, "KB compressed")
    if str(OUT).startswith(str(Path(__file__).resolve().parents[3])):
        turn = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        tanks = [np.column_stack([e + 14.4 * np.cos(turn), n + 14.4 * np.sin(turn)]) for e, n in machines.ALLEN_TANKS]
        save_replaced("colossus", [r for n in REPLACED for r in picks.outlines(plan.objects()[n])] + tanks)


if __name__ == "__main__":
    main(set(sys.argv[1:]) or {*SITES, "units", "list"})
