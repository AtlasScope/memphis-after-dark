"""The ground as the browser draws it, so that posts stand on it and the light of the signs lies on it.

Yards and parks are the finest level of the terrain (pipeline/terrain.py), streets and walks the detailed street mesh of
public/data/roads/near, which streets.mts reads with the browser's own decoder. Both differ from the raster of the survey
by up to a quarter of a metre: enough for a chair to float.
"""
import subprocess
from pathlib import Path

import numpy as np
import shapely
from numba import njit
from scipy.ndimage import map_coordinates, maximum_filter
from scipy.spatial import Delaunay

import terrain
from common import GAUGE_ZERO, OUT, RAW, ROOT_MIN, tile_bounds, tile_size

LEVEL = 8  # finest level of the terrain downtown
RES = 0.25
AREA = (470.0, -740.0, 1120.0, -440.0)  # east and north of the lower left corner, then of the upper right one
REACH = 0.9  # kerbs are steps: light may lie so far beside them on the height of the upper side


def centres():
    e = np.arange(AREA[0] + RES / 2, AREA[2], RES)
    n = np.arange(AREA[1] + RES / 2, AREA[3], RES)
    return np.meshgrid(e, n)


def land():
    """Height of the terrain mesh. Its triangles are those of Delaunay in the browser as well as here."""
    z = np.full(centres()[0].shape, -np.inf)
    size = tile_size(LEVEL)
    for x in range(int((AREA[0] - ROOT_MIN) // size), int((AREA[2] - ROOT_MIN) // size) + 1):
        for y in range(int((AREA[1] - ROOT_MIN) // size), int((AREA[3] - ROOT_MIN) // size) + 1):
            _, _, _, col, row, h, _, _ = terrain.build((LEVEL, x, y))
            west, south, _, _ = tile_bounds(LEVEL, x, y)
            step = size / (terrain.GRID - 1)
            p = np.stack([west + col * step, h * terrain.quantum(LEVEL) * terrain.Z_SCALE + terrain.Z_OFFSET, south + row * step], 1)
            _lay(p[Delaunay(np.stack([col, row], 1).astype(float)).simplices], z, AREA[0], AREA[1], RES)
    return z


@njit(cache=True)
def _lay(t, z, e0, n0, res):
    """Draws triangles into a raster of heights, the highest one on top."""
    h, w = z.shape
    for i in range(len(t)):
        x, y, v = (t[i, :, 0] - e0) / res - 0.5, (t[i, :, 2] - n0) / res - 0.5, t[i, :, 1]
        d = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        if abs(d) < 1e-9:
            continue
        for r in range(max(int(np.ceil(y.min())), 0), min(int(np.floor(y.max())), h - 1) + 1):
            for c in range(max(int(np.ceil(x.min())), 0), min(int(np.floor(x.max())), w - 1) + 1):
                a = ((c - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (r - y[0])) / d
                b = ((x[1] - x[0]) * (r - y[0]) - (c - x[0]) * (y[1] - y[0])) / d
                if a >= -1e-4 and b >= -1e-4 and a + b <= 1.0002:
                    z[r, c] = max(z[r, c], v[0] + a * (v[1] - v[0]) + b * (v[2] - v[0]))


def streets():
    """Height of streets and walks, minus infinity beside them; nothing where the streets have not been built yet."""
    folder, out = OUT / "roads" / "near", RAW / "beale" / "streets.f32"
    if not folder.exists():
        return None
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["node", "--no-warnings", str(Path(__file__).with_name("streets.mts")), str(folder), *map(str, AREA), str(out)], check=True)
    z = np.full(centres()[0].shape, -np.inf)
    _lay(np.fromfile(out, "<f4").reshape(-1, 3, 3).astype(float), z, AREA[0], AREA[1], RES)
    return z


class Ground:
    """Called with east and north, single numbers or arrays, it gives the height that a foot stands on."""

    def __init__(self):
        from roads.source import Raster

        self.survey = Raster("ground/r0_1m.tif")
        z, s = land(), streets()
        self.z = np.where(np.isfinite(z), z, self.survey(*centres()) - GAUGE_ZERO)
        # How far something may still rise above lit(): next to nothing, or a kerb where the streets have not been built
        self.slack = 0.05 if s is not None else 0.2
        if s is not None:
            self.z = np.where(np.isfinite(s), s, self.z)
        self.top = None

    def sample(self, z, e, n):
        e, n = np.asarray(e, float), np.asarray(n, float)
        r, c = (n - AREA[1]) / RES - 0.5, (e - AREA[0]) / RES - 0.5
        out = map_coordinates(z, np.stack([np.ravel(r), np.ravel(c)]), order=1, mode="nearest").reshape(e.shape)
        assert ((r > 0) & (c > 0) & (r < z.shape[0] - 1) & (c < z.shape[1] - 1)).all(), "outside the area of the ground"
        return out

    def __call__(self, e, n):
        return self.sample(self.z, e, n)

    def cover(self, floors):
        """Floors of this package lie on top: pairs of an outline in the scene and a height at (e, n)."""
        e, n = centres()
        z = self.z.copy()
        for area, height in floors:
            shapely.prepare(area)
            for r, c in np.argwhere(shapely.contains_xy(area, e, n)):
                z[r, c] = max(z[r, c], height(e[r, c], n[r, c]))
        self.top = maximum_filter(z, size=2 * round(REACH / RES) + 1)

    def lit(self, e, n):
        """Where light on the ground is drawn: never below what one sees there, so that nothing swallows it."""
        return self.sample(self.top, e, n)
