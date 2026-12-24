"""Railway and trolley tracks: smooth centre lines with an even grade, turnouts, and where streets cross them."""
import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d

from .graph import level, number, smooth
from .sections import arc, normals

MAIN, YARD, STREET, BRIDGE, TRAM = range(5)
GAUGE = 1.435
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

    def profile(self, ground, deck, sigma=9.0):
        """Heights of the tie tops: the ground smoothed along the track, bridges from the deck raster or spanned."""
        self.lines = []
        for c in self.chains:
            p, who = self.points(c, 2.0)
            if len(p) < 2:
                continue
            s, n = arc(p), normals(p)
            up = np.array([self.edges[i]["level"] for i in who])
            h = np.stack([ground(p + n * o) for o in (-0.8, 0.0, 0.8)])
            h = np.where(np.isfinite(h).all(0), np.median(np.nan_to_num(h), 0), np.nan)
            if (up > 0).any():
                d = np.nanmax(np.stack([deck(p + n * o) for o in (-0.8, -0.4, 0.0, 0.4, 0.8)] + [np.full(len(p), -1e3)]), 0)
                # embankments end a little before or after the mapped bridge
                near = np.interp(s, s, gaussian_filter1d((up > 0).astype(float), 4)) > 0.02
                h = np.where((up > 0), np.where(d > -900, d, np.nan), np.where(near & (d > h + 1), d, h))
            if (up < 0).any():
                h[up < 0] = np.nan
            ok = np.isfinite(h)
            if ok.sum() < 2:
                continue
            h = np.interp(s, s[ok], h[ok])
            # a robust, evenly spaced smoothing: cars on crossings and ballast heaps must not lift the rails
            t = np.arange(0, s[-1] + 2, 2.0)
            v = np.interp(t, s, h)
            for _ in range(3):
                m = gaussian_filter1d(v, sigma / 2, mode="nearest")
                v = np.clip(v, m - 0.12, m + 0.12)
            v = gentle(v, 2.0, 0.065 if kind(self.edges[who[0]]["tags"]) == TRAM else 0.03)
            v = gaussian_filter1d(v, sigma / 3, mode="nearest")
            self.lines.append(dict(p=p, who=who, h=np.interp(s, t, v) + 0.04, s=s, chain=c))
        self.meet()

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

    def segments(self, pavement, over=None):
        """Pieces of one kind each: (kind, points, heights, edge id). `pavement`: polygons that rails are set into."""
        shapely.prepare(pavement)
        for l in self.lines:
            s = l["s"]
            t = np.unique(np.r_[np.arange(0, s[-1], 1.0), s])
            p = np.stack([np.interp(t, s, l["p"][:, 0]), np.interp(t, s, l["p"][:, 1])], 1)
            h = np.interp(t, s, l["h"])
            who = l["who"][np.clip(np.searchsorted(s, t - 1e-6), 0, len(s) - 1)]
            inside = shapely.contains_xy(pavement, p[:, 0], p[:, 1])
            k = np.array([BRIDGE if self.edges[i]["level"] > 0 else -1 if self.edges[i]["level"] < 0 else kind(self.edges[i]["tags"]) for i in who])
            k = np.where((k >= 0) & (k != BRIDGE) & inside, STREET, k)
            cut = np.flatnonzero(np.diff(k * 100000 + who)) + 1
            for a, b in zip(np.r_[0, cut], np.r_[cut, len(p)]):
                b = min(b + 1, len(p))
                if k[a] >= 0 and b - a >= 2:
                    yield int(k[a]), p[a:b], h[a:b], int(who[a])


def speed(t):
    """Line speed in mph; yards and street running are slow."""
    v = number(t.get("maxspeed"))
    return v if v else {MAIN: 40, YARD: 10, TRAM: 15}[kind(t)]
