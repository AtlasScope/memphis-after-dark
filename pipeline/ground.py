"""Merges lidar ground, the surveyed river bed and coarser elevation into the rasters the terrain is cut from.

    python pipeline/ground.py [r0] [r1] [r2] [sites]

Input:  lidar/r0_terrain_bed_100.tif, lidar/r0_dtm_050.tif + r0_flags_050.tif, lidar/r1_dtm_2m.tif, lidar/r2_dtm_30m.tif,
        river/bed.tif, overture/water.parquet, colossus/site_ground_100.tif (pipeline/models/colossus/heights.py)
Output: ground/r0_1m.tif, ground/r1_4m.tif, ground/r2_30m.tif, ground/site_{one,two}_1m.tif under MAD_RAW, NAVD88 metres.

Lidar stops at the water surface. Below it the bed comes from the Corps of Engineers' soundings, so that the
banks, bars and wing dikes appear and vanish at the right stage. Still waters without soundings are lowered a
little, which lets a separate water surface lie on top.
"""
import sys

import duckdb
import numpy as np
import rasterio
import shapely
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import reproject
from rasterio.windows import Window, from_bounds
from scipy.ndimage import distance_transform_edt, gaussian_filter

from common import GAUGE_ZERO, LOCAL_CRS, RAW
from ground_detail.shape import reshape
from models.riverfront.ground_plan import settle
from roads.earthworks import renew

STILL_DEPTH = 1.2
# Banks above this height, metres NAVD88, were never part of the river bed's survey: a bed below them is a mistake.
BANK_TOP = GAUGE_ZERO + 3.6


def read(path, bounds, shape, band=1, how=Resampling.average):
    """A window of a raster on a new grid, NaN where it holds nothing."""
    with rasterio.open(RAW / path) as d:
        res = (bounds[2] - bounds[0]) / shape[1]
        if how == Resampling.nearest or d.nodata is None:
            a = d.read(band, window=from_bounds(*bounds, d.transform), out_shape=shape, resampling=how, boundless=True, fill_value=d.nodata or 0, masked=False)
            return np.where(a == d.nodata, np.nan, a.astype(np.float32)) if d.nodata is not None else a.astype(np.float32)
        a = np.empty(shape, np.float32)
        warp = {"num_threads": 2, "src_nodata": d.nodata, "dst_nodata": np.nan}
        reproject(rasterio.band(d, band), a, dst_transform=from_origin(bounds[0], bounds[3], res, res), dst_crs=d.crs, resampling=how, init_dest_nodata=True, **warp)
    a[(a < -500) | (a > 3000)] = np.nan
    return a


def water_polygons():
    """Water bodies of the city from the detailed layer, and of the wider surroundings from the coarse one."""
    import pyproj

    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    c = duckdb.connect()
    c.execute("LOAD spatial")
    near = c.execute(
        f"select class, ST_AsWKB(geometry) g from '{RAW}/overture/water.parquet' "
        "where ST_GeometryType(geometry) in ('POLYGON','MULTIPOLYGON') and class <> 'swimming_pool'"
    ).fetchnumpy()
    wide = c.execute(f"select class, wkb g from '{RAW}/overture/wide_water.parquet'").fetchnumpy()
    kinds, geo, seen = [], [], set()
    for q in (wide, near):
        for k, w in zip(q["class"], q["g"]):
            g = shapely.from_wkb(bytes(w))
            if g.geom_type not in ("Polygon", "MultiPolygon"):
                continue
            key = (round(g.bounds[0], 5), round(g.bounds[1], 5), round(g.area * 1e8))
            if key not in seen:
                seen.add(key)
                kinds.append(k)
                geo.append(shapely.make_valid(shapely.transform(g, lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1))))
    return kinds, geo


def create(name, bounds, shape, res):
    out = RAW / "ground"
    out.mkdir(exist_ok=True)
    return rasterio.open(
        out / (name + ".new"), "w", driver="GTiff", width=shape[1], height=shape[0], count=1, dtype="float32", crs=LOCAL_CRS,
        transform=from_origin(bounds[0], bounds[3], res, res), tiled=True, blockxsize=512, blockysize=512, compress="deflate", predictor=3, zlevel=4, nodata=np.nan,
    )


def finish(d, name):
    """Adds overviews, then swaps the finished raster in."""
    d.close()
    tmp = RAW / "ground" / (name + ".new")
    with rasterio.open(tmp, "r+") as f:
        f.build_overviews([2, 4, 8, 16], Resampling.average)
        a = f.read(1, out_shape=(f.height // 16, f.width // 16), resampling=Resampling.nearest)
    tmp.replace(RAW / "ground" / name)
    print(name, "%.1f to %.1f m above gauge zero" % (np.nanmin(a) - GAUGE_ZERO, np.nanmax(a) - GAUGE_ZERO))


def sink(ground, wet, bed, res, reach):
    """Replaces the water surface with the bed, easing in over `reach` metres at the shore."""
    has = ~np.isnan(bed)
    inside = distance_transform_edt(wet).astype(np.float32) * res
    k = np.clip(inside / reach, 0, 1)
    deep = np.where(has, np.minimum(bed, ground), ground - np.minimum(inside * 0.12, STILL_DEPTH))
    out = np.where(wet, ground * (1 - k) + deep * k, ground)
    # A dry bank next to the water may have been surveyed at a lower stage by the bathymetry's lidar.
    dry = ~wet & has & (bed < ground - 0.4) & (ground < BANK_TOP)
    near = distance_transform_edt(~wet).astype(np.float32) * res
    ease = np.clip(1 - near / (reach * 3), 0, 1)
    return np.where(dry, ground + (bed - ground) * ease, out)


def r0():
    """Downtown: land and river bed come merged from the lidar work. Ponds without soundings are sunk a little."""
    b, res = (-3500, -4500, 3000, 3500), 1.0
    shape = (int((b[3] - b[1]) / res), int((b[2] - b[0]) / res))
    z = read("lidar/r0_terrain_bed_100.tif", b, shape)
    wet = read("lidar/r0_flags_050.tif", b, shape, how=Resampling.nearest).astype(np.uint8) & 1 == 1
    wet &= np.abs(z - read("lidar/r0_dtm_050.tif", b, shape)) < 0.05
    z -= np.minimum(distance_transform_edt(wet).astype(np.float32) * res * 0.12, STILL_DEPTH)
    renew(z, b[0], b[3], res, GAUGE_ZERO)  # streets below railways, and what was rebuilt since the lidar was flown
    z = reshape(z, b[0] + np.arange(shape[1]) + 0.5, b[3] - np.arange(shape[0]) - 0.5)  # and the river parks
    z = settle(z, b[0] + np.arange(shape[1]) + 0.5, b[3] - np.arange(shape[0]) - 0.5)  # and what the new museum dug away
    d = create("r0_1m.tif", b, shape, res)
    d.update_tags(parks="reshaped")
    d.write(z.astype(np.float32), 1)
    finish(d, "r0_1m.tif")


def graded(z, b, res, ease=40.0):
    """Lays the pads and basins of the Colossus sites, built since the lidar was flown, over the ground. Their windows fade out at the edge."""
    f = RAW / "colossus/site_ground_100.tif"
    if not f.exists():
        return
    with rasterio.open(f) as d:
        w, s, e, n = d.bounds
    if b[0] >= e or b[2] <= w or b[1] >= n or b[3] <= s:
        return
    a = read("colossus/site_ground_100.tif", b, z.shape)
    has = np.isfinite(a)
    if has.any():
        k = np.clip(distance_transform_edt(np.pad(has, 1))[1:-1, 1:-1] * res / ease, 0, 1)
        z += np.where(has, (np.nan_to_num(a) - z) * k, 0).astype(z.dtype)


# The two campuses of Colossus: west, south, east, north
SITES = {"one": (-9340, -9980, -8330, -8540), "two": (1200, -18660, 2860, -15880)}


def sites():
    """The same ground at 1 m. At its edge it is the coarser ground around it."""
    for name, b in SITES.items():
        shape = (b[3] - b[1], b[2] - b[0])
        z = read("ground/r1_4m.tif", b, shape, how=Resampling.bilinear)
        graded(z, b, 1.0)
        d = create(f"site_{name}_1m.tif", b, shape, 1.0)
        d.write(z.astype(np.float32), 1)
        finish(d, f"site_{name}_1m.tif")


def r1():
    fine = sorted((RAW / "lidar").glob("r1_dtm*.tif"))

    def ground(b, shape):
        a = read(f"lidar/{fine[0].name}", b, shape) if fine else read("dem/aws_r1_8m.raw.tif", b, shape, how=Resampling.bilinear)
        if np.isnan(a).any():
            a = np.where(np.isnan(a), read("lidar/r2_dtm_30m.tif", b, shape, how=Resampling.cubic), a)
        return a

    carve("r1_4m.tif", (-20480, -20480, 25600, 20480), 4.0, ground, 12.0)


def r2():
    carve("r2_30m.tif", (-46080, -46080, 46080, 46080), 30.0, lambda b, shape: read("lidar/r2_dtm_30m.tif", b, shape, how=Resampling.bilinear), 40.0)


def carve(name, whole, res, ground, reach, block=2048, pad=96):
    """Works through the area in overlapping blocks, so that it needs little memory."""
    kinds, polys = water_polygons()
    river = [g for k, g in zip(kinds, polys) if k == "river" and g.area > 2e5]
    main = shapely.union_all(river).buffer(60)
    river += [g for k, g in zip(kinds, polys) if k in ("water", "lake", "oxbow", "reservoir") and 6e4 < g.area < 1.2e7 and g.intersects(main)]
    print("part of the river:", [(k, round(g.area / 1e6, 2)) for k, g in zip(kinds, polys) if k != "river" and 6e4 < g.area < 1.2e7 and g.intersects(main)])
    still = [g for k, g in zip(kinds, polys) if k != "river" and g.area > 2500 and not g.intersects(main)]
    trees = shapely.STRtree(river), shapely.STRtree(still)
    size = int((whole[3] - whole[1]) / res), int((whole[2] - whole[0]) / res)
    out = create(name, whole, size, res)
    for y0 in range(0, size[0], block):
        for x0 in range(0, size[1], block):
            h, w = min(block, size[0] - y0), min(block, size[1] - x0)
            b = (whole[0] + (x0 - pad) * res, whole[3] - (y0 + h + pad) * res, whole[0] + (x0 + w + pad) * res, whole[3] - (y0 - pad) * res)
            shape = (h + 2 * pad, w + 2 * pad)
            tr = from_origin(b[0], b[3], res, res)

            def mask(tree, items):
                near = [items[i] for i in tree.query(shapely.box(*b))]
                return rasterize([(g, 1) for g in near], shape, transform=tr, dtype="uint8") > 0 if near else np.zeros(shape, bool)

            z = ground(b, shape)
            wet_river = mask(trees[0], river)
            wet_still = mask(trees[1], still) & ~wet_river
            if wet_river.any():
                bed = read("river/bed.tif", b, shape, how=Resampling.bilinear if res < 10 else Resampling.average)
                # Upstream and downstream of the survey, give the river a plain trough. A tributary above the reach of
                # the Mississippi's backwater keeps to its own level.
                inside = distance_transform_edt(wet_river).astype(np.float32) * res
                own = np.clip((z - GAUGE_ZERO - 7.0) / 3.0, 0, 1)
                trough = (GAUGE_ZERO + 1.0 - np.minimum(inside * 0.09, 12)) * (1 - own) + (z - np.minimum(inside * 0.12, STILL_DEPTH)) * own
                bed = np.where(wet_river & np.isnan(bed), trough, bed)
                z = sink(z, wet_river, bed, res, reach)
                edge = np.abs(gaussian_filter(wet_river.astype(np.float32), 1.5) - 0.5) < 0.45
                z = np.where(edge, gaussian_filter(np.nan_to_num(z, nan=GAUGE_ZERO), 0.8), z)
            if wet_still.any():
                z = sink(z, wet_still, np.full(shape, np.nan, np.float32), res, reach)
            renew(z, b[0], b[3], res, GAUGE_ZERO)
            graded(z, b, res)
            out.write(z[pad:-pad, pad:-pad].astype(np.float32), 1, window=Window(x0, y0, w, h))
    finish(out, name)


if __name__ == "__main__":
    want = sys.argv[1:] or ["r0", "r1", "r2", "sites"]
    for w in want:
        {"r0": r0, "r1": r1, "r2": r2, "sites": sites}[w]()
