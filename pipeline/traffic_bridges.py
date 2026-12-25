"""The lanes on the two interstate bridges as part of the street network.

They are kept in src/city/crossings.json, drawn by the people who built the bridges. Here they are cut where ramps part or
join and tied to the lanes of the network at both ends. The browser gets the result as a list and needs no rules of its own.
"""
import json

import numpy as np

from common import REPO
from traffic_net import net

MPH = 0.44704


def crossings():
    return json.loads((REPO / "src" / "city" / "crossings.json").read_text())["lanes"]


def measure(p):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]


def heading(p, end):
    """Direction of travel at the beginning (0) or the end (1) of a line."""
    s = measure(p)
    a, b = (0, np.searchsorted(s, 12)) if end == 0 else (np.searchsorted(s, s[-1] - 12) - 1, len(p) - 1)
    d = p[max(b, a + 1) if end == 0 else b][:2] - p[max(a, 0)][:2]
    return d / max(np.hypot(*d), 1e-6)


def pieces():
    """Parts of bridge lanes: (lane, from, to, points), and the pairs that follow one another as (kind, a, kind, b).

    Kinds: 0 a lane of the network, 1 a part of a bridge lane."""
    lanes = crossings()
    where = {l["id"]: i for i, l in enumerate(lanes)}
    pts = [np.array(l["points"], float) for l in lanes]
    cuts = [[] for _ in lanes]
    for l in lanes:
        for k in ("leaves", "joins"):
            if l.get(k):
                cuts[where[l[k]["id"]]].append(l[k]["metres"])
    parts, first, last, at = [], {}, {}, {}
    for i, p in enumerate(pts):
        s = measure(p)
        # A ramp that parts within a few metres of the end parts at the end
        q = [0.0] + sorted(c for c in cuts[i] if 8 < c < s[-1] - 8) + [s[-1]]
        for a, b in zip(q[:-1], q[1:]):
            inside = (s > a + 0.01) & (s < b - 0.01)
            ends = [np.array([np.interp(x, s, p[:, k]) for k in range(3)]) for x in (a, b)]
            parts.append((i, a, b, np.vstack([ends[0], p[inside], ends[1]])))
            at.setdefault(i, []).append(len(parts) - 1)
        first[i], last[i] = at[i][0], at[i][-1]
    joins = []
    for i, l in enumerate(lanes):
        k = at[i]
        joins += [(1, a, 1, b) for a, b in zip(k[:-1], k[1:])]
        joins += [(1, last[i], 1, first[where[n]]) for n in l["next"]]
        for key in ("leaves", "joins"):
            f = l.get(key)
            if not f:
                continue
            host = at[where[f["id"]]]
            if key == "leaves":
                before = min(host, key=lambda h: abs(parts[h][2] - f["metres"]))
                joins.append((1, before, 1, first[i]))
            else:
                after = min(host, key=lambda h: abs(parts[h][1] - f["metres"]))
                joins.append((1, last[i], 1, after))
    return parts, joins + ties(lanes, parts, joins)


def ties(lanes, parts, joins):
    """Joins between bridge lanes and the network, found by place, direction and height."""
    N = net()
    from scipy.spatial import cKDTree

    near = [i for i in range(N.lanes) if N.kind[i] == 0]
    s = N.street[near]
    a, b = N.xyz[N.point[s]], N.xyz[N.point[s + 1] - 1]
    back = N.back[near]
    begin, finish = np.where(back[:, None], b, a), np.where(back[:, None], a, b)
    # Direction of the first and last stretch of each street
    da = N.xyz[N.point[s] + 1] - a
    db = b - N.xyz[N.point[s + 1] - 2]
    dir0 = np.where(back[:, None], -db, da)[:, :2]
    dir1 = np.where(back[:, None], -da, db)[:, :2]
    dir0 /= np.maximum(np.hypot(*dir0.T), 1e-6)[:, None]
    dir1 /= np.maximum(np.hypot(*dir1.T), 1e-6)[:, None]
    starts, stops = cKDTree(begin[:, :2]), cKDTree(finish[:, :2])
    near = np.array(near)
    has_out = {a for k, a, _, _ in joins if k == 1}
    has_in = {b for _, _, k, b in joins if k == 1}
    out = []

    def met(tree, points, dirs, p, d):
        """Lanes of the street that a bridge lane meets, with how far to the right of it they lie."""
        k = np.array(tree.query_ball_point(p[:2], 45), int)
        if not len(k):
            return []
        v = points[k] - p
        far = v[:, 0] * d[0] + v[:, 1] * d[1]
        side = v[:, 0] * d[1] - v[:, 1] * d[0]
        ok = (np.abs(v[:, 2]) < 4.5) & ((dirs[k] * d).sum(1) > 0.85) & (np.abs(side) < 11)
        k, far, side = k[ok], far[ok], side[ok]
        if not len(k):
            return []
        one = near[k[(np.abs(far) + np.abs(side)).argmin()]]
        return [(int(near[i]), float(x)) for i, x in zip(k, side) if N.street[near[i]] == N.street[one] and N.back[near[i]] == N.back[one]]

    # Lanes that meet the same street are paired from left to right, so that no paths cross even where the two surveys
    # disagree by a lane's width
    offset = N.c["lane.middle"]
    for end, tree, points, dirs, taken in ((1, starts, begin, dir0, has_out), (0, stops, finish, dir1, has_in)):
        groups = {}
        for j, (_, _, _, p) in enumerate(parts):
            found = [] if j in taken else met(tree, points, dirs, p[-1] if end else p[0], heading(p, end))
            if found:
                key = (int(N.street[found[0][0]]), bool(N.back[found[0][0]]))
                groups.setdefault(key, []).append((j, found))
        for g in groups.values():
            d = heading(parts[g[0][0]][3], end)
            at = lambda p: p[0] * d[1] - p[1] * d[0]
            ours = sorted({o for _, f in g for o, _ in f}, key=lambda o: offset[o] * (-1 if N.back[o] else 1))
            bridge = sorted((j for j, _ in g), key=lambda j: at(parts[j][3][-1 if end else 0]))
            n = max(len(ours), len(bridge))
            for i in range(n):
                j = bridge[round(i * (len(bridge) - 1) / max(n - 1, 1))]
                o = ours[round(i * (len(ours) - 1) / max(n - 1, 1))]
                out.append((1, j, 0, o) if end else (0, o, 1, j))
    return out


if __name__ == "__main__":
    N, lanes = net(), crossings()
    parts, joins = pieces()
    for j, (i, a, b, p) in enumerate(parts):
        name = lambda k, x: lanes[parts[x][0]]["id"] + f"[{parts[x][1]:.0f}]" if k == 1 else f"{N.names[N.name[N.street[x]]]}#{x}"
        print(j, lanes[i]["id"], f"{a:.0f}-{b:.0f}", "->", [name(c, d) for k, x, c, d in joins if k == 1 and x == j], "<-", [name(k, x) for k, x, c, d in joins if c == 1 and d == j])
