"""Car parks that no map shows, found in the aerial picture.

Most of the car parks of the city are missing from OpenStreetMap. What is left of the pavement once streets, buildings,
railways, runways and sports grounds are taken away, and is wide enough for two rows and an aisle, is one of them, or a yard.
Where vehicles stand the picture is restless: that says how much a car park is used, which way its rows run and where the
aisles between them are.
"""
import pickle

import numpy as np
import rasterio
import shapely
from rasterio.features import rasterize, shapes
from rasterio.transform import Affine
from rasterio.windows import from_bounds
from scipy.ndimage import distance_transform_edt, find_objects, label, uniform_filter

from common import RAW
from roads.source import raster
from traffic_lots import BLOCK, DEPTH, DOWNTOWN, HALF, Tables

CELL = 1.2
EDGE = 60.0
#: Half the width of the narrowest car park: a row, an aisle
NARROW = 5.4
LEAST = 700.0

#: Paved, but nobody parks there
NEVER = (
    "tags['aeroway'] in ('apron','runway','taxiway','helipad','hangar') or tags['leisure'] in ('pitch','swimming_pool','playground','track','stadium','water_park') or tags['natural'] in ('water','wetland','sand') "
    "or tags['landuse'] in ('quarry','landfill','railway','cemetery','basin','reservoir','farmland','port') or tags['power'] in ('substation','plant') or tags['man_made'] in ('wastewater_plant','water_works','storage_tank') or tags['railway'] is not null or tags['amenity']='grave_yard'"
)


def pavement(px):
    """Grey without a leaf: asphalt and concrete, neither the darkest water nor the whitest roof."""
    red, green, blue, near = px.astype(np.float32)
    leaf = (near - red) / np.maximum(near + red, 1)
    warm = (red - blue) / np.maximum(red + blue, 1)
    light = (red + green + blue) / 3
    return (leaf < 0.07) & (leaf > -0.45) & (warm < 0.13) & (warm > -0.16) & (light > 34) & (light < 214)


def restless(px):
    """How much neighbouring pixels differ, against the light around: cars on asphalt, not asphalt alone."""
    g = px[:3].mean(0).astype(np.float32)
    mean = uniform_filter(g, 5)
    return np.sqrt(np.maximum(uniform_filter(g * g, 5) - mean * mean, 0)) / np.maximum(mean, 20)


def rows_of(g, x, y, alive):
    """Rows of stalls in one car park. `x`, `y`, `alive`: its pixels in metres and whether each is restless.

    Two rows and the aisle between them repeat every 17 to 20 metres. The direction, the period and the place that put the
    restless pixels into rows and the quiet ones into aisles are taken; an empty car park gets rows along its longest side.
    """
    c = shapely.get_coordinates(shapely.simplify(g, 3.0).exterior)
    d = np.diff(c, axis=0)
    n = np.hypot(*d.T)
    t = np.arctan2(d[:, 1], d[:, 0]) % np.pi
    turn = lambda q: np.abs((t - q + np.pi / 2) % np.pi - np.pi / 2)
    side = t[int(np.argmax([(n * (turn(q) < 0.09)).sum() for q in t]))]
    mean = alive.mean()
    best = None
    for k, th in enumerate((side, side + np.pi / 2)):
        v = np.array([-np.sin(th), np.cos(th)])
        p = x * v[0] + y * v[1]
        low = p.min()
        b = ((p - low) / 0.6).astype(int)
        many = np.bincount(b).astype(float)
        sums = np.bincount(b, weights=alive - mean)
        at = (np.arange(len(many)) + 0.5) * 0.6
        for period in np.arange(17.2, 20.0, 0.3):
            aisle = period - 2 * DEPTH
            phase = np.arange(0, period, 0.6)
            off = np.abs((at[:, None] - phase + period / 2) % period - period / 2)  # metres from the middle of an aisle
            row = (off > aisle / 2).astype(float)
            share = (many[:, None] * row).sum(0) / many.sum()
            score = (sums[:, None] * (row - share)).sum(0) / np.sqrt(np.maximum(share * (1 - share), 0.04)) / many.sum()
            j = int(np.argmax(score))
            # Without a clear answer the longest side has the better case
            worth = score[j] + (0.012 if k == 0 else 0.0)
            if best is None or worth > best[0]:
                best = (worth, th, low + phase[j], period, score[j])
    _, th, first, period, sure = best
    u, v = np.array([np.cos(th), np.sin(th)]), np.array([-np.sin(th), np.cos(th)])
    aisle = period - 2 * DEPTH
    q = c @ np.stack([u, v], 1)
    (x0, y0), (x1, y1) = q.min(0), q.max(0)
    if sure < 0.03:
        # Nothing to go by: a row along the edge, then the aisle
        first = y0 + 0.6 + DEPTH + aisle / 2
    out = []
    for k in range(int(np.floor((y0 - first) / period)) - 1, int(np.ceil((y1 - first) / period)) + 2):
        for m in (1.0, -1.0):
            y_ = first + k * period + m * (aisle + DEPTH) / 2
            if y0 < y_ < y1:
                out.append((*(u * (x0 + 0.6) + v * y_), *u, x1 - x0 - 1.2, np.arctan2(v[0] * m, v[1] * m)))
    return out, float(sure)


def block(px, solid, keep_out, x0, y0):
    """The car parks in one square: shape, share that is restless, rows of stalls, how sure the rows are."""
    n, m = px.shape[1:]
    at = Affine(CELL, 0, x0, 0, CELL, y0)
    free = uniform_filter(pavement(px).astype(np.float32), 3) > 0.45
    for g in (solid, keep_out):
        if len(g):
            free &= rasterize([(x, 1) for x in g], (n, m), transform=at, fill=0, dtype="uint8") == 0
    # Only what is wide enough, with its corners
    core = distance_transform_edt(free) * CELL > NARROW
    grown = free & (distance_transform_edt(~core) * CELL < NARROW + 1.5)
    marks, count = label(grown)
    if not count:
        return []
    size = np.bincount(marks.ravel(), minlength=count + 1) * CELL * CELL
    alive = (restless(px) > 0.085).astype(np.float32)
    big = size > LEAST
    big[0] = False
    where = find_objects(marks)
    out = []
    for g, k in shapes(marks.astype(np.int32), mask=big[marks], transform=at, connectivity=4):
        p, k = shapely.geometry.shape(g), int(k)
        if p.area < LEAST * 0.6:
            continue
        w = where[k - 1]
        i, j = np.nonzero(marks[w] == k)
        i, j = i + w[0].start, j + w[1].start
        a = alive[i, j]
        rows, sure = rows_of(p, x0 + (j + 0.5) * CELL, y0 + (i + 0.5) * CELL, a)
        out.append((shapely.simplify(p, 1.0), float(a.mean()), rows, sure))
    return out


def find():
    """All of them outside downtown, kept between runs."""
    path = RAW / "work" / "traffic_paving.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    import pyproj

    from common import LOCAL_CRS
    from roads.source import SHIFT

    T = Tables()
    _, never = T("osm/osm_areas", "id", NEVER)
    ways, lines = T("osm/osm_roads", "tags['highway'], tags['service'], tags['railway'], tags['aeroway']", "(tags['highway'] is not null and tags['highway'] not in ('footway','path','cycleway','steps','proposed','construction')) or tags['railway'] is not null or tags['aeroway'] is not null")
    wide = {"service": 3.2, "residential": 5.0, "unclassified": 5.5, "tertiary": 7.5, "secondary": 10.0, "primary": 11.5, "trunk": 14.0, "motorway": 18.0, "motorway_link": 8.0}
    # Aisles and driveways lie inside car parks: they do not cut them
    use = np.array([not (w[1] in ("parking_aisle", "driveway", "drive-through") or (w[0] == "service" and w[1] is None)) for w in ways])
    half = np.array([7.0 if w[2] else 45.0 if w[3] else wide.get(w[0], 8.0) for w in ways])
    lines = shapely.buffer(lines[use], half[use], cap_style="flat")
    tree, away = shapely.STRtree(lines), shapely.STRtree(never)
    back = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True)
    picture = rasterio.open(raster("imagery/r1_2025_120.tif"))
    found = []
    n = int(round((BLOCK + 2 * EDGE) / CELL))
    for by in np.arange(-HALF, HALF, BLOCK):
        for bx in np.arange(-HALF, HALF, BLOCK):
            x0, y0 = bx - EDGE, by - EDGE
            x1, y1 = x0 + n * CELL, y0 + n * CELL
            box = shapely.box(x0, y0, x1, y1)
            px = picture.read([1, 2, 3, 4], window=from_bounds(x0, y0, x1, y1, picture.transform), out_shape=(4, n, n), boundless=True, fill_value=0)[:, ::-1]
            if px.max() == 0:
                continue
            lon, lat = back.transform([x0, x1], [y0, y1])
            got = T.db.execute(f"select ST_AsWKB(geometry) from '{RAW}/overture/building.parquet' where bbox.xmin < {lon[1]} and bbox.xmax > {lon[0]} and bbox.ymin < {lat[1]} and bbox.ymax > {lat[0]}").fetchall()
            walls = shapely.transform(shapely.from_wkb(np.array([bytes(r[0]) for r in got], dtype=object)), lambda p: np.stack(T.to.transform(p[:, 0], p[:, 1]), 1) + SHIFT) if got else np.zeros(0, object)
            # Tall roofs lean in the picture, low ones a metre at most
            solid = np.concatenate([shapely.buffer(walls, 1.2, cap_style="flat") if len(walls) else walls, lines[tree.query(box)]])
            for g, *what in block(px, solid, never[away.query(box)], x0, y0):
                c = g.centroid
                # Each belongs to the square its middle lies in
                if bx <= c.x < bx + BLOCK and by <= c.y < by + BLOCK and not (DOWNTOWN[0] < c.x < DOWNTOWN[2] and DOWNTOWN[1] < c.y < DOWNTOWN[3]):
                    found.append((g, *what))
        print("north", by, len(found), "car parks and yards", flush=True)
    path.write_bytes(pickle.dumps(found, protocol=4))
    return found
