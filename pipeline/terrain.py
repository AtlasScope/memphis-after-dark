"""Builds adaptive terrain meshes for every quadtree tile.

    python pipeline/terrain.py [--jobs 2]

Input: ground elevation rasters listed in LAYERS (finest first), NAVD88 metres in the local frame.
Output: public/data/terrain/{index.json, base.bin, L3_x_y.bin, L6_x_y.bin}

Each tile is a Delaunay triangulation refined until it is within ERROR[level] metres of the raster,
so flat bottomland costs a handful of triangles while the bluff and the levees keep their shape.
Only its points are published: the browser finds the same triangles again from them.
"""
import argparse
import hashlib
import os
import struct
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pydelatin
import rasterio
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from scipy.ndimage import gaussian_filter, map_coordinates

from common import GAUGE_ZERO, OUT, RAW, ROOT_MIN, fresh_dir, gz, tile_bounds, tile_size, tiles_covering, write_index

# Largest vertical error allowed at each level, metres.
ERROR = {1: 14, 2: 8, 3: 4.5, 4: 2.4, 5: 1.2, 6: 0.55, 7: 0.26, 8: 0.13, 9: 0.07}
GRID = 257
VERSION = 1  # raise it when the meshing below changes: finished tiles are kept under MAD_RAW/terrain and used again
Z_OFFSET, Z_SCALE = -40.0, 0.02

# path (from pipeline/ground.py), coverage (minE, minN, maxE, maxN), finest level built from it
LAYERS = [
    ("ground/r0_1m.tif", (-3500, -4500, 3000, 3500), 8),
    ("ground/site_one_1m.tif", None, 8),  # Colossus
    ("ground/site_two_1m.tif", None, 8),
    ("ground/r1_4m.tif", (-9600, -12800, 9600, 8000), 7),
    ("ground/r1_4m.tif", (-16400, -18400, 25600, 11600), 6),
    ("ground/r2_30m.tif", None, 5),
]


# The river bed is cut off this far below the zero stage: no water on record has uncovered anything deeper.
DEEPEST = -4.8


def river_lift():
    """Height of the river surface relative to the gauge on a coarse grid over the whole square, rows from the south."""
    f = RAW / "ground/lift.npy"
    if not f.exists():
        from river import course, lift

        v = np.linspace(ROOT_MIN, -ROOT_MIN, 129)
        np.save(f, lift(course(), *np.meshgrid(v, v)).astype(np.float32))
    return np.load(f)


def open_layers():
    out = []
    for rel, cover, level in LAYERS:
        p = RAW / rel
        if p.exists():
            d = rasterio.open(p)
            out.append((d, cover or tuple(d.bounds), level))
    return out


def read_grid(layers, b, pad=8):
    """Samples GRID x GRID posts on the tile corners, plus padding for smooth normals."""
    step = (b[2] - b[0]) / (GRID - 1)
    n = GRID + 2 * pad
    e0, n1 = b[0] - pad * step - step / 2, b[3] + pad * step + step / 2
    win_bounds = (e0, n1 - n * step, e0 + n * step, n1)
    z = np.full((n, n), np.nan, np.float32)
    for d, cover, _ in layers:
        if not (cover[0] < win_bounds[2] and cover[2] > win_bounds[0] and cover[1] < win_bounds[3] and cover[3] > win_bounds[1]):
            continue
        w = from_bounds(*win_bounds, d.transform)
        how = Resampling.average if step > d.res[0] * 1.5 else Resampling.bilinear
        a = d.read(1, window=w, out_shape=(n, n), resampling=how, boundless=True, fill_value=np.nan, masked=False)
        a = np.where((a > -100) & (a < 2000), a, np.nan)
        z = np.where(np.isnan(z), a, z)
        if not np.isnan(z).any():
            break
    if np.isnan(z).any():
        z = np.where(np.isnan(z), np.nanmedian(z) if np.isfinite(z).any() else GAUGE_ZERO + 8, z)
    z -= GAUGE_ZERO
    lift = river_lift()
    k = (lift.shape[0] - 1) / -(2 * ROOT_MIN)
    e = (e0 + (np.arange(n) + 0.5) * step - ROOT_MIN) * k
    v = (n1 - (np.arange(n) + 0.5) * step - ROOT_MIN) * k
    floor = map_coordinates(lift, np.meshgrid(v, e, indexing="ij"), order=1, mode="nearest") + DEEPEST
    return np.maximum(z, floor).astype(np.float32), step


def oct_encode(n):
    n = n / np.abs(n).sum(1, keepdims=True)
    x, y, z = n[:, 0], n[:, 1], n[:, 2]
    fold = y < 0
    px = np.where(fold, (1 - np.abs(z)) * np.where(x >= 0, 1, -1), x)
    pz = np.where(fold, (1 - np.abs(x)) * np.where(z >= 0, 1, -1), z)
    return np.clip(np.round(np.stack([px, pz], 1) * 127), -127, 127).astype(np.int8)


def build(args):
    level, x, y = args
    layers = open_layers()
    pad = 8
    b = tile_bounds(level, x, y)
    z, step = read_grid(layers, b, pad)
    s = gaussian_filter(z, 1.0)
    dzdy, dzdx = np.gradient(s, step)  # rows run south
    error = ERROR[level]
    key = hashlib.sha1(z.tobytes() + repr((VERSION, level, error)).encode()).hexdigest()
    kept = RAW / "terrain" / key[:2] / f"{key}.npz"
    if kept.exists():
        try:
            with np.load(kept) as f:
                return level, x, y, f["col"].astype(int), f["row"].astype(int), f["z"], f["n"], int(f["count"])
        except (OSError, ValueError, KeyError, zipfile.BadZipFile):
            pass  # written by a run that was stopped
    # Ripples smaller than the tolerance are plough lines, brush and noise: flatten them, keep everything larger.
    soft = gaussian_filter(z, 1.3)
    d = z - soft
    z = soft + np.sign(d) * np.maximum(np.abs(d) - 0.8 * error, 0)
    inner = z[pad:-pad, pad:-pad]
    while True:
        tin = pydelatin.Delatin(np.ascontiguousarray(inner[::-1], np.float32), max_error=error)
        if len(tin.vertices) // (3 if np.ndim(tin.vertices) == 1 else 1) < 20000:
            break
        error *= 1.6  # noise, not terrain
    v = np.asarray(tin.vertices, np.float32).reshape(-1, 3)
    t = np.asarray(tin.triangles, np.uint32).reshape(-1, 3)
    col = np.round(v[:, 0]).astype(int)
    # pydelatin flips rows on output; recover them by looking the height up.
    row = np.round(v[:, 1]).astype(int)
    flipped = inner[::-1]
    if np.abs(flipped[row, col] - v[:, 2]).max() > 0.01:
        row = GRID - 1 - row
        assert np.abs(flipped[row, col] - v[:, 2]).max() < 0.01
        t = t[:, ::-1]
    r_img = pad + GRID - 1 - row
    nx, ns = -dzdx[r_img, pad + col], -dzdy[r_img, pad + col]
    nrm = np.stack([nx, np.ones_like(nx), ns], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    order = np.lexsort((col, row))
    step = quantum(level)
    zq = np.clip(np.round((v[order, 2] - Z_OFFSET) / (Z_SCALE * step)), 0, 65535 // step).astype(np.int32)
    out = {"col": col[order].astype(np.uint16), "row": row[order].astype(np.uint16), "z": zq, "n": oct_encode(nrm[order]), "count": len(t)}
    kept.parent.mkdir(parents=True, exist_ok=True)
    part = kept.with_suffix(f".{os.getpid()}.npz")
    np.savez(part, **out)
    part.replace(kept)
    return level, x, y, col[order], row[order], zq, out["n"], len(t)


def quantum(level):
    """Heights are stored in steps of about a sixth of the tolerance, as a multiple of Z_SCALE."""
    return max(1, 1 << int(np.log2(ERROR[level] / 6 / Z_SCALE)))


REACH = 8


def predict(col, row, z):
    """What the reader can guess of each height from the rows before it: the nearest point of the last row that had one near by."""
    above = np.full(GRID, -1, np.int32)
    out = np.empty(len(z), np.int32)
    posts = np.arange(GRID)
    start = np.searchsorted(row, np.arange(GRID + 1))
    last = 0
    for r in range(GRID):
        a, b = start[r], start[r + 1]
        if a == b:
            continue
        c, h = col[a:b], z[a:b]
        up = above[c]
        out[a:b] = np.where(up >= 0, up, np.concatenate([[last], h[:-1]]))
        k = np.clip(np.searchsorted(c, posts), 1, max(1, b - a - 1)) if b - a > 1 else np.zeros(GRID, int)
        if b - a > 1:
            k = np.where(posts - c[k - 1] <= c[k] - posts, k - 1, k)
        near = np.abs(c[k] - posts) <= REACH
        above[near] = h[k[near]]
        last = h[-1]
    return out


def gaps(col, row):
    """Distances between points counted along the rows; 255 means 255 and carry on."""
    d = np.diff(row * GRID + col, prepend=0)
    n = d // 255
    out = np.full(int((n + 1).sum()), 255, np.uint8)
    out[np.cumsum(n + 1) - 1] = d % 255
    return out


def pack(tiles):
    """count, then per tile: level x y minZ maxZ points, then the arrays of all tiles, one kind after the other."""
    head = [struct.pack("<II", 0x32444D54, len(tiles))]
    where, low, high, nx, nz = [], [], [], [], []
    for level, x, y, c, r, z, n, _ in tiles:
        k = quantum(level)
        head.append(struct.pack("<HHHHHH", level, x, y, z.min() * k, z.max() * k, len(c)))
        where.append(gaps(c, r))
        d = z - predict(c, r, z)
        u = (np.where(d < 0, -2 * d - 1, 2 * d)).astype(np.uint16)
        low.append((u & 255).astype(np.uint8))
        high.append((u >> 8).astype(np.uint8))
        nx.append(n[:, 0].view(np.uint8))
        nz.append(n[:, 1].view(np.uint8))
    return gz(b"".join(head) + b"".join(np.concatenate(v).tobytes() for v in (where, low, high, nx, nz)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--radius", type=float, help="only detail tiles within this many metres of the origin, for quick trials")
    a = ap.parse_args()
    layers = open_layers()
    river_lift()
    want = {}
    for level in ERROR:
        s = set()
        for d, cover, finest in layers:
            if level <= finest:
                s |= set(tiles_covering(cover, level, inside=level > 3))
        want[level] = s
        if a.radius and level > 4:
            r = int(np.ceil(a.radius / tile_size(level)))
            mid = 1 << (level - 1)
            want[level] = {t for t in s if mid - r <= t[0] < mid + r and mid - r <= t[1] < mid + r}
    # A tile is only useful if its parent exists too.
    for level in sorted(want, reverse=True):
        if level - 1 in want:
            want[level - 1] |= {(x >> 1, y >> 1) for x, y in want[level]}
    # Children are drawn four at a time, so complete every family.
    for level in sorted(want):
        if level > 1:
            fam = {(x >> 1, y >> 1) for x, y in want[level]}
            want[level] |= {(x * 2 + i, y * 2 + j) for x, y in fam for i in (0, 1) for j in (0, 1)}
    jobs = [(level, x, y) for level in want for x, y in sorted(want[level])]
    print({k: len(v) for k, v in want.items()}, len(jobs), "tiles")
    built = {}
    with ProcessPoolExecutor(a.jobs) as ex:
        for r in ex.map(build, jobs, chunksize=16):
            built[r[:3]] = r
    groups = {"base": []}
    for (level, x, y), r in built.items():
        if level <= 3:
            groups["base"].append(r)
        elif level <= 6:
            k = level - 3
            groups.setdefault(f"L3_{x >> k}_{y >> k}", []).append(r)
        else:
            k = level - 6
            groups.setdefault(f"L6_{x >> k}_{y >> k}", []).append(r)
    total = 0
    with fresh_dir(OUT / "terrain") as out:
        for name, tiles in groups.items():
            data = pack(tiles)
            total += len(data)
            (out / f"{name}.bin").write_bytes(data)
        write_index(out / "index.json", want)
    tris = {}
    for (level, _, _), r in built.items():
        tris.setdefault(level, []).append(r[7])
    for level, v in tris.items():
        print("L%d  %5d tiles  size %6.0f m  mean %5.0f max %5d triangles" % (level, len(v), tile_size(level), np.mean(v), max(v)))
    print("%d packs, %.2f MB" % (len(groups), total / 1e6))


if __name__ == "__main__":
    main()
