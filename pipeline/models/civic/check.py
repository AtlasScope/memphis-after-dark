"""Compares every building of the area with the lidar survey of 2017, seen from above at half a metre.

    python pipeline/models/civic/check.py [name ...]

Prints for each place the median and the 90th percentile of the difference in height inside its outline, and the share of
cells that differ by more than a metre. Buildings altered since 2017 differ for good reasons; their entries say so.
"""
import os
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.windows import from_bounds

from build import build
from kit import ZERO

CELL = 0.5
SIZES = (2, 4, 8, 16, 32, 64, 128, 256, 512)


def seen_from_above(meshes, e0, n1, shape):
    """Highest surface in every cell, scene metres. Triangles are filled in batches of similar size."""
    grid = np.full(shape[0] * shape[1], -np.inf)
    for item in meshes:
        b, (east, y, north) = item["mesh"], item["at"]
        if b.count:
            q = np.concatenate(b.p)[:, :3][np.concatenate(b.i)]
            x = (q[..., 0] + east - e0) / CELL - 0.5
            r = (n1 - north + q[..., 2]) / CELL - 0.5
            fill(grid, shape, x, r, q[..., 1] + y)
    return grid.reshape(shape)


def fill(grid, shape, x, r, h):
    x0, r0 = np.ceil(x.min(1)).astype(int), np.ceil(r.min(1)).astype(int)
    w = np.maximum(np.floor(x.max(1)).astype(int) - x0, np.floor(r.max(1)).astype(int) - r0) + 1
    area = (x[:, 1] - x[:, 0]) * (r[:, 2] - r[:, 0]) - (x[:, 2] - x[:, 0]) * (r[:, 1] - r[:, 0])
    good = (w > 0) & (np.abs(area) > 1e-6)
    low = 0
    for size in SIZES:
        pick = np.nonzero(good & (w > low) & (w <= size))[0]
        low = size
        for k in range(0, len(pick), max(1, 400_000 // (size * size))):
            i = pick[k:k + max(1, 400_000 // (size * size))]
            d = np.arange(size)
            gx, gr = (x0[i, None, None] + d[None, None, :]), (r0[i, None, None] + d[None, :, None])
            gx, gr = np.broadcast_arrays(gx, gr)
            ax, ar, at = x[i], r[i], area[i][:, None, None]
            w1 = ((gx - ax[:, 0, None, None]) * (ar[:, 2] - ar[:, 0])[:, None, None] - (ax[:, 2] - ax[:, 0])[:, None, None] * (gr - ar[:, 0, None, None])) / at
            w2 = ((ax[:, 1] - ax[:, 0])[:, None, None] * (gr - ar[:, 0, None, None]) - (gx - ax[:, 0, None, None]) * (ar[:, 1] - ar[:, 0])[:, None, None]) / at
            ok = (w1 >= -1e-6) & (w2 >= -1e-6) & (w1 + w2 <= 1 + 1e-6) & (gx >= 0) & (gr >= 0) & (gx < shape[1]) & (gr < shape[0])
            z = h[i, 0, None, None] + w1 * (h[i, 1] - h[i, 0])[:, None, None] + w2 * (h[i, 2] - h[i, 0])[:, None, None]
            np.maximum.at(grid, (gr * shape[1] + gx)[ok], z[ok])


def main(only):
    survey = rasterio.open(Path(os.environ["MAD_RAW"]) / "lidar" / "r0_dsm_050.tif")
    print(f"{'place':16s} {'cells':>7s} {'median':>7s} {'90 %':>7s} {'bias':>7s} {'over 1 m':>9s}")
    for g in build(only):
        if not g.places:
            continue
        rings = [shapely.Polygon(p["ring"]) for p in g.places]
        e0, n0, e1, n1 = shapely.union_all(rings).buffer(3).bounds
        e0, n0, e1, n1 = np.floor(e0), np.floor(n0), np.ceil(e1), np.ceil(n1)
        lidar = survey.read(1, window=from_bounds(e0, n0, e1, n1, survey.transform)).astype(float)
        lidar[lidar < -100] = np.nan
        model = seen_from_above(g.meshes(), e0, n1, lidar.shape)
        cols, rows = np.meshgrid(e0 + (np.arange(lidar.shape[1]) + 0.5) * CELL, n1 - (np.arange(lidar.shape[0]) + 0.5) * CELL)
        for place, ring in zip(g.places, rings):
            inside = shapely.contains_xy(ring, cols, rows) & np.isfinite(lidar) & np.isfinite(model)
            d = model[inside] - (lidar[inside] - ZERO)
            if len(d):
                print(f"{place['id']:16s} {len(d):7d} {np.median(np.abs(d)):7.2f} {np.percentile(np.abs(d), 90):7.2f} {np.median(d):+7.2f} {np.mean(np.abs(d) > 1):8.0%}", flush=True)


if __name__ == "__main__":
    main(set(sys.argv[1:]))
