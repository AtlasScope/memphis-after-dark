"""The river: how high it stands along its course, where it reaches at each stage, how it runs, and the still waters around it.

    python pipeline/river.py [course] [reach] [flow] [lakes]

Input:  overture/wide_water.parquet, overture/water.parquet, river/{river_miles.geojson, currents_r1_20m.tif, bed.tif,
        river_works.geojson, stage_flow.json, water_reflectance_sentinel2.json}, ground/{r0_1m, r1_4m, r2_30m}.tif
Output: water/river.json, water/shore_{core,near,far}.webp, water/flow.webp, water/lakes.bin

The shore maps answer one question for every spot below the highest flood on record: at what stage does the river first
get here? Levees make that much later than the height of the ground suggests. It is found by letting water rise out of the
channel one step at a time over the lidar surface.
"""
import json
import struct
import sys

import duckdb
import numba
import numpy as np
import pyproj
import rasterio
import shapely
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from shapely.ops import linemerge

from common import GAUGE_ZERO, LOCAL_CRS, OUT, RAW, gz
from ground import read

FOOT = 0.3048
MILE = 1609.344
GAUGE_MILE = 734.4
FALL = 0.51 * FOOT  # metres per river mile (measured between gauges)
LOW, STEP, LEVELS = -25.0, 0.05, 900  # reach is worked out in 5 cm steps from -25 m to +20 m
OUT_W = OUT / "water"


def local(g):
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    return shapely.transform(g, lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1))


def layer(name, where="true"):
    q = duckdb.sql(f"select name, class, wkb from '{RAW}/overture/{name}.parquet' where {where}").fetchnumpy()
    return list(q["name"]), list(q["class"]), local(shapely.from_wkb(np.array([bytes(v) for v in q["wkb"]], dtype=object)))


def course():
    """Points along the Mississippi with the height of its surface above the surface at the gauge."""
    _, _, lines = layer("wide_water", "name = 'Mississippi River' and class = 'river'")
    line = linemerge([g for g in lines if g.geom_type == "LineString"])
    if line.geom_type != "LineString":
        line = max(line.geoms, key=lambda g: g.length)
    marks = json.loads((RAW / "river/river_miles.geojson").read_text())["features"]
    p = local(shapely.points([f["geometry"]["coordinates"] for f in marks]))
    mile = np.array([f["properties"]["mile"] for f in marks], float)
    near = shapely.distance(line, p) < 900
    at = shapely.line_locate_point(line, p[near])
    o = np.argsort(at)
    at, mile = at[o], mile[near][o]
    s = np.arange(0, line.length, 500)
    sign = np.sign(np.polyfit(at, mile, 1)[0])
    m = np.interp(s, at, mile)
    m = np.where(s < at[0], mile[0] - sign * (at[0] - s) / MILE, np.where(s > at[-1], mile[-1] + sign * (s - at[-1]) / MILE, m))
    xy = shapely.get_coordinates(shapely.line_interpolate_point(line, s))
    k = (np.abs(xy) < 47000).all(1)
    return np.column_stack([xy[k], (m[k] - GAUGE_MILE) * FALL])


def lift(c, e, n):
    """Height of the river surface at a place relative to the gauge: inverse-distance blend along the course."""
    d, i = cKDTree(c[:, :2]).query(np.column_stack([np.ravel(e), np.ravel(n)]), k=12)
    w = 1 / (d + 60.0) ** 4
    return ((c[i, 2] * w).sum(1) / w.sum(1)).reshape(np.shape(e))


@numba.njit(cache=True)
def rise(level, seed):
    """Lets water rise from the seeds; returns for each cell the step at which it is first reached."""
    h, w = level.shape
    n = h * w
    lv = level.ravel()
    out = np.full(n, LEVELS, np.int16)
    head = np.full(LEVELS + 1, -1, np.int32)
    link = np.full(n, -1, np.int32)
    for i in range(n):
        if seed.ravel()[i] and lv[i] < LEVELS:
            out[i] = lv[i]
            link[i] = head[lv[i]]
            head[lv[i]] = i
    for step in range(LEVELS):
        while head[step] >= 0:
            i = head[step]
            head[step] = link[i]
            y, x = i // w, i % w
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if (dy or dx) and 0 <= yy < h and 0 <= xx < w:
                        j = yy * w + xx
                        if out[j] == LEVELS and lv[j] < LEVELS:
                            r = lv[j] if lv[j] > step else step
                            out[j] = r
                            link[j] = head[r]
                            head[r] = j
    return out.reshape(h, w)


def grid(bounds, res):
    e = bounds[0] + (np.arange(int((bounds[2] - bounds[0]) / res)) + 0.5) * res
    n = bounds[3] - (np.arange(int((bounds[3] - bounds[1]) / res)) + 0.5) * res
    return np.meshgrid(e.astype(np.float32), n.astype(np.float32))


def coarse_lift(c, bounds, shape):
    e, n = grid(bounds, (bounds[2] - bounds[0]) / 128)
    small = lift(c, e, n)
    y, x = np.mgrid[0 : shape[0], 0 : shape[1]].astype(np.float32)
    return map_coordinates(small, [(y + 0.5) * small.shape[0] / shape[0] - 0.5, (x + 0.5) * small.shape[1] / shape[1] - 0.5], order=1, mode="nearest").astype(np.float32)


def river_mask(bounds, shape, res):
    _, _, g = layer("wide_water", "class = 'river'")
    g = [p for p in g if p.geom_type in ("Polygon", "MultiPolygon") and p.area > 2e5]
    return rasterize([(p, 1) for p in g], shape, transform=from_origin(bounds[0], bounds[3], res, res), dtype="uint8") > 0


SIZE = 2048  # pixels along each side of a shore map
CORE = (-4346.0, -4596.0, 3846.0, 3596.0)  # downtown and its riverfront


def reach(c, src, b, cell, name, wider=None):
    """Writes one shore map and returns the arrival steps on the working grid, rows from the north."""
    n = int(round((b[2] - b[0]) / cell))
    def ground(how):
        a = read(src, b, (n, n), how=how)
        # The survey of downtown ends a little inside its map: the coarser one of the city goes on from there.
        return a if wider is None else np.where(np.isnan(a), read("ground/r1_4m.tif", b, (n, n), how=Resampling.bilinear), a)

    crest = ground(Resampling.max if cell <= 10 else Resampling.average)
    if cell <= 10:  # keep narrow channels open: only ridges count at their full height
        mean = ground(Resampling.average)
        smooth = gaussian_filter(np.nan_to_num(mean, nan=GAUGE_ZERO + 40), 40 / cell)
        crest = np.where(mean > smooth + 0.4, crest, mean)
    rel = np.nan_to_num(crest, nan=GAUGE_ZERO + 60) - GAUGE_ZERO - coarse_lift(c, b, (n, n))
    level = np.clip(np.ceil((rel - LOW) / STEP), 0, LEVELS).astype(np.int16)
    seed = river_mask(b, (n, n), cell) & (rel < -5)
    if wider is not None:  # water also comes in over the edges of the window
        first, wb, wcell = wider
        e, v = grid(b, cell)
        rim = np.zeros((n, n), bool)
        rim[[0, -1]] = rim[:, [0, -1]] = True
        there = first[((wb[3] - v[rim]) / wcell).astype(int), ((e[rim] - wb[0]) / wcell).astype(int)]
        level[rim] = np.maximum(level[rim], there)
        seed |= rim & (level < LEVELS)
    first = rise(level, seed)
    held = (first > level + 8) | ((first == LEVELS) & (level < LEVELS))
    print(name, "protected below 15 m: %.1f km2" % ((held & (rel < 15)).sum() * cell * cell / 1e6), "seeds", int(seed.sum()))
    value = np.where((first >= LEVELS) | (rel > 16), 17.0, first * STEP + LOW)
    k = n // SIZE
    value = value[: SIZE * k, : SIZE * k].reshape(SIZE, k, SIZE, k).mean((1, 3))
    code = np.clip(np.round((value + 8) * 10.2), 0, 255).astype(np.uint8)[::-1]  # row 0 is south
    save(code, f"shore_{name}.webp", lossless=False, quality=88)
    return first, b, cell


def turbulence(b, res):
    """Where the surface breaks up: over shallow bars, along shear lines and in the wash below the wing dikes."""
    size = (int((b[3] - b[1]) / res), int((b[2] - b[0]) / res))
    with rasterio.open(RAW / "river/currents_r1_20m.tif") as d:
        e = read("river/currents_r1_20m.tif", b, size, band=9, how=Resampling.bilinear) / 1000
        n = read("river/currents_r1_20m.tif", b, size, band=10, how=Resampling.bilinear) / 1000
        assert "stage 11 ft" in d.descriptions[8]
    wet = np.isfinite(e)
    e, n = np.nan_to_num(e), np.nan_to_num(n)
    depth = 11 * FOOT + GAUGE_ZERO - read("river/bed.tif", b, size, how=Resampling.bilinear)
    depth = np.nan_to_num(depth, nan=6.0)
    speed = np.hypot(e, n)
    gy, gx = np.gradient(gaussian_filter(speed, 1), res)
    shear = np.hypot(gx, gy)
    works = json.loads((RAW / "river/river_works.geojson").read_text())["features"]
    dikes = [local(shapely.from_geojson(json.dumps(f["geometry"]))) for f in works if "groyne" in str(f["properties"].get("kind")).lower()]
    print("dikes", len(dikes))
    tr = from_origin(b[0], b[3], res, res)
    src = rasterize([(g.buffer(res * 0.8), 1) for g in dikes], size, transform=tr, dtype="uint8").astype(np.float32) * wet if dikes else np.zeros(size, np.float32)
    plume = src.copy()
    y, x = np.mgrid[0 : size[0], 0 : size[1]].astype(np.float32)
    dirx, diry = e / np.maximum(speed, 0.05), -n / np.maximum(speed, 0.05)
    for _ in range(36):
        plume = np.maximum(src, 0.94 * map_coordinates(plume, [y - diry, x - dirx], order=1, mode="nearest"))
    t = shear * 90 + 0.55 * np.exp(-np.maximum(depth, 0) / 1.6) * np.minimum(speed, 1.2) + 0.75 * plume * np.minimum(speed / 1.0, 1)
    return (np.clip(gaussian_filter(np.where(wet, t, 0), 0.7), 0, 1) * 255).astype(np.uint8)[::-1]


def save(img, name, lossless=True, quality=90):
    OUT_W.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img).save(OUT_W / name, lossless=lossless, quality=100 if lossless else quality, method=6, exact=True)
    print(name, img.shape, (OUT_W / name).stat().st_size)


def do_reach(c):
    wide = (-20480.0, -20480.0, 20480.0, 20480.0)
    near = reach(c, "ground/r1_4m.tif", wide, 10.0, "near")
    reach(c, "ground/r0_1m.tif", CORE, 2.0, "core", near)
    reach(c, "ground/r2_30m.tif", (-40960.0, -40960.0, 40960.0, 40960.0), 40.0, "far")


FLOW_RECT = (-17000.0, -15600.0, 3600.0, 13600.0)
FLOW_STAGES = {0: 5, 32: 15}  # stage in feet: first band


def do_flow():
    layers = []
    with rasterio.open(RAW / "river/currents_r1_20m.tif") as d:
        for ft, band in FLOW_STAGES.items():
            assert f"stage {ft} ft" in d.descriptions[band - 1], d.descriptions[band - 1]
            pair = [d.read(k).astype(np.float32) for k in (band, band + 1)]
            # The model runs away in a few cells at its outer edge.
            bad = (pair[0] == d.nodata) | (np.hypot(*pair) > 3200)
            for a in pair:
                i = distance_transform_edt(bad, return_distances=False, return_indices=True)
                layers.append(gaussian_filter(np.where(bad, a[tuple(i)] * 0.35, a), 0.8) / 1000)
    v = np.stack(layers, -1)
    print("fastest %.2f m/s" % np.abs(v).max())
    img = np.clip(np.round(128 + v / 4 * 127), 0, 255).astype(np.uint8)[::-1]
    broken = turbulence(FLOW_RECT, 20.0)
    # Two opaque pictures rather than one with alpha: easier on decoders. Deep water covers the dikes, so less of the high river breaks.
    pair = np.concatenate([np.dstack([img[..., 0:2], broken]), np.dstack([img[..., 2:4], broken // 2])], 0)
    save(pair, "flow.webp")


def do_course(c):
    f = json.loads((RAW / "river/stage_flow.json").read_text())
    k = np.arange(0, len(c), 3)
    out = dict(
        gaugeMile=GAUGE_MILE,
        course=[[round(float(v), 1) for v in c[i, :2]] + [round(float(c[i, 2]), 3)] for i in k],
        flow=dict(rect=FLOW_RECT, stages=list(FLOW_STAGES)),
        core=CORE,
        discharge=f["fits"]["discharge_cfs"],
        velocity=f["fits"]["mean_velocity_ft_s"],
        # Colour of the water itself, linear reflectance by stage in feet (Sentinel-2 medians, skylight taken off).
        colour=[[-8, 0.033, 0.042, 0.024], [0, 0.051, 0.052, 0.037], [10, 0.086, 0.071, 0.044], [20, 0.088, 0.073, 0.046], [32, 0.118, 0.092, 0.052]],
        harbour=[0.030, 0.042, 0.026],
    )
    OUT_W.mkdir(parents=True, exist_ok=True)
    (OUT_W / "river.json").write_text(json.dumps(out, separators=(",", ":")))
    print("river.json", (OUT_W / "river.json").stat().st_size, "course points", len(k), "from %.2f to %.2f m" % (c[:, 2].min(), c[:, 2].max()))


def do_lakes(c):
    import mapbox_earcut

    _, _, rivers = layer("wide_water", "class = 'river'")
    river = shapely.union_all([shapely.make_valid(g) for g in rivers if g.geom_type != "LineString" and g.area > 2e5])
    found = []
    con = duckdb.connect()
    con.execute("LOAD spatial")
    near = con.execute(
        f"select ST_AsWKB(geometry) g from '{RAW}/overture/water.parquet' where ST_GeometryType(geometry) in ('POLYGON','MULTIPOLYGON') "
        "and class in ('water','pond','lake','oxbow','reservoir','basin','lagoon')"
    ).fetchnumpy()["g"]
    near = local(shapely.from_wkb(np.array([bytes(v) for v in near], dtype=object)))
    _, _, wide = layer("wide_water", "class in ('water','lake','oxbow','reservoir')")
    box = shapely.box(-25000, -20000, 26000, 20000)
    found += [(g, 1.5) for g in near if g.area > 1800]
    found += [(g, 8.0) for g in wide if g.geom_type in ("Polygon", "MultiPolygon") and g.area > 60000 and not g.intersects(box)]
    raws = [rasterio.open(p) for p in sorted((RAW / "lidar").glob("r1_dtm*.tif"))[:1]] + [rasterio.open(RAW / "lidar/r2_dtm_30m.tif")]
    pos, tri, base = [], [], 0
    count = 0
    for g, tol in found:
        g = shapely.make_valid(g).difference(river)
        for p in shapely.get_parts(g):
            if p.geom_type != "Polygon" or p.area < 1800:
                continue
            inner = p.buffer(-3) if p.area < 20000 else p.buffer(-12)
            q = shapely.get_coordinates(inner.representative_point() if not inner.is_empty else p.representative_point())
            e0, n0, e1, n1 = p.bounds
            pts = np.column_stack([np.linspace(e0, e1, 15).repeat(15), np.tile(np.linspace(n0, n1, 15), 15)])
            pts = np.vstack([q, pts[shapely.contains_xy(inner if not inner.is_empty else p, pts[:, 0], pts[:, 1])]])
            level = None
            for d in raws:
                v = np.array([x[0] for x in d.sample(pts)])
                v = v[(v > 0) & (v < 300)]
                if len(v):
                    level = float(np.percentile(v, 30)) - GAUGE_ZERO
                    break
            if level is None:
                continue
            p = p.simplify(tol)
            rings = [np.asarray(r.coords)[:-1] for r in [p.exterior, *[i for i in p.interiors if shapely.Polygon(i).area > 150]]]
            if len(rings[0]) < 3:
                continue
            v = np.concatenate(rings).astype(np.float64)
            t = mapbox_earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
            a = v[t]
            area = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])
            t = np.where((area > 0)[:, None], t, t[:, ::-1])
            pos.append(np.column_stack([v[:, 0], np.full(len(v), level), v[:, 1]]))
            tri.append(t + base)
            base += len(v)
            count += 1
    pos = np.concatenate(pos).astype(np.float32)
    tri = np.concatenate(tri).astype(np.uint32)
    data = gz(struct.pack("<III", 0x4B414C4D, len(pos), tri.size) + pos.tobytes() + tri.tobytes())
    (OUT_W / "lakes.bin").write_bytes(data)
    print("lakes", count, "vertices", len(pos), "triangles", len(tri), "bytes", len(data))


if __name__ == "__main__":
    want = sys.argv[1:] or ["course", "reach", "flow", "lakes"]
    c = course()
    if "course" in want:
        do_course(c)
    if "reach" in want:
        do_reach(c)
    if "flow" in want:
        do_flow()
    if "lakes" in want:
        do_lakes(c)
