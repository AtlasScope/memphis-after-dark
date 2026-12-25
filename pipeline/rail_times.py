"""A timetable for the railroads of Memphis: made up, but with the numbers of trains, the speeds and the waiting of the real one.

Nobody publishes when freight trains run. The federal crossing inventory says how many pass each street by day and by
night, how fast, and on how many tracks; from this comes a day of 24 hours that repeats, in Central Standard Time all
year round so that no train ever jumps. It holds more trains than run: src/city/rail.ts leaves some out on every date,
moves the others by a few minutes and gives each its own cars.

No two trains may be on the same rails at once, in either direction, whatever minutes and cars a date gives them. So
every piece of rail is booked for the longest train the slot allows, from before its head arrives until after its tail
has gone, with room for both trains to be moved. A slot that finds the line taken starts at another time, or waits where
real trains wait: at a signal west of the crossing of the Illinois Central, or where two tracks become one.
"""
import json

import numpy as np

MPH = 0.44704
DAY = 86400
PLAY = 150  # seconds by which a date may move a train either way
BEFORE, AFTER = 75, 45  # seconds a piece of rail is booked before the head comes and after the tail is gone
BIN = 30  # seconds, the grain of the bookings
CITY_OF_NEW_ORLEANS = 203.3  # metres: one engine and seven Superliners, see STOCK in src/city/consist.ts


# Speeds --------------------------------------------------------------------------------------------------------------


def limits(way, p, yard, passenger=False):
    """Speed limit in metres a second at points of a way; `yard` marks yard tracks."""
    e, n = p[:, 0], p[:, 1]
    v = np.full(len(p), 40.0)
    if way.startswith(("marion", "brinkley")):
        v[:] = np.where(e < -4200, 45, 25)
        v[(e < -14000) & (e > -20500) & (n > 0)] = 40
        if "sargent" in way or "csx" in way:
            v[(e > 3400) & (n < 2400)] = 10
            v[(e > 8100) & (n > -1100) & (n < 2700)] = 20
        if "csx" in way:
            v[(e > 8500) & (n > 2400)] = 15
            v[e > 10500] = 40
        if "-ns" in way:
            v[e > 9600] = 45
        if "-cn" in way:
            v[(e > -420) & (n < -1990) & (n > -2260)] = 10
            v[(e > -420) & (n <= -2260)] = 20
            v[n < -9600] = 38
    elif way.startswith("bnsf"):
        v[:] = np.select([e < -6500, e < 3400, e < 12900, e < 16600], [45, 25, 35, 20], 45)
        if "ramp" in way:
            v[yard] = 10
    elif way.startswith("amtrak"):
        v[:] = np.select([n > 13000, n > 4800, n > 500, n > -900, n > -2100, n > -9600], [79, 35, 30, 25, 10, 25], 79)
    elif way.startswith("cn-river"):
        v[:] = np.select([n > 13000, n > 4800, n > 500, n > -900, n > -2100, n > -9600], [45, 30, 25, 20, 10, 20], 38)
    elif way.startswith("cn-east"):
        v[:] = np.select([n > 13000, n > -6800, n > -9600], [45, 30, 20], 38)
        if "yard" in way:
            v[yard] = 10
    elif way.startswith("ns"):
        v[:] = np.where(e < 9600, 20, 45)
        v[yard] = 10
    elif way.startswith("csx"):
        v[:] = np.where(e < 10500, 15, 40)
        v[yard] = 10
    return v * MPH


class Run:
    """The course of the longest train of a slot along a way: knots (metres of the head, speed) with even acceleration
    between them, and stops. `halts`: metres at which the head stands still, in order; seconds come later."""

    def __init__(self, metres, limit, longest, halts=(), gain=0.07, brake=0.16, start=0.0, end=None, standing=False):
        s = np.arange(0, metres[-1] + 25, 25.0)
        v = np.interp(s, metres, np.arange(len(metres)))
        v = limit[np.clip(np.round(v).astype(int), 0, len(limit) - 1)]
        k = int(np.ceil(longest / 25)) + 1  # the tail has to leave a slow part before the engines may pull
        v = np.array([v[max(0, i - k):i + 1].min() for i in range(len(v))])
        end = metres[-1] + longest if end is None else end
        cuts = np.flatnonzero(np.diff(v)) + 1
        edges = [start, *[float(s[c]) for c in cuts if start + 1 < s[c] < end - 1], end]
        speed = [float(np.interp((a + b) / 2, s, v)) for a, b in zip(edges, edges[1:])]
        # brake for a slower part so early that the limit holds at its beginning
        stops = [h for h in halts if start < h < end]
        for h in stops:
            i = int(np.searchsorted(edges, h))
            if abs(edges[min(i, len(edges) - 1)] - h) < 1:
                edges[i] = h
                continue
            edges.insert(i, h)
            speed.insert(i, speed[i - 1])
        n = len(edges)
        node = [min(speed[max(i - 1, 0)], speed[min(i, n - 2)]) for i in range(n)]
        for i in range(n):
            if edges[i] in stops:
                node[i] = 0.0
        if standing:
            node[0] = 0.0
        if end < metres[-1]:
            node[-1] = 0.0
        for i in range(1, n):
            node[i] = min(node[i], np.sqrt(node[i - 1] ** 2 + 2 * gain * (edges[i] - edges[i - 1])))
        for i in range(n - 2, -1, -1):
            node[i] = min(node[i], np.sqrt(node[i + 1] ** 2 + 2 * brake * (edges[i + 1] - edges[i])))
        knots = [(edges[0], node[0])]
        for i in range(n - 1):
            a, b, v0, v1, top = edges[i], edges[i + 1], node[i], node[i + 1], speed[i]
            peak = min(top, np.sqrt((2 * gain * brake * (b - a) + brake * v0 ** 2 + gain * v1 ** 2) / (gain + brake)))
            up, down = (peak ** 2 - v0 ** 2) / (2 * gain), (peak ** 2 - v1 ** 2) / (2 * brake)
            if up > 0.5:
                knots.append((a + up, peak))
            if b - down > a + max(up, 0) + 0.5:
                knots.append((b - down, peak))
            knots.append((b, v1))
        out = [knots[0]]
        for k in knots[1:]:
            if k[0] - out[-1][0] > 0.05:
                out.append(k)
        self.knots = np.round(np.array(out), 2)
        self.stops = [float(k[0]) for k in self.knots[1:] if k[1] == 0 and k[0] < end - 0.5]
        s, v = self.knots.T
        self.t = np.r_[0, np.cumsum(2 * np.diff(s) / np.maximum(v[1:] + v[:-1], 1e-6))]
        self.longest = longest

    def when(self, metres, waits=()):
        """Seconds from the start at which the head reaches each place; `waits`: seconds of each stop."""
        s, v = self.knots.T
        m = np.clip(metres, s[0], s[-1])
        k = np.clip(np.searchsorted(s, m, side="left") - 1, 0, len(s) - 2)
        d, v0 = m - s[k], v[k]
        a = (v[k + 1] ** 2 - v0 ** 2) / (2 * (s[k + 1] - s[k]))
        root = np.sqrt(np.maximum(v0 ** 2 + 2 * a * d, 0))
        t = self.t[k] + np.where(d < 1e-6, 0, 2 * d / np.maximum(v0 + root, 1e-6))
        for h, w in zip(self.stops, waits):
            t = t + np.where(m > h + 1e-6, w, 0)
        return t

    def lasts(self, waits=()):
        return float(self.t[-1] + sum(waits))


# Bookings ------------------------------------------------------------------------------------------------------------


class Blocks:
    """The rails cut into blocks of up to 250 metres, each taken by one train at a time. A block also covers whatever other
    rails run closer than two trains could stand side by side: switches, and the places where railroads cross."""

    GRAIN = 5.0

    def __init__(self, ways, longest=250.0):
        from scipy.spatial import cKDTree

        spots, home = [], []
        for k, p in enumerate(ways.points):
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            q = np.linspace(0, s[-1], max(2, int(s[-1] / self.GRAIN) + 1))
            spots.append(np.stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])], 1))
            home.append(np.full(len(q), k))
        spots, home = np.vstack(spots), np.concatenate(home)
        tree = cKDTree(spots)
        reach, used = {}, [[] for _ in spots]
        for w, n in enumerate(ways.path):
            m = np.arange(0, ways.metres[n][-1], self.GRAIN)
            near = tree.query_ball_point(ways.place(n, m)[:, :2], 3.0)
            cell = np.concatenate([np.array(x, int) for x in near])
            reach[n] = np.repeat(m, [len(x) for x in near]), cell
            for c in np.unique(cell):
                used[c].append(w)
        block, last, run = np.zeros(len(spots), int), None, 0
        n = -1
        for i in range(len(spots)):
            sign = home[i], tuple(used[i])
            if sign != last or run >= longest / self.GRAIN:
                n, last, run = n + 1, sign, 0
            block[i] = n
            run += 1
        self.count = n + 1
        self.of = {}
        for name, (m, cell) in reach.items():
            c = block[cell]
            u = np.unique(c)
            lo, hi = np.full(self.count, 1e9), np.full(self.count, -1e9)
            np.minimum.at(lo, c, m), np.maximum.at(hi, c, m)
            self.of[name] = u, lo[u], hi[u]


class Book:
    def __init__(self, cells):
        self.n = DAY // BIN
        self.taken = np.zeros((cells, self.n), bool)
        self.sum = np.zeros((cells, 2 * self.n + 1), np.int32)

    def bins(self, a, b):
        i = np.floor(np.asarray(a) / BIN).astype(int)
        j = np.ceil(np.asarray(b) / BIN).astype(int)
        base = i // self.n * self.n
        return i - base, np.minimum(j - base, i - base + self.n)

    def free(self, cell, a, b):
        i, j = self.bins(a, b)
        return not (self.sum[cell, j] > self.sum[cell, i]).any()

    def open(self, cell, a, b):
        """For every start of the day, in steps of BIN: whether all blocks are free from a to b after it."""
        day, ok = np.arange(self.n), np.ones(self.n, bool)
        for c, i, j in zip(cell, np.floor(a / BIN).astype(int), np.ceil(b / BIN).astype(int)):
            k = (day + i) % self.n
            ok &= self.sum[c, k + min(j - i, self.n)] == self.sum[c, k]
        return ok

    def until(self, cell, a):
        """For every start of the day: steps until the first of the blocks, each needed from a on, is wanted by another
        train; one column per block."""
        day, out = np.arange(self.n), []
        for c, i in zip(cell, np.floor(a / BIN).astype(int)):
            k = (day + i) % self.n
            busy = np.flatnonzero(np.r_[self.taken[c], self.taken[c]])
            if not len(busy):
                out.append(np.full(self.n, self.n))
                continue
            at = np.searchsorted(busy, k)
            out.append(np.where(at < len(busy), busy[np.minimum(at, len(busy) - 1)] - k + i, self.n))
        return np.array(out).reshape(-1, self.n)

    def take(self, cell, a, b):
        i, j = self.bins(a, b)
        for c, x, y in zip(cell, i, j):
            if y <= self.n:
                self.taken[c, x:y] = True
            else:
                self.taken[c, x:] = True
                self.taken[c, :y - self.n] = True
        u = np.unique(cell)
        self.sum[u, 1:] = np.cumsum(np.concatenate([self.taken[u], self.taken[u]], 1), 1)


# Slots ---------------------------------------------------------------------------------------------------------------

# What runs where in a day: way, trains, share of dates on which each runs, longest metres, kinds (see src/city/consist.ts).
# The sums follow the crossing inventory; which train goes on to which railroad is a guess that adds up to its counts.
THROUGH = [
    ("marion-ns>", 3, 0.83, 2600, "stack auto mixed"), ("marion-ns<", 3, 0.83, 2600, "stack auto mixed"),
    ("marion-csx>", 2, 0.9, 1900, "mixed stack"), ("marion-csx<", 2, 0.9, 1900, "mixed auto"),
    ("marion-cn>", 2, 0.85, 2000, "tank mixed grain"), ("marion-cn<", 3, 0.75, 2000, "auto mixed tank"),
    ("brinkley-ns>", 1, 1.0, 2300, "stack"), ("brinkley-ns<", 1, 1.0, 2300, "stack"),
    ("brinkley-cn>", 1, 0.9, 1900, "tank grain"), ("brinkley-cn<", 1, 0.9, 1900, "tank grain"),
    ("bnsf>", 8, 0.8, 2700, "stack coal grain mixed auto"), ("bnsf<", 8, 0.8, 2700, "stack empty mixed steel auto"),
    ("cn-east>", 6, 0.84, 2700, "mixed grain stack tank"), ("cn-east<", 6, 0.84, 2700, "mixed empty stack tank"),
    ("cn-river>", 2, 0.65, 1500, "mixed grain"), ("cn-river<", 2, 0.65, 1500, "mixed tank"),
]
# Trains that end in a yard, stand there and go back: way in, way out, tracks, trains, share, longest, kinds.
TURNS = [
    ("marion-sargent%d>", "marion-sargent%d<", (1, 2, 3, 4), 6, 0.84, (2300, 1550, 1450, 1400), "mixed auto steel"),
    ("brinkley-sargent%d>", "brinkley-sargent%d<", (2, 3, 4, 1), 2, 1.0, (1550, 1450, 1400, 2300), "mixed grain"),
    ("bnsf-ramp%d>", "bnsf-ramp%d<", (1, 2, 3, 4), 7, 0.85, (2250, 2250, 2250, 2250), "stack"),
    ("cn-east-yard%d>", "cn-east-yard%d<", (1, 2, 3), 3, 0.95, (2100, 1900, 1900), "mixed"),
    ("ns-forrest%d>", "ns-forrest%d<", (2, 1), 1, 1.0, (1300, 1300), "mixed"),
    ("csx-leewood%d>", "csx-leewood%d<", (1,), 1, 0.8, (1200,), "mixed"),
]
# Trains a day on each line, from the crossing inventory. Along the riverfront it counts four (Adams to Union) and five
# (north of the Pyramid) with the two of Amtrak, so two or three are freight.
WANTED = {"marion": 23.4, "brinkley": 7.6, "bnsf": 25.0, "cn-east": 15.7, "cn-river": 2.5, "ns": 2.0, "csx": 1.6}
# Where trains wait: way, a place shortly before what they wait for. Written as a train engineer would see it, and chosen so
# that no street in the east of the city lies under a train that stands.
WAITS = {
    "marion-ns>": [(-75, -1990)], "marion-csx>": [(-75, -1990)], "marion-sargent%d>": [(-75, -1990)], "brinkley-ns>": [(-75, -1990)], "brinkley-sargent%d>": [(-75, -1990)],
    "marion-cn>": [(-300, -1990), (-3650, 50)], "brinkley-cn>": [(-300, -1990)],
    "marion-ns<": [(16080, -4332), (3150, -2330), (-3700, 80)], "brinkley-ns<": [(16080, -4332), (3150, -2330)],
    "marion-csx<": [(13058, 4164), (3300, -2400), (-3700, 80)], "marion-cn<": [(200, -3350), (-3700, 80)], "brinkley-cn<": [(200, -3350)],
    "marion-sargent%d<": [(3300, -2400), (-3700, 80)], "brinkley-sargent%d<": [(3300, -2400)],
    "bnsf>": [(-6420, 2840), (15000, -13400)], "bnsf<": [(15000, -13500), (2750, -2300)], "bnsf-ramp%d>": [(-6420, 2840)], "bnsf-ramp%d<": [(2750, -2300)],
    "cn-east>": [(8200, 13650), (400, -7760)], "cn-east<": [(-3250, -8640)], "cn-river>": [(7800, 13250)], "cn-river<": [(200, -3350), (1330, 3000)],
}
# Trains with a place in the evening or the day that people come for: way, seconds at which the head is in the middle of
# the old bridges, share of dates, longest metres, kinds. In order: one on each bridge while the lights of the Hernando de
# Soto Bridge play, winter and summer; a double stack against the last light of a winter and of a summer evening; and coal
# on the Harahan Bridge, which Union Pacific hands over here less often than BNSF (how often is a guess).
MIDDLE = (-1449, -1814)
PINNED = [
    ("marion-ns<", 22 * 3600 + 35 * 60, 1.0, 2300, "stack auto"), ("bnsf>", 21 * 3600 + 35 * 60, 1.0, 2300, "stack coal"),
    ("bnsf>", 17 * 3600 + 6 * 60, 1.0, 2500, "stack"), ("bnsf<", 19 * 3600 + 28 * 60, 1.0, 2500, "stack"),
    ("marion-ns<", 11 * 3600 + 20 * 60, 0.9, 2100, "empty mixed"), ("marion-ns>", 14 * 3600 + 40 * 60, 0.9, 2100, "coal auto"),
]


class Maker:
    def __init__(self, tracks, ways, blocks, seed, runs, yard):
        self.ways, self.rng = ways, np.random.default_rng(seed)
        self.blocks, self.book = blocks, Book(blocks.count)
        self.tracks = tracks
        self.runs, self.yard = runs, yard
        self.profiles, self.slots, self.lost = [], [], []

    def yards(self, way):
        """For each point of a way whether it lies on a yard track."""
        if way not in self.yard:
            out, s = np.zeros(len(self.ways.path[way]), bool), 0.0
            m = self.ways.metres[way]
            for i, a, b in self.ways.legs[way]:
                if self.tracks.kind[i] == 1:
                    out[(m >= s - 1) & (m <= s + abs(b - a) + 1)] = True
                s += abs(b - a)
            self.yard[way] = out
        return self.yard[way]

    def run(self, way, longest, halts=(), **o):
        key = way, longest, tuple(halts), tuple(sorted(o.items()))
        if key not in self.runs:
            self.runs[key] = Run(self.ways.metres[way], limits(way, self.ways.path[way], self.yards(way)), longest, halts, **o)
        return self.runs[key]

    def booking(self, way, run, waits=()):
        """Blocks with the seconds from and to which the run needs them."""
        block, lo, hi = self.blocks.of[way]
        first, last = run.knots[0, 0], run.knots[-1, 0]
        ok = (hi >= first - run.longest - 5) & (lo <= last + 5)
        block, lo, hi = block[ok], lo[ok], hi[ok]
        a = np.where(lo <= first, 0, run.when(lo - 5, waits)) - BEFORE - PLAY
        b = np.where(hi + run.longest + 5 >= last, run.lasts(waits), run.when(hi + run.longest + 5, waits)) + AFTER + PLAY
        return block, a, b

    def waits(self, way):
        import re

        key = re.sub(r"(sargent|ramp|yard|forrest|leewood)\d", r"\1%d", way)
        out = []
        for p in WAITS.get(key, []):
            m = self.ways.at(way, np.array(p, float), 40)
            if m is not None:
                out.append(round(m, 1))
        return sorted(out)

    def legs(self, way, run):
        """The run cut at its stops. For each leg: seconds it takes, blocks passed within it (from, to, both after its
        departure), and blocks under the train at the stop it leads to (from after its departure, to after the next one)."""
        block, lo, hi = self.blocks.of[way]
        first, last, long = run.knots[0, 0], run.knots[-1, 0], run.longest
        ok = (hi >= first - long - 5) & (lo <= last + 5)
        block, lo, hi = block[ok], lo[ok], hi[ok]
        a = np.where(lo <= first, 0, run.when(lo - 5)) - BEFORE - PLAY
        b = np.where(hi + long + 5 >= last, run.lasts(), run.when(hi + long + 5)) + AFTER + PLAY
        halts = np.array(run.stops + [last - 0.5] if last < self.ways.metres[way][-1] else run.stops)
        tau = np.r_[0, [run.when(np.array([h]))[0] for h in run.stops], run.lasts()]
        enter = (halts[None, :] < lo[:, None] - 5).sum(1) if len(halts) else np.zeros(len(lo), int)
        leave = (halts[None, :] < hi[:, None] + long + 5).sum(1) if len(halts) else np.zeros(len(lo), int)
        if (leave > enter + 1).any():
            return None  # two stops closer together than the train is long
        out = []
        for j in range(len(tau) - 1):
            go, stand = (enter == j) & (leave == j), (enter == j) & (leave == j + 1)
            out.append((tau[j + 1] - tau[j], (block[go], a[go] - tau[j], b[go] - tau[j]), (block[stand], a[stand] - tau[j], b[stand] - tau[j + 1])))
        return out

    def search(self, way, longest, after=None, **o):
        """For every start of the day the shortest waits with which the way is free: {places to wait: (run, cost for each
        start, chosen steps for each leg and start)}. `after`: cost of leaving again at each time, for trains that turn."""
        n, found = self.book.n, {}
        spots = self.waits(way)
        subsets = [()] + [(h,) for h in spots] + [(g, h) for i, g in enumerate(spots) for h in spots[i + 1:]]
        for halts in subsets:
            run = self.run(way, longest, halts, **o)
            legs = self.legs(way, run) if len(run.stops) == len(halts) else None
            if not legs:
                continue
            day, picks = np.arange(n), []
            value = None
            for j in range(len(legs) - 1, -1, -1):
                lasts, (c, a, b), (c2, a2, b2) = legs[j]
                ok = self.book.open(c, a, b)
                if j == len(legs) - 1 and after is None:
                    value, pick = np.where(ok, 0.0, np.inf), np.zeros(n, int)
                else:
                    turn = j == len(legs) - 1
                    limit = np.full(n, n)
                    if len(c2):
                        limit = (self.book.until(c2, a2) - np.ceil(b2 / BIN).astype(int)[:, None]).min(0)
                    then = after if turn else value
                    best, pick = np.full(n, np.inf), np.zeros(n, int)
                    whole = int(np.ceil(lasts / BIN))
                    for w in range(150, 660, 6) if turn else range(10, 121, 2):
                        d = whole + w
                        cost = then[(day + d) % n] + (0.03 * w if turn else 0.4 * w)
                        good = ok & (d <= limit) & (cost < best)
                        best[good], pick[good] = cost[good], d
                    value = best
                picks.append(pick)
            found[halts] = run, value + 4 * len(halts), picks[::-1]
        return found

    def choose(self, found, wish, calm):
        """The start closest to the wished one that costs least waiting: (places to wait, first step) or None."""
        n, best = self.book.n, (np.inf, None)
        off = np.abs((np.arange(n) - wish / BIN + n / 2) % n - n / 2) * BIN / 60
        for halts, (_, value, _) in found.items():
            cost = value + off * calm
            k = int(np.argmin(cost))
            if cost[k] < best[0]:
                best = cost[k], (halts, k)
        return best[1]

    def follow(self, found, halts, k):
        """The steps of one solution: the run, the seconds of each wait, and the step at which it ends or leaves again."""
        run, _, picks = found[halts]
        taus = np.r_[0, [run.when(np.array([h]))[0] for h in run.stops], run.lasts()]
        waits, at = [], k
        for j, pick in enumerate(picks):
            d = int(pick[at % self.book.n])
            if d:
                waits.append(d * BIN - (taus[j + 1] - taus[j]))
                at += d
        return run, waits, at

    def slot(self, way, t0, run, waits, share, kinds, **more):
        knots = run.knots.tolist()
        if knots not in self.profiles:
            self.profiles.append(knots)
        self.slots.append(dict(way=way, start=int(round(t0)) % DAY, run=self.profiles.index(knots), waits=[int(round(w)) for w in waits], share=share, longest=run.longest, kinds=kinds, **more))
        return len(self.slots) - 1

    def through(self, way, wish, share, longest, kinds, calm=1.0, **more):
        found = self.search(way, longest)
        at = self.choose(found, wish, calm)
        if at is None:
            return None
        run, waits, _ = self.follow(found, *at)
        t0 = at[1] * BIN
        cell, a, b = self.booking(way, run, waits)
        self.book.take(cell, a + t0, b + t0)
        return self.slot(way, t0, run, waits, share, kinds, **more)

    def turn(self, there, back, longest, wish, share, kinds):
        """A train that ends in the yard and goes back with its other end in front."""
        end = round(float(self.ways.metres[there][-1]) - 30, 1)
        home = self.search(back, longest, start=round(30 + longest, 1), standing=True)
        if not home:
            return None
        after = np.min([v for _, v, _ in home.values()], 0)
        found = self.search(there, longest, after=after, end=end)
        at = self.choose(found, wish, 1.0)
        if at is None:
            return None
        come, waits, go = self.follow(found, *at)
        waits, t0 = waits[:-1], at[1] * BIN
        h2 = min(home, key=lambda h: home[h][1][go % self.book.n])
        leave, w2, _ = self.follow(home, h2, go)
        t1 = go * BIN
        cell, a, b = self.booking(there, come, waits)
        stand = cell[b >= come.lasts(waits) + AFTER + PLAY - 1]
        c2, a2, b2 = self.booking(back, leave, w2)
        self.book.take(cell, a + t0, b + t0)
        self.book.take(stand, np.full(len(stand), t0 + come.lasts(waits)), np.full(len(stand), t1))
        self.book.take(c2, a2 + t1, b2 + t1)
        k = self.slot(there, t0, come, waits, share, kinds)
        self.slot(back, t1, leave, w2, share, kinds, after=k, days=int(t1 // DAY))
        return k

    # Amtrak keeps local time, so it runs an hour earlier in summer; and now and then the railroad changes its times.
    def passenger(self, stops):
        """City of New Orleans, both ways. Its booked times win; every other time it may keep is noted against the freight
        that would be in its way, and those trains do not run on such a date."""
        out = {}
        length = CITY_OF_NEW_ORLEANS + 4
        for number, way, arrive, leave in (("58", "amtrak<", 22 * 3600 + 25 * 60, 22 * 3600 + 45 * 60), ("59", "amtrak>", 6 * 3600 + 42 * 60, 6 * 3600 + 55 * 60)):
            run = self.run(way, length, (stops[way],), gain=0.3, brake=0.4)
            t0 = arrive - float(run.when(np.array([stops[way]]))[0])
            k = self.profiles_of(run)
            out[number] = dict(way=way, run=k, arrive=arrive, leave=leave, before=round(arrive - t0, 1), at=stops[way])
            cell, a, b = self.booking(way, run, (leave - arrive,))
            out[number]["_"] = cell, a + t0 + PLAY, b + t0 - PLAY
            self.book.take(cell, a + t0 + PLAY, b + t0 - PLAY)
        return out

    def profiles_of(self, run):
        knots = run.knots.tolist()
        if knots not in self.profiles:
            self.profiles.append(knots)
        return self.profiles.index(knots)

    def clashes(self, passenger):
        """Slots in the way of a passenger train that is so many minutes off its winter time."""
        out = {}
        for number, p in passenger.items():
            cell, a, b = p.pop("_")
            wanted = {}
            for k, s in enumerate(self.slots):
                run = next(r for key, r in self.runs.items() if key[0] == s["way"] and r.knots.tolist() == self.profiles[s["run"]])
                c, x, y = self.booking(s["way"], run, s["waits"])
                both, i, j = np.intersect1d(cell, c, return_indices=True)
                if not len(both):
                    continue
                # several bookings of one cell: take the widest
                lo = np.full(self.book.taken.shape[0], 1e9)
                hi = -lo
                np.minimum.at(lo, c, x + s["start"]), np.maximum.at(hi, c, y + s["start"])
                lp, hp = np.full(len(lo), 1e9), np.full(len(lo), -1e9)
                np.minimum.at(lp, cell, a), np.maximum.at(hp, cell, b)
                bad = []
                for m in range(-240, 241, 15):
                    d = m * 60
                    hit = False
                    for day in (-DAY, 0, DAY, 2 * DAY):
                        hit |= bool(((lp[both] + d + day < hi[both]) & (hp[both] + d + day > lo[both])).any())
                    if hit:
                        bad.append(m)
                if bad:
                    wanted[k] = bad
            out[number] = wanted
        return out

    def make(self, stops):
        passenger = self.passenger(stops)
        for way, t, share, longest, kinds in PINNED:
            m = self.ways.at(way, np.array(MIDDLE, float), 60)
            run = self.run(way, longest)
            k = self.through(way, t - float(run.when(np.array([m]))[0]), share, longest, kinds, calm=30.0, play=60)
            if k is None:
                self.lost += ["pinned"] * 20
        jobs = []
        for way, n, share, longest, kinds in THROUGH:
            n -= sum(way == p[0] for p in PINNED)
            off = self.rng.random()
            jobs += [("through", way, ((i + off + 0.5 * self.rng.random()) / n) * DAY, share, longest, kinds) for i in range(n)]
        for there, back, tracks, n, share, longest, kinds in TURNS:
            off = self.rng.random()
            for i in range(n):
                z = i % len(tracks)
                jobs.append(("turn", there % tracks[z], ((i + off + 0.5 * self.rng.random()) / n) * DAY, share, longest[z], kinds, back % tracks[z]))
        order = self.rng.permutation(len(jobs))
        # single track is scarce: what has to cross the Frisco Bridge or the riverfront chooses first
        order = sorted(order, key=lambda j: 0 if jobs[j][1].startswith(("bnsf", "cn-river")) else 1)
        for j in order:
            kind, way, wish, share, longest, kinds, *back = jobs[j]
            k = self.through(way, wish, share, longest, kinds) if kind == "through" else self.turn(way, back[0], longest, wish, share, kinds)
            if k is None:
                self.lost.append(way)
        return passenger


def best(tracks, ways, stops, tries=12):
    """Trains are given their places one after the other, so luck decides how many find one. Takes the best of a few
    attempts, then lets the trains that are there run on more dates, until each line has the number of the inventory."""
    blocks, runs, yard, found = Blocks(ways), {}, {}, []
    print("  blocks", blocks.count, flush=True)
    for seed in range(1916, 1916 + tries):
        m = Maker(tracks, ways, blocks, seed, runs, yard)
        passenger = m.make(stops)
        found.append((len(m.lost), sum(sum(s["waits"]) for s in m.slots), seed, m, passenger))
        print(f"  attempt {seed}: {len(m.slots)} slots, {len(m.lost)} without a place {sorted(m.lost)}, waiting {found[-1][1] / 60:.0f} minutes", flush=True)
        if not m.lost:
            break
    _, _, seed, m, passenger = min(found, key=lambda f: f[:3])
    for line, wanted in WANTED.items():
        own = [s for s in m.slots if s["way"].startswith(line)]
        first = [s for s in own if s.get("after", -1) < 0]
        sum_ = sum((m.slots[s["after"]] if s.get("after", -1) >= 0 else s)["share"] for s in own)
        for s in first:
            if s["share"] < 1:
                s["share"] = round(min(1.0, s["share"] * wanted / sum_), 3)
        print(f"  {line}: {len(own)} slots, {sum_:.1f} trains a day, wanted {wanted}, now {sum((m.slots[s['after']] if s.get('after', -1) >= 0 else s)['share'] for s in own):.1f}")
    return m, passenger, m.clashes(passenger)


def publish(path, ways, streets, slots, profiles, passenger, clashes, stations, diamonds):
    """The part that needs no drawing, bundled with the program: about what a printed timetable holds."""
    names = [n for n in ways.path if not n.startswith(("main", "madison", "riverfront", "barn"))]
    used = [n for n in names if any(s["way"] == n for s in slots) or n.startswith("amtrak")]
    index = {n: i for i, n in enumerate(used)}
    streets = [c for c in streets if any(n in index for n, _ in c["met"])]
    out = dict(
        note="Written by pipeline/rail_paths.py. Ways: name, metres. Runs: metres of the head and speed, evenly accelerated in between. Slots: a day in Central Standard Time.",
        ways=[[n, round(float(ways.metres[n][-1]), 1)] for n in used],
        crossings=[[*c["at"], c["street"], (1 if c["quiet"] else 0) + (2 if c["gates"] else 0) + (4 if c["lamps"] else 0), [x for n, m in c["met"] if n in index for x in (index[n], m)]] for c in streets],
        diamonds=[[*(round(float(v), 1) for v in d["at"]), [x for n, m in d["met"] if n in index for x in (index[n], m)]] for d in diamonds],
        places=stations,
        runs=[[x for k in r for x in k] for r in profiles],
        slots=[[index[s["way"]], s["start"], s["run"], s["waits"], s["share"], s["longest"], s["kinds"], s.get("after", -1), s.get("days", 0), s.get("play", PLAY)] for s in slots],
        amtrak={k: dict(p, way=index[p["way"]], clash=[[int(i), *b] for i, b in clashes[k].items()]) for k, p in passenger.items()},
    )
    path.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False).replace("],[", "],\n[") + "\n")
    print(f"{path.name}: {path.stat().st_size / 1e3:.1f} kB, {len(slots)} slots on {len(used)} ways, {len(out['crossings'])} crossings", flush=True)
    return streets
