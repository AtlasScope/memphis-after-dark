"""Every lamp of the city: where it stands, what kind it is and how it shines.

    python pipeline/lights.py              lamps.bin in public/data/light and MAD_RAW/lights.npz for lightmap.py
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
from pathlib import Path

import numpy as np
import pyproj
import rasterio
import shapely
from numba import njit
from rasterio.windows import from_bounds
from scipy import ndimage
from scipy.spatial import cKDTree

from common import GAUGE_ZERO, LOCAL_CRS, OUT, RAW, gz, to_local
from lamp_places import Kerbs, below, parapet, settle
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
    dict(name="highway", h=12.4, arm=3.4, spread=[1.8, 1.5, 0.8, 0.35, 2.6], klm=[24, 21], size=0.24, own="city", map=0),
    dict(name="highmast", h=33, arm=0.9, spread=[2.0, 2.0, 2.0, 0, 2.4], klm=[520, 340], size=0.9, own="city", map=0),
    dict(name="posttop", h=4.2, arm=0, spread=[2.2, 2.2, 2.2, 0, 2.2], klm=[3.0, 2.6], size=0.18, own="city", map=0),
    dict(name="acorn", h=4.0, arm=0, spread=[2.3, 2.3, 2.3, 0, 2.2], klm=[3.6, 3.2], size=0.19, own="city", map=0),
    dict(name="pendant", h=4.1, arm=0.75, spread=[1.8, 1.8, 1.6, 0.1, 2.5], klm=[4.2, 4.0], size=0.15, own="city", map=0),
    dict(name="teardrop", h=7.4, arm=1.7, spread=[1.9, 1.5, 1.3, 0.1, 2.4], klm=[8.5, 7.5], size=0.21, own="city", map=0),
    dict(name="shoebox", h=9.2, arm=0.6, spread=[1.7, 1.7, 1.7, 0, 2.8], klm=[24, 27], size=0.24, own="private", map=1),
    dict(name="wallpack", h=5.2, arm=0.25, spread=[1.9, 1.7, 0.05, 0.15, 2.5], klm=[4.0, 5.0], size=0.14, own="private", map=1),
    dict(name="canopy", h=4.7, arm=0, spread=[1.1, 1.1, 1.1, 0, 2.6], klm=[11, 14], size=0.22, own="private", map=1),
    dict(name="mast", h=25, arm=0.8, spread=[1.3, 1.7, 0.45, 0.6, 2.4], klm=[130, 150], size=0.7, own="private", map=1),
    dict(name="tower", h=40.5, arm=1.4, spread=[1.1, 1.0, 0.9, 1.7, 3.0], klm=[2600, 2600], size=2.6, own="event", map=1),
    dict(name="path", h=3.6, arm=0, spread=[1.7, 1.7, 1.7, 0, 2.6], klm=[1.3, 1.5], size=0.11, own="city", map=0),
    dict(name="globe", h=3.3, arm=0, spread=[2.6, 2.6, 2.6, 0, 2.2], klm=[1.7, 1.7], size=0.17, own="private", map=0),
    dict(name="stadium", h=46, arm=1.4, spread=[1.0, 0.9, 0.8, 1.7, 3.0], klm=[3400, 3400], size=2.6, own="stadium", map=1),
    dict(name="billboard", h=12.5, arm=1.2, spread=[1.3, 1.6, 0.9, 0.5, 2.4], klm=[7, 6], size=2.2, own="private", map=1),
    dict(name="lantern", h=4.5, arm=0, spread=[2.3, 2.3, 2.3, 0, 2.2], klm=[2.8, 2.8], size=0.19, own="private", map=0),
    dict(name="works", h=14, arm=0, spread=[2.0, 2.0, 2.0, 0, 2.2], klm=[5.0, 5.5], size=0.16, own="private", map=0),
    dict(name="yard", h=8.3, arm=2.0, spread=[2.1, 1.5, 1.0, 0.25, 2.4], klm=[5.5, 5.0], size=0.17, own="private", map=1),
    dict(name="town", h=9, arm=0, spread=[2.0, 2.0, 2.0, 0, 2.4], klm=[45, 45], size=0.2, own="private", map=0),
    # Blue flashes of 150 candela that give the street no light worth mentioning
    dict(name="skycop", h=6.0, arm=0.45, spread=[2.0, 2.0, 2.0, 0, 2.4], klm=[0.001, 0.001], size=0.11, own="police", map=1),
    # Riverside Drive north of Beale Street: two lamps on one tall post, stored as two lamps back to back
    dict(name="twin", h=8.9, arm=1.15, spread=[2.0, 1.6, 1.2, 0.1, 2.4], klm=[8.5, 7.0], size=0.21, own="city", map=0),
    # Light towers of the goods yards, a hundred to a hundred and fifty feet high
    dict(name="yardmast", h=31, arm=0.9, spread=[2.0, 2.0, 2.0, 0, 2.4], klm=[430, 430], size=0.85, own="private", map=1),
]
# down, strongest, level, up; old lamp then new lamp
SHAPES = {
    "cutoff": [[0.20, 0.42, 0.10, 0.018], [0.22, 0.42, 0.03, 0.0015]],
    "globe": [[0.10, 0.15, 0.15, 0.11], [0.12, 0.17, 0.15, 0.07]],
    "flood": [[0.22, 0.45, 0.08, 0.004], [0.22, 0.45, 0.05, 0.002]],
    "panel": [[0.02, 0.7, 1.2, 0.8], [0.02, 0.8, 1.4, 0.9]],
    "flash": [[20, 110, 150, 120], [20, 110, 150, 120]],
}
SHAPE_OF = dict(posttop="globe", acorn="globe", globe="globe", lantern="globe", teardrop="globe", twin="globe", works="globe", mast="flood", tower="flood", stadium="flood", highmast="flood", yardmast="flood", billboard="panel", skycop="flash")
for k in KINDS:
    k["cd"] = SHAPES[SHAPE_OF.get(k["name"], "cutoff")]
K = {k["name"]: i for i, k in enumerate(KINDS)}

CELL = 1280.0  # lamps are stored by cells of the common quadtree, level 6
AREA = (-20480.0, -20480.0, 25600.0, 20480.0)  # where the 4 m ground reaches
CORE = (-3500.0, -4500.0, 3000.0, 3500.0)
DOWNTOWN = (150.0, -1350.0, 1150.0, 1000.0)
CITY_LAMPS = 77330  # high pressure sodium lamps to be replaced, MLGW, August 2022
STRETCH = 0.86  # narrows the measured spacing until the number of street lamps in Memphis is CITY_LAMPS or a little more

# Beside the interstates some lamps still burned amber on the evening of 24 December 2026, three years after the city had
# changed its own: seen in the pictures of the state's traffic cameras, which show white ones elsewhere. Ends of the
# stretches, east and north; everything within 300 m counts. src/render/chunks/mad_lightmap.glsl has the same list.
AMBER = [
    (-3000, 898, -50, 898),  # I-40 on the Hernando de Soto Bridge and west of it
    (6800, -7590, 8000, -7555),  # I-240 from Airways
    (8000, -7555, 9450, -7190),  # ... to Lamar
    (2800, -4900, 2830, -3700),  # I-240 at South Parkway
    (3790, 2950, 3900, 4300),  # I-40 east of Chelsea
    (3400, 5180, 5300, 5250),  # high masts where US 51 leaves I-40
    (19900, 3120, 20900, 3670),  # I-40 at Whitten
    (11450, -7150, 12050, -7260),  # high masts of I-240 at Getwell
]


def near_lines(e, n, lines, width=300):
    """Which points lie within a distance of any of some straight lines."""
    near = np.zeros(len(e), bool)
    for x0, y0, x1, y1 in lines:
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((e - x0) * dx + (n - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        near |= np.hypot(e - x0 - t * dx, n - y0 - t * dy) < width
    return near


STREETS = {
    # class: width kerb to kerb, metres between lamps along the street (both sides together), sides, kind. The metres are
    # those between the lamps that OpenStreetMap has: 16,182 of them beside 1,000 streets.
    "motorway": (15, 74, 1, "highway"),
    "motorway_link": (8, 57, 1, "highway"),
    "trunk": (19, 58, 2, "arterial"),
    "trunk_link": (8, 55, 1, "arterial"),
    "primary": (18, 55, 2, "arterial"),
    "primary_link": (8, 55, 1, "arterial"),
    "secondary": (15.5, 60, 2, "arterial"),
    "secondary_link": (8, 56, 1, "arterial"),
    "tertiary": (11.5, 64, 1, "cobra"),
    "tertiary_link": (8, 58, 1, "cobra"),
    "unclassified": (8.5, 62, 1, "cobra"),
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

    def drop(self, gone):
        """Takes out the lamps for which gone(e, n, kind, source, flags) is true."""
        self.parts = [tuple(c[keep] for c in p) for p in self.parts for keep in [~gone(p[0], p[1], p[2], p[4], p[7])]]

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
        rule, district = special(r, mid), inside(mid[0], mid[1], DOWNTOWN)
        if rule and not rule[0]:
            continue
        if rule:
            gap, sides, kind = rule
        elif district:  # the business district is lit twice as well as the streets around it
            gap, sides, kind = (31, 2, "arterial") if cl in ("primary", "secondary", "trunk", "tertiary") else (29, 1, "cobra")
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
        empty = (built < 2) & (not district)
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
        return (17, 2, "pendant") if 300 < e < 1000 and -700 < n < 800 else (32, 1, "acorn")
    if name == "South Main Street" and -1420 < n < -430:
        return 17, 2, "pendant"
    if name in ("Peabody Place", "Gayoso Avenue", "South Court Avenue", "Court Avenue") and 300 < e < 960:
        return 20, 2, "pendant"
    if name == "Riverside Drive" and -1700 < n < 760:
        return 0, 0, ""  # riverside() has these one by one
    if name.startswith("South Front") and -240 < n < 60:
        return 21, 2, "acorn"
    if 330 < e < 1050 and 1560 < n < 3700:  # Harbor Town
        return 30, 1, "acorn"
    if -330 < e < -40 and -1600 < n < -1120:  # South Bluffs
        return 32, 1, "posttop"
    return None


# North of Beale Street the lidar of 2017 saw the posts on the river side: 9.3 m high and 29.6 m apart, this one among them.
# In a photograph of January 2015 the other side has the same ones, all with one lamp over the street and one behind the post.
# The two towards the corner of Beale Street stand wider apart.
TWIN = dict(seen=(163.5, -419.0), gap=29.6, corner=[(103.4, -494.6), (86.0, -523.6)])


def riverside(lamps, streets):
    """The posts of Riverside Drive. South of Beale Street each was read off the picture of June 2025, taken while the street
    was rebuilt: 42.5 m apart on both sides, one teardrop lamp on a curved arm."""
    f = RAW / "traffic/riverside_drive_layout.json"
    count = [0, 0]
    if f.exists():
        d = json.loads(f.read_text())
        middle = shapely.LineString(d["lines_xy"]["double_yellow_centre"])
        rows = np.array([(*p["xy"], 1 if p["seen"] else 2) for side in ("park_side", "bluff_side") for p in d["lamps"][side]], float)
        lamps.add(rows[:, 0], rows[:, 1], "teardrop", azimuth(rows[:, 0], rows[:, 1], middle), source=rows[:, 2])
        count[0] = len(rows)
    for r in streets.runs:
        if r["name"] != "Riverside Drive" or r["oneway"] or not -500 < r["g"].centroid.y < 760:
            continue
        g, gap = r["g"], TWIN["gap"]
        at = shapely.line_locate_point(g, shapely.Point(TWIN["seen"]))
        s = np.arange(at % gap, g.length, gap)
        p = shapely.get_coordinates(shapely.line_interpolate_point(g, s))
        u = shapely.get_coordinates(shapely.line_interpolate_point(g, np.minimum(s + 2, g.length))) - shapely.get_coordinates(shapely.line_interpolate_point(g, np.maximum(s - 2, 0)))
        u /= np.hypot(*u.T)[:, None]
        for side in (-1, 1):
            q = p + np.c_[-u[:, 1], u[:, 0]] * side * (r["w"] / 2 + 0.8)
            back = np.arctan2(q[:, 1] - p[:, 1], q[:, 0] - p[:, 0])
            lamps.add(np.r_[q[:, 0], q[:, 0]], np.r_[q[:, 1], q[:, 1]], "twin", np.r_[back + np.pi, back], source=1 if q[0, 0] < p[0, 0] else 2)
            count[1] += len(q)
    e, n = np.array(TWIN["corner"]).T
    across = np.full(len(e), np.radians(143.0))
    lamps.add(np.r_[e, e], np.r_[n, n], "twin", np.r_[across, across + np.pi], source=1)
    count[1] += len(e)
    stamp(f"Riverside Drive: {count[0]} posts with one lamp, {count[1]} with two")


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


def car_parks(lamps, osm, footprints, poles):
    """Lamps on car parks: where the lidar saw a pole of the right height downtown, there; elsewhere in rows, as they are laid
    out, though not to the centimetre and not every one in place."""
    lots = [a["g"] for a in osm["areas"] if a["tags"].get("amenity") == "parking" and a["tags"].get("parking") in ("surface", None)]
    aisle = [r["g"] for r in osm["roads"] if r["tags"].get("service") == "parking_aisle"]
    u = shapely.union_all(np.array(lots + list(shapely.buffer(np.array(aisle, dtype=object), 8.5, cap_style="flat", join_style="mitre")), dtype=object))
    parts = shapely.get_parts(u.buffer(3).buffer(-3))
    parts = parts[shapely.area(parts) > 500]
    tree = shapely.STRtree(footprints)
    have = cKDTree(lamps.xy())
    poles = poles[have.query(poles, distance_upper_bound=6)[0] > 5]
    standing = shapely.STRtree(shapely.points(poles))
    total = found = 0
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
            # Owners differ: some lots are bright, some dim, and one small one in twelve has no working lamp.
            luck, mood = float(hashed(c.x, c.y)), float(hashed(c.y, c.x))
            own = poles[standing.query(q, predicate="contains")]
            if len(own):
                lamps.add(own[:, 0], own[:, 1], "shoebox", ang, source=1, scale=0.55 + 0.95 * mood)
                found += len(own)
            if len(p) and (luck > 1 / 12 or g.area > 4000):
                p = p[have.query(p, distance_upper_bound=22)[0] > 21]
                if len(own) and len(p):
                    p = p[cKDTree(own).query(p)[0] > 24]
                a, b = hashed(p[:, 0], p[:, 1]), hashed(p[:, 1], p[:, 0])
                p = p + (np.stack([a, b], 1) - 0.5) * 3.2
                k = hashed(p[:, 0], p[:, 1], np.full(len(p), 7)) > (0.07 if len(p) > 3 else 0)
                lamps.add(p[k, 0], p[k, 1], "shoebox", ang, source=2, scale=(0.55 + 0.95 * mood) * (0.86 + 0.28 * a[k]))
    stamp(f"car parks: {total / 1e6:.1f} km2, {found} lamps stand where the lidar saw a pole")
    return parts


def wall_lights(lamps, b):
    """Security lights along the walls of big work and shop buildings."""
    downtown = inside(b["e"], b["n"], DOWNTOWN)
    big = np.flatnonzero((b["area"] > 2200) & ~b["home"] & ~downtown & ~np.isin(b["kind"], ["stadium", "grandstand", "parking", "roof"]))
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


def buildings(where="true"):
    """Outline, area, use and height of every building, or of those a condition picks out."""
    import duckdb

    db = duckdb.connect()
    db.execute("LOAD spatial")
    rows = db.execute(f"""select ST_AsWKB(b.geometry), j.e, j.n, j.area_m2, coalesce(j.occ_cls, ''), coalesce(j.class, ''), coalesce(j.nsi_bg_med_year, 0),
        coalesce(j.tagged_height_m, if(j.nga_h_mean > 2, j.nga_h_mean, null), j.ml_height_m, j.num_floors * 3.4, j.nsi_story * 3.2 + 1, 4.5), coalesce(j.source, '')
        from '{RAW}/structures/buildings_r1_joined.parquet' j join '{RAW}/overture/building.parquet' b using (id)
        where coalesce(j.presence, '') not like '%gone%' and {where}""").fetchall()
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    g = shapely.transform(shapely.from_wkb(np.array([bytes(r[0]) for r in rows], dtype=object)), lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1))
    use, kind = np.array([r[4] for r in rows]), np.array([r[5] for r in rows])
    home = (use == "Residential") | np.isin(kind, ["house", "residential", "detached", "apartments", "garage", "garages", "shed", "terrace", "dormitory"])
    e, n, area, year, h = (np.array([r[k] for r in rows], np.float64) for k in (1, 2, 3, 6, 7))
    return dict(g=g, e=e, n=n, area=area, home=home, use=use, kind=kind, year=year, h=h, mapped=np.array([r[8] == "OpenStreetMap" for r in rows]))


def homes(b):
    """East, north and rough area of every house. The table of buildings ends 10 km north and 18 km south of downtown; from
    there on Overture has them up to 17 km north."""
    import duckdb

    w, s, e, n = "bbox.xmin", "bbox.ymin", "bbox.xmax", "bbox.ymax"
    r = duckdb.sql(f"SELECT ({w} + {e}) / 2 x, ({s} + {n}) / 2 y, ({e} - {w}) * 91200 * ({n} - {s}) * 110950 * 0.7 a FROM '{RAW}/overture/building.parquet'").fetchnumpy()
    x, y = to_local(np.asarray(r["x"], np.float64), np.asarray(r["y"], np.float64))
    k = ~inside(x, y, (b["e"].min(), b["n"].min(), b["e"].max(), b["n"].max())) & inside(x, y)
    return np.concatenate([np.c_[b["e"], b["n"], b["area"]], np.c_[x, y, r["a"]][k]])


def on_wood(t, poles, b):
    """Small street lamps hang on the wooden poles of the overhead lines, except where the wires were buried from the start."""
    small = t["kind"] == K["cobra"]
    xy = np.c_[t["e"], t["n"]]
    d, _ = cKDTree(poles).query(xy, distance_upper_bound=3.0)
    known = b["year"] > 1900
    _, i = cKDTree(np.c_[b["e"], b["n"]][known]).query(xy)
    old = b["year"][known][i] < 1978
    x0, y0, x1, y1 = DOWNTOWN  # the network under these streets was buried long ago
    centre = (t["e"] > x0) & (t["e"] < x1) & (t["n"] > y0) & (t["n"] < y1)
    wood = small & ((d < 3.0) | (old & ~centre & (hashed(t["e"], t["n"]) < 0.86)))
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
    big |= (cl == "tertiary") & inside(xy[:, 0], xy[:, 1], DOWNTOWN)
    kind[big & (d < 32)] = K["arterial"]
    kind[np.char.startswith(cl.astype(str), "motorway") & (d < 40)] = K["highway"]
    kind[(d > 30) | lot] = K["shoebox"]
    kind[(mast == "straight_mast") & np.isin(cl, ["residential", "living_street", "pedestrian"]) & (d < 25)] = K["posttop"]
    kind[mast == "high_mast"] = K["highmast"]
    az = np.zeros(len(xy), np.float32)
    for i in np.unique(run[run >= 0]):
        m = run == i
        az[m] = azimuth(xy[m, 0], xy[m, 1], streets.runs[i]["g"])
    # High masts are 28 to 46 m high; the lidar knows about half of them.
    base, tall = np.full(len(xy), np.nan), Tall()
    for i in np.flatnonzero(kind == K["highmast"]):
        box = np.r_[xy[i] - 8, xy[i] + 8]
        hit = tall.towers(*box, 20.0) if tall.covers(*box) else ()
        if len(hit):
            base[i] = tall.base(xy[i : i + 1, 0], xy[i : i + 1, 1], hit[0][2], "highmast")[0]
    lamps.add(xy[:, 0], xy[:, 1], kind, az, source=0, base=base)
    stamp(f"mapped lamps: {len(xy)}, height of {int(np.isfinite(base).sum())} masts measured, " + ", ".join(f"{KINDS[k]['name']} {c}" for k, c in zip(*np.unique(kind, return_counts=True))))
    return xy, kind


# A filling station whose roof is in no map gets one in pieces: metres along the row of pumps and across it.
PUMPS = (5.5, 6.4)
RING = [(0, 0), *((8 * np.cos(a), 8 * np.sin(a)) for a in np.arange(8) * np.pi / 4)]


def open_roofs(b):
    """Roofs on posts, over pumps, drives and parked cars: their outlines where the app draws them, and how high the top is."""
    k = np.flatnonzero((b["kind"] == "roof") & (b["area"] > 50) & (b["area"] < 1500))
    top, low, out = Raster("lidar/r1_dsm_2m.tif"), Raster("lidar/r1_dtm_2m.tif"), []
    roofs = outlines({n: b[n][k] for n in ("g", "area", "mapped")})
    for g, told in zip(roofs, b["h"][k]):
        q = grid_in(g, 9, 1.0)[0]
        h = top(q[:, 0], q[:, 1]) - low(q[:, 0], q[:, 1]) if len(q) else np.array([np.nan])
        h = np.median(h[np.isfinite(h)]) if np.isfinite(h).any() else 0
        out.append(h if 2.8 < h < 9 else np.clip(told, 4.5, 6.5))
    return roofs, np.array(out)


def filling_stations(lamps, osm, b, kerbs):
    """Lights under the roofs over the pumps. The place given for a station is often a point in its shop or on the street, so the
    lamps go under the nearest mapped roof, else to where the lidar of 2017 saw one, else over the forecourt: free ground close
    to the street and to that point. In the last two cases every lamp brings its piece of the roof along (flag 2)."""
    import duckdb

    at = [(a["g"].centroid.x, a["g"].centroid.y) for a in osm["areas"] + osm["points"] if a["tags"].get("amenity") == "fuel"]
    # Also listed: fuel terminals, a supplier of towboats, truck scales, oil changes and offices of oil dealers.
    other = "boat|terminal|jiffy lube|cat scale|oil co( |$)|oil company|454 wisconsin"
    rows = duckdb.sql(f"""select bbox.xmin, bbox.ymin from '{RAW}/overture/place.parquet' where basic_category = 'gas_station' and confidence > 0.6
        and coalesce(operating_status, '') <> 'permanently_closed' and not regexp_matches(lower(concat_ws(' ', names."primary", addresses[1].freeform)), '{other}')""").fetchall()
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    x, y = t.transform(np.array([r[0] for r in rows]), np.array([r[1] for r in rows]))
    places = []
    for p in np.array(at + list(zip(x, y))):
        if inside(*p) and not inside(*p, DOWNTOWN) and not (places and np.min(np.hypot(*(np.array(places) - p).T)) < 70):
            places.append(p)
    places = np.array(places)
    roofs, high = open_roofs(b)
    red, infra, ground = Raster("imagery/r1_2025_120.tif", 1), Raster("imagery/r1_2025_120.tif", 4), Raster("ground/r1_4m.tif")
    near = cKDTree(shapely.get_coordinates(shapely.centroid(roofs)))
    far = shapely.STRtree(shapely.points(places)).query_nearest(roofs, return_distance=True, all_matches=False)[1]
    m = np.zeros(3, int)
    for g, h, d in zip(roofs, high, far):
        # The city draws every such roof with lit panels below it, 0.85 m under its top. Those of carports and schools are weaker.
        q, ang = grid_in(g, 45, 0.6)
        base = ground(q[:, 0], q[:, 1]) - GAUGE_ZERO + max(h - 0.95, 2.2) - KINDS[K["canopy"]]["h"] if len(q) else 0
        lamps.add(q[:, 0], q[:, 1], "canopy", ang, source=1, base=base, scale=1.4 if d < 60 else 0.3)
        m[0 if d < 60 else 1] += len(q)

    walls, tall = shapely.STRtree(b["g"][b["area"] > 40]), Tall()
    y, x = np.mgrid[-36:37:2.0, -36:37:2.0]
    ring = np.stack([x, y], -1)[np.hypot(x, y) < 37]
    luck = lambda p, k: np.modf(np.abs(p[0] * 7.31 + p[1] * 3.17) * k)[0]

    def room(q, most=12.0):
        """Metres to the nearest wall or street."""
        i, d = walls.query_nearest(shapely.points(q), max_distance=most, return_distance=True, all_matches=False)
        out = np.full(len(q), most)
        out[i[0]] = d
        return np.minimum(out, kerbs.distance(q, most)[0])

    def rows(mid, ang, n, wide):
        """Middles of the pieces of a roof, `n` along it and one or two across."""
        u, v = np.array([np.cos(ang), np.sin(ang)]), np.array([-np.sin(ang), np.cos(ang)])
        across = np.array([-0.5, 0.5] if wide else [0.0]) * PUMPS[1]
        return (mid + (np.arange(n) - (n - 1) / 2)[:, None, None] * PUMPS[0] * u + across[:, None] * v).reshape(-1, 2)

    without = places[np.isinf(near.query(places, distance_upper_bound=60)[0])]
    seen = none = 0
    for p in without:
        found = tall.roof(p, walls, kerbs.roads)
        if found:
            mid, ang, long, wide = found
            q = rows(mid, ang, int(np.clip(round(long / PUMPS[0]), 1, 7)), wide > 9.6)
            seen += 1
        else:
            c = p + ring
            free = room(c)
            street, to = kerbs.distance(c, 40.0)
            cost = np.hypot(*ring.T) + 4 * np.maximum(9 - free, 0) + 0.6 * np.maximum(np.minimum(street, 40) - 14, 0) + 25 * tall.crowded(c)
            # Pumps stand on level, paved ground.
            r, i, z = (np.array([a(c[:, 0] + dx, c[:, 1] + dy) for dx, dy in RING]) for a in (red, infra, ground))
            cost = cost + 14 * np.mean(i > r * 1.25, 0) + 12 * np.nan_to_num(np.ptp(z, 0))
            j = np.argmin(np.where(free > 4.5, cost, np.inf))
            if free[j] <= 4.5:
                none += 1
                continue
            # The roof runs along the street.
            ang = np.arctan2(to[j, 1] - c[j, 1], to[j, 0] - c[j, 0]) + np.pi / 2 if np.isfinite(street[j]) else 0.0
            for n, wide in ((2 + int(luck(p, 1) * 2.99), True), (3, True), (2, True), (3, False), (2, False), (1, False)):
                q = rows(c[j], ang, n, wide)
                if room(q, 4.0).min() > 3.3:
                    break
        # One height for the whole roof.
        base = np.nanmedian(ground(q[:, 0], q[:, 1])) - GAUGE_ZERO
        lamps.add(q[:, 0], q[:, 1], "canopy", ang, source=0 if found else 2, base=base, scale=1.1 * (0.75 + 0.5 * luck(p, 17)), flags=2)
        m[2] += len(q)
    stamp(f"filling stations: {len(places)}, {len(places) - len(without)} with a mapped roof ({m[0]} lights); of the others {seen} roofs seen by the lidar, {len(without) - seen - none} by rule ({m[2]} lights), {none} without room; {m[1]} lights under other open roofs")


class Tall:
    """Light towers in the 2 m lidar of 2017, which covers 42 by 30 km: slim things far above all that is 6 to 12 m from them."""

    def __init__(self):
        self.top, self.low = (rasterio.open(RAW / f"lidar/r1_{k}_2m.tif") for k in ("dsm", "dtm"))
        y, x = np.mgrid[-6:7, -6:7]
        self.ring = (np.hypot(x, y) >= 3) & (np.hypot(x, y) <= 6)
        self.ground = Raster("ground/r1_4m.tif")

    def covers(self, x0, y0, x1, y1):
        b = self.top.bounds
        return x0 > b.left and x1 < b.right and y0 > b.bottom and y1 < b.top

    def towers(self, x0, y0, x1, y1, least, around=9.0):
        """East, north and height above the ground, the highest first; of two closer than 20 m only the higher one."""
        w = from_bounds(x0 - 20, y0 - 20, x1 + 20, y1 + 20, transform=self.top.transform)
        a, g = (d.read(1, window=w, boundless=True, fill_value=-9999).astype(np.float32) for d in (self.top, self.low))
        h, t = np.where((a > -900) & (g > -900), a - g, 0), self.top.window_transform(w)
        i, j = np.nonzero((h > least) & (h == ndimage.maximum_filter(h, 5)) & (ndimage.percentile_filter(h, 80, footprint=self.ring) < around))
        p = np.c_[t.c + (j + 0.5) * t.a, t.f + (i + 0.5) * t.e, h[i, j]]
        p = p[(p[:, 0] >= x0) & (p[:, 0] < x1) & (p[:, 1] >= y0) & (p[:, 1] < y1)]
        p = p[np.argsort(-p[:, 2])]
        return p[[np.hypot(*(p[:k, :2] - q[:2]).T).min(initial=99) > 20 for k, q in enumerate(p)]] if len(p) else p

    def heights(self, p, half):
        """Heights above the ground in a square around a place and the transform of that piece, or None where the lidar ends."""
        x0, y0, x1, y1 = p[0] - half, p[1] - half, p[0] + half, p[1] + half
        if not self.covers(x0, y0, x1, y1):
            return None, None
        w = from_bounds(x0, y0, x1, y1, transform=self.top.transform)
        a, g = (d.read(1, window=w).astype(np.float32) for d in (self.top, self.low))
        return np.where((a > -900) & (g > -900), a - g, 0), self.top.window_transform(w)

    def roof(self, p, walls, streets, around=48):
        """A roof over pumps that no map has: something flat, 4 to 7.5 m high and of the right size within `around` metres that is
        neither a known building nor over the street. Its middle, direction, length and width, or None."""
        h, t = self.heights(p, around + 10)
        if h is None:
            return None
        label, count = ndimage.label((h > 3.9) & (h < 7.6))
        best, out = around, None
        for k in range(1, count + 1):
            i, j = np.nonzero(label == k)
            z = h[i, j]
            if not 16 <= len(i) <= 180 or (np.abs(z - np.median(z)) < 0.45).mean() < 0.72:
                continue
            box = shapely.buffer(shapely.minimum_rotated_rectangle(shapely.multipoints(np.c_[t.c + (j + 0.5) * t.a, t.f + (i + 0.5) * t.e])), 1.0, join_style="mitre")
            c = shapely.get_coordinates(box)
            u, v = sorted((c[1] - c[0], c[2] - c[1]), key=lambda a: -np.hypot(*a))
            long, wide, mid = np.hypot(*u), np.hypot(*v), c[:4].mean(0)
            d = np.hypot(*(mid - p))
            if wide < 6.5 or long > 46 or len(i) * 4 < 0.62 * box.area or d > best:
                continue
            on = [shapely.area(shapely.intersection(tree.geometries[tree.query(box, predicate="intersects")], box)).sum() / box.area for tree in (walls, streets)]
            if on[0] < 0.3 and on[1] < 0.15:
                best, out = d, (mid, float(np.arctan2(u[1], u[0])), long, wide)
        return out

    def crowded(self, q):
        """Share of the ground within 7 m of some places close to each other that lies under trees or anything else that is high."""
        mid = q.mean(0)
        h, t = self.heights(mid, np.ptp(q, 0).max() / 2 + 12)
        if h is None:
            return np.zeros(len(q))
        share = ndimage.uniform_filter((h > 2.5).astype(np.float32), 7)
        return share[((q[:, 1] - t.f) / t.e).astype(int), ((q[:, 0] - t.c) / t.a).astype(int)]

    def base(self, e, n, h, kind):
        """Foot of a mast whose light hangs at a measured height. The posts of the models reach below their foot."""
        return self.ground(e, n) - GAUGE_ZERO + h - KINDS[K[kind]]["h"]


def yards(lamps, osm, footprints):
    """Masts of the airport ramps and light towers of the rail yards (measured; by rule where the lidar ends), substations and
    other goods yards (by rule)."""
    air = json.loads((RAW / "air/mem_airport.json").read_text())
    stand = {s[0]: (s[2], s[3]) for s in air["stands"]["items"]}
    middle = np.array(list(stand.values()))
    tall = Tall()
    for e, n, h, who, _ in air["ramp_masts"]["items"]:
        ids = [w for w in (who or "").split("/") if w in stand]
        t = np.mean([stand[w] for w in ids], 0) if ids else middle[np.argmin(np.hypot(*(middle - [e, n]).T))]
        lamps.add(e, n, "mast", np.arctan2(t[1] - n, t[0] - e), source=1, scale=1.0 if h > 15 else 0.4, base=tall.base([e], [n], h, "mast"))
    m = seen = 0
    tree = shapely.STRtree(footprints)
    pylons = cKDTree(np.array([r["g"].coords[0] for r in osm["points"] if r["tags"].get("power") == "tower"]))
    for a in osm["areas"]:
        t, g = a["tags"], a["g"]
        c = g.centroid
        if not inside(c.x, c.y):
            continue
        if t.get("landuse") == "railway" and g.area > 40000 and tall.covers(*g.bounds):
            p = tall.towers(*g.bounds, 28.0)
            p = p[shapely.contains_xy(g.buffer(15), p[:, 0], p[:, 1])]
            p = p[pylons.query(p[:, :2])[0] > 12]
            # The taller the tower, the more lamps it carries
            if len(p):
                lamps.add(p[:, 0], p[:, 1], "yardmast", 0, source=1, base=tall.base(p[:, 0], p[:, 1], p[:, 2], "yardmast"), scale=np.clip(p[:, 2] / 38, 0.7, 1.3))
                seen += len(p)
        elif t.get("landuse") == "railway" and g.area > 40000:
            p, ang = grid_in(g, 15000, 4)
            if len(p):
                # Between the groups of tracks there is room only here and there
                along, luck = hashed(p[:, 0], p[:, 1]) - 0.5, hashed(p[:, 1], p[:, 0], np.full(len(p), 5))
                p = (p + 70 * along[:, None] * np.array([np.cos(ang), np.sin(ang)]))[luck > 0.2]
                p = p[[len(tree.query(shapely.points(q).buffer(3), predicate="intersects")) == 0 for q in p]]
                lamps.add(p[:, 0], p[:, 1], "mast", ang + np.pi / 2 * (1 - 2 * (hashed(p[:, 0], p[:, 1]) > 0.5)), source=2, scale=0.7)
                m += len(p)
        elif t.get("power") == "substation":
            p, ang = grid_in(g, max(900, g.area / 8), 1)
            lamps.add(p[:, 0], p[:, 1], "shoebox", ang, source=2, scale=0.5)
        elif t.get("man_made") == "wastewater_plant" or t.get("landuse") == "port":
            p, ang = grid_in(g, 9000, 4)
            lamps.add(p[:, 0], p[:, 1], "shoebox", ang, source=2)
    stamp(f"airport masts {len(air['ramp_masts']['items'])}, light towers of rail yards {seen} measured, {m} by rule")


# Square metres of yard per floodlight, and per small lamp on pipework and gangways, by what an industrial site does.
# Seen from space all of them are as bright as a shopping street, refinery and steel mill the brightest.
WORKS = dict(refinery=(5500, 1200), chemical=(4500, 1400), steel_mill=(8500, 3000), lng_plant=(4500, 1400), wet_milling=(4000, 1000), industrial_gases=(3000, 900), grain_elevator=(4000, 1500), plant=(4500, 1400),
             petroleum_terminal=(3600, 2500), fertilizer_terminal=(4000, 2500), container_terminal=(2600, 0), port=(3600, 0), data_centre=(3200, 0))
YARD = (3300, 0)


def industry(lamps, osm, footprints):
    """Yards of warehouses, works and terminals. OpenStreetMap has the sites; lamps stand where the picture of June 2025
    shows ground that is not green, and, unless the whole site is busy at night, near a larger building."""
    red, infra, ground = Raster("imagery/r1_2025_120.tif", 1), Raster("imagery/r1_2025_120.tif", 4), Raster("ground/r1_4m.tif")
    tree = shapely.STRtree(footprints)
    have = cKDTree(lamps.xy())
    sites = []
    for a in osm["areas"]:
        t = a["tags"]
        what = t.get("industrial") or ("plant" if t.get("power") == "plant" else None)
        if (t.get("landuse") in ("industrial", "port") or what or t.get("man_made") == "works") and "olar" not in t.get("name", "") + t.get("plant:source", "") and a["g"].area > 2500:
            sites.append((what not in WORKS, WORKS.get(what, YARD), a["g"]))
    sites.sort(key=lambda s: (s[0], s[2].area))
    taken = np.zeros((0, 2))
    count = [0, 0]
    for plain, each, site in sites:
        for small in (0, 1):
            if not each[small]:
                continue
            found = [grid_in(q, each[small], 5) for q in shapely.get_parts(site) if q.area > 1500]
            p = np.concatenate([f[0] for f in found]) if found else np.zeros((0, 2))
            ang = np.concatenate([np.full(len(f[0]), f[1]) for f in found]) if found else np.zeros(0)
            keep = inside(p[:, 0], p[:, 1])
            p, ang = p[keep], ang[keep]
            if not len(p):
                continue
            # Yards grew over decades: their lamps keep to no grid, some are strong and many are missing.
            step = np.sqrt(each[small]) * (0.36 if not small else 0.45)
            there = hashed(p[:, 0], p[:, 1], np.full(len(p), 23)) > (0 if small or len(p) < 4 else 0.25)
            p, ang = (p + np.stack([hashed(p[:, 0], p[:, 1]) - 0.5, hashed(p[:, 1], p[:, 0]) - 0.5], 1) * 2 * step)[there], ang[there]
            r = np.mean([red(p[:, 0] + x, p[:, 1] + y) for x, y in ((0, 0), (5, 0), (-5, 0), (0, 5), (0, -5))], 0)
            i = np.mean([infra(p[:, 0] + x, p[:, 1] + y) for x, y in ((0, 0), (5, 0), (-5, 0), (0, 5), (0, -5))], 0)
            blind = ~np.isfinite(r + i)  # the picture ends 11 km north
            ok = blind | ((i - r) / np.maximum(i + r, 1) < 0.1) & (r > 60)
            pts = shapely.points(p)
            if not small:
                ok &= have.query(p, distance_upper_bound=26)[0] > 25
                near = np.zeros(len(p), bool)
                near[tree.query(pts, predicate="dwithin", distance=np.where(blind, 45, 70 if plain else 260))[0]] = True
                roof = np.zeros(len(p), bool)
                roof[tree.query(pts, predicate="dwithin", distance=2.5)[0]] = True
                ok &= near & ~roof
            if len(taken):
                ok &= cKDTree(taken).query(p)[0] > np.sqrt(each[small]) * 0.62
            p, ang = p[ok], ang[ok]
            if not len(p):
                continue
            if small:
                up = 3 + 15 * hashed(p[:, 1], p[:, 0]) ** 1.6
                lamps.add(p[:, 0], p[:, 1], "works", source=2, base=ground(p[:, 0], p[:, 1]) - GAUGE_ZERO + up - KINDS[K["works"]]["h"], flags=8)
            else:
                lamps.add(p[:, 0], p[:, 1], "shoebox", ang + 0.6 * (hashed(p[:, 0], p[:, 1]) - 0.5), source=2, scale=0.45 + 1.3 * hashed(p[:, 1], p[:, 0]) ** 1.3)
                taken = np.concatenate([taken, p])
            count[small] += len(p)
    stamp(f"industry: {len(sites)} sites with {count[0]} yard lamps and {count[1]} lamps on works")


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


def listed(lamps):
    """Sites whose builders draw every lamp themselves, its glare included, and leave a list: the machine halls of xAI, the two
    gas plants and the car park of the airport. Whatever the rules had put there goes; from the lists comes only the light on the ground."""
    rows = []
    f = RAW / "colossus/lamps.json"
    if f.exists():
        # Which of our kinds spreads its light most alike, and the share of the lumens that reaches the ground.
        like = dict(pole_twin=("shoebox", 0.85), floodlight_tower=("shoebox", 0.5), wallpack=("wallpack", 0.6), door=("wallpack", 0.6), walkway=("path", 0.5), small_white=("path", 0.5))
        for a in json.loads(f.read_text()):
            if a["kind"] in like:
                kind, share = like[a["kind"]]
                rows.append((a["e"], a["n"], K[kind], np.radians(90 - a["heading"]), a["lumens"] / 1000 * share / KINDS[K[kind]]["klm"][1]))
    f = RAW / "power/plant_lamps.json"
    if f.exists():
        rows += [(e, n, K["works"], 0.0, 1.0) for e, n, _ in json.loads(f.read_text())]
    f = OUT / "models/airport.area.json"
    if f.exists():
        # The car park of the passenger terminal: its tall posts throw their light to both sides.
        rows += [(e, n, K["mast"], turn, 0.2) for a in json.loads(f.read_text()).get("lamps", []) for e, _, n in a["at"] for turn in (0.0, np.pi)]
    if not rows:
        return
    a = np.array(rows, float)
    site = cKDTree(a[:, :2])
    before = len(lamps.xy())
    yard = [K[k] for k in ("shoebox", "wallpack", "works", "yard", "mast", "path")]
    lamps.drop(lambda e, n, kind, source, flags: (source == 2) & np.isin(kind, yard) & (site.query(np.c_[e, n])[0] < 60))
    stamp(f"{len(a)} lamps from the lists of others take the place of {before - len(lamps.xy())}")
    lamps.add(a[:, 0], a[:, 1], a[:, 2], a[:, 3], source=1, scale=a[:, 4], flags=1)


def modelled(lamps, footprints):
    """Posts that models of buildings and parks bring along: from here comes only their light. Whoever built those models
    placed the posts after pictures."""
    here = Path(__file__).parent / "models"
    try:
        from models.riverfront.riverwalk import HIDDEN, SEEN

        e, n = np.array(SEEN + HIDDEN, float).T
        lamps.add(e, n, "globe", source=1, flags=8)
    except (ImportError, OSError) as why:
        stamp(f"no posts from the river walk: {why}")
    e, n = np.array([(166, 514), (171, 506), (180, 497), (160, 462), (150, 456), (172, 458)], float).T
    lamps.add(e, n, "globe", source=1, flags=8, base=80.4 - GAUGE_ZERO)  # terrace of the monorail station on Mud Island
    f = here / "north/plans.json"
    if f.exists():
        e, n = np.array(json.loads(f.read_text())["lanterns"], float)[:, :2].T
        lamps.add(e, n, "lantern", source=1, flags=8)
        # No lamps on wooden poles between the red lanterns in front of the hospital: photographs show none.
        red = cKDTree(np.c_[e, n])
        lamps.drop(lambda e, n, kind, source, flags: (source == 2) & np.isin(kind, [K["cobra"], K["arterial"]]) & (red.query(np.c_[e, n])[0] < 15))
    from building_sources import replaced
    from lamp_scan import glowing

    a, names = glowing()
    ground, around = Raster("ground/r0_1m.tif"), Raster("ground/r1_4m.tif")
    g = ground(a[:, 0], a[:, 1])
    g = np.where(np.isfinite(g), g, around(a[:, 0], a[:, 1])) - GAUGE_ZERO
    h = a[:, 2] - g
    # Walls modelled by hand keep the light of our wall lamps but not their boxes. Where they have lamps of their own, ours go.
    wall = cKDTree(a[(a[:, 3] > 0.4) & (h > 2) & (h < 10), :2])
    lamps.drop(lambda e, n, kind, source, flags: (kind == K["wallpack"]) & (source == 2) & (wall.query(np.c_[e, n])[0] < 8))
    hand = shapely.buffer(shapely.union_all(shapely.make_valid(np.array(replaced(), dtype=object))), 1.0)
    for p in lamps.parts:
        p[7][(p[2] == K["wallpack"]) & (p[4] == 2) & shapely.contains_xy(hand, p[0], p[1])] |= 8
    a = a[(h > 2) & (h < 7.5)]
    # Not the ones inside, nor those that came with the lists above.
    pts = shapely.points(a[:, 0], a[:, 1])
    tree = shapely.STRtree(shapely.buffer(footprints, -1.0))
    a = np.delete(a, np.unique(tree.query(pts, predicate="intersects")[0]), 0)
    known = [np.c_[p[0], p[1]][(p[7] & 8) > 0] for p in lamps.parts]
    a = a[cKDTree(np.concatenate(known)).query(a[:, :2])[0] > 2.5]
    small = [K[k] for k in ("cobra", "posttop", "acorn", "pendant", "path", "globe")]
    # A street lamp gives way to a post in a model, not to the little lamp beside a door.
    post, before = cKDTree(a[a[:, 3] > 0.4, :2]), len(lamps.xy())
    lamps.drop(lambda e, n, kind, source, flags: (flags == 0) & np.isin(kind, small) & (post.query(np.c_[e, n])[0] < np.where(source == 2, 7, 4)))
    gone = before - len(lamps.xy())
    kind = KINDS[K["globe"]]
    lamps.add(a[:, 0], a[:, 1], "globe", source=1, base=a[:, 2] - kind["h"] - 0.43, scale=np.clip(a[:, 3] * 0.25 / kind["klm"][1], 0.1, 2.2), flags=8)
    stamp(f"{len(a)} lamps found in models, in the place of {gone}: " + ", ".join(f"{names[int(k)]} {c}" for k, c in zip(*np.unique(a[:, 4], return_counts=True))))


def paths(lamps, osm):
    """Small lamps along lit walks: parks on the river, campuses, everything tagged as lit. The grounds of St. Jude have
    their red lanterns along the drives as well."""
    have = cKDTree(lamps.xy())
    parks = [shapely.box(-700, -1560, 120, -470), shapely.box(-90, -260, 260, 640), shapely.box(300, -420, 420, 330)]
    campus = [a["g"] for a in osm["areas"] if a["tags"].get("amenity") in ("university", "college", "hospital")]
    zone = shapely.union_all(np.array(campus, dtype=object))
    shapely.prepare(zone)
    jude = shapely.union_all(np.array([a["g"] for a in osm["areas"] if a["tags"].get("name", "").startswith("St. Jude Children")], dtype=object))
    shapely.prepare(jude)
    out = []
    for r in osm["roads"]:
        t = r["tags"]
        drive = t.get("highway") in ("service", "residential", "unclassified") and t.get("service") != "parking_aisle"
        if not (drive or t.get("highway") in ("footway", "path", "cycleway", "steps")) or t.get("footway") in ("sidewalk", "crossing") or r["g"].length < 18 or t.get("lit") == "no" or t.get("bridge", "no") != "no":
            continue
        c = r["g"].interpolate(0.5, normalized=True)
        if jude.contains(c):
            s, p, nrm = frame(r["g"], 26)
            out.append((p + nrm * (4.6 if drive else 1.6), "lantern", np.arctan2(-nrm[:, 1], -nrm[:, 0])))
            continue
        if drive:
            continue
        kind = "path" if any(b.contains(c) for b in parks) else "globe" if zone.contains(c) else "acorn" if t.get("lit") == "yes" else None
        if kind:
            s, p, nrm = frame(r["g"], 30 if kind == "path" else 32)
            # Neither the same steps everywhere nor all of them burning
            k = hashed(p[:, 0], p[:, 1]) > (0.18 if kind == "path" else 0.08)
            shift = np.clip(s + (hashed(p[:, 1], p[:, 0]) - 0.5) * 12, 0, r["g"].length)
            p = (shapely.get_coordinates(shapely.line_interpolate_point(r["g"], shift)) + nrm * 1.9)[k]
            nrm = nrm[k]
            out.append((p, kind, np.arctan2(-nrm[:, 1], -nrm[:, 0])))
    kept = []
    for p, kind, az in out:
        k = np.array([have.query(q, distance_upper_bound=16)[0] > 15 and (not kept or min(np.hypot(*(np.array(kept[-400:]) - q).T)) > 19) for q in p])
        if k.any():
            lamps.add(p[k, 0], p[k, 1], kind, az[k], source=2)
            kept.extend(p[k].tolist())
    stamp(f"walks: {len(kept)}")


def homesteads(lamps, houses):
    """The light on a pole that burns from dusk to dawn beside houses no street lamp reaches, as farms and homes in the country
    have it: two of five such houses, on the side away from their neighbours."""
    e, n, size = houses[(houses[:, 2] > 70) & (houses[:, 2] < 800)].T
    far, _ = cKDTree(lamps.xy()).query(np.c_[e, n], distance_upper_bound=95)
    k = ~np.isfinite(far) & (hashed(e, n, np.full(len(e), 91)) < 0.4)
    e, n, r = e[k], n[k], np.sqrt(size[k]) / 2 + 6 + 8 * hashed(e[k], n[k], np.full(int(k.sum()), 92))
    d, i = cKDTree(np.c_[e, n]).query(np.c_[e, n], k=2)
    away = np.arctan2(n - n[i[:, 1]], e - e[i[:, 1]]) + (hashed(e, n, np.full(len(e), 93)) - 0.5) * 2
    lamps.add(e + np.cos(away) * r, n + np.sin(away) * r, "yard", away + np.pi, scale=0.7 + 0.6 * hashed(e, n, np.full(len(e), 94)))
    return len(e)


NIGHTS = ["2025-11-16", "2025-12-19", "2026-01-18", "2026-02-16", "2026-09-12", "2026-10-11", "2026-11-09", "2026-12-09"]
GIBS = "https://gibs.earthdata.nasa.gov/"


def radiance(store, west, south, east, north):
    """What VIIRS on NOAA-20 sees at night in nW/cm2/sr, clouds and moonlight removed (VNP46A2, public domain), with east and
    north of its pixels: the median of eight nights, from pictures of NASA GIBS turned back into numbers. They end at 38."""
    import re
    import urllib.request

    from PIL import Image

    store = RAW / store
    store.mkdir(parents=True, exist_ok=True)
    wide, high = round((east - west) * 240), round((north - south) * 240)

    def get(name, url):
        f = store / name
        if not f.exists():
            f.write_bytes(urllib.request.urlopen(urllib.request.Request(GIBS + url, headers={"User-Agent": "memphis-3d-research/1.0"}), timeout=60).read())
        return f

    legend = get("legend.xml", "colormaps/v1.3/VIIRS_DayNightBand_At_Sensor_Radiance.xml").read_text()
    code = [(int(m[1]), (float(m[2]) + min(float(m[3]), 38.2)) / 2) for m in re.finditer(r'rgb="(\d+),\d+,\d+"[^>]*sourceValue="\[([\d.]+),([\d.]+)\)"', legend)]
    table = np.interp(np.arange(256), *zip(*sorted(code)))
    seen = []
    for day in NIGHTS:
        f = get(f"{day}.png", f"wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=VIIRS_NOAA20_GapFilled_BRDF_Corrected_DayNightBand_Radiance&STYLES=&FORMAT=image/png&TRANSPARENT=TRUE&CRS=EPSG:4326&BBOX={south},{west},{north},{east}&WIDTH={wide}&HEIGHT={high}&TIME={day}")
        g = np.asarray(Image.open(f).convert("RGBA"))
        seen.append(np.where(g[..., 3] > 0, table[g[..., 0]], np.nan))
    lon, lat = np.meshgrid(west + (np.arange(wide) + 0.5) * (east - west) / wide, north - (np.arange(high) + 0.5) * (north - south) / high)
    return np.nanmedian(seen, 0), *to_local(lon, lat)


# Lamps of 3000 K over ground that reflects an eighth: what VIIRS sees for each lux on average, nW/cm2/sr.
SEEN_PER_LUX = 0.12 / np.pi / 3.4e-3


def beyond(lamps):
    """Towns and highways outside the area, or the lights would end at a line. Nobody comes close to them: each point stands for
    about seven street lamps, there are as many as the satellite sees light, and half of them are strung along main roads."""
    import duckdb

    reach = 45500.0  # where the ground ends
    known = (*AREA[:3], 17000.0)  # further north the houses are not known either
    seen, e, n = radiance("night/around", -90.30 - 68 / 240, 34.95 - 55 / 240, -89.65 + 26 / 240, 35.35 + 55 / 240)
    # Up to 1.2 nW is scattered light of the city. Three quarters of the rest, as the lamps of the area itself reach on average.
    e, n, lux = e.ravel(), n.ravel(), np.clip(np.nan_to_num(seen.ravel()) - 1.2, 0, None) * 0.75 / SEEN_PER_LUX
    half = np.array([190.0, 231.3])  # half a pixel
    to_xy = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True).transform

    def read(table, where):
        rows = duckdb.sql(f"SELECT wkb FROM '{RAW}/overture/{table}.parquet' WHERE {where}").fetchall()
        g = shapely.transform(shapely.from_wkb([bytes(r[0]) for r in rows]), lambda c: np.stack(to_xy(c[:, 0], c[:, 1]), 1))
        return g[~shapely.is_empty(g)]

    along = shapely.get_coordinates(shapely.segmentize(read("wide_roads", "class IN ('motorway', 'trunk', 'primary', 'secondary')"), 70))
    d, i = cKDTree(np.stack([e, n], 1) / half).query(along / half, p=np.inf, distance_upper_bound=1)
    along, i = along[np.isfinite(d)], i[np.isfinite(d)]
    along, i = along[np.argsort(i, kind="stable")], np.sort(i)
    first, last = np.searchsorted(i, np.arange(len(e))), np.searchsorted(i, np.arange(len(e)), side="right")

    klm, luck = KINDS[K["town"]]["klm"][1], np.random.default_rng(61)
    light = lux * 4 * half[0] * half[1] / 1000 * ~inside(e, n, (known[0] + 300, known[1] + 300, known[2] - 300, known[3] - 300))
    count = (light / klm + luck.random(len(e))).astype(int)
    k = np.repeat(np.arange(len(e)), count)
    u, v, w = luck.random((3, len(k)))
    xy = np.stack([e[k], n[k]], 1) + (np.stack([u, v], 1) * 2 - 1) * half
    road = (last > first)[k] & (w < 0.55)
    xy[road] = along[(first[k] + u * (last - first)[k]).astype(int)[road]] + (v[road, None] - 0.5) * 16
    keep = ~inside(xy[:, 0], xy[:, 1], known) & (np.abs(xy).max(1) < reach)
    keep[shapely.STRtree(read("wide_water", "TRUE")).query(shapely.points(xy), predicate="within")[0]] = False
    xy, scale = xy[keep], (0.5 + luck.random(len(k)))[keep]
    lamps.add(xy[:, 0], xy[:, 1], "town", scale=scale)
    stamp(f"beyond the area: {len(xy)} points with {scale.sum() * klm / 1000:.0f} Mlm")


class Night:
    """The light of the lamps as the satellite would see it, against what it did see (radiance())."""

    WEST, SOUTH, CELL, SHAPE = -23000.0, -23000.0, 100.0, (460, 500)

    def __init__(self):
        self.seen, e, n = radiance("night/gapfilled", -90.30, 34.95, -89.65, 35.35)
        self.e, self.n = e, n
        # Rows and columns of the satellite's pixels are straight lines in our plane, to a few metres.
        self.row, self.col = np.polyfit(n[:, 0], np.arange(len(n)), 1), np.polyfit(e[0], np.arange(e.shape[1]), 1)
        self.on = (np.abs(e) < 20000) & (np.abs(n) < 20000) & np.isfinite(self.seen)
        # A nanowatt is scattered light of the city. An eighth of the rest comes from windows, signs and cars.
        self.aim = np.clip(self.seen - 1.0, 0, None) * 0.88
        self.full = self.seen > 37  # the scale ends here, the light may not

    def model(self, e, n, klm):
        """nW/cm2/sr at the pixels of the satellite, whose sensor blurs to 750 m."""
        from scipy.ndimage import gaussian_filter, map_coordinates

        i, j = ((n - self.SOUTH) / self.CELL).astype(int), ((e - self.WEST) / self.CELL).astype(int)
        k = (i >= 0) & (j >= 0) & (i < self.SHAPE[0]) & (j < self.SHAPE[1])
        g = np.zeros(self.SHAPE)
        np.add.at(g, (i[k], j[k]), klm[k])
        g = gaussian_filter(g * 1000 / self.CELL**2 * SEEN_PER_LUX, 750 / 2.355 / self.CELL)
        return map_coordinates(g, [(self.n - self.SOUTH) / self.CELL - 0.5, (self.e - self.WEST) / self.CELL - 0.5], order=1)

    def at(self, field, e, n):
        from scipy.ndimage import map_coordinates

        return map_coordinates(field, [np.polyval(self.row, n), np.polyval(self.col, e)], order=1, mode="nearest")

    def report(self, mine, what):
        k = self.on & (self.seen > 3) & ~self.full
        r = (mine[k] + 0.3) / (self.seen[k] + 0.3)
        stamp(f"satellite, {what}: {mine[k].sum() / self.seen[k].sum():.2f} of the light, half the pixels {np.percentile(r, 25):.2f} to {np.percentile(r, 75):.2f}, within a factor of two {np.mean((r > 0.5) & (r < 2)):.0%}, correlation of logarithms {np.corrcoef(np.log(mine[k] + 0.3), np.log(self.seen[k]))[0, 1]:.2f}")


def by_satellite(lamps, city, b, osm):
    """Lamps nobody has counted burn as bright as the satellite sees them. The street lamps of Memphis and Bartlett stay as they
    are: their number and kind are known. Of the others,
      car parks, walls and yards get between a quarter and two and a half times the usual light,
      lamps beside the interstates burn or do not, whole circuits at a time,
      roads in the country lose the lamps that the rule gave them where the night is dark,
    and where there is light without a lamp to explain it, yard lamps go up beside the larger buildings or along the drives."""
    night = Night()
    t = lamps.table()
    kind = np.array([k["name"] for k in KINDS])[t["kind"]]
    e, n, src = t["e"], t["n"], t["source"]
    klm = np.array([k["klm"][1] for k in KINDS])[t["kind"]] * t["scale"] * ~np.isin(kind, ("tower", "stadium"))
    known = np.zeros(len(e), bool)
    for g in city.values():
        known |= shapely.contains_xy(g, e, n)
    low, high = np.ones(len(e)), np.ones(len(e))
    street = np.isin(kind, ("cobra", "arterial"))
    for who, a, z in ((np.isin(kind, ("shoebox", "wallpack")), 0.25, 2.5), (kind == "yard", 0.4, 2.0), (kind == "works", 0.3, 2.2), (kind == "canopy", 0.6, 1.6),
                      ((kind == "mast") & (src == 2), 0.04, 1.4), ((kind == "mast") & (src == 1), 0.6, 1.3), (kind == "yardmast", 0.25, 2.2), (np.isin(kind, ("highway", "highmast")), 0.0, 1.0), (street & (src == 2) & ~known, 0.0, 1.0)):
        low[who], high[who] = a, z
    f = np.ones(len(e))
    for turn in range(14):
        mine = night.model(e, n, klm * f)
        if turn == 0:
            night.report(mine, "before")
        ratio = (night.aim + 0.4) / (mine + 0.4)
        ratio = np.clip(np.where(night.full, np.maximum(ratio, 1), ratio), 0.2, 5)
        f = np.clip(f * np.exp(0.7 * np.clip(night.at(np.log(ratio), e, n), -1.6, 1.6)), low, high)
    state = np.isin(kind, ("highway", "highmast"))
    circuit = hashed(np.round(e / 420) * 420, np.round(n / 420) * 420, np.full(len(e), 41))
    dark = state & (f < 0.8) & (circuit > f * 1.1) & ((t["flags"] & 1) == 0)
    bare = street & (src == 2) & ~known & (f < 0.35)
    f = np.where(state, np.where(dark, 0, 1), np.where(street, np.maximum(f, 0.6), f))
    t["scale"] = (t["scale"] * f).astype(np.float32)
    lamps.parts = [tuple(t[k][~bare] for k in ("e", "n", "kind", "az", "source", "base", "scale", "flags"))]
    mine = night.model(e[~bare], n[~bare], (klm * f)[~bare])
    night.report(mine, "after")
    stamp(f"{int(bare.sum())} lamps by rule taken out along dark roads; {int(dark.sum())} of {int(state.sum())} beside the interstates do not burn; car parks at {np.median(f[kind == 'shoebox']):.2f} of the usual light, a tenth below {np.percentile(f[kind == 'shoebox'], 10):.2f} and above {np.percentile(f[kind == 'shoebox'], 90):.2f}")

    # Light without a lamp
    lack = np.where(night.on & (night.aim > 5) & (night.aim > 1.7 * mine), night.aim - mine, 0)
    cells = np.argwhere(lack > 0)
    stamp(f"{len(cells)} pixels see much more light than there are lamps")
    size = np.array([abs(night.e[0, 1] - night.e[0, 0]), abs(night.n[1, 0] - night.n[0, 0])])
    walls = shapely.STRtree(b["g"][~b["home"] & (b["area"] > 250)])
    drives = shapely.STRtree(np.array([r["g"] for r in osm["roads"] if r["tags"].get("highway") in ("service", "unclassified", "track")], dtype=object))
    have = cKDTree(np.c_[e, n][~bare & np.isin(kind, ("shoebox", "mast", "yardmast", "yard", "works"))])
    unit, made, blind = KINDS[K["shoebox"]]["klm"][1], [], 0
    for i, j in cells[np.argsort(-lack[lack > 0])]:
        want = lack[i, j] / SEEN_PER_LUX * size[0] * size[1] / 1000 * 0.75  # its neighbours share in what is added
        pixel = shapely.box(*(np.array([night.e[i, j], night.n[i, j]]) - size / 2), *(np.array([night.e[i, j], night.n[i, j]]) + size / 2))
        # Round the largest buildings, twelve metres from the wall; where there is none, beside the drives
        for of, gap in ((walls, 12), (drives, 7)):
            near = sorted(of.query(pixel, predicate="intersects"), key=lambda k: -shapely.area(shapely.intersection(of.geometries[k], pixel)) - 1e-3 * of.geometries[k].length)[:12]
            ring = [r for k in near for r in shapely.get_parts(shapely.intersection(shapely.boundary(of.geometries[k].buffer(gap)), pixel)) if r.length > 12]
            if ring:
                break
        if not ring:
            blind += 1
            continue
        step = max(sum(r.length for r in ring) * unit / want, 38)
        p = np.concatenate([shapely.get_coordinates(shapely.line_interpolate_point(r, np.arange(min(step / 2, r.length / 2), r.length, step))) for r in ring])
        p = p[have.query(p)[0] > 24]
        if len(p):
            made.append(np.c_[p, np.full(len(p), np.clip(want / unit / len(p), 0.3, 2.2))])
    if made:
        made = np.concatenate(made)
        keep = np.ones(len(made), bool)
        for a, c in sorted(cKDTree(made[:, :2]).query_pairs(26)):
            keep[c] &= not keep[a]
        made = made[keep]
        lamps.add(made[:, 0], made[:, 1], "shoebox", 2 * np.pi * hashed(made[:, 0], made[:, 1]), source=2, scale=made[:, 2])
        t = lamps.table()
        night.report(night.model(t["e"], t["n"], np.array([k["klm"][1] for k in KINDS])[t["kind"]] * t["scale"] * ~np.isin(t["kind"], (K["tower"], K["stadium"]))), "with more yards")
    stamp(f"{len(made)} yard lamps where only the satellite shows light; {blind} bright pixels have neither a larger building nor a drive")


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


def on_ground(e, n):
    """Height of the ground above the gauge, from the finest raster that has the place."""
    out = np.full(len(e), np.nan)
    order = np.lexsort((np.floor(e / 1000), np.floor(n / 1000)))
    for name in ("r0_1m", "r1_4m", "r2_30m"):
        i = order[~np.isfinite(out[order])]
        out[i] = Raster(f"ground/{name}.tif")(e[i], n[i]) - GAUGE_ZERO
    return out


def base_heights(t, streets, kerbs):
    """Ground under every post, or the deck of the bridge that carries it."""
    e, n, z = t["e"], t["n"], t["base"].astype(np.float64)
    far = Raster("ground/r1_4m.tif")
    need = np.flatnonzero(~np.isfinite(z))
    z[need] = on_ground(e[need], n[need])
    # Bridges: the deck runs straight from abutment to abutment.
    bridges = [r for r in streets.runs if r["bridge"] and r["g"].length > 12]
    tree = shapely.STRtree([r["g"] for r in bridges])
    on = np.flatnonzero(np.isin(t["kind"], [K["cobra"], K["arterial"], K["highway"]]) & (t["flags"] == 0))
    i, d = tree.query_nearest(shapely.points(e[on], n[on]), max_distance=15, return_distance=True, all_matches=False)
    lifted = []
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
            z[a] = deck
            lifted.append(a)
    # Where the bridge itself is known, they stand on its parapet.
    place, top = parapet(e[lifted], n[lifted], kerbs)
    ok = np.isfinite(top) & (np.abs(top - z[lifted]) < 6)
    lifted = np.array(lifted, int)
    e[lifted[ok]], n[lifted[ok]], z[lifted[ok]] = place[ok, 0], place[ok, 1], top[ok]
    # The posts of other models are a little taller than ours; the light belongs into their glass.
    z += np.where((t["flags"] & 8) > 0, np.where(t["kind"] == K["lantern"], 0.89, 0.43), 0)
    t["base"] = np.where(np.isfinite(z), z, 0).astype(np.float32)
    stamp(f"heights: {len(lifted)} lamps stand on bridges, {int(ok.sum())} of them on a parapet that is drawn; {int((~np.isfinite(z)).sum())} without ground")
    return t


def camera_boxes(t, streets, city, count=700):
    """The white camera boxes of the police with their blue flashes, hung on street lamps all over Memphis. The city has
    about 2,100 cameras, one to three in a box. Where they hang is not published: this picks crossings of larger streets,
    evenly across the city. Beale Street has its own in pipeline/models/beale."""
    j, i = streets.tree.query(shapely.points(streets.corners), predicate="dwithin", distance=1.0)
    meet = collections.defaultdict(set)
    for corner, run in zip(j, i):
        r = streets.runs[run]
        if r["cl"] in ("trunk", "primary", "secondary", "tertiary"):
            meet[corner].add(r["name"])
    at = streets.corners[sorted(c for c, names in meet.items() if len(names) > 1)]
    at = at[shapely.contains_xy(city["Memphis"], at[:, 0], at[:, 1]) & inside(at[:, 0], at[:, 1]) & ~near_lines(at[:, 0], at[:, 1], [(600, -555, 935, -636)], 90)]
    at = at[np.random.default_rng(72).permutation(len(at))]
    posts = np.flatnonzero(np.isin(t["kind"], (K["cobra"], K["arterial"])) & (t["flags"] & 9 == 0))
    far, near = cKDTree(np.c_[t["e"][posts], t["n"][posts]]).query(at)
    kept, spots = [], np.zeros((0, 2))
    for c in np.flatnonzero(far < 40):
        if len(kept) < count and (not len(spots) or np.hypot(*(spots - at[c]).T).min() > 260):
            kept.append(c)
            spots = np.r_[spots, at[c : c + 1]]
    pole = posts[near[kept]]
    more = {k: v[pole].copy() for k, v in t.items()}
    more["az"] = np.arctan2(spots[:, 1] - more["n"], spots[:, 0] - more["e"]).astype(np.float32)
    for k, v in (("kind", K["skycop"]), ("scale", 1), ("flags", 0), ("source", 2)):
        more[k][:] = v
    stamp(f"{len(pole)} camera boxes at {len(at)} crossings")
    return {k: np.r_[v, more[k]] for k, v in t.items()}


ON_STREET = ("cobra", "arterial", "highway", "acorn", "pendant", "teardrop", "twin", "posttop")


def outlines(b):
    """Buildings where the app draws them: building_sources.py moves the mapped ones to where the lidar sees them."""
    move = np.array(json.loads((RAW / "imagery/footprint_shift_r0.json").read_text())["default"][:2])
    k = b["area"] > 25
    return np.array([shapely.transform(g, lambda p: p + (move if mapped else (0.1, 0.03))) for g, mapped in zip(b["g"][k], b["mapped"][k])], dtype=object)


def tracks(osm):
    """Middle lines of the railway and the trolley."""
    return np.array([r["g"] for r in osm["rail"] if r["tags"].get("railway") in ("rail", "tram", "narrow_gauge", "light_rail") and r["tags"].get("tunnel") != "yes" and r["tags"].get("bridge", "no") == "no"], dtype=object)


def water():
    """Rivers, lakes and ponds; basins, which are often dry, and swimming pools do not count."""
    import duckdb

    rows = duckdb.sql(f"select geometry from '{RAW}/overture/water.parquet' where class not in ('swimming_pool', 'fountain', 'basin', 'wastewater')").fetchall()
    to_xy = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True).transform
    g = shapely.transform(shapely.from_wkb(np.array([bytes(r[0]) for r in rows], dtype=object)), lambda p: np.stack(to_xy(p[:, 0], p[:, 1]), 1))
    return shapely.buffer(g[np.isin(shapely.get_type_id(g), (3, 6))], -1.0)


def memphis():
    import duckdb

    rows = duckdb.sql(f"select geometry, names.\"primary\" from '{RAW}/overture/division_area.parquet' where subtype = 'locality' and names.\"primary\" in ('Memphis', 'Bartlett')").fetchall()
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    return {r[1]: shapely.transform(shapely.from_wkb(bytes(r[0])), lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1)) for r in rows}


def pack(t):
    """lamps.bin, gzip: "LMP1", cells u32, lamps u32; per cell x i16, y i16, count u32; then one plane after another for
    all lamps in cell order: east low, east high, north low, north high (1/40 m in the cell), base low, base high (cm above
    -40, difference to the lamp before), kind, azimuth (256 per turn), light (1/64 of the kind's, 0 for one that is dark for
    good), flags (1 stands on a bridge that has its own posts and lights, 2 on a wooden pole or, over pumps, with its own
    piece of roof, 4 still sodium in December 2026, 8 post belongs to a model, 16 measured, 32 placed by rule)."""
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
    lum = np.clip(np.round(t["scale"][order] * 64), t["scale"][order] > 0, 255).astype(np.uint8)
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
    poles, slim = [np.c_[power, np.full(len(power), 0.6)]], np.zeros((0, 2))
    f = RAW / "lidar/points/r0_poles.npy"
    if f.exists():
        q = np.load(f)
        h = q[:, 2]
        worth = np.where((h > 6.5) & (h < 15), 0.9, np.where((h > 3.2) & (h <= 6.5), 0.65, 0.1)) * np.where(q[:, 9] > 0, 0.25, 1.0)
        poles.append(np.c_[q[:, :2], worth])
        slim = q[(q[:, 9] == 0) & (h > 6) & (h < 15), :2].astype(np.float64)
        stamp(f"{len(q)} poles from lidar")
    poles = np.concatenate(poles)
    houses = homes(b)
    stamp(f"{len(houses) - len(b['e'])} more houses in the outskirts")
    city = memphis()
    laid = lay_streets(streets, mapped, poles, houses[houses[:, 2] > 40, :2], o.stretch, special)
    lamps.add(laid["e"], laid["n"], laid["kind"], laid["az"], source=np.where(laid["seen"] > 0.5, 1, 2))
    riverside(lamps, streets)
    xy = lamps.xy()
    public = {k: int(shapely.contains_xy(g, xy[:, 0], xy[:, 1]).sum()) for k, g in city.items()}
    stamp(f"street lamps: {len(xy)}, of these {public} (counted by the utility: Memphis {CITY_LAMPS}, Bartlett 8433)")
    foot = b["g"][b["area"] > 60]
    car_parks(lamps, osm, foot, slim)
    kerbs = Kerbs()
    filling_stations(lamps, osm, b, kerbs)
    yards(lamps, osm, foot)
    industry(lamps, osm, b["g"][b["area"] > 400])
    stamp(f"{wall_lights(lamps, b)} buildings with wall lights")
    stamp(f"{homesteads(lamps, houses)} yard lights at houses without a street lamp")
    listed(lamps)
    modelled(lamps, foot)
    paths(lamps, osm)
    event_lights(lamps, osm, streets)
    by_satellite(lamps, city, b, osm)
    beyond(lamps)
    names, around = np.array([k["name"] for k in KINDS]), (outlines(b), tracks(osm), water())
    t = lamps.table()
    t, said = settle(t, names[t["kind"]], ON_STREET, kerbs, *around)
    stamp(f"{len(kerbs)} pieces of driven ground; posts: {said}")
    del osm, foot, lots
    b = {k: b[k] for k in ("e", "n", "year")}
    t = base_heights(t, streets, kerbs)
    low = below(t, kerbs) & ((t["flags"] & 9) == 0) & np.isin(names[t["kind"]], ON_STREET)
    low[low] = np.abs(t["base"][low] - on_ground(t["e"][low], t["n"][low])) < 1.5
    t["base"][low] = np.nan
    t, said = settle(t, names[t["kind"]], ON_STREET, kerbs, *around, only=low)
    again = ~np.isfinite(t["base"])
    t["base"][again] = np.nan_to_num(on_ground(t["e"][again], t["n"][again]))
    stamp(f"{int(low.sum())} posts beside bridges stand on the ground below: {said}")
    del around
    on_wood(t, power, b)
    t = camera_boxes(t, streets, city)
    amber = np.isin(t["kind"], (K["highway"], K["highmast"])) & near_lines(t["e"], t["n"], AMBER)
    t["flags"] = t["flags"] | np.where(amber, 4, 0).astype(t["flags"].dtype)
    stamp(f"{int(amber.sum())} lamps beside the interstates are still sodium")
    k = inside(t["e"], t["n"]) | (t["kind"] == K["town"])
    t = {n: v[k] for n, v in t.items()}
    for i, c in zip(*np.unique(t["kind"], return_counts=True)):
        stamp(f"  {KINDS[i]['name']:9s} {c:7d}  {c * KINDS[i]['klm'][1] / 1000:7.1f} Mlm on the ground")
    np.savez(RAW / "lights.tmp.npz", **t)
    (RAW / "lights.tmp.npz").replace(RAW / "lights.npz")
    raw = pack(t)
    out = gz(raw)
    Path(o.out).mkdir(parents=True, exist_ok=True)
    (Path(o.out) / "lamps.bin").write_bytes(out)
    stamp(f"{len(t['e'])} lamps, {len(raw)} bytes, {len(out)} packed")


if __name__ == "__main__":
    main()
