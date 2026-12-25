"""Writes the fitted trips of traffic_routes.py for src/workers/traffic.core.ts."""
import numpy as np

import traffic_buses
import traffic_rides
import traffic_routes
from traffic_net import CLASSES, write_columns

ARENA = np.array([592.0, -560.0])  # FedExForum
BEALE = np.array([430.0, -470.0])  # Beale Street between Second and Fourth
RIVERSIDE, BEALE_STREET, SOUTH_MAIN = 1, 2, 4


def shut(G):
    """Which closures cut a lane: bits per lane."""
    N = G.N
    names = np.array(N.names)[N.name[N.street]]
    xy = G.xy[: N.lanes]
    bits = np.zeros(G.n, int)
    m = (names == "Riverside Drive") & (xy[:, 1] < -150) & (xy[:, 1] > -1750)
    bits[: N.lanes][m] |= RIVERSIDE
    m = (names == "Beale Street") & (xy[:, 0] > 310) & (xy[:, 0] < 800)
    bits[: N.lanes][m] |= BEALE_STREET
    m = (names == "South Main Street") & (xy[:, 1] < -1500) & (xy[:, 1] > -2150)
    bits[: N.lanes][m] |= SOUTH_MAIN
    for b, n in ((RIVERSIDE, "Riverside"), (BEALE_STREET, "Beale"), (SOUTH_MAIN, "South Main")):
        print(n, int((bits & b > 0).sum()), "lanes")
    return bits


def routes(path):
    G = traffic_routes.graph()
    N = G.N
    trips, x, _ = traffic_routes.best(G)
    # Where a carriage waits for guests nobody else gets by: those few trips are left out
    rides = traffic_rides.ways(G)
    stands = [t[i["first"]] for t, i in rides]
    blocked = np.array([np.isin(t, stands).any() for t in trips])
    print(int(blocked.sum()), "trips with", round(float(x[blocked].sum())), "vehicles a day left out for the stands of the carriages")
    trips, x = [t for t, b in zip(trips, blocked) if not b], x[~blocked]
    order = np.argsort([t[0] for t in trips], kind="stable")  # neighbours in the file share their beginnings
    trips, x = [trips[i] for i in order], x[order]
    # Ways of the buses come last; nobody else takes them, so they weigh nothing
    cars = len(trips)
    buses = traffic_buses.lines(G)
    trips += [np.array(t) for t, *_ in buses]
    # So do those of carriages and pedicabs, which begin and end downtown
    first_ride = len(trips)
    trips += [np.array(t) for t, _ in rides]
    # Turns that our network does not have, but the timetable does
    own = traffic_buses.curves(G)
    x = np.r_[x, np.zeros(len(trips) - cars)]
    cut = shut(G)
    fast = np.isin(G.cls, [CLASSES.index("motorway"), CLASSES.index("motorway_link")])
    steps, first, count, toward, kind, bridge, closed, su, comb, come, go, ends = ([] for _ in range(12))
    for t in trips:
        t = np.array(t)
        for a, b in zip(t[:-1], t[1:]):
            out = np.flatnonzero(G.b[G.first[a] : G.first[a + 1]] == b)
            steps.append(out[0] if len(out) else G.first[a + 1] - G.first[a] + [q for p, q in own if p == a].index(b))
        first.append(t[0])
        count.append(len(t) - 1)
        L = G.length[t]
        d0, d1 = (np.hypot(*(G.xy[i] - traffic_routes.MIDDLE)) for i in (t[0], t[-1]))
        gate0, gate1 = G.enter[t[0]], G.leave[t[-1]]
        toward.append(1 if gate0 and not gate1 or (gate0 == gate1 and d1 < d0 * 0.6) else 2 if gate1 and not gate0 or (gate0 == gate1 and d0 < d1 * 0.6) else 0)
        kind.append(int((L * fast[t]).sum() > 0.5 * L.sum()))
        b = G.bridge[t]
        k = 0
        for j in (1, 2):
            on = t[b == j]
            if len(on) and G.length[on].sum() > 700:
                e = G.parts[on[0] - N.lanes][3]
                k = 2 * j - 1 + int(e[-1][0] < e[0][0])  # 1 I-40 east, 2 I-40 west, 3 I-55 east, 4 I-55 west
        bridge.append(k)
        closed.append(np.bitwise_or.reduce(cut[t]))
        su.append(np.average(G.su[t], weights=L))
        comb.append(np.average(G.comb[t], weights=L))
        near = lambda i, c, r: float(np.exp(-((np.hypot(*(G.xy[i] - c)) / r) ** 2)))
        come.append(near(t[-1], ARENA, 430) if not gate1 else 0)
        go.append(near(t[0], ARENA, 430) if not gate0 else 0)
        ends.append(int(gate0) + 2 * int(gate1))
    ends[cars:first_ride] = [e for *_, e in buses]
    ends[first_ride:] = [0] * len(rides)
    share = lambda v: np.clip(np.round(np.array(v) * np.sqrt(x) / max(np.max(np.array(v) * np.sqrt(x)), 1e-9) * 255), 0, 255)
    parts = np.array([(i, a, b) for i, a, b, _ in G.parts], float)
    n = N.lanes
    joins = np.array([(a if k == 0 else n + a, c if m == 0 else n + c) for k, a, m, c in G.joins] + own)
    order = np.argsort(joins[:, 0], kind="stable")
    joins = joins[order]
    write_columns(path, dict(network=N.fingerprint(), core=traffic_routes.CORE, lanes=n, buses=cars, rides=[dict(route=first_ride + k, **i) for k, (_, i) in enumerate(rides)]), [
        ("piece.lane", parts[:, 0], 1), ("piece.from", parts[:, 1], 0.1), ("piece.to", parts[:, 2], 0.1),
        ("join.a", joins[:, 0], 1), ("join.b", joins[:, 1], 1),
        ("route.first", first, 1), ("route.steps", count, 1), ("route.weight", x, 0.1), ("route.toward", toward, 1), ("route.kind", kind, 1),
        ("route.bridge", bridge, 1), ("route.closed", closed, 1), ("route.su", np.clip(np.array(su) * 500, 0, 255), 1), ("route.comb", np.clip(np.array(comb) * 500, 0, 255), 1),
        ("route.come", share(come), 1), ("route.go", share(go), 1), ("route.ends", ends, 1), ("step", steps, 1),
    ])
    print(cars, "routes of cars,", len(buses), "of buses,", len(rides), "of carriages and pedicabs,", len(steps), "steps; over the bridges", np.bincount(bridge, x).round())
    print("riverside", x[np.array(closed) & 1 > 0].sum().round(), "beale", x[np.array(closed) & 2 > 0].sum().round(), "arena", (np.array(come) > 0.05).sum(), (np.array(go) > 0.05).sum())
