"""What the ground is made of around downtown, for detail finer than the aerial photo.

Writes public/data/ground/surface.webp: one material code per 2 m cell (lossless, in all three channels),
row 0 in the north, and surface.json with the covered rectangle.

Codes: 0 let the photo decide, 1 lawn, 2 rough grass, 3 leaf litter, 4 tilled soil, 5 river sand, 6 river mud,
7 riprap, 8 cobblestones, 9 asphalt, 10 concrete, 11 gravel and ballast, 12 pavers.
"""

import json
from pathlib import Path

import duckdb
import numpy as np
import shapely
from affine import Affine
from PIL import Image
from rasterio.features import rasterize
from scipy import ndimage

from common import GAUGE_ZERO, OUT, RAW, to_local
from ground import read, water_polygons
from ground_detail.planting import onto

W, S, E, N = -3500, -4500, 3000, 3500
CELL = 2
SHAPE = ((N - S) // CELL, (E - W) // CELL)
GRID = Affine(CELL, 0, W, 0, -CELL, N)

LAWN, ROUGH, LITTER, SOIL, SAND, MUD, RIPRAP, COBBLE, ASPHALT, CONCRETE, GRAVEL, PAVERS = range(1, 13)

# Later entries paint over earlier ones.
RULES = [
    ("landuse", ("farmland",), SOIL),
    ("landuse", ("meadow", "brownfield"), ROUGH),
    ("natural", ("grassland", "wetland"), ROUGH),
    ("landuse", ("industrial",), 0),
    ("landuse", ("railway",), GRAVEL),
    ("natural", ("wood", "scrub", "shrubbery"), LITTER),
    ("landuse", ("forest",), LITTER),
    ("leisure", ("park", "garden", "dog_park", "pitch"), LAWN),
    ("landuse", ("grass", "cemetery", "recreation_ground", "flowerbed"), LAWN),
    ("golf", ("green", "tee", "fairway", "rough"), LAWN),
    ("natural", ("sand", "beach"), SAND),
    ("natural", ("mud",), MUD),
    ("natural", ("shingle", "bare_rock"), RIPRAP),
    ("landuse", ("construction",), SOIL),
    ("amenity", ("parking", "parking_space"), ASPHALT),
    ("leisure", ("track",), ASPHALT),
    ("amenity", ("plaza",), CONCRETE),
    ("surface", ("asphalt",), ASPHALT),
    ("surface", ("concrete", "paved"), CONCRETE),
    ("surface", ("paving_stones", "brick"), PAVERS),
    ("surface", ("gravel", "fine_gravel", "compacted"), GRAVEL),
    ("surface", ("cobblestone", "unhewn_cobblestone", "sett"), COBBLE),
]


def paint(out, shapes, code):
    if len(shapes):
        rasterize(((g, code) for g in shapes), out=out, transform=GRID)


def main():
    corners = to_local(np.array([-90.11, -90.02]), np.array([35.10, 35.19]))
    print("box", np.round(corners, 0).tolist())
    db = duckdb.connect()
    db.execute("LOAD spatial")
    rows = db.execute(
        f"select tags, ST_AsWKB(geometry) from '{RAW}/osm/osm_areas.parquet' where xmin > -90.11 and xmax < -90.02 and ymin > 35.10 and ymax < 35.19"
    ).fetchall()
    tags = [r[0] for r in rows]
    geoms = shapely.transform(shapely.from_wkb([bytes(r[1]) for r in rows]), lambda p: np.column_stack(to_local(p[:, 0], p[:, 1])))

    code = np.zeros(SHAPE, np.uint8)
    bounds = (W, S, E, N)
    ground = read(RAW / "ground/r0_1m.tif", bounds, SHAPE) - GAUGE_ZERO
    veg = read(RAW / "imagery/r0_2025_030.tif", bounds, SHAPE, band=4) / 255
    red = read(RAW / "imagery/r0_2025_030.tif", bounds, SHAPE, band=1) / 255
    ndvi = (veg - red) / np.maximum(veg + red, 0.05)
    for key, values, value in RULES:
        paint(code, [g for t, g in zip(tags, geoms) if t.get(key) in values], value)

    # The river's own ground: whatever the floods reach and nothing grows on.
    river = np.zeros(SHAPE, np.uint8)
    paint(river, [g for k, g in zip(*water_polygons()) if k in ("river", "shoal")], 1)
    near = ndimage.distance_transform_edt(river == 0) * CELL
    bank = (near < 260) & (ground < 11) & (ndvi < 0.12) & np.isin(code, (0, SAND, MUD, ROUGH, LITTER))
    gy, gx = np.gradient(ndimage.gaussian_filter(np.nan_to_num(ground), 1.5), CELL)
    steep = np.hypot(gx, gy)
    code[bank & (steep < 0.10)] = SAND
    code[bank & (steep >= 0.10)] = MUD
    bed = river == 1
    code[bed & np.isin(code, (0, LAWN, ROUGH, LITTER, SOIL))] = SAND

    works = json.load(open(RAW / "river/river_works.geojson"))["features"]
    local = lambda f: shapely.transform(shapely.from_geojson(json.dumps(f["geometry"])), lambda p: np.column_stack(to_local(p[:, 0], p[:, 1])))
    stone = [local(f).buffer(9) for f in works if "groyne" in str(f["properties"].get("kind")).lower()]
    paint(code, stone, RIPRAP)
    faced = np.zeros(SHAPE, np.uint8)
    paint(faced, [local(f).buffer(24) for f in works if f["properties"].get("kind") == "Revetment"], 1)
    code[(faced == 1) & (steep > 0.12) & (ndvi < 0.2) & (code != COBBLE) & (code != ASPHALT)] = RIPRAP
    for t, g in zip(tags, geoms):
        if t.get("surface") in ("cobblestone", "unhewn_cobblestone"):
            paint(code, [g], COBBLE)

    onto(code, GRID)  # the river parks as they were rebuilt since
    # Plazas and yards that models of buildings bring along: outlines with their holes
    for plan in sorted((Path(__file__).parent / "models").glob("*/paved.json")):
        paint(code, [shapely.Polygon(p[0], p[1:]).buffer(0.5) for p in json.loads(plan.read_text())], PAVERS)

    out = OUT / "ground"
    out.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.repeat(code[..., None], 3, axis=2)).save(out / "surface.webp", lossless=True, quality=100, method=6)
    json.dump({"rect": [W, S, E, N], "cell": CELL}, open(out / "surface.json", "w"))
    names = ["photo", "lawn", "rough", "litter", "soil", "sand", "mud", "riprap", "cobble", "asphalt", "concrete", "gravel", "pavers"]
    print({n: round(float((code == i).mean()) * 100, 2) for i, n in enumerate(names)}, (out / "surface.webp").stat().st_size)


if __name__ == "__main__":
    main()
