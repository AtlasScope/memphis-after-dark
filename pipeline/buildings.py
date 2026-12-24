"""Turns footprints, structure records and lidar heights into building tiles.

    python pipeline/buildings.py

First version: Overture footprints and heights with attributes from the National Structure Inventory.
"""
import collections
import json
import sys

import duckdb
import numpy as np
import pyproj
import rasterio
import shapely
from scipy.spatial import cKDTree

from building_format import *  # noqa: F403
from building_format import encode_tile
from common import GAUGE_ZERO, LOCAL_CRS, OUT, RAW, ROOT_MIN, fresh_dir, tile_size, write_index

BRICK = [(132, 76, 58), (146, 88, 66), (120, 66, 52), (158, 104, 80), (112, 70, 58), (164, 120, 92)]
PALE = [(206, 200, 188), (190, 184, 170), (214, 210, 202), (178, 172, 160), (196, 188, 168)]
SIDING = [(214, 212, 204), (198, 200, 196), (186, 192, 190), (208, 200, 180), (150, 158, 160), (196, 180, 150), (120, 128, 128), (222, 220, 214)]
METAL = [(176, 178, 176), (196, 194, 186), (150, 156, 160), (204, 202, 196), (168, 160, 146)]


def read_footprints():
    c = duckdb.connect()
    c.execute("INSTALL spatial; LOAD spatial;")
    q = f"""select id, height, num_floors, subtype, class, roof_shape, names.primary as name, ST_AsWKB(geometry) g
            from '{RAW}/overture/building.parquet' where coalesce(is_underground,false)=false"""
    r = c.execute(q).to_arrow_table()
    geo = shapely.from_wkb(np.array(r["g"].to_pylist(), dtype=object))
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    geo = shapely.transform(geo, lambda p: np.stack(t.transform(p[:, 0], p[:, 1]), 1))
    return r, geo


def pick(options, h):
    return options[int(h * 9973) % len(options)]


def attributes(area, h, sub, cls, occ, stories, year, btype, r):
    """Chooses proportions, materials and habits from what the records say about a building."""
    occ = occ or ""
    f = dict(style=HOUSE, use=USE["house"], color=pick(SIDING, r), trim=(214, 210, 200), floor=3.0, bay=3.1, win=(0.34, 0.48), ground=0, flags=0)
    home = sub == "residential" or occ.startswith("RES1") or occ.startswith("RES2") or (not occ and not sub and area < 330)
    if cls in ("garage", "shed", "carport", "roof") or (area < 45 and not occ):
        f.update(style=BLANK, use=USE["garage"])
        return f, "small"
    if home and area < 620 and h < 12 and not occ.startswith("RES3"):
        brick = btype == "M" or r < 0.55
        f.update(color=pick(BRICK, r * 7 % 1) if brick else pick(SIDING, r * 3 % 1), trim=(72, 60, 54) if brick else (226, 224, 216))
        return f, "house"
    if occ.startswith("RES3") or cls in ("apartments", "dormitory") or sub == "residential":
        new = year > 1995
        f.update(style=FLATS if new else MASONRY, use=USE["flats"], color=pick(PALE if new and r < 0.5 else BRICK, r * 5 % 1), floor=3.0, bay=3.4, win=(0.42, 0.55))
        return f, "house" if h < 10 and area < 1200 else "flat"
    if cls in ("parking", "garages") or occ == "COM10":
        f.update(style=GARAGE, use=USE["garage"], color=(172, 168, 160), floor=3.1, bay=8.5, win=(0.93, 0.5))
        return f, "flat"
    if occ.startswith("IND") or occ == "COM2" or cls in ("warehouse", "industrial", "hangar", "manufacture") or sub == "industrial" or (area > 4000 and h < 14):
        old = year < 1955 and r < 0.6
        f.update(style=SHED, use=USE["warehouse"], color=pick(BRICK if old else METAL, r * 5 % 1), floor=6.0, bay=6.0, win=(0.6, 0.4), ground=1, trim=(120, 118, 112))
        return f, "flat"
    if occ == "REL1" or cls in ("church", "cathedral", "chapel") or sub == "religious":
        f.update(style=MASONRY, use=USE["church"], color=pick(BRICK, r), floor=5.0, bay=4.0, win=(0.25, 0.62))
        return f, "house" if area < 1200 else "flat"
    if occ.startswith("EDU") or cls in ("school", "university", "college") or sub == "education":
        f.update(style=RIBBON if year > 1950 else MASONRY, use=USE["school"], color=pick(BRICK, r), floor=3.9, bay=3.0, win=(0.62, 0.5), flags=1)
        return f, "flat"
    if occ == "COM6" or cls == "hospital" or sub == "medical":
        f.update(style=RIBBON, use=USE["hospital"], color=pick(PALE, r), floor=4.1, bay=3.2, win=(0.7, 0.45), ground=2)
        return f, "flat"
    if occ == "RES4" or cls == "hotel":
        f.update(style=MASONRY, use=USE["hotel"], color=pick(PALE, r), floor=3.0, bay=3.7, win=(0.5, 0.55), ground=2)
        return f, "flat"
    if occ.startswith("GOV") or sub == "civic":
        f.update(style=FRAME, use=USE["civic"], color=pick(PALE, r), floor=4.0, bay=3.2, win=(0.5, 0.55), ground=2, flags=1)
        return f, "flat"
    if occ in ("COM4", "COM5", "COM7") or cls == "office":
        st = MASONRY if year < 1948 else FRAME if year < 1968 else RIBBON if r < 0.5 else CURTAIN
        f.update(style=st, use=USE["office"], color=pick(BRICK if st == MASONRY and r < 0.5 else PALE, r * 3 % 1), floor=3.8, bay=2.6, win={MASONRY: (0.46, 0.55), FRAME: (0.62, 0.6), RIBBON: (1.0, 0.48), CURTAIN: (0.95, 0.72)}[st], ground=2, flags=1)
        return f, "flat"
    # Shops, restaurants and everything unlabelled.
    f.update(style=MASONRY, use=USE["retail"], color=pick(BRICK if r < 0.6 else PALE, r * 3 % 1), floor=3.9, bay=2.9, win=(0.42, 0.55), ground=1, flags=1)
    if h > 24:
        f["use"] = USE["office"]
    return f, "flat"


def clean_ring(ring, ccw):
    p = np.asarray(ring.coords)[:-1]
    a = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return p if (a > 0) == ccw else p[::-1]


def rectangle(poly):
    r = np.asarray(shapely.minimum_rotated_rectangle(poly).exterior.coords)[:4]
    e1, e2 = r[1] - r[0], r[2] - r[1]
    l1, l2 = np.hypot(*e1), np.hypot(*e2)
    c = r.mean(0)
    if l1 >= l2:
        return c, l1 / 2, l2 / 2, np.arctan2(e1[1], e1[0])
    return c, l2 / 2, l1 / 2, np.arctan2(e2[1], e2[0])


def main():
    radius = float(sys.argv[sys.argv.index("--radius") + 1]) if "--radius" in sys.argv else 1e9
    tab, geo = read_footprints()
    n = len(geo)
    height = np.array([np.nan if v is None else v for v in tab["height"].to_pylist()], float)
    floors = np.array([0 if v is None else v for v in tab["num_floors"].to_pylist()], int)
    sub, cls = tab["subtype"].to_pylist(), tab["class"].to_pylist()
    cen = shapely.get_coordinates(shapely.centroid(geo))
    area = shapely.area(geo)
    # Structure inventory: nearest record inside about a building's width.
    c = duckdb.connect()
    s = c.execute(f"select x, y, occtype, num_story, med_yr_blt, bldgtype from '{RAW}/structures/nsi2022.parquet'").fetchnumpy()
    t = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
    sx, sy = t.transform(s["x"], s["y"])
    d, near = cKDTree(np.stack([sx, sy], 1)).query(cen, distance_upper_bound=60)
    hit = d < np.maximum(8, np.sqrt(area) * 0.7)
    dem = rasterio.open(RAW / "dem/aws_r1_8m.tif")
    ground = dem.read(1)
    inv = ~dem.transform
    cx, cy = inv * (cen[:, 0], cen[:, 1])
    ix, iy = np.clip(cx.astype(int), 0, dem.width - 1), np.clip(cy.astype(int), 0, dem.height - 1)
    base = ground[iy, ix] - GAUGE_ZERO
    tiles, far = collections.defaultdict(list), collections.defaultdict(list)
    kinds = collections.Counter()
    for i in range(n):
        g = geo[i]
        if g.geom_type == "MultiPolygon":
            g = max(g.geoms, key=lambda p: p.area)
        if area[i] < 12 or max(abs(cen[i])) > radius:
            continue
        r = (i * 0.6180339887) % 1
        has = hit[i]
        occ = s["occtype"][near[i]] if has else None
        stories = float(s["num_story"][near[i]]) if has else 0
        year = int(s["med_yr_blt"][near[i]]) if has else 1965
        btype = s["bldgtype"][near[i]] if has else None
        h = height[i]
        if not np.isfinite(h):
            h = floors[i] * 3.3 + 1 if floors[i] else stories * 3.4 + 0.8 if stories else (3.4 if area[i] < 60 else 5.2 if area[i] < 500 else 7.5)
        f, form = attributes(area[i], h, sub[i], cls[i], occ, stories, year, btype, r)
        kinds[f["style"]] += 1
        g = g.simplify(0.35)
        if g.is_empty or g.geom_type != "Polygon":
            continue
        b = float(base[i])
        rings = [clean_ring(g.exterior, True)] + [clean_ring(q, False) for q in g.interiors if shapely.Polygon(q).area > 12]
        rec = dict(f, base=b, polys=[], roofs=[])
        if form == "house":
            c0, hl, hw, ang = rectangle(g)
            eave = max(2.6, min(h * 0.62, h - 1.0))
            ridge = eave + min(hw * 0.55, 4.2)
            rec["top"] = b + eave
            rec["polys"] = [dict(rings=rings, z0=b - 0.8, z1=b + eave, flags=0 if g.area / (4 * hl * hw) > 0.6 else POLY_ROOF)]
            rec["roofs"] = [dict(c=c0, hl=hl - 0.1, hw=hw - 0.1, angle=ang, eave=b + eave, ridge=b + ridge, type=HIP if r < 0.5 else GABLE, hip=min(1.0, hw / hl))]
        else:
            rec["top"] = b + h
            rec["polys"] = [dict(rings=rings, z0=b - 1.5, z1=b + h, flags=POLY_ROOF | (POLY_PARAPET if area[i] > 120 and f["style"] != SHED else 0))]
        size = h * np.sqrt(area[i])
        q6 = tile_size(6)
        rec["cell"] = (int((cen[i, 0] - ROOT_MIN) // q6) & 3) | (int((cen[i, 1] - ROOT_MIN) // q6) & 3) << 2
        for level, store, ok in ((6, tiles, True), (4, far, h > 13 or area[i] > 1800)):
            if ok:
                q = tile_size(level)
                store[(int((cen[i, 0] - ROOT_MIN) // q), int((cen[i, 1] - ROOT_MIN) // q))].append((size, rec))
    total = {"near": 0, "far": 0}
    with fresh_dir(OUT / "buildings") as out:
        idx = {}
        for name, level, store in (("near", 6, tiles), ("far", 4, far)):
            (out / name).mkdir()
            for (x, y), items in store.items():
                items.sort(key=lambda v: -v[0])
                data = encode_tile([v[1] for v in items], level, x, y, name)
                total[name] += len(data)
                (out / name / f"{x}_{y}.bin").write_bytes(data)
            write_index(out / "tmp.json", {level: set(store)})
            idx[name] = json.loads((out / "tmp.json").read_text())
        (out / "tmp.json").unlink()
        (out / "index.json").write_text(json.dumps(idx, separators=(",", ":")))
    print(dict(kinds), {k: (len(v), round(total[k] / 1e6, 2)) for k, v in (("near", tiles), ("far", far))})


if __name__ == "__main__":
    main()
