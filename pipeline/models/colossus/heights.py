"""Ground of the sites as graded now: 1 m heights, NAVD88, cut and fill added to the lidar of 2017 and 2018.

Levels of the pads are the research file's pad_elev_m: medians of the lidar before construction, good to about 2 m.
Everything that stands on the sites takes its foot from here, so that models and terrain cannot disagree.
"""
import functools
from pathlib import Path

import cv2
import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.windows import from_bounds

from . import plan
from common import RAW

OUT = RAW / "colossus" / "site_ground_100.tif"
STEP = 1.0
NODATA = -9999.0

# windows (east, north min; east, north max), lidar file
WINDOWS = {
    "one": ((-9340, -9980, -8330, -8540), "colossus/colossus1_dtm_lidar_050m.tif"),
    "two": ((1200, -18660, 2860, -15880), "colossus/colossus2_dtm_lidar_050m.tif"),
}


def box(e0, n0, e1, n1):
    return [(e0, n0), (e1, n0), (e1, n1), (e0, n1)]


# outline, level, metres of run per metre of rise on the slopes round it
PADS = [
    # Colossus 2, north campus
    ([(1762, -16622), (1940, -16622), (1940, -15958), (1775, -15958), (1775, -16105), (1762, -16115)], 88.0, 3),
    (box(1938, -16596, 2030, -15962), 89.6, 3),
    ([(1562, -16474), (1722, -16474), (1728, -16440), (1728, -16172), (1716, -16108), (1640, -16092), (1562, -16130)], 86.1, 3),
    ([(2040, -16606), (2462, -16606), (2462, -16190), (2440, -16090), (2410, -16010), (2380, -15998), (2150, -15968), (2040, -15968)], 92.5, 4),
    ([(2108, -16970), (2604, -16970), (2604, -16640), (2108, -16640)], 91.4, 4),
    # Spam: only the new yards, the plant itself stands on ground the lidar has seen
    (box(1566, -17296, 1706, -17012), 83.0, 3),
    (box(1706, -17098, 1922, -17012), 83.6, 3),
    (box(2003, -17238, 2146, -17152), 86.6, 3),
    (box(2585, -17672, 2652, -17402), 85.0, 3),
    (box(2650, -17562, 2726, -17500), 84.9, 3),
    # Gun Range: halls joined by a link, so one floor; the battery yard one step lower
    ([(1231, -18248), (1540, -18248), (1540, -17925), (1231, -17925)], 82.2, 3),
    (box(1352, -18402, 1542, -18254), 80.2, 3),
    # Southaven power plant
    ([(1592, -18096), (1682, -18096), (1682, -17856), (1592, -17856)], 85.0, 3),
    ([(1700, -18248), (2090, -18248), (2090, -18020), (2040, -17970), (1890, -17920), (1720, -17952)], 87.7, 4),
    ([(1708, -18566), (2000, -18566), (2000, -18252), (1700, -18252), (1708, -18330)], 86.4, 4),
    ([(1732, -17864), (1796, -17864), (1796, -17904), (1759, -17911), (1759, -17949), (1732, -17949)], 88.4, 3),
    ([(2016, -18452), (2108, -18452), (2108, -18252), (2016, -18252)], 86.4, 4),
    ([(2052, -17926), (2092, -17852), (2130, -17850), (2141, -17872), (2136, -17950), (2120, -17992), (2096, -17976)], 90.4, 2.5),
]

def graded():
    """Ground between the pads that was levelled with them: (outline, ditches left open in it). Its height is the smoothest
    surface that joins the pads and the land around, for no survey of it has been published."""
    from . import yards

    south = plan.objects()["c1_south_pad"]
    return [(south["polygon"], south["islands"]), *((r, []) for r in (yards.CAMPUS, *yards.SPAM_YARDS, yards.GUN, yards.PLANT))]


# outline, level of the bottom, run per rise of the banks
def basins():
    o = plan.objects()
    out = [(plan.ring("c2_ditch"), None, 2.0, 2.5)]
    for name in ("c2_basin_1", "c2_basin_2", "c2_basin_3"):
        out.append((plan.ring(name), None, 1.6, o[name]["depth_m"]))
    for r in plan.rings("c2_ponds"):
        out.append((r, None, 2.0, 2.2))
    for r in plan.rings("pp_ponds"):
        out.append((r, None, 2.5, 2.0))
    out.append((plan.ring("gr_pond"), None, 3.0, 2.2))
    out.append((plan.ring("pp_basin_grass"), None, 3.0, 2.2))
    for name in ("gw_basin_1", "gw_basin_2"):
        out.append((plan.ring(name), None, 1.3, 4.6))
    return out


def mask(rings, win, step):
    """Pixels inside the outlines on a grid whose first row is the northern edge."""
    e0, n0, e1, n1 = win
    m = np.zeros((int(round((n1 - n0) / step)), int(round((e1 - e0) / step))), np.uint8)
    shift = 6
    for r in rings:
        p = np.stack([(np.asarray(r)[:, 0] - e0) / step - 0.5, (n1 - np.asarray(r)[:, 1]) / step - 0.5], 1)
        cv2.fillPoly(m, [np.round(p * (1 << shift)).astype(np.int32)], 1, lineType=8, shift=shift)
    return m


def away(m, step):
    """Distance in metres from the outline, zero inside."""
    return cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) * step


def lidar(win, rel, step=STEP):
    with rasterio.open(RAW / rel) as d:
        shape = (int(round((win[3] - win[1]) / step)), int(round((win[2] - win[0]) / step)))
        z = d.read(1, window=from_bounds(*win, d.transform), out_shape=shape, resampling=rasterio.enums.Resampling.average, boundless=True, fill_value=NODATA)
    bad = z < -100
    if bad.any():
        z = cv2.inpaint(np.where(bad, 0, z).astype(np.float32), bad.astype(np.uint8), 3, cv2.INPAINT_NS)
    return z.astype(np.float32)


def membrane(z, free, rounds=80):
    """Smoothest surface over the free posts that joins the others. Coarse grids first, so that wide gaps settle too."""
    w = 1 - free.astype(np.float32)
    if not free.any():
        return z
    h, k = z.shape
    if min(h, k) > 12:
        size = ((k + 1) // 2, (h + 1) // 2)
        part = cv2.resize(w, size, interpolation=cv2.INTER_AREA)
        low = cv2.resize(z * w, size, interpolation=cv2.INTER_AREA) / np.maximum(part, 1e-6)
        z = np.where(free, cv2.resize(membrane(low, part < 1e-3, rounds), (k, h), interpolation=cv2.INTER_LINEAR), z)
    else:
        z = np.where(free, np.average(z, weights=w), z)
    for _ in range(rounds):
        p = np.pad(z, 1, mode="edge")
        z = np.where(free, 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]), z)
    return z.astype(np.float32)


def smoothed(z, win):
    """Levels the ground between the pads. Old ditches do not reach into it, except where they still lie open."""
    pads = np.zeros(z.shape, bool)
    level = z.copy()
    for r, h, _ in PADS:
        m = mask([r], win, STEP) > 0
        pads |= m
        level[m] = h
    whole = cv2.morphologyEx(z, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    near = np.full(z.shape, 1e9, np.float32)
    for r, open_ in graded():
        r = np.asarray(r, float)
        if not (win[0] < r[:, 0].mean() < win[2] and win[1] < r[:, 1].mean() < win[3]):
            continue
        m = mask([r], win, STEP)
        i, j = np.nonzero(m)
        cut = np.s_[max(i.min() - 60, 0) : i.max() + 60, max(j.min() - 60, 0) : j.max() + 60]
        m, old = m[cut], z[cut]
        fill = membrane(np.where(pads[cut], level[cut], whole[cut]), (m > 0) & ~pads[cut])
        # Banks: next to the levelled ground the old one may lie no higher or lower than a slope of one in three allows
        d, label = cv2.distanceTransformWithLabels(1 - m, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        at = np.zeros(label.max() + 1, int)
        at[label[m > 0]] = np.flatnonzero(m > 0)
        edge = fill.reshape(-1)[at[label]]
        new = np.where(m > 0, fill, np.clip(old, edge - d / 3, edge + d / 3))
        if open_:
            hole = mask(open_, win, STEP)[cut]
            new = np.where(hole > 0, np.minimum(fill, np.maximum(old, fill - cv2.distanceTransform(hole, cv2.DIST_L2, 5) / 1.5)), new)
        z[cut] = new
        near[cut] = np.minimum(near[cut], d)
    return z, near


def grade(name):
    """Heights of one window and how far each post lies from the nearest pad or basin."""
    win, rel = WINDOWS[name]
    z, touched = smoothed(lidar(win, rel), win)
    inside = lambda r: win[0] < np.mean(np.asarray(r)[:, 0]) < win[2] and win[1] < np.mean(np.asarray(r)[:, 1]) < win[3]
    for r, level, run in PADS:
        if not inside(r):
            continue
        d = away(mask([r], win, STEP), STEP)
        z = np.clip(z, level - d / run, level + d / run)
        touched = np.minimum(touched, d)
    for r, level, run, depth in basins():
        if not inside(r):
            continue
        m = mask([r], win, STEP)
        d = away(m, STEP)
        rim = float(np.median(z[(d > 0) & (d < 4)]))
        # The outline is the waterline or the toe of the bank: the bottom is flat inside it.
        z = np.minimum(z, np.where(d < 40, rim - depth + d / run, 1e9))
        touched = np.minimum(touched, d)
    z = cv2.GaussianBlur(z, (0, 0), 0.8)
    return z, touched


def build():
    e0, n0, e1, n1 = -9340, -18660, 2860, -8540
    prof = dict(driver="GTiff", width=int(e1 - e0), height=int(n1 - n0), count=1, dtype="float32", nodata=NODATA, crs=None,
                transform=from_origin(e0, n1, STEP, STEP), tiled=True, blockxsize=256, blockysize=256, compress="deflate", predictor=3, SPARSE_OK=True)
    from common import LOCAL_CRS
    prof["crs"] = LOCAL_CRS
    with rasterio.open(OUT, "w", **prof) as f:
        for name, (win, _) in WINDOWS.items():
            z, near = grade(name)
            # Close to the sites only: further out the city's own ground is as good, and an empty post lets it through.
            z = np.where(near < 90, z, NODATA) if name == "two" else z
            f.write(z, 1, window=from_bounds(*win, f.transform))
        f.update_tags(meaning="ground elevation NAVD88 metres, pads and basins of the Colossus sites as graded in 2026",
                      source="USGS 3DEP lidar 2017 and 2018 (public domain); pads from the research file, about 2 m")
    print(OUT, OUT.stat().st_size // 1000, "KB")


@functools.lru_cache(maxsize=2)
def _grid(name):
    """The graded window, kept beside the rasters: working it out takes most of a minute."""
    kept = OUT.with_name(f"grade_{name}.npy")
    if not kept.exists() or kept.stat().st_mtime < max(Path(__file__).stat().st_mtime, plan.FILE.stat().st_mtime):
        np.save(kept, grade(name)[0])
    return np.load(kept)


def ground_at(e, n):
    """Graded ground elevation, NAVD88, for one point or for arrays that lie on one side of the river."""
    e, n = np.asarray(e, float), np.asarray(n, float)
    name = "one" if np.mean(e) < -4000 else "two"
    win = WINDOWS[name][0]
    g = _grid(name)
    x, yy = (e - win[0]) / STEP - 0.5, (win[3] - n) / STEP - 0.5
    x, yy = np.clip(x, 0, g.shape[1] - 1.001), np.clip(yy, 0, g.shape[0] - 1.001)
    i, j = yy.astype(int), x.astype(int)
    v, u = yy - i, x - j
    z = (g[i, j] * (1 - u) + g[i, j + 1] * u) * (1 - v) + (g[i + 1, j] * (1 - u) + g[i + 1, j + 1] * u) * v
    return float(z) if z.ndim == 0 else z
