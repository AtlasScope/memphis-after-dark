"""Where the trees of Memphis stand, how tall and wide they are and what kind they look like.

    MAD_RAW=... python pipeline/trees.py learn          teach a classifier what trees look like in the 2025 picture
    MAD_RAW=... python pipeline/trees.py picture r0     tree likelihood from the picture: r0 at 0.6 m, city at 1.2 m
    MAD_RAW=... python pipeline/trees.py crowns r0      single crowns downtown, half-metre lidar
    MAD_RAW=... python pipeline/trees.py crowns city    single crowns within about 8 km, 1 m lidar grid
    MAD_RAW=... python pipeline/trees.py settle r0      strikes trees felled since the lidar and adds those planted (also city)
    MAD_RAW=... python pipeline/trees.py publish        species, placing, tiles and maps for the browser (tree_plan.py)

Input under MAD_RAW: lidar/r0_*_050.tif, trees/top_1m.npy and low_1m.npy (highest and lowest last return per metre,
from the 2017 county survey), ground/r0_1m.tif, ground/r1_4m.tif, imagery/r0_2025_030.tif and r1_2025_120.tif
(June 2025), trees/s2_20251230_10m.tif (30 December 2025), osm/, overture/. Work files go to MAD_RAW/trees/.

The lidar was flown with the leaves off in 2017: it gives crowns, heights and, through the share of pulses that reach
the ground, which trees are evergreen. The June 2025 picture says which of them still stand and shows what was planted
since. A tree top leans away from the camera in that picture, so greenness is read where the top is pictured.
"""
from __future__ import annotations

import sys
import time
from multiprocessing import Pool

import cv2
import numpy as np
import rasterio
from numba import njit
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from scipy import ndimage

from common import GAUGE_ZERO, OUT, RAW

cv2.setNumThreads(1)
WORK = RAW / "trees"
R0 = (-3500, -4500, 3000, 3500)
CITY = (-3500, -12500, 9000, 8000)  # the rectangle of the 1 m grid
FIELDS = ("e", "n", "ground", "height", "radius", "skirt", "opaque", "ndvi", "bright", "cover")


def window(path, bounds, res, band=1, how=Resampling.bilinear):
    with rasterio.open(path) as d:
        h, w = round((bounds[3] - bounds[1]) / res), round((bounds[2] - bounds[0]) / res)
        b = [band] if np.isscalar(band) else list(band)
        a = d.read(b, window=from_bounds(*bounds, d.transform), out_shape=(len(b), h, w), resampling=how, boundless=True, fill_value=d.nodata if d.nodata is not None else 0)
    return a[0] if np.isscalar(band) else a


def lean():
    sys.path.insert(0, str(RAW / "imagery"))
    from lean_reader import Lean

    return Lean("2025")


def greenness(rgbn):
    r, n = rgbn[0].astype(np.float32), rgbn[3].astype(np.float32)
    return (n - r) / np.maximum(n + r, 1)


def crowns(chm, cell, veg, sharp=1.0):
    """Splits a canopy height model into crowns. Returns labels and the marker heights."""
    from skimage.segmentation import watershed

    k = max(3, int(round(2.0 / cell)) | 1)
    # Leafless crowns are full of holes.
    c = cv2.morphologyEx(np.where(veg, chm, 0).astype(np.float32), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    fine = cv2.GaussianBlur(c, (0, 0), 0.75 / cell)
    broad = cv2.GaussianBlur(c, (0, 0), 1.45 / cell)
    s = np.where(broad > 14, broad, fine) * 0.5 + 0.5 * broad
    top = np.zeros(s.shape, bool)
    # The taller the tree, the wider the ground it holds.
    for lo, hi, reach in ((2.0, 5, 1.1), (5, 9, 1.7), (9, 14, 2.4), (14, 20, 3.0), (20, 60, 3.6)):
        r = int(round(reach * sharp / cell))
        y, x = np.ogrid[-r : r + 1, -r : r + 1]
        m = cv2.dilate(s, (x * x + y * y <= r * r).astype(np.uint8))
        top |= (s >= m) & (s > lo) & (s <= hi)
    marks, n = ndimage.label(top, np.ones((3, 3)))
    mask = c > np.maximum(1.8, 0.0)
    lab = watershed(-s, marks, mask=mask)
    return lab, c, s, n


@njit(cache=True)
def tally(lab, c, last, valid, n, cell):
    """Per crown: area, height, centre of mass, position of the top, share of pulses stopped, height of the skirt."""
    out = np.zeros((n + 1, 9))
    top = np.zeros(n + 1)
    h, w = lab.shape
    for y in range(h):
        for x in range(w):
            l = lab[y, x]
            if l > 0 and c[y, x] > top[l]:
                top[l] = c[y, x]
                out[l, 6], out[l, 7] = x, y
    for y in range(h):
        for x in range(w):
            l = lab[y, x]
            if l == 0 or c[y, x] < 0.32 * top[l]:
                continue
            out[l, 0] += 1
            k = c[y, x]
            out[l, 1] += k
            out[l, 2] += k * x
            out[l, 3] += k * y
            if valid[y, x]:
                out[l, 4] += 1
                if last[y, x] > max(1.5, 0.22 * top[l]):
                    out[l, 5] += 1
    out[:, 8] = top
    return out


def quantile_height(lab, c, n, q):
    """A robust height for each crown, a little below the single highest pulse."""
    idx = np.flatnonzero(lab)
    l, v = lab.ravel()[idx], c.ravel()[idx]
    o = np.lexsort((v, l))
    l, v = l[o], v[o]
    start = np.searchsorted(l, np.arange(n + 1))
    end = np.searchsorted(l, np.arange(n + 1), side="right")
    at = np.clip(start + ((end - start) * q).astype(int), 0, len(v) - 1)
    return np.where(end > start, v[at], 0)


def r0_block(b):
    x0, y0, x1, y1 = b
    pad, cell = 30, 0.5
    box = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    L = RAW / "lidar"
    cls = window(L / "r0_class_050.tif", box, cell, how=Resampling.nearest)
    if not (cls == 5).any():
        return np.zeros((0, len(FIELDS)))
    dsm = window(L / "r0_dsm_050.tif", box, cell, how=Resampling.nearest)
    dtm = window(L / "r0_dtm_050.tif", box, cell, how=Resampling.nearest)
    last = window(L / "r0_last_050.tif", box, cell, how=Resampling.nearest)
    ok = (dsm > -100) & (dtm > -100)
    chm = np.where(ok, dsm - dtm, 0).clip(0, 48)
    low = np.where(ok & (last > -100), last - dtm, 0)
    # Greenness where each top is pictured.
    img = window(RAW / "imagery/r0_2025_030.tif", (box[0] - 12, box[1] - 12, box[2] + 12, box[3] + 12), cell, band=(1, 2, 3, 4), how=Resampling.average)
    nd, br = greenness(img), img[:3].mean(0).astype(np.float32)
    h, w = chm.shape
    yy, xx = np.mgrid[0:h, 0:w]
    e, n = box[0] + (xx + 0.5) * cell, box[3] - (yy + 0.5) * cell
    e2, n2 = LEAN.image(e, n, chm)
    coords = [((box[3] + 12) - n2) / cell - 0.5, (e2 - (box[0] - 12)) / cell - 0.5]
    nd = ndimage.map_coordinates(nd, coords, order=1, mode="nearest")
    br = ndimage.map_coordinates(br, coords, order=1, mode="nearest")
    veg = (cls == 5) & (chm > 1.6)
    # Rails, cables and balconies reach class 5 as thin streaks.
    solid = ndimage.uniform_filter(veg.astype(np.float32), 5) > 0.3
    veg &= solid
    lab, c, s, count = crowns(chm, cell, veg)
    if count == 0:
        return np.zeros((0, len(FIELDS)))
    t = tally(lab, c, low.astype(np.float32), ok & (last > -100), count, cell)
    q = quantile_height(lab, c, count, 0.97)
    cover = ndimage.uniform_filter((c > 3).astype(np.float32), int(60 / cell))
    return collect(t, q, lab, c, count, cell, box, b, dtm, nd, br, cover)


def collect(t, q, lab, c, count, cell, box, b, dtm, nd, br, cover):
    idx = np.arange(1, count + 1)
    area = t[1:, 0] * cell**2
    ok = area > 1.2
    idx, t, area, q = idx[ok], t[1:][ok], area[ok], q[1:][ok]
    k = np.maximum(t[:, 1], 1e-6)
    cx, cy = t[:, 2] / k, t[:, 3] / k
    # The trunk stands between the highest point and the middle of the crown.
    x, y = 0.65 * cx + 0.35 * t[:, 6], 0.65 * cy + 0.35 * t[:, 7]
    e, n = box[0] + (x + 0.5) * cell, box[3] - (y + 0.5) * cell
    inside = (e >= b[0]) & (e < b[2]) & (n > b[1]) & (n <= b[3])
    ix, iy = np.clip(x.round().astype(int), 0, lab.shape[1] - 1), np.clip(y.round().astype(int), 0, lab.shape[0] - 1)
    core = np.where((lab > 0) & (c > 0.45 * np.concatenate([[1], np.maximum(quantile_height(lab, c, count, 0.97)[1:], 1)])[lab]), lab, 0)
    g = ndimage.mean(nd, core, idx)
    br_ = ndimage.mean(br, core, idx)
    skirt = quantile_height(np.where(c > 1.5, lab, 0), c, count, 0.06)[idx]
    out = np.column_stack([e, n, dtm[iy, ix], q, np.sqrt(area / np.pi), skirt / np.maximum(q, 1), t[:, 5] / np.maximum(t[:, 4], 1), g, br_, cover[iy, ix]])
    return out[inside]


def init():
    global LEAN
    LEAN = lean()


def city_block(b):
    """The same on the 1 m grid of the wider city, where one cell in three is empty."""
    x0, y0, x1, y1 = b
    pad, cell = 40, 1.0
    box = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    top, low = np.load(WORK / "top_1m.npy", mmap_mode="r"), np.load(WORK / "low_1m.npy", mmap_mode="r")
    H, W = top.shape
    r0, r1, c0, c1 = CITY[3] - box[3], CITY[3] - box[1], box[0] - CITY[0], box[2] - CITY[0]
    rr, cc = slice(max(r0, 0), min(r1, H)), slice(max(c0, 0), min(c1, W))
    A = np.full((r1 - r0, c1 - c0), np.nan, np.float32)
    B = A.copy()
    at = (slice(rr.start - r0, rr.stop - r0), slice(cc.start - c0, cc.stop - c0))
    A[at], B[at] = top[rr, cc], low[rr, cc]
    ground = window(RAW / "ground/r1_4m.tif", box, cell)
    ground = np.where(np.isfinite(ground), ground, np.nanmedian(ground))
    chm = np.clip(A - ground, 0, 46)
    seen = np.isfinite(chm)
    if not (chm[seen] > 2.5).any():
        return np.zeros((0, len(FIELDS)))
    # Empty cells take the mean of their neighbours.
    v, m = np.where(seen, chm, 0), seen.astype(np.float32)
    for size in (3, 5):
        a, k = ndimage.uniform_filter(v * m, size), ndimage.uniform_filter(m, size)
        fill = (m == 0) & (k > 0.02)
        v[fill], m[fill] = a[fill] / k[fill], 1
    img = window(RAW / "imagery/r1_2025_120.tif", (box[0] - 12, box[1] - 12, box[2] + 12, box[3] + 12), cell, band=(1, 2, 3, 4), how=Resampling.bilinear)
    nd, br = greenness(img), img[:3].mean(0).astype(np.float32)
    built = footprints(box, cell, 0.8)
    dx, dy = picture_shift(np.where(built, 0, v), nd)
    h, w = v.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    k = v / 15
    coords = [yy + 12 - dy * k, xx + 12 + dx * k]
    nd = ndimage.map_coordinates(nd, coords, order=1, mode="nearest")
    br = ndimage.map_coordinates(br, coords, order=1, mode="nearest")
    veg = (v > 2.2) & ~built
    veg &= ndimage.uniform_filter(veg.astype(np.float32), 3) > 0.4
    lab, c, s, count = crowns(v, cell, veg)
    if count == 0:
        return np.zeros((0, len(FIELDS)))
    valid = np.isfinite(B)
    t = tally(lab, c, np.where(valid, B - ground, 0).astype(np.float32), valid, count, cell)
    q = quantile_height(lab, c, count, 0.95)
    cover = ndimage.uniform_filter((c > 3).astype(np.float32), 60)
    return collect(t, q, lab, c, count, cell, box, b, ground, nd, br, cover)


# ---------------------------------------------------------------------------------------------------------------
# What a tree looks like from above: learned from places where the lidar already knows the answer.

PICTURES = {"r0": ("imagery/r0_2025_030.tif", 0.6, R0), "city": ("imagery/r1_2025_120.tif", 1.2, (-16500, -18400, 25800, 11050))}


def looks(img, cell):
    """Per pixel: colour, greenness, roughness and how it differs from its surroundings."""
    f = img.astype(np.float32)
    r, g, b, n = f
    br = (r + g + b) / 3
    nd = (n - r) / np.maximum(n + r, 1)
    out = [r, g, b, n, nd, (n - g) / np.maximum(n + g, 1), g / np.maximum(br, 1), b / np.maximum(br, 1)]
    for size in (2.4, 6.0):
        k = max(3, int(round(size / cell)) | 1)
        mb = ndimage.uniform_filter(br, k)
        out += [mb, np.sqrt(np.maximum(ndimage.uniform_filter(br * br, k) - mb * mb, 0)), ndimage.uniform_filter(nd, k)]
        mn = ndimage.uniform_filter(n, k)
        out.append(np.sqrt(np.maximum(ndimage.uniform_filter(n * n, k) - mn * mn, 0)))
    k = max(5, int(round(15 / cell)) | 1)
    out += [br - ndimage.uniform_filter(br, k), nd - ndimage.uniform_filter(nd, k), n - ndimage.uniform_filter(n, k)]
    return np.stack(out, -1)


def lessons(which, b, rng, take=5000):
    """Labelled pixels from one block: crowns and open ground, where the lidar is sure."""
    file, cell, _ = PICTURES[which]
    pad = 20
    box = (b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad)
    img = window(RAW / file, box, cell, band=(1, 2, 3, 4), how=Resampling.average)
    X = looks(img, cell)
    c = 0.5
    cls = window(RAW / "lidar/r0_class_050.tif", box, c, how=Resampling.nearest)
    chm = window(RAW / "lidar/r0_dsm_050.tif", box, c, how=Resampling.nearest) - window(RAW / "lidar/r0_dtm_050.tif", box, c, how=Resampling.nearest)
    veg = (cls == 5) & (chm > 2.5) & (chm < 45)
    veg = ndimage.binary_opening(ndimage.binary_closing(veg, iterations=2), iterations=2)
    h, w = X.shape[:2]
    y, x = np.nonzero(veg)
    e, n = box[0] + (x + 0.5) * c, box[3] - (y + 0.5) * c
    e, n = LEAN.image(e, n, chm[y, x])
    P = np.zeros((h, w), np.float32)
    iy, ix = ((box[3] - n) / cell).astype(int), ((e - box[0]) / cell).astype(int)
    ok = (iy >= 0) & (iy < h) & (ix >= 0) & (ix < w)
    np.add.at(P, (iy[ok], ix[ok]), 1)
    P = ndimage.binary_erosion(P >= (cell / c) ** 2 * 0.4, iterations=1)
    tall = ndimage.binary_dilation(((cls == 5) & (chm > 1)) | (chm > 3), iterations=int(5 / c))
    free = ((cls == 2) & (chm < 0.6) & ~tall) | ndimage.binary_erosion(cls == 6, iterations=8)
    F = free[np.minimum((np.arange(h) + 0.5) * cell / c, free.shape[0] - 1).astype(int)][:, np.minimum((np.arange(w) + 0.5) * cell / c, free.shape[1] - 1).astype(int)]
    F &= ~ndimage.binary_dilation(P, iterations=2)
    Xs, ys = [], []
    for m, v in ((P, 1), (F, 0)):
        i = np.flatnonzero(m.ravel())
        if len(i):
            i = rng.choice(i, min(take, len(i)), replace=False)
            Xs.append(X.reshape(-1, X.shape[-1])[i])
            ys.append(np.full(len(i), v))
    return (np.vstack(Xs), np.concatenate(ys)) if Xs else (np.zeros((0, X.shape[-1])), np.zeros(0))


def learn():
    import pickle

    from sklearn.ensemble import HistGradientBoostingClassifier

    init()
    rng = np.random.default_rng(4)
    for which in PICTURES:
        Xs, ys = [], []
        for _ in range(70):
            x, y = rng.uniform(-1200, 2700), rng.uniform(-4300, 3200)
            X, v = lessons(which, (int(x), int(y), int(x) + 260, int(y) + 260), rng, 3000)
            Xs.append(X)
            ys.append(v)
        X, y = np.vstack(Xs), np.concatenate(ys)
        cut = int(len(X) * 0.8)
        m = HistGradientBoostingClassifier(max_iter=130, max_leaf_nodes=23, learning_rate=0.11, min_samples_leaf=200, class_weight="balanced")
        m.fit(X[:cut], y[:cut])
        p = m.predict_proba(X[cut:])[:, 1] > 0.5
        t = y[cut:] > 0.5
        print(which, len(X), "samples, held out: precision %.3f recall %.3f" % ((p & t).sum() / p.sum(), (p & t).sum() / t.sum()), flush=True)
        pickle.dump(m, open(WORK / f"looks_{which}.pkl", "wb"))


def picture_block(a):
    which, b = a
    file, cell, _ = PICTURES[which]
    pad = 24 * cell
    box = (b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad)
    img = window(RAW / file, box, cell, band=(1, 2, 3, 4), how=Resampling.average if which == "r0" else Resampling.nearest)
    X = looks(img, cell)[24:-24, 24:-24]
    h, w = X.shape[:2]
    X = X.reshape(-1, X.shape[-1])
    nd = X[:, 4]
    out = np.zeros(len(X), np.float32)
    go = nd > -0.12  # nothing green, nothing to ask
    if go.any():
        out[go] = MODEL.predict_proba(X[go])[:, 1]
    return b, (out.reshape(h, w) * 255).round().astype(np.uint8)


def init_picture(which):
    global MODEL
    import pickle

    MODEL = pickle.load(open(WORK / f"looks_{which}.pkl", "rb"))


def picture(which):
    from rasterio.transform import from_origin

    from common import LOCAL_CRS

    _, cell, box = PICTURES[which]
    step = 512 * cell
    blocks = [(which, (box[0] + i * step, box[3] - (j + 1) * step, box[0] + (i + 1) * step, box[3] - j * step))
              for j in range(int(np.ceil((box[3] - box[1]) / step))) for i in range(int(np.ceil((box[2] - box[0]) / step)))]
    W, H = int(np.ceil((box[2] - box[0]) / step)) * 512, int(np.ceil((box[3] - box[1]) / step)) * 512
    t = time.time()
    with rasterio.open(WORK / f"looks_{which}.tif", "w", driver="GTiff", width=W, height=H, count=1, dtype="uint8", crs=LOCAL_CRS, tiled=True, blockxsize=512,
                       blockysize=512, compress="deflate", transform=from_origin(box[0], box[3], cell, cell)) as d, Pool(2, initializer=init_picture, initargs=(which,)) as p:
        for i, (b, a) in enumerate(p.imap_unordered(picture_block, blocks)):
            d.write(a, 1, window=((round((box[3] - b[3]) / cell), round((box[3] - b[3]) / cell) + 512), (round((b[0] - box[0]) / cell), round((b[0] - box[0]) / cell) + 512)))
            if i % 100 == 0:
                print(i, "/", len(blocks), f"{time.time() - t:.0f}s", flush=True)
    print("done", f"{time.time() - t:.0f}s")


def picture_shift(v, nd):
    """How far a 15 m tree top is pictured from where it stands, from matching tall canopy with greenness."""
    tall = ndimage.gaussian_filter((v > 8).astype(np.float32), 1)
    if tall.mean() < 0.01:
        return 0.0, 0.0
    a = tall - tall.mean()
    best, at = -1e9, (0, 0)
    g = nd - ndimage.uniform_filter(nd, 60)
    for dy in range(-6, 7):
        for dx in range(-6, 7):
            r = (a * g[12 - dy : 12 - dy + a.shape[0], 12 + dx : 12 + dx + a.shape[1]]).mean() - 2e-5 * (dx * dx + dy * dy)
            if r > best:
                best, at = r, (dx, dy)
    return float(at[0]), float(at[1])


_foot = None


def footprints(box, cell, grow):
    """Cells covered by buildings."""
    global _foot
    import shapely
    from rasterio.features import rasterize
    from rasterio.transform import from_origin

    if _foot is None:
        z = np.load(WORK / "footprints.npz", allow_pickle=True)
        _foot = (shapely.STRtree(shapely.from_wkb(z["wkb"])),)
    tree = _foot[0]
    hit = tree.geometries[tree.query(shapely.box(*box))]
    h, w = round((box[3] - box[1]) / cell), round((box[2] - box[0]) / cell)
    if len(hit) == 0:
        return np.zeros((h, w), bool)
    return rasterize([(g, 1) for g in shapely.buffer(hit, grow)], out_shape=(h, w), transform=from_origin(box[0], box[3], cell, cell), fill=0).astype(bool)


# ---------------------------------------------------------------------------------------------------------------
# Lidar of 2017 against the picture of 2025: what still stands, what is gone, what is new.


class Likelihood:
    """Mean tree likelihood round a place in the picture, read block by block."""

    def __init__(self, which):
        self.cell, self.box = PICTURES[which][1:]
        self.d = rasterio.open(WORK / f"looks_{which}.tif")

    def read(self, box):
        w, h = round((box[2] - box[0]) / self.cell), round((box[3] - box[1]) / self.cell)
        return self.d.read(1, window=from_bounds(*box, self.d.transform), out_shape=(h, w), boundless=True, fill_value=0).astype(np.float32) / 255

    def around(self, P, box, e, n, r):
        """The mean within about r of each place."""
        y, x = (box[3] - n) / self.cell - 0.5, (e - box[0]) / self.cell - 0.5
        out = np.zeros(len(e), np.float32)
        for lo, hi in ((0, 1.6), (1.6, 3), (3, 5), (5, 99)):
            m = (r >= lo) & (r < hi)
            if m.any():
                k = max(1, int(round({0: 1.0, 1.6: 2.0, 3: 3.6, 5: 6.0}[lo] / self.cell)) | 1)
                out[m] = ndimage.map_coordinates(ndimage.uniform_filter(P, k), [y[m], x[m]], order=1, mode="nearest")
        return out


def discs(shape, box, cell, e, n, r):
    """Cells under round crowns."""
    m = np.zeros(shape, bool)
    for x, y, q in zip((e - box[0]) / cell, (box[3] - n) / cell, r / cell):
        x0, x1, y0, y1 = max(0, int(x - q)), min(shape[1], int(x + q) + 2), max(0, int(y - q)), min(shape[0], int(y + q) + 2)
        if x0 < x1 and y0 < y1:
            yy, xx = np.ogrid[y0:y1, x0:x1]
            m[y0:y1, x0:x1] |= (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 <= q * q
    return m


def settle(which):
    """Checks each lidar crown against the picture and adds trees that only the picture shows."""
    init()
    a = np.load(WORK / f"crowns_{which}.npz")
    c = np.column_stack([a[k] for k in FIELDS])
    look = Likelihood(which)
    box, step, cell = (R0 if which == "r0" else CITY), 500, look.cell
    out, gone, new = [], 0, 0
    for y0 in range(box[1], box[3], step):
        for x0 in range(box[0], box[2], step):
            pad = 40
            b = (x0 - pad, y0 - pad, x0 + step + pad, y0 + step + pad)
            near = c[(c[:, 0] > b[0]) & (c[:, 0] < b[2]) & (c[:, 1] > b[1]) & (c[:, 1] < b[3])]
            P = look.read(b)
            if not len(near) and P.max() < 0.5:
                continue
            e, n, h, r = near[:, 0], near[:, 1], near[:, 3], near[:, 4]
            if which == "r0":
                pe, pn = LEAN.image(e, n, h * 0.75)
            else:
                pe, pn = e, n
            p = look.around(P, b, pe, pn, r)
            nd = near[:, 7]
            # Leaves show in both the learned look and plain greenness; shaded crowns fail one of them.
            ok = (p > 0.5) | ((p > 0.3) & (nd > 0.16)) | (nd > 0.34)
            own = (e >= x0) & (e < x0 + step) & (n >= y0) & (n < y0 + step)
            gone += int((own & ~ok).sum())
            out.append(np.column_stack([near[own & ok], p[own & ok], np.zeros((own & ok).sum())]))
            # What the picture shows and no crown explains.
            free = (P > 0.66) & ~discs(P.shape, b, cell, pe[ok], pn[ok], r[ok] * 1.15 + 0.8)
            free = ndimage.binary_opening(free, structure=np.ones((2, 2)), iterations=1 if cell > 1 else 2)
            if not free.any():
                continue
            dist = ndimage.distance_transform_edt(free) * cell
            s = ndimage.gaussian_filter(dist, 0.9 / cell)
            k = int(round(2.6 / cell)) | 1
            y, x = np.nonzero((s >= ndimage.maximum_filter(s, size=k)) & (dist > 0.75))
            if not len(y):
                continue
            q = np.clip(dist[y, x] * 1.2 + 0.25, 1.0, 4.6)
            ie, in_ = b[0] + (x + 0.5) * cell, b[3] - (y + 0.5) * cell
            tall = np.clip(2.4 + 2.3 * q, 3.5, 12)
            if which == "r0":
                ge, gn = ie, in_
                for _ in range(3):
                    fe, fn = LEAN.image(ge, gn, tall * 0.7)
                    ge, gn = ge + ie - fe, gn + in_ - fn
            else:
                ge, gn = ie, in_
            own = (ge >= x0) & (ge < x0 + step) & (gn >= y0) & (gn < y0 + step)
            m = int(own.sum())
            new += m
            row = np.zeros((m, len(FIELDS) + 2), np.float32)
            row[:, 0], row[:, 1], row[:, 3], row[:, 4] = ge[own], gn[own], tall[own], q[own]
            row[:, 5], row[:, 6], row[:, 7], row[:, 8], row[:, 9] = 0.3, 0.1, 0.4, 110, 0.1
            row[:, 10], row[:, 11] = P[y[own], x[own]], 1
            out.append(row)
    a = np.vstack(out)
    np.savez_compressed(WORK / f"settled_{which}.npz", **{k: a[:, i].astype(np.float32) for i, k in enumerate((*FIELDS, "look", "young"))})
    print(which, len(c), "crowns,", gone, "not seen any more or false,", new, "new,", len(a), "trees")


def save_footprints():
    import duckdb
    import pyproj
    import shapely

    from common import LOCAL_CRS
    from tree_site import SHIFT

    c = duckdb.connect()
    c.execute("LOAD spatial")
    rows = c.execute(f"select ST_AsWKB(geometry) from '{RAW}/overture/building.parquet'").fetchall()
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    g = shapely.from_wkb([bytes(r[0]) for r in rows])
    g = shapely.transform(g, lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1) + SHIFT)
    np.savez(WORK / "footprints.npz", wkb=np.array(shapely.to_wkb(shapely.make_valid(g)), dtype=object))


def run_crowns(which, part=None):
    box, step, job = (R0, 500, r0_block) if which == "r0" else (CITY, 500, city_block)
    box = part or box
    if which == "city" and not (WORK / "footprints.npz").exists():
        save_footprints()
    blocks = [(x, y, min(x + step, box[2]), min(y + step, box[3])) for y in range(box[1], box[3], step) for x in range(box[0], box[2], step)]
    if which == "city":
        blocks = [b for b in blocks if np.hypot(b[0] + 250, b[1] + 250) < 9800 or b[1] < -8000 and abs(b[0] - 5000) < 4500]
    t, out = time.time(), []
    with Pool(2, initializer=init, maxtasksperchild=40) as p:
        for i, a in enumerate(p.imap_unordered(job, blocks)):
            out.append(a)
            if i % 25 == 0:
                print(i, "/", len(blocks), sum(map(len, out)), "crowns", f"{time.time() - t:.0f}s", flush=True)
    a = np.vstack(out)
    np.savez_compressed(WORK / f"crowns_{which}.npz", **{k: a[:, i].astype(np.float32) for i, k in enumerate(FIELDS)})
    print(which, len(a), "crowns", f"{time.time() - t:.0f}s")


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "crowns":
        run_crowns(sys.argv[2], tuple(map(int, sys.argv[3:7])))  # optionally only a rectangle, for tests
    elif what == "learn":
        learn()
    elif what == "picture":
        picture(sys.argv[2])
    elif what == "settle":
        settle(sys.argv[2])
    elif what == "publish":
        import tree_plan

        tree_plan.publish()
