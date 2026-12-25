"""Publishes the power network around Memphis as the page draws it: public/data/grid/grid.bin.

    python pipeline/grid_lidar.py towers     once, half an hour; downloads are kept
    python pipeline/grid_lidar.py tall       once: the eight towers beside the river and the lake in a wider window
    python pipeline/grid_lidar.py gaps       once, ten minutes: towers that are not on the map
    python pipeline/grid_lidar.py yards      once: the points of every substation
    python pipeline/grid_steel.py            ten minutes: the steel of the substations out of those points
    python pipeline/grid_towers.py           once, an hour: which kind of tower stands where
    python pipeline/models/grid/units.py     the transformers of the substations
    python pipeline/models/grid/plants.py    both gas plants beside the city, and where their lamps are
    python pipeline/grid.py                  three minutes; "grid.py renew" only takes over lamps and solar rows

High voltage lines, towers and yards: positions from OpenStreetMap (ODbL), kinds, heights and exact places from the lidar
surveys of 2017 (Shelby County), 2018 (Mississippi, with few points) and 2023 (Arkansas), typical ones where those show
too little. Street poles and their lines: OpenStreetMap; their heights and what hangs on them are typical. See docs in
src/world/Grid.ts for the format.
"""
import gzip
import json
import pickle
import struct
import sys
import time

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree

import grid_clear
from common import GAUGE_ZERO, OUT, RAW, gz
from grid_ground import Ground
from grid_lidar import supports
from grid_net import build as build_net
from grid_osm import EXTENT, SHIFT, circuits, high_voltage, key, read, volts
from grid_towers import READ, decide, stands, tops
from grid_yards import BEAM, build as build_yards
from models.grid import structures as S


START = time.time()


def say(*a):
    print(f"{time.time() - START:6.0f} s", *a, flush=True)


# ---- high voltage ---------------------------------------------------------------------------------------------------


def turned(d, x, z):
    """East and north of a point given across the line and along it."""
    return x * d[1] + z * d[0], -x * d[0] + z * d[1]


def beam(points):
    """Height of the highest level beam across the line at a gantry, from its points (along, across, up)."""
    p = points[(np.abs(points[:, 0]) < 1.5) & (np.abs(points[:, 1]) < 7)]
    if len(p) < 30:
        return None
    seen = np.zeros((28, 140))
    i, j = np.floor(p[:, 1] / 0.5).astype(int) + 14, np.floor(p[:, 2] / 0.25).astype(int)
    ok = (i >= 0) & (i < 28) & (j >= 0) & (j < 140)
    seen[i[ok], j[ok]] = 1
    share = np.maximum(seen[:, :-1], seen[:, 1:]).mean(0)
    good = np.flatnonzero((share > 0.55) & (np.arange(139) * 0.25 > 8))
    return float(good.max() * 0.25 + 0.25) if len(good) else None


def hooks(way, sup, yards):
    """Many lines end in a yard at a place where the map has no gantry. The wires need something to end on."""
    import shapely

    tree = shapely.STRtree([y["outline"] for y in yards])
    n = 0
    for l in way.values():
        c = np.array(l["g"].coords)[:, :2]
        for q, before in ((c[0], c[1]), (c[-1], c[-2])):
            if key(q) in sup or np.abs(q).max() > EXTENT or not len(tree.query(shapely.Point(q).buffer(14), predicate="intersects")):
                continue
            d = (q - before) / max(np.hypot(*(q - before)), 1e-6)
            sup[key(q)] = dict(e=q[0], n=q[1], d=d, kind="portal", line=[l["id"]])
            n += 1
    say(n, "line ends got a gantry")


def gantries(out, yards, kinds):
    """Where the survey of a yard shows the beam a line ends on, the wires hang on that beam and no second one is drawn."""
    found = 0
    for s in out:
        if not s["kind"].startswith("portal"):
            continue
        big = s["kind"] == "portal500"
        for y in yards:
            if not y["seen"] or np.hypot(y["e"] - s["e"], y["n"] - s["n"]) > 400:
                continue
            at, across, best = np.array([s["e"] - y["e"], s["n"] - y["n"]]), np.array([s["d"][1], -s["d"][0]]), None
            for m in y["members"]:
                if m[0] != BEAM or m[1][2] < 7:
                    continue
                length = np.hypot(*(m[2] - m[1])[:2])
                way = (m[2] - m[1])[:2] / length
                run, off = np.dot(at - m[1][:2], way), np.dot(at - m[1][:2], [-way[1], way[0]])
                if length > 5 and abs(np.dot(way, across)) > 0.8 and -2.5 < run < length + 2.5 and abs(off) < 5.0 and (best is None or m[1][2] > best[0]):
                    best = (float(m[1][2]), np.array([way[1], -way[0]]) * off)
            if best:
                z, move = best
                s["e"] += move[0]
                s["n"] += move[1]
                k = kinds["gantry500" if big else "gantry161"]
                rail = next(h[1] for h in k.holds if h[4] == S.PHASE)
                s["kind"], s["height"], s["seen"] = k.name, z + y["y"] - s["y"] + k.height - rail, True
                found += 1
                break
    say(found, "gantries as surveyed")


def plants():
    """What models/grid/plants.py hands on: lamps of the plants, rows of solar modules, and where lines end on steel that is
    part of a model."""
    f = RAW / "power" / "plants.json"
    return json.loads(f.read_text()) if f.exists() else dict(lamps=[], ends=[], links=[], units=[], yard=None)


def on_model(sup, yards, units, given, kinds, ground):
    """The yard of the plant in Southaven is modelled piece by piece: its lines end there, and nothing is drawn twice."""
    for e0, n0, e, n, up in given["ends"]:
        s = min(sup, key=lambda s: np.hypot(s["e"] - e0, s["n"] - n0))
        assert s["kind"].startswith("portal") and np.hypot(s["e"] - e0, s["n"] - n0) < 15, "the map has changed"
        k = kinds["gantrylow500" if s["kind"] == "portal500" else "gantrylow161"]
        y = float(ground([e], [n])[0])
        s |= dict(e=e, n=n, y=y, kind=k.name, height=up + 0.5 - y, seen=True, d=np.array([1.0 if s["d"][0] > 0 else -1.0, 0.0]))
    for q in units if given["units"] else ():
        near = min(given["units"], key=lambda p: np.hypot(p[0] - q[0], p[1] - q[1]))
        if np.hypot(near[0] - q[0], near[1] - q[1]) < 5:
            q[:2] = near
    if given["yard"]:
        y = min(yards, key=lambda y: np.hypot(y["e"] - given["yard"][0], y["n"] - given["yard"][1]))
        y["bars"] = [b for b in y["bars"] if b[8] == S.MESH]  # the fence


def links(sup, spans, given, kinds, ground):
    """Wires from the transformers of a plant over to its yard, a short span for each turbine."""
    if not given["links"]:
        return spans
    first = next(i for i, s in enumerate(sup) if s["kind"] == "gantrylow161")
    way = next(int(r[5]) for r in spans if first in r[:2])
    k, more = kinds["gantrydrop161"], []
    phases = [i for i, h in enumerate(k.holds) if h[4] == S.PHASE]
    for row in given["links"]:
        ends = []
        for e, n, up, de, dn in (row[:5], row[5:]):
            y = float(ground([e], [n])[0])
            ends.append(len(sup))
            sup.append(dict(e=e, n=n, y=y, d=np.array([-dn, de]), kind=k.name, height=up + 0.5 - y, pull=True, seen=True, kv=161, key=("link", len(sup)), strung=[], mapped="portal", line=[]))
        a, b = ends
        u = np.array([sup[b]["e"] - sup[a]["e"], sup[b]["n"] - sup[a]["n"]])
        # From left to right at both ends, so that no two cross
        order = [sorted(phases, key=lambda h: np.dot(hold(sup, kinds, i, h)[:2], (u[1], -u[0]))) for i in ends]
        more += [(a, b, x, z, 0, way) for x, z in zip(*order)]
    return np.concatenate([spans, more])


def extra(sup, seen, fits, ground):
    """Puts the map right where the survey knows better. Corners of a line that nobody called a tower and that lie in a
    river are none: only wires were seen there, high over the water. Towers that were found between two mapped ones are
    added to both lists. Returns which ones stand between two neighbours, in both directions."""
    ks = [k for k, s in sup.items() if not s["told"]]
    wet = 0
    for k, y in zip(ks, ground([sup[k]["e"] for k in ks], [sup[k]["n"] for k in ks])):
        lidar = max(seen.get(k, {}).get("lidar", []), key=lambda t: len(t[2]), default=None)
        if lidar and lidar[1] - GAUGE_ZERO - y > 4.5:
            del sup[k]
            wet += 1
    f, out = RAW / "power" / "towers_more.pkl", {}
    more = pickle.loads(f.read_bytes()) if f.exists() else {}
    for k, s in sorted(more.items(), key=lambda q: q[1]["way"]):
        a, b = s["between"]
        if a not in sup or b not in sup or not stands(s, fits.get(k, [])):
            continue
        sup[k], seen[k] = s, s
        out.setdefault((a, b), []).append(k)
        out.setdefault((b, a), []).insert(0, k)
    say(wet, "corners in the water left out,", sum(len(q) for q in out.values()) // 2, "towers added that the map lacks")
    return out


def high(ground, kinds, yards):
    """Supports and wires of the high voltage lines."""
    lines, points, areas = read()
    way = {l["id"]: l for l in high_voltage(lines)}
    sup = supports(lines, points)
    seen, fits = (pickle.loads((RAW / "power" / f).read_bytes()) for f in ("towers.pkl", "matches.pkl"))
    between = extra(sup, seen, fits, ground)
    hooks(way, sup, yards)
    near = {}
    for l in way.values():
        ks = [k for k in map(key, l["g"].coords) if k in sup]
        l["chain"] = ks[:1] + [q for a, b in zip(ks, ks[1:]) for q in (*between.get((a, b), ()), b)]
        ks = l["chain"]
        for a, b in zip(ks, ks[1:]):
            near.setdefault(a, set()).add(b)
            near.setdefault(b, set()).add(a)
    kv = {k: max(volts(way[w]["tags"]) for w in s["line"]) for k, s in sup.items()}
    turn, ends = {}, {}
    for k, s in sup.items():
        u = [np.array([sup[q]["e"] - s["e"], sup[q]["n"] - s["n"]]) for q in near.get(k, ())]
        u = [v / max(np.hypot(*v), 1e-6) for v in u]
        ends[k] = len(u) < 2 or all(np.dot(a, b) > -0.2 for i, a in enumerate(u) for b in u[i + 1 :])
        # Angle by which the straightest way through this support bends
        turn[k] = 0.0 if ends[k] else min(np.degrees(np.arccos(np.clip(-np.dot(a, b), -1, 1))) for i, a in enumerate(u) for b in u[i + 1 :])
    towers = {k: s for k, s in sup.items() if s["kind"] != "portal"}
    chosen = decide(towers, fits, kv, turn, ends, tops(seen))
    out = []
    for k, s in sup.items():
        lidar = max(seen.get(k, {}).get("lidar", []), key=lambda t: len(t[2]), default=None)
        if s["kind"] == "portal":
            y = beam(lidar[2] / 20.0) if lidar else None
            big = kv[k] >= 400
            b = dict(kind="portal500" if big else "portal161", height=(y or (28.0 if big else 17.0)) + (1.6 if big else 1.2), side=0.0, along=0.0, flip=1, pull=True, strung=[], seen=y is not None, turn=0.0)
        else:
            b = chosen[k]
        c, q = np.cos(np.radians(b["turn"])), np.sin(np.radians(b["turn"]))
        d = np.array([c * s["d"][0] + q * s["d"][1], c * s["d"][1] - q * s["d"][0]])
        de, dn = turned(d, b["side"], b["along"])
        out.append(b | dict(key=k, e=s["e"] + de, n=s["n"] + dn, d=d * b["flip"], kv=kv[k], pull=bool(b["pull"] or ends[k]), base=lidar[1] - GAUGE_ZERO if lidar and b["seen"] else None, mapped=s["kind"], line=s["line"]))
    foot = ground([s["e"] for s in out], [s["n"] for s in out])
    for s, y in zip(out, foot):
        s["y"] = float(y)
        # Heights were measured from the ground in the survey; the drawn ground may lie a little differently
        if s["base"] is not None and abs(s["base"] - y) < 6:
            s["height"] += s["base"] - y
        # Nobody can touch a wire from the ground, not even at supports whose points were few
        k = kinds[s["kind"]]
        s["height"] = max(s["height"], k.height - k.waist + 3.0, k.height + 7.5 - min(h[1] - (0 if s["pull"] else h[3]) for h in k.holds if h[4] == S.PHASE))
    gantries(out, yards, kinds)
    say(len(out), "supports,", sum(s["seen"] for s in out), "measured")
    return out, way


def slots(s, kind):
    """Where a support holds wires, in the world: list of (hold, x across, east, north, height, what)."""
    more, out = s["height"] - kind.height, []
    for i, (x, y, z, n, what) in enumerate(kind.holds):
        de, dn = turned(s["d"], x, z)
        out.append((i, x, s["e"] + de, s["n"] + dn, s["y"] + y + more - (0 if s["pull"] else n), what))
    return out


def arms(way, at, sup, kinds):
    """Which of the six arms of a tower for two circuits a line uses, left ones first and seen in its own direction, and for
    each support whether it looks the same way as the line. Where one circuit hangs, the survey tells on which side.
    Sometimes it uses both sides, and sometimes the map knows of two circuits although one side is empty. Lines that share
    towers take different sides."""
    taken, out = {}, {}
    for l in sorted(way.values(), key=lambda l: -len(l["chain"])):
        if len(l["chain"]) < 2:
            continue
        seen, less, dirs = [], np.zeros(2), {}
        for i, k in enumerate(l["chain"]):
            s = sup[at[k]]
            a, b = l["chain"][max(i - 1, 0)], l["chain"][min(i + 1, len(l["chain"]) - 1)]
            t = np.array([sup[at[b]]["e"] - sup[at[a]]["e"], sup[at[b]]["n"] - sup[at[a]]["n"]])
            dirs[k] = 1 if np.dot(t, s["d"]) >= 0 else -1
            if len(kinds[s["kind"]].holds) != 8:
                continue
            if len(s["strung"]) == 6:
                seen.append(np.roll(s["strung"], 0 if dirs[k] > 0 else 3))
            for side in taken.get(k, ()):
                less[0 if side * dirs[k] < 0 else 1] += 3
        v = np.array(seen) if seen else np.zeros((1, 6))
        halves = np.stack([v[:, :3].mean(1), v[:, 3:].mean(1)], 1)
        side = 0 if halves[:, 0].sum() - less[0] > halves[:, 1].sum() - less[1] else 1
        for k in l["chain"]:
            taken.setdefault(k, []).append((-1, 1)[side] * dirs[k])
        # A long line still has its towers for itself when it meets another at an end
        shared = sum(len(taken[k]) > 1 for k in l["chain"])
        alone = shared <= 0.12 * len(l["chain"])
        n, both = (halves.max(1) > 0.35).sum(), (halves.min(1) > 0.35).sum()
        two = circuits(l["tags"]) > 1 or (both > 0.5 * n and n > 1 and not shared)
        mean = v.mean(0)
        best = np.argsort(-mean)
        if two and alone and len(seen) >= 8 and halves.mean(0).min() < 0.04 and halves.mean(0).max() > 0.25:
            two = False
        use = np.ones(6, bool) if two else np.arange(6) // 3 == side
        if not two and alone and len(seen) >= 5 and mean[best[2]] > 0.25 and mean[best[3]] < 0.1:
            use = np.isin(np.arange(6), best[:3])
        out[l["id"]] = (use, dirs, not two and alone)
    return out


def string_up(sup, way, kinds):
    """Wires between neighbouring supports: rows of (a, b, hold a, hold b, kind of wire, way), and the loops that lead the
    current round supports which take the pull: (a, middle, b, hold a, hold middle, hold b, kind, way)."""
    at = {s["key"]: i for i, s in enumerate(sup)}
    uses = arms(way, at, sup, kinds)
    ways = [l for l in way.values() if len(l["chain"]) > 1]
    spans, loops, done = [], [], set()
    for w, l in enumerate(ways):
        use, dirs, one = uses[l["id"]]
        big = volts(l["tags"]) >= 400
        thick = 1 if big else 6 if volts(l["tags"]) < 130 and volts(l["tags"]) > 0 else 0
        held = {}
        for k in l["chain"]:
            s = sup[at[k]]
            q = slots(s, kinds[s["kind"]])
            if len(q) == 8:
                mine = np.roll(use, 0 if dirs[k] > 0 else 3)
                if one and s.get("gain") == READ:
                    mine = np.array(s["strung"]) > 0
                elif one and s.get("turn") and len(s["strung"]) == 6 and use.sum() == 3:
                    # A tower that stands across its line has no left and right as the line sees it
                    mine = np.arange(6) // 3 == int(np.sum(s["strung"][3:]) > np.sum(s["strung"][:3]))
                six = [h for h in q if h[5] == S.PHASE]
                six = [h for h, yes in zip(six, mine) if yes]
                # A wire against lightning runs over every side that carries power
                q = six + [h for h in q if h[5] == S.SHIELD and any(h[1] * p[1] > 0 for p in six)]
            held[k] = q
        before = {}
        for a, b in zip(l["chain"], l["chain"][1:]):
            if a == b:
                continue
            u = np.array([sup[at[b]]["e"] - sup[at[a]]["e"], sup[at[b]]["n"] - sup[at[a]]["n"]])
            u /= max(np.hypot(*u), 1e-6)
            mid = (np.array([sup[at[a]]["e"], sup[at[a]]["n"]]) + [sup[at[b]]["e"], sup[at[b]]["n"]]) / 2
            now = {}
            for what in (S.PHASE, S.SHIELD):
                A, B = ([h for h in held[k] if h[5] == what] for k in (a, b))
                if not A or not B:
                    continue
                f = lambda H: np.array([((h[2] - mid[0]) * u[1] - (h[3] - mid[1]) * u[0], h[4]) for h in H])
                p, q = f(A), f(B)
                p[:, 1] -= p[:, 1].mean()
                q[:, 1] -= q[:, 1].mean()
                i, j = linear_sum_assignment(((p[:, None] - q[None]) ** 2 * [1.0, 0.6]).sum(2))
                for x, y in zip(i, j):
                    ha, hb = A[x][0], B[y][0]
                    mark = (min(at[a], at[b]), max(at[a], at[b]), ha if at[a] < at[b] else hb, hb if at[a] < at[b] else ha)
                    if what == S.PHASE:
                        now[hb] = (at[a], ha)
                        if ha in before and sup[at[a]]["pull"]:
                            pa, ph = before[ha]
                            loops.append((pa, at[a], at[b], ph, ha, hb, thick, w))
                    if mark in done:
                        continue
                    done.add(mark)
                    spans.append((at[a], at[b], ha, hb, thick if what == S.PHASE else 2, w))
            before = now
    say(len(spans), "wires,", len(loops), "loops")
    return np.array(spans), np.array(loops), ways


HOT = 48.0  # degrees over the 15 at which the curves are given: sun, 37 degrees in the shade and a full load
NEAR = 7.0  # metres that wires keep from the ground, about what the electrical safety code asks for
TIGHT = {0: 1300.0, 1: 1350.0, 2: 1750.0, 6: 1000.0, 7: 2400.0}  # as CURVE in src/render/Wires.ts
HV500, TAUT = 1, 7


def hold(sup, kinds, i, h):
    """Where wire h of support i hangs: east, north, up."""
    s = sup[i]
    k = kinds[s["kind"]]
    x, y, z, n, _ = k.holds[h]
    de, dn = turned(s["d"], x, z)
    return s["e"] + de, s["n"] + dn, s["y"] + y + s["height"] - k.height - (0 if s["pull"] else n)


def room(spans, sup, kinds, ground):
    """For every wire: its length, how deep it may hang in the middle without coming near the ground, how deep it hangs on
    a hot day, and where between its ends it comes closest."""
    a = np.array([hold(sup, kinds, i, h) for i, h in spans[:, [0, 2]]])
    b = np.array([hold(sup, kinds, i, h) for i, h in spans[:, [1, 3]]])
    length = np.hypot(*(a - b)[:, :2].T)
    t = np.linspace(0.05, 0.95, 19)
    p = a[:, None] * (1 - t[:, None]) + b[:, None] * t[:, None]
    over = p[..., 2] - np.asarray(ground(p[..., 0].ravel(), p[..., 1].ravel())).reshape(p.shape[:2]) - NEAR
    may = over / (4 * t * (1 - t))
    curve = length**2 / (8 * np.array([TIGHT[k] for k in spans[:, 4]]))
    hot = np.sqrt(curve**2 + 0.375 * length**2 * 1.93e-5 * HOT)
    # At a yard wires come down to low beams; the ends say nothing about the span
    k = may.argmin(1)
    return length, may.min(1), hot, t[k]


def lift(spans, sup, kinds, ground):
    """No wire may hang too near to the ground. Supports whose height is only a guess grow; then long spans get a tighter
    wire, as they do in reality; what is still too low (500 kV has its own wire) stands on taller towers."""
    rows = spans[spans[:, 4] != 2]
    tower = [not s["kind"].startswith(("portal", "gantry")) for s in sup]
    for step in range(2):
        length, may, hot, t = room(rows, sup, kinds, ground)
        more = {}
        for (a, b, *_), lack, x in zip(rows, hot - may, t):
            if lack > 0 and 0.12 < x < 0.88:
                free = [i for i in (a, b) if tower[i] and not sup[i]["seen"]]
                share = 1.0 if len(free) == 2 else (1 - x if a in free else x)
                for i in free:
                    more[i] = max(more.get(i, 0), min(lack * 4 * x * (1 - x) / share, 14.0))
        for i, m in more.items():
            sup[i]["height"] += m
        say("round", step + 1, ":", len(more), "supports of unknown height made taller")
    length, may, hot, t = room(rows, sup, kinds, ground)
    low = (hot > may) & (t > 0.12) & (t < 0.88) & (length > 60)
    pairs = {(a, b) for a, b in rows[low & (rows[:, 4] != HV500)][:, :2]}
    for r in spans:
        if (r[0], r[1]) in pairs:
            r[4] = TAUT
    rows = spans[spans[:, 4] != 2]
    length, may, hot, t = room(rows, sup, kinds, ground)
    more = {}
    for (a, b, *_), lack, x in zip(rows, hot - may, t):
        if lack > 0.5 and 0.12 < x < 0.88:
            for i in (a, b):
                if tower[i]:
                    more[i] = max(more.get(i, 0), min(lack * 4 * x * (1 - x), 18.0))
    for i, m in more.items():
        sup[i]["height"] += m
    length, may, hot, t = room(rows, sup, kinds, ground)
    left = np.where((t > 0.12) & (t < 0.88), (may - hot) * 4 * t * (1 - t) + NEAR, 99)
    say(len(pairs), "spans with a tighter wire,", len(more), "towers made taller; closest to the ground:", left.min().round(1), "m;", (left < 5).sum(), "wires below 5 m")


def campus(ground):
    """The new lines of steel poles round Colossus 2 and its power plant, read by eye from an image of 28 October 2026."""
    sites = json.loads((RAW / "colossus" / "sites.json").read_text())
    sup, chains = [], []
    for site in sites["sites"]:
        for o in site["objects"]:
            if o.get("type") != "power_line":
                continue
            p = np.array(o["poles"], float)
            tall = {tuple(np.round(t["at"], 1)): t["height_m"] for t in o.get("tall_poles", [])}
            levels = o.get("arms", {}).get("levels") or o.get("conductors", {}).get("crossarm_levels", 3)
            kind = "comb" if levels > 6 else "comb5" if levels > 3 else "davit"
            ks = []
            for i, q in enumerate(p):
                a, b = p[max(i - 1, 0)], p[min(i + 1, len(p) - 1)]
                d = (b - a) / max(np.hypot(*(b - a)), 1e-6)
                bend = 0 < i < len(p) - 1 and np.dot(q - a, b - q) < 0.94 * np.hypot(*(q - a)) * np.hypot(*(b - q))
                ks.append(len(sup))
                sup.append(dict(e=q[0], n=q[1], d=d, kind=kind, height=float(tall.get(tuple(np.round(q, 1)), o["height_m"])), pull=bool(bend and kind == "davit"), seen=False, kv=161, key=None, strung=[], mapped="pole", line=[]))
            chains.append((o["id"], ks))
    y = ground([s["e"] for s in sup], [s["n"] for s in sup])
    for s, v in zip(sup, y):
        s["y"] = float(v)
    return sup, chains


# ---- streets --------------------------------------------------------------------------------------------------------


def lamp_poles():
    """Street lamps that hang on a wooden pole, as the lights builder placed them (public/data/light/lamps.bin)."""
    import gzip

    f = OUT / "light" / "lamps.bin"
    if not f.exists():
        return np.zeros((0, 2))
    r = gzip.decompress(f.read_bytes())
    cells, n = struct.unpack("<II", r[4:12])
    c = np.frombuffer(r, np.dtype([("x", "<i2"), ("y", "<i2"), ("n", "<u4")]), cells, 12)
    p = [np.frombuffer(r, np.uint8, n, 12 + 8 * cells + k * n).astype(float) for k in range(10)]
    e = np.repeat(c["x"], c["n"]) * 1280.0 + (p[0] + p[1] * 256) / 40
    q = np.repeat(c["y"], c["n"]) * 1280.0 + (p[2] + p[3] * 256) / 40
    wood = (p[9].astype(int) & 2) > 0
    return np.stack([e[wood], q[wood]], 1)


def street(ground, taken):
    """Poles and runs of the 12 and 23 kV lines along the streets.

    Positions are those of the map without the small shift the rest gets: the street lamps that hang on these poles are
    placed that way, and one pole must not become two."""
    lines, points, _ = read()
    pole = {key(p["g"].coords[0]) for p in points if p["tags"]["power"] in ("pole", "tower")}
    index, xy, runs, most = {}, [], [], []
    for l in lines:
        if l["tags"]["power"] != "minor_line":
            continue
        n = l["tags"].get("cables")
        n = int(n) if n and n.isdigit() else 3
        c, run = np.array(l["g"].coords)[:, :2], []
        for i, q in enumerate(c):
            k = key(q)
            if np.abs(q).max() > EXTENT or (k not in pole and i in (0, len(c) - 1)):
                if len(run) > 1:
                    runs.append((run, n))
                run = []
                continue
            if k not in index:
                index[k] = len(xy)
                xy.append(q - SHIFT)
                most.append(0)
            most[index[k]] = max(most[index[k]], n)
            if not run or run[-1] != index[k]:
                run.append(index[k])
        if len(run) > 1:
            runs.append((run, n))
    xy, most = np.array(xy), np.array(most)
    lamps = lamp_poles()
    lit = np.zeros(len(xy), bool)
    if len(lamps):
        d, i = cKDTree(lamps).query(xy, distance_upper_bound=1.25)
        lit = np.isfinite(d)
        xy[lit] = lamps[i[lit]]
    # Poles that also carry a high voltage line are already there
    free = cKDTree(taken).query(xy)[0] > 1.0
    rng = np.random.default_rng(12470)
    size = np.select([most <= 2, most <= 4, most <= 7], [0, 1, 2], 3)
    # The can that feeds the houses round it hangs on about every third pole that has a single wire or three
    can = (size < 2) & (rng.random(len(xy)) < 0.34)
    # Order: along the runs, runs in a sweep over the city, so that neighbours in the file are neighbours on the ground
    first = np.array([xy[r[0][0]] for r in runs])
    order = np.lexsort((first[:, 0] * np.where(np.floor(first[:, 1] / 1000) % 2, -1, 1), np.floor(first[:, 1] / 1000)))
    new, seq = np.full(len(xy), -1), []
    for r in order:
        for i in runs[r][0]:
            if new[i] < 0:
                new[i] = len(seq)
                seq.append(i)
    seq = np.array(seq)
    y = ground(xy[seq, 0], xy[seq, 1])
    say(len(seq), "street poles,", int(lit.sum()), "with a lamp,", sum(len(r[0]) - 1 for r in runs), "spans")
    return dict(e=xy[seq, 0], n=xy[seq, 1], y=y, size=size[seq], can=can[seq], lit=lit[seq], bare=~free[seq], runs=[(new[np.array(runs[r][0])], runs[r][1]) for r in order])


# ---- the file -------------------------------------------------------------------------------------------------------


class Pack:
    """Typed arrays behind a JSON head. Numbers are split into bytes of equal weight and stored as differences where that
    makes them small, which is what gzip likes."""

    def __init__(self):
        self.parts, self.head, self.at = [], {}, 0

    def add(self, name, a, kind, delta=False):
        """kind: signed or not and the number of bytes: u1, i2, u2, i3, i4, u4. delta: store the difference to the number before."""
        a = np.asarray(np.round(a), np.int64)
        n, bits = len(a), int(kind[1]) * 8
        if delta:
            a = np.diff(np.r_[0, a])
            a = np.where(a >= 0, 2 * a, -2 * a - 1)  # small numbers of either sign stay small
            assert a.max(initial=0) < 2**bits, name
        a = a & (2**bits - 1)
        raw = b"".join(((a >> (8 * b)) & 255).astype(np.uint8).tobytes() for b in range(bits // 8))
        self.head[name] = [kind, int(delta), n, self.at]
        self.parts.append(raw)
        self.at += len(raw)

    def bytes(self, extra):
        head = json.dumps(dict(arrays=self.head, **extra), separators=(",", ":")).encode()
        head += b" " * (-len(head) % 4)
        return b"GRD1" + struct.pack("<I", len(head)) + head + b"".join(self.parts)


def kinds_of(names, kinds, pack, yards):
    """Tables of the bars of every kind, and of the yards, each of which is a kind of its own with a single support."""
    bars, info = [], []

    def put(name, size, own, holds):
        own = sorted(own, key=lambda b: b[9])  # one level after the other, so that a level is a run of numbers
        info.append(dict(name=name, size=size, bars=[len(bars)] + [sum(1 for b in own if b[9] == level) for level in range(5)], holds=holds))
        bars.extend(own)

    for n in names:
        k = kinds[n]
        put(n, [round(v, 3) for v in (k.height, k.waist, k.foot, k.neck)], k.bars, [[round(float(v), 3) for v in h] for h in k.holds])
    for i, y in enumerate(yards):
        put(f"yard{i}", [0, 0, 1, 1], y["bars"], [])
    assert max(sum(i["bars"][1:]) for i in info) < 32768, "src/render/Wires.ts keeps the number of a bar of its kind in 15 bits"
    say(len(bars), "bars,", sum(len(y["bars"]) for y in yards), "of them in yards")
    b = np.array([(*q, 0.0)[:12] for q in bars], float)
    for i, n in enumerate(("ax", "ay", "az", "ar", "bx", "by", "bz", "br")):
        pack.add("bar_" + n, b[:, i] * (1000 if n.endswith("r") else 100), "i2" if n.endswith("r") else "i3")
    pack.add("bar_kind", b[:, 8], "u1")
    pack.add("bar_level", b[:, 9], "u1")
    pack.add("bar_dense", b[:, 10] * 255, "u1")
    pack.add("bar_turn", b[:, 11] * 255 / (np.pi / 2), "u1")
    return info


def main():
    ground, kinds = Ground(), S.towers()
    yards, units = build_yards(ground)
    say(len(yards), "yards,", sum(y["seen"] for y in yards), "surveyed,", len(units), "transformers")
    sup, way = high(ground, kinds, yards)
    given = plants()
    on_model(sup, yards, units, given, kinds, ground)
    spans, loops, ways = string_up(sup, way, kinds)
    lift(spans, sup, kinds, ground)
    spans = links(sup, spans, given, kinds, ground)
    ends = [np.array([hold(sup, kinds, i, h) for i, h in spans[:, c]]) for c in ([0, 2], [1, 3])]
    grid_clear.keep(sup, [s["height"] for s in sup], room(spans, sup, kinds, ground)[2], ends, ground)
    new, chains = campus(ground)
    everyone = sup + new
    poles = street(ground, np.array([(s["e"], s["n"]) for s in everyone]))

    pack = Pack()
    names = [n for n in kinds if any(s["kind"] == n for s in everyone)]
    streets = ["s1", "s1c", "s3", "s3c", "s6", "s9"]
    kinds |= {"s1": S.street("s1", 10.4, 1), "s1c": S.street("s1c", 10.4, 1, can=True), "s3": S.street("s3", 11.9, 3), "s3c": S.street("s3c", 11.9, 3, can=True), "s6": S.street("s6", 13.4, 6), "s9": S.street("s9", 14.9, 9)}
    info = kinds_of(names + streets, kinds, pack, yards)
    kind_no = {k["name"]: i for i, k in enumerate(info)}
    # High voltage supports, then the poles of the campus lines, then one support for every yard
    e = [s["e"] for s in everyone] + [y["e"] for y in yards]
    n = [s["n"] for s in everyone] + [y["n"] for y in yards]
    pack.add("tower_e", np.array(e) * 100, "i4")
    pack.add("tower_n", np.array(n) * 100, "i4")
    pack.add("tower_y", np.array([s["y"] for s in everyone] + [y["y"] for y in yards]) * 100, "i2")
    turn = [np.arctan2(s["d"][0], s["d"][1]) for s in everyone] + [y["turn"] for y in yards]
    pack.add("tower_turn", np.array(turn) / (2 * np.pi) * 65536, "u2")
    pack.add("tower_height", np.array([s["height"] for s in everyone] + [0] * len(yards)) * 100, "u2")
    pack.add("tower_kind", [kind_no[s["kind"]] for s in everyone] + [kind_no[f"yard{i}"] for i in range(len(yards))], "u1")
    pack.add("tower_flags", [int(s["pull"]) + 2 * int(s["seen"]) for s in everyone] + [2 * int(y["seen"]) for y in yards], "u1")
    for i, (c, scale) in enumerate((("e", 10), ("n", 10), ("y", 10))):
        pack.add("unit_" + c, [u[i] * scale for u in units], "i4" if c != "y" else "i2")
    pack.add("unit_turn", [(u[3] / (2 * np.pi) % 1) * 255 for u in units], "u1")
    pack.add("unit_kv", [min(u[5] / 5, 255) for u in units], "u1")
    for i, c in enumerate(("a", "b", "ha", "hb", "kind", "way")):
        pack.add("wire_" + c, spans[:, i], "u2" if c in ("a", "b", "way") else "u1", delta=c in ("a", "b", "way"))
    for i, c in enumerate(("a", "m", "b", "ha", "hm", "hb", "kind", "way")):
        pack.add("loop_" + c, loops[:, i], "u2" if c in ("a", "m", "b", "way") else "u1", delta=c in ("a", "m", "b", "way"))
    size = np.array([kind_no[k] for k in ("s1", "s3", "s6", "s9")])[poles["size"]] + poles["can"]
    pack.add("pole_e", poles["e"] * 10, "i4", True)
    pack.add("pole_n", poles["n"] * 10, "i4", True)
    pack.add("pole_y", poles["y"] * 10, "i2", True)
    pack.add("pole_kind", size + 64 * poles["lit"] + 128 * poles["bare"], "u1")
    pack.add("run_length", [len(r) for r, _ in poles["runs"]], "u2")
    pack.add("run_wires", [n for _, n in poles["runs"]], "u1")
    pack.add("run_pole", np.concatenate([r for r, _ in poles["runs"]]), "u4", True)
    number = {s["key"]: i for i, s in enumerate(sup)}
    nodes, branches = build_net(way, number, yards, say)
    row = {l["id"]: i for i, l in enumerate(ways)}
    pack.add("branch_a", [b["a"] for b in branches], "u2")
    pack.add("branch_b", [b["b"] for b in branches], "u2")
    pack.add("branch_line", [row.get(b["line"], 65535) for b in branches], "u2")
    pack.add("branch_length", [len(b["path"]) for b in branches], "u2")
    pack.add("branch_path", np.concatenate([b["path"] for b in branches if b["path"]]), "u2", True)
    net = dict(nodes=[[round(v["e"]), round(v["n"]), v["kv"], v["yard"], round(v["weight"], 5), int(v["ours"]), v["dark"]] for v in nodes], x=[float(f"{b['x']:.4g}") for b in branches], mw=[b["mw"] for b in branches])
    table = [dict(name=l["tags"].get("name") or l["tags"].get("ref") or "", kv=volts(l["tags"]), circuits=circuits(l["tags"]), id=l["id"]) for l in ways]
    extra = dict(net=net, kinds=info, towers=len(sup), campus=[[n, [len(sup) + k for k in ks]] for n, ks in chains], yards=[dict(name=y["name"], owner=y.get("owner", "").replace("Utiliy", "Utility"), kv=y.get("kv", 0), seen=y.get("seen", True), r=round(float(np.sqrt(y["outline"].area / np.pi)))) for y in yards], ways=table)
    extra |= dict(lamps=given["lamps"], panels=given.get("panels", []))
    raw = pack.bytes(extra)
    f = OUT / "grid" / "grid.bin"
    f.write_bytes(gz(raw))
    say(f"{f.name}: {f.stat().st_size / 1024:.0f} KB, {len(raw) / 1024:.0f} KB unpacked")
    for name, (kind, delta, count, at) in pack.head.items():
        w = int(kind[1]) * count
        head = 8 + struct.unpack("<I", raw[4:8])[0]
        print(f"   {name:14s}{len(gz(raw[head + at : head + at + w])) / 1024:7.1f} KB")


def renew():
    """Puts lamps and solar rows from plants.py into the file that is there, when nothing else has changed."""
    f = OUT / "grid" / "grid.bin"
    raw = gzip.decompress(f.read_bytes())
    size = struct.unpack("<I", raw[4:8])[0]
    head = json.loads(raw[8 : 8 + size]) | {k: plants()[k] for k in ("lamps", "panels")}
    head = json.dumps(head, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    f.write_bytes(gz(raw[:4] + struct.pack("<I", len(head)) + head + raw[8 + size :]))


if __name__ == "__main__":
    renew() if "renew" in sys.argv else main()
