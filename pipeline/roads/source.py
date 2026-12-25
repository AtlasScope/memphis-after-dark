"""OpenStreetMap tables in the local frame. Parsing takes half a minute, so the result is cached."""
import os
import pickle
from pathlib import Path

import numpy as np
import shapely

from common import LOCAL_CRS, RAW

from .changes import rebuilt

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
        return rebuilt(pickle.loads(cache.read_bytes()))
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


MAINS = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link", "tertiary", "tertiary_link"}


BLOCK = 5120.0


def tables(names=("roads", "rail", "lines", "points", "areas"), chunk=15000):
    """Streams the tables of the whole city in chunks: (name, records in the local frame)."""
    import duckdb
    import pyproj

    db = duckdb.connect()
    db.execute("SET memory_limit='500MB'")
    db.execute("LOAD spatial")
    project = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    for name in names:
        ways = name in ("roads", "rail")
        cur = db.execute(f"select id, type, tags, ST_AsWKB(geometry){', nodes' if ways else ''} from '{RAW}/osm/osm_{name}.parquet'")
        while rows := cur.fetchmany(chunk):
            geo = shapely.from_wkb(np.array([bytes(r[3]) for r in rows], dtype=object))
            geo = shapely.transform(geo, lambda p: np.stack(project.transform(p[:, 0], p[:, 1]), 1) + SHIFT)
            yield name, [dict(id=r[0], type=r[1], tags=dict(r[2]), g=g, nodes=r[4] if ways else None) for r, g in zip(rows, geo)]


def blocks(margin=600):
    """Cuts the city once into squares, so that later steps need little memory. Returns their numbers (column, row)."""
    folder = WORK / "blocks"
    nx, ny = int((CITY[2] - CITY[0]) // BLOCK), int((CITY[3] - CITY[1]) // BLOCK)
    if not (folder / "done").exists():
        import shutil

        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        control = lambda t: t.get("highway") in ("traffic_signals", "stop", "give_way", "motorway_junction") or t.get("railway") in ("level_crossing", "tram_level_crossing", "tram_stop", "switch", "buffer_stop")
        main = dict(roads=[], rail=[], points=[])
        for name, rows in tables():
            b = shapely.bounds(np.array([r["g"] for r in rows], dtype=object))
            lo = np.floor((b[:, :2] - margin - np.array(CITY[:2])) / BLOCK).astype(int)
            hi = np.floor((b[:, 2:] + margin - np.array(CITY[:2])) / BLOCK).astype(int)
            part = {}
            for r, (i0, j0), (i1, j1) in zip(rows, lo, hi):
                for i in range(max(i0, 0), min(i1, nx - 1) + 1):
                    for j in range(max(j0, 0), min(j1, ny - 1) + 1):
                        part.setdefault((i, j), []).append(r)
            for (i, j), v in part.items():
                with open(folder / f"{i}_{j}.pkl", "ab") as f:
                    pickle.dump((name, v), f, protocol=4)
            if name == "roads":
                main["roads"] += [w for w in rows if w["tags"].get("highway") in MAINS]
            elif name == "rail":
                main["rail"] += [w for w in rows if w["tags"].get("railway") in ("rail", "tram", "light_rail")]
            elif name == "points":
                main["points"] += [p for p in rows if control(p["tags"])]
        (folder / "mains.pkl").write_bytes(pickle.dumps(main, protocol=4))
        (folder / "done").touch()
    return [(i, j) for i in range(nx) for j in range(ny)]


def block(i, j):
    """Everything on the map within 600 m of one square."""
    out = dict(roads=[], rail=[], lines=[], points=[], areas=[], relations=[])
    path = WORK / "blocks" / f"{i}_{j}.pkl"
    if path.exists():
        with open(path, "rb") as f:
            while True:
                try:
                    name, rows = pickle.load(f)
                except EOFError:
                    break
                out[name] += rows
    return rebuilt(out)


def mains():
    """Main roads, all tracks and everything that controls traffic, for the whole city."""
    blocks()
    return rebuilt(pickle.loads((WORK / "blocks" / "mains.pkl").read_bytes()))


def density(cell=100.0):
    """Buildings per hectare around every 100 m cell of the city."""

    def make():
        import duckdb
        import pyproj
        from scipy.ndimage import uniform_filter

        db = duckdb.connect()
        db.execute("SET memory_limit='1GB'")
        db.execute("LOAD spatial")
        v = db.execute(f"select ST_X(ST_Centroid(geometry)) x, ST_Y(ST_Centroid(geometry)) y from '{RAW}/overture/building.parquet'").fetchnumpy()
        e, n = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True).transform(v["x"], v["y"])
        w, h = int((CITY[2] - CITY[0]) / cell), int((CITY[3] - CITY[1]) / cell)
        c = np.histogram2d(n, e, bins=(h, w), range=((CITY[1], CITY[3]), (CITY[0], CITY[2])))[0]
        return uniform_filter(c.astype(np.float32), 3)

    return stage("density", make)


def stage(name, build, fresh=False):
    """Result of one build step, kept on disk so that later steps can be repeated alone."""
    path = WORK / f"{name}.pkl"
    if path.exists() and not fresh:
        return pickle.loads(path.read_bytes())
    out = build()
    path.write_bytes(pickle.dumps(out, protocol=4))
    return out


def snapshot(names=("lidar/r0_dtm_050.tif", "lidar/r0_dsm_050.tif", "lidar/r0_intensity_050.tif", "lidar/r0_deck_050.tif")):
    """Copies the survey layers, so that a long measurement never reads a file that is being replaced."""
    import shutil

    for n in names:
        to = WORK / "snapshot" / n
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(RAW / n, to.with_suffix(".part"))
        to.with_suffix(".part").replace(to)


def raster(name):
    copy = WORK / "snapshot" / name
    return copy if copy.exists() else RAW / name


class Raster:
    """Bilinear samples of a big raster, read in blocks as they are needed. Several bands come back as the last axis."""

    def __init__(self, name, band=1, keep=24, block=512, fix=None):
        import rasterio

        self.d, self.fix = rasterio.open(raster(name)), fix
        self.many = not isinstance(band, int)
        self.band, self.keep, self.n = list(band) if self.many else [band], keep, block
        self.x0, self.y1, self.r = self.d.bounds.left, self.d.bounds.top, self.d.res[0]
        self.bytes = self.d.dtypes[0] == "uint8"
        self.blocks = {}

    def block(self, i, j):
        from rasterio.windows import Window

        k = (i, j)
        if k in self.blocks:
            self.blocks[k] = self.blocks.pop(k)
            return self.blocks[k]
        n = self.n
        w, h = min(n + 1, self.d.width - j * n), min(n + 1, self.d.height - i * n)
        a = self.d.read(self.band, window=Window(j * n, i * n, w, h))
        if not self.bytes:
            a = a.astype(np.float32)
            a[a < -9000] = np.nan
            if self.fix:
                self.fix(a[0], self.x0 + j * n * self.r, self.y1 - i * n * self.r, self.r)
        if a.shape[1:] != (n + 1, n + 1):
            b = np.full((len(a), n + 1, n + 1), 0 if self.bytes else np.nan, a.dtype)
            b[:, :h, :w] = a
            a = b
        a = np.moveaxis(a, 0, -1).copy()
        self.blocks[k] = a
        if len(self.blocks) > self.keep:
            self.blocks.pop(next(iter(self.blocks)))
        return a

    def __call__(self, x, y, nearest=False):
        x, y = np.broadcast_arrays(np.asarray(x, np.float64), np.asarray(y, np.float64))
        shape = x.shape
        c, r = (x.ravel() - self.x0) / self.r - 0.5, (self.y1 - y.ravel()) / self.r - 0.5
        if nearest:
            c, r = np.round(c), np.round(r)
        out = np.full((len(c), len(self.band)), np.nan, np.float32)
        # the rim of the outermost pixels counts as well, or streets that end exactly there would have no height
        w, h = self.d.width - 1, self.d.height - 1
        ok = np.flatnonzero((c > -1.5) & (r > -1.5) & (c < w + 1.5) & (r < h + 1.5))
        c, r = np.clip(c[ok], 0, w), np.clip(r[ok], 0, h)
        ci, ri = c.astype(np.int64), r.astype(np.int64)
        fc, fr = (c - ci).astype(np.float32), (r - ri).astype(np.float32)
        key = (ri // self.n) * 100000 + ci // self.n
        order = np.argsort(key, kind="stable")
        cuts = np.flatnonzero(np.diff(key[order])) + 1
        for m in np.split(order, cuts):
            if not len(m):
                continue
            i, j = int(key[m[0]] // 100000), int(key[m[0]] % 100000)
            out[ok[m]] = lerp(self.block(i, j), ri[m] - i * self.n, ci[m] - j * self.n, fr[m], fc[m])
        return out.reshape(*shape, len(self.band)) if self.many else out[:, 0].reshape(shape)


def lerp(a, r, c, fr, fc):
    """Between the four pixels around each place."""
    fr, fc = fr[:, None], fc[:, None]
    p, q = a[r, c].astype(np.float32), a[r, c + 1].astype(np.float32)
    s, t = a[r + 1, c].astype(np.float32), a[r + 1, c + 1].astype(np.float32)
    # a missing neighbour of no weight must not spoil an exact hit
    p, q = np.where(fc == 1, q, p), np.where(fc == 0, p, q)
    s, t = np.where(fc == 1, t, s), np.where(fc == 0, s, t)
    top, low = p * (1 - fc) + q * fc, s * (1 - fc) + t * fc
    low = np.where(fr == 0, top, low)
    return top * (1 - fr) + low * fr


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
