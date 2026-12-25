"""Railway and trolley tracks: smooth centre lines with an even grade, turnouts, and where streets cross them."""
import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d, median_filter

from common import GAUGE_ZERO
from rail_level import carried, cuts

from . import earthworks, source
from .graph import level, number, smooth
from .sections import arc, normals

MAIN, YARD, STREET, BRIDGE, TRAM = range(5)
HEAD = 0.165  # top of the rail above the ties
GAUGE = 1.435
TIE = 0.495  # metres from tie to tie
GONE = {"abandoned", "disused", "razed", "dismantled", "platform", "construction", "proposed", "signal_box", "station"}


def kind(t):
    if t.get("railway") in ("tram", "light_rail"):
        return TRAM
    return YARD if t.get("service") in ("yard", "spur", "siding", "crossover") or t.get("usage") == "industrial" else MAIN


def weight(e):
    """Main lines run straight through a switch, sidings leave it."""
    return {MAIN: 2, TRAM: 1, YARD: 0}[kind(e["tags"])] - (0.5 if e["tags"].get("service") == "crossover" else 0)


def gentle(v, step, most):
    """The nearest evenly spaced profile that nowhere climbs faster than `most`."""
    lo, hi = v.copy(), v.copy()
    for a in (lo, hi):
        g = most * step * (1 if a is lo else -1)
        f = min if a is lo else max
        for i in range(1, len(a)):
            a[i] = f(a[i], a[i - 1] + g)
        for i in range(len(a) - 2, -1, -1):
            a[i] = f(a[i], a[i + 1] + g)
    return (lo + hi) / 2


def out(e, end, reach=15.0):
    p = e["p"] if end == 0 else e["p"][::-1]
    s = arc(p)
    r = min(reach, s[-1])
    q = np.array([np.interp(r, s, p[:, 0]), np.interp(r, s, p[:, 1])]) - p[0]
    return q / max(np.hypot(*q), 1e-9)


class Rails:
    """edges: id, way, tags, a, b, ids, p, level. next[(edge, end)]: the ends a train can go on to, straightest first."""

    def __init__(self, osm, box):
        ways = []
        b = shapely.box(*box)
        for w in osm["rail"]:
            t = w["tags"]
            if t.get("railway") not in ("rail", "tram", "light_rail") or not w["nodes"] or w["g"].geom_type != "LineString" or not b.intersects(w["g"]):
                continue
            ways.append(w)
        use = {}
        for w in ways:
            n = w["nodes"]
            for i, k in enumerate(n):
                use[k] = use.get(k, 0) + (2 if i in (0, len(n) - 1) else 1)
        self.edges, self.at = [], {}
        for w in ways:
            n, p = w["nodes"], np.asarray(w["g"].coords)[:, :2]
            cuts = [0] + [i for i in range(1, len(n) - 1) if use[n[i]] > 1] + [len(n) - 1]
            for i, j in zip(cuts, cuts[1:]):
                if np.hypot(*np.diff(p[i:j + 1], axis=0).T).sum() < 0.3:
                    continue
                e = dict(id=len(self.edges), way=w["id"], tags=w["tags"], a=n[i], b=n[j], ids=tuple(n[i:j + 1]), p=p[i:j + 1], level=level(w["tags"]))
                self.edges.append(e)
                self.at.setdefault(n[i], []).append((e["id"], 0))
                self.at.setdefault(n[j], []).append((e["id"], 1))
        self.link()
        self.bend()
        self.chain()

    def link(self):
        """Which way trains can go at every joint: anything that turns by less than 35 degrees."""
        E = self.edges
        self.next, self.through = {}, {}
        for node, ends in self.at.items():
            v = [out(E[i], k) for i, k in ends]
            pairs = []
            for x in range(len(ends)):
                for y in range(x + 1, len(ends)):
                    turn = np.degrees(np.arccos(np.clip(-(v[x] @ v[y]), -1, 1)))
                    if turn < 35:
                        pairs.append((turn - 3 * (weight(E[ends[x][0]]) + weight(E[ends[y][0]])), x, y))
            used = set()
            for _, x, y in sorted(pairs):
                a, b = ends[x], ends[y]
                self.next.setdefault(a, []).append(b)
                self.next.setdefault(b, []).append(a)
                if x not in used and y not in used:
                    used |= {x, y}
                    self.through[a], self.through[b] = b, a

    def bend(self):
        far = lambda k: (self.edges[k[0]]["p"][1] if k[1] == 0 else self.edges[k[0]]["p"][-2]) if k else None
        for e in self.edges:
            k = [(self.next.get((e["id"], z)) or [None])[0] for z in (0, 1)]
            e["q"] = smooth(e["p"], far(k[0]), far(k[1]), 0.015)
        by = {e["id"]: e for e in self.edges}
        for e in self.edges:  # a track that branches off begins exactly on the one it leaves
            for z in (0, 1):
                on = (self.next.get((e["id"], z)) or [None])[0]
                if on is None or self.through.get((e["id"], z)) == on:
                    continue
                q = e["q"]
                d = by[on[0]]["q"][0 if on[1] == 0 else -1] - q[0 if z == 0 else -1]
                r = arc(q) if z == 0 else arc(q)[-1] - arc(q)
                f = np.clip(1 - r / min(30.0, 0.8 * r.max() + 0.01), 0, 1)
                e["q"] = q + d * (f * f * (3 - 2 * f))[:, None]
        for e in self.edges:
            e["p"] = e.pop("q")

    def chain(self):
        """Continuous tracks: lists of (edge, forward)."""
        seen, self.chains = set(), []
        for e in self.edges:
            if e["id"] in seen:
                continue
            i, k = e["id"], 0  # walk back to the beginning
            hit = {i}
            while (p := self.through.get((i, k))) and p[0] not in hit:
                i, k = p[0], 1 - p[1]
                hit.add(i)
            c, i, k = [], i, 1 - k  # k: the end we leave through
            while i not in seen:
                seen.add(i)
                c.append((i, k == 1))
                p = self.through.get((i, k))
                if not p:
                    break
                i, k = p[0], 1 - p[1]
            self.chains.append(c)

    def points(self, c, step):
        """A chain as points about `step` apart, with the edge each belongs to."""
        P, W = [], []
        for i, fwd in c:
            p = self.edges[i]["p"] if fwd else self.edges[i]["p"][::-1]
            s = arc(p)
            t = np.unique(np.r_[np.linspace(0, s[-1], max(2, int(np.ceil(s[-1] / step)) + 1)), s])
            q = np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)
            a = 1 if P else 0
            P.append(q[a:]), W.append(np.full(len(q) - a, i))
        p, w = np.vstack(P), np.concatenate(W)
        k = np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 0.02]
        return p[k], w[k]

    def profile(self, ground, deck, sigma=9.0, fixed=None, onto=None):
        """Heights of the tie tops: the ground smoothed along the track, bridges from the deck raster or spanned.
        `fixed(p)` gives the height where another model already carries the track, NaN elsewhere; `onto(p)` moves the
        points of a track sideways onto the rails of such a model."""
        self.lines = []
        for c in self.chains:
            p, who = self.points(c, 2.0)
            if len(p) < 2:
                continue
            p = onto(p) if onto else p
            s, n = arc(p), normals(p)
            up = np.array([self.edges[i]["level"] for i in who])
            tram, on = kind(self.edges[who[0]]["tags"]) == TRAM, np.zeros(len(p), bool)
            h = np.stack([ground(p + n * o) for o in (-0.8, 0.0, 0.8)])
            h = np.where(np.isfinite(h).all(0), np.median(np.nan_to_num(h), 0), np.nan)
            if (up > 0).any():
                d = np.stack([deck(p + n * o) for o in (-0.8, -0.4, 0.0, 0.4, 0.8)])
                d = np.median(d, 0) if tram else d.max(0)  # open ties let the survey see through, streets do not
                # embankments end a little before or after the mapped bridge
                near = np.interp(s, s, gaussian_filter1d((up > 0).astype(float), 4)) > 0.02
                on = (up > 0) | near & (d > np.nan_to_num(h, nan=-900.0) + 1)
                h = np.where(on, np.where(d > -900, d, np.nan), h)
            if (up < 0).any():
                h[up < 0] = np.nan
            own = fixed(p) if fixed else np.full(len(p), np.nan)
            held = np.isfinite(own)
            h = np.where(held, own, h)
            low, open_ = h.copy(), np.zeros(len(p), bool)
            if not tram:  # streets cut below the rails that the map does not mark as such
                open_, leave = cuts(s, h)
                h[leave & ~held & ~on] = np.nan
            h = np.where(held, own, carried(s, h, on & ~held, 0.035 if tram else 0.01))
            ok = np.isfinite(h)
            if ok.sum() < 2:
                continue
            h = np.interp(s, s[ok], h[ok])
            # a robust, evenly spaced smoothing: cars on crossings and ballast heaps must not lift the rails
            t = np.arange(0, s[-1] + 2, 2.0)
            v = np.interp(t, s, h)
            m = median_filter(v, 15, mode="nearest")
            v = np.where(v > m + 0.4, m, v)  # poles and wires above a bridge, which the survey took for its deck
            for _ in range(3):
                m = gaussian_filter1d(v, sigma / 2, mode="nearest")
                v = np.clip(v, m - 0.12, m + 0.12)
            v = gentle(v, 2.0, 0.065 if tram else 0.03)
            v = gaussian_filter1d(v, sigma / 3, mode="nearest")
            v = np.interp(s, t, v) + 0.04
            if held.any():  # run into the bridge without a step
                x = np.flatnonzero(held)
                k = x[np.clip(np.searchsorted(x, np.arange(len(p))), 0, len(x) - 1)]
                j = x[np.clip(np.searchsorted(x, np.arange(len(p))) - 1, 0, len(x) - 1)]
                k = np.where(np.abs(s[k] - s) < np.abs(s[j] - s), k, j)
                f = np.clip(1 - np.abs(s[k] - s) / 120, 0, 1)
                v = np.where(held, own, v + (own[k] - v[k]) * f * f * (3 - 2 * f))
            self.lines.append(dict(p=p, who=who, h=v, s=s, chain=c, held=held, open=open_ & (v - np.nan_to_num(low, nan=1e3) > 2.5)))
        self.touch()
        self.meet()

    def cut(self, box, margin=60):
        """The same tracks without those far from a box. Numbers stay, so that all blocks speak of the same lines."""
        import copy

        far = np.array([[-1e7, -1e7], [-1e7, -1e7 + 1]])
        no_edge = dict(id=-1, tags={}, p=far, level=-9)
        no_line = dict(p=far, who=np.zeros(2, int), h=np.zeros(2), s=np.array([0.0, 1.0]), chain=[], held=np.zeros(2, bool), open=np.zeros(2, bool))
        near = lambda p: (p.max(0) > (box[0] - margin, box[1] - margin)).all() and (p.min(0) < (box[2] + margin, box[3] + margin)).all()
        out = copy.copy(self)
        out.lines = [l if near(l["p"]) else no_line for l in self.lines]
        used = {0, *(int(i) for l in out.lines for i in np.unique(l["who"]))}
        out.edges = [e if i in used else no_edge for i, e in enumerate(self.edges)]
        out.next = out.through = out.at = out.chains = None
        return out

    def touch(self):
        """The end of a track lies on the track it leaves, also where that one was moved in its turn. Returns how far each end went."""
        whole = np.array([shapely.LineString(l["p"]) for l in self.lines], dtype=object)
        tree, moved = shapely.STRtree(whole), []
        for k, l in enumerate(self.lines):
            for end in (0, -1):
                q = shapely.Point(l["p"][end])
                on = [j for j in tree.query(q, predicate="dwithin", distance=1.6) if j != k]
                if not on:
                    continue
                g = min((whole[j] for j in on), key=q.distance)
                d = np.asarray(shapely.line_interpolate_point(g, shapely.line_locate_point(g, q)).coords[0])[:2] - l["p"][end]
                if np.hypot(*d) < 0.02:
                    continue
                r = l["s"] if end == 0 else l["s"][-1] - l["s"]
                f = np.clip(1 - r / min(30.0, 0.8 * r.max() + 0.01), 0, 1)
                l["p"] = l["p"] + d * (f * f * (3 - 2 * f))[:, None]
                l["s"] = arc(l["p"])
                whole[k] = shapely.LineString(l["p"])
                moved.append((*l["p"][end], np.hypot(*d)))
        return moved

    def meet(self):
        """Where a siding leaves, both tracks get one height."""
        where = {}
        for k, l in enumerate(self.lines):
            first = l["who"][0], l["who"][-1]
            for end, i in ((0, first[0]), (1, first[1])):
                e = self.edges[i]
                fwd = dict(l["chain"])[i]
                node = (e["a"] if fwd else e["b"]) if end == 0 else (e["b"] if fwd else e["a"])
                where.setdefault(node, []).append((k, end))
        from scipy.spatial import cKDTree

        P = np.vstack([l["p"] for l in self.lines])
        K = np.concatenate([np.full(len(l["p"]), k) for k, l in enumerate(self.lines)])
        J = np.concatenate([np.arange(len(l["p"])) for l in self.lines])
        tree = cKDTree(P)
        for _ in range(2):
            for node, ends in where.items():
                for k, end in ends:
                    l = self.lines[k]
                    q = l["p"][0 if end == 0 else -1]
                    near = [j for j in tree.query_ball_point(q, 1.6) if K[j] != k]
                    if not near:
                        continue
                    j = min(near, key=lambda j: np.hypot(*(P[j] - q)))
                    goal = self.lines[K[j]]["h"][J[j]]
                    d = goal - l["h"][0 if end == 0 else -1]
                    if abs(d) > 1.5:
                        continue
                    r = l["s"] if end == 0 else l["s"][-1] - l["s"]
                    f = np.clip(1 - r / min(45.0, l["s"][-1]), 0, 1)
                    l["h"] = l["h"] + d * f * f * (3 - 2 * f)
        for _ in range(6):  # a neighbour may have moved in its turn
            if not self.climb():
                break

    def climb(self):
        """A track that leaves the bank of a main line runs down to the level ground slowly. Returns the places."""
        place, found = {i: k for k, l in enumerate(self.lines) for i, _ in l["chain"]}, []
        for (i, end), on in self.next.items():
            j = next((j for j, _ in on if j in place and place[j] != place.get(i)), None)
            if i not in place or j is None or self.through.get((i, end)):
                continue
            l, m = self.lines[place[i]], self.lines[place[j]]
            (a, ahead), (b, on_) = l["chain"][0], l["chain"][-1]
            tip = 0 if (i, end) == (a, 0 if ahead else 1) else -1 if (i, end) == (b, 1 if on_ else 0) else None
            if tip is None:
                continue
            g, q = shapely.LineString(m["p"]), shapely.Point(l["p"][tip])
            d = np.interp(shapely.line_locate_point(g, q), m["s"], m["h"]) - l["h"][tip]
            if abs(d) < 0.05 or g.distance(q) > 0.3:
                continue
            r = l["s"] if tip == 0 else l["s"][-1] - l["s"]
            f = np.clip(1 - r / min(max(45.0, 45 * abs(d)), l["s"][-1]), 0, 1)
            l["h"] = l["h"] + d * f * f * (3 - 2 * f)
            found.append((place[i], *l["p"][tip], d, l["s"][-1]))
        return found

    def segments(self, pavement, own, longest=60):
        """Pieces of one kind each inside the box `own`: (kind, points, heights, edge id, line, arc lengths).

        `pavement`: polygons that rails are set into. Every line is stepped off in pairs of ties from its
        beginning, so that neighbouring blocks cut it in the same places and the ties run on.
        """
        shapely.prepare(pavement)
        for number_, l in enumerate(self.lines):
            lo, hi = l["p"].min(0), l["p"].max(0)
            if hi[0] < own[0] or lo[0] > own[2] or hi[1] < own[1] or lo[1] > own[3]:
                continue
            s = l["s"]
            t = np.r_[np.arange(0, s[-1] - 0.3, 2 * TIE), s[-1]]
            if len(t) < 2:
                continue
            p = np.stack([np.interp(t, s, l["p"][:, 0]), np.interp(t, s, l["p"][:, 1])], 1)
            h = np.interp(t, s, l["h"])
            m = (p[1:] + p[:-1]) / 2
            who = l["who"][np.clip(np.searchsorted(s, (t[1:] + t[:-1]) / 2), 0, len(s) - 1)]
            mine = (m[:, 0] >= own[0]) & (m[:, 0] < own[2]) & (m[:, 1] >= own[1]) & (m[:, 1] < own[3])
            if not mine.any():
                continue
            inside = np.zeros(len(m), bool)
            inside[mine] = shapely.contains_xy(pavement, m[mine, 0], m[mine, 1])
            k = np.array([BRIDGE if self.edges[i]["level"] > 0 else -1 if self.edges[i]["level"] < 0 else kind(self.edges[i]["tags"]) for i in who])
            over = np.zeros(len(m), bool)  # the map marks the street below as a tunnel and not the track as a bridge
            over[mine] = earthworks.spanned(m[mine], ((h[1:] + h[:-1]) / 2)[mine])
            if "open" in l:
                over |= np.interp((t[1:] + t[:-1]) / 2, s, l["open"].astype(float)) > 0.5
            k = np.where((k >= 0) & (k != TRAM) & over, BRIDGE, k)
            k = np.where((k >= 0) & (k != BRIDGE) & inside, STREET, k)
            k = np.where(mine & (np.interp((t[1:] + t[:-1]) / 2, s, l["held"].astype(float)) < 0.5), k, -1)
            label = (k + 1) * 10_000_000 + who * 100 * (k >= 0) + np.arange(len(m)) // longest % 100 * (k >= 0)
            cut = np.flatnonzero(np.diff(label)) + 1
            for a, b in zip(np.r_[0, cut], np.r_[cut, len(m)]):
                if k[a] >= 0:
                    yield int(k[a]), p[a:b + 1], h[a:b + 1], int(who[a]), number_, t[a:b + 1]


def speed(t):
    """Line speed in mph; yards and street running are slow."""
    v = number(t.get("maxspeed"))
    return v if v else {MAIN: 40, YARD: 10, TRAM: 15}[kind(t)]


def bridges():
    """Heights of the ties on the river bridges, taken from the lines that the bridge models publish: p -> height or NaN."""
    import json

    from .decks import EXTENTS

    lines = json.loads((EXTENTS.parents[2] / "src" / "city" / "crossings.json").read_text())["tracks"]
    decks = [shapely.Polygon(d["polygon"]) for d in json.loads(EXTENTS.read_text())["decks"] if d["kind"] == "rail"]
    area = shapely.buffer(shapely.union_all(shapely.make_valid(np.array(decks, dtype=object))), 0.3)
    shapely.prepare(area)
    geo = [np.array(l["points"]) for l in lines]
    tree = shapely.STRtree(np.array([shapely.LineString(g[:, :2]) for g in geo], dtype=object))

    def f(p):
        out = np.full(len(p), np.nan)
        for i in np.flatnonzero(shapely.contains_xy(area, p[:, 0], p[:, 1])):
            q = shapely.Point(p[i])
            k = tree.nearest(q)
            if tree.geometries[k].distance(q) < 4:
                g = geo[k]
                out[i] = np.interp(shapely.line_locate_point(tree.geometries[k], q), arc(g[:, :2]), g[:, 2]) - HEAD
        return out

    return f


def aligned(reach=120.0):
    """Moves a track that crosses the river onto the rails that the bridge carries, which were drawn from its plans up to a
    metre and a half beside those of the map, and back to its own place within `reach` metres of either end."""
    import json

    from .decks import EXTENTS

    tracks = [np.array(l["points"])[:, :2] for l in json.loads((EXTENTS.parents[2] / "src" / "city" / "crossings.json").read_text())["tracks"]]

    def f(p):
        for g in tracks:
            own, theirs = shapely.LineString(p), shapely.LineString(g)
            ends = shapely.points(g[[0, -1]])
            if (shapely.distance(own, ends) > 2.0).any():  # another bridge, or the track beside
                continue
            s, at = arc(p), shapely.line_locate_point(own, ends)
            off = g[[0, -1]] - shapely.get_coordinates(shapely.line_interpolate_point(own, at))
            on = (s >= at.min()) & (s <= at.max())
            x = np.clip(1 - np.abs(s[:, None] - at) / reach, 0, 1)
            move = (x * x * (3 - 2 * x)) @ off
            there = shapely.get_coordinates(shapely.line_interpolate_point(theirs, shapely.line_locate_point(theirs, shapely.points(p))))
            p = np.where(on[:, None], there, p + move)
        return p

    return f


def city():
    """All tracks of the city with their heights. Made once: tiles near and far and the trains use the same lines."""

    def make():
        from .wide import survey

        R = Rails(source.mains(), source.CITY)
        fine, coarse, deck = source.Raster("ground/r0_1m.tif"), source.Raster("ground/r1_4m.tif"), survey()
        gaps = earthworks.openings()

        def ground(p):
            a, b = fine(p[:, 0], p[:, 1]), coarse(p[:, 0], p[:, 1])
            h = np.where(np.isfinite(a), a, b) - GAUGE_ZERO
            return np.where(shapely.contains_xy(gaps, p[:, 0], p[:, 1]), np.nan, h)  # the bridge runs straight across

        R.profile(ground, lambda p: np.nan_to_num(deck(p), nan=-1e3), 9.0, bridges(), aligned())
        return R

    return source.stage("city_rails", make)
