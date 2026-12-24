"""Everything painted besides lane lines: crosswalks, stop bars, arrows, words, stalls, lids and drains.

Sizes follow the Manual on Uniform Traffic Control Devices: 10 ft crosswalks with 24 inch bars,
24 inch stop bars 4 ft before them, 8 ft arrows, 9 ft stalls.
"""
import numpy as np
import shapely

from . import control as ctl
from .graph import CLASSES
from .sections import arc, at, normals
from .source import Raster

STOP, ZEBRA, LADDER, LINES, EDGE, HATCH, STALLS, BAYS, ARROW, WORD, LID, RXR = 16, 17, 18, 19, 20, 21, 24, 25, 28, 29, 30, 31
CELL = dict(through=0, left=1, right=2, through_left=3, through_right=4, left_right=5, only=6, bike=7, rxr=8, lid=9, drain=10, sharrow=11, yield_=12, chair=13)


def point(e, s, off=0.0):
    """Position and direction on an edge at arc length s, `off` metres to the right."""
    S, n = arc(e["p"]), normals(e["p"])
    q = np.array([np.interp(s, S, e["p"][:, 0]), np.interp(s, S, e["p"][:, 1])])
    m = np.array([np.interp(s, S, n[:, 0]), np.interp(s, S, n[:, 1])])
    m /= max(np.hypot(*m), 1e-9)
    return q + m * off, np.array([-m[1], m[0]]), m


class Paint:
    def __init__(self, core):
        self.c = core
        self.marks = []
        self.taken = []
        self.control = ctl.Control(core.osm, core.E, core.nodes)
        self.lum = Raster("imagery/r0_2025_030.tif", band=1, keep=30)
        self.U = shapely.union_all(core.u)
        shapely.prepare(self.U)
        self.crosswalks()
        self.approaches()

    def add(self, kind, pts, width, param=0):
        self.marks.append((kind, np.asarray(pts, float), width, int(param)))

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

    def crosswalks(self):
        self.walks = []
        for g, t in ctl.crossings(self.c.osm, self.c.box):
            part = shapely.intersection(g, self.U)
            for q in shapely.get_parts(shapely.line_merge(part) if part.geom_type.startswith("Multi") else part):
                if q.geom_type != "LineString" or not 3.5 < q.length < 48:
                    continue
                m = t.get("crossing:markings")
                inner, rim = self.look(q)
                style = {"zebra": ZEBRA, "ladder": LADDER, "lines": LINES, "ladder:skewed": LADDER, "zebra:double": ZEBRA, "dashes": LINES, "dots": LINES}.get(m)
                if m in ("no", "surface") or t.get("crossing") in ("unmarked", "no"):
                    style = ZEBRA if inner > 0.33 else None
                elif style is None:
                    seen = ZEBRA if inner > 0.2 else LINES if rim > 0.24 and rim > 1.6 * inner else None
                    style = seen or (ZEBRA if m == "yes" or t.get("crossing") in ("traffic_signals", "marked", "zebra", "uncontrolled") else None)
                self.walks.append((q, style))
                if style:
                    c = np.asarray(q.coords)
                    ends = shapely.line_interpolate_point(q, np.array([0.25, q.length - 0.25]))
                    c[0], c[-1] = shapely.get_coordinates(ends)
                    self.add(style, c, 3.05)
        self.walk_tree = shapely.STRtree(np.array([w[0] for w in self.walks], dtype=object)) if self.walks else None

    def bar_at(self, e, end, kind):
        """Arc length of the stop bar at one end of a street, or None where there is no room."""
        S = arc(e["p"])[-1]
        line = shapely.LineString(e["p"])
        a, b = self.c.pieces.get(e["id"], (None, None))
        if a is None:
            return None
        reach = (a + 5) if end == 0 else (S - b + 5)
        near = []
        if self.walk_tree is not None:
            for j in self.walk_tree.query(line, predicate="intersects"):
                x = shapely.intersection(line, self.walks[j][0])
                if x.is_empty:
                    continue
                s = shapely.line_locate_point(line, shapely.centroid(x))
                d = s if end == 0 else S - s
                if d < reach + 9:
                    near.append((d, self.walks[j][1]))
        if near:
            d, style = max(near)
            d += 1.52 + 1.22 + 0.3 if style else 2.4
        else:
            d = (a if end == 0 else S - b) + 0.9
        d = max(d, (a if end == 0 else S - b) + 0.2)
        return None if d > S - 1.5 else d

    def approaches(self):
        """Stop bars and turn arrows where traffic waits, and how far lane lines run solid there."""
        c = self.c
        self.solid = {}
        self.stops = {}
        for (i, end), k in self.control.ends.items():
            e = c.E[i]
            if e["level"] != 0 and k is None or i not in c.pieces:
                continue
            S = arc(e["p"])[-1]
            d = self.bar_at(e, end, k) if k in ("signal", "stop", "yield") else None
            if d is None:
                continue
            s = d if end == 0 else S - d
            self.stops[(i, end)] = (s, k)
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
            out.append((k, at(e["tracks"][x], np.array([a, m, b]))))
        return out

    def bikes(self):
        for i, (a, b) in self.c.pieces.items():
            e = self.c.E[i]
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
