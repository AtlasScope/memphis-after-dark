"""The ways that trains and trolleys take, laid over the very rails that the streets and bridges draw.

    python pipeline/rail_paths.py          writes public/data/rail/ways.bin and src/city/railway.json

The road builder publishes every track with its switches (roads/network.bin) and draws the rails (roads/near), the bridge
builder the tracks across the river (src/city/crossings.json). Here the ways through this network are found: from the
edge of the world over the bridges, into the yards and out again, each on the track to the right where there are two.
Track numbers change with every build of the roads, so nothing here names one: ways are described by the places they pass.
Run this again whenever the streets were built anew: it reads their working files too (MAD_WORK, see roads/source.py) and
takes about four minutes.

ways.bin holds the ways as chains of pieces, because most of them share most of their rails; railway.json holds what the
timetable needs without any drawing: lengths, streets crossed, and the timetable itself (rail_times.py).
"""
import gzip
import heapq
import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter1d
from scipy.spatial import cKDTree

from common import GAUGE_ZERO, OUT, RAW
from rail_level import cuts
from roads import source
from roads.network import Table
from roads.pack import COLUMNS
from roads.rail import HEAD, city, gentle

ROOT = Path(__file__).resolve().parents[1]
NETWORK = OUT / "roads" / "network.bin"
BRIDGES = ROOT / "src" / "city" / "crossings.json"
SURVEY = RAW / "rail" / "train_paths.json"
TRAMS = RAW / "transit" / "trolley_paths.json"
SHIFT = np.array([0.65, -0.55])  # OpenStreetMap to lidar, as everywhere
MAIN, YARD, TRAM = 0, 1, 4
BESIDE = 4.4  # metres between the centres of two main tracks
CLEAR = 3.7  # tracks closer than this cannot hold two trains side by side


def along(p):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def every(p, step):
    """Points about `step` metres apart on a line."""
    s = along(p)
    q = np.linspace(0, s[-1], max(2, int(np.ceil(s[-1] / step)) + 1))
    return np.stack([np.interp(q, s, p[:, k]) for k in range(p.shape[1])], 1)


def aside(p, metres):
    """The line `metres` to the right of another."""
    p = every(p[:, :2], 10.0)
    t = np.gradient(p, axis=0)
    t /= np.hypot(*t.T)[:, None] + 1e-9
    return p + np.stack([t[:, 1], -t[:, 0]], 1) * metres


def drawn():
    """Two points for every metre of the rails in the detailed street tiles: east, north, height of the top of the rail."""
    out = []
    for path in sorted((OUT / "roads" / "near").glob("*.bin")):
        b = gzip.decompress(path.read_bytes())
        _, east, north, low, step, rise, count = struct.unpack_from("<4s5fI", b)
        at, c = 28 + count * 8, {}
        for k in range(count):
            wide, n = struct.unpack_from("<II", b, 28 + k * 8)
            v = np.frombuffer(b, np.uint8, n, at).astype(np.int64)
            if wide:
                v = v | np.frombuffer(b, np.uint8, n, at + n).astype(np.int64) << 8
                v = np.cumsum(np.where(v & 1, -((v + 1) >> 1), v >> 1)) & 0xFFFF
            at += n * (2 if wide else 1)
            c[COLUMNS[k]] = v
        p = np.stack([east + c["track.x"] * step, north + c["track.y"] * step, low + c["track.h"] * rise], 1)
        ends = np.cumsum(c["track.n"])
        for a, z, kind in zip(np.r_[0, ends[:-1]], ends, c["track.kind"]):
            out.append(every(p[a:z], 0.5) + (0, 0, 0 if kind in (2, 5) else HEAD))  # in streets and crossings the rails end with the paving
    return np.vstack(out)


def columns(path):
    """Reads a column file of the road builder: (directory, {name: values})."""
    d = gzip.decompress(Path(path).read_bytes())
    n = struct.unpack_from("<I", d, 4)[0]
    info, at, out = json.loads(d[8:8 + n]), 8 + n, {}
    for name, b, count, scale in info["columns"]:
        raw = np.frombuffer(d, np.uint8, count * (b or 1), at)
        at += len(raw)
        if b == 0:
            out[name] = raw.astype(float) * scale
            continue
        z = sum(raw[k * count:(k + 1) * count].astype(np.int64) << (8 * k) for k in range(b))
        out[name] = np.cumsum(np.where(z & 1, -(z >> 1) - 1, z >> 1)) * scale
    return info, out


class Tracks:
    """All tracks of the network with their switches."""

    def __init__(self, path=NETWORK):
        info, c = columns(path)
        self.names = info["names"]
        a = np.r_[0, np.cumsum(c["track.points"]).astype(int)]
        xyz = np.stack([c["rail.x"], c["rail.y"], c["rail.h"]], 1)
        self.p = [xyz[i:j] for i, j in zip(a, a[1:])]
        self.s = [along(p) for p in self.p]
        self.kind = c["track.kind"].astype(int)
        self.line = [self.names[int(i)] for i in c["track.line"]]
        self.out = {}
        for t, at, f, to, e, on in zip(*(c["switch." + k] for k in ("track", "at", "forward", "to", "enter", "onward"))):
            self.out.setdefault((int(t), int(f)), []).append((float(at), int(to), float(e), int(on)))
        self.gates = [dict(at=(x, y, h), flags=int(f), heading=float(a), reach=float(r)) for x, y, h, f, a, r in zip(*(c["gate." + k] for k in ("x", "y", "h", "flags", "heading", "reach")))]
        k = 0
        for g, n in zip(self.gates, c["gate.tracks"].astype(int)):
            g["guards"] = [(int(c["guard.track"][i]), float(c["guard.at"][i])) for i in range(k, k + n)]
            k += n
        self.stops = [(int(t), float(s), self.names[int(n)]) for t, s, n in zip(c["stop.track"], c["stop.at"], c["stop.name"])]
        self.sets = {}
        self.renew()
        self.level()
        self.over_the_river()
        self.close_gaps()
        self.s = [along(p) for p in self.p]

    def renew(self):
        """Takes the heights of the rails that are drawn. The network is published less often than the tiles and may hold older
        ones, and where rails lie in a street only the tiles know the paving."""
        lines, tiles, self.renewed = city().lines, drawn(), 0
        assert len(lines) == len(self.p), "the network is of another map than the rails: build the roads again"
        tree = cKDTree(tiles[:, :2])
        for i, (p, l) in enumerate(zip(self.p, lines)):
            s = along(p[:, :2])
            q = np.arange(0, s[-1] + 1.0, 1.0)
            f = np.stack([np.interp(q, s, p[:, k]) for k in range(3)], 1)
            v = f[:, 2] if self.kind[i] == TRAM else np.interp(q * l["s"][-1] / s[-1], l["s"], l["h"] + HEAD)
            # Of rails that cross on two levels take those nearest in height.
            d, j = tree.query(f[:, :2], k=8, distance_upper_bound=0.45)
            up = np.where(np.isfinite(d), np.r_[tiles[:, 2], 1e9][j], 1e9)
            best = up[np.arange(len(q)), np.argmin(np.abs(up - v[:, None]), 1)]
            v = np.where(np.abs(best - v) < 3, best, v)
            if self.kind[i] == TRAM:  # where two pavings meet the drawn rails step by decimetres, a trolley must not
                v = gentle(v, 1.0, 0.065)
            v = np.convolve(np.pad(v, 4, mode="edge"), np.ones(9) / 9, "valid")  # a rail bends slowly
            new = np.abs(v - f[:, 2])
            if new.max() > 0.02:
                self.renewed += int((new > 0.05).sum())
                z = np.unique(np.r_[s, q[(new > 0.02) & (q < s[-1] - 0.05)]])
                self.p[i] = np.stack([np.interp(z, s, p[:, 0]), np.interp(z, s, p[:, 1]), np.interp(z, q, v)], 1)

    def level(self):
        """Carries the rails straight across streets and creeks cut below them. Where the map marks no bridge, the lines sag
        into the hole by up to three metres and lie buried in the ground on both sides of it; a train must not follow them."""
        fine, coarse, self.levelled = source.Raster("ground/r0_1m.tif"), source.Raster("ground/r1_4m.tif", keep=60), []

        def ground(p):
            a, b = fine(p[:, 0], p[:, 1]), coarse(p[:, 0], p[:, 1])
            return np.where(np.isfinite(a), a, b) - GAUGE_ZERO

        for i, p in enumerate(self.p):
            s = along(p[:, :2])
            q = np.arange(0, s[-1], 2.0)
            if self.kind[i] == TRAM or len(q) < 20:
                continue
            f = np.stack([np.interp(q, s, p[:, k]) for k in range(3)], 1)
            t = np.gradient(f[:, :2], axis=0)
            side = np.stack([t[:, 1], -t[:, 0]], 1) / (np.hypot(*t.T)[:, None] + 1e-9)
            g = np.median(np.stack([ground(f[:, :2] + side * o) for o in (-0.8, 0.0, 0.8)]), 0)
            hole, mark = cuts(q, g, f[:, 2], banks=200.0)
            mark |= ~np.isfinite(g)
            if not hole.any() or mark.all():
                continue
            # Near the hole the ground beside it, with the same smoothing as roads/rail.py gives the rest of the line.
            much = ease((200 - distance_transform_edt(~hole) * 2.0) / 60)
            v = (f[:, 2] - HEAD - 0.04) * (1 - much) + np.interp(q, q[~mark], g[~mark]) * much
            for _ in range(3):
                m = gaussian_filter1d(v, 4.5, mode="nearest")
                v = np.clip(v, m - 0.12, m + 0.12)
            v = gaussian_filter1d(gentle(v, 2.0, 0.03), 3, mode="nearest") + 0.04 + HEAD
            up = np.clip(v - f[:, 2], 0, None)
            up *= ease((up - 0.04) / 0.12) * (much > 0)
            if up.max() < 0.05:
                continue
            k = int(np.argmax(up))
            self.levelled.append((round(float(up[k]), 2), self.line[i], *f[k].round(1).tolist()))
            z = np.unique(np.r_[s, q[up > 0], s[-1]])
            self.p[i] = np.stack([np.interp(z, s, p[:, 0]), np.interp(z, s, p[:, 1]), np.interp(z, s, p[:, 2]) + np.interp(z, q, up)], 1)

    def over_the_river(self, reach=120.0):
        """On the old bridges the rails are the bridge builder's: move ours onto them, and ease back to our own beyond."""
        for line in json.loads(BRIDGES.read_text())["tracks"]:
            g = every(np.array(line["points"], float), 2.0)
            tree, ends = cKDTree(g[:, :2]), along(g)
            for i, p in enumerate(self.p):
                if self.kind[i] == TRAM or not len(tree.query_ball_point(p[:, :2], 60).nonzero()[0]):
                    continue
                s = along(p)
                q = np.unique(np.r_[s, np.arange(0, s[-1], 4.0)])
                fine = np.stack([np.interp(q, s, p[:, k]) for k in range(3)], 1)
                d, j = tree.query(fine[:, :2])
                on = (d < 3.0) & (j > 0) & (j < len(g) - 1)
                other = self.rival(line, fine, d)
                if (on & ~other).sum() * 4 < 400:
                    continue
                on &= ~other
                k = np.flatnonzero(on)
                a, b = k[0], k[-1]
                move = np.zeros_like(fine)
                move[a:b + 1] = g[j[a:b + 1]] - fine[a:b + 1]
                f0, f1 = np.clip(1 - (q[a] - q[:a]) / reach, 0, 1), np.clip(1 - (q[b + 1:] - q[b]) / reach, 0, 1)
                move[:a] = move[a] * (f0 * f0 * (3 - 2 * f0))[:, None]
                move[b + 1:] = move[b] * (f1 * f1 * (3 - 2 * f1))[:, None]
                far = np.flatnonzero(np.any(move != 0, 1))
                keep = np.isin(q, s) | (np.arange(len(q)) >= far[0]) & (np.arange(len(q)) <= far[-1])
                self.moved = getattr(self, "moved", []) + [(line["id"], float(np.abs(np.hypot(move[a:b + 1, 0], move[a:b + 1, 1])).max()), move[a].round(2).tolist(), move[b].round(2).tolist())]
                self.p[i] = (fine + move)[keep]
                self.p[i] = self.p[i][np.r_[True, np.linalg.norm(np.diff(self.p[i], axis=0), axis=1) > 0.02]]

    @staticmethod
    def rival(line, p, d):
        """Where another bridge track is nearer than this one."""
        out = np.zeros(len(p), bool)
        for l in json.loads(BRIDGES.read_text())["tracks"]:
            if l["id"] != line["id"]:
                out |= cKDTree(every(np.array(l["points"], float), 2.0)[:, :2]).query(p[:, :2])[0] < d
        return out

    def close_gaps(self, reach=30.0):
        """A track that ends at a switch is led the last centimetres onto the other one, so that no wheel jumps there. Where one
        of the two was carried across a hole and the other was not, their heights differ by up to three metres: they meet
        over a longer way, in which no train climbs more than about two in a hundred."""
        done = set()
        for (i, on), outs in sorted(self.out.items()):
            n = along(self.p[i])[-1]
            for z, to, enter, _ in outs:
                end = 0 if z < 1.5 else 1 if z > n - 1.5 else None
                if end is None or (i, end) in done:
                    continue
                goal, _ = self.nearest(to, self.p[i][0 if end == 0 else -1])
                gap = goal - self.p[i][0 if end == 0 else -1]
                if np.hypot(*gap[:2]) > 3 or abs(gap[2]) > 5:
                    continue
                done.add((i, end))
                s = along(self.p[i])
                far = min(max(reach, 75 * abs(gap[2])), n)
                q = np.unique(np.r_[s, np.arange(0, far, 3.0) if end == 0 else n - np.arange(0, far, 3.0)])
                fine = np.stack([np.interp(q, s, self.p[i][:, k]) for k in range(3)], 1)
                off = q if end == 0 else n - q
                self.p[i] = fine + gap * np.stack([ease(1 - off / min(reach, n))] * 2 + [ease(1 - off / far)], 1)

    def nearest(self, i, at):
        """The place on a track nearest to a point, and the metres to it."""
        p = self.p[i]
        a, d = p[:-1, :2], np.diff(p[:, :2], axis=0)
        f = np.clip(((at[:2] - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
        k = int(np.argmin(np.hypot(*(a + d * f[:, None] - at[:2]).T)))
        return p[k] + (p[k + 1] - p[k]) * f[k], along(p)[k] + f[k] * np.linalg.norm(p[k + 1] - p[k])

    def point(self, i, q):
        return np.array([np.interp(q, self.s[i], self.p[i][:, k]) for k in range(3)])

    def yard(self, a, b, stop):
        """The yard track that passes a and b, from a on, as far as `stop` metres before its other end."""
        found = [(self.nearest(i, np.array(a, float)), self.nearest(i, np.array(b, float))) if p[:, 0].min() - 50 < a[0] < p[:, 0].max() + 50 else None for i, p in enumerate(self.p)]
        off = [np.hypot(*(x[0][0][:2] - a)) + np.hypot(*(x[1][0][:2] - b)) if x else 1e9 for x in found]
        i = int(np.argmin(off))
        assert off[i] < 4, f"no yard track at {a} and {b}: {off[i]:.1f} m away"
        s0, s1 = found[i][0][1], found[i][1][1]
        end = self.s[i][-1] - stop if s1 > s0 else stop
        q = np.linspace(s0, end, max(2, int(abs(end - s0) / 10)))
        return np.stack([self.point(i, x)[:2] for x in q])

    def samples(self, tram):
        """Points every eight metres on all tracks of one sort: (positions, track of each, metres of each, first of each)."""
        if tram not in self.sets:
            q = [np.linspace(0, s[-1], max(2, int(s[-1] / 8) + 1)) if (k == TRAM) == tram else np.zeros(0) for s, k in zip(self.s, self.kind)]
            xy = [np.stack([np.interp(v, s, p[:, 0]), np.interp(v, s, p[:, 1])], 1) for v, s, p in zip(q, self.s, self.p)]
            own = np.concatenate([np.full(len(v), i) for i, v in enumerate(q)]).astype(int)
            self.sets[tram] = np.vstack(xy), own, np.concatenate(q), np.r_[0, np.cumsum([len(v) for v in q])]
        return self.sets[tram]

    def trace(self, wish, tram=False, yard=5.0, yards=()):
        """The way over tracks and switches that stays closest to a wished line. Yard tracks cost more than the main line,
        except within the circles `yards` (east, north, radius). Returns legs (track, from, to)."""
        wish = every(wish[:, :2], 10.0)
        xy, own, q, first = self.samples(tram)
        far, _ = cKDTree(wish).query(xy, distance_upper_bound=500)
        w = 1 + np.clip(np.minimum(far, 500) - 0.8, 0, None) ** 1.25
        slow = (self.kind[own] == YARD).astype(float) * yard
        for e, n, r in yards:
            slow[np.hypot(xy[:, 0] - e, xy[:, 1] - n) < r] = 0
        w += slow
        run = np.r_[0, np.cumsum((w[1:] + w[:-1]) / 2 * np.abs(np.diff(q)) * (own[1:] == own[:-1]))]

        def cost(i, a, b):
            j, k = first[i], first[i + 1]
            return abs(np.interp(b, q[j:k], run[j:k]) - np.interp(a, q[j:k], run[j:k]))

        def heading(i, at):
            p, s = self.p[i], self.s[i]
            j = min(max(int(np.searchsorted(s, at)), 1), len(s) - 1)
            v = p[j, :2] - p[j - 1, :2]
            return v / np.hypot(*v)

        tree = cKDTree(xy)

        def close(k):
            found = {}
            for j in tree.query_ball_point(wish[k], 12):
                d = np.hypot(*(xy[j] - wish[k]))
                if own[j] not in found or d < found[own[j]][0]:
                    found[int(own[j])] = (d, float(q[j]))
            return found

        near = np.flatnonzero(tree.query(wish, distance_upper_bound=12)[0] < 12)
        a, b = near[0], near[-1]
        start, goal = close(a), close(b)
        ahead, behind = wish[min(a + 3, len(wish) - 1)] - wish[a], wish[b] - wish[max(b - 3, 0)]
        heap, best, back, n = [], {}, {}, 0
        for i, (d, at) in start.items():
            node = ("in", i, at, int(heading(i, at) @ ahead > 0))
            best[node] = d * 9
            heapq.heappush(heap, (best[node], n := n + 1, node))
        while heap:
            g, _, node = heapq.heappop(heap)
            if g > best.get(node, 1e18):
                continue
            if node == "end":
                break
            _, i, at, on = node
            if i in goal:
                d, z = goal[i]
                if (z >= at - 0.01 if on else z <= at + 0.01) and heading(i, z) @ behind * (1 if on else -1) > 0:
                    c = g + cost(i, at, z) + d * 9
                    if c < best.get("end", 1e18):
                        best["end"], back["end"] = c, (node, (i, at, z))
                        heapq.heappush(heap, (c, n := n + 1, "end"))
            for z, to, enter, onward in self.out.get((i, on), ()):
                if (z < at - 0.01 if on else z > at + 0.01) or first[to] == first[to + 1]:
                    continue
                node2 = ("on", to, enter, onward)
                c = g + cost(i, at, z) + 4  # a train does not weave through switches for nothing
                if c < best.get(node2, 1e18):
                    best[node2], back[node2] = c, (node, (i, at, z))
                    heapq.heappush(heap, (c, n := n + 1, node2))
        if "end" not in back:
            raise RuntimeError(f"no way from {wish[a].round()} to {wish[b].round()}")
        legs, node = [], "end"
        while node in back:
            node, leg = back[node]
            if abs(leg[2] - leg[1]) > 0.05:
                legs.append(leg)
        return legs[::-1]


# The ways ------------------------------------------------------------------------------------------------------------


def survey():
    d = json.loads(SURVEY.read_text())["paths"]
    return {k: np.array(v["xy"], float) + SHIFT for k, v in d.items()}


def between(p, a, b):
    """The part of a line from its point nearest to a to that nearest to b (None: its end), running from a to b."""
    q = every(p[:, :2], 10.0)
    i = 0 if a is None else int(np.argmin(np.hypot(*(q - a).T)))
    j = len(q) - 1 if b is None else int(np.argmin(np.hypot(*(q - b).T)))
    return q[i:j + 1] if i <= j else q[j:i + 1][::-1]


def wishes(T):
    """The line in the middle of each way, from west or north to east or south, and the points on the yard track where it
    ends or (a name with "from") begins."""
    p = survey()
    marion, brinkley, ns, bnsf = p["up_harahan_a"], p["up_brinkley"], p["up_ns_run_through"], p["bnsf_frisco"]
    river, east, csx = p["cn_riverfront"], p["cn_east"], p["csx_memphis"]
    split, cross, bluff = (-3700, 60), (3000, -2300), (-160, -1996)
    if np.hypot(*(csx[0] - (8752, 2549))) > 50:
        csx = csx[::-1]
    upper = [(5750, -2300), (6500, -1935), (7980, -1212), (8150, -1110), (8232, -980), (8500, 1900), (8580, 2370), (8700, 2520), (8790, 2560)]
    corner = [(-70, -2012), (-25, -2045), (5, -2110), (12, -2200)]
    marion_in, brinkley_in = between(marion, None, split), between(brinkley, None, split)
    over = between(marion, split, cross)
    sargent = {n: T.yard((4000, y0), (5200, y1), z) for n, y0, y1, z in ((1, -2436.2, -2346.2, 2350), (2, -2432.4, -2343.4, 90), (3, -2428.3, -2338.7, 60), (4, -2420.7, -2332.2, 40))}
    ramp = {n: T.yard(a, b, 120) for n, a, b in ((1, (14299, -12701), (14614.9, -13010.6)), (2, (14294, -12706), (14609, -13015.2)), (3, (14289.3, -12710.7), (14604.1, -13019)), (4, (14284.8, -12715.2), (14599, -13023)))}
    johnston = {n: T.yard((-1500, a), (-2400, b), z) for n, a, b, z in ((1, -8192.8, -8424, 90), (2, -8198.9, -8429.5, 120), (3, -8210.6, -8441.4, 90))}
    v = np.vstack
    south = between(river, (12, -2200), None)
    out = {}
    for k, inward in (("marion", marion_in), ("brinkley", brinkley_in)):
        out[f"{k}-ns"] = v([inward, over, between(ns, cross, None)])
        out[f"{k}-cn"] = v([inward, between(marion, split, bluff), corner, south])
        for n, y in sargent.items():
            out[f"{k}-sargent{n}"] = v([inward, over]), y
    out["marion-csx"] = v([marion_in, over, between(marion, cross, (4600, -2375)), upper, between(csx, (8800, 2565), None)])
    out["bnsf"] = bnsf
    for n, y in ramp.items():
        out[f"bnsf-ramp{n}"] = between(bnsf, None, (13300, -11720)), y
    out["cn-river"], out["cn-east"] = river, east
    for n, y in johnston.items():
        out[f"cn-east-yard{n}"] = between(east, None, (150, -7820)), y
    out["amtrak"] = river
    # From the east and the north-east: named from the yard outwards, so the yard comes first.
    out["ns-forrest1"] = between(ns, (9500, -3304), None)[::-1], T.yard((8600, -3286.7), (8000, -3270.6), 4300)
    out["ns-forrest2"] = between(ns, (9100, -3302), None)[::-1], T.yard((8600, -3290.6), (8000, -3275.3), 60)
    out["csx-leewood1"] = between(csx, (10900, 3340), None)[::-1], T.yard((9435.9, 2785.2), (9050, 2640.3), 600)
    return out


def both(T):
    """Every way there and back: {name: wished line}, on the right-hand track where there are two."""
    out = {}
    for name, w in wishes(T).items():
        line, yard = w if isinstance(w, tuple) else (w, None)
        there, back = aside(line, BESIDE), aside(line[::-1], BESIDE)
        if name == "amtrak":  # the platform stands east of both tracks, so it always takes the eastern one
            q = (there[:, 1] < -1000) & (there[:, 1] > -2000) & (np.abs(there[:, 0]) < 200)
            there = np.vstack([there[:np.argmax(q)], back[(back[:, 1] < -1000) & (back[:, 1] > -2000) & (np.abs(back[:, 0]) < 200)][::-1], there[len(q) - np.argmax(q[::-1]):]])
        out[name + ">"] = there if yard is None else np.vstack([there, yard])
        out[name + "<"] = back if yard is None else np.vstack([yard[::-1], back])
    return out


# Publishing ----------------------------------------------------------------------------------------------------------


def thin(p, slack):
    """Leaves out points that lie within `slack` metres (one number per point) of the line between their neighbours."""
    keep, todo = np.zeros(len(p), bool), [(0, len(p) - 1)]
    keep[[0, -1]] = True
    while todo:
        i, j = todo.pop()
        if j - i < 2:
            continue
        a, d = p[i], p[j] - p[i]
        q = p[i + 1:j] - a
        f = np.clip(q @ d / max(d @ d, 1e-9), 0, 1)
        off = np.linalg.norm(q - f[:, None] * d, axis=1) / slack[i + 1:j]
        k = int(np.argmax(off))
        if off[k] > 1:
            keep[i + 1 + k] = True
            todo += [(i, i + 1 + k), (i + 1 + k, j)]
    return p[keep]


class Ways:
    """Ways as chains of shared pieces. path[name]: points of a whole way, metres[name]: the metres along it."""

    def __init__(self, tracks, legs):
        self.tracks, self.legs = tracks, legs
        cuts = {}
        for leg in legs.values():
            for i, a, b in leg:
                cuts.setdefault(i, []).extend((a, b))
        self.cuts = {}
        for i, c in cuts.items():
            c, out = sorted(c), []
            for x in c:
                if not out or x - out[-1] > 0.6:
                    out.append(x)
            self.cuts[i] = np.array(out)
        self.pieces, self.points, self.chain = {}, [], {}
        for name, leg in legs.items():
            chain = []
            for i, a, b in leg:
                c = self.cuts[i]
                j, k = int(np.argmin(np.abs(c - a))), int(np.argmin(np.abs(c - b)))
                for x in range(j, k) if k > j else range(j - 1, k - 1, -1):
                    chain.append(self.piece(i, x) * 2 + (k < j))
            self.chain[name] = chain
        self.path = {n: self.join(c) for n, c in self.chain.items()}
        self.metres = {n: along(p) for n, p in self.path.items()}

    def piece(self, i, x):
        if (i, x) not in self.pieces:
            a, b = self.cuts[i][x], self.cuts[i][x + 1]
            s = self.tracks.s[i]
            m = (s > a + 0.02) & (s < b - 0.02)
            p = np.vstack([self.tracks.point(i, a), self.tracks.p[i][m], self.tracks.point(i, b)])
            far = np.hypot(p[:, 0], p[:, 1] + 1500)
            p = np.round(thin(p, np.interp(far, [5000, 9000, 16000], [0.015, 0.05, 0.15])), 2)
            self.pieces[i, x] = len(self.points)
            self.points.append(p)
        return self.pieces[i, x]

    def join(self, chain):
        """One line from many pieces. Where a switch lies a few centimetres back or beside, the line does not turn for it.
        src/city/railWays.ts joins them by the same rule."""
        out = [None, None]
        for c in chain:
            p = self.points[c >> 1]
            for q in p[::-1] if c & 1 else p:
                if out[-1] is not None:
                    d = q - out[-1]
                    if d @ d < 0.09 or out[-2] is not None and d @ d < 36 and d @ (out[-1] - out[-2]) <= 0:
                        continue
                out.append(q)
        return np.array(out[2:])

    def at(self, name, point, reach=2.5):
        """Metres along a way at which it passes a point, or None."""
        p = self.path[name]
        a, d = p[:-1, :2], np.diff(p[:, :2], axis=0)
        f = np.clip(((point[:2] - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
        far = np.hypot(*(a + d * f[:, None] - point[:2]).T)
        k = int(np.argmin(far))
        return float(self.metres[name][k] + f[k] * (self.metres[name][k + 1] - self.metres[name][k])) if far[k] < reach else None

    def place(self, name, m):
        return np.stack([np.interp(m, self.metres[name], self.path[name][:, k]) for k in range(3)], -1)

    def write(self, path, gear, **info):
        """gear: the masts beside the streets as (east, north, up, heading, reach, flags, number of the crossing or -1)."""
        t = Table(b"MNT1", note="Ways of trains and trolleys as chains of pieces (number * 2, plus 1 when run backwards). Written by pipeline/rail_paths.py, read by src/city/railWays.ts.", ways=list(self.chain), **info)
        t.add("piece.points", [len(p) for p in self.points])
        p = np.vstack(self.points)
        for k, n in enumerate("xyh"):
            t.add("rail." + n, p[:, k], 0.01)
        t.add("way.pieces", [len(c) for c in self.chain.values()])
        t.add("way.list", np.concatenate(list(self.chain.values())))
        for k, (n, step) in enumerate((("x", 0.02), ("y", 0.02), ("h", 0.01), ("heading", 0.001), ("reach", 0.05), ("flags", 1), ("crossing", 1))):
            t.add("gear." + n, [g[k] + (n == "crossing") for g in gear], step)
        return t.write(path)


WORDS = dict(ST="Street", AVE="Avenue", AV="Avenue", RD="Road", DR="Drive", PKY="Parkway", PKWY="Parkway", BLVD="Boulevard", EXT="Extension", N="North", S="South", E="East", W="West", PIKE="Pike", LN="Lane")
# Where the inventory writes a street in a way nobody here would say it.
SAID = {"AW WILLIS AVE": "A. W. Willis Avenue", "PARKWAY DR S": "South Parkway East", "MCLEMORE DR": "McLemore Avenue", "PYRAMID ACCESS RD": "the road to the Pyramid", "PYRAMID ACCESS ROAD": "the road to the Pyramid", "PRIVATE RD": "a private road", "CHELSEA": "Chelsea Avenue", "KNIGHT ARNOLD RD": "Knight Arnold Road", "AR 77": "Arkansas Highway 77", "AR 118": "Arkansas Highway 118", "AR 131": "Arkansas Highway 131", "MARBLE BAYOU": "Marble Avenue", "OLD BROWNSVILLE": "Old Brownsville Road", "RALEIGH LAGRANGE": "Raleigh LaGrange Road", "WEST ST": "West Street", "OAK COURT": "Oak Court Drive", "": "an access road"}


def said(street):
    if street in SAID:
        return SAID[street]
    words = [WORDS.get(w.upper(), w if not w.isupper() else w.capitalize()) for w in street.split()]
    # "St Elmo" and "Dr Martin Luther King" begin with what is a street and a drive anywhere else.
    first = {"Street": "St.", "Drive": "Dr."}.get(words[0], words[0])
    return " ".join([first, *words[1:]])


def streets(tracks, ways):
    """Level crossings on the ways: place, name, whether the horn stays silent, and where each way meets them.

    Gates that guard the same tracks belong together; the crossing lies in the middle of the tracks it guards."""
    root = list(range(len(tracks.gates)))

    def find(i):
        while root[i] != i:
            i = root[i]
        return i

    first = {}
    for k, g in enumerate(tracks.gates):
        for q in g["guards"]:
            j = first.setdefault(q, k)
            root[find(k)] = find(j)
    groups = {}
    for k, g in enumerate(tracks.gates):
        groups.setdefault(find(k), []).append(g)
    known = [c for p in json.loads(SURVEY.read_text())["paths"].values() for c in p["level_crossings"] if c.get("E") is not None]
    tree = cKDTree(np.array([(c["E"], c["N"]) for c in known]) + SHIFT)
    out = []
    for g in groups.values():
        guards = sorted({q for x in g for q in x["guards"]})
        spots = np.array([tracks.point(*q) for q in guards])
        met = []
        for n in ways.path:
            hit = [m for m in (ways.at(n, s, 1.0) for s in spots) if m is not None]
            if hit:
                met.append((n, round(float(np.mean(hit)), 1)))
        if not met:
            continue
        middle = spots.mean(0)
        d, j = tree.query(middle[:2])
        c = known[j] if d < 45 else {}
        out.append(dict(masts=g, at=[round(float(v), 1) for v in middle], street=said((c.get("street") or "").strip()), quiet=c.get("whistle_ban") == "24 hr", gates=any(x["flags"] & 1 for x in g), lamps=any(x["flags"] & 2 for x in g), met=met))
    return sorted(out, key=lambda c: (-c["at"][1], c["at"][0]))


def trams(tracks):
    """The ways of the trolley cars on their drawn track, as they are driven: to Central Station and back, round by the
    riverfront, up Madison and back, and from the northern end of the line into the car barn."""
    line = {k: every(np.array(v["xy"], float) + SHIFT, 5.0) for k, v in json.loads(TRAMS.read_text())["lines"].items()}
    south, north = line["main_street_south"], line["main_street_north"]

    def cut(p, q):
        return int(np.argmin(np.hypot(*(p - q).T)))

    # The line ends in two stubs, one on either side of the stop. A car leaves by the one on which it came.
    fork = np.array((88.9, -1395.0))
    river, barn, west = line["riverfront"], line["barn_loop"], line["madison_west"]
    # Beyond Cleveland Street both tracks lead into one stub between them, where the cars of the Madison line turn back.
    east = line["madison_east"]
    stub = every(np.array([(4109.3, -689.2), (4074.9, -685.4), (4056.0, -680.2), (4047.0, -678.2)]), 3.0)
    way_in = every(np.array([(4047.0, -685.9), (4060.0, -686.2), (4074.9, -685.5), (4109.3, -689.2)]), 3.0)
    wish = {
        "main>": south,
        "main<": np.vstack([south[cut(south, fork):][::-1], north[cut(north, fork):]]),
        "madison>": np.vstack([east[:cut(east, way_in[0])], way_in]),
        "madison<": np.vstack([stub, west[cut(west, stub[-1]) + 1:]]),
        "barn": np.vstack([south[:7][::-1], every(np.array([north[-1], barn[0]]), 5.0)[1:-1], barn]),
    }
    out = {k: tracks.trace(w, tram=True) for k, w in wish.items()}
    # The riverfront cars come back up Main Street to where they began. A ring has no shortest way, so it is laid in halves.
    home = cut(north, river[-1])
    there, back = tracks.trace(np.vstack([river, north[home + 2:home + 60]]), tram=True), tracks.trace(north[home + 50:], tram=True)
    out["riverfront"] = there[:-1] + [(back[0][0], there[-1][1], back[0][2])] + back[1:]
    return out


def diamonds(W):
    """Where the trolley ring crosses the railroad on the level: place, metres along the ring, and the ways of the trains there."""
    import shapely

    ring = shapely.LineString(W.path["riverfront"][:, :2])
    found = []
    for name, p in W.path.items():
        if name.startswith(("main", "madison", "riverfront", "barn")):
            continue
        hits = ring.intersection(shapely.LineString(p[:, :2]))
        for q in getattr(hits, "geoms", [hits]):
            if q.is_empty:
                continue
            q = np.array(q.centroid.coords[0])
            up = float(W.place("riverfront", ring.project(shapely.Point(q)))[2])
            here = next((d for d in found if np.hypot(*(d["at"][:2] - q)) < 40), None)
            if here is None:
                found.append(here := dict(at=np.array([*q, up]), ring=ring.project(shapely.Point(q)), met=[]))
            here["met"].append((name, round(W.at(name, q, 2), 1)))
    return sorted(found, key=lambda d: d["ring"])


def publish_trams(W):
    """Stops and lengths of the trolley ways, bundled with the program for src/city/trolley.ts."""
    lines = json.loads(TRAMS.read_text())["lines"]
    of = {"main>": ("main_street_south",), "main<": ("main_street_north",), "riverfront": ("riverfront", "main_street_north"), "madison>": ("madison_east",), "madison<": ("madison_west",)}
    stops = {}
    for way, keys in of.items():
        found = {}
        for key in keys:
            for s in lines[key]["stops"]:
                m = W.at(way, np.array([s["E"], s["N"]]) + SHIFT, 6)
                if m is not None and (key != "main_street_north" or way != "riverfront" or m > 3700):
                    found.setdefault(round(m, 1), s["name"])
        stops[way] = [[n, m] for m, n in sorted(found.items())]
    # A car stops so that it does not stand on the crossing with the railroad.
    crossed = [d["ring"] for d in diamonds(W)]
    for s in stops["riverfront"]:
        for d in crossed:
            if d - 14 < s[1] < d + 12:
                s[1] = round(d - 14, 1)
    roofs = lines["barn_loop"]["covered"]
    # The last metres of Madison cross the northbound track to reach the southbound one.
    m = np.arange(W.metres["madison<"][-1] - 40, W.metres["madison<"][-1], 0.1)
    k = int(np.argmin([min(np.hypot(*(W.path["main<"][:, :2] - p).T)) for p in W.place("madison<", m)[:, :2]]))
    meet = round(float(m[k]), 1), round(W.at("main<", W.place("madison<", m[k:k + 1])[0], 3), 1)
    shed = roofs[0][0], roofs[-1][1]
    lead = float(W.metres["barn"][-1]) - lines["barn_loop"]["length_m"]
    out = dict(
        note="Written by pipeline/rail_paths.py. Ways of the trolley: metres; stops: name, metres along the way; shed: metres of the way 'barn' under the roof; diamonds: metres along 'riverfront' where it crosses the railroad; lead: metres of 'barn' at which the other ways begin; join: where cars from the riverfront come onto Main Street, metres along 'riverfront' and 'main<'; madison: where Madison leaves 'main>', and where it meets 'main<', metres along 'madison<' and 'main<'.",
        ways={n: round(float(W.metres[n][-1]), 1) for n in (*of, "barn")},
        stops=stops,
        shed=[round(shed[0] + lead, 1), round(shed[1] + lead, 1)],
        diamonds=[round(d, 1) for d in crossed],
        lead=round(W.at("barn", W.path["main>"][0], 1), 1),
        madison=[round(W.at("main>", W.path["madison>"][0], 1), 1), *meet],
        join=[round(W.at("riverfront", np.array((91.7, -1326.0)), 2), 1), round(W.at("main<", np.array((91.7, -1326.0)), 2), 1)],
    )
    path = ROOT / "src" / "city" / "trolleys.json"
    path.write_text(json.dumps(out, separators=(",", ":")).replace("],[", "],\n[") + "\n")
    print(f"{path.name}: {path.stat().st_size / 1e3:.1f} kB", {k: len(v) for k, v in stops.items()}, out["shed"], out["join"])


def build():
    T = Tracks()
    print(f"  {T.renewed / 1e3:.1f} km of track are drawn higher or lower than the network has them")
    for m in sorted(T.levelled, reverse=True)[:12]:
        print("  carried across a hole: raised by %.2f m, %s at %.1f %.1f %.1f" % m, flush=True)
    for m in T.moved:
        print("  onto the bridge: %s, moved up to %.2f m; at the ends %s %s" % m, flush=True)
    legs = {}
    for name, w in both(T).items():
        # These two yard tracks lie right beside the main line, so they must not cost more than being beside it.
        legs[name] = T.trace(w, yard=1.5 if "forrest" in name or "leewood" in name else 5.0)
    legs.update(trams(T))
    return T, Ways(T, legs)



# Middle of the City of New Orleans at Central Station. In photographs of the northbound train (April 2022) the engine stands
# under the platform roof, about 75 metres north of its southern end at -1526.8, and most of the train beyond the roof.
PLATFORM = 24.4, -1552.0


def publish_all(T, W):
    """Writes the ways, and the timetable with everything it needs to know of them."""
    import rail_times

    publish_trams(W)
    S = streets(T, W)
    print(len(S), "level crossings,", sum(c["quiet"] for c in S), "without horn")
    stops = {n: round(W.at(n, np.array(PLATFORM), 20) + rail_times.CITY_OF_NEW_ORLEANS / 2, 1) for n in ("amtrak>", "amtrak<")}
    places = {}
    for name in ("harahan", "frisco"):
        line = [l for l in json.loads(BRIDGES.read_text())["tracks"] if l["bridge"] == name][0]["points"]
        ends = {n: [W.at(n, np.array(p), 6) for p in (line[0], line[-1])] for n in W.path}
        places[name] = {n: [round(min(v), 1), round(max(v), 1)] for n, v in ends.items() if None not in v}
    maker, passenger, clashes = rail_times.best(T, W, stops)
    kept = rail_times.publish(ROOT / "src" / "city" / "railway.json", W, S, maker.slots, maker.profiles, passenger, clashes, places, diamonds(W))
    # Streets over sidings that no train uses keep their masts, with the arms up.
    of = {id(g): k for k, c in enumerate(kept) for g in c["masts"]}
    W.write(OUT / "rail" / "ways.bin", [(*g["at"], g["heading"], g["reach"], g["flags"], of.get(id(g), -1)) for g in T.gates])


if __name__ == "__main__":
    T, W = build()
    for n, p in W.path.items():
        y = sum(abs(b - a) for i, a, b in W.legs[n] if T.kind[i] == YARD)
        turn = np.abs(np.diff(np.unwrap(np.arctan2(*np.diff(p[:, :2], axis=0).T))))
        rise = np.abs(np.diff(p[:, 2]) / np.maximum(np.hypot(*np.diff(p[:, :2], axis=0).T), 1))
        print(f"{n:20s} {W.metres[n][-1] / 1000:7.2f} km, yard {y / 1000:5.2f}, points {len(p):5d}, sharpest bend {np.degrees(turn.max()):5.1f} at {p[turn.argmax() + 1, :2].round()}, steepest {rise.max():.3f} at {p[rise.argmax(), :2].round()}")
    publish_all(T, W)
