"""Compares the finished models with the 2017 lidar from above, building by building.

    python pipeline/models/north/check.py [group ...]

Both are laid on the same half-metre grid; the table gives the median and the 90th percentile of the difference in metres
over each building's outline, drawn in by a metre because walls and parapets fall between cells. What was built after 2017
is marked: there the survey shows what stood on the plot before.
"""
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build import GROUPS, draw  # noqa: E402
from measure import RES, raster  # noqa: E402

NEW = set("""sj-office-tower sj-clinic-tower sj-dominos sj-inspiration4 sj-arc2 sj-garage-4 sj-yard sj-gmp sj-tamer-west
chicken-uptown mb-health mi-landing""".split())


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


def compare(S, at):
    for p in S.places:
        plan = shapely.Polygon(p["ring"]).buffer(0)
        x0, y0, x1, y1 = plan.bounds
        box = (np.floor(x0) - 1, np.floor(y0) - 1, np.ceil(x1) + 1, np.ceil(y1) + 1)
        ours = from_above(S.main, at, box)
        lidar = raster("r0_dsm_050.tif", box) - 56.092
        E, N = np.meshgrid(box[0] + (np.arange(ours.shape[1]) + 0.5) * RES, box[3] - (np.arange(ours.shape[0]) + 0.5) * RES)
        inner = shapely.contains_xy(plan.buffer(-1.0), E, N) & np.isfinite(ours) & np.isfinite(lidar)
        if not inner.any():
            print(f"{p['id']:20s} outside the survey")
            continue
        d = np.abs(ours - lidar)[inner]
        s = (ours - lidar)[inner]
        print(f"{p['id']:20s} median {np.median(d):5.2f}  p90 {np.percentile(d, 90):6.2f}  mean offset {np.mean(s):+6.2f} m{'   (new since 2017)' if p['id'] in NEW else ''}", flush=True)


if __name__ == "__main__":
    for key, (_, _, _, sheets) in GROUPS.items():
        if len(sys.argv) < 2 or key in sys.argv[1:]:
            for row in sheets:
                compare(draw(*row), (row[1], row[2]))
