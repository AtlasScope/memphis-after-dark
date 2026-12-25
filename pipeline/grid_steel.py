"""Reads the steel of the substations out of the lidar points: beams, columns, tubes, posts and what stands between them.

    python pipeline/grid_steel.py [number of a yard on the map ...]     after grid_lidar.py yards; half an hour for all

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
from numba import njit
from scipy.ndimage import label
from scipy.spatial import cKDTree

from common import RAW
from grid_leaves import leafy

BEAM, TUBE, COLUMN, POST, MAST, WIRE, GEAR, RAIL, LEG = range(9)
HOME = RAW / "power"
CELL = 0.25  # for the sections of beams
HIGH = 10.5  # what is thin and lower than this lies on posts; higher up only level tubes do
RIGID = 15.5  # nothing thin lies on posts above this
# Crowns, and one roof, inside the outline of a yard that grid_leaves.py does not know for what they are. Left, right,
# bottom, top in metres from the middle of the yard
TREES = {
    90962732: ((-60.0, 30.0, 270.0, 420.0),),  # gone in later photographs
    98032931: ((-44.0, -18.0, 48.5, 55.0),),
    98106301: ((51.5, 58.0, -159.0, -139.0), (91.0, 106.0, -143.0, -135.0)),
    207346118: ((-37.0, -22.0, 58.0, 65.0),),
    576021135: ((59.5, 65.5, -45.0, -30.0), (33.0, 39.0, 23.0, 35.0)),
    1207554480: ((15.0, 34.0, -5.0, 6.0), (-21.0, 9.0, 37.0, 51.0)),
}


# How rows are grown: reach of the first look, half width, looks ahead (how far, how wide around it, half width), points a
# metre and length a row has at least. A wire high up returns a point only every second or third metre
DENSE = (1.7, 0.18, ((1.2, 1.25, 0.2), (2.2, 1.2, 0.15)), 0.7, 2.0)
SPARSE = (5.0, 0.22, ((4.0, 4.2, 0.3), (7.5, 3.6, 0.25)), 0.25, 12.0)


def rows_of(p, how=DENSE):
    """Thin rows of points that run about level: (one end, other end, numbers of their points), each point in one row."""
    reach, half, looks, least, short = how
    if len(p) < 5:
        return []
    tree = cKDTree(p)
    far, near = tree.query(p, k=min(12, len(p)), distance_upper_bound=reach)
    ok = near < len(p)
    q = p[np.where(ok, near, 0)]
    count = ok.sum(1)
    mid = (q * ok[..., None]).sum(1) / np.maximum(count, 1)[:, None]
    x = (q - mid[:, None]) * ok[..., None]
    w, v = np.linalg.eigh(np.einsum("nki,nkj->nij", x, x))
    axis, thin = v[:, :, 2], 1 - w[:, 1] / np.maximum(w[:, 2], 1e-9)
    seeds = np.flatnonzero((count > 3) & (thin > 0.75) & (np.abs(axis[:, 2]) < 0.3))
    free, tried, out = np.ones(len(p), bool), np.zeros(len(p), bool), []

    def fit(k):
        m = p[k].mean(0)
        return m, np.linalg.svd(p[k] - m, full_matrices=False)[2][0]

    for i in seeds[np.argsort(-thin[seeds] * np.minimum(count[seeds], 8))]:
        if not free[i] or tried[i]:
            continue
        a, got = axis[i], np.array(tree.query_ball_point(p[i], reach))
        d = p[got] - p[i]
        got = got[(np.linalg.norm(d - np.outer(d @ a, a), axis=1) < half) & free[got]]
        if len(got) < 4:
            continue
        for sign in (1, -1):
            m, b = fit(got)
            b = b * sign * np.sign(b @ a or 1)
            while True:
                t = (p[got] - m) @ b
                end = t.max()
                m2, b2 = fit(got[t > end - 4 * reach]) if (t > end - 4 * reach).sum() > 5 else (m, b)
                b2 = b2 * np.sign(b2 @ b or 1)
                if b2 @ b < 0.99:
                    break
                m, b = m2, b2
                end = ((p[got] - m) @ b).max()
                for ahead, r, wide in looks:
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
        if length < short or len(got) < max(5, least * length) or free[got].mean() < 0.6:
            tried[got] = True  # from its other points it would grow into the same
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


def ways(rows):
    """The directions steel runs in, radians from east to north, each good for its right angle too: strongest first."""
    d = np.array([(r[1] - r[0])[:2] for r in rows]).reshape(-1, 2)
    long, turn = np.hypot(*d.T), np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 90
    out, weight = [], np.where(long > 5, long, 0)
    total = weight.sum()
    for _ in range(6):
        pile = np.histogram(turn, bins=np.arange(0, 91), weights=weight)[0]
        pile = pile + np.roll(pile, 1) + np.roll(pile, -1)
        off = (turn - pile.argmax() - 0.5 + 45) % 90 - 45
        k = np.abs(off) < 1.5
        if weight[k].sum() < max(40, 0.04 * total):
            break
        middle = np.average(off[k], weights=weight[k])
        k2 = np.abs(off - middle) < 0.7
        out.append(np.radians(pile.argmax() + 0.5 + (np.average(off[k2], weights=weight[k2]) if weight[k2].sum() else middle)))
        weight = np.where(np.abs(off) < 3, 0, weight)
    return out


@njit(cache=True)
def stretches(add, wide, dense):
    """Stretches of at least seven metres in which a tube, wide/2 metres across and two deep, is hardly ever empty and holds
    `dense` points a metre, with few beside and above it. add: sums of the points from one corner on, across and up, for
    every metre along. Rows of (rank, points, across, up, from metre, to metre)."""
    na, nb, ni = add.shape
    out = []
    for a in range(2, na - 2 * wide - 3):
        for b in range(2, nb - 11):
            start, last, full, count, beside = -1, -9, 0, 0, 0
            for i in range(ni + 4):
                c = add[a + wide, b + 4, i] - add[a, b + 4, i] - add[a + wide, b, i] + add[a, b, i] if i < ni else 0
                if start >= 0 and i - last > 3:
                    long = last + 1 - start
                    if long >= 7 and full >= 0.75 * long and count >= dense * long:
                        beside = 0
                        for k in range(start, last + 1):
                            beside += add[a + wide + 2, b + 6, k] - add[a - 2, b + 6, k] - add[a + wide + 2, b, k] + add[a - 2, b, k]
                        beside -= count
                        # Wires hang below it, so only its sides and what is above it have to be free
                        if beside < 0.35 * count:
                            out.append((count - 0.5 * beside, count, a, b, start, last + 1))
                    start = -1
                if c > 0:
                    if start < 0:
                        start, full, count = i, 0, 0
                    last, full, count = i, full + 1, count + c
    return out


def bands(p, turn, dense):
    """Lattice beams along one direction. The surveys often show only the zigzag of one, which is no row: a band of points
    two or three metres wide and up to two deep, without gaps, with nothing beside it. dense: points a metre that a beam
    has at least. Ends, half width and points of each."""
    c, s = np.cos(turn), np.sin(turn)
    q = np.stack([p[:, 0] * c + p[:, 1] * s, -p[:, 0] * s + p[:, 1] * c, p[:, 2]], 1)
    high = np.flatnonzero(q[:, 2] > 5)
    if len(high) < 30:
        return []
    lo = q[high].min(0) - 3
    i, j, k = np.floor((q[high] - lo) / (1.0, 0.5, 0.5)).astype(int).T
    n = np.zeros((j.max() + 8, k.max() + 8, i.max() + 4), np.uint16)
    np.add.at(n, (j, k, i), 1)
    add = np.cumsum(np.cumsum(np.pad(n, ((1, 0), (1, 0), (0, 0))), 0, np.int32), 1, np.int32)
    del n
    found = [(*s, wide / 2) for wide in (4, 6) for s in stretches(add, wide, dense)]
    order = np.argsort(q[high, 0])
    high = high[order]
    free, out, x = np.ones(len(high), bool), [], q[high] - lo
    for _, count, a, b, u0, u1, wide in sorted(found, reverse=True):
        first, end = np.searchsorted(x[:, 0], (u0, u1))
        v, z = x[first:end, 1], x[first:end, 2]
        k = first + np.flatnonzero(free[first:end] & (v > a * 0.5 - 0.3) & (v < a * 0.5 + wide + 0.3) & (z > b * 0.5 - 0.3) & (z < b * 0.5 + 2.3))
        if len(k) < 0.7 * count:
            continue
        v, z = x[k, 1], x[k, 2]
        (v0, v1), (z0, z1) = np.percentile(v, [4, 96]), np.percentile(z, [4, 96])
        core = k[(v > v0 - 0.25) & (v < v1 + 0.25) & (z > z0 - 0.25) & (z < z1 + 0.25)]
        t = np.unique(x[core, 0].astype(int))
        # Bundles of wires are narrow, and so is a bus with its fittings. A wire that climbs through the band is narrow in
        # every single piece of it, a beam is as wide in each as it is in all
        piece = (x[core, 0] / 2).astype(int)
        near = [np.ptp(x[core[piece == m], 1:3], axis=0).max() for m in np.unique(piece)]
        if len(t) < 0.7 * (u1 - u0) or max(v1 - v0, z1 - z0) < 0.6 or np.median(near) < max(0.6, 0.62 * max(v1 - v0, z1 - z0)):
            continue
        if u1 - u0 < 10 and len(core) < max(60, 2 * dense * (u1 - u0)):
            continue
        # Three phases side by side are flat and leave gaps between them. The zigzag of a beam fills its middle: 34 beams of
        # Cordova and Freeport have 8 percent of their points or more in the emptiest third of their width, tubes 6 or less
        flat = np.mean(np.abs(x[core, 2] - np.median(x[core, 2])) < 0.2)
        line = x[core, 1] - np.polyval(np.polyfit(x[core, 0], x[core, 1], 1), x[core, 0])
        left, right = np.percentile(line, [5, 95])
        pile = np.sort(np.histogram(line, bins=np.linspace(left, right, max(6, int((right - left) / 0.1)) + 1))[0])
        gaps = pile[: max(2, len(pile) // 3)].sum() / max(pile.sum(), 1)
        if gaps < (0.1 if flat > 0.7 else 0.075):
            continue
        free[core] = False
        # Its true direction, from its own points
        w = np.polyfit(x[core, 0], x[core, 1], 1) if u1 - u0 > 14 else (0.0, (v0 + v1) / 2)
        w = (0.0, (v0 + v1) / 2) if abs(w[0]) > 0.03 else w
        ends = [np.array([t_, np.polyval(w, t_), (z0 + z1) / 2]) + lo for t_ in (x[core, 0].min(), x[core, 0].max())]
        a_, b_ = (np.array([e[0] * c - e[1] * s, e[0] * s + e[1] * c, e[2]]) for e in ends)
        out.append((a_, b_, (max(v1 - v0, 0.4) + max(z1 - z0, 0.4)) / 4 + 0.05, high[core]))
    return out


def section(yard, a, b):
    """The lattice beam a row from a to b belongs to: the box round all steel that runs beside it and is tied to it, left,
    right, bottom and top in metres from the row. None for a tube or a single piece of steel. A fifth number that is not
    zero says that it is no beam but two conductors side by side, that far from each other, as the high voltages have them."""
    L = np.hypot(*(b - a)[:2])
    k, q = yard.beside(a, b, 3.4)
    s, z = q[:, 1], q[:, 2] - (a[2] + (b[2] - a[2]) * np.clip(q[:, 0] / L, 0, 1))
    ok = (q[:, 0] > -0.3) & (q[:, 0] < L + 0.3) & (np.abs(s) < 3.3) & (np.abs(z) < 3.3)
    n, bins = 29, max(2, int(round(L)))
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
    inner = (s[ok] > lo[0] - 0.2) & (s[ok] < hi[0] + 0.2) & (z[ok] > lo[1] - 0.2) & (z[ok] < hi[1] + 0.2)
    spread = np.hypot(s[ok][inner].std(), z[ok][inner].std())
    # Lattice beams are deep enough to be told from a tube, not deeper than a man is tall and a bit, and long for their
    # size. The points on a tube scatter a hand's breadth round its axis, those on the angles of a beam lie at its corners
    if not 0.4 < side <= 2.3 or L < max(3.6, 2.6 * side) or spread < 0.19:
        return None
    # It stands free. In a rack full of steel every long piece has others beside it, and none of them is a beam of its own
    w = (np.arange(n) - n // 2) * CELL
    out = [np.maximum(np.maximum(l - w, w - h), 0) for l, h in zip(lo, hi)]
    ring = np.maximum(out[0][:, None], out[1][None])
    if share[(ring > 0.4) & (ring < 0.9)].mean() > 0.14:
        return None
    x, y = s[ok][inner], z[ok][inner]
    halves = [np.median(x[x < x.mean()]), np.median(x[x >= x.mean()])]
    if side < 1.1 and L > 7 and y.std() < 0.13 and np.minimum(np.abs(x - halves[0]), np.abs(x - halves[1])).std() < 0.09:
        return float(halves[0]), float(halves[1]), float(np.median(y)), float(np.median(y)), float(halves[1] - halves[0])
    # No beam that slender carries itself so far
    if side < 0.8 and L > 28 * side:
        return None
    return float(lo[0]), float(hi[0]), float(lo[1]), float(hi[1]), 0.0


def level(yard, rows):
    """Beams, tubes, single rails and hanging wires out of the rows, the longest first; what lies inside a beam goes with it."""
    out, used = [], np.zeros(len(yard.p), bool)
    thin = [len(k) / np.hypot(*(b - a)[:2]) for a, b, k in rows if np.hypot(*(b - a)[:2]) > 8]
    for turn in ways(rows):
        for t in (turn, turn + np.pi / 2):
            left = np.flatnonzero(~used)
            for a, b, half, k in bands(yard.p[left], t, min(3.0, 3.2 * np.median(thin)) if thin else 3.0):
                out.append([BEAM, a, b, half, 0.0])
                used[left[k]] = True
    rows = [r for r in rows if np.hypot(*(r[1] - r[0])[:2]) > 1.8 and used[r[2]].mean() < 0.5]
    rows.sort(key=lambda r: -np.hypot(*(r[1] - r[0])[:2]))
    A, B = np.array([r[0] for r in rows]).reshape(-1, 3), np.array([r[1] for r in rows]).reshape(-1, 3)
    D = (B - A)[:, :2]
    D /= np.maximum(np.hypot(*D.T), 1e-6)[:, None]
    free = np.ones(len(rows), bool)
    for i in range(len(rows)):
        if not free[i]:
            continue
        free[i] = False
        a, b, u = A[i].copy(), B[i].copy(), D[i]
        v = np.array([-u[1], u[0]])
        slope = (b[2] - a[2]) / np.hypot(*(b - a)[:2])
        box = section(yard, a, b) if abs(slope) < 0.06 else None
        left, right, low, top, pair = box or (0.0, 0.0, 0.0, 0.0, 0.0)
        beam = box is not None and not pair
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
        out.append([kind, a, b, (max(w, 0.3) + max(h, 0.3)) / 4 + 0.05 if beam else 0.055 if kind == TUBE else 0.08, pair])
    return out


def framed(flat):
    """Conductors of different phases never touch. What crosses others at its own height again and again is the steel of a
    rack, not a bus."""
    a, b = np.array([m[1] for m in flat]).reshape(-1, 3), np.array([m[2] for m in flat]).reshape(-1, 3)
    d = (b - a)[:, :2]
    long = np.hypot(*d.T)
    cross = lambda p, q: p[..., 0] * q[..., 1] - p[..., 1] * q[..., 0]
    for i, m in enumerate(flat):
        if m[0] != TUBE:
            continue
        den = cross(d[i], d)
        square = np.abs(den) > 0.8 * long[i] * long
        den = np.where(square, den, 1.0)
        r = a[:, :2] - a[i, :2]
        t, s = cross(r, d) / den, cross(r, d[i]) / den
        same = np.abs((a[:, 2] + (b - a)[:, 2] * s) - (a[i, 2] + (b - a)[i, 2] * t)) < 0.25
        n = np.sum(square & same & (np.abs(t - 0.5) < 0.5 + 0.4 / long[i]) & (np.abs(s - 0.5) < 0.5 + 0.4 / long))
        if n >= max(2, long[i] / 5):
            m[0], m[3] = RAIL, 0.09
    return flat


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


def hanging(high):
    """Wires of a yard: a long one hangs so deep that it was read as several rows, one behind the other in one upright
    plane. Joins them and returns the two ends of each wire, and how far apart its two conductors are."""
    rows = sorted(((m[1], m[2], m[4]) for m in high), key=lambda r: -np.hypot(*(r[1] - r[0])[:2]))
    out = []
    while rows:
        a, b, pair = rows.pop(0)
        more = True
        while more:
            more = False
            u = (b - a)[:2] / np.hypot(*(b - a)[:2])
            v, L = np.array([-u[1], u[0]]), np.hypot(*(b - a)[:2])
            for k, (c, d, q) in enumerate(rows):
                w = (d - c)[:2] / np.hypot(*(d - c)[:2])
                if abs(w @ u) < 0.9996 or max(abs((c - a)[:2] @ v), abs((d - a)[:2] @ v)) > 0.45:
                    continue
                if w @ u < 0:
                    c, d = d, c
                s, e = (c - a)[:2] @ u, (d - a)[:2] @ u
                if s > L - 1 and s < L + 7 and abs(c[2] - b[2]) < 0.9:
                    b = d
                elif e < 1 and e > -7 and abs(d[2] - a[2]) < 0.9:
                    a = c
                else:
                    continue
                rows.pop(k)
                more, pair = True, max(pair, q)
                break
        out.append((a, b, pair))
    return out


def beside(a, b, c, d):
    """Whether the piece from a to b lies near that from c to d, in its direction or square to it."""
    u, w = (b - a)[:2] / np.hypot(*(b - a)[:2]), (d - c)[:2]
    L = np.hypot(*w)
    w = w / L
    t, s = ((a + b) / 2 - c)[:2] @ w, abs(((a + b) / 2 - c)[:2] @ [-w[1], w[0]])
    return min(abs(u @ w), abs(u @ [-w[1], w[0]])) < 0.06 and -15 < t < L + 15 and s < 25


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
    for kind, a, b, half, *_ in sorted(flat, key=lambda m: (m[0] != BEAM, m[0] != TUBE, -np.hypot(*(m[2] - m[1])[:2]))):
        L, z = np.hypot(*(b - a)[:2]), (a[2] + b[2]) / 2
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
        step = 22.0 if beam else 8.0 if kind == RAIL else 11.0 if z < HIGH else 17.0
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
    for kind, a, b, half, *_ in flat:
        k, q = yard.beside(a, b, half + 0.6)
        L = np.hypot(*(b - a)[:2])
        z = q[:, 2] - (a[2] + (b[2] - a[2]) * np.clip(q[:, 0] / max(L, 1e-6), 0, 1))
        left[k[(np.abs(q[:, 1]) < half + 0.4) & (np.abs(z) < half + 0.5) & (q[:, 0] > -0.8) & (q[:, 0] < L + 0.8)]] = False
    for kind, e, n, top, half, *_ in feet:
        k = np.array(yard.tree.query_ball_point((e, n), half * 1.42 + 0.35), int)
        left[k[p[k, 2] < top + 0.6]] = False
    return left


def alone(p, main, massive):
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
        # A bush or a tree lets some points through and looks loose there. What is no steel lies all round it
        if massive.n and len(massive.query_ball_point((*at, top / 2 + 0.6), 0.5 * max(w, d) + 1.8)) > 0.25 * len(k):
            continue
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
    frame; towers: (east, north, metres to keep clear) of the supports of lines inside, which are drawn on their own."""
    import shapely

    p = points[steel & (points[:, 2] > 1.2)].astype(float)
    for e, n, clear in towers:
        r = np.hypot(p[:, 0] - e, p[:, 1] - n)
        p = p[~((r < clear) | ((r < 11.0) & (p[:, 2] > 13)))]
    if len(p) < 40:
        return [], 0.0
    yard = Yard(p)
    massive = cKDTree(points[~steel & (points[:, 2] > 1.2)].astype(float))
    rows = rows_of(p)
    flat = [m for m in level(yard, rows) if not against(massive, m)]
    # The frames for the buses of 500 kV stand high above everything else, where a few points a metre are enough to know one
    left = np.flatnonzero(rest_of(yard, flat, []) & (p[:, 2] > HIGH))
    for turn in ways(rows):
        for t in (turn, turn + np.pi / 2):
            more = [m for m in bands(p[left], t, 1.3) if np.hypot(*(m[1] - m[0])[:2]) > 16]
            flat += [[BEAM, a, b, half, 0.0] for a, b, half, _ in more]
            left = np.delete(left, np.concatenate([k for *_, k in more])) if more else left
    flat = framed(squared(flat))
    beams = [m[:4] for m in flat if m[0] == BEAM and (m[1][2] + m[2][2]) / 2 > 6]
    edge = outline.exterior if outline.geom_type == "Polygon" else outline.boundary
    keep, high = [], []
    for m in flat:
        kind, a, b = m[:3]
        if kind == TUBE and a[2] < 3.2 and edge.distance(shapely.LineString([a[:2], b[:2]])) < 1.6:
            continue  # the fence
        if kind != BEAM and max(a[2], b[2]) > HIGH:
            high.append(m)
        else:
            keep.append(m)
    # High up run rigid buses of 500 kV, as level as a floor, and wires, which hang. A wire is told from a bus by its whole
    # length: a short piece of it is as straight as a tube
    long = lambda a, b: np.hypot(*(b - a)[:2])
    rigid, wires, short = [], [], []
    left = np.flatnonzero(rest_of(yard, flat, []) & (p[:, 2] > HIGH))
    high += [[TUBE, a, b, 0.055, 0.0] for a, b, _ in rows_of(p[left], SPARSE)]
    for a, b, pair in hanging(high):
        flatness = abs(b[2] - a[2]) + 2 * sag(yard, a, b)
        (wires if max(a[2], b[2]) > RIGID else short if long(a, b) < 14 else rigid if flatness < 0.3 + 0.003 * long(a, b) else wires).append((a, b, pair))
    for a, b, pair in short:
        near = any(abs(c[2] - a[2]) + abs(d[2] - b[2]) < 0.6 and beside(a, b, c, d) for c, d, _ in rigid)
        (rigid if near and long(a, b) > 3 else wires).append((a, b, pair))
    keep += [[TUBE, a, b, 0.09, pair] for a, b, pair in rigid]
    for m in [m for m in keep if m[4]]:
        v = np.r_[(m[2] - m[1])[1], -(m[2] - m[1])[0], 0] / np.hypot(*(m[2] - m[1])[:2]) * m[4] / 2
        keep.append([m[0], m[1] - v, m[2] - v, m[3]])
        m[1], m[2] = m[1] + v, m[2] + v
    buses = []
    for a, b, pair in wires:
        # Wires that come in are strung from their towers. Those between two beams of the yard belong to it
        if long(a, b) < 4:
            continue
        u = (b - a)[:2] / long(a, b)
        c, d = on_beam(a, -u, beams), on_beam(b, u, beams)
        if c is None or d is None or long(c, d) < 5 or (d - c)[:2] @ u < 0.9993 * long(c, d) or any(np.hypot(*(c - e)[:2]) + np.hypot(*(d - f)[:2]) < 1.2 and abs(c[2] - e[2]) < 1 for e, f, _ in buses):
            continue
        buses.append((c, d, pair))
    for a, b, pair in buses:
        v = np.r_[(b - a)[1], -(b - a)[0], 0] / long(a, b) * pair / 2
        for side in (-1, 1) if pair else (0,):
            keep.append([WIRE, a + side * v, b + side * v, 0.02, sag(yard, a, b)])
    feet = stand(yard, [m for m in keep if m[0] != WIRE], towers)
    left = rest_of(yard, keep, feet)
    main = direction(keep) if keep else 0.0
    k = left & (edge_distance(edge, p) > 1.6)
    return [tuple(m) for m in keep] + [tuple(f) for f in feet] + alone(p[k], main, massive), main


def on_beam(q, onward, beams):
    """Where on a beam the wire hangs whose points end at q; None if there is no beam. The survey loses a thin wire now and
    then, so the first beam that crosses its way within 45 m will do as well."""
    best = None
    v = np.array([-onward[1], onward[0]])
    for _, a, b, half in beams:
        s0, s1 = (a - q)[:2] @ v, (b - q)[:2] @ v
        if abs(s1 - s0) < 0.5 * np.hypot(*(b - a)[:2]):
            continue  # it runs beside the wire, not across its end
        t = np.clip((q - a)[:2] @ (b - a)[:2] / max(np.sum((b - a)[:2] ** 2), 1e-6), 0, 1)
        x = a + (b - a) * t
        d = np.hypot(*(q - x)[:2])
        if d > 6.5:
            if not -0.5 < s0 / (s0 - s1) * abs(s1 - s0) < abs(s1 - s0) + 0.5:
                continue
            x = a + (b - a) * s0 / (s0 - s1)
            d = (x - q)[:2] @ onward
            if not 0 < d < 45:
                continue
        if -1.5 < x[2] - q[2] < 6 and (best is None or d < best[0]):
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

    from grid_eye import LACKING, NOTHING
    from grid_lidar import supports
    from grid_osm import key, read, stations

    lines, points, areas = read()
    seen = pickle.loads((HOME / "yard_points.pkl").read_bytes())
    # Towers and poles are drawn with the lines: those on the map, corners of lines without a mark, and those read by eye
    masts = [(q["g"].x, q["g"].y, 6.0) for q in points if q["tags"].get("power") in ("tower", "pole") and key(q["g"].coords[0]) not in NOTHING]
    masts += [(s["e"], s["n"], 6.0) for k, s in supports(lines, points).items() if not s["told"] and k not in NOTHING]
    masts = np.array(masts + [q[:3] for q in LACKING])
    out_file = HOME / "yards_read.pkl"
    done = pickle.loads(out_file.read_bytes()) if out_file.exists() else {}
    only, start = {int(x) for x in sys.argv[1:]}, time.time()
    for a in stations(areas):
        s = seen.get(a["id"])
        if not s or (only and a["id"] not in only):
            continue
        g = shapely.transform(a["g"], lambda c: c[:, :2] - (s["e"], s["n"]))
        g = max(g.geoms, key=lambda q: q.area) if g.geom_type != "Polygon" else g
        near = masts[np.hypot(masts[:, 0] - s["e"], masts[:, 1] - s["n"]) < 500] - (s["e"], s["n"], 0)
        near = near[shapely.contains_xy(g.buffer(6), near[:, 0], near[:, 1])] if len(near) else near
        q = s["points"]
        steel = s["steel"] & ~leafy(q.astype(float))
        for w, r, b, t in TREES.get(a["id"], ()):
            steel = steel & ~((q[:, 0] > w) & (q[:, 0] < r) & (q[:, 1] > b) & (q[:, 1] < t))
        m, turn = read_yard(q, steel, g, near)
        done[a["id"]] = dict(survey=s["survey"], e=s["e"], n=s["n"], turn=turn, members=m)
        n = [sum(1 for q in m if q[0] == k) for k in range(9)]
        print(a["id"], a["tags"].get("name"), round(s["e"]), round(s["n"]), len(s["points"]), "points:", *(f"{x} {w}" for x, w in zip(n, ("beams", "tubes", "columns", "posts", "masts", "wires", "gear", "rails", "legs"))), f"{time.time() - start:.0f} s", flush=True)
        out_file.with_suffix(".new").write_bytes(pickle.dumps(done))
        out_file.with_suffix(".new").replace(out_file)


if __name__ == "__main__":
    main()
