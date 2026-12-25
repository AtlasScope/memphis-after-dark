"""What stays in place on the river: bridge piers, channel edges, lanes, moored fleets, buoys and floating docks.

Moored barges and docks were measured in the NAIP aerial photograph of June 2025 (U.S. Department of Agriculture, public
domain). Buoys and lights come from the Inland ENC (U.S. Army Corps of Engineers, public domain).
"""

import json

import numpy as np

from common import GAUGE_ZERO, RAW, to_local

STAGES = (-12, -5, 3, 11, 20, 30, 40, 48)

# Each raft: centre east, north, heading of the barges, how many long, how many side by side, what they are, deck colours.
# Letters: w white, r red, g green, b blue, k grey, o open and empty, c coal, s sand or stone, d bare deck, x crane.
FLEETS = [
    ("Golding Barge Line", -2300, -4393, 93.5, 1, 20, "tank", "wwwrrrrrrwwwrbwrwrrr"),
    ("Golding Barge Line", -2286, -4640, 96, 1, 4, "tank", "wrww"),
    ("Fuller Fleet", -144, 7330, 172, 1, 2, "deck", "ds"),
    ("Fuller Fleet", -98, 7170, 172, 1, 2, "hopper", "kw"),
    ("Fuller Fleet", -56, 7084, 176, 1, 2, "hopper", "ww"),
    ("Fuller Fleet", -28, 7016, 172, 1, 2, "hopper", "kc"),
    ("Fuller Fleet", -4, 6896, 176, 1, 3, "hopper", "wgw"),
    ("Fuller Fleet", 10, 6796, 178, 1, 2, "hopper", "rw"),
    ("Fuller Fleet", 2, 6640, 178, 2, 3, "hopper", "cccccc"),
    ("Fuller Fleet", 24, 6486, 3, 2, 1, "hopper", "kw"),
    ("Fuller Fleet", 66, 6210, 2, 1, 3, "hopper", "rgw"),
    ("Fuller Fleet", 62, 6080, 5, 2, 1, "hopper", "go"),
    ("Fuller Fleet", 24, 5700, 12, 1, 2, "deck", "xd"),
    ("Fuller Fleet", 2, 5606, 14, 1, 3, "deck", "dds"),
    ("Wepfer Marine", -7585, -6865, 30, 1, 2, "hopper", "rw"),
    ("Wepfer Marine", -7390, -6935, 118, 1, 2, "deck", "kd"),
    ("Memphis Marine", -7935, -7078, 58, 1, 1, "hopper", "w"),
    ("Memphis Marine", -7850, -7088, 38, 1, 4, "hopper", "wwgw"),
    ("Memphis Marine", -7752, -7152, 38, 1, 7, "hopper", "wwwwwww"),
    ("Memphis Marine", -7618, -7228, 34, 1, 5, "hopper", "wwgww"),
    ("Memphis Marine", -8060, -6590, 176, 1, 4, "hopper", "wwrw"),
    ("Memphis Marine", -8130, -6580, 150, 1, 1, "hopper", "w"),
    ("Memphis Marine", -8210, -6560, 172, 1, 3, "hopper", "wrw"),
    ("Memphis Marine", -7915, -6600, 200, 1, 2, "hopper", "ww"),
    ("Memphis Marine", -7845, -6625, 165, 1, 2, "hopper", "ow"),
]

# Floating docks and boats that lie at them: model, east, north, heading, scale.
DOCKS = [
    ("cover_mud", 316, 733, 17, 1.0),
    ("cover_mud", 359, 704, 15, 1.0),
    ("cover_harbor", 755, 1703, 128, 1.0),
    ("cover_harbor", 732, 1660, 128, 1.0),
    ("fingers", 318, 640, 17, 1.0),
    ("landing", 289, -14, 8, 1.0),
    ("supply", -1505, -2290, 40, 1.0),
]

# The excursion boats at the cobblestones when they are not out: name, east, north, heading.
# The names are those of the Memphis Riverboats fleet; which berth each one uses is reconstructed from the photograph.
BERTHS = [("Island Queen", 281, 27, 275), ("Memphis Queen III", 278, -12, 278), ("Belle of Memphis", 292, 10, 278)]


# Masonry piers of the three old bridges: east, north, length, width at the water. All stand along the current.
MASONRY = [
    (-1209.8, -1988.3, 22.5, 7.0), (-1383.9, -1821.8, 22.5, 7.0), (-1520.7, -1691.0, 22.5, 7.0), (-1653.8, -1563.7, 19.3, 5.0),
    (-1252.0, -2032.3, 18.0, 6.0), (-1426.1, -1865.8, 19.6, 6.8), (-1562.9, -1735.0, 19.2, 6.0), (-1699.7, -1604.2, 16.8, 4.4),
    (-1294.1, -2076.4, 27.2, 6.4), (-1468.2, -1909.9, 27.2, 6.4), (-1605.0, -1779.1, 27.2, 6.4), (-1741.8, -1648.3, 26.8, 6.0),
    (-1837.3, -1557.0, 26.6, 5.9), (-1933.2, -1465.3, 26.0, 5.6), (-2028.6, -1374.1, 26.0, 5.6),
]
ALONG = (0.6911, 0.7228)
# Round columns of the M bridge: east, north, radius.
COLUMNS = [(-426.1, 883.7, 2.65), (-426.1, 912.0, 2.65), (-151.8, 883.7, 3.05), (-151.8, 912.0, 3.05), (122.5, 883.7, 2.75), (122.5, 912.0, 2.75)]


def piers():
    """Bridge piers in the river as circles (east, north, radius), three to each long masonry pier."""
    out = [(e, n, r + 1.5) for e, n, r in COLUMNS]
    for e, n, length, width in MASONRY:
        out += [(e + ALONG[0] * k * (length - width) / 2, n + ALONG[1] * k * (length - width) / 2, width / 2) for k in (-1, 0, 1)]
    return [tuple(round(float(v), 1) for v in p) for p in out]


def layer(name):
    return json.load(open(RAW / "river" / f"{name}.geojson"))["features"]


def room(line):
    """For every hundred metres of river and some stages, how far a tow may swing to either side before the water is under three metres deep."""
    import rasterio

    bed = rasterio.open(RAW / "river" / "bed.tif")
    offs = np.arange(-900, 901, 20.0)
    grid = np.array([line.at(line.s, d) for d in offs])  # offset, (e, n), station
    points = np.stack([grid[:, 0].ravel(), grid[:, 1].ravel()], axis=1)
    level = np.array([v[0] for v in bed.sample(points)], dtype=float).reshape(len(offs), -1)
    if np.nanmedian(level[np.isfinite(level) & (level > -1000)]) > 30:
        level = level - GAUGE_ZERO
    level[~np.isfinite(level) | (level < -200)] = 99
    left, right = [], []
    for stage in STAGES:
        deep = level < stage * 0.3048 - 3.0
        lo, hi = [], []
        for k in range(level.shape[1]):
            good = np.flatnonzero(deep[:, k])
            if not len(good):
                lo.append(-60), hi.append(60)
                continue
            # The stretch of deep water that holds the charted line, or the nearest one.
            start = good[np.argmin(np.abs(offs[good]))]
            a = b = start
            while a > 0 and deep[a - 1, k]:
                a -= 1
            while b < len(offs) - 1 and deep[b + 1, k]:
                b += 1
            lo.append(int(offs[a])), hi.append(int(offs[b]))
        left.append(lo), right.append(hi)
    return {"stages": list(STAGES), "left": left, "right": right}


def lanes(line):
    """Where tows run by direction and water level, as metres toward Tennessee from the centreline, and their speed."""
    out = []
    for feature in layer("tow_lanes"):
        p = feature["properties"]
        lon, lat = np.array(feature["geometry"]["coordinates"]).T
        e, n = to_local(lon, lat)
        s, d = line.to(e, n)
        order = np.argsort(s)
        speed = np.array(p["speed_over_ground_ms"], dtype=float)
        known = np.flatnonzero(np.isfinite(speed))  # a few stretches have no passages in the statistics
        speed = np.interp(np.linspace(0, len(speed) - 1, len(s)), known, speed[known])
        grid = line.s[::5]
        out.append({"water": p["water"], "way": 1 if p["direction"].startswith("up") else -1, "off": np.interp(grid, s[order], d[order]).round().astype(int).tolist(), "speed": (np.interp(grid, s[order], speed[order]) * 100).round().astype(int).tolist()})
    return out


def buoys():
    out = []
    for feature in layer("aids_to_navigation"):
        p = feature["properties"]
        e, n = to_local(*feature["geometry"]["coordinates"][:2])
        if not (-12500 < e < 5000 and -12000 < n < 11000):
            continue
        if p["kind"] == "buoy":
            out.append([round(float(e)), round(float(n)), "r" if p.get("colour") == "red" else "g"])
    return out


def shore_lights():
    out = []
    for feature in layer("aids_to_navigation"):
        p = feature["properties"]
        if p["kind"] != "light":
            continue
        e, n = to_local(*feature["geometry"]["coordinates"][:2])
        if -12500 < e < 5000 and -12000 < n < 11000:
            colour = str(p.get("colour") or "White").lower()[0]
            out.append([round(float(e)), round(float(n)), colour, p.get("name") or "", p.get("period_s") or p.get("period") or 4])
    return out


def places(line):
    """Everything in the index that does not depend on the day."""
    def gate(e, n):
        s, d = line.to(e, n)
        return float(s[0]), float(d[0])

    west, east = gate(-289, 897), gate(-15, 897)
    first, second, third = gate(-1338, -1950), gate(-1493, -1801), gate(-1628, -1672)
    return {
        "line": np.c_[line.e, line.n].round().astype(int).ravel().tolist(),
        "gates": {"m": round((west[0] + east[0]) / 2), "south": round(first[0])},
        "spans": {"m": [round(west[1]), round(east[1])], "south": [round(first[1]), round(second[1]), round(third[1])]},
        "piers": [list(p) for p in piers()],
        "room": room(line),
        "lanes": lanes(line),
        "fleets": [list(f) for f in FLEETS],
        "docks": [list(d) for d in DOCKS],
        "berths": [list(b) for b in BERTHS],
        "buoys": buoys(),
        "lights": shore_lights(),
    }
