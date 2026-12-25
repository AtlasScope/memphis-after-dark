"""Strings of small lamps: holiday displays that are announced for this winter, and the lamps above lower Beale Street.

    python pipeline/festive.py

Where a display hangs, when it burns and what colour it has come from the announcements named in GROUPS. How the strings run
is reconstructed: along the parapets that the 2017 lidar measured and down the fronts below them. src/world/Festive.ts knows
the dates and hours.

festive.bin, gzip: "LMPF", groups u32; per group id u8, colour u8, twinkle u8, size u8 (cm), candela f32, origin 3 x f32
(east, height, north), count u32, then count x 3 x i16 in 2 cm steps from that origin.
"""
import argparse
import struct
from pathlib import Path

import duckdb
import numpy as np
import pyproj
import shapely

from common import GAUGE_ZERO, LOCAL_CRS, OUT, RAW, gz
from roads.source import Raster, load as load_osm

# id: 0 South Main Lights (downtownmemphis.com: Main Street between G. E. Patterson and Butler, 4 pm to midnight)
#     1 lamps above Beale Street between Main and Front, permanent (downtownmemphis.com, projects)
#     2 the downtown tree at Peabody Place and Main (downtownmemphis.com)
#     3 blue lights along the driveway of Graceland (graceland.com)
#     4 star on top of the tree
WARM, COOL, BLUE, RED, GREEN, GOLD = range(6)
TREE = (506.5, -441.8, 9.0)  # height assumed


def along(line, step, start=0.0):
    s = np.arange(start, line.length, step)
    return shapely.get_coordinates(shapely.line_interpolate_point(line, s))


def fronts(osm):
    """Strings on the houses of South Main Street."""
    box = shapely.box(20, -1356, 175, -1172)
    t = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True)
    (x0, x1), (y0, y1) = t.transform([20, 175], [-1356, -1172])
    rows = duckdb.sql(f"select geometry from '{RAW}/overture/building.parquet' where bbox.xmin < {x1} and bbox.xmax > {x0} and bbox.ymin < {y1} and bbox.ymax > {y0}").fetchall()
    back = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    houses = [shapely.transform(shapely.from_wkb(bytes(r[0])), lambda p: np.stack(back.transform(p[:, 0], p[:, 1]), 1)) for r in rows]
    street = shapely.union_all([r["g"] for r in osm["roads"] if r["tags"].get("name") == "South Main Street" and r["g"].intersects(box)])
    roof, floor = Raster("lidar/r0_dsm_050.tif"), Raster("lidar/r0_dtm_050.tif")
    out = []
    for g in shapely.get_parts(np.array(houses, dtype=object)):
        ring = shapely.get_coordinates(shapely.geometry.polygon.orient(g).exterior)
        for a, b in zip(ring[:-1], ring[1:]):
            d = b - a
            length = np.hypot(*d)
            if length < 3:
                continue
            d /= length
            normal = np.array([d[1], -d[0]])  # outwards, the ring runs counter-clockwise
            m = (a + b) / 2
            q = shapely.get_coordinates(shapely.line_interpolate_point(street, shapely.line_locate_point(street, shapely.points(*m))))[0]
            to = q - m
            far = np.hypot(*to)
            if far > 27 or far < 4 or normal @ to / far < 0.85 or not box.contains(shapely.points(*m)):
                continue
            s = np.arange(0.2, length - 0.1, 0.42)
            edge = a + d * s[:, None]
            tops = np.stack([roof(*(edge - normal * r).T) for r in (0.7, 1.2, 1.7)])
            ground = np.nanmedian(floor(*(edge + normal * 2.5).T))
            top = np.nanmedian(tops, 0)
            h = np.nanmedian(top) - ground
            if not np.isfinite(h) or not 3.2 < h < 30:
                continue
            y = np.full(len(s), ground + h - 0.25 - GAUGE_ZERO)
            hang = edge + normal * 0.18
            out.append(np.c_[hang, y])
            # Curtains of light below the parapet, longer on taller houses, never down to the shop windows.
            for k in np.arange(0.5, length - 0.3, 1.25):
                drop = min(h - 3.6, 4.6) * (0.72 + 0.28 * np.sin(k * 2.1) ** 2)
                z = np.arange(0.4, drop, 0.42)
                if len(z):
                    p = a + d * k + normal * 0.18
                    out.append(np.c_[np.broadcast_to(p, (len(z), 2)), y[0] - z])
    return np.concatenate(out)


def lower_beale(osm):
    """Lamps strung to and fro across the street beside the Orpheum."""
    line = shapely.line_merge(shapely.union_all([r["g"] for r in osm["roads"] if r["tags"].get("name") == "Beale Street" and r["g"].intersects(shapely.box(352, -520, 470, -484))]))
    a, b = (shapely.line_locate_point(line, shapely.points(*p)) for p in ((362, -485), (463, -518)))
    s = np.arange(min(a, b), max(a, b), 7.0)
    p = shapely.get_coordinates(shapely.line_interpolate_point(line, s))
    d = np.gradient(p, axis=0)
    d /= np.hypot(*d.T)[:, None]
    side = np.stack([-d[:, 1], d[:, 0]], 1) * (np.where(np.arange(len(s)) % 2, 1, -1) * 8.2)[:, None]
    ends = p + side
    ground = Raster("lidar/r0_dtm_050.tif")(*p.T) - GAUGE_ZERO
    out = []
    for i in range(len(s) - 1):
        n = int(np.hypot(*(ends[i + 1] - ends[i])) / 0.62)
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        xy = ends[i] + (ends[i + 1] - ends[i]) * t
        out.append(np.c_[xy, ground[i] + (ground[i + 1] - ground[i]) * t + 6.9 - 3.4 * t * (1 - t)])
    return np.concatenate(out)


def tree():
    e, n, h = TREE
    y = float(Raster("ground/r0_1m.tif")(np.array([e]), np.array([n]))[0]) - GAUGE_ZERO
    k = 900
    t = (np.arange(k) + 0.5) / k
    up = 1 - np.sqrt(1 - t * 0.985)  # evenly over the cone
    r = 0.27 * h * (1 - up)
    a = np.arange(k) * 2.399963
    return np.c_[e + r * np.cos(a), n + r * np.sin(a), y + 0.7 + up * (h - 0.7)], [e, n, y + h + 0.25]


def driveway(osm):
    out = []
    ground = Raster("ground/r1_4m.tif")
    for r in osm["roads"]:
        c = r["g"].bounds
        if r["tags"].get("highway") == "service" and r["tags"].get("access") == "private" and c[0] > 3180 and c[2] < 3372 and c[1] > -11030 and c[3] < -10930:
            for side in (-2.6, 2.6):
                p = along(shapely.offset_curve(r["g"], side), 1.6)
                out.append(np.c_[p, ground(*p.T) - GAUGE_ZERO + 0.35])
    return np.concatenate(out)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", default=str(OUT / "light"))
    o = a.parse_args()
    osm = load_osm()
    leaves, star = tree()
    groups = [
        (0, WARM, 0, 3, 0.45, fronts(osm)),
        (1, WARM, 0, 5, 3.2, lower_beale(osm)),
        (2, WARM, 1, 3, 0.7, leaves[::4]),
        (2, RED, 1, 3, 0.35, leaves[1::4]),
        (2, GREEN, 1, 3, 0.6, leaves[2::4]),
        (2, BLUE, 1, 3, 0.3, leaves[3::4]),
        (4, GOLD, 0, 22, 45.0, np.array([star])),
        (3, BLUE, 0, 4, 1.1, driveway(osm)),
    ]
    raw = b"LMPF" + struct.pack("<I", len(groups))
    for i, colour, twinkle, size, cd, p in groups:
        p = p[np.isfinite(p).all(1)]
        c = np.round((p.min(0) + p.max(0)) / 2)
        q = np.round((p - c) * 50).astype(np.int64)
        assert np.abs(q).max() < 32767
        raw += struct.pack("<4Bf3fI", i, colour, twinkle, size, cd, c[0], c[2], c[1], len(p)) + q[:, [0, 2, 1]].astype("<i2").tobytes()
        print(i, len(p), "lamps around", c, "height", p[:, 2].min().round(1), p[:, 2].max().round(1))
    f = Path(o.out) / "festive.bin"
    f.write_bytes(gz(raw))
    print(f.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
