"""How much of the open sky reaches a part of a bridge: one number a bar, one a corner of everything solid.

The steel fills a grid of cells with a density, so that a ray loses as much light in a cell as the bars in it would hide.
Decks block what comes from above; seen from above they are lit ground like any other. From every bar rays run out in all
directions, through ever coarser copies of the grid the further they get. That is what makes the inside of a truss dark
and the floor beams under a road darker still, which no light in the scene could tell on its own.
"""
import numpy as np

from .kit import *

TILE, MARGIN = 128, 64
RAYS = 56
STEPS = [(0, 1.0, 1.0), (0, 2.0, 1.0), (0, 3.0, 1.0), (0, 4.0, 1.0), (1, 5.5, 2.0), (1, 7.5, 2.0), (1, 9.5, 2.0), (1, 11.5, 2.0),
         (2, 14.5, 4.0), (2, 18.5, 4.0), (2, 22.5, 4.0), (2, 26.5, 4.0), (3, 32.5, 8.0), (3, 40.5, 8.0), (3, 48.5, 8.0), (3, 56.5, 8.0)]
GROUND = 0.35  # brightness of land and water against the sky above them
OPAQUE = 6.0   # a deck hides everything behind it, whatever the angle
SHEET = (ROAD, ASPHALT, PLANKS, ROOF)


def covers(rec):
    """Share of each pair of faces that is steel, as meanCover in bridge.bars.glsl."""
    def of(pat, h):
        e = np.minimum(0.09, 0.3 * h) / h
        half = np.minimum(0.47 * h, 0.16)
        reach = np.minimum(0.3 * rec["period"], 1.4 * half)
        c = np.ones(len(pat))
        for p, v in ((LATTICE, 0.24 + 0.76 * e), (ZIGZAG, 0.16 + 0.84 * e), (OVALS, 1 - (4 * reach - 0.86 * half) * half / (2 * h * rec["period"])), (BATTENS, 0.42), (NONE, 0.0), (PICKETS, 0.24),
                     (MESH, 0.22), (TIES, 0.58), (GRATE, 0.6), (DIAMONDS, 0.36), (POSTS, 0.07), (GRATING, 0.3), (EDGES, np.minimum(0.07 / h, 1.0))):
            m = pat == p
            c[m] = np.broadcast_to(v, len(pat))[m]
        return c
    hw, hd = np.maximum(rec["w"], 0.01) / 2, np.maximum(rec["d"], 0.01) / 2
    return of(rec["pat"][:, 0], hd), of(rec["pat"][:, 1], hw), of(rec["pat"][:, 2], hw)


def hidden_area(rec):
    """Square metres a metre of bar hides on average, seen from anywhere."""
    side, top, foot = covers(rec)
    twice = lambda c: 1 - (1 - c) ** 2
    lid = (top + foot) / 2
    area = (2 * rec["d"] * twice(side) + 2 * rec["w"] * twice(lid)) / 4
    flat = rec["shape"] == SCREEN
    area[flat] = (rec["d"] * side / 2)[flat]
    beam = rec["shape"] == IBEAM
    area[beam] = (rec["d"] / 2 + rec["w"])[beam] * 0.8
    return area


def along(rec, step):
    """Points along every bar, about a step apart: which bar, where."""
    n = np.maximum(1, np.ceil(np.linalg.norm(rec["p1"] - rec["p0"], axis=1) / step).astype(int))
    who = np.repeat(np.arange(len(n)), n)
    k = np.arange(len(who)) - np.repeat(np.r_[0, np.cumsum(n)[:-1]], n)
    t = (k + 0.5) / n[who]
    return who, rec["p0"][who] + (rec["p1"][who] - rec["p0"][who]) * t[:, None], n


def sheets(meshes, paints):
    """Points on road surfaces, floors and roofs with the area each stands for."""
    pts, areas = [], []
    soffit = [paints[p] for p in ("deck_under", "slab_under")]
    for m in meshes:
        tri = m["index"].reshape(-1, 3)
        mat, paint = m["mat"][tri[:, 0], 0] & 15, m["mat"][tri[:, 0], 1]
        keep = np.isin(mat, SHEET) | ((mat == CONCRETE) & np.isin(paint, soffit))
        a, b, c = (m["pos"][tri[keep, i]] for i in range(3))
        cross = np.cross(b - a, c - a)
        size = np.linalg.norm(cross, axis=1) / 2
        flat = np.abs(cross[:, 1]) > 1.2 * size  # near enough level
        a, b, c, size = a[flat], b[flat], c[flat], size[flat]
        n = np.maximum(1, np.ceil(size / 0.4).astype(int))
        who = np.repeat(np.arange(len(n)), n)
        k = np.arange(len(who)) + 0.5
        u, v = (k * 0.7548776662) % 1, (k * 0.5698402909) % 1
        over = u + v > 1
        u[over], v[over] = 1 - u[over], 1 - v[over]
        pts.append(a[who] + (b - a)[who] * u[:, None] + (c - a)[who] * v[:, None])
        areas.append((size / n)[who])
    return np.concatenate(pts), np.concatenate(areas)


def directions(n=RAYS):
    i = np.arange(n) + 0.5
    y = 1 - 2 * i / n
    a = np.pi * (1 + 5 ** 0.5) * i
    r = np.sqrt(1 - y * y)
    return np.stack([r * np.cos(a), y, r * np.sin(a)], 1)


def coarser(g, flat):
    """The grid at half the resolution; `flat` keeps thin layers apart for rays that run nearly level."""
    levels = [g]
    for k in range(3):
        g = levels[-1]
        g = (g[0::2] + g[1::2])
        g = (g[:, :, 0::2] + g[:, :, 1::2]) / 4
        if not flat or k:
            g = (g[:, 0::2] + g[:, 1::2]) / 2
        levels.append(g)
    return levels


def openness(points, normals, covered, rec, meshes, paints):
    """0 to 1 for every point. A normal of zero stands for a bar, which looks every way; covered: a deck lies on it."""
    who, at, _ = along(rec, 0.5)
    steel = hidden_area(rec)[who] * (np.linalg.norm(rec["p1"] - rec["p0"], axis=1) / np.bincount(who, minlength=len(rec["w"])))[who]
    flat_at, flat_area = sheets(meshes, paints)
    flat_at, flat_area = flat_at - UP * 0.8, flat_area * 0.5 * OPAQUE
    wall = np.abs(normals).sum(1) > 0
    begin = points + normals * 0.5
    out = np.ones(len(points))
    tile = np.floor(points[:, [0, 2]] / TILE).astype(int)
    code = (tile[:, 0] + 4096) * 16384 + tile[:, 1] + 4096
    order = np.argsort(code, kind="stable")
    _, first = np.unique(code[order], return_index=True)
    for i, j in zip(first, np.r_[first[1:], len(order)]):
        q = order[i:j]
        lo = np.array([tile[q[0], 0] * TILE - MARGIN, 0, tile[q[0], 1] * TILE - MARGIN], float)
        near = lambda p: ((p[:, [0, 2]] >= lo[[0, 2]]) & (p[:, [0, 2]] < lo[[0, 2]] + TILE + 2 * MARGIN)).all(1)
        a, b = near(at), near(flat_at)
        if not a.any() and not b.any():
            continue
        y = np.concatenate([at[a, 1], flat_at[b, 1]])
        lo[1] = np.floor(y.min()) - 1
        shape = (TILE + 2 * MARGIN, int(np.ceil((y.max() + 1 - lo[1]) / 8)) * 8, TILE + 2 * MARGIN)
        fill = lambda p, amount: np.bincount(np.ravel_multi_index(np.floor(p - lo).astype(int).T, shape), amount, minlength=np.prod(shape)).reshape(shape).astype(np.float32)
        bars = fill(at[a], steel[a])
        roof = bars + fill(flat_at[b], flat_area[b])
        grids = {(down, flat): coarser(bars if down else roof, flat) for down in (False, True) for flat in (False, True)}
        n, walls = normals[q], wall[q]
        got, all_ = np.zeros(len(q)), np.zeros(len(q))
        for d in directions():
            w = np.where(walls, np.maximum(n @ d, 0), 1.0) * (GROUND if d[1] < 0 else 1.0)
            use = np.nonzero(w > 0.02)[0]
            depth = np.zeros(len(use), np.float32)
            start = begin[q[use]] - lo
            flat = abs(d[1]) < 0.5
            levels = grids[(d[1] < 0, flat)]
            for level, reach, length in STEPS:
                g = levels[level]
                size = np.array([2 ** level, 2 ** (max(level - 1, 0) if flat else level), 2 ** level])
                c = np.floor((start + d * reach) / size).astype(int)
                ok = ((c >= 0) & (c < g.shape)).all(1)
                depth[ok] += g[c[ok, 0], c[ok, 1], c[ok, 2]] * length
            through = np.exp(-depth)
            if d[1] > 0.12:
                through[covered[q[use]]] = 0
            got[use] += w[use] * through
            all_ += w
        out[q] = got / np.maximum(all_, 1e-6)
    return out


def shade(rec, meshes, paints):
    """Open sky of every bar, and of every corner of each mesh."""
    who, at, _ = along(rec, 9.0)
    points, normals, covered, back = [at], [np.zeros_like(at)], [rec["under"][who] > 0], []
    for m in meshes:  # corners less than half a metre apart that face the same way share one result
        n = unit(m["nrm"])
        key = np.hstack([np.round(m["pos"] * 2), np.round(n * 3)]).astype(np.int32)
        _, one, same = np.unique(key, axis=0, return_index=True, return_inverse=True)
        points.append(m["pos"][one])
        normals.append(n[one])
        covered.append(np.zeros(len(one), bool))
        back.append(same.ravel())
    o = openness(np.concatenate(points), np.concatenate(normals), np.concatenate(covered), rec, meshes, paints)
    o = np.split(o, np.cumsum([len(p) for p in points])[:-1])
    return np.bincount(who, o[0]) / np.bincount(who), [x[k] for x, k in zip(o[1:], back)]
