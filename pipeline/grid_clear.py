"""How much room a tree has beside the high voltage lines, for whoever plants trees along them.

The companies keep the strips under their lines free of anything that could grow into a wire, and a canopy that was read
from a photograph twelve metres a pixel knows nothing of that. grid.py leaves the places it needs in MAD_RAW/power.
"""
import numpy as np
from scipy.spatial import cKDTree

from common import RAW

FILE = RAW / "power" / "clear.npz"
AIR = 3.0  # metres that are kept between a branch and a wire on a hot day


def keep(sup, heights, hang, ends, ground):
    """Called by grid.py: points on all wires every eight metres, as they hang on a hot day, and the supports."""
    out = []
    for a, b, low in zip(*ends, hang):
        t = np.linspace(0, 1, max(3, int(np.hypot(*(b - a)[:2]) / 8)))[:, None]
        out.append(a * (1 - t) + b * t - (0, 0, 1) * (4 * low * t * (1 - t)))
    p = np.concatenate(out)
    up = p[:, 2] - ground(p[:, 0], p[:, 1])
    np.savez_compressed(FILE, wires=np.column_stack([p[:, :2], up]).astype(np.float32), supports=np.array([(s["e"], s["n"], h) for s, h in zip(sup, heights)], np.float32))


def room_for(e, n, height, reach=60.0):
    """Metres in plan from a tree that high to the nearest wire it could touch, or to the nearest support; `reach` where
    there is none. A crown should not be wider than that, and a tree with less than two metres should not stand there."""
    f = np.load(FILE)
    e, n, height = (np.asarray(v, float) for v in (e, n, height))
    out = np.full(len(e), float(reach))
    trees = np.column_stack([e, n])
    # Low wires first count for low trees, so the trees are taken in classes of height
    for h0 in np.arange(0, height.max(initial=0) + 2.0, 2.0):
        k = np.flatnonzero((height >= h0) & (height < h0 + 2.0))
        w = f["wires"][f["wires"][:, 2] < h0 + 2.0 + AIR]
        if len(k) and len(w):
            out[k] = np.minimum(out[k], cKDTree(w[:, :2]).query(trees[k], distance_upper_bound=reach)[0])
    d = cKDTree(f["supports"][:, :2]).query(trees, distance_upper_bound=reach)[0]
    return np.minimum(np.minimum(out, d), reach)
