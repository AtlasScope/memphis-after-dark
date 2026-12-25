"""Where the June 2025 picture shows crowns, pixel by pixel: a classifier taught by the lidar downtown.

The county's lidar is from March 2017 and leafless. It knows where trees stand and how tall they are, but crowns have
grown since, and few pulses came back from the twigs at their rim. The picture knows how wide they are today, which are
gone and which are new. It is also all there is for the places people are taken to beyond the lidar.

    MAD_RAW=... python pipeline/tree_canopy.py      writes trees/canopy.tif: 0..255, 1.2 m a pixel
"""
from __future__ import annotations

import os
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import cv2
import numba
import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.windows import Window
from scipy import ndimage
from scipy.spatial import cKDTree

from common import RAW
from trees import CITY, R0, WORK, crowns, lean, window

PICTURE = RAW / "imagery/r1_2025_120.tif"
CANOPY = WORK / "canopy.tif"
GRAIN = 1.2
LEFT, TOP = -16588.8, 11059.2  # of the picture
FAR = 8600  # as far as the lidar of the county is used, except in the rectangle round Graceland and the airport
SOUTH = (600, -12500, 9000, -8600)
# Named places beyond the lidar, with the reach of a visitor's look: xAI north and south, West Memphis bank, Pink Palace.
VISITED = ((-8500, -9500, 1600), (2310, -16300, 1500), (-3900, 900, 1500), (9120, -2135, 1300))
PAD = 8
fork = get_context("fork")  # children share what the parent has read


def looks(img):
    """What each pixel and its surroundings look like, one row of numbers a pixel."""
    r, g, b, n = img.astype(np.float32)
    v, nd = (r + g + b) / 3, (n - r) / np.maximum(n + r, 1)
    blur = lambda a, k: cv2.blur(a, (k, k))
    spread = lambda a, k: np.sqrt(np.maximum(blur(a * a, k) - blur(a, k) ** 2, 0))
    f = [r, g, b, n, nd, v, blur(v, 3), blur(n, 3), blur(nd, 5), blur(v, 5), blur(n, 5), spread(n, 3), spread(n, 5), spread(v, 5), blur(v, 11), blur(n, 11), spread(n, 11), n - blur(n, 5), v - blur(v, 11)]
    return np.stack(f, -1)


def cut(path, x, y, w, h):
    """Pixels of a raster in the grid of the picture, from column x and row y."""
    with rasterio.open(path) as d:
        c = round((LEFT - d.transform.c) / GRAIN)
        q = round((d.transform.f - TOP) / GRAIN)
        return d.read(window=Window(x + c, y + q, w, h), boundless=True, fill_value=0)


def lesson(b):
    """Pixels downtown with the answer: 1 crown, 0 none. The rim of a crown teaches nothing, it may have grown since."""
    x, y, size = b
    e0, n1 = LEFT + x * GRAIN, TOP - y * GRAIN
    box = (e0 - 24, n1 - size * GRAIN - 24, e0 + size * GRAIN + 24, n1 + 24)
    get = lambda name: window(RAW / f"lidar/r0_{name}_050.tif", box, 0.5, how=rasterio.enums.Resampling.nearest)
    chm = get("dsm") - get("dtm")
    tree = (get("class") == 5) & (chm > 2.5) & (chm < 50)
    j, i = np.nonzero(tree)
    e, n = LEAN.image(box[0] + (i + 0.5) * 0.5, box[3] - (j + 0.5) * 0.5, chm[j, i])
    c, r = np.floor((e - e0) / GRAIN).astype(int), np.floor((n1 - n) / GRAIN).astype(int)
    ok = (c >= 0) & (c < size) & (r >= 0) & (r < size)
    seen = np.zeros((size, size), np.uint8)
    seen[r[ok], c[ok]] = 1
    seen = cv2.morphologyEx(seen, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    near = cv2.dilate(seen, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    f = looks(cut(PICTURE, x - PAD, y - PAD, size + 2 * PAD, size + 2 * PAD))[PAD:-PAD, PAD:-PAD]
    use = (f[..., 3] > 0) & ((near == 0) | ((seen > 0) & (f[..., 4] > 0.05)))
    rng = np.random.default_rng(x * 7919 + y)
    k = rng.permutation(np.flatnonzero(use))[:5000]
    return f.reshape(-1, f.shape[-1])[k], seen.reshape(-1)[k]


def learn(out):
    from sklearn.ensemble import HistGradientBoostingClassifier

    rng = np.random.default_rng(5)
    size = 250
    c0, c1 = round((R0[0] + 60 - LEFT) / GRAIN), round((R0[2] - 60 - LEFT) / GRAIN) - size
    r0, r1 = round((TOP - R0[3] + 60) / GRAIN), round((TOP - R0[1] - 60) / GRAIN) - size
    blocks = [(int(rng.integers(c0, c1)), int(rng.integers(r0, r1)), size) for _ in range(130)]
    with fork.Pool(2, start) as p:
        got = p.map(lesson, blocks)
    test = np.concatenate([np.full(len(y), i % 5 == 0) for i, (_, y) in enumerate(got)])
    F, y = np.concatenate([g[0] for g in got]), np.concatenate([g[1] for g in got])
    args = dict(max_iter=120, max_leaf_nodes=31, learning_rate=0.12, min_samples_leaf=80)
    m = HistGradientBoostingClassifier(**args).fit(F[~test], y[~test])
    # Trees felled or planted since the lidar teach the wrong answer; those the first pupil flatly denies are left out.
    p = m.predict_proba(F)[:, 1]
    clean = np.abs(p - y) < 0.88
    m = HistGradientBoostingClassifier(**args).fit(F[~test & clean], y[~test & clean])
    q = m.predict(F[test])
    t = y[test]
    print("held out: %d pixels, right %.3f, crowns found %.3f, of those found true %.3f; set aside %.3f" % (test.sum(), (q == t).mean(), q[t > 0].mean(), t[q > 0].mean(), 1 - clean.mean()), flush=True)
    out.write_bytes(pickle.dumps(m))


def start():
    global LEAN
    LEAN = lean()


def flat(m):
    """The decision trees of the classifier as plain arrays, the two ways on from a node side by side. A leaf leads to
    itself, so that every pixel can take the same number of steps, without a branch the processor would have to guess."""
    feature, limit, child, value, roots, depth = [], [], [], [], [], []
    for p in m._predictors:
        a, order, level = p[0].nodes, [0], [0]
        for i in range(len(a)):  # breadth first
            if not a[order[i]]["is_leaf"]:
                order += [a[order[i]]["left"], a[order[i]]["right"]]
                level += [level[i] + 1] * 2
        roots.append(len(child))
        depth.append(max(level))
        after = len(child) + 1
        for i in order:
            leaf = bool(a[i]["is_leaf"])
            child.append(len(child) if leaf else after)
            after += 0 if leaf else 2
            feature.append(a[i]["feature_idx"])
            limit.append(np.inf if leaf else a[i]["num_threshold"])
            value.append(a[i]["value"] if leaf else 0)
    whole = lambda v: np.array(v, np.int32)
    return whole(feature), np.array(limit, np.float32), whole(child), np.array(value, np.float32), whole(roots), whole(depth), float(m._baseline_prediction[0, 0])


@numba.njit(cache=True, fastmath=True)
def judge(f, rows, feature, limit, child, value, roots, depth, first, out):
    """How surely each of the rows is crown, 0..255. The same answer as predict_proba, several times sooner."""
    node, s = np.empty(64, np.int32), np.empty(64, np.float32)
    for a in range(0, len(rows), 64):
        some = rows[a : a + 64]
        s[:] = first
        for k in range(len(roots)):
            node[:] = roots[k]
            for _ in range(depth[k]):
                for i in range(len(some)):
                    j = node[i]
                    node[i] = child[j] + (f[some[i], feature[j]] > limit[j])
            for i in range(len(some)):
                s[i] += value[node[i]]
        for i in range(len(some)):
            out[some[i]] = 255 / (1 + np.exp(-s[i]))


def canopy_block(b):
    x, y, size = b
    f = looks(cut(PICTURE, x - PAD, y - PAD, size + 2 * PAD, size + 2 * PAD))[PAD:-PAD, PAD:-PAD].reshape(size * size, -1)
    f, out = np.ascontiguousarray(f), np.zeros(size * size, np.float32)
    # Asphalt, roofs and water need no second look; of the rest every other pixel is asked, like the dark squares of a
    # chessboard, and the others lie half way between their neighbours.
    dark = (np.add.outer(np.arange(size), np.arange(size)) % 2 == 0).ravel()
    may = np.flatnonzero((f[:, 3] > 0) & (f[:, 8] > 0.02) & dark)
    judge(f, may, *MODEL, out)
    out, dark = out.reshape(size, size), dark.reshape(size, size)
    cross = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]], np.float32) / 4
    return x, y, np.round(np.where(dark, out, cv2.filter2D(out, -1, cross, borderType=cv2.BORDER_REFLECT_101))).astype(np.uint8)


def wanted(e, n, more=0.0):
    """Whether single trees are planted here."""
    inside = lambda b: (e > b[0] - more) & (e < b[2] + more) & (n > b[1] - more) & (n < b[3] + more)
    ok = inside(R0) | inside(CITY) & (np.hypot(e, n) < FAR + more) | inside(SOUTH)
    for x, y, r in VISITED:
        ok |= np.hypot(e - x, n - y) < r + more
    return ok


def canopy():
    global MODEL
    p = WORK / "canopy.pkl"
    if not p.exists():
        # In a process of its own: the threads it learns with would not survive the fork below, which would then hang.
        with ProcessPoolExecutor(1, mp_context=fork) as one:
            one.submit(learn, p).result()
    MODEL = flat(pickle.loads(p.read_bytes()))
    size = 500
    w, h = 35328, 24576
    blocks = [(x, y, size) for y in range(0, h - size, size) for x in range(0, w - size, size) if wanted(LEFT + (x + size / 2) * GRAIN, TOP - (y + size / 2) * GRAIN, 480)]
    t = time.time()
    tmp = CANOPY.with_suffix(".part.tif")
    with rasterio.open(tmp, "w", driver="GTiff", width=w, height=h, count=1, dtype="uint8", transform=from_origin(LEFT, TOP, GRAIN, GRAIN), tiled=True, blockxsize=512, blockysize=512, compress="zstd", sparse_ok=True) as d, fork.Pool(2) as pool:
        for i, (x, y, a) in enumerate(pool.imap_unordered(canopy_block, blocks)):
            d.write(a, 1, window=Window(x, y, size, size))
            if i % 50 == 0:
                print(i, "/", len(blocks), f"{time.time() - t:.0f}s", flush=True)
    tmp.replace(CANOPY)


SIZE, EDGE, CROWN = 500, 30, 110  # pixels of a block and of its margin; from this value on a pixel is crown
MIDDLE = 0.7  # the middle of a crown stands this share of its height above the ground


def around(b):
    """Trees within a block and its margin, as column and row in it, and the block's window."""
    x, y = b[0] * SIZE - EDGE, b[1] * SIZE - EDGE
    size = SIZE + 2 * EDGE
    near = [HOME[k] for k in ((b[0] + i, b[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)) if k in HOME]
    i = np.concatenate(near) if near else np.zeros(0, int)
    c, r = T["col"][i] - x, T["row"][i] - y
    ok = (c > 0) & (r > 0) & (c < size) & (r < size)
    return i[ok], c[ok], r[ok], (x, y, size, size)


def lean_block(b):
    """How far, in pixels for each metre of height, a crown is pictured from where it stands: where most fall on green."""
    i, c, r, at = around(b)
    h = T["height"][i] * MIDDLE
    ok = (h > 6) & (T["young"][i] == 0)
    if ok.sum() < 40:
        return b, None
    c, r, h = c[ok], r[ok], h[ok]
    p = cv2.GaussianBlur(cut(CANOPY, *at)[0].astype(np.float32), (0, 0), 1.6)
    best = (-1.0, 0.0, 0.0)
    for dy in np.arange(-0.34, 0.341, 0.04):
        for dx in np.arange(-0.34, 0.341, 0.04):
            v = p[np.clip((r + dy * h).astype(int), 0, at[3] - 1), np.clip((c + dx * h).astype(int), 0, at[2] - 1)].mean() - 60 * (dx * dx + dy * dy)
            best = max(best, (v, dx, dy))
    return b, best[1:]


def measure_block(b):
    i, c, r, at = around(b)
    size = at[2]
    p = cut(CANOPY, *at)[0]
    on = p > CROWN
    dx, dy = SHIFT[b]
    h, rad = T["height"][i], T["radius"][i] / GRAIN
    c, r = c + dx * h * MIDDLE, r + dy * h * MIDDLE
    y, x = np.nonzero(on)
    owner = np.full(on.shape, -1)
    if len(i) and len(y):
        k = min(6, len(i))
        d, j = cKDTree(np.column_stack([c, r])).query(np.column_stack([x + 0.5, y + 0.5]), k=k, distance_upper_bound=20)
        d, j = d.reshape(len(y), k), j.reshape(len(y), k)
        rj = np.r_[rad, 1][j]
        # The larger tree holds the more ground; nobody reaches further than it can have grown.
        cost = np.where(d < 1.35 * rj + 2.2, d / (rj + 1.2), np.inf)
        best = cost.argmin(1)
        got = np.isfinite(cost[np.arange(len(y)), best])
        owner[y[got], x[got]] = j[np.arange(len(y)), best][got]
    area = np.bincount(owner[owner >= 0], minlength=len(i)) * GRAIN**2
    ring = [(0, 0)] + [(0.5 * np.cos(a), 0.5 * np.sin(a)) for a in np.arange(4) * np.pi / 2] + [(0.9 * np.cos(a), 0.9 * np.sin(a)) for a in np.arange(8) * np.pi / 4]
    own = np.mean([on[np.clip((r + v * rad).astype(int), 0, size - 1), np.clip((c + u * rad).astype(int), 0, size - 1)] for u, v in ring], 0) if len(i) else np.zeros(0)
    here = (T["home"][i] == b[0] * 100000 + b[1]) if len(i) else np.zeros(0, bool)
    return i[here], area[here], own[here], unseen(b, at, p, on & (owner < 0), dx, dy)


def unseen(b, at, p, left, dx, dy):
    """Crowns in the picture that no tree of the lidar accounts for: east, north, height, radius, and how surely it is one."""
    left = cv2.morphologyEx(left.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    if left.sum() < 6:
        return np.zeros((0, 5))
    z = COVER
    n = at[2]
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    tall = cv2.remap(z["height"], ((LEFT + (at[0] + xx) * GRAIN - z["left"]) / z["cell"] - 0.5).astype(np.float32), ((z["top"] - TOP + (at[1] + yy) * GRAIN) / z["cell"] - 0.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    nir = cut(PICTURE, *at)[3].astype(np.float32)
    broad = cv2.blur(nir, (9, 9))
    light = np.clip((cv2.blur(nir, (3, 3)) - broad) / (np.sqrt(np.maximum(cv2.blur(nir * nir, (9, 9)) - broad**2, 0)) + 5), -1.5, 1.5)
    # Each crown is a dome: bright on top, and lower towards the edge of the green.
    dome = tall * (0.55 + 0.45 * np.minimum(1, cv2.distanceTransform(left, cv2.DIST_L2, 5) / 3)) * (1 + 0.22 * light)
    lab, _, _, count = crowns(dome, GRAIN, left > 0, 1.6)
    if not count:
        return np.zeros((0, 5))
    k = np.arange(1, count + 1)
    area = ndimage.sum_labels(np.ones_like(lab, np.float32), lab, k)
    mid = np.array(ndimage.center_of_mass(np.ones_like(lab), lab, k)).reshape(-1, 2)
    ok = area * GRAIN**2 > 8
    area, mid, sure = area[ok], mid[ok], ndimage.mean(p, lab, k)[ok]
    r = np.sqrt(area * GRAIN**2 / np.pi)
    h = np.clip(0.55 * tall[mid[:, 0].astype(int), mid[:, 1].astype(int)] + 0.45 * (3.2 + 2.1 * r), 3, 32)
    c, q = at[0] + mid[:, 1] + 0.5, at[1] + mid[:, 0] + 0.5
    here = (c // SIZE == b[0]) & (q // SIZE == b[1])
    c, q = c - dx * h * MIDDLE, q - dy * h * MIDDLE
    return np.column_stack([LEFT + c * GRAIN, TOP - q * GRAIN, h, r, sure])[here]


def measure(t):
    """Crowns as the picture of June 2025 shows them: the width of each today, the share of its place that is green, and
    the trees that the lidar never saw. `t`: e, n, height, radius, young."""
    global T, HOME, SHIFT, COVER
    col, row = (t["e"] - LEFT) / GRAIN, (TOP - t["n"]) / GRAIN
    bx, by = (col // SIZE).astype(int), (row // SIZE).astype(int)
    T = {"col": col, "row": row, "home": bx * 100000 + by} | {k: np.asarray(t[k], float) for k in ("height", "radius", "young")}
    o = np.argsort(T["home"], kind="stable")
    keys, at = np.unique(T["home"][o], return_index=True)
    HOME = {(int(k) // 100000, int(k) % 100000): v for k, v in zip(keys, np.split(o, at[1:]))}
    blocks = [(x, y) for y in range(24576 // SIZE) for x in range(35328 // SIZE) if wanted(LEFT + (x + 0.5) * SIZE * GRAIN, TOP - (y + 0.5) * SIZE * GRAIN, 300) or (x, y) in HOME]
    z = np.load(WORK / "cover_12m.npz")
    COVER = {k: z[k] if z[k].ndim else float(z[k]) for k in ("height", "left", "top", "cell")}
    with fork.Pool(2) as p:
        found = {b: s for b, s in p.map(lean_block, blocks, chunksize=8) if s is not None}
    near = np.array(list(found))
    tree, values = cKDTree(near), np.array(list(found.values()))
    # One strip of the flight leans one way: the middle value of the blocks around, or of the nearest there are.
    SHIFT = {b: tuple(np.median(values[tree.query(b, k=5)[1]], 0)) for b in blocks}
    area, own = np.zeros(len(col)), np.zeros(len(col))
    new = []
    with fork.Pool(2) as p:
        for i, a, w, u in p.imap_unordered(measure_block, blocks, chunksize=4):
            area[i], own[i] = a, w
            new.append(u)
    return np.sqrt(area / np.pi), own, np.concatenate(new), {b: SHIFT[b] for b in blocks}


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    canopy()
