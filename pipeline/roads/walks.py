"""What lies along the pavement: raised kerbs, ramps, sidewalks, grass strips, medians and paths."""
import functools
import json
from pathlib import Path

import numpy as np
import shapely

from .graph import CLASSES
from .measure import OFF
from .planar import CBD, clean, outline, polygons
from .sections import arc

KERB = 0.15
STEP = 2.0


def ring_points(c, step=STEP):
    """Even samples on a closed ring with the outward normal (rings run with the pavement on their left)."""
    d = np.hypot(*np.diff(c, axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    n = max(4, int(round(s[-1] / step)))
    t = np.arange(n) * s[-1] / n
    f = lambda v: np.stack([np.interp(v % s[-1], s, c[:, 0]), np.interp(v % s[-1], s, c[:, 1])], 1)
    q, u = f(t), f(t + 0.5) - f(t - 0.5)
    u /= np.maximum(np.hypot(*u.T), 1e-9)[:, None]
    return t, q, np.stack([u[:, 1], -u[:, 0]], 1), s[-1]


def runs(v, least):
    """Removes runs shorter than `least` samples from a cyclic array of labels."""
    v = v.copy()
    n = len(v)
    for _ in range(3):
        cut = np.flatnonzero(v != np.roll(v, 1))
        if len(cut) < 2:
            return v
        size = np.diff(np.r_[cut, cut[0] + n])
        k = int(size.argmin())
        if size[k] >= least:
            return v
        short = np.flatnonzero(size < least)
        for k in short:
            v[np.arange(cut[k], cut[k] + size[k]) % n] = v[cut[k] - 1]
    return v


def median_cyclic(v, k):
    w = np.stack([np.roll(v, i) for i in range(-k, k + 1)])
    return np.median(w, 0)


def bands(e, m, side):
    """Grass strip and walk beyond one kerb, read from the mean greenness and brightness across the street."""
    if m is None or not e["measured"][0 if side == "L" else 1]:
        return None
    sg = -1 if side == "L" else 1
    o = np.arange(0.4, 6.1, 0.25)
    at = (np.median(e[side][:, 1]) if "drawn" in e else m[side + "m"]) + o
    g = np.interp(sg * at, OFF, m["nd"])
    l = np.interp(sg * at, OFF, m["lum"])
    near, wide = g[(o > 0.6) & (o < 1.6)].mean(), g[(o > 1.4) & (o < 3.2)].mean()
    out = dict(paved=bool(near < 0.045 and wide < 0.09), green=float(near))
    # a walk behind grass: a pale dip in greenness about 1.4 m wide
    k = np.ones(5) / 5
    gs, ls = np.convolve(g, k, "same"), np.convolve(l, k, "same")
    dip = np.zeros(len(o))
    for i in range(5, len(o) - 6):
        dip[i] = (min(gs[i - 5], gs[i + 5]) - gs[i]) / 0.05 + (ls[i] - 0.5 * (ls[i - 5] + ls[i + 5])) / 9
    i = int(dip.argmax())
    out["walk"] = float(o[i]) if dip[i] > 1.1 and not out["paved"] else None
    return out


def edge_sides(edges, pieces, kerbs):
    """Side lines of all plain pieces with what is known about them, for look-up by position."""
    lines, info = [], []
    for i, (a, b) in pieces.items():
        e = edges[i]
        _, _, _, l, r = outline(e, a, b)
        fast = e["cls"] in ("motorway", "motorway_link", "trunk", "trunk_link")
        m = kerbs.get(e["key"])
        for k, c in enumerate((l, r)):
            side = "LR"[k]
            st = e["step"][k]
            raised = st > (0.075 if fast else 0.04) if st is not None else not fast and CLASSES[e["cls"]][1] >= 3 and shapely.contains_xy(CBD, *c[0]) or (st is None and not fast and e["cls"] in ("residential", "tertiary", "secondary", "primary", "unclassified", "pedestrian"))
            # Downtown every street has kerbs. Where the survey shows no step, a parked car is assumed to have hidden it.
            raised = (raised or not fast and shapely.contains_xy(CBD, *c[0])) and not e.get("flush")
            lines.append(shapely.LineString(c))
            info.append(dict(edge=i, side=side, raised=bool(raised), band=bands(e, m, side), fast=fast))
    return shapely.STRtree(np.array(lines, dtype=object)), info


def nearest(tree, p, far):
    pt = shapely.points(p)
    (a, b), d = tree.query_nearest(pt, return_distance=True, all_matches=False, max_distance=far)
    k = np.full(len(p), -1)
    dd = np.full(len(p), np.inf)
    k[a], dd[a] = b, d
    return k, dd


def first_hit(tree, geo, p, n, far, near=0.0):
    """Distance along the normals to the first geometry."""
    ray = shapely.linestrings(np.stack([p + n * near, p + n * far], 1))
    i, j = tree.query(ray, predicate="intersects")
    out = np.full(len(p), np.inf)
    if len(i):
        d = near + shapely.distance(shapely.get_point(ray[i], 0), shapely.intersection(geo[j], ray[i]))
        np.minimum.at(out, i, d)
    return out


@functools.lru_cache(maxsize=1)
def parks():
    """The paving of the river parks, drawn by pipeline/ground_detail in finer detail than the map knows."""
    f = Path(__file__).resolve().parents[1] / "ground_detail/plan.json"
    if not f.exists():
        return shapely.Polygon()
    g = [shapely.make_valid(shapely.Polygon(r[0], r[1:])) for s in json.loads(f.read_text()) for r in s["rings"]]
    return shapely.union_all(shapely.buffer(g, 0.02))


def outside_parks(ways):
    """Paths of the map without the stretches that are paved already, and without their doubles a step beside them."""
    done, out = parks(), []
    near = shapely.buffer(done, 2.8)
    shapely.prepare(near)
    for w in ways:
        if not near.intersects(w["g"]):
            out.append(w)
            continue
        for g in shapely.get_parts(shapely.difference(w["g"], done)):
            # a short way between two paved places that whoever drew the paving left out is not there
            if g.length <= 4 or g.length < 30 and all(near.intersects(shapely.Point(g.coords[k])) for k in (0, -1)):
                continue
            if shapely.intersection(g, near).length < 0.6 * g.length:
                out.append(dict(w, g=g))
    return out


def longer(g, m):
    """A line that runs on at both ends by m metres."""
    p = np.asarray(g.coords)[:, :2]
    u, v = p[0] - p[1], p[-1] - p[-2]
    return shapely.LineString([p[0] + u / max(np.hypot(*u), 1e-6) * m, *p, p[-1] + v / max(np.hypot(*v), 1e-6) * m])


class Side:
    """Everything needed to decide, point by point, what a kerb looks like and what follows behind it."""

    def __init__(self, osm, edges, pieces, kerbs, box, buildings, minor):
        self.sides, self.info = edge_sides(edges, pieces, kerbs)
        b = shapely.box(*box)
        walk, cross, wide = [], [], []
        for w in osm["roads"]:
            t = w["tags"]
            h = t.get("highway")
            if h not in ("footway", "cycleway", "path", "steps") or not b.intersects(w["g"]) or t.get("bridge") or t.get("tunnel") or t.get("indoor") == "yes" or t.get("area") == "yes":
                continue
            k = t.get("footway") or t.get("cycleway") or t.get("path")
            (cross if k == "crossing" else walk if k == "sidewalk" else wide).append(w)
        self.walk, self.cross, self.paths = outside_parks(walk), cross, outside_parks(wide)
        self.walk_g = np.array([w["g"] for w in self.walk], dtype=object)
        self.walk_t = shapely.STRtree(self.walk_g)
        self.cross_g = np.array([longer(w["g"], 2.2) for w in cross], dtype=object)  # some end before the kerb
        self.cross_t = shapely.STRtree(self.cross_g)
        self.build_g = np.asarray(buildings, dtype=object)
        self.build_t = shapely.STRtree(self.build_g)
        self.minor_g = np.asarray(minor, dtype=object)
        self.minor_t = shapely.STRtree(self.minor_g)

    def rings(self, u):
        for p in u:
            p = shapely.geometry.polygon.orient(p, 1.0)
            for r in [p.exterior, *p.interiors]:
                yield np.asarray(r.coords)[:, :2]

    def profile(self, c):
        """Kerb height and the strips behind the kerb at even samples of one ring."""
        t, p, n, S = ring_points(c)
        k, d = nearest(self.sides, p, 24)
        raised = np.array([self.info[i]["raised"] if i >= 0 else True for i in k])
        raised = runs(raised, 5)
        # driveways, alleys: the kerb dips
        pt = shapely.points(p)
        i, _ = self.minor_t.query(pt, predicate="intersects")
        dip = np.zeros(len(p), bool)
        dip[i] = True
        # kerb ramps where a marked or mapped crossing meets the kerb
        ramp = np.zeros(len(p), bool)
        if len(self.cross_g):
            (i, _), _ = self.cross_t.query_nearest(pt, max_distance=1.3, return_distance=True)
            ramp[i] = True
        sw = first_hit(self.walk_t, self.walk_g, p, n, 9.0) if len(self.walk_g) else np.full(len(p), np.inf)
        bd = first_hit(self.build_t, self.build_g, p, n, 14.0) if len(self.build_g) else np.full(len(p), np.inf)
        paved = np.zeros(len(p), bool)
        own = np.full(len(p), np.inf)
        for j, i in enumerate(k):
            b = self.info[i]["band"] if i >= 0 else None
            if b:
                paved[j] = b["paved"]
                own[j] = b["walk"] if b["walk"] is not None else np.inf
        cbd = shapely.contains_xy(CBD, p[:, 0], p[:, 1])
        fast = np.array([self.info[i]["fast"] if i >= 0 else False for i in k])
        paved = runs(paved | (cbd & (bd < 6)), 6)
        inner = np.zeros(len(p))
        outer = np.zeros(len(p))
        has = np.isfinite(sw)
        a = has & paved
        outer[a] = np.maximum(sw[a] + 0.95, 1.6)
        b = has & ~paved
        inner[b] = np.where(sw[b] > 1.35, sw[b] - 0.8, 0)
        outer[b] = np.maximum(sw[b] + 0.8, 1.5)
        a = ~has & paved & cbd & ~fast
        outer[a] = np.minimum(bd[a], 3.2)
        a = ~has & np.isfinite(own) & ~fast
        inner[a], outer[a] = np.where(own[a] > 1.35, own[a] - 0.7, 0), own[a] + 0.7
        a = ~has & paved & ~cbd & ~fast & ~np.isfinite(own)
        outer[a] = 1.6
        inner, outer = median_cyclic(inner, 3), median_cyclic(outer, 3)
        # downtown the walk runs up to the house fronts
        fill = (bd < outer + (3.4 if len(p) else 0)) & paved
        outer = np.where(fill, np.maximum(bd + 0.3, 0.8), np.minimum(outer, np.where(np.isfinite(bd), np.maximum(bd - 0.0, 0.6), 99)))
        inner = np.minimum(inner, np.maximum(outer - 1.0, 0))
        return dict(t=t, p=p, n=n, S=S, raised=raised, dip=dip, ramp=ramp, inner=inner, outer=outer, fast=fast)


def quads(p, n, a, b):
    """Cells between two offset curves of a ring, for union."""
    x, y = p + n * a[:, None], p + n * b[:, None]
    c = np.stack([x, np.roll(x, -1, 0), np.roll(y, -1, 0), y, x], 1)
    ok = (b - a > 0.05) & (np.roll(b - a, -1) > 0.05)
    g = shapely.polygons(c[ok])
    good = shapely.is_valid(g)
    return np.r_[g[good], shapely.convex_hull(g[~good])]


def strips(side, u):
    """Union of all sidewalks and of all grass strips along the pavement, plus the kerb profile per ring."""
    walk, verge, rings = [], [], []
    for c in side.rings(u):
        f = side.profile(c)
        f["c"] = c
        rings.append(f)
        walk.append(quads(f["p"], f["n"], f["inner"], f["outer"]))
        verge.append(quads(f["p"], f["n"], np.zeros(len(f["p"])), f["inner"]))
    return np.concatenate(walk), np.concatenate(verge), rings


def path_width(t):
    from .graph import metres

    w = metres(t.get("width"))
    if w:
        return min(max(w, 0.9), 8)
    h = t.get("highway")
    if t.get("name") == "Main Street Pedestrian Mall":
        return 4.5
    if h == "cycleway":
        return 3.0
    if t.get("footway") == "crossing":
        return 3.0
    if h == "steps":
        return 2.4
    return {"asphalt": 2.6, "concrete": 2.2, "paving_stones": 2.4}.get(t.get("surface"), 1.7)
