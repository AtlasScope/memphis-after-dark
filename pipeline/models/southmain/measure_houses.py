"""Reads the detached houses of South Bluffs out of the 2017 lidar: python pipeline/models/southmain/measure_houses.py

Writes houses.json, which bluffs.py draws. Every house is laid out in its own axes on a half-metre grid and covered with a few
rectangles, first the two-storey parts, then the low ones; each rectangle gets the roof (flat, gable or hip) and the heights
of eaves and ridge that fit the survey best. The street side is the one that looks at the nearest named street. Roof colours
are those of the aerial survey of 2025.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.compute as pc
import pyarrow.parquet as pq
import pyproj
import rasterio
import shapely
from rasterio.windows import from_bounds
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import LOCAL_CRS, RAW, to_local  # noqa: E402

HERE = Path(__file__).resolve().parent
BOX = (-664, -1562, -80, -890)
MOVE = (0.65, -0.55)
CELL = 0.5
HIGH = 5.0  # metres: a roof above this covers two storeys
NOT_HOUSES = ("871a", "ba4c", "5158", "3739", "8aee", "25c2", "f44b", "f8ad", "4d8f", "7de2", "57f8")
# Newer than the survey: the outline of the map, or one read off the aerial picture, with heights that suit the neighbours.
NEW = {"fd34": (8.9, 8.9, "flat"), "ee2e": (8.3, 10.1, "hip"), "91a7": (8.3, 9.9, "hip"), "abfe": (7.0, 9.6, "hip")}
DRAWN = {"abfe": [(-147.6, -936.4), (-137.4, -920.6), (-110.2, -936.6), (-128.4, -955.5), (-139.2, -951.4)]}

# Roofs that the search below took for one: read from the survey by hand.
READ = {"22b1f7f9": [dict(at=[-6.4, -8.0, 6.9, 6.0], eaves=8.5, ridge=13.2, kind="gable", along="u"), dict(at=[-14.5, -9.2, -6.3, 5.5], eaves=10.9, ridge=13.6, kind="gable", along="v"),
                     dict(at=[0.3, -6.6, 13.2, 4.6], eaves=5.3, ridge=9.8, kind="gable", along="v")]}


def table(name, columns, box, struct=True):
    """Rows of a parquet file whose bounds touch the box, with outlines in local metres."""
    lo, la = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True).transform([box[0], box[2]], [box[1], box[3]])
    t = pq.read_table(RAW / name, columns=[*columns, "geometry", *(["bbox"] if struct else ["xmin", "ymin", "xmax", "ymax"])])
    side = (lambda k: pc.struct_field(t["bbox"].combine_chunks(), k)) if struct else (lambda k: t[k])
    keep = pc.and_(pc.and_(pc.greater(side("xmax"), lo[0]), pc.less(side("xmin"), lo[1])), pc.and_(pc.greater(side("ymax"), la[0]), pc.less(side("ymin"), la[1])))
    t = t.filter(keep)
    g = shapely.transform(shapely.from_wkb(t["geometry"].to_numpy(zero_copy_only=False)), lambda c: np.stack(to_local(c[:, 0], c[:, 1]), 1) + MOVE)
    return t.select(columns).to_pylist(), g


class Raster:
    """A window of a raster that can be read at any place."""

    def __init__(self, path, box, bands=1):
        with rasterio.open(RAW / path) as f:
            w = from_bounds(*box, f.transform).round_offsets().round_lengths()
            self.z, self.t = f.read(list(range(1, bands + 1)), window=w), f.window_transform(w)

    def at(self, e, n):
        c, r = ~self.t * (e, n)
        return self.z[:, np.clip(r.astype(int), 0, self.z.shape[1] - 1), np.clip(c.astype(int), 0, self.z.shape[2] - 1)]


def direction(ring):
    """Main direction of the walls, degrees from east, between -45 and 45."""
    d = np.diff(ring, axis=0)
    w = np.hypot(*d.T)
    return float(np.degrees(np.angle(np.sum(w * np.exp(4j * np.arctan2(d[:, 1], d[:, 0])))) / 4))


def cover(want, cost):
    """The rectangle that holds most wanted cells after paying for the others: first and last cell each way, or None."""
    total = lambda a: np.pad(np.cumsum(np.cumsum(a, 0), 1), ((1, 0), (1, 0)))
    good = total(want - cost)
    n, m = want.shape
    best, small = (0, None), np.subtract.outer(np.arange(m + 1), np.arange(m + 1)).T < 4
    for i in range(n):
        for k in range(i + 4, n + 1):
            s = good[k] - good[i]
            s = s[None, :] - s[:, None]
            s[small] = 0
            j = np.unravel_index(np.argmax(s), s.shape)
            if s[j] > best[0]:
                best = (s[j], (i, int(j[0]), k, int(j[1])))
    return best


KINDS = (("gable", "u"), ("gable", "v"), ("hip", ""), ("flat", ""))


def rising(q, kind, along, u, v):
    """How far up its roof every point of a rectangle lies: 0 at the eaves, 1 at the ridge."""
    a, b = 1 - np.abs(u - (q[0] + q[2]) / 2) / ((q[2] - q[0]) / 2), 1 - np.abs(v - (q[1] + q[3]) / 2) / ((q[3] - q[1]) / 2)
    if kind == "flat":
        return a * 0
    if kind == "gable":
        return b if along == "u" else a
    half = min(q[2] - q[0], q[3] - q[1]) / 2
    return np.clip(np.minimum(a * (q[2] - q[0]), b * (q[3] - q[1])) / 2 / half, 0, 1)


def fit(q, kind, along, u, v, h):
    """Heights of eaves and ridge that suit the survey, chimneys and branches left out."""
    t, ok = rising(q, kind, along, u, v), np.ones(len(h), bool)
    for _ in range(4):
        if kind == "flat":
            lo = hi = float(np.median(h[ok]))
        else:
            lo, hi = np.linalg.lstsq(np.stack([1 - t[ok], t[ok]], 1), h[ok], rcond=None)[0]
        e = np.abs(lo + (hi - lo) * t - h)
        ok = e <= max(np.percentile(e, 82), 0.15)
    return float(lo), float(hi)


def rebuild(us, vs, h, known, free, most=6):
    """Rectangles with simple roofs, one after the other, each the one that brings the model closest to the survey.

    known: cells of roofs in the survey. free: cells nobody has seen (under trees), which a rectangle may cover at little cost.
    """
    u, v = np.meshgrid(us, vs, indexing="ij")
    model = np.full(h.shape, 0.0)
    cost = np.where(known, 0.0, np.where(free, 0.25, 2.2))
    miss = lambda m: float(np.minimum(np.abs(m - h), 2.5)[known].sum())
    tall, parts, now = known & (h > HIGH), [], miss(model)
    for _ in range(most):
        bad = known & (np.abs(model - h) > 0.7)
        # A high roof must not reach over low rooms; a low one may run on under the house.
        score, cell = max((cover((bad & tall) * 1.0, cost + 1.2 * (known & ~tall) + 0.15 * (known & ~bad)), cover((bad & known & ~tall) * 1.0, cost + 0.6 * tall)), key=lambda x: x[0])
        if cell is None or score * CELL**2 < 5.0:
            break
        best = (now, None)
        i0, j0, i1, j1 = cell
        n, m = h.shape
        for grow in np.ndindex(3, 3, 3, 3) if parts else [(0, 0, 0, 0)]:
            i, j, k, l = max(i0 - 4 * grow[0], 0), max(j0 - 4 * grow[1], 0), min(i1 + 4 * grow[2], n), min(j1 + 4 * grow[3], m)
            if cost[i:k, j:l].mean() > cost[i0:i1, j0:j1].mean() + 0.1 or (i1 - i0) * (j1 - j0) < 0.45 * (k - i) * (l - j):
                continue
            q = (us[i] - CELL / 2, vs[j] - CELL / 2, us[k - 1] + CELL / 2, vs[l - 1] + CELL / 2)
            at = np.zeros(h.shape, bool)
            at[i:k, j:l] = True
            own = at & bad
            if own.sum() < 16:
                continue
            half = min(q[2] - q[0], q[3] - q[1]) / 2
            for kind, along in KINDS:
                lo, hi = fit(q, kind, along, u[own], v[own], h[own])
                across = half if kind == "hip" else (q[3] - q[1]) / 2 if along == "u" else (q[2] - q[0]) / 2
                if kind != "flat" and not 0.15 < (hi - lo) / across < 1.5:
                    continue
                new = np.where(at, np.maximum(model, lo + (hi - lo) * rising(q, kind, along, u, v)), model)
                e = miss(new) + (0 if kind == "flat" else 6) + 0.02 * (k - i) * (l - j)
                if e < best[0]:
                    best = (e, (q, kind, along or ("u" if q[2] - q[0] > q[3] - q[1] else "v"), lo, hi, new))
        if best[1] is None or best[0] > now - 12:
            break
        q, kind, along, lo, hi, model = best[1]
        now = miss(model)
        parts.append(dict(at=[round(float(x), 2) for x in q], eaves=round(lo, 2), ridge=round(hi, 2), kind=kind, along=along))
    return parts, float(np.median(np.abs(model - h)[known]))


def main():
    rows, shapes = table("overture/building.parquet", ["id"], BOX)
    pad = (BOX[0] - 40, BOX[1] - 40, BOX[2] + 40, BOX[3] + 40)
    dsm, dtm, kind = (Raster(f"lidar/r0_{n}_050.tif", pad) for n in ("dsm", "dtm", "class"))
    photo = Raster("imagery/r0_albedo.tif", pad, 3)
    streets = [g for r, g in zip(*table("osm/osm_roads.parquet", ["tags"], pad, False)) if dict(r["tags"]).get("name") and dict(r["tags"]).get("highway") in ("residential", "tertiary", "secondary", "unclassified", "living_street")]
    streets = shapely.union_all(streets)
    house = {}
    for r, g in zip(rows, shapes):
        g = max(g.geoms, key=lambda x: x.area) if g.geom_type == "MultiPolygon" else g
        c, i = g.centroid, r["id"][:8]
        k = i[:4]
        if k in DRAWN:
            g = shapely.Polygon(DRAWN[k])
        west = c.x < np.interp(c.y, [-1562, -1165, -1150, -870], [-252, -252, -232, -60])
        if west and BOX[0] < c.x and BOX[1] < c.y < BOX[3] and 60 < g.area < 640 and not i.startswith(NOT_HOUSES):
            house[i] = g
    out = []
    for i, g in house.items():
        new = NEW.get(i[:4])
        c = g.centroid
        turn = direction(np.asarray(g.exterior.coords))
        cs, sn = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        local = shapely.transform(g, lambda q: np.stack([(q[:, 0] - c.x) * cs + (q[:, 1] - c.y) * sn, -(q[:, 0] - c.x) * sn + (q[:, 1] - c.y) * cs], 1))
        u0, v0, u1, v1 = np.floor(np.array(local.bounds) / CELL - 3) * CELL
        us, vs = np.arange(u0, u1 + 5 * CELL, CELL) + CELL / 2, np.arange(v0, v1 + 5 * CELL, CELL) + CELL / 2
        u, v = np.meshgrid(us, vs, indexing="ij")
        e, n = c.x + u * cs - v * sn, c.y + u * sn + v * cs
        ring = shapely.contains_xy(local.buffer(7).difference(local.buffer(1.5)), u, v)
        low = dtm.at(e, n)[0]
        ground = float(np.median(low[ring & (low > -100)]))
        h = ndimage.median_filter(dsm.at(e, n)[0], 3) - ground
        inside = shapely.contains_xy(local.buffer(1.0), u, v)
        others = [q for j, q in house.items() if j != i and q.distance(g) < 4]
        for q in others:
            inside &= ~shapely.contains_xy(q.buffer(0.1), e, n) | shapely.contains_xy(g, e, n)
        parts, miss = [], None
        if new:
            q = [round(float(x), 2) for x in shapely.box(*local.bounds).buffer(-0.1).bounds]
            parts.append(dict(at=q, eaves=new[0], ridge=new[1], kind=new[2], along="u" if q[2] - q[0] > q[3] - q[1] else "v"))
        else:
            tree = kind.at(e, n)[0] == 5
            known = ndimage.binary_opening(inside & (h > 2.1) & ~tree, np.ones((3, 3)))
            parts, miss = (READ[i[:8]], None) if i[:8] in READ else rebuild(us, vs, h, known, inside & tree)
        if not parts:
            print("nothing left of", i)
            continue
        a, b, c1, d = parts[0]["at"]
        sides = {"s": ((a + c1) / 2, b, 0, -1), "e": (c1, (b + d) / 2, 1, 0), "n": ((a + c1) / 2, d, 0, 1), "w": (a, (b + d) / 2, -1, 0)}
        back = lambda x, y: shapely.Point(c.x + x * cs - y * sn, c.y + x * sn + y * cs)  # noqa: B023
        far = {s: streets.distance(back(x + 7 * p, y + 7 * q)) for s, (x, y, p, q) in sides.items()}
        keep = shapely.contains_xy(local.buffer(-1.0), u, v)
        out.append(dict(id=i, e=round(c.x, 2), n=round(c.y, 2), turn=round(turn, 2), ground=round(ground, 2), street=min(far, key=far.get), away=round(streets.distance(c), 1),
                        roof=[int(x) for x in np.median(photo.at(e[keep], n[keep]), 1)], miss=miss and round(miss, 2), parts=parts))
    out.sort(key=lambda r: r["id"])
    (HERE / "houses.json").write_text("[\n" + ",\n".join(json.dumps(r, separators=(",", ":")) for r in out) + "\n]\n")
    p = [p for r in out for p in r["parts"]]
    miss = [r["miss"] for r in out if r["miss"] is not None]
    print(len(out), "houses,", len(p), "parts;", {k: sum(x["kind"] == k for x in p) for k in ("hip", "gable", "flat")}, "miss, median and 90%:", np.percentile(miss, [50, 90]).round(2))


if __name__ == "__main__":
    main()
