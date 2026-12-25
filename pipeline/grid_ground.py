"""Height of the ground at many points, in scene metres, from the same rasters as the terrain."""
import numpy as np
import rasterio

from common import GAUGE_ZERO, RAW


class Ground:
    def __init__(self):
        # The finest first, as in terrain.py; both Colossus sites have one of their own
        names = ("r0_1m.tif", "site_one_1m.tif", "site_two_1m.tif", "r1_4m.tif", "r2_30m.tif")
        self.files = [rasterio.open(RAW / "ground" / n) for n in names if (RAW / "ground" / n).exists()]

    def __call__(self, e, n):
        e, n = np.asarray(e, float), np.asarray(n, float)
        z = np.full(len(e), np.nan)
        for f in self.files:
            b, r = f.bounds, f.res[0]
            todo = np.flatnonzero(np.isnan(z) & (e > b.left + 2 * r) & (e < b.right - 2 * r) & (n > b.bottom + 2 * r) & (n < b.top - 2 * r))
            col, row = (e[todo] - b.left) / r - 0.5, (b.top - n[todo]) / r - 0.5
            c0, r0 = np.floor(col).astype(int), np.floor(row).astype(int)
            block = (r0 // 512) * 100000 + c0 // 512
            for k in np.unique(block):
                m = block == k
                w0, h0 = c0[m].min(), r0[m].min()
                a = f.read(1, window=((h0, r0[m].max() + 2), (w0, c0[m].max() + 2))).astype(float)
                if f.nodata is not None:
                    a[a == f.nodata] = np.nan
                i, j, u, v = r0[m] - h0, c0[m] - w0, col[m] - c0[m], row[m] - r0[m]
                z[todo[m]] = (a[i, j] * (1 - u) + a[i, j + 1] * u) * (1 - v) + (a[i + 1, j] * (1 - u) + a[i + 1, j + 1] * u) * v
        return np.nan_to_num(z - GAUGE_ZERO, nan=10.0)
