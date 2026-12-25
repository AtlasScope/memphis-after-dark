"""How much light reaches the ground: from lamps, from shopfronts and from the open sky.

    python pipeline/lightmap.py --near     downtown and other tiles at 2.5 m, lamps with shadows
    python pipeline/lightmap.py --city     sky view and warm light at 10 m for the whole city
    python pipeline/lightmap.py --far      everything at 40 m
    python pipeline/lightmap.py --index    light.json
    python pipeline/lightmap.py --check    street classes against lighting practice, the whole against VIIRS radiance

Needs MAD_RAW/lights.npz from lights.py. Every file is a grey WebP with planes stacked from top to bottom, north at the
top of each plane and GUARD rows between two of them. Light is stored like sRGB brightness (0..255 -> 0..FULL lux); sky
views are stored as they are.

    near/x_y.webp   level 6 tile, 512 px:  street lamps, white lamps, warm light, sky past buildings, sky past trees too
    city/x_y.webp   level 4 tile, 512 px:  warm light, sky past buildings, sky past trees too
    far.webp        1024 px over 40.96 km: street lamps, white lamps, warm light, sky past buildings, sky past trees too

Sky view is the share of an evenly bright sky that a point on the ground sees, by the cosine law. The last plane treats
crowns as solid; the app mixes the two by season (bare branches let more than half of the light through).
"""
import argparse
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import rasterio
import shapely
from numba import njit, prange
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
from scipy import ndimage

from common import GAUGE_ZERO, OUT, RAW, linear_to_srgb, tile_bounds
from lights import AMBER, K, KINDS, PUMPS, buildings, open_roofs

FULL = (100.0, 250.0, 100.0)  # lux at 255: street lamps, white lamps, warm light
QCUT = 9.0
FAR_HALF = 20480.0
SHADE = RAW / "light_sky"  # sky view of each city tile at 40 m
DARK = 94.0  # crowns are darker than this in the picture of June 2025, lawns brighter: right for 9 cells in 10, finds 6 in 10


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
def _splat(out, blocked, G, B, T, D, R, res, x0, y1, step, lamps, pools, shadows):
    """Adds lamps to `out` (rows from the north). lamps: e, n, y, h, az, lumen, kind row in `pools`, channel. D: bridge decks. R:
    undersides of open roofs, which stop only the rays that go through them."""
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
                        gy = min(max(int((y1 + (H * res - rows * step) / 2 - py) / res), 0), H - 1)
                        gx = min(max(int((px - x0 + (W * res - cols * step) / 2) / res), 0), W - 1)
                        g = G[gy, gx]
                        # The pool is that of flat ground at the foot of the lamp. Slopes and bridge decks lie nearer to it or
                        # farther below, and what is as high as the lamp gets nothing.
                        over = y - g
                        if D[gy, gx] and over < 0.5 * h:
                            # The street below a bridge has no place of its own in the map. It shares that of the deck, and
                            # the third of the light that comes in from the sides.
                            out[int(ch), r, q] += lm / (h * h) * k0 * k * 0.35
                            continue
                        if over < 0.3:
                            continue
                        k *= min(over / h * ((h * h + dist * dist) / (over * over + dist * dist)) ** 1.5, 2.5)
                        g += 0.4
                        m = int(dist / (res * 1.3))
                        leaf = 0.0
                        for j in range(1, m):
                            f = j / m
                            ix = int((px - dx * f - x0 + (W * res - cols * step) / 2) / res)
                            iy = int((y1 + (H * res - rows * step) / 2 - py + dy * f) / res)
                            if ix < 0 or iy < 0 or ix >= W or iy >= H:
                                continue
                            z = g + (y - g) * f
                            if B[iy, ix] > z or abs(R[iy, ix] - z) <= 0.5 * (y - g) / m + 0.05:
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


def solids():
    """Heights of all buildings above the ground in half metres, one number per square metre: drawn once, read in pieces."""
    f = RAW / "lidar/solid_1m.tif"
    if not f.exists():
        half, block = 26624, 2048
        part = f.with_suffix(f".{os.getpid()}.tif")
        with rasterio.open(part, "w", driver="GTiff", width=2 * half, height=2 * half, count=1, dtype="uint8", transform=from_origin(-half, half, 1, 1), tiled=True, blockxsize=512, blockysize=512, compress="deflate", sparse_ok=True) as out:
            for y in range(-half, half, block):
                b = buildings(f"j.n between {y - 300} and {y + block + 300}")
                if not len(b["g"]):
                    continue
                tree = shapely.STRtree(b["g"])
                for x in range(-half, half, block):
                    i = np.sort(tree.query(shapely.box(x, y, x + block, y + block)))
                    if len(i):
                        a = rasterize([(b["g"][k], int(np.clip(round(b["h"][k] * 2), 1, 255))) for k in i], out_shape=(block, block), transform=from_origin(x, y + block, 1, 1), fill=0, dtype="uint8")
                        out.write(a, 1, window=((half - y - block, half - y), (x + half, x + half + block)))
                stamp(f"buildings drawn up to {y + block} m north")
        part.rename(f)
    return rasterio.open(f)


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
        self.picture = rasterio.open(RAW / "imagery/r1_2025_120.tif")
        self.outer = rasterio.open(RAW / "imagery/r2_2025_1440.tif")  # beyond its edges: 11 km north, 18.4 km south, 16.6 km west
        # Highest last return per metre in the county survey of 2017: 12.5 km by 20.5 km around the airport and Midtown.
        f = RAW / "trees/top_1m.npy"
        self.survey = np.load(f, mmap_mode="r") if f.exists() else None
        self.solids = self.open = None

    def elsewhere(self, x0, y0, x1, y1, res, ground):
        """Heights above the ground beyond the fine lidar: (solid, crown, measured). Buildings by their outlines. Crowns from the
        survey of 2017 and, where that ends, from the dark green parts of the picture, taken to be 14 m high."""
        rows, cols = ground.shape
        self.solids = self.solids or solids()
        solid = self.solids.read(1, window=from_bounds(x0, y0, x1, y1, transform=self.solids.transform), out_shape=(rows, cols), boundless=True, fill_value=0, resampling=rasterio.enums.Resampling.nearest).astype(np.float32) / 2
        shot = lambda d, how: d.read([1, 2, 3, 4], window=from_bounds(x0, y0, x1, y1, transform=d.transform), out_shape=(4, rows, cols), boundless=True, fill_value=0, resampling=how).astype(np.float32)
        pic = shot(self.picture, rasterio.enums.Resampling.average)
        blank = ~pic.any(0)
        if blank.any():
            pic = np.where(blank, shot(self.outer, rasterio.enums.Resampling.bilinear), pic)
        bright, green = pic[:3].mean(0), (pic[3] - pic[0]) / np.maximum(pic[3] + pic[0], 1)
        leaf = ((bright < DARK) & (green > 0.1)).astype(np.float32)
        crown = np.where(ndimage.uniform_filter(leaf, max(int(6 / res) | 1, 3)) > 0.5, 14.0, 0.0).astype(np.float32)
        measured = np.zeros((rows, cols), bool)
        if self.survey is not None:
            H, W = self.survey.shape
            west, north = -3500, 8000
            r0, r1, c0, c1 = int(north - y1), int(north - y0), int(x0 - west), int(x1 - west)
            rr, cc = slice(max(r0, 0), min(r1, H)), slice(max(c0, 0), min(c1, W))
            if rr.stop > rr.start and cc.stop > cc.start:
                a = np.full((r1 - r0, c1 - c0), -1000, np.float32)
                a[rr.start - r0 : rr.stop - r0, cc.start - c0 : cc.stop - c0] = np.nan_to_num(self.survey[rr, cc], nan=-1000)
                # One cell in three is empty: it takes the highest of its neighbours.
                a = np.where(a < -900, ndimage.maximum_filter(a, 3), a)
                k = int(round(res))
                a = a.reshape(rows, k, cols, k).max((1, 3))
                seen = a > -900
                h = np.where(seen, a - ground, 0)
                tall = (h > 2.5) & (h < 120)
                crown = np.where(seen, np.where(tall & (solid == 0) & (h < 46), h, 0), crown)
                solid = np.where((solid > 0) & tall, h, solid)
                measured = seen
        crown[solid > 0] = 0
        return solid, crown, measured

    def window(self, x0, y0, x1, y1, res):
        """(ground, solid, crown), rows from the north; heights are -1000 where there is nothing."""
        rows, cols = round((y1 - y0) / res), round((x1 - x0) / res)
        w = from_bounds(x0, y0, x1, y1, transform=self.ground.transform)
        G = self.ground.read(1, window=w, out_shape=(rows, cols), boundless=True, fill_value=np.nan, resampling=rasterio.enums.Resampling.bilinear).astype(np.float32)
        B, T = np.full((rows, cols), -1000, np.float32), np.full((rows, cols), -1000, np.float32)
        known, self.deck = np.zeros((rows, cols), bool), np.zeros((rows, cols), bool)
        for step, d in self.sets:
            b = d["dsm"].bounds
            if x1 <= b.left or x0 >= b.right or y1 <= b.bottom or y0 >= b.top or known.all():
                continue
            k = min(max(int(round(res / step)), 1), 2)  # every second or fourth cell will do for coarse maps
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
            self.deck |= use & deck
            known |= use
        if known.mean() < 0.98:
            # In pieces that overlap a little, which needs a third of the memory.
            solid, crown, seen = np.zeros((rows, cols), np.float32), np.zeros((rows, cols), np.float32), np.zeros((rows, cols), bool)
            ground, side, lap = np.where(np.isfinite(G), G, 60), 704, 4
            for r in range(0, rows, side):
                for c in range(0, cols, side):
                    a, b, d, e = max(r - lap, 0), min(r + side + lap, rows), max(c - lap, 0), min(c + side + lap, cols)
                    part = self.elsewhere(x0 + d * res, y1 - b * res, x0 + e * res, y1 - a * res, res, ground[a:b, d:e])
                    for whole, piece in zip((solid, crown, seen), part):
                        whole[r : r + side, c : c + side] = piece[r - a :, c - d :][: min(side, rows - r), : min(side, cols - c)]
            rest = ~known & np.isfinite(G)
            B, T = np.where(rest & (solid > 0), G + solid, B), np.where(rest & (crown > 0), G + crown, T)
            known |= seen & rest
        # Houses under trees are trees to the lidar, and those built since 2017 are bare ground: they are drawn all the same.
        self.solids = self.solids or solids()
        drawn = self.solids.read(1, window=from_bounds(x0, y0, x1, y1, transform=self.solids.transform), out_shape=(rows, cols), boundless=True, fill_value=0, resampling=rasterio.enums.Resampling.nearest)
        which, count = ndimage.label(drawn > 0)
        if count:
            missing = np.bincount(which.ravel(), (B > -900).ravel(), count + 1) < 0.6 * np.bincount(which.ravel(), minlength=count + 1)
            missing[0] = False
            B = np.where(missing[which] & (B < -900) & ~self.deck & np.isfinite(G), G + drawn.astype(np.float32) / 2, B)
        G = np.where(np.isfinite(G), G, 60) - GAUGE_ZERO
        B, T = np.where(B > -900, B - GAUGE_ZERO, -1000), np.where(T > -900, T - GAUGE_ZERO, -1000)
        # Bare crowns are full of holes in the winter flight.
        T = np.maximum(T, np.where(ndimage.uniform_filter((T > -900).astype(np.float32), 3) > 0.45, ndimage.grey_dilation(T, 3), -1000))
        T[B > -900] = -1000
        return G.astype(np.float32), B.astype(np.float32), T.astype(np.float32), known

    def uncover(self, G, B, x0, y1, res):
        """Open roofs stand on posts: takes them out of the solid things. Returns what is left of these, the underside of the
        roofs (-1000 where there is none) and the share of the sky that they leave to the ground, as below a long strip."""
        if self.open is None:
            g, high = open_roofs(buildings("j.class = 'roof'"))
            # And those that the lamps of filling stations bring along.
            t = np.load(RAW / "lights.npz")
            k = (t["kind"] == K["canopy"]) & ((t["flags"] & 2) > 0)
            c, s = np.cos(t["az"][k]), np.sin(t["az"][k])
            at, u, v = np.c_[t["e"][k], t["n"][k]], np.c_[c, s] * PUMPS[0] / 2, np.c_[-s, c] * PUMPS[1] / 2
            pieces = shapely.polygons(np.stack([at - u - v, at + u - v, at + u + v, at - u + v], 1))
            g = np.r_[g, shapely.get_parts(shapely.union_all(shapely.buffer(pieces, 0.1, join_style="mitre")))]
            high = np.r_[high, np.full(len(g) - len(high), KINDS[K["canopy"]]["h"] + 1.0)]
            self.open = g, high, shapely.STRtree(g)
        g, high, tree = self.open
        rows, cols = B.shape
        B, R, share = B.copy(), np.full(B.shape, -1000, np.float32), np.ones(B.shape, np.float32)
        for i in np.sort(tree.query(shapely.box(x0, y1 - rows * res, x0 + cols * res, y1), predicate="intersects")):
            a, lap = g[i].bounds, int(14 / res)
            c0, c1 = max(int((a[0] - x0) / res) - lap, 0), min(int((a[2] - x0) / res) + lap, cols)
            r0, r1 = max(int((y1 - a[3]) / res) - lap, 0), min(int((y1 - a[1]) / res) + lap, rows)
            part = np.s_[r0:r1, c0:c1]
            under = rasterize([(g[i], 1)], out_shape=(r1 - r0, c1 - c0), transform=from_origin(x0 + c0 * res, y1 - r0 * res, res, res), fill=0, dtype="uint8") > 0
            if not under.any():
                continue
            top = np.median(G[part][under]) + high[i]
            # The lidar sees the same roof a little beside its outline.
            rim = ndimage.binary_dilation(under, iterations=int(4 / res)) & (np.abs(B[part] - top) < 1.5)
            B[part][under | rim] = -1000
            R[part][under] = top - 0.9
            h = high[i] - 0.9
            near = np.where(under, ndimage.distance_transform_edt(under) - 0.5, 0.5 - ndimage.distance_transform_edt(~under)) * res
            far = 2 * near.max() - near
            share[part] *= 1 - np.clip(0.5 * (near / np.hypot(near, h) + far / np.hypot(far, h)), 0, 1)
        return B, R, share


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

    from common import LOCAL_CRS
    from lights import Streets, inside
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


# Lit signs of Beale Street and its neighbours that hang low enough to light the pavement: east, north, height of the
# middle above the pavement, candela sent down. Places and sizes from photographs of 2023 and lidar; closed houses are left
# out. A neon panel of one square metre gives about 300 candela, a third of that downwards.
SIGNS = [
    (610.9, -554.2, 5.3, 460), (608.0, -532.5, 5.3, 460), (604.0, -548.5, 4.8, 200), (614.9, -555.6, 4.8, 320), (621.1, -558.4, 4.9, 900), (631.3, -561.1, 5.2, 480), (659.8, -570.4, 4.7, 270), (672.6, -573.2, 5.0, 400),
    (685.1, -576.7, 5.6, 170), (691.2, -578.8, 4.6, 230), (707.6, -585.0, 4.6, 340), (725.7, -590.9, 6.2, 800), (737.0, -578.0, 5.8, 350), (603.3, -569.7, 7.0, 1300), (593.0, -575.5, 7.0, 1300), (618.1, -575.7, 6.1, 400),
    (625.2, -576.7, 5.8, 560), (650.6, -584.3, 5.2, 680), (663.9, -589.1, 4.8, 260), (679.5, -594.1, 5.5, 670), (722.5, -607.3, 5.6, 650), (771.9, -615.7, 6.0, 900), (785.7, -618.2, 6.9, 600), (807.8, -621.7, 5.6, 1000),
    (800.6, -604.1, 3.4, 240), (764.7, -598.7, 3.3, 200), (872.0, -628.5, 4.8, 250), (886.1, -630.8, 5.2, 1500), (906.7, -633.0, 4.8, 230), (925.6, -618.2, 5.2, 300), (841.0, -626.5, 5.6, 700),
    (491.8, -526.8, 10.0, 1800), (938.7, -629.6, 10.0, 1800), (462.0, -526.7, 13.0, 1900), (456.5, -538.5, 4.2, 2600), (456.5, -533.5, 4.2, 2600), (735.0, -667.5, 5.5, 1200), (178.7, -1199.8, 4.7, 900),
    (204.3, -1128.3, 7.0, 500), (103.7, -1363.5, 3.6, 450), (265.5, -571.5, 3.8, 130), (214.0, -1117.0, 4.5, 350),
]


def lit_signs():
    """SIGNS, and in their place on Beale Street the list that pipeline/models/beale/build.py leaves: every sign with its lumens."""
    f = RAW / "beale/lamps.json"
    if not f.exists():
        return SIGNS
    own = [(a["e"], a["n"], max(a["height"], 1.0), a["lumens"] / 4 / math.pi * 0.8) for a in json.loads(f.read_text())]
    return own + [s for s in SIGNS if min(math.hypot(s[0] - o[0], s[1] - o[1]) for o in own) > 15]


def signs(out, blocked, x0, y1, step):
    """Adds the light of the signs: bare sources above flat ground."""
    rows, cols = out.shape
    px, py = x0 + (np.arange(cols) + 0.5) * step, y1 - (np.arange(rows) + 0.5) * step
    for e, n, h, cd in lit_signs():
        if not (x0 - 40 < e < x0 + cols * step + 40 and y1 - rows * step - 40 < n < y1 + 40):
            continue
        c, r = np.flatnonzero(abs(px - e) < 40), np.flatnonzero(abs(py - n) < 40)
        if len(c) and len(r):
            d2 = (px[c][None] - e) ** 2 + (py[r][:, None] - n) ** 2 + step * step / 12
            at = np.ix_(r, c)
            out[at] += np.where(blocked[at], 0, cd * h / (h * h + d2) ** 1.5 * np.clip(2 - np.sqrt(d2) / 20, 0, 1))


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


WIDE = np.array([k["size"] > 0.5 for k in KINDS])  # floodlights on masts, whose pools are wider than the dots of the sprites


def lamp_rows(x0, y0, x1, y1, step, new=1, only=None):
    """Lamps that reach a window, ready for _splat, and the pools of all kinds. `only` picks kinds."""
    t = np.load(RAW / "lights.npz")
    h = np.array([k["h"] for k in KINDS])[t["kind"]]
    arm = np.array([k["arm"] for k in KINDS])[t["kind"]]
    event = np.array([k["own"] in ("event", "stadium") for k in KINDS])[t["kind"]]
    e, n = t["e"] + np.cos(t["az"]) * arm, t["n"] + np.sin(t["az"]) * arm
    r = h * 7
    m = (e > x0 - r) & (e < x1 + r) & (n > y0 - r) & (n < y1 + r) & ~event
    if only is not None:
        m &= only[t["kind"]]
    # Lamps that are still sodium add to the warm channel and give what they always gave.
    amber = (t["flags"] & 4) > 0
    klm = np.where(amber, np.array([k["klm"][0] for k in KINDS])[t["kind"]], np.array([k["klm"][new] for k in KINDS])[t["kind"]]) * t["scale"]
    ch = np.where(amber, 2, np.array([k["map"] for k in KINDS])[t["kind"]])
    rows = np.stack([e, n, t["base"] + h, h, t["az"], klm * 1000, t["kind"], ch], 1)[m].astype(np.float64)
    return rows, np.array([pool(k, step / k["h"]) for k in KINDS])


GUARD = 16  # rows between two planes of a picture, see encode()


def encode(planes, path, quality):
    """Planes: street, white, warm in lux (any may be None), then sky views, one below the other. The rows between two of them
    repeat their edges, because WebP smooths the borders of its blocks and would mix one plane into the next."""
    img = []
    for i, p in enumerate(planes):
        if p is None:
            continue
        a = np.round(linear_to_srgb(np.clip(p / FULL[i], 0, 1)) * 255 if i < 3 else np.clip(p, 0, 1) * 255).astype(np.uint8)
        if img:
            img += [np.repeat(img[-1][-1:], GUARD // 2, 0), np.repeat(a[:1], GUARD // 2, 0)]
        img.append(a)
    Image.fromarray(np.concatenate(img), "L").save(path, quality=quality, method=6)
    return path.stat().st_size


def outside(p, roof, sigma):
    """Smooths a plane without mixing in what lies under roofs."""
    way = (~roof).astype(np.float64)
    w = ndimage.gaussian_filter(way, sigma)
    return np.where(roof, p, ndimage.gaussian_filter(p * way, sigma) / np.maximum(w, 1e-6))


def sky_outside(G, B, T, res, m, step, px, dirs, far):
    """Sky view of a square of texels: the mean of the two more open ones of four places in it that are not inside a wall. Walls
    are drawn in steps of a metre, and a place in the notch of such a step sees much less sky than the pavement does. Also the
    texels without any such place."""
    fine = _sky(G, B, T, res, m, step / 2, px * 2, px * 2, dirs, far)
    c = np.minimum((((np.arange(px * 2) + 0.5) * step / 2 + m) / res).astype(int), G.shape[0] - 1)
    way = B[np.ix_(c, c)] <= G[np.ix_(c, c)] + 2
    four = lambda a: a.reshape(px, 2, px, 2).transpose(0, 2, 1, 3).reshape(px, px, 4)
    n, out = four(way).sum(-1), []
    for p in fine:
        best = np.sort(four(np.where(way, p, -1)), -1)
        out.append(np.where(n > 1, (best[..., 3] + best[..., 2]) / 2, np.where(n == 1, best[..., 3], four(p).mean(-1))))
    return np.stack(out), n == 0


def near_tile(sf, shops, x, y):
    """One level 6 tile at 2.5 m. It is worked out 80 m wider than it is, so that nothing changes where two tiles meet."""
    x0, y0, x1, y1 = tile_bounds(6, x, y)
    m, res, step, pad = 240.0, 1.0, 2.5, 32
    x0, y0, x1, y1, px = x0 - pad * step, y0 - pad * step, x1 + pad * step, y1 + pad * step, 512 + 2 * pad
    G, B, T, known = sf.window(x0 - m, y0 - m, x1 + m, y1 + m, res)
    B, R, share = sf.uncover(G, B, x0 - m, y1 + m, res)
    sky, shut = sky_outside(G, B, T, res, m, step, px, 12, 250.0)
    c = ((np.arange(px) + 0.5) * step + m) / res
    ij = np.minimum(c.astype(int), G.shape[0] - 1)
    sky = sky * ndimage.uniform_filter(share, 3)[np.ix_(ij, ij)]
    # Lamps shine through below a bridge. Of its deck only the ragged edge would throw shadows.
    edge = ndimage.binary_dilation(sf.deck, iterations=2)
    edge &= np.abs(B - ndimage.maximum_filter(np.where(sf.deck, G, -1000), 5)) < 2.5
    B = np.where(edge, -1000, B)
    roof = shut | (B[np.ix_(ij, ij)] > G[np.ix_(ij, ij)] + 2)
    sky = np.stack([outside(p, roof, 0.7) for p in sky])
    out = np.zeros((3, px, px), np.float64)
    rows, pools = lamp_rows(x0, y0, x1, y1, step)
    _splat(out, roof, G.astype(np.float64), B.astype(np.float64), T.astype(np.float64), sf.deck, R.astype(np.float64), res, x0, y1, step, rows, pools, True)
    rim = ndimage.binary_dilation(sf.deck[np.ix_(ij, ij)], iterations=2)
    if rim.any():
        out = np.stack([np.where(rim, ndimage.median_filter(p, 3), p) for p in out])
    out = np.stack([outside(p, roof, 0.6) for p in out])  # one ray per texel draws the edges of shadows as stairs
    warm = np.zeros((px, px), np.float64)
    near = (shops[:, 0] > x0 - 30) & (shops[:, 0] < x1 + 30) & (shops[:, 1] > y0 - 30) & (shops[:, 1] < y1 + 30)
    _warm(warm, roof, x0, y1, step, shops[near].astype(np.float64))
    signs(warm, roof, x0, y1, step)
    warm += out[2]
    # Walls send part of the light back into the street.
    for p in (out[0], out[1], warm):
        around = ndimage.gaussian_filter(p, 7) / np.maximum(ndimage.gaussian_filter((~roof).astype(np.float64), 7), 0.15)
        p += np.where(roof, 0, 0.55 * around * (1 - sky[0]))
    planes = fill_inside([out[0], out[1], warm, sky[0], sky[1]], roof)
    k = int(m + pad * step)
    return planes[:, pad:-pad, pad:-pad], known[k:-k, k:-k].mean()


def city_tile(sf, shops, x, y):
    """One level 4 tile at 10 m, from 2 m lidar. Leaves its sky view at 40 m behind for the far map."""
    x0, y0, x1, y1 = tile_bounds(4, x, y)
    m, res, step, pad = 240.0, 2.0, 5.0, 16
    x0, y0, x1, y1, px = x0 - pad * step, y0 - pad * step, x1 + pad * step, y1 + pad * step, 1024 + 2 * pad
    G, B, T, known = sf.window(x0 - m, y0 - m, x1 + m, y1 + m, res)
    sky = _sky(G, B, T, res, m, step, px, px, 16, 250.0)
    ij = np.minimum((((np.arange(px) + 0.5) * step + m) / res).astype(int), G.shape[0] - 1)
    roof = B[np.ix_(ij, ij)] > G[np.ix_(ij, ij)] + 2
    planes = fill_inside([np.zeros((px, px))] * 3 + [sky[0], sky[1]], roof)[3:]
    half = lambda p: p.reshape(px // 2, 2, px // 2, 2).mean((1, 3))
    warm = np.zeros((px // 2, px // 2), np.float64)
    near = (shops[:, 0] > x0 - 30) & (shops[:, 0] < x1 + 30) & (shops[:, 1] > y0 - 30) & (shops[:, 1] < y1 + 30)
    _warm(warm, np.zeros((px // 2, px // 2), bool), x0, y1, 10.0, shops[near].astype(np.float64))
    # A touch softer than it could be: single crowns cost twice the bytes and are drawn as trees anyway.
    planes = [ndimage.gaussian_filter(half(planes[0]), 0.5), ndimage.gaussian_filter(half(planes[1]), 1.0)]
    cut = np.s_[pad // 2 : -(pad // 2), pad // 2 : -(pad // 2)]
    warm, planes = warm[cut], [p[cut] for p in planes]
    SHADE.mkdir(exist_ok=True)
    np.save(SHADE / f"{x}_{y}.npy", np.stack([p.reshape(128, 4, 128, 4).mean((1, 3)) for p in planes]).astype(np.float32))
    return [warm] + planes, known.mean()


def lamps_flat(x0, y0, x1, y1, step, only=None):
    """Light of all lamps without shadows, for coarse maps: street, white, warm."""
    rows, cols = round((y1 - y0) / step), round((x1 - x0) / step)
    out = np.zeros((3, rows, cols), np.float64)
    e = np.zeros((2, 2), np.float64)
    lamps, pools = lamp_rows(x0, y0, x1, y1, step, only=only)
    _splat(out, np.zeros((rows, cols), bool), e, e, e, e > 0, e, 1.0, x0, y1, step, lamps, pools, False)
    return out


def main():
    a = argparse.ArgumentParser()
    for k in ("near", "city", "far", "index", "check"):
        a.add_argument("--" + k, action="store_true")
    a.add_argument("--out", default=str(OUT / "light"))
    a.add_argument("--only", nargs="+", help="only these tiles, each as x,y")
    a.add_argument("--quality", type=int, default=62)
    o = a.parse_args()
    out = Path(o.out)
    sf = Surface()
    stamp(f"lidar sets: {[r for r, _ in sf.sets]}")
    shops = shopfronts()
    only = [tuple(map(int, t.split(","))) for t in o.only or []]
    if o.near:
        (out / "near").mkdir(parents=True, exist_ok=True)
        total = 0
        for x, y in only or NEAR:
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
        for x, y in only or [(x, y) for y in range(4, 13) for x in range(4, 13)]:
            planes, known = city_tile(sf, shops, x, y)
            if known < 0.02 and planes[0].max() < 0.5:  # woods and fields: the far map will do
                (out / f"city/{x}_{y}.webp").unlink(missing_ok=True)
                continue
            b = encode([None, None] + planes, out / f"city/{x}_{y}.webp", o.quality - 18)
            total += b
            stamp(f"city {x},{y}: {b} bytes, sky {planes[1].mean():.2f} {planes[2].mean():.2f}, known {known:.2f}")
        stamp(f"city: {total} bytes")
    if o.far:
        far_map(out, shops, o.quality + 10)
    if o.index:
        index(out)
    if o.check:
        practice(out)
        satellite()


def far_map(out, shops, quality):
    """The whole region at 40 m. The app shows 0.55 of this map, and the rest as a dot under each lamp, so that distant streets
    stay strings of dots. The wide pools of floodlights are not in it: 40 m would smear them, and lamp.vert.glsl draws them."""
    planes, wide = np.zeros((5, 1024, 1024)), np.zeros((3, 1024, 1024))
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
            planes[0][at], planes[1][at], planes[2][at] = mean(light[0]), mean(light[1]), mean(warm + light[2])
            flood = lamps_flat(x0, y0, x1, y1, 10.0, WIDE)
            for k in range(3):
                wide[k][at] = mean(flood[k])
            f = SHADE / f"{x + 4}_{y + 4}.npy"
            if f.exists():
                planes[3][at], planes[4][at] = np.load(f)
    np.save(RAW / "light_far.npy", planes.astype(np.float32))
    planes[:3] = np.maximum(planes[:3] - wide, 0)
    b = encode(list(planes), out / "far.webp", quality)
    stamp(f"far: {b} bytes, means " + " ".join(f"{p.mean():.3f}" for p in planes))


def practice(out):
    """Average light on carriageways by class of street, downtown and on car parks, against what engineers aim for."""
    from lights import DOWNTOWN, Streets, frame
    from roads.source import load

    osm = load()
    streets = Streets(osm)
    lots = shapely.STRtree(np.array([a["g"] for a in osm["areas"] if a["tags"].get("amenity") == "parking" and a["tags"].get("parking", "surface") == "surface" and a["g"].area > 2500], dtype=object))
    aim = {"residential": (3, 6), "tertiary": (4, 9), "secondary": (9, 17), "primary": (9, 17), "motorway": (6, 14), "downtown": (15, 30), "car parks": (10, 20)}
    got = {k: [] for k in aim}
    # Downtown as baked, shadows and reflections included, on all its streets.
    a, b, c, d = DOWNTOWN
    for x, y in [(32, 30), (32, 31), (32, 32)]:
        f = out / f"near/{x}_{y}.webp"
        if not f.exists():
            continue
        x0, y0, x1, y1 = tile_bounds(6, x, y)
        g = np.asarray(Image.open(f).convert("L"), np.float64) / 255
        g = np.stack([g[k * (512 + GUARD) :][:512] for k in range(3)])
        light = (np.where(g <= 0.04045, g / 12.92, ((g + 0.055) / 1.055) ** 2.4) * np.array(FULL)[:, None, None]).sum(0)
        for i in streets.tree.query(shapely.box(max(x0, a), max(y0, b), min(x1, c), min(y1, d))):
            r = streets.runs[i]
            if r["cl"].startswith("motorway") or r["g"].length < 40:
                continue
            _, p, nrm = frame(r["g"], 4.0)
            for off in np.linspace(-0.42, 0.42, 5):
                q = p + nrm * off * r["w"]
                m = (q[:, 0] > max(x0, a)) & (q[:, 0] < min(x1, c)) & (q[:, 1] > max(y0, b)) & (q[:, 1] < min(y1, d))
                if m.any():
                    got["downtown"].append(light[((y1 - q[m, 1]) / 2.5).astype(int), ((q[m, 0] - x0) / 2.5).astype(int)])
    for x, y in [(36, 31), (38, 29), (42, 32), (35, 27), (44, 36), (40, 25), (32, 31), (33, 30), (37, 35), (34, 23)]:
        x0, y0, x1, y1 = tile_bounds(6, x, y)
        light = lamps_flat(x0, y0, x1, y1, 2.5)
        g = lots.geometries[lots.query(shapely.box(x0, y0, x1, y1))]
        if len(g):
            got["car parks"].append(light.sum(0)[rasterize([(v, 1) for v in g], out_shape=light.shape[1:], transform=from_origin(x0, y1, 2.5, 2.5)) > 0])
        light = light[[0, 2]].sum(0)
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
        if not v:
            continue
        v = np.concatenate(v)
        stamp(f"{k:12s} mean {v.mean():5.1f} lx, half of it {np.percentile(v, 25):4.1f} to {np.percentile(v, 75):4.1f}, aim {aim[k][0]} to {aim[k][1]}")


def satellite():
    """Light sent up by the ground against what VIIRS on NOAA-20 sees: the daily radiance without clouds and moonlight."""
    from lights import SEEN_PER_LUX, radiance

    seen, e, n = radiance("night/gapfilled", -90.30, 34.95, -89.65, 35.35)
    lux = np.load(RAW / "light_far.npy")[:3].sum(0)
    # The sensor blurs to 750 m.
    nw = ndimage.gaussian_filter(lux * SEEN_PER_LUX, 750 / 2.355 / 40)
    c, r = ((e + FAR_HALF) / 40).astype(int), ((FAR_HALF - n) / 40).astype(int)
    on = (c >= 0) & (r >= 0) & (c < nw.shape[1]) & (r < nw.shape[0])
    mine = np.where(on, nw[np.clip(r, 0, nw.shape[0] - 1), np.clip(c, 0, nw.shape[1] - 1)], np.nan)
    fair = on & np.isfinite(seen) & (seen > 3) & (seen < 33)
    ratio = mine[fair] / seen[fair]
    stamp(f"satellite: {int(fair.sum())} pixels between 3 and 33 nW/cm2/sr: the model has {mine[fair].sum() / seen[fair].sum():.2f} of the light, median {np.median(ratio):.2f}, half of them {np.percentile(ratio, 25):.2f} to {np.percentile(ratio, 75):.2f}, correlation of logarithms {np.corrcoef(np.log(mine[fair] + 0.3), np.log(seen[fair]))[0, 1]:.2f}")
    for name, (x, y, d) in dict(downtown=(700, 0, 900), midtown=(5000, -500, 1500), airport=(7500, -9500, 1500), whitehaven=(2500, -13000, 1500), germantown=(20000, -7000, 2000), east=(14000, -3000, 2000), bartlett=(20000, 9000, 1500), frayser=(3000, 9000, 1500), west_memphis=(-10500, 1500, 1500), arkansas=(-12000, 8000, 3000), wolf_bottoms=(9000, 6500, 800)).items():
        m = (abs(e - x) < d) & (abs(n - y) < d) & on
        full = (seen[m] > 37).mean()
        stamp(f"  {name:12s} model {mine[m].mean():6.1f}, seen {seen[m].mean():5.1f} nW/cm2/sr" + (f" ({full:.0%} of it beyond the scale)" if full > 0.1 else ""))
    np.savez_compressed(RAW / "night/compare.npz", mine=mine, seen=seen, e=e, n=n)


def index(out):
    """light.json: what the app has to know before it can ask for tiles."""
    glow = json.loads((OUT / "light/light.json").read_text())["glow"]
    names = lambda d: sorted([int(v) for v in f.stem.split("_")] for f in (out / d).glob("*.webp"))
    kinds = [{k: v for k, v in kind.items()} for kind in KINDS]
    (out / "light.json").write_text(json.dumps(dict(glow=glow, full=FULL, cut=QCUT, amber=AMBER, kinds=kinds, near=names("near"), city=names("city")), separators=(",", ":")))


# Level 6 tiles worth 2.5 m: downtown, Mud Island and Harbor Town, the Medical District; then places where people walk about:
# Crosstown, Overton Park, Overton Square, Cooper-Young and Graceland.
NEAR = [(x, y) for y in range(28, 35) for x in range(30, 35)] + [(35, 31), (35, 32), (36, 32), (36, 31), (36, 30), (36, 29), (34, 23)]


if __name__ == "__main__":
    main()
