"""Taxi routes between runways and stands at Memphis, for the simulated part of the replay.

The network is the published taxi lines (OpenStreetMap contributors, Overture Maps, ODbL) with stand links added by
hand reading. Aircraft report too rarely on the ground for a replay, so the way between the recorded runway and the
stand is computed here: shortest path, no sharp turns, turns and runway crossings cost extra.
"""

import heapq
from math import atan2, cos, exp, hypot, pi, sin

from air_places import MORE_LANES, MORE_STANDS, NOSE_OUT, painted

RUNWAY_COST = 500
TURN_COST = 45
SHARPEST = 1.95


def bearing(a, b):
    return atan2(b[0] - a[0], b[1] - a[1])


def between(a, b):
    return abs(atan2(sin(a - b), cos(a - b)))


def length(p):
    return sum(hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(p, p[1:]))


def reach(p, m):
    """The point m metres along a line, or its end."""
    s = 0
    for a, b in zip(p, p[1:]):
        d = hypot(b[0] - a[0], b[1] - a[1])
        if s + d >= m and d > 0:
            t = (m - s) / d
            return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        s += d
    return p[-1]


def beyond(p, h, m):
    return (p[0] + sin(h) * m, p[1] + cos(h) * m)


def rounded(p, r=28.0, step=4.0, soft=15.0):
    """Rounds the corners of a route, resamples it and softens kinks shorter than `soft`, keeping both ends where they are."""
    out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = hypot(b[0] - a[0], b[1] - a[1]), hypot(c[0] - b[0], c[1] - b[1])
        if u == 0 or v == 0:
            continue
        t = min(r, u / 2, v / 2)
        if between(bearing(a, b), bearing(b, c)) < 0.05:
            out.append(b)
            continue
        q0 = (b[0] + (a[0] - b[0]) * t / u, b[1] + (a[1] - b[1]) * t / u)
        q1 = (b[0] + (c[0] - b[0]) * t / v, b[1] + (c[1] - b[1]) * t / v)
        for k in range(7):
            w = k / 6
            out.append(tuple((1 - w) ** 2 * q0[i] + 2 * w * (1 - w) * b[i] + w * w * q1[i] for i in (0, 1)))
    out.append(p[-1])
    total = length(out)
    n = max(2, round(total / step))
    q, i, s = [], 1, 0.0
    for k in range(n + 1):
        want = total * k / n
        while True:
            d = hypot(out[i][0] - out[i - 1][0], out[i][1] - out[i - 1][1])
            if s + d >= want - 1e-6 or i == len(out) - 1:
                t = min(1.0, (want - s) / d) if d else 0.0
                q.append((out[i - 1][0] + t * (out[i][0] - out[i - 1][0]), out[i - 1][1] + t * (out[i][1] - out[i - 1][1])))
                break
            s += d
            i += 1
    m = len(q) - 1

    def at(j):
        if j < 0:
            e = q[min(m, -j)]
            return (2 * q[0][0] - e[0], 2 * q[0][1] - e[1])
        if j > m:
            e = q[max(0, 2 * m - j)]
            return (2 * q[m][0] - e[0], 2 * q[m][1] - e[1])
        return q[j]

    weights = [exp(-k * k * step * step / (2 * soft * soft)) for k in range(-10, 11)]
    whole = sum(weights)
    return [tuple(sum(w * at(j + k - 10)[i] for k, w in enumerate(weights)) / whole for i in (0, 1)) for j in range(m + 1)]


class Taxiways:
    def __init__(self, net, extra_stands=None):
        kinds = net["kinds"]
        self.rwy, self.stand_kind = kinds.index("rwy"), kinds.index("stand")
        nodes = net["nodes"]
        self.at = [painted((nodes[2 * i] / 10, nodes[2 * i + 1] / 10)) for i in range(len(nodes) // 2)]
        self.stands = dict(net["stands"])
        self.front = set(net["front_exit"]) | NOSE_OUT
        edges = [(a, b, k, [self.at[a], *(painted((e / 10, n / 10)) for e, n in zip(m[::2], m[1::2])), self.at[b]]) for a, b, k, m in net["edges"]]
        for chain in MORE_LANES:
            nodes = [self._node(edges, p, True) for p in chain]
            edges += [(a, b, kinds.index("lane"), [self.at[a], self.at[b]]) for a, b in zip(nodes, nodes[1:])]
        for name, (spot, *lane_ats) in (extra_stands or {}).items():
            self.at.append(tuple(spot))
            self.stands[name] = len(self.at) - 1
            for lane_at in lane_ats:
                node = self._node(edges, lane_at)
                edges.append((node, self.stands[name], self.stand_kind, [self.at[node], tuple(spot)]))
        self.edges = edges
        self.long = [length(e[3]) for e in edges]
        self.near = [[] for _ in self.at]
        for i, e in enumerate(edges):
            self.near[e[0]].append((i, 1))
            self.near[e[1]].append((i, -1))
        self.leaving = [(bearing(e[3][0], reach(e[3], 12)), bearing(e[3][-1], reach(e[3][::-1], 12))) for e in edges]
        self.on_runway = {n for e in edges if e[2] == self.rwy for n in e[:2]}
        self.runways = {k: dict(v, line=[c / 10 for c in v["line"]]) for k, v in net["runways"].items()}

    def _node(self, edges, p, new=False):
        """The point of the network nearest to `p`; a lane that passes close by, away from its ends, gets a new one there."""
        far = lambda q: hypot(q[0] - p[0], q[1] - p[1])
        paved = [k for k, e in enumerate(edges) if e[2] not in (self.rwy, self.stand_kind)]
        node = min(sorted({i for k in paved for i in edges[k][:2]}), key=lambda i: far(self.at[i]))
        if far(self.at[node]) < 12:
            return node
        best = None
        for k in paved:
            line = edges[k][3]
            for i, (a, b) in enumerate(zip(line, line[1:])):
                dx, dy = b[0] - a[0], b[1] - a[1]
                t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / max(dx * dx + dy * dy, 1e-9)))
                q = (a[0] + t * dx, a[1] + t * dy)
                if far(q) < 4 and (best is None or far(q) < best[0]):
                    best = (far(q), k, i, q)
        if best:
            _, k, i, q = best
            a, b, kind, line = edges[k]
            self.at.append(q)
            node = len(self.at) - 1
            edges[k] = (a, node, kind, [*line[: i + 1], q])
            edges.append((node, b, kind, [q, *line[i + 1:]]))
        elif new:
            self.at.append(tuple(p))
            node = len(self.at) - 1
        return node

    def _out(self, i, s):
        return self.leaving[i][0 if s > 0 else 1]

    def _in(self, i, s):
        return self.leaving[i][1 if s > 0 else 0] + pi

    def _end(self, i, s):
        return self.edges[i][1 if s > 0 else 0]

    def route(self, start, goal, h0=None, h1=None):
        best, queue = {}, []

        def turn(a, b):
            t = between(a, b)
            return float("inf") if t > SHARPEST else TURN_COST * t * t

        def push(cost, key, before):
            if cost < best.get(key, (1e9,))[0]:
                best[key] = (cost, before)
                heapq.heappush(queue, (cost, key))

        def usable(i):
            return self.edges[i][2] not in (self.rwy, self.stand_kind)

        for i, s in self.near[start]:
            if usable(i):
                push(self.long[i] + (0 if h0 is None else turn(h0, self._out(i, s))), (i, s), None)
        while queue:
            cost, key = heapq.heappop(queue)
            if cost > best[key][0]:
                continue
            i, s = key
            n = self._end(i, s)
            if n == goal:
                way = []
                while key:
                    way.append(key)
                    key = best[key][1]
                return way[::-1]
            crossing = RUNWAY_COST if n in self.on_runway else 0
            for j, t in self.near[n]:
                if j == i or not usable(j):
                    continue
                last = turn(self._in(j, t), h1) if h1 is not None and self._end(j, t) == goal else 0
                push(cost + self.long[j] + crossing + turn(self._in(i, s), self._out(j, t)) + last, (j, t), key)
        return None

    def _join(self, way):
        p = []
        for i, s in way:
            for q in self.edges[i][3][:: 1 if s > 0 else -1]:
                if not p or hypot(q[0] - p[-1][0], q[1] - p[-1][1]) > 0.05:
                    p.append(q)
        return p

    def _stand(self, name, which=0):
        """Place of a stand and the point where its line leaves the lane; the second one, if any, lies ahead of the nose."""
        n = self.stands[name]
        ties = [j for j, _ in self.near[n] if self.edges[j][2] == self.stand_kind]
        if which >= len(ties):
            return None
        e = self.edges[ties[which]]
        lane = e[1] if e[0] == n else e[0]
        return self.at[n], lane, self.at[lane]

    def heading(self, rwy):
        x0, y0, x1, y1 = self.runways[rwy]["line"]
        return bearing((x0, y0), (x1, y1))

    def exits(self, rwy):
        """Every way off a runway: node and metres from the landing threshold, nearest first."""
        w = self.runways[rwy]
        return sorted({(n, d) for n, d in w["joins"]} | {(n, d) for n, _, d in w["exits"]}, key=lambda e: e[1])

    def arrive(self, rwy, stand, node):
        """Legs from the runway exit `node` to a stand: [(points, +1 nose first or -1 pushed)], or None."""
        h = self.heading(rwy)
        spot, lane, lane_at = self._stand(stand)
        front = stand in self.front
        way = self.route(node, lane, h, None if front else bearing(lane_at, spot))
        if not way:
            return None
        reach, bends = self._room(stand)
        p = self._join(way)
        lead = beyond(p[0], h, -120)
        if front:
            q = beyond(lane_at, self._in(*way[-1]), reach)
            return [(rounded([lead, *p, q], **bends), 1), (rounded([q, lane_at, spot], **bends), -1)]
        return [(rounded([lead, *p, spot], **bends), 1)]

    def _room(self, stand):
        """How far past its line an aircraft is moved along the lane, and how round its ways are: Caravans turn in a few metres."""
        if stand in MORE_STANDS and MORE_STANDS[stand][0] == "C208":
            return 14, dict(r=14.0, soft=4.0)
        return (32 if "-" in stand or stand[0] in "MRUG" else 26), {}

    def _behind(self, node, i, s, reach):
        """The lane behind a stand's line as seen by an aircraft that will leave along edge `i`: its tail is pushed along it."""
        p, back = [self.at[node]], self._out(i, s) + pi
        while reach > 0.5:
            on = [(between(back, self._out(j, t)), j, t) for j, t in self.near[node] if j != i and self.edges[j][2] not in (self.rwy, self.stand_kind)]
            if not on or min(on)[0] > 0.9:
                return [*p, beyond(p[-1], back, reach)]
            _, i, s = min(on)
            for q in self.edges[i][3][::s][1:]:
                d = hypot(q[0] - p[-1][0], q[1] - p[-1][1])
                if d > reach:
                    return [*p, beyond(p[-1], bearing(p[-1], q), reach)]
                if d > 0.05:
                    p.append(q)
                    reach -= d
            node, back = self._end(i, s), self._in(i, s)
        return p

    def depart(self, stand, rwy):
        """Legs from a stand to the start of a runway: pushed back first unless the stand is left forwards."""
        w, h = self.runways[rwy], self.heading(rwy)
        spot, lane, lane_at = self._stand(stand)
        front = stand in self.front
        ahead = self._stand(stand, 1)
        if ahead:
            _, lane, lane_at = ahead
            front = True
        way = self.route(lane, w["entry"], bearing(spot, lane_at) if front else None, None)
        if not way:
            return None
        p = self._join(way)
        tail = [*p, beyond(p[-1], h, 60)]
        reach, bends = self._room(stand)
        if front:
            return [(rounded([spot, *tail], **bends), 1)]
        back = self._behind(lane, *way[0], reach)
        return [(rounded([spot, *back], **bends), -1), (rounded([*back[:0:-1], *tail], **bends), 1)]
