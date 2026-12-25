"""Places at the kerbs of downtown where cars stand, although no map says so.

The street network knows how wide each street is and where its lanes run. Where more than a car's width is left between the
last lane and the kerb, the aerial picture of 2025 (0.3 m) tells whether people park there: cars differ from the asphalt
beside them. A block where none is seen stays empty.
"""
import json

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
    out = []
    for s in np.flatnonzero(near & N.is_class(*CLASSES) & (N.length > 20)):
        for side, room in ((-1, left[s] + c["street.left"][s]), (1, c["street.right"][s] - right[s])):
            if room < ROOM or room > 6.5:
                continue
            edge = -c["street.left"][s] if side < 0 else c["street.right"][s]
            o = edge - side * 1.22
            lo, hi = begin[s] + 5.5, N.length[s] - end[s] - 5.5
            n = int((hi - lo) / EACH)
            if n < 1:
                continue
            at = (lo + hi - n * EACH) / 2 + (np.arange(n) + 0.5) * EACH
            m, d = N.at(np.full(n, s), at / N.length[s])
            across = np.c_[d[:, 1], -d[:, 0]]
            slope = np.interp(at, N.along[N.point[s] : N.point[s + 1]] - N.along[N.point[s]], (c["point.left" if side < 0 else "point.right"][N.point[s] : N.point[s + 1]] - 128) / 200)
            # Cars stand as the lane beside them drives
            against = back[s, 1] > 0 and (back[s, 0] == 0 or side < 0)
            beside = (left[s] + 1.6) if side < 0 else (right[s] - 1.6)
            for k in range(n):
                xy = m[k, :2] + across[k] * o
                out.append((*xy, *(d[k] * (-1 if against else 1)), m[k, 2] + abs(o) * slope[k], s, side, *(m[k, :2] + across[k] * beside)))
    return np.array(out)


def free(P):
    """Leaves out what the street builder has already, bus stops and corners of other streets."""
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
    return P[~bad]


def looks(P):
    """How much each place differs from the asphalt of the lane beside it, 0 to 1, and how green it is."""
    out = np.zeros((len(P), 2))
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
                x, y, dx, dy, *_, bx, by = P[k]
                car, lane = at(x, y, dx, dy, 2.4, 0.9), at(bx, by, dx, dy, 5.0, 0.6)
                base = np.median(lane[:3].reshape(3, -1), 1)
                off = np.abs(car[:3] - base[:, None, None]).max(0)
                out[k] = (off > 30).mean(), ((car[3] - car[0]) / np.maximum(car[3] + car[0], 1) > 0.18).mean()
    return out
