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


def level(t, h, kind):
    """As fit(), but quick: a line through the heights h over the way up the roof t, twice, the second time without what sticks out."""
    if kind == "flat":
        m = float(np.median(h))
        return m, m
    lo = hi = 0.0
    for last in (False, True):
        a, b = t.mean(), h.mean()
        s = float(((t - a) * (h - b)).sum() / max(float(((t - a) ** 2).sum()), 1e-6))
        lo, hi = float(b - s * a), float(b + s * (1 - a))
        if last or len(h) < 12:
            break
        e = np.abs(lo + s * t - h)
        ok = e <= max(float(np.partition(e, int(len(e) * 0.82))[int(len(e) * 0.82)]), 0.15)
        t, h = t[ok], h[ok]
    return lo, hi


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


def polish(parts, us, vs, h, known, free, rounds=8, split=True):
    """Second look at the rectangles: edges move, forms change, one is cut in two or left out, as long as that brings the
    model closer to the survey. The search above only ever adds, so a first rectangle that reached over two roofs stays wrong.
    split: with cuts and new rectangles; without, only edges, forms and heights."""
    u, v = np.meshgrid(us, vs, indexing="ij")
    empty = np.where(known, 0.0, np.where(free, 0.12, 1.1))  # for covering what is no roof
    unit = (us[1] - us[0]) ** 2 / CELL**2  # this many cells of the survey stand behind one point here

    def sheet(p):
        """Heights of one roof, and nothing beside it."""
        q = p["at"]
        on = (u > q[0]) & (u < q[2]) & (v > q[1]) & (v < q[3])
        return np.where(on, p["eaves"] + (p["ridge"] - p["eaves"]) * rising(q, p["kind"], p["along"], u, v), 0.0)

    def price(sheets):
        top = np.maximum.reduce(sheets) if sheets else np.zeros(h.shape)
        return unit * float((np.minimum(np.abs(top - h), 2.5) * known).sum() + (empty * (top > 0)).sum()) + 32 * len(sheets)

    def forms(q, below, kinds=KINDS):
        """The rectangle with every kind of roof, fitted where nothing taller stands."""
        on = (u > q[0]) & (u < q[2]) & (v > q[1]) & (v < q[3]) & known & (below < h + 0.7)
        if on.sum() * unit < 24 or min(q[2] - q[0], q[3] - q[1]) < 2.4:
            return
        for kind, along in kinds:
            lo, hi = level(rising(q, kind, along, u[on], v[on]), h[on], kind)
            across = min(q[2] - q[0], q[3] - q[1]) / 2 if kind == "hip" else (q[3] - q[1]) / 2 if along == "u" else (q[2] - q[0]) / 2
            if lo > 2.0 and (kind == "flat" or 0.15 < (hi - lo) / across < 1.5):
                p = dict(at=q, eaves=lo, ridge=hi, kind=kind, along=along or ("u" if q[2] - q[0] > q[3] - q[1] else "v"))
                yield p, sheet(p)

    now = [(p, sheet(p)) for p in parts]
    cost = price([s for _, s in now])
    for _ in range(rounds):
        before = cost
        for k in range(len(now) - 1, -1, -1):
            if k >= len(now):
                continue
            rest = now[:k] + now[k + 1 :]
            others = [s for _, s in rest]
            below = np.maximum.reduce(others) if others else np.zeros(h.shape)
            p = now[k][0]
            same = [(p["kind"], "" if p["kind"] in ("hip", "flat") else p["along"])]
            tries = [[]] if rest else []
            q = list(p["at"])
            for side in range(4):
                for step in (-2, -1, 1, 2):
                    r = list(q)
                    r[side] += step * CELL
                    if us[0] < r[0] and vs[0] < r[1] and r[2] < us[-1] and r[3] < vs[-1]:
                        tries += [[x] for x in forms(r, below, same)]
            tries += [[x] for x in forms(q, below)]
            for axis in (0, 1) if split else ():
                for cut in np.arange(q[axis] + 2.5, q[axis + 2] - 2.4, 2 * CELL):
                    a, b = list(q), list(q)
                    a[axis + 2] = b[axis] = float(cut)
                    halves = [min(((price([*others, s]), i, (x, s)) for i, (x, s) in enumerate(forms(z, below))), default=None, key=lambda t: t[:2]) for z in (a, b)]
                    if all(halves):
                        tries.append([halves[0][2], halves[1][2]])
            best = min(((price([*others, *(s for _, s in t)]), i) for i, t in enumerate(tries)), default=(cost, None))
            if best[0] < cost - 1.0:
                cost, now = best[0], [*now[:k], *tries[best[1]], *now[k + 1 :]]
        # What still has no roof, or a wrong one: one more rectangle.
        top = np.maximum.reduce([s for _, s in now])
        bad = known & (np.abs(top - h) > 0.7) & (h > top)
        score, cell = cover(bad * 1.0, np.where(known, 0.35, empty + 0.8)) if split else (0, None)
        if cell is not None and score * unit * CELL**2 > 2.5 and len(now) < 8:
            i, j, k, l = cell
            half = (us[1] - us[0]) / 2
            q = [float(us[i] - half), float(vs[j] - half), float(us[k - 1] + half), float(vs[l - 1] + half)]
            more = min(((price([*(s for _, s in now), s]), i, (x, s)) for i, (x, s) in enumerate(forms(q, top))), default=None, key=lambda t: t[:2])
            if more and more[0] < cost - 1.0:
                cost, now = more[0], [*now, more[2]]
        if cost > before - 1.0:
            break
    top = np.maximum.reduce([s for _, s in now])
    # The largest tall roof comes first: it is the body of the house, see main().
    size = lambda p: (p["eaves"] > 4.8, (p["at"][2] - p["at"][0]) * (p["at"][3] - p["at"][1]))
    parts = [dict(p, at=[round(float(x), 2) for x in p["at"]], eaves=round(p["eaves"], 2), ridge=round(p["ridge"], 2)) for p in sorted((p for p, _ in now), key=size, reverse=True)]
    return parts, float(np.median(np.abs(top - h)[known]))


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
            parts, miss = rebuild(us, vs, h, known, inside & tree)
            if parts:
                parts, _ = polish(parts, us[::2], vs[::2], h[::2, ::2], known[::2, ::2], (inside & tree)[::2, ::2])
                parts, miss = polish(parts, us, vs, h, known, inside & tree, 3, False)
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
