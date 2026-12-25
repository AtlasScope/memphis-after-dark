"""Cuts aerial imagery into the WebP tile pyramid the app streams.

    python pipeline/ortho_tiles.py [--jobs 2] [--only 8] [--box minE minN maxE maxN]

Sources are 4-band rasters in the local frame, first match wins. `kind`:
  albedo  already corrected surface colour (sRGB) with vegetation amount in band 4
  naip    raw NAIP red, green, blue, near infrared
Tiles are 512 px with a 4 px border on every side so neighbours blend without seams. The vegetation amount travels in the
alpha channel at a half or a quarter of the resolution: stored in full it would weigh more than the picture.
"""
import argparse
import io
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from scipy.ndimage import distance_transform_edt, median_filter, minimum_filter

from common import GAUGE_ZERO, OUT, RAW, TILE_BORDER, TILE_INNER, TILE_PX, linear_to_srgb, publish, srgb_to_linear, tile_bounds, tiles_covering, write_index

# file, kind, coarsest and finest level it is used for
SOURCES = [
    ("colossus/site_albedo_030.tif", "albedo", 5, 9),
    ("imagery/r0_ground_albedo.tif", "albedo", 8, 9),  # up close the trees are models, so the picture shows the ground below them
    ("imagery/r0_albedo.tif", "albedo", 1, 9),
    ("imagery/r1_albedo.tif", "albedo", 1, 9),
    ("imagery/south_albedo.tif", "albedo", 1, 9),  # Southaven, beyond the edge of r1: seen from both sides of Colossus 2
    ("imagery/r2_albedo.tif", "albedo", 1, 9),  # seen beyond level 4 only where a tile reaches past the edge of the finer pictures
    ("imagery/r2.tif", "naip", 1, 4),
]
FADE = 24  # pixels over which a picture gives way to the coarser one at its edge
R0 = (-3500, -4500, 3000, 3500)
DOWNTOWN = (-320, -1920, 2240, 2240)
# Where each level is published: finer pictures only where people get close.
AREAS = {
    9: [DOWNTOWN],
    8: [R0, (-9900, -10500, -7700, -8300), (900, -18900, 3200, -15700)],  # the core and both Colossus campuses
    7: [(-4500, -5800, 4500, 4500), (3400, -13600, 9700, -7300), (-10900, -11500, -6800, -7400), (-1200, -20800, 5600, -14700)],  # with the airport
    6: [(-12200, -18400, 14000, 9000), (-3000, -23300, 7300, -18400)],
    5: [(-16500, -18400, 25800, 11000), (-3000, -23300, 7300, -18400)],
    4: [(-25600, -25600, 30700, 25600)],
    3: [(-41000, -41000, 41000, 41000)],
    2: [(-41000, -41000, 41000, 41000)],
    1: [(-41000, -41000, 41000, 41000)],
}
QUALITY = {9: 68, 8: 64, 7: 58, 6: 52, 5: 54}
WET = -4.2  # metres above gauge zero (-13.8 ft): ground below this has never been dry, the record low is -12.06 ft


def naip_to_albedo(a):
    """Rough surface colour from NAIP counts: remove path radiance, scale to known roof and road reflectance."""
    a = a.astype(np.float32) / 255
    rgb, nir = a[:3], a[3]
    lin = srgb_to_linear(rgb)
    haze = np.array([0.018, 0.024, 0.032], np.float32)[:, None, None]
    alb = np.clip((lin - haze) * np.array([0.60, 0.575, 0.53], np.float32)[:, None, None], 0.004, 0.75)
    ndvi = (nir - rgb[0]) / np.maximum(nir + rgb[0], 0.02)
    veg = np.clip((ndvi - 0.06) / 0.24, 0, 1)
    return np.concatenate([linear_to_srgb(alb), veg[None]], 0)


_open = {}


def source(rel):
    if rel not in _open:
        p = RAW / rel
        _open[rel] = rasterio.open(p) if p.exists() else None
    return _open[rel]


def vegetation(v, level):
    """Five steps, in blocks of 2 px for the fine levels and 4 px for the coarse ones."""
    k = 2 if level >= 8 else 4
    small = v.reshape(TILE_PX // k, k, TILE_PX // k, k).mean((1, 3))
    small = np.round(median_filter(small, 3) * 4) / 4
    return np.kron(small, np.ones((k, k), np.float32))


def under_water(b):
    """Share of a tile that lies below the lowest water the river has had."""
    d = source("ground/r0_1m.tif")
    if d is None or b[0] < d.bounds.left or b[1] < d.bounds.bottom or b[2] > d.bounds.right or b[3] > d.bounds.top:
        return 0.0
    return float((d.read(1, window=from_bounds(*b, d.transform)) < GAUGE_ZERO + WET).mean())


def build(job):
    level, x, y = job
    b = tile_bounds(level, x, y)
    if level >= 8 and under_water(b) > 0.985:
        return level, x, y, 0
    px = (b[2] - b[0]) / TILE_INNER
    m = TILE_BORDER * px
    wb = (b[0] - m, b[1] - m, b[2] + m, b[3] + m)
    img = np.zeros((4, TILE_PX, TILE_PX), np.float32)
    have = np.zeros((TILE_PX, TILE_PX), bool)
    for rel, kind, coarsest, finest in SOURCES:
        if not coarsest <= level <= finest:
            continue
        d = source(rel)
        if d is None:
            continue
        db = d.bounds
        if db.left >= wb[2] or db.right <= wb[0] or db.bottom >= wb[3] or db.top <= wb[1]:
            continue
        shrink = px > d.res[0] * 1.2
        a = d.read([1, 2, 3, 4], window=from_bounds(*wb, d.transform), out_shape=(4, TILE_PX, TILE_PX), resampling=Resampling.average if shrink else Resampling.cubic, boundless=True, fill_value=0)
        # Pixels beside a hole are averages with nothing in them: keep only those well inside the data.
        full = d.read(1, window=from_bounds(*wb, d.transform), out_shape=(TILE_PX, TILE_PX), resampling=Resampling.nearest, boundless=True, fill_value=0) > 0
        ok = (a[:3].max(0) > 0) & (minimum_filter(full, 3) if not full.all() else full)
        a = naip_to_albedo(a) if kind == "naip" else a.astype(np.float32) / 255
        keep = np.clip(distance_transform_edt(have) / FADE, 0, 1) if have.any() else np.zeros(have.shape)
        img = np.where(ok, img * keep + a * (1 - keep), img).astype(np.float32)
        have |= ok
        if have.all():
            break
    if have.mean() < 0.02:
        return level, x, y, 0
    if not have.all():
        near = distance_transform_edt(~have, return_distances=False, return_indices=True)
        img = img[:, near[0], near[1]]
    rgba = np.concatenate([img[:3], np.maximum(vegetation(img[3], level), 1 / 255)[None]], 0)
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8).transpose(1, 2, 0), "RGBA")
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=QUALITY.get(level, 72), method=5, alpha_quality=100, exact=True)
    p = OUT / "ortho" / str(level)
    p.mkdir(parents=True, exist_ok=True)
    publish(p / f"{x}_{y}.webp", buf.getvalue())
    return level, x, y, len(buf.getvalue())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only", type=int, nargs="*")
    ap.add_argument("--box", type=float, nargs=4, help="rebuild only what touches this area")
    a = ap.parse_args()
    want = {}
    for level in sorted(AREAS, reverse=True):
        cells = want.setdefault(level, set())
        for area in AREAS[level]:
            cells.update(tiles_covering(area, level, inside=False))
        cells |= {(x >> 1, y >> 1) for x, y in want.get(level + 1, ())}  # every tile needs its parent
    jobs = [(level, x, y) for level in sorted(want) if not a.only or level in a.only for x, y in sorted(want[level])]
    if a.box:
        jobs = [j for j in jobs if (b := tile_bounds(*j)) and b[0] < a.box[2] and b[2] > a.box[0] and b[1] < a.box[3] and b[3] > a.box[1]]
    print({k: len(v) for k, v in want.items()}, len(jobs), "tiles to build", flush=True)
    sizes = {}
    with ProcessPoolExecutor(a.jobs) as ex:
        for level, x, y, size in ex.map(build, jobs, chunksize=8):
            if size:
                sizes.setdefault(level, []).append(size)
            else:
                (OUT / "ortho" / str(level) / f"{x}_{y}.webp").unlink(missing_ok=True)
    for level, v in sorted(sizes.items()):
        print(f"L{level}: {len(v)} tiles, {sum(v) / 1e6:.1f} MB, mean {np.mean(v) / 1000:.1f} KB")
    have = {}
    for p in (OUT / "ortho").glob("*/*.webp"):
        x, y = map(int, p.stem.split("_"))
        level = int(p.parent.name)
        if (x, y) in want.get(level, ()):
            have.setdefault(level, set()).add((x, y))
        else:
            p.unlink()
    write_index(OUT / "ortho" / "index.json", have)


if __name__ == "__main__":
    main()
