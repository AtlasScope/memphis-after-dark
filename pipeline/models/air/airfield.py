"""The airfield as drawn surfaces: pavement, every painted line, the height of the ground under it and all lights.

    python3 pipeline/models/air/build.py airfield      (needs MAD_RAW)

Outlines are the FAA airport mapping layers and the taxi lines OpenStreetMap's; markings are drawn from the FAA's rules
for them (AC 150/5340-1), because the aerial photograph is too coarse and shows parked aircraft that are not there now.
Writes public/data/air/airfield.bin, read by src/workers/airfield.decode.ts.
"""
import json

import mapbox_earcut as earcut
import numpy as np
import rasterio
import shapely
from rasterio.windows import from_bounds
from scipy.ndimage import gaussian_filter, map_coordinates
from shapely import affinity, ops

from air_places import MORE_LINES, MORE_STANDS, RESIDENTS, painted
from air_traffic import Columns, packed
from common import GAUGE_ZERO, OUT, RAW
from mesh_format import lettering

from . import apron, crossings

CELL = 24.0
FT = 0.3048
WHITE, YELLOW, BLACK, RED = range(4)
SOLID, DASHED = 0, 1
# Direction in which slabs are laid on the hub's ramps, degrees clockwise from the grid.
HUB = 1.66


def flat(p, scale=0.1):
    return np.asarray(p, float).reshape(-1, 2) * scale


class Paint:
    """Lines and shapes, collected in metres."""

    def __init__(self):
        self.lines, self.shapes = [], []

    def line(self, pts, width, color, style=SOLID):
        pts = np.asarray(pts, float)
        keep = np.r_[True, np.linalg.norm(np.diff(pts, axis=0), axis=1) > 0.03]
        if keep.sum() > 1:
            self.lines.append((pts[keep], width / 2, color, style))

    def shape(self, polygon, color):
        for g in getattr(polygon, "geoms", [polygon]):
            if g.geom_type == "Polygon" and g.area > 0.01:
                self.shapes.append((shapely.geometry.polygon.orient(g), color))


def frame(a, b):
    """Turns (distance from a towards b, metres to the right) into east and north."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = (b - a) / np.linalg.norm(b - a)
    r = np.array([u[1], -u[0]])
    return lambda s, c: a + np.multiply.outer(s, u) + np.multiply.outer(c, r)


def bar(at, s0, s1, c0, c1):
    return shapely.Polygon([at(s0, c0), at(s1, c0), at(s1, c1), at(s0, c1)])


def figure(paint, at, text, s0, high=60 * FT, wide=20 * FT):
    """One row of a runway number: every sign as tall as sixty feet, read by a pilot who lands towards it."""
    gap = 5 * FT if len(text) > 1 else 0
    widths = [wide * (0.42 if c == "1" else 1) for c in text]
    x = -(sum(widths) + gap * (len(text) - 1)) / 2
    for c, w in zip(text, widths):
        g = shapely.unary_union(lettering(c, "barlow", 700, 1.0, 0, 4)[0])
        x0, y0, x1, y1 = g.bounds
        g = affinity.scale(affinity.translate(g, -x0, -y0), w / (x1 - x0), high / (y1 - y0), origin=(0, 0))
        g = affinity.translate(g, x, 0)
        paint.shape(ops.transform(lambda px, py, z=None: tuple(at(s0 + np.asarray(py), np.asarray(px)).T), g), WHITE)
        x += w + gap


def runway(paint, r):
    """Markings of a precision runway 150 feet wide."""
    ends = [np.array([e["e"], e["n"]]) for e in r["ends"]]
    long = float(np.linalg.norm(ends[1] - ends[0]))
    half = 75 * FT
    for k, e in enumerate(r["ends"]):
        at = frame(ends[k], ends[1 - k])
        w = 5.75 * FT
        for i in range(6):
            for side in (-1, 1):
                c = side * (w + i * 2 * w)
                paint.shape(bar(at, 20 * FT, 170 * FT, c, c + side * w), WHITE)
        s = 210 * FT
        digits, letter = e["name"].rstrip("LCR"), e["name"][len(e["name"].rstrip("LCR")):]
        if letter:
            figure(paint, at, letter, s)
            s += 80 * FT
        figure(paint, at, digits, s)
        s += 100 * FT
        e["dash_from"] = s
        for start, bars in ((500, 3), (1500, 2), (2000, 2), (2500, 1), (3000, 1)):
            for side in (-1, 1):
                for i in range(bars):
                    c = side * (36 + i * 11) * FT
                    paint.shape(bar(at, start * FT, (start + 75) * FT, c, c + side * 6 * FT), WHITE)
        for side in (-1, 1):
            paint.shape(bar(at, 1020 * FT, 1170 * FT, side * 36 * FT, side * 66 * FT), WHITE)
    at = frame(*ends)
    a, b = r["ends"][0]["dash_from"], long - r["ends"][1]["dash_from"]
    n = int(np.floor((b - a + 80 * FT) / (200 * FT)))
    step = (b - a - 120 * FT) / max(n - 1, 1)
    for i in range(n):
        paint.line([at(a + i * step, 0), at(a + i * step + 120 * FT, 0)], 3 * FT, WHITE)
    for side in (-1, 1):
        paint.line([at(s, side * (half - 1.5 * FT)) for s in np.linspace(0, long, 30)], 3 * FT, WHITE)
    return shapely.Polygon([at(0, -half), at(long, -half), at(long, half), at(0, half)]), at, long


def chevrons(paint, pad, end, other):
    """Yellow arrows on the pavement before a threshold, where nobody may taxi or land."""
    at = frame(end, 2 * np.asarray(end) - np.asarray(other))
    for s in np.arange(8, 200, 30.48):
        tip = [at(s + 22.0, -22.0), at(s, 0.0), at(s + 22.0, 22.0)]
        g = shapely.LineString(tip).buffer(1.5 * FT, cap_style="flat", join_style="mitre").intersection(pad.buffer(-0.6))
        paint.shape(g, YELLOW)


def rounded(p):
    """Cuts the corners of a coarsely drawn curve twice; sharp corners and long straights stay."""
    for _ in range(2):
        out = [p[0]]
        for a, b, c in zip(p, p[1:], p[2:]):
            u, v = b - a, c - b
            l, m = np.linalg.norm(u), np.linalg.norm(v)
            if np.dot(u, v) < 0.5 * l * m or np.dot(u, v) > 0.9995 * l * m:
                out.append(b)
            else:
                k = min(l, m) / 4
                out += [b - u / l * k, b + v / m * k]
        p = np.array([*out, p[-1]])
    return p


def label(paint, at, text, high, color=WHITE):
    """A word painted on the ground, middle of its foot at the origin of `at`, read by whoever looks along it."""
    glyphs, wide = lettering(text, "barlow", 700, high, 0.06 * high, 2)
    for g in glyphs:
        g = affinity.translate(g.simplify(0.02), -wide / 2, 0)
        paint.shape(ops.transform(lambda px, py, z=None: tuple(at(np.asarray(py), np.asarray(px)).T), g), color)
    return wide


def holds(paint, taxi, strips, names, pavement):
    """The four-line marking where a taxiway meets a runway: stop on the solid side. Returns what stands at each."""
    done, found = [], []
    for (strip, _, _), pair in zip(strips, names):
        zone = strip.buffer(85 - 75 * FT, cap_style="flat", join_style="mitre")
        edge = zone.exterior
        for line in taxi:
            hit = line.intersection(edge)
            for p in getattr(hit, "geoms", [hit]):
                if p.geom_type != "Point" or any(p.distance(q) < 40 for q in done):
                    continue
                d = line.project(p)
                a, b = line.interpolate(max(d - 2, 0)), line.interpolate(min(d + 2, line.length))
                t = np.array([b.x - a.x, b.y - a.y])
                if np.linalg.norm(t) < 0.5:
                    continue
                t /= np.linalg.norm(t)
                # Point t away from the runway.
                if strip.distance(shapely.Point(p.x + t[0] * 5, p.y + t[1] * 5)) < strip.distance(p):
                    t = -t
                r = np.array([t[1], -t[0]])
                cut = shapely.LineString([(p.x - r[0] * 45, p.y - r[1] * 45), (p.x + r[0] * 45, p.y + r[1] * 45)]).intersection(pavement)
                cut = min(getattr(cut, "geoms", [cut]), key=lambda g: g.distance(p)) if not cut.is_empty else None
                if cut is None or not 12 < cut.length < 89:
                    continue
                done.append(p)
                ends = np.asarray(cut.coords)
                for i, style in enumerate((DASHED, DASHED, SOLID, SOLID)):
                    q = ends + t * (i * 0.61)
                    paint.line(q, 0.305, YELLOW, style)
                # The runway's name on red, both sides of the middle. The end to the left is named first.
                ends_at = [np.array(e) for _, e in pair]
                gap = [np.linalg.norm(e - (p.x, p.y)) for e in ends_at]
                order = sorted((0, 1), key=lambda k: np.dot(ends_at[k] - (p.x, p.y), r))
                text = "-".join(pair[k][0] for k in order) if min(gap) > 260 else pair[int(np.argmin(gap))][0]
                there = np.array([p.x, p.y])
                found.append(dict(at=there, away=t, right=r, text=text, wide=cut.length))
                for side in (-1, 1):
                    foot = there + r * side * 5.6 + t * 6.4
                    if not pavement.contains(shapely.Point(foot + r * side * 4)):
                        continue
                    look = frame(foot, foot - t)
                    half = 0.36 * 2.74 * len(text) / 1.55 + 0.4
                    paint.shape(bar(look, -0.45, 3.2, -half, half), RED)
                    label(paint, look, text, 2.74)
    return found


def heights(box):
    """Ground heights every CELL metres, smoothed a little so that the pavement does not follow every dent."""
    e0, n0, e1, n1 = box
    with rasterio.open(RAW / "ground" / "r1_4m.tif") as f:
        win = from_bounds(e0 - 100, n0 - 100, e1 + 100, n1 + 100, f.transform).round_offsets().round_lengths()
        z = f.read(1, window=win).astype(np.float64)
        t = f.window_transform(win)
    r, c = np.mgrid[:z.shape[0], :z.shape[1]] + 0.5
    e, n = t * (c, r)
    # Runways and taxiways cross Winchester Road on roofs and bridges.
    z = crossings.closed(e, n, z - GAUGE_ZERO) + GAUGE_ZERO
    z = gaussian_filter(np.where(z > -100, z, np.nanmedian(z[z > -100])), 1.6)
    E, N = np.arange(e0, e1 + 1, CELL), np.arange(n0, n1 + 1, CELL)
    ee, nn = np.meshgrid(E, N)
    col, row = ~t * (ee, nn)
    return map_coordinates(z, [row - 0.5, col - 0.5], order=1) - GAUGE_ZERO


def cut_up(area, box):
    """Triangles of an area, cut along the height grid so that the surface follows the ground."""
    e0, n0, _, _ = box
    pts, tri = {}, []
    out = []
    shapely.prepare(area)
    x0, y0, x1, y1 = area.bounds
    for i in range(int((x0 - e0) // CELL), int((x1 - e0) // CELL) + 1):
        for k in range(int((y0 - n0) // CELL), int((y1 - n0) // CELL) + 1):
            cell = shapely.box(e0 + i * CELL, n0 + k * CELL, e0 + (i + 1) * CELL, n0 + (k + 1) * CELL)
            if not area.intersects(cell):
                continue
            got = cell if area.contains(cell) else area.intersection(cell)
            for g in getattr(got, "geoms", [got]):
                if g.geom_type != "Polygon" or g.area < 0.05:
                    continue
                g = shapely.geometry.polygon.orient(g)
                rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
                v = np.concatenate(rings)
                t = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32))
                ids = [out.append(tuple(q)) or pts.setdefault(tuple(q), len(pts)) if tuple(q) not in pts else pts[tuple(q)] for q in np.round(v, 2)]
                tri += [ids[a] for a in t]
    return np.array(list(pts), float), np.array(tri, int).reshape(-1, 3)


def turned(tri, v):
    """Counter-clockwise seen from above, in east and north."""
    a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]
    s = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    return np.where((s < 0)[:, None], tri[:, ::-1], tri)[np.abs(s) > 1e-4]


def layout(j):
    """Everything that is laid out on the ground, before it is packed."""
    paint = Paint()
    strips = [runway(paint, r) for r in j["runways"]]
    names = [[(e["name"], (e["e"], e["n"])) for e in r["ends"]] for r in j["runways"]]
    clean = lambda p: shapely.make_valid(shapely.Polygon(flat(p)))
    runs = shapely.unary_union([s[0] for s in strips])
    pads = [(clean(b["p"]), b["end"]) for b in j["blast_pad_polygons"]]
    aprons = shapely.unary_union([clean(a["p"]) for a in j["apron_polygons"]])
    ways = shapely.unary_union([clean(a["p"]) for a in j["taxiway_polygons"]])
    # Drawing errors leave slits between neighbouring sheets of the source; close them.
    taxi = shapely.unary_union([aprons, ways]).buffer(0.6).buffer(-0.6).difference(runs)
    pad = shapely.unary_union([p for p, _ in pads]).difference(runs).difference(taxi)
    every = shapely.unary_union([runs, taxi, pad])
    x0, y0, x1, y1 = every.bounds
    box = (np.floor(x0 / CELL) * CELL - CELL, np.floor(y0 / CELL) * CELL - CELL, np.ceil(x1 / CELL) * CELL + CELL, np.ceil(y1 / CELL) * CELL + CELL)
    ends = {e["name"]: (np.array([e["e"], e["n"]]), np.array([r["ends"][1 - i]["e"], r["ends"][1 - i]["n"]])) for r in j["runways"] for i, e in enumerate(r["ends"])}
    for p, _ in pads:
        # A pad is listed with the end one lands from or the end one runs off; take the nearer one.
        near = min(ends, key=lambda n: p.distance(shapely.Point(ends[n][0])))
        chevrons(paint, p.difference(taxi), *ends[near])

    lines = [shapely.LineString([painted(q) for q in flat(l["p"])]) for l in j["lines"] if len(l["p"]) >= 4]
    lines += [shapely.LineString(l) for l in MORE_LINES]
    on = [l for l in lines]
    for l in on:
        smooth = shapely.LineString(rounded(np.asarray(l.simplify(0.06).coords))).simplify(0.03).difference(runs.buffer(-14))
        for g in getattr(smooth, "geoms", [smooth]):
            if g.geom_type != "LineString" or g.length < 2:
                continue
            q = np.asarray(g.coords)
            paint.line(q, 0.62, BLACK)
            paint.line(q, 0.30, YELLOW)
    stops = holds(paint, on, strips, names, taxi)
    for a, b in crossings.bars():
        paint.line([a, b], 0.9, YELLOW)

    return dict(paint=paint, strips=strips, names=names, runs=runs, taxi=taxi, aprons=aprons, pad=pad, box=box, stops=stops)


SPAN = {"777": 64.8, "MD11": 52, "767": 47.6, "A300": 44.8, "757": 38, "ATR": 27, "408": 22, "C208": 16}
LONG = {"777": 63.7, "MD11": 61.6, "767": 55, "A300": 54, "757": 47.3, "ATR": 27, "408": 16.8, "C208": 12.7}


def build():
    j = json.loads((RAW / "air" / "mem_airport.json").read_text())
    lay = layout(j)
    paint, runs, taxi, aprons, pad, box, stops = (lay[k] for k in ("paint", "runs", "taxi", "aprons", "pad", "box", "stops"))
    # Stands: a lead-in line to the nose wheel, a stop mark, and the white limits for vehicles between two aircraft.
    for name, ramp, e, n, hdg, size in j["stands"]["items"]:
        h = np.radians(hdg)
        at = frame((e, n), (e + np.sin(h), n + np.cos(h)))
        L, S = LONG.get(size, 50), SPAN.get(size, 45)
        paint.line([at(-L / 2 - 34, 0), at(L / 2 - 4.5, 0)], 0.5, BLACK)
        paint.line([at(-L / 2 - 34, 0), at(L / 2 - 4.5, 0)], 0.24, YELLOW)
        paint.line([at(L / 2 - 4.5, -1.4), at(L / 2 - 4.5, 1.4)], 0.3, YELLOW)
        for side in (-1, 1):
            c = side * (S / 2 + 2.2)
            paint.line([at(L / 2 + 5, side * 7), at(L / 2 - 12, side * 9), at(-1, c), at(-L / 2 + 8, c)], 0.16, RED, DASHED)
    for name, (size, spot, lane) in MORE_STANDS.items():
        # Read from the picture; the Caravans of Feeder City stand without lines.
        if size == "C208":
            continue
        d = np.subtract(spot, lane)
        at = frame(spot, np.add(spot, d))
        stop = LONG.get(size, 36) / 2 - 4.5
        paint.line([at(-np.hypot(*d), 0), at(stop, 0)], 0.5, BLACK)
        paint.line([at(-np.hypot(*d), 0), at(stop, 0)], 0.24, YELLOW)
        paint.line([at(stop, -1.4), at(stop, 1.4)], 0.3, YELLOW)
    for g in j["gates"]["items"]:
        h = np.radians(g["hdg"])
        at = frame(g["nose"], (g["nose"][0] + np.sin(h), g["nose"][1] + np.cos(h)))
        paint.line([at(-62, 0), at(-4, 0)], 0.5, BLACK)
        paint.line([at(-62, 0), at(-4, 0)], 0.24, YELLOW)
        for side in (-1, 1):
            paint.line([at(3, side * 5), at(-10, side * 7), at(-18, side * 19.5), at(-40, side * 19.5)], 0.16, WHITE, DASHED)

    z = heights(box)
    level = lambda p: map_coordinates(z, [(p[:, 1] - box[1]) / CELL, (p[:, 0] - box[0]) / CELL], order=1)
    c = Columns()
    zz = np.round(z * 20).astype(int)
    c.add(np.diff(zz[:, 0], prepend=0))
    c.add(np.diff(zz, axis=1).ravel())
    surfaces, count = [], 0
    ramps = aprons.buffer(0.6).buffer(-0.6).intersection(taxi)
    # Above the road the ground itself is part of the airfield's model.
    soil = crossings.roofs().difference(shapely.unary_union([taxi, runs, pad]))
    for kind, area in ((0, ramps), (3, taxi.difference(ramps)), (1, runs), (2, pad), (4, soil)):
        v, t = cut_up(area, box)
        t = turned(t, v)
        # Order vertices by first use, which makes the differences small.
        order, first = np.unique(t.ravel(), return_index=True)
        order = order[np.argsort(first)]
        place = np.zeros(len(v), int)
        place[order] = np.arange(len(order))
        v, t = np.round((v[order] - box[:2]) * 20).astype(int), place[t]
        surfaces.append([kind, len(v), len(t)])
        c.add(np.diff(v[:, 0], prepend=0))
        c.add(np.diff(v[:, 1], prepend=0))
        top = np.maximum.accumulate(np.r_[0, t.ravel() + 1])[:-1]
        c.add(top - t.ravel())
        count += len(t)
    q = lambda p: np.round((np.asarray(p) - box[:2]) * 50).astype(int)
    c.add(len(p) for p, *_ in paint.lines)
    c.add(round(w * 100) for _, w, _, _ in paint.lines)
    c.add(col * 2 + style for _, _, col, style in paint.lines)
    pts = np.concatenate([q(p) for p, *_ in paint.lines])
    c.add(np.diff(pts[:, 0], prepend=0))
    c.add(np.diff(pts[:, 1], prepend=0))
    vs, ts, base, cols = [], [], 0, []
    for g, col in paint.shapes:
        rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
        v = np.concatenate(rings)
        t = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3).astype(int)
        t = turned(t, v)
        vs.append(q(v)), ts.append(t + base), cols.append((len(v), col))
        base += len(v)
    v, t = np.concatenate(vs), np.concatenate(ts)
    c.add(n for n, _ in cols)
    c.add(col for _, col in cols)
    c.add(np.diff(v[:, 0], prepend=0))
    c.add(np.diff(v[:, 1], prepend=0))
    c.add(np.diff(t.ravel(), prepend=0))
    groups = []
    for name, p in j["lights"].items():
        p = np.asarray(p, float).reshape(-1, 3)
        # Taxiway lights on the bridges were measured on the ground below them.
        over = shapely.contains_xy(crossings.roofs(), p[:, 0] / 10, p[:, 1] / 10)
        p[over, 2] = np.maximum(p[over, 2], (level(p[over, :2] / 10) + GAUGE_ZERO + (0.35 if name == "taxi_blue" else 0.05)) * 10)
        groups.append([name, len(p)])
        for k, off in ((0, box[0] * 10), (1, box[1] * 10), (2, GAUGE_ZERO * 10)):
            c.add(np.diff(np.round(p[:, k] - off).astype(int), prepend=0))
    ways = apron.loops(j)
    names = [s[0] for s in j["stands"]["items"]]
    q5 = lambda p: np.round((np.asarray(p) - box[:2]) * 5).astype(int)
    found = [ways.get(n) for n in names]
    c.add(len(l["p"]) if l else 0 for l in found)
    c.add(round(l["mid"] * 10) if l else 0 for l in found)
    pts5 = np.concatenate([q5(l["p"]) for l in found if l])
    c.add(np.diff(pts5[:, 0], prepend=0))
    c.add(np.diff(pts5[:, 1], prepend=0))
    # The page mirrors the floodlights in the paint of parked aircraft.
    masts = np.array([m[:3] for m in j["ramp_masts"]["items"]], float)
    c.add(np.diff(np.round((masts[:, 0] - box[0]) * 5).astype(int), prepend=0))
    c.add(np.diff(np.round((masts[:, 1] - box[1]) * 5).astype(int), prepend=0))
    c.add(np.round(masts[:, 2]).astype(int))
    head = dict(box=[float(v) for v in box], cell=CELL, grid=[z.shape[1], z.shape[0]], surfaces=surfaces, lines=len(paint.lines), points=len(pts), shapes=[len(cols), len(v), len(t)], lights=groups,
                runways=[[[e["name"] for e in r["ends"]], [round(float(q), 2) for e in r["ends"] for q in (e["e"], e["n"])]] for r in j["runways"]], hub=HUB,
                stands=[[round(e, 1), round(n, 1), round(hdg, 1), LONG.get(size, 50), SPAN.get(size, 45)] for _, _, e, n, hdg, size in j["stands"]["items"]], cones=j["wind_cones"],
                beacon=j["rotating_beacon"]["pos"], ways=len(pts5), masts=len(masts), residents=RESIDENTS)
    data = packed(head, c)
    (OUT / "air" / "airfield.bin").write_bytes(data)
    print(f"airfield.bin: {len(data)} bytes, grid {z.shape}, {surfaces}, {len(paint.lines)} lines with {len(pts)} points, {len(cols)} shapes with {len(t)} triangles, {len(stops)} holding positions, {sum(n for _, n in groups)} lights")
