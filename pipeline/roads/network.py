"""The network that traffic runs on: every drivable street of the core and the main roads of the city.

Lanes run between the stop line of one junction and the far side of the next. Links join them through
the junctions. Everything that depends on time (signals, trains) is computed in the browser from the
numbers written here. The reader and the description of the format are in src/city/network.ts.
"""
import functools
import json
import struct

import numpy as np
import shapely
import shapely.ops
from scipy.spatial import cKDTree

from common import GAUGE_ZERO, OUT, RAW, gz
from rail_level import flush

from . import changes, core, decks, earthworks, graph, planar, rail, sections, signs, source
from .control import Control, drivable, rank
from .graph import CLASSES, CODE
from .heights import along as walk, stations, surveyed
from .pack import thin
from .planar import CBD
from .sections import arc, at, normals

MPH = 0.44704
THROUGH, LEFT, RIGHT, BACK, ON = range(5)  # ON: the same street goes on, nothing to decide
DRIVE, BIKE = 0, 1
FREE, SIGNAL, STOP, YIELD = range(4)
FAST = {"motorway", "motorway_link", "trunk", "trunk_link"}


# The file ----------------------------------------------------------------------------------------------------------


class Table:
    """Columns of numbers behind a JSON directory: name, type, count, scale."""

    def __init__(self, magic, **info):
        self.magic, self.info, self.cols = magic, info, []

    def add(self, name, values, scale=1.0, wide=False):
        """8-bit numbers as they are, larger ones as differences; `scale` turns the stored integer back into metres."""
        v = np.asarray(values, np.float64) / scale
        assert np.isfinite(v).all(), f"{name}: {(~np.isfinite(v)).sum()} values are missing"
        v = np.round(v).astype(np.int64)
        if not wide and (len(v) == 0 or (v.min() >= 0 and v.max() < 256)):
            self.cols.append(([name, 0, len(v), scale], v.astype(np.uint8).tobytes()))
            return
        d = np.diff(np.r_[0, v])
        z = np.where(d >= 0, d * 2, -d * 2 - 1).astype(np.uint32)
        n = 1 if not len(z) or z.max() < 256 else 2 if z.max() < 65536 else 3 if z.max() < 1 << 24 else 4
        self.cols.append(([name, n, len(v), scale], b"".join(((z >> (8 * k)) & 255).astype(np.uint8).tobytes() for k in range(n))))

    def write(self, path):
        head = json.dumps(dict(self.info, columns=[c for c, _ in self.cols]), separators=(",", ":"), ensure_ascii=False).encode()
        data = gz(struct.pack("<4sI", self.magic, len(head)) + head + b"".join(b for _, b in self.cols))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.with_suffix(".part").write_bytes(data)
        path.with_suffix(".part").replace(path)
        print(f"{path.name}: {len(data) / 1e6:.3f} MB", flush=True)
        return data


def timing(T, lamps):
    """The signals with their rounds. Also in the file that says what hangs over the streets, so that lamps and traffic agree."""
    T.add("signal.x", [s["at"][0] for s in lamps], 0.1, True)
    T.add("signal.y", [s["at"][1] for s in lamps], 0.1, True)
    T.add("signal.offset", [s["offset"] for s in lamps], 0.1, True)
    T.add("signal.phases", [len(s["phases"]) for s in lamps])
    T.add("phase.group", [p[0] for s in lamps for p in s["phases"]])
    for k, c in enumerate(("green", "yellow", "red")):
        T.add(f"phase.{c}", [p[k + 1] for s in lamps for p in s["phases"]], 0.2, True)


# Streets -----------------------------------------------------------------------------------------------------------


def streets():
    """One graph of all streets near the core and all main roads, with measured widths where there are any."""
    main, near = source.mains(), source.load(source.CORE)
    grown = shapely.box(source.CORE[0] - 200, source.CORE[1] - 200, source.CORE[2] + 200, source.CORE[3] + 200)
    roads = [w for w in near["roads"] if (c := graph.road_class(w["tags"])) and c != "pedestrian" and (w["tags"].get("highway") in source.MAINS or grown.intersects(shapely.box(*w["g"].bounds)))]
    seen = {w["id"] for w in roads}
    roads += [w for w in main["roads"] if w["id"] not in seen]
    E, nodes = graph.build(dict(roads=roads), source.CITY)
    graph.curves(E, nodes)
    print(len(E), "streets", round(sum(sections.length(e["p"]) for e in E) / 1000), "km", flush=True)
    kerbs = source.stage("core_kerbs", dict)
    core_edges, _ = source.stage("core_graph", dict)
    widths = sections.table(core_edges, kerbs)
    decks.trim(E, decks.river_bridges())
    b = source.CITY
    for e in E:  # the ground ends at the edge of the city box, and so do the streets
        if (e["p"].min(0) < np.array(b[:2]) + 8).any() or (e["p"].max(0) > np.array(b[2:]) - 8).any():
            e["level"] = None
    sections.assign(E, kerbs, widths)
    sections.limit_medians(E)
    changes.dress(E)
    sections.even(E)
    sections.join(E)
    return E, nodes, main["points"] + [p for p in near["points"] if p["id"] not in {q["id"] for q in main["points"]}]


def heights(E, nodes, found, renewed=True):
    """Stations of every street, see heights.stations. Downtown the finished surface tells the height."""
    from .wide import survey

    by = {e["id"]: e for e in E if e["level"] is not None}
    n = stations(by, {k: [x for x in v if x[0] in by] for k, v in nodes.items()}, surveyed(renewed), survey(), rail.city())
    print(n, "places with a jump in the ground passed at an even grade", flush=True)
    for e in by.values():
        k = found.get(e["key"])
        if k is None or len(k) < 2 or e["level"] > 0:
            continue
        t = e["st"][:, 0]
        inside = (t >= k[0, 0] - 0.1) & (t <= k[-1, 0] + 0.1)
        for c, sg in ((1, 1), (2, -1), (3, 1)):
            e["st"][:, c] = np.where(inside, sg * np.interp(t, k[:, 0], k[:, c]), e["st"][:, c])
        e["st"][:, 2:] = np.clip(e["st"][:, 2:], -0.12, 0.12)
    return by


def clearance(e, end, f, least):
    """How far from the junction the middle of e has left the pavement of f, or None where it never does."""
    S = arc(e["p"])[-1]
    t = np.arange(0, min(S, 170.0) + 1, 1.0)
    t = t[t <= S]
    q, _ = walk(e, t if end == 0 else S - t)
    d = shapely.distance(shapely.points(q), f["line"])
    w = f["half"] + least
    k = np.flatnonzero(d > w)
    return float(t[k[0]]) if len(k) else None


def room(E, a, b):
    """Metres that lanes need on both sides of a joint to find their places in the next block: none where all run straight on.
    `a`: (edge, end) that traffic arrives at, `b`: (edge, end) that it leaves from."""

    def places(i, k, arriving):
        e = E[i]
        d = (1 if k == 1 else -1) * (1 if arriving else -1)
        out = []
        for x, l in enumerate(e["lanes"]):
            if l["kind"] not in ("drive", "bike") or l["dir"] not in (0, d):
                continue
            p, q = e["tracks"][x][-k, 1], e["tracks"][x + 1][-k, 1]
            o = (p + q) / 2
            if l["dir"] == 0 and abs(q - p) > 4.4:
                o += d * abs(q - p) / 4
            out.append((l["kind"], o * d))
        return sorted(out)

    p, q = places(*a, True), places(*b, False)
    if len(p) == len(q) and all(x[0] == y[0] and abs(x[1] - y[1]) < 0.7 for x, y in zip(p, q)):
        return 0.0
    if not p or not q:
        return 0.0
    most = 24.0 if E[a[0]]["cls"] in FAST else 13.0
    return min(most, 0.35 * E[a[0]]["length"], 0.35 * E[b[0]]["length"])


def trims(E, nodes, control, ends, stops):
    """Where lanes end and begin again on both sides of every junction: (edge, end) -> (stop, start) from the node."""
    for e in E.values():
        e["line"] = shapely.LineString(e["p"])
        e["half"] = (float(at(e["L"], e["length"] / 2)) + float(at(e["R"], e["length"] / 2))) / 2
    out, moved = {}, {}
    by = {e["key"]: i for i, e in E.items()}
    for (key, end), (s, _, (last, x)) in stops.items():
        if (key, end) != (last, x) and key in by and last in by:
            control.move((by[last], x), (by[key], end))
            moved[(by[key], end)] = s if end == 0 else E[by[key]]["length"] - s
    for n, arms in nodes.items():
        real = [(i, k) for i, k in arms if i in E and drivable(E[i])]
        for i, k in real:
            e = E[i]
            S = e["length"]
            if len(real) < 2:
                out[(i, k)] = (min(4.0, 0.3 * S), min(4.0, 0.3 * S))
                continue
            on = e["next"][k] if e["next"][k] and e["next"][k][0] in E else None
            others = [(j, m) for j, m in real if (j, m) != (i, k) and (j, m) != on]
            past = (room(E, (i, k), on), room(E, on, (i, k))) if on and drivable(E[on[0]]) and on != (i, k) else (0.0, 0.0)
            if not others:
                out[(i, k)] = past
                continue
            fast = e["cls"] in FAST and all(E[j]["cls"] in FAST for j, _ in real)
            if fast and on and rank(E[on[0]]) >= max(rank(E[j]) for j, _ in others) and rank(e) >= max(rank(E[j]) for j, _ in others):
                out[(i, k)] = past  # traffic on the main road never stops for a ramp
                continue
            minor = max(rank(E[j]) for j, _ in others) < 2 <= rank(e)
            if minor:
                out[(i, k)] = past if on else (3.0, 3.0)
                continue
            d = [clearance(e, k, E[j], e["half"] * 0.55 if fast else 1.6) for j, m in others if rank(E[j]) >= min(2, rank(e))]
            d = [x for x in d if x is not None]
            z = max(d) if d else min(S, 60.0)
            if not fast:  # two aisles that run side by side for a while still part at their joint
                z = min(z, 26.0 if rank(e) < 5 else 40.0)
            s = z + (0.0 if fast else 1.0)
            if (e["key"], k) in ends and not fast:
                a = ends[(e["key"], k)]
                z = planar.reach(E, nodes, [(i, k)], max(a if k == 0 else S - a, 0.0))
                s = z + 0.9
            if (e["key"], k) in stops:
                a = stops[(e["key"], k)][0]
                s = a if k == 0 else S - a
            elif s > S - 1.5 and S < 20 and control.ends.get((i, k)) in ("signal", "stop"):
                back = e["next"][1 - k]
                if back and back[0] in E and E[back[0]]["length"] > 12 and not any(rank(E[j]) >= 2 for j, m in nodes[e["b" if k == 0 else "a"]] if j in E and (j, m) not in ((i, 1 - k), tuple(back))):
                    control.move((i, k), tuple(back))
                    moved[tuple(back)] = max(s - S, 0.5)
            out[(i, k)] = (float(s), float(z))
    for k, s in moved.items():
        out[k] = (float(s), out.get(k, (0.0, 0.0))[1])
    # short streets keep at least a little of themselves
    for i, e in E.items():
        a, b = out.get((i, 0), (0.0, 0.0)), out.get((i, 1), (0.0, 0.0))
        S = e["length"]
        for x, y in ((0, 1), (1, 0)):  # start of the forward lanes and their end, then the way back
            u, v = a[1 - x], b[1 - y]
            if u + v > S - 1.5:
                f = max(S - 1.5, 0.2 * S) / max(u + v, 1e-6)
                u, v = u * f, v * f
            a = tuple(u if q == 1 - x else w for q, w in enumerate(a))
            b = tuple(v if q == 1 - y else w for q, w in enumerate(b))
        out[(i, 0)], out[(i, 1)] = a, b
    return out


def lanes_of(E, trim, control):
    """All lanes with their direction, offsets at both ends and in the middle, and where they begin and end."""
    L = []
    for i, e in E.items():
        if not drivable(e):
            continue
        S = e["length"]
        a, b = trim.get((i, 0), (0.0, 0.0)), trim.get((i, 1), (0.0, 0.0))
        forward, back = (a[1], S - b[0]), (a[0], S - b[1])  # arc lengths covered by either direction
        tr = e["tracks"]
        mid = lambda x: (tr[x][:, 1] + tr[x + 1][:, 1]) / 2
        rows = []
        for x, l in enumerate(e["lanes"]):
            if l["kind"] not in ("drive", "bike"):
                continue
            o, w = mid(x), float(abs(tr[x + 1][1, 1] - tr[x][1, 1]))
            o = np.array([o[0], np.median(o) if "drawn" in e else o[1], o[-1]])
            if l["dir"] == 0:
                q = 0.25 * w if w > 4.4 else 0.0
                rows += [(-1, o - q, w / 2 if q else w, l), (1, o + q, w / 2 if q else w, l)]
            else:
                rows.append((l["dir"], o, w, l))
        for d, o, w, l in rows:
            s = forward if d > 0 else back
            L.append(dict(id=len(L), edge=i, dir=d, off=o, width=w, kind=BIKE if l["kind"] == "bike" else DRIVE, turn=l["turn"], span=s, end=1 if d > 0 else 0, links=[]))
    return L


def pose(E, l, last):
    """Place and direction of travel at the end (last) or beginning of a lane."""
    e = E[l["edge"]]
    s = l["span"][1 if (l["dir"] > 0) == last else 0]
    S = e["length"]
    taper = min(28.0, S * 0.4)
    o = np.interp(s, [0, taper, S - taper, S], [l["off"][0], l["off"][1], l["off"][1], l["off"][2]])
    q, m = walk(e, np.array([s]), np.array([o]))
    u = np.array([-m[0, 1], m[0, 0]]) * l["dir"]
    return q[0], u


def banned():
    """Turns forbidden by signs, from Overture: {(from way, to way): [places]}"""

    def make():
        import duckdb
        import pyproj

        from common import LOCAL_CRS

        db = duckdb.connect()
        db.execute("SET memory_limit='600MB'")
        db.execute("LOAD spatial")
        f = f"{RAW}/overture/segment.parquet"
        rows = db.execute(f"select id, sources, prohibited_transitions from '{f}' where subtype = 'road' and prohibited_transitions is not null").fetchall()
        way = lambda src: next((int(s["record_id"][1:].split("@")[0]) for s in src if s["record_id"] and s["record_id"][0] == "w"), None)
        want = {t["sequence"][-1]["segment_id"] for r in rows for t in r[2]}
        joints = {t["sequence"][0]["connector_id"] for r in rows for t in r[2]}
        to = {i: way(s) for i, s in db.execute(f"select id, sources from '{f}' where id in (select unnest(?))", [list(want)]).fetchall()}
        P = db.execute(f"select id, ST_X(geometry), ST_Y(geometry) from '{RAW}/overture/connector.parquet' where id in (select unnest(?))", [list(joints)]).fetchall()
        T = pyproj.Transformer.from_crs("EPSG:4326", LOCAL_CRS, always_xy=True)
        P = {i: np.array(T.transform(x, y)) + source.SHIFT for i, x, y in P}
        out = {}
        for i, src, ts in rows:
            for t in ts:
                a, b = way(src), to.get(t["sequence"][-1]["segment_id"])
                p = P.get(t["sequence"][0]["connector_id"])
                if a and b and p is not None and not (t["when"] or {}).get("during"):
                    out.setdefault((a, b), []).append(p)
        return out

    return source.stage("banned_turns", make)


SIDES = {LEFT: ("left", "slight_left", "sharp_left", "merge_to_left"), RIGHT: ("right", "slight_right", "sharp_right", "merge_to_right"), THROUGH: ("through", "merge_to_left", "merge_to_right")}


def links(E, nodes, L):
    """Joins lanes through every junction: which lane leads into which, and what kind of turn that is."""
    no = banned()
    into, out = {}, {}
    for l in L:
        if l["kind"] == DRIVE:
            into.setdefault((l["edge"], l["end"]), []).append(l)
            out.setdefault((l["edge"], 1 - l["end"]), []).append(l)
    for v in (into, out):
        for k in v:  # from left to right as the driver sees them
            v[k].sort(key=lambda l: l["off"][1] * l["dir"])
    dead = 0
    for n, arms in nodes.items():
        arms = [(i, k) for i, k in arms if i in E and drivable(E[i])]
        for i, k in arms:
            here = into.get((i, k))
            if not here:
                continue
            e = E[i]
            v = -graph.leaving(e, k, 20.0)
            c = e["p"][0 if k == 0 else -1]
            goals = []
            for j, m in arms:
                if j == i or not out.get((j, m)):  # nor back into the other end of a loop
                    continue
                if any(np.hypot(*(p - c)) < 12 for p in no.get((e["way"], E[j]["way"]), [])):
                    continue
                u = graph.leaving(E[j], m, 20.0)
                goals.append([float(np.degrees(np.arctan2(v[0] * u[1] - v[1] * u[0], v @ u))), (j, m)])
            on = e["next"][k]
            sharp = [g for g in goals if abs(g[0]) > 155]
            if len(goals) > len(sharp):
                goals = [g for g in goals if abs(g[0]) <= 155]
            if not goals:
                if out.get((i, k)):  # the end of the road: turn round
                    for a in here[:1]:
                        a["links"].append((out[(i, k)][0]["id"], BACK))
                dead += 1
                continue
            ahead = next((g for g in goals if g[1] == on), None) or min(goals, key=lambda g: abs(g[0]))
            if abs(ahead[0]) > 50:
                ahead = None
            kinds = {}
            for g in goals:
                t = THROUGH if g is ahead else LEFT if g[0] > (ahead[0] if ahead else 0) else RIGHT
                if t != THROUGH and abs(g[0]) < 50 and ahead is not None and abs(g[0] - ahead[0]) < 50 and E[g[1][0]]["cls"] not in FAST and rank(E[g[1][0]]) >= 2 and len(goals) < 3 and rank(E[g[1][0]]) == rank(E[ahead[1][0]]):
                    pass
                kinds.setdefault(t, []).append(g)
            if len(goals) == 1 and len(arms) == 2:
                kinds = {ON: goals}
            tagged = any(l["turn"] for l in here)
            for t, gs in kinds.items():
                for q, (_, arm) in enumerate(sorted(gs, key=lambda g: g[0], reverse=True)):
                    there = out[arm]
                    if t in (THROUGH, ON):
                        ok = [l for l in here if not l["turn"] or not tagged or l["turn"] & set(SIDES[THROUGH])] or here
                        if t == ON or len(here) <= len(there) and all(rank(E[j]) < 2 for j, m in arms if (j, m) not in ((i, k), arm)):
                            ok = here  # arrows speak of the next real junction, not of a joint in the map or of an alley
                        across(E, ok, there, t)
                        continue
                    ok = [l for l in here if l["turn"] & set(SIDES[t])] if tagged else []
                    if not ok:
                        many = len(here) > 1 and THROUGH not in kinds
                        half = max(1, len(here) // 2) if many else 1
                        ok = here[:half] if t == LEFT else here[-half:]
                    if t == LEFT:
                        for z, a in enumerate(ok):
                            a["links"].append((there[min(z, len(there) - 1)]["id"], t))
                    else:
                        for z, a in enumerate(ok[::-1]):
                            a["links"].append((there[max(len(there) - 1 - z, 0)]["id"], t))
    for l in L:
        l["links"] = list(dict.fromkeys(l["links"]))
        # a turn lane that the map marks although no street leaves there goes straight on
        if l["kind"] == DRIVE and not l["links"]:
            mates = [m for m in into[(l["edge"], l["end"])] if m["links"]]
            if mates:
                m = min(mates, key=lambda m: abs(m["off"][1] - l["off"][1]))
                l["links"] = [m["links"][0 if l["off"][1] * l["dir"] < m["off"][1] * m["dir"] else -1]]
    print("links", sum(len(l["links"]) for l in L), "dead ends", dead, flush=True)
    for l in L:  # bicycle lanes run on where the next block has one
        if l["kind"] == BIKE:
            on = E[l["edge"]]["next"][l["end"]]
            if on and on[0] in E:
                m = [x for x in L_by(L, on[0]) if x["kind"] == BIKE and x["end"] == 1 - on[1]]
                if m:
                    l["links"] = [(m[0]["id"], THROUGH)]


def L_by(L, edge, _cache={}):
    if _cache.get("of") is not L:
        _cache.clear()
        _cache["of"] = L
        for l in L:
            _cache.setdefault(l["edge"], []).append(l)
    return _cache.get(edge, [])


def across(E, ok, there, t):
    """Lanes that go straight on: every lane finds the nearest one ahead, and no lane ahead stays empty."""
    P = [pose(E, l, True) for l in ok]
    Q = [pose(E, l, False) for l in there]
    d = np.array([[abs((q - p) @ np.array([u[1], -u[0]])) if (q - p) @ u > -1 else np.hypot(*(q - p)) for q, _ in Q] for p, u in P])
    n, m = d.shape
    if n <= m:  # keep the order; extra lanes ahead open beside the outer ones
        best = min(range(m - n + 1), key=lambda s: sum(d[k, k + s] for k in range(n)))
        for k in range(n):
            ok[k]["links"].append((there[k + best]["id"], t))
        for j in range(m):
            if j < best:
                ok[0]["links"].append((there[j]["id"], t))
            elif j >= best + n:
                ok[-1]["links"].append((there[j]["id"], t))
    else:
        best = min(range(n - m + 1), key=lambda s: sum(d[k + s, k] for k in range(m)))
        for k in range(n):
            ok[k]["links"].append((there[min(max(k - best, 0), m - 1)]["id"], t))


# Signals -----------------------------------------------------------------------------------------------------------


def signals(E, control, L):
    """Phases of every signal. Which streets run together follows from their directions; the timing is typical, not surveyed."""
    lit = {}
    for (i, end), k in control.ends.items():
        if k == "signal" and i in E:
            lit.setdefault(control.group[control.junction(i, end)], []).append((i, end))
    out, group = [], {}
    place = {n: q for e in E.values() for n, q in ((e["a"], e["p"][0]), (e["b"], e["p"][-1]))}
    own = lambda l: "left" in l["turn"] and "through" not in l["turn"] if l["turn"] else (l["edge"], l["end"]) in control.meets and l["links"] and all(t == LEFT for _, t in l["links"])
    for g, arms in sorted(lit.items()):
        P = np.array([place[control.junction(i, end)] for i, end in arms])
        turn = np.array([np.degrees(np.arctan2(*(-graph.leaving(E[i], end, 25.0))[::-1])) for i, end in arms])
        order = sorted(range(len(arms)), key=lambda x: -rank(E[arms[x][0]]))
        axes = []  # headings of the streets that share a phase
        which = {}
        for x in order:
            a = turn[x] % 180
            for y, b in enumerate(axes):
                if abs((a - b + 90) % 180 - 90) < 40:
                    which[x] = y
                    break
            else:
                if len(axes) < 3:
                    axes.append(a)
                    which[x] = len(axes) - 1
                else:
                    which[x] = min(range(3), key=lambda y: abs((a - axes[y] + 90) % 180 - 90))
        c = P.mean(0)
        down = bool(shapely.contains_xy(CBD, *c))
        phases = []
        for y in range(len(axes)):
            mine = [arms[x] for x in which if which[x] == y]
            pocket = [(i, end) for i, end in mine if any(l["end"] == end and l["kind"] == DRIVE and own(l) for l in L_by(L, i))]
            r = max(rank(E[i]) for i, _ in mine)
            if pocket and r >= 6 and len(axes) > 1:
                phases.append((2 * y + 1, 9 if down else 12, 3.0, 1.0))
            green = (24 if down else 30) + 5 * max(0, r - 5) if y == 0 else (20 if down else 18) + 3 * max(0, r - 4)
            phases.append((2 * y, green, 3.6 if r < 7 else 4.2, 1.6))
        if len(axes) == 1:  # a crossing for people in the middle of a block
            phases.append((6, 18, 3.0, 2.0))
        total = sum(sum(p[1:]) for p in phases)
        # downtown and along the main roads the lights share one cycle, so that a green wave can run
        cycle = 80.0 if down else 110.0
        if len(phases) > 3 or total > cycle:
            cycle = max(cycle, 120.0 if not down else 90.0)
        extra = (cycle - total) / sum(1 for p in phases if p[0] % 2 == 0)
        phases = [(k, max(7.0, gr + (extra if k % 2 == 0 else 0)), ye, re) for k, gr, ye, re in phases]
        cycle = sum(sum(p[1:]) for p in phases)
        u = np.array([np.cos(np.radians(axes[0])), np.sin(np.radians(axes[0]))])
        offset = (c @ u) / (28 * MPH if down else 38 * MPH) % cycle
        out.append(dict(at=c, cycle=cycle, offset=float(offset), phases=phases, axes=axes))
        for x, y in which.items():
            group[arms[x]] = (len(out) - 1, y)
    return out, group


# Tracks ------------------------------------------------------------------------------------------------------------


def tracks(parts):
    """Track lines at the top of the rail; where rails lie in the street, at the height of the street."""
    R = rail.city()
    top = [l["h"] + rail.HEAD for l in R.lines]
    for part in parts:
        for k, s, h in part.get("inlaid", []):
            l = R.lines[k]
            m = (l["s"] >= s[0] - 0.01) & (l["s"] <= s[-1] + 0.01)
            own, paving = l["h"][m], np.interp(l["s"][m], s, h)
            if rail.kind(R.edges[l["who"][0]]["tags"]) == rail.TRAM and m.any():  # beware of the paving of a lower street
                if np.median(own - paving) > 2:
                    continue
                paving = flush(own, paving)
            top[k][m] = paving
    # ramps between ties and paving: a rail bends slowly
    for k, l in enumerate(R.lines):
        t = np.arange(0, l["s"][-1] + 1.0, 1.0)
        v = np.interp(t, l["s"], top[k])
        w = np.convolve(np.pad(v, 4, mode="edge"), np.ones(9) / 9, "valid")
        top[k] = np.interp(l["s"], t, w)
    return R, top


def ruler(p, keep, steps):
    """Turns metres on the plan of a line into metres as the browser counts them: from point to point of what is written
    (`keep`, rounded to `steps`), uphill and downhill. On forty kilometres of track that makes a metre or two."""
    q = np.round(p[keep] / steps) * steps
    s, m = arc(p[:, :2])[keep], np.r_[0, np.cumsum(np.sqrt((np.diff(q, axis=0) ** 2).sum(1)))]
    return lambda x: float(np.interp(x, s, m))


def switches(R):
    """Where one line ends at another: (line, end) runs on into (line, s) forwards or backwards."""
    place = {}
    for k, l in enumerate(R.lines):
        line = shapely.LineString(l["p"])
        s0 = 0.0
        for i, fwd in l["chain"]:
            p = R.edges[i]["p"]
            S = float(arc(p)[-1])
            # the finished line is a little smoother than the mapped one: look for both ends on it
            ends = []
            for q, guess in ((p[0], s0 if fwd else s0 + S), (p[-1], s0 + S if fwd else s0)):
                a, b = max(guess - 25, 0), min(guess + 25, l["s"][-1])
                near = shapely.ops.substring(line, a, b) if b - a > 0.01 else shapely.Point(q)
                ends.append(a + float(shapely.line_locate_point(near, shapely.Point(q))) if near.geom_type == "LineString" else guess)
            place[i] = (k, ends, fwd)
            s0 += S

    def ending(k, s, j, t):
        """If line k ends at s: that very end, and the place on line j where it lies."""
        l = R.lines[k]
        end = 0.0 if s < 3 else l["s"][-1] if l["s"][-1] - s < 3 else None
        if end is None:
            return None
        q = shapely.Point(l["p"][0 if end == 0 else -1])
        g = shapely.LineString(R.lines[j]["p"])
        on = float(shapely.line_locate_point(g, q))
        return (end, on) if g.distance(q) < 0.3 and abs(on - t) < 5 else None

    out = set()
    for a, bs in R.next.items():
        for b in bs:
            if a[0] not in place or b[0] not in place or R.through.get(a) == b:
                continue
            x, y = place[a[0]], place[b[0]]
            s, t = x[1][a[1]], y[1][b[1]]
            if e := ending(x[0], s, y[0], t):
                s, t = e
            elif e := ending(y[0], t, x[0], s):
                t, s = e
            # leaving a through its end; running into b away from that end
            out.add((x[0], round(s, 2), 1 if (a[1] == 1) == x[2] else 0, y[0], round(t, 2), 1 if (b[1] == 0) == y[2] else 0))
    return sorted(out)


def level_crossings(E, points, R, top):
    """Streets across open track: where the gates stand and which tracks they guard."""
    tags = {p["id"]: p["tags"] for p in points if p["tags"].get("railway") == "level_crossing"}
    ids = [i for i, e in E.items() if e["level"] == 0 and rank(e) >= 1 and drivable(e)]
    tree = shapely.STRtree(np.array([E[i]["line"] for i in ids], dtype=object))
    hits = {}
    for k, l in enumerate(R.lines):
        g = shapely.LineString(l["p"])
        for j in tree.query(g, predicate="intersects"):
            for x in shapely.get_parts(shapely.intersection(g, tree.geometries[j])):
                if x.geom_type != "Point":
                    x = shapely.centroid(x)
                s = float(shapely.line_locate_point(g, x))
                w = l["who"][min(int(np.searchsorted(l["s"], s)), len(l["who"]) - 1)]
                r = R.edges[w]
                if r["level"] != 0 or rail.kind(r["tags"]) == rail.TRAM:
                    continue
                hits.setdefault(ids[j], []).append((float(shapely.line_locate_point(tree.geometries[j], x)), k, s, r["tags"]))
    out = []
    for i, v in hits.items():
        e = E[i]
        v.sort(key=lambda x: x[0])
        groups = [[v[0]]]
        for x in v[1:]:
            (groups[-1].append(x) if x[0] - groups[-1][-1][0] < 30 else groups.append([x]))
        for g in groups:
            t = next((tags[n] for n in e["ids"] if n in tags), {})
            main = any(rail.kind(x[3]) == rail.MAIN for x in g)
            bar = t.get("crossing:barrier")
            gates = bar not in ("no", None) or bar is None and main and rank(e) >= 3
            lamps = gates or t.get("crossing:light") == "yes" or t.get("crossing:light") is None and (main and rank(e) >= 2 or rank(e) >= 5)
            for d, s0 in ((1, g[0][0]), (-1, g[-1][0])):
                mine = [l for l in L_by(LANES, i) if l["dir"] == d and l["kind"] == DRIVE]
                if not mine:
                    continue
                s = float(np.clip(s0 - d * 4.6, 0, e["length"]))
                edge = at(e["R"], s) + 1.2 if d > 0 else -at(e["L"], s) - 1.2
                lo = min(l["off"][1] - l["width"] / 2 for l in mine) if d > 0 else max(l["off"][1] + l["width"] / 2 for l in mine)
                p, m = walk(e, np.array([s]), np.array([edge]))
                u = np.array([-m[0, 1], m[0, 0]]) * d
                out.append(dict(edge=i, dir=d, s=s, at=p[0], heading=np.arctan2(u[0], u[1]) % (2 * np.pi), reach=float(abs(edge - lo)), gates=gates, lamps=lamps, tracks=[(x[1], x[2]) for x in g]))
    return out


LANES = []


# All of it ---------------------------------------------------------------------------------------------------------


def joints(E, L):
    """The lanes of the river bridges begin and end where ours do: (their name, our lane, whether they lead to us)."""
    theirs = json.loads((decks.EXTENTS.parents[2] / "src" / "city" / "crossings.json").read_text())["lanes"]
    fed = {n for l in theirs for n in l["next"]}
    live = [l for l in L if l["kind"] == DRIVE]
    A, B = [pose(E, l, False) for l in live], [pose(E, l, True) for l in live]
    ta, tb = cKDTree([p for p, _ in A]), cKDTree([p for p, _ in B])
    out = []
    for l in theirs:
        P = np.array(l["points"])
        for leaves, tree, poses in ((True, ta, A), (False, tb, B)):
            if leaves and (l["next"] or "joins" in l) or not leaves and (l["id"] in fed or "leaves" in l):
                continue  # goes on, or branches off another lane, on the bridge itself
            p = P[-1, :2] if leaves else P[0, :2]
            u = P[-1, :2] - P[-2, :2] if leaves else P[1, :2] - P[0, :2]
            u /= np.hypot(*u)
            near = [k for k in tree.query_ball_point(p, 45) if poses[k][1] @ u > 0.8]
            if not near:
                print("  bridge lane", l["id"], "leaves" if leaves else "enters", "without a partner", p.round(), flush=True)
                continue
            # sideways distance counts most
            cost = lambda k: abs((poses[k][0] - p) @ np.array([u[1], -u[0]])) + 0.15 * abs((poses[k][0] - p) @ u)
            k = min(near, key=cost)
            out.append((l["id"], live[k]["id"], leaves, float(np.hypot(*(poses[k][0] - p)))))
    return out


def build(parts):
    """`parts`: what every core block told about its streets (see Core.traffic)."""
    global LANES
    found, ends, stops = {}, {}, {}
    for p in parts:
        for k, v in p.get("roads", {}).items():
            found.setdefault(k, []).append(v)
        ends.update(p.get("ends", {}))
        stops.update(p.get("stops", {}))
    found = {k: (q := np.concatenate(v))[np.argsort(q[:, 0], kind="stable")] for k, v in found.items()}
    E, nodes, points = streets()
    E = heights(E, nodes, found)
    nodes = {k: [x for x in v if x[0] in E] for k, v in nodes.items()}
    nodes = {k: v for k, v in nodes.items() if v}
    control = Control(dict(points=points), E, nodes)
    trim = trims(E, nodes, control, ends, stops)
    L = LANES = lanes_of(E, trim, control)
    links(E, nodes, L)
    lane = {l["id"]: l for l in L}
    for l in L:  # whoever waits on the piece before the last one already knows that the lane only turns left
        if (l["edge"], l["end"]) in control.meets:
            l["links"] = [(j, LEFT if lane[j]["links"] and all(x == LEFT for _, x in lane[j]["links"]) else t) for j, t in l["links"]]
    print(len(L), "lanes,", len(control.meets), "stop lines before a stub", flush=True)
    lamps, group = signals(E, control, L)
    print(len(lamps), "signals", flush=True)
    R, top = tracks(parts)
    gates = level_crossings(E, points, R, top)
    print(len(gates), "approaches to level crossings", flush=True)
    write(E, nodes, control, L, lamps, group, R, top, gates, points)
    parking(parts)
    overhead(parts)
    people = walks(parts, E, lamps, {**group, **{old: group[k] for old, k in control.stubs.items() if k in group}})
    signs.gather(E, control, L, lamps, group, people, pose)
    return E, L


def write(E, nodes, control, L, lamps, group, R, top, gates, points):
    ids = list(E)
    num = {i: k for k, i in enumerate(ids)}
    names = {"": 0}
    T = Table(b"MNT1", note="Streets, lanes, signals and tracks. Written by pipeline/roads/network.py, read by src/city/network.ts.")
    # streets
    pts, count = [], []
    for i in ids:
        e = E[i]
        q, _ = walk(e, e["st"][:, 0])
        k = thin(np.column_stack([q, e["st"][:, 1], e["st"][:, 2:] * 4]), np.array([0.09, 0.09, 0.04, 0.12, 0.12]))
        pts.append(np.column_stack([q, e["st"][:, 1:]])[k])
        count.append(len(k))
    pts = np.vstack(pts)
    joint = {n: k for k, n in enumerate(nodes)}
    T.add("street.points", count)
    T.add("street.class", [CODE[E[i]["cls"]] for i in ids])
    T.add("street.mph", [min(round(graph.number(E[i]["tags"].get("maxspeed"), 0) or CLASSES[E[i]["cls"]][4]), 255) for i in ids])
    T.add("street.flags", [(1 if E[i]["oneway"] else 0) | (2 if E[i]["level"] > 0 else 0) | (4 if E[i]["tags"].get("access") in ("private", "no", "customers") else 0) | (8 if core_has(E[i]) else 0) for i in ids])
    T.add("street.name", [names.setdefault(E[i]["tags"].get("name") or E[i]["tags"].get("ref") or "", len(names)) for i in ids], wide=True)
    T.add("street.from", [joint[E[i]["a"]] for i in ids], wide=True)
    T.add("street.to", [joint[E[i]["b"]] for i in ids], wide=True)
    T.add("street.left", [at(E[i]["L"], E[i]["length"] / 2) for i in ids], 0.05)
    T.add("street.right", [at(E[i]["R"], E[i]["length"] / 2) for i in ids], 0.05)
    T.add("point.x", pts[:, 0], 0.04, True)
    T.add("point.y", pts[:, 1], 0.04, True)
    T.add("point.h", pts[:, 2], 0.02, True)
    T.add("point.left", np.round(pts[:, 3] * 100) * 2 + 128)  # half the steps the file knows, which packs better
    T.add("point.right", np.round(pts[:, 4] * 100) * 2 + 128)
    # lanes, in the order of their streets
    order = sorted(range(len(L)), key=lambda k: (num[L[k]["edge"]], k))
    new = {L[k]["id"]: n for n, k in enumerate(order)}
    L = [L[k] for k in order]
    T.add("lane.street", [num[l["edge"]] for l in L], wide=True)
    T.add("lane.back", [l["dir"] < 0 for l in L])
    T.add("lane.kind", [l["kind"] for l in L])
    T.add("lane.width", [min(l["width"], 12) for l in L], 0.05)
    for k, c in enumerate(("start", "middle", "end")):
        T.add(f"lane.{c}", [l["off"][k] for l in L], 0.02, True)
    T.add("lane.first", [l["span"][0] for l in L], 0.05, True)
    T.add("lane.last", [E[l["edge"]]["length"] - l["span"][1] for l in L], 0.05, True)
    word = {"signal": SIGNAL, "stop": STOP, "yield": YIELD, None: FREE}
    T.add("lane.control", [word[control.ends.get((l["edge"], l["end"]))] for l in L])
    lit = [group.get((l["edge"], l["end"]), (-1, 0)) for l in L]
    T.add("lane.signal", [g[0] + 1 for g in lit], wide=True)
    T.add("lane.axis", [g[1] for g in lit])
    T.add("lane.links", [len(l["links"]) for l in L])
    T.add("link.to", [new[j] for l in L for j, _ in l["links"]], wide=True)
    T.add("link.turn", [t for l in L for _, t in l["links"]])
    # signals
    timing(T, lamps)
    # tracks
    who = [R.edges[l["who"][len(l["who"]) // 2]]["tags"] for l in R.lines]
    keep = [thin(np.column_stack([l["p"], h]), np.array([0.04, 0.04, 0.03])) for l, h in zip(R.lines, top)]
    T.add("track.points", [len(k) for k in keep], wide=True)
    T.add("track.kind", [rail.kind(t) for t in who])
    T.add("track.mph", [min(rail.speed(t), 255) for t in who])
    T.add("track.name", [names.setdefault(t.get("operator") or t.get("owner") or "", len(names)) for t in who], wide=True)
    T.add("track.line", [names.setdefault(t.get("name") or "", len(names)) for t in who], wide=True)
    P = np.vstack([np.column_stack([l["p"], h])[k] for l, h, k in zip(R.lines, top, keep)])
    T.add("rail.x", P[:, 0], 0.02, True)
    T.add("rail.y", P[:, 1], 0.02, True)
    T.add("rail.h", P[:, 2], 0.01, True)
    on = [ruler(np.column_stack([l["p"], h]), k, np.array([0.02, 0.02, 0.01])) for l, h, k in zip(R.lines, top, keep)]
    sw = [(a, on[a](s), f, b, on[b](t), g) for a, s, f, b, t, g in switches(R)]
    for k, c in enumerate(("track", "at", "forward", "to", "enter", "onward")):
        T.add(f"switch.{c}", [x[k] for x in sw], 0.02 if c in ("at", "enter") else 1.0, True)
    # gates
    T.add("gate.street", [num[g["edge"]] for g in gates], wide=True)
    T.add("gate.back", [g["dir"] < 0 for g in gates])
    T.add("gate.s", [g["s"] for g in gates], 0.05, True)
    T.add("gate.x", [g["at"][0] for g in gates], 0.02, True)
    T.add("gate.y", [g["at"][1] for g in gates], 0.02, True)
    H = source.Raster("ground/r1_4m.tif", keep=60, fix=functools.partial(earthworks.renew, zero=GAUGE_ZERO))
    T.add("gate.h", H(np.array([g["at"][0] for g in gates]), np.array([g["at"][1] for g in gates])) - GAUGE_ZERO if gates else [], 0.01, True)
    T.add("gate.heading", [g["heading"] for g in gates], 0.001, True)
    T.add("gate.reach", [min(g["reach"], 12.0) for g in gates], 0.05)
    T.add("gate.flags", [(1 if g["gates"] else 0) | (2 if g["lamps"] else 0) for g in gates])
    T.add("gate.tracks", [len(g["tracks"]) for g in gates])
    T.add("guard.track", [k for g in gates for k, _ in g["tracks"]], wide=True)
    T.add("guard.at", [on[k](s) for g in gates for k, s in g["tracks"]], 0.05, True)
    # trolley stops
    S = stops_of(R, points)
    T.add("stop.track", [s[0] for s in S], wide=True)
    T.add("stop.at", [on[s[0]](s[1]) for s in S], 0.05, True)
    T.add("stop.name", [names.setdefault(s[2], len(names)) for s in S], wide=True)
    b = joints(E, L)
    T.info["bridges"] = [dict(lane=a, ours=new[k], leaves=x) for a, k, x, _ in b]
    print("bridge joints", len(b), "largest gap", round(max((x[3] for x in b), default=0), 1), "m", flush=True)
    T.info["names"] = list(names)
    T.write(OUT / "roads" / "network.bin")


def core_has(e):
    x0, y0, x1, y1 = (v * 640.0 - 40960.0 for v in core.TILES)
    c = e["p"][len(e["p"]) // 2]
    return x0 <= c[0] < x1 and y0 <= c[1] < y1


def stops_of(R, points):
    """Trolley stops on their tracks: (track, metres, name)."""
    lines = [(k, shapely.LineString(l["p"])) for k, l in enumerate(R.lines) if rail.kind(R.edges[l["who"][0]]["tags"]) == rail.TRAM]
    if not lines:
        return []
    tree = shapely.STRtree(np.array([g for _, g in lines], dtype=object))
    out = []
    for p in points:
        if p["tags"].get("railway") != "tram_stop":
            continue
        j = int(tree.nearest(p["g"]))
        if tree.geometries[j].distance(p["g"]) < 12:
            out.append((lines[j][0], float(shapely.line_locate_point(tree.geometries[j], p["g"])), p["tags"].get("name", "")))
    return sorted(out)


# Parked cars and people --------------------------------------------------------------------------------------------


def curve_order(p):
    """Order along a space-filling curve: neighbours in the file are neighbours in town, which packs well."""
    q = np.clip((np.asarray(p) + 41000) / 20, 0, 4095).astype(np.int64)
    k = np.zeros(len(q), np.int64)
    for b in range(12):
        k |= ((q[:, 0] >> b) & 1) << (2 * b) | ((q[:, 1] >> b) & 1) << (2 * b + 1)
    return np.argsort(k, kind="stable")


def parking(parts):
    """Places along kerbs, stalls that the map draws one by one, and rows of stalls found in the picture."""
    T = Table(b"MNT1", note="Places for parked cars downtown. Written by pipeline/roads/network.py, read by src/city/network.ts.")
    for name, key in (("kerb", "kerbside"), ("bay", "places")):
        v = [x for p in parts for x in p.get(key, [])]
        v = [v[k] for k in curve_order(np.array([x[0] for x in v]))] if v else []
        T.add(name + ".x", [x[0][0] for x in v], 0.05, True)
        T.add(name + ".y", [x[0][1] for x in v], 0.05, True)
        T.add(name + ".h", [x[2] for x in v], 0.02, True)
        T.add(name + ".heading", [(np.pi / 2 - x[1]) % (2 * np.pi) for x in v], 0.01, True)
    v = [x for p in parts for x in p.get("rows", [])]
    v = [v[k] for k in curve_order(np.array([x[0] for x in v]))] if v else []
    T.add("row.stalls", [x[3] for x in v])
    for k, c in enumerate("ab"):
        T.add(f"row.{c}x", [x[k][0] for x in v], 0.05, True)
        T.add(f"row.{c}y", [x[k][1] for x in v], 0.05, True)
        T.add(f"row.{c}h", [x[5][k] for x in v], 0.02, True)
    T.add("row.zx", [x[2][0] - x[0][0] for x in v], 0.02, True)
    T.add("row.zy", [x[2][1] - x[0][1] for x in v], 0.02, True)
    print("parking places", sum(len(p.get("kerbside", [])) + len(p.get("places", [])) for p in parts), "along kerbs and on the map,", sum(x[3] for x in v), "stalls in", len(v), "rows", flush=True)
    T.write(OUT / "roads" / "parking.bin")


def overhead(parts):
    """Contact wire of the trolley from support to support, and the arms and stays that hold it."""
    T = Table(b"MNT1", note="Overhead line of the trolley, metres. Written by pipeline/roads/network.py, read by src/world/Roads.ts.")
    held = {}
    for p in parts:
        for k, s, q, h in p.get("wire", []):
            held.setdefault(k, []).append((s, *q, h))
    spans, ends = [], []
    for v in held.values():
        v = np.array(sorted(v))
        ends += [v[0, 1:], v[-1, 1:]]
        spans += [np.r_[a, b, 0.0058] for a, b in zip(v[:, 1:], v[1:, 1:]) if 2 < np.hypot(*(b - a)[:2]) < 62]
    # the wire of a branch or of the next line hangs on at the switch
    for i, a in enumerate(ends):
        near = [b for j, b in enumerate(ends) if j // 2 != i // 2 and 2 < np.hypot(*(b - a)[:2]) < 45 and j > i]
        if near:
            b = min(near, key=lambda b: np.hypot(*(b - a)[:2]))
            spans.append(np.r_[a, b, 0.0058])
    n = len(spans)
    spans += [np.array(b, float) for p in parts for b in p.get("bars", [])]
    v = np.array(spans).reshape(-1, 7)
    T.info["wires"] = n
    for k, c in enumerate(("ax", "ay", "ah", "bx", "by", "bh")):
        T.add("span." + c, v[:, k], 0.01, True)
    T.add("span.radius", v[:, 6], 0.0002)
    print("overhead line", n, "spans", round(sum(np.hypot(*(s[3:5] - s[:2])) for s in spans[:n])), "m,", len(v) - n, "arms and stays", flush=True)
    T.write(OUT / "roads" / "wire.bin")


SIDEWALK, PATH, CROSSING, STEPS = range(4)


def lines_for_people(parts):
    """Sidewalks behind the kerbs, crossings and paths: dicts with points, heights, width and kind."""
    out = []
    for p in parts:
        for c, h, w in p.get("walks", []):
            out.append(dict(p=c, h=h, w=float(np.median(w)), kind=SIDEWALK))
        for c, h, _ in p.get("crossings", []):
            out.append(dict(p=c, h=h, w=3.0, kind=CROSSING))
        for _, _, c, h, w, steps in p.get("paths", []):
            out.append(dict(p=c, h=h, w=w, kind=STEPS if steps else PATH))
    out = [l for l in out if len(l["p"]) > 1 and sections.length(l["p"]) > 1.2]
    for l in out:
        k = thin(np.column_stack([l["p"], l["h"]]), np.array([0.12, 0.12, 0.05]))
        l["p"], l["h"] = l["p"][k], np.asarray(l["h"])[k]
        l["g"] = shapely.LineString(l["p"])
    return [out[k] for k in curve_order(np.array([l["p"][0] for l in out]))] if out else []


def meeting(lines):
    """Where people can go from one line to another: (line, metres, other line, metres)."""
    geo = np.array([l["g"] for l in lines], dtype=object)
    kind = np.array([l["kind"] for l in lines])
    tree = shapely.STRtree(geo)
    ends = np.array([[l["p"][0], l["p"][-1]] for l in lines])
    out = set()

    def add(i, si, j, sj):
        a, b = (i, round(float(si), 1)), (j, round(float(sj), 1))
        out.add((*min(a, b), *max(a, b)))

    for i, l in enumerate(lines):
        for q, s in ((ends[i, 0], 0.0), (ends[i, 1], l["g"].length)):
            pt = shapely.Point(q)
            near = [j for j in tree.query(pt, predicate="dwithin", distance=6.0) if j != i]
            d = shapely.distance(geo[near], pt) if near else []
            pairs = sorted(zip(d, near))
            if l["kind"] == SIDEWALK:  # goes on in the next block of the build, or round the corner
                pairs = [x for x in pairs if kind[x[1]] == SIDEWALK and x[0] < 0.6]
            elif l["kind"] == CROSSING:
                walk = [x for x in pairs if kind[x[1]] == SIDEWALK]
                pairs = walk[:1] or [x for x in pairs if kind[x[1]] != CROSSING][:1] or [x for x in pairs if x[0] < 1.0][:1]
            else:
                pairs = [x for x in pairs if x[0] < 0.4] or [x for x in pairs if kind[x[1]] == SIDEWALK and x[0] < 4.0][:1]
            for _, j in pairs[:4]:
                add(i, s, j, shapely.line_locate_point(geo[j], pt))
    # paths that cross each other, or a sidewalk
    free = np.flatnonzero(kind == PATH)
    if len(free):
        a, b = tree.query(geo[free], predicate="crosses")
        for i, j in zip(free[a], b):
            if kind[j] == CROSSING or (kind[j] == PATH and j <= i):
                continue
            for x in shapely.get_parts(shapely.intersection(geo[i], geo[j])):
                if x.geom_type == "Point":
                    add(i, shapely.line_locate_point(geo[i], x), j, shapely.line_locate_point(geo[j], x))
    return sorted(out)


def walks(parts, E, lamps, group):
    """The net that people walk on, and which light lets them cross."""
    L = lines_for_people(parts)
    if not L:
        return
    ids = sorted({i for i, _ in group})
    tree = shapely.STRtree(np.array([E[i]["line"] for i in ids], dtype=object))
    lit = 0
    for l in L:
        l["signal"], l["axis"] = 0, 0
        if l["kind"] != CROSSING:
            continue
        u = l["p"][-1] - l["p"][0]
        a = np.degrees(np.arctan2(u[1], u[0])) % 180
        for k in tree.query(l["g"], predicate="intersects"):
            e = E[ids[k]]
            s = shapely.line_locate_point(e["line"], shapely.centroid(shapely.intersection(e["line"], l["g"])))
            for end, d in ((0, s), (1, e["length"] - s)):
                if (e["id"], end) not in group or d > 45:
                    continue
                n, y = group[(e["id"], end)]
                other = [x for x in range(len(lamps[n]["axes"])) if x != y]
                best = min(other, key=lambda x: abs((a - lamps[n]["axes"][x] + 90) % 180 - 90)) if other else 3
                l["signal"], l["axis"] = n + 1, best
        lit += l["signal"] > 0
    on = [ruler(np.column_stack([l["p"], l["h"]]), np.arange(len(l["p"])), np.array([0.05, 0.05, 0.02])) for l in L]
    J = [(a, on[a](s), b, on[b](t)) for a, s, b, t in meeting(L)]
    T = Table(b"MNT1", note="Sidewalks, paths and crossings downtown. Written by pipeline/roads/network.py, read by src/city/network.ts.")
    T.add("walk.points", [len(l["p"]) for l in L], wide=True)
    T.add("walk.kind", [l["kind"] for l in L])
    T.add("walk.width", [min(l["w"], 12) for l in L], 0.05)
    T.add("walk.signal", [l["signal"] for l in L], wide=True)
    T.add("walk.axis", [l["axis"] for l in L])
    P, h = np.vstack([l["p"] for l in L]), np.concatenate([l["h"] for l in L])
    T.add("spot.x", P[:, 0], 0.05, True)
    T.add("spot.y", P[:, 1], 0.05, True)
    T.add("spot.h", h, 0.02, True)
    for k, c in enumerate(("a", "sa", "b", "sb")):
        T.add("joint." + c, [j[k] for j in J], 0.1 if k % 2 else 1.0, True)
    print("walks", {n: sum(l["kind"] == k for l in L) for k, n in enumerate(("sidewalks", "paths", "crossings", "steps"))}, round(sum(l["g"].length for l in L) / 1000), "km,", len(J), "joints,", lit, "crossings with a signal", flush=True)
    T.write(OUT / "roads" / "walks.bin")
    return L
