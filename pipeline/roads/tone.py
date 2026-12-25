"""Colour of paving as the aerial picture shows it, without cars, shadows and tree crowns."""
import numpy as np

from common import RAW, srgb_to_linear

from .source import Raster


class Picture:
    """Colours from the corrected picture that the ground tiles are cut from, so that streets can fade into it
    unseen, and greenness from the raw one."""

    def __init__(self, core=True):
        raw = "imagery/r0_2025_030.tif" if core else "imagery/r1_2025_120.tif"
        fine = core and (RAW / "imagery/r0_albedo.tif").exists()
        self.rgb = Raster("imagery/r0_albedo.tif" if fine else "imagery/r1_albedo.tif", band=(1, 2, 3), keep=48)
        self.raw = Raster(raw, band=(1, 4), keep=48)

    def albedo(self, p):
        v = self.rgb(p[:, 0], p[:, 1])
        rgb = srgb_to_linear(np.where(v.max(1, keepdims=True) > 1, v, np.nan) / 255)
        r, i = self.raw(p[:, 0], p[:, 1]).T
        return rgb, (i - r) / (i + r + 1)


def typical(rgb, nd, group, n, low=0.35, high=0.75):
    """Mean colour of the middling pixels of every group: the darkest are shadow, the brightest cars and paint."""
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722])
    out = np.full((n, 3), np.nan)
    green = np.full(n, np.nan)
    o = np.lexsort((lum, group))
    o = o[np.isfinite(lum[o])]
    g = group[o]
    at = np.searchsorted(g, np.arange(n + 1))
    for i in range(n):
        a, b = at[i], at[i + 1]
        if b - a < 3:
            continue
        k = o[a:b]
        green[i] = np.nanmedian(nd[k])
        m = k[int((b - a) * low):max(int((b - a) * high), int((b - a) * low) + 1)]
        out[i] = np.median(rgb[m], 0)
    return out, green


def code(rgb):
    """Albedo to a byte, finer in the dark."""
    return np.clip(np.round(np.sqrt(np.clip(rgb, 0, 1)) * 255), 1, 255)
