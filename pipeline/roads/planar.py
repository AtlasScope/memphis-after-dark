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


def split(edges, use, u, inset=0.4):
    """Cuts the pavement into plain street pieces (between two arc lengths) and the junction areas left over."""
    rim = shapely.boundary(u)
    segs = []
    for r in shapely.get_parts(rim):
        c = shapely.get_coordinates(r)
        segs.append(np.stack([c[:-1], c[1:]], 1))
    tree = shapely.STRtree(shapely.linestrings(np.concatenate(segs)))
    pieces = {}
    for i in use:
        e = edges[i]
        S = arc(e["p"])[-1]
        n = max(3, int(np.ceil(S / 1.5)))
        t = np.linspace(0, S, n)
        _, q, m, l, r = outline(e)
        s0 = np.unique(np.r_[arc(e["p"]), e["L"][:, 0], e["R"][:, 0]])
        l = np.stack([np.interp(t, s0, l[:, 0]), np.interp(t, s0, l[:, 1])], 1)
        r = np.stack([np.interp(t, s0, r[:, 0]), np.interp(t, s0, r[:, 1])], 1)
        pt = shapely.points(np.vstack([l, r]))
        (_, _), d = tree.query_nearest(pt, return_distance=True, all_matches=False)
        ok = (d[:n] < 0.05) & (d[n:] < 0.05)
        best, a = (0, 0), None
        for k in range(n + 1):
            on = k < n and ok[k]
            if on and a is None:
                a = k
            if not on and a is not None:
                if k - 1 - a > best[1] - best[0]:
                    best = (a, k - 1)
                a = None
        lo, hi = t[best[0]] + inset, t[best[1]] - inset
        if hi - lo > 3:
            pieces[i] = (float(lo), float(hi))
    strips = []
    for i, (a, b) in pieces.items():
        _, _, _, l, r = outline(edges[i], a, b)
        g = shapely.Polygon(np.vstack([l, r[::-1]]))
        strips.append(g if g.is_valid else shapely.buffer(g, 0))
    left = shapely.difference(shapely.union_all(u), shapely.union_all(np.array(strips, dtype=object)))
    j = clean(left, 0.05)
    return pieces, j
