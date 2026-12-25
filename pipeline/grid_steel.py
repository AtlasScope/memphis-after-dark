"""Reads the steel of the substations out of the lidar points: beams, columns, tubes, posts and what stands between them.

    python pipeline/grid_steel.py [number of a yard on the map ...]     after grid_lidar.py yards; ten minutes for all

In the surveys a tube is a thin row of points, a lattice beam the four rows of its corner angles with the zigzag between
them, a column a pile of points above each other. So rows are grown first, in any direction, then rows that belong
together become beams, and under everything that lies level the points are asked where it stands. Only where they do not
answer is a support set by rule: at the ends, and never further apart than usual. Result: MAD_RAW/power/yards_read.pkl,
for every yard a list of members. What lies: (kind, one end, other end in metres east, north and up, half width). What
stands: (kind, east, north, top, half width, turn, whether the points show it).
"""
import pickle
import sys
import time

import numpy as np
from scipy.ndimage import label
from scipy.spatial import cKDTree

from common import RAW

BEAM, TUBE, COLUMN, POST, MAST, WIRE, GEAR, RAIL, LEG = range(9)
HOME = RAW / "power"
CELL = 0.25  # for the sections of beams
HIGH = 10.5  # what is thin and higher than this hangs, what is lower lies on posts


def rows_of(p):
    """Thin rows of points that run about level: (one end, other end, numbers of their points), each point in one row."""
    tree = cKDTree(p)
    far, near = tree.query(p, k=min(12, len(p)), distance_upper_bound=1.7)
    ok = near < len(p)
    q = p[np.where(ok, near, 0)]
    count = ok.sum(1)
    mid = (q * ok[..., None]).sum(1) / np.maximum(count, 1)[:, None]
    x = (q - mid[:, None]) * ok[..., None]
    w, v = np.linalg.eigh(np.einsum("nki,nkj->nij", x, x))
    axis, thin = v[:, :, 2], 1 - w[:, 1] / np.maximum(w[:, 2], 1e-9)
    seeds = np.flatnonzero((count > 3) & (thin > 0.75) & (np.abs(axis[:, 2]) < 0.3))
    free, out = np.ones(len(p), bool), []

    def fit(k):
        m = p[k].mean(0)
        return m, np.linalg.svd(p[k] - m, full_matrices=False)[2][0]

    for i in seeds[np.argsort(-thin[seeds] * np.minimum(count[seeds], 8))]:
        if not free[i]:
            continue
        a, got = axis[i], np.array(tree.query_ball_point(p[i], 1.7))
        d = p[got] - p[i]
        got = got[(np.linalg.norm(d - np.outer(d @ a, a), axis=1) < 0.18) & free[got]]
        if len(got) < 4:
            continue
        for sign in (1, -1):
            m, b = fit(got)
            b = b * sign * np.sign(b @ a or 1)
            while True:
                t = (p[got] - m) @ b
                end = t.max()
                m2, b2 = fit(got[t > end - 7]) if (t > end - 7).sum() > 5 else (m, b)
                b2 = b2 * np.sign(b2 @ b or 1)
                if b2 @ b < 0.99:
                    break
                m, b = m2, b2
                end = ((p[got] - m) @ b).max()
                for ahead, r, wide in ((1.2, 1.25, 0.2), (2.2, 1.2, 0.15)):
                    k = np.array(tree.query_ball_point(m + b * (end + ahead), r), int)
                    if not len(k):
                        continue
                    d = p[k] - m
                    s = d @ b
                    k = k[(s > end + 1e-6) & (np.linalg.norm(d - np.outer(s, b), axis=1) < wide)]
                    if len(k):
                        break
                else:
                    break
                if not len(k):
                    break
                got = np.concatenate([got, k])
        got = np.unique(got)
        m, b = fit(got)
        t = (p[got] - m) @ b
        length = t.max() - t.min()
        if length < 2.0 or len(got) < max(5, 0.7 * length) or free[got].mean() < 0.6:
            continue
        out.append((m + b * t.min(), m + b * t.max(), got))
        # The next rows are not grown out of the points beside this one
        free[got] = False
        for s in np.arange(t.min(), t.max(), 0.3):
            free[tree.query_ball_point(m + b * s, 0.22)] = False
    return out


class Yard:
    """The points of one yard, with quick access to those round a line."""

    def __init__(self, p):
        self.p, self.tree = p, cKDTree(p[:, :2])

    def beside(self, a, b, wide):
        """Points beside a line in plan: numbers, and their places along it, across it and up."""
        d = (b - a)[:2]
        L = max(np.hypot(*d), 1e-6)
        u = d / L
        k = np.unique(np.concatenate([np.array(q, int) for q in self.tree.query_ball_point([a[:2] + u * t for t in np.arange(-0.5, L + 0.51, wide)], 1.2 * wide)]))
        if not len(k):
            return k, np.zeros((0, 3))
        x = self.p[k, :2] - a[:2]
        return k, np.stack([x @ u, x @ np.array([-u[1], u[0]]), self.p[k, 2]], 1)


def section(yard, a, b):
    """The lattice beam a row from a to b belongs to: the box round all steel that runs beside it and is tied to it, left,
    right, bottom and top in metres from the row. None for a tube or a single piece of steel."""
    L = np.hypot(*(b - a)[:2])
    k, q = yard.beside(a, b, 2.4)
    s, z = q[:, 1], q[:, 2] - (a[2] + (b[2] - a[2]) * np.clip(q[:, 0] / L, 0, 1))
    ok = (q[:, 0] > -0.3) & (q[:, 0] < L + 0.3) & (np.abs(s) < 2.3) & (np.abs(z) < 2.3)
    n, bins = 21, max(2, int(round(L)))
    i, j = np.round(s[ok] / CELL).astype(int) + n // 2, np.round(z[ok] / CELL).astype(int) + n // 2
    t = np.clip(q[ok, 0] / L * bins, 0, bins - 1).astype(int)
    full = np.zeros((n, n, bins), bool)
    full[i, j, t] = True
    share = full.mean(2)
    tied, _ = label(share >= min(0.12, 1.01 / bins if bins > 8 else 0.12), np.ones((3, 3)))
    own = tied[n // 2, n // 2] or tied[n // 2 - 1 : n // 2 + 2, n // 2 - 1 : n // 2 + 2].max()
    part = np.argwhere((tied == own) & (share >= 0.32)) if own else np.zeros((0, 2), int)
    if not len(part):
        return None
    lo, hi = (part.min(0) - n // 2) * CELL, (part.max(0) - n // 2) * CELL
    side = max(hi - lo)
    # Lattice beams are deep enough to be told from a tube, not deeper than a man is tall and a bit, and long for their size
    if not 0.4 < side <= 2.3 or L < max(3.6, 2.6 * side):
        return None
    return float(lo[0]), float(hi[0]), float(lo[1]), float(hi[1])


def level(yard, rows):
    """Beams, tubes, single rails and hanging wires out of the rows, the longest first; what lies inside a beam goes with it."""
    rows = [r for r in rows if np.hypot(*(r[1] - r[0])[:2]) > 1.8]
    rows.sort(key=lambda r: -np.hypot(*(r[1] - r[0])[:2]))
    A, B = np.array([r[0] for r in rows]).reshape(-1, 3), np.array([r[1] for r in rows]).reshape(-1, 3)
    D = (B - A)[:, :2]
    D /= np.maximum(np.hypot(*D.T), 1e-6)[:, None]
    free, out = np.ones(len(rows), bool), []
    for i in range(len(rows)):
        if not free[i]:
            continue
        free[i] = False
        a, b, u = A[i].copy(), B[i].copy(), D[i]
        v = np.array([-u[1], u[0]])
        slope = (b[2] - a[2]) / np.hypot(*(b - a)[:2])
        box = section(yard, a, b) if abs(slope) < 0.06 else None
        beam = box is not None
        left, right, low, top = box or (0.0, 0.0, 0.0, 0.0)
        s0, s1, z0, z1 = left - 0.35, right + 0.35, low - 0.35, top + 0.35
        t = np.array([0.0, np.hypot(*(b - a)[:2])])
        near = np.flatnonzero(free & (np.abs(D @ u) > 0.996))
        ends = [((X[near][:, :2] - a[:2]) @ u, (X[near][:, :2] - a[:2]) @ v, X[near][:, 2]) for X in (A, B)]
        inside = np.ones(len(near), bool)
        for e in ends:
            dz = e[2] - (a[2] + slope * e[0])
            inside &= (e[1] > s0) & (e[1] < s1) & (dz > z0) & (dz < z1)
        more = True
        while more:
            more = False
            for k in np.flatnonzero(inside & free[near]):
                q = sorted((ends[0][0][k], ends[1][0][k]))
                if q[0] < t[1] + 3.0 and q[1] > t[0] - 3.0:
                    t = np.array([min(t[0], q[0]), max(t[1], q[1])])
                    free[near[k]] = False
                    more = True
        mid = np.r_[v * (left + right) / 2, (low + top) / 2]
        at = lambda s: np.r_[a[:2] + u * s, a[2] + slope * s] + mid
        a, b = at(t[0]), at(t[1])
        if beam:
            a[2] = b[2] = (a[2] + b[2]) / 2
        w, h, L = right - left, top - low, np.hypot(*(b - a)[:2])
        # Buses run long and high; short and low pieces are the frames on which switches and breakers stand
        kind = BEAM if beam else RAIL if max(a[2], b[2]) < 5.4 and L < 9 or L < 3.2 else TUBE
        out.append([kind, a, b, (max(w, 0.3) + max(h, 0.3)) / 4 + 0.05 if beam else 0.055 if kind == TUBE else 0.08])
    return out


def squared(flat):
    """Steel in a yard stands at right angles. A short row of a few points is only roughly aligned: it takes over the
    direction of the long ones round it."""
    mid = np.array([(m[1] + m[2])[:2] / 2 for m in flat]).reshape(-1, 2)
    way = np.array([(m[2] - m[1])[:2] for m in flat]).reshape(-1, 2)
    long, angle = np.hypot(*way.T), np.arctan2(way[:, 1], way[:, 0])
    strong = long > 8
    for m, c, L, t in zip(flat, mid, long, angle):
        d = (angle[strong] - t + np.pi / 4) % (np.pi / 2) - np.pi / 4
        k = (np.abs(d) < np.radians(3 if L > 8 else 15)) & (np.hypot(*(mid[strong] - c).T) < 45 + 0.5 * long[strong])
        if not k.any() or L > 25:
            continue
        w = long[strong][k]
        best = d[k][np.argsort(np.abs(d[k]))[0]] if L > 8 else d[k][w.argmax()]
        near = np.abs(d[k] - best) < np.radians(2)
        turn = np.average(d[k][near], weights=w[near])
        cs, sn = np.cos(turn), np.sin(turn)
        for q in (m[1], m[2]):
            x, y = q[:2] - c
            q[:2] = c[0] + x * cs - y * sn, c[1] + x * sn + y * cs
    return flat


def sag(yard, a, b):
    """How far the middle of a wire from a to b hangs below the straight line, from the points on it."""
    k, q = yard.beside(a, b, 0.9)
    L = np.hypot(*(b - a)[:2])
    t = q[:, 0] / L
    below = a[2] + (b[2] - a[2]) * t - q[:, 2]
    ok = (np.abs(q[:, 1]) < 0.35) & (t > 0.15) & (t < 0.85) & (np.abs(below) < 0.06 * L + 0.3)
    return float(np.clip(np.median(below[ok] / (4 * t[ok] * (1 - t[ok]))), 0, 0.06 * L)) if ok.sum() > 4 else 0.012 * L


def rising(yard, a, b, half, top):
    """How well the points show something that stands under a level member, every half metre along it, and how wide it is."""
    L = np.hypot(*(b - a)[:2])
    k, q = yard.beside(a, b, half + 0.5)
    q = q[(np.abs(q[:, 1]) < half + 0.4) & (q[:, 2] > 1.0) & (q[:, 2] < top)]
    n, levels = int(L / 0.5) + 2, max(1, int((top - 1.0) / 0.5))
    seen = np.zeros((n + 4, levels), bool)
    seen[np.clip(np.round(q[:, 0] / 0.5).astype(int) + 2, 0, n + 3), np.clip(((q[:, 2] - 1.0) / 0.5).astype(int), 0, levels - 1)] = True
    wide = seen.copy()
    wide[1:] |= seen[:-1]
    wide[:-1] |= seen[1:]
    return wide.mean(1)[2 : 2 + n], q


def peaks(share, least, apart):
    """Places where a row of numbers is highest, not nearer to each other than `apart` steps."""
    out, s = [], share.copy()
    while s.max(initial=0) >= least:
        i = int(s.argmax())
        out.append(i)
        s[max(0, i - apart) : i + apart + 1] = 0
    return out


def stand(yard, flat, keep_out):
    """Columns under beams, posts under tubes and legs under rails: (kind, east, north, top, half width, turn, seen)."""
    feet = []

    def near(e, n, r):
        return [f for f in feet if np.hypot(f[1] - e, f[2] - n) < r]

    def add(kind, e, n, top, half, turn, seen):
        r = max(1.6 if kind == COLUMN else 0.9, half * 1.6)
        for f in near(e, n, r):
            f[3], f[4], f[0], f[6] = max(f[3], top), max(f[4], half), min(f[0], kind, key=(COLUMN, POST, LEG).index), f[6] or seen
            return
        feet.append([kind, e, n, top, half, turn, seen])

    beams = [m for m in flat if m[0] == BEAM]
    for kind, a, b, half in sorted(flat, key=lambda m: (m[0] != BEAM, m[0] != TUBE, -np.hypot(*(m[2] - m[1])[:2]))):
        L, z = np.hypot(*(b - a)[:2]), (a[2] + b[2]) / 2
        if kind == TUBE and max(a[2], b[2]) > HIGH:
            continue
        u, turn = (b - a)[:2] / L, float(np.arctan2(*(b - a)[:2][::-1]))
        beam, foot = kind == BEAM, COLUMN if kind == BEAM else LEG if kind == RAIL else POST
        bottom = z - half - 0.3
        if bottom < 1.6:
            continue
        share, q = rising(yard, a, b, half if beam else 0.1, bottom)
        sure = peaks(share, 0.5 if beam else 0.42, 6 if beam else 5)
        held = []
        for i in sure:
            t = np.clip(i * 0.5, 0, L)
            body = q[np.abs(q[:, 0] - t) < 1.4]
            t = float(np.clip(np.median(body[:, 0]), 0, L)) if len(body) else t
            wide = np.mean([np.subtract(*np.percentile(body[:, c], [92, 8])) for c in (0, 1)]) if len(body) > 8 else 0.5
            add(foot, *(a[:2] + u * t), z if beam else a[2] + (b[2] - a[2]) * t / L, float(np.clip(wide / 2, 0.16, 1.1)) if beam else 0.1, turn, True)
            held.append(t)
        # A crossing beam of the same height carries as well as a column does
        v = np.array([-u[1], u[0]])
        for m in beams:
            if m[1] is a or abs((m[1][2] + m[2][2]) / 2 - z) > (1.4 if beam else 3.0):
                continue
            p0, p1 = (m[1][:2] - a[:2]) @ v, (m[2][:2] - a[:2]) @ v
            if p0 * p1 < 1.0 and abs(p1 - p0) > 1:
                x = m[1][:2] + (m[2][:2] - m[1][:2]) * np.clip(p0 / (p0 - p1), 0, 1)
                t = (x - a[:2]) @ u
                if -1.5 < t < L + 1.5 and abs((x - a[:2]) @ v) < 1.5:
                    held.append(float(np.clip(t, 0, L)))
        held.sort()
        step = 22.0 if beam else 11.0
        # Where nothing was seen: a foot at each end, and between feet that are too far apart
        want = [t for t in (min(0.5, L / 2), max(L - 0.5, L / 2)) if not any(abs(t - h) < (0.3 * L if L < 12 else 4.0) for h in held)]
        if L < 3 and (held or len(want) > 1):
            want = [] if held else [L / 2]
        knots = sorted(held + want)
        for s, t in zip(knots, knots[1:]):
            k = int((t - s) // step)
            want += [s + (t - s) * (j + 1) / (k + 1) for j in range(k)]
        for t in want:
            add(foot, *(a[:2] + u * t), z if beam else a[2] + (b[2] - a[2]) * t / L, min(half, 0.45) if beam else 0.1, turn, False)
    return [f for f in feet if not any(np.hypot(f[1] - e, f[2] - n) < r for e, n, r in keep_out)]


def rest_of(yard, flat, feet):
    """Points that none of the members explains."""
    p, left = yard.p, np.ones(len(yard.p), bool)
    for kind, a, b, half in flat:
        k, q = yard.beside(a, b, half + 0.6)
        L = np.hypot(*(b - a)[:2])
        z = q[:, 2] - (a[2] + (b[2] - a[2]) * np.clip(q[:, 0] / max(L, 1e-6), 0, 1))
        left[k[(np.abs(q[:, 1]) < half + 0.4) & (np.abs(z) < half + 0.5) & (q[:, 0] > -0.8) & (q[:, 0] < L + 0.8)]] = False
    for kind, e, n, top, half, *_ in feet:
        k = np.array(yard.tree.query_ball_point((e, n), half * 1.42 + 0.35), int)
        left[k[p[k, 2] < top + 0.6]] = False
    return left


def alone(p, main):
    """What stands by itself: masts, instruments on posts, and breakers, as boxes along the main directions of the yard."""
    out = []
    if len(p) < 12:
        return out
    c, s = np.cos(main), np.sin(main)
    q = np.stack([p[:, 0] * c + p[:, 1] * s, -p[:, 0] * s + p[:, 1] * c], 1)
    lo = q.min(0) - 1
    i, j = np.floor((q - lo) / 0.5).astype(int).T
    full = np.zeros((i.max() + 2, j.max() + 2), bool)
    full[i, j] = True
    names, n = label(full, np.ones((3, 3)))
    own = names[i, j]
    order = np.argsort(own)
    for k in np.split(order, np.flatnonzero(np.diff(own[order])) + 1):
        if len(k) < 9:
            continue
        a, b = np.percentile(q[k], [4, 96], axis=0)
        w, d = b - a
        z = p[k, 2]
        top, filled = float(np.percentile(z, 98)), len(np.unique((z / 0.5).astype(int))) / max(1, (z.max() - 1.0) / 0.5)
        x, y = (a + b) / 2
        at = (float(x * c - y * s), float(x * s + y * c))
        if top > 9 and filled > 0.45 and max(w, d) < 2.4:
            out.append((MAST, *at, top, float(max(w, d) / 2), main, True))
        elif 2.2 < top < 9 and max(w, d) < 1.3 and filled > 0.4:
            out.append((POST, *at, top, 0.12, main, True))
        elif 2.0 < top < 9 and max(w, d) < 7 and min(w, d) > 0.5 and len(k) > 14:
            out.append((GEAR, *at, top, (float(w), float(d)), main, True))
    return out


def direction(flat):
    """The direction most steel runs in, radians from east to north, less than a right angle."""
    L = np.array([np.hypot(*(m[2] - m[1])[:2]) for m in flat])
    t = np.array([np.arctan2(*(m[2] - m[1])[:2][::-1]) for m in flat]) % (np.pi / 2)
    pile = np.histogram(np.degrees(t), bins=np.arange(0, 91, 1), weights=L)[0]
    pile = pile + np.roll(pile, 1) + np.roll(pile, -1)
    m = np.radians(pile.argmax() + 0.5)
    d = (t - m + np.pi / 4) % (np.pi / 2) - np.pi / 4
    ok = np.abs(d) < np.radians(2)
    return float((m + np.average(d[ok], weights=L[ok])) % (np.pi / 2)) if ok.any() else float(m)


def read_yard(points, steel, outline, towers):
    """Members of one yard. points: east, north, height; steel: which of them may be steel; outline: the fence, in the same
    frame; towers: (east, north) of the supports of lines inside, which are drawn on their own."""
    import shapely

    p = points[steel & (points[:, 2] > 1.2)].astype(float)
    for e, n in towers:
        r = np.hypot(p[:, 0] - e, p[:, 1] - n)
        p = p[~((r < 6.0) | ((r < 11.0) & (p[:, 2] > 13)))]
    if len(p) < 40:
        return [], 0.0
    yard = Yard(p)
    massive = cKDTree(points[~steel & (points[:, 2] > 1.2)].astype(float))
    flat = squared([m for m in level(yard, rows_of(p)) if not against(massive, m)])
    beams = [m for m in flat if m[0] == BEAM and (m[1][2] + m[2][2]) / 2 > 6]
    edge = outline.exterior if outline.geom_type == "Polygon" else outline.boundary
    keep = []
    for m in flat:
        kind, a, b, half = m
        L = np.hypot(*(b - a)[:2])
        if max(a[2], b[2]) > HIGH and kind == TUBE:
            # Wires that come in are strung from their towers. Those between two beams of the yard belong to it
            hung = [on_beam(q, beams) for q in (a, b)]
            if L > 5 and all(h is not None for h in hung) and np.hypot(*(hung[0] - hung[1])[:2]) > 5:
                keep.append([WIRE, *hung, 0.02, sag(yard, *hung)])
            continue
        if kind == TUBE and a[2] < 3.2 and edge.distance(shapely.LineString([a[:2], b[:2]])) < 1.6:
            continue  # the fence
        keep.append(m)
    feet = stand(yard, [m for m in keep if m[0] != WIRE], [(e, n, 6.0) for e, n in towers])
    left = rest_of(yard, keep, feet)
    main = direction(keep) if keep else 0.0
    k = left & (edge_distance(edge, p) > 1.6)
    return [tuple(m) for m in keep] + [tuple(f) for f in feet] + alone(p[k], main), main


def on_beam(q, beams):
    """Where on a beam the wire hangs whose points end at q; None if there is no beam."""
    best = None
    for _, a, b, half in beams:
        t = np.clip((q - a)[:2] @ (b - a)[:2] / max(np.sum((b - a)[:2] ** 2), 1e-6), 0, 1)
        x = a + (b - a) * t
        d = np.hypot(*(q - x)[:2])
        if d < 6.5 and -1.5 < x[2] - q[2] < 6 and (best is None or d < best[0]):
            best = d, x - (0, 0, half)
    return None if best is None else best[1]


def against(massive, m):
    """Whether a member is the edge of something with a surface, a roof or a tank."""
    q = m[1] + (m[2] - m[1]) * np.linspace(0.1, 0.9, 9)[:, None]
    return massive.n > 0 and np.mean([len(k) > 3 for k in massive.query_ball_point(q, 1.1)]) > 0.6


def edge_distance(edge, p):
    import shapely

    return shapely.distance(edge, shapely.points(p[:, 0], p[:, 1]))


def main():
    import shapely

    from grid_osm import high_voltage, read, stations

    lines, points, areas = read()
    seen = pickle.loads((HOME / "yard_points.pkl").read_bytes())
    masts = np.array([(q["g"].x, q["g"].y) for q in points if q["tags"].get("power") in ("tower", "pole")])
    out_file = HOME / "yards_read.pkl"
    done = pickle.loads(out_file.read_bytes()) if out_file.exists() else {}
    only, start = {int(x) for x in sys.argv[1:]}, time.time()
    for a in stations(areas):
        s = seen.get(a["id"])
        if not s or (only and a["id"] not in only):
            continue
        g = shapely.transform(a["g"], lambda c: c[:, :2] - (s["e"], s["n"]))
        g = max(g.geoms, key=lambda q: q.area) if g.geom_type != "Polygon" else g
        near = masts[np.hypot(masts[:, 0] - s["e"], masts[:, 1] - s["n"]) < 500] - (s["e"], s["n"])
        near = near[shapely.contains_xy(g.buffer(6), near[:, 0], near[:, 1])] if len(near) else near
        m, turn = read_yard(s["points"], s["steel"], g, near)
        done[a["id"]] = dict(survey=s["survey"], e=s["e"], n=s["n"], turn=turn, members=m)
        n = [sum(1 for q in m if q[0] == k) for k in range(9)]
        print(a["id"], a["tags"].get("name"), round(s["e"]), round(s["n"]), len(s["points"]), "points:", *(f"{x} {w}" for x, w in zip(n, ("beams", "tubes", "columns", "posts", "masts", "wires", "gear", "rails", "legs"))), f"{time.time() - start:.0f} s", flush=True)
        out_file.with_suffix(".new").write_bytes(pickle.dumps(done))
        out_file.with_suffix(".new").replace(out_file)


if __name__ == "__main__":
    main()
