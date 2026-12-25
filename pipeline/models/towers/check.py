"""Compares the finished towers with the survey: python pipeline/models/towers/check.py [building ...]

From above: model and 2017 lidar on one half-metre grid; the table gives the median and the 90th percentile of the
difference over each plan, drawn in by a metre because walls fall between cells, and the share of cells that are more than
two metres off. From the river: bearing and height of every top as seen from the Arkansas bank, against the angles that
follow from the heights recorded for the buildings.
"""
import importlib
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.windows import from_bounds
from scipy.ndimage import minimum_filter

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1])]

from common import RAW  # noqa: E402
from mesh_format import MeshBuilder  # noqa: E402
from towers.survey import DATUM, SITES  # noqa: E402

RES = 0.5
EYE = (-450.0, 150.0, 60.0)  # east, north, height above sea level
# Highest solid point of each building above sea level, from the research records; antennas left out.
TOPS = dict(indigo_rv=172, n100main=212, rj=206, lincoln=169, omp=144, exchange=157, sterick=189, fhorizon=179, ibank=200)


def corners(b):
    p = np.concatenate(b.p)[:, :3]
    return p[np.concatenate(b.i)]


def from_above(t, box):
    """Highest point of the triangles in every cell of a box (east, north, east, north), north up."""
    x, y = (t[..., 0] - box[0]) / RES, (t[..., 2] + box[3]) / RES
    w, h = int((box[2] - box[0]) / RES), int((box[3] - box[1]) / RES)
    out = np.full((h, w), -np.inf)
    area = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    # Only what holds the middle of a cell can matter.
    i0, i1 = np.ceil(x.min(1) - 0.5).astype(int).clip(0, w), (np.floor(x.max(1) - 0.5).astype(int) + 1).clip(0, w)
    j0, j1 = np.ceil(y.min(1) - 0.5).astype(int).clip(0, h), (np.floor(y.max(1) - 0.5).astype(int) + 1).clip(0, h)
    for k in np.flatnonzero((np.abs(area) > 1e-7) & (i1 > i0) & (j1 > j0)):
        a, c, z, d = x[k], y[k], t[k, :, 1], area[k]
        i, j = np.meshgrid(np.arange(i0[k], i1[k]) + 0.5, np.arange(j0[k], j1[k]) + 0.5)
        w1 = ((i - a[0]) * (c[2] - c[0]) - (a[2] - a[0]) * (j - c[0])) / d
        w2 = ((a[1] - a[0]) * (j - c[0]) - (i - a[0]) * (c[1] - c[0])) / d
        v = np.where((w1 >= -1e-9) & (w2 >= -1e-9) & (w1 + w2 <= 1 + 1e-9), z[0] + w1 * (z[1] - z[0]) + w2 * (z[2] - z[0]), -np.inf)
        cell = out[j0[k] : j1[k], i0[k] : i1[k]]
        np.maximum(cell, v, out=cell)
    return np.where(np.isfinite(out), out, np.nan)


def lidar(box):
    with rasterio.open(RAW / "lidar/r0_dsm_050.tif") as d:
        a = d.read(1, window=from_bounds(*box, d.transform)).astype(float)
    return np.where(a > -9000, a - DATUM, np.nan)


def compare(key):
    """Prints one row and returns the model, the survey, and the grid they share."""
    e, n = SITES[key][:2]
    main, fine = MeshBuilder(key), MeshBuilder(key)
    _, plans = importlib.import_module("towers." + key).build(main, fine, (0.0, 0.0))
    plan = shapely.union_all([shapely.make_valid(shapely.Polygon(r)) for r in plans])
    x0, y0, x1, y1 = plan.bounds
    box = (np.floor(x0) - 1, np.floor(y0) - 1, np.ceil(x1) + 1, np.ceil(y1) + 1)
    t = corners(main)
    ours, seen = from_above(t, box), lidar(box)
    east, north = np.meshgrid(box[0] + (np.arange(ours.shape[1]) + 0.5) * RES, box[3] - (np.arange(ours.shape[0]) + 0.5) * RES)
    inner = shapely.contains_xy(plan.buffer(-1.0), east, north) & np.isfinite(ours) & np.isfinite(seen)
    d = (ours - seen)[inner]
    a = np.abs(d)
    print(f"{key:10s} {inner.sum() * RES * RES:6.0f} m2  median {np.median(a):5.2f}  p90 {np.percentile(a, 90):6.2f}  offset {np.median(d):+5.2f}  beyond 2 m {np.mean(a > 2) * 100:4.1f} %", end="")
    # Tip of the highest aerial or spire, and the highest thing at least a metre and a half wide.
    top = float(t[..., 1].max()) + DATUM
    solid = float(minimum_filter(np.where(np.isfinite(ours), ours, -np.inf), 3).max()) + DATUM
    away = np.hypot(e - EYE[0], n - EYE[1])
    turn = np.degrees(np.arctan2(e - EYE[0], n - EYE[1]))
    angle = lambda z: np.degrees(np.arctan2(z - EYE[2], away))
    print(f"   from the river {turn:5.1f} deg, {away:5.0f} m, tip {top:5.1f} m at {angle(top):4.2f} deg, solid top {solid:5.1f} m at {angle(solid):4.2f} deg", end="")
    print(f", recorded {TOPS[key]} m at {angle(TOPS[key]):4.2f} deg" if key in TOPS else "", flush=True)
    return ours, seen, inner, box


if __name__ == "__main__":
    for key in sys.argv[1:] or SITES:
        compare(key)
