"""Shared geometry, paths and encoders for the data pipeline.

Raw downloads live outside the repository. Point MAD_RAW at the folder that holds them
(default: pipeline/.cache). Everything the app ships is written to public/data.
"""
import base64
import gzip
import json
import os
import shutil
from pathlib import Path

import numpy as np

# Raster tiles are cached per process, by default in a twentieth of the machine's memory. Several jobs share one machine.
os.environ.setdefault("GDAL_CACHEMAX", "160")

REPO = Path(__file__).resolve().parent.parent
RAW = Path(os.environ.get("MAD_RAW", REPO / "pipeline" / ".cache"))
OUT = Path(os.environ.get("MAD_OUT", REPO / "public" / "data"))

# Local map frame: transverse Mercator on the Memphis riverfront, metres.
LOCAL_CRS = "+proj=tmerc +lat_0=35.1450 +lon_0=-90.0600 +k=1 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
# Height of the Memphis gauge zero. World Y = NAVD88 metres - GAUGE_ZERO, so water height = stage.
GAUGE_ZERO = 56.092  # NAVD88 height of the zero of the Memphis river gauge, metres (184.03 ft)

# Quadtree shared by imagery and terrain: x counts east, y counts north, from the south-west corner.
ROOT_MIN = -40960.0
ROOT_SIZE = 81920.0
TILE_PX = 512
TILE_BORDER = 4
TILE_INNER = TILE_PX - 2 * TILE_BORDER


def to_local(lon, lat):
    """Longitude and latitude (WGS 84 or NAD 83, the difference does not matter here) to east and north in metres."""
    import pyproj

    return pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True).transform(lon, lat)


def tile_size(level):
    return ROOT_SIZE / (1 << level)


def tile_bounds(level, x, y):
    s = tile_size(level)
    return ROOT_MIN + x * s, ROOT_MIN + y * s, ROOT_MIN + (x + 1) * s, ROOT_MIN + (y + 1) * s


def tiles_covering(bounds, level, inside=False):
    """Tiles touching (or fully inside) minE, minN, maxE, maxN."""
    s = tile_size(level)
    e0, n0, e1, n1 = [(v - ROOT_MIN) / s for v in bounds]
    if inside:
        xs = range(int(np.ceil(e0 - 1e-6)), int(np.floor(e1 + 1e-6)))
        ys = range(int(np.ceil(n0 - 1e-6)), int(np.floor(n1 + 1e-6)))
    else:
        xs = range(int(np.floor(e0 + 1e-6)), int(np.ceil(e1 - 1e-6)))
        ys = range(int(np.floor(n0 + 1e-6)), int(np.ceil(n1 - 1e-6)))
    n = 1 << level
    return [(x, y) for y in ys if 0 <= y < n for x in xs if 0 <= x < n]


def publish(path, data):
    """Puts a file in place in one step, so that a page that is open never reads half of it."""
    path = Path(path)
    part = path.with_name(path.name + ".part")
    part.write_bytes(data)
    part.replace(path)


def write_index(path, tiles):
    """Writes {level: {x0,y0,w,h,bits}} so the app knows which tiles exist."""
    out = {}
    for level, items in sorted(tiles.items()):
        if not items:
            continue
        a = np.array(sorted(items))
        x0, y0 = a.min(0)
        x1, y1 = a.max(0) + 1
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        m[a[:, 1] - y0, a[:, 0] - x0] = 1
        bits = np.packbits(m.reshape(-1), bitorder="little")
        out[str(level)] = dict(x=int(x0), y=int(y0), w=int(x1 - x0), h=int(y1 - y0), bits=base64.b64encode(bits.tobytes()).decode())
    publish(path, json.dumps(out, separators=(",", ":")).encode())


class fresh_dir:
    """Write a whole folder aside, then swap it in, so a running app never sees half a build."""

    def __init__(self, path):
        self.path = Path(path)
        self.tmp = self.path.with_name(self.path.name + ".new")

    def __enter__(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        self.tmp.mkdir(parents=True)
        return self.tmp

    def __exit__(self, kind, *_):
        if kind is None:
            shutil.rmtree(self.path, ignore_errors=True)
            self.tmp.rename(self.path)
        return False


def gz(data: bytes) -> bytes:
    return gzip.compress(data, 9, mtime=0)


def srgb_to_linear(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(c):
    c = np.clip(np.asarray(c, np.float32), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
