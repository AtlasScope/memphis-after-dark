"""What lies below the bridges: ground heights and the roads, paths and rails that columns have to keep clear of."""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import GAUGE_ZERO, LOCAL_CRS, RAW  # noqa: E402

AREA = (-4400.0, -2700.0, 1500.0, 1300.0)  # east, north


class Ground:
    """Scene heights of the ground. Reads only the windows around the bridges."""

    def __init__(self):
        import rasterio
        from rasterio.windows import from_bounds

        self.grids = []
        for name in ("r0_1m.tif", "r1_4m.tif"):
            path = RAW / "ground" / name
            if not path.exists():
                continue
            with rasterio.open(path) as f:
                b = f.bounds
                box = (max(AREA[0], b.left), max(AREA[1], b.bottom), min(AREA[2], b.right), min(AREA[3], b.top))
                a = f.read(1, window=from_bounds(*box, f.transform)).astype(np.float32)
                self.grids.append((a, box[0], box[3], abs(f.transform.a)))

    def __call__(self, x, z):
        n = -z
        for a, x0, y1, s in self.grids:
            c, r = (x - x0) / s - 0.5, (y1 - n) / s - 0.5
            if 1 <= r < a.shape[0] - 2 and 1 <= c < a.shape[1] - 2:
                i, j = int(r), int(c)
                fr, fc = r - i, c - j
                q = a[i:i + 2, j:j + 2]
                v = float(q[0, 0] * (1 - fr) * (1 - fc) + q[0, 1] * (1 - fr) * fc + q[1, 0] * fr * (1 - fc) + q[1, 1] * fr * fc)
                if v > -100:
                    return v - GAUGE_ZERO
        return 10.0

    def many(self, x, z):
        """The same for arrays, to the nearest cell."""
        out = np.full(len(x), np.nan)
        for a, x0, y1, s in self.grids:
            c, r = np.floor((x - x0) / s).astype(int), np.floor((y1 + z) / s).astype(int)
            ok = np.isnan(out) & (r >= 0) & (c >= 0) & (r < a.shape[0]) & (c < a.shape[1])
            v = a[r[ok], c[ok]]
            out[np.flatnonzero(ok)[v > -100]] = v[v > -100] - GAUGE_ZERO
        return np.where(np.isnan(out), 10.0, out)


WIDTH = {"motorway": 5.6, "motorway_link": 3.4, "trunk": 5.5, "primary": 5.5, "secondary": 5, "tertiary": 4.2, "residential": 3.8, "unclassified": 3.8, "service": 3, "footway": 1.5, "cycleway": 2, "path": 1.5, "pedestrian": 2.5}


@lru_cache(maxsize=1)
def ways():
    """Half width and line (east, north) of everything on the ground near the bridges, without the bridges' own ways."""
    import duckdb
    import pyproj
    import shapely

    from .extents import OSM

    own = {i for v in OSM.values() for i in v}
    to = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    lo, hi = to.transform(*AREA[:2], direction="INVERSE"), to.transform(*AREA[2:], direction="INVERSE")
    db = duckdb.connect()
    db.execute("LOAD spatial")
    out = []
    for kind in ("roads", "rail"):
        rows = db.execute(f"select id, type, tags, ST_AsWKB(geometry) from '{RAW}/osm/osm_{kind}.parquet' where xmax>{lo[0]} and xmin<{hi[0]} and ymax>{lo[1]} and ymin<{hi[1]}").fetchall()
        for wid, _, tags, geo in rows:
            tags = dict(tags)
            if wid in own or tags.get("bridge") not in (None, "no") or tags.get("tunnel") not in (None, "no"):
                continue
            g = shapely.transform(shapely.from_wkb(bytes(geo)), lambda p: np.stack(to.transform(p[:, 0], p[:, 1]), 1))
            half = 2.2 if kind == "rail" else WIDTH.get(tags.get("highway"), 2.5)
            lanes = tags.get("lanes")
            if kind == "roads" and lanes and lanes.isdigit():
                half = max(half, int(lanes) * 1.8)
            out.append((half, g))
    tree = shapely.STRtree([g for _, g in out])
    return out, tree


def clear_of_roads(x, z, margin):
    import shapely

    out, tree = ways()
    p = shapely.Point(x, -z)
    near = tree.query(p.buffer(22))
    return all(out[i][1].distance(p) > out[i][0] + margin for i in near)
