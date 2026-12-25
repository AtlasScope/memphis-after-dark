"""City light seen from space, blurred into the glow that hangs over Memphis at night.

    python pipeline/glow.py [--fetch]

Source: NASA Black Marble 2016 and one clear moonless night from NOAA-20 (VIIRS day/night band), both
served by NASA GIBS and in the public domain. Output: public/data/light/glow.webp, square-root encoded.
"""
import json
import sys
import urllib.request

import numpy as np
import pyproj
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

from common import LOCAL_CRS, OUT, RAW

BOX = (-90.70, 34.60, -89.42, 35.68)
SIZE = (512, 432)
URL = (
    "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&SRS=EPSG:4326"
    "&STYLES=&FORMAT=image/png&BBOX={},{},{},{}&WIDTH={}&HEIGHT={}&LAYERS={}&TIME={}"
)
LAYERS = {"VIIRS_Black_Marble": "2016-01-01", "VIIRS_NOAA20_DayNightBand_At_Sensor_Radiance": "2026-11-11"}
HALF = 40960
N = 256


def fetch():
    (RAW / "night").mkdir(parents=True, exist_ok=True)
    for layer, day in LAYERS.items():
        q = urllib.request.Request(URL.format(*BOX, *SIZE, layer, day), headers={"User-Agent": "memphis-3d-research/1.0"})
        (RAW / f"night/{layer}.png").write_bytes(urllib.request.urlopen(q, timeout=60).read())


def main():
    if "--fetch" in sys.argv:
        fetch()
    marble, dnb = (np.asarray(Image.open(RAW / f"night/{k}.png").convert("RGB"), np.float32) / 255 for k in LAYERS)
    # Dark ground in the composite is tinted blue; only light warmer than that counts.
    light = np.clip(marble @ [0.5, 0.4, 0.1] - 0.13, 0, 1) ** 1.6
    recent = np.clip(dnb[..., 0] - 0.24, 0, 1)
    light = light * (0.35 + 0.65 * recent / np.percentile(recent, 99.5)) + 0.25 * recent**1.5
    c = (np.arange(N) + 0.5) / N * 2 * HALF - HALF
    e, n = np.meshgrid(c, c)  # row 0 is the south edge, as the texture is not flipped
    lon, lat = pyproj.Transformer.from_crs(LOCAL_CRS, "EPSG:4326", always_xy=True).transform(e, n)
    col = (lon - BOX[0]) / (BOX[2] - BOX[0]) * SIZE[0] - 0.5
    row = (BOX[3] - lat) / (BOX[3] - BOX[1]) * SIZE[1] - 0.5
    g = map_coordinates(light, [row, col], order=1, mode="constant")
    px = 2 * HALF / N
    air = 0.7 * gaussian_filter(g, 700 / px) + 0.5 * gaussian_filter(g, 3200 / px)
    here = air[(np.abs(n - 200) < 1500) & (np.abs(e - 900) < 1500)].mean()
    v = np.clip(air / here / 1.6, 0, 1)
    (OUT / "light").mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.sqrt(v) * 255 + 0.5).astype(np.uint8)).convert("RGB").save(OUT / "light/glow.webp", quality=88)
    meta = OUT / "light/light.json"
    info = json.loads(meta.read_text()) if meta.exists() else {}
    info["glow"] = [-HALF, -HALF, HALF, HALF]
    meta.write_text(json.dumps(info))
    print("glow", (OUT / "light/glow.webp").stat().st_size, "downtown", 1 / 1.6, "max", float(air.max() / here))


if __name__ == "__main__":
    main()
