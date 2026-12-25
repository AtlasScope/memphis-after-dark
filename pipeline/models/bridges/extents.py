"""Writes bridge_extents.json: which ground plan the bridges cover, for the people who cut roads and rails around them."""
import json
from pathlib import Path

import numpy as np

from . import lines as L

# OpenStreetMap ways (ODbL) that these decks replace inside the polygons. Everything else inside a polygon passes below.
OSM = {
    "i40_relief_viaduct": [40945180, 40945184],
    "i40_embankment": [40945182, 943052846, 943052843, 12777093, 943052840, 1523791560, 938476307],
    "i40_girders": [37908564, 172865935, 172865936, 1523781652, 123680960],
    "i40_arches": [1523781652, 123680960, 1523781654],
    "i40_trunk": [1523781654, 123680960, 123680959, 40944988, 943060679, 1523781653, 49496141],
    "i40_main_a": [123680959, 40944988, 49496141],
    "i40_main_b": [123680959, 40944988],
    "i40_main_c": [40944989, 123680950, 40944990, 24332006, 19621484, 123680962],
    "i40_eb_exit_a": [1523781653, 19607310],
    "i40_eb_exit_b": [19607310, 943060681],
    "i40_eb_exit_c": [943060680],
    "i40_eb_stub": [],
    "i40_eb_front": [49496153],
    "i40_wb_common": [49496141, 943052839, 943052838],
    "i40_wb_loop": [943052836, 40944987],
    "i40_entrance": [943052835, 943052834, 969926798],
    "i40_wb_north_a": [943052837, 49496143],
    "i40_wb_north_b": [49496143],
    "i40_eb_entrance": [24331981],
    "i40_wb_exit": [40944993],
    "harahan_track_south": [464130863, 118648054, 289639152],
    "harahan_track_north": [464130863, 118648054, 289639152],
    "crossing_bluff_path": [167106805],
    "big_river_crossing": [167104443, 167104455],
    "crossing_landing_turn": [167104458],
    "crossing_landing_arm": [167104458],
    "crossing_landing_old_arm": [],
    "crossing_landing_ramp": [167104458],
    "crossing_loop_path": [167106808],
    "frisco_track": [118648046],
    "i55": [49564856, 49564858, 49554831, 49554700, 49554708, 49554701, 167104437, 167104438],
    "mud_island": [1526799514],
}
# Distance from the listed edge to the outside of the structure.
WIDER = {"harahan_track_south": 1.0, "harahan_track_north": 1.0, "frisco_track": 1.7, "i55": 3.05, "mud_island": 0.4, "i40_embankment": 0.0}
# Where other roads, tracks and paths take over: deck, first or last station, what continues there.
ON_THE_GROUND = ("i40_embankment", "crossing_bluff_path", "crossing_loop_path")
JOINS = [
    ("i40_relief_viaduct", 0, "I-40 toward Little Rock, both directions, on the embankment", 6),
    ("i40_main_c", -1, "I-40 toward downtown and Nashville, both directions, at the abutment", 6),
    ("i40_eb_exit_c", -1, "eastbound exit to Riverside Drive south", 1),
    ("i40_eb_front", -1, "eastbound exit to Front Street", 2),
    ("i40_wb_exit", -1, "westbound exit to Riverside Drive south", 1),
    ("i40_entrance", -1, "Riverside Drive, entrances to both directions", 2),
    ("i40_wb_north_b", -1, "entrance to I-40 westbound from the north", 2),
    ("harahan_track_south", 0, "Union Pacific track in Memphis, south track", 1),
    ("harahan_track_north", 0, "Union Pacific track in Memphis, north track", 1),
    ("harahan_track_south", -1, "Union Pacific track in Arkansas, south track", 1),
    ("harahan_track_north", -1, "Union Pacific track in Arkansas, north track", 1),
    ("frisco_track", 0, "BNSF track in Memphis", 1),
    ("frisco_track", -1, "BNSF track in Arkansas", 1),
    ("i55", 0, "I-55 in Memphis, both directions", 4),
    ("i55", -1, "I-55 in Arkansas, both directions", 4),
    ("crossing_bluff_path", 0, "path on the bluff toward the entrance at Virginia Avenue", 0),
    ("crossing_loop_path", -1, "Big River Trail in Arkansas, below Interstate 55", 0),
    ("mud_island", 0, "Mud Island River Park terminal", 0),
    ("mud_island", -1, "Front Street terminal", 0),
]


def kind(name):
    return "rail" if "track" in name else "path" if "crossing" in name else "monorail" if name == "mud_island" else "road"


def build(path):
    k = L.lofts()
    decks = []
    for name, a in k.items():
        poly = L.outline(a.copy(), WIDER.get(name, 0.45 if kind(name) == "road" else 0.3))
        decks.append({
            "name": name,
            "kind": kind(name),
            "on": "fill" if name in ON_THE_GROUND else "structure",
            "polygon": np.round(poly, 2).tolist(),
            "osm": OSM[name],
        })
    joins = []
    for name, i, to, lanes in JOINS:
        a = k[name]
        t = L.directions(a[:, 0])[i] * (1 if i else -1)  # away from the bridge
        r, l = a[i, 1], a[i, 2]
        joins.append({
            "deck": name, "to": to, "lanes": lanes,
            "east": round(a[i, 0, 0], 2), "north": round(-a[i, 0, 2], 2), "up": round(a[i, 0, 1], 2),
            "width": round(float(np.hypot(r[0] - l[0], r[2] - l[2])), 2),
            "heading": round(float(np.degrees(np.arctan2(t[0], -t[2])) % 360), 2),
            "edges": [[round(p[0], 2), round(-p[2], 2), round(p[1], 2)] for p in (r, l)],
        })
    out = {
        "note": "Ground plan of the river bridges and their approaches. Polygons are in metres east and north of the city origin. "
                "Remove from the general road and rail layers only the listed OpenStreetMap ways, and only inside the polygon: other ways inside pass underneath. "
                "On 'fill' the terrain stays and the bridges draw the pavement; on 'structure' the terrain below is untouched. "
                "Joins give the point where other roads take over: up is the road surface or top of rail above gauge zero, heading in degrees clockwise from north leading away from the bridge, "
                "edges the right and left end of the surface (east, north, up) in the travel order of the deck.",
        "decks": decks, "joins": joins,
    }
    Path(path).write_text(json.dumps(out, separators=(",", ":")))
    return out
