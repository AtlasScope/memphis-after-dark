"""Ways of the horse carriages and pedicabs that take visitors around downtown.

No count knows them. That carriages wait near the Peabody and Beale Street and pass Cotton Row, Court Square and Main Street is
what tour listings say; the exact corners and streets are ours. Each of them drives the same round again and again and waits at
its stand in between, always over the change of the half hours of the simulation (src/workers/traffic.rides.ts), so that
nobody ever sees one jump.
"""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra

from traffic_net import CLASSES

# Street, a point near the lane, and which way it leads. A star marks the stand
STABLE = [("North Main Street", 940, 890, (0, -1)), ("North Main Street", 940, 890, (0, 1))]  # below the motorway
ALLEY = [("Barboro Alley", 590, -279, (-1, 0)), ("Barboro Alley", 590, -279, (-1, 0))]
RIDES = [
    dict(kind="carriage", home=STABLE, turn=[
        ("Gayoso Avenue*", 640, -361, (1, 0)), ("South 2nd Street", 597, -540, (0, -1)), ("Beale Street", 430, -508, (-1, 0)), ("South Front Street", 390, -385, (0, 1)),
        ("Jefferson Avenue", 700, 252, (1, 0)), ("North 2nd Street", 797, 70, (0, -1)), ("South 2nd Street", 740, -105, (0, -1)), ("Union Avenue", 580, -197, (-1, 0)), ("South Front Street", 446, -215, (0, -1)),
    ]),
    dict(kind="carriage", home=STABLE, turn=[
        ("Court Avenue*", 895, 66, (1, 0)), ("Jefferson Avenue", 860, 200, (-1, 0)), ("South Front Street", 527, 30, (0, -1)), ("Union Avenue", 580, -205, (1, 0)), ("South B. B. King Boulevard", 860, -125, (0, 1)),
    ]),
    dict(kind="pedicab", home=ALLEY, turn=[
        ("Lieutenant George W. Lee Avenue*", 775, -661, (1, 0)), ("Peabody Place", 770, -518, (-1, 0)), ("Union Avenue", 580, -197, (-1, 0)), ("Riverside Drive", 280, -240, (0, -1)), ("Beale Street", 282, -459, (1, 0)),
        ("South Main Street", 430, -600, (0, -1)), ("South Main Street", 285, -845, (0, -1)), ("South B. B. King Boulevard", 713, -680, (0, 1)),
    ]),
    dict(kind="pedicab", home=ALLEY, turn=[
        ("*", 299, -403, (0, -1)), ("South 2nd Street", 597, -540, (0, -1)), ("South B. B. King Boulevard", 668, -768, (0, 1)), ("South B. B. King Boulevard", 800, -300, (0, 1)), ("Jefferson Avenue", 860, 200, (-1, 0)),
        ("North 2nd Street", 797, 70, (0, -1)), ("Monroe Avenue", 640, -96, (-1, 0)), ("Riverside Drive", 280, -240, (0, -1)),
    ]),
]
ROUNDS = dict(carriage=(7, 13), pedicab=(8, 15))  # on a quiet and on a busy day


class Finder:
    def __init__(self, G):
        self.G, N = G, G.N
        self.named = np.array([N.names[k] if k < len(N.names) else "" for k in N.name[N.street]], object)
        _, d = N.at(N.street, 0.5)
        self.dir = d * np.where(N.back, -1, 1)[:, None]
        a, b = G.a[G.link], G.b[G.link]
        # Slow ones keep to the right and out of the big streets
        o = N.c["lane.middle"]
        side = np.where(N.back, -o, o)
        most = np.full(2 * N.streets, -99.0)
        np.maximum.at(most, G.group[: N.lanes], side)
        left = np.r_[(most[G.group[: N.lanes]] - side) / 3.3, np.zeros(G.n - N.lanes)]
        w = G.length[b] * (1 + 0.45 * left[b]) + 25 * (G.turn[G.link] == 1) + 4000 * np.isin(G.cls[b], [CLASSES.index(c) for c in ("motorway", "motorway_link", "trunk")]) + 0.02 * G.lane_flow[b]
        w += 150 * np.isin(G.cls[b], [CLASSES.index(c) for c in ("service", "parking_aisle", "driveway", "alley")])
        key = a.astype(np.int64) * G.n + b
        _, k = np.unique(key, return_index=True)
        self.cost, self.a, self.b, self.left = np.maximum(w[k], 0.1), a[k], b[k], left
        self.keep([])

    def keep(self, lanes):
        """Keeps ways out of these lanes if there is another way."""
        n = self.G.n
        self.graph = csr_matrix((self.cost + 5000.0 * np.isin(self.b, lanes), (self.a, self.b)), shape=(n, n))

    def lanes(self, name, x, y, to):
        """The lanes side by side at a place: which of them is the right one depends on where the way goes next."""
        G, n = self.G, self.G.N.lanes
        i = np.flatnonzero((self.named == name.rstrip("*")) & G.core[:n] & (self.dir @ np.array(to, float) > 0.5))
        assert len(i), f"no lane of {name} near {x}, {y}"
        d = np.hypot(G.xy[i, 0] - x, G.xy[i, 1] - y)
        assert d.min() < 90, f"{name} is {d.min():.0f} m from {x}, {y}"
        street = G.group[i[np.argmin(d)]]
        same = i[G.group[i] == street]
        return [int(k) for k in same[np.argsort(self.left[same])]]

    def way(self, places):
        """Lanes through all places, one after the other, without the first. Each place is a list of lanes to choose from."""
        cost, legs = {a: 0.0 for a in places[0]}, []
        for goal in places[1:]:
            now, how = {}, {}
            for a, c in cost.items():
                dist, pred = dijkstra(self.graph, indices=a, return_predecessors=True)
                for b in goal:
                    if np.isfinite(dist[b]) and c + dist[b] < now.get(b, np.inf):
                        now[b], how[b] = c + dist[b], (a, pred)
            assert now, f"no way to {self.G.xy[goal[0]]}"
            cost = now
            legs.append(how)
        at, out = min(cost, key=cost.get), []
        for how in reversed(legs):
            a, pred = how[at]
            while at != a:
                out.append(at)
                at = int(pred[at])
        return out[::-1]


def ways(G):
    """[(lanes, dict(kind, rounds, stand: metres on its lane, first: place of the stand in the way, each: lanes of a round))]"""
    F, out = Finder(G), []
    # Nobody drives where somebody else waits
    F.keep([F.lanes(*r["turn"][0])[0] for r in RIDES])
    for r in RIDES:
        begin, end = (F.lanes(*p)[:1] for p in r["home"])
        turn = [F.lanes(*p) for p in r["turn"]]
        stand = turn[0][0]
        round_ = F.way([[stand], *turn[1:], [stand]])
        there, back = [*begin, *F.way([begin, [stand]])], F.way([[stand], end])
        at = float(max(G.length[stand] - 9, 0.5 * G.length[stand]))
        print(r["kind"], "round", round(float(G.length[round_].sum())), "m,", len(round_), "lanes; way there", round(float(G.length[there].sum())), "m; stand", G.xy[stand].round(), "with", round(float(G.lane_flow[stand])), "vehicles a day")
        for n in ROUNDS[r["kind"]]:
            lanes = [*there, *(round_ * n), *back]
            assert all(lanes[len(there) - 1 + k * len(round_)] == stand for k in range(n + 1))
            out.append((lanes, dict(kind=r["kind"], rounds=n, stand=round(at, 1), first=len(there) - 1, each=len(round_))))
    return out


if __name__ == "__main__":
    import traffic_routes

    G = traffic_routes.graph()
    for lanes, info in ways(G)[::2]:
        names = [G.N.names[G.N.name[G.N.street[l]]] for l in lanes[info["first"] : info["first"] + info["each"] + 1]]
        print(info["kind"], [n for i, n in enumerate(names) if i == 0 or names[i - 1] != n])
