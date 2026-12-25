"""Reads the roof steps of one building out of the 2017 lidar, as outlines with heights.

    python pipeline/models/north/measure.py ANGLE EAST,NORTH EAST,NORTH EAST,NORTH ...

The points are the building's outline in local metres. Prints its level roofs in the building's own axes (u along ANGLE,
degrees counted from east towards north, v to the left of it, both from the first point) with their heights above the ground
beside the wall, ready to be copied into plans.json. A tool for the person who draws the model: build.py does not need it.
"""
import sys
from pathlib import Path

import numpy as np
import shapely
from rasterio.features import shapes
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common import RAW  # noqa: E402

RES = 0.5


def raster(name, box):
    import rasterio

    with rasterio.open(RAW / "lidar" / name) as d:
        a = d.read(1, window=from_bounds(*box, d.transform), boundless=True, fill_value=np.nan).astype(float)
    a[a < -9000] = np.nan
    return a


def plateaus(h, mask, least=14.0, step=0.7):
    """Labels level areas: neighbours belong together while the surface climbs less than `step` between cells."""
    z = np.where(mask, h, np.nan)
    f = ndimage.median_filter(np.nan_to_num(z, nan=-99), 3)
    f[~mask] = np.nan
    label = np.zeros(h.shape, int)
    left = mask.copy()
    n = 0
    while True:
        v = f[left]
        if len(v) * RES * RES < least:
            break
        # The most common height first, then everything connected to it within reach of the step.
        hist, edge = np.histogram(v, np.arange(np.nanmin(v) - 0.3, np.nanmax(v) + 0.6, 0.3))
        k = int(np.argmax(hist))
        if hist[k] * RES * RES < least * 0.4:
            break
        mid = edge[k] + 0.15
        near = left & (np.abs(f - mid) < step)
        lab, m = ndimage.label(near)
        size = ndimage.sum(near, lab, range(1, m + 1)) * RES * RES
        big = [i + 1 for i in range(m) if size[i] >= least]
        if not big:
            left &= ~near
            continue
        for i in big:
            n += 1
            label[lab == i] = n
        left &= ~near
    if n == 0:
        return label
    # What is left (edges, plant) goes to the nearest plateau.
    idx = ndimage.distance_transform_edt(label == 0, return_distances=False, return_indices=True)
    return np.where(mask, label[tuple(idx)], 0)


def square_up(ring, tol=0.7, free=14.0):
    """Straightens an outline in the building's axes: edges near an axis become exactly parallel to it."""
    p = np.asarray(shapely.Polygon(ring).simplify(tol).exterior.coords)[:-1]
    lines = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        d = b - a
        length = float(np.hypot(*d))
        ang = np.degrees(np.arctan2(d[1], d[0])) % 180
        kind = "u" if min(ang, 180 - ang) < free else "v" if abs(ang - 90) < free else "x"
        lines.append([kind, a, b, length])
    # Join neighbours that run along one axis at almost the same place.
    changed = True
    while changed and len(lines) > 3:
        changed = False
        for i in range(len(lines)):
            j = (i + 1) % len(lines)
            a, b = lines[i], lines[j]
            if a[0] == b[0] != "x":
                k = 1 if a[0] == "u" else 0
                ca, cb = (a[1][k] + a[2][k]) / 2, (b[1][k] + b[2][k]) / 2
                c = (ca * a[3] + cb * b[3]) / (a[3] + b[3])
                s, e = a[1].copy(), b[2].copy()
                s[k] = e[k] = c
                lines[i] = [a[0], s, e, a[3] + b[3]]
                del lines[j]
                changed = True
                break
    eq = []
    for kind, a, b, _ in lines:
        if kind == "u":
            eq.append((0.0, 1.0, (a[1] + b[1]) / 2))
        elif kind == "v":
            eq.append((1.0, 0.0, (a[0] + b[0]) / 2))
        else:
            d = (b - a) / np.hypot(*(b - a))
            eq.append((-d[1], d[0], -d[1] * a[0] + d[0] * a[1]))
    out = []
    for (a1, b1, c1), (a2, b2, c2), (_, _, b, _) in zip(eq, eq[1:] + eq[:1], lines):
        det = a1 * b2 - a2 * b1
        q = np.array([(c1 * b2 - c2 * b1) / det, (a1 * c2 - a2 * c1) / det]) if abs(det) > 0.2 else b
        out.append(q if np.hypot(*(q - b)) < 3.0 else b)
    return np.round(np.array(out), 1)


def measure(outline, turn, origin, pad=0.7, least=14.0, step=0.7):
    """Plateaus of one footprint: [(height, area, ring in u, v)], and the ground beside it."""
    g = shapely.Polygon(outline).buffer(pad, join_style="mitre")
    x0, y0, x1, y1 = np.round(np.array(g.bounds) + [-6, -6, 6, 6])
    dsm, dtm = raster("r0_dsm_050.tif", (x0, y0, x1, y1)), raster("r0_dtm_050.tif", (x0, y0, x1, y1))
    t = from_origin(x0, y1, RES, RES)
    yy, xx = np.mgrid[0 : dsm.shape[0], 0 : dsm.shape[1]]
    e, n = x0 + (xx + 0.5) * RES, y1 - (yy + 0.5) * RES
    inside = shapely.contains_xy(g, e, n) & ~np.isnan(dsm)
    ring = shapely.contains_xy(shapely.Polygon(outline).buffer(4), e, n) & ~shapely.contains_xy(shapely.Polygon(outline).buffer(1.5), e, n)
    ground = float(np.nanmedian(dtm[ring]))
    label = plateaus(dsm - ground, inside, least, step)
    a = np.radians(turn)
    rows = []
    for shape, value in shapes(label.astype("int32"), mask=label > 0, transform=t):
        p = np.asarray(shape["coordinates"][0], float) - origin
        uv = np.stack([p[:, 0] * np.cos(a) + p[:, 1] * np.sin(a), -p[:, 0] * np.sin(a) + p[:, 1] * np.cos(a)], 1)
        area = shapely.Polygon(uv).area
        if area < least:
            continue
        here = label == int(value)
        z = (dsm - ground)[here]
        rows.append((float(np.median(z)), float(np.percentile(z, 10)), float(np.percentile(z, 90)), area, square_up(uv)))
    return ground, sorted(rows, key=lambda r: -r[3])


if __name__ == "__main__":
    points = [tuple(float(v) for v in p.split(",")) for p in sys.argv[2:]]
    ground, rows = measure(points, float(sys.argv[1]), np.asarray(points[0]))
    print(f"ground {ground:.1f} m NAVD88")
    for mid, low, high, area, ring in rows:
        print(f"{mid:5.1f} m ({low:.1f} to {high:.1f}), {area:5.0f} m2: {[tuple(float(v) for v in p) for p in ring]}")
