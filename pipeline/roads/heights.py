"""Heights of pavement and walks: the ground raster, smoothed only along like surfaces.

A plain blur would mix the gutter with the sidewalk 15 cm above it, so the mean is taken
separately inside and outside the pavement (normalised convolution).
"""
import cv2
import numpy as np
import rasterio
import shapely
from rasterio.features import rasterize
from rasterio.transform import from_origin

from common import GAUGE_ZERO, RAW

from .source import CORE, Raster


def blur(v, w, sigma):
    a = cv2.GaussianBlur(v * w, (0, 0), sigma, borderType=cv2.BORDER_REPLICATE)
    b = cv2.GaussianBlur(w, (0, 0), sigma, borderType=cv2.BORDER_REPLICATE)
    return a, b


class Heights:
    """Scene heights (metres above the gauge zero) of the core from the 1 m ground."""

    def __init__(self, pavement, buildings=None, box=CORE):
        with rasterio.open(RAW / "ground/r0_1m.tif") as d:
            self.g = d.read(1).astype(np.float32) - GAUGE_ZERO
            self.x0, self.y1 = d.bounds.left, d.bounds.top
        self.g = np.nan_to_num(self.g, nan=float(np.nanmedian(self.g)))
        h, w = self.g.shape
        tr = from_origin(self.x0, self.y1, 1, 1)
        m = rasterize([(p, 1) for p in pavement], out_shape=(h, w), transform=tr, dtype=np.uint8, all_touched=False)
        inner = cv2.erode(m, np.ones((3, 3), np.uint8)).astype(np.float32) * 0.98 + m * 0.02
        outer = 1 - cv2.dilate(m, np.ones((2, 2), np.uint8)).astype(np.float32)
        if buildings is not None:
            outer *= 1 - rasterize([(p, 1) for p in buildings], out_shape=(h, w), transform=tr, dtype=np.uint8) * 0.999
        self.road = self.field(inner, 1.6, 6.0)
        self.walk = self.field(outer + 1e-5, 1.3, 5.0)

    def field(self, w, s0, s1):
        a, b = blur(self.g, w, s0)
        c, d = blur(self.g, w, s1)
        e, f = blur(self.g, np.ones_like(w), 2.0)
        k = 0.02
        # near data wins; where there is none within reach the wider mean takes over, then the raw ground
        return (a + k * (c + 0.002 * e) / (d + 0.002)) / (b + k)

    def at(self, a, p):
        p = np.asarray(p, np.float64)
        c = np.clip(p[:, 0] - self.x0 - 0.5, 0, a.shape[1] - 1.001)
        r = np.clip(self.y1 - p[:, 1] - 0.5, 0, a.shape[0] - 1.001)
        i, j = r.astype(int), c.astype(int)
        u, v = r - i, c - j
        return (a[i, j] * (1 - v) + a[i, j + 1] * v) * (1 - u) + (a[i + 1, j] * (1 - v) + a[i + 1, j + 1] * v) * u

    def pavement(self, p):
        return self.at(self.road, p)

    def beside(self, p):
        return self.at(self.walk, p)

    def ground(self, p):
        return self.at(self.g, p)


class CityHeights:
    """The same three questions answered from the 4 m ground outside the core."""

    def __init__(self):
        self.r = Raster("ground/r1_4m.tif", keep=60)

    def ground(self, p):
        p = np.asarray(p, np.float64)
        return self.r(p[:, 0], p[:, 1]) - GAUGE_ZERO

    pavement = beside = ground
