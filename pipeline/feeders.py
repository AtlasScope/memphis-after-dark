"""Power districts, so an outage goes dark street by street the way real ones do.

Substations are real (OpenStreetMap via Overture). The feeder areas around them are invented: utilities do not publish
them. Each substation's surroundings are split into a handful of feeders, and each feeder gets a random place in the
order in which districts fail. Downtown's underground network fails last.

Output: public/data/light/feeders.png, 40 m per pixel, grey = place in that order.
"""
import duckdb
import numpy as np
import shapely
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from common import OUT, RAW, to_local

HALF = 20480
N = 1024


def main():
    rows = duckdb.sql(f"select geometry from '{RAW}/overture/infrastructure.parquet' where class = 'substation'").fetchall()
    c = np.array([shapely.from_wkb(bytes(r[0])).centroid.coords[0] for r in rows])
    x, y = to_local(c[:, 0], c[:, 1])
    keep = (np.abs(x) < HALF * 1.3) & (np.abs(y) < HALF * 1.3)
    s = np.stack([x[keep], y[keep]], 1)
    # Merge switchyards that belong together.
    pick = []
    for p in s:
        if not pick or np.min(np.hypot(*(np.array(pick) - p).T)) > 900:
            pick.append(p)
    s = np.array(pick)
    rng = np.random.default_rng(901)
    g = (np.arange(N) + 0.5) / N * 2 * HALF - HALF
    e, n = np.meshgrid(g, g)
    # Feeders follow streets, not ruler lines: bend the borders and square them up a little.
    wobble = [gaussian_filter(rng.normal(size=(N, N)), 9) * 9 * 420 for _ in range(2)]
    q = np.stack([np.round((e + wobble[0]) / 160) * 160, np.round((n + wobble[1]) / 160) * 160], -1).reshape(-1, 2)
    d, near = cKDTree(s).query(q)
    turn = rng.uniform(0, 1, len(s))
    ways = rng.integers(4, 8, len(s))
    a = np.arctan2(*(q - s[near]).T[::-1]) / (2 * np.pi) + turn[near]
    sector = np.floor((a % 1) * ways[near]).astype(int) + 8 * (d > 2600)
    feeder = near * 16 + sector
    ids, inv = np.unique(feeder, return_inverse=True)
    order = (rng.permutation(len(ids)) + 0.5) / len(ids)
    v = order[inv.reshape(-1)].reshape(N, N) * 0.94
    downtown = (e > 200) & (e < 1500) & (n > -1200) & (n < 900)
    v[downtown] = 0.97
    Image.fromarray(np.round(v * 255).astype(np.uint8), "L").save(OUT / "light/feeders.png", optimize=True)
    print("feeders", len(ids), "from", len(s), "substations", (OUT / "light/feeders.png").stat().st_size, "bytes")


if __name__ == "__main__":
    main()
