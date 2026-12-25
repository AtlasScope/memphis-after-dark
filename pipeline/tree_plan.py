"""From detected trees to what the browser loads: today's size and a kind for each, a place clear of walls and kerbs, and
tiles sorted for streaming. As far as the lidar reaches, and round the named places beyond it, every tree is one of its
own; further out, patches of canopy stand for a wood.

Position and height come from the lidar, crown width from the picture of June 2025 (tree_canopy.py), and whether a tree
keeps its leaves in winter from both. What a crown has grown in height since 2017 is a rule, and the kind is a judgement from
those measurements and the place: streets and yards of Memphis are willow oak and water oak, elm, sweetgum, tulip poplar,
crepe myrtle and Bradford pear; the river bottoms cottonwood, sycamore, silver maple, willow and bald cypress.
"""
from __future__ import annotations

import json
import zlib
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.enums import Resampling
from rasterio.windows import from_bounds
from scipy import ndimage

import tree_forms as tf
from common import GAUGE_ZERO, OUT, RAW, ROOT_MIN, tile_size
from tree_canopy import SOUTH, fork, measure, wanted
from tree_site import Site
from trees import FIELDS, R0, WORK

NAMES = [f.name for f in tf.FORMS for _ in f.seeds] + ["grove", "wood", "pines"]
FIRST = {n: NAMES.index(n) for n in dict.fromkeys(NAMES)}
COUNT = {n: NAMES.count(n) for n in FIRST}
SHAPE = {f.name: (f.height, f.radius) for f in tf.FORMS} | {"grove": (29, 15), "wood": (29, 42), "pines": (26, 13.5)}
BLOCK = 2000
MAGIC = 0x54524545
UNDER = 20  # added to the number of the first ten models where undergrowth stands beside the tree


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
    """How surely a tree keeps its leaves in winter, 0..1. Bare crowns stopped 1 to 4 % of the pulses in March 2017, so a
    fifth already means leaves; green in December supports it, but alone it may just as well be a winter lawn."""
    stop = np.clip((t["opaque"] - 0.12) / 0.42, 0, 1)
    dec = np.clip((green - 0.44) / 0.20, 0, 1)
    score = 0.62 * stop + 0.50 * dec * np.clip(t["opaque"] / 0.12, 0.3, 1)
    # Beyond the lidar December has to decide alone, and a winter lawn is as green as a magnolia: the lot decides, with the
    # odds that the lidar gives for a tree on ground that green.
    odds = np.interp(green, (0.45, 0.525, 0.575, 0.625, 0.70), (0.03, 0.10, 0.25, 0.48, 0.75))
    score = np.where(np.isnan(t["opaque"]), np.where(noise(t["e"], t["n"], 13) < odds, 0.8, 0.2), score)
    # A crown that fills a good part of a pixel of the satellite and leaves it brown is bare, whatever stopped the lidar.
    best = np.max([winter_green(t["e"] + x, t["n"] + y) for x in (-7, 0, 7) for y in (-7, 0, 7)], 0)
    score = np.where((best < 0.36) & (t["radius"] > 3), np.minimum(score, 0.3), score)
    return np.where(t["young"] > 0, 0.08, score)


# Weights of the kinds by place and height. Heights: under 7 m, 7 to 13 m, above.
MIX = {
    "street": ({"young": 5, "small": 4, "pear": 1}, {"pear": 3, "upright": 3, "oak": 2, "vase": 2, "small": 0.6}, {"oak": 6, "vase": 1.6, "upright": 2.4}),
    "yard": ({"small": 5, "young": 2, "shrub": 3}, {"upright": 3, "vase": 2.6, "pear": 1.4, "small": 2, "oak": 1.2}, {"oak": 4.4, "vase": 2.2, "upright": 3.4}),
    "park": ({"small": 5, "young": 4, "shrub": 1}, {"upright": 3.5, "small": 2.5, "vase": 2, "oak": 2}, {"oak": 4.6, "vase": 1.4, "upright": 4}),
    "bottom": ({"willow": 5, "shrub": 5}, {"willow": 5, "bottom": 4, "vase": 1.5, "upright": 0.6}, {"bottom": 7.6, "upright": 1.2, "vase": 1.2, "cypress": 0.35}),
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
            fit = np.stack([np.exp(-((slim[m] - np.log(SHAPE[a][1] / SHAPE[a][0])) ** 2) / 0.11) for a in names], 1)
            p = fit * np.array([weights[a] for a in names]) + 1e-6
            c = np.cumsum(p, 1) / p.sum(1, keepdims=True)
            out[m] = np.array(names, dtype=object)[(c < pick[m][:, None]).sum(1).clip(0, len(names) - 1)]
    green = ever > 0.5
    tall = (t["skirt"] > 0.4) & (h > 9) | (h > 17.5)
    broad = r / np.maximum(h, 1) > 0.3
    # A broad one is an old magnolia; what is broad and too tall for that is several pines.
    tall &= (r / np.maximum(h, 1) < 0.4) | (h > 21)
    out[green & tall] = "pine"
    out[green & ~tall & broad & (h > 5)] = "magnolia"
    out[green & ~tall & ~(broad & (h > 5))] = "cedar"
    # In the bottoms, green in winter means privet and vines on low growth, seldom a conifer.
    low = green & np.isin(place, ("bottom", "shore", "swamp")) & (h < 5.5)
    out[low] = "shrub"
    # A shrub drawn at the size of a tree would have leaves like plates.
    out[(h < 3.5) & np.isin(place, ("bottom", "shore", "swamp"))] = "shrub"
    out[(out == "shrub") & (h > 5.5)] = "cedar"
    out[(out == "cedar") & ~green] = np.where(np.isin(place, ("bottom", "shore", "swamp")), "willow", "small")[(out == "cedar") & ~green]
    return out


# How much wider for its height than its model a tree of each kind may be, before it is more likely several.
WIDEST = {"oak": 1.7, "vase": 1.65, "upright": 1.6, "bottom": 1.6, "willow": 1.4, "cypress": 1.6, "pine": 1.4, "magnolia": 1.45, "small": 1.5, "pear": 1.4,
          "cedar": 1.4, "young": 1.6, "shrub": 1.25}


def parted(t):
    """What the survey drew as one crown may be several, and a model pulled much wider than it was grown looks like a bean or a
    lollipop: two to four trees of the kind that fill the same circle take its place, as far as walls and roads let them."""
    pull = t["radius"] / (np.array([SHAPE[k][1] / SHAPE[k][0] for k in t["kind"]]) * t["height"])
    most = np.array([WIDEST[k] for k in t["kind"]])
    # Beds of Tom Lee Park have their sizes from the plan; thickets that only the picture shows were laid as wide discs.
    wide = (pull > most) & ((t["young"] == 0) | np.isin(t["kind"], ("shrub", "willow")))
    a = pick(t, wide)
    n = np.clip(np.ceil((pull / most)[wide] ** 2 * 1.2), 2, 4).astype(int)
    parts = []
    for j in range(4):
        m = n > j
        p = pick(a, m)
        turn = 2 * np.pi * (noise(p["e"], p["n"], 41) + (j + 0.5 * noise(p["e"], p["n"], 42 + j)) / n[m])
        size = np.array([1, 1, 0.66, 0.58, 0.53])[n[m]] * (0.88 + 0.24 * noise(p["e"], p["n"], 46 + j))
        off = p["radius"] * np.clip(1 - size, 0.2, 0.6)
        up = 1.0 if j == 0 else 0.76 + 0.24 * noise(p["e"], p["n"], 50 + j)
        parts.append(p | {"e": p["e"] + np.cos(turn) * off, "n": p["n"] + np.sin(turn) * off, "radius": p["radius"] * size, "height": p["height"] * up})
    parts = join(parts)
    placed = place_all(parts)
    print(f"{wide.sum()} crowns too wide for one tree became {len(placed['e'])} trees of {len(parts['e'])} tried")
    return join((pick(t, ~wide), {k: placed[k] for k in t}))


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
    return place, shore, wild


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


def place_block(job):
    x, y, a = job
    site = Site((x - 60, y - 60, x + BLOCK + 60, y + BLOCK + 60))
    e, n = site.clear(a["e"], a["n"])
    moved = np.hypot(e - a["e"], n - a["n"])
    ok = (moved <= np.maximum(1.4, a["radius"] * 0.85)) & ~site.blocked(e, n)
    a["e"], a["n"] = e, n
    place, shore, wild = habitat(site, a)
    # Mapped water includes the flooded woods along the river; open water is what the survey saw as water.
    ok &= shore > np.where(a["core"] > 0, -3, -1.5)
    a["place"], a["shore"], a["wild"] = place, shore, wild
    # Under the big trees of a wood grows a thicket, which the browser adds: one sapling or bush a tree.
    a["under"] = wild & (a["height"] > 8) & (a["cover"] > 0.45) & (shore > 7)
    k = np.flatnonzero(a["under"])
    a["under"][k] = site.room(e[k], n[k], 5.0)
    return pick(a, ok)


def place_all(t):
    """Block by block: clear of walls and roads, with habitat and ground height."""
    jobs = []
    for y in range(-18000, 10000, BLOCK):
        for x in range(-12000, 12000, BLOCK):
            m = (t["e"] >= x) & (t["e"] < x + BLOCK) & (t["n"] >= y) & (t["n"] < y + BLOCK)
            if m.any():
                jobs.append((x, y, pick(t, m)))
    with fork.Pool(2) as p:
        return join(p.map(place_block, jobs, chunksize=1))


def heights(t):
    g = sample(RAW / "ground/r0_1m.tif", t["e"], t["n"])
    f = sample(RAW / "ground/r1_4m.tif", t["e"], t["n"])
    g = np.where(np.isfinite(g), g, f)
    g = np.where(np.isfinite(g), g, t["ground"])
    return g - GAUGE_ZERO


def level(t):
    """Whether the ground about a tree is even enough for undergrowth to stand on the height of its foot."""
    z = [sample(RAW / "ground/r1_4m.tif", t["e"] + x, t["n"] + y) for x, y in ((0, 0), (4, 0), (-4, 0), (0, 4), (0, -4))]
    return np.nanmax(np.abs(np.stack(z[1:]) - z[0]), 0) < 0.7


def measured(t):
    """What the crown map says about these trees. That takes a quarter of an hour, so it is kept until the map or the trees change."""
    path = WORK / "measured.npz"
    mark = np.array([len(t["e"]), t["e"].sum(), t["n"].sum(), t["radius"].sum(), (WORK / "canopy.tif").stat().st_mtime])
    if path.exists():
        z = np.load(path)
        if np.array_equal(z["mark"], mark):
            return z["wide"], z["own"], z["new"]
    wide, own, new = measure(t)[:3]
    np.savez_compressed(path, mark=mark, wide=wide, own=own, new=new)
    return wide, own, new


def todays(t):
    """The lidar's trees as the picture of June 2025 shows them: as wide as they are now and a little taller for it, without
    those that are gone, and with those it never saw. Heights are a rule: the lidar of the east bank is from 2017."""
    r, h, young, west = t["radius"], t["height"], t["young"] > 0, t["e"] < -900
    wide, own, new = measured(t)
    now = np.where(young, np.clip(wide, r, 1.2 * r + 0.6), np.clip(wide, 0.85 * r, 1.35 * r + 2.6))
    up = np.minimum(np.where(west | young, 0.3, 1.3) * np.maximum(now - r - 0.4, 0), 3.6) * np.exp(-h / 28)
    gone = ~young & (r > 2) & (own < 0.12)
    # Shade on a lawn passes for a small crown, but never for a certain one.
    new = new[(new[:, 4] > 195) & (new[:, 3] > 2.5) & wanted(new[:, 0], new[:, 1])]
    print(f"crowns {np.median(r[~young]):.2f} m wide in the lidar, {np.median(now[~young & ~gone]):.2f} m now; {gone.sum()} gone, {len(new)} new; median growth {np.median(up[~young]):.2f} m")
    t = pick(t | {"radius": now, "height": h + up}, ~gone)
    e, n, h, r = new[:, :4].T
    z = np.load(WORK / "cover_12m.npz")
    cell = lambda a: a[np.clip(((z["top"] - n) / z["cell"]).astype(int), 0, a.shape[0] - 1), np.clip(((e - z["left"]) / z["cell"]).astype(int), 0, a.shape[1] - 1)]
    one = np.ones(len(e))
    see = np.mean([sample(RAW / "imagery/r1_2025_120.tif", e, n, band=b) for b in (1, 2, 3)], 0)
    add = {"e": e, "n": n, "height": h, "radius": r, "ground": sample(RAW / "ground/r1_4m.tif", e, n), "skirt": 0.2 + 0.4 * noise(e, n, 14), "opaque": np.nan * one, "ndvi": 0.3 * one, "bright": see}
    add |= {"cover": cell(ndimage.uniform_filter(z["cover"], 5)), "look": one, "young": 0 * one, "core": ((e > R0[0]) & (e < R0[2]) & (n > R0[1]) & (n < R0[3])).astype(float)}
    return join((t, {k: add[k] for k in t}))


def wider():
    """Canopy beyond the single trees, from the map learned from the June picture: patches of forest and wooded yards."""
    z = np.load(WORK / "cover_12m.npz")
    left, top, cell, k, q = float(z["left"]), float(z["top"]), float(z["cell"]), 8, 6
    H, W = z["cover"].shape
    H, W = H // q * q, (W - k) // k * k
    y, x = np.mgrid[0:H, 0:W]
    # Every other row stands in the gaps of the one before, like oranges in a box: that closes a wood with the least overlap.
    x = x + (y // q % 2) * (k // 2)
    e, n = left + (x + 0.5) * cell, top - (y + 0.5) * cell
    c = np.where(wanted(e, n, -20), 0, np.clip(z["cover"][y, x], 0, 1))
    box = lambda a: a.reshape(H // q, q, W // k, k)
    share, total = box(c).mean((1, 3)), np.maximum(box(c).sum((1, 3)), 1e-6)
    ok = share > 0.11
    # The trees of a cell as one patch about their own middle, and never quite in line with the next.
    mid = lambda a: (box(c * a).sum((1, 3)) / total)[ok]
    t = {"e": mid(e), "n": mid(n), "height": mid(z["height"][y, x]) * 1.18}
    t["radius"] = np.sqrt(share[ok] * k * q * cell**2 / (0.82 * np.pi)) * (1 + 0.16 * noise(t["e"], t["n"], 6))
    t |= {a: t[a] + 11 * (noise(t["e"], t["n"], i) - 0.5) for a, i in (("e", 4), ("n", 5))}
    t["ever"] = np.clip((winter_green(t["e"], t["n"]) - 0.36) / 0.22, 0, 1)
    t["height"] = np.clip(t["height"] * (0.8 + 0.35 * noise(t["e"], t["n"], 8)), 5, 38)
    t["kind"] = np.where(t["ever"] > 0.5, "pines", "wood").astype(object)
    t["bright"] = 0.5 + 0.5 * noise(t["e"], t["n"], 9)
    return t


def brush(like):
    """Weeds, vines and saplings, as high as a man by June, close the wild banks of the river wherever no crown does. The picture
    of June 2025 shows where, as light green that is neither lawn nor crown; the single plants and their heights are made up."""
    c, (x0, y0, x1, y1) = 4, (-1700, R0[1], 700, R0[3])
    shape = ((y1 - y0) // c, (x1 - x0) // c)

    def read(path, band=1):
        with rasterio.open(path) as d:
            return d.read(band, window=from_bounds(x0, y0, x1, y1, d.transform), out_shape=shape, resampling=Resampling.average).astype(np.float32)

    red, near = (read(RAW / "imagery/r0_2025_030.tif", b) for b in (1, 4))
    crown = read(WORK / "canopy.tif") / 255
    # surface.py knows the lawns, the fields and what is paved, in cells of 2 m.
    code = np.asarray(Image.open(OUT / "ground/surface.webp").convert("L"))[1::2, 1::2][:, (x0 - R0[0]) // c :][:, : shape[1]]
    grown = ((near - red) / np.maximum(near + red, 12) > 0.25) & (crown < 0.35) & (ndimage.uniform_filter(crown, 5) < 0.5) & np.isin(code, (0, 2, 3, 5, 6, 7))
    n, e = np.mgrid[y0 + 1.1 : y1 : 2.2, x0 + 1.2 : x1 : 2.4]
    e[1::2] += 1.2
    e, n = e.ravel(), n.ravel()
    e, n = e + 1.9 * (noise(e, n, 61) - 0.5), n + 1.9 * (noise(e, n, 62) - 0.5)
    ok = grown[((y1 - n) / c).astype(int).clip(0, shape[0] - 1), ((e - x0) / c).astype(int).clip(0, shape[1] - 1)]
    e, n = e[ok], n[ok]
    ground = sample(RAW / "ground/r1_4m.tif", e, n)
    low = ground - GAUGE_ZERO < 13.5  # as in habitat()
    e, n, ground = e[low], n[low], ground[low]
    one = np.ones(len(e))
    t = {k: 0 * one for k in like} | {"e": e, "n": n, "height": 2.2 * one, "radius": 1.6 * one, "ground": ground, "look": one, "young": one, "core": one}
    t = place_all(t)
    t = pick(t, np.isin(t["place"], ("bottom", "shore", "swamp")))
    # It grows in clumps, highest in their middle and so close that no plant shows as a ball, with young willows and a few
    # saplings that have got ahead of the rest. Between the clumps are only grass and vines.
    clump = 0.6 * patchy(t["e"], t["n"], 19, 64) + 0.4 * patchy(t["e"], t["n"], 7, 65)
    t, clump = pick(t, clump > 0.40), clump[clump > 0.40]
    e, n = t["e"], t["n"]
    h, ahead, sort = 1.4 + 4.4 * (clump - 0.40) * (0.4 + 1.2 * noise(e, n, 66)), noise(e, n, 69) < 0.045, noise(e, n, 67)
    willow = (h > 2.6) & (sort < 0.6)
    t["height"] = np.where(ahead, 3.8 + 3.4 * noise(e, n, 70), h)
    t["radius"] = np.where(ahead, 0.3 * t["height"], np.where(willow, 0.55 * h + 0.4, 0.8 * h + 0.6))
    t["kind"] = np.where(ahead, np.where(sort < 0.5, "willow", "upright"), np.where(willow, "willow", "shrub")).astype(object)
    t["bright"] = 60 + 195 * noise(e, n, 68)
    print(len(t["e"]), "plants of brush on the banks of the river")
    return {k: t[k] for k in like}


def squeeze(data):
    """gzip for numbers that are mostly small differences: up to 6 % less than with the usual strategy."""
    z = zlib.compressobj(9, zlib.DEFLATED, 31, 8, zlib.Z_FILTERED)
    return z.compress(data) + z.flush()


def write_tiles(path, t, model, level, coarse=(1, 1, 1, 1)):
    """One file of tiles; see decodeTrees in src/workers/trees.decode.ts. Trees seen from afar are rounded to a multiple
    (`coarse`: place, foot, height, radius) of the steps of the format, which packs better."""
    s = tile_size(level)
    whole = lambda v, step, k: np.round(v / (step * k)).astype(np.int64) * k
    tx, ty = np.floor((t["e"] - ROOT_MIN) / s).astype(np.int64), np.floor((t["n"] - ROOT_MIN) / s).astype(np.int64)
    qe, qn = whole(t["e"] - ROOT_MIN - tx * s, 0.125, coarse[0]), whole(t["n"] - ROOT_MIN - ty * s, 0.125, coarse[0])
    m = np.zeros(len(qe), np.int64)
    for b in range(14):
        m |= ((qe >> b) & 1) << (2 * b) | ((qn >> b) & 1) << (2 * b + 1)
    o = np.lexsort((m, tx, ty))
    tx, ty, qe, qn = tx[o], ty[o], qe[o], qn[o]
    g = whole(t["foot"][o], 0.05, coarse[1])
    first = np.r_[True, (tx[1:] != tx[:-1]) | (ty[1:] != ty[:-1])]
    at = np.flatnonzero(first)
    count = np.diff(np.r_[at, len(o)])
    zig = lambda v: ((v << 1) ^ (v >> 63)).astype(np.uint16)
    step = lambda v: np.where(first, v, v - np.r_[0, v[:-1]])
    planes = []
    for v in (zig(step(qe)), zig(step(qn)), zig(step(g))):
        planes += [(v & 255).astype(np.uint8), (v >> 8).astype(np.uint8)]
    planes += [np.clip(whole(t["height"][o], 0.2, coarse[2]), 5, 255).astype(np.uint8), np.clip(whole(t["radius"][o], 0.2, coarse[3]), 3, 255).astype(np.uint8), model[o].astype(np.uint8)]
    head = np.array([MAGIC, len(at), len(o), 0], np.int32)
    dirs = np.column_stack([np.full(len(at), level), tx[at], ty[at], count]).astype(np.int32)
    data = squeeze(head.tobytes() + dirs.tobytes() + np.stack(planes).tobytes())
    path.write_bytes(data)
    return len(o) + int(((model & 31) >= UNDER).sum()), len(data)


def models(t):
    """Model number, brightness and mistletoe in one byte."""
    v = noise(t["e"], t["n"], 21)
    m = np.array([FIRST[k] + int(COUNT[k] * x) for k, x in zip(t["kind"], v)])
    if "under" in t:
        m = np.where(t["under"].astype(bool) & (m < FIRST["pine"]), m + UNDER, m)
    b = t["bright"]
    tint = np.digitize(b, np.nanquantile(b, (0.2, 0.5, 0.8))) if len(b) > 20 else np.ones(len(b), int)
    host = np.isin(t["kind"], ("oak", "vase", "upright", "bottom")) & (t["height"] > 13)
    ball = host & (noise(t["e"], t["n"], 31) < 0.24)
    # On small plants the same bit marks the wild and the native ones: redbuds, not crepe myrtles, and bushes that winter bares.
    wild = np.isin(t["place"], ("bottom", "shore", "swamp")) | t["wild"].astype(bool) if "wild" in t else np.zeros(len(b), bool)
    own = (t["kind"] == "small") & (wild | (t["young"] > 0)) | (t["kind"] == "shrub") & wild & (t["ever"] <= 0.5) if "wild" in t else wild
    return m | tint << 5 | (ball | own).astype(int) << 7


def publish(out=None):
    core, city = gather("r0"), gather("city")
    inside = lambda t, b: (t["e"] >= b[0]) & (t["e"] < b[2]) & (t["n"] >= b[1]) & (t["n"] < b[3])
    city = pick(city, ~inside(city, R0) & wanted(city["e"], city["n"]))
    core["core"], city["core"] = np.ones(len(core["e"])), np.zeros(len(city["e"]))
    single = todays(join((core, city)))
    # Yards further out keep their larger trees.
    least = np.where(inside(single, SOUTH), 1.0, np.clip((np.hypot(single["e"], single["n"]) - 3500) / 4000, 0, 1))
    single = pick(single, (single["core"] > 0) | (single["radius"] > 1.5 + 1.3 * least) & (single["height"] > 4.0 + 3.0 * least))
    single["ever"] = evergreen(single, winter_green(single["e"], single["n"]))
    single = place_all(single)
    single["kind"] = kinds(single, single["place"], single["ever"])
    # Crepe myrtles and Bradford pears are planted; what is as small as they are in a wood is a young tree.
    k, wild = single["kind"], single["wild"].astype(bool)
    single["kind"] = np.where(wild & (k == "small"), "young", np.where(wild & (k == "pear"), "upright", k))
    single = parted(single)
    slim = np.array([SHAPE[k][1] / SHAPE[k][0] for k in single["kind"]])
    single["radius"] = np.minimum(single["radius"], 1.7 * slim * single["height"])
    single = join((single, brush(single)))
    beyond = wider()
    beyond["ground"] = np.full(len(beyond["e"]), np.nan)
    for a in (single, beyond):
        a["foot"] = heights(a)
    single["under"] &= level(single)
    small = (single["height"] < np.where(single["young"] > 0, 1.4, 2.6)) | ~np.isfinite(single["foot"])
    single = pick(single, ~small)
    names, n = np.unique(single["kind"].astype(str), return_counts=True)
    print(len(single["e"]), "single trees:", dict(zip(names.tolist(), n.tolist())))
    beyond = pick(beyond, np.isfinite(beyond["foot"]))
    names, n = np.unique(beyond["kind"].astype(str), return_counts=True)
    print(len(beyond["e"]), "beyond:", dict(zip(names.tolist(), n.tolist())))
    np.savez_compressed(WORK / "planted.npz", **{k: single[k].astype(np.float32) for k in ("e", "n", "foot", "height", "radius", "ever", "young", "look")}, kind=single["kind"].astype(str))
    save(single, beyond, Path(out) if out else OUT / "trees")


def save(single, beyond, out):
    out.mkdir(parents=True, exist_ok=True)
    middle = (single["e"] > -2400) & (single["e"] < 2900) & (single["n"] > -3300) & (single["n"] < 3400)
    files, at = [], 0
    city = pick(single, ~middle)
    fine = np.where(np.hypot(city["e"], city["n"]) < 5000, 2, 4)
    parts = (("core.bin", pick(single, middle), 8, 1.3, (1, 1, 1, 1)), ("city.bin", city, 8, 2.2, (fine, 2, 2, 2)), ("wide.bin", beyond, 6, 2.6, (16, 5, 5, 5)))
    for name, a, level, priority, coarse in parts:
        n, size = write_tiles(out / name, a, models(a), level, coarse)
        files.append({"name": name, "at": at, "count": n, "priority": priority})
        at += n
        print(name, n, "trees", size // 1024, "kB")
    (out / "index.json").write_text(json.dumps({"count": at, "files": files}, separators=(",", ":")))
