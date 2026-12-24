"""Cuts aerial imagery into the WebP tile pyramid the app streams.

    python pipeline/ortho_tiles.py [--jobs 2] [--only 8]

Sources are 4-band rasters in the local frame, finest first. `kind`:
  albedo  already corrected surface colour (sRGB) with vegetation amount in band 4
  naip    raw NAIP red, green, blue, near infrared
Tiles are 512 px with a 4 px border on every side so neighbours blend without seams.
"""
import argparse
import io
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from scipy.ndimage import median_filter

from common import OUT, RAW, TILE_BORDER, TILE_INNER, TILE_PX, linear_to_srgb, srgb_to_linear, tile_bounds, tiles_covering, write_index

# file, kind, finest level, area for that finest level (minE, minN, maxE, maxN) or None for all of it
SOURCES = [
    ("imagery/r0_albedo.tif", "albedo", 9, (-320, -1920, 2240, 1920)),
    ("imagery/r0_albedo.tif", "albedo", 8, None),
    ("imagery/r0_2025_030.tif", "naip", 8, None),
    ("imagery/r1_albedo.tif", "albedo", 7, None),
    ("imagery/r1_2025.tif", "naip", 7, None),
    ("imagery/r2_albedo.tif", "albedo", 4, None),
    ("imagery/r2.tif", "naip", 4, None),
]
QUALITY = {9: 52, 8: 56, 7: 58, 6: 62, 5: 66}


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


def build(job):
    level, x, y, out = job
    b = tile_bounds(level, x, y)
    px = (b[2] - b[0]) / TILE_INNER
    m = TILE_BORDER * px
    wb = (b[0] - m, b[1] - m, b[2] + m, b[3] + m)
    img = np.zeros((4, TILE_PX, TILE_PX), np.float32)
    have = np.zeros((TILE_PX, TILE_PX), bool)
    for rel, kind, _, _ in SOURCES:
        d = source(rel)
        if d is None:
            continue
        db = d.bounds
        if db.left >= wb[2] or db.right <= wb[0] or db.bottom >= wb[3] or db.top <= wb[1]:
            continue
        how = Resampling.average if px > d.res[0] * 1.2 else Resampling.cubic
        a = d.read([1, 2, 3, 4], window=from_bounds(*wb, d.transform), out_shape=(4, TILE_PX, TILE_PX), resampling=how, boundless=True, fill_value=0)
        ok = a[:3].max(0) > 0
        a = naip_to_albedo(a) if kind == "naip" else a.astype(np.float32) / 255
        take = ok & ~have
        img[:, take] = a[:, take]
        have |= ok
        if have.all():
            break
    if have.mean() < 0.02:
        return None
    if not have.all():
        fill = np.array([0.33, 0.35, 0.27, 0.6], np.float32)
        img[:, ~have] = fill[:, None]
    veg = median_filter(img[3], 5)
    veg = np.round(veg * 6) / 6
    rgba = np.concatenate([img[:3], np.maximum(veg, 1 / 255)[None]], 0)
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8).transpose(1, 2, 0), "RGBA")
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=QUALITY.get(level, 72), method=5, alpha_quality=100, exact=True)
    p = OUT / "ortho" / str(level)
    p.mkdir(parents=True, exist_ok=True)
    (p / f"{x}_{y}.webp").write_bytes(buf.getvalue())
    return level, x, y, len(buf.getvalue())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only", type=int, nargs="*")
    ap.add_argument("--min", type=int, default=1)
    a = ap.parse_args()
    want = {}
    for rel, _, finest, area in SOURCES:
        d = source(rel)
        if d is None:
            continue
        for level in range(a.min, finest + 1):
            cover = area if area and level == finest else tuple(d.bounds)
            want.setdefault(level, set()).update(tiles_covering(cover, level, inside=level > 5))
    for level in sorted(want, reverse=True):
        if level - 1 in want:
            want[level - 1] |= {(x >> 1, y >> 1) for x, y in want[level]}
    jobs = [(level, x, y, None) for level in sorted(want) if not a.only or level in a.only for x, y in sorted(want[level])]
    print({k: len(v) for k, v in want.items()}, len(jobs), "tiles to build")
    sizes = {}
    with ProcessPoolExecutor(a.jobs) as ex:
        for r in ex.map(build, jobs, chunksize=8):
            if r:
                sizes.setdefault(r[0], []).append(r[3])
            
    for level, v in sorted(sizes.items()):
        print(f"L{level}: {len(v)} tiles, {sum(v) / 1e6:.1f} MB, mean {np.mean(v) / 1000:.1f} KB")
    have = {}
    for p in (OUT / "ortho").glob("*/*.webp"):
        x, y = map(int, p.stem.split("_"))
        have.setdefault(int(p.parent.name), set()).add((x, y))
    write_index(OUT / "ortho" / "index.json", have)


if __name__ == "__main__":
    main()
