"""Keeps recorded boats on the water that the scene shows.

The positions are true, but the ground under them is not always of the same year: bars wander, slips are dredged, and a
crew boat goes home on a trailer. So a boat is never drawn on ground that is dry at the lowest stage its day is played at:
positions far from any water are dropped, silences are bridged through the water, and paths are eased off the banks.
"""

import json
import math

import numpy as np

from common import GAUGE_ZERO, OUT, RAW
from river_places import DOCKS, FLEETS

CELL = 8.0
WEST, NORTH, EAST, SOUTH = -18400.0, 17600.0, 7200.0, -19200.0
FLOAT = 0.8  # metres of water that count as afloat; the ground below is only as good as its survey
COARSE = 3  # cells to a side of the squares in which a way through the water is looked for


class Water:
    """Depth of the scene's river at one stage, with the moored rafts taken out of it."""

    def __init__(self, stage):
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.windows import from_bounds
        from scipy.ndimage import distance_transform_edt

        with rasterio.open(RAW / "ground" / "r1_4m.tif") as src:
            shape = (round((NORTH - SOUTH) / CELL), round((EAST - WEST) / CELL))
            ground = src.read(1, window=from_bounds(WEST, SOUTH, EAST, NORTH, src.transform), out_shape=shape, resampling=Resampling.average) - GAUGE_ZERO
        depth = (stage * 0.3048 + self.fall(shape) - ground).astype("float32")
        depth[~np.isfinite(depth)] = -99
        depth[self.rafts(shape)] = -5
        self.deep = depth > FLOAT
        # Metres to the nearest water a hull fits into, and which cell that is.
        roomy = distance_transform_edt(self.deep) * CELL > 9
        away, near = distance_transform_edt(~roomy, return_indices=True)
        self.away, self.near = (away * CELL).astype("float32"), near.astype("int16")
        # The same in squares of 24 metres for finding ways: the middle of the water is cheap, its edges are not.
        rows, cols = (shape[0] // COARSE) * COARSE, (shape[1] // COARSE) * COARSE
        share = self.deep[:rows, :cols].reshape(rows // COARSE, COARSE, cols // COARSE, COARSE).mean(axis=(1, 3))
        inside = distance_transform_edt(share > 0.6) * CELL * COARSE
        self.cost = np.where(share > 0.6, 1 + 5 * np.exp(-inside / 45), 90).astype("float32")

    @staticmethod
    def fall(shape):
        """Height of the surface above the one at the gauge, as src/world/River.ts blends it, on the grid."""
        course = np.array(json.loads((OUT / "water" / "river.json").read_text())["course"], dtype=float)
        step = 32
        e = WEST + (np.arange(0, shape[1] + step, step) + 0.5) * CELL
        n = NORTH - (np.arange(0, shape[0] + step, step) + 0.5) * CELL
        ee, nn = np.meshgrid(e, n)
        total, weights = np.zeros(ee.shape), np.zeros(ee.shape)
        for x, y, h in course:
            w = 1 / ((ee - x) ** 2 + (nn - y) ** 2 + 90000) ** 2
            total += h * w
            weights += w
        coarse = total / weights
        r, c = np.arange(shape[0]) / step, np.arange(shape[1]) / step
        i, j = r.astype(int), c.astype(int)
        u, v = (r - i)[:, None], (c - j)[None, :]
        a, b, d, f = coarse[np.ix_(i, j)], coarse[np.ix_(i, j + 1)], coarse[np.ix_(i + 1, j)], coarse[np.ix_(i + 1, j + 1)]
        return ((a * (1 - v) + b * v) * (1 - u) + (d * (1 - v) + f * v) * u).astype("float32")

    def rafts(self, shape):
        """Cells under moored barges and floating docks, which other boats go around."""
        taken = np.zeros(shape, bool)
        size = {"hopper": (59.6, 10.67), "tank": (90.8, 16.46), "deck": (59.4, 10.67)}
        boxes = [(e, n, h, rows * size[kind][0], abreast * size[kind][1]) for _, e, n, h, rows, abreast, kind, _ in FLEETS]
        boxes += [(e, n, h, 73.0, 25.0) for model, e, n, h, _ in DOCKS if model.startswith("cover")]
        for e, n, h, long, wide in boxes:
            c, s = math.cos(math.radians(h)), math.sin(math.radians(h))
            reach = math.hypot(long, wide) / 2 + CELL
            r0, c0 = self.cell(e - reach, n + reach)
            r1, c1 = self.cell(e + reach, n - reach)
            rr, cc = np.mgrid[int(r0) : int(r1) + 1, int(c0) : int(c1) + 1]
            x, y = WEST + (cc + 0.5) * CELL - e, NORTH - (rr + 0.5) * CELL - n
            inside = (np.abs(x * s + y * c) < long / 2) & (np.abs(x * c - y * s) < wide / 2)
            taken[rr[inside], cc[inside]] = True
        return taken

    @staticmethod
    def cell(e, n):
        return np.floor((NORTH - np.asarray(n)) / CELL).astype(int), np.floor((np.asarray(e) - WEST) / CELL).astype(int)

    def look(self, grid, e, n, outside):
        """Values of a grid at places; what lies beyond its edge counts as `outside`."""
        r, c = self.cell(e, n)
        ok = (r >= 0) & (c >= 0) & (r < grid.shape[0]) & (c < grid.shape[1])
        out = np.full(r.shape, outside, dtype=grid.dtype)
        out[ok] = grid[r[ok], c[ok]]
        return out

    def ashore(self, e, n):
        """Metres from each place to water a boat fits into. East of the grid lies the city, elsewhere beyond its edge the river goes on."""
        return np.where(np.asarray(e) > EAST, 9999, self.look(self.away, e, n, 0))

    def step(self, e, n):
        """The way from each place to the nearest such water, zero where the boat is in it."""
        r, c = self.cell(e, n)
        ok = (r >= 0) & (c >= 0) & (r < self.away.shape[0]) & (c < self.away.shape[1])
        de, dn = np.zeros(len(e)), np.zeros(len(e))
        k = np.flatnonzero(ok)
        k = k[self.away[r[k], c[k]] > 0]
        de[k] = WEST + (self.near[1][r[k], c[k]] + 0.5) * CELL - e[k]
        dn[k] = NORTH - (self.near[0][r[k], c[k]] + 0.5) * CELL - n[k]
        return de, dn

    def blocked(self, a, b):
        """Whether the straight way between two places leaves the water."""
        m = np.linspace(0, 1, max(2, int(math.dist(a, b) / 6)))
        return bool((~self.look(self.deep, a[0] + (b[0] - a[0]) * m, a[1] + (b[1] - a[1]) * m, True)).mean() > 0.03)

    def way(self, a, b):
        """Points of a way through the water from one place to another."""
        from skimage.graph import route_through_array

        size = CELL * COARSE
        spots = [np.array([(NORTH - y) / size, (x - WEST) / size]) for x, y in (a, b)]
        margin = 5000 / size
        low = np.maximum(np.minimum(*spots) - margin, 0).astype(int)
        high = np.minimum(np.maximum(*spots) + margin, np.array(self.cost.shape) - 1).astype(int)
        ends = [np.clip(p.astype(int), low, high) - low for p in spots]
        path, _ = route_through_array(self.cost[low[0] : high[0] + 1, low[1] : high[1] + 1], *ends, fully_connected=True, geometric=True)
        r, c = (np.array(path) + low + 0.5).T
        e, n = WEST + c * size, NORTH - r * size
        e, n = np.r_[a[0], e[1:-1], b[0]], np.r_[a[1], n[1:-1], b[1]]
        # Steps from square to square become the line a helmsman would take.
        for _ in range(12):
            e[1:-1], n[1:-1] = (e[:-2] + 2 * e[1:-1] + e[2:]) / 4, (n[:-2] + 2 * n[1:-1] + n[2:]) / 4
        return e, n


def spread(values, travel, reach):
    """Mean over the travel to either side, weighted less the farther off, for easing a sideways step in and out."""
    low, high = np.searchsorted(travel, travel - reach), np.searchsorted(travel, travel + reach, "right")
    middle = np.arange(len(travel)) + 1

    def sums(v):  # of v and of v times the travel, as running totals, so that any stretch is a difference
        return np.r_[0, np.cumsum(v)], np.r_[0, np.cumsum(v * travel)]

    def tent(v):
        a, b = sums(v)
        back = (a[middle] - a[low]) * (1 - travel / reach) + (b[middle] - b[low]) / reach
        ahead = (a[high] - a[middle]) * (1 + travel / reach) - (b[high] - b[middle]) / reach
        return back + ahead

    return tent(np.asarray(values, float)) / tent(np.ones(len(travel)))


def way_aside(travel, cost, tries, bend=0.06):
    """The cheapest offset at every sample when changing the offset costs too, the more the sharper: dynamic programming."""
    jump = (tries[:, None] - tries[None, :]) ** 2 * bend
    total, back = cost[0].copy(), np.zeros((len(cost), len(tries)), np.int16)
    for i in range(1, len(cost)):
        reach = total[None, :] + jump / max(travel[i] - travel[i - 1], 1e-3)
        back[i] = np.argmin(reach, axis=1)
        total = reach[np.arange(len(tries)), back[i]] + cost[i]
    pick = np.empty(len(cost), int)
    pick[-1] = np.argmin(total)
    for i in range(len(cost) - 1, 0, -1):
        pick[i - 1] = back[i][pick[i]]
    return tries[pick]


def outline_dry(path, outline, water):
    """A function that tells the share of the outline over dry ground at some samples, when moved that far to the right."""
    ahead, astern, half = outline
    e, n, h = path["e"].copy(), path["n"].copy(), np.radians(path["h"])
    fe, fn = np.sin(h), np.cos(h)
    spots = [(a, b) for a in np.linspace(-astern, ahead, max(3, int((ahead + astern) / 30))) for b in (-half - 5, 0, half + 5)]

    def dry(k, aside=0.0):
        x, y = e[k] + fn[k] * aside, n[k] - fe[k] * aside
        return sum((~water.look(water.deep, x + fe[k] * a + fn[k] * b, y + fn[k] * a - fe[k] * b, True)).astype(float) for a, b in spots) / len(spots)

    return dry


def ease_off(path, outline, water):
    """Moves a path sideways off the banks and bars, by as little as will do. Returns the largest move, metres."""
    ahead, astern, half = outline
    e0, n0 = path["e"].copy(), path["n"].copy()
    h = np.radians(path["h"])
    fe, fn = np.sin(h), np.cos(h)
    # The clock takes part in the travel, so that a boat lying still eases over in a minute or two, not at once.
    travel = np.cumsum(np.r_[0, np.hypot(np.diff(path["e"]), np.diff(path["n"])) + 3.0])
    if ahead + astern < 75:
        for _ in range(6):
            de, dn = water.step(path["e"] + fe * (ahead - astern) / 2, path["n"] + fn * (ahead - astern) / 2)
            if np.hypot(de, dn).max() < 3:
                break
            path["e"] += spread(de, travel, 60) * 1.15
            path["n"] += spread(dn, travel, 60) * 1.15
        return float(np.hypot(path["e"] - e0, path["n"] - n0).max())

    dry = outline_dry(path, outline, water)
    tries = np.arange(-160.0, 161.0, 10.0)
    trouble = travel[dry(np.arange(len(h))) > 0]
    if not len(trouble):
        return 0.0
    # Nine hundred metres are enough to leave the recorded line and to come back to it.
    i = np.searchsorted(trouble, travel)
    away = np.minimum(np.abs(travel - trouble[np.clip(i - 1, 0, None)]), np.abs(trouble[np.clip(i, None, len(trouble) - 1)] - travel))
    aside = np.zeros(len(h))
    rows = np.flatnonzero(away < 900)
    for run in np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1):
        cost = np.stack([dry(run, a) + abs(a) * 1.5e-4 for a in tries], 1)
        for end, open_water in ((0, run[0] > 0), (-1, run[-1] < len(h) - 1)):
            if open_water:
                cost[end] += np.where(tries == 0, 0, 1e6)
        aside[run] = way_aside(travel[run], cost, tries)
    aside = spread(aside, travel, 180)
    path["e"], path["n"] = e0 + fn * aside, n0 - fe * aside
    path["h"] = path["h"] + np.degrees(np.arctan(np.gradient(aside, travel)))
    return float(np.abs(aside).max())
