"""Places at the kerbs of downtown where cars stand, although no map says so.

The street network knows how wide each street is and where its lanes run. Where more than a car's width is left between the
last lane and the kerb, the aerial picture of 2025 (0.3 m) tells whether people park there: cars differ from the asphalt
beside them. A block where none is seen stays empty.
"""
import json

import duckdb
import numpy as np
import pyproj
import rasterio
import rasterio.windows
import shapely

from common import LOCAL_CRS, OUT, RAW
from roads.source import SHIFT, raster
from traffic_net import columns, net

EACH = 6.7  # metres of kerb for one car, 22 feet
ROOM = 2.05  # least width beside the lanes
#: Parking is forbidden there, or cars that wait at lights would be taken for parked ones
NOT = ("Riverside Drive", "South Danny Thomas Boulevard", "North Danny Thomas Boulevard", "Union Avenue", "Jack Carley Causeway", "Dacus Lake Road")
CLASSES = ("primary", "secondary", "tertiary", "unclassified", "residential", "living_street", "primary_link", "secondary_link")


def candidates():
    """Middle of each place, its direction, height, street, side and the picture of the lane beside it."""
    N = net()
    c = N.c
    middle, width = c["lane.middle"], c["lane.width"]
    left, right = np.full(N.streets, 99.0), np.full(N.streets, -99.0)
    for o in (c["lane.start"], middle, c["lane.end"]):
        np.minimum.at(left, N.street, o - width / 2)
        np.maximum.at(right, N.street, o + width / 2)
    begin, end = np.zeros(N.streets), np.zeros(N.streets)
    np.maximum.at(begin, N.street, c["lane.first"])
    np.maximum.at(end, N.street, c["lane.last"])
    back = np.zeros((N.streets, 2), int)
    np.add.at(back, (N.street, (N.back > 0).astype(int)), 1)
    p, q = N.xyz[N.point[:-1]], N.xyz[N.point[1:] - 1]
    near = (np.minimum(p, q)[:, 0] > -3300) & (np.maximum(p, q)[:, 0] < 2800) & (np.minimum(p, q)[:, 1] > -4300) & (np.maximum(p, q)[:, 1] < 3300)
    # Streets are cut into pieces; only where others join them does the kerb stay free
    a, b = c["street.from"].astype(int), c["street.to"].astype(int)
    corner = np.bincount(np.r_[a, b]) > 2
    out = []
    for s in np.flatnonzero(near & N.is_class(*CLASSES) & (N.length > EACH)):
        for side, room in ((-1, left[s] + c["street.left"][s]), (1, c["street.right"][s] - right[s])):
            if room < ROOM or room > 6.5:
                continue
            edge = -c["street.left"][s] if side < 0 else c["street.right"][s]
            o = edge - side * 1.22
            lo, hi = begin[s] + 5.5 * corner[a[s]], N.length[s] - end[s] - 5.5 * corner[b[s]]
            n = int((hi - lo) / EACH)
            if n < 1:
                continue
            at = (lo + hi - n * EACH) / 2 + (np.arange(n) + 0.5) * EACH
            m, d = N.at(np.full(n, s), at / N.length[s])
            across = np.c_[d[:, 1], -d[:, 0]]
            up, down = (N.at(np.full(n, s), np.clip((at + o_) / N.length[s], 0, 1))[0][:, 2] for o_ in (2.5, -2.5))
            slope = np.interp(at, N.along[N.point[s] : N.point[s + 1]] - N.along[N.point[s]], (c["point.left" if side < 0 else "point.right"][N.point[s] : N.point[s + 1]] - 128) / 200)
            # Cars stand as the lane beside them drives
            against = back[s, 1] > 0 and (back[s, 0] == 0 or side < 0)
            beside = (left[s] + 1.6) if side < 0 else (right[s] - 1.6)
            for k in range(n):
                xy = m[k, :2] + across[k] * o
                way = -1 if against else 1
                out.append((*xy, *(d[k] * way), m[k, 2] + abs(o) * slope[k], s, side, *(m[k, :2] + across[k] * beside), (up[k] - down[k]) / 5 * way))
    return np.array(out)


def free(P):
    """Leaves out what the street builder has already, bus stops, railways, streets without houses and those without parking."""
    N = net()
    _, c = columns(OUT / "roads" / "parking.bin")
    known = [np.c_[c["kerb.x"], c["kerb.y"]], np.c_[c["bay.x"], c["bay.y"]]]
    for a, b, n in zip(np.c_[c["row.ax"], c["row.ay"]], np.c_[c["row.bx"], c["row.by"]], c["row.stalls"].astype(int)):
        known.append(a + (b - a) * ((np.arange(n) + 0.5) / n)[:, None])
    taken = shapely.STRtree(shapely.points(np.concatenate(known)))
    to = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    stops = json.loads((RAW / "transit" / "mata_schedule.json").read_text())["stops"]
    stops = np.array([[s["lon"], s["lat"]] for s in (stops.values() if isinstance(stops, dict) else stops)])
    halts = shapely.STRtree(shapely.points(np.stack(to.transform(*stops.T), 1) + SHIFT))
    q = shapely.points(P[:, :2])
    bad = np.zeros(len(P), bool)
    bad[taken.query(q, predicate="dwithin", distance=4.6)[0]] = True
    bad[halts.query(q, predicate="dwithin", distance=13.0)[0]] = True
    # Cars stand right beside the trolley, but not beside trains
    trams = [shapely.LineString(np.array(t["xy"]) + SHIFT) for t in json.loads((RAW / "transit" / "trolley_paths.json").read_text())["lines"].values()]
    rails = shapely.points(np.c_[N.c["rail.x"], N.c["rail.y"]])
    tram = np.zeros(len(rails), bool)
    tram[shapely.STRtree(rails).query(trams, predicate="dwithin", distance=3.0)[1]] = True
    bad[shapely.STRtree(rails[~tram]).query(q, predicate="dwithin", distance=11.0)[0]] = True
    bad[shapely.STRtree(trams).query(q, predicate="dwithin", distance=2.6)[0]] = True
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial")
    houses = con.execute("""select xmin, ymin, xmax, ymax from (select bbox.xmin, bbox.ymin, bbox.xmax, bbox.ymax from read_parquet(?))
        where xmin > -90.11 and xmax < -90.02 and ymin > 35.10 and ymax < 35.18""", [str(RAW / "overture" / "building.parquet")]).fetchnumpy()
    x, y = to.transform(np.r_[houses["xmin"], houses["xmax"]], np.r_[houses["ymin"], houses["ymax"]])
    k = len(houses["xmin"])
    houses = shapely.STRtree(shapely.box(x[:k] + SHIFT[0], y[:k] + SHIFT[1], x[k:] + SHIFT[0], y[k:] + SHIFT[1]))
    lived = np.zeros(len(P), bool)
    lived[houses.query(q, predicate="dwithin", distance=40.0)[0]] = True
    names = np.array([N.names[k] if k < len(N.names) else "" for k in N.name[P[:, 5].astype(int)]])
    return P[lived & ~bad & ~np.isin(names, NOT)]


def looks(P):
    """What the picture shows at each place: 1 a car, 0 bare asphalt, -1 a tree or a leaning roof that hides it."""
    out = np.zeros(len(P))
    with rasterio.open(raster("imagery/r0_2025_030.tif")) as f:
        size, edge = 512, 40
        i, j = ~f.transform * (P[:, 0], P[:, 1])
        tile = np.floor(j / size).astype(int) * 1000 + np.floor(i / size).astype(int)
        # Tile by tile, because every single read would unpack the whole tile again
        for q in np.unique(tile):
            row, col = divmod(q, 1000)
            top, left = max(row * size - edge, 0), max(col * size - edge, 0)
            w = rasterio.windows.Window(left, top, min(size + 2 * edge, f.width - left), min(size + 2 * edge, f.height - top))
            px = f.read([1, 2, 3, 4], window=w).astype(np.float32)
            back = ~f.window_transform(w)

            def at(cx, cy, dx, dy, along, wide):
                a, b = np.meshgrid(np.arange(-along, along + 0.01, 0.3), np.arange(-wide, wide + 0.01, 0.3))
                u, v = back * (cx + dx * a + dy * b, cy + dy * a - dx * b)
                return px[:, np.clip(v.astype(int), 0, px.shape[1] - 1), np.clip(u.astype(int), 0, px.shape[2] - 1)]

            for k in np.flatnonzero(tile == q):
                x, y, dx, dy, *_, bx, by, _ = P[k]
                car, lane = at(x, y, dx, dy, 2.4, 0.75), at(bx, by, dx, dy, 5.0, 0.6)
                green = ((car[3] - car[0]) / np.maximum(car[3] + car[0], 1) > 0.12).mean()
                off = (np.abs(car[:3] - np.median(lane[:3].reshape(3, -1), 1)[:, None, None]).max(0) > 30).mean()
                # Bonnet, glass and roof follow each other along the street; kerbs, lines and shadows run along with it
                steps = np.abs(np.diff(car[:3].mean(0), axis=1)).mean()
                out[k] = -1 if green > 0.3 else 1 if steps > 9.5 and off > 0.25 else -1 if off > 0.8 else 0
    return out


def used(P, seen):
    """Which of the places people use, and in which order they fill: 0 is taken first."""
    rng = np.random.default_rng(11)
    keep, rank = np.zeros(len(P), bool), np.zeros(len(P))
    order = np.lexsort((P[:, 6], P[:, 5]))
    for k in np.split(order, np.flatnonzero((np.diff(P[order, 5]) != 0) | (np.diff(P[order, 6]) != 0)) + 1):
        clear, cars = (seen[k] >= 0).sum(), (seen[k] == 1).sum()
        # Three quarters are taken around noon, when the picture was made. A block without a single car stays empty,
        # unless trees and roofs hide it.
        share = min(cars / clear / 0.75, 1) if clear > 2 else 0.4 if clear + cars == 0 else 0.5
        if share <= 0:
            continue
        x = rng.random(len(k)) - (seen[k] == 1) * 1.0
        n = int(np.ceil(share * len(k)))
        first = k[np.argsort(x)][:n]
        keep[first] = True
        rank[first] = (np.arange(n) + rng.random(n)) / n
    return keep, rank


def places():
    """Columns for public/data/traffic/lots.bin: where, how high, which way the car looks, how steep the street is, and its rank."""
    P = free(candidates())
    # Pieces of the same street are short, so that places may come too close to each other
    seen = looks(P)
    keep, rank = used(P, seen)
    print(len(P), "places at kerbs,", int((seen == 1).sum()), "with a car in the picture,", int((seen < 0).sum()), "hidden,", int(keep.sum()), "kept")
    P, rank = P[keep], rank[keep]
    N = net()
    # Neighbours together, so that the differences are small
    order = np.lexsort((P[:, 1], np.floor(P[:, 0] / 64), np.floor(P[:, 1] / 512)))
    P, rank = P[order], rank[order]
    return [
        ("kerb.x", P[:, 0], 0.1), ("kerb.y", P[:, 1], 0.1), ("kerb.h", P[:, 4], 0.02),
        ("kerb.turn", np.arctan2(P[:, 2], P[:, 3]) % (2 * np.pi - 0.012), 2 * np.pi / 512), ("kerb.slope", P[:, 9], 0.01), ("kerb.far", rank, 1 / 255),
    ]
