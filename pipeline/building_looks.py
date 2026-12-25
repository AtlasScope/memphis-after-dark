"""Decides what a building is, how old it is and what it is made of.

Known facts come first (research notes on single buildings, map tags, the National Register, occupancy records).
Where nothing is known the choice follows use, size, age and district, from palettes sampled from photographs of
Memphis. Neighbours built together share a taste: choices are drawn from slowly varying noise, not one by one.
"""
import json
import re

import duckdb
import numpy as np
import shapely

from building_notes import first_year  # noqa: F401  (used by buildings.py)
from common import LOCAL_CRS, RAW, linear_to_srgb, srgb_to_linear

# Kinds of building. The order is shared with src/workers/buildings.looks.ts.
KINDS = """cottage shotgun bungalow foursquare tudor ranch suburb harbor trailer shed loft mainstreet office_early
office_mid office_glass parking hospital garden_flats new_flats church bigbox strip tiltup metalshed factory school
civic tank canopy hotel tower_flats villa""".split()
K = {k: i for i, k in enumerate(KINDS)}
HOUSES = {K[k] for k in "cottage shotgun bungalow foursquare tudor ranch suburb harbor trailer villa".split()}
USE = dict(house=0, office=1, retail=2, warehouse=3, civic=4, hotel=5, hospital=6, church=7, flats=8, garage=9, school=10, vacant=11)
WALL = dict(brick=0, painted=1, siding=2, stucco=3, stone=4, precast=5, tiltup=6, metal=7, glass=8, block=9, terracotta=10, panel=11, boards=12, rubble=13)
ROOF = dict(shingle=0, membrane=1, gravel=2, seam=3, corrugated=4, tile=5, deck=6)



def surface(c):
    """
    The colour of a material from its colour in a sunlit photograph (sRGB). A photograph has more contrast and more colour
    than the wall it shows, and the scene is graded like a photograph once more: without this step brick turns orange.
    """
    lin = srgb_to_linear(np.array(c, np.float32) / 255)
    grey = float(lin @ np.array([0.2126, 0.7152, 0.0722], np.float32))
    t = np.clip((grey - 0.1) / 0.4, 0, 1)
    keep = 0.5 + 0.42 * t * t * (3 - 2 * t)
    return tuple(int(v) for v in np.round(linear_to_srgb(np.clip(0.97 * grey + keep * (lin - grey), 0.004, 0.78)) * 255))


def brick(c):
    """The same for fired clay, which is never redder than this however a photograph shows it."""
    lin = srgb_to_linear(np.array(surface(c), np.float32) / 255)
    grey = float(lin @ np.array([0.2126, 0.7152, 0.0722], np.float32))
    k = min(1.0, max((2.1 * grey - grey) / max(lin[0] - grey - 2.1 * (lin[1] - grey), 1e-6), 0.0)) if lin[0] > 2.1 * lin[1] else 1.0
    return clay(tuple(int(v) for v in np.round(linear_to_srgb(grey + k * (lin - grey)) * 255)))


def clay(c):
    """Less colour alone turns red brown into pink: takes out a little blue as well."""
    lin = srgb_to_linear(np.array(c, np.float32) / 255) * np.array([1.0, 0.985, 0.88], np.float32)
    return tuple(int(v) for v in np.round(linear_to_srgb(lin) * 255))


# Sampled from sunlit photographs, sRGB as seen there. Everything goes through surface() once, below the lists.
BRICK_OLD = [(145, 91, 81), (142, 92, 80), (133, 84, 72), (150, 98, 82), (118, 82, 74), (128, 86, 72), (156, 106, 88), (122, 92, 76), (138, 98, 86), (110, 78, 70)]
BRICK_BUFF = [(192, 170, 138), (198, 180, 148), (184, 158, 130), (176, 150, 122), (204, 186, 156)]
BRICK_MID = [(152, 104, 90), (146, 100, 86), (160, 116, 100), (136, 96, 84), (166, 122, 106), (140, 108, 94), (172, 134, 114), (128, 92, 82)]
BRICK_RANCH = [(148, 98, 84), (158, 110, 94), (134, 92, 80), (166, 124, 106), (176, 142, 120), (142, 106, 92), (124, 88, 78), (184, 160, 138), (152, 118, 104), (170, 112, 94)]
BRICK_NEW = [(156, 116, 100), (142, 106, 92), (168, 132, 114), (130, 98, 86), (178, 150, 130), (150, 122, 108), (162, 108, 92), (188, 166, 146), (120, 92, 82)]
PAINTED = [(222, 217, 206), (208, 203, 192), (190, 188, 180), (228, 224, 216), (200, 192, 172), (152, 158, 156), (112, 112, 110), (186, 172, 148), (206, 200, 190), (134, 146, 148)]
SIDING = [(226, 224, 216), (214, 210, 198), (220, 212, 190), (198, 204, 200), (184, 194, 196), (208, 198, 172), (196, 186, 164), (170, 182, 172), (216, 206, 196), (156, 166, 170), (190, 178, 158), (230, 228, 222)]
SIDING_OLD = [(222, 218, 206), (206, 200, 184), (214, 204, 176), (186, 196, 192), (196, 188, 170), (178, 188, 178), (210, 196, 180), (164, 172, 170), (226, 222, 212), (188, 172, 146), (150, 140, 124)]
HARBOR = [(236, 233, 224), (228, 224, 214), (232, 228, 220), (224, 214, 186), (206, 216, 214), (190, 204, 208), (230, 226, 214), (214, 200, 168), (200, 208, 188), (226, 206, 190), (236, 232, 222), (166, 184, 194), (208, 178, 156), (234, 230, 222)]
STUCCO = [(214, 204, 184), (204, 194, 174), (222, 214, 200), (194, 182, 160), (208, 190, 166), (186, 178, 164), (226, 220, 208), (176, 160, 138)]
STONE = [(202, 198, 186), (194, 190, 178), (212, 206, 192), (184, 178, 164), (206, 200, 184)]
TERRACOTTA = [(224, 217, 200), (216, 206, 184), (230, 225, 212), (206, 196, 172), (212, 200, 176)]
PRECAST = [(198, 192, 180), (188, 180, 166), (206, 200, 190), (178, 170, 156), (212, 204, 190), (192, 178, 160)]
TILTUP = [(208, 206, 198), (198, 196, 188), (218, 214, 204), (186, 184, 176), (204, 196, 180), (176, 178, 178), (222, 220, 214)]
METAL = [(196, 196, 190), (182, 186, 186), (206, 200, 184), (170, 176, 178), (190, 180, 162), (212, 210, 204), (160, 168, 164), (142, 152, 160), (178, 162, 138)]
BLOCK = [(196, 190, 178), (206, 202, 192), (180, 174, 162), (190, 180, 160), (214, 208, 196), (168, 164, 156)]
PANEL = [(206, 200, 188), (150, 152, 150), (112, 114, 116), (178, 160, 136), (196, 186, 168), (92, 96, 100), (158, 128, 104), (216, 212, 204), (138, 150, 154)]
TRIM_LIGHT = [(230, 227, 218), (222, 217, 204), (236, 233, 226), (212, 206, 192)]
TRIM_STONE = [(206, 200, 184), (196, 188, 170), (214, 207, 190), (186, 178, 162)]
TRIM_OLD = [(172, 156, 136), (156, 138, 122), (184, 170, 150), (146, 116, 102), (196, 186, 168)]
DOORS = [(48, 34, 28), (92, 36, 32), (34, 48, 44), (32, 40, 58), (28, 28, 30), (110, 84, 58), (70, 24, 26), (52, 66, 74), (138, 118, 90)]
AWNING = [(30, 32, 34), (38, 58, 48), (96, 34, 34), (34, 44, 66), (150, 140, 122), (58, 56, 54), (120, 92, 60)]
UPTOWN = [(214, 190, 128), (168, 98, 80), (126, 150, 152), (150, 166, 142), (100, 118, 140), (226, 214, 190), (198, 170, 150), (170, 162, 182), (232, 228, 218), (138, 150, 116), (188, 204, 212), (200, 142, 110)]
BLUFFS = [(232, 224, 200), (222, 204, 160), (234, 230, 222), (214, 200, 178), (206, 184, 158), (226, 216, 196), (196, 186, 170)]
HALF_TIMBER = [(72, 54, 42), (222, 214, 196), (92, 72, 56), (206, 196, 176)]
EARTH_TRIM = [(120, 104, 88), (84, 76, 70), (176, 164, 146)]
TRAILER = [(214, 210, 200), (196, 190, 176), (180, 188, 190), (206, 198, 178)]
TANK = [(222, 222, 216), (206, 206, 200), (194, 198, 198), (212, 206, 190)]
GLASS = [(96, 122, 140), (74, 92, 106), (112, 104, 88), (84, 104, 104), (120, 136, 146)]
CHURCH_DOORS = [(120, 34, 30), (74, 46, 32), (232, 228, 218), (40, 34, 30)]
STORE_SIGNS = [(170, 38, 34), (30, 70, 130), (40, 92, 62), (196, 120, 34), (60, 62, 64), (110, 40, 44)]
SHOP_SIGNS = [(126, 40, 38), (38, 66, 108), (44, 84, 62), (178, 108, 40), (62, 62, 62), (92, 74, 56)]
DOCK_DOORS = [(46, 74, 112), (120, 44, 40), (70, 92, 84), (92, 94, 96), (52, 84, 120), (150, 112, 60)]
SHED_DOORS = [(62, 78, 94), (112, 52, 44), (76, 88, 80), (120, 116, 106)]
for _v in list(globals().values()):
    if isinstance(_v, list) and _v and isinstance(_v[0], tuple) and len(_v[0]) == 3:
        _v[:] = [surface(c) for c in _v]
for _v in (BRICK_OLD, BRICK_MID, BRICK_RANCH, BRICK_NEW):
    _v[:] = [clay(c) for c in _v]

# Years in which most of a district was built, from its nomination (what is quoted when nothing better is known).
PERIOD = {
    "Cotton Row": (1870, 1930), "South Main Street": (1905, 1930), "Beale Street": (1885, 1928), "Gayoso--Peabody": (1890, 1930), "Court Square": (1885, 1930),
    "Madison-Monroe": (1895, 1930), "Pinch-North Main": (1880, 1930), "South Bluffs Warehouse": (1890, 1948), "Southern Railway Industrial": (1905, 1945),
    "Victorian Village": (1846, 1890), "Adams Avenue": (1850, 1925), "Greenlaw Addition": (1870, 1925), "Annesdale Park": (1903, 1925), "Annesdale-Snowden": (1906, 1932),
    "Central Gardens": (1900, 1932), "Stonewall Place": (1908, 1930), "Speedway Terrace": (1907, 1932), "Galloway--Speedway": (1908, 1940), "Evergreen": (1905, 1942),
    "Vollintine Evergreen": (1922, 1950), "Vollintine Hills": (1945, 1952), "Cooper--Young": (1905, 1940), "Idlewild": (1905, 1935), "Glenview": (1908, 1948),
    "Hein Park": (1923, 1950), "Overton Parkway": (1905, 1940), "Strathmore Place": (1910, 1935), "Green Meadows": (1928, 1950), "Shadowlawn": (1924, 1945),
    "High Point Terrace": (1926, 1955), "Normal Station": (1912, 1955), "East Buntyn": (1915, 1950), "Goodwyn Street": (1920, 1950), "Audubon Park": (1938, 1960),
    "Third Additon to Jackson Terrace": (1939, 1955), "South Parkway-Heiskell Farm": (1910, 1945), "Lauderdale Courts": (1938, 1938), "LeMoyne Gardens": (1941, 1942),
    "Picardy Place": (1926, 1940), "Southwestern at Memphis": (1925, 1960), "Graceland": (1939, 1977),
}
DOWNTOWN = shapely.Polygon([(-330, -1790), (330, -1790), (330, -1560), (760, -1560), (860, -600), (1160, -420), (1330, 420), (1160, 700), (1120, 1450), (860, 1450), (860, 760), (560, 640), (380, 120), (120, -520), (-260, -1050)])
HARBOR_TOWN = shapely.Polygon([(150, 1330), (720, 1330), (1010, 2560), (1000, 3400), (560, 3650), (200, 3650), (240, 2500)])
MEDICAL = shapely.Polygon([(1850, -1000), (3650, -1000), (3650, 220), (1850, 220)])


class Noise:
    """Smooth value noise with an even spread between 0 and 1."""

    def __init__(self, seed, scale):
        r = np.random.default_rng(seed)
        self.g, self.s = r.random((256, 256)), scale

    def at(self, e, n):
        x, y = np.asarray(e) / self.s, np.asarray(n) / self.s
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        f, g = x - i, y - j
        f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g)
        v = lambda a, b: self.g[(j + b) & 255, (i + a) & 255]
        return (v(0, 0) * (1 - f) + v(1, 0) * f) * (1 - g) + (v(0, 1) * (1 - f) + v(1, 1) * f) * g


def ranks(x):
    """Spreads values evenly between 0 and 1 by their order."""
    o = np.argsort(np.argsort(x))
    return (o + 0.5) / len(x)


DECADES = [("pre-1940", 1905, 1940), ("1940s", 1940, 1950), ("1950s", 1950, 1960), ("1960s", 1960, 1970), ("1970s", 1970, 1980), ("1980s", 1980, 1990), ("1990s", 1990, 2000), ("2000s", 2000, 2010), ("2010s", 2010, 2020), ("2020+", 2020, 2025)]


def years(tab, geo, cen, area):
    """A year for every building and how it is known: 0 guess from the block group, 1 district period, 2 record."""
    n = len(geo)
    c = duckdb.connect()
    cols = ", ".join(f'"{d[0]}"' for d in DECADES)
    hist = {r[0]: np.array(r[1:], float) for r in c.sql(f"select bg, {cols} from '{RAW}/census/year_built_by_blockgroup.parquet'").fetchall()}
    q = ranks(Noise(11, 190).at(cen[:, 0], cen[:, 1]) + 0.35 * Noise(12, 60).at(cen[:, 0], cen[:, 1]) + 0.12 * np.random.default_rng(5).random(n))
    y, how = np.full(n, 1965.0), np.zeros(n, int)
    # Within a block group small plain houses are the older ones and large ones the newer: mix size into the order.
    groups = {}
    for i, g in enumerate(tab["acs_bg"]):
        groups.setdefault(g, []).append(i)
    for g, rows in groups.items():
        rows = np.array(rows)
        h = hist.get(g)
        if h is None or h.sum() == 0:
            med = np.array([tab["nsi_bg_med_year"][i] or 1965 for i in rows], float)
            y[rows] = med + 18 * (q[rows] - 0.5)
            continue
        p = np.cumsum(h) / h.sum()
        # Lots grow with time in this city, so the order inside the group leans on the size of the house.
        size = ranks(area[rows]) if len(rows) > 5 else np.full(len(rows), 0.5)
        o = ranks(q[rows] + 0.45 * size) if len(rows) > 1 else q[rows]
        k = np.searchsorted(p, np.clip(o, 0, 0.99999))
        lo = np.where(k > 0, p[k - 1], 0)
        f = (o - lo) / np.maximum(p[k] - lo, 1e-6)
        a = np.array([DECADES[j][1] for j in k], float)
        b = np.array([DECADES[j][2] for j in k], float)
        y[rows] = a + f * (b - a)
    return y, how


def districts():
    """National Register areas and points: [(polygon or point, name, kind)]."""
    import pyproj

    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    out = []
    for f in json.loads((RAW / "structures/nrhp.geojson").read_text())["features"]:
        g = shapely.from_geojson(json.dumps(f["geometry"]))
        g = shapely.transform(g, lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1))
        out.append((g, nice(f["properties"]["RESNAME"]), f["properties"]["ResType"], str(f["properties"].get("CertDate") or "")[:4]))
    return out


def nice(name):
    """'McFadden, John H., House' to 'John H. McFadden House', without the paperwork."""
    name = re.sub(r"\s*\((Boundary|Additional).*?\)", "", name).replace("--", "-").strip()
    m = re.match(r"^([^,]+), ([^,]+), (House|Home Place|Building|House and .*)$", name)
    if m:
        name = f"{m[2]} {m[1]} {m[3]}"
    return name.replace("Additon", "Addition")


def period_of(name):
    best = None
    for k, v in PERIOD.items():
        if name.startswith(k.replace("--", "-").replace("Additon", "Addition")) and (best is None or len(k) > best[0]):
            best = (len(k), v)
    return best[1] if best else None


def pick(options, h):
    return options[int(h * 0.99999 * len(options))]


def lum(c):
    l = srgb_to_linear(np.array(c, np.float32) / 255)
    return float(l @ np.array([0.2126, 0.7152, 0.0722], np.float32))


def is_shop(tags):
    return bool(tags.get("shop") or tags.get("amenity") in ("restaurant", "cafe", "bar", "pub", "fast_food", "bank", "pharmacy", "nightclub", "ice_cream", "cinema", "theatre", "fuel"))


def steep(f):
    """A roof steeper than sheet metal halls have: rafters and shingles."""
    if f["path"] == "blocks":
        b = max(f["blocks"], key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
        return b[4] < 6 and b[7] > 0.36
    p = max(f["parts"], key=lambda q: q["area"], default=None)
    return p is not None and np.hypot(p["b"], p["c"]) > 0.36


def classify(rec, tags, f, area, h, year, e, n, old_town, width):
    """
    What the building is, from the strongest evidence down. h is the height of the main walls above the entrance,
    width the length of its street front. Returns (kind, use).
    """
    cls, sub, occ = rec["class"] or "", rec["subtype"] or "", rec["nsi_occ"] or ""
    b = tags.get("building", "").split(";")[0]
    am = tags.get("amenity", "")
    level = f["path"] == "parts" and all(abs(p["b"]) + abs(p["c"]) < 0.05 for p in f["parts"])
    if f["path"] == "tank":
        return "tank", "warehouse"
    if f.get("canopy") or b == "roof" or cls in ("roof", "carport"):
        return "canopy", "retail"
    if cls in ("shed", "garage", "garages", "hut", "guardhouse") or (area < 52 and not tags.get("name")):
        return "shed", "garage"
    if cls in ("parking",) or b == "parking" or am == "parking" or occ == "COM10" and area > 900:
        return "parking", "garage"
    if cls in ("church", "chapel", "cathedral") or sub == "religious" or am == "place_of_worship" or tags.get("religion"):
        return "church", "church"
    # The occupancy records also give this use to the houses, offices and halls that belong to a congregation.
    if occ == "REL1" and area > 220 and not f["home"] and not is_shop(tags) and not (tags.get("name") or rec["name"]) and not (level and h > 8.5):
        return "church", "church"
    if cls in ("school", "kindergarten") or occ == "EDU1" and area > 700 or am == "school":
        return "school", "school"
    if cls in ("university", "college") or b in ("university", "college") or sub == "education" or am in ("university", "college"):
        return ("school" if h < 16 else "office_mid"), "school"
    if cls == "hospital" or sub == "medical" or occ == "COM6" and area > 900 or am in ("hospital", "clinic") and area > 700:
        return "hospital", "hospital"
    if cls in ("static_caravan", "trailer") or occ == "RES2" and width < 7 and area < 190:
        return "trailer", "house"
    if cls == "hotel" or tags.get("tourism") in ("hotel", "motel") or occ == "RES4" and (area > 350 or h > 7):
        return ("office_early" if year < 1945 and h > 14 else "loft" if year < 1945 else "hotel"), "hotel"
    flats = cls in ("apartments", "dormitory", "terrace") or occ[:4] in ("RES3", "RES5", "RES6") and occ not in ("RES3A",) or b in ("apartments", "dormitory", "terrace")
    if flats:
        if h > 21:
            return ("office_early" if year < 1945 else "tower_flats" if year < 1992 else "new_flats"), "flats"
        if old_town and level and h > 6 and year < 1950:
            return "loft", "flats"
        if year >= 1999 and (h > 8.5 or area > 900) or old_town and year >= 1985:
            return "new_flats", "flats"
        if area < 260 and h < 6.5 and occ in ("RES3B", "RES3C", "") and not level:
            return "ranch" if year > 1955 else "bungalow", "flats"
        return "garden_flats", "flats"
    if f["home"] and not tags.get("shop") and not is_shop(tags):
        if not (level and area > 240 and old_town):
            return house(area, h, year, e, n, width, f, occ), "house"
    ind = occ[:3] == "IND" or occ in ("COM2", "COM8") and area > 1800 or cls in ("industrial", "warehouse", "hangar", "manufacture", "factory") or sub in ("industrial", "agricultural")
    if ind or area > 5200 and h < 17 and not sub and not is_shop(tags):
        if old_town and level and h > 7:
            return "loft", "warehouse"
        if year < 1953 and area > 500 and occ != "IND6":
            return "factory", "warehouse"
        if not level or cls == "hangar" or area < 1500:
            return "metalshed", "warehouse"
        return "tiltup", "warehouse"
    if old_town and h < 26 and (year < 1948 or width < 14):
        # The narrow brick fronts of Main, Beale and Front Street, and the deeper lofts behind and beside them.
        if width > 17 and h > 9.5:
            return "loft", "retail" if is_shop(tags) else "office" if occ in ("COM4", "COM5") else "flats"
        return "mainstreet", "retail"
    if occ[:3] == "GOV" or sub == "civic" and cls not in ("shelter",) or am in ("courthouse", "townhall", "library", "police", "fire_station", "post_office"):
        return ("civic" if h > 7 or area > 1500 else "strip"), "civic"
    if cls == "supermarket" or (is_shop(tags) or cls in ("retail", "commercial") or occ in ("COM1", "COM3", "COM8", "COM9")) and area > 2300 and h < 15:
        return "bigbox", "retail"
    office = occ in ("COM4", "COM5", "COM7") or cls == "office" or tags.get("office") or (sub == "commercial" and h > 13)
    if office and (h > 8.5 or area > 1500):
        if year < 1946 and h > 9:
            return "office_early", "office"
        return ("office_glass" if year > 1974 and (h > 14 or area > 2500) and rec["id"][-1] in "0123456789a" else "office_mid"), "office"
    if h > 17:
        return ("office_early" if year < 1946 else "office_mid" if year < 1976 else "office_glass"), "office"
    if old_town and h > 5.5:
        return "mainstreet", "retail"
    if not level and area < 700 and occ in ("", "RES1-1SNB", "RES1-1SWB", "RES1-2SNB", "RES1-2SWB"):
        return house(area, h, year, e, n, width, f, occ), "house"
    if area > 2600:
        return "bigbox" if h < 14 else "office_mid", "retail" if h < 14 else "office"
    if not level and area > 400 and not steep(f):
        return "metalshed", "warehouse"
    if h > 8.5:
        return ("factory", "warehouse") if year < 1950 else ("office_mid", "office")
    return "strip", "office" if office else "retail"


# Styles in the National Register nominations, and which of the types here they are.
STYLES = {
    "Craftsman bungalow": "bungalow", "Airplane bungalow": "bungalow", "Foursquare": "foursquare", "Tudor": "tudor", "Ranch": "ranch", "Contemporary": "ranch",
    "Shotgun": "shotgun", "Minimal Traditional": "cottage", "Spanish": "cottage", "Queen Anne": "cottage", "Colonial Revival": "cottage", "French": "cottage",
    "Classical Revival": "villa", "Italianate": "villa", "Prairie": "villa", "Gothic Revival": "villa",
}  # fmt: skip


def styled(style, h, area):
    """The type of a house whose style is on record, or None."""
    k = STYLES.get(style)
    if k == "cottage" and style != "Minimal Traditional" and h > 4.9:
        return "villa" if area > 260 else "foursquare"
    return k


def house(area, h, year, e, n, width, f, occ):
    """The type of a house from its age and proportions."""
    b = f["blocks"][0] if f["path"] == "blocks" else None
    slope = float(b[7]) if b is not None and b[4] < 6 else 0.4
    deep = area / max(width, 3)
    if HARBOR_TOWN.contains(shapely.Point(e, n)) and year > 1980:
        return "harbor"
    if year < 1942:
        if width < 6.4 and deep > 1.9 * width and h < 4.8:
            return "shotgun"
        if h > 5.1 and area > 70:
            return "villa" if area > 330 else "foursquare"
        if slope > 0.78:
            return "tudor"
        return "bungalow"
    if year < 1955:
        if slope > 0.85 and area > 120:
            return "tudor"
        return "foursquare" if h > 5.1 and area > 70 else "cottage"
    if year < 1981:
        return "ranch" if h < 4.9 or area > 260 else "cottage" if h < 5 else "suburb"
    return "suburb"


def dress(kind, use, rec, year, h, area, e, n, r, taste, roof, old_town, width, said=None, past=None):
    """
    Wall and roof materials and colours, and storey heights. r: random numbers of this building, taste: slowly
    varying numbers shared with the neighbours, roof: (r, g, b) seen from the air, said: the wall of a house from
    house_style.parquet, past: its entry in the National Register nominations. Returns a dict.
    """
    past = past or {}
    tint = past.get("brick_colour")
    pickn = lambda opts, k, mix=0.5: pick(opts, (taste[k] * mix + r[k] * (1 - mix)) if mix < 1 else taste[k])
    d = dict(ground=0.0, floor=3.0, trim=pick(TRIM_LIGHT, r[3]), accent=pick(DOORS, r[4]))
    lr = lum(roof)
    blue = roof[2] - roof[0]
    pitched = kind in ("cottage", "shotgun", "bungalow", "foursquare", "villa", "tudor", "ranch", "suburb", "harbor", "garden_flats")
    if pitched:
        rm = "seam" if lr > 0.40 or abs(blue) > 46 else "shingle"
    elif kind in ("metalshed", "trailer", "canopy", "shed"):
        rm = "seam" if kind != "metalshed" or r[5] < 0.6 else "corrugated"
        if kind == "shed" and lr < 0.32:
            rm = "shingle"
    elif kind == "parking":
        rm = "deck"
    else:
        rm = "membrane" if lr > 0.30 else "gravel"
    if past.get("roof_material") == "tile" and pitched:
        rm = "tile"
    d["roofmat"] = rm
    frame = rec["nsi_frame"]
    if kind in ("cottage", "shotgun", "bungalow", "foursquare", "villa", "tudor", "ranch", "suburb", "harbor"):
        share = dict(cottage=0.42, shotgun=0.05, bungalow=0.40, foursquare=0.52, villa=0.7, tudor=0.88, ranch=0.86, suburb=0.8, harbor=0.16)[kind]
        if frame == "M":
            share = min(1.0, share + 0.3)
        x = 0.55 * taste[0] + 0.45 * r[0]
        if said:
            x = dict(brick=-1, stucco=share, stone=8).get(said, 9)
        if x < share:
            pal = dict(cottage=BRICK_MID, bungalow=BRICK_OLD, foursquare=BRICK_OLD, villa=BRICK_OLD, tudor=BRICK_OLD, ranch=BRICK_RANCH, suburb=BRICK_NEW, harbor=BRICK_MID, shotgun=BRICK_OLD)[kind]
            wall, wm = pickn(pal, 1, 0.45), "brick"
            if tint in ("yellow", "buff", "glazed"):
                wall = pick(BRICK_BUFF, r[1])
            elif tint in ("painted", "white", "gray") or tint is None and r[2] < (0.10 if kind in ("ranch", "cottage", "tudor", "bungalow") else 0.05):
                wall, wm = pick(PAINTED, r[1]), "painted"
        elif said == "stone":
            wall, wm = pick(STONE, r[1]), "rubble"
        elif x < share + 0.07 and (said or kind in ("bungalow", "foursquare", "villa", "tudor")):
            wall, wm = pick(BLUFFS if old_town else STUCCO, r[1]), "stucco"
        else:
            # Uptown was rebuilt after 2000 in strong and pastel paint, the South Bluffs in cream and white.
            new = year > 1985 and -900 < e < 2500
            pal = HARBOR if kind == "harbor" else UPTOWN if new and 1000 < n < 4000 else BLUFFS if new and -2300 < n < -1100 else SIDING_OLD if year < 1956 and said != "siding" else SIDING
            wall, wm = pick(pal, r[1]), "siding"
        d.update(wall=wall, wallmat=wm)
        if kind == "tudor":
            d["trim"] = pick(HALF_TIMBER, r[3])
        if kind in ("ranch", "suburb") and r[6] < 0.35:
            d["trim"] = pick(EARTH_TRIM, r[3])
        d["floor"] = 2.75 if year > 1945 else 3.05
        if kind in ("harbor", "villa", "foursquare"):
            d["floor"] = 3.1
        return d
    if kind == "trailer":
        d.update(wall=pick(TRAILER, r[1]), wallmat="metal", floor=2.5)
    elif kind == "shed":
        d.update(wall=pick(SIDING_OLD, 0.4 * taste[1] + 0.6 * r[1]), wallmat="siding" if r[2] < 0.7 else "metal", floor=2.6)
    elif kind == "canopy":
        d.update(wall=(206, 204, 198), wallmat="metal", floor=4.0)
    elif kind == "tank":
        d.update(wall=pick(TANK, r[1]), wallmat="metal", floor=30.0)
    elif kind in ("loft", "factory"):
        x = r[0]
        wall, wm = (pickn(BRICK_OLD, 1, 0.3), "brick") if x < 0.76 else (pick(BRICK_BUFF, r[1]), "brick") if x < 0.84 else (pick(PAINTED, r[1]), "painted")
        d.update(wall=wall, wallmat=wm, floor=4.0, ground=4.6 if old_town else 0.0, trim=pick(TRIM_OLD, r[3]), accent=pick(DOORS, r[4]))
    elif kind == "mainstreet":
        x = r[0]
        if x < 0.56:
            wall, wm = pick(BRICK_OLD, r[1]), "brick"
        elif x < 0.66:
            wall, wm = pick(BRICK_BUFF, r[1]), "brick"
        elif x < 0.80:
            wall, wm = pick(PAINTED, r[1]), "painted"
        elif x < 0.90:
            wall, wm = pick(TERRACOTTA, r[1]), "terracotta"
        elif x < 0.95:
            wall, wm = pick(STUCCO, r[1]), "stucco"
        else:
            wall, wm = pick(STONE, r[1]), "stone"
        d.update(wall=wall, wallmat=wm, floor=3.8, ground=4.3, trim=pick(TRIM_OLD if r[6] < 0.45 else TRIM_STONE if r[6] < 0.8 else TRIM_LIGHT, r[3]), accent=pick(AWNING, r[4]))
    elif kind == "office_early":
        x = r[0]
        wall, wm = (pick(BRICK_BUFF, r[1]), "brick") if x < 0.4 else (pick(BRICK_OLD, r[1]), "brick") if x < 0.72 else (pick(TERRACOTTA, r[1]), "terracotta") if x < 0.88 else (pick(STONE, r[1]), "stone")
        d.update(wall=wall, wallmat=wm, floor=3.6, ground=5.2, trim=pick(TRIM_STONE, r[3]))
    elif kind in ("office_mid", "hospital", "civic", "tower_flats", "hotel"):
        x = r[0]
        if kind == "civic" and x < 0.5:
            wall, wm = pick(STONE, r[1]), "stone"
        elif x < 0.42 and kind != "tower_flats":
            wall, wm = pick(BRICK_MID if r[2] < 0.6 else BRICK_BUFF, r[1]), "brick"
        elif kind == "hotel" and x < 0.8:
            wall, wm = pick(STUCCO, r[1]), "stucco"
        else:
            wall, wm = pick(PRECAST, r[1]), "precast"
        d.update(wall=wall, wallmat=wm, floor=dict(office_mid=3.8, hospital=4.3, civic=4.2, tower_flats=2.85, hotel=3.0)[kind], ground=4.6 if h > 9 else 0.0, trim=pick(TRIM_LIGHT, r[3]))
    elif kind == "office_glass":
        wall = pick(GLASS, r[1])
        d.update(wall=wall, wallmat="glass", floor=3.9, ground=4.8 if h > 9 else 0.0, trim=(150, 152, 150))
    elif kind == "parking":
        d.update(wall=pick(PRECAST, r[1]), wallmat="precast", floor=3.1, ground=0.0)
    elif kind == "garden_flats":
        x = 0.7 * taste[0] + 0.3 * r[0]
        wall, wm = (pickn(BRICK_RANCH, 1, 0.8), "brick") if x < 0.66 else (pickn(SIDING, 1, 0.8), "siding") if x < 0.86 else (pickn(STUCCO, 1, 0.8), "stucco")
        d.update(wall=wall, wallmat=wm, floor=2.8, trim=pickn(TRIM_LIGHT, 3, 0.8), accent=pickn(DOORS, 4, 0.8))
    elif kind == "new_flats":
        x = 0.6 * taste[0] + 0.4 * r[0]
        wall, wm = (pickn(BRICK_NEW, 1, 0.6), "brick") if x < 0.5 else (pickn(PANEL, 1, 0.5), "panel") if x < 0.8 else (pickn(STUCCO, 1, 0.5), "stucco")
        d.update(wall=wall, wallmat=wm, floor=3.05, ground=4.4 if old_town and r[5] < 0.5 else 0.0, trim=pick(PANEL, r[3]), accent=pick(PANEL, r[4]))
    elif kind == "church":
        x = r[0]
        wall, wm = (pick(BRICK_OLD if year < 1950 else BRICK_MID, r[1]), "brick") if x < 0.74 else (pick(STONE, r[1]), "rubble") if x < 0.82 else (pick(SIDING, r[1]), "siding") if x < 0.92 else (pick(STUCCO, r[1]), "stucco")
        d.update(wall=wall, wallmat=wm, floor=max(4.4, min(h, 7.5)), trim=pick(TRIM_LIGHT, r[3]), accent=pick(CHURCH_DOORS, r[4]))
        if area < 1300 and rm != "membrane" and lr < 0.4:
            d["roofmat"] = "shingle"
    elif kind == "bigbox":
        x = r[0]
        wall, wm = (pick(STUCCO, r[1]), "stucco") if x < 0.4 else (pick(BLOCK, r[1]), "block") if x < 0.62 else (pick(BRICK_NEW, r[1]), "brick") if x < 0.8 else (pick(TILTUP, r[1]), "tiltup")
        d.update(wall=wall, wallmat=wm, floor=max(5.5, min(h, 9)), ground=max(4.0, min(h * 0.8, 5.2)), accent=pick(STORE_SIGNS, r[4]))
    elif kind == "strip":
        x = r[0]
        wall, wm = (pick(BRICK_MID if year < 1975 else BRICK_NEW, r[1]), "brick") if x < 0.42 else (pick(BLOCK, r[1]), "block") if x < 0.66 else (pick(STUCCO, r[1]), "stucco") if x < 0.86 else (pick(PAINTED, r[1]), "painted")
        d.update(wall=wall, wallmat=wm, floor=3.6, ground=max(2.7, min(h * 0.86, 3.6)), accent=pick(SHOP_SIGNS, r[4]))
    elif kind == "tiltup":
        d.update(wall=pickn(TILTUP, 1, 0.4), wallmat="tiltup", floor=max(6.0, min(h, 14.0)), accent=pick(DOCK_DOORS, r[4]))
    elif kind == "metalshed":
        d.update(wall=pickn(METAL, 1, 0.3), wallmat="metal", floor=max(4.0, min(h, 9.0)), accent=pick(SHED_DOORS, r[4]))
    elif kind == "school":
        d.update(wall=pick(BRICK_MID if year > 1940 else BRICK_OLD, r[1]), wallmat="brick", floor=3.9, trim=pick(TRIM_LIGHT, r[3]))
    if "wall" not in d:
        d.update(wall=pick(BLOCK, r[1]), wallmat="block")
    if past and kind in ("loft", "mainstreet", "office_early", "factory"):
        made = "terracotta" if past["terra_cotta"] else past["wall"]
        if made == "brick":
            pal = BRICK_BUFF if tint in ("yellow", "buff", "glazed") else PAINTED if tint in ("painted", "white", "gray") else BRICK_OLD if d["wallmat"] != "brick" or tint else None
            if pal:
                d.update(wall=pick(pal, r[1]), wallmat="painted" if pal is PAINTED else "brick")
        elif made in ("stucco", "stone", "terracotta"):
            d.update(wall=pick(dict(stucco=STUCCO, stone=STONE, terracotta=TERRACOTTA)[made], r[1]), wallmat=made)
        if past["storeys"] and past["storeys"] > 1 and h > 6:
            # The number of floors is on record, the height is measured: rows of windows where they belong.
            d["ground"] = float(np.clip(1.25 * h / past["storeys"], 3.6, 5.4))
            d["floor"] = float(np.clip((h - d["ground"]) / (past["storeys"] - 1), 2.9, 5.6))
    return d


def roof_colour(rgb, kind, roofmat, r):
    """Tames what the camera saw: glare and shade out, a plain tone of the material in."""
    c = np.array(rgb, float)
    usual = dict(shingle=(112, 106, 100), membrane=(206, 206, 202), gravel=(148, 142, 134), seam=(170, 172, 170), corrugated=(172, 168, 160), tile=(150, 96, 74), deck=(160, 157, 150))[roofmat]
    lo, hi = dict(shingle=(64, 168), membrane=(140, 236), gravel=(82, 176), seam=(70, 226), corrugated=(90, 220), tile=(80, 190), deck=(110, 200))[roofmat]
    if not np.isfinite(c).all() or c.sum() < 20:
        c = np.array(usual, float) * (0.86 + 0.28 * r)
    m, soft = c.mean(), 0.9
    if roofmat == "shingle":
        # Trees lend the roofs under them their green, and shade is blue. Asphalt is neither: from grey to brown, rarely red.
        c[2] = min(c[2], c[0] * 1.04)
        c[1] = min(c[1], (c[0] + c[2]) / 2 * 1.01)
        soft = 0.8
        if m < 84:
            m = 84 - (84 - m) * 0.6  # what lies in half shade is lighter than it looks
    tone = c.mean()
    c = (tone + (c - tone) * soft) * np.clip(m, lo, hi) / max(tone, 1)
    return tuple(int(v) for v in np.clip(c, 20, 240))
