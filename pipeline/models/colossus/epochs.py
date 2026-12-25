"""The ground of the Colossus sites at earlier dates, as tiles that take the place of those of the city's picture.

    python -m colossus.epochs [look out.jpg]     (from pipeline/models, after older.py, ground.py and pipeline/ortho_tiles.py)

The published ground picture shows the pads, roads and yards of today, which would lie as a patchwork under the forest and the
warehouses of earlier years. Every epoch below puts older pictures into the painted outlines:
  public/data/colossus/ground/<epoch>/<level>/<x>_<y>.webp     only tiles that differ from the epoch after it
  public/data/colossus/ground/index.json                       read by src/world/colossus/pastGround.ts

The old photographs hold raw counts. One rising curve per band brings them to surface colours: it makes the land round the sites,
which has not changed, as light and as green as in the picture of 2025.
"""
import io
import json
import shutil
import sys

import numpy as np
import rasterio
import shapely
from PIL import Image
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_bounds as frame_of
from rasterio.windows import from_bounds
from scipy.ndimage import distance_transform_edt

from . import older, plan, yards
from common import OUT, RAW, TILE_BORDER, TILE_INNER, TILE_PX, publish, tile_bounds, tiles_covering
from ortho_tiles import vegetation

FOLDER = OUT / "colossus" / "ground"
LEVELS = (5, 6, 7)  # 1.3 m per pixel at the finest: the photographs hold little more
QUALITY = {5: 48, 6: 48, 7: 50}
FEATHER = 26.0  # metres outside an outline over which the picture of today comes back

# Painted outlines by the works they belong to
WORKS = {"one": [], "campus": [], "spam": [], "gun": [], "plant": []}
for ring in yards.REPAINTED:
    e, n = np.mean(ring, 0)
    WORKS["one" if e < 0 else "campus" if n > -16990 else "gun" if n < -17800 and e < 1555 else "plant" if n < -17800 else "spam"].append(shapely.Polygon(ring).buffer(0))

# Oldest first: name, first day on which it no longer holds, picture inside each set of outlines (those not named: today's)
EPOCHS = {
    "one": [
        ("c1_2023", "2024-08-20", {"one": "one_2023"}),
        ("c1_2025", "2025-11-20", {"one": "2025"}),
    ],
    "two": [
        ("c2_2016", "2020-12-01", {"campus": "two_2016", "spam": "two_2016", "gun": "two_2016", "plant": "two_2016"}),
        ("c2_2023", "2025-07-10", {"campus": "two_2023", "spam": "two_2023", "gun": "two_2023", "plant": "two_2023"}),
        ("c2_2025", "2026-01-05", {"campus": "2025", "spam": "2025", "gun": "2025", "plant": "2025"}),
        ("c2_2026a", "2026-05-20", {"spam": "2025", "gun": "2025"}),
        ("c2_2026b", "2026-09-05", {"gun": "2025"}),
    ],
}


def read(path, bounds, size):
    """Four bands of a raster over an area, averaged or interpolated to size x size pixels; 0..1."""
    with rasterio.open(path) as d:
        fine = (bounds[2] - bounds[0]) / size > d.res[0] * 1.2
        return d.read([1, 2, 3, 4], window=from_bounds(*bounds, d.transform), out_shape=(4, size, size), resampling=Resampling.average if fine else Resampling.cubic, boundless=True, fill_value=0).astype(np.float32) / 255


def city(bounds, size):
    """The aerial photograph of 2025 in surface colours, with the amount of green in band 4."""
    a = read(RAW / "imagery/r1_albedo.tif", bounds, size)
    gap = a[:3].max(0) < 0.01
    if gap.any():
        a = np.where(gap, read(RAW / "imagery/south_albedo.tif", bounds, size), a)
    return a


def green(a):
    return (a[3] - a[0]) / np.maximum(a[3] + a[0], 0.02)


_curves = {}


def curves(name):
    """Rising curves (from, to) for red, green, blue and the amount of green of one old photograph."""
    if name not in _curves:
        e0, n0, e1, n1 = older.BOX[older.PHOTOS[name][0]]
        old, new, inside = [], [], shapely.union_all([p for w in WORKS.values() for p in w]).buffer(60)
        side = 400.0
        for e in np.arange(e0, e1 - side + 1, side):
            for n in np.arange(n0, n1 - side + 1, side):
                if inside.intersects(shapely.box(e, n, e + side, n + side)):
                    continue
                b = (e, n, e + side, n + side)
                o, c = read(older.FOLDER / f"naip_{name}.tif", b, 100), city(b, 100)
                ok = (o[:3].min(0) > 0.02) & (c[:3].max(0) > 0.01)
                old.append(np.concatenate([o[:3], green(o)[None]])[:, ok])
                new.append(c[:, ok])
        old, new = np.concatenate(old, 1), np.concatenate(new, 1)
        q = np.concatenate([[0.2, 1], np.arange(4, 98, 4), [98, 99, 99.8]])
        _curves[name] = [(np.maximum.accumulate(np.percentile(old[k], q)) + np.arange(len(q)) * 1e-6, np.maximum.accumulate(np.percentile(new[k], q))) for k in range(4)]
        print(name, "curves from", old.shape[1], "pixels", flush=True)
    return _curves[name]


def bend(v, curve):
    """Follows the curve; beyond its ends at the slope of the last stretch, at most as steep as the whole."""
    x, y = curve
    out = np.interp(v, x, y)
    slope = min((y[-1] - y[-4]) / max(x[-1] - x[-4], 1e-3), (y[-1] - y[0]) / max(x[-1] - x[0], 1e-3) * 1.5)
    return np.clip(np.where(v > x[-1], y[-1] + (v - x[-1]) * slope, out), 0.03, 0.9)


def picture(name, bounds, size):
    """Surface colour and green of one source over an area, and where it holds anything."""
    if name == "2025":
        a = city(bounds, size)
        return a, a[:3].max(0) > 0.01
    o = read(older.FOLDER / f"naip_{name}.tif", bounds, size)
    c = curves(name)
    return np.stack([*(bend(o[k], c[k]) for k in range(3)), np.clip(np.interp(green(o), *c[3]), 0, 1)]), o[:3].min(0) > 0.012


def cut(level, x, y, sources):
    """One tile: today's, with the older pictures laid into the outlines."""
    e0, n0, e1, n1 = tile_bounds(level, x, y)
    px = (e1 - e0) / TILE_INNER
    b = (e0 - TILE_BORDER * px, n0 - TILE_BORDER * px, e1 + TILE_BORDER * px, n1 + TILE_BORDER * px)
    with Image.open(OUT / "ortho" / str(level) / f"{x}_{y}.webp") as im:
        img = np.asarray(im.convert("RGBA"), np.float32).transpose(2, 0, 1) / 255
    pad = int(np.ceil(FEATHER / px)) + 2
    wide = TILE_PX + 2 * pad
    frame = frame_of(b[0] - pad * px, b[1] - pad * px, b[2] + pad * px, b[3] + pad * px, wide, wide)
    for name in dict.fromkeys(sources.values()):
        shapes = [p for work, s in sources.items() if s == name for p in WORKS[work]]
        near = shapely.box(*b).buffer(FEATHER)
        if not any(p.intersects(near) for p in shapes):
            continue
        out = rasterize(shapes, (wide, wide), transform=frame, fill=1, default_value=0, dtype="uint8")
        k = np.clip(1 - distance_transform_edt(out)[pad:-pad, pad:-pad] * px / FEATHER, 0, 1)
        k = k * k * (3 - 2 * k)
        a, have = picture(name, b, TILE_PX)
        if not have.all():
            a, _ = np.where(have, a, city(b, TILE_PX)), None
        img = img * (1 - k) + a * k
    return np.concatenate([img[:3], np.maximum(vegetation(img[3].astype(np.float32), level), 1 / 255)[None]])


def tiles(polygons, level):
    out = set()
    for p in polygons:
        q = p.buffer(FEATHER)
        out |= {(x, y) for x, y in tiles_covering(q.bounds, level) if q.intersects(shapely.box(*tile_bounds(level, x, y)))}
    return sorted(t for t in out if (OUT / "ortho" / str(level) / f"{t[0]}_{t[1]}.webp").exists())


def build():
    shutil.rmtree(FOLDER, ignore_errors=True)
    index, total = {}, 0
    for site, epochs in EPOCHS.items():
        index[site] = []
        for k, (name, until, sources) in enumerate(epochs):
            after = epochs[k + 1][2] if k + 1 < len(epochs) else {}
            changed = [p for work in sources for p in WORKS[work] if sources[work] != after.get(work)]
            listed, weight = {}, 0
            for level in LEVELS:
                for x, y in tiles(changed, level):
                    im = Image.fromarray((np.clip(cut(level, x, y, sources), 0, 1) * 255 + 0.5).astype(np.uint8).transpose(1, 2, 0), "RGBA")
                    buf = io.BytesIO()
                    im.save(buf, "WEBP", quality=QUALITY[level], method=5, alpha_quality=100, exact=True)
                    path = FOLDER / name / str(level) / f"{x}_{y}.webp"
                    path.parent.mkdir(parents=True, exist_ok=True)
                    publish(path, buf.getvalue())
                    listed.setdefault(str(level), []).extend((x, y))
                    weight += len(buf.getvalue())
            index[site].append({"name": name, "until": until, "tiles": listed})
            total += weight
            print(f"{name}: {sum(len(v) for v in listed.values()) // 2} tiles, {weight / 1000:.0f} KB", flush=True)
    publish(FOLDER / "index.json", json.dumps({"finest": LEVELS[-1], "sites": index}, separators=(",", ":")).encode())
    print(f"{total / 1e6:.2f} MB")


def look(path, size=420):
    """All epochs of both sites side by side, straight from the sources."""
    rows = []
    for site, box in (("one", (-9400, -9900, -8200, -8700)), ("two", (1200, -18650, 2800, -15850))):
        half = (box[3] - box[1]) / 2
        c = (box[0] + box[2]) / 2
        b = (c - half, box[1], c + half, box[3])
        row = []
        for _, _, sources in EPOCHS[site]:
            a, _ = picture(next(iter(sources.values())), b, size)
            row.append((np.clip(a[:3], 0, 1) * 255).astype(np.uint8).transpose(1, 2, 0))
        rows.append(np.concatenate(row + [np.zeros((size, size * (5 - len(row)), 3), np.uint8)], 1))
    Image.fromarray(np.concatenate(rows)).save(path, quality=90)


if __name__ == "__main__":
    if sys.argv[1:2] == ["look"]:
        look(sys.argv[2])
    else:
        build()
