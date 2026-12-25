"""Rows of parking stalls, found in the aerial picture.

Stalls repeat every 2.4 to 3.9 m, whether cars stand on them or only the painted lines show. Short
straight segments in the picture say how the lines lean. Each car park is then turned upright, summed
along that direction over the depth of a stall, and searched for the rhythm; its phase says where the
lines are. Rows are kept only where the rhythm is really there, so an empty yard stays empty.
"""
import cv2
import numpy as np
import shapely

from .source import Raster

DEPTH = 5.2  # metres from the head of a stall to the aisle
CELL = 0.25
WINDOW = 15.0


def peaks(a, w, period, most, least, width=0.035):
    """The strongest directions in a weighted set of angles."""
    out = []
    first = None
    a, w = a % period, w.copy()
    t = np.linspace(0, period, int(period / 0.0175), endpoint=False)
    for _ in range(most):
        if w.sum() < 6:
            break
        d = np.abs((a[None] - t[:, None] + period / 2) % period - period / 2)
        s = (w * np.exp(-((d / width) ** 2))).sum(1)
        k = int(s.argmax())
        first = first or s[k]
        if s[k] < least * first:
            break
        m = d[k] < 2 * width
        off = (a[m] - t[k] + period / 2) % period - period / 2
        out.append(float(t[k] + np.average(off, weights=w[m])))
        a, w = a[~m], w[~m]
    return out


def segments(lot, pic):
    """Thin straight lines a few metres long: angles and lengths."""
    x0, y0, x1, y1 = lot.bounds
    s = 0.15
    w, h = int((x1 - x0) / s), int((y1 - y0) / s)
    x, y = np.meshgrid(x0 + (np.arange(w) + 0.5) * s, y1 - (np.arange(h) + 0.5) * s)
    g = np.nan_to_num(pic(x, y)).clip(0, 255).astype(np.uint8)
    l = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(g)[0]
    if l is None:
        return np.zeros(0), np.zeros(0)
    l = l.reshape(-1, 4).astype(float)
    a, b = np.stack([x0 + l[:, 0] * s, y1 - l[:, 1] * s], 1), np.stack([x0 + l[:, 2] * s, y1 - l[:, 3] * s], 1)
    m = (a + b) / 2
    d = b - a
    n = np.hypot(*d.T)
    ok = shapely.contains_xy(lot, m[:, 0], m[:, 1]) & (n > 2.2) & (n < 7.5)
    return np.arctan2(d[ok, 1], d[ok, 0]), n[ok]


def axes(g, lines):
    """Likely directions of the rows: the longest sides of the car park and its aisles."""
    a, w = [], []
    for r, f in [*((r, 1) for r in shapely.get_parts(shapely.boundary(shapely.simplify(g, 0.8)))), *((l, 3) for l in lines)]:
        c = shapely.get_coordinates(r)
        d = np.diff(c, axis=0)
        a.append(np.arctan2(d[:, 1], d[:, 0])), w.append(np.hypot(*d.T) * f)
    return peaks(np.concatenate(a), np.concatenate(w), np.pi, 4, 0.18)


def box_sum(v, n, axis):
    c = np.cumsum(np.concatenate([np.zeros_like(np.take(v, [0], axis)), v], axis), axis)
    size = v.shape[axis]
    i = np.arange(size)
    return np.take(c, np.minimum(i + (n + 1) // 2, size), axis) - np.take(c, np.maximum(i - n // 2, 0), axis)


def rhythm(G, M, lean):
    """For every place the best pitch and how clear it is. Rows run along the second axis; every other line is tried."""
    n = int(round(4.2 / CELL))
    nv, nu = G.shape
    i, j = np.arange(nv)[:, None], np.arange(nu)[None]
    k = j + np.round(lean * i).astype(int)  # leaning lines stand upright after this
    ok = (k >= 0) & (k < nu)
    k = np.clip(k, 0, nu - 1)
    G, M = G[i, k], M[i, k] * ok
    m = box_sum(M, n, 0)[::2]
    f = box_sum(G * M, n, 0)[::2] / np.maximum(m, 1)
    full = m > 0.8 * n
    f = np.where(full, f, 0)
    q = int(round(6.5 / CELL))
    f -= box_sum(f, q, 1) / np.maximum(box_sum(full.astype(np.float32), q, 1), 1)
    f = np.where(full, np.clip(f, -26, 26), 0).astype(np.float32)
    L = int(round(WINDOW / CELL))
    power = box_sum(f * f, L, 1) + 45.0
    count = box_sum(full.astype(np.float32), L, 1)
    u = np.arange(nu) * CELL
    best, pitch = np.zeros_like(f), np.zeros_like(f)
    wide = np.hypot(1, lean)
    for p in np.arange(2.42, 3.02, 0.06) * wide:
        w = np.exp(-2j * np.pi * u / p).astype(np.complex64)
        c = np.abs(box_sum(f * w[None], L, 1)) ** 2 * 2 / (power * np.maximum(count, 1))
        hit = c > best
        best, pitch = np.where(hit, c, best), np.where(hit, p, pitch)
    return best * (count > 0.6 * L), pitch, full


def phase(G, v0, a, b, p, lean):
    """Where the painted lines of one row lie, and its exact pitch."""
    n = int(round(4.0 / CELL / 2))
    rows = np.arange(max(v0 - n, 0), min(v0 + n, G.shape[0]))
    fine = 0.1
    u = np.arange(a * CELL, b * CELL, fine)
    x = (u[None] + lean * (rows[:, None] - v0) * CELL) / CELL
    i = np.clip(np.floor(x).astype(int), 0, G.shape[1] - 2)
    f = np.clip(x - i, 0, 1)
    s = G[rows[:, None], i] * (1 - f) + G[rows[:, None], i + 1] * f
    mean, busy = np.median(s, 0), s.std(0)
    k = int(0.6 / fine)
    ridge = mean - 0.5 * (np.roll(mean, k) + np.roll(mean, -k))
    ridge[:k] = ridge[-k:] = 0
    v = np.clip(ridge, -10, 14) / 6 - np.clip(busy, 0, 40) / 14
    best = None
    for q in np.linspace(p - 0.09, p + 0.09, 13):
        for o in np.arange(0, q, fine):
            t = np.arange(o, u[-1] - u[0], q)
            if len(t) < 4:
                continue
            w = np.interp(t, u - u[0], v).mean() - np.interp(t + q / 2, u - u[0], v).mean()
            if best is None or w > best[0]:
                best = (w, q, o)
    return best and (best[0], best[1], a * CELL + best[2])


def rows(lot, aisles, pic, blocked):
    """Rows of one car park: (start, end, lean, half depth, stalls, clearness)."""
    found = []
    sa, sw = segments(lot, pic)
    marks = peaks(sa, sw, np.pi, 6, 0.10) if len(sa) else []
    for th in axes(lot, aisles):
        c, s = np.cos(th), np.sin(th)
        R = np.array([[c, s], [-s, c]])
        q = shapely.get_coordinates(lot) @ R.T
        lo, hi = q.min(0) - 1, q.max(0) + 1
        nu, nv = ((hi - lo) / CELL).astype(int)
        if nu < 40 or nv < 18:
            continue
        uu, vv = np.meshgrid(lo[0] + (np.arange(nu) + 0.5) * CELL, lo[1] + (np.arange(nv) + 0.5) * CELL)
        p = np.stack([uu.ravel(), vv.ravel()], 1) @ R
        M = shapely.contains_xy(lot, p[:, 0], p[:, 1]).reshape(nv, nu).astype(np.float32)
        G = np.nan_to_num(pic(p[:, 0], p[:, 1])).reshape(nv, nu)
        leans = [0.0]
        for f in marks:
            d = (f - th) % np.pi
            if np.radians(38) < d < np.radians(142):
                z = 1 / np.tan(d)
                if all(abs(z - x) > 0.07 for x in leans):
                    leans.append(float(z))
        for lean in leans:
            C, P, full = rhythm(G, M, lean)
            need = 0.28 if not lean else 0.33
            for j in range(int(1.1 / CELL), len(C) - int(1.1 / CELL)):
                on = (C[j] > need) & full[j]
                if on.sum() < 9.5 / CELL:
                    continue
                cut = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0]))
                for a, b in zip(cut[::2], cut[1::2]):
                    if (b - a) * CELL >= 9.5:
                        clear = float(C[j, a:b].mean())
                        v0 = 2 * j
                        g = int(round(lean * v0))
                        found.append((clear * (b - a), lean, v0, max(a + g, 0), min(b + g, nu), float(np.median(P[j, a:b])), clear, lo, R, G))
    found.sort(key=lambda x: -x[0])
    kept, taken = [], blocked
    for _, lean, v0, a, b, p, clear, lo, R, G in found:
        if (b - a) * CELL < 9.5:
            continue
        v = lo[1] + (v0 + 0.5) * CELL
        z = lean * DEPTH / 2
        rect = lambda x, y: shapely.Polygon(np.array([[x - z, v - DEPTH / 2], [y - z, v - DEPTH / 2], [y + z, v + DEPTH / 2], [x + z, v + DEPTH / 2]]) @ R)
        g = rect(lo[0] + a * CELL, lo[0] + b * CELL)
        if taken is not None and shapely.area(shapely.intersection(g, taken)) > 0.09 * g.area:
            continue
        f = phase(G, v0, a, b, p, lean)
        if not f or f[0] < 0.25:
            continue
        _, p, o = f
        n = int(np.floor((lo[0] + b * CELL - (lo[0] + o)) / p + 0.35))
        x0 = lo[0] + o
        room = shapely.buffer(lot, 0.7)
        while n and not shapely.contains(room, rect(x0 + (n - 1) * p, x0 + n * p)):
            n -= 1
        while n and not shapely.contains(room, rect(x0, x0 + p)):
            x0, n = x0 + p, n - 1
        if n < 4:
            continue
        g = rect(x0, x0 + n * p)
        taken = g if taken is None else shapely.union(taken, g)
        for k in range(0, n, 60):
            m = min(60, n - k)
            ends = np.array([[x0 + k * p, v], [x0 + (k + m) * p, v], [x0 + k * p + z, v + DEPTH / 2]]) @ R
            kept.append((ends[0], ends[1], ends[2], m, clear))
    return kept


def spaces(osm, box):
    """Single stalls drawn in the map: their long sides, each once, and their middles with a heading."""
    b = shapely.box(*box)
    lines, places, seen = [], [], set()
    for a in osm["areas"]:
        if a["tags"].get("amenity") != "parking_space" or not b.contains(a["g"]) or not 6 < a["g"].area < 34:
            continue
        r = shapely.minimum_rotated_rectangle(a["g"])
        if r.geom_type != "Polygon":
            continue
        c = shapely.get_coordinates(r)[:4]
        u, v = c[1] - c[0], c[2] - c[1]
        if np.hypot(*u) < np.hypot(*v):
            c, u = np.roll(c, -1, 0), v
        for x, y in ((c[0], c[1]), (c[3], c[2])):
            key = tuple(np.round((x + y) / 2 / 0.6).astype(int))
            if any((key[0] + i, key[1] + j) in seen for i in (-1, 0, 1) for j in (-1, 0, 1)):
                continue
            seen.add(key)
            lines.append((x, y))
        places.append((c.mean(0), np.arctan2(u[1], u[0]), a["tags"].get("parking_space")))
    return lines, places


def find(lots, aisles, blocked=None, picture=None):
    """All rows in all car parks: centre line from a to b, c above a where the first line ends, number of stalls, clearness."""
    pic = picture or Raster("imagery/r0_2025_030.tif", band=1, keep=40)
    tree = shapely.STRtree(np.array(aisles, dtype=object)) if len(aisles) else None
    out = []
    for g in lots:
        if g.area < 140:
            continue
        near = [shapely.intersection(aisles[i], g) for i in tree.query(g, predicate="intersects")] if tree is not None else []
        b = shapely.intersection(blocked, shapely.box(*g.bounds)) if blocked is not None else None
        out += rows(g, [x for x in near if not x.is_empty], pic, b if b is not None and not b.is_empty else None)
    return out
