"""Ways of the container trains between the stands of the hub and the nearest doors of the sort halls.

Every stand gets one loop: out of a door, along the left side of the aircraft where the loader waits, and back into a
door near by. Ways keep clear of halls, parked aircraft and loaders. The ways are invented; stands and halls are measured.
"""
import functools

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

CELL = 4.0
# Distance of the trains from the middle line of the aircraft, by the size of the stand, and how far ahead of the middle
# of the body the cargo door is.
LINE = {"777": (14.7, -11.0), "MD11": (14.6, 18.4), "767": (14.1, 16.0), "A300": (14.4, 15.6), "757": (13.5, 13.6)}
LONG = {"777": 63.7, "MD11": 61.6, "767": 55, "A300": 54, "757": 47.3}
SPAN = {"777": 64.8, "MD11": 52, "767": 47.6, "A300": 44.8, "757": 38}
# How far a train drives into a hall before it is taken away.
DEEP = 25.0
TURN = 5.5


def door_row(a, c, others, pitch, width, clear=3.0):
    """Offsets of the door centres along a wall from a to c, leaving out those that another hall stands in front of."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    L = float(np.linalg.norm(c - a))
    d = (c - a) / L
    n = np.array([d[1], -d[0]])
    count = int((L - clear) // pitch)
    at = [L / 2 + (k - (count - 1) / 2) * pitch for k in range(count)]
    return [s for s in at if not others.intersects(shapely.Point(*(a + d * s + n * 2.5)))]


def ccw(p):
    p = np.asarray(p, float)
    s = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return p if s > 0 else p[::-1]


def plain(name):
    """Halls whose walls have doors, see models.air.airport.hub."""
    return not any(w in name for w in ("vault roof", "stair and plant", "raised", "Raised", "ridge roof", "canopy", "Bridge", "bridge", "Link", "entrance", "dock strip"))


def pitch_of(name):
    return 5.0 if name.startswith("Secondary") else 5.4


@functools.lru_cache(1)
def _hall_doors(key):
    j = _hall_doors.j
    halls = j["hub_halls"]["items"]
    plans = [shapely.Polygon(np.reshape(h["p"], (4, 2))) for h in halls]
    out = []
    for h in halls:
        if h.get("base") is not None or not plain(h["name"]) or h["name"].startswith("Secondary 26"):
            continue
        others = shapely.unary_union([p for g, p in zip(halls, plans) if g is not h and g.get("base") is None])
        ring = ccw(np.reshape(h["p"], (4, 2)))
        for a, c in zip(ring, np.roll(ring, -1, 0)):
            d = (c - a) / np.linalg.norm(c - a)
            for s in door_row(a, c, others, pitch_of(h["name"]), 3.5):
                out.append((*(a + d * s), d[1], -d[0]))
    return np.array(out), shapely.unary_union(plans)


def hall_doors(j):
    """(east, north, outward east, outward north) of every door, and the ground the halls cover."""
    _hall_doors.j = j
    return _hall_doors("hub")


def place(e, n, hdg):
    h = np.radians(hdg)
    f, r = np.array([np.sin(h), np.cos(h)]), np.array([np.cos(h), -np.sin(h)])
    return lambda right, ahead: np.array([e, n]) + r * right + f * ahead


def smooth(p, reach=8.0):
    """Corners become curves that begin at most `reach` metres before them."""
    p = np.asarray(p, float)
    p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 0.3]]
    out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        i, o = a - b, c - b
        li, lo = np.linalg.norm(i), np.linalg.norm(o)
        i, o = b + i / li * min(reach, li * 0.5), b + o / lo * min(reach, lo * 0.5)
        u, v = b - a, c - b
        bend = abs(np.arctan2(u[0] * v[1] - u[1] * v[0], u @ v))
        out += [(1 - t) ** 2 * i + 2 * t * (1 - t) * b + t * t * o for t in np.linspace(0, 1, 2 + int(bend / 0.28))] if bend > 0.03 else [b]
    return np.asarray(shapely.LineString([*out, p[-1]]).simplify(0.15).coords)


@functools.lru_cache(1)
def _loops(key):
    j = _loops.j
    doors, halls = hall_doors(j)
    flat = lambda p: np.reshape(p, (-1, 2)) * 0.1
    aprons = shapely.unary_union([shapely.make_valid(shapely.Polygon(flat(a["p"]))) for a in j["apron_polygons"]])
    stands = [s for s in j["stands"]["items"] if s[5] in LINE]
    x0, y0 = min(s[2] for s in stands) - 160, min(s[3] for s in stands) - 160
    x1, y1 = max(s[2] for s in stands) + 160, max(s[3] for s in stands) + 160
    w, h = int((x1 - x0) / CELL), int((y1 - y0) / CELL)
    gx, gy = np.meshgrid(x0 + (np.arange(w) + 0.5) * CELL, y0 + (np.arange(h) + 0.5) * CELL)
    inside = lambda g: shapely.contains_xy(g, gx.ravel(), gy.ravel()).reshape(h, w)
    cost = np.where(inside(aprons), 1.0, 14.0)
    cost[inside(halls.buffer(9)) & (cost < 5)] = 3.0
    for _, _, e, n, hdg, size in stands:
        at = place(e, n, hdg)
        L, S = LONG[size], SPAN[size]
        line, door = LINE[size]
        wing = shapely.Polygon([at(-S / 2, -8 - L * 0.1), at(0, L * 0.18), at(S / 2, -8 - L * 0.1), at(S / 2, -16 - L * 0.1), at(0, -L * 0.12), at(-S / 2, -16 - L * 0.1)]).buffer(2)
        cost[inside(wing)] = np.maximum(cost[inside(wing)], 9)
        lane = shapely.Polygon([at(-line - 3, door - 20), at(-line + 3, door - 20), at(-line + 3, door + 20), at(-line - 3, door + 20)])
        cost[inside(lane)] = np.maximum(cost[inside(lane)], 3)
        body = shapely.Polygon([at(-line + 3, door - 4), at(5, door - 4), at(5, L / 2 + 3), at(-5, L / 2 + 3), at(-5, door + 4), at(-line + 3, door + 4)]).union(shapely.Polygon([at(-5, -L / 2 - 2), at(5, -L / 2 - 2), at(5, L / 2 + 3), at(-5, L / 2 + 3)]))
        cost[inside(body)] = 80
    cost[inside(halls.buffer(2.5))] = np.inf
    # One search from all doors at once gives the way to the nearest door from everywhere.
    mouth = doors[:, :2] + doors[:, 2:] * 11
    cell = lambda p: (np.clip(((p[..., 1] - y0) / CELL).astype(int), 0, h - 1), np.clip(((p[..., 0] - x0) / CELL).astype(int), 0, w - 1))
    ids = np.arange(w * h).reshape(h, w)
    rows, cols, vals = [], [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        a = (slice(0, h - dy), slice(max(0, -dx), w - max(0, dx)))
        b = (slice(dy, h), slice(max(0, dx), w - max(0, -dx)))
        c = (cost[a] + cost[b]) / 2 * np.hypot(dx, dy) * CELL
        ok = np.isfinite(c)
        rows += [ids[a][ok], ids[b][ok]]
        cols += [ids[b][ok], ids[a][ok]]
        vals += [c[ok], c[ok]]
    graph = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(w * h, w * h)).tocsr()
    cy, cx = cell(mouth)
    free = np.isfinite(cost[cy, cx])
    src = np.unique(ids[cy, cx][free])
    owner = {}
    for k in np.nonzero(free)[0]:
        owner.setdefault(ids[cy[k], cx[k]], k)
    dist, prev, root = dijkstra(graph, indices=src, min_only=True, return_predecessors=True)

    def price(a, b):
        """Cost of a straight line."""
        L = np.linalg.norm(b - a)
        t = np.linspace(0, 1, max(2, int(L / 2.5)))[:, None]
        return float(cost[cell(a + (b - a) * t)].mean() * L)

    def straighten(q):
        """Pulls the steps of the grid into long straight lines wherever that costs no more."""
        if len(q) < 3:
            return q
        run = np.r_[0, np.cumsum([price(a, b) for a, b in zip(q, q[1:])])]
        keep, i = [0], 0
        while i < len(q) - 1:
            for k in [k for k in (160, 110, 80, 56, 40, 28, 20, 14, 10, 7, 5, 3, 2) if i + k < len(q)] + [1]:
                if k == 1 or price(q[i], q[i + k]) <= (run[i + k] - run[i]) * 1.03 + 0.5:
                    i += k
                    keep.append(i)
                    break
        return q[keep]

    def way(p):
        """From a door to p: its cost, the door and the points."""
        iy, ix = cell(np.asarray(p))
        i = ids[iy, ix]
        if not np.isfinite(dist[i]):
            return np.inf, None, None
        c, out = dist[i], []
        door = owner[root[i]]
        while i >= 0:
            out.append((gx.ravel()[i], gy.ravel()[i]))
            i = prev[i]
        return c, door, straighten(np.array(out[::-1]))[1:-1]

    loops = {}
    for name, _, e, n, hdg, size in stands:
        at = place(e, n, hdg)
        line, door = LINE[size]
        # Into the straight either from behind, or from ahead with a turn on the outer side; the same on the way out.
        inward = [(way(at(-line, door - 34)), [at(-line, door - 34)]),
                  (way(at(-line - 2 * TURN, door - 8)), [at(-line - 2 * TURN, door - 8), at(-line - 2 * TURN, door - 26), at(-line, door - 26)])]
        outward = [(way(at(-line, door + 36)), [at(-line, door + 36)]),
                   (way(at(-line - 2 * TURN, door + 8)), [at(-line - 2 * TURN, door + 8), at(-line - 2 * TURN, door + 28), at(-line, door + 28)])]
        ci, co = (min(o, key=lambda v: v[0][0]) for o in (inward, outward))
        if not np.isfinite(ci[0][0] + co[0][0]):
            print("  no way for the trains at", name)
            continue
        di, do = ci[0][1], co[0][1]
        if di == do:
            # Leave through a neighbouring door of the same wall.
            same = [k for k in range(len(doors)) if k != di and np.allclose(doors[k, 2:], doors[di, 2:]) and 9 < np.linalg.norm(doors[k, :2] - doors[di, :2]) < 24]
            if same:
                do = min(same, key=lambda k: np.linalg.norm(doors[k, :2] - ci[0][2][0] if len(ci[0][2]) else doors[k, :2]))
        ends = lambda k: [doors[k, :2] - doors[k, 2:] * DEEP, doors[k, :2] + doors[k, 2:] * 6, mouth[k]]
        first = np.array([*ends(di), *ci[0][2], *ci[1]])
        last = np.array([*co[1][::-1], *co[0][2][::-1], *ends(do)[::-1]])
        p = smooth(np.concatenate([first, [at(-line, door - 18), at(-line, door + 20)], last]))
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        mid = shapely.LineString(p).project(shapely.Point(at(-line, door))) - door
        loops[name] = dict(p=p, mid=float(mid), long=float(s[-1]), doors=(int(di), int(do)))
    return loops


def loops(j):
    _loops.j = j
    return _loops("hub")


def gates(j):
    """The doors that trains drive through; these are built open and deep."""
    doors, _ = hall_doors(j)
    used = sorted({k for l in loops(j).values() for k in l["doors"]})
    return doors[used]
