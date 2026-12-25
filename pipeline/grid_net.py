"""The high voltage lines as an electrical network, for src/city/gridFlow.ts: which stations they join and who hangs on them.

Which line runs where, its voltage and its circuits are from OpenStreetMap. What the stations feed is not published: every
station is given the buildings that are nearer to it than to any other, and the order in which its districts would come
back after a storm is read from the same map of feeders that turns the street lamps off (pipeline/feeders.py).
"""
import numpy as np
import shapely
from scipy.spatial import cKDTree

from common import OUT, RAW, to_local
from grid_osm import EXTENT, circuits, key

# Reactance in ohms a kilometre for one circuit, usual values for the conductors in use at these voltages
OHMS = {500: 0.33, 230: 0.42, 161: 0.48, 115: 0.48}
# What one circuit can carry, MW, before it gets too hot; usual values
CARRY = {500: 1900, 230: 600, 161: 320, 115: 170}
BASE = 100.0  # MVA
SHELBY = (-90.31, 34.994, -89.63, 35.41)  # MLGW serves this county, near enough


def level(kv):
    return 500 if kv >= 400 else 230 if kv >= 200 else 161 if kv >= 130 or kv == 0 else 115


def lines_on(tags):
    """Every voltage on the towers of a way with its circuits, highest first: some carry two lines of different voltage."""
    kv = sorted({level(float(x) / 1000) for x in (tags.get("voltage") or "").split(";") if x.strip().isdigit()}, reverse=True) or [level(0)]
    return [(v, max(1, circuits(tags) // len(kv))) for v in kv]


def buildings():
    """East, north and floor area of every building."""
    import duckdb

    q = f"""select (bbox.xmin + bbox.xmax) / 2, (bbox.ymin + bbox.ymax) / 2, st_area(geometry) * 1.013e10, coalesce(num_floors, height / 3.6, 1)
            from '{RAW}/overture/building.parquet'"""
    db = duckdb.connect()
    db.execute("set memory_limit='1200MB'; set threads=1; load spatial")
    lon, lat, area, floors = (np.array(c, float) for c in db.execute(q).fetchnumpy().values())
    e, n = to_local(lon, lat)
    ok = np.isfinite(area) & (area > 15)
    return e[ok], n[ok], (area * np.clip(floors, 1, 12))[ok]


def thresholds(e, n):
    """Place of a point in the order of the outage map, 0 to 1; 1 outside it."""
    from PIL import Image

    v = np.asarray(Image.open(OUT / "light" / "feeders.png"), float) / 255
    size, half = v.shape[0], 20480
    i, j = ((n + half) / (2 * half) * size).astype(int), ((e + half) / (2 * half) * size).astype(int)
    ok = (i >= 0) & (i < size) & (j >= 0) & (j < size)
    out = np.full(len(e), np.nan)
    out[ok] = v[i[ok], j[ok]]
    return out


def build(way, sup, yards, say):
    """way: lines with their chain of supports; sup: supports by key -> number. Returns nodes, branches, paths."""
    tree = shapely.STRtree([y["outline"] for y in yards])
    at, end = {}, {}

    def station(q):
        hit = tree.query(shapely.Point(q).buffer(14), predicate="intersects")
        return int(min(hit, key=lambda i: yards[i]["outline"].distance(shapely.Point(q)))) if len(hit) else None

    ends = {}
    for l in way.values():
        c = np.array(l["g"].coords)[:, :2]
        for q in (c[0], c[-1]):
            ends[key(q)] = ends.get(key(q), 0) + 1
    # How many ways out every voltage has where lines meet outside a station
    meet = {}
    for l in way.values():
        c = np.array(l["g"].coords)[:, :2]
        for i, q in enumerate(c):
            if key(q) in ends:
                for v, _ in lines_on(l["tags"]):
                    m = meet.setdefault(key(q), {})
                    m[v] = m.get(v, 0) + (1 if i in (0, len(c) - 1) else 2)

    def tap(q, kv):
        """Lines of different voltage on one tower do not touch. But where one voltage ends and another begins, the map
        disagrees with itself about a single line."""
        alone = [v for v, n in meet[key(q)].items() if n == 1]
        return ("tap", key(q), max(alone) if kv in alone and len(alone) == 2 else kv)

    nodes, branches = [], []

    def node(name, **kw):
        if name not in at:
            at[name] = len(nodes)
            nodes.append(kw)
        return at[name]

    for l, kv, n in [(l, *v) for l in way.values() for v in lines_on(l["tags"])]:
        c = np.array(l["g"].coords)[:, :2]
        cuts = [0] + [i for i in range(1, len(c) - 1) if key(c[i]) in ends] + [len(c) - 1]
        for i, j in zip(cuts, cuts[1:]):
            pair = []
            for k in (i, j):
                q = c[k]
                y = station(q)
                if y is not None:
                    pair.append(node(("yard", y, kv), e=yards[y]["e"], n=yards[y]["n"], kv=kv, yard=y))
                elif np.abs(q).max() > EXTENT:
                    pair.append(node("rest", e=0.0, n=0.0, kv=0, yard=-1))
                else:
                    pair.append(node(tap(q, kv), e=float(q[0]), n=float(q[1]), kv=kv, yard=-1))
            if pair[0] == pair[1]:
                continue
            km = float(np.hypot(*np.diff(c[i : j + 1], axis=0).T).sum()) / 1000
            x = OHMS[kv] * km / n / (kv * kv / BASE)
            if "rest" in at and at["rest"] in pair:
                # What lies beyond the edge of the map is one strong network some sixty kilometres on
                x += OHMS[kv] * 60 / n / (kv * kv / BASE)
            chain = [key(q) for q in c[i : j + 1] if key(q) in sup]
            if chain and chain[0] in l["chain"] and chain[-1] in l["chain"]:
                # With the towers in between that only the survey knows
                first, last = l["chain"].index(chain[0]), l["chain"].index(chain[-1])
                chain = l["chain"][first : last + 1] if last - first + 1 >= len(chain) else chain
            chain = [sup[k] for k in chain]
            # A tie of a few hundred metres between two yards has to take all that a plant makes: thicker wires, assumed
            tie = 1.5 if km < 1 and all(nodes[k]["yard"] >= 0 for k in pair) else 1
            branches.append(dict(a=pair[0], b=pair[1], x=x, mw=round(CARRY[kv] * n * tie), line=l["id"], path=chain, kv=kv))
    # Stations with two voltages have transformers between them
    levels = {}
    for i, v in enumerate(nodes):
        if v["yard"] >= 0:
            levels.setdefault(v["yard"], []).append(i)
    for group in levels.values():
        group.sort(key=lambda i: -nodes[i]["kv"])
        for a, b in zip(group, group[1:]):
            size = 1500 if nodes[a]["kv"] == 500 else 500
            branches.append(dict(a=a, b=b, x=0.12 * BASE / size, mw=size, line=0, path=[], kv=0))
    # Loose ends carry nothing: take them away until every node has two ways out, a station, or both
    while True:
        degree = np.zeros(len(nodes), int)
        for b in branches:
            degree[b["a"]] += 1
            degree[b["b"]] += 1
        keep = [b for b in branches if all(degree[b[k]] > 1 or nodes[b[k]]["yard"] >= 0 or nodes[b[k]]["kv"] == 0 for k in "ab")]
        if len(keep) == len(branches):
            break
        branches = keep
    # Only what hangs together with the rest of the world can be fed
    reach, todo = {at["rest"]}, [at["rest"]]
    near = {}
    for b in branches:
        near.setdefault(b["a"], []).append(b["b"])
        near.setdefault(b["b"], []).append(b["a"])
    while todo:
        for q in near.get(todo.pop(), ()):
            if q not in reach:
                reach.add(q)
                todo.append(q)
    order = [at["rest"]] + sorted(reach - {at["rest"]})
    new = {v: i for i, v in enumerate(order)}
    branches = [b | dict(a=new[b["a"]], b=new[b["b"]]) for b in branches if b["a"] in new and b["b"] in new]
    nodes = [dict(nodes[i], weight=0.0, ours=False, dark=[]) for i in order]

    # Who feeds whom
    e, n, floor = buildings()
    inside = (np.abs(e) < EXTENT) & (np.abs(n) < EXTENT)
    e, n, floor = e[inside], n[inside], floor[inside]
    low = {}
    for i, v in enumerate(nodes):
        y = v["yard"]
        if y >= 0 and v["kv"] < 400 and not plant(yards[y]) and (y not in low or nodes[low[y]]["kv"] > v["kv"]):
            low[y] = i  # the lowest voltage of a station feeds the streets
    feed = np.array(sorted(low.values()))
    _, own = cKDTree([(nodes[i]["e"], nodes[i]["n"]) for i in feed]).query(np.stack([e, n], 1))
    x0, y0 = to_local(np.array([SHELBY[0], SHELBY[2]]), np.array([SHELBY[1], SHELBY[3]]))
    ours = (e > x0[0]) & (e < x0[1]) & (n > y0[0]) & (n < y0[1])
    t = thresholds(e, n)
    total = floor[ours].sum()
    for k, i in enumerate(feed):
        m = own == k
        nodes[i]["weight"] = float(floor[m].sum() / total)
        nodes[i]["ours"] = bool(floor[m & ours].sum() > 0.5 * floor[m].sum())
        v, f = t[m], floor[m]
        ok = np.isfinite(v)
        if ok.sum() > 20:
            o = np.argsort(v[ok])
            s = np.cumsum(f[ok][o])
            nodes[i]["dark"] = [round(float(x), 3) for x in np.interp((np.arange(12) + 0.5) / 12 * s[-1], s, v[ok][o])]
    say(len(nodes), "nodes,", len(branches), "branches,", len(feed), "stations feed", len(e), "buildings,", round(sum(v["weight"] for v in nodes if v["ours"]), 3), "of the floor space in the county")
    return nodes, branches


def plant(y):
    """Yards that belong to a power plant or a single large customer feed no streets."""
    e, n = y["e"], y["n"]
    spots = [(-7976, -8662, 160), (1820, -16785, 200), (-8488, -9129, 160), (-8493, -9178, 160), (-8780, -9045, 200), (-8545, -9534, 200), (-10508, -20961, 500)]
    spots += [(-3683, -7993, 60), (-9541, -10443, 60), (-9368, -10400, 60)]  # Hyosung HICO, Nucor Steel, Praxair
    return any(np.hypot(e - a, n - b) < r for a, b, r in spots)
