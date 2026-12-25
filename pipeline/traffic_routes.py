"""Trips through downtown: a few thousand ways to drive from somewhere to somewhere, weighted until the streets are as full
as the counts say.

Where people start and end is not known. What is known is how many vehicles pass on each main road. So plausible shortest
ways are drawn between the edges of the area, its small streets and its car parks, and their weights are fitted to the
counts (iterative proportional fitting). The trips are therefore reconstructed, the totals on the streets are measured.
"""
import functools
import hashlib
import pickle

import numpy as np
from scipy.sparse import csr_matrix, vstack
from scipy.sparse.csgraph import dijkstra

import traffic_bridges
import traffic_flows
from common import RAW
from traffic_net import BACK, CLASSES, LEFT, MPH, ON, RIGHT, SIGNAL, STOP, YIELD, net

# The part of the city where every car is simulated from start to end, metres east and north
CORE = (-3300.0, -4350.0, 2650.0, 3200.0)
MIDDLE = np.array([350.0, -300.0])  # Main Street and Union Avenue, more or less
LONGEST = 600.0  # seconds a trip may take without traffic
PLACES = dict(service=1.0, parking_aisle=2.2, driveway=0.8, alley=0.35, residential=0.30, unclassified=0.5, tertiary=0.12, secondary=0.06)
RNG = np.random.default_rng(38103)
WORK = RAW / "work" / "traffic_routes.pkl"


class Graph:
    """Lanes of the core and the bridges with everything a trip needs to know about them."""

    def __init__(self):
        N, F = net(), traffic_flows.streets()
        self.N, self.F = N, F
        parts, joins = traffic_bridges.pieces()
        self.parts, self.joins = parts, joins
        cross = traffic_bridges.crossings()
        n, m = N.lanes, len(parts)
        self.n = n + m
        node = lambda kind, i: i if kind == 0 else n + i
        self.a = np.r_[N.frm, [node(k, x) for k, x, _, _ in joins]].astype(int)
        self.b = np.r_[N.to, [node(k, x) for _, _, k, x in joins]].astype(int)
        self.turn = np.r_[N.turn, np.full(len(joins), ON)]
        order = np.argsort(self.a, kind="stable")  # links of the network keep their order and come before the added ones
        self.a, self.b, self.turn = self.a[order], self.b[order], self.turn[order]
        self.first = np.searchsorted(self.a, np.arange(self.n + 1))
        mid, _ = N.at(N.street, 0.5)
        self.xy = np.vstack([mid[:, :2], [p[len(p) // 2][:2] for _, _, _, p in parts]])
        c = CORE
        self.core = np.r_[(N.kind == 0) & (mid[:, 0] > c[0]) & (mid[:, 1] > c[1]) & (mid[:, 0] < c[2]) & (mid[:, 1] < c[3]) & (N.cls[N.street] != CLASSES.index("pedestrian")), np.ones(m, bool)]
        self.length = np.r_[N.lane_length, [b - a for _, a, b, _ in parts]]
        self.speed = np.r_[N.mph[N.street], [cross[i]["mph"] for i, _, _, _ in parts]] * MPH
        self.cls = np.r_[N.cls[N.street], np.full(m, CLASSES.index("motorway"))]
        self.bridge = np.r_[np.zeros(n, int), [1 if cross[i]["road"] == "I-40" else 2 for i, _, _, _ in parts]]
        control = np.r_[N.control, np.zeros(m, int)]
        wait = np.zeros(self.n)
        wait[control == SIGNAL], wait[control == STOP], wait[control == YIELD] = 16, 6, 2
        self.time = self.length / np.maximum(self.speed * 0.92, 2) + wait
        # Vehicles a day per lane and the group of lanes a count speaks about: one street in one direction
        g = N.street * 2 + N.back
        g = np.r_[g, 2 * N.streets + np.arange(m)]
        lanes = np.bincount(g[self.core], minlength=2 * N.streets + m)
        per = np.zeros(2 * N.streets + m)
        per[: 2 * N.streets : 2] = per[1 : 2 * N.streets : 2] = F["per"]
        # The boards over the bridges, 2026: 44,000 and 47,000 vehicles a day
        ways = {i: 0 for i in range(len(cross))}
        for j, (i, a, b, _) in enumerate(parts):
            r, k = cross[i]["road"], cross[i]["kind"]
            through = r == "I-55" or k == "through"
            per[2 * N.streets + j] = (47000 / 4 if r == "I-55" else 44000 / 6) if through else 0
            ways[i] = ways[i] + 1
        self.group, self.lanes_in_group, self.per = g, np.maximum(lanes, 1), per
        self.lane_flow = per[g] / self.lanes_in_group[g]
        sure = np.zeros(len(per))
        sure[: 2 * N.streets : 2] = sure[1 : 2 * N.streets : 2] = np.where(F["counted"], 1.0, np.where(F["matched"], 0.35, 0.08))
        sure[2 * N.streets :] = np.where(per[2 * N.streets :] > 0, 1.5, 0)
        self.sure = sure
        self.su = np.r_[F["su"][N.street], np.full(m, 0.03)]
        self.comb = np.r_[F["comb"][N.street], [0.21 if b == 1 else 0.32 for b in self.bridge[n:]]]
        ok = self.core[self.a] & self.core[self.b] & (self.turn != BACK)
        self.link = np.flatnonzero(ok)
        slow = np.where(self.turn == LEFT, 7.0, np.where(self.turn == RIGHT, 3.0, 0.3))
        self.slow = slow
        outside = ~self.core
        self.enter = np.zeros(self.n, bool)
        self.enter[self.b[outside[self.a] & self.core[self.b]]] = True
        self.leave = np.zeros(self.n, bool)
        self.leave[self.a[self.core[self.a] & outside[self.b]]] = True

    def matrix(self, factor, reverse=False):
        a, b = self.a[self.link], self.b[self.link]
        w = self.time[b] * factor[b] + self.slow[self.link]
        # Of several links between the same lanes the first counts
        key = a * self.n + b
        _, k = np.unique(key, return_index=True)
        m = csr_matrix((w[k], (a[k], b[k])), shape=(self.n, self.n))
        return m.T.tocsr() if reverse else m


@functools.lru_cache(1)
def graph():
    return Graph()


def follow(pred, end):
    """Nodes from the root of a tree to `end`."""
    out = [end]
    while pred[out[-1]] >= 0:
        out.append(pred[out[-1]])
    return out[::-1]


def places(G):
    """Lanes where a trip may start or end inside the area, with how much they attract."""
    w = np.zeros(G.n)
    for name, v in PLACES.items():
        m = G.core & (G.cls == CLASSES.index(name)) & (np.arange(G.n) < G.N.lanes)
        w[m] = v * np.clip(G.length[m], 8, 160) / 60
    # Downtown and the hospitals attract more than the quiet blocks around them
    d = np.hypot(*(G.xy - MIDDLE).T)
    med = np.hypot(*(G.xy - np.array([2000.0, -520.0])).T)
    return w * (0.35 + 1.6 * np.exp(-((d / 1100) ** 2)) + 1.1 * np.exp(-((med / 700) ** 2)))


def draw(G, count=16000):
    """Candidate trips as lists of lanes."""
    attract = places(G)
    gates_in, gates_out = np.flatnonzero(G.enter), np.flatnonzero(G.leave)
    print(len(gates_in), "lanes lead in,", len(gates_out), "lead out", flush=True)
    goal = np.zeros(G.n)
    goal[gates_out] = G.lane_flow[gates_out]
    fast = np.isin(G.cls, [CLASSES.index("motorway"), CLASSES.index("motorway_link")])
    scale = goal.sum() / attract.sum()
    trips, seen = [], set()
    used = np.zeros(len(G.per))

    def keep(path):
        if len(path) < 3 or len(set(path)) < len(path):
            return False
        path = tuple(int(x) for x in path)
        if path in seen:
            return False
        streets = [G.group[x] >> 1 for x in path if x < G.N.lanes]
        if len(streets) > len({*streets}) + 1:  # driving a block up and down again
            return False
        seen.add(path)
        trips.append(path)
        return True

    # Trips from the edges and from places inside to everywhere
    rounds = 5
    for r in range(rounds):
        noise = np.exp(RNG.normal(0, 0.22, G.n))
        M = G.matrix(noise)
        w = np.r_[G.lane_flow[gates_in], np.zeros(0)]
        inside = RNG.choice(G.n, 420, replace=False, p=attract / attract.sum())
        roots = np.r_[gates_in, inside]
        for part in np.array_split(roots, max(len(roots) // 60, 1)):
            dist, pred = dijkstra(M, indices=part, return_predecessors=True, limit=LONGEST)
            for k, o in enumerate(part):
                t = dist[k]
                gate = G.enter[o]
                near = np.exp(-t / 260.0)
                p = goal * (near if not gate else np.where(fast[o] & fast, 1.0, near)) + attract * scale * 1.4 * near
                p[~np.isfinite(t) | (t < 50)] = 0
                if p.sum() <= 0:
                    continue
                n = int(np.clip(1.2 + (G.lane_flow[o] / 700 if gate else 2.2), 1, 14))
                for e in RNG.choice(G.n, n, p=p / p.sum()):
                    keep(follow(pred[k], e))
        print("round", r, len(trips), "trips", flush=True)
    # Streets that carry more than the trips so far get their own: the shortest ways that lead through them
    for r in range(6):
        used[:] = 0
        for t in trips:
            np.add.at(used, G.group[list(t)], 1)
        want = np.zeros(G.n)
        m = G.core & (np.arange(G.n) < G.N.lanes)
        need = np.clip(G.per[G.group] / 260, 0, 26) * np.where(G.sure[G.group] > 0.3, 1, 0.12)
        want[m] = np.maximum(need[m] - used[G.group[m]], 0) * np.clip(G.length[m], 10, 200)
        if want.sum() <= 0 or len(trips) > count:
            break
        noise = np.exp(RNG.normal(0, 0.2, G.n))
        M, B = G.matrix(noise), G.matrix(noise, reverse=True)
        via = RNG.choice(G.n, min(700, int((want > 0).sum())), replace=False, p=want / want.sum())
        for part in np.array_split(via, max(len(via) // 60, 1)):
            d1, p1 = dijkstra(M, indices=part, return_predecessors=True, limit=LONGEST * 0.7)
            d0, p0 = dijkstra(B, indices=part, return_predecessors=True, limit=LONGEST * 0.7)
            src = np.zeros(G.n)
            src[gates_in] = G.lane_flow[gates_in]
            for k, l in enumerate(part):
                a = (src + attract * scale) * np.exp(-d0[k] / 240) * np.isfinite(d0[k])
                b = (goal + attract * scale) * np.exp(-d1[k] / 240) * np.isfinite(d1[k])
                if a.sum() <= 0 or b.sum() <= 0:
                    continue
                for _ in range(4):
                    o, e = RNG.choice(G.n, p=a / a.sum()), RNG.choice(G.n, p=b / b.sum())
                    whole = follow(p0[k], o)[::-1] + follow(p1[k], e)[1:]
                    metres = G.length[whole].sum()
                    if metres > 350 and np.hypot(*(G.xy[o] - G.xy[e])) > 0.42 * metres:
                        keep(whole)
        print("through thin streets", r, len(trips), "trips", flush=True)
    return trips


def fit(G, trips, rounds=160):
    """Vehicles a day on every trip so that the streets carry what was counted, spread evenly over parallel lanes."""
    size = [len(np.unique(G.group[list(t)])) for t in trips]
    rows = np.concatenate([np.unique(G.group[list(t)]) for t in trips])
    A = csr_matrix((np.ones(len(rows)), (rows, np.repeat(np.arange(len(trips)), size))), shape=(len(G.per), len(trips)))
    steps = np.concatenate([np.asarray(t) for t in trips])
    B = csr_matrix((np.ones(len(steps)), (steps, np.repeat(np.arange(len(trips)), [len(t) for t in trips]))), shape=(G.n, len(trips)))
    several = (G.lanes_in_group[G.group] > 1) & G.core
    target = np.r_[G.per, np.where(several, G.lane_flow, 0)]
    sure = np.r_[G.sure, np.where(several, 0.10, 0)] * (target > 0)
    whole = vstack([A, B]).tocsr()
    x = np.full(len(trips), 20.0)
    At = whole.T.tocsr()
    norm = np.maximum(At @ sure, 1e-6)
    for _ in range(rounds):
        load = whole @ x
        pull = np.where((target > 0) & (load > 0), np.log(np.maximum(target, 1) / np.maximum(load, 1e-3)), 0)
        pull = np.clip(pull, -1.5, 1.5)
        x *= np.exp(0.7 * (At @ (sure * pull)) / norm)
        x = np.clip(x, 0.05, 30000)
    G.on_lane = B @ x
    return x, A


def report(G, trips, x, A):
    load = A @ x
    N = G.N
    m = (G.per > 0) & (G.sure >= 1)
    m &= np.bincount(G.group[G.core], minlength=len(G.per)) > 0
    q, t = load[m], G.per[m]
    print(f"{len(trips)} trips, {x.sum():.0f} vehicles a day; counted streets: loaded {np.mean(q > 0):.3f}, median ratio {np.median(q / t):.2f}, within 30% {np.mean(np.abs(np.log(np.maximum(q, 1) / t)) < 0.3):.2f}, r {np.corrcoef(q, t)[0, 1]:.3f}")
    seconds = np.array([G.time[list(t)].sum() for t in trips])
    print(f"trip: {np.average(seconds, weights=x):.0f} s, {np.average([G.length[list(t)].sum() for t in trips], weights=x):.0f} m, {np.average([len(t) for t in trips], weights=x):.1f} lanes; on the move at 16 h about {(x * seconds).sum() * 0.0882 / 3600:.0f}")
    m = (G.lanes_in_group[G.group] > 1) & G.core & (G.lane_flow > 1500)
    share = G.on_lane[m] / np.maximum(load[G.group[m]] / G.lanes_in_group[G.group[m]], 1)
    print("share of a lane among its neighbours, 10th to 90th percentile:", np.round(np.percentile(share, [10, 25, 50, 75, 90]), 2))
    return load


def best(G):
    """Draws, fits, drops what hardly anybody drives and fits again. Takes a quarter of an hour, so the answer is kept."""
    key = (G.N.fingerprint(), hashlib.sha256(np.round(G.per, 2).tobytes()).hexdigest()[:12], CORE)
    if WORK.exists():
        old = pickle.loads(WORK.read_bytes())
        if old[0] == key:
            return old[1]
    trips = draw(G)
    x, A = fit(G, trips)
    report(G, trips, x, A)
    for least in (1.5, 3.0):
        keep = np.flatnonzero(x > least)
        trips = [trips[i] for i in keep]
        x, A = fit(G, trips)
        report(G, trips, x, A)
    WORK.parent.mkdir(exist_ok=True)
    WORK.write_bytes(pickle.dumps((key, (trips, x, A))))
    return trips, x, A


if __name__ == "__main__":
    G = graph()
    print(G.core.sum(), "lanes in the core,", len(G.link), "links")
    trips, x, A = best(G)
