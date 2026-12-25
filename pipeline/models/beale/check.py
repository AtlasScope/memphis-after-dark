"""Compares the model with the lidar survey of 2017 from above: python pipeline/models/beale/check.py [picture.png]

Every triangle of the solid meshes is rasterised at half a metre; inside each outline, half a metre away from its edge,
the heights are compared. Prints the median and the 90th percentile of the difference per building, both without sign.
"""
import sys

import numpy as np
import shapely

import build as beale
import kit
from common import GAUGE_ZERO

CELL = 0.5


def heights(b, x0, y0, nx, ny):
    """Highest surface of a mesh over each cell centre, scene height."""
    top = np.full((ny, nx), -99.0)
    base = 0
    for p, tri in zip(b.p, b.i):
        q, t = np.asarray(p, float), np.asarray(tri).reshape(-1, 3)
        t = t - (base if t.size and t.min() >= base and t.max() >= len(q) else 0)
        base += len(q)
        v = q[t][:, :, :3]
        px, py = (v[:, :, 0] - x0) / CELL - 0.5, (-v[:, :, 2] - y0) / CELL - 0.5
        area = (px[:, 1] - px[:, 0]) * (py[:, 2] - py[:, 0]) - (py[:, 1] - py[:, 0]) * (px[:, 2] - px[:, 0])
        for k in np.nonzero(np.abs(area) > 1e-6)[0]:
            i0, i1 = max(int(np.ceil(px[k].min())), 0), min(int(np.floor(px[k].max())), nx - 1)
            j0, j1 = max(int(np.ceil(py[k].min())), 0), min(int(np.floor(py[k].max())), ny - 1)
            if i1 < i0 or j1 < j0:
                continue
            gx, gy = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1))
            X, Y, Z = px[k], py[k], v[k, :, 1]
            w1 = ((gx - X[0]) * (Y[2] - Y[0]) - (gy - Y[0]) * (X[2] - X[0])) / area[k]
            w2 = ((X[1] - X[0]) * (gy - Y[0]) - (Y[1] - Y[0]) * (gx - X[0])) / area[k]
            ok = (w1 >= -1e-6) & (w2 >= -1e-6) & (w1 + w2 <= 1 + 1e-6)
            z = Z[0] + w1 * (Z[1] - Z[0]) + w2 * (Z[2] - Z[0])
            s = top[j0 : j1 + 1, i0 : i1 + 1]
            s[ok] = np.maximum(s[ok], z[ok])
    return top


if __name__ == "__main__":
    from roads.source import Raster

    dsm = Raster("lidar/r0_dsm_050.tif")
    blocks, floor = beale.build()
    rows = []
    for b in blocks:
        p = np.concatenate([np.asarray(q)[:, :3] for q in b.m.p])
        x0, y0 = np.floor(p[:, 0].min()) - 1, np.floor(-p[:, 2].max()) - 1
        nx, ny = int((p[:, 0].max() - x0) / CELL) + 3, int((-p[:, 2].min() - y0) / CELL) + 3
        top = heights(b.m, x0, y0, nx, ny)
        gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
        e, n = x0 + (gx + 0.5) * CELL + b.origin[0], y0 + (gy + 0.5) * CELL + b.origin[1]
        seen = dsm(e, n) - GAUGE_ZERO
        for key, s in kit.SITE.items():
            ring = shapely.Polygon(s["ring"]).buffer(-0.5)
            k = shapely.contains_xy(ring, e, n) & (top > -50) & np.isfinite(seen)
            if k.sum() < 12:
                continue
            d = np.abs(top[k] - seen[k])
            rows.append((key, int(k.sum()), float(np.median(d)), float(np.percentile(d, 90)), float(np.median(top[k] - seen[k]))))
    print(f"{'building':16s} {'cells':>6s} {'median':>7s} {'p90':>6s} {'offset':>7s}")
    for key, n, m, p90, off in rows:
        print(f"{key:16s} {n:6d} {m:7.2f} {p90:6.2f} {off:7.2f}")
    w = np.array([r[1] for r in rows], float)
    print(f"all: median of medians {np.median([r[2] for r in rows]):.2f} m, median of p90 {np.median([r[3] for r in rows]):.2f} m, {len(rows)} buildings, {int(w.sum())} cells")
