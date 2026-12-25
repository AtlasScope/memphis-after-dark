"""Compares the finished buildings with the 2017 survey: python pipeline/models/peabody/check.py [building ...]

Model and lidar lie on one half-metre grid seen from above. The table gives the median and the 90th percentile of the
difference over each plan, drawn in by a metre because walls fall between cells, and the share of cells more than two
metres off. Buildings changed or put up since March 2017 are marked: there the survey is the older one.
"""
import importlib
import sys

import rasterio
import shapely
from rasterio.windows import from_bounds

from build import GROUPS
from kit import *
from kit import ZERO

from common import RAW

RES = 0.5
SINCE = {"canopy_hilton": "opened 2020", "hilton_garden_inn": "opened 2019", "clayborn_temple": "burnt 2025", "i_am_a_man_plaza": "opened 2018",
         "mlk_reflection_park": "opened 2018", "fedex_logistics": "rebuilt by 2022"}


def from_above(t, box):
    """Highest point of the triangles in every cell of a box (east, north, east, north), north up."""
    x, y = (t[..., 0] - box[0]) / RES, (t[..., 2] + box[3]) / RES
    w, h = int((box[2] - box[0]) / RES), int((box[3] - box[1]) / RES)
    out = np.full((h, w), -np.inf)
    area = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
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
    return np.where(a > -9000, a - ZERO, np.nan)


def world(site):
    """Corners of the main mesh's triangles in scene coordinates."""
    b = MeshBuilder(site.id)
    b.merge(site.b, (site.frame.c[0], site.y0, -site.frame.c[1]), site.frame.heading)
    return np.concatenate(b.p)[:, :3][np.concatenate(b.i)]


def compare(site):
    """Prints one row and returns model, survey, the cells compared and their box."""
    plan = shapely.union_all([shapely.make_valid(shapely.Polygon(r)) for r in (site.plans or [p["ring"] for p in site.places])])
    x0, y0, x1, y1 = plan.bounds
    box = (np.floor(x0) - 1, np.floor(y0) - 1, np.ceil(x1) + 1, np.ceil(y1) + 1)
    ours, seen = from_above(world(site), box), lidar(box)
    east, north = np.meshgrid(box[0] + (np.arange(ours.shape[1]) + 0.5) * RES, box[3] - (np.arange(ours.shape[0]) + 0.5) * RES)
    inner = shapely.contains_xy(plan.buffer(-1.0), east, north) & np.isfinite(ours) & np.isfinite(seen)
    d = (ours - seen)[inner]
    a = np.abs(d)
    print(f"{site.id:22s} {inner.sum() * RES * RES:6.0f} m2  median {np.median(a):5.2f}  p90 {np.percentile(a, 90):6.2f}  offset {np.median(d):+5.2f}  beyond 2 m {np.mean(a > 2) * 100:4.1f} %  {SINCE.get(site.id, '')}", flush=True)
    return ours, seen, inner, box


def buildings():
    for _, _, _, parts in GROUPS:
        for part in parts.split(";"):
            module, names = part.split(":")
            for n in names.split():
                yield module.strip(), n


if __name__ == "__main__":
    for module, n in buildings():
        if not sys.argv[1:] or n in sys.argv[1:]:
            compare(getattr(importlib.import_module(module), n)())
