"""Builds adaptive terrain meshes for every quadtree tile.

    python pipeline/terrain.py [--jobs 2]

Input: ground elevation rasters listed in LAYERS (finest first), NAVD88 metres in the local frame.
Output: public/data/terrain/{index.json, base.bin, L3_x_y.bin, L6_x_y.bin}

Each tile is a Delaunay triangulation refined until it is within ERROR[level] metres of the raster,
so flat bottomland costs a handful of triangles while the bluff and the levees keep their shape.
"""
import argparse
import struct
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pydelatin
import rasterio
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from scipy.ndimage import gaussian_filter

from common import GAUGE_ZERO, OUT, RAW, fresh_dir, gz, tile_bounds, tile_size, tiles_covering, write_index

# Largest vertical error allowed at each level, metres.
ERROR = {1: 14, 2: 8, 3: 4.5, 4: 2.4, 5: 1.2, 6: 0.55, 7: 0.26, 8: 0.13, 9: 0.07}
GRID = 257
Z_OFFSET, Z_SCALE = -40.0, 0.02

# path, coverage (minE, minN, maxE, maxN), finest level built from it
LAYERS = [
    ("lidar/r0_dtm.tif", (-3500, -4500, 3000, 3500), 8),
    ("lidar/r1_dtm.tif", None, 7),
    ("dem/aws_r1_8m.tif", None, 6),
    ("dem/aws_r2_40m.tif", None, 4),
]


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
    return z - GAUGE_ZERO, step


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
    inner = z[pad:-pad, pad:-pad]
    error = ERROR[level]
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
    # Counter-clockwise seen from above, with x east and y north.
    p = np.stack([col, row], 1)
    a = p[t]
    area = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])
    t = np.where((area > 0)[:, None], t, t[:, ::-1])
    t = t[area != 0]
    # Order vertices along a Morton curve so deltas stay small.
    m = np.zeros(len(col), np.uint32)
    for bit in range(9):
        m |= ((col >> bit) & 1).astype(np.uint32) << (2 * bit) | ((row >> bit) & 1).astype(np.uint32) << (2 * bit + 1)
    order = np.argsort(m)
    inv = np.empty_like(order)
    inv[order] = np.arange(len(order))
    t = inv[t]
    t = t[np.lexsort((t.min(1),))]
    zq = np.clip(np.round((v[order, 2] - Z_OFFSET) / Z_SCALE), 0, 65535).astype(np.uint16)
    return level, x, y, col[order].astype(np.uint16), row[order].astype(np.uint16), zq, oct_encode(nrm[order]), t.astype(np.uint16)


def planes(a):
    """Delta, zig-zag, then split into byte planes: compresses far better than raw integers."""
    a = a.astype(np.int32).reshape(-1)
    d = np.diff(a, prepend=0)
    d = ((d + 32768) & 0xFFFF) - 32768  # wrap, so every step fits in 16 bits
    u = ((d << 1) ^ (d >> 31)).astype(np.uint32) & 0xFFFF
    return (u & 255).astype(np.uint8).tobytes() + (u >> 8).astype(np.uint8).tobytes()


def pack(tiles):
    """count, then per tile: level x y minZ maxZ nv ni, then its arrays."""
    head = [struct.pack("<II", 0x5444414D, len(tiles))]
    body = []
    for level, x, y, c, r, z, n, t in tiles:
        head.append(struct.pack("<HHHHHHI", level, x, y, z.min(), z.max(), len(c), t.size))
        body += [planes(c), planes(r), planes(z), n[:, 0].tobytes(), n[:, 1].tobytes(), planes(t)]
    return gz(b"".join(head + body))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--radius", type=float, help="only detail tiles within this many metres of the origin, for quick trials")
    a = ap.parse_args()
    layers = open_layers()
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
        tris.setdefault(level, []).append(r[7].size // 3)
    for level, v in tris.items():
        print("L%d  %5d tiles  size %6.0f m  mean %5.0f max %5d triangles" % (level, len(v), tile_size(level), np.mean(v), max(v)))
    print("%d packs, %.2f MB" % (len(groups), total / 1e6))


if __name__ == "__main__":
    main()
