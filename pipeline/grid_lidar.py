"""What the raw lidar points say about towers, poles and substation yards.

    python pipeline/grid_lidar.py towers     points round every tower and high voltage pole (forty minutes, resumable)
    python pipeline/grid_lidar.py tall       the eight towers beside the river and the lake once more, in a wider window
    python pipeline/grid_lidar.py gaps       towers that nobody has mapped, in spans that are far too long (ten minutes)
    python pipeline/grid_lidar.py yards      steel frames and busbars of the substations, as straight bars
    python pipeline/grid_lidar.py sag        how tight the wires hang, for the constants in src/render/Wires.ts (ten minutes)

Surfaces made from the points leave thin steel and wires out, so this reads the points themselves, from the USGS public
lidar bucket: Shelby County 2017, eastern Arkansas 2023 and the west of Mississippi 2018, all public domain. Results are
kept in MAD_RAW/power.
"""
import argparse
import io
import json
import os
import pickle
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from common import GAUGE_ZERO, LOCAL_CRS, RAW
from grid_ground import Ground
from grid_osm import EXTENT, SHIFT, high_voltage, key, read, stations

HOME = RAW / "power"
CACHE = HOME / "ept"
BUCKET = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public"
SETS = {  # name, depth from which points are dense
    "tn17": ("USGS_LPC_TN_ShelbyCo_2017_LAS_2019", 8),
    "ar23": ("AR_Eastern_5_D23", 9),
    "ms18": ("MS_MississippiDelta_A2_2018", 10),
}
WINDOW = 13.0


class Points:
    """The few nodes of an Entwine point tile set that cover a small square."""

    def __init__(self, name):
        import pyproj
        import requests

        self.key, (self.name, self.deep) = name, SETS[name]
        self.web = requests.Session()
        self.web.headers["User-Agent"] = "memphis-3d-research/1.0"
        self.web.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=12))
        self.to_local = pyproj.Transformer.from_crs("EPSG:3857", LOCAL_CRS, always_xy=True)
        self.to_web = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:3857", always_xy=True)
        self.meta = json.loads(self.get("ept.json"))
        self.pages = {}
        self.kept = {}

    def get(self, path):
        f = CACHE / self.key / path
        if not f.exists():
            for wait in (1, 3, 9, 27, 0):
                try:
                    r = self.web.get(f"{BUCKET}/{self.name}/{path}", timeout=90)
                    r.raise_for_status()
                    break
                except Exception:
                    if not wait:
                        raise
                    time.sleep(wait)
            f.parent.mkdir(parents=True, exist_ok=True)
            t = f.with_suffix(f".{os.getpid()}.{id(r)}")
            t.write_bytes(r.content)
            t.replace(f)
        return f.read_bytes()

    def page(self, k):
        if k not in self.pages:
            self.pages[k] = json.loads(self.get(f"ept-hierarchy/{k}.json"))
        return self.pages[k]

    def box(self, e, n, r):
        x, y = self.to_web.transform([e - r, e + r, e - r, e + r], [n - r, n - r, n + r, n + r])
        return min(x), min(y), max(x), max(y)

    def nodes(self, box, shallow=None):
        """Names of the nodes that touch a box, from the depth where they start to matter."""
        b, out, todo = self.meta["bounds"], [], [("0-0-0-0", self.page("0-0-0-0"))]
        shallow = self.deep if shallow is None else shallow
        while todo:
            k, page = todo.pop()
            d, x, y, z = map(int, k.split("-"))
            s = (b[3] - b[0]) / 2**d
            if b[0] + (x + 1) * s <= box[0] or b[0] + x * s >= box[2] or b[1] + (y + 1) * s <= box[1] or b[1] + y * s >= box[3]:
                continue
            c = page.get(k)
            if c == -1:
                page = self.page(k)
                c = page.get(k)
            if c is None or c < 0:
                continue
            if c > 0 and d >= shallow:
                out.append(k)
            for i in range(8):
                q = f"{d + 1}-{2 * x + (i & 1)}-{2 * y + (i >> 1 & 1)}-{2 * z + (i >> 2)}"
                if q in page:
                    todo.append((q, page))
        return out

    def node(self, k):
        """Points of one node; the last ones stay unpacked, because squares along a line share them."""
        import laspy

        if k not in self.kept:
            las = laspy.read(io.BytesIO(self.get(f"ept-data/{k}.laz")))
            if len(self.kept) > 60:
                self.kept.pop(next(iter(self.kept)))
            self.kept[k] = np.asarray(las.x), np.asarray(las.y), np.asarray(las.z)
        return self.kept[k]

    def around(self, e, n, r, shallow=None):
        """East, north and height of all points in a square."""
        box, parts = self.box(e, n, r), []
        for k in self.nodes(box, shallow):
            x, y, z = self.node(k)
            i = (x > box[0]) & (x < box[2]) & (y > box[1]) & (y < box[3])
            if i.any():
                le, ln = self.to_local.transform(x[i], y[i])
                parts.append(np.stack([le, ln, z[i]], 1))
        p = np.concatenate(parts) if parts else np.zeros((0, 3))
        return p[(np.abs(p[:, 0] - e) < r) & (np.abs(p[:, 1] - n) < r)]


def supports(lines, points):
    """Towers, poles and gantries of the high voltage lines: place, direction of the line there, neighbours. Corners of a
    line without a mark of their own are its towers too, somebody just did not say so."""
    at = {key(p["g"].coords[0]): p["tags"]["power"] for p in points}
    out = {}
    for l in high_voltage(lines):
        xy = np.array(l["g"].coords)[:, :2]
        for i, q in enumerate(xy):
            what = at.get(key(q))
            if what is None and 0 < i < len(xy) - 1:
                what = "tower" if min(np.hypot(*(q - xy[i - 1])), np.hypot(*(q - xy[i + 1]))) > 35 else None
            if what not in ("tower", "pole", "portal") or np.abs(q).max() > EXTENT:
                continue
            steps = [v / np.hypot(*v) for v in (q - xy[max(i - 1, 0)], xy[min(i + 1, len(xy) - 1)] - q) if np.hypot(*v) > 0.5]
            d = np.sum(steps, 0) if steps else np.array([0.0, 1.0])
            d = d / max(np.hypot(*d), 1e-6)
            out.setdefault(key(q), dict(e=q[0], n=q[1], d=d, kind=what, told=key(q) in at, line=[]))["line"].append(l["id"])
    return out


def upright(p, s, window=WINDOW):
    """Level of the ground and the points over it as seen by a tower: along its line, across it, up; steps of 5 cm."""
    ground = np.percentile(p[:, 2], 4)
    de, dn, h = p[:, 0] - s["e"], p[:, 1] - s["n"], p[:, 2] - ground
    along, across = de * s["d"][0] + dn * s["d"][1], de * s["d"][1] - dn * s["d"][0]
    m = (h > 2.5) & (np.abs(along) < window) & (np.abs(across) < window)
    return float(ground), np.round(np.stack([along, across, h], 1)[m] * 20).astype(np.int16)


def peaks(up, along, length, step=6.0):
    """Places between the ends of a span where the highest points rise to a tip and fall again on both sides, as wires do
    at a tower. Trees do not: the wires beside them keep on hanging."""
    n = int(length // step)
    many = np.array([((along >= i * step) & (along < (i + 1) * step)).sum() for i in range(n)])
    top = np.array([np.percentile(up[(along >= i * step) & (along < (i + 1) * step)], 99.5) if many[i] > 3 else np.nan for i in range(n)])
    out = []
    for i in range(7, n - 7):
        if not np.isfinite(top[i]) or top[i] < 12 or top[i] < np.nanmax(top[i - 5 : i + 6]):
            continue
        falls = []
        for q in (top[max(i - 16, 0) : i - 4], top[i + 5 : i + 17]):
            # Wires beside the tip lie clearly lower. Thin old wires often leave no points; then the tip has to be a tower
            # by itself: tall, full of points and alone.
            seen = np.isfinite(q).sum() > 3
            falls.append(top[i] - np.nanpercentile(q, 60) if seen else 0.3 * top[i] if top[i] > 22 and many[i - 1 : i + 2].sum() > 200 else 0)
        if min(falls) > 0.09 * top[i] and max(falls) < 0.75 * top[i]:
            m = np.abs(along - (i + 0.5) * step) < step * 0.75
            out.append((float(np.average(along[m & (up > 0.5 * top[i])])), float(top[i])))
    return out


def gaps():
    """Towers nobody has mapped. Where a span is much longer than its line is used to, the survey is asked whether something
    stands in between; what is found goes to towers_more.pkl with the names of the two towers it stands between."""
    lines, points, _ = read()
    sup, ground, sets = supports(lines, points), None, [Points(k) for k in SETS]
    from grid_ground import Ground

    ground, found, seen, start = Ground(), {}, set(), time.time()
    for l in high_voltage(lines):
        ks = [k for k in map(key, np.array(l["g"].coords)[:, :2]) if k in sup]
        # Corners in the water are no towers, see grid.py; the span over the river is looked at as a whole
        xy = np.array([(sup[k]["e"], sup[k]["n"]) for k in ks])
        if len(ks) < 2:
            continue
        d = np.hypot(*np.diff(xy, axis=0).T)
        usual = np.median(d)
        for a, b, length in zip(ks, ks[1:], d):
            pair = tuple(sorted((a, b)))
            if pair in seen or not (length > 430 or (length > 240 and length > 1.75 * usual) or (len(d) == 1 and length > 300)):
                if pair in seen and pair in found:
                    [s["line"].append(l["id"]) for s in found[pair]]
                continue
            seen.add(pair)
            A, B = np.array([sup[a]["e"], sup[a]["n"]]), np.array([sup[b]["e"], sup[b]["n"]])
            u = (B - A) / length
            best, survey = np.zeros((0, 3)), ""
            for s in sets:
                parts = [s.around(*(A + u * x), WINDOW) for x in np.arange(WINDOW, length, 2 * WINDOW - 4)]
                p = np.unique(np.concatenate(parts), axis=0)
                if len(p) > len(best):
                    best, survey = p, s.key
                s.kept.clear()
            if len(best) < 200:
                print(f"{length:.0f} m at {A.round()}: no points", flush=True)
                continue
            along, across = (best[:, :2] - A) @ u, (best[:, :2] - A) @ np.array([-u[1], u[0]])
            up = best[:, 2] - GAUGE_ZERO - ground(best[:, 0], best[:, 1])
            m = (np.abs(across) < 9) & (up > 5) & (up < 110)
            tips = peaks(up[m], along[m], length)
            print(f"{length:.0f} m (usual {usual:.0f}) at {A.round()} to {B.round()}: {len(best)} points, tips {[(round(x), round(y)) for x, y in tips]}  {round(time.time() - start)} s", flush=True)
            for x, top in tips:
                e, n = A + u * x
                s = dict(e=e, n=n, d=u, kind="tower", told=False, line=[l["id"]], between=(a, b), way=x / length, length=length)
                near = best[np.abs(along - x) < 2 * WINDOW]
                s["lidar"] = [(survey, *upright(near, s))]
                found.setdefault(pair, []).append(s)
    out = {("more", i): s for i, s in enumerate(s for q in found.values() for s in q)}
    (HOME / "towers_more.pkl").write_bytes(pickle.dumps(out))
    print(len(seen), "spans looked at,", len(out), "towers found")


def towers():
    lines, points, _ = read()
    want, f = supports(lines, points), HOME / "towers.pkl"
    done = pickle.loads(f.read_bytes()) if f.exists() else {}
    # Those that no survey reached so far are asked for again, because a survey may have been added
    sets, todo = [Points(k) for k in SETS], [k for k in want if k not in done or not done[k]["lidar"]]
    pool, start = ThreadPoolExecutor(8), time.time()

    def ahead(k):
        for s in sets:
            for name in s.nodes(s.box(want[k]["e"], want[k]["n"], WINDOW)):
                pool.submit(s.get, f"ept-data/{name}.laz")

    for i, k in enumerate(todo):
        if i % 40 == 0:
            for q in todo[i : i + 40]:
                ahead(q)
        s, got = want[k], []
        for src in sets:
            p = src.around(s["e"], s["n"], WINDOW)
            if len(p) < 40:
                continue
            got.append((src.key, *upright(p, s)))
        done[k] = s | dict(lidar=got)
        if i % 100 == 99 or i == len(todo) - 1:
            f.with_suffix(".new").write_bytes(pickle.dumps(done))
            f.with_suffix(".new").replace(f)
            print(i + 1, "of", len(todo), round(time.time() - start), "s", flush=True)


def tall():
    """The towers beside the river and the lake once more in a wider window: their arms reach over the usual one, and they
    lean so far in the photographs that the map has them up to 11 m beside their place."""
    f = HOME / "towers.pkl"
    done, sets = pickle.loads(f.read_bytes()), [Points(k) for k in SETS]
    for k, s in done.items():
        if s["kind"] == "portal" or max((np.percentile(p[:, 2], 99.5) / 20 for _, _, p in s["lidar"] if len(p) > 25), default=0) < 54:
            continue
        s["lidar"] = [(q.key, *upright(p, s, 24.0)) for q in sets if len(p := q.around(s["e"], s["n"], 26, q.deep - 2)) > 40]
        print(k, round(s["e"]), round(s["n"]), [(a, len(p)) for a, _, p in s["lidar"]], flush=True)
    f.with_suffix(".new").write_bytes(pickle.dumps(done))
    f.with_suffix(".new").replace(f)


# ---- substation yards ----------------------------------------------------------------------------------------------


def axes(p):
    """Direction the steel of a yard runs in, radians counted from east to north: where seen along it, it piles up most."""
    best = (0, 0.0)
    for a in np.radians(np.arange(0, 90, 1.0)):
        c, s = np.cos(a), np.sin(a)
        n = sum((np.histogram(q, bins=np.arange(q.min(), q.max() + 0.6, 0.3))[0].astype(float) ** 2).sum() for q in (p[:, 0] * c + p[:, 1] * s, -p[:, 0] * s + p[:, 1] * c))
        best = max(best, (n, a))
    return best[1]


def free_standing(p):
    """Points of steel: round them there is mostly air. In crowns, roofs and tanks every place has many neighbours."""
    from scipy.ndimage import uniform_filter1d

    keep = np.zeros(len(p), bool)
    block = np.floor(p[:, :2] / 100).astype(int)
    for bx, by in np.unique(block, axis=0):
        lo = np.array([bx * 100 - 2.0, by * 100 - 2.0, 0.0])
        m = np.flatnonzero((p[:, 0] > lo[0]) & (p[:, 0] < lo[0] + 104) & (p[:, 1] > lo[1]) & (p[:, 1] < lo[1] + 104))
        v = np.floor((p[m] - lo) / 0.5).astype(int)
        full = np.zeros((208, 208, int(v[:, 2].max()) + 1), np.float32)
        full[v[:, 0], v[:, 1], v[:, 2]] = 1
        for axis in range(3):
            full = uniform_filter1d(full, 5, axis=axis, mode="constant")
        own = (block[m] == (bx, by)).all(1)
        keep[m[own]] = full[v[own, 0], v[own, 1], v[own, 2]] * 125 < 21.5
    return keep


class Cover:
    """What stands in a yard besides steel: plants, from the near infrared of the 2025 photographs, and houses."""

    def __init__(self):
        import rasterio

        self.photo = rasterio.open(RAW / "imagery" / "r1_2025_120.tif")

    def houses(self, box):
        import duckdb
        import shapely

        x0, y0, x1, y1 = box
        lon, lat = _to_map([x0, x1, x0, x1], [y0, y0, y1, y1])
        q = f"select geometry from '{RAW}/overture/building.parquet' where bbox.xmax > {min(lon)} and bbox.xmin < {max(lon)} and bbox.ymax > {min(lat)} and bbox.ymin < {max(lat)}"
        rows = duckdb.sql(q).fetchall()
        if not rows:
            return None
        from common import to_local

        g = shapely.transform(shapely.from_wkb([bytes(r[0]) for r in rows]), lambda c: np.stack(to_local(c[:, 0], c[:, 1]), 1) + SHIFT)
        return shapely.union_all(g).buffer(0.8)

    def bare(self, e, n):
        """True where neither a plant nor a house is below."""
        import shapely

        out = np.ones(len(e), bool)
        house = self.houses((e.min(), n.min(), e.max(), n.max()))
        if house is not None:
            out &= ~shapely.contains_xy(house, e, n)
        b, r = self.photo.bounds, self.photo.res[0]
        c0, r0 = int((e.min() - b.left) / r) - 1, int((b.top - n.max()) / r) - 1
        c1, r1 = int((e.max() - b.left) / r) + 2, int((b.top - n.min()) / r) + 2
        if c0 < 0 or r0 < 0 or c1 > self.photo.width or r1 > self.photo.height:
            return out
        a = self.photo.read((1, 4), window=((r0, r1), (c0, c1))).astype(float)
        green = (a[1] - a[0]) / np.maximum(a[1] + a[0], 1)
        i, j = np.floor((b.top - n) / r).astype(int) - r0, np.floor((e - b.left) / r).astype(int) - c0
        return out & (green[i, j] < 0.16)


def _to_map(e, n):
    import pyproj

    return pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True).transform(e, n)


def straight(p, axis, wide, gap, least, fill):
    """Straight runs of points along one axis: rows of (score, start, end, place on the two other axes, spread of both)."""
    a, b = [k for k in range(3) if k != axis]
    out = []
    for sa in (0, 0.5):
        for sb in (0, 0.5):
            ia, ib = np.floor(p[:, a] / wide + sa).astype(np.int64), np.floor(p[:, b] / wide + sb).astype(np.int64)
            cell = (ia + 20000) * 40000 + ib + 20000
            order = np.lexsort((p[:, axis], cell))
            c, t = cell[order], p[order, axis]
            cut = np.flatnonzero((np.diff(c) != 0) | (np.diff(t) > gap)) + 1
            for i, j in zip(np.r_[0, cut], np.r_[cut, len(t)]):
                length = t[j - 1] - t[i]
                if length < least or j - i < 5:
                    continue
                f = len(np.unique(np.floor(t[i:j] / 0.5))) / (length / 0.5 + 1)
                if f < fill:
                    continue
                q = p[order[i:j]]
                out.append((length * f, t[i], t[j - 1], np.median(q[:, a]), np.median(q[:, b])))
    return sorted(out, reverse=True)


def members(p):
    """Bars of a yard from its points (two axes on the ground, height above it): the longest first, each point used once."""
    free = np.ones(len(p), bool)
    from scipy.spatial import cKDTree

    flat = [cKDTree(p[:, [k for k in range(3) if k != axis]]) for axis in range(3)]
    found = []
    runs = [(s * w, axis, *rest) for axis, w, wide, gap, least, fill in ((0, 1.0, 0.5, 1.6, 2.4, 0.5), (1, 1.0, 0.5, 1.6, 2.4, 0.5), (2, 1.5, 0.7, 2.2, 3.0, 0.3)) for s, *rest in straight(p, axis, wide, gap, least, fill)]
    for score, axis, t0, t1, qa, qb in sorted(runs, reverse=True):
        near = np.array(flat[axis].query_ball_point((qa, qb), 1.15), int)
        t = p[near, axis]
        near = near[(t >= t0 - 0.2) & (t <= t1 + 0.2)]
        other = p[near][:, [k for k in range(3) if k != axis]] - (qa, qb)
        d = np.hypot(*other.T)
        core = near[d < 0.42]
        new = core[free[core]]
        if len(core) < 5 or len(new) < 0.6 * len(core):
            continue
        # Steel stands free. Where points are all around, this is a crown or a wall
        if axis != 2 and (d > 0.7).sum() > 1.3 * len(core):
            continue
        q = np.sort(p[new, axis])
        filled = len(np.unique(np.floor(q / 0.5))) / ((q[-1] - q[0]) / 0.5 + 1)
        if q[-1] - q[0] < 2.0 or filled < (0.28 if axis == 2 else 0.45):
            continue
        spread = p[near[d < 0.9]][:, [k for k in range(3) if k != axis]]
        size = np.percentile(spread, 92, axis=0) - np.percentile(spread, 8, axis=0)
        found.append((axis, q[0], q[-1], qa, qb, size[0], size[1], filled))
        free[near[d < 0.55]] = False
    return found


def yards():
    """Straight members of all substations the surveys cover, in MAD_RAW/power/yards_seen.pkl."""
    import shapely

    _, _, areas = read()
    f = HOME / "yards_seen.pkl"
    done = pickle.loads(f.read_bytes()) if f.exists() else {}
    sets, ground, cover = [Points(k) for k in SETS], Ground(), Cover()
    start = time.time()
    for a in stations(areas):
        if done.get(a["id"]) or max(map(abs, a["g"].bounds)) > EXTENT:
            continue
        x0, y0, x1, y1 = a["g"].bounds
        e, n, r = (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, y1 - y0) / 2 + 12
        best = None
        for s in sets:
            p = s.around(e, n, r)
            if len(p) < 200:
                continue
            inside = shapely.contains_xy(a["g"].buffer(2.5), p[:, 0], p[:, 1])
            p = p[inside] if inside.any() else p[:0]
            if len(p) > 200 and (best is None or len(p) > len(best[1])):
                best = s.key, p
        if best is None:
            done[a["id"]] = None
        else:
            key_, p = best
            h = p[:, 2] - GAUGE_ZERO - ground(p[:, 0], p[:, 1])
            q = np.stack([p[:, 0] - e, p[:, 1] - n, h], 1)[(h > 1.6) & (h < 60) & cover.bare(p[:, 0], p[:, 1])]
            q = q[free_standing(q)] if len(q) else q
            if len(q) < 60:
                done[a["id"]] = None
                continue
            turn = axes(q)
            c, s_ = np.cos(turn), np.sin(turn)
            u = np.stack([q[:, 0] * c + q[:, 1] * s_, -q[:, 0] * s_ + q[:, 1] * c, q[:, 2]], 1)
            m = members(u)
            done[a["id"]] = dict(survey=key_, e=e, n=n, turn=float(turn), points=len(q), bars=m)
            print(a["id"], a["tags"].get("name"), round(e), round(n), round(2 * r), "m", len(q), "points", len(m), "bars", round(time.time() - start), "s", flush=True)
        f.write_bytes(pickle.dumps(done))


def tightness(s, o, z, length):
    """The curve that all wires of a span share, from points along it, across it and up: turned, tilted and unbent until the
    wires become dots. Returns metres of tension over weight, and which share of the points lies in the dots."""

    def dots(a, b, size):
        i = np.round(a / size).astype(int) * 100003 + np.round(b / size).astype(int)
        n = np.sort(np.unique(i, return_counts=True)[1])[::-1]
        return (n[:10].astype(float) ** 2).sum() / len(a) ** 2, n[:10].sum() / len(a)

    m, zero = s - length / 2, np.zeros(len(s))
    yaw = max(np.linspace(-0.03, 0.03, 61), key=lambda t: dots(o - m * t, zero, 0.3)[0])
    o = o - m * yaw
    best = (0, 0, 0, 0)
    for fine in (0, 1):
        curves = np.geomspace(350, 5000, 45) if not fine else np.geomspace(best[2] / 1.07, best[2] * 1.07, 15)
        tilts = np.linspace(-0.06, 0.06, 49) if not fine else best[3] + np.linspace(-0.003, 0.003, 9)
        for c in curves:
            flat = z - m * m / (2 * c)
            for t in tilts:
                score, part = dots(o, flat - m * t, 0.45 if not fine else 0.35)
                if score > best[0]:
                    best = (score, part, c, t)
        if not fine:
            best = (0, *best[1:])
    return best[2], best[1]


def sag(count=14):
    """Prints how tight the wires of some long spans hang, for each voltage."""
    from grid_ground import Ground

    lines, _, _ = read()
    sets, ground, rng, found = [Points(k) for k in SETS], Ground(), np.random.default_rng(5), {}
    for kv in (115, 161, 500):
        spans = []
        for l in high_voltage(lines):
            if l["tags"].get("voltage", "").split(";")[0] != str(kv * 1000):
                continue
            c = np.array(l["g"].coords)[:, :2]
            spans += [(a, b, l["id"]) for a, b in zip(c[:-1], c[1:]) if 150 < np.hypot(*(b - a)) < 420 and np.abs([a, b]).max() < EXTENT]
        for i in rng.permutation(len(spans)):
            if len(found.get(kv, [])) >= count:
                break
            a, b, way = spans[i]
            length, mid = np.hypot(*(b - a)), (a + b) / 2
            u = (b - a) / length
            p = np.zeros((0, 3))
            for s in sets:
                # Squares along the span: one large square would bring in twenty times the points
                parts = [s.around(*(a + u * d), 14) for d in np.arange(14, length, 24)]
                q = np.concatenate(parts) if parts else p
                p = q if len(q) > len(p) else p
            if len(p) < 500:
                continue
            p = np.unique(p, axis=0)
            along, across = (p[:, :2] - a) @ u, (p[:, :2] - a) @ np.array([-u[1], u[0]])
            z = p[:, 2] - GAUGE_ZERO
            up = z - ground(p[:, 0], p[:, 1])
            k = (along > 14) & (along < length - 14) & (np.abs(across) < 13) & (up > 7)
            if k.sum() < 60:
                continue
            c, part = tightness(along[k], across[k], z[k], length)
            print(f"{kv} kV  way {way}  at {mid[0]:.0f} {mid[1]:.0f}  span {length:.0f} m  {k.sum()} points, {part:.0%} on wires  tightness {c:.0f} m, sag {length**2 / 8 / c:.1f} m", flush=True)
            if part > 0.45:
                found.setdefault(kv, []).append(c)
    for kv, c in found.items():
        print(kv, "kV:", len(c), "spans, tightness", np.round(np.percentile(c, [10, 50, 90])))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=["towers", "tall", "gaps", "yards", "sag"])
    o = a.parse_args()
    dict(towers=towers, tall=tall, gaps=gaps, yards=yards, sag=sag)[o.what]()
