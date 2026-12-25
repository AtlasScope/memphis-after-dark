"""The plan of the streets: pavement with rounded corners, junction areas, medians, lots and walks."""
import numpy as np
import shapely

from .graph import CLASSES, leaving
from .sections import arc, at, normals

RADIUS_CBD = 0.72  # corners downtown are tighter than in the suburbs
CBD = shapely.Polygon([(-250, 1500), (900, 1650), (1750, 1100), (1800, -900), (800, -1750), (-150, -1750), (-150, -900)])


def polygons(g):
    """All polygons inside any geometry or array of geometries."""
    p = shapely.get_parts(np.atleast_1d(np.asarray(g, dtype=object)))
    p = shapely.get_parts(p)
    return p[shapely.get_type_id(p) == 3]


def clean(g, area=0.5):
    p = polygons(shapely.make_valid(g))
    return p[shapely.area(p) > area]


def offset(p, n, track, s):
    return p + n * at(track, s)[:, None]


def outline(e, a=None, b=None):
    """Pavement of one street between two arc lengths as a ring: left edge out, right edge back."""
    p, S = e["p"], arc(e["p"])
    t = np.unique(np.r_[S, e["L"][:, 0], e["R"][:, 0]])
    if a is not None:
        t = np.r_[a, t[(t > a + 0.2) & (t < b - 0.2)], b]
    n = normals(p)
    q = np.stack([np.interp(t, S, p[:, 0]), np.interp(t, S, p[:, 1])], 1)
    m = np.stack([np.interp(t, S, n[:, 0]), np.interp(t, S, n[:, 1])], 1)
    return t, q, m, q - m * at(e["L"], t)[:, None], q + m * at(e["R"], t)[:, None]


def ribbon(e):
    _, q, _, l, r = outline(e)
    g = shapely.Polygon(np.vstack([l, r[::-1]]))
    if not g.is_valid:
        w = (float(np.mean(e["L"][:, 1])) + float(np.mean(e["R"][:, 1]))) / 2
        quads = [shapely.Polygon([l[i], l[i + 1], r[i + 1], r[i]]) for i in range(len(l) - 1)]
        g = shapely.union_all([shapely.buffer(shapely.LineString(q), w * 0.98, cap_style="flat"), *[x for x in quads if x.is_valid]])
    return g


def corners(edges, at_node, ribbons, radius=None):
    """Fills between neighbouring arms of every junction, so that kerbs turn on an arc."""
    A, B, C, R, far = [], [], [], [], []
    for node, ends in at_node.items():
        arms = [(i, k) for i, k in ends if i in ribbons]
        if len(arms) < 2:
            continue
        v = np.array([leaving(edges[i], k, 14.0) for i, k in arms])
        a = np.arctan2(v[:, 1], v[:, 0])
        o = np.argsort(a)
        c = edges[arms[0][0]]["p"][0 if arms[0][1] == 0 else -1]
        for x in range(len(o)):
            i, j = o[x], o[(x + 1) % len(o)]
            phi = (a[j] - a[i]) % (2 * np.pi)
            if len(o) == 2 and x == 1 and phi > np.pi or phi < 0.05 or phi > np.radians(168) or arms[i][0] == arms[j][0]:
                continue
            e, f = edges[arms[i][0]], edges[arms[j][0]]
            r = min(CLASSES[e["cls"]][5], CLASSES[f["cls"]][5])
            if shapely.contains_xy(CBD, *c):
                r *= RADIUS_CBD
            if phi < np.radians(32):
                r = 0.6
            elif phi < np.radians(60):
                r *= 0.6
            w = sum(float(np.max(g[s][:, 1])) for g in (e, f) for s in "LR") / 2
            A.append(ribbons[arms[i][0]]), B.append(ribbons[arms[j][0]]), C.append(c), R.append(r)
            far.append(w + 2.5 * r + (26 if phi < np.radians(32) else 7))
    if not A:
        return np.array([], dtype=object)
    A, B, R, far = np.array(A, dtype=object), np.array(B, dtype=object), np.array(R), np.array(far)
    disc = shapely.buffer(shapely.points(np.array(C)), far, quad_segs=6)
    ab = shapely.union(shapely.intersection(A, disc), shapely.intersection(B, disc))
    ab = shapely.buffer(ab, 0.02, quad_segs=1, join_style="mitre")
    full = shapely.buffer(shapely.buffer(ab, R, quad_segs=7), -R, quad_segs=7)
    f = shapely.difference(full, ab)
    f = shapely.intersection(f, shapely.buffer(shapely.points(np.array(C)), far * 0.93, quad_segs=6))
    p = polygons(f)
    return p[shapely.area(p) > 0.03]


def pavement(edges, at_node, discs=(), rank=2, islands=()):
    """Union of all real streets (edges by id) with rounded corners, and the ribbon of every street."""
    use = {e["id"]: ribbon(e) for e in edges.values() if e["level"] == 0 and CLASSES[e["cls"]][1] >= rank}
    f = corners(edges, at_node, use)
    parts = [*use.values(), *f, *discs]
    u = shapely.union_all(np.array(parts, dtype=object), grid_size=0.001)
    u = shapely.buffer(shapely.buffer(u, 0.3, quad_segs=2), -0.3, quad_segs=2)
    if len(islands):
        u = shapely.difference(u, shapely.union_all(np.array(list(islands), dtype=object)))
    out = []
    street = shapely.STRtree(np.array(list(use.values()), dtype=object)) if use else None
    for p in polygons(u):
        if p.area < 4 or street is None or not len(street.query(p, predicate="intersects")):
            continue  # turning circles and bays that no street of ours reaches
        holes = [h for h in p.interiors if (q := shapely.Polygon(h)).area > 5 and not shapely.buffer(q, -0.45).is_empty]
        out.append(shapely.Polygon(p.exterior, holes))
    return np.array(out, dtype=object), use


WEIGHT = {"motorway": 5, "trunk": 4, "primary": 3, "secondary": 2.5, "tertiary": 2}  # which road keeps its lanes where two join
FAST = ("motorway", "motorway_link", "trunk", "trunk_link")


def outranks(e, f):
    """Whether e keeps its lanes where f runs into it at a flat angle: the road before the ramp, the broader ramp before the other."""
    if not f["cls"].endswith("_link") and not (e["cls"] in FAST and f["cls"] in FAST):
        return False
    w = lambda x: (WEIGHT.get(x["cls"], 1 if x["cls"].endswith("_link") else 0), sum(l["kind"] == "drive" for l in x["lanes"]), -x["id"])
    return w(e) > w(f)


def heading(e, s):
    S = arc(e["p"])
    f = lambda v: np.array([np.interp(v, S, e["p"][:, 0]), np.interp(v, S, e["p"][:, 1])])
    d = f(min(s + 1.5, S[-1])) - f(max(s - 1.5, 0))
    return d / max(np.hypot(*d), 1e-9)


def reach(edges, nodes, way, found):
    """How far from a junction its area reaches along an approach. `split` found `found` metres; behind a sharp bend it takes
    everything up to the bend, so this looks how far the approach needs to leave the paving of all others that meet there.
    `way`: the pieces of the approach outwards from the junction, (street, end that lies towards it)."""
    if found < 25:
        return found
    i, end = way[0]
    e, rank = edges[i], lambda f: CLASSES[f["cls"]][1]
    half = lambda f: (float(np.median(f["L"][:, 1])) + float(np.median(f["R"][:, 1]))) / 2
    pts = []
    for j, x in way:
        S = arc(edges[j]["p"])
        t = np.arange(0.0, S[-1], 1.0)
        t = t if x == 0 else S[-1] - t
        pts.append(np.stack([np.interp(t, S, edges[j]["p"][:, 0]), np.interp(t, S, edges[j]["p"][:, 1])], 1))
    pts, far = shapely.points(np.concatenate(pts)[:170]), 0
    for j, _ in nodes.get(e["a"] if end == 0 else e["b"], ()):
        if j not in edges or j == i or e["next"][end] and j == e["next"][end][0] or rank(edges[j]) < min(2, rank(e)):
            continue
        clear = np.flatnonzero(shapely.distance(pts, shapely.LineString(edges[j]["p"])) > half(edges[j]) + 0.8 * half(e) + 1)
        far = max(far, clear[0] if len(clear) else len(pts))
    far += 8.0  # for the rounded corner
    return far if found > far + 10 else found


def spans(ok):
    """First and last index of every run of true values."""
    c = np.flatnonzero(np.diff(np.r_[0, np.asarray(ok, int), 0]))
    return [(a, b - 1) for a, b in zip(c[::2], c[1::2])]


PATTERN = 585.12  # metres after which dashes (12.19), slabs (4.57) and kerb stones (3.05) all begin anew


def butt(edges, use, pieces, near=3.6):
    """Where a street only goes on as the next one, both run up to one common cross section: e["butt"][end] is its normal."""
    ends = {}
    for i in use:
        e = edges[i]
        e["butt"] = {}
        ends.setdefault(e["a"], []).append((i, 0)), ends.setdefault(e["b"], []).append((i, 1))
    # Crumbs of a street, a few metres between two cuts of the map, belong to it as well.
    linked = lambda v, i, x: len(v) == 2 and edges[i]["next"][x] is not None and tuple(edges[i]["next"][x]) in v
    for i in use:
        if i not in pieces and (S := float(arc(edges[i]["p"])[-1])) < 6 and all(linked(ends[edges[i][k]], i, x) for x, k in ((0, "a"), (1, "b"))):
            pieces[i] = (0.0, S)
    for v in ends.values():
        if len(v) > 2 or any(i not in pieces for i, _ in v):
            continue
        S = [arc(edges[i]["p"])[-1] for i, _ in v]
        if any((pieces[i][0] if x == 0 else s - pieces[i][1]) > near for (i, x), s in zip(v, S)):
            continue
        (i, x), k = v[0], edges[v[0][0]]["next"][v[0][1]]
        if len(v) == 2 and (k is None or tuple(k) != v[1] or v[0][0] == v[1][0]):
            continue
        e, m = edges[i], normals(edges[i]["p"])[0 if x == 0 else -1]
        m = m / max(np.hypot(*m), 1e-9)
        if k is not None and k[0] in edges:
            f, y = edges[k[0]], k[1]
            n = normals(f["p"])[0 if y == 0 else -1] * (-1 if x == y else 1)
            n = m + n / max(np.hypot(*n), 1e-9)
            n = n / max(np.hypot(*n), 1e-9)
            w = [float(at(g[z], 0.0 if q == 0 else 1e9)) for g, q in ((e, x), (f, y)) for z in "LR"]
            same = max(abs(w[0] - w[3 if x == y else 2]), abs(w[1] - w[2 if x == y else 3])) < 0.12
            if len(v) == 2 and (not same or n @ m < 0.99):
                continue
            if same and n @ m > 0.99:
                m = n
            if len(v) == 2:
                f["butt"][y] = m * (-1 if x == y else 1)
        e["butt"][x] = m
        for (j, z), s in zip(v, S):
            a, b = pieces[j]
            pieces[j] = (0.0, b) if z == 0 else (a, float(s))


def square(e, m, a, b):
    """The normals m of stations from a to b, with the common ones at joints."""
    k = e.get("butt") or {}
    if (a <= 0 and 0 in k) or (b >= arc(e["p"])[-1] and 1 in k):
        m = m.copy()
        if a <= 0 and 0 in k:
            m[0] = k[0]
        if b >= arc(e["p"])[-1] and 1 in k:
            m[-1] = k[1]
    return m


def strip(e, a, b):
    """The plain piece of a street as a polygon."""
    t, q, m, _, _ = outline(e, a, b)
    m = square(e, m, a, b)
    g = shapely.Polygon(np.vstack([q - m * at(e["L"], t)[:, None], (q + m * at(e["R"], t)[:, None])[::-1]]))
    return g if g.is_valid else shapely.buffer(g, 0)


def phase(e, a):
    """The pattern at arc length a, in centimetres."""
    return round(((e.get("phase", 0.0) + a) % PATTERN) * 100)


def split(edges, use, u, inset=0.4, bays=()):
    """Cuts the pavement into plain street pieces (between two arc lengths) and the junction areas left over.

    A street is plain where both its sides lie on the rim of the pavement, where bays for parked cars open beside it, and
    where another carriageway runs alongside. A road also stays plain where a ramp joins it: e["mouth"] tells on which side
    and from where to where, e["joins"] of the ramp where it has become part of the other road."""
    rim = shapely.boundary(u)
    segs = []
    for r in shapely.get_parts(rim):
        c = shapely.get_coordinates(r)
        segs.append(np.stack([c[:-1], c[1:]], 1))
    tree = shapely.STRtree(shapely.linestrings(np.concatenate(segs)))
    ids, T, side, inner, deeper = list(use), [], [], [], []
    for i in ids:
        e = edges[i]
        S = arc(e["p"])[-1]
        t = np.linspace(0, S, max(3, int(np.ceil(S / 1.5))))
        _, _, _, l, r = outline(e)
        s0 = np.unique(np.r_[arc(e["p"]), e["L"][:, 0], e["R"][:, 0]])
        l, r = (np.stack([np.interp(t, s0, x[:, 0]), np.interp(t, s0, x[:, 1])], 1) for x in (l, r))
        d = (r - l) / np.maximum(np.hypot(*(r - l).T), 1e-9)[:, None]
        T.append(t), side.append(np.vstack([l, r])), inner.append(np.vstack([l + d * 0.15, r - d * 0.15])), deeper.append(np.vstack([l + d * 0.9, r - d * 0.9]))
        e["mouth"], e["joins"] = {"L": [], "R": []}, []
    begin = np.r_[0, np.cumsum([2 * len(t) for t in T])]
    own = np.repeat(np.arange(len(ids)), np.diff(begin))
    pt = shapely.points(np.vstack(side))
    _, d = tree.query_nearest(pt, return_distance=True, all_matches=False)
    good = d < 0.15  # hollow corners of the rim are a little rounded
    if len(bays):
        good[shapely.STRtree(shapely.buffer(np.array(list(bays), dtype=object), 0.3)).query(pt, predicate="intersects")[0]] = True
    others = shapely.STRtree(np.array([use[i] for i in ids], dtype=object))
    k, j = others.query(pt, predicate="dwithin", distance=0.7)
    good[k[own[k] != j]] = True
    k, j = others.query(shapely.points(np.vstack(inner)), predicate="intersects")
    k, j = k[own[k] != j], j[own[k] != j]
    deep = shapely.points(np.vstack(deeper))
    taken, mouth, joins = (np.zeros(len(pt), bool) for _ in range(3))
    line = {}
    for a, b in zip(k, j):
        i = own[a]
        e, f = edges[ids[i]], edges[ids[b]]
        if e["cls"] == "motorway" and f["cls"] not in FAST:
            good[a] = True  # a street that ends at the fence
            continue
        first, second = outranks(e, f), outranks(f, e)
        if first or second or e["oneway"] and f["oneway"]:
            g = line.setdefault(b, shapely.LineString(f["p"]))
            v = heading(f, float(shapely.line_locate_point(g, pt[a]))) * (-1 if f["lanes"][0]["dir"] < 0 else 1)
            w = heading(e, T[i][(a - begin[i]) % len(T[i])]) * (-1 if e["lanes"][0]["dir"] < 0 else 1)
            if v @ w < -0.9 and not shapely.intersects(use[ids[b]], deep[a]):
                good[a] = True  # the other carriageway, mapped a little too close
                continue
            if abs(v @ w) > 0.9 and (first or second):
                (mouth if first else joins)[a] = True
                if first:
                    continue
        taken[a] = True
    good = (good | mouth) & ~taken
    pieces = {}
    for i, t, a in zip(ids, T, begin):
        n, e = len(t), edges[i]
        ok = good[a:a + n] & good[a + n:a + 2 * n]
        best = max(spans(ok), key=lambda x: x[1] - x[0], default=(0, 0))
        lo, hi = t[best[0]] + inset, t[best[1]] - inset
        if hi - lo > 3:
            pieces[i] = (float(lo), float(hi))
            for z, m in (("L", mouth[a:a + n]), ("R", mouth[a + n:a + 2 * n])):
                e["mouth"][z] = [(float(t[x]), float(t[y])) for x, y in spans(m) if y > x]
        both = joins[a:a + n] | joins[a + n:a + 2 * n]
        e["joins"] = [(float(t[x]), float(t[y])) for x, y in spans(both)]
    butt(edges, use, pieces)
    strips = [strip(edges[i], a, b) for i, (a, b) in pieces.items()]
    left = shapely.difference(shapely.union_all(u), shapely.union_all(np.array(strips, dtype=object)))
    # without the threads that remain beside strips, and without the double corners that rounding leaves on every arc
    left = shapely.buffer(shapely.buffer(left, -0.02, join_style="mitre"), 0.02, join_style="mitre")
    j = clean(shapely.simplify(left, 0.02), 0.05)
    return pieces, j


def breaks(e, a, b, room=6.0):
    """Where the lines beside a strip change within it, or bend: the ends of the mouths of ramps, and more."""
    return [x for x in [*(x for z in "LR" for y in e.get("mouth", {}).get(z, ()) for x in y), *e.get("bends", ())] if a + room < x < b - room]


def loose(edges, pieces):
    """Edge lines of ramps along the part where they have joined another road and lost their own strip: (kind, points)."""
    ids = [i for i in pieces if edges[i]["cls"] in FAST or edges[i]["cls"] in WEIGHT]
    strip = []
    for i in ids:
        _, _, _, l, r = outline(edges[i], *pieces[i])
        strip.append(shapely.buffer(shapely.Polygon(np.vstack([l, r[::-1]])), 0.2))
    tree = shapely.STRtree(np.array(strip, dtype=object))
    out = []
    for i, e in edges.items():
        if not e.get("joins") or not e["lines"]:
            continue
        S = arc(e["p"])
        a, b = pieces.get(i, (0.0, 0.0))
        x0, x1 = min(x for x, _ in e["joins"]), max(x for _, x in e["joins"])
        if i not in pieces:
            parts = [(x0, x1)]
        else:
            parts = [(max(x0 - 1.5, 0), a)] * (x0 < a) + [(b, min(x1 + 1.5, S[-1]))] * (x1 > b)
        n = normals(e["p"])
        outer = {min(x for x, _ in e["lines"]), max(x for x, _ in e["lines"])}
        for lo, hi in parts:
            if hi - lo < 4:
                continue
            t = np.linspace(lo, hi, int(np.ceil((hi - lo) / 2)) + 1)
            q = np.stack([np.interp(t, S, e["p"][:, 0]), np.interp(t, S, e["p"][:, 1])], 1)
            m = np.stack([np.interp(t, S, n[:, 0]), np.interp(t, S, n[:, 1])], 1)
            for x, k in e["lines"]:
                if x not in outer or k not in (1, 4):
                    continue
                c = q + m * at(e["tracks"][x], t)[:, None]
                free = np.ones(len(c), bool)
                hit, on = tree.query(shapely.points(c), predicate="intersects")
                free[hit[[ids[z] != i for z in on]] if len(hit) else hit] = False
                out += [(k, c[y:z + 1]) for y, z in spans(free) if t[z] - t[y] > 5]
    return out

