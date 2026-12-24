"""OpenStreetMap tables in the local frame. Parsing takes half a minute, so the result is cached."""
import os
import pickle
from pathlib import Path

import numpy as np
import shapely

from common import LOCAL_CRS, RAW

WORK = Path(os.environ.get("MAD_WORK", RAW / "work" / "roads"))
CORE = (-3500.0, -4500.0, 3000.0, 3500.0)  # half-metre lidar and 0.3 m picture
CITY = (-20480.0, -20480.0, 25600.0, 20480.0)  # 4 m ground
# OpenStreetMap and Overture follow the satellites' frame, lidar and pictures the plate Memphis stands on.
# Measured on 10,543 buildings (imagery/footprint_shift_r0.json): metres east and north.
SHIFT = np.array([0.65, -0.55])


def load(box=None):
    """{'roads'|'rail'|'lines'|'points'|'areas': [{id, type, tags, g, nodes}], 'relations': [{id, tags}]}, whole or around a box"""
    if box is not None:
        cache = WORK / ("osm_" + "_".join(str(int(v)) for v in box) + ".pkl")
        if not cache.exists():
            cache.write_bytes(pickle.dumps(cut(load(), box), protocol=4))
        return pickle.loads(cache.read_bytes())
    cache = WORK / "osm.pkl"
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    import duckdb
    import pyproj

    db = duckdb.connect()
    db.execute("LOAD spatial")
    project = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    out = {}
    for kind in ("roads", "rail", "lines", "points", "areas"):
        ways = kind in ("roads", "rail")
        rows = db.execute(f"select id, type, tags, ST_AsWKB(geometry){', nodes' if ways else ''} from '{RAW}/osm/osm_{kind}.parquet'").fetchall()
        geo = shapely.from_wkb(np.array([bytes(r[3]) for r in rows], dtype=object))
        geo = shapely.transform(geo, lambda p: np.stack(project.transform(p[:, 0], p[:, 1]), 1) + SHIFT)
        out[kind] = [dict(id=r[0], type=r[1], tags=dict(r[2]), g=g, nodes=r[4] if ways else None) for r, g in zip(rows, geo)]
    out["relations"] = [dict(id=i, tags=dict(t)) for i, t in db.execute(f"select id, tags from '{RAW}/osm/osm_relations.parquet'").fetchall()]
    WORK.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(pickle.dumps(out, protocol=4))
    return out


def cut(osm, box, margin=400):
    """The part of the tables around a box; the whole city takes a gigabyte of memory."""
    a = shapely.box(box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin)
    out = {}
    for kind in ("roads", "rail", "lines", "points", "areas"):
        hit = shapely.intersects(np.array([x["g"] for x in osm[kind]], dtype=object), a)
        out[kind] = [x for x, h in zip(osm[kind], hit) if h]
    out["relations"] = []
    return out


def stage(name, build, fresh=False):
    """Result of one build step, kept on disk so that later steps can be repeated alone."""
    path = WORK / f"{name}.pkl"
    if path.exists() and not fresh:
        return pickle.loads(path.read_bytes())
    out = build()
    path.write_bytes(pickle.dumps(out, protocol=4))
    return out


class Raster:
    """Bilinear samples of a big raster, read in blocks as they are needed."""

    def __init__(self, name, band=1, keep=24, block=512):
        import rasterio

        self.d = rasterio.open(RAW / name)
        self.band, self.keep, self.n = band, keep, block
        self.x0, self.y1, self.r = self.d.bounds.left, self.d.bounds.top, self.d.res[0]
        self.blocks = {}

    def block(self, i, j):
        from rasterio.windows import Window

        k = (i, j)
        if k in self.blocks:
            self.blocks[k] = self.blocks.pop(k)
            return self.blocks[k]
        a = self.d.read(self.band, window=Window(j * self.n, i * self.n, self.n + 1, self.n + 1), boundless=True, fill_value=np.nan if self.d.dtypes[0].startswith("float") else 0).astype(np.float32)
        a[a < -9000] = np.nan
        self.blocks[k] = a
        if len(self.blocks) > self.keep:
            self.blocks.pop(next(iter(self.blocks)))
        return a

    def __call__(self, x, y, nearest=False):
        x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
        c, r = (x - self.x0) / self.r - 0.5, (self.y1 - y) / self.r - 0.5
        if nearest:
            c, r = np.round(c), np.round(r)
        out = np.full(x.shape, np.nan, np.float32)
        ok = (c > -0.5) & (r > -0.5) & (c < self.d.width - 0.5) & (r < self.d.height - 0.5)
        ci, ri = np.clip(np.floor(c), 0, self.d.width - 1), np.clip(np.floor(r), 0, self.d.height - 1)
        ci, ri = np.where(ok, ci, 0).astype(np.int64), np.where(ok, ri, 0).astype(np.int64)
        key = (ri // self.n) * 100000 + ci // self.n
        for k in np.unique(key[ok]):
            m = ok & (key == k)
            i, j = int(k // 100000), int(k % 100000)
            a = self.block(i, j)
            rr, cc = ri[m] - i * self.n, ci[m] - j * self.n
            fr, fc = np.clip(r[m] - ri[m], 0, 1), np.clip(c[m] - ci[m], 0, 1)
            out[m] = (a[rr, cc] * (1 - fc) + a[rr, cc + 1] * fc) * (1 - fr) + (a[rr + 1, cc] * (1 - fc) + a[rr + 1, cc + 1] * fc) * fr
        return out


def buildings(box):
    """Footprints (Overture) that stand today, in local metres."""

    def read():
        import duckdb
        import pyproj

        db = duckdb.connect()
        db.execute("LOAD spatial")
        x = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True)
        (a, c), (b, d) = x.transform([box[0], box[2]], [box[1], box[3]])
        rows = db.execute(
            f"""select b.id, j.presence, b.class, ST_AsWKB(b.geometry) from '{RAW}/overture/building.parquet' b left join '{RAW}/structures/buildings_r1_joined.parquet' j on b.id = j.id
            where coalesce(b.is_underground, false) = false and ST_X(ST_Centroid(b.geometry)) between {a} and {b} and ST_Y(ST_Centroid(b.geometry)) between {c} and {d}"""
        ).fetchall()
        to = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
        geo = shapely.transform(shapely.from_wkb(np.array([bytes(r[3]) for r in rows], dtype=object)), lambda p: np.stack(to.transform(p[:, 0], p[:, 1]), 1) + SHIFT)
        return [(r[0], r[1], r[2], g) for r, g in zip(rows, geo)]

    name = "buildings_" + "_".join(str(int(v)) for v in box)
    return stage(name, read)
