"""Cross sections: where the pavement ends on both sides of every street and where its lanes run."""
import numpy as np
import shapely

from . import counted, lanes as fitting
from .graph import CLASSES, layout
from .measure import half_width

BARRIER = 0.9  # room between the paved shoulders for the concrete barrier
SHOULDER = {"motorway": (1.2, 3.0), "motorway_link": (1.2, 2.2), "trunk_link": (0.6, 1.4)}  # paved, left and right of the lanes
TAPER = 28.0  # metres over which a lane line drifts to its place in the next block
# Neighbourhoods built before the car took over: a walk on both sides, and broad streets with one lane each way (rule, not survey)
OLD = shapely.Polygon([(-500, 5500), (6500, 5600), (9300, 3000), (9500, -1500), (8000, -6500), (-300, -6500), (-300, 1500)])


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


def runs(edges):
    """Stretches of a street between two real junctions: drives, crossings and tags cut it into several edges."""
    busy = {}
    for e in edges:
        if CLASSES[e["cls"]][1] >= 2:
            for n in (e["a"], e["b"]):
                busy[n] = busy.get(n, 0) + 1
    seen, out = set(), []

    def follow(e, end):
        k = e["next"][end]
        if not k or k[1] == end or busy.get(e["b" if end else "a"]) != 2:
            return None
        f = edges[k[0]]
        up = [x["level"] is not None and x["level"] > 0 for x in (e, f)]
        same = f["id"] not in seen and f["cls"] == e["cls"] and f["oneway"] == e["oneway"] and up[0] == up[1]
        return f if same else None

    for e in edges:
        if e["id"] in seen or CLASSES[e["cls"]][1] < 2:
            continue
        seen.add(e["id"])
        run = [e]
        while (f := follow(run[-1], 1)) is not None:
            seen.add(f["id"]), run.append(f)
        while (f := follow(run[0], 0)) is not None:
            seen.add(f["id"]), run.insert(0, f)
        out.append(run)
    return out


def fill(run):
    """Where a kerb could not be seen it runs on from the measured kerb before and behind."""
    z = np.r_[0, np.cumsum([e["length"] for e in run])]
    for k, side in enumerate("LR"):
        got = [np.column_stack([e[side][:, 0] + o, e[side][:, 1]]) for e, o in zip(run, z) if e["measured"][k]]
        if not got or len(got) == len(run):
            continue
        t = np.vstack(got)
        for e, o in zip(run, z):
            if not e["measured"][k] and np.abs(t[:, 0, None] - [o, o + e["length"]]).min(0).max() < 70:
                e[side] = np.array([[0, np.interp(o, *t.T)], [e["length"], np.interp(o + e["length"], *t.T)]])


def together(run, kerbs):
    """What was measured along several edges with the same lanes, as if it were one: painted lines run straight on."""
    seen = [(e, m) for e in run if (m := kerbs.get(e["key"])) is not None and any(e["measured"])]
    if not seen:
        return None
    w = np.array([e["length"] for e, _ in seen])
    mean = lambda v: np.average(np.stack(v), axis=0, weights=w)
    across = lambda e, side: at(e[side], np.linspace(0, e["length"], 9)).mean()
    return dict(seen=True, Lm=float(mean([across(e, "L") for e, _ in seen])), Rm=float(mean([across(e, "R") for e, _ in seen])), **{k: mean([m[k] for _, m in seen]) for k in ("int", "lum")})


def untold(e):
    """A broad two-way street whose lanes the map does not count."""
    return not e["oneway"] and e["cls"] != "trunk" and CLASSES[e["cls"]][3] == 2 and not counted.told(e["tags"])


def lane_count(edges, kerbs):
    """Two lanes each way only where the picture shows the broken lines between them; else one lane and room to park."""
    known = counted.rows()
    for e in edges:
        if e["way"] in known and not e["oneway"] and not counted.told(e["tags"]):
            e["tags"] = {**e["tags"], **counted.layout(known[e["way"]])}
            e["lanes"], _ = layout(e["tags"], e["cls"])
    for run in runs(edges):
        some = [e for e in run if untold(e) and sum(x["kind"] == "drive" for x in e["lanes"]) == 4]
        if not some:
            continue
        seen = [(m, length(e["p"])) for e in some if (m := kerbs.get(e["key"])) is not None and min(m["Lq"], m["Rq"]) > 0.45]
        if seen:
            w = [s for _, s in seen]
            m = dict(seen=True, **{k: np.average(np.stack([np.asarray(x[k], float) for x, _ in seen]), axis=0, weights=w) for k in ("Lm", "Rm", "int", "lum")})
            b = fitting.fit(some[0], m)["b"]
            ways = [i for i, x in enumerate(some[0]["lanes"]) if x["kind"] == "drive"]
            line = [np.interp(b[ways[k]] + np.array([-0.15, 0, 0.15]), fitting.OFF, fitting.evidence(m)).max() for k in (1, 3)]
            four = m["Lm"] + m["Rm"] > 16.8 and min(line) > 0.3
        else:
            four = not OLD.contains(shapely.Point(some[len(some) // 2]["p"].mean(0)))
        if not four:
            for e in some:
                ways = [i for i, x in enumerate(e["lanes"]) if x["kind"] == "drive"]
                e["lanes"] = [x for i, x in enumerate(e["lanes"]) if i not in (ways[0], ways[-1])]


def assign(edges, kerbs, widths):
    """Gives every edge its left and right pavement edge (tracks of arc length and offset) and lane boundaries."""
    lane_count(edges, kerbs)
    for e in edges:
        S = length(e["p"])
        m = kerbs.get(e["key"])
        n = sum(x["kind"] in ("drive", "both") for x in e["lanes"])
        h = widths.get((e["cls"], e["oneway"], n), 2 * half_width(e)) / 2
        h = max(h, sum(x["width"] for x in e["lanes"] if x["kind"] != "drive") / 2 + 1.4 * n)
        minor = CLASSES[e["cls"]][1] <= 1
        e["measured"] = [False, False]
        e["step"] = [None, None]
        e["length"] = S
        for k, side in enumerate("LR"):
            ok = m is not None and m[side + "q"] > (1.0 if minor else 0.45) and (not minor or min(m["Lq"], m["Rq"]) > 0.9)
            if ok and minor and m["Lm"] + m["Rm"] > 11:
                ok = False
            e["measured"][k] = ok
            e["step"][k] = m[side + "step"] if ok else None
            if ok:
                t = m[side].copy()
                z = np.linspace(0, S, max(2, int(S / 4)))
                t = np.stack([z, at(t, z + e.get("shift", 0.0))], 1) if "shift" in e else t
                t[:, 0] = np.clip(t[:, 0], 0, S)
                t[0, 0], t[-1, 0] = 0, S
                e[side] = t
            else:
                w = sum(x["width"] for x in e["lanes"]) / 2 + SHOULDER[e["cls"]][k] if e["cls"] in SHOULDER else h
                e[side] = np.array([[0, w], [S, w]])
            if e["way"] in counted.KERBS:
                e[side] = np.array([[0, counted.KERBS[e["way"]][k]], [S, counted.KERBS[e["way"]][k]]])
                e["measured"][k], e["step"][k] = True, e["step"][k] or 0.13
    parts = [[e] for e in edges if CLASSES[e["cls"]][1] < 2]
    for run in runs(edges):
        if len(run) > 1 and run[0]["cls"] not in SHOULDER:
            fill(run)
        kind = lambda e: [(x["kind"], x["dir"], round(x["width"], 1)) for x in e["lanes"]]
        part = [run[0]]
        for e in run[1:]:
            if kind(e) != kind(part[-1]):
                parts.append(part)
                part = []
            part.append(e)
        parts.append(part)
    for part in parts:
        S = np.array([e["length"] for e in part])
        m = together(part, kerbs)
        if m is None:
            m = {side + "m": float(np.average([at(e[side], np.linspace(0, e["length"], 9)).mean() for e in part], weights=S)) for side in "LR"}
        fit = fitting.fit(part[0], m)
        for e in part:
            e["fit"] = dict(fit, b=fit["b"].copy())
            n = sum(x["kind"] in ("drive", "both") for x in e["lanes"])
            minor = CLASSES[e["cls"]][1] <= 1
            if not minor:  # a kerb never cuts into a lane
                ways = [i for i, x in enumerate(e["lanes"]) if x["kind"] in ("drive", "both")]
                if ways:
                    for side, least in (("L", -fit["b"][ways[0]]), ("R", fit["b"][ways[-1] + 1])):
                        e[side] = np.column_stack([e[side][:, 0], np.maximum(e[side][:, 1], least + 0.15)])
            paint = e["cls"] in fitting.PAINTED or e["tags"].get("lane_markings") == "yes" or n > 2 or (n == 2 and fit["proof"] > 0.42 and not minor)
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
            ends.append(np.stack([q + n * sg, q + n * sg * 32], 1))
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
        if paved_median(e, side, one[twin[m]], gap[r:r + 5]):
            continue
        other = sum(x["width"] for x in one[twin[m]]["lanes"]) / 2
        most = max(gap[m] - other - 0.1, sum(x["width"] for x in e["lanes"]) * 0.45)
        if (e[side][:, 1] > most).any():
            e[side] = np.stack([e[side][:, 0], np.minimum(e[side][:, 1], most)], 1)
            z = 0 if side == "L" else 1
            e["measured"][z] = e["measured"][z] and gap[m] > other + 1.2


def paved_median(e, side, f, gap):
    """Carriageways of an interstate close together: paved up to the concrete barrier between them."""
    if side != "L" or e["cls"] != "motorway" or f["cls"] != "motorway" or e["way"] == f["way"]:
        return False
    a, b = e["p"][-1] - e["p"][0], f["p"][-1] - f["p"][0]
    if a @ b > -0.7 * np.hypot(*a) * np.hypot(*b):
        return False
    lanes = [sum(x["width"] for x in g["lanes"]) / 2 for g in (e, f)]
    ok = gap < 60
    if ok.sum() < 3 or np.median(gap[ok]) - sum(lanes) > 13 or np.median(gap[ok]) - sum(lanes) < 1.6:
        return False
    S = e["length"]
    t = np.linspace(0, 1, 7)[1:-1][ok] * S
    # the barrier stands where both shoulders end, a little nearer to the broader carriageway's neighbour
    own = (gap[ok] + lanes[0] - lanes[1]) / 2 - BARRIER / 2
    e["L"] = np.array([[0, own[0]], *np.stack([t, own], 1), [S, own[-1]]])
    e["barrier"] = e["way"] < f["way"]
    e["measured"][0] = False
    return True


def even(edges, reach=11.0, most=2.6):
    """Kerbs run on from block to block: where one street carries on into the next, both meet halfway."""
    goal = {}
    for e in edges:
        for end in (0, 1):
            k = e["next"][end]
            if not k or (e["id"], end) > k or k[0] == e["id"]:
                continue
            f, flip = edges[k[0]], end == k[1]
            for side in "LR":
                other = ("R" if side == "L" else "L") if flip else side
                a = float(at(e[side], 0 if end == 0 else e["length"]))
                b = float(at(f[other], 0 if k[1] == 0 else f["length"]))
                if 0.02 < abs(a - b) < most:
                    wa, wb = (3.0 if x["measured"][0 if s == "L" else 1] else 1.0 for x, s in ((e, side), (f, other)))
                    v = (a * wa + b * wb) / (wa + wb)
                    goal[(e["id"], end, side)] = goal[(f["id"], k[1], other)] = v
    for (i, end, side), v in goal.items():
        e = edges[i]
        S, t = e["length"], e[side]
        r = min(reach, S * 0.45)
        s0, s1 = (0.0, r) if end == 0 else (S, S - r)
        w = float(at(t, s1))
        t = t[(t[:, 0] > s1 + 0.01) if end == 0 else (t[:, 0] < s1 - 0.01)]
        ends = np.array([[s0, v], [s1, w]])
        e[side] = np.vstack([ends, t]) if end == 0 else np.vstack([t, ends[::-1]])


def matched(x, y):
    """Pairs of lane boundaries of two consecutive blocks that are the same painted line; x, y: offsets where they meet."""
    order, out = np.argsort(y), []
    y = y[order]
    for i, v in enumerate(x):
        j = int(np.abs(y - v).argmin())
        if abs(y[j] - v) < 1.7 and int(np.abs(x - y[j]).argmin()) == i:
            out.append((i, int(order[j])))
    return out


def join(edges):
    """Lane boundaries as tracks along the edge; at the end of a block they meet the lines of the next one."""
    for e in edges:
        b, S = e["fit"]["b"], e["length"]
        t = min(TAPER, S * 0.4)
        e["tracks"] = [v.copy() for v in e["drawn"]] if "drawn" in e else [np.array([[0, v], [t, v], [S - t, v], [S, v]]) for v in b]
    met = lambda e, end: np.array([v[-end, 1] for v in e["drawn"]]) if "drawn" in e else e["fit"]["b"]
    for e in edges:
        for end in (0, 1):
            k = e["next"][end]
            if not k or edges[k[0]]["level"] != e["level"] and False:
                continue
            f = edges[k[0]]
            if (e["id"], end) > k or f["id"] == e["id"]:
                continue
            sg = -1 if end == k[1] else 1
            a, b = met(e, end), met(f, k[1]) * sg
            wa, wb = (1e6 if "drawn" in g else min(g["length"], 80) for g in (e, f))
            for i, j in matched(a, b):
                v = (a[i] * wa + b[j] * wb) / (wa + wb)
                e["tracks"][i][-end, 1] = v
                f["tracks"][j][-k[1], 1] = v * sg


# Metres of taper for each metre by which the pavement narrows
TAPERS = {"motorway": 25.0, "motorway_link": 15.0, "trunk": 18.0, "trunk_link": 12.0, "primary": 7.0, "secondary": 6.0, "tertiary": 4.0}


def steady(E, long=60.0, most=1.4):
    """A short stretch that was measured much narrower or broader than the same street before and behind it, with no kerb
    to prove it (a painted edge line, a shadow, parked cars), takes the width of its neighbours."""
    size = {i: float(arc(e["p"])[-1]) for i, e in E.items()}
    usual = lambda i, s: float(np.median(at(E[i][s], np.linspace(0.15, 0.85, 9) * size[i])))
    other = {"L": "R", "R": "L"}
    found = []

    def beyond(i, x):
        """The next stretch worth the name in one direction: its number, its near end, whether it runs the other way, and what lies between."""
        way, flip = [], False
        while len(way) < 6:
            k = E[i]["next"][x]
            if not k or k[0] not in E:
                return None
            flip ^= k[1] == x
            i, x = k[0], 1 - k[1]
            if size[i] >= 9:
                return i, k[1], flip, way
            way.append((i, flip))

    for i, e in E.items():
        if CLASSES[e["cls"]][1] < 2 or e["cls"] in SHOULDER or not 9 <= size[i] < long or e.get("flush") or "rebuilt" in e["tags"]:
            continue
        ab = beyond(i, 0), beyond(i, 1)
        if None in ab or ab[0][0] == ab[1][0] or any(E[k]["cls"] != e["cls"] or len(E[k]["lanes"]) != len(e["lanes"]) or size[k] + 1 < min(size[i], 25) for k, *_ in ab):
            continue
        for s in "LR":
            step = e["step"][s == "R"]
            if step is not None and step > 0.05:
                continue
            a, b = (usual(k, other[s] if f else s) for k, _, f, _ in ab)
            v = usual(i, s)
            if abs(a - b) < 2.0 and min(abs(v - a), abs(v - b)) > most and (v < min(a, b) or v > max(a, b)):
                found.append((i, s, v, a, b))
    for i, s, v, a, b in found:
        E[i][s] = np.array([[0.0, a], [size[i], b]])
        for x, w in ((0, a), (1, b)):
            k, y, f, way = beyond(i, x)
            for j, g in way:
                E[j][other[s] if g else s] = np.array([[0.0, w], [size[j], w]])
            z = other[s] if f else s
            t = E[k][z]
            keep = t[:, 0] > 11.5 if y == 0 else t[:, 0] < size[k] - 11.5  # there it had been bent towards the mistake
            if keep.any():
                E[k][z] = np.vstack([[0.0, t[keep][0, 1]], t[keep]]) if y == 0 else np.vstack([t[keep], [size[k], t[keep][-1, 1]]])
            else:
                E[k][z] = np.array([[0.0, w], [size[k], w]])
    return found


def gentle(w, rate):
    """A width along a street that grows by no more than a metre in `rate` metres."""
    s, v = w[:, 0], w[:, 1]
    if len(w) < 2 or (np.abs(np.diff(v)) * rate <= np.diff(s) * 1.1 + 0.05).all():
        return w
    u = np.unique(np.r_[s, np.arange(s[0], s[-1], 1.0)])
    x = np.interp(u, s, v)
    for i in range(1, len(u)):
        x[i] = min(x[i], x[i - 1] + (u[i] - u[i - 1]) / rate)
    for i in reversed(range(len(u) - 1)):
        x[i] = min(x[i], x[i + 1] + (u[i + 1] - u[i]) / rate)
    bend = np.abs(np.diff(np.diff(x) / np.maximum(np.diff(u), 1e-6))) > 2e-3
    return np.column_stack([u, x])[np.r_[True, bend, True]]


def meet(E, least=2):
    """Where a lane or a row of parked cars begins between two junctions, the kerb swings over from the width of the
    narrower street, through as many streets as that takes: the map cuts some of them every few metres."""
    ends, joints = {}, []
    parked = lambda e, s: (e["lanes"][0] if s == "L" else e["lanes"][-1])["kind"] == "park"
    for i, e in E.items():
        if CLASSES[e["cls"]][1] >= least and not e.get("flush"):
            if "rebuilt" not in e["tags"]:  # its planted islands jut out on purpose
                for s in "LR":
                    e[s] = gentle(e[s], 1.6 if parked(e, s) or CLASSES[e["cls"]][1] < 5 else 4.0)
            for x, k in ((0, "a"), (1, "b")):
                ends.setdefault((e[k], e["level"]), []).append((i, x))
    for v in ends.values():
        if len(v) == 2 and v[0][0] != v[1][0] and tuple(E[v[0][0]]["next"][v[0][1]] or ()) == v[1]:
            joints.append(v)
    span = {i: float(arc(E[i]["p"])[-1]) for v in joints for i, _ in v}
    for _ in range(12):
        moved = 0
        for (i, x), (j, y) in joints:
            for z in "LR":
                w = z if x != y else "LR"[z == "L"]
                a, b = (float(at(E[q][s], 0.0 if t == 0 else 1e9)) for q, s, t in ((i, z, x), (j, w, y)))
                if abs(a - b) < 0.03:
                    continue
                (q, s, t), less = ((i, z, x), b) if a > b else ((j, w, y), a)
                e, S, old = E[q], span[q], E[q][s]
                rate = 1.8 if parked(e, s) else TAPERS.get(e["cls"], 3.0)
                T = min(rate * abs(a - b) * 1.5, S)
                u = np.unique(np.r_[old[:, 0], np.linspace(0, T, 7) if t == 0 else np.linspace(S - T, S, 7), 0.0, S])
                u = u[(u >= 0) & (u <= S)]
                e[s] = np.column_stack([u, np.minimum(at(old, u), less + (u if t == 0 else S - u) / rate)])
                moved += 1
        if not moved:
            break
