"""Fetches older public aerial photographs of the two Colossus sites: MAD_RAW/colossus/then/naip_<name>.tif.

    python -m colossus.older            (from pipeline/models, with MAD_RAW set; needs the network)

USDA National Agriculture Imagery Program (NAIP), public domain, by way of Microsoft's Planetary Computer. Each file holds the
raw counts of the four bands (red, green, blue, near infrared) at 0.6 m in the local map frame. epochs.py makes tiles of them.
"""
import json
import time
import urllib.parse
import urllib.request

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.windows import Window

from . import plan  # noqa: F401  (puts the pipeline on the path)
from common import LOCAL_CRS, RAW

FOLDER = RAW / "colossus" / "then"
API = "https://planetarycomputer.microsoft.com/api"
STEP = 0.6
BOX = {"one": (-9900, -10500, -7700, -8300), "two": (900, -18900, 3200, -15700)}
PHOTOS = {
    "one_2023": ("one", ["tn_m_3509063_ne_15_060_20230503_20240104", "tn_m_3509063_se_15_060_20230503_20240104"]),
    "two_2023": ("two", ["ms_m_3409008_ne_15_060_20230820_20240104"]),
    "two_2016": ("two", ["ms_m_3409008_ne_15_h_20160608"]),
}


def get(url):
    for k in range(5):
        try:
            return json.load(urllib.request.urlopen(url, timeout=60))
        except OSError:
            time.sleep(3 * (k + 1))
    raise SystemExit(f"no answer from {url}")


def fetch(name):
    box, items = PHOTOS[name]
    e0, n0, e1, n1 = BOX[box]
    w, h = round((e1 - e0) / STEP), round((n1 - n0) / STEP)
    frame = from_origin(e0, n1, STEP, STEP)
    out = np.zeros((4, h, w), np.uint8)
    for item in items:
        image = get(f"{API}/stac/v1/collections/naip/items/{item}")["assets"]["image"]["href"]
        signed = get(f"{API}/sas/v1/sign?" + urllib.parse.urlencode({"href": image}))["href"]
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=6, GDAL_HTTP_RETRY_DELAY=3), rasterio.open("/vsicurl/" + signed) as s:
            with WarpedVRT(s, crs=LOCAL_CRS, transform=frame, width=w, height=h, resampling=Resampling.cubic, src_nodata=None, add_alpha=False) as v:
                for r in range(0, h, 512):
                    a = v.read(window=Window(0, r, w, min(512, h - r)))
                    empty = out[:, r : r + 512].max(0) == 0
                    out[:, r : r + 512][:, empty] = a[:, empty]
    FOLDER.mkdir(parents=True, exist_ok=True)
    with rasterio.open(FOLDER / f"naip_{name}.tif", "w", driver="GTiff", width=w, height=h, count=4, dtype="uint8", crs=LOCAL_CRS, transform=frame, tiled=True, compress="deflate", predictor=2) as f:
        f.write(out)
        f.update_tags(source="USDA NAIP, public domain: " + ", ".join(items))
    print(name, "empty share", round(float((out.max(0) == 0).mean()), 3), flush=True)


if __name__ == "__main__":
    for name in PHOTOS:
        if not (FOLDER / f"naip_{name}.tif").exists():
            fetch(name)
