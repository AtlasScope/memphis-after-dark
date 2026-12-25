"""Bridges and ramps: deck surfaces with an even grade, barriers along their outline, and piers under them."""
import json
import warnings
from pathlib import Path

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from . import planar
from .graph import CLASSES
from .rail import gentle
from .sections import arc, at, normals

EXTENTS = Path(__file__).parents[1] / "models" / "bridge_extents.json"
DEPTH = 1.45  # deck slab and girders, metres


def river_bridges():
    """Way ids and polygons that the river bridge models draw themselves: {way: polygon}."""
    out = {}
    if EXTENTS.exists():
        for d in json.loads(EXTENTS.read_text())["decks"]:
            g = shapely.buffer(shapely.make_valid(shapely.Polygon(d["polygon"])), 0.3)
            for w in d["osm"]:
                out[w] = shapely.union(out[w], g) if w in out else g
    return out


def trim(edges, own):
    """Takes the parts out that belong to the river bridges. Fully covered edges get level None."""
    for e in edges:
        g = own.get(e["way"])
        if g is None:
            continue
        rest = shapely.difference(shapely.LineString(e["p"]), g)
        parts = [q for q in shapely.get_parts(rest) if q.geom_type == "LineString" and q.length > 1.0]
        if not parts:
            e["level"] = None
            continue
        q = np.asarray(max(parts, key=lambda x: x.length).coords)
        e["shift"] = float(shapely.line_locate_point(shapely.LineString(e["p"]), shapely.Point(q[0])))  # measured widths count from the old beginning
        e["trimmed"] = (not np.allclose(q[0], e["p"][0], atol=0.05), not np.allclose(q[-1], e["p"][-1], atol=0.05))
        e["p"] = q
    return edges


def sections_of(e, step=2.5):
    """Stations of an edge: arc lengths, points, right-hand normals."""
    S, nn = arc(e["p"]), normals(e["p"])
    t = np.unique(np.r_[np.linspace(0, S[-1], max(3, int(np.ceil(S[-1] / step)) + 1)), S])
    t = t[np.r_[True, np.diff(t) > 0.02]]
    q = np.stack([np.interp(t, S, e["p"][:, 0]), np.interp(t, S, e["p"][:, 1])], 1)
    m = np.stack([np.interp(t, S, nn[:, 0]), np.interp(t, S, nn[:, 1])], 1)
    return t, q, m


def profile(E, nodes, up, ground, survey):
    """Heights along all raised edges `up` (ids): the surveyed deck, spanned where there is none,
    and tied to the ground where a deck begins. Sets e["dh"]: arc, height at the middle, slope to the right."""
    raw = {}
    for i in up:
        e = E[i]
        t, q, m = sections_of(e)
        w = [max(0.6, at(e[s], t).mean() - 0.9) for s in "LR"]
        v = np.stack([survey(q + m * o) for o in (-w[0], -w[0] / 2, 0, w[1] / 2, w[1])])
        ok = np.isfinite(v)
        n = ok.sum(0)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # stations without any survey
            h = np.where(n > 1, np.nanmedian(np.where(ok, v, np.nan), 0) if ok.any() else 0, np.nan)
        slope = np.nan
        if (ok[0] & ok[-1]).sum() > 3:
            slope = np.nanmedian(np.where(ok[0] & ok[-1], v[-1] - v[0], np.nan)) / (w[0] + w[1])
        raw[i] = [t, q, h, float(np.clip(np.nan_to_num(slope), -0.08, 0.08))]
    # one height per node: the ground at an abutment, else what the decks say
    H = {}
    for node, ends in nodes.items():
        r = [(i, k) for i, k in ends if i in raw]
        if not r:
            continue
        p = E[r[0][0]]["p"][0 if r[0][1] == 0 else -1]
        flat = [i for i, _ in ends if i in E and E[i]["level"] == 0]
        v = [x for i, k in r if np.isfinite(x := raw[i][2][0 if k == 0 else -1])]
        g = float(ground(p[None])[0])
        if flat or len(ends) == 1:
            H[node] = g if not v or abs(np.median(v) - g) < 2.5 else float(np.median(v))
        elif v:
            H[node] = float(np.median(v))
    # nodes in the air without a survey: spread the known heights along the decks
    for _ in range(60):
        add = {}
        for i in up:
            e = E[i]
            for a, b in ((e["a"], e["b"]), (e["b"], e["a"])):
                if a in H and b not in H:
                    add.setdefault(b, []).append((H[a], raw[i][0][-1]))
        if not add:
            break
        for n, v in add.items():
            v = np.array(v)
            H[n] = float((v[:, 0] / (v[:, 1] + 1)).sum() / (1 / (v[:, 1] + 1)).sum())
    for i in up:
        e = E[i]
        t, q, h, slope = raw[i]
        a, b = H.get(e["a"]), H.get(e["b"])
        a = a if a is not None else float(ground(q[:1])[0])
        b = b if b is not None else float(ground(q[-1:])[0])
        ok = np.isfinite(h)
        line = a + (b - a) * t / t[-1]
        if ok.sum() > 3:
            x, y = np.r_[-0.01, t[ok], t[-1] + 0.01], np.r_[a, h[ok], b]
            v = np.interp(t, x, y)
        else:
            v = line
        u = np.arange(0, t[-1] + 2, 2.0)
        w = np.interp(u, t, v)
        for _ in range(2):
            s = gaussian_filter1d(w, 4, mode="nearest")
            w = np.clip(w, s - 0.25, s + 0.25)
        w = gentle(gaussian_filter1d(w, 3, mode="nearest"), 2.0, 0.09)
        v = np.interp(t, u, w)
        # meet the neighbours exactly
        f = np.clip(1 - t / min(30.0, t[-1]), 0, 1)
        g = np.clip(1 - (t[-1] - t) / min(30.0, t[-1]), 0, 1)
        sm = lambda x: x * x * (3 - 2 * x)
        v = v + (a - v[0]) * sm(f) + (b - v[-1]) * sm(g)
        e["dh"] = np.stack([t, v], 1)
        e["slope"] = slope
    return H


class Decks:
    """All raised roads among the edges E: plan per level, surface heights, barriers and piers."""

    def __init__(self, E, nodes, ground, survey, below):
        self.E = E
        up = [i for i, e in E.items() if e["level"] is not None and e["level"] > 0]
        self.up = up
        self.pieces, self.polys, self.rims, self.piers = {}, [], [], []
        if not up:
            return
        if any(E[i].get("dh") is None for i in up):
            profile(E, nodes, up, ground, survey)
        P, V = [], []
        for i in up:
            e = E[i]
            t, q, m = sections_of(e, 2.0)
            h = np.interp(t, e["dh"][:, 0], e["dh"][:, 1])
            for o in (-at(e["L"], t), np.zeros(len(t)), at(e["R"], t)):
                P.append(q + m * o[:, None]), V.append(h + o * e["slope"])
        self.tree, self.val = cKDTree(np.vstack(P)), np.concatenate(V)
        levels = sorted({E[i]["level"] for i in up})
        for L in levels:
            sub = {i: dict(E[i], level=0) for i in up if E[i]["level"] == L}
            at_node = {k: [x for x in v if x[0] in sub] for k, v in nodes.items()}
            at_node = {k: v for k, v in at_node.items() if v}
            u, use = planar.pavement(sub, at_node, rank=0)
            pieces, rest = planar.split(sub, use, u, inset=0.05)
            for i, e in sub.items():
                E[i]["mouth"], E[i]["joins"], E[i]["butt"] = e.get("mouth", {}), e.get("joins", []), e.get("butt", {})
            self.pieces.update(pieces)
            self.polys += list(rest)
            self.outline(sub, at_node, nodes, u)
            self.columns(sub, pieces, u, ground, below)

    def height(self, p):
        d, k = self.tree.query(p, k=4)
        w = 1 / (d + 0.05) ** 2
        return (self.val[k] * w).sum(1) / w.sum(1)

    def outline(self, sub, at_node, nodes, u):
        """Barrier lines: the rim of the deck without the joints where it meets the ground or another level."""
        cuts = []
        for n, ends in at_node.items():
            for i, k in ends:
                if len(nodes.get(n, [])) > len(ends) or len(ends) == 1:
                    e = sub[i]
                    q = e["p"][0 if k == 0 else -1]
                    m = normals(e["p"])[0 if k == 0 else -1]
                    a, b = at(e["L"], 0 if k == 0 else 1e9), at(e["R"], 0 if k == 0 else 1e9)
                    cuts.append(shapely.LineString([q - m * (a + 0.6), q + m * (b + 0.6)]))
        gap = shapely.union_all([shapely.buffer(c, 0.35, cap_style="flat") for c in cuts]) if cuts else None
        for p in u:
            for r in [p.exterior, *p.interiors]:
                if shapely.is_ccw(r) != (r is p.exterior):
                    r = shapely.reverse(r)
                g = shapely.difference(r, gap) if gap is not None else r
                g = shapely.line_merge(g) if g.geom_type == "MultiLineString" else g
                for q in shapely.get_parts(g):
                    if q.length < 2:
                        continue
                    c = shapely.get_coordinates(shapely.segmentize(shapely.simplify(q, 0.03), 9.0))
                    self.rims.append((c, self.height(c)))

    def columns(self, sub, pieces, u, ground, below):
        """A row of columns about every 26 m, never on a road or track."""
        for i, (a, b) in pieces.items():
            e = sub[i]
            S = arc(e["p"])[-1]
            n = int(round(S / 27))
            if n < 2:
                continue
            for k in range(1, n):
                for shift in (0, 4, -4, 8, -8, 11, -11):
                    s = S * k / n + shift
                    if not 5 < s < S - 5:
                        continue
                    t, q, m = np.array([s]), None, None
                    A, nn = arc(e["p"]), normals(e["p"])
                    q = np.array([np.interp(s, A, e["p"][:, 0]), np.interp(s, A, e["p"][:, 1])])
                    m = np.array([np.interp(s, A, nn[:, 0]), np.interp(s, A, nn[:, 1])])
                    l, r = float(at(e["L"], s)), float(at(e["R"], s))
                    cap = shapely.LineString([q - m * (l - 0.9), q + m * (r - 0.9)])
                    g = float(ground(q[None])[0])
                    top = float(np.interp(s, e["dh"][:, 0], e["dh"][:, 1])) - DEPTH
                    if top - g < 2.6:
                        break
                    if below is not None and shapely.intersects(below, shapely.buffer(cap, 0.8)):
                        continue
                    mid = q + m * (r - l) / 2
                    self.piers.append((mid[0], mid[1], g - 0.6, top, (l + r) / 2 - 0.5, np.arctan2(m[1], m[0]) % np.pi))
                    break
