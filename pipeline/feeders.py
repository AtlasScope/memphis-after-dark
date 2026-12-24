"""Power districts, so that an outage goes dark street by street and comes back the way real ones do.

    python pipeline/feeders.py

Substations are real (OpenStreetMap via Overture). The feeder areas around them are invented: utilities do not publish
them. Around every substation a handful of feeders fan out along the street grid, and each has its place in the order in
which power returns after a storm: the underground network of downtown never fails, feeders with hospitals and the airport
come first (assumed, as is usual practice), then the others in random order. Inside every feeder some side streets hang
on their own fuse. Those come back last, so dark pockets stay behind when the district around them is lit again.

Output: public/data/light/feeders.png, 40 m per pixel, grey = place in that order. Districts whose value lies below the
share without power are dark. Values are spread so that this share is right for the street lamps of the region.
"""
import argparse

import duckdb
import numpy as np
import shapely
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from common import OUT, RAW, to_local

HALF = 20480
N = 1024
# Served first: Regional One and Le Bonheur, Methodist University, the VA, St. Jude, Baptist, Saint Francis, Methodist
# North and South, Delta Medical Center (positions from Overture places) and the airport with the freight hub.
FIRST = [(2560, -330, 500), (3700, -960, 400), (3150, -200, 300), (1510, 950, 420), (18100, -1760, 450), (17840, -5140, 450), (15210, 9880, 400), (3510, -12420, 400), (11750, -8700, 400), (6800, -9200, 1700)]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", default=str(OUT / "light"))
    o = a.parse_args()
    rows = duckdb.sql(f"select geometry from '{RAW}/overture/infrastructure.parquet' where class = 'substation'").fetchall()
    c = np.array([shapely.from_wkb(bytes(r[0])).centroid.coords[0] for r in rows])
    x, y = to_local(c[:, 0], c[:, 1])
    keep = (np.abs(x) < HALF * 1.3) & (np.abs(y) < HALF * 1.3)
    pick = []
    for p in np.stack([x[keep], y[keep]], 1):  # switchyards that belong together count once
        if not pick or np.min(np.hypot(*(np.array(pick) - p).T)) > 900:
            pick.append(p)
    s = np.array(pick)
    rng = np.random.default_rng(901)
    g = (np.arange(N) + 0.5) / N * 2 * HALF - HALF
    e, n = np.meshgrid(g, g)

    def bent(size, sigma, grid):
        """Coordinates pushed about and snapped, so that borders follow blocks instead of a ruler."""
        w = [gaussian_filter(rng.normal(size=(N, N)), sigma) * sigma * size for _ in range(2)]
        return np.stack([np.round((e + w[0]) / grid) * grid, np.round((n + w[1]) / grid) * grid], -1).reshape(-1, 2)

    q = bent(420, 9, 160)
    d, near = cKDTree(s).query(q)
    turn, ways = rng.uniform(0, 1, len(s)), rng.integers(4, 8, len(s))
    angle = np.arctan2(*(q - s[near]).T[::-1]) / (2 * np.pi) + turn[near]
    feeder = near * 16 + np.floor((angle % 1) * ways[near]).astype(int) + 8 * (d > 2600)
    ids, inv = np.unique(feeder, return_inverse=True)
    inv = inv.reshape(-1)
    order = rng.uniform(0.12, 0.92, len(ids))
    middle = np.stack([np.bincount(inv, w) / np.bincount(inv) for w in (e.reshape(-1), n.reshape(-1))], 1)
    for px, py, r in FIRST:
        hit = np.unique(inv[(np.hypot(e - px, n - py) < r * 0.5).reshape(-1)])
        order[hit] = np.maximum(order[hit], rng.uniform(0.86, 0.94, len(hit)))
    v = order[inv]
    # Side streets on their own fuse: patches of two to six blocks, a third of all.
    seeds = rng.uniform(-HALF, HALF, (int((2 * HALF / 430) ** 2), 2))
    _, patch = cKDTree(seeds).query(bent(150, 4, 80))
    own = rng.uniform(0, 1, len(seeds)) < 0.33
    late = rng.uniform(0.0, 0.75, len(seeds)) ** 1.3
    v = np.where(own[patch], v * late[patch], v).reshape(N, N)
    v[(e > 150) & (e < 1500) & (n > -1350) & (n < 900)] = 1.0
    # Spread the values evenly over the street lamps, so that an outage of 0.7 darkens 70 per cent of them.
    t = np.load(RAW / "lights.npz")
    k = (np.abs(t["e"]) < HALF) & (np.abs(t["n"]) < HALF)
    lamps = np.sort(v[((t["n"][k] + HALF) / 40).astype(int), ((t["e"][k] + HALF) / 40).astype(int)])
    v = np.searchsorted(lamps, v, side="right") / len(lamps)
    v = np.clip(v, 0.004, 1)
    from pathlib import Path

    f = Path(o.out) / "feeders.png"
    Image.fromarray(np.round(v * 255).astype(np.uint8), "L").save(f, optimize=True)
    print("feeders", len(ids), "from", len(s), "substations,", int(own.sum()), "fused side districts,", f.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
