"""Decks and pavements of the published street data, so that the brick crossings of Harbor Town fit them whenever they are rebuilt."""
import gzip
import struct

import mapbox_earcut as earcut
import numpy as np
import shapely

from common import OUT
from roads.pack import COLUMNS

BARRIER = 2  # flag of the lines along the edges of a bridge deck, see pipeline/roads/wide.py
BESIDE = (2, 7, 8)  # surfaces that lie behind a kerb: walk, grass strip, apron (pipeline/roads/core.py)


def columns(path):
    """Columns of one street tile in metres; pipeline/roads/pack.py describes the format."""
    b = gzip.decompress(path.read_bytes())
    _, east, north, low, step, step_h, count = struct.unpack_from("<4s5fI", b)
    heads = [struct.unpack_from("<II", b, 28 + 8 * i) for i in range(count)]
    at, out = 28 + 8 * count, {}
    for name, (kind, size) in zip(COLUMNS, heads):
        if kind == 0:
            v = np.frombuffer(b, np.uint8, size, at).astype(float)
        else:
            z = np.frombuffer(b, np.uint8, size, at).astype(int) | np.frombuffer(b, np.uint8, size, at + size).astype(int) << 8
            v = (np.cumsum(np.where(z & 1, -(z + 1) // 2, z // 2)) & 0xFFFF).astype(float)
        at += size * (1 + kind)
        axis = name.partition(".")[2]
        out[name] = v * step + east if axis == "x" else v * step + north if axis == "y" else v * step_h + low if axis == "h" else v
    return out


def deck(start, end, reach=12.0):
    """The deck between two points: its own start and end, half its width and [metres along, height] in steps. None without street data."""
    middle, sides = (np.asarray(start) + end) / 2, []
    for path in sorted((OUT / "roads" / "decks").glob("*.bin")):
        t, at = columns(path), 0
        for n, flags in zip(t["kerb.n"].astype(int), t["kerb.flags"].astype(int)):
            line = np.stack([t["kerb." + k][at : at + n] for k in "xyh"], 1)
            at += n
            if flags & BARRIER and np.hypot(*(line[[0, -1], :2].mean(0) - middle)) < reach:
                sides.append(line if np.dot(line[-1, :2] - line[0, :2], np.subtract(end, start)) > 0 else line[::-1])
    if len(sides) != 2:
        return None
    s = np.linspace(0, 1, max(map(len, sides)))
    a, b = (np.stack([np.interp(s, np.linspace(0, 1, len(q)), q[:, k]) for k in range(3)], 1) for q in sides)
    line, half = (a + b) / 2, float(np.hypot(*(a - b)[:, :2].T).mean() / 2)
    along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line[:, :2], axis=0).T))])
    return line[0, :2], line[-1, :2], half, np.stack([along, line[:, 2]], 1)


def around(place, reach):
    """What the finest street tiles draw within reach of a place: (triangles, surface of each), points on the kerb tops."""
    lo, hi = np.asarray(place) - reach, np.asarray(place) + reach
    near = lambda p: bool(((p[:, 0] > lo[0]) & (p[:, 0] < hi[0]) & (p[:, 1] > lo[1]) & (p[:, 1] < hi[1])).any())
    faces, kind, tops = [np.zeros((0, 3, 3))], [], [np.zeros((0, 3))]
    for path in sorted((OUT / "roads" / "near").glob("*.bin")):
        east, north = (640 * int(k) - 40960 for k in path.stem.split("_"))
        if hi[0] < east - 40 or lo[0] > east + 680 or hi[1] < north - 40 or lo[1] > north + 680:
            continue
        t = columns(path)
        at = ring = 0
        corner = np.stack([t["vertex." + k] for k in "xyh"], 1)
        for rings, what in zip(t["poly.rings"].astype(int), t["poly.surface"].astype(int)):
            ends = np.cumsum(t["ring.n"][ring : ring + rings]).astype(np.uint32)
            v = corner[at : at + int(ends[-1])]
            at, ring = at + len(v), ring + rings
            if near(v):
                f = v[earcut.triangulate_float64(v[:, :2].copy(), ends).reshape(-1, 3)]
                faces.append(f), kind.extend([what] * len(f))
        at = 0
        for n, what in zip(t["piece.n"].astype(int), t["piece.surface"].astype(int)):
            s = {k: t["station." + k][at : at + n] for k in ("x", "y", "h", "left", "right", "dl", "dr")}
            at += n
            p = np.stack([s["x"], s["y"], s["h"]], 1)
            if n < 2 or not near(p):
                continue
            d = np.gradient(p[:, :2], axis=0)
            r = np.stack([d[:, 1], -d[:, 0], np.zeros(n)], 1) / np.maximum(np.hypot(*d.T), 1e-6)[:, None]
            up = np.array([0, 0, 0.01])
            left = p - r * s["left"][:, None] * 0.01 + up * (s["dl"][:, None] - 128)
            right = p + r * s["right"][:, None] * 0.01 + up * (s["dr"][:, None] - 128)
            for a, b in ((left, p), (p, right)):
                f = np.concatenate([np.stack([a[:-1], b[:-1], b[1:]], 1), np.stack([a[:-1], b[1:], a[1:]], 1)])
                faces.append(f), kind.extend([what] * len(f))
        at = 0
        for n in t["kerb.n"].astype(int):
            q = np.stack([t["kerb.x"][at : at + n], t["kerb.y"][at : at + n], t["kerb.h"][at : at + n] + t["kerb.rise"][at : at + n] * 0.01], 1)
            at += n
            if near(q):
                s = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]
                u = np.arange(0, s[-1], 0.2)
                tops.append(np.stack([np.interp(u, s, q[:, k]) for k in range(3)], 1))
    return (np.concatenate(faces), np.array(kind, int)), np.concatenate(tops)


def heights(surface, points):
    """All surfaces under some points: number of the point, height, what it is."""
    f, kind = surface
    if not len(f):
        return np.zeros((0, 3))
    i, k = shapely.STRtree(shapely.polygons(f[:, :, :2])).query(shapely.points(points), predicate="intersects")
    a, b, c = f[k, 0], f[k, 1], f[k, 2]
    x = np.asarray(points)[i]
    cross = lambda u, v: u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    size = cross(b[:, :2] - a[:, :2], c[:, :2] - a[:, :2])
    ok = np.abs(size) > 1e-6
    v = np.divide(cross(x - a[:, :2], c[:, :2] - a[:, :2]), size, where=ok, out=np.zeros(len(size)))
    w = np.divide(cross(b[:, :2] - a[:, :2], x - a[:, :2]), size, where=ok, out=np.zeros(len(size)))
    return np.stack([i, a[:, 2] * (1 - v - w) + b[:, 2] * v + c[:, 2] * w, kind[k]], 1)[ok]


def joint(end, inward, half):
    """Where the pavement meets one end of a deck: its height there, and [metres inwards, height] of what stands above it.

    The street model runs its kerb, grass strip and walk around the end of every pavement, also across the start of a bridge.
    """
    inward = np.asarray(inward, float)
    side = np.array([-inward[1], inward[0]])
    surface, tops = around(end, 9.0)
    s, o = (k.ravel() for k in np.meshgrid(np.arange(-2.0, 6.0, 0.2), np.linspace(-half, half, 9) * 0.92, indexing="ij"))
    n, h, kind = heights(surface, np.asarray(end) + inward * s[:, None] + side * o[:, None]).T
    n = n.astype(int)
    road = ~np.isin(kind, BESIDE) & (s[n] < -0.5) & (np.abs(o[n]) < 2.0)
    level = float(np.median(h[road])) if road.any() else None
    q = tops[:, :2] - end
    across = (np.abs(q @ side) < half - 0.7) & (np.abs(q @ inward + 0.2) < 0.6)
    if level is None or across.sum() < 5:
        return level, np.zeros((0, 2))
    on = np.isin(kind, BESIDE) & (s[n] > -0.5)
    return level, np.concatenate([np.stack([q[across] @ inward, tops[across, 2]], 1), np.stack([s[n[on]], h[on]], 1)])
