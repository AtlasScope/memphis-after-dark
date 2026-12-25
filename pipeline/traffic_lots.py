"""Car parks of the whole city outside downtown, for the cars that stand there.

Along every mapped aisle there is a row of stalls on both sides. The aerial picture of 2025 says where a row really is on
pavement; buildings, streets and other aisles cut it short. Car parks without mapped aisles, and those that no map shows
(traffic_paving.py), are filled with rows that follow the cars in the picture. What stands around a car park says who parks
there, the distance to the door which stalls fill up first, and the picture how much the place is used at all. Driveways of
houses get one or two cars. The kerbs of downtown (traffic_kerbs.py) and the top decks of garages (traffic_decks.py) are
looked after separately and published with the rest.
"""
from importlib import import_module

import duckdb
import numba
import numpy as np
import pyproj
import rasterio
import shapely

import traffic_decks
import traffic_kerbs
from common import LOCAL_CRS, RAW
from roads.source import SHIFT, Raster, raster
from traffic_net import write_columns

HALF = 20480.0
#: Looked after by the street network and its own search for stalls (roads/parking.bin)
DOWNTOWN = (-3480.0, -4480.0, 2980.0, 3480.0)
PITCH = 2.75  # width of a stall
DEPTH = 5.3
AISLE = 7.2  # width of an aisle between two rows
BLOCK = 2560.0

USES = ["office", "home", "visit", "medical", "shop", "hotel", "arena", "hub", "church", "school", "works"]
USE = {name: k for k, name in enumerate(USES)}
#: What a kind of place says about the car park around it, and how loudly
VOTES = {
    "church": (3, "christian_place_of_worship religious_organization"),
    "school": (4, "elementary_school high_school middle_school college_university education preschool"),
    "medical": (2, "hospital health_care specialized_health_care outpatient_care_facility surgery primary_care_or_general_clinic specialized_medical_facility diagnostics_imaging_or_lab_service"),
    "hotel": (6, "hotel lodging motel"),
    "visit": (1, "restaurant casual_eatery fast_food_restaurant bar lounge music_venue dance_club amusement_park gym sport_or_fitness_facility museum arts_and_entertainment"),
    "shop": (1.5, "fashion_and_apparel_store hardware_home_and_garden_store food_and_beverage_store electronics_store shopping discount_store specialty_store shopping_mall department_store warehouse_club_store sporting_goods_store pharmacy_and_drug_store second_hand_store convenience_store auto_dealer vehicle_dealer"),
    "office": (0.8, "professional_service corporate_or_business_office attorney_or_law_firm financial_service government_office technical_service b2b_service legal_service"),
    "works": (2, "manufacturer supplier_or_distributor b2b_transportation_and_storage_service wholesaler shipping_or_delivery_service"),
    "home": (5, "apartment senior_living_facility"),
}
LAND = {"retail": "shop", "commercial": "office", "industrial": "works", "residential": "home", "religious": "church", "school": "school", "hospital": "medical", "university": "school", "college": "school"}
#: Night shift and day shift of the parcel hub, and the travellers' car parks of the airport (east, north, east, north)
HUB = (6900.0, -11300.0, 10400.0, -8300.0)
#: The data centres on Paul R. Lowry Road, on Tulane Road and around Stateline Road have vehicles of their own (src/world/colossus)
OTHERS = ((-9420.0, -9850.0, -8330.0, -8560.0), (1200.0, -18620.0, 2820.0, -15900.0))


def find():
    return import_module("traffic_paving").find()


class Tables:
    """Rows of the map tables in the local frame."""

    def __init__(self):
        self.db = duckdb.connect()
        self.db.execute("SET memory_limit='700MB'")
        self.db.execute("LOAD spatial")
        self.to = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
        back = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True)
        x, y = back.transform([-HALF, HALF], [-HALF, HALF])
        self.within = f"ST_X(ST_Centroid(geometry)) between {x[0]} and {x[1]} and ST_Y(ST_Centroid(geometry)) between {y[0]} and {y[1]}"

    def __call__(self, name, columns, where):
        rows = self.db.execute(f"select {columns}, ST_AsWKB(geometry) from '{RAW}/{name}.parquet' where ({where}) and {self.within}").fetchall()
        geo = shapely.from_wkb(np.array([bytes(r[-1]) for r in rows], dtype=object))
        geo = shapely.transform(geo, lambda p: np.stack(self.to.transform(p[:, 0], p[:, 1]), 1) + SHIFT)
        return [r[:-1] for r in rows], geo


def pieces(line, bend=0.16):
    """Straight pieces of a line: (a, b), joined while they turn by less than about ten degrees."""
    c = shapely.get_coordinates(shapely.simplify(line, 0.5))
    out, i = [], 0
    while i < len(c) - 1:
        j = i + 1
        d = c[j] - c[i]
        while j < len(c) - 1:
            e = c[j + 1] - c[j]
            if abs(d[0] * e[1] - d[1] * e[0]) > bend * np.hypot(*d) * np.hypot(*e) or d @ e < 0:
                break
            j += 1
        out.append((c[i], c[j]))
        i = j
    return out


def from_aisles(lines):
    """Rows on both sides of straight pieces of aisles: start of the middle line, direction, length, side."""
    out = []
    for line in lines:
        for a, b in pieces(line):
            d = b - a
            n = np.hypot(*d)
            if n < 9:
                continue
            u = d / n
            v = np.array([-u[1], u[0]])
            for s in (1.0, -1.0):
                o = v * s * (AISLE / 2 + DEPTH / 2)
                # Heading of a car that stands nose in
                out.append((*(a + o + u * 1.2), *u, n - 2.4, np.arctan2(v[0] * s, v[1] * s)))
    return out


def from_shape(g):
    """Rows for a car park without mapped aisles, two and two between aisles, along its longest side."""
    c = shapely.get_coordinates(shapely.simplify(g, 1.0))
    d = np.diff(c, axis=0)
    n = np.hypot(*d.T)
    t = np.arctan2(d[:, 1], d[:, 0]) % np.pi
    score = [(n * (np.abs(np.sin(t - x)) < 0.08)).sum() for x in t]
    th = t[int(np.argmax(score))]
    u, v = np.array([np.cos(th), np.sin(th)]), np.array([-np.sin(th), np.cos(th)])
    q = shapely.get_coordinates(g) @ np.stack([u, v], 1)
    (x0, y0), (x1, y1) = q.min(0), q.max(0)
    out = []
    y = y0 + 0.8 + DEPTH / 2
    k = 0
    while y < y1 - DEPTH / 2:
        nose = 1 if k % 2 else -1  # away from the aisle
        out.append((*(u * (x0 + 1) + v * y), *u, x1 - x0 - 2, np.arctan2(v[0] * nose, v[1] * nose)))
        y += DEPTH + 0.1 if k % 2 else DEPTH + AISLE
        k += 1
    return out


@numba.njit(cache=True)
def settle(mask, shape, x0, y0, cell, rows, pitch, depth, out):
    """Which stalls of each row are free. A stall that is taken blocks its ground for later rows. Rows made for a shape (its
    number is in column 5, 0 for none) stay inside it."""
    h, w = mask.shape
    n = 0
    for r in range(len(rows)):
        ax, ay, ux, uy, length = rows[r, 0], rows[r, 1], rows[r, 2], rows[r, 3], rows[r, 4]
        vx, vy = -uy, ux
        count = int(length / pitch)
        first = n
        for k in range(count):
            m = (k + 0.5) * pitch
            ok = True
            for i in range(-2, 3):
                for j in range(-1, 2):
                    x = ax + ux * (m + j * 0.42 * pitch) + vx * i * 0.235 * depth
                    y = ay + uy * (m + j * 0.42 * pitch) + vy * i * 0.235 * depth
                    c, q = int((x - x0) / cell), int((y - y0) / cell)
                    if c < 0 or q < 0 or c >= w or q >= h or not mask[q, c] or (rows[r, 5] > 0 and shape[q, c] != rows[r, 5]):
                        ok = False
                        break
                if not ok:
                    break
            if ok and n < len(out):
                out[n, 0], out[n, 1] = r, k
                n += 1
        # Taken only now: cars side by side in one row share the squares between them
        for e in range(first, n):
            m = (out[e, 1] + 0.5) * pitch
            for i in range(-5, 6):
                for j in range(-3, 4):
                    x = ax + ux * (m + j * 0.155 * pitch) + vx * i * 0.09 * depth
                    y = ay + uy * (m + j * 0.155 * pitch) + vy * i * 0.09 * depth
                    c, q = int((x - x0) / cell), int((y - y0) / cell)
                    if 0 <= c < w and 0 <= q < h:
                        mask[q, c] = False
    return n


def ground(x0, y0, picture, solid, cell=0.8):
    """One block, north is up the rows: where a car can stand (pavement in the picture, no wall, no street), how restless the
    picture is around, and how much of it is white (trailers, which are longer and whiter than any row of cars)."""
    from rasterio.features import rasterize
    from rasterio.transform import Affine
    from rasterio.windows import from_bounds
    from scipy.ndimage import distance_transform_edt, uniform_filter

    n = int((BLOCK + 80) / cell)
    size = n * cell
    window = from_bounds(x0, y0, x0 + size, y0 + size, picture.transform)
    from traffic_paving import restless

    px = picture.read([1, 2, 3, 4], window=window, out_shape=(4, n, n), boundless=True, fill_value=0)[:, ::-1]
    red, near = px[[0, 3]].astype(np.float32)
    # Small gaps are oil, shade of a tree or a painted island
    free = uniform_filter(((near - red) / np.maximum(near + red, 1) < 0.14).astype(np.float32), 3) > 0.5
    open_ = np.ones((n, n), np.float32)
    if len(solid):
        open_ = (rasterize([(g, 1) for g in solid], (n, n), transform=Affine(cell, 0, x0, 0, cell, y0), fill=0, dtype="uint8") == 0).astype(np.float32)
        free &= open_ > 0
    around = np.maximum(uniform_filter(open_, 37), 0.05)  # 30 metres
    white = uniform_filter((px[:3].min(0) > 205) * open_, 37) / around
    # Kerbs, hedges and walls are restless without a car: only what lies three metres inside the pavement counts
    inner = (distance_transform_edt(free) * cell > 3.2).astype(np.float32)
    around = uniform_filter(inner, 37)
    busy = np.where(around > 0.03, uniform_filter((restless(px) > 0.085) * inner, 37) / np.maximum(around, 0.03), 0.3)
    return free, busy, white


def uses(xy, places, votes, land, kinds):
    """Who parks at each spot: the loudest voice within 130 m, otherwise what the land is for."""
    tree = shapely.STRtree(shapely.points(places))
    i, j = tree.query(shapely.points(xy), predicate="dwithin", distance=130.0)
    d = np.hypot(*(xy[i] - places[j]).T)
    sums = np.zeros((len(xy), len(USES)))
    np.add.at(sums, (i, votes[j, 0].astype(int)), votes[j, 1] / (25 + d))
    on = shapely.STRtree(land)
    i, j = on.query(shapely.points(xy), predicate="within")
    np.add.at(sums, (i, kinds[j]), 0.05)
    best = sums.argmax(1)
    best[sums.max(1) == 0] = USE["shop"]
    hub = (xy[:, 0] > HUB[0]) & (xy[:, 0] < HUB[2]) & (xy[:, 1] > HUB[1]) & (xy[:, 1] < HUB[3])
    best[hub] = USE["hub"]
    return best


def buildings(T, least):
    """Every building of the city above a size in square metres."""
    lon, lat = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True).transform([-HALF, HALF], [-HALF, HALF])
    got = T.db.execute(f"select ST_AsWKB(geometry) from '{RAW}/overture/building.parquet' where bbox.xmin > {lon[0]} and bbox.xmax < {lon[1]} and bbox.ymin > {lat[0]} and bbox.ymax < {lat[1]} and ST_Area(geometry) > {least * 0.9e-10}").fetchall()
    big = shapely.transform(shapely.from_wkb(np.array([bytes(x[0]) for x in got], dtype=object)), lambda p: np.stack(T.to.transform(p[:, 0], p[:, 1]), 1) + SHIFT)
    return big[shapely.area(big) > least]


def likely(g, T, lots):
    """Which of the places that look like car parks can be some. A ploughed field has rows too, but nobody has a door there:
    a car park lies at a building and is not many times larger. Airfields only have those that the map shows."""
    big = buildings(T, 180)
    tree = shapely.STRtree(big)
    i, j = tree.query(g, predicate="dwithin", distance=60.0)
    built = np.bincount(i, weights=np.minimum(shapely.area(big[j]), 60000), minlength=len(g))
    close = np.zeros(len(g), bool)
    close[np.unique(tree.query(g, predicate="dwithin", distance=45.0)[0])] = True
    ok = close & (built * 14 > shapely.area(g))
    _, fields = T("osm/osm_areas", "id", "tags['aeroway']='aerodrome'")
    on = np.zeros(len(g), bool)
    on[np.unique(shapely.STRtree(fields).query(shapely.point_on_surface(g), predicate="within")[0])] = True
    mapped = np.zeros(len(g), bool)
    mapped[np.unique(shapely.STRtree(lots).query(g, predicate="intersects")[0])] = True
    return ok & (~on | (mapped & (shapely.area(g) < 200000)))


def main(path):
    T = Tables()
    tags, areas = T("osm/osm_areas", "tags['parking'], tags['access']", "tags['amenity']='parking'")
    flat = np.array([t[0] in (None, "surface") for t in tags])
    lots = areas[flat]
    _, aisles = T("osm/osm_roads", "id", "tags['service']='parking_aisle'")
    _, drives = T("osm/osm_roads", "id", "tags['service']='driveway'")
    ways, streets = T("osm/osm_roads", "tags['highway'], tags['service']", "tags['highway'] is not null and tags['highway'] not in ('footway','path','cycleway','steps','proposed','construction') and coalesce(tags['service'],'') not in ('parking_aisle','driveway')")
    wide = np.array([{"service": 3.0, "residential": 4.2, "unclassified": 4.5, "tertiary": 6.5, "secondary": 8.5, "primary": 9.5}.get(w[0], 7.0) for w in ways])
    streets = shapely.buffer(streets, wide, cap_style="flat")
    print(len(lots), "car parks,", len(aisles), "aisles,", len(drives), "driveways", flush=True)

    rows = from_aisles(aisles)
    owner = [-1] * len(rows)
    # Car parks that the picture shows, unless the map has their aisles; what is left of those on the map
    found = find()
    seen = np.array([f[0] for f in found], dtype=object)
    tree = shapely.STRtree(aisles)

    def bare(g):
        i, j = tree.query(g, predicate="intersects")
        known = np.bincount(i, weights=shapely.length(shapely.intersection(aisles[j], g[i])), minlength=len(g))
        return known * 14 < 0.3 * shapely.area(g)

    ok = bare(seen) & likely(seen, T, lots)
    for k in np.flatnonzero(ok):
        rows += found[k][2]
        owner += [k] * len(found[k][2])
    area = shapely.area(lots)
    i, j = shapely.STRtree(seen).query(lots, predicate="intersects")
    common = np.bincount(i, weights=shapely.area(shapely.intersection(lots[i], seen[j])), minlength=len(lots))
    rest = np.flatnonzero(bare(lots) & (area > 900) & (common < 0.35 * area))
    for k in rest:
        new = from_shape(lots[k])
        rows += new
        owner += [len(seen) + k] * len(new)
    rows, owner = np.array(rows), np.array(owner)
    shapes = np.concatenate([seen, lots])
    print((owner < 0).sum(), "rows along aisles,", ok.sum(), "car parks from the picture,", len(rest), "from the map alone", flush=True)

    picture = rasterio.open(raster("imagery/r1_2025_120.tif"))
    lonlat = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True)
    kept = []
    mid = rows[:, :2] + rows[:, 2:4] * rows[:, 4:5] / 2
    street_tree = shapely.STRtree(streets)
    inside = (mid[:, 0] > DOWNTOWN[0]) & (mid[:, 0] < DOWNTOWN[2]) & (mid[:, 1] > DOWNTOWN[1]) & (mid[:, 1] < DOWNTOWN[3])
    from rasterio.features import rasterize
    from rasterio.transform import Affine

    for by in np.arange(-HALF, HALF, BLOCK):
        for bx in np.arange(-HALF, HALF, BLOCK):
            hit = np.flatnonzero((mid[:, 0] >= bx) & (mid[:, 0] < bx + BLOCK) & (mid[:, 1] >= by) & (mid[:, 1] < by + BLOCK) & ~inside)
            if not len(hit):
                continue
            box = shapely.box(bx - 40, by - 40, bx + BLOCK + 40, by + BLOCK + 40)
            lon, lat = lonlat.transform([bx - 60, bx + BLOCK + 60], [by - 60, by + BLOCK + 60])
            got = T.db.execute(f"select ST_AsWKB(geometry) from '{RAW}/overture/building.parquet' where bbox.xmin < {lon[1]} and bbox.xmax > {lon[0]} and bbox.ymin < {lat[1]} and bbox.ymax > {lat[0]}").fetchall()
            walls = shapely.transform(shapely.from_wkb(np.array([bytes(r[0]) for r in got], dtype=object)), lambda p: np.stack(T.to.transform(p[:, 0], p[:, 1]), 1) + SHIFT) if got else np.zeros(0, object)
            free, busy, white = ground(bx - 40, by - 40, picture, np.concatenate([walls, streets[street_tree.query(box)]]))
            some = np.unique(owner[hit][owner[hit] >= 0])
            shape = rasterize([(shapes[k], n + 1) for n, k in enumerate(some)], free.shape, transform=Affine(0.8, 0, bx - 40, 0, 0.8, by - 40), fill=0, dtype="int32") if len(some) else np.zeros(free.shape, np.int32)
            hit = hit[np.argsort(owner[hit], kind="stable")]  # aisles of the map first
            own = np.where(owner[hit] >= 0, np.searchsorted(some, owner[hit]) + 1, 0) if len(some) else np.zeros(len(hit))
            out = np.zeros((120000, 2), np.int32)
            n = settle(free, shape, bx - 40, by - 40, 0.8, np.c_[rows[hit, :5], own], PITCH, DEPTH, out)
            r, k = hit[out[:n, 0]], out[:n, 1]
            q = rows[r, :2] + rows[r, 2:4] * ((k + 0.5) * PITCH)[:, None] - (bx - 40, by - 40)
            i, j = (np.clip((q[:, m] / 0.8).astype(int), 0, len(free) - 1) for m in (1, 0))
            kept.append(np.c_[r, k, np.round(busy[i, j] * 1000).astype(int), np.round(white[i, j] * 1000).astype(int)])
        print("north", by, sum(len(k) for k in kept), flush=True)
    kept = np.concatenate(kept)
    np.savez_compressed(RAW / "work" / "traffic_lots.npz", rows=rows, kept=kept)
    return publish(path, T, rows, kept, drives)


def occupied(share):
    """Which part of the stalls is taken on a busy day where a share of the ground is restless. Full rows with their aisles
    reach four fifths (counted at Poplar Plaza and on Covington Pike). The picture was taken by day, when most places are a
    fifth short of their busiest hour."""
    return float(np.clip(1.2 * max((share - 0.06) / 0.74, 0) ** 1.25, 0.01, 1))


def publish(path, T, rows, kept, drives):
    """Runs of neighbouring stalls, each with its use and how far it is to the door at both ends."""
    spot = rows[kept[:, 0], :2] + rows[kept[:, 0], 2:4] * ((kept[:, 1] + 0.5) * PITCH)[:, None]
    away = np.ones(len(kept), bool)
    for x0, y0, x1, y1 in OTHERS:
        away &= ~((spot[:, 0] > x0) & (spot[:, 0] < x1) & (spot[:, 1] > y0) & (spot[:, 1] < y1))
    # Trailers stand where a fifth of the yard is white
    kept = kept[away & (kept[:, 3] < 200)]
    order = np.lexsort((kept[:, 1], kept[:, 0]))
    kept = kept[order]
    cut = np.flatnonzero((np.diff(kept[:, 0]) != 0) | (np.diff(kept[:, 1]) != 1)) + 1
    start = np.r_[0, cut]
    n = np.diff(np.r_[start, len(kept)])
    # At most eight in a run; single stalls between bushes are rarely real
    r, k0, c, full = [], [], [], []
    for s, m in zip(start, n):
        if m < 2:
            continue
        for q in range(0, m, 8):
            r.append(kept[s, 0]), k0.append(kept[s, 1] + q), c.append(min(8, m - q))
            full.append(occupied(kept[s + q : s + q + c[-1], 2].mean() / 1000))
    r, k0, c, full = np.array(r), np.array(k0), np.array(c), np.array(full)
    u = rows[r, 2:4]
    a = rows[r, :2] + u * ((k0 + 0.5) * PITCH)[:, None]
    b = a + u * ((c - 1) * PITCH)[:, None]
    turn = rows[r, 5]

    cats = {w: (USE[k], v) for k, (v, words) in VOTES.items() for w in words.split()}
    info, where = T("overture/place", "basic_category", "basic_category in (" + ",".join(f"'{w}'" for w in cats) + ") and confidence > 0.5")
    places = shapely.get_coordinates(where)
    votes = np.array([cats[i[0]] for i in info], float)
    kinds, land = T("osm/osm_areas", "tags['landuse'], tags['amenity']", "tags['landuse'] in ('retail','commercial','industrial','residential','religious') or tags['amenity'] in ('school','hospital','university','college')")
    kinds = np.array([USE[LAND[k[1] if k[1] in LAND else k[0]]] for k in kinds])
    m = (a + b) / 2
    use = uses(m, places, votes, land, kinds)

    # The door: the nearest bigger building of the block
    big = buildings(T, 500)
    near = shapely.STRtree(big)

    def door(p):
        q = shapely.points(p)
        i = near.query_nearest(q, all_matches=False, return_distance=True)
        out = np.full(len(p), 200.0)
        out[i[0][0]] = i[1]
        return out

    da, db_ = door(a), door(b)
    # Runs that belong together: neighbours whose drivers came for the same thing
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components

    tree = shapely.STRtree(shapely.points(m))
    i, j = tree.query(shapely.points(m), predicate="dwithin", distance=32.0)
    for _ in range(3):
        voices = np.zeros((len(m), len(USES)))
        np.add.at(voices, (i, use[j]), c[j])
        use = voices.argmax(1)
    same = use[i] == use[j]
    i, j = i[same], j[same]
    _, group = connected_components(sp.coo_matrix((np.ones(len(i)), (i, j)), (len(m), len(m))), directed=False)
    # Where the picture shows no car nobody ever stands. In every square of 70 metres only as many stalls stay as a busy day
    # needs, and a fifth more, first those where cars are to be seen.
    chance = np.random.default_rng(7).random(len(m))
    stays = np.zeros(len(m), bool)
    square = np.unique(np.c_[group, np.floor(m / 70).astype(int)], axis=0, return_inverse=True)[1].ravel()
    order = np.argsort(square, kind="stable")
    for k in np.split(order, np.flatnonzero(np.diff(square[order])) + 1):
        k = k[np.argsort((da[k] + db_[k]) / 600 - full[k] + 0.25 * chance[k])]
        cars = (c[k] * full[k]).sum()
        stays[k[(np.cumsum(c[k]) - c[k] < 1.2 * cars) & (cars > 1.5)]] = True
    print(int(c.sum()), "stalls,", int(c[stays].sum()), "of them used", flush=True)
    # Those who come first stand near the door
    ra, rb = np.zeros(len(m)), np.zeros(len(m))
    order = np.flatnonzero(stays)[np.argsort(group[stays], kind="stable")]
    for k in np.split(order, np.flatnonzero(np.diff(group[order])) + 1):
        v = np.sort(np.concatenate([np.linspace(da[x], db_[x], c[x]) for x in k]))
        share = min(1.0, (c[k] * full[k]).sum() / c[k].sum())
        ra[k] = 1 - (1 - np.searchsorted(v, da[k]) / len(v)) * share
        rb[k] = 1 - (1 - np.searchsorted(v, db_[k], "right") / len(v)) * share
    a, b, c, turn, use, ra, rb = (v[stays] for v in (a, b, c, turn, use, ra, rb))

    # One or two cars at the far end of driveways
    ends = []
    for g in drives:
        q = shapely.get_coordinates(g)
        n = shapely.length(g)
        if not 9 < n < 70 or len(q) < 2:
            continue
        p1, p0 = shapely.get_coordinates(shapely.line_interpolate_point(g, [n - 3.2, n - 6.0]))
        d = p1 - p0
        l = np.hypot(*d)
        if l > 0.5:
            ends.append((*p1, *(-d / l), np.arctan2(d[0], d[1]), 2 if n > 15 else 1))
    ends = np.array(ends)
    print(len(ends), "driveways")
    out = (np.abs(ends[:, 0]) < HALF) & (np.abs(ends[:, 1]) < HALF)
    ends = ends[out]
    e2 = ends[:, :2] + ends[:, 2:4] * (5.9 * (ends[:, 5] - 1))[:, None]
    a = np.r_[a, ends[:, :2]]
    b = np.r_[b, e2]
    c = np.r_[c, ends[:, 5]].astype(int)
    turn = np.r_[turn, ends[:, 4]]
    use = np.r_[use, np.full(len(ends), USE["home"])]
    ra, rb = np.r_[ra, np.full(len(ends), 0.35)], np.r_[rb, np.full(len(ends), 0.75)]

    high = Raster("ground/r1_4m.tif", keep=60)
    ya, yb = high(a[:, 0], a[:, 1]) - 56.092, high(b[:, 0], b[:, 1]) - 56.092
    # Garages: the height is that of the deck
    D = traffic_decks.runs()
    a, b, ya, yb = np.r_[a, D[:, :2]], np.r_[b, D[:, 2:4]], np.r_[ya, D[:, 4]], np.r_[yb, D[:, 5]]
    c, turn, ra, rb = np.r_[c, D[:, 6].astype(int)], np.r_[turn, D[:, 7]], np.r_[ra, D[:, 8]], np.r_[rb, D[:, 9]]
    use = np.r_[use, uses((D[:, :2] + D[:, 2:4]) / 2, places, votes, land, kinds)]
    ok = np.isfinite(ya) & np.isfinite(yb)
    # Along a curve that keeps neighbours together, so that the differences are small
    key = np.lexsort((a[:, 0], np.floor(a[:, 1] / 256), np.floor(a[:, 0] / 2048)))
    key = key[ok[key]]
    a, b, c, turn, use, ra, rb, ya, yb = (v[key] for v in (a, b, c, turn, use, ra, rb, ya, yb))
    cols = [
        ("x", a[:, 0], 0.1), ("y", a[:, 1], 0.1), ("h", ya, 0.05),
        ("dx", b[:, 0] - a[:, 0], 0.1), ("dy", b[:, 1] - a[:, 1], 0.1), ("dh", yb - ya, 0.05),
        ("n", c, 1), ("turn", turn % (2 * np.pi - 0.012), 2 * np.pi / 256), ("use", use, 1), ("from", ra, 1 / 255), ("to", rb, 1 / 255),
    ]
    from collections import Counter

    print({USES[k]: int(v) for k, v in sorted(Counter(np.repeat(use, c)).items())}, "together", int(c.sum()), "in", len(c), "runs")
    kerbs = traffic_kerbs.places()
    write_columns(path, dict(uses=USES, kerbs=len(kerbs[0][1])), cols + kerbs)
