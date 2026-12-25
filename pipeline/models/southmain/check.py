"""Lays the finished buildings over the 2017 survey: python pipeline/models/southmain/check.py [names...]

The model is drawn from above on the grid of the half-metre surface model and compared cell by cell inside every plan, drawn
in by a metre because walls fall between cells. Trees that hang over a roof are left out. What is newer than the survey is
marked: there the survey is the one that is wrong.
"""
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
from numba import njit
from rasterio.windows import from_bounds

sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).resolve().parents[1])]

from common import RAW  # noqa: E402
from southmain.build import build  # noqa: E402
from southmain.site import NAVD  # noqa: E402

CELL = 0.5
SINCE = {"hyatt_centric": "2021", "caption_hyatt": "2022", "landing_residences": "2021", "landing_south": "2021", "mobility_center": "2023", "wiseacre": "2020", "brewery_phase_2": "2019",
         "wash_house": "north end 2018", "the_oliver": "2025", "lofts_266": "south bar 2019", "powerhouse_cinema": "halls 2019", "artspace": "bar 2018", "legacy": "wing 2025", "legacy_terrace": "2025",
         "central_station": "canopies 2019", "dominick_bar": "2018", "m451": "2018", "orpheum_sign": "a sign", "lorraine_sign": "a sign", "man_wall": "a wall", "museum_lofts": "2020",
         "station_platform": "roof 2019", "house-fd34183b": "newer", "house-ee2e2de7": "newer", "house-91a79079": "newer"}


def corners(p):
    """Triangles of the main mesh, (n, 3, 3) in east, north, NAVD88."""
    if not p.b.p:
        return np.zeros((0, 3, 3))
    q = np.concatenate([x[:, :3] for x in p.b.p])
    c, s = np.cos(p.frame.heading), np.sin(p.frame.heading)
    world = np.stack([q[:, 0] * c - q[:, 2] * s + p.frame.c[0], p.frame.c[1] - q[:, 0] * s - q[:, 2] * c, q[:, 1] + p.ground], 1)
    return world[np.concatenate(p.b.i)]


@njit(cache=True)
def from_above(t, x0, y1, rows, cols):
    """Highest point of the triangles over every cell and the triangle it belongs to (-1: none); the first row is the northernmost."""
    z, who = np.full((rows, cols), np.nan), np.full((rows, cols), -1)
    for k in range(len(t)):
        e, n = (t[k, :, 0] - x0) / CELL, (y1 - t[k, :, 1]) / CELL
        area = (e[1] - e[0]) * (n[2] - n[0]) - (e[2] - e[0]) * (n[1] - n[0])
        if abs(area) < 1e-6:
            continue
        for r in range(max(0, int(np.ceil(n.min() - 0.5))), min(rows - 1, int(np.floor(n.max() - 0.5))) + 1):
            for c in range(max(0, int(np.ceil(e.min() - 0.5))), min(cols - 1, int(np.floor(e.max() - 0.5))) + 1):
                x, y = c + 0.5, r + 0.5
                a = ((e[1] - x) * (n[2] - y) - (e[2] - x) * (n[1] - y)) / area
                b = ((e[2] - x) * (n[0] - y) - (e[0] - x) * (n[2] - y)) / area
                if min(a, b, 1 - a - b) < -1e-6:
                    continue
                h = a * t[k, 0, 2] + b * t[k, 1, 2] + (1 - a - b) * t[k, 2, 2]
                if not h <= z[r, c]:
                    z[r, c], who[r, c] = h, k
    return z, who


def survey(name, box):
    with rasterio.open(RAW / "lidar" / f"r0_{name}_050.tif") as f:
        return f.read(1, window=from_bounds(*box, f.transform).round_offsets().round_lengths())


def compare(p):
    """One row per place of a plot: (name, cells, median, 90th percentile, mean offset)."""
    if not p.places:
        return []
    t = corners(p)
    rings = [shapely.Polygon(q["ring"]).buffer(0) for q in p.places]
    x0, y0, x1, y1 = shapely.union_all(rings).bounds
    box = (np.floor(x0) - 2, np.floor(y0) - 2, np.ceil(x1) + 2, np.ceil(y1) + 2)
    seen, kind = survey("dsm", box).astype(float), survey("class", box)
    ours = from_above(t, box[0], box[3], *seen.shape)[0]
    e, n = np.meshgrid(box[0] + (np.arange(seen.shape[1]) + 0.5) * CELL, box[3] - (np.arange(seen.shape[0]) + 0.5) * CELL)
    rows = []
    for q, ring in zip(p.places, rings):
        m = shapely.contains_xy(ring.buffer(-1.0), e, n) & np.isfinite(ours) & (seen > -100) & (kind != 5)
        if m.sum() > 12:
            d = (ours - seen)[m]
            rows.append((q["id"][3:], int(m.sum()), float(np.median(np.abs(d))), float(np.percentile(np.abs(d), 90)), float(np.median(d))))
    return rows


if __name__ == "__main__":
    print(f"model over survey (NAVD88, scene zero at {NAVD} m), metres\n{'':24s}cells  median   p90   offset")
    all_ = []
    for p in build(sys.argv[1:]):
        for name, cells, mid, far, off in compare(p):
            print(f"{name:22s} {cells:6d} {mid:7.2f} {far:6.2f} {off:+7.2f}  {SINCE.get(name, '')}", flush=True)
            if name not in SINCE:
                all_.append((mid, far))
    m = np.array(all_)
    print(f"{len(m)} places as old as the survey: median of the medians {np.median(m[:, 0]):.2f} m, of the 90th percentiles {np.median(m[:, 1]):.2f} m; worst median {m[:, 0].max():.2f} m")
