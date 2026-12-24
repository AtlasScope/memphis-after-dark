"""How much light reaches the ground: from lamps, from shopfronts and from the open sky.

    python pipeline/lightmap.py --near     downtown and other tiles at 2.5 m, lamps with shadows
    python pipeline/lightmap.py --city     sky view and warm light at 10 m for the whole city
    python pipeline/lightmap.py --far      everything at 40 m, plus the check against lighting practice and satellites
    python pipeline/lightmap.py --index    light.json

Needs MAD_RAW/lights.npz from lights.py. Every file is a grey WebP with planes stacked from top to bottom, north at the
top of each plane. Light is stored like sRGB brightness (0..255 -> 0..FULL lux); sky views are stored as they are.

    near/x_y.webp   level 6 tile, 512 px:  street lamps, white lamps, warm light, sky past buildings, sky past trees too
    city/x_y.webp   level 4 tile, 512 px:  warm light, sky past buildings, sky past trees too
    far.webp        1024 px over 40.96 km: street lamps, white lamps, warm light, sky past buildings, sky past trees too

Sky view is the share of an evenly bright sky that a point on the ground sees, by the cosine law. The last plane treats
crowns as solid; the app mixes the two by season (bare branches let more than half of the light through).
"""
import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import rasterio
from numba import njit, prange
from PIL import Image
from rasterio.windows import from_bounds
from scipy import ndimage

from common import GAUGE_ZERO, OUT, RAW, linear_to_srgb, tile_bounds
from lights import AREA, CORE, KINDS

FULL = (100.0, 250.0, 100.0)  # lux at 255: street lamps, white lamps, warm light
QCUT = 9.0
FAR_HALF = 20480.0


def stamp(text, t0=[time.time()]):
    print(f"{time.time() - t0[0]:6.0f}s  {text}", flush=True)


# ---------------------------------------------------------------------------------------------------------------------
# The pool of one lamp. The same formula runs in src/world/lights.decode.ts; tests/lights.test.ts compares the two.


def pool(kind, blur=0.0):
    """(a, b1, b2, v0, p, k0, floor) of a kind; `blur` widens the pool by a texel size given in lamp heights."""
    a, b1, b2, v0, p = kind["spread"]
    a, b1, b2 = (math.hypot(v, blur * 0.6) for v in (a, b1, b2))
    edge = (1 + QCUT) ** -p
    share = 1 - (1 + QCUT) ** (1 - p) - (p - 1) * QCUT * edge
    return a, b1, b2, v0, p, (p - 1) / (math.pi * a * (b1 + b2) / 2 * share), edge


def lux(kind, klm, h, u, v, blur=0.0):
    """Illuminance on flat ground, `u` metres along the street and `v` towards it, counted from under the light."""
    a, b1, b2, v0, p, k0, edge = pool(kind, blur / h)
    u, v = np.asarray(u) / h, np.asarray(v) / h - v0
    q = (u / a) ** 2 + (v / np.where(v > 0, b1, b2)) ** 2
    return np.where(q < QCUT, klm * 1000 / h**2 * k0 * ((1 + q) ** -p - edge), 0.0)


@njit(cache=True, parallel=True, fastmath=True)
def _splat(out, blocked, G, B, T, res, x0, y1, step, lamps, pools, shadows):
    """Adds lamps to `out` (rows from the north). lamps: e, n, y, h, az, lumen, kind row in `pools`, channel."""
    rows, cols = out.shape[1], out.shape[2]
    H, W = B.shape
    # One band of rows per thread, so that no two threads write to the same place.
    bands = 16
    for band in prange(bands):
        ra, rb = band * rows // bands, (band + 1) * rows // bands
        for i in range(lamps.shape[0]):
            e, n, y, h, az, lm, kk, ch = lamps[i]
            a, b1, b2, v0, p, k0, edge = pools[int(kk)]
            c, s = math.cos(az), math.sin(az)
            reach = h * (max(a, b1, b2) * math.sqrt(QCUT) + abs(v0))
            r0, r1 = max(int((y1 - n - reach) / step), ra), min(int((y1 - n + reach) / step) + 1, rb)
            c0, c1 = max(int((e - reach - x0) / step), 0), min(int((e + reach - x0) / step) + 1, cols)
            for r in range(r0, r1):
                py = y1 - (r + 0.5) * step
                for q in range(c0, c1):
                    if blocked[r, q]:
                        continue
                    px = x0 + (q + 0.5) * step
                    dx, dy = px - e, py - n
                    v = (dx * c + dy * s) / h - v0
                    u = (dx * -s + dy * c) / h
                    d = (u / a) ** 2 + (v / (b1 if v > 0 else b2)) ** 2
                    if d >= QCUT:
                        continue
                    k = (1 + d) ** -p - edge
                    if shadows:
                        dist = math.hypot(dx, dy)
                        g = G[min(max(int((y1 + (H * res - rows * step) / 2 - py) / res), 0), H - 1), min(max(int((px - x0 + (W * res - cols * step) / 2) / res), 0), W - 1)] + 0.4
                        m = int(dist / (res * 1.3))
                        leaf = 0.0
                        for j in range(1, m):
                            f = j / m
                            ix = int((px - dx * f - x0 + (W * res - cols * step) / 2) / res)
                            iy = int((y1 + (H * res - rows * step) / 2 - py + dy * f) / res)
                            if ix < 0 or iy < 0 or ix >= W or iy >= H:
                                continue
                            z = g + (y - g) * f
                            if B[iy, ix] > z:
                                k = 0.0
                                break
                            t = T[iy, ix]
                            if t > z and z > g + 0.35 * (t - g):
                                leaf += res * 1.3
                        if k == 0.0:
                            continue
                        k *= math.exp(-0.1 * leaf)
                    out[int(ch), r, q] += lm / (h * h) * k0 * k


@njit(cache=True, parallel=True, fastmath=True)
def _sky(G, B, T, res, margin, step, rows, cols, dirs, far):
    """Sky view past buildings and past buildings and crowns, at the middle of every output texel."""
    H, W = B.shape
    out = np.zeros((2, rows, cols), np.float32)
    radii = np.empty(64)
    m, r = 0, res * 1.1
    while r < far and m < 64:
        radii[m] = r
        r = r * 1.17 + res * 0.35
        m += 1
    for y in prange(rows):
        for x in range(cols):
            cx, cy = (margin + (x + 0.5) * step) / res, (margin + (y + 0.5) * step) / res
            z = G[min(int(cy), H - 1), min(int(cx), W - 1)] + 0.5
            nb = nt = 0
            for d in range(dirs):
                a = (d + 0.37 + 0.5 * ((x + 2 * y) % 2)) * 2 * math.pi / dirs
                dx, dy = math.cos(a) / res, math.sin(a) / res
                solid, crown = 0, 0
                for j in range(m):
                    ix, iy = int(cx + dx * radii[j]), int(cy + dy * radii[j])
                    if ix < 0 or iy < 0 or ix >= W or iy >= H:
                        break
                    b, t = B[iy, ix], T[iy, ix]
                    if b > z:
                        q = (b - z) / radii[j]
                        q = q * q
                        solid |= (1 << int(16.0 * q / (1 + q) + 0.5)) - 1
                    if t > z + 1.5:
                        q = (t - z) / radii[j]
                        q = q * q
                        lo = 0.35 * (t - z) / radii[j]
                        lo = lo * lo
                        crown |= ((1 << int(16.0 * q / (1 + q) + 0.5)) - 1) & ~((1 << int(16.0 * lo / (1 + lo) + 0.5)) - 1)
                crown |= solid
                for k in range(16):
                    nb += (solid >> k) & 1
                    nt += (crown >> k) & 1
            out[0, y, x] = 1 - nb / (16.0 * dirs)
            out[1, y, x] = 1 - nt / (16.0 * dirs)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# The surface that throws the shadows


class Surface:
    """Ground, solid things and crowns as heights above gauge zero, from the finest lidar raster at hand."""

    def __init__(self):
        self.sets = []
        for name, res in (("r0_{}_050.tif", 0.5), ("r1_{}_2m.tif", 2.0)):
            files = {k: RAW / "lidar" / name.format(k) for k in ("dtm", "dsm", "class")}
            if all(f.exists() for f in files.values()):
                d = {k: rasterio.open(f) for k, f in files.items()}
                f = RAW / "lidar" / name.format("deck")
                d["deck"] = rasterio.open(f) if f.exists() else None
                self.sets.append((res, d))
        self.ground = rasterio.open(RAW / "ground/r1_4m.tif")

    def window(self, x0, y0, x1, y1, res):
        """(ground, solid, crown), rows from the north; heights are -1000 where there is nothing."""
        rows, cols = round((y1 - y0) / res), round((x1 - x0) / res)
        w = from_bounds(x0, y0, x1, y1, transform=self.ground.transform)
        G = self.ground.read(1, window=w, out_shape=(rows, cols), boundless=True, fill_value=np.nan, resampling=rasterio.enums.Resampling.bilinear).astype(np.float32)
        B, T = np.full((rows, cols), -1000, np.float32), np.full((rows, cols), -1000, np.float32)
        known = np.zeros((rows, cols), bool)
        for step, d in self.sets:
            b = d["dsm"].bounds
            if x1 <= b.left or x0 >= b.right or y1 <= b.bottom or y0 >= b.top or known.all():
                continue
            k = max(int(round(res / step)), 1)
            shape = (rows * k, cols * k) if res >= step else (rows, cols)
            read = lambda r, how: r.read(1, window=from_bounds(x0, y0, x1, y1, transform=r.transform), out_shape=shape, boundless=True, fill_value=r.nodata if r.nodata is not None else 0, resampling=how)
            near = rasterio.enums.Resampling.nearest
            top, low, cl = read(d["dsm"], near).astype(np.float32), read(d["dtm"], near).astype(np.float32), read(d["class"], near)
            ok = (top > -900) & (low > -900) & (cl > 0)
            deck = cl == 17
            solid = np.where(ok & np.isin(cl, (6, 17)), top, -1000)
            crown = np.where(ok & (cl == 5) & (top - low > 2.5), top, -1000)
            base = np.where(deck, top, low)
            base[~ok] = np.nan
            if res >= step and k > 1:
                fold = lambda a: a.reshape(rows, k, cols, k)
                solid = fold(solid).max((1, 3))
                crown = fold(crown).max((1, 3))
                ok = fold(ok).mean((1, 3)) > 0.5
                deck = fold(deck).mean((1, 3)) > 0.5
                with np.errstate(all="ignore"):
                    import warnings

                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        base = np.nanmean(fold(base), (1, 3))
            use = ok & ~known & np.isfinite(base)
            G[use] = base[use]
            # A deck shades what lies beside it, never itself.
            solid = np.where(deck, -1000, solid)
            B[use], T[use] = solid[use], crown[use]
            known |= use
        G = np.where(np.isfinite(G), G, 60) - GAUGE_ZERO
        B, T = np.where(B > -900, B - GAUGE_ZERO, -1000), np.where(T > -900, T - GAUGE_ZERO, -1000)
        # Bare crowns are full of holes in the winter flight.
        T = np.maximum(T, np.where(ndimage.uniform_filter((T > -900).astype(np.float32), 3) > 0.45, ndimage.grey_dilation(T, 3), -1000))
        T[B > -900] = -1000
        return G.astype(np.float32), B.astype(np.float32), T.astype(np.float32), known


def fill_inside(planes, inside, soft=2.5):
    """Under buildings the map carries on what is outside the nearest wall, so that facades never pick up a dark edge."""
    if not inside.any() or inside.all():
        return np.stack(planes)
    open_ = (~inside).astype(np.float64)
    w = [ndimage.gaussian_filter(open_, s) for s in (soft, soft * 6)]
    out = []
    for i, p in enumerate(planes):
        near, wide = (ndimage.gaussian_filter(p * open_, s) for s in (soft, soft * 6))
        far = np.where(w[1] > 1e-3, wide / np.maximum(w[1], 1e-3), 0.0 if i < 3 else 0.7)
        k = np.clip((w[0] - 0.01) / 0.09, 0, 1)
        q = k * near / np.maximum(w[0], 1e-6) + (1 - k) * far * (0.25 if i < 3 else 1.0)
        out.append(np.where(inside, q, p))
    return np.stack(out)


# ---------------------------------------------------------------------------------------------------------------------
# Warm light from shopfronts


GLOW = {  # lux just in front of the window, by what the place is
    "bar": 42, "nightlife_venue": 42, "live_music_venue": 45, "restaurant": 38, "casual_eatery": 36, "fast_food_restaurant": 60, "coffee_shop": 32, "hotel": 48, "performing_arts_venue": 60, "movie_theater": 70,
    "convenience_store": 75, "food_and_beverage_store": 58, "gas_station": 40, "discount_store": 55, "pharmacy": 60, "department_store": 55, "electronics_store": 40, "auto_dealer": 45, "vehicle_parts_store": 45,
    "fashion_and_apparel_store": 28, "specialty_store": 26, "flowers_and_gifts_store": 24, "hardware_home_and_garden_store": 28, "gym": 30, "hospital": 45, "bank_or_credit_union": 22, "personal_or_beauty_service": 16,
}


def shopfronts(b=None):
    """Points on facades with the light they throw out: e, n, outward direction, lux. From Overture places."""
    import duckdb
    import pyproj
    import shapely

    from common import LOCAL_CRS
    from lights import Streets, buildings, inside
    from roads.source import load

    cache = RAW / "shopfronts.npy"
    if cache.exists():
        return np.load(cache)
    b = b or buildings()
    streets = Streets(load())
    rows = duckdb.sql(f"""select bbox.xmin, bbox.ymin, basic_category from '{RAW}/overture/place.parquet' where confidence > 0.5""").fetchall()
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    x, y = t.transform(np.array([r[0] for r in rows]), np.array([r[1] for r in rows]))
    power = np.array([GLOW.get(r[2]) or (22 if (r[2] or "").endswith(("store", "shop", "shopping")) else 5) for r in rows], np.float32)
    ok = inside(x, y)
    x, y, power = x[ok], y[ok], power[ok]
    foot = b["area"] > 40
    g = b["g"][foot]
    tree = shapely.STRtree(g)
    i, d = tree.query_nearest(shapely.points(x, y), max_distance=25, return_distance=True, all_matches=False)
    out = []
    run, dist = streets.nearest(x[i[0]], y[i[0]], 120)
    for k, h, r in zip(i[0], i[1], run):
        if r < 0:
            continue
        ring = shapely.get_parts(g[h])[0].exterior
        q = streets.runs[r]["g"].interpolate(streets.runs[r]["g"].project(shapely.Point(x[k], y[k])))
        # The facade that looks at the street, as near to the place as the building allows.
        s = np.arange(0, ring.length, 2.0)
        p = shapely.get_coordinates(shapely.line_interpolate_point(ring, s))
        cost = np.hypot(p[:, 0] - q.x, p[:, 1] - q.y) + 0.45 * np.hypot(p[:, 0] - x[k], p[:, 1] - y[k])
        j = int(np.argmin(cost))
        a, c = p[j - 1], p[(j + 1) % len(p)]
        nrm = np.array([c[1] - a[1], a[0] - c[0]]) * (1 if ring.is_ccw else -1)
        out.append((p[j, 0], p[j, 1], math.atan2(nrm[1], nrm[0]), power[k]))
    a = np.array(out, np.float32)
    # Many places share one door: offices above a shop add little.
    order = np.argsort(-a[:, 3])
    a = a[order]
    from scipy.spatial import cKDTree

    kd = cKDTree(a[:, :2])
    keep = np.ones(len(a), bool)
    for u, v in sorted(kd.query_pairs(6.0)):
        if keep[u]:
            keep[v] = False
    a = a[keep]
    np.save(cache, a)
    stamp(f"{len(a)} shopfronts")
    return a


@njit(cache=True)
def _warm(out, blocked, x0, y1, step, a):
    rows, cols = out.shape
    for i in range(a.shape[0]):
        e, n, az, lx = a[i]
        c, s = math.cos(az), math.sin(az)
        reach = 26.0
        wide = math.hypot(5.5, step * 0.5)
        deep = math.hypot(3.4, step * 0.5)
        gain = lx * (5.5 / wide) * (3.4 / deep)
        for r in range(max(int((y1 - n - reach) / step), 0), min(int((y1 - n + reach) / step) + 1, rows)):
            for q in range(max(int((e - reach - x0) / step), 0), min(int((e + reach - x0) / step) + 1, cols)):
                if blocked[r, q]:
                    continue
                dx, dy = x0 + (q + 0.5) * step - e, y1 - (r + 0.5) * step - n
                v, u = dx * c + dy * s, -dx * s + dy * c
                if v < -step:
                    continue
                d = (u / wide) ** 2 + (max(v, 0.0) / deep) ** 2
                if d < 40:
                    out[r, q] = math.sqrt(out[r, q] ** 2 + (gain * (1 + d) ** -1.6) ** 2)


# ---------------------------------------------------------------------------------------------------------------------


def lamp_rows(x0, y0, x1, y1, step, new=1):
    """Lamps that reach a window, ready for _splat, and the pools of all kinds."""
    t = np.load(RAW / "lights.npz")
    h = np.array([k["h"] for k in KINDS])[t["kind"]]
    arm = np.array([k["arm"] for k in KINDS])[t["kind"]]
    event = np.array([k["own"] == "event" for k in KINDS])[t["kind"]]
    e, n = t["e"] + np.cos(t["az"]) * arm, t["n"] + np.sin(t["az"]) * arm
    r = h * 7
    m = (e > x0 - r) & (e < x1 + r) & (n > y0 - r) & (n < y1 + r) & ~event
    klm = np.array([k["klm"][new] for k in KINDS])[t["kind"]] * t["scale"]
    ch = np.array([k["map"] for k in KINDS])[t["kind"]]
    rows = np.stack([e, n, t["base"] + h, h, t["az"], klm * 1000, t["kind"], ch], 1)[m].astype(np.float64)
    return rows, np.array([pool(k, step / k["h"]) for k in KINDS])


def encode(planes, path, quality):
    """Planes: street, white, warm in lux (any may be None), then sky views."""
    img = []
    for i, p in enumerate(planes):
        if p is None:
            continue
        img.append(np.round(linear_to_srgb(np.clip(p / FULL[i], 0, 1)) * 255 if i < 3 else np.clip(p, 0, 1) * 255).astype(np.uint8))
    Image.fromarray(np.concatenate(img), "L").save(path, quality=quality, method=6)
    return path.stat().st_size


def near_tile(sf, shops, x, y):
    """One level 6 tile at 2.5 m."""
    x0, y0, x1, y1 = tile_bounds(6, x, y)
    m, res, step, px = 260.0, 1.0, 2.5, 512
    G, B, T, known = sf.window(x0 - m, y0 - m, x1 + m, y1 + m, res)
    sky = _sky(G, B, T, res, m, step, px, px, 20, 250.0)
    sky = np.stack([ndimage.gaussian_filter(p, 0.7) for p in sky])
    c = ((np.arange(px) + 0.5) * step + m) / res
    ij = np.minimum(c.astype(int), G.shape[0] - 1)
    roof = B[np.ix_(ij, ij)] > G[np.ix_(ij, ij)] + 2
    out = np.zeros((2, px, px), np.float64)
    rows, pools = lamp_rows(x0, y0, x1, y1, step)
    _splat(out, roof, G.astype(np.float64), B.astype(np.float64), T.astype(np.float64), res, x0, y1, step, rows, pools, True)
    warm = np.zeros((px, px), np.float64)
    near = (shops[:, 0] > x0 - 30) & (shops[:, 0] < x1 + 30) & (shops[:, 1] > y0 - 30) & (shops[:, 1] < y1 + 30)
    _warm(warm, roof, x0, y1, step, shops[near].astype(np.float64))
    # Walls send part of the light back into the street.
    for p in (out[0], out[1], warm):
        around = ndimage.gaussian_filter(p, 7) / np.maximum(ndimage.gaussian_filter((~roof).astype(np.float64), 7), 0.15)
        p += np.where(roof, 0, 0.55 * around * (1 - sky[0]))
    planes = fill_inside([out[0], out[1], warm, sky[0], sky[1]], roof)
    return planes, known[int(m) : -int(m), int(m) : -int(m)].mean()


def city_tile(sf, shops, x, y):
    """One level 4 tile at 10 m, from 2 m lidar."""
    x0, y0, x1, y1 = tile_bounds(4, x, y)
    m, res, step, px = 256.0, 2.0, 5.0, 1024
    G, B, T, known = sf.window(x0 - m, y0 - m, x1 + m, y1 + m, res)
    sky = _sky(G, B, T, res, m, step, px, px, 16, 250.0)
    ij = np.minimum((((np.arange(px) + 0.5) * step + m) / res).astype(int), G.shape[0] - 1)
    roof = B[np.ix_(ij, ij)] > G[np.ix_(ij, ij)] + 2
    planes = fill_inside([np.zeros((px, px))] * 3 + [sky[0], sky[1]], roof)[3:]
    half = lambda p: p.reshape(px // 2, 2, px // 2, 2).mean((1, 3))
    warm = np.zeros((px // 2, px // 2), np.float64)
    near = (shops[:, 0] > x0 - 30) & (shops[:, 0] < x1 + 30) & (shops[:, 1] > y0 - 30) & (shops[:, 1] < y1 + 30)
    _warm(warm, np.zeros((px // 2, px // 2), bool), x0, y1, 10.0, shops[near].astype(np.float64))
    return [warm, half(planes[0]), half(planes[1])], known.mean()


def lamps_flat(x0, y0, x1, y1, step):
    """Street and white light without shadows, for coarse maps."""
    rows, cols = round((y1 - y0) / step), round((x1 - x0) / step)
    out = np.zeros((2, rows, cols), np.float64)
    e = np.zeros((2, 2), np.float64)
    lamps, pools = lamp_rows(x0, y0, x1, y1, step)
    _splat(out, np.zeros((rows, cols), bool), e, e, e, 1.0, x0, y1, step, lamps, pools, False)
    return out


def main():
    a = argparse.ArgumentParser()
    for k in ("near", "city", "far", "index", "check"):
        a.add_argument("--" + k, action="store_true")
    a.add_argument("--out", default=str(OUT / "light"))
    a.add_argument("--only", help="x,y of one tile, for trying things out")
    a.add_argument("--quality", type=int, default=62)
    o = a.parse_args()
    out = Path(o.out)
    sf = Surface()
    stamp(f"lidar sets: {[r for r, _ in sf.sets]}")
    shops = shopfronts()
    only = tuple(map(int, o.only.split(","))) if o.only else None
    if o.near:
        (out / "near").mkdir(parents=True, exist_ok=True)
        total = 0
        for x, y in [only] if only else NEAR:
            planes, known = near_tile(sf, shops, x, y)
            if known < 0.35:
                (out / f"near/{x}_{y}.webp").unlink(missing_ok=True)
                continue
            b = encode(planes, out / f"near/{x}_{y}.webp", o.quality)
            total += b
            stamp(f"near {x},{y}: {b} bytes, street mean {planes[0].mean():.2f} lx, sky {planes[3].mean():.2f} {planes[4].mean():.2f}, known {known:.2f}")
        stamp(f"near: {total} bytes")
    if o.city:
        (out / "city").mkdir(parents=True, exist_ok=True)
        total = 0
        for x, y in [only] if only else [(x, y) for y in range(4, 13) for x in range(4, 13)]:
            planes, known = city_tile(sf, shops, x, y)
            if known < 0.02 and planes[0].max() < 0.5:
                (out / f"city/{x}_{y}.webp").unlink(missing_ok=True)
                continue
            b = encode([None, None] + planes, out / f"city/{x}_{y}.webp", o.quality)
            total += b
            stamp(f"city {x},{y}: {b} bytes, sky {planes[1].mean():.2f} {planes[2].mean():.2f}, known {known:.2f}")
        stamp(f"city: {total} bytes")
    if o.far:
        far_map(out, shops, o.quality + 10)
    if o.index:
        index(out)
    if o.check:
        practice()
        satellite()


def far_map(out, shops, quality):
    """The whole region at 40 m."""
    planes = np.zeros((5, 1024, 1024))
    planes[3:] = 1
    for y in range(8):
        for x in range(8):
            x0, y0, x1, y1 = tile_bounds(4, x + 4, y + 4)
            light = lamps_flat(x0, y0, x1, y1, 10.0)
            warm = np.zeros((512, 512))
            near = (shops[:, 0] > x0 - 30) & (shops[:, 0] < x1 + 30) & (shops[:, 1] > y0 - 30) & (shops[:, 1] < y1 + 30)
            _warm(warm, np.zeros((512, 512), bool), x0, y1, 10.0, shops[near].astype(np.float64))
            at = np.s_[(7 - y) * 128 : (8 - y) * 128, x * 128 : (x + 1) * 128]
            mean = lambda p: p.reshape(128, 4, 128, 4).mean((1, 3))
            planes[0][at], planes[1][at], planes[2][at] = mean(light[0]), mean(light[1]), mean(warm)
            f = out / f"city/{x + 4}_{y + 4}.webp"
            if f.exists():
                a = np.asarray(Image.open(f).convert("L"), np.float64) / 255
                planes[3][at], planes[4][at] = mean(a[512:1024]), mean(a[1024:1536])
    b = encode(list(planes), out / "far.webp", quality)
    np.save(RAW / "light_far.npy", planes.astype(np.float32))
    stamp(f"far: {b} bytes, means " + " ".join(f"{p.mean():.3f}" for p in planes))


def practice():
    """Average light on the carriageway by class of street, against what engineers aim for."""
    import shapely

    from lights import Streets, frame
    from roads.source import load

    streets = Streets(load())
    aim = {"residential": (3, 6), "tertiary": (4, 9), "secondary": (9, 17), "primary": (9, 17), "motorway": (6, 14)}
    got = {k: [] for k in aim}
    for x, y in [(36, 31), (38, 29), (42, 32), (35, 27), (44, 36), (40, 25), (32, 31), (33, 30), (37, 35), (34, 23)]:
        x0, y0, x1, y1 = tile_bounds(6, x, y)
        light = lamps_flat(x0, y0, x1, y1, 2.5)[0]
        for i in streets.tree.query(shapely.box(x0, y0, x1, y1)):
            r = streets.runs[i]
            if r["cl"] not in got or r["g"].length < 60:
                continue
            _, p, nrm = frame(r["g"], 4.0)
            for off in np.linspace(-0.42, 0.42, 5):
                q = p + nrm * off * r["w"]
                m = (q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] > y0) & (q[:, 1] < y1)
                if m.any():
                    got[r["cl"]].append(light[((y1 - q[m, 1]) / 2.5).astype(int), ((q[m, 0] - x0) / 2.5).astype(int)])
    for k, v in got.items():
        v = np.concatenate(v)
        stamp(f"{k:12s} mean {v.mean():5.1f} lx, half of it {np.percentile(v, 25):4.1f} to {np.percentile(v, 75):4.1f}, aim {aim[k][0]} to {aim[k][1]}")


def satellite():
    """Light sent up by the ground, against the day/night band of VIIRS on NOAA-20 (NASA GIBS picture, W/cm2/sr by its legend)."""
    planes = np.load(RAW / "light_far.npy")
    lux = planes[0] + planes[1] + planes[2]
    up = lux * 0.12 / math.pi  # cd/m2 from ground of the usual brightness
    # A lamp of 3000 K shows the band about 1 nW/cm2/sr for 3.4e-3 cd/m2.
    nw = up / 3.4e-3
    for name, (e, n, r) in dict(downtown=(700, 0, 900), midtown=(5000, -500, 1500), airport=(7500, -9500, 1500), germantown=(20000, -7000, 2000), frayser=(3000, 9000, 1500), arkansas=(-12000, 8000, 3000), wolf_bottoms=(9000, 6500, 800)).items():
        c0, c1, r0, r1 = [int(v) for v in ((e - r + FAR_HALF) / 40, (e + r + FAR_HALF) / 40, (FAR_HALF - n - r) / 40, (FAR_HALF - n + r) / 40)]
        c0, r0 = max(c0, 0), max(r0, 0)
        stamp(f"{name:12s} {lux[r0:r1, c0:c1].mean():6.2f} lx on the ground, {nw[r0:r1, c0:c1].mean():7.1f} nW/cm2/sr")


def index(out):
    """light.json: what the app has to know before it can ask for tiles."""
    glow = json.loads((OUT / "light/light.json").read_text())["glow"]
    names = lambda d: sorted([int(v) for v in f.stem.split("_")] for f in (out / d).glob("*.webp"))
    kinds = [{k: v for k, v in kind.items()} for kind in KINDS]
    (out / "light.json").write_text(json.dumps(dict(glow=glow, full=FULL, cut=QCUT, kinds=kinds, near=names("near"), city=names("city")), separators=(",", ":")))


# Level 6 tiles worth 2.5 m: downtown, Mud Island and Harbor Town, the Medical District.
NEAR = [(x, y) for y in range(28, 35) for x in range(30, 35)]


if __name__ == "__main__":
    main()
