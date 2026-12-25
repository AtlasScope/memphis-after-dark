"""Where the aeroplane saw a point: how far walls and roofs lean in the aerial pictures of the core.

A point at (x, y) and h metres above the bare ground is pictured at
    x + d0x + lx * h, y + d0y + ly * h      (local metres, east and north)
The field was fitted to 10,543 buildings known from lidar, one value per flight strip, on a grid of 20 m.
"""

import numpy as np

from common import RAW


class Lean:
    def __init__(self, year="2025", path=None):
        """year: 2025, 2023, 2021 or 2018."""
        z = np.load(path or RAW / "imagery" / "lean_field.npz")
        if str(year) not in [str(k) for k in z["vintages"]]:
            raise ValueError(f"no field for {year}")
        self.e0, self.n1, self.step = z["grid"]
        self.lx, self.ly, self.strip, self.d0 = (z[f"{k}_{year}"] for k in ("lx", "ly", "strip", "d0"))
        self.own = {str(z["bid"][i]): tuple(map(float, v)) for i, v in zip(z[f"bidx_{year}"], z[f"blean_{year}"])}

    def at(self, x, y):
        """d0x, d0y, lx, ly at a place. Outside the core: the value at its edge."""
        c = np.clip(((np.asarray(x, float) - self.e0) / self.step).astype(int), 0, self.lx.shape[1] - 1)
        r = np.clip(((self.n1 - np.asarray(y, float)) / self.step).astype(int), 0, self.lx.shape[0] - 1)
        d = self.d0[self.strip[r, c]]
        return d[..., 0], d[..., 1], self.lx[r, c], self.ly[r, c]

    def building(self, id):
        """Lean measured on a tall building itself, or None."""
        return self.own.get(id)

    def image(self, x, y, h):
        dx, dy, lx, ly = self.at(x, y)
        return x + dx + lx * np.asarray(h), y + dy + ly * np.asarray(h)
