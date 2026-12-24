"""Cross sections: where the pavement ends on both sides of every street and where its lanes run."""
import numpy as np
import shapely

from . import lanes as fitting
from .graph import CLASSES
from .measure import half_width

TAPER = 28.0  # metres over which a lane line drifts to its place in the next block


def length(p):
    return float(np.hypot(*np.diff(p, axis=0).T).sum())


def arc(p):
    return np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]


def normals(p, limit=1.6):
    """Right-hand normals at the points of a polyline, stretched at kinks so that offsets keep their distance."""
    d = np.diff(p, axis=0)
    u = d / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    n = np.stack([u[:, 1], -u[:, 0]], 1)
    a = np.vstack([n[:1], n])
    b = np.vstack([n, n[-1:]])
    m = a + b
    m /= np.maximum(np.hypot(m[:, 0], m[:, 1]), 1e-9)[:, None]
    return m * np.minimum(limit, 1 / np.maximum((m * a).sum(1), 0.2))[:, None]


def at(track, s):
    return np.interp(s, track[:, 0], track[:, 1])


def table(edges, kerbs):
    """Median measured half widths by class and lane count, for streets that were not measured."""
    acc = {}
    for e in edges:
        r = kerbs.get(e["key"])
        if r is None or min(r["Lq"], r["Rq"]) < 1.1 or r["length"] < 40:
            continue
        n = sum(x["kind"] in ("drive", "both") for x in e["lanes"])
        acc.setdefault((e["cls"], e["oneway"], n), []).append((r["Lm"] + r["Rm"], r["length"]))
    out = {}
    for k, v in acc.items():
        v = np.array(v)
        if v[:, 1].sum() < 500:
            continue
        o = np.argsort(v[:, 0])
        out[k] = float(v[o, 0][np.searchsorted(np.cumsum(v[o, 1]), v[:, 1].sum() / 2)])
    return out


def assign(edges, kerbs, widths):
    """Gives every edge its left and right pavement edge (tracks of arc length and offset) and lane boundaries."""
    for e in edges:
        S = length(e["p"])
        m = kerbs.get(e["key"])
        n = sum(x["kind"] in ("drive", "both") for x in e["lanes"])
        h = widths.get((e["cls"], e["oneway"], n), 2 * half_width(e)) / 2
        h = max(h, sum(x["width"] for x in e["lanes"] if x["kind"] != "drive") / 2 + 1.4 * n)
        minor = CLASSES[e["cls"]][1] <= 1
        e["measured"] = [False, False]
        e["step"] = [None, None]
        for k, side in enumerate("LR"):
            ok = m is not None and m[side + "q"] > (1.0 if minor else 0.45) and (not minor or min(m["Lq"], m["Rq"]) > 0.9)
            if ok and minor and m["Lm"] + m["Rm"] > 11:
                ok = False
            e["measured"][k] = ok
            e["step"][k] = m[side + "step"] if ok else None
            if ok:
                t = m[side].copy()
                t[:, 0] = np.clip(t[:, 0], 0, S)
                t[0, 0], t[-1, 0] = 0, S
                e[side] = t
            else:
                e[side] = np.array([[0, h], [S, h]])
        if m is not None and any(e["measured"]):
            m = dict(m, seen=True, Lm=float(np.average(at(e["L"], np.linspace(0, S, 9)))), Rm=float(np.average(at(e["R"], np.linspace(0, S, 9)))))
        else:
            m = None
        e["length"] = S
        e["fit"] = fitting.fit(e, m if m is not None else dict(Lm=h, Rm=h))
        paint = e["cls"] in fitting.PAINTED or e["tags"].get("lane_markings") == "yes" or n > 2 or (n == 2 and e["fit"]["proof"] > 0.42 and not minor)
        if e["tags"].get("lane_markings") == "no":
            paint = False
        e["painted"] = paint
        e["lines"] = fitting.boundaries(e, None, paint)


def limit_medians(edges):
    """Twin carriageways must not claim the median of each other."""
    one = [e for e in edges if e["oneway"] and e["cls"] not in ("service", "alley", "driveway", "parking_aisle")]
    if not one:
        return
    lines = np.array([shapely.LineString(e["p"]) for e in one], dtype=object)
    tree = shapely.STRtree(lines)
    ends, who = [], []
    for k, e in enumerate(one):
        s = arc(e["p"])
        t = np.linspace(0, 1, 7)[1:-1] * s[-1]
        f = lambda v: np.stack([np.interp(v, s, e["p"][:, 0]), np.interp(v, s, e["p"][:, 1])], 1)
        q, d = f(t), f(t + 1) - f(t - 1)
        d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
        n = np.stack([d[:, 1], -d[:, 0]], 1)
        for side, sg in (("L", -1), ("R", 1)):
            ends.append(np.stack([q + n * sg, q + n * sg * 26], 1))
            who += [(k, side)] * len(t)
    rays = shapely.linestrings(np.concatenate(ends))
    i, j = tree.query(rays, predicate="intersects")
    own = np.array([w[0] for w in who])
    lev = np.array([e["level"] for e in one])
    ok = (own[i] != j) & (lev[own[i]] == lev[j])
    i, j = i[ok], j[ok]
    d = 1 + shapely.distance(shapely.get_point(rays[i], 0), shapely.intersection(lines[j], rays[i]))
    gap = np.full(len(rays), 99.0)
    twin = np.full(len(rays), -1)
    for a, b, g in zip(i, j, d):
        if g < gap[a]:
            gap[a], twin[a] = g, b
    for r in range(0, len(rays), 5):
        k, side = who[r]
        m = np.argsort(gap[r:r + 5])[2] + r
        if twin[m] < 0:
            continue
        e = one[k]
        other = sum(x["width"] for x in one[twin[m]]["lanes"]) / 2
        most = max(gap[m] - other - 0.1, sum(x["width"] for x in e["lanes"]) * 0.45)
        if (e[side][:, 1] > most).any():
            e[side] = np.stack([e[side][:, 0], np.minimum(e[side][:, 1], most)], 1)
            z = 0 if side == "L" else 1
            e["measured"][z] = e["measured"][z] and gap[m] > other + 1.2


def matched(a, b, flip):
    """Pairs of lane boundaries of two consecutive blocks that are the same painted line."""
    x, y = a["fit"]["b"], (-b["fit"]["b"][::-1] if flip else b["fit"]["b"])
    out = []
    for i, v in enumerate(x):
        j = int(np.abs(y - v).argmin())
        if abs(y[j] - v) < 1.7 and int(np.abs(x - y[j]).argmin()) == i:
            out.append((i, len(y) - 1 - j if flip else j))
    return out


def join(edges):
    """Lane boundaries as tracks along the edge; at the end of a block they meet the lines of the next one."""
    for e in edges:
        b, S = e["fit"]["b"], e["length"]
        t = min(TAPER, S * 0.4)
        e["tracks"] = [np.array([[0, v], [t, v], [S - t, v], [S, v]]) for v in b]
    for e in edges:
        for end in (0, 1):
            k = e["next"][end]
            if not k or edges[k[0]]["level"] != e["level"] and False:
                continue
            f = edges[k[0]]
            if (e["id"], end) > k or f["id"] == e["id"]:
                continue
            flip = end == k[1]
            for i, j in matched(e, f, flip):
                x, y = e["fit"]["b"][i], f["fit"]["b"][j] * (-1 if flip else 1)
                wa, wb = min(e["length"], 80), min(f["length"], 80)
                v = (x * wa + y * wb) / (wa + wb)
                e["tracks"][i][0 if end == 0 else 3, 1] = v
                f["tracks"][j][0 if k[1] == 0 else 3, 1] = v * (-1 if flip else 1)
