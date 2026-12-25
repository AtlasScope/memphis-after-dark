"""Compares the published models with the 2017 lidar from above: python pipeline/models/riverfront/check.py [place ...]

Reads riverfront.bin as the browser does, lays its triangles on the half-metre grid of the survey and prints for every
building the median and the 90th percentile of the difference in metres, and the share of cells more than two metres off.
Outlines are drawn in by a metre, because walls and parapets fall between cells. What was built after the survey is marked.
"""
import gzip
import json
import struct
import sys
from pathlib import Path

import numpy as np
import rasterio
import shapely
from rasterio.windows import from_bounds

sys.path[:0] = [str(Path(__file__).resolve().parents[2])]

from common import OUT, RAW  # noqa: E402

NAVD, RES = 56.092, 0.5
PRESET = 24  # numbers in one window pattern
LATER = {"memphis-art-museum": "built after the survey", "renasant-convention-center": "glass wing built after the survey"}
# Places whose ring is wider than the thing itself, or that hardly rise above the ground: compared only where the model is.
SKIP = {"mississippi-river-model", "river-model-gulf", "mud-island-flags", "memphis-letters"}


def meshes(path):
    """Name and triangles (n, 3 corners, 3) of every mesh of a bundle, in the axes of the mesh: undoes pack() of mesh_format.py."""
    data = gzip.decompress(Path(path).read_bytes())
    _, count = struct.unpack_from("<II", data)
    o = 8
    for _ in range(count):
        n = data[o]
        name = data[o + 1 : o + 1 + n].decode()
        o += 1 + n
        nv, ni, form, x, y, z, scale = struct.unpack_from("<IIB3ff", data, o)
        o += struct.calcsize("<IIB3ff")
        if form != 2:
            raise ValueError(f"{name} is not in the compact form")
        o += 1 + data[o] * PRESET * 4
        columns = np.frombuffer(data, np.uint8, nv * 6, o).reshape(3, 2, nv).astype(np.int64)
        step = columns[:, 0] | columns[:, 1] << 8
        p = np.cumsum((step >> 1) ^ -(step & 1), axis=1) & 0xFFFF
        o += nv * 24
        back = np.frombuffer(data, np.uint8, ni * 4, o).reshape(4, ni).astype(np.int64)
        back = back[0] | back[1] << 8 | back[2] << 16 | back[3] << 24
        o += ni * 4
        new = back == 0
        i = np.cumsum(new) - new - back
        yield name, (p.T * float(scale) + (x, y, z))[i.reshape(-1, 3)]


def from_above(t, box):
    """Highest point of the triangles in every cell of a box (east, north, east, north), north up."""
    x, y = (t[..., 0] - box[0]) / RES, (t[..., 2] + box[3]) / RES
    w, h = int((box[2] - box[0]) / RES), int((box[3] - box[1]) / RES)
    out = np.full((h, w), -np.inf)
    area = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    i0, i1 = np.ceil(x.min(1) - 0.5).astype(int).clip(0, w), (np.floor(x.max(1) - 0.5).astype(int) + 1).clip(0, w)
    j0, j1 = np.ceil(y.min(1) - 0.5).astype(int).clip(0, h), (np.floor(y.max(1) - 0.5).astype(int) + 1).clip(0, h)
    for k in np.flatnonzero((np.abs(area) > 1e-7) & (i1 > i0) & (j1 > j0)):
        a, c, z, d = x[k], y[k], t[k, :, 1], area[k]
        i, j = np.meshgrid(np.arange(i0[k], i1[k]) + 0.5, np.arange(j0[k], j1[k]) + 0.5)
        w1 = ((i - a[0]) * (c[2] - c[0]) - (a[2] - a[0]) * (j - c[0])) / d
        w2 = ((a[1] - a[0]) * (j - c[0]) - (i - a[0]) * (c[1] - c[0])) / d
        v = np.where((w1 >= -1e-9) & (w2 >= -1e-9) & (w1 + w2 <= 1 + 1e-9), z[0] + w1 * (z[1] - z[0]) + w2 * (z[2] - z[0]), -np.inf)
        cell = out[j0[k] : j1[k], i0[k] : i1[k]]
        np.maximum(cell, v, out=cell)
    return np.where(np.isfinite(out), out, np.nan)


def lidar(box):
    with rasterio.open(RAW / "lidar/r0_dsm_050.tif") as d:
        a = d.read(1, window=from_bounds(*box, d.transform)).astype(float)
    return np.where(a > -9000, a - NAVD, np.nan)


def compare(place, t):
    """Prints one row; returns the model, the survey, the compared cells and the box they share."""
    plan = shapely.make_valid(shapely.Polygon(place["ring"]))
    x0, y0, x1, y1 = plan.bounds
    box = (np.floor(x0) - 1, np.floor(y0) - 1, np.ceil(x1) + 1, np.ceil(y1) + 1)
    near = (t[..., 0].max(1) > box[0]) & (t[..., 0].min(1) < box[2]) & (-t[..., 2].min(1) > box[1]) & (-t[..., 2].max(1) < box[3])
    ours, seen = from_above(t[near], box), lidar(box)
    east, north = np.meshgrid(box[0] + (np.arange(ours.shape[1]) + 0.5) * RES, box[3] - (np.arange(ours.shape[0]) + 0.5) * RES)
    here = shapely.contains_xy(plan.buffer(-1.0), east, north) & np.isfinite(ours) & np.isfinite(seen)
    if not here.any():
        print(f"{place['id']:28s} nothing to compare")
        return ours, seen, here, box
    d = (ours - seen)[here]
    a = np.abs(d)
    print(f"{place['id']:28s} {here.sum() * RES * RES:6.0f} m2  median {np.median(a):5.2f}  p90 {np.percentile(a, 90):6.2f}  offset {np.median(d):+5.2f}  beyond 2 m {np.mean(a > 2) * 100:4.1f} %   {LATER.get(place['id'], '')}", flush=True)
    return ours, seen, here, box


def scene():
    """The places and all triangles of the main meshes in scene axes."""
    info = json.loads((OUT / "models/riverfront.area.json").read_text())
    at = {m["name"]: m["at"] for m in info["meshes"]}
    parts = [t + np.array((at[name][0], at[name][1], -at[name][2])) for name, t in meshes(OUT / "models/riverfront.bin")]
    return info["places"], np.concatenate(parts)


if __name__ == "__main__":
    places, triangles = scene()
    for p in places:
        if p["id"] in sys.argv[1:] or (len(sys.argv) < 2 and p["id"] not in SKIP):
            compare(p, triangles)
