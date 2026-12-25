"""Ground picture and ground heights of the Colossus sites as they are now.

    python -m colossus.ground                        (from pipeline/models, with MAD_RAW set)
    python -m colossus.ground albedo [e0 n0 e1 n1]   only the picture, or only the blocks of it that touch this box

The aerial photographs of June and August 2025 are older than most of what stands here. This keeps them outside the
fences and repaints what is inside from yards.py. Writes, under MAD_RAW/colossus/:
  site_albedo_030.tif  sRGB-encoded reflectance and vegetation amount like imagery/r0_albedo.tif, all 0 where empty
  site_ground_100.tif  see heights.py
  clear.json           outlines where no tree or older building stands any more
"""
import json
import shutil
import sys
import time

import cv2
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.windows import from_bounds

from . import first_year, heights, plan, yards
from .surfaces import STEP, Block, smooth
from common import LOCAL_CRS, RAW, linear_to_srgb, srgb_to_linear

OUT = RAW / "colossus" / "site_albedo_030.tif"
SIZE, PAD = 1024, 48  # pixels of a block, and extra rim so that distances are right at its edge
KEEP = 45.0  # metres of untouched photograph kept round the painted yards
E0, N1 = -9340.8, -8537.6
WHITE, YELLOW = (0.55, 0.55, 0.53), (0.45, 0.30, 0.05)


def photo(b, name):
    """The aerial photograph in surface colours: hue and level from the 1.2 m city picture, grain from the 0.3 m one."""
    n = b.size
    rel = {"one": "colossus/colossus1_naip_20250610_030m.tif", "two": "colossus/colossus2_naip_20250817_030m.tif"}[name]
    with rasterio.open(RAW / "imagery/r1_albedo.tif") as d:
        a = d.read(window=from_bounds(*b.bounds, d.transform), out_shape=(4, n, n), resampling=Resampling.bilinear, boundless=True, fill_value=0).astype(np.float32) / 255
    with rasterio.open(RAW / rel) as d:
        f = d.read(window=from_bounds(*b.bounds, d.transform), out_shape=(3, n, n), resampling=Resampling.cubic, boundless=True, fill_value=0).astype(np.float32)
    rgb = srgb_to_linear(a[:3].transpose(1, 2, 0)).astype(np.float32)
    have = a[:3].max(0) > 0.004
    f = f.transpose(1, 2, 0) + 6
    grain = np.clip(f / cv2.GaussianBlur(f, (0, 0), 2.0), 0.6, 1.6)
    out = rgb * grain
    if not have.all():
        # South of the city picture: the same photograph through one curve per channel, matched on this campus.
        lin = ((f / 255) ** 2.2) * np.array([0.55, 0.52, 0.42], np.float32) - np.array([0.012, 0.018, 0.02], np.float32)
        k = smooth(0, 1, cv2.GaussianBlur(have.astype(np.float32), (0, 0), 6))[..., None]
        out = out * k + np.clip(lin, 0.01, 0.8) * (1 - k)
        green = (f[..., 1] - f[..., 0]) / (f[..., 1] + f[..., 0])
        a[3] = np.where(have, a[3], np.clip(green / 0.08, 0, 1))
    return np.clip(out, 0.004, 0.78), a[3]


def stand(b):
    """Everything that shades or dirties the ground it stands on, as one darkening."""
    k = np.zeros(b.shape, np.float32)
    for o in plan.objects().values():
        if o["type"] == "building":
            for r in o.get("polygons") or [o["polygon"]]:
                if b.touches(r, 8):
                    d = b.inside([r])
                    k = np.maximum(k, np.where(d > 0, 0.4, 0.30 * np.exp(np.minimum(d, 0) / 1.6)))
        elif o["type"] in ("fan_array", "fan_row", "cooling_towers") and o.get("polygon") and b.touches(o["polygon"], 8):
            d = b.inside([o["polygon"]])
            k = np.maximum(k, 0.42 * smooth(-3.5, 1.5, d) * (0.8 + 0.2 * b.fbm(33, 5.0)))
        elif o["type"] == "tank":
            c, r = np.asarray(o["centre"]), o["diameter_m"] / 2
            if b.touches(np.array([c - r, c + r]), 8):
                d = r - np.hypot(b.e - c[0], b.n - c[1])
                k = np.maximum(k, 0.3 * np.exp(np.minimum(d, 0) / 1.5))
    for name, (half_w, half_l, depth) in {"turbine_smt130_scr": (3.0, 15.5, 0.35), "chiller_trailer": (1.3, 7, 0.30), "battery_dense": (2.4, 7, 0.25), "battery_pair": (2.0, 6, 0.25),
                                          "battery_module_c2": (2.2, 6.5, 0.22), "turbine_pe6000": (5, 22, 0.3), "turbine_pgm130": (2.6, 20, 0.3), "turbine_titan350": (3, 17, 0.3),
                                          "turbine_tm2500": (1.7, 16, 0.3), "turbine_mobilepac": (2.1, 13, 0.3), "turbine_tallstack": (2.4, 13, 0.3), "transformer_large": (2.6, 4.6, 0.3)}.items():
        for key, o in plan.objects().items():
            if o.get("unit") != name and o.get("transformer_unit") != name:
                continue
            for e, n, h in first_year.TODAY.get(key) or o.get("instances") or o.get("transformers") or []:
                if not (b.bounds[0] - 30 < e < b.bounds[2] + 30 and b.bounds[1] - 30 < n < b.bounds[3] + 30):
                    continue
                t = np.radians(h)
                i0, i1 = int((b.n1 - n - 26) / b.step), int((b.n1 - n + 26) / b.step)
                j0, j1 = int((e - b.e0 - 26) / b.step), int((e - b.e0 + 26) / b.step)
                i0, j0 = max(i0, 0), max(j0, 0)
                if i1 <= i0 or j1 <= j0 or i0 >= b.size or j0 >= b.size:
                    continue
                de, dn = b.e[:, j0:j1] - e, b.n[i0:i1] - n
                along, across = np.abs(de * np.sin(t) + dn * np.cos(t)), np.abs(de * np.cos(t) - dn * np.sin(t))
                q = np.hypot(np.maximum(along - half_l, 0), np.maximum(across - half_w, 0))
                k[i0:i1, j0:j1] = np.maximum(k[i0:i1, j0:j1], depth * np.exp(-q / 0.8))
    return k


def paint(b, name):
    for rings, kind, opt in yards.AREAS:
        b.area(rings, kind, **opt)
    o = plan.objects()
    for key, kind, seed in (("c2_ditch", ("mud", "clay", 0.5), 300), ("c2_basin_1", "riprap", 301), ("c2_basin_2", "riprap", 302), ("c2_basin_3", "riprap", 303)):
        b.area([plan.ring(key)], kind, soft=0.6, wander=2.4 if kind == "riprap" else 0.8, seed=seed)
    for path, width, kind, opt in yards.ROADS:
        b.road(path, width, kind, **opt)
    for rings, seed, spacing in yards.WORKED:
        b.traffic(rings, [(path, width) for path, width, _, _ in yards.ROADS], seed, spacing)
    for key, kind, seed in (("c2_ponds", "water_green", 310), ("pp_ponds", "water_green", 311)):
        for i, r in enumerate(plan.rings(key)):
            brown = (key, i) in (("c2_ponds", 1), ("c2_ponds", 2), ("pp_ponds", 1))
            if b.touches(r):
                b.lay(smooth(-4.5, -1.5, b.inside([r]) + 0.8 * b.fbm(seed, 6.0)), "clay" if key == "c2_ponds" else "earth_tan", seed + 7)
                b.area([r], "water_brown" if brown else kind, soft=0.6, wander=0.7, seed=seed)
    # Concrete under the battery blocks, one slab per block
    for key in ("c2_batt_strip", "spam_batt_w", "spam_batt_e", "spam_batt_far", "gr_batt", "c1_batt_south"):
        p = plan.instances(key)
        if len(p) and b.touches(p[:, :2], 12):
            m = np.zeros(b.shape, np.uint8)
            for e, n, h in p:
                t = np.radians(h)
                u, v = np.array([np.sin(t), np.cos(t)]) * 5.6, np.array([np.cos(t), -np.sin(t)]) * 2.9
                c = np.array([e, n]) + u * 0.35
                cv2.fillPoly(m, [b._px([c - u - v, c + u - v, c + u + v, c - u + v])], 1, lineType=8, shift=6)
            b.lay(cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.7), "concrete_pad", 320)
    for key in ("pp_titan350", "pp_titan_pads", "pp_pgm130_a", "pp_pgm130_b", "pp_pe6000"):
        w, l = {"pp_titan350": (4.2, 18), "pp_titan_pads": (4.2, 18), "pp_pe6000": (6.2, 23)}.get(key, (3.4, 21))
        for e, n, h in plan.instances(key):
            t = np.radians(h)
            u, v = np.array([np.sin(t), np.cos(t)]) * l, np.array([np.cos(t), -np.sin(t)]) * w
            c = np.array([e, n])
            b.area([[c - u - v, c + u - v, c + u + v, c - u + v]], "concrete_pad", soft=0.25, seed=321)
    # Column footings of the second Macroharder cooler
    for e in np.arange(2150, 2268, 12.0):
        for n in (-16665.0, -16677.0, -16689.0, -16699.0):
            b.area([yards.box(e - 1.6, n - 1.6, e + 1.6, n + 1.6)], "concrete_pad", soft=0.2, seed=322)
    c = np.asarray(o["c1_logo_island"]["centre"], float)
    if b.touches(np.array([c - 20, c + 20])):
        d = b.inside([teardrop()])
        b.lay(smooth(-0.55, -0.35, d), "concrete_new", 330)
        b.lay(smooth(-0.15, 0.15, d), "black", 331)
    marks(b)


def teardrop(steps=40):
    """Outline of the black island in the entrance drive: round end to the gate, point to the road."""
    o = plan.objects()["c1_logo_island"]
    c = np.asarray(o["centre"], float)
    t = np.radians(o["heading_deg"])
    u, v = np.array([np.sin(t), np.cos(t)]), np.array([np.cos(t), -np.sin(t)])
    a = np.linspace(0, 2 * np.pi, steps, endpoint=False)
    x = np.cos(a)
    y = np.sin(a) * np.sin(a / 2) ** 1.15
    y /= np.abs(y).max()
    return c + np.outer(x * o["length_m"] / 2, u) + np.outer(y * o["width_m"] / 2, v)


def marks(b):
    """Paint: parking bays, lane lines of the entrance drive."""
    for p, q, depth, pitch in yards.STALLS:
        p, q = np.asarray(p, float), np.asarray(q, float)
        if not b.touches([p, q], 14):
            continue
        t = (q - p) / np.linalg.norm(q - p)
        r = np.array([t[1], -t[0]])
        n = int(np.linalg.norm(q - p) / pitch)
        for k in range(n + 1):
            a = p + t * k * pitch
            b.line([a, a + r * depth], 0.12, WHITE, 0.75)
        if depth > 8:
            b.line([p + r * depth / 2, q + r * depth / 2], 0.12, WHITE, 0.75)
    for path, rgb in (([(-8536, -9246.6), (-8500, -9249), (-8442, -9251)], YELLOW), ([(-8560, -9234.5), (-8536, -9237), (-8500, -9241.3), (-8444, -9243.6)], WHITE), ([(-8560, -9258), (-8536, -9256.8), (-8500, -9256.6), (-8444, -9258.3)], WHITE)):
        b.line(path, 0.15, rgb, 0.7)


def build(box=()):
    names = {"one": heights.WINDOWS["one"][0], "two": heights.WINDOWS["two"][0]}
    width, height = int(round((2860 - E0) / STEP / 512 + 1)) * 512, int(round((N1 + 18660) / STEP / 512 + 1)) * 512
    prof = dict(driver="GTiff", width=width, height=height, count=4, dtype="uint8", crs=LOCAL_CRS, transform=from_origin(E0, N1, STEP, STEP), tiled=True, blockxsize=512, blockysize=512,
                compress="deflate", predictor=2, photometric="RGB", BIGTIFF="YES", SPARSE_OK=True)
    import shapely

    painted = shapely.union_all([shapely.Polygon(r).buffer(0) for r in yards.REPAINTED])
    keep = painted.buffer(KEEP)
    part = OUT.with_suffix(".part.tif")  # others read the finished picture while this one is painted
    only = shapely.box(*box) if box else None
    if only:
        shutil.copyfile(OUT, part)
    with rasterio.open(part, "r+") if only else rasterio.open(part, "w", **prof) as f:
        for name, win in names.items():
            c0, c1 = int((win[0] - E0) / STEP) // SIZE, int((win[2] - E0) / STEP) // SIZE
            r0, r1 = int((N1 - win[3]) / STEP) // SIZE, int((N1 - win[1]) / STEP) // SIZE
            for row in range(max(r0, 0), r1 + 1):
                for col in range(max(c0, 0), c1 + 1):
                    x, yy = col * SIZE, row * SIZE
                    e, n = E0 + x * STEP, N1 - yy * STEP
                    area = shapely.box(e, n - SIZE * STEP, e + SIZE * STEP, n)
                    if not keep.intersects(area) or x >= width or yy >= height or (only and not only.intersects(area)):
                        continue
                    b = Block(e - PAD * STEP, n + PAD * STEP, SIZE + 2 * PAD)
                    base, veg = photo(b, name)
                    if painted.intersects(area.buffer(PAD * STEP)):
                        paint(b, name)
                        dark = stand(b)
                        a = b.alpha
                        rgb = base * (1 - a[..., None]) + b.rgb * np.clip(1 - dark, 0.3, 1)[..., None] * a[..., None]
                        v = veg * (1 - a) + b.veg * a * np.clip(1 - 2 * dark, 0, 1)
                    else:
                        rgb, v = base, veg
                    out = np.clip(np.concatenate([linear_to_srgb(rgb), v[..., None]], -1) * 255 + 0.5, 0, 255).astype(np.uint8)
                    out[..., :3] = np.maximum(out[..., :3], 1)
                    far = np.zeros(b.shape, np.uint8)
                    for g in getattr(keep, "geoms", [keep]):
                        cv2.fillPoly(far, [b._px(np.asarray(g.exterior.coords))], 1, lineType=8, shift=6)
                    out[far == 0] = 0
                    out = out[PAD:-PAD, PAD:-PAD]
                    w, h = min(SIZE, width - x), min(SIZE, height - yy)
                    f.write(out[:h, :w].transpose(2, 0, 1), window=((yy, yy + h), (x, x + w)))
                print(name, "row", row, "of", r1, time.strftime("%H:%M:%S"), flush=True)
        f.update_tags(meaning="sRGB-encoded surface reflectance (bands 1-3), vegetation amount 0..255 (band 4); all 0 = no data",
                      source="NAIP 2025, USDA Farm Service Agency (public domain); yards painted by pipeline/models/colossus/ground.py")
    part.replace(OUT)
    clear = [[[round(float(e), 1), round(float(n), 1)] for e, n in r] for r in yards.REPAINTED]
    (RAW / "colossus" / "clear.json").write_text(json.dumps({"note": "no trees and no older buildings inside", "rings": clear}))
    print(OUT, OUT.stat().st_size // 1000, "KB")


if __name__ == "__main__":
    if "albedo" not in sys.argv:
        heights.build()
    if "heights" not in sys.argv:
        build([float(v) for v in sys.argv[2:6]])
