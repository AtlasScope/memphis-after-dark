"""Lamps of the Colossus sites: where they hang, what they give, and the list for the light maps of the city.

Measured: the lamps seen lit in two company photographs of 2026 (positions good to 1 to 4 m). By rule: twin-headed poles
along the fences and in the parking lots, light towers in the turbine yards. Assumed here: a dozen portable towers where
crews were at work in autumn 2026, and lamps over doors and docks. What each kind gives is typical for such fittings.
"""
import json

import numpy as np

from . import plan
from .heights import ground_at
from common import RAW

# lumens of the whole fitting; candela at its strongest, for the glare; size of the bright part in metres
KINDS = {
    "pole_twin": dict(height=9.4, kelvin=4000, lumens=44000, candela=13000, size=0.26, down=1.0, cone=0.02, spill=0.02),
    "wallpack": dict(height=6.0, kelvin=4000, lumens=8000, candela=2600, size=0.2, down=0.7, cone=0.0, spill=0.02),
    "door": dict(height=3.4, kelvin=4000, lumens=2000, candela=600, size=0.13, down=0.7, cone=0.0, spill=0.02),
    "floodlight_tower": dict(height=8.8, kelvin=5000, lumens=200000, candela=90000, size=0.5, down=0.45, cone=0.25, spill=0.05),
    "walkway": dict(height=1.4, kelvin=3000, lumens=3000, candela=300, size=0.12, down=0.0, cone=-2, spill=1.0),
    "small_white": dict(height=4.0, kelvin=5000, lumens=1500, candela=230, size=0.12, down=0.0, cone=-2, spill=1.0),
    "led_strip_green": dict(height=2.1, kelvin=0, lumens=2000, candela=160, size=0.3, down=0.0, cone=-2, spill=1.0, srgb=(70, 255, 150)),
}

# Portable light towers where people were seen at work in the images of autumn 2026: (site, phase, east, north, heading).
# The first is in the photograph of the shift change, the others are placed near its like.
TOWERS = [
    ("two", "c2_works", 2046.5, -16184.2, 0), ("two", "c2_works", 2046, -16222, 60), ("two", "c2_works", 2052, -16452, 80), ("two", "c2_works", 1932, -16508, 0), ("two", "c2_works", 1716, -16205, 270),
    ("two", "c2_works", 2180, -16648, 200), ("south", "spam_works", 1690, -17104, 60), ("south", "spam_works", 1838, -17094, 0), ("south", "gr_works", 1372, -18086, 0), ("south", "gr_works", 1510, -18270, 250),
    ("south", "gr_works", 1370, -17914, 180), ("south", "spam_works", 2668, -17322, 230),
]


def tower_heading(e, n):
    """Light towers of the plant face the middle of their yard."""
    c = np.array([1905.0, -18150.0]) - np.array([e, n])
    return float(np.degrees(np.arctan2(c[0], c[1])))


def headings(poles):
    """Twin arms follow the row of posts they stand in, floodlights face their yard."""
    twin = np.array([p[:2] for p in poles if p[2] == "pole_twin"], float)
    turns = iter(np.degrees(np.arctan2(np.gradient(twin[:, 0]), np.gradient(twin[:, 1]))) if len(twin) else ())
    return [float(next(turns)) if p[2] == "pole_twin" else tower_heading(*p[:2]) for p in poles]


def rows(walls=()):
    """Every lamp as (site, phase, kind, east, height above the ground, north, scene height, heading, basis)."""
    night = plan.sites()["night_lighting"]
    out = []
    foot = lambda e, n: float(plan.y(ground_at(e, n)))
    for site, key, phase in (("one", "colossus1", "always"), ("two", "colossus2", "c2_works"), ("south", "power_plant", "pp_temp")):
        for (e, n, kind), turn in zip(night["poles"][key], headings(night["poles"][key])):
            h = KINDS[kind]["height"]
            out.append((site, plan.plant_part(e, n) if key == "power_plant" else phase, kind, e, h, n, foot(e, n) + h, turn, "by rule"))
    for site, key in (("one", "colossus1"), ("two", "colossus2")):
        for e, n, z, kind, what in night["observed_lamps"][key]:
            phase = ("c1_works" if kind == "led_strip_green" else "c1_towers" if "tower" in what else "c1_bus_south_east" if "red bus" in what else "c1_turbines_south" if "turbine" in what else "always") if site == "one" else ("c2_cool_ne" if kind == "walkway" else "c2_cool_small")
            y = plan.y(z)
            out.append((site, phase, kind, e, y - foot(e, n), n, y, 90.0 if site == "one" else 270.0, "measured"))
    for site, phase, e, n, turn in TOWERS:
        h = KINDS["floodlight_tower"]["height"]
        out.append((site, phase, "floodlight_tower", e, h, n, foot(e, n) + h, turn, "assumed"))
    for site, phase, e, n, y, turn in walls:
        h = y - foot(e, n)
        out.append((site, phase, "door" if h < 4.6 else "wallpack", e, h, n, y, turn, "assumed"))
    return out


def rgb(kind):
    """Linear colour of a lamp with a luminance of one: black body, or the given sRGB."""
    k = KINDS[kind]
    if "srgb" in k:
        c = (np.array(k["srgb"]) / 255.0) ** 2.2
    else:
        # Fit of the black-body locus in linear Rec. 709 between 2500 and 7000 K
        t = k["kelvin"] / 1000
        c = np.array([1.0, np.interp(t, [2.5, 3, 4, 5, 6.5], [0.42, 0.51, 0.68, 0.82, 0.98]), np.interp(t, [2.5, 3, 4, 5, 6.5], [0.10, 0.18, 0.41, 0.66, 1.05])])
    return (c / (c @ np.array([0.2126, 0.7152, 0.0722]))).round(3).tolist()


def published(origins, walls=()):
    names = list(KINDS)
    lamps = rows(walls)
    return {
        "kinds": [{"name": n, "color": rgb(n)} | {k: KINDS[n][k] for k in ("candela", "size", "down", "cone", "spill")} for n in names],
        "rows": [[site, phase, names.index(kind), round((e - origins[site][0]) * 20), round(y * 100), round((n - origins[site][1]) * 20), round(turn)] for site, phase, kind, e, _, n, y, turn, _ in lamps],
    }


def write(walls=()):
    """MAD_RAW/colossus/lamps.json, from which listed() in pipeline/lights.py paints the pools of light on the ground: heights
    above the ground, light of the whole fitting."""
    path = RAW / "colossus" / "lamps.json"
    out = [{"e": round(float(e), 1), "n": round(float(n), 1), "height": round(float(h), 1), "kind": kind, "kelvin": KINDS[kind]["kelvin"], "lumens": KINDS[kind]["lumens"], "heading": round(float(turn)), "basis": basis} for _, _, kind, e, h, n, _, turn, basis in rows(walls)]
    path.write_text(json.dumps(out, indent=0))
    print(path, len(out), "lamps")
