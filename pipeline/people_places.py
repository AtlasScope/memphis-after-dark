"""Places for people: the doors they come from, seats, bus stops, posts to walk round, and footways outside downtown.

Writes public/data/people/places.bin (gzip JSON, whole centimetres and degrees) and public/data/people/paths.bin (the
format of roads/walks.bin). Read by src/workers/people.places.ts. Run it again after the streets, the lamps or the trees
have been built anew.

Doors: every place of business in the Overture Maps places theme (release of December 2026, CDLA-Permissive-2.0 and
others, all of them open) that stands in a building within reach of a sidewalk downtown. A door is where the way from the
sidewalk to the place meets the wall; the wall is Overture's or OpenStreetMap's outline. Doors on Beale Street are not
here, they are known one by one (src/city/beale.ts).
Bus stops with their times: static GTFS of the Memphis Area Transit Authority, fetched 24 December 2026.
Footways in Overton Park, Cooper-Young, Crosstown, around Stax and at Graceland: OpenStreetMap (ODbL). Sidewalks there
are not mapped; they are laid beside the streets at the usual distance, which is an assumption.
Seats: found in the models that draw them (people_spots.py), so that nobody sits in the air.
"""
import gzip
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import shapely
from scipy.ndimage import label

from common import GAUGE_ZERO, LOCAL_CRS, OUT, RAW
from roads.network import CROSSING, PATH, SIDEWALK, STEPS, Table, meeting, ruler, thin
from people_spots import AREAS, BY_HAND, CELL, WHAT, ZONES, corridor, crossing, looking, seats
from roads.source import SHIFT, Raster

CORE = (-1300.0, -4400.0, 2540.0, 3180.0)
FOOT = {"footway", "path", "pedestrian", "steps", "cycleway", "track"}
# Half the width of a street with its kerbs, metres
STREET = {"primary": 9.0, "secondary": 8.0, "tertiary": 6.2, "residential": 4.4, "unclassified": 4.6, "living_street": 4.0}
# Neighbourhoods with streets of their own: a box east, north, east, north
BOXES = {
    "overton": (5100, -300, 6900, 1150), "square": (5850, -1050, 6700, -250), "cooper": (5950, -2750, 6700, -1950), "crosstown": (3850, 330, 4520, 1000), "stax": (2380, -3560, 2860, -3040), "graceland": (2960, -11420, 3820, -10560),
}
# Parks by the river, whose own footways the net of the streets leaves out
SHORE = {"tomlee": (-900, -1750, 215, -330), "mudisland": (-200, -160, 420, 1320)}
KINDS = ["office", "food", "night", "shop", "stay", "sight", "health", "faith", "park", "home"]
# Kind of door by category, and how many people use it compared with a restaurant
GROUPS = {
    "food": ("restaurant casual_eatery cafe coffee_shop fast_food_restaurant smoothie_juice_bar brewery food_court food_service bakery food_truck_stand", 1.0),
    "night": ("bar lounge dance_club music_venue nightlife_venue comedy_club distillery movie_theater performing_arts_venue theatre_venue event_venue festival_venue arcade", 1.0),
    "shop": ("fashion_and_apparel_store food_and_beverage_store shopping flowers_and_gifts_store books_music_and_video_store convenience_store specialty_store pharmacy_and_drug_store sporting_goods_store electronics_store second_hand_store market shopping_mall arts_crafts_and_hobby_store musical_instrument_and_pro_audio_store personal_care_and_beauty_store discount_store hardware_home_and_garden_store personal_or_beauty_service gym fitness_studio", 0.7),
    "stay": ("hotel lodging bed_and_breakfast resort", 2.2),
    "home": ("apartment condominium senior_living_facility", 1.8),
    "sight": ("museum art_gallery library cultural_center arts_and_entertainment monument public_plaza", 1.2),
    "health": ("hospital health_care specialized_health_care pediatric_clinic outpatient_care_facility diagnostics_imaging_or_lab_service surgery dental_clinic primary_care_or_general_clinic emergency_department college_university medical_service", 0.8),
    "faith": ("christian_place_of_worship muslim_place_of_worship place_of_worship religious_organization", 0.5),
    "park": ("parking parking_garage parking_lot", 2.5),
    "office": ("attorney_or_law_firm professional_service financial_service legal_service government_office real_estate_service media_service corporate_or_business_office design_service bank_or_credit_union civic_organization courthouse b2b_service technical_service social_or_community_service travel_service government_department community_and_government", 0.35),
}


def around(points, box, margin=0.0):
    p = np.asarray(points, float)
    return (p[:, 0] > box[0] - margin) & (p[:, 0] < box[2] + margin) & (p[:, 1] > box[1] - margin) & (p[:, 1] < box[3] + margin)


class Tables:
    """Rows of the open map tables near a box, in the frame of the scene, without reading the whole city into memory."""

    def __init__(self):
        import duckdb
        import pyproj

        self.db = duckdb.connect()
        self.db.execute("SET memory_limit='600MB'")
        self.db.execute("LOAD spatial")
        self.to = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)

    def rows(self, file, columns, box):
        lon, lat = self.to.transform([box[0], box[2]], [box[1], box[3]], direction="INVERSE")
        near = f"ST_Intersects(geometry, ST_MakeEnvelope({lon[0]}, {lat[0]}, {lon[1]}, {lat[1]}))"
        try:
            out = self.db.execute(f"select {columns}, ST_AsWKB(geometry) from '{RAW}/{file}' where {near}").fetchall()
        except Exception:  # a table whose points carry a frame of reference of their own
            out = self.db.execute(f"select {columns}, ST_AsWKB(geometry) from '{RAW}/{file}' where ST_X(ST_Centroid(geometry)) between {lon[0]} and {lon[1]} and ST_Y(ST_Centroid(geometry)) between {lat[0]} and {lat[1]}").fetchall()
        geo = shapely.from_wkb(np.array([bytes(r[-1]) for r in out], dtype=object))
        geo = shapely.transform(geo, lambda p: np.stack(self.to.transform(p[:, 0], p[:, 1]), 1) + SHIFT)
        return [(*r[:-1], g) for r, g in zip(out, geo)]


def columns(path):
    """Reads a file of roads/network.py back."""
    d = gzip.open(path).read()
    size = int.from_bytes(d[4:8], "little")
    info, at, c = json.loads(d[8:8 + size]), 8 + size, {}
    for name, b, n, scale in info["columns"]:
        raw = np.frombuffer(d, np.uint8, n * (b or 1), at)
        at += len(raw)
        if b:
            z = sum(raw[k * n:(k + 1) * n].astype(np.int64) << (8 * k) for k in range(b))
            raw = np.cumsum(np.where(z & 1, -(z >> 1) - 1, z >> 1))
        c[name] = raw * float(scale)
    return c


def published_walks():
    c = columns(OUT / "roads" / "walks.bin")
    first = np.r_[0, np.cumsum(c["walk.points"]).astype(int)]
    p = np.column_stack([c["spot.x"], c["spot.y"], c["spot.h"]])
    return [dict(p=p[a:b], g=shapely.LineString(p[a:b, :2]), w=w, kind=int(k)) for a, b, w, k in zip(first, first[1:], c["walk.width"], c["walk.kind"])]


# ---- doors ------------------------------------------------------------------------------------------------------------

def doors(tables, walks, box):
    """Doors in a box: of every place of business, and of houses that have none, which people simply live in."""
    kind_of = {c: (k, w) for k, (names, w) in GROUPS.items() for c in names.split()}
    places = tables.rows("overture/place.parquet", "names.primary, basic_category, confidence", box)
    walls = [r[-1] for r in tables.rows("overture/building.parquet", "id", box)]
    walls = [g for g in walls if g.geom_type == "Polygon" and g.area > 40]
    tree = shapely.STRtree(walls)
    side = [w for w in walks if w["kind"] == SIDEWALK or (w["kind"] == PATH and box is not CORE)]
    lines = np.array([w["g"] for w in side], dtype=object)
    ways = shapely.STRtree(lines)
    found, used = {}, set()

    def door(p, wall, kind, weight, reach):
        # Beale Street from Second to Fourth has its own list of doors
        if 585 < p.x < 960 and abs(p.y - np.interp(p.x, (594, 745, 950), (-558, -605, -629))) < 16:
            return
        i = ways.query_nearest(p, max_distance=48, all_matches=False)
        if not len(i):
            return
        at = lines[i[0]].interpolate(lines[i[0]].project(p))
        if wall is not None:
            way = shapely.LineString([at, shapely.centroid(wall) if not wall.contains(p) else p])
            cut = shapely.intersection(way, shapely.boundary(wall))
            q = shapely.get_point(shapely.shortest_line(at, wall), 1) if cut.is_empty else min(shapely.get_parts(cut), key=lambda x: x.distance(at)).centroid
        else:
            q = p
        if q.distance(at) > reach:
            return
        h = side[i[0]]
        up = np.interp(h["g"].project(q), np.r_[0, np.cumsum(np.hypot(*np.diff(h["p"][:, :2], axis=0).T))], h["p"][:, 2])
        key = (round(q.x / 3), round(q.y / 3), kind)
        old = found.get(key)
        found[key] = [q.x, q.y, float(up), KINDS.index(kind), min((old[4] if old else 0) + weight, 6)]

    for name, category, sure, g in places:
        k = kind_of.get(category)
        if k is None or (sure or 0) < 0.55:
            continue
        p = shapely.centroid(g)
        house = tree.query(p, predicate="intersects")
        house = house if len(house) else tree.query(p, predicate="dwithin", distance=8)
        used.update(house[:1])
        door(p, walls[house[0]] if len(house) else None, k[0], k[1] * (3 if name and category == "hospital" else 1), 30)
    rng = np.random.default_rng(7)
    for i, wall in enumerate(walls):
        c = shapely.centroid(wall)
        if i not in used and 80 < wall.area < 900 and (box is not CORE or c.x < 700) and rng.random() < 0.4:
            door(c, wall, "home", 0.4, 22)
    # Who comes by car gets out in a parking lot, or leaves a garage at the street
    for tags, g in tables.rows("osm/osm_areas.parquet", "tags", box):
        t = dict(tags)
        if t.get("amenity") != "parking" or t.get("access") in ("private", "no") or g.area < 150:
            continue
        garage = t.get("parking") in ("multi-storey", "underground") or t.get("building")
        inside = shapely.buffer(g, -2.5)
        for _ in range(1 if garage else int(np.clip(g.area / 700, 1, 7))):
            lo, hi = np.array(g.bounds[:2]), np.array(g.bounds[2:])
            p = shapely.centroid(g)
            for _ in range(12):
                q = shapely.Point(lo + (hi - lo) * rng.random(2))
                if not garage and inside.contains(q) and len(ways.query_nearest(q, max_distance=26, all_matches=False)):
                    p = q
                    break
            door(p, g if garage else None, "park", 2.5 if garage else 1.0, 34)
    out = np.array(sorted(found.values())).reshape(-1, 5)
    print("doors", len(out), {k: int((out[:, 3] == i).sum()) for i, k in enumerate(KINDS)}, flush=True)
    return out


# ---- bus stops ----------------------------------------------------------------------------------------------------------

def stops(walks):
    """Stops downtown with the minutes after midnight at which buses leave them on weekdays, Saturdays and Sundays."""
    d = json.loads((RAW / "transit" / "mata_schedule.json").read_text())
    lines = shapely.STRtree([w["g"] for w in walks if w["kind"] == SIDEWALK])
    side = [w for w in walks if w["kind"] == SIDEWALK]
    when = {}
    for day, key in enumerate(("weekday", "saturday", "sunday")):
        for trip in d["trips"][key]:
            pattern = d["patterns"][trip[0]]
            for name, t in zip(pattern["stops"], pattern["dep_s"] or pattern["arr_s"]):
                when.setdefault(name, [[], [], []])[day].append(int(round((trip[1] + float(t)) / 60)))
    out = []
    for name, times in when.items():
        s = d["stops"][name]
        p = shapely.Point(s["E"], s["N"])
        if not (CORE[0] < p.x < CORE[2] and CORE[1] < p.y < CORE[3]):
            continue
        i = lines.query_nearest(p, max_distance=14, all_matches=False)
        if len(i):
            w = side[i[0]]
            q = w["g"].interpolate(w["g"].project(p))
            up = np.interp(w["g"].project(p), np.r_[0, np.cumsum(np.hypot(*np.diff(w["p"][:, :2], axis=0).T))], w["p"][:, 2])
            out.append(dict(at=[q.x, q.y, float(up)], to=[p.x, p.y], times=[sorted(set(t)) for t in times]))
    print("bus stops", len(out), flush=True)
    return out


# ---- posts and trunks -----------------------------------------------------------------------------------------------------

def posts(walks, models):
    """What stands on a sidewalk or a path, or so close that a shoulder would touch it: lamp posts, trunks, and the rest."""
    raw = (OUT / "light" / "lamps.bin").read_bytes()
    raw = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
    cells, n = np.frombuffer(raw, "<u4", 2, 4)
    head = np.frombuffer(raw, np.dtype([("x", "<i2"), ("y", "<i2"), ("n", "<u4")]), cells, 12)
    b = np.frombuffer(raw, np.uint8, 4 * n, 12 + 8 * cells).reshape(4, n).astype(int)
    lamps = np.column_stack([np.repeat(head["x"], head["n"]) * 1280 + (b[0] + b[1] * 256) / 40, np.repeat(head["y"], head["n"]) * 1280 + (b[2] + b[3] * 256) / 40, np.full(n, 0.14)])
    trees = []
    for name in ("core.bin", "city.bin"):
        d = (OUT / "trees" / name).read_bytes()
        d = gzip.decompress(d) if d[:2] == b"\x1f\x8b" else d
        _, tiles, n, _ = np.frombuffer(d, "<i4", 4)
        rows = np.frombuffer(d, "<i4", tiles * 4, 16).reshape(-1, 4)
        c = np.frombuffer(d, np.uint8, n * 9, 16 + tiles * 16).reshape(9, n).astype(int)
        z = lambda lo, hi: (lambda v: (v >> 1) ^ -(v & 1))(c[lo] | (c[hi] << 8))
        e, m, at = z(0, 1), z(2, 3), 0
        for level, x, y, k in rows:
            s = 81920.0 / (1 << level)
            west, south = -40960 + x * s, -40960 + y * s
            if west < CORE[2] and west + s > CORE[0] and south < CORE[3] and south + s > CORE[1]:
                t = np.column_stack([west + np.cumsum(e[at:at + k]) / 8, south + np.cumsum(m[at:at + k]) / 8, 0.1 + 0.02 * c[7, at:at + k] * 0.2])
                trees.append(t[c[6, at:at + k] >= 17])
            at += k
    all_ = np.concatenate([lamps, *trees])
    all_ = np.concatenate([all_[around(all_, CORE)], models.posts()])
    tree = shapely.STRtree([w["g"].buffer(w["w"] / 2 + 0.6) for w in walks if w["kind"] in (SIDEWALK, PATH)])
    hit = np.unique(tree.query(shapely.points(all_[:, :2]), predicate="intersects")[0])
    out = all_[hit]
    out = out[np.lexsort((out[:, 1], out[:, 0]))]
    print("posts and trunks", len(out), "of", len(all_), flush=True)
    return out


SQUARE = 32.0


class Models:
    """The surface of all models near the walks and in the places with seats, asked for once."""

    def __init__(self, walks):
        side = [w for w in walks if w["kind"] in (SIDEWALK, PATH) and around([w["g"].centroid.coords[0]], CORE)[0]]
        self.zone = [w["g"].buffer(w["w"] / 2 + 0.7) for w in side] + [corridor()]
        self.tree = shapely.STRtree(self.zone)
        rooms = shapely.union_all([shapely.box(*z[:4]) for z in ZONES])
        e, n = np.meshgrid(np.arange(int(CORE[0] // SQUARE), int(CORE[2] // SQUARE) + 1), np.arange(int(CORE[1] // SQUARE), int(CORE[3] // SQUARE) + 1))
        e, n = e.ravel(), n.ravel()
        boxes = shapely.box(e * SQUARE, n * SQUARE, (e + 1) * SQUARE, (n + 1) * SQUARE)
        use = np.zeros(len(e), bool)
        use[np.unique(self.tree.query(boxes, predicate="intersects")[0])] = True
        use |= shapely.intersects(boxes, rooms)
        self.squares = np.column_stack([e[use], n[use]])
        self.of = {(int(x), int(y)): k for k, (x, y) in enumerate(self.squares)}
        self.survey = Raster("ground/r0_1m.tif")
        x, y = np.meshgrid(np.arange(33.0), np.arange(33.0))
        rooms = np.array([[w, s, round((e - w) / CELL), round((n - s) / CELL)] for w, s, e, n, *_ in ZONES], "<i4")
        ask = [np.array([len(self.squares), len(rooms)], "<i4").tobytes()]
        for b in self.squares:
            h = self.survey(b[0] * SQUARE + x, b[1] * SQUARE + y) - GAUGE_ZERO
            ask.append(b.astype("<i4").tobytes() + np.nan_to_num(h, nan=-999).astype("<f4").tobytes())
        ask.append(rooms.tobytes())
        # Through pipes: the answer is a quarter of a gigabyte before it is packed
        out = subprocess.run(["node", "--no-warnings", str(Path(__file__).with_name("models") / "people" / "solids.mts"), str(OUT / "models")], input=b"".join(ask), stdout=subprocess.PIPE, check=True).stdout
        size = int.from_bytes(out[:4], "little")
        self.full = np.frombuffer(gzip.decompress(out[4:4 + size]), np.uint8).reshape(-1, 128, 128)
        tops, at, self.tops = np.frombuffer(gzip.decompress(out[8 + size:]), "<i2"), 0, []
        for w, s, c, r in rooms:
            t = tops[at:at + r * c].reshape(r, c)
            at += r * c
            e, n = np.meshgrid(np.arange(w + CELL / 2, w + c * CELL, CELL), np.arange(s + CELL / 2, s + r * CELL, CELL))
            self.tops.append(np.where(t > -32768, t / 100 + self.survey(e, n) - GAUGE_ZERO, np.nan).astype(np.float32))

    def near(self, p, reach):
        """Whether anything solid is so close to a place."""
        n = int(np.ceil(reach / 0.25))
        i, j = int(np.floor(p[0] * 4)), int(np.floor(p[1] * 4))
        for x in range(i - n, i + n + 1):
            for y in range(j - n, j + n + 1):
                k = self.of.get((x // 128, y // 128))
                if k is not None and self.full[k, y % 128, x % 128]:
                    return True
        return False

    def posts(self):
        """Everything that stands on a walk as circles: columns, bins, planters, fences, tables. East, north, radius."""
        out = []
        for b, a in zip(self.squares, self.full):
            r, c = np.nonzero(a)
            if not len(r):
                continue
            p = np.column_stack([b[0] * SQUARE + (c + 0.5) / 4, b[1] * SQUARE + (r + 0.5) / 4])
            hit = np.unique(self.tree.query(shapely.points(p), predicate="intersects")[0])
            r, c = r[hit], c[hit]
            grid = np.zeros((130, 130), bool)
            grid[r + 1, c + 1] = True
            name, _ = label(grid, np.ones((3, 3)))
            for k in np.unique(name[r + 1, c + 1]):
                q = np.column_stack([c, r])[name[r + 1, c + 1] == k]
                q = np.column_stack([b[0] * SQUARE + (q[:, 0] + 0.5) / 4, b[1] * SQUARE + (q[:, 1] + 0.5) / 4])
                size = np.ptp(q, axis=0).max()
                if size < 1.3:
                    out.append([*(q.min(0) + q.max(0)) / 2, size / 2 + 0.12])
                    continue
                while len(q):  # a long thing is a row of posts
                    out.append([*q[0], 0.3])
                    q = q[np.hypot(*(q - q[0]).T) > 0.55]
        print("things on the walks", len(out), flush=True)
        return np.array(out)

    def seats(self, walks):
        rows, rng = [], np.random.default_rng(41)
        for z, top in zip(ZONES, self.tops):
            e, n = np.meshgrid(np.arange(z[0] + CELL / 2, z[2], CELL), np.arange(z[1] + CELL / 2, z[3], CELL))
            g = self.survey(e, n) - GAUGE_ZERO
            found = seats(top, g, z, rng)
            print(z[4], z[:4], {k: sum(r[1] == k for r in found) for k in WHAT if any(r[1] == k for r in found)}, flush=True)
            rows += found
        rows += crossing()
        for area, kind, e, n, h in BY_HAND:
            rows.append([area, kind, e, n, float(self.survey(e, n)) - GAUGE_ZERO, h])
        rows += looking(walks, self.near, self.survey)
        return rows

    def beale(self):
        """Beale Street and Handy Park on squares of half a metre: where one can walk, and how high the ground is."""
        sys.path.insert(0, str(Path(__file__).with_name("models") / "beale"))
        import paving

        area = corridor()
        west, south, east, north = (int(v) for v in (590, -660, 966, -540))
        e, n = np.meshgrid(np.arange(west + 0.25, east, 0.5), np.arange(south + 0.25, north, 0.5))
        free = shapely.contains_xy(area, e, n)
        out, script = Path("/dev/shm/people_streets.f32"), Path("/dev/shm/people_streets.mjs")
        # The modules of the page name each other without endings, which node does not follow: they are packed into one first
        root = Path(__file__).resolve().parents[1]
        subprocess.run([str(root / "node_modules/.bin/rolldown"), str(Path(paving.__file__).with_name("streets.mts")), "--platform", "node", "--format", "esm", "-o", str(script)], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["node", str(script), str(OUT / "roads" / "near"), str(west), str(south), str(east), str(north), str(out)], check=True)
        script.unlink()
        z = np.full((int((north - south) * 4), int((east - west) * 4)), -np.inf)
        paving._lay(np.fromfile(out, "<f4").reshape(-1, 3, 3).astype(float), z, float(west), float(south), 0.25)
        out.unlink()
        ground = self.survey(e, n) - GAUGE_ZERO
        z = z[::2, ::2]
        room = ZONES[0]
        c, r = ((e - room[0]) / CELL).astype(int), ((n - room[1]) / CELL).astype(int)
        ok = (c >= 0) & (r >= 0) & (c < self.tops[0].shape[1]) & (r < self.tops[0].shape[0])
        floor = np.where(ok, self.tops[0][np.clip(r, 0, self.tops[0].shape[0] - 1), np.clip(c, 0, self.tops[0].shape[1] - 1)], np.nan)
        h = np.where(np.isfinite(z), z, ground)
        h = np.where(np.isfinite(floor) & (floor > h) & (floor < h + 0.35), floor, h)  # paving of the plazas lies on top
        i, j = np.floor(e * 4).astype(int), np.floor(n * 4).astype(int)
        for k in np.ndindex(e.shape):
            if free[k]:
                q = self.of.get((i[k] // 128, j[k] // 128))
                if q is not None and self.full[q][j[k] % 128 : j[k] % 128 + 2, i[k] % 128 : i[k] % 128 + 2].any():
                    free[k] = False
        h = np.where(free, h, np.nan)
        runs = []
        for row in free:
            d = np.flatnonzero(np.diff(np.r_[0, row.astype(int), 0]))
            runs.append(np.diff(np.r_[0, d]).tolist())
        level = np.where(np.isfinite(h), h, np.nanmedian(h))
        level = np.round(level * 50).astype(int)
        print("Beale Street", int(free.sum() / 4), "square metres to walk on", flush=True)
        return dict(west=west, south=south, step=0.5, cols=free.shape[1], rows=free.shape[0], runs=runs, up=np.diff(np.r_[0, np.where(free, level, 0)[free]]).tolist(), unit=0.02)


# ---- footways of the neighbourhoods -----------------------------------------------------------------------------------------

def neighbourhood(tables, box):
    """Lines to walk on: footways as mapped, and a sidewalk on both sides of every street with crossings at its corners."""
    rows = [(dict(t), g) for t, g in tables.rows("osm/osm_roads.parquet", "tags", box) if g.geom_type == "LineString"]
    area = shapely.box(*box)
    out, streets = [], []
    for t, g in rows:
        h = t.get("highway")
        if t.get("access") in ("no", "private") or t.get("tunnel") == "yes":
            continue
        if h in FOOT:
            crossing = t.get("footway") == "crossing"
            for part in shapely.get_parts(shapely.intersection(g, area)):
                if part.geom_type == "LineString" and part.length > 3:
                    wide = 5.0 if h == "pedestrian" else 3.0 if h in ("cycleway", "track") else 2.0
                    out.append(dict(g=part, w=wide, kind=STEPS if h == "steps" else CROSSING if crossing else PATH))
        elif h in STREET:
            streets.append((g, STREET[h]))
    if streets:
        known = shapely.union_all([l["g"].buffer(4.5) for l in out if l["kind"] != CROSSING]) if out else shapely.Polygon()
        body = shapely.union_all([g.buffer(w + 1.6, quad_segs=3, join_style="round") for g, w in streets])
        for ring in shapely.get_parts(shapely.boundary(body)):
            # Where somebody mapped the sidewalk, the mapped one counts
            for part in shapely.get_parts(shapely.line_merge(shapely.difference(shapely.intersection(ring, area), known))):
                if part.geom_type == "LineString" and part.length > 12:
                    out.append(dict(g=shapely.simplify(part, 0.2), w=1.6, kind=SIDEWALK))
        nodes = {}
        for g, w in streets:
            p = shapely.get_coordinates(g)
            for i, q in enumerate(p):
                k = (round(q[0], 1), round(q[1], 1))
                for j in (i - 1, i + 1):
                    if 0 <= j < len(p) and np.hypot(*(p[j] - q)) > 0.5:
                        nodes.setdefault(k, []).append((np.arctan2(*(p[j] - q)[::-1]), w))
        for (e, n), arms in nodes.items():
            if len(arms) < 3 or not (box[0] < e < box[2] and box[1] < n < box[3]):
                continue
            for a, w in arms:
                wide = max(v for b, v in arms if abs(np.sin(b - a)) > 0.4) if any(abs(np.sin(b - a)) > 0.4 for b, _ in arms) else 5
                d, s = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
                c = np.array([e, n]) + d * (wide + 3.2)
                out.append(dict(g=shapely.LineString([c - s * (w + 1.6), c + s * (w + 1.6)]), w=2.4, kind=CROSSING))
    return out


def shore(tables, walks, box):
    """Footways of a park as mapped, without what the net of downtown has already."""
    known = shapely.union_all([w["g"].buffer(3.0, quad_segs=2) for w in walks if w["g"].intersects(shapely.box(*box))])
    out = []
    for t, g in tables.rows("osm/osm_roads.parquet", "tags", box):
        t = dict(t)
        h = t.get("highway")
        if g.geom_type != "LineString" or h not in FOOT or t.get("access") in ("no", "private") or t.get("tunnel") == "yes" or t.get("bridge") == "yes":
            continue
        wide = 4.0 if h == "pedestrian" else 3.0 if h in ("cycleway", "track") else 2.2
        for part in shapely.get_parts(shapely.difference(shapely.intersection(g, shapely.box(*box)), known)):
            if part.geom_type == "LineString" and part.length > 7:
                out.append(dict(g=part, w=wide, kind=STEPS if h == "steps" else PATH))
    return out


def paths(tables, walks):
    """Footways beyond the net of downtown, and the path over the river."""
    lines = []
    for name, box in {**SHORE, **BOXES}.items():
        ground = Raster("ground/r0_1m.tif" if name in SHORE else "ground/r1_4m.tif")
        part = shore(tables, walks, box) if name in SHORE else neighbourhood(tables, box)
        for l in part:
            g = shapely.segmentize(l["g"], 12.0)
            p = shapely.get_coordinates(g)
            l.update(p=p, h=ground(p[:, 0], p[:, 1]) - GAUGE_ZERO + 0.03, g=g)
        print(name, len(part), "lines,", round(sum(l["g"].length for l in part) / 1000, 1), "km", flush=True)
        lines += part
    sys.path.insert(0, str(OUT.parent.parent / "pipeline"))
    from models.bridges import lines as L

    for loft in (L.bluff_path(), L.crossing(), L.landing_path()):
        c = loft[:, 0]
        p = np.column_stack([c[:, 0], -c[:, 2]])
        lines.append(dict(p=p, h=c[:, 1] + 0.02, g=shapely.LineString(p), w=2.7, kind=PATH))
    for l in lines:
        k = thin(np.column_stack([l["p"], l["h"]]), np.array([0.15, 0.15, 0.08]))
        l["p"], l["h"] = l["p"][k], np.asarray(l["h"])[k]
        l["g"] = shapely.LineString(l["p"])
        l["p"] = np.column_stack([l["p"], l["h"]])
    on = [ruler(l["p"], np.arange(len(l["p"])), np.array([0.05, 0.05, 0.02])) for l in lines]
    J = [(a, on[a](s), b, on[b](t)) for a, s, b, t in meeting(lines)]
    T = Table(b"MNT1", note="Footways outside downtown and over the river. Written by pipeline/people_places.py.")
    T.add("walk.points", [len(l["p"]) for l in lines], wide=True)
    T.add("walk.kind", [l["kind"] for l in lines])
    T.add("walk.width", [l["w"] for l in lines], 0.05)
    T.add("walk.signal", [0] * len(lines), wide=True)
    T.add("walk.axis", [0] * len(lines))
    P = np.vstack([l["p"] for l in lines])
    T.add("spot.x", P[:, 0], 0.05, True)
    T.add("spot.y", P[:, 1], 0.05, True)
    T.add("spot.h", P[:, 2], 0.02, True)
    for k, c in enumerate(("a", "sa", "b", "sb")):
        T.add("joint." + c, [j[k] for j in J], 0.1 if k % 2 else 1.0, True)
    T.write(OUT / "people" / "paths.bin")
    return lines


# ---- the file ----------------------------------------------------------------------------------------------------------------

def differences(rows, scale):
    """Columns of whole numbers, each as differences: small numbers pack well."""
    a = np.round(np.asarray(rows, float) * scale).astype(int)
    return [np.diff(np.r_[0, c]).tolist() for c in a.T]


def build():
    walks, tables = published_walks(), Tables()
    outer = paths(tables, walks)
    models = Models(walks)
    places = [[AREAS.index(a), WHAT.index(k), e, n, up, h] for a, k, e, n, up, h in models.seats(walks)]
    blind = [r for r in places if not np.isfinite(r).all()]
    if blind:
        print("without a height:", blind, flush=True)
        places = [r for r in places if np.isfinite(r).all()]
    out = {
        "note": "Places for people, written by pipeline/people_places.py. Columns hold differences of whole numbers.",
        "areas": AREAS,
        "what": WHAT,
        "kinds": KINDS,
        "spots": differences(places, np.array([1, 1, 20, 20, 50, 0.5])),
        "beale": models.beale(),
        "doors": differences(np.vstack([doors(tables, walks, CORE)] + [doors(tables, [l for l in outer if around([l["g"].centroid.coords[0]], box)[0]], box) for box in BOXES.values()]), np.array([10, 10, 50, 1, 10])),
        "posts": differences(posts(walks, models), np.array([10, 10, 50])),
        "stops": [[round(v * 10) for v in (*s["at"], *s["to"])] + [np.diff(np.r_[0, t]).tolist() for t in s["times"]] for s in stops(walks)],
    }
    data = gzip.compress(json.dumps(out, separators=(",", ":")).encode(), 9, mtime=0)
    path = OUT / "people" / "places.bin"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    print("places.bin", len(data))


if __name__ == "__main__":
    build()
