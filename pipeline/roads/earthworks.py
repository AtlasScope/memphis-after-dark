"""Ground that the survey does not know.

The lidar was flown in March 2017. It shows the railway bank instead of the streets that pass below it, a slope where a
wall holds the car park of Central Station, and the old cloverleaf where Interstate 55 meets Crump Boulevard. That junction was rebuilt as a flyover with a
roundabout under it, in traffic since May 2025. Its plan is known from the map and the picture of June 2025, its heights are
reconstructed here: they meet the surveyed ground all around, keep believable grades, and leave room for lorries
under every bridge.

    python pipeline/roads.py ground     writes ground/earthworks.npz under MAD_RAW

`renew` lays the result over any raster of the ground. pipeline/ground.py calls it, so ground.py runs twice when everything
is built from nothing: once for the survey that this step reads, and once more to open what it found.
"""
import functools
import json

import cv2
import numpy as np
import shapely
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.sparse import csr_matrix, diags
from scipy.sparse.linalg import spsolve

from common import RAW

from . import source
from .sections import arc, at

FILE = RAW / "ground" / "earthworks.npz"
ROOM = 6.6  # from pavement to pavement: 5.1 m for traffic and the deck itself
# The ways of the new junction
WAYS = {
    49553959, 49554757, 180730803, 222239763, 222239764, 878229423, 1211223249, 1384150491, 1384150492, 1384150493, 1474265671, 1474265672, 1495776187, 1498100950,
    *range(1328697262, 1328697284),
}
# The four loops of the old one, all grass now
LOOPS = [(-775, -2172), (-700, -2150), (-655, -2110), (-612, -2110), (-560, -2122), (-508, -2160), (-496, -2215), (-496, -2285), (-520, -2330), (-575, -2362), (-640, -2372), (-700, -2380), (-745, -2330), (-770, -2300), (-790, -2250)]
LIMIT = (-1116.0, -2716.0, -494.0, -2098.0)  # beyond, the survey still holds
RING = 30.0  # the roundabout: between Crump Boulevard's old embankments (31) and Riverside Drive (25)
# Raised ground behind a retaining wall. The survey took the strip along the wall for a house and let its ground run down in a
# slope instead. From north to south, with the heights that the laser saw: the top of the wall, and where the level ground ends.
TERRACES = [
    {
        "name": "Car park of Central Station above South Main Street",
        "wall": [(78.4, -1441.5, 28.05), (78.2, -1455, 27.95), (77.6, -1482, 27.8), (77.2, -1505, 27.7), (76.3, -1532, 27.65), (75.8, -1555, 27.67), (75.2, -1580, 27.66), (74.8, -1604, 27.58), (74.2, -1624, 27.56), (73.7, -1644, 27.53), (73.2, -1663.5, 27.54)],
        "level": [(60.2, -1441.5, 28.0), (61.2, -1455, 27.7), (62.6, -1482, 27.3), (63.4, -1505, 27.25), (64.3, -1532, 27.1), (65.2, -1555, 27.2), (66.3, -1580, 27.2), (67.3, -1604, 27.2), (68.0, -1624, 27.4), (68.7, -1644, 27.5), (69.6, -1663.5, 27.4)],
    }
]


def area(E):
    new = [shapely.buffer(shapely.LineString(e["p"]), max(e["L"][:, 1].max(), e["R"][:, 1].max()) + 13) for e in E.values() if e["way"] in WAYS]
    g = shapely.union_all([*new, shapely.Polygon(LOOPS)])
    g = shapely.buffer(shapely.buffer(g, 12), -12)
    g = max(shapely.get_parts(shapely.intersection(g, shapely.box(*LIMIT))), key=lambda x: x.area)
    return shapely.Polygon(g.exterior)


def settle(E, nodes, level, where):
    """Heights of all streets that touch the area: {edge: (arc lengths, heights)}."""
    shapely.prepare(where)
    use = {i: e for i, e in E.items() if e["level"] is not None and shapely.LineString(e["p"]).intersects(where)}
    seat, at_node, pts, half, up = {}, {}, [], [], []
    for i, e in use.items():
        S = arc(e["p"])
        t = np.linspace(0, S[-1], max(3, int(np.ceil(S[-1] / 6)) + 1))
        q = np.stack([np.interp(t, S, e["p"][:, 0]), np.interp(t, S, e["p"][:, 1])], 1)
        k = np.arange(len(pts), len(pts) + len(t))
        pts += list(q)
        half += list(np.maximum(at(e["L"], t), at(e["R"], t)))
        up += [e["level"] > 0] * len(t)
        for j, n in ((0, e["a"]), (-1, e["b"])):
            if n in at_node:
                k[j] = at_node[n]
                up[k[j]] = False
            else:
                at_node[n] = k[j]
        seat[i] = (t, k)
    pts, half, up = np.array(pts), np.array(half), np.array(up)
    n = len(pts)
    g = level(pts)
    inside = shapely.contains_xy(where, pts)
    rows, cols, vals, rhs = [], [], [], []

    def row(ids, factors, value, sigma):
        r = len(rhs)
        rows.extend([r] * len(ids))
        cols.extend(ids)
        vals.extend(f / sigma for f in factors)
        rhs.append(value / sigma)

    main, dist = {}, {}
    for i, (t, k) in seat.items():
        e = use[i]
        way = e["tags"].get("junction") == "roundabout"
        old = e["way"] not in WAYS
        wide = 30.0 if e["cls"] == "motorway" else 1.2 if old else 5.0
        for a, d in zip(k, np.gradient(t)):
            if not inside[a]:
                row([a], [1.0], g[a], 0.02)
            elif way:
                row([a], [1.0], RING, 0.5 / np.sqrt(d / 6))
            else:
                row([a], [1.0], g[a], wide / np.sqrt(d / 6))
        for a, b, c, d1, d2 in zip(k, k[1:], k[2:], np.diff(t), np.diff(t)[1:]):
            m = 2 / (d1 + d2)
            row([a, b, c], [m / d1, -m / d1 - m / d2, m / d2], 0.0, 6e-4)
        main[i] = (e["p"][0] - e["p"][min(2, len(e["p"]) - 1)], e["p"][-1] - e["p"][max(-3, -len(e["p"]))])
    for node, ends in nodes.items():  # streets that run straight on through a junction do so without a kink
        ends = [x for x in ends if x[0] in seat]
        for x in range(len(ends)):
            for y in range(x):
                (i, a), (j, b) = ends[x], ends[y]
                u, v = main[i][a], main[j][b]
                if u @ v / max(np.hypot(*u) * np.hypot(*v), 1e-9) > -0.93:
                    continue
                (t, k), (s, m) = seat[i], seat[j]
                p, q = (k[1], t[1]) if a == 0 else (k[-2], t[-1] - t[-2]), (m[1], s[1]) if b == 0 else (m[-2], s[-1] - s[-2])
                c = 2 / (p[1] + q[1])
                row([p[0], at_node[node], q[0]], [c / p[1], -c / p[1] - c / q[1], c / q[1]], 0.0, 6e-4)
    # side by side at one level
    flat = np.flatnonzero(~up & inside)
    tree = shapely.STRtree(shapely.points(pts[flat]))
    owner = np.zeros(n, np.int64)
    for i, (t, k) in seat.items():
        owner[k] = i
    a, b = tree.query(shapely.points(pts[flat]), predicate="dwithin", distance=20)
    for x, y in zip(flat[a], flat[b]):
        if x < y and owner[x] != owner[y] and np.hypot(*(pts[x] - pts[y])) < half[x] + half[y] + 3:
            row([x, y], [1.0, -1.0], 0.0, 0.5)
    fixed = len(rhs), list(rows), list(cols), list(vals), list(rhs)
    # what passes below a bridge
    under = []
    for i, (t, k) in seat.items():
        if use[i]["level"] <= 0:
            continue
        line = shapely.LineString(use[i]["p"])
        w = max(use[i]["L"][:, 1].max(), use[i]["R"][:, 1].max()) + 2
        for x in flat:
            if owner[x] != i and x not in k and shapely.distance(line, p := shapely.Point(pts[x])) < w + half[x] * 0.5:
                s = shapely.line_locate_point(line, p)
                j = int(np.clip(np.searchsorted(t, s) - 1, 0, len(t) - 2))
                f = (s - t[j]) / (t[j + 1] - t[j])
                if 12 < s < t[-1] - 12:
                    under.append((x, k[j], k[j + 1], f))
    h = g.copy()
    steep = [(a, b, d, {"motorway": 0.036, "motorway_link": 0.055}.get(use[i]["cls"], 0.055)) for i, (t, k) in seat.items() for a, b, d in zip(k, k[1:], np.diff(t)) if inside[a] or inside[b]]
    active = set()
    for _ in range(40):
        _, rows, cols, vals, rhs = fixed[0], list(fixed[1]), list(fixed[2]), list(fixed[3]), list(fixed[4])
        for x, a, b, f in under:
            if (x, a) in active or h[a] * (1 - f) + h[b] * f - h[x] < ROOM - 0.02:
                active.add((x, a))
                row([a, b, x], [1 - f, f, -1.0], ROOM, 0.05)
        for a, b, d, most in steep:
            v = (h[b] - h[a]) / d
            if abs(v) > most:
                row([a, b], [-1 / d, 1 / d], np.sign(v) * most, 1e-3)
        A = csr_matrix((vals, (rows, cols)), shape=(len(rhs), n))
        new = spsolve((A.T @ A + diags(np.full(n, 1e-9))).tocsc(), A.T @ np.array(rhs))
        done = np.abs(new - h).max() < 0.01
        h = new
        if done:
            break
    # what the bridge does not need, it does not get: drop constraints that pull down
    return {i: (t, h[k], inside[k]) for i, (t, k) in seat.items()}, use


def surface(E, found, where, level, step=1.0):
    """The new ground and the new decks inside the area as rasters: (west, north, step, ground, deck)."""
    x0, y0, x1, y1 = where.bounds
    x0, y1 = np.floor(x0) - 2, np.ceil(y1) + 2
    w, h = int(np.ceil((x1 - x0) / step)) + 2, int(np.ceil((y1 - y0) / step)) + 2
    tr = from_origin(x0, y1, step, step)
    x, y = np.meshgrid(x0 + (np.arange(w) + 0.5) * step, y1 - (np.arange(h) + 0.5) * step)
    old = level(np.column_stack([x.ravel(), y.ravel()])).reshape(h, w).astype(np.float64)
    inside = rasterize([(where, 1)], (h, w), transform=tr, dtype=np.uint8) > 0
    known = ~inside
    z = old.copy()
    best = np.full((h, w), np.inf)
    deck, near = np.full((h, w), np.nan), np.full((h, w), np.inf)
    for i, (t, v, _) in found.items():
        e = E[i]
        line = shapely.LineString(e["p"])
        half = max(e["L"][:, 1].max(), e["R"][:, 1].max())
        up = e["level"] > 0
        m = rasterize([(shapely.buffer(line, half + (0.6 if up else 1.2), cap_style="flat"), 1)], (h, w), transform=tr, dtype=np.uint8) > 0
        m &= inside
        if not m.any():
            continue
        p = shapely.points(x[m], y[m])
        d = shapely.distance(line, p) / half
        v = np.interp(shapely.line_locate_point(line, p), t, v)
        k = d < (near if up else best)[m]
        r, c = np.nonzero(m)
        if up:
            deck[r[k], c[k]], near[r[k], c[k]] = v[k], d[k]
        else:
            z[r[k], c[k]], best[r[k], c[k]] = v[k], d[k]
            known[r[k], c[k]] = True
    # lawns and slopes between the streets: as even as a sheet that hangs from what is known
    free = np.flatnonzero(~known)
    num = np.full(h * w, -1)
    num[free] = np.arange(len(free))
    r, c = np.unravel_index(free, (h, w))
    A, b = [], np.zeros(len(free))
    count = np.zeros(len(free))
    for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        rr, cc = np.clip(r + dr, 0, h - 1), np.clip(c + dc, 0, w - 1)
        k = num[rr * w + cc]
        on = k >= 0
        A.append((np.flatnonzero(on), k[on]))
        b += np.where(on, 0, z[rr, cc])
        count += 1
    i, j = np.concatenate([a[0] for a in A]), np.concatenate([a[1] for a in A])
    M = diags(count) - csr_matrix((np.ones(len(i)), (i, j)), shape=(len(free), len(free)))
    z.ravel()[free] = spsolve(M.tocsc(), b)
    soft = cv2.GaussianBlur(z, (0, 0), 1.2)
    z = np.where(inside, soft, old)
    # the abutment: no earth above the deck
    lid = np.isfinite(deck)
    z = np.where(lid, np.minimum(z, np.where(lid, deck, 0) - 0.25), z)
    return x0, y1, step, np.where(inside, z, np.nan).astype(np.float32), np.where(inside, deck, np.nan).astype(np.float32), inside


def underpasses():
    """All streets below railways. A ground that has been corrected shows none of them, so the list is kept once it is made."""
    from . import network
    from .heights import cuts

    path = source.WORK / "cuts.json"
    if path.exists():
        return json.loads(path.read_text())
    places = cuts(network.heights(*network.streets()[:2], {}, renewed=False))
    if n := news():
        places = max(places, n["places"], key=len)
    path.write_text(json.dumps(places))
    return places


def build():
    from . import changes, decks, graph, sections
    from .heights import surveyed

    places = underpasses()
    osm = source.load(source.CORE)
    box = tuple(np.array(LIMIT) + [-300, -300, 300, 300])
    near = dict(osm, roads=[w for w in osm["roads"] if w["g"].intersects(shapely.box(*box))])
    E, nodes = graph.build(near, box)
    graph.curves(E, nodes)
    kerbs = source.stage("core_kerbs", dict)
    decks.trim(E, decks.river_bridges())
    sections.assign(E, kerbs, sections.table(source.stage("core_graph", lambda: (E, nodes))[0], kerbs))
    sections.limit_medians(E)
    changes.dress(E)
    sections.even(E)
    sections.join(E)
    E = {e["id"]: e for e in E if e["level"] is not None and graph.CLASSES[e["cls"]][1] >= 1}
    level = surveyed(renewed=False)
    where = area(E)
    found, use = settle(E, nodes, level, where)
    x0, y1, step, ground, deck, inside = surface(E, found, where, level)
    np.savez_compressed(FILE.with_suffix(".tmp.npz"), at=[x0, y1, step], ground=ground, deck=deck, inside=inside, places=json.dumps(places))
    FILE.with_suffix(".tmp.npz").replace(FILE)
    news.cache_clear()
    print(f"{len(places)} streets opened below railways; {inside.sum() / 1e4:.1f} ha of new ground at Crump Boulevard, {np.nanmin(ground - np.where(inside, 0, np.nan)):.1f} to {np.nanmax(ground):.1f} m", flush=True)
    return E, found, where


@functools.lru_cache(maxsize=1)
def news():
    if not FILE.exists():
        return None
    with np.load(FILE) as f:
        return dict(at=f["at"], ground=f["ground"], deck=f["deck"], inside=f["inside"], places=json.loads(str(f["places"])))


def lookup(a, at, x, y):
    """Bilinear samples of one of the rasters above; NaN outside."""
    x0, y1, step = at
    c, r = (np.asarray(x) - x0) / step - 0.5, (y1 - np.asarray(y)) / step - 0.5
    return cv2.remap(a, np.atleast_2d(c).astype(np.float32), np.atleast_2d(r).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=float("nan")).reshape(np.shape(c))


def renew(z, west, north, step, zero=0.0):
    """Corrects a raster of the ground in place. `z`: metres above `zero`, first row in the north; `west`, `north`: its corner;
    `step`: cell size. Doing it twice changes nothing."""
    from .heights import carve

    n = news()
    if n is None:
        return z
    h, w = z.shape
    x0, y1, s = n["at"]
    a, b = max(int((x0 - west) / step), 0), min(int((x0 + n["ground"].shape[1] * s - west) / step) + 1, w)
    i, j = max(int((north - y1) / step), 0), min(int((north - y1 + n["ground"].shape[0] * s) / step) + 1, h)
    if a < b and i < j:
        x, y = np.meshgrid(west + (np.arange(a, b) + 0.5) * step, north - (np.arange(i, j) + 0.5) * step)
        v = lookup(n["ground"], n["at"], x, y)
        z[i:j, a:b] = np.where(np.isfinite(v), v + zero, z[i:j, a:b])
    box = shapely.box(west, north - h * step, west + w * step, north)
    mine = [p for p in n["places"] if box.intersects(shapely.LineString(p["outline"]))]
    if mine:
        z -= zero
        carve(z, west, north, step, mine)
        z += zero
    for c in TERRACES:
        if box.intersects(shapely.LineString(c["wall"])):
            fill(z, west, north, step, zero, np.array(c["wall"]), np.array(c["level"]))
    return z


def fill(z, west, north, step, zero, wall, level):
    """Raises the ground of a terrace between its wall and the level ground behind. Like the banks beside an underpass it
    begins a cell behind the wall, so that no slope of the terrain stands in front."""
    g = shapely.Polygon(np.vstack([wall[:, :2], level[::-1, :2]]))
    x0, y0, x1, y1 = g.bounds
    a, b = max(int((x0 - west) / step), 0), min(int((x1 - west) / step) + 2, z.shape[1])
    i, j = max(int((north - y1) / step), 0), min(int((north - y0) / step) + 2, z.shape[0])
    if a >= b or i >= j:
        return
    x, y = np.meshgrid(west + (np.arange(a, b) + 0.5) * step, north - (np.arange(i, j) + 0.5) * step)
    p = shapely.points(x, y)
    lines = [shapely.LineString(v[:, :2]) for v in (wall, level)]
    u, w = (shapely.distance(k, p) for k in lines)
    top, flat = (np.interp(shapely.line_locate_point(k, p), arc(v[:, :2]), v[:, 2]) for k, v in zip(lines, (wall, level)))
    inside = shapely.contains(g, p) & (u > 0.9 * step)
    h = (top * w + flat * u) / np.maximum(u + w, 1e-6) + zero
    z[i:j, a:b] = np.where(inside, np.maximum(z[i:j, a:b], h), z[i:j, a:b])


def openings(margin=2.5):
    """Where streets pass below railways, with a margin."""
    n = news()
    return shapely.union_all([shapely.buffer(shapely.make_valid(shapely.Polygon(p["outline"])), margin) for p in n["places"]]) if n else shapely.Polygon()


@functools.lru_cache(maxsize=1)
def floors():
    """Outlines of the openings with a tree over them, and the floor line of each."""
    g = np.array([shapely.make_valid(shapely.Polygon(p["outline"])) for p in news()["places"]], dtype=object)
    return shapely.STRtree(g), [np.array(p["floor"]) for p in news()["places"]]


def spanned(p, h, least=2.5):
    """Whether a track at points p and heights h passes above the floor of an opening."""
    out = np.zeros(len(p), bool)
    if news() is None or not len(p):
        return out
    tree, floor = floors()
    pt = shapely.points(np.asarray(p, np.float64))
    for i, k in zip(*tree.query(pt, predicate="intersects")):
        f = floor[k]
        out[i] |= h[i] > np.interp(shapely.line_locate_point(shapely.LineString(f[:, :2]), pt[i]), arc(f[:, :2]), f[:, 2]) + least
    return out


def raised(p, v):
    """The same for surveyed decks: scene heights `v` at points `p`, NaN where there is no deck."""
    n = news()
    if n is None or not len(p):
        return v
    p = np.asarray(p, np.float64)
    in_ = lookup(n["inside"].astype(np.float32), n["at"], p[:, 0], p[:, 1]) > 0.5
    return np.where(in_, lookup(n["deck"], n["at"], p[:, 0], p[:, 1]), v) if in_.any() else v
