"""Rounds of the vehicles and walks of the people inside the fences.

Nobody has surveyed them. The points they pass are set by hand, at gates, roads, lots and yards; the way between them is found
on a map of all that stands there, so that nothing drives through a chiller or a wall, whatever is moved about later.
"""
import json

import cv2
import numpy as np
import rasterio
from rasterio.windows import from_bounds

from . import plan
from .heights import ground_at

KEPT = plan.FILE.with_name("published")
# east and north of the lower left corner, then of the upper right one
WINDOWS = {"one": (-9260, -9830, -8400, -8900), "two": (1540, -17000, 2900, -15950), "south": (1220, -18600, 2780, -16990)}


def samples(p, tri, step=0.6):
    """Points on every triangle, no two neighbours further apart than `step`."""
    a, b, c = p[tri[:, 0]], p[tri[:, 1]], p[tri[:, 2]]
    long = np.maximum(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1)), np.linalg.norm(c - b, axis=1))
    level = np.ceil(np.log2(np.maximum(long / step, 1))).astype(int)
    for k in np.unique(level):
        n = 1 << int(min(k, 10))
        i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
        w = np.stack([i[i + j <= n], j[i + j <= n]], 1) / n
        s = np.flatnonzero(level == k)
        for part in np.array_split(s, max(1, len(s) * len(w) // 200_000)):
            yield (a[part, None] + (b - a)[part, None] * w[None, :, :1] + (c - a)[part, None] * w[None, :, 1:]).reshape(-1, 3)


def mark(m, win, e, n):
    x, y = np.floor(e - win[0]).astype(int), np.floor(win[3] - n).astype(int)
    ok = (x >= 0) & (y >= 0) & (x < m.shape[1]) & (y < m.shape[0])
    m[y[ok], x[ok]] = 1


def remember(name, builders, origin):
    """Keeps a map of all cells in which a part of the site reaches between the knees and the roof of a van."""
    win = WINDOWS[name]
    m = np.zeros((win[3] - win[1], win[2] - win[0]), np.uint8)
    for b in builders:
        p = np.concatenate([q[:, :3] for q in b.p]).astype(float)
        tri = np.concatenate([np.asarray(i).reshape(-1, 3) for i in b.i])
        # Roofs are the largest faces by far and touch nobody: only what comes near the ground is looked at closely
        over = (p[:, 1] - plan.y(ground_at(p[:, 0] + origin[0], origin[1] - p[:, 2])))[tri]
        for s in samples(p, tri[(over.min(1) < 7) & (over.max(1) > 0)]):
            e, n = s[:, 0] + origin[0], origin[1] - s[:, 2]
            up = s[:, 1] - plan.y(ground_at(e, n))
            ok = (up > 0.3) & (up < 3.2)
            mark(m, win, e[ok], n[ok])
    KEPT.mkdir(exist_ok=True)
    np.save(KEPT / f"{name}.taken.npy", np.packbits(m))


def taken(name, groups):
    """That map with the machines, parked cars and fences added."""
    win = WINDOWS[name]
    shape = (win[3] - win[1], win[2] - win[0])
    m = np.unpackbits(np.load(KEPT / f"{name}.taken.npy"))[: shape[0] * shape[1]].reshape(shape)
    units = json.loads((KEPT / "units.json").read_text())
    for g in groups:
        if g["site"] != name:
            continue
        w, _, l = units[g["unit"]]["size"]
        x, z = np.meshgrid(np.linspace(-w, w, int(4 * w) + 2), np.linspace(-l, l, int(4 * l) + 2))
        at = np.asarray(g["at"], float)
        a = np.radians(at[:, 3])[:, None]
        e = at[:, 0, None] + x.ravel() * np.cos(a) - z.ravel() * np.sin(a)
        n = at[:, 2, None] - x.ravel() * np.sin(a) - z.ravel() * np.cos(a)
        mark(m, win, e.ravel(), n.ravel())
    return m


def fence(m, name, path):
    pts, _ = plan.along(path, 0.5)
    mark(m, WINDOWS[name], pts[:, 0], pts[:, 1])


def ease(name, m, need):
    """What a step costs in every cell, below zero where nobody gets through."""
    win = WINDOWS[name]
    room = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    e, n = np.meshgrid(np.arange(win[0], win[2]) + 0.5, np.arange(win[3], win[1], -1) - 0.5)
    y = ground_at(e, n).astype(np.float32)
    steep = np.hypot(*np.gradient(cv2.GaussianBlur(y, (0, 0), 2.0)))
    with rasterio.open(plan.FILE.with_name("site_albedo_030.tif")) as d:
        green = d.read(4, window=from_bounds(*win, d.transform), out_shape=m.shape, resampling=rasterio.enums.Resampling.average, boundless=True, fill_value=0)
    cost = 1 + 6 * np.clip((need + 2.6 - room) / 2.6, 0, 1) ** 2 + 5 * (green > 80) + 40 * np.clip(steep - 0.07, 0, 0.2)
    cost[(room < need) | (steep > 0.3)] = -1
    return cost, room


def way(name, cost, room, points, closed, need):
    """The way through `points`, rounded where there is room for it."""
    from skimage.graph import route_through_array

    win = WINDOWS[name]
    cells = []
    for p in points:
        c = np.array([win[3] - p[1], p[0] - win[0]]).astype(int)
        # A point that is taken moves to the nearest free cell
        r = 14
        a, b = np.maximum(c - r, 0), c + r
        part = cost[a[0] : b[0], a[1] : b[1]]
        i, j = np.nonzero(part > 0)
        if not len(i):
            raise ValueError(f"no room near {p}")
        k = np.argmin((i + a[0] - c[0]) ** 2 + (j + a[1] - c[1]) ** 2)
        cells.append((int(i[k] + a[0]), int(j[k] + a[1])))
    out = []
    for a, b in zip(cells, cells[1:] + (cells[:1] if closed else [])):
        path, _ = route_through_array(cost, a, b, fully_connected=True, geometric=True)
        out += path[:-1] if closed or b != cells[-1] else path
    q = np.array(out, float)
    p = np.column_stack([win[0] + q[:, 1] + 0.5, win[3] - q[:, 0] - 0.5])
    best = p
    for sigma in (6, 4, 2.5, 1.5):
        s = smooth(p, sigma, closed)
        x, y = np.floor(s[:, 0] - win[0]).astype(int), np.floor(win[3] - s[:, 1]).astype(int)
        best = s
        if room[y, x].min() >= need - 0.35:
            break
    return best


def smooth(p, sigma, closed):
    k = int(sigma * 3)
    w = np.exp(-0.5 * (np.arange(-k, k + 1) / sigma) ** 2)
    w /= w.sum()
    if closed:
        q = np.concatenate([p[-k:], p, p[:k]])
    else:
        q = np.concatenate([2 * p[0] - p[k:0:-1], p, 2 * p[-1] - p[-2 : -k - 2 : -1]])
    return np.stack([np.convolve(q[:, i], w, "valid") for i in (0, 1)], 1)


def thin(p, closed, slack=0.12, longest=16.0):
    """Fewer points for the same way."""
    q = np.concatenate([p, p[:1]]) if closed else p
    keep = [0]
    i = 0
    while i < len(q) - 1:
        j = i + 1
        run = np.linalg.norm(q[j] - q[i])
        while j + 1 < len(q):
            d = q[j + 1] - q[i]
            l = np.linalg.norm(d)
            if l > longest or l < 1e-6:
                break
            part = q[i + 1 : j + 1] - q[i]
            if np.abs(part[:, 0] * d[1] - part[:, 1] * d[0]).max() / l > slack:
                break
            j += 1
        keep.append(j)
        i = j
        del run
    return q[keep[:-1]] if closed else q[keep]


CAR, LORRY = [(0.74, 0.75, 0.74), (0.74, 0.75, 0.74), (0.13, 0.135, 0.14), (0.012, 0.012, 0.014), (0.38, 0.39, 0.40), (0.24, 0.022, 0.018), (0.05, 0.085, 0.16)], [(0.5, 0.5, 0.5)]
KINDS = {  # width that must be free on either side, metres per second, length
    "pickup": (1.75, 4.6, 5.9),
    "dump_truck": (2.0, 4.2, 8.6),
    "mixer_truck": (2.0, 4.0, 9.4),
    "telehandler": (1.9, 2.4, 7.0),
    "worker": (0.75, 1.3, 0),
}

# site, phase, who and how many, round and round or to and fro, points to pass (east, north)
ROUTES = [
    # Round the halls of Colossus 1, since the western yard is no longer full of rented chillers
    ("one", "c1_rounds", {"pickup": 3}, True, [(-8680, -9240), (-8793, -9221), (-8925, -9242), (-8957, -9300), (-8967, -9420), (-8947, -9500), (-8923, -9560), (-8900, -9640), (-8793, -9640), (-8690, -9645), (-8646, -9600), (-8650, -9453), (-8650, -9400), (-8643, -9313)]),
    # From the staff gate to the entrance
    ("one", "c1_works", {"worker": 4}, False, [(-8514, -9384), (-8524, -9373), (-8600, -9374), (-8640, -9369), (-8651, -9368)]),
    # Round the hall on Tulane Road that is being fitted out
    ("two", "c2_works", {"pickup": 4, "dump_truck": 1}, True, [(1788, -16050), (1870, -16026), (1924, -16070), (1924, -16300), (1924, -16530), (1870, -16560), (1790, -16540), (1788, -16300)]),
    # Round the coolers in the yard where the shifts change
    ("two", "c2_works", {"telehandler": 2}, True, [(2057, -16088), (2126, -16088), (2126, -16190), (2113, -16232), (2075, -16250), (2058, -16235), (2057, -16180)]),
    # Round Macroharder, past its docks
    ("two", "c2_works", {"pickup": 5, "mixer_truck": 1}, True, [(2112, -16730), (2112, -16840), (2112, -16935), (2200, -16950), (2400, -16950), (2580, -16948), (2600, -16900), (2600, -16740), (2560, -16712), (2300, -16712), (2150, -16715)]),
    # Along the front of Macrohard, and beside the coolers
    ("two", "c2_works", {"worker": 5}, False, [(2192, -16572), (2290, -16572), (2384, -16572)]),
    ("two", "c2_works", {"worker": 3}, False, [(2030, -16205), (2030, -16150), (2030, -16110)]),
    # The temporary turbines, then the permanent ones
    ("south", "pp_temp", {"pickup": 4}, True, [(1925, -17955), (1925, -18100), (1927, -18235), (1870, -18252), (1790, -18245), (1750, -18200), (1750, -17975), (1800, -17956)]),
    ("south", "pp_temp", {"worker": 3}, False, [(1934, -17985), (1934, -18060), (1934, -18130)]),
    ("south", "pp_perm", {"telehandler": 1, "pickup": 1}, True, [(1868, -18337), (1925, -18337), (1928, -18450), (1925, -18550), (1868, -18550), (1868, -18450)]),
    ("south", "gr_works", {"pickup": 3}, True, [(1454, -17934), (1535, -17940), (1535, -18060), (1528, -18235), (1500, -18246), (1454, -18243), (1454, -18100)]),
    ("south", "spam_works", {"pickup": 2, "dump_truck": 1}, True, [(1576, -17150), (1576, -17295), (1660, -17297), (1702, -17280), (1702, -17125), (1640, -17138)]),
]


# What had left before the first of these rounds
GONE = ("c1_chillers_2025", "c1_chillers_north", "c1_batt_then", "c1_turbines_early", "c1_turbines_june", "c1_turbines_small")


def rounds(groups, fences):
    """All routes with their heights, as src/world/colossus/Rounds.ts reads them."""
    from .trucks import VESTS

    groups = [g for g in groups if g["phase"] not in GONE]
    out, maps = [], {}
    for site, phase, who, closed, points in ROUTES:
        if site not in maps:
            m = taken(site, groups)
            for path in fences[site]:
                fence(m, site, path)
            maps[site] = m
        kinds = list(who)
        need = max(KINDS[k][0] for k in kinds)
        cost, room = ease(site, maps[site], need)
        p = thin(way(site, cost, room, points, closed, need), closed)
        y = plan.y(ground_at(p[:, 0], p[:, 1]))
        at = np.round(np.stack([p[:, 0] * 20, y * 100, p[:, 1] * 20], 1)).astype(int).reshape(-1).tolist()
        first, total = 0, sum(who.values())
        for unit in kinds:
            _, speed, long = KINDS[unit]
            if len(kinds) > 1:  # on one way all keep the pace of the slowest, so that nobody runs into anybody
                speed = min(KINDS[k][1] for k in kinds)
            paints = [v for v, _ in VESTS] if unit == "worker" else CAR if unit == "pickup" else LORRY
            out.append({"site": site, "phase": phase, "unit": unit, "at": at, "closed": closed, "speed": speed, "count": who[unit], "first": first, "of": total, "paints": paints} | ({"long": long} if long else {}))
            first += who[unit]
    return out
