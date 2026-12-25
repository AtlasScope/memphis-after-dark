"""Measures every storage tank and steel bin of the area once and writes tanks.json, which the models are built from.

    MAD_RAW=... python pipeline/models/industry/measure.py

Place and radius come from OpenStreetMap (ODbL), moved by the 0.65 m east and 0.55 m south that match it to the laser survey.
Heights are the 2017 laser survey's: the rim as the 70th percentile just inside the shell, the crown in the middle. The colour of
the roof is that of the 1.2 m aerial picture of June 2025. Rows are [east, north, radius, wall, rise of the roof, [r, g, b]];
wall 0 means the tank is younger than the survey or the laser went through it, and the site decides.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import rasterio
import shapely
from rasterio.windows import from_bounds

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent.parent)]

from common import RAW, to_local  # noqa: E402

KINDS = {"storage_tank", "silo", "gasometer", "tank", "digester"}


def outlines():
    """Read in small batches: the building file alone would take a gigabyte at once."""
    for name in ("osm_areas", "osm_buildings"):
        for t in pq.ParquetFile(RAW / f"osm/{name}.parquet").iter_batches(8000, columns=["tags", "geometry"]):
            for tags, g in zip(t["tags"].to_pylist(), t["geometry"]):
                if any(k in str(tags) for k in KINDS):
                    tags = json.loads(tags) if isinstance(tags, str) else dict(tags)
                    if tags.get("man_made") in KINDS or tags.get("building") in KINDS:
                        yield shapely.from_wkb(g.as_py())


def main():
    dsm, dtm = (rasterio.open(RAW / f"lidar/r1_{k}_2m.tif") for k in ("dsm", "dtm"))
    air = rasterio.open(RAW / "imagery/r1_2025_120.tif")
    rows, seen = [], set()
    for g in outlines():
        ring = np.array(shapely.convex_hull(g).exterior.coords)
        e, n = to_local(ring[:, 0], ring[:, 1])
        q = shapely.Polygon(np.stack([e + 0.65, n - 0.55], 1))
        x, y, r = q.centroid.x, q.centroid.y, float(np.sqrt(q.area / np.pi))
        b = dsm.bounds
        if r < 1.5 or (round(x), round(y)) in seen or not (b.left + 60 < x < b.right - 60 and b.bottom + 60 < y < b.top - 60):
            continue
        seen.add((round(x), round(y)))
        w = from_bounds(x - r - 14, y - r - 14, x + r + 14, y + r + 14, dsm.transform).round_offsets().round_lengths()
        t = dsm.window_transform(w)
        z, land = (d.read(1, window=w).astype(float) for d in (dsm, dtm))
        jj, ii = np.mgrid[0 : z.shape[0], 0 : z.shape[1]]
        d = np.hypot(t.c + (ii + 0.5) * 2 - x, t.f - (jj + 0.5) * 2 - y)
        base = np.nanpercentile(land[d > r + 2], 30)
        ring, mid = (d < r - 0.5) & (d > r - 3.6), d < max(1.6, r * 0.25)
        rim = np.nanpercentile(z[ring if ring.any() else d < r + 1], 70) - base
        crown = np.nanmedian(z[mid if mid.any() else d < 2]) - base
        try:
            c = air.read([1, 2, 3], window=from_bounds(x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6, air.transform))
            rgb = [int(np.median(k)) for k in c]
        except (ValueError, rasterio.errors.RasterioError):
            rgb = [200, 200, 198]
        ok = rim > 3
        rows.append([round(x, 1), round(y, 1), round(r, 1), round(float(rim), 1) if ok else 0, round(float(np.clip(crown - rim, 0, r * 0.6)), 1) if ok else 0, rgb])
    rows.sort(key=lambda v: (v[0], v[1]))
    (HERE / "tanks.json").write_text("[\n" + ",\n".join(json.dumps(v) for v in rows) + "\n]\n")
    print(len(rows), "tanks")


if __name__ == "__main__":
    main()
