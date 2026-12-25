"""Even grades. The ground under a street sometimes jumps: at an abutment the raster falls into the gap that the
bridge spans, and in an underpass it still holds the railway bank above. Such places are passed at a grade that
cars can climb, with the smallest possible change to the surveyed heights (least absolute change, so a narrow
bank is cut through and a narrow gap is filled, and everything else stays exactly where the survey has it)."""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix, hstack, identity, vstack
from scipy.sparse.csgraph import connected_components, dijkstra

# Steepest believable grade. The streets down the bluff reach about 0.12.
STEEP = {"motorway": 0.065, "motorway_link": 0.085, "trunk": 0.075, "trunk_link": 0.09, "primary": 0.11, "service": 0.17, "driveway": 0.19, "alley": 0.19, "parking_aisle": 0.17}
REACH = 90.0  # metres around a jump within which heights may move


def passable(E):
    """Levels e["st"][:, 1] of all streets E (and e["dh"] of raised ones). Returns the number of places treated."""
    at, h, w = {}, [], []
    seat = {}  # street: index of every station
    shut = {n for e in E.values() if e["level"] < 0 for n in (e["a"], e["b"])}
    deck = {n for e in E.values() if e["level"] > 0 for n in (e["a"], e["b"])}
    for i, e in E.items():
        t, z = e["st"][:, 0], e["st"][:, 1]
        cut = e.get("trimmed", (False, False))
        k = np.arange(len(h), len(h) + len(t))
        step = np.gradient(t) if len(t) > 2 else np.full(len(t), t[-1] / 2)
        trust = np.full(len(t), 0.02 if e["level"] < 0 else 1.0)
        if e["level"] == 0:
            for n, d in ((e["a"], t), (e["b"], t[-1] - t)):
                if n in shut:
                    trust = np.minimum(trust, np.where(d < 14, 0.05, 1))
                elif n in deck:
                    trust = np.minimum(trust, np.where(d < 14, 0.3, 1))
        h += list(z)
        w += list(trust * step)
        for j, n in ((0, e["a"]), (-1, e["b"])):
            if cut[0 if j == 0 else 1]:
                continue
            if n in at:
                k[j] = at[n]
            else:
                at[n] = k[j]
        seat[i] = k
    h, w = np.array(h), np.array(w)
    u = np.concatenate([k[:-1] for k in seat.values()])
    v = np.concatenate([k[1:] for k in seat.values()])
    d = np.concatenate([np.maximum(np.diff(E[i]["st"][:, 0]), 0.1) for i in seat])
    most = np.concatenate([np.full(len(k) - 1, STEEP.get(E[i]["cls"], 0.14)) for i, k in seat.items()]) * d
    bad = np.abs(h[u] - h[v]) > most + 0.05
    if not bad.any():
        return 0
    n = len(h)
    way = csr_matrix((np.r_[d, d], (np.r_[u, v], np.r_[v, u])), shape=(n, n))
    far = dijkstra(way, directed=False, indices=np.unique(np.r_[u[bad], v[bad]]), limit=REACH, min_only=True)
    free = far < REACH
    k = free[u] & free[v]
    count, part = connected_components(csr_matrix((np.ones(k.sum()), (u[k], v[k])), shape=(n, n)), directed=False)
    z = h.copy()
    live = free[u] | free[v]
    group = np.where(free[u], part[u], part[v])[live]
    order = np.argsort(group, kind="stable")
    rows = np.flatnonzero(live)[order]
    done = 0
    for r in np.split(rows, np.flatnonzero(np.diff(group[order])) + 1):
        done += solve(z, h, w, u[r], v[r], most[r], free)
    for i, e in E.items():
        move = z[seat[i]] - e["st"][:, 1]
        if np.abs(move).max() < 1e-6:
            continue
        if e.get("dh") is not None:
            e["dh"][:, 1] += np.interp(e["dh"][:, 0], e["st"][:, 0], move)
        e["st"][:, 1] += move
        e["moved"] = move
    return done


def solve(z, h, w, u, v, most, free):
    """One place: the heights with the least change that keep all grades. Neighbours outside stay as they are."""
    ids = np.unique(np.r_[u, v])
    a, b = np.searchsorted(ids, u), np.searchsorted(ids, v)
    n, m = len(ids), len(u)
    r = np.arange(m)
    D = csr_matrix((np.r_[np.ones(m), -np.ones(m)], (np.r_[r, r], np.r_[a, b])), shape=(m, n))
    I, J, O, N = identity(n), identity(m), csr_matrix((m, n)), csr_matrix((n, m))
    # unknown: heights, their changes, and slack where even the neighbours leave no way
    A = vstack([hstack([D, O, -J]), hstack([-D, O, -J]), hstack([I, -I, N]), hstack([-I, -I, N])]).tocsr()
    y = np.r_[most, most, h[ids], -h[ids]]
    c = np.r_[np.zeros(n), np.maximum(w[ids], 0.01), np.full(m, 400.0)]
    held = ~free[ids]
    low, high = np.where(held, h[ids], -np.inf), np.where(held, h[ids], np.inf)
    s = linprog(c, A_ub=A, b_ub=y, bounds=np.column_stack([np.r_[low, np.zeros(n + m)], np.r_[high, np.full(n + m, np.inf)]]), method="highs")
    if s.status != 0:
        return 0
    z[ids[~held]] = s.x[:n][~held]
    return 1
