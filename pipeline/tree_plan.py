"""From detected trees to what the browser loads: a kind for each, a place clear of walls and kerbs, clumps for closed
forest, tiles sorted for streaming and a map of what the canopy covers.

Position, height, crown width and whether a tree keeps its leaves in winter are measured. The kind is a judgement from
those measurements and the place: streets and yards of Memphis are willow oak and water oak, elm, sweetgum, tulip poplar,
crepe myrtle and Bradford pear; the river bottoms cottonwood, sycamore, silver maple, willow and bald cypress.
"""
from __future__ import annotations

import json

import numpy as np
import rasterio
from rasterio.enums import Resampling
from scipy import ndimage

import tree_forms as tf
from common import GAUGE_ZERO, OUT, RAW, ROOT_MIN, fresh_dir, gz, tile_size
from tree_site import Site
from trees import CITY, FIELDS, R0, WORK, window

NAMES = [f.name for f in tf.FORMS for _ in f.seeds] + ["grove", "wood", "pines"]
FIRST = {n: NAMES.index(n) for n in dict.fromkeys(NAMES)}
COUNT = {n: NAMES.count(n) for n in FIRST}
SHAPE = {f.name: (f.height, f.radius) for f in tf.FORMS} | {"grove": (29, 15), "wood": (29, 42), "pines": (26, 13.5)}
# Reach of single trees; closed forest beyond the core becomes clumps, other trees thin out towards the edge.
NEAR = 5200
FAR = 8600
BLOCK = 2000
OVERTON = (5150, 700, 6900, 1900)  # the Old Forest keeps its single trees
MAGIC = 0x54524545


def noise(e, n, k):
    """0..1 from a place, always the same."""
    a = (np.floor(e * 4).astype(np.int64) * 73856093) ^ (np.floor(n * 4).astype(np.int64) * 19349663) ^ (k * 83492791)
    a = (a ^ (a >> 13)) * 1274126177 & 0x7FFFFFFF
    a = (a ^ (a >> 16)) * 2246822519 & 0x7FFFFFFF
    return ((a ^ (a >> 13)) & 0xFFFFF) / 0x100000


def patchy(e, n, size, k):
    """Smooth 0..1 noise over the map, so that neighbours on a street tend to be alike."""
    x, y = e / size, n / size
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    v = lambda a, b: noise((ix + a) * 0.25, (iy + b) * 0.25, k)
    return (v(0, 0) * (1 - fx) + v(1, 0) * fx) * (1 - fy) + (v(0, 1) * (1 - fx) + v(1, 1) * fx) * fy


def sample(path, e, n, how=Resampling.bilinear, band=1):
    """Raster values at scattered places, read in blocks."""
    out = np.full(len(e), np.nan, np.float32)
    with rasterio.open(path) as d:
        inv = ~d.transform
        c, r = inv * (e, n)
        c, r = np.asarray(c) - 0.5, np.asarray(r) - 0.5
        ok = (c >= 0) & (r >= 0) & (c < d.width - 1) & (r < d.height - 1)
        bx, by = (c // 1024).astype(int), (r // 1024).astype(int)
        for key in np.unique(np.column_stack([bx, by])[ok], axis=0):
            m = ok & (bx == key[0]) & (by == key[1])
            x0, y0 = key * 1024
            a = d.read(band, window=((y0, min(y0 + 1026, d.height)), (x0, min(x0 + 1026, d.width)))).astype(np.float32)
            if d.nodata is not None:
                a[a == d.nodata] = np.nan
            if how == Resampling.nearest:
                out[m] = a[(r[m] - y0).round().astype(int), (c[m] - x0).round().astype(int)]
            else:
                x, y = c[m] - x0, r[m] - y0
                ix, iy = np.minimum(x.astype(int), a.shape[1] - 2), np.minimum(y.astype(int), a.shape[0] - 2)
                fx, fy = x - ix, y - iy
                out[m] = (a[iy, ix] * (1 - fx) + a[iy, ix + 1] * fx) * (1 - fy) + (a[iy + 1, ix] * (1 - fx) + a[iy + 1, ix + 1] * fx) * fy
    return out


def winter_green(e, n):
    """Greenness on 30 December 2025: evergreens and winter lawns."""
    path = WORK / "s2_20251230_10m.tif"
    red, nir = sample(path, e, n, band=1), sample(path, e, n, band=4)
    red, nir = np.maximum(red - 1000, 1), np.maximum(nir - 1000, 1)
    return (nir - red) / (nir + red)


def evergreen(t, green):
    """Chance that a tree keeps its leaves in winter: pulses that did not get through it in March, green in December."""
    stop = np.clip((t["opaque"] - 0.45) / 0.35, 0, 1)
    dec = np.clip((green - 0.36) / 0.22, 0, 1)
    score = 0.72 * stop + 0.28 * dec
    return np.where(t["young"] > 0, 0.08, score)


# Weights of the kinds by place and height. Heights: under 7 m, 7 to 13 m, above.
MIX = {
    "street": ({"young": 5, "small": 4, "pear": 1}, {"pear": 3, "upright": 3, "oak": 2, "vase": 2, "small": 0.6}, {"oak": 6, "vase": 1.6, "upright": 2.4}),
    "yard": ({"small": 5, "young": 2, "shrub": 3}, {"upright": 3, "vase": 2.6, "pear": 1.4, "small": 2, "oak": 1.2}, {"oak": 4.4, "vase": 2.2, "upright": 3.4}),
    "park": ({"small": 5, "young": 4, "shrub": 1}, {"upright": 3.5, "small": 2.5, "vase": 2, "oak": 2}, {"oak": 4.6, "vase": 1.4, "upright": 4}),
    "bottom": ({"willow": 4, "shrub": 6}, {"willow": 5, "bottom": 4, "vase": 1.5, "upright": 0.6}, {"bottom": 7.6, "upright": 1.2, "vase": 1.2, "cypress": 0.35}),
    "shore": ({"willow": 6, "shrub": 4}, {"willow": 7, "bottom": 2.4}, {"bottom": 6.5, "willow": 1.5, "cypress": 1.2}),
    "swamp": ({"willow": 5, "shrub": 5}, {"cypress": 5, "willow": 4, "bottom": 2}, {"cypress": 6, "bottom": 5}),
}


def kinds(t, place, ever):
    """A form for each tree: likely for the place, and as slender or as broad as the tree was measured."""
    e, n, h, r = t["e"], t["n"], t["height"], t["radius"]
    out = np.empty(len(e), dtype=object)
    size = np.digitize(h, (7, 13))
    slim = np.log(np.maximum(r, 0.5) / np.maximum(h, 1))
    # Along one street the same kind repeats; in a wood they mix.
    pick = np.where(place == "street", 0.35 * noise(e, n, 11) + 0.65 * patchy(e, n, 140, 3), noise(e, n, 11))
    pick = np.clip(pick, 0, 0.9999)
    for where, table in MIX.items():
        for k, weights in enumerate(table):
            m = np.flatnonzero((place == where) & (size == k))
            if not len(m):
                continue
            names = list(weights)
            fit = np.stack([np.exp(-((slim[m] - np.log(SHAPE[a][1] / SHAPE[a][0])) ** 2) / 0.35) for a in names], 1)
            p = fit * np.array([weights[a] for a in names]) + 1e-6
            c = np.cumsum(p, 1) / p.sum(1, keepdims=True)
            out[m] = np.array(names, dtype=object)[(c < pick[m][:, None]).sum(1).clip(0, len(names) - 1)]
    green = ever > 0.55
    tall = (t["skirt"] > 0.4) & (h > 9) | (h > 17.5)
    broad = r / np.maximum(h, 1) > 0.3
    out[green & tall] = "pine"
    out[green & ~tall & broad & (h > 5)] = "magnolia"
    out[green & ~tall & ~(broad & (h > 5))] = "cedar"
    # In the bottoms, green in winter means privet and vines on low growth, seldom a conifer.
    low = green & np.isin(place, ("bottom", "shore", "swamp")) & (h < 9)
    out[low] = "shrub"
    return out


def habitat(site, t):
    e, n = t["e"], t["n"]
    ground = t["ground"] - GAUGE_ZERO
    place = np.full(len(e), "yard", dtype=object)
    park = site.within(e, n, "use", ("park", "cemetery", "golf_course", "fairway", "rough", "grass", "recreation_ground", "garden", "university"))
    place[park] = "park"
    place[site.street(e, n) < 5.5] = "street"
    wild = site.within(e, n, "land", ("wood", "forest", "scrub", "wetland")) | (t["cover"] > 0.72)
    low = (ground < 13.5) | (e < -1100)
    place[low & (wild | (e < -1100))] = "bottom"
    shore = site.shore(e, n)
    place[low & (shore < 28)] = "shore"
    place[low & site.within(e, n, "land", ("wetland",))] = "swamp"
    return place, shore


def gather(which):
    for name in (f"settled_{which}", f"crowns_{which}"):
        p = WORK / f"{name}.npz"
        if p.exists():
            a = np.load(p)
            t = {k: a[k].astype(np.float64) for k in FIELDS}
            t["look"] = a["look"].astype(np.float64) if "look" in a else np.ones(len(t["e"]))
            t["young"] = a["young"].astype(np.float64) if "young" in a else np.zeros(len(t["e"]))
            return t
    return None


pick = lambda t, m: {k: v[m] for k, v in t.items()}
join = lambda ts: {k: np.concatenate([t[k] for t in ts]) for k in ts[0]}


def place_all(t, core):
    """Block by block: clear of walls and roads, with habitat and ground height."""
    out = []
    for y in range(-14000, 12000, BLOCK):
        for x in range(-8000, 12000, BLOCK):
            m = (t["e"] >= x) & (t["e"] < x + BLOCK) & (t["n"] >= y) & (t["n"] < y + BLOCK)
            if not m.any():
                continue
            a = pick(t, m)
            site = Site((x - 60, y - 60, x + BLOCK + 60, y + BLOCK + 60))
            e, n = site.clear(a["e"], a["n"])
            moved = np.hypot(e - a["e"], n - a["n"])
            ok = (moved <= np.maximum(1.4, a["radius"] * 0.85)) & ~site.blocked(e, n)
            a["e"], a["n"] = e, n
            place, shore = habitat(site, a)
            # Mapped water includes the flooded woods along the river; open water is what the survey saw as water.
            ok &= shore > (-3 if core else -1.5)
            a["place"], a["shore"] = place, shore
            out.append(pick(a, ok))
    return join(out)


def heights(t):
    g = sample(RAW / "ground/r0_1m.tif", t["e"], t["n"])
    f = sample(RAW / "ground/r1_4m.tif", t["e"], t["n"])
    g = np.where(np.isfinite(g), g, f)
    g = np.where(np.isfinite(g), g, t["ground"])
    return g - GAUGE_ZERO


def clumps(t, keep):
    """Closed forest away from the places people look at becomes groups: a patch of canopy, nine trees or forty-six."""
    m = ~keep & (t["cover"] > 0.62) & (t["height"] > 8)
    rest = pick(t, ~m)
    s = pick(t, m)
    out = []
    for size, name, least in ((84.0, "wood", 26), (29.0, "grove", 3.2)):
        if not len(s["e"]):
            break
        ix, iy = np.floor(s["e"] / size).astype(np.int64), np.floor(s["n"] / size).astype(np.int64)
        key = ix * 100003 + iy
        u, back, count = np.unique(key, return_inverse=True, return_counts=True)
        area = np.bincount(back, np.pi * s["radius"] ** 2) / size**2
        full = area > (0.82 if name == "wood" else 0.45)
        mean = lambda k: np.bincount(back, s[k]) / count
        top = np.maximum.reduceat(s["height"][np.argsort(back, kind="stable")], np.r_[0, np.cumsum(count)[:-1]])
        g = {k: mean(k)[full] for k in s if k not in ("place",)}
        g["height"] = top[full] * 0.98
        g["radius"] = np.full(full.sum(), size / 2 * 1.06)
        g["place"] = np.full(full.sum(), "bottom", dtype=object)
        g["kind"] = np.where(g["ever"] > 0.5, "pines", name).astype(object)
        out.append(g)
        s = pick(s, ~full[back])
    s["kind"] = np.full(len(s["e"]), None, dtype=object)
    rest["kind"] = np.full(len(rest["e"]), None, dtype=object)
    return join([rest, s]), join(out) if out else None


def write_tiles(path, t, model, level):
    """One file of tiles; see decodeTrees in src/workers/trees.decode.ts."""
    s = tile_size(level)
    tx, ty = np.floor((t["e"] - ROOT_MIN) / s).astype(np.int64), np.floor((t["n"] - ROOT_MIN) / s).astype(np.int64)
    qe, qn = np.round((t["e"] - ROOT_MIN - tx * s) * 8).astype(np.int64), np.round((t["n"] - ROOT_MIN - ty * s) * 8).astype(np.int64)
    m = np.zeros(len(qe), np.int64)
    for b in range(14):
        m |= ((qe >> b) & 1) << (2 * b) | ((qn >> b) & 1) << (2 * b + 1)
    o = np.lexsort((m, tx, ty))
    tx, ty, qe, qn = tx[o], ty[o], qe[o], qn[o]
    g = np.round(t["foot"][o] / 0.05).astype(np.int64)
    first = np.r_[True, (tx[1:] != tx[:-1]) | (ty[1:] != ty[:-1])]
    at = np.flatnonzero(first)
    count = np.diff(np.r_[at, len(o)])
    zig = lambda v: ((v << 1) ^ (v >> 63)).astype(np.uint16)
    step = lambda v: np.where(first, v, v - np.r_[0, v[:-1]])
    planes = []
    for v in (zig(step(qe)), zig(step(qn)), zig(step(g))):
        planes += [(v & 255).astype(np.uint8), (v >> 8).astype(np.uint8)]
    planes += [np.clip(np.round(t["height"][o] / 0.2), 5, 255).astype(np.uint8), np.clip(np.round(t["radius"][o] / 0.2), 3, 255).astype(np.uint8), model[o].astype(np.uint8)]
    head = np.array([MAGIC, len(at), len(o), 0], np.int32)
    dirs = np.column_stack([np.full(len(at), level), tx[at], ty[at], count]).astype(np.int32)
    data = gz(head.tobytes() + dirs.tobytes() + np.stack(planes).tobytes())
    path.write_bytes(data)
    return len(o), len(data)


def models(t):
    """Model number, brightness and mistletoe in one byte."""
    v = noise(t["e"], t["n"], 21)
    m = np.array([FIRST[k] + int(COUNT[k] * x) for k, x in zip(t["kind"], v)])
    b = t["bright"]
    tint = np.digitize(b, np.nanquantile(b, (0.2, 0.5, 0.8))) if len(b) > 20 else np.ones(len(b), int)
    host = np.isin(t["kind"], ("oak", "vase", "upright", "bottom")) & (t["height"] > 13)
    ball = host & (noise(t["e"], t["n"], 31) < 0.24)
    return m | tint << 5 | ball.astype(int) << 7


def publish():
    parts = []
    core = gather("r0")
    core["ever"] = evergreen(core, winter_green(core["e"], core["n"]))
    core = place_all(core, True)
    core["core"] = np.ones(len(core["e"]))
    parts.append(core)
    city = gather("city")
    if city:
        d = np.hypot(city["e"], city["n"] * 1.0)
        outside = ~((city["e"] >= R0[0]) & (city["e"] < R0[2]) & (city["n"] >= R0[1]) & (city["n"] < R0[3]))
        # Yards further out keep their larger trees.
        least = np.clip((d - 4000) / 4000, 0, 1)
        ok = outside & (d < FAR) & (city["radius"] > 1.3 + 1.1 * least) & (city["height"] > 3.5 + 2.5 * least)
        city = pick(city, ok)
        city["ever"] = evergreen(city, winter_green(city["e"], city["n"]))
        city = place_all(city, False)
        city["core"] = np.zeros(len(city["e"]))
        parts.append(city)
    t = join(parts)
    inside = lambda b: (t["e"] > b[0]) & (t["e"] < b[2]) & (t["n"] > b[1]) & (t["n"] < b[3])
    keep = inside((-2300, -3300, 3000, 3500)) | inside(OVERTON)
    single, groups = clumps(t, keep)
    single["kind"] = kinds(single, single["place"], single["ever"])
    for a in filter(None, (single, groups)):
        a["foot"] = heights(a)
    small = (single["height"] < 2.6) | ~np.isfinite(single["foot"])
    single = pick(single, ~small)
    names, n = np.unique(single["kind"].astype(str), return_counts=True)
    print(len(single["e"]), "single trees:", dict(zip(names.tolist(), n.tolist())))
    if groups:
        names, n = np.unique(groups["kind"].astype(str), return_counts=True)
        print(len(groups["e"]), "clumps:", dict(zip(names.tolist(), n.tolist())))
    np.savez_compressed(WORK / "planted.npz", **{k: single[k].astype(np.float32) for k in ("e", "n", "foot", "height", "radius", "ever", "young", "look")}, kind=single["kind"].astype(str))
    save(single, groups)


def save(single, groups):
    out = OUT / "trees"
    out.mkdir(parents=True, exist_ok=True)
    middle = (single["e"] > -2400) & (single["e"] < 2900) & (single["n"] > -3300) & (single["n"] < 3400)
    files, at = [], 0
    for name, a, level, priority in (("core.bin", pick(single, middle), 8, 1.3), ("city.bin", pick(single, ~middle), 8, 2.2), ("wide.bin", groups, 7, 2.6)):
        if a is None or not len(a["e"]):
            continue
        n, size = write_tiles(out / name, a, models(a), level)
        files.append({"name": name, "at": at, "count": n, "priority": priority})
        at += n
        print(name, n, "trees", size // 1024, "kB")
    (out / "index.json").write_text(json.dumps({"count": at, "files": files}, separators=(",", ":")))
