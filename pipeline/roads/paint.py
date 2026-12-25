"""Everything painted besides lane lines: crosswalks, stop bars, arrows, words, stalls, lids and drains.

Sizes follow the Manual on Uniform Traffic Control Devices: 10 ft crosswalks with 24 inch bars,
24 inch stop bars 4 ft before them, 8 ft arrows, 9 ft stalls.
"""
import numpy as np
import shapely
import shapely.ops

from . import changes, planar
from . import control as ctl
from .graph import CLASSES, leaving
from .planar import CBD, FAST, loose
from .sections import arc, at, normals
from .source import Raster

STOP, ZEBRA, LADDER, LINES, EDGE, HATCH, BAND, PAD, STALLS, BAYS, ARROW, WORD, LID, RXR = 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 28, 29, 30, 31
CELL = dict(through=0, left=1, right=2, through_left=3, through_right=4, left_right=5, only=6, bike=7, rxr=8, lid=9, drain=10, sharrow=11, yield_=12, chair=13)


def point(e, s, off=0.0):
    """Position and direction on an edge at arc length s, `off` metres to the right."""
    S, n = arc(e["p"]), normals(e["p"])
    q = np.array([np.interp(s, S, e["p"][:, 0]), np.interp(s, S, e["p"][:, 1])])
    m = np.array([np.interp(s, S, n[:, 0]), np.interp(s, S, n[:, 1])])
    m /= max(np.hypot(*m), 1e-9)
    return q + m * off, np.array([-m[1], m[0]]), m


def beside(a, b):
    """Do two crosswalks run side by side so close together that they must be the same one?"""
    if a.distance(b) > 5 or shapely.line_interpolate_point(a, 0.5, normalized=True).distance(shapely.line_interpolate_point(b, 0.5, normalized=True)) > 5:
        return False
    u, v = (np.subtract(x.coords[-1], x.coords[0]) for x in (a, b))
    return abs(u @ v) > 0.87 * np.hypot(*u) * np.hypot(*v)


class Paint:
    def __init__(self, core, picture=True):
        self.c = core
        self.marks = []
        self.control = core.control or ctl.Control(core.osm, core.E, core.nodes)
        self.lum = Raster("imagery/r0_2025_030.tif", band=1, keep=30) if picture else None
        self.U = shapely.union_all(core.u)
        shapely.prepare(self.U)
        self.crosswalks()
        self.mall_walks()
        if picture:
            self.seen_walks()
        self.approaches()
        self.through()
        here = shapely.box(*core.box)
        for kind, q, width in changes.strokes():
            if here.contains(shapely.Point(q[0])):
                self.add(kind, q, width)

    def add(self, kind, pts, width, param=0, lot=False):
        self.marks.append((kind, np.asarray(pts, float), width, int(param), lot))

    def look(self, g):
        """Does the picture show paint along this crossing? Share of bright pixels in the middle and along the rims."""
        L = g.length
        t = np.arange(0.8, L - 0.8, 0.3)
        if len(t) < 4:
            return 0, 0
        p = shapely.get_coordinates(shapely.line_interpolate_point(g, t))
        q = shapely.get_coordinates(shapely.line_interpolate_point(g, np.minimum(t + 0.4, L)))
        a = shapely.get_coordinates(shapely.line_interpolate_point(g, np.maximum(t - 0.4, 0)))
        d = q - a
        d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
        n = np.stack([d[:, 1], -d[:, 0]], 1)
        o = np.arange(-6, 6.01, 0.3)
        x = p[:, None] + n[:, None] * o[None, :, None]
        v = self.lum(x[..., 0], x[..., 1])
        base = np.median(v[:, np.abs(o) > 2.6])
        hit = v > base + 24
        return float(hit[:, np.abs(o) < 1.0].mean()), float(hit[:, (np.abs(o) > 1.0) & (np.abs(o) < 2.0)].mean())

    def bars(self, q):
        """Are there bars across this way, about 1.2 m apart from kerb to kerb, and none beside it? On concrete they are
        hardly brighter than the street, but they answer a comb of their own spacing."""
        t = np.arange(0.5, q.length - 0.5, 0.15)
        if len(t) < 16:
            return False
        p = shapely.get_coordinates(shapely.line_interpolate_point(q, t))
        u = np.subtract(q.coords[-1], q.coords[0])
        n = np.array([u[1], -u[0]]) / max(np.hypot(*u), 1e-6)
        o = np.arange(-6, 6.01, 0.3)
        x = p[:, None] + n * o[None, :, None]
        v = self.lum(x[..., 0], x[..., 1])
        comb = np.exp(2j * np.pi * t[None] / np.arange(0.9, 1.96, 0.1)[:, None])
        h = len(t) // 2

        def answer(m, *parts):
            w = v[:, m].mean(1)
            w = w - np.convolve(np.pad(w, 6, "edge"), np.ones(13) / 13, "valid")
            return min(float(np.abs(comb[:, k] @ w[k]).max()) * 2 / len(t[k]) for k in parts)

        inside = answer(np.abs(o) < 1.2, slice(None), slice(0, h), slice(h, None))
        return inside > 7 and inside > 2.5 * max(answer(o < -3.2, slice(None)), answer(o > 3.2, slice(None)))

    def straight(self, q):
        """The map often bends a crosswalk where it meets the middle of the street, or ends it before the kerb. Painters
        pull a string from kerb to kerb."""
        p = shapely.get_coordinates(shapely.line_interpolate_point(q, np.linspace(0, q.length, max(5, int(q.length / 0.5)))))
        c = p.mean(0)
        u = np.linalg.svd(p - c)[2][0]
        u = u if (p[-1] - p[0]) @ u > 0 else -u
        off = np.abs((p - c) @ np.array([u[1], -u[0]])).max()
        if off >= 1.6:
            return q
        a, b = c + u * ((p[0] - c) @ u - 3), c + u * ((p[-1] - c) @ u + 3)
        x = [g for g in shapely.get_parts(shapely.intersection(shapely.LineString([a, b]), self.U)) if g.geom_type == "LineString" and abs(g.length - q.length) < 4 and shapely.dwithin(g, shapely.Point(c), 0.5)]
        return shapely.LineString([x[0].coords[0], x[0].coords[-1]]) if x else q

    def pads(self, ends):
        """Brick red plates for the blind where a walk runs down to the street, square to the kerb. Where the ends of two
        crosswalks (place, way out of the street) meet at a corner there is one plate for both."""
        rims = shapely.get_parts(shapely.boundary(self.U))
        if not ends or not len(rims):
            return
        tree, found = shapely.STRtree(rims), {}
        for p, u in ends:
            pt = shapely.Point(p)
            k = int(tree.nearest(pt))
            if rims[k].distance(pt) < 0.7:
                found.setdefault(k, []).append((float(shapely.line_locate_point(rims[k], pt)), u))
        for k, v in found.items():
            ring, L = rims[k], rims[k].length
            v.sort(key=lambda x: x[0])
            groups = [[v[0]]]
            for x in v[1:]:
                groups[-1].append(x) if x[0] - groups[-1][-1][0] < 1.75 else groups.append([x])
            for g in groups:
                s = np.mean([x[0] for x in g])
                u = np.sum([x[1] for x in g], 0)
                a, p, b = (np.array(shapely.line_interpolate_point(ring, (s + d) % L).coords[0]) for d in (-0.7, 0, 0.7))
                t = (b - a) / max(np.hypot(*(b - a)), 1e-6)
                n = np.array([t[1], -t[0]]) * (1 if t[1] * u[0] - t[0] * u[1] > 0 else -1)
                if n @ u > 0.3 * np.hypot(*u):
                    self.add(PAD, [p + n * 0.24, p + n * 0.86], 1.35, 0, True)

    def crosswalks(self):
        self.walks = []
        mapped, ends = [], []
        for g, t in ctl.crossings(self.c.osm, self.c.box):
            part = shapely.intersection(g, self.U)
            for q in shapely.get_parts(shapely.line_merge(part) if part.geom_type.startswith("Multi") else part):
                if q.geom_type != "LineString" or not 3.5 < q.length < 48:
                    continue
                q = self.straight(q)
                m = t.get("crossing:markings")
                inner, rim = self.look(q)
                style = {"zebra": ZEBRA, "ladder": LADDER, "lines": LINES, "ladder:skewed": LADDER, "zebra:double": ZEBRA, "dashes": LINES, "dots": LINES}.get(m)
                if t.get("crossing") == "concrete":
                    style = None
                elif m in ("no", "surface") or t.get("crossing") in ("unmarked", "no"):
                    style = ZEBRA if inner > 0.33 else None
                elif style is None:
                    seen = ZEBRA if inner > 0.2 else LINES if rim > 0.24 and rim > 1.6 * inner else None
                    style = seen or (ZEBRA if m == "yes" or t.get("crossing") in ("traffic_signals", "marked", "zebra", "uncontrolled") else None)
                if style and self.c.stamped is not None and shapely.intersects(self.c.stamped, shapely.line_interpolate_point(q, 0.5, normalized=True)):
                    style = None  # concrete bands mark the way there, see beale()
                mapped.append((q, style, inner))
        for g in ctl.paths(self.c.osm, self.c.box) if self.lum is not None else []:
            for q in shapely.get_parts(shapely.intersection(g, self.U)):
                if q.geom_type != "LineString" or not 3.5 < q.length < 24 or max(shapely.distance(shapely.boundary(q), self.U.boundary), 0) > 0.3:
                    continue
                q = self.straight(q)
                p = np.asarray(q.coords)
                u = (p[-1] - p[0]) / max(np.hypot(*(p[-1] - p[0])), 1e-6)
                mid = shapely.line_interpolate_point(q, 0.5, normalized=True)
                on = min(self.near(mid, 9), key=lambda i: mid.distance(shapely.LineString(self.c.E[i]["p"])), default=None)
                if on is None:
                    continue
                line = shapely.LineString(self.c.E[on]["p"])
                s = shapely.line_locate_point(line, mid)
                a, b = (np.array(shapely.line_interpolate_point(line, s + d).coords[0]) for d in (-1, 1))
                if abs((b - a) @ u) < 0.75 * np.hypot(*(b - a)) and (self.bars(q) or self.look(q)[0] > 0.24):
                    mapped.append((q, ZEBRA, 0.2))
        for q, style, _ in sorted(mapped, key=lambda x: -x[2]):
            if any(style and s and beside(q, w) for w, s in self.walks):
                continue  # the map has this one twice
            self.walks.append((q, style))
            if style:
                c = np.asarray(q.coords)
                c[0], c[-1] = shapely.get_coordinates(shapely.line_interpolate_point(q, np.array([0.25, q.length - 0.25])))
                self.add(style, c, 3.05)
            if q.length > 5 and shapely.contains_properly(CBD, shapely.Point(q.coords[0])):
                for a, b in ((0.0, 0.5), (q.length, q.length - 0.5)):
                    p, r = (np.array(shapely.line_interpolate_point(q, x).coords[0]) for x in (a, b))
                    ends.append((p, (p - r) / 0.5))
        self.pads(ends)
        self.walk_tree = shapely.STRtree(np.array([w[0] for w in self.walks], dtype=object)) if self.walks else None

    def mall_walks(self):
        """Ladders on both sides of the trackway where streets cross the Main Street mall (2025 picture)."""
        from .core import mall

        c = self.c
        for n, ends in c.nodes.items():
            arms = [(i, k) for i, k in ends if mall(c.E[i])]
            if len(arms) < 2 or not any(not mall(c.E[i]) and CLASSES[c.E[i]["cls"]][1] >= 2 for i, _ in ends):
                continue
            e, k = c.E[arms[0][0]], arms[0][1]
            p, u, m = point(e, 0.0 if k == 0 else arc(e["p"])[-1])
            for off in (-6.1, 6.4):
                q = p + m * off
                g = shapely.intersection(shapely.LineString([q - u * 22, q + u * 22]), self.U)
                for x in shapely.get_parts(g):
                    if x.geom_type != "LineString" or not 5 < x.length < 32 or x.distance(shapely.Point(q)) > 4:
                        continue
                    if any(s and beside(x, w) for w, s in self.walks):
                        continue
                    self.walks.append((x, LADDER))
                    ends_ = shapely.get_coordinates(shapely.line_interpolate_point(x, np.array([0.3, x.length - 0.3])))
                    self.add(LADDER, ends_, 3.6)
        self.walk_tree = shapely.STRtree(np.array([w[0] for w in self.walks], dtype=object)) if self.walks else None

    def seen_walks(self):
        """Crosswalks that the map lacks but the picture shows: bars about 1.2 m apart right across an arm of a junction."""
        c = self.c
        self.found = []
        likely = []
        streets = {}  # an alley between two houses gets no crosswalk: at least three arms must be streets
        for n, ends in c.nodes.items():
            for i, k in ends:
                e = c.E[i]
                if CLASSES[e["cls"]][1] >= 2 and self.control.group[e["a"]] != self.control.group[e["b"]]:
                    streets[self.control.group[n]] = streets.get(self.control.group[n], 0) + 1
        for i, (a, b) in c.pieces.items():
            e = c.E[i]
            if e["level"] != 0 or CLASSES[e["cls"]][1] < 2 or e["cls"].startswith(("motorway", "trunk_link", "pedestrian")) or b - a < 14:
                continue
            S, nn = arc(e["p"]), normals(e["p"])
            line = shapely.LineString(e["p"])
            for end, z, out in ((0, a, 1), (1, b, -1)):
                n = e["a"] if end == 0 else e["b"]
                if self.control.deg.get(n, 0) < 3 or streets.get(self.control.group[n], 0) < 3:
                    continue
                # behind the kerb of the street that crosses here
                way = leaving(e, end)
                cross = [max(float(at(f[x], 0.0 if k2 == 0 else f["length"])) for x in "LR") for i2, k2 in c.nodes[n] if i2 != i and CLASSES[(f := c.E[i2])["cls"]][1] >= 2 and abs(leaving(f, k2) @ way) < 0.77]
                rim = max(cross) if cross else (z if end == 0 else S[-1] - z)
                s = z + out * np.arange(-20.0, 11.0, 0.3)
                s = s[(s > 0) & (s < S[-1]) & ((s if end == 0 else S[-1] - s) > rim - 1)]
                if len(s) < 20:
                    continue
                q = np.stack([np.interp(s, S, e["p"][:, 0]), np.interp(s, S, e["p"][:, 1])], 1)
                m = np.stack([np.interp(s, S, nn[:, 0]), np.interp(s, S, nn[:, 1])], 1)
                L, R = float(at(e["L"], z)), float(at(e["R"], z))
                t = np.arange(-L + 0.6, R - 0.6, 0.15)
                if len(t) < 28:
                    continue
                x = q[:, None] + m[:, None] * t[None, :, None]
                v = self.lum(x[..., 0], x[..., 1])
                v = v - np.median(v, 0)  # lane lines run on past the crossing, bars do not
                k = 8  # 2.4 m of the way: the bars are longer than that, cars and patches are not so regular
                w = np.lib.stride_tricks.sliding_window_view(v, k, axis=0).mean(-1)
                run = np.apply_along_axis(lambda r: np.convolve(np.pad(r, 6, "edge"), np.ones(13) / 13, "valid"), 1, w)
                f = w - run
                # regular bars answer a comb of their own spacing, whatever its phase; both halves of the street must show them
                comb = np.exp(2j * np.pi * t[None] / np.arange(0.9, 1.96, 0.1)[:, None])
                answer = lambda u: np.abs(f[:, u] @ comb[:, u].T).max(1) * 2 / len(t[u])
                h = len(t) // 2
                best, half = answer(slice(None)), np.minimum(answer(slice(0, h)), answer(slice(h, None)))
                j = int((best + half).argmax())
                usual = float(np.percentile(best, 25))
                self.found.append((i, end, float(s[j]), float(best[j]), float(half[j]), usual))
                arm = shapely.ops.substring(line, 0 if end == 0 else z - 10, z + 10 if end == 0 else S[-1])
                if self.walk_tree is not None and any(arm.distance(self.walks[x][0]) < 2.5 for x in self.walk_tree.query(shapely.buffer(arm, 3))):
                    continue
                off = (s if end == 0 else S[-1] - s) - rim
                likely.append((lambda j, best=best, half=half, usual=usual: min(best[j] - 10.5, half[j] - 7.8, best[j] / max(usual, 1) - 2), self.control.group[n], best + half, off[:len(best)],
                               lambda j, q=q, m=m, k=k, L=L, R=R: [q[j] + (q[min(j + k, len(q) - 1)] - q[j]) / 2 + m[j] * o for o in (0.1 - L, R - 0.1)]))
        # Where two arms of a junction have painted walks, fainter ones on the others are believed too.
        sure = {}
        for i, (g, style) in enumerate(self.walks):
            if style:
                for n in {self.control.group[n] for k in self.near(g, 14) for n in (c.E[k]["a"], c.E[k]["b"]) if g.distance(shapely.Point(c.E[k]["p"][0 if n == c.E[k]["a"] else -1])) < 16}:
                    sure[n] = sure.get(n, 0) + 1
        place = {}
        for f, n, score, d, _ in likely:
            j = int(score.argmax())
            if f(j) >= 0:
                sure[n] = sure.get(n, 0) + 1
                place.setdefault(n, []).append(d[j])
        for f, n, score, d, across in likely:
            j = int(score.argmax())
            style = ZEBRA
            if f(j) < 0:
                # in the shade of trees the bars are faint: look where the other arms have them
                usual = np.median(place[n]) if n in place else 1.6
                j = int(np.where(np.abs(d - usual) < 1.8, score, -1).argmax())
                if sure.get(n, 0) < 2 or n not in place or f(j) < -5:
                    # At signals downtown people always find a crosswalk; two thin lines are lost in the picture's grain.
                    j = int(np.abs(d - usual).argmin())
                    if n not in self.control.lit or not shapely.contains_xy(CBD, *across(j)[0]):
                        continue
                    style = LINES
            g = shapely.LineString(across(j))
            if any(s and beside(g, w) for w, s in self.walks):
                continue
            self.walks.append((g, style))
            ends = shapely.get_coordinates(shapely.line_interpolate_point(g, np.array([0.3, g.length - 0.3])))
            self.add(style, ends, 3.05)
        self.walk_tree = shapely.STRtree(np.array([w[0] for w in self.walks], dtype=object)) if self.walks else None

    def near(self, g, d):
        """Streets within d metres."""
        if not hasattr(self, "street_tree"):
            self.street_ids = list(self.c.pieces)
            self.street_tree = shapely.STRtree(np.array([shapely.LineString(self.c.E[i]["p"]) for i in self.street_ids], dtype=object))
        return [self.street_ids[k] for k in self.street_tree.query(g, predicate="dwithin", distance=d)]

    def through(self):
        """On fast roads the lane lines run on where ramps join and leave; the edge line there is dotted or missing."""
        c = self.c
        fast = ("motorway", "motorway_link", "trunk", "trunk_link")
        width = [0, 0.12, 0.12, 0.36, 0.12, 0.36, 0.36, 0.18, 0.18, 0.12]
        for i, (a, b) in c.pieces.items():
            e = c.E[i]
            if e["cls"] not in fast or not e["lines"]:
                continue
            S = arc(e["p"])[-1]
            lanes = [x for x, l in enumerate(e["lanes"]) if l["kind"] in ("drive", "both")]
            for end, lo, hi in ((0, 0.0, a), (1, b, S)):
                if hi - lo < 1.5 or not e["next"][end]:
                    continue
                node = e["a"] if end == 0 else e["b"]
                others = [(j, k) for j, k in c.nodes.get(node, []) if (j, k) not in ((i, end), e["next"][end])]
                if any(c.E[j]["cls"] not in fast or CLASSES[c.E[j]["cls"]][1] > CLASSES[e["cls"]][1] for j, _ in others):
                    continue
                v = leaving(e, end)
                turn = [v[0] * (w := leaving(c.E[j], k))[1] - v[1] * w[0] for j, k in others]
                turn = [x if end == 1 else -x for x in turn]  # positive: to the left of the way
                ahead = [leaving(c.E[j], k) @ v for j, k in others]
                # which side of this road the ramp lies on, seen along the way
                side = {("L" if (x < 0) == (y > 0) else "R") for x, y in zip(turn, ahead)}
                s = np.linspace(lo, hi, max(2, int((hi - lo) / 6) + 1))
                S_, nn = arc(e["p"]), normals(e["p"])
                q = np.stack([np.interp(s, S_, e["p"][:, 0]), np.interp(s, S_, e["p"][:, 1])], 1)
                m = np.stack([np.interp(s, S_, nn[:, 0]), np.interp(s, S_, nn[:, 1])], 1)
                for x, ty in e["lines"]:
                    if x == lanes[0] and "L" in side or x == lanes[-1] + 1 and "R" in side:
                        ty = 8
                    self.add(ty, q + m * at(e["tracks"][x], s)[:, None], width[ty])

    def bar_at(self, i, end):
        """Where the stop bar of an approach lies: (street, its end, metres from there), or None where there is no room.

        The map often cuts a street a few steps before the junction. The bar then belongs on the piece before."""
        c = self.c
        chain, o, j, x = [], 0.0, i, end
        while len(chain) < 4 and o < 40:
            e = c.E[j]
            S = float(arc(e["p"])[-1])
            chain.append((j, x, o, S))
            o += S
            k, node = e["next"][1 - x], e["b" if x == 0 else "a"]
            if not k or k[0] not in c.E or any(CLASSES[c.E[q]["cls"]][1] > 1 for q, y in c.nodes.get(node, []) if (q, y) not in ((j, 1 - x), tuple(k))):
                break
            j, x = k
        rim = lambda q, x, S: c.pieces[q][0] if x == 0 else S - c.pieces[q][1]
        first = next(((q, x, o, S) for q, x, o, S in chain if q in c.pieces), None)
        if first is None:
            return None
        patch = first[2] + rim(first[0], first[1], first[3])  # as far as the area of the junction reaches
        patch = max(first[2], planar.reach(c.E, c.nodes, [(q, x) for q, x, _, _ in chain], patch))
        near = []
        for q, x, o, S in chain if self.walk_tree is not None else ():
            line = shapely.LineString(c.E[q]["p"])
            for w in self.walk_tree.query(line, predicate="intersects"):
                g = shapely.intersection(line, self.walks[w][0])
                if not g.is_empty:
                    s = shapely.line_locate_point(line, shapely.centroid(g))
                    d = o + (s if x == 0 else S - s)
                    if d < patch + 14:
                        near.append((d, self.walks[w][1]))
        if near:
            d, style = max(near, key=lambda v: v[0])
            d += 1.52 + 1.22 + 0.3 if style else 2.4
        else:
            d = patch + 0.9
        d = max(d, patch + 0.2)
        for q, x, o, S in chain:
            if q in c.pieces and d - o <= S - 1.5:
                return q, x, d - o if q == first[0] else max(d - o, rim(q, x, S) + 0.2)
        return None

    def gaps(self, i):
        """Stretches of a street without lane lines: crosswalks, and what lies between a stop bar and the junction."""
        e = self.c.E[i]
        S, line = float(arc(e["p"])[-1]), shapely.LineString(e["p"])
        if i in self.stubs:
            return [(0.0, S)]
        out = [(s + 0.3, S) if end else (0.0, s - 0.3) for end in (0, 1) if (i, end) in self.stops for s in self.stops[(i, end)][:1]]
        for w in self.walk_tree.query(line, predicate="intersects") if self.walk_tree is not None else ():
            g, style = self.walks[w]
            x = shapely.intersection(line, g)
            if style and x.geom_type == "Point":
                s = float(shapely.line_locate_point(line, x))
                out.append((s - 1.9, s + 1.9))
        return out

    def approaches(self):
        """Stop bars and turn arrows where traffic waits, and how far lane lines run solid there."""
        c = self.c
        self.solid = {}
        self.stops = {}
        self.stubs = set()  # pieces between a stop bar and its junction
        for at_, k in self.control.ends.items():
            place = self.bar_at(*at_) if k in ("signal", "stop", "yield") and at_[0] in c.E else None
            if place is None:
                continue
            i, end, d = place
            e = c.E[i]
            S = arc(e["p"])[-1]
            s = d if end == 0 else S - d
            self.stops[(i, end)] = (s, k, at_)
            if at_[0] != i:
                self.stubs.add(at_[0])
            ways = 1 if end == 1 else -1
            lanes = e["lanes"]
            mine = [x for x, l in enumerate(lanes) if l["kind"] == "drive" and l["dir"] in (ways, 0)]
            if not mine:
                continue
            tr = e["tracks"]
            lo, hi = at(tr[mine[0]], s), at(tr[mine[-1] + 1], s)
            both = lanes[mine[0]]["dir"] == 0
            if both:  # one broad lane shared by both directions: the right half stops
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if ways > 0 else (lo, mid)
            edge = at(e["R"], s) if ways > 0 else -at(e["L"], s)
            if mine[-1 if ways > 0 else 0] == (len(lanes) - 1 if ways > 0 else 0):
                if ways > 0:
                    hi = min(edge - 0.35, hi + 1.0)
                else:
                    lo = max(edge + 0.35, lo - 1.0)
            painted = k == "signal" or (k == "stop" and (e["painted"] or CLASSES[e["cls"]][1] >= 3))
            if painted and hi - lo > 1.5:
                p, u, n = point(e, s)
                self.add(STOP, [p + n * (lo + 0.12), p + n * (hi - 0.12)], 0.61 if k == "signal" else 0.46)
            many = [x for x in mine if x + 1 in mine]
            if k == "signal" and many:
                self.solid[(i, end)] = d + min(34.0, 0.45 * S)
            if k != "signal" and not any(lanes[x]["turn"] for x in mine):
                continue
            for x in mine:
                t = lanes[x]["turn"]
                m = (at(tr[x], s) + at(tr[x + 1], s)) / 2
                cell = self.symbol(t)
                if cell is None or both:
                    continue
                must = t and "through" not in t and len(t) == 1
                for dd, what in ((7.5, cell), (15.5, CELL["only"] if must else None), (26.0, cell if must else None)):
                    if what is None or d + dd > S - 8:
                        continue
                    z = s + dd if end == 0 else s - dd
                    p, u, n = point(e, z, m)
                    h = 1.22
                    self.add(ARROW if what != CELL["only"] else WORD, [p - u * ways * h, p + u * ways * h], 1.15 if what != CELL["only"] else 1.9, what)

    def symbol(self, t):
        l = any("left" in x for x in t)
        r = any("right" in x for x in t)
        f = "through" in t
        if not (l or r):
            return None
        return CELL["through_left"] if f and l else CELL["through_right"] if f and r else CELL["left_right"] if l and r else CELL["left"] if l else CELL["right"]

    def lines(self, e, a, b):
        """Kinds and offsets of the lane lines of one stretch, solid where traffic queues."""
        if e["cls"] == "pedestrian":
            return []  # the mall and the closed blocks of Beale Street
        S, m = arc(e["p"])[-1], (a + b) / 2
        out = []
        for x, ty in e["lines"]:
            k = ty
            if ty == 2:
                d = e["lanes"][x]["dir"]
                end = 1 if d > 0 else 0
                z = self.solid.get((e["id"], end))
                if z and (S - m if end else m) < z:
                    k = 1
            side = {y: z for (y, _), z in zip(e["lines"], "LR")}.get(x) if e["cls"] in FAST else None  # the first two are the outer ones
            if side and any(p < m < q for p, q in e.get("mouth", {}).get(side, ())):
                k = 8  # only dotted where a ramp joins or leaves
            out.append((k, at(e["tracks"][x], np.array([a, m, b]))))
        return out

    def merges(self):
        """The outer lines of ramps run on beside the road that they have joined."""
        for k, q in loose(self.c.E, self.c.pieces):
            if self.c.mine((q.min(0) + q.max(0)) / 2):
                self.add(k, list(q), 0.15)

    def stalls(self):
        """Rows of stalls as the picture shows them, and single stalls drawn in the map."""
        c = self.c
        for a, b, z, n, clear in c.rows:
            t = np.linspace(0, 1, max(2, int(np.ceil(n / 4)) + 1))[:, None]
            p = np.vstack([a + (b - a) * t, z])
            u = (b - a) / np.hypot(*(b - a))
            half = abs(u[0] * (z - a)[1] - u[1] * (z - a)[0])
            self.add(STALLS, p, 2 * half, n + (64 if self.spine(a - (z - a), b - (z - a)) else 0) + (128 if self.spine(z, b + (z - a)) else 0), True)
        for x, y in c.single:
            inside = self.U.contains(shapely.Point((x + y) / 2))
            self.add(1, [x, y], 0.1, 0, not inside)

    def spine(self, a, b):
        """Is a line painted along the heads of a row?"""
        n = max(6, int(np.hypot(*(b - a)) / 0.4))
        t = np.linspace(0.03, 0.97, n)[:, None]
        u = (b - a) / np.hypot(*(b - a))
        v = np.array([u[1], -u[0]])
        f = lambda o: self.lum(*(a + (b - a) * t + v * o).T)
        mid = np.max([f(o) for o in (-0.3, 0.0, 0.3)], 0)
        return bool(np.nanmedian(mid - 0.5 * (f(-1.1) + f(1.1))) > 7)

    def bays(self):
        """Parking at the kerb where the map knows of the lane: a T every 22 feet, or slanted lines."""
        c = self.c
        self.kerbside, self.slants = [], []
        for i, (a, b) in c.pieces.items():
            e = c.E[i]
            S = arc(e["p"])[-1]
            z0 = self.stops.get((i, 0), (0,))[0] + (6 if (i, 0) in self.stops else 0)
            z1 = self.stops.get((i, 1), (S,))[0] - (6 if (i, 1) in self.stops else 0)
            lo, hi = max(a + 5, z0), min(b - 5, z1)
            n = int((hi - lo) / 6.7)
            if n < 2:
                continue
            for x, l in enumerate(e["lanes"]):
                if l["kind"] != "park":
                    continue
                left = x == 0
                if l.get("angle"):
                    self.slanted(e, lo, hi, left, l)
                    continue
                s0 = (lo + hi - n * 6.7) / 2
                rim = 0 if left else len(e["lanes"])
                for k in range(n + 1):
                    s = s0 + k * 6.7
                    edge = -at(e["L"], s) if left else at(e["R"], s)
                    o = edge + (2.35 if left else -2.35)
                    if k < n:
                        m = edge + (1.2 if left else -1.2)
                        p, u, v = point(e, s + 3.35, m)
                        self.kerbside.append((p, np.arctan2(u[1], u[0]) + (np.pi if (l["dir"] or (-1 if left and not e["oneway"] else 1)) < 0 else 0)))
                    if not l.get("tagged"):
                        continue
                    p, u, v = point(e, s, o)
                    self.add(1, [p - u * 0.6, p + u * 0.6], 0.1)
                    self.add(1, [p, p + v * (-1.0 if left else 1.0)], 0.1)

    def slanted(self, e, lo, hi, left, l):
        """Stalls at an angle to the kerb. Cars go in nose first or, where the lane says so, backwards."""
        turn = np.radians(l["angle"])
        pitch, deep = 2.75 / np.sin(turn), l["width"] - 0.05
        way = l["dir"] or (-1 if left and not e["oneway"] else 1)
        lean = (-1 if l.get("back") else 1) * way * deep / np.tan(turn) if l["angle"] < 90 else 0.0
        s = lo + abs(lean) / 2
        while (n := min(l.get("group", 40), int((hi - s - abs(lean) / 2) / pitch))) >= 3:
            t = np.linspace(s, s + n * pitch, max(2, int(np.ceil(n / 4)) + 1))
            edge = lambda z: -at(e["L"], z) if left else at(e["R"], z)
            mid = np.array([point(e, z, edge(z) + (deep / 2 if left else -deep / 2))[0] for z in t])
            tip = point(e, s + lean / 2, edge(s + lean / 2))[0]
            self.add(STALLS, np.vstack([mid, tip]), deep, n)
            self.slants.append((mid[0], mid[-1], tip, n, 1.0))
            s += n * pitch + abs(lean) + l.get("gap", 1.0)

    def beale(self):
        """Concrete bands across the stamped paving of Beale Street, measured in the 2025 picture and led on to the gutters."""
        from .surfaces import BEALE_BANDS

        tips = np.array([q for a, b, _ in BEALE_BANDS for q in (a, b)])
        edge = shapely.boundary(self.U)
        for a, b, w in BEALE_BANDS:
            if not shapely.box(*self.c.box).contains(shapely.Point(a)):
                continue
            p = np.array([a, b])
            u = (p[1] - p[0]) / np.hypot(*(p[1] - p[0]))
            for k, way in ((0, -u), (1, u)):
                if (np.hypot(*(tips - p[k]).T) < 1.3).sum() > 1:
                    continue  # the corner of a frame
                hit = shapely.intersection(shapely.LineString([p[k], p[k] + way * 2.4]), edge)
                if not hit.is_empty:
                    p[k] += way * max(0.0, shapely.distance(hit, shapely.Point(p[k])) - 0.4)
            self.add(BAND, p, w)

    def rails(self, crossings):
        """Stop lines and the X with two R before railway crossings; also the data for gates."""
        c = self.c
        tree = shapely.STRtree(np.array([shapely.LineString(c.E[i]["p"]) for i in c.pieces], dtype=object))
        ids = list(c.pieces)
        hits = {}
        for p, n, h, i in crossings:
            if len(p) < 2:
                continue
            g = shapely.LineString(p)
            for j in tree.query(g, predicate="intersects"):
                e = c.E[ids[j]]
                if CLASSES[e["cls"]][1] < 2:
                    continue
                x = shapely.centroid(shapely.intersection(g, tree.geometries[j]))
                hits.setdefault(ids[j], []).append((float(shapely.line_locate_point(tree.geometries[j], x)), i))
        self.gates = []
        for i, v in hits.items():
            e = c.E[i]
            S = arc(e["p"])[-1]
            v.sort()
            groups = [[v[0]]]
            for x in v[1:]:
                (groups[-1].append(x) if x[0] - groups[-1][-1][0] < 30 else groups.append([x]))
            for g in groups:
                for ways, s0 in ((1, g[0][0]), (-1, g[-1][0])):
                    mine = [x for x, l in enumerate(e["lanes"]) if l["kind"] == "drive" and l["dir"] in (ways, 0)]
                    if not mine:
                        continue
                    s = s0 - ways * 4.6
                    lo, hi = at(e["tracks"][mine[0]], s), at(e["tracks"][mine[-1] + 1], s)
                    if e["lanes"][mine[0]]["dir"] == 0:
                        lo, hi = ((lo + hi) / 2, hi) if ways > 0 else (lo, (lo + hi) / 2)
                    edge = at(e["R"], s) + 1.2 if ways > 0 else -at(e["L"], s) - 1.2
                    p, u, n = point(e, float(np.clip(s, 0, S)), edge)
                    self.gates.append(dict(edge=i, s=float(s), at=p, heading=u * ways, reach=float(abs(edge - (lo if ways > 0 else hi))), tracks=[x[1] for x in g]))
                    z = s - ways * 2.4
                    if 2 < z < S - 2 and CLASSES[e["cls"]][1] >= 3:
                        p, u, n = point(e, z)
                        self.add(STOP, [p + n * (lo + 0.15), p + n * (hi - 0.15)], 0.61)
                    for x in mine:
                        z = s - ways * 27
                        if not 4 < z < S - 4 or CLASSES[e["cls"]][1] < 3:
                            continue
                        a, b = at(e["tracks"][x], z), at(e["tracks"][x + 1], z)
                        if e["lanes"][x]["dir"] == 0:
                            a, b = ((a + b) / 2, b) if ways > 0 else (a, (a + b) / 2)
                        p, u, n = point(e, z, (a + b) / 2)
                        self.add(RXR, [p - u * ways * 3.05, p + u * ways * 3.05], 2.44, CELL["rxr"])

    def bikes(self):
        for i, (a, b) in self.c.pieces.items():
            e = self.c.E[i]
            t = e["tags"]
            if any(v == "shared_lane" or v == "share_lane" for k, v in t.items() if k.startswith("cycleway")) and b - a > 30:
                for x, l in enumerate(e["lanes"]):
                    if l["kind"] != "drive" or (l["dir"] > 0 and x + 1 < len(e["lanes"]) and e["lanes"][x + 1]["kind"] == "drive") or (l["dir"] < 0 and x > 0 and e["lanes"][x - 1]["kind"] == "drive" and e["lanes"][x - 1]["dir"] < 0):
                        continue
                    d = l["dir"] or 1
                    for s in np.arange(a + 14, b - 10, 76.0):
                        z = s if d > 0 else a + b - s
                        p, u, n = point(e, z, (at(e["tracks"][x], z) + at(e["tracks"][x + 1], z)) / 2)
                        self.add(ARROW, [p - u * d * 0.9, p + u * d * 0.9], 1.0, CELL["bike"])
                        self.add(ARROW, [p + u * d * 1.2, p + u * d * 2.6], 1.0, CELL["sharrow"])
            for x, l in enumerate(e["lanes"]):
                if l["kind"] != "bike" or b - a < 25:
                    continue
                d = l["dir"] or 1
                for s in np.arange(a + 9, b - 6, 75.0):
                    z = s if d > 0 else a + b - s
                    m = (at(e["tracks"][x], z) + at(e["tracks"][x + 1], z)) / 2
                    p, u, n = point(e, z, m)
                    self.add(ARROW, [p - u * d * 1.0, p + u * d * 1.0], 1.0, CELL["bike"])

    def lids(self):
        """Manholes along the lanes (invented places, usual spacing) and storm drains mapped at the kerb."""
        for i, (a, b) in self.c.pieces.items():
            e = self.c.E[i]
            if CLASSES[e["cls"]][1] < 3 or e["cls"].startswith("motorway") or b - a < 18:
                continue
            z = (e["way"] * 7919 + i * 104729) & 0xFFFF
            s = a + 6 + (z % 37)
            while s < b - 4:
                o = -at(e["L"], s) * 0.45 if z & 1 else at(e["R"], s) * (0.2 + 0.1 * (z % 4))
                p, u, n = point(e, s, o)
                self.add(LID, [p - u * 0.45, p + u * 0.45], 0.78, CELL["lid"])
                s += 48 + (z >> 5) % 50
        pts = [p["g"].coords[0] for p in self.c.osm["points"] if p["tags"].get("manhole") == "drain" and shapely.box(*self.c.box).contains(p["g"])]
        if pts:
            pts = np.array(pts)[:, :2]
            f = np.concatenate([r["p"] for r in self.c.rings]), np.concatenate([r["n"] for r in self.c.rings])
            d, k = self.c.rim.query(pts, distance_upper_bound=4)
            for j in np.flatnonzero(np.isfinite(d)):
                n = f[1][k[j]]
                u = np.array([-n[1], n[0]])
                p = f[0][k[j]] - n * 0.34
                self.add(LID, [p - u * 0.45, p + u * 0.45], 0.56, CELL["drain"])


def sheet(path):
    """Arrows, words and lids as one small distance field image, 4 x 4 cells, tips towards the top."""
    from PIL import Image, ImageDraw, ImageFont
    from scipy.ndimage import distance_transform_edt as edt

    N, k = 128, 8  # cell size in the file, oversampling
    M = N * k
    out = np.zeros((4 * N, 4 * N), np.uint8)
    cells = {}

    def canvas():
        im = Image.new("L", (M, M), 0)
        return im, ImageDraw.Draw(im)

    q = lambda *p: [(x * M, (1 - y) * M) for x, y in p]
    shaft = lambda d, x0, y0, x1, y1: d.polygon(q((x0, y0), (x1, y0), (x1, y1), (x0, y1)), fill=255)

    def head(d, x, y, a, s=1.0):
        # triangular head at x, y pointing along the angle a
        c, sn = np.cos(a), np.sin(a)
        w, h = 0.21 * s, 0.30 * s
        r = [(0, h), (-w, 0), (w, 0)]
        d.polygon(q(*[(x + (u * c + v * sn) * 1.0, y + (-u * sn + v * c) * 0.55) for u, v in r]), fill=255)

    def arrow(parts):
        im, d = canvas()
        shaft(d, 0.43, 0.04, 0.57, 0.62 if "f" in parts else 0.52)
        if "f" in parts:
            d.polygon(q((0.5, 0.97), (0.26, 0.60), (0.74, 0.60)), fill=255)
        y = 0.40 if "f" in parts else 0.66
        for p, g in (("l", -1), ("r", 1)):
            if p in parts:
                if "f" not in parts:
                    shaft(d, 0.43, 0.04, 0.57, y + 0.055)
                x0, x1 = sorted((0.5, 0.5 + g * 0.22))
                shaft(d, x0, y - 0.055, x1, y + 0.055)
                d.polygon(q((0.5 + g * 0.48, y), (0.5 + g * 0.20, y + 0.17), (0.5 + g * 0.20, y - 0.17)), fill=255)
        return im

    cells[0], cells[1], cells[2] = arrow("f"), arrow("l"), arrow("r")
    cells[3], cells[4], cells[5] = arrow("fl"), arrow("fr"), arrow("lr")
    # ONLY, drawn from strokes so that no font is needed
    im, d = canvas()
    w = 0.055
    for x, glyph in zip((0.02, 0.27, 0.52, 0.75), "ONLY"):
        X = lambda v: x + v * 0.21
        if glyph == "O":
            shaft(d, X(0), 0.06, X(0) + w, 0.94), shaft(d, X(1) - w, 0.06, X(1), 0.94), shaft(d, X(0), 0.06, X(1), 0.14), shaft(d, X(0), 0.86, X(1), 0.94)
        if glyph == "N":
            shaft(d, X(0), 0.06, X(0) + w, 0.94), shaft(d, X(1) - w, 0.06, X(1), 0.94)
            d.polygon(q((X(0), 0.94), (X(0) + w * 1.2, 0.94), (X(1), 0.06), (X(1) - w * 1.2, 0.06)), fill=255)
        if glyph == "L":
            shaft(d, X(0), 0.06, X(0) + w, 0.94), shaft(d, X(0), 0.06, X(0.9), 0.14)
        if glyph == "Y":
            shaft(d, X(0.5) - w / 2, 0.06, X(0.5) + w / 2, 0.5)
            d.polygon(q((X(0), 0.94), (X(0) + w, 0.94), (X(0.5) + w / 2, 0.46), (X(0.5) - w / 2, 0.46)), fill=255)
            d.polygon(q((X(1) - w, 0.94), (X(1), 0.94), (X(0.5) + w / 2, 0.46), (X(0.5) - w / 2, 0.46)), fill=255)
    cells[6] = im
    # rider: two wheels, frame, body, head
    im, d = canvas()
    ring = lambda x, y, r, t: d.ellipse([(x - r) * M, (1 - y - r) * M, (x + r) * M, (1 - y + r) * M], outline=255, width=int(t * M))
    ring(0.22, 0.24, 0.17, 0.045), ring(0.78, 0.24, 0.17, 0.045)
    stroke = lambda *p: d.line(q(*p), fill=255, width=int(0.05 * M), joint="curve")
    stroke((0.22, 0.24), (0.40, 0.48), (0.66, 0.48), (0.50, 0.24), (0.40, 0.48)), stroke((0.66, 0.50), (0.78, 0.24)), stroke((0.36, 0.60), (0.62, 0.72), (0.70, 0.56))
    d.ellipse([0.62 * M, 0.10 * M, 0.78 * M, 0.26 * M], fill=255)
    cells[7] = im
    # railway crossing: X with R R
    im, d = canvas()
    t = 0.07
    for a, b in (((0.0, 0.0), (1.0, 1.0)), ((1.0, 0.0), (0.0, 1.0))):
        d.line(q(a, b), fill=255, width=int(t * M))
    for x in (0.03, 0.75):
        shaft(d, x, 0.36, x + 0.05, 0.64), shaft(d, x, 0.60, x + 0.2, 0.64), shaft(d, x + 0.15, 0.50, x + 0.2, 0.64), shaft(d, x, 0.49, x + 0.2, 0.53)
        d.polygon(q((x + 0.06, 0.50), (x + 0.12, 0.50), (x + 0.21, 0.36), (x + 0.15, 0.36)), fill=255)
    cells[8] = im
    # manhole lid: ring and a waffle pattern
    im, d = canvas()
    d.ellipse([0.02 * M, 0.02 * M, 0.98 * M, 0.98 * M], fill=255)
    d.ellipse([0.10 * M, 0.10 * M, 0.90 * M, 0.90 * M], fill=0)
    d.ellipse([0.13 * M, 0.13 * M, 0.87 * M, 0.87 * M], fill=255)
    for i in range(2, 9):
        for j in range(2, 9):
            x, y = i / 10, j / 10
            if (x - 0.5) ** 2 + (y - 0.5) ** 2 < 0.095:
                d.rectangle([(x - 0.025) * M, (y - 0.025) * M, (x + 0.025) * M, (y + 0.025) * M], fill=0)
    cells[9] = im
    # storm drain: bars
    im, d = canvas()
    d.rectangle([0, 0, M, M], fill=255)
    for i in range(9):
        y = 0.08 + i * 0.098
        d.rectangle([0.08 * M, y * M, 0.92 * M, (y + 0.05) * M], fill=0)
    cells[10] = im
    im, d = canvas()
    for y in (0.62, 0.38):
        d.line(q((0.1, y), (0.5, y + 0.28), (0.9, y)), fill=255, width=int(0.09 * M), joint="curve")
    cells[11] = im
    im, d = canvas()
    d.polygon(q((0.5, 0.02), (0.05, 0.98), (0.95, 0.98)), fill=255)
    cells[12] = im
    im, d = canvas()
    ring(0.46, 0.30, 0.24, 0.07)
    stroke((0.42, 0.78), (0.44, 0.46), (0.70, 0.46), (0.80, 0.16), (0.90, 0.20)), stroke((0.44, 0.62), (0.66, 0.62))
    d.ellipse([0.34 * M, 0.06 * M, 0.50 * M, 0.22 * M], fill=255)
    cells[13] = im
    for i, im in cells.items():
        a = np.asarray(im) > 127
        s = (edt(a) - edt(~a)) / M  # signed distance in cells, positive inside
        s = s[k // 2::k, k // 2::k]
        y, x = divmod(i, 4)
        out[y * N:(y + 1) * N, x * N:(x + 1) * N] = np.clip(np.round((0.5 + s / 0.25) * 255), 0, 255)
    Image.fromarray(out).save(path, optimize=True)
