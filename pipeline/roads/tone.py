"""Colour of paving as the aerial picture shows it, without cars, shadows and tree crowns."""
import numpy as np

from common import RAW, srgb_to_linear

from .source import Raster

HAZE = np.array([0.018, 0.024, 0.032])  # the same conversion as pipeline/ortho_tiles.py, so that the fade does not show
GAIN = np.array([0.60, 0.575, 0.53])


class Picture:
    def __init__(self, core=True):
        name = "imagery/r0_2025_030.tif" if core else "imagery/r1_2025_120.tif"
        self.clean = core and (RAW / "imagery/r0_albedo.tif").exists()
        if self.clean:
            import rasterio

            with rasterio.open(RAW / "imagery/r0_albedo.tif") as d:
                self.scale = 1.0 if d.dtypes[0].startswith("float") else None
        self.b = [Raster(name, band=k, keep=40) for k in (1, 2, 3, 4)]

    def albedo(self, p):
        v = np.stack([r(p[:, 0], p[:, 1]) for r in self.b], 1)
        rgb = np.clip((srgb_to_linear(v[:, :3] / 255) - HAZE) * GAIN, 0.004, 0.75)
        nd = (v[:, 3] - v[:, 0]) / (v[:, 3] + v[:, 0] + 1)
        return rgb, nd


def typical(rgb, nd, group, n, low=0.35, high=0.75):
    """Mean colour of the middling pixels of every group: the darkest are shadow, the brightest cars and paint."""
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722])
    out = np.full((n, 3), np.nan)
    green = np.full(n, np.nan)
    o = np.lexsort((lum, group))
    g = group[o]
    at = np.searchsorted(g, np.arange(n + 1))
    for i in range(n):
        a, b = at[i], at[i + 1]
        if b - a < 3:
            continue
        k = o[a:b]
        green[i] = np.median(nd[k])
        m = k[int((b - a) * low):max(int((b - a) * high), int((b - a) * low) + 1)]
        out[i] = np.median(rgb[m], 0)
    return out, green


def code(rgb):
    """Albedo to a byte, finer in the dark."""
    return np.clip(np.round(np.sqrt(np.clip(rgb, 0, 1)) * 255), 1, 255)
