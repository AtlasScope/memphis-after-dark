"""Condenses the research on single buildings into pipeline/building_notes.json, which buildings.py reads.

    python pipeline/building_notes.py

Input: research/arch_*.json (dossiers from photographs, nominations and the press; every record names its sources) and
research/facades_from_naip.json (wall colours, storey heights and window spacing read from the lean of walls in the
June 2025 aerial picture). The result holds facts only: positions, years, heights, colours, spacings.
"""
import json
import re

from common import RAW, REPO

OUT = REPO / "pipeline/building_notes.json"
WORDS = [("glass", "glass"), ("curtain", "glass"), ("terra", "terracotta"), ("limestone", "stone"), ("stone", "stone"), ("marble", "stone"), ("granite", "stone"), ("stucco", "stucco"), ("precast", "precast"), ("concrete", "precast"), ("brick", "brick"), ("clapboard", "siding"), ("siding", "siding"), ("metal", "metal"), ("steel", "metal"), ("panel", "panel")]  # fmt: skip

# Heights above the street of what was built since the 2017 survey: east, north, radius, height, storeys, year. Outlines
# whose middle lies within the radius take them; radius 0 means the outline that holds the point. The list written also
# holds rows that begin with the id of an outline instead of a position.
BUILT = [
    [2130, -285, 100, 11.0, 3, 2023], [2082, -226, 5, 11.0, 3, 2023], [2145, -247, 5, 11.0, 3, 2023], [2062, -342, 5, 11.0, 3, 2023],  # Orleans Station
    [1233, 1865, 5, 11.0, 3, 2018], [1164, 1874, 5, 11.0, 3, 2018], [1264, 1959, 5, 11.0, 3, 2018],  # Uptown Flats
    [2843, -23, 0, 13.0, 4, 2022],  # Le Bonheur, parking deck
    [1647, 3259, 0, 7.5, 1, 2019], [2108, 909, 0, 9.0, 1, 2024], [2157, 2167, 0, 5.0, 1, 2019],
]  # fmt: skip
# Buildings without any outline on the map, drawn from the June 2025 aerial picture; heights are estimates.
ADDED = [
    dict(name="Le Bonheur Children's Hospital, west wing", ring=[[2497.5, 42.8], [2525.6, 39.9], [2515.8, -34.9], [2488.7, -31.0]], height=19.0, floors=4, year=2023, **{"class": "hospital"}),
    # Two blocks of flats that no map has yet. Outlines from the 2025 picture, moved back by its lean; heights from the width of their leaning walls.
    dict(ring=[[1208.8, -1404.7], [1244.8, -1413.2], [1244.0, -1416.2], [1281.8, -1426.7], [1275.2, -1461.7], [1257.8, -1458.2], [1261.8, -1440.2], [1235.8, -1433.7], [1237.0, -1429.9], [1206.8, -1423.0]], height=14.5, floors=4, year=2025, **{"class": "apartments"}),
    dict(ring=[[1265.8, -1483.7], [1275.8, -1497.0], [1245.8, -1520.7], [1263.5, -1543.7], [1303.8, -1515.2], [1312.2, -1526.7], [1261.5, -1566.2], [1223.2, -1517.2]], height=14.5, floors=4, year=2023, **{"class": "apartments"}),
    # Roofs that the 2017 survey saw, that still stand in the 2025 picture and that no map has; their heights are measured.
    dict(ring=[[-381.3, -2719.1], [-382.2, -2742.0], [-351.4, -2743.2], [-350.5, -2720.3]], **{"class": "industrial"}),
    dict(ring=[[-888.9, -2894.0], [-890.5, -2951.2], [-877.0, -2951.6], [-875.4, -2894.4]], **{"class": "roof"}),
]
# What the two blocks of flats are made of, as the picture shows it.
SEEN = [
    dict(e=1269, n=-1439, material="brick", wall=[150, 82, 74], trim=[222, 222, 218], floor=3.4),
    dict(e=1242, n=-1534, material="panel", wall=[182, 190, 196], trim=[226, 226, 222], floor=3.4),
]
# Dossiers on whole quarters, parks and sites, which describe no single outline.
AREAS = set("""harbortown cottonrow pinch uptown_houses lauderdale snuff victorian courtsq riverwalk memphis_sign civicplaza mi_lawnlogo
mi_south marina greenbelt skybridge northmemphis_works sj_arc2 sj_garage_new madison969 orleans uptown_flats cotton_row south_main_row
bluff_walk downtown_south_murals tom_lee_park riverside_drive cobblestone_landing i_am_a_man_plaza mlk_reflection_park martyrs_park
ashburn_coppock chickasaw_heritage ida_b_wells_plaza elvis_plaza meander_sculpture memphis_flyway rooftop_tanks handy_park
south_bluffs_houses kings_palace_row flynns_row ghost_river_row metal_museum_bluff""".split())
# How the dossiers say that the 2017 survey shows something else.
NEWER = r"entirely new|new since|new:|new\.|new or rebuilt|all new|built after|nylon net|new bar built|everything\."
# Outlines on the map where nothing stands, beyond the lists in the dossiers: east, north, radius, sources to drop.
GONE = [[2092, -262, 42, "Esri"], [2827, -558, 30, ""], [1963, 808, 40, ""], [2399, -210, 45, "Esri"], [1373, 3822, 50, ""], [6662, -8522, 15, ""]]
# Outlines of water towers, as the leaning picture shows them: up to twenty metres from where they stand. src/world/Industry.ts draws those.
WATER_TOWERS = [
    (19283, 10120), (21052, 9305), (12305, 9131), (16655, 8392), (18797, 7455), (21051, 7136), (17087, 6846), (1629, 6735), (-12143, 5780), (-14111, 4248),
    (-11582, 1331), (-8610, 983), (-8596, 982), (7695, 387), (-11379, -1381), (-13137, -2118), (-4367, -5153), (-4387, -5157), (22907, -6653), (52, -6810),
    (-259, -6840), (15627, -15350), (3474, -15496), (22817, -15535), (22649, -17007), (2321, -17096), (10801, -17801), (24236, -17828), (7390, -17864),
]  # fmt: skip
GONE += [[e, n, 3, ""] for e, n in WATER_TOWERS]


def first_year(text):
    """The first year named in a note such as 'about 1883' or '1910, enlarged 1914'."""
    m = re.search(r"\b(1[789]\d\d|20[0-3]\d)\b", str(text or ""))
    if m:
        return int(m[1])
    m = re.search(r"\b(1[789]\d0|20[0-3]0)s\b", str(text or ""))
    return int(m[1]) + 5 if m else None


def number(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def colour(v):
    if isinstance(v, dict):
        v = next((q for q in v.values() if isinstance(q, list)), None)
    return [int(q) for q in v] if isinstance(v, list) and len(v) == 3 and all(number(q) is not None for q in v) else None


def note(b):
    """One dossier in the few words the builder understands."""
    f = b.get("footprint") or {}
    if b.get("id") in AREAS:
        return None
    e, n = number(f.get("center_E")) or number(b.get("local_E")), number(f.get("center_N")) or number(b.get("local_N"))
    if e is None or n is None:
        return None
    text = str(b.get("wall_material") or "").lower()
    wall = next((m for w, m in sorted(WORDS, key=lambda q: text.find(q[0]) if q[0] in text else 999) if w in text), None)
    if "paint" in text and wall == "brick":
        wall = "painted"
    w = b.get("window_pattern") or {}
    out = dict(e=round(e, 1), n=round(n, 1), name=b.get("name"), year=first_year(b.get("year")), tier=b.get("tier"), material=wall)
    out |= {k: colour(b.get(k + "_srgb")) for k in ("wall", "trim", "glass", "roof")}
    out |= dict(bay=number(w.get("bay_m")), floor=number(w.get("floor_m")), w=number(w.get("win_w_ratio")), h=number(w.get("win_h_ratio")))
    night = str(b.get("night_lighting") or "").lower()
    if night.startswith("dark") or b.get("id") == "sterick":
        out["dark"] = 1  # empty: nobody switches a light on
    if any(q in night for q in ("floodlit", "uplight", "washed", "lit at night")):
        out["lit"] = 1
    if re.match(NEWER, str(b.get("changed_since_2017") or "").lower()) and number(b.get("height_m")):
        out["height"] = b["height_m"]  # the 2017 survey shows what stood here before
        out["floors"] = number(b.get("floors"))
        out["year"] = out["year"] or 2020
    return {k: v for k, v in out.items() if v is not None}


def main():
    base = RAW.parent / "research"
    notes, gone = [dict(b) for b in SEEN], [list(g) for g in GONE]
    for p in sorted(base.glob("arch_*.json")):
        d = json.loads(p.read_text())
        rows = d["buildings"] if isinstance(d, dict) else d
        notes += [q for q in map(note, rows) if q]
        meta = d.get("meta", {}) if isinstance(d, dict) else {}
        for k in ("overture_ghosts", "demolished_but_still_mapped"):
            gone += [[round(i["local_E"]), round(i["local_N"]), 6, ""] for i in (meta.get(k) or {}).get("items", [])]
        for c in meta.get("corrections_to_2017_lidar") or []:
            if c.get("kind") == "gone" and number(c.get("local_E")) is not None and number(c.get("local_N")) is not None:
                gone.append([round(c["local_E"]), round(c["local_N"]), 6, "Esri"])
    # Outlines on ground that was bare in 2017, with heights read from the lean of their walls in the 2025 picture.
    built = [list(b) for b in BUILT]
    p = RAW / "arch_south/new_since_2017.json"
    if p.exists():
        for b in json.loads(p.read_text())["items"]:
            if number(b.get("height_m")):
                built.append([b["footprint_id"], 0, 0, b["height_m"], max(1, round(b["height_m"] / 3.2)), 2021])
    facades = []
    for b in json.loads((base / "facades_from_naip.json").read_text())["buildings"]:
        q = dict(id=b["overture_id"], name=b["name"], floor=b.get("floor_height_m"), bay=b.get("window_spacing_m"))
        if b.get("palette"):
            q["wall"] = [round(v, 3) for v in max(b["palette"][:2], key=lambda v: v["share"])["reflectance"]]
        facades.append({k: v for k, v in q.items() if v is not None})
    line = lambda rows: "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows) + "\n]"
    OUT.write_text('{"buildings":' + line(notes) + ',\n"facades":' + line(facades) + ',\n"built":' + line(built) + ',\n"added":' + line(ADDED) + ',\n"gone":' + line(gone) + "}\n")
    print(len(notes), "buildings,", len(facades), "facades,", len(gone), "gone,", OUT.stat().st_size // 1000, "kB")


if __name__ == "__main__":
    main()
