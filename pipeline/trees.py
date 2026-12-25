"""Where the trees of Memphis stand, how tall and wide they are and what kind they look like.

    MAD_RAW=... python pipeline/trees.py crowns r0      single crowns downtown, half-metre lidar
    MAD_RAW=... python pipeline/trees.py crowns city    single crowns within about 8 km, 1 m lidar grid
    MAD_RAW=... python pipeline/trees.py settle r0      strikes trees felled since the lidar and adds those planted (also city)
    MAD_RAW=... python pipeline/trees.py cover          share of the land under trees out to the edge of the picture
    MAD_RAW=... python pipeline/tree_canopy.py          crowns in the June 2025 picture, pixel by pixel
    MAD_RAW=... python pipeline/trees.py publish        today's sizes, species, placing and tiles for the browser (tree_plan.py)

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
# Lidar of 2017 against the picture of June 2025: what still stands, what is gone, what is new.
#
# The picture was taken at 10:24 with the sun in the east, so everything tall throws a shadow to the west that is
# black in near infrared. A lawn is as green as a crown but paler, smoother and throws none. This decides nearly all
# cases, and for trees the lidar never saw, the shadow gives the width and the height as well.

PICTURE, PIXEL = "imagery/r0_2025_030.tif", 0.6
SUN, ELEVATION = np.radians(99.0), np.radians(54.2)  # measured by matching shadows cast by the lidar surface
AWAY = (-np.sin(SUN), -np.cos(SUN))  # east and north of the way the shadows fall
SPOTS = [(0.0, 0.0)] + [(0.4 * np.cos(a), 0.4 * np.sin(a)) for a in np.arange(4) * np.pi / 2] + [(0.72 * np.cos(a), 0.72 * np.sin(a)) for a in np.arange(8) * np.pi / 4 + 0.2]


def views(img):
    """Leaves, shade, roughness in near infrared and visible brightness."""
    r, nir = img[0].astype(np.float32), img[3].astype(np.float32)
    v = img[:3].mean(0).astype(np.float32)
    nd = (nir - r) / np.maximum(nir + r, 1)
    m = ndimage.uniform_filter(nir, 5)
    rough = np.sqrt(np.maximum(ndimage.uniform_filter(nir * nir, 5) - m * m, 0))
    # Golden leaves are far more green than grey, as a lush lawn is, but unlike it hold more red than blue.
    green = ndimage.uniform_filter(3 * img[1].astype(np.float32) - 3 * v, 3)
    golden = np.minimum(green - 50, ndimage.uniform_filter(r - img[2], 3) - 6)
    return {"leaf": (nir > 88) & (nd > 0.06), "dark": (nir < 60) & (v < 98) & (nir > 0), "rough": rough, "v": ndimage.uniform_filter(v, 3), "nd": nd, "nir": nir, "green": green, "golden": golden}


def stands(see, box, e, n, r):
    """Whether a crown seen by the lidar is still in the picture. e, n: where its middle is pictured."""
    x, y = lambda e: (e - box[0]) / PIXEL - 0.5, lambda n: (box[3] - n) / PIXEL - 0.5
    X, Y = x(np.stack([e + a * r for a, _ in SPOTS], 1)), y(np.stack([n + b * r for _, b in SPOTS], 1))
    at = lambda k, X, Y: ndimage.map_coordinates(see[k].astype(np.float32), [Y, X], order=1, mode="nearest")
    leaf, dark, rough, v = at("leaf", X, Y).mean(1), at("dark", X, Y).mean(1), np.median(at("rough", X, Y), 1), np.median(at("v", X, Y), 1)

    def shade(q):
        """The share of shade across the crown at q metres down-sun of its middle."""
        return np.mean([at("dark", x(e + AWAY[0] * q - AWAY[1] * w * r), y(n + AWAY[1] * q + AWAY[0] * w * r)) for w in (-0.4, 0, 0.4)], 0)

    behind = np.max([shade(0.75 * r + s) for s in (0.3, 0.9, 1.5, 2.1, 2.7)], 0)
    before = np.mean([shade(-0.9 * r - s) for s in (0.6, 1.5)], 0)
    signs = sum(m.astype(int) for m in (rough > 5, rough > 8.5, rough > 13, v < 97, v < 97, v < 103, behind > 0.55, behind > 0.85)) - (v > 107) - (before > 0.6)
    signs += 3 * (np.median(at("golden", X, Y), 1) > 0)
    # Green that ends all round a crown is hardly a lawn and needs less proof; amid paving even thin foliage counts.
    ring = [(1.35 * np.cos(a), 1.35 * np.sin(a)) for a in np.arange(12) * np.pi / 6]
    RX, RY = x(np.stack([e + a * (r + 0.8) for a, _ in ring], 1)), y(np.stack([n + b * (r + 0.8) for _, b in ring], 1))
    around = at("leaf", RX, RY).mean(1)
    more = lambda k, least, step: (at(k, X, Y).mean(1) > least) & (at(k, X, Y).mean(1) - at(k, RX, RY).mean(1) > step)
    street = (around < 0.35) & (more("nd", 0.03, 0.07) | more("green", 12, 9))
    return street | (leaf + dark > 0.55) & (leaf > 0.25) & (signs >= np.where(around < 0.45, 2, 3))


def shadows(img, box):
    """Trees by the shade they throw: e, n (as pictured), radius, height. The picture is first turned so that shade falls along +x."""
    h, w = img.shape[1:]
    ce, cn, side = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, int(np.hypot(h, w)) + 2
    a = (np.arange(side) - side / 2 + 0.5) * PIXEL
    x, y = np.meshgrid(a, a)
    e, n = ce + x * AWAY[0] - y * AWAY[1], cn + x * AWAY[1] + y * AWAY[0]
    mx, my = ((e - box[0]) / PIXEL - 0.5).astype(np.float32), ((box[3] - n) / PIXEL - 0.5).astype(np.float32)
    see = views(np.stack([cv2.remap(b.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderValue=0) for b in img]))
    leaf, dark = see["leaf"], see["dark"]
    d = [np.roll(dark, -k, 1) for k in (1, 2, 3)]
    edge = leaf & (ndimage.uniform_filter1d(leaf.astype(np.float32), 3, axis=1, origin=1) > 0.6) & (d[0] & d[1] | d[1] & d[2])
    # How far the shade reaches behind each such edge.
    y, x = np.nonzero(edge)
    run, on = np.zeros(len(y)), np.ones(len(y), bool)
    for k in range(1, 28):
        on &= dark[y, np.minimum(x + k, side - 1)] | (k <= 2)
        run += on
    length = np.zeros(edge.shape, np.float32)
    length[y, x] = run * PIXEL
    # Edges that go on from row to row are the rim of one crown, or of several side by side.
    lab, count = ndimage.label(ndimage.binary_dilation(edge, structure=np.array([[0, 0, 0], [1, 1, 1], [0, 0, 0]], bool), iterations=2), structure=np.ones((3, 3)))
    lab, out = np.where(edge, lab, 0), []
    for i, s in enumerate(ndimage.find_objects(lab, count)):
        if s is None:
            continue
        y, x = np.nonzero(lab[s] == i + 1)
        y, x = y + s[0].start, x + s[1].start
        first, rows = y.min(), y.max() - y.min() + 1
        wide, long = rows * PIXEL, np.quantile(length[y, x], 0.7)
        if wide < 1.7 or long < 1.4:
            continue
        tall = (long + min(wide / 2, 4)) * np.tan(ELEVATION)
        parts = max(1, int(np.ceil(wide / 2 / max(1.3, 0.34 * tall + 0.6) - 0.25)))
        for p in range(parts):
            lo, hi = first + rows * p / parts, first + rows * (p + 1) / parts
            q = (y >= lo) & (y < hi)
            if q.sum() < 2:
                continue
            r = max(1.0, (hi - lo) * PIXEL / 2)
            cx, cy = np.quantile(x[q], 0.8) - (r - 0.3) / PIXEL, (lo + hi - 1) / 2
            ix, iy, k = int(np.clip(cx, 4, side - 5)), int(np.clip(cy, 4, side - 5)), max(1, int(r * 0.7 / PIXEL))
            if leaf[max(iy - k, 0) : iy + k + 1, max(ix - k, 0) : ix + k + 1].mean() < 0.45 or see["rough"][iy - 1 : iy + 2, ix - 1 : ix + 2].mean() < 8:
                continue
            u, v = (cx - side / 2 + 0.5) * PIXEL, (cy - side / 2 + 0.5) * PIXEL
            out.append((ce + u * AWAY[0] - v * AWAY[1], cn + u * AWAY[1] + v * AWAY[0], r, 0.93 * (np.quantile(length[y[q], x[q]], 0.7) + r) * np.tan(ELEVATION)))
    return np.array(out).reshape(-1, 4)


def discs(shape, box, cell, e, n, r):
    """Cells under round crowns."""
    m = np.zeros(shape, bool)
    for x, y, q in zip((e - box[0]) / cell, (box[3] - n) / cell, r / cell):
        x0, x1, y0, y1 = max(0, int(x - q)), min(shape[1], int(x + q) + 2), max(0, int(y - q)), min(shape[0], int(y + q) + 2)
        if x0 < x1 and y0 < y1:
            yy, xx = np.ogrid[y0:y1, x0:x1]
            m[y0:y1, x0:x1] |= (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 <= q * q
    return m


def thickets(see, box, taken):
    """Dense young growth without gaps for shadows, as on the banks of Mud Island: one small tree on each bright top."""
    wild = see["leaf"] & (see["v"] < 100) & (see["rough"] > 7)
    wild = (ndimage.uniform_filter(wild.astype(np.float32), 7) > 0.5) & ~taken
    wild = ndimage.binary_opening(wild, structure=np.ones((3, 3)), iterations=4)
    lab, count = ndimage.label(wild)
    if count == 0:
        return np.zeros((0, 4))
    size = ndimage.sum(wild, lab, np.arange(count + 1))
    wild = (size * PIXEL**2 > 120)[lab] & wild
    s = ndimage.gaussian_filter(see["nir"], 1.0 / PIXEL)
    y, x = np.nonzero((s >= ndimage.maximum_filter(s, size=int(3.2 / PIXEL) | 1)) & wild)
    inner = np.minimum(ndimage.distance_transform_edt(wild)[y, x] * PIXEL / 6, 1)
    e, n = box[0] + (x + 0.5) * PIXEL, box[3] - (y + 0.5) * PIXEL
    vary = np.abs(np.sin(e * 12.9898 + n * 78.233) * 43758.5453) % 1
    return np.column_stack([e, n, 1.5 + 0.9 * vary, 3.0 + 2.0 * inner + 2.5 * vary * inner])


def beds(name="Tom Lee Park"):
    """Young trees and shrubs in the beds of a park laid out after the lidar was flown (2023): each is a dark dot with
    something green beside it, seen at the full 0.3 m of the picture. e, n (as pictured), radius, height; sizes are judged."""
    import duckdb
    import shapely

    from tree_site import _local

    c = duckdb.connect()
    c.execute("LOAD spatial")
    park = _local(c.execute(f"select ST_AsWKB(geometry) g from '{RAW}/osm/osm_areas.parquet' where tags['name'] = ?", [name]).fetchall()[0])[0]
    x0, y0, x1, y1 = (int(k) for k in park.bounds)
    b, p = (x0 - 10, y0 - 10, x1 + 10, y1 + 10), 0.3
    img = window(RAW / PICTURE, b, p, band=(1, 2, 3, 4), how=Resampling.nearest).astype(np.float32)
    blur = lambda a, m: ndimage.gaussian_filter(a, m / p)
    v, nir = img[:3].mean(0), img[3]
    s, green = blur(v, 0.45), blur((nir - img[0]) / np.maximum(nir + img[0], 1), 0.45)
    rough = np.sqrt(np.maximum(blur(nir * nir, 1.0) - blur(nir, 1.0) ** 2, 0))
    dip = blur(v, 3.0) - s
    y, x = np.nonzero((s <= ndimage.minimum_filter(s, size=9)) & (dip > 12) & (ndimage.maximum_filter(green, size=9) > 0.12) & (rough > 9))
    # The darkest spot is the shaded side; the stem stands a step towards the sun, in soil and not on a path.
    e, n = b[0] + (x + 0.5) * p - 0.7 * AWAY[0], b[3] - (y + 0.5) * p - 0.7 * AWAY[1]
    iy, ix = ((b[3] - n) / p).astype(int).clip(0, v.shape[0] - 1), ((e - b[0]) / p).astype(int).clip(0, v.shape[1] - 1)
    ok = shapely.contains_xy(park.buffer(4), e, n) & (s[iy, ix] < 132) & (green[iy, ix] > -0.02)
    vary = np.abs(np.sin(e * 12.9898 + n * 78.233) * 43758.5453) % 1
    strong = np.clip((dip[y, x] - 12) / 25, 0, 1)
    return np.column_stack([e, n, 0.75 + 0.45 * vary + 0.35 * strong, 2.5 + 1.9 * vary + 1.6 * strong])[ok]


def add_beds(a):
    """The trees of `beds` that are not among the rows of `a` yet, in the same form."""
    f = beds()
    near = a[(a[:, 0] > f[:, 0].min() - 9) & (a[:, 0] < f[:, 0].max() + 9) & (a[:, 1] > f[:, 1].min() - 9) & (a[:, 1] < f[:, 1].max() + 9)]
    pe, pn = LEAN.image(near[:, 0], near[:, 1], near[:, 3] * 0.6)
    ok = (np.hypot(f[:, None, 0] - pe[None], f[:, None, 1] - pn[None]) > np.maximum(near[:, 4] * 0.8, 1.0)[None]).all(1)
    f, k = f[ok], np.ones(ok.sum())
    ie, in_ = LEAN.image(f[:, 0], f[:, 1], f[:, 3] * 0.5)
    print(len(k), "young trees and shrubs in beds")
    return np.vstack([a, np.column_stack([2 * f[:, 0] - ie, 2 * f[:, 1] - in_, 0 * k, f[:, 3], f[:, 2], 0.2 * k, 0.1 * k, 0.3 * k, 95 * k, 0.3 * k, k])])


def init_settle():
    global NEAR
    init()
    a = np.load(WORK / "crowns_r0.npz")
    NEAR = np.column_stack([a[k] for k in FIELDS])


def settle_block(at):
    """Trees of one block: the crowns that still stand, those the shadows give away, and thickets; then how many were struck."""
    x0, y0, step = at
    pad = 40
    b = (x0 - pad, y0 - pad, x0 + step + pad, y0 + step + pad)
    near = NEAR[(NEAR[:, 0] > b[0]) & (NEAR[:, 0] < b[2]) & (NEAR[:, 1] > b[1]) & (NEAR[:, 1] < b[3])]
    img = window(RAW / PICTURE, b, PIXEL, band=(1, 2, 3, 4), how=Resampling.average)
    see = views(img)
    own = lambda e, n: (e >= x0) & (e < x0 + step) & (n >= y0) & (n < y0 + step)
    pe, pn = LEAN.image(near[:, 0], near[:, 1], near[:, 3] * 0.75)
    ok, mine = stands(see, b, pe, pn, near[:, 4]), own(near[:, 0], near[:, 1])
    rows = [np.column_stack([near[mine & ok], np.zeros((mine & ok).sum())])]
    counts = [int((mine & ~ok).sum()), 0, 0]
    flags = window(RAW / "lidar/r0_flags_050.tif", b, 10.0, how=Resampling.nearest).astype(int)
    if not see["leaf"].any():
        return np.vstack(rows), counts
    old = near[ok]
    # The Arkansas side was flown in December 2023: no new trees there, only the low thickets that survey left out.
    f = shadows(img, b) if ((flags & 4) == 0).any() else np.zeros((0, 4))
    if len(f) and len(old):
        far = np.hypot(f[:, None, 0] - pe[ok][None], f[:, None, 1] - pn[ok][None])
        f = f[(far > old[:, 4][None] + 0.7 * f[:, 2:3]).all(1)]
    if len(f):  # the larger of two that claim the same place
        f = f[np.argsort(-f[:, 2])]
        far = np.hypot(f[:, None, 0] - f[None, :, 0], f[:, None, 1] - f[None, :, 1])
        f = f[~(np.tril(far < 0.7 * (f[:, None, 2] + f[None, :, 2]), -1)).any(1)]
    taken = discs(see["v"].shape, b, PIXEL, np.concatenate([pe[ok], f[:, 0]]), np.concatenate([pn[ok], f[:, 1]]), np.concatenate([old[:, 4] * 1.1 + 0.8, f[:, 2] + 0.6]))
    lone = len(f)
    f = np.vstack([f, thickets(see, b, taken)])
    if not len(f):
        return np.vstack(rows), counts
    iy, ix = ((b[3] - f[:, 1]) / 10).astype(int).clip(0, flags.shape[0] - 1), ((f[:, 0] - b[0]) / 10).astype(int).clip(0, flags.shape[1] - 1)
    west = (flags[iy, ix] & 4) != 0
    f[:, 3] = np.where(west, np.clip(f[:, 3] * 0.5, 1.5, 3.2), np.clip(f[:, 3], 2.6, 14))
    # Back from where the crown is pictured to where it stands.
    e, n = f[:, 0].copy(), f[:, 1].copy()
    for _ in range(3):
        ie, in_ = LEAN.image(e, n, f[:, 3] * 0.6)
        e, n = e + f[:, 0] - ie, n + f[:, 1] - in_
    m = own(e, n) & (~west | (np.arange(len(e)) >= lone))
    counts[1:] = int(m[:lone].sum()), int(m[lone:].sum())
    y, x = ((b[3] - f[:, 1]) / PIXEL).astype(int).clip(0, see["v"].shape[0] - 1), ((f[:, 0] - b[0]) / PIXEL).astype(int).clip(0, see["v"].shape[1] - 1)
    thick = ndimage.uniform_filter(taken.astype(np.float32), 100)[y, x]
    thick[lone:] = np.maximum(thick[lone:], 0.5)
    k = np.ones(len(e))
    rows.append(np.column_stack([e, n, 0 * k, f[:, 3], f[:, 2], 0.3 * k, 0.1 * k, see["nd"][y, x], see["v"][y, x], thick, k])[m])
    return np.vstack(rows), counts


def settle(which):
    """Strikes the crowns that are gone, and downtown adds what has grown up since the lidar was flown."""
    if which == "city":
        # At 1.2 m the picture shows the greenness and the brightness of a crown but no shadows of single trees.
        a = np.load(WORK / "crowns_city.npz")
        ok = (a["ndvi"] > np.where(a["radius"] > 2.5, 0.10, 0.14)) & (a["bright"] < np.where(a["ndvi"] > 0.3, 107, 103))
        np.savez_compressed(WORK / "settled_city.npz", **{k: a[k][ok] for k in FIELDS}, young=np.zeros(ok.sum(), np.float32))
        print("city", len(ok), "crowns,", int((~ok).sum()), "not green any more or false")
        return
    step, t = 500, time.time()
    blocks = [(x, y, step) for y in range(R0[1], R0[3], step) for x in range(R0[0], R0[2], step)]
    out, count = [], np.zeros(3, int)
    with Pool(3, initializer=init_settle) as p:
        for i, (a, c) in enumerate(p.imap_unordered(settle_block, blocks)):
            out.append(a)
            count += c
            if i % 20 == 0:
                print(i, "/", len(blocks), f"{time.time() - t:.0f}s", flush=True)
    init()
    a = add_beds(np.vstack(out))
    a = a[np.lexsort((a[:, 0], a[:, 1]))]  # the same order whichever block was ready first
    np.savez_compressed(WORK / "settled_r0.npz", **{k: a[:, i].astype(np.float32) for i, k in enumerate((*FIELDS, "young"))})
    print("r0", count[0], "crowns not seen any more or false,", count[1], "new by their shadows,", count[2], "in thickets,", len(a), "trees")


# ---------------------------------------------------------------------------------------------------------------
# Beyond the lidar: how much of the land is under trees, and how tall they are, learned from the city's lidar.

AREA = (-16588.8, -18432.0, 25804.8, 11059.2)  # where there is a picture
CELL = 12.0


def cell_looks(b):
    """What each 12 m cell of a window looks like in the June picture."""
    img = window(RAW / "imagery/r1_2025_120.tif", b, 1.2, band=(1, 2, 3, 4), how=Resampling.nearest).astype(np.float32)
    r, g, bl, n = img
    nd, br = (n - r) / np.maximum(n + r, 1), (r + g + bl) / 3
    rough = np.abs(n - cv2.blur(n, (3, 3)))
    wide = np.abs(n - cv2.blur(n, (9, 9)))
    k = 10
    box = lambda a: a.reshape(a.shape[0] // k, k, a.shape[1] // k, k)
    mean = lambda a: box(a).mean((1, 3))
    tiles = box(n).transpose(0, 2, 1, 3).reshape(n.shape[0] // k, n.shape[1] // k, -1)
    q = np.quantile(tiles[..., ::3], (0.15, 0.85), axis=-1)
    green = (nd > 0.12).astype(np.float32)
    out = [mean(r), mean(g), mean(bl), mean(n), mean(nd), mean(br), mean(rough), mean(wide), q[0], q[1], mean(green), mean(((br < 85) & (nd > 0.1)).astype(np.float32)), np.sqrt(np.maximum(mean(br * br) - mean(br) ** 2, 0))]
    return np.stack(out, -1).astype(np.float32)


def cover_block(b):
    x0, y0, x1, y1 = b
    pad = int(3 * CELL)
    f = cell_looks((x0 - pad, y0 - pad, x1 + pad, y1 + pad))
    around = np.stack([cv2.blur(f[..., i], (5, 5)) for i in (3, 4, 5, 6, 7, 10, 11)], -1)
    f = np.concatenate([f, around], -1)[3:-3, 3:-3]
    # The answer, where the 2017 lidar has it: share of the cell under trees, and their height.
    y = None
    if x0 >= CITY[0] and x1 <= CITY[2] and y0 >= CITY[1] and y1 <= CITY[3]:
        top = np.load(WORK / "top_1m.npy", mmap_mode="r")[int(CITY[3] - y1) : int(CITY[3] - y0), int(x0 - CITY[0]) : int(x1 - CITY[0])].astype(np.float32)
        ground = window(RAW / "ground/r1_4m.tif", b, 1.0)
        h = top - ground
        seen = np.isfinite(h) & ~footprints(b, 1.0, 1.0)
        tree = seen & (h > 3.5) & (h < 45)
        k = int(CELL)
        s = lambda a: a.reshape(a.shape[0] // k, k, a.shape[1] // k, k).sum((1, 3)).astype(np.float32)
        tall = s(np.where(tree, h, 0)) / np.maximum(s(tree), 1)
        count = s(np.isfinite(h))
        y = np.stack([np.where(count > 0.35 * k * k, s(tree) / np.maximum(count, 1), np.nan), tall], -1)
    return b, f, y


def cover():
    """Writes cover_12m.npz: share of each cell under trees and the height of the canopy."""
    from sklearn.ensemble import HistGradientBoostingRegressor

    from tree_site import water_share

    step = 100 * CELL
    X0, Y1 = np.ceil(AREA[0] / CELL) * CELL, np.floor(AREA[3] / CELL) * CELL
    nx, ny = int((AREA[2] - X0) // step), int((Y1 - AREA[1]) // step)
    blocks = [(X0 + i * step, Y1 - (j + 1) * step, X0 + (i + 1) * step, Y1 - j * step) for j in range(ny) for i in range(nx)]
    F = np.zeros((ny * 100, nx * 100, 20), np.float16)
    truth = np.full((ny * 100, nx * 100, 2), np.nan, np.float32)
    t = time.time()
    with Pool(2) as p:
        for i, (b, f, y) in enumerate(p.imap_unordered(cover_block, blocks)):
            r, c = round((Y1 - b[3]) / CELL), round((b[0] - X0) / CELL)
            F[r : r + 100, c : c + 100] = f
            if y is not None:
                truth[r : r + 100, c : c + 100] = y
            if i % 100 == 0:
                print(i, "/", len(blocks), f"{time.time() - t:.0f}s", flush=True)
    # The lidar has the surface of rivers and lakes well above their ground: no trees to learn from there.
    wet = water_share((X0, Y1 - ny * step, X0 + nx * step, Y1), CELL)
    known = np.isfinite(truth[..., 0]) & (F[..., 3] > 0) & (cv2.dilate(wet, np.ones((3, 3), np.uint8)) < 0.05)
    # Tree tops lean by up to a cell in the picture: learn from means over three cells.
    soft = np.stack([cv2.blur(np.nan_to_num(truth[..., i]), (3, 3)) for i in (0, 1)], -1)
    y, x = np.nonzero(known)
    rng = np.random.default_rng(3)
    k = rng.choice(len(y), min(300000, len(y)), replace=False)
    y, x = y[k], x[k]
    # Hold out whole stripes of the city, not single cells.
    test = (y // 60) % 5 == 0
    args = dict(max_iter=150, max_leaf_nodes=31, learning_rate=0.1, min_samples_leaf=100)
    share = HistGradientBoostingRegressor(**args).fit(F[y[~test], x[~test]], soft[y[~test], x[~test], 0])
    e = share.predict(F[y[test], x[test]]) - soft[y[test], x[test], 0]
    print("cover: mean error %.3f, spread %.3f, truth spread %.3f" % (np.abs(e).mean(), e.std(), soft[y[test], x[test], 0].std()))
    w = soft[y, x, 0] > 0.4
    tall = HistGradientBoostingRegressor(**args).fit(F[y[w & ~test], x[w & ~test]], soft[y[w & ~test], x[w & ~test], 1])
    e = tall.predict(F[y[w & test], x[w & test]]) - soft[y[w & test], x[w & test], 1]
    print("height: mean error %.2f m, spread %.2f" % (np.abs(e).mean(), e.std()))
    flat = F.reshape(-1, F.shape[-1])
    c = np.concatenate([share.predict(flat[i : i + 400000]) for i in range(0, len(flat), 400000)]).reshape(F.shape[:2])
    h = np.concatenate([tall.predict(flat[i : i + 400000]) for i in range(0, len(flat), 400000)]).reshape(F.shape[:2])
    c[F[..., 3] <= 0] = 0
    # Nothing grows on water, mapped or not, and what is not green at all in June is no tree.
    c = np.clip(c, 0, 1 - wet) * np.clip((F[..., 4].astype(np.float32) - 0.02) / 0.1, 0, 1)
    np.savez_compressed(WORK / "cover_12m.npz", cover=c.astype(np.float32), height=h.astype(np.float32), truth=truth.astype(np.float32), left=X0, top=Y1, cell=CELL)
    print("cover", c.shape, "mean", c.mean())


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
    elif what == "settle":
        settle(sys.argv[2])
    elif what == "cover":
        cover()
    elif what == "publish":
        import tree_plan

        tree_plan.publish()
