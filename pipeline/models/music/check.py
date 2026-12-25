"""Compares the finished models with lidar from above, building by building.

    python pipeline/models/music/check.py [area ...] [--windows DIR]

The table gives the median and the 90th percentile of the difference in metres over each building's outline, drawn in by a metre
because walls and parapets fall between cells. Downtown the survey is read at half a metre, elsewhere at two metres; DIR may hold finer
windows named <anything>_dsm.tif. Trees that hang over a roof count as differences. What was built or torn down since 2017 is marked.
"""
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.windows import from_bounds

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import RAW  # noqa: E402
from music.build import AREAS, draw  # noqa: E402

RES, ZERO = 0.5, 56.092
NEW = {"liberty-stadium": "rebuilt 2024 to 2026", "liberty-stadium-tower": "rebuilt 2024 to 2026", "graceland-exhibition": "newer than the survey", "crosstown-theater": "opened after the survey", "grand-carousel": "being built during the survey"}


def surveys(windows):
    """Every height raster at hand, finest first."""
    found = sorted(Path(windows).glob("*_dsm.tif")) if windows else []
    return [rasterio.open(p) for p in [*found, RAW / "lidar/r0_dsm_050.tif", RAW / "lidar/r1_dsm_2m.tif"] if p.exists()]


def lidar(rasters, box):
    """Heights over sea level on the half-metre grid of a box, from the first raster that covers it all."""
    w, h = int((box[2] - box[0]) / RES), int((box[3] - box[1]) / RES)
    for d in rasters:
        b = d.bounds
        if b.left <= box[0] and b.bottom <= box[1] and b.right >= box[2] and b.top >= box[3]:
            v = d.read(1, window=from_bounds(*box, d.transform), out_shape=(h, w)).astype(float)
            v[(v < 20) | (v > 400)] = np.nan
            if np.isfinite(v).mean() > 0.5:
                return v, d.res[0]
    return None, 0


def from_above(b, at, box):
    """Highest point of the mesh in every cell of a box (east, north, east, north), scene heights, north up."""
    p = np.concatenate(b.p)[:, :3] + [at[0], 0, -at[1]]
    t = p[np.concatenate(b.i)]
    x, y = (t[..., 0] - box[0]) / RES, (t[..., 2] + box[3]) / RES
    w, h = int((box[2] - box[0]) / RES), int((box[3] - box[1]) / RES)
    out = np.full((h, w), np.nan)
    flat = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    seen = (np.abs(flat) > 1e-6) & (x.max(1) > 0) & (y.max(1) > 0) & (x.min(1) < w) & (y.min(1) < h)
    for a, c, z, d in zip(x[seen], y[seen], t[seen][..., 1], flat[seen]):
        i0, i1 = max(0, int(a.min() - 0.5)), min(w, int(a.max() + 0.5) + 1)
        j0, j1 = max(0, int(c.min() - 0.5)), min(h, int(c.max() + 0.5) + 1)
        i, j = np.meshgrid(np.arange(i0, i1) + 0.5, np.arange(j0, j1) + 0.5)
        w1 = ((i - a[0]) * (c[2] - c[0]) - (a[2] - a[0]) * (j - c[0])) / d
        w2 = ((a[1] - a[0]) * (j - c[0]) - (i - a[0]) * (c[1] - c[0])) / d
        v = np.where((w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1), z[0] + w1 * (z[1] - z[0]) + w2 * (z[2] - z[0]), np.nan)
        out[j0:j1, i0:i1] = np.fmax(out[j0:j1, i0:i1], v)
    return out


def compare(S, at, rasters):
    for p in S.places:
        plan = shapely.Polygon(p["ring"]).buffer(0)
        x0, y0, x1, y1 = plan.bounds
        box = (np.floor(x0) - 1, np.floor(y0) - 1, np.ceil(x1) + 1, np.ceil(y1) + 1)
        seen, res = lidar(rasters, box)
        if seen is None:
            print(f"{p['id']:24s} outside the surveys")
            continue
        ours = from_above(S.main, at, box)
        E, N = np.meshgrid(box[0] + (np.arange(ours.shape[1]) + 0.5) * RES, box[3] - (np.arange(ours.shape[0]) + 0.5) * RES)
        inner = shapely.contains_xy(plan.buffer(-1.0), E, N) & np.isfinite(ours) & np.isfinite(seen)
        if not inner.any():
            print(f"{p['id']:24s} nothing to compare")
            continue
        s = (ours - (seen - ZERO))[inner]
        d = np.abs(s)
        print(f"{p['id']:24s} median {np.median(d):5.2f}  p90 {np.percentile(d, 90):6.2f}  middle offset {np.median(s):+6.2f} m  ({res:g} m survey){'   ' + NEW[p['id']] if p['id'] in NEW else ''}", flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    windows = args.pop(args.index("--windows") + 1) if "--windows" in args else None
    only = {a for a in args if a != "--windows"}
    rasters = surveys(windows)
    for area, (_, _, sheets) in AREAS.items():
        if not only or area in only:
            for row in sheets:
                compare(draw(*row), (row[1], row[2]), rasters)
