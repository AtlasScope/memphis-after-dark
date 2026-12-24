"""Every lamp of the city: where it stands, what kind it is and how it shines.

    python pipeline/lights.py              lamps.bin and light.json in public/data/light
    python pipeline/lights.py --poles      first look for poles in the raw downtown points (ten minutes, kept in MAD_RAW)

Where a lamp stands is taken, in this order, from
  1. OpenStreetMap, which has 16,000 of them, nearly all along the interstates and in whole suburbs,
  2. the 2017 lidar downtown: slim things of lamp height beside a street, and the masts of the airport,
  3. a rule for every other street: the spacing measured on the mapped streets of the same class, laid along the
     street so that utility poles and corners attract lamps. The number of street lamps inside Memphis is held to
     the 77,330 that the utility counted when it changed them to LED in 2023.
What a lamp gives is typical for its kind (KINDS), checked against lighting practice and against satellite radiance.
"""
import argparse
import collections
import json
import sys
import time

import numpy as np
import pyproj
import shapely
from numba import njit
from scipy.spatial import cKDTree

from common import GAUGE_ZERO, LOCAL_CRS, OUT, RAW, gz
from roads.source import Raster, load as load_osm

# Height of the light source and reach of the arm in metres. `spread` shapes the pool on the ground in units of the
# height: half width along the street, towards the street, away from it, shift towards the street, steepness.
# `klm` is the light that reaches the ground, thousands of lumens, before and after the change to LED.
# `cd` is candela per ground lumen straight down, at its strongest (about 65 degrees), level with the lamp and above it,
# for the old lamp and for the new one. `own` marks who looks after it: city lamps changed in 2023, private ones when
# their owners liked. `map` is the channel of the light map it adds to: 0 street, 1 white light of car parks and yards.
KINDS = [
    dict(name="cobra", h=8.3, arm=2.0, spread=[2.1, 1.35, 0.85, 0.25, 2.6], klm=[5.8, 5.4], size=0.17, own="city", map=0),
    dict(name="arterial", h=10.6, arm=2.6, spread=[1.9, 1.4, 0.8, 0.3, 2.6], klm=[15, 14.5], size=0.2, own="city", map=0),
    dict(name="highway", h=13.5, arm=3.4, spread=[1.8, 1.5, 0.8, 0.35, 2.6], klm=[24, 21], size=0.24, own="city", map=0),
    dict(name="highmast", h=33, arm=0.9, spread=[2.0, 2.0, 2.0, 0, 2.4], klm=[520, 340], size=0.9, own="city", map=0),
    dict(name="posttop", h=4.2, arm=0, spread=[2.2, 2.2, 2.2, 0, 2.2], klm=[3.0, 2.6], size=0.18, own="city", map=0),
    dict(name="acorn", h=4.0, arm=0, spread=[2.3, 2.3, 2.3, 0, 2.2], klm=[3.6, 3.2], size=0.19, own="city", map=0),
    dict(name="pendant", h=4.1, arm=0.75, spread=[1.8, 1.8, 1.6, 0.1, 2.5], klm=[4.2, 4.0], size=0.15, own="city", map=0),
    dict(name="teardrop", h=7.4, arm=1.7, spread=[1.9, 1.5, 1.3, 0.1, 2.4], klm=[8.5, 7.5], size=0.21, own="city", map=0),
    dict(name="shoebox", h=9.2, arm=0.6, spread=[1.7, 1.7, 1.7, 0, 2.8], klm=[24, 27], size=0.24, own="private", map=1),
    dict(name="wallpack", h=5.2, arm=0.25, spread=[1.9, 1.7, 0.05, 0.15, 2.5], klm=[4.0, 5.0], size=0.14, own="private", map=1),
    dict(name="canopy", h=4.7, arm=0, spread=[1.1, 1.1, 1.1, 0, 2.6], klm=[11, 14], size=0.22, own="private", map=1),
    dict(name="mast", h=25, arm=0.8, spread=[1.3, 1.7, 0.45, 0.6, 2.4], klm=[170, 220], size=0.7, own="private", map=1),
    dict(name="tower", h=40.5, arm=1.4, spread=[1.1, 1.0, 0.9, 1.7, 3.0], klm=[2600, 2600], size=2.6, own="event", map=1),
    dict(name="path", h=3.6, arm=0, spread=[1.7, 1.7, 1.7, 0, 2.6], klm=[1.3, 1.5], size=0.11, own="city", map=0),
    dict(name="globe", h=3.3, arm=0, spread=[2.6, 2.6, 2.6, 0, 2.2], klm=[1.7, 1.7], size=0.17, own="private", map=0),
    dict(name="stadium", h=46, arm=1.4, spread=[1.0, 0.9, 0.8, 1.7, 3.0], klm=[3400, 3400], size=2.6, own="stadium", map=1),
    dict(name="billboard", h=12.5, arm=1.2, spread=[1.3, 1.6, 0.9, 0.5, 2.4], klm=[7, 6], size=2.2, own="private", map=1),
]
# down, strongest, level, up; old lamp then new lamp
SHAPES = {
    "cutoff": [[0.20, 0.42, 0.10, 0.018], [0.22, 0.42, 0.03, 0.0015]],
    "globe": [[0.10, 0.15, 0.15, 0.11], [0.12, 0.17, 0.15, 0.07]],
    "flood": [[0.22, 0.45, 0.08, 0.004], [0.22, 0.45, 0.05, 0.002]],
    "panel": [[0.02, 0.7, 1.2, 0.8], [0.02, 0.8, 1.4, 0.9]],
}
SHAPE_OF = dict(posttop="globe", acorn="globe", globe="globe", teardrop="globe", mast="flood", tower="flood", stadium="flood", highmast="flood", billboard="panel")
for k in KINDS:
    k["cd"] = SHAPES[SHAPE_OF.get(k["name"], "cutoff")]
K = {k["name"]: i for i, k in enumerate(KINDS)}

CELL = 1280.0  # lamps are stored by cells of the common quadtree, level 6
AREA = (-20480.0, -20480.0, 25600.0, 20480.0)  # where the 4 m ground reaches
CORE = (-3500.0, -4500.0, 3000.0, 3500.0)
DOWNTOWN = (150.0, -1350.0, 1150.0, 1000.0)
CITY_LAMPS = 77330  # high pressure sodium lamps to be replaced, MLGW, August 2022
STRETCH = 0.89  # widens the measured spacing until the number of street lamps in Memphis is CITY_LAMPS

STREETS = {
    # class: width kerb to kerb, metres between lamps along the street (both sides together), sides, kind
    "motorway": (15, 70, 1, "highway"),
    "motorway_link": (8, 62, 1, "highway"),
    "trunk": (19, 44, 2, "arterial"),
    "trunk_link": (8, 58, 1, "arterial"),
    "primary": (18, 42, 2, "arterial"),
    "primary_link": (8, 58, 1, "arterial"),
    "secondary": (15.5, 47, 2, "arterial"),
    "secondary_link": (8, 56, 1, "arterial"),
    "tertiary": (11.5, 58, 1, "cobra"),
    "tertiary_link": (8, 58, 1, "cobra"),
    "unclassified": (8.5, 66, 1, "cobra"),
    "residential": (8.5, 64, 1, "cobra"),
    "living_street": (7, 40, 1, "posttop"),
    "pedestrian": (11, 26, 2, "pendant"),
}
ORDER = list(STREETS)


def stamp(text, t0=[time.time()]):
    print(f"{time.time() - t0[0]:6.0f}s  {text}", flush=True)


class Lamps:
    """Growing table of lamps. Positions are those of the post; the light hangs `arm` metres towards `az`."""

    def __init__(self):
        self.parts = []

    def add(self, e, n, kind, az=0.0, source=2, base=np.nan, scale=1.0, flags=0):
        e = np.atleast_1d(np.asarray(e, np.float64))
        m = len(e)
        if not m:
            return
        col = lambda v, t: np.broadcast_to(np.asarray(v, t), (m,)).copy()
        self.parts.append((e, col(n, np.float64), col(K[kind] if isinstance(kind, str) else kind, np.int16), col(az, np.float32), col(source, np.int8), col(base, np.float32), col(scale, np.float32), col(flags, np.uint8)))

    def table(self):
        c = [np.concatenate(p) for p in zip(*self.parts)]
        return dict(e=c[0], n=c[1], kind=c[2], az=c[3], source=c[4], base=c[5], scale=c[6], flags=c[7])

    def xy(self):
        if not self.parts:
            return np.zeros((0, 2))
        return np.concatenate([np.stack(p[:2], 1) for p in self.parts])


def hashed(*v):
    """Repeatable numbers in 0..1 from coordinates, rounded to decimetres."""
    h = np.zeros(np.shape(v[0]), np.uint64)
    for i, a in enumerate(v):
        x = np.round(np.asarray(a, np.float64) * 10).astype(np.int64).astype(np.uint64)
        h = (h ^ (x + np.uint64(0x9E3779B97F4A7C15 + i * 7919))) * np.uint64(0xBF58476D1CE4E5B9)
        h ^= h >> np.uint64(29)
    return (h >> np.uint64(11)).astype(np.float64) / 2.0**53


def inside(e, n, box=AREA):
    return (e >= box[0]) & (e < box[2]) & (n >= box[1]) & (n < box[3])


def azimuth(e, n, line):
    """Direction from points to the nearest point of a line, radians counted from east towards north."""
    q = shapely.get_coordinates(shapely.line_interpolate_point(line, shapely.line_locate_point(line, shapely.points(e, n))))
    return np.arctan2(q[:, 1] - n, q[:, 0] - e)


# ---------------------------------------------------------------------------------------------------------------------
# Poles in the raw points


@njit(cache=True)
def _columns(e, n, h, cell, rad, r1, r2):
    """Slim vertical things: at least three returns above each other with nothing beside them below the top."""
    m = len(e)
    e0, n0 = e.min() - 3, n.min() - 3
    nx, ny = int((e.max() - e0) / cell) + 8, int((n.max() - n0) / cell) + 8
    head, nxt = np.full(nx * ny, -1, np.int32), np.full(m, -1, np.int32)
    for i in range(m):
        c = int((n[i] - n0) / cell) * nx + int((e[i] - e0) / cell)
        nxt[i] = head[c]
        head[c] = i
    out = []
    reach, near = int(np.ceil(r2 / cell)), int(np.ceil(rad / cell))
    for i in range(m):
        if h[i] < 2.4:
            continue
        ce, cn = e[i], n[i]
        for _ in range(2):
            se = sn = 0.0
            k = 0
            cx, cy = int((ce - e0) / cell), int((cn - n0) / cell)
            for yy in range(max(cy - near, 0), min(cy + near + 1, ny)):
                for xx in range(max(cx - near, 0), min(cx + near + 1, nx)):
                    j = head[yy * nx + xx]
                    while j >= 0:
                        if h[j] > 0.8 and (e[j] - ce) ** 2 + (n[j] - cn) ** 2 < rad * rad:
                            se += e[j]
                            sn += n[j]
                            k += 1
                        j = nxt[j]
            if k == 0:
                break
            ce, cn = se / k, sn / k
        k = ring = top = bits = 0
        lo, hi = 99.0, 0.0
        cx, cy = int((ce - e0) / cell), int((cn - n0) / cell)
        for sweep in range(2):
            te = tn = 0.0
            for yy in range(max(cy - reach, 0), min(cy + reach + 1, ny)):
                for xx in range(max(cx - reach, 0), min(cx + reach + 1, nx)):
                    j = head[yy * nx + xx]
                    while j >= 0:
                        d2 = (e[j] - ce) ** 2 + (n[j] - cn) ** 2
                        if sweep == 0:
                            if h[j] > 0.8 and d2 < rad * rad:
                                k += 1
                                bits |= 1 << int(min(h[j], 60.0))
                                lo, hi = min(lo, h[j]), max(hi, h[j])
                        elif (rad + 0.15) ** 2 <= d2 < r2 * r2:
                            if 1.0 < h[j] < hi - 1.6 and d2 < r1 * r1:
                                ring += 1
                            if hi - 1.6 <= h[j] < hi + 1.5:
                                top += 1
                                te += e[j] - ce
                                tn += n[j] - cn
                        j = nxt[j]
            if sweep == 0 and (k < 3 or hi - lo < 1.6 or hi < 2.8):
                break
        levels = 0
        while bits:
            levels += bits & 1
            bits >>= 1
        if k < 3 or hi - lo < 1.6 or hi < 2.8 or levels < 3 or ring > max(2, k // 3):
            continue
        out.append((ce, cn, hi, float(k), float(levels), float(ring), float(top), te / max(top, 1), tn / max(top, 1)))
    return out


def find_poles(points_dir):
    """Runs over the packed downtown points and keeps one row per pole: e, n, height, returns, levels, ring, arm e, n."""
    import os

    import rasterio
    from rasterio.windows import from_bounds

    sys.path.insert(0, points_dir)
    import pack

    here = os.getcwd()
    os.chdir(points_dir)
    store = pack.Store("packR0", "tn17")
    os.chdir(here)
    dtm, cls = rasterio.open(RAW / "lidar/r0_dtm_050.tif"), rasterio.open(RAW / "lidar/r0_class_050.tif")
    rows, m, T = [], 4.0, 250.0
    for y in np.arange(CORE[1], CORE[3], T):
        for x in np.arange(CORE[0], CORE[2], T):
            os.chdir(points_dir)
            p = store.read(x - m, y - m, x + T + m, y + T + m)
            os.chdir(here)
            if p is None:
                continue
            w = from_bounds(x - m - 1, y - m - 1, x + T + m + 1, y + T + m + 1, transform=dtm.transform)
            g = dtm.read(1, window=w, boundless=True, fill_value=np.nan)
            c = cls.read(1, window=w, boundless=True, fill_value=0)
            ix = np.clip(((p["e"] - x + m + 1) * 2).astype(int), 0, g.shape[1] - 1)
            iy = np.clip(((y + T + m + 1 - p["n"]) * 2).astype(int), 0, g.shape[0] - 1)
            h = p["z"] - g[iy, ix]
            k = np.isfinite(h) & (h > 0.8) & (h < 60) & (c[iy, ix] != 6) & ((p["f"] & 2) == 0)
            if k.sum() < 5:
                continue
            r = np.array(_columns(p["e"][k], p["n"][k], h[k].astype(np.float64), 0.5, 0.42, 1.9, 4.2)).reshape(-1, 9)
            if not len(r):
                continue
            keep = []
            for i in np.argsort(-(r[:, 4] * 2 + r[:, 3] - 2 * r[:, 5])):
                if all((r[i, 0] - r[j, 0]) ** 2 + (r[i, 1] - r[j, 1]) ** 2 > 2.9 for j in keep):
                    keep.append(i)
            r = r[keep]
            r = r[(r[:, 0] >= x) & (r[:, 0] < x + T) & (r[:, 1] >= y) & (r[:, 1] < y + T)]
            wood = c[np.clip(((y + T + m + 1 - r[:, 1]) * 2).astype(int), 0, c.shape[0] - 1), np.clip(((r[:, 0] - x + m + 1) * 2).astype(int), 0, c.shape[1] - 1)] == 5
            rows.append(np.c_[r, wood])
        stamp(f"poles up to north {y + T:.0f}: {sum(map(len, rows))}")
    np.save(RAW / "lidar/points/r0_poles.npy", np.concatenate(rows).astype(np.float32))


# ---------------------------------------------------------------------------------------------------------------------
# Streets


@njit(cache=True)
def _lay(reward, spacing, tight):
    """Stations (2 m apart) for lamps along one side: evidence attracts, uneven gaps cost."""
    m = len(reward)
    best, came = np.full(m, -1e9), np.full(m, -1, np.int32)
    lo, hi = max(int(spacing * 0.5 / 2), 1), int(spacing * 1.75 / 2) + 1
    for i in range(m):
        if reward[i] < -50:
            continue
        # A street may begin with a gap of up to one spacing.
        start = reward[i] - tight * max(i * 2 / spacing - 0.55, 0.0) ** 2 * 4
        best[i] = start
        for d in range(lo, min(hi, i) + 1):
            j = i - d
            if best[j] < -1e8:
                continue
            v = best[j] + reward[i] - tight * ((d * 2 - spacing) / (0.3 * spacing)) ** 2
            if v > best[i]:
                best[i], came[i] = v, j
    end, top = -1, -1e9
    for i in range(m):
        v = best[i] - tight * max((m - 1 - i) * 2 / spacing - 0.55, 0.0) ** 2 * 4
        if v > top:
            end, top = i, v
    out = []
    while end >= 0:
        out.append(end)
        end = came[end]
    return np.array(out[::-1], np.int32), top


class Streets:
    """Street centre lines joined into long runs, with everything that stands beside them."""

    def __init__(self, osm):
        ways = [r for r in osm["roads"] if r["tags"].get("highway") in STREETS and r["tags"].get("area") != "yes" and r["g"].length > 3]
        self.ways = ways
        ends = collections.Counter()
        for r in ways:
            nd = r["nodes"]
            ends.update(nd[1:-1])
            ends.update(nd[1:-1])
            ends.update((nd[0], nd[-1]))
        self.runs = []
        groups = collections.defaultdict(list)
        for i, r in enumerate(ways):
            t = r["tags"]
            if t.get("tunnel") == "yes":
                continue
            key = (t["highway"], t.get("name") or t.get("ref") or f"way {r['id']}", t.get("bridge", "no") != "no", t.get("oneway") == "yes")
            groups[key].append(i)
        for (cl, name, bridge, oneway), idx in groups.items():
            g = shapely.line_merge(shapely.multilinestrings([ways[i]["g"] for i in idx])) if len(idx) > 1 else ways[idx[0]]["g"]
            lanes = [float(ways[i]["tags"].get("lanes", "0").split(";")[0] or 0) for i in idx if ways[i]["tags"].get("lanes", "0").split(";")[0].replace(".", "").isdigit()]
            w = STREETS[cl][0]
            if lanes and np.median(lanes) > 0:
                w = np.median(lanes) * 3.4 + (0.6 if cl.startswith("motorway") else 1.4 if np.median(lanes) > 2 else 2.0)
            elif oneway and cl in ("primary", "secondary", "trunk"):
                w *= 0.55
            for part in shapely.get_parts(g):
                self.runs.append(dict(cl=cl, name=name, bridge=bridge, oneway=oneway, g=part, w=float(w)))
        # Corners: nodes where three or more legs meet
        co = np.array([(p, w) for r in ways for p, w in zip(shapely.get_coordinates(r["g"]).tolist(), r["nodes"]) if ends[w] >= 3 and len(r["nodes"]) == len(shapely.get_coordinates(r["g"]))], dtype=object)
        seen = {w: p for p, w in co}
        self.corners = np.array(list(seen.values()), np.float64)
        self.tree = shapely.STRtree([r["g"] for r in self.runs])
        # Divided roads are drawn as two one-way lines side by side.
        for r in self.runs:
            r["twin"] = False
            if r["oneway"] and r["cl"] in ("trunk", "primary", "secondary", "tertiary"):
                p = r["g"].interpolate(0.5, normalized=True)
                r["twin"] = any(q["cl"] == r["cl"] and q["name"] == r["name"] and q["oneway"] and q is not r for q in (self.runs[j] for j in self.tree.query(p, predicate="dwithin", distance=42)))
        stamp(f"streets: {len(ways)} ways, {len(self.runs)} runs, {len(self.corners)} corners, {sum(r['g'].length for r in self.runs) / 1000:.0f} km")

    def nearest(self, e, n, limit=60.0):
        """Index of the nearest run and the distance to it."""
        i, d = self.tree.query_nearest(shapely.points(e, n), max_distance=limit, return_distance=True, all_matches=False)
        run, dist = np.full(len(e), -1), np.full(len(e), np.inf)
        run[i[0]], dist[i[0]] = i[1], d
        return run, dist


def frame(line, step=2.0):
    """Points and left normals every `step` metres of a line."""
    m = max(int(line.length // step), 1)
    s = np.arange(m + 1) * step
    s = s[s <= line.length]
    p = shapely.get_coordinates(shapely.line_interpolate_point(line, s))
    a = shapely.get_coordinates(shapely.line_interpolate_point(line, np.maximum(s - 2, 0)))
    b = shapely.get_coordinates(shapely.line_interpolate_point(line, np.minimum(s + 2, line.length)))
    u = b - a
    u /= np.maximum(np.hypot(u[:, 0], u[:, 1]), 1e-6)[:, None]
    return s, p, np.stack([-u[:, 1], u[:, 0]], 1)


def beside(streets, xy, reach):
    """Every point within `reach` metres of a run: index of the run, of the point, metres along it, metres to its left."""
    pts = shapely.points(xy)
    j, i = streets.tree.query(pts, predicate="dwithin", distance=reach)
    g = np.array([r["g"] for r in streets.runs], dtype=object)[i]
    s = shapely.line_locate_point(g, pts[j])
    a = shapely.get_coordinates(shapely.line_interpolate_point(g, np.maximum(s - 1.5, 0)))
    b = shapely.get_coordinates(shapely.line_interpolate_point(g, np.minimum(s + 1.5, shapely.length(g))))
    u = b - a
    u /= np.maximum(np.hypot(u[:, 0], u[:, 1]), 1e-6)[:, None]
    v = xy[j] - (a + b) / 2
    off = v[:, 1] * u[:, 0] - v[:, 0] * u[:, 1]
    order = np.lexsort((s, i))
    i, j, s, off = i[order], j[order], s[order], off[order]
    first = np.searchsorted(i, np.arange(len(streets.runs) + 1))
    return first, j, s, off


def lay_streets(streets, mapped, poles, homes, stretch, special):
    """Lamps by rule on every street that has none mapped. `poles` = e, n, weight; `stretch` widens the gaps."""
    mapped = cKDTree(mapped)
    near_pole, near_corner = beside(streets, poles[:, :2], 17.0), beside(streets, streets.corners, 9.0)
    house = cKDTree(homes)
    out = []
    order = sorted(range(len(streets.runs)), key=lambda i: (ORDER.index(streets.runs[i]["cl"]), -streets.runs[i]["g"].length))
    for i in order:
        r = streets.runs[i]
        cl, L = r["cl"], r["g"].length
        if L < 12 or cl in ("motorway", "motorway_link"):
            continue  # the interstates are mapped lamp by lamp; stretches without lamps have none
        _, gap, sides, kind = STREETS[cl]
        width = r["w"]
        s, p, nrm = frame(r["g"])
        if not inside(p[:, 0], p[:, 1]).any():
            continue
        near = mapped.query_ball_point(p[:: max(int(gap // 2), 1)], 17.0, return_length=True)
        if (near > 0).mean() > 0.3:
            continue  # mapped streets stay as they are
        mid = p[len(p) // 2]
        coarse = house.query_ball_point(p[::10], 75.0, return_length=True)
        built = np.repeat(coarse, 10)[: len(p)]
        rule = special(r, mid)
        if rule:
            gap, sides, kind = rule
        elif inside(mid[0], mid[1], CORE) and mid[0] > -300:
            main = cl in ("primary", "secondary", "trunk", "tertiary")
            gap, sides = (36, 2) if main else (46, 1)
            if main:
                kind = "arterial" if width > 13 else "cobra"
        else:
            gap *= stretch
        only = 0
        if r["twin"]:
            gap, sides, only = gap * 2, 1, -1  # half of a divided road: lamps stand on its outer, right-hand side
        elif sides == 1 and width > 14.5:
            sides = 2
        reward = np.zeros((2, len(s)))
        where = np.full((2, len(s)), width / 2 + 1.1)
        gain = np.zeros((2, len(s)))
        f, j, al, off = near_corner
        for a in al[f[i] : f[i + 1]]:
            d = np.abs(s - a)
            reward[:, d < 6.0] = -99
            reward[:, (d >= 6.0) & (d < 11.0)] += 0.55
        f, j, al, off = near_pole
        for a, o, q in zip(al[f[i] : f[i + 1]], off[f[i] : f[i + 1]], j[f[i] : f[i + 1]]):
            if not width / 2 - 1.5 < abs(o) < width / 2 + 6.5:
                continue
            k, side = min(int(a / 2 + 0.5), len(s) - 1), 0 if o > 0 else 1
            if poles[q, 2] > gain[side, k]:
                gain[side, k], where[side, k] = poles[q, 2], abs(o)
        reward += gain
        empty = built < 2
        reward[:, empty] = -99 if cl in ("residential", "unclassified", "living_street", "tertiary") else reward[:, empty] - 0.4
        if only:
            plan = [(1, gap)]
        elif sides == 1:
            a, b = gain[0].sum(), gain[1].sum()
            plan = [(int(b > a) if a != b else sum(map(ord, r["name"])) % 2, gap)]
        else:
            plan = [(0, gap * 2), (1, gap * 2)]
        laid = None
        for side, g in plan:
            rw = reward[side].copy()
            if laid is not None and len(laid):  # stagger the second side against the first
                rw += 0.6 * np.clip(np.abs(s[:, None] - s[laid][None]).min(1) / (g / 2), 0, 1) - 0.3
            # Stretches without houses cut the run into pieces.
            edges = np.flatnonzero(np.diff(np.r_[False, rw > -50, False].astype(int)))
            pieces = []
            for a, b in zip(edges[::2], edges[1::2]):
                if pieces and (a - pieces[-1][1]) * 2 < 40:
                    pieces[-1][1] = b
                else:
                    pieces.append([a, b])
            got = [_lay(rw[a:b], g, 0.9)[0] + a for a, b in pieces if (b - a) * 2 >= 14]
            if not got:
                continue
            laid = np.concatenate(got)
            sign = 1 if side == 0 else -1
            q = p[laid] + nrm[laid] * (where[side, laid] * sign)[:, None]
            az = np.arctan2(-nrm[laid, 1] * sign, -nrm[laid, 0] * sign)
            out.append((q, np.full(len(q), K[kind]), az, np.full(len(q), gap * sides), gain[side, laid]))
    q, kind, az, gap, seen = (np.concatenate([o[k] for o in out]) for k in range(5))
    # Corners were served by both streets; the first, more important one keeps its lamp.
    drop = np.zeros(len(q), bool)
    pairs = cKDTree(q).query_pairs(30.0, output_type="ndarray")
    pairs = pairs[np.lexsort((pairs[:, 1], pairs[:, 0]))]
    d = np.hypot(*(q[pairs[:, 0]] - q[pairs[:, 1]]).T)
    for a, b in pairs[d < 0.42 * np.minimum(np.minimum(gap[pairs[:, 0]], gap[pairs[:, 1]]), 62)]:
        if not drop[a] and not drop[b]:
            drop[b] = True
    d, _ = mapped.query(q, distance_upper_bound=34)
    drop |= d < np.minimum(0.55 * gap, 33)
    k = ~drop & inside(q[:, 0], q[:, 1])
    return dict(e=q[k, 0], n=q[k, 1], kind=kind[k], az=az[k], seen=seen[k])


def special(r, mid):
    """Streets of downtown whose lamps are known from photographs: metres between lamps, sides, kind."""
    e, n = mid
    name = r["name"]
    if name == "Beale Street" and 330 < e < 1015:
        return 15, 2, "teardrop"
    if r["cl"] == "pedestrian":
        return (26, 2, "pendant") if 300 < e < 1000 and -700 < n < 800 else (32, 1, "acorn")
    if name == "South Main Street" and -1420 < n < -430:
        return 17, 2, "pendant"
    if name in ("Peabody Place", "Gayoso Avenue", "South Court Avenue", "Court Avenue") and 300 < e < 960:
        return 20, 2, "pendant"
    if name == "Riverside Drive" and n > -1650:
        return 24, 2, "acorn"
    if name.startswith("South Front") and -240 < n < 60:
        return 21, 2, "acorn"
    if 330 < e < 1050 and 1560 < n < 3700:  # Harbor Town
        return 30, 1, "acorn"
    if -330 < e < -40 and -1600 < n < -1120:  # South Bluffs
        return 32, 1, "posttop"
    return None


# ---------------------------------------------------------------------------------------------------------------------
# Everything that is not a street


def grid_in(poly, area_each, inset=2.0):
    """Lamps on a grid along the longer side of a car park, about one for every `area_each` square metres."""
    want = max(int(round(poly.area / area_each)), 1)
    box = shapely.minimum_rotated_rectangle(poly)
    if box.geom_type != "Polygon":
        return np.zeros((0, 2)), 0.0
    c = shapely.get_coordinates(box)
    u, v = c[1] - c[0], c[3] - c[0]
    if np.hypot(*v) > np.hypot(*u):
        u, v = v, u
    lu, lv = np.hypot(*u), np.hypot(*v)
    ang = float(np.arctan2(u[1], u[0]))
    if want == 1:
        p = shapely.get_coordinates(poly.representative_point())
        return p, ang
    fill = poly.area / max(lu * lv, 1)
    g = np.sqrt(area_each / max(fill, 0.35) * fill)
    nu, nv = max(int(round(lu / g)), 1), max(int(round(lv / g)), 1)
    a, b = np.meshgrid((np.arange(nu) + 0.5) / nu, (np.arange(nv) + 0.5) / nv)
    p = c[0] + a.reshape(-1, 1) * u + b.reshape(-1, 1) * v
    return p[shapely.contains_xy(poly.buffer(-inset), p[:, 0], p[:, 1])], ang


def car_parks(lamps, osm, footprints):
    lots = [a["g"] for a in osm["areas"] if a["tags"].get("amenity") == "parking" and a["tags"].get("parking") in ("surface", None)]
    aisle = [r["g"] for r in osm["roads"] if r["tags"].get("service") == "parking_aisle"]
    u = shapely.union_all(np.array(lots + list(shapely.buffer(np.array(aisle, dtype=object), 8.5, cap_style="flat", join_style="mitre")), dtype=object))
    parts = shapely.get_parts(u.buffer(3).buffer(-3))
    parts = parts[shapely.area(parts) > 500]
    tree = shapely.STRtree(footprints)
    have = cKDTree(lamps.xy())
    total = 0
    for g in parts:
        c = g.centroid
        if not inside(c.x, c.y):
            continue
        hit = tree.query(g, predicate="intersects")
        if len(hit):
            g = g.difference(shapely.union_all(footprints[hit]).buffer(1.5))
        for q in shapely.get_parts(g):
            if q.geom_type != "Polygon" or q.area < 450:
                continue
            total += q.area
            p, ang = grid_in(q, 1500 if q.area > 2200 else 1100)
            if len(p):
                p = p[have.query(p, distance_upper_bound=22)[0] > 21]
                lamps.add(p[:, 0], p[:, 1], "shoebox", ang, source=2)
    stamp(f"car parks: {total / 1e6:.1f} km2")
    return parts


def wall_lights(lamps, b):
    """Security lights along the walls of big work and shop buildings."""
    downtown = inside(b["e"], b["n"], DOWNTOWN)
    big = np.flatnonzero((b["area"] > 2200) & ~b["home"] & ~downtown & ~np.isin(b["kind"], ["stadium", "grandstand", "parking"]))
    for i in big:
        g = b["g"][i]
        for ring in [q.exterior for q in shapely.get_parts(g) if q.geom_type == "Polygon"]:
            L = ring.length
            m = int(L // 46)
            if m < 3:
                continue
            s = (np.arange(m) + 0.5) * L / m
            p = shapely.get_coordinates(shapely.line_interpolate_point(ring, s))
            a, c = (shapely.get_coordinates(shapely.line_interpolate_point(ring, (s + d) % L)) for d in (-1.0, 1.0))
            t = c - a
            out = np.stack([t[:, 1], -t[:, 0]], 1) * (1 if ring.is_ccw else -1)
            out /= np.maximum(np.hypot(*out.T), 1e-6)[:, None]
            lamps.add(p[:, 0] + out[:, 0] * 0.2, p[:, 1] + out[:, 1] * 0.2, "wallpack", np.arctan2(out[:, 1], out[:, 0]), source=2)
    return len(big)


def buildings():
    """Outline, area and use of every building."""
    import duckdb

    db = duckdb.connect()
    db.execute("LOAD spatial")
    rows = db.execute(f"""select ST_AsWKB(b.geometry), j.e, j.n, j.area_m2, coalesce(j.occ_cls, ''), coalesce(j.class, ''), coalesce(j.nsi_bg_med_year, 0)
        from '{RAW}/structures/buildings_r1_joined.parquet' j join '{RAW}/overture/building.parquet' b using (id)
        where coalesce(j.presence, '') not like '%gone%'""").fetchall()
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    g = shapely.transform(shapely.from_wkb(np.array([bytes(r[0]) for r in rows], dtype=object)), lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1))
    use, kind = np.array([r[4] for r in rows]), np.array([r[5] for r in rows])
    home = (use == "Residential") | np.isin(kind, ["house", "residential", "detached", "apartments", "garage", "garages", "shed", "terrace", "dormitory"])
    e, n, area, year = (np.array([r[k] for r in rows], np.float64) for k in (1, 2, 3, 6))
    return dict(g=g, e=e, n=n, area=area, home=home, use=use, kind=kind, year=year)


def on_wood(t, poles, b):
    """Small street lamps hang on the wooden poles of the overhead lines, except where the wires were buried from the start."""
    small = t["kind"] == K["cobra"]
    xy = np.c_[t["e"], t["n"]]
    d, _ = cKDTree(poles).query(xy, distance_upper_bound=3.0)
    known = b["year"] > 1900
    _, i = cKDTree(np.c_[b["e"], b["n"]][known]).query(xy)
    old = b["year"][known][i] < 1978
    wood = small & ((d < 3.0) | (old & (hashed(t["e"], t["n"]) < 0.86)))
    t["flags"] = t["flags"] | np.where(wood, 2, 0).astype(np.uint8)
    stamp(f"{int(wood.sum())} of {int(small.sum())} small street lamps hang on wooden poles")


def mapped_lamps(lamps, osm, streets, lots):
    """OpenStreetMap lamps, with a kind guessed from their mast, the street they stand at and what is around them."""
    p = [r for r in osm["points"] if r["tags"].get("highway") == "street_lamp"]
    xy = np.array([r["g"].coords[0] for r in p])
    mast = np.array([r["tags"].get("lamp_mount", "") or r["tags"].get("support", "") for r in p])
    keep = inside(xy[:, 0], xy[:, 1])
    xy, mast = xy[keep], mast[keep]
    run, d = streets.nearest(xy[:, 0], xy[:, 1], 70)
    cl = np.array([streets.runs[i]["cl"] if i >= 0 else "" for i in run])
    lot = np.zeros(len(xy), bool)
    lot[shapely.STRtree(lots).query(shapely.points(xy), predicate="within")[0]] = True
    kind = np.full(len(xy), K["cobra"])
    big = np.isin(cl, ["trunk", "primary", "secondary", "trunk_link", "primary_link", "secondary_link"])
    kind[big & (d < 32)] = K["arterial"]
    kind[np.char.startswith(cl.astype(str), "motorway") & (d < 40)] = K["highway"]
    kind[(d > 30) | lot] = K["shoebox"]
    kind[(mast == "straight_mast") & np.isin(cl, ["residential", "living_street", "pedestrian"]) & (d < 25)] = K["posttop"]
    kind[mast == "high_mast"] = K["highmast"]
    az = np.zeros(len(xy), np.float32)
    for i in np.unique(run[run >= 0]):
        m = run == i
        az[m] = azimuth(xy[m, 0], xy[m, 1], streets.runs[i]["g"])
    lamps.add(xy[:, 0], xy[:, 1], kind, az, source=0)
    stamp(f"mapped lamps: {len(xy)}, " + ", ".join(f"{KINDS[k]['name']} {c}" for k, c in zip(*np.unique(kind, return_counts=True))))
    return xy, kind


def filling_stations(lamps, osm):
    import duckdb

    at = [(a["g"].centroid.x, a["g"].centroid.y) for a in osm["areas"] + osm["points"] if a["tags"].get("amenity") == "fuel"]
    rows = duckdb.sql(f"select bbox.xmin, bbox.ymin from '{RAW}/overture/place.parquet' where basic_category = 'gas_station' and confidence > 0.6").fetchall()
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    x, y = t.transform(np.array([r[0] for r in rows]), np.array([r[1] for r in rows]))
    xy = np.array(at + list(zip(x, y)))
    roof = [a["g"] for a in osm["areas"] if a["tags"].get("building") == "roof" and 60 < a["g"].area < 1500]
    tree = shapely.STRtree(roof)
    done, m = [], 0
    for p in xy:
        if not inside(*p) or inside(*p, DOWNTOWN) or (done and np.min(np.hypot(*(np.array(done) - p).T)) < 70):
            continue
        done.append(p)
        i, d = tree.query_nearest(shapely.points(p), max_distance=45, return_distance=True, all_matches=False)
        if len(i):
            q, ang = grid_in(roof[i[0]], 45, 0.6)
            scale = 1.0
        else:
            q, ang, scale = p + np.array([[-5.0, -4], [5, -4], [-5, 4], [5, 4]]), 0.0, 1.5
        lamps.add(q[:, 0], q[:, 1], "canopy", ang, source=1 if len(i) else 2, scale=scale)
        m += len(q)
    stamp(f"filling stations: {len(done)} with {m} canopy lights")


def yards(lamps, osm, footprints):
    """Masts of the airport ramps (measured), rail yards and goods yards (by rule), substations."""
    air = json.loads((RAW / "air/mem_airport.json").read_text())
    stand = {s[0]: (s[2], s[3]) for s in air["stands"]["items"]}
    middle = np.array(list(stand.values()))
    for e, n, h, who, _ in air["ramp_masts"]["items"]:
        ids = [w for w in (who or "").split("/") if w in stand]
        t = np.mean([stand[w] for w in ids], 0) if ids else middle[np.argmin(np.hypot(*(middle - [e, n]).T))]
        lamps.add(e, n, "mast", np.arctan2(t[1] - n, t[0] - e), source=1, scale=1.0 if h > 15 else 0.4)
    m = 0
    tree = shapely.STRtree(footprints)
    for a in osm["areas"]:
        t, g = a["tags"], a["g"]
        c = g.centroid
        if not inside(c.x, c.y):
            continue
        if t.get("landuse") == "railway" and g.area > 40000:
            p, ang = grid_in(g, 15000, 4)
            if len(p):
                p = p[[len(tree.query(shapely.points(q).buffer(3), predicate="intersects")) == 0 for q in p]]
                lamps.add(p[:, 0], p[:, 1], "mast", ang + np.pi / 2 * (1 - 2 * (hashed(p[:, 0], p[:, 1]) > 0.5)), source=2, scale=0.7)
                m += len(p)
        elif t.get("power") == "substation":
            p, ang = grid_in(g, max(900, g.area / 8), 1)
            lamps.add(p[:, 0], p[:, 1], "shoebox", ang, source=2, scale=0.5)
        elif t.get("man_made") == "wastewater_plant" or t.get("landuse") == "port":
            p, ang = grid_in(g, 9000, 4)
            lamps.add(p[:, 0], p[:, 1], "shoebox", ang, source=2)
    stamp(f"airport masts {len(air['ramp_masts']['items'])}, rail yard masts {m}")


# Light towers of AutoZone Park: middle of the lamp rack and its top above the ground, read from the 2017 lidar surface.
BALLPARK = [(962.7, -149.9, 40.1), (1063.1, -183.2, 40.0), (1075.5, -210.9, 39.6), (1081.8, -277.3, 39.4), (914.4, -187.3, 44.0), (934.3, -286.6, 45.4), (999.6, -307.7, 45.3)]
BALLPARK_FIELD = (1003.0, -232.0)
# Light banks on the rim of the Simmons Bank Liberty Stadium: read off the 2025 aerial photo and photographs, not measured.
STADIUM = [(7582, -2558), (7624, -2596), (7638, -2652), (7612, -2716), (7447, -2608), (7432, -2658), (7450, -2712), (7494, -2744)]
STADIUM_FIELD = (7529.5, -2648.8)


def event_lights(lamps, osm, streets):
    """Floodlights of ballpark and stadium, and the billboards that are mapped (their two faces look along the road)."""
    top = KINDS[K["tower"]]["h"] + 3.7
    ground = Raster("ground/r0_1m.tif")
    e, n, h = np.array(BALLPARK).T
    z = ground(e, n) - GAUGE_ZERO
    lamps.add(e, n, "tower", np.arctan2(BALLPARK_FIELD[1] - n, BALLPARK_FIELD[0] - e), source=1, base=np.where(np.isfinite(z), z, 17.0) + h - top)
    e, n = np.array(STADIUM, float).T
    lamps.add(e, n, "stadium", np.arctan2(STADIUM_FIELD[1] - n, STADIUM_FIELD[0] - e), source=2)
    p = np.array([r["g"].coords[0] for r in osm["points"] if r["tags"].get("advertising") == "billboard"])
    p = p[inside(p[:, 0], p[:, 1])]
    run, d = streets.nearest(p[:, 0], p[:, 1], 150)
    for (e, n), i in zip(p, run):
        turn = 0.0
        if i >= 0:
            g = streets.runs[i]["g"]
            s = shapely.line_locate_point(g, shapely.points(e, n))
            a, b = shapely.get_coordinates(shapely.line_interpolate_point(g, [max(s - 5, 0), min(s + 5, g.length)]))
            turn = np.arctan2(b[1] - a[1], b[0] - a[0])
        lamps.add([e, e], [n, n], "billboard", [turn, turn + np.pi], source=0)
    stamp(f"floodlights: {len(BALLPARK)} towers at the ballpark, {len(STADIUM)} banks at the stadium; {len(p)} billboards")


def paths(lamps, osm):
    """Small lamps along lit walks: parks on the river, campuses, everything tagged as lit."""
    have = cKDTree(lamps.xy())
    parks = [shapely.box(-700, -1560, 120, -470), shapely.box(-90, -260, 260, 640), shapely.box(300, -420, 420, 330)]
    campus = [a["g"] for a in osm["areas"] if a["tags"].get("amenity") in ("university", "college", "hospital")]
    zone = shapely.union_all(np.array(campus, dtype=object))
    shapely.prepare(zone)
    out = []
    for r in osm["roads"]:
        t = r["tags"]
        if t.get("highway") not in ("footway", "path", "cycleway", "steps") or t.get("footway") in ("sidewalk", "crossing") or r["g"].length < 18 or t.get("lit") == "no" or t.get("bridge", "no") != "no":
            continue
        c = r["g"].interpolate(0.5, normalized=True)
        kind = "path" if any(b.contains(c) for b in parks) else "globe" if zone.contains(c) else "acorn" if t.get("lit") == "yes" else None
        if kind:
            s, p, nrm = frame(r["g"], 27 if kind == "path" else 32)
            p = p + nrm * 1.9
            out.append((p, kind, np.arctan2(-nrm[:, 1], -nrm[:, 0])))
    kept = []
    for p, kind, az in out:
        k = np.array([have.query(q, distance_upper_bound=16)[0] > 15 and (not kept or min(np.hypot(*(np.array(kept[-400:]) - q).T)) > 19) for q in p])
        if k.any():
            lamps.add(p[k, 0], p[k, 1], kind, az[k], source=2)
            kept.extend(p[k].tolist())
    stamp(f"walks: {len(kept)}")


def bridge_lamps(lamps):
    """Lamp posts of the Interstate 40 bridge, from lidar and photographs. They stand on the deck."""
    f = RAW.parent / "research/bridges.json"
    if not f.exists():
        return
    b = json.loads(f.read_text())["bridges"]["hernando_de_soto"]["lights"]["roadway"]["poles"]
    e, n = np.array([p["X"] for p in b], float), np.array([-p["Z"] for p in b], float)
    top = np.array([p["lamp_Y"] for p in b], float)
    north = np.array([p["side"] == "N" for p in b])
    lamps.add(e, n, "highway", np.where(north, -np.pi / 2, np.pi / 2), source=1, base=top - KINDS[K["highway"]]["h"], flags=1)
    stamp(f"bridge lamps: {len(b)}")


def base_heights(lamps, streets):
    """Ground under every post, or the deck of the bridge that carries it."""
    t = lamps.table()
    e, n, z = t["e"], t["n"], t["base"].astype(np.float64)
    near, far = Raster("ground/r0_1m.tif"), Raster("ground/r1_4m.tif")
    need = np.flatnonzero(~np.isfinite(z))
    order = need[np.lexsort((np.floor(e[need] / 1000), np.floor(n[need] / 1000)))]
    g = near(e[order], n[order])
    bad = ~np.isfinite(g)
    g[bad] = far(e[order][bad], n[order][bad])
    z[order] = g - GAUGE_ZERO
    # Bridges: the deck runs straight from abutment to abutment.
    bridges = [r for r in streets.runs if r["bridge"] and r["g"].length > 12]
    tree = shapely.STRtree([r["g"] for r in bridges])
    on = np.flatnonzero(np.isin(t["kind"], [K["cobra"], K["arterial"], K["highway"]]) & (t["flags"] == 0))
    i, d = tree.query_nearest(shapely.points(e[on], n[on]), max_distance=15, return_distance=True, all_matches=False)
    lifted = 0
    for a, k, dist in zip(on[i[0]], i[1], d):
        r = bridges[k]
        if dist > r["w"] / 2 + 3:
            continue
        s = shapely.line_locate_point(r["g"], shapely.points(e[a], n[a]))
        if s < 3 or s > r["g"].length - 3:
            continue
        c = shapely.get_coordinates(shapely.line_interpolate_point(r["g"], [0, r["g"].length]))
        h = far(c[:, 0], c[:, 1]) - GAUGE_ZERO
        deck = h[0] + (h[1] - h[0]) * s / r["g"].length
        if deck > z[a] + 1.5:
            z[a], lifted = deck, lifted + 1
    t["base"] = np.where(np.isfinite(z), z, 0).astype(np.float32)
    stamp(f"heights: {lifted} lamps stand on bridges, {int((~np.isfinite(z)).sum())} without ground")
    return t


def memphis():
    import duckdb

    rows = duckdb.sql(f"select geometry, names.\"primary\" from '{RAW}/overture/division_area.parquet' where subtype = 'locality' and names.\"primary\" in ('Memphis', 'Bartlett')").fetchall()
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    return {r[1]: shapely.transform(shapely.from_wkb(bytes(r[0])), lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1)) for r in rows}


def pack(t):
    """lamps.bin, gzip: "LMP1", cells u32, lamps u32; per cell x i16, y i16, count u32; then one plane after another for
    all lamps in cell order: east low, east high, north low, north high (1/40 m in the cell), base low, base high (cm above
    -40, difference to the lamp before), kind, azimuth (256 per turn), light (1/64 of the kind's), flags (1 stands on a bridge that has its own posts, 2 on a
    wooden pole, 16 measured, 32 placed by rule)."""
    e, n = t["e"], t["n"]
    cx, cy = np.floor(e / CELL).astype(int), np.floor(n / CELL).astype(int)
    u, v = np.clip(np.round((e - cx * CELL) * 40), 0, 51199).astype(np.uint32), np.clip(np.round((n - cy * CELL) * 40), 0, 51199).astype(np.uint32)
    code = np.zeros(len(e), np.uint64)
    for b in range(9):
        code |= ((u.astype(np.uint64) >> np.uint64(b + 7)) & np.uint64(1)) << np.uint64(2 * b)
        code |= ((v.astype(np.uint64) >> np.uint64(b + 7)) & np.uint64(1)) << np.uint64(2 * b + 1)
    order = np.lexsort((code, cx, cy))
    cx, cy, u, v = cx[order], cy[order], u[order], v[order]
    key = np.stack([cx, cy], 1)
    start = np.flatnonzero(np.r_[True, (np.diff(key, axis=0) != 0).any(1)])
    count = np.diff(np.r_[start, len(e)])
    z = np.clip(np.round((t["base"][order] + 40) * 100), 0, 65535).astype(np.int64)
    dz = (np.diff(np.r_[0, z]) & 0xFFFF).astype(np.uint16)
    az = (np.round(t["az"][order] / (2 * np.pi) * 256).astype(np.int64) & 255).astype(np.uint8)
    lum = np.clip(np.round(t["scale"][order] * 64), 1, 255).astype(np.uint8)
    head = np.array([len(start), len(e)], "<u4").tobytes()
    cells = np.zeros(len(start), np.dtype([("x", "<i2"), ("y", "<i2"), ("n", "<u4")]))
    cells["x"], cells["y"], cells["n"] = cx[start], cy[start], count
    planes = [u & 255, u >> 8, v & 255, v >> 8, dz & 255, dz >> 8, t["kind"][order], az, lum, t["flags"][order] | (t["source"][order] << 4)]
    return b"LMP1" + head + cells.tobytes() + b"".join(np.asarray(a, np.uint8).tobytes() for a in planes)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--poles", help="folder with the packed downtown points: look for poles there first")
    a.add_argument("--stretch", type=float, default=STRETCH)
    a.add_argument("--out", default=str(OUT / "light"))
    o = a.parse_args()
    if o.poles:
        find_poles(o.poles)
    osm = load_osm()
    stamp("streets and points read")
    b = buildings()
    stamp(f"{len(b['g'])} buildings")
    streets = Streets(osm)
    lamps = Lamps()
    lots = shapely.get_parts(shapely.union_all(np.array([a["g"] for a in osm["areas"] if a["tags"].get("amenity") == "parking" and a["g"].area > 700], dtype=object)))
    mapped, _ = mapped_lamps(lamps, osm, streets, lots)
    bridge_lamps(lamps)
    power = np.array([r["g"].coords[0] for r in osm["points"] if r["tags"].get("power") == "pole"])
    poles = [np.c_[power, np.full(len(power), 0.6)]]
    f = RAW / "lidar/points/r0_poles.npy"
    if f.exists():
        q = np.load(f)
        h = q[:, 2]
        worth = np.where((h > 6.5) & (h < 15), 0.9, np.where((h > 3.2) & (h <= 6.5), 0.65, 0.1)) * np.where(q[:, 9] > 0, 0.25, 1.0)
        poles.append(np.c_[q[:, :2], worth])
        stamp(f"{len(q)} poles from lidar")
    poles = np.concatenate(poles)
    homes = np.c_[b["e"], b["n"]][b["area"] > 40]
    city = memphis()
    laid = lay_streets(streets, mapped, poles, homes, o.stretch, special)
    lamps.add(laid["e"], laid["n"], laid["kind"], laid["az"], source=np.where(laid["seen"] > 0.5, 1, 2))
    xy = lamps.xy()
    public = {k: int(shapely.contains_xy(g, xy[:, 0], xy[:, 1]).sum()) for k, g in city.items()}
    stamp(f"street lamps: {len(xy)}, of these {public} (counted by the utility: Memphis {CITY_LAMPS}, Bartlett 8433)")
    foot = b["g"][b["area"] > 60]
    car_parks(lamps, osm, foot)
    filling_stations(lamps, osm)
    yards(lamps, osm, foot)
    stamp(f"{wall_lights(lamps, b)} buildings with wall lights")
    paths(lamps, osm)
    event_lights(lamps, osm, streets)
    del osm, foot, lots
    b = {k: b[k] for k in ("e", "n", "year")}
    t = base_heights(lamps, streets)
    on_wood(t, power, b)
    k = inside(t["e"], t["n"])
    t = {n: v[k] for n, v in t.items()}
    for i, c in zip(*np.unique(t["kind"], return_counts=True)):
        stamp(f"  {KINDS[i]['name']:9s} {c:7d}  {c * KINDS[i]['klm'][1] / 1000:7.1f} Mlm on the ground")
    np.savez(RAW / "lights.npz", **t)
    raw = pack(t)
    out = gz(raw)
    from pathlib import Path

    Path(o.out).mkdir(parents=True, exist_ok=True)
    (Path(o.out) / "lamps.bin").write_bytes(out)
    stamp(f"{len(t['e'])} lamps, {len(raw)} bytes, {len(out)} packed")


if __name__ == "__main__":
    main()
