"""Downtown in full detail: every street, walk, lot and path as clean polygons with measured heights."""
import pickle

import numpy as np
import shapely
from scipy.ndimage import median_filter

from common import tile_bounds
from rail_level import flush

from . import changes, decks, earthworks, graph, lots as stalls, measure, planar, rail, sections, source, tone, trolley, walks
from .control import Control
from .graph import CLASSES, metres
from .heights import Heights, Lift, stations, surveyed, unveil
from .pack import Tile, thin
from .paint import ARROW, BAND, LID, RXR, STALLS, WORD, Paint, point
from .sections import arc, at, normals
from .source import CORE

LEVEL = 7  # 640 m tiles
STEP = 0.0125
ASPHALT, CONCRETE, WALK, BRICK, PAVERS, COBBLE, GRAVEL, VERGE, APRON, KERB, GUTTER, STRUCTURE, STEEL, BALLAST, RAIL, DIRT, PLANKS, STAMPED, TRACKWAY = range(19)
KERB_L, KERB_R, DECK, MINOR, WALK_L, WALK_R, MAJOR = (1 << i for i in range(7))
MEDIAN, ABUTMENT, SLIM = 4, 8, 16  # kerb.flags: a concrete wall between two carriageways, one that holds the bank beside an underpass, a kerb without a gutter
CELL = 160.0  # the layers of paving are worked out in squares of this size
NOTHING = shapely.Polygon()
SURFACES = {
    "asphalt": ASPHALT, "chipseal": ASPHALT, "concrete": CONCRETE, "concrete:plates": CONCRETE, "concrete:lanes": CONCRETE, "paved": None, "paving_stones": PAVERS, "bricks": BRICK, "brick": BRICK, "sett": COBBLE,
    "cobblestone": COBBLE, "unhewn_cobblestone": COBBLE, "gravel": GRAVEL, "fine_gravel": GRAVEL, "compacted": GRAVEL, "pebblestone": GRAVEL, "unpaved": GRAVEL, "ground": DIRT, "dirt": DIRT, "earth": DIRT, "grass": DIRT, "wood": PLANKS, "metal": STEEL,
}


def mall(e):
    return e["cls"] == "pedestrian" and "Main Street" in e["tags"].get("name", "")


def paving(e):
    """What a street is made of; None where the picture has to decide between asphalt and concrete."""
    if mall(e):
        return TRACKWAY
    # Asphalt stamped and stained like brick, as the 2025 picture shows it
    if e["tags"].get("name") == "Rufus Thomas Boulevard" or e["cls"] == "pedestrian" and e["tags"].get("name") == "Beale Street":
        return STAMPED
    return surface(e["tags"], None)


def surface(t, default):
    s = SURFACES.get(t.get("surface"), default)
    return default if s is None else s


def prepare(fresh=False):
    """Graph and cross sections of the core; the measurement comes from the cache of `measure`."""
    osm = source.load(CORE)
    grown = (CORE[0] - 200, CORE[1] - 200, CORE[2] + 200, CORE[3] + 200)

    def make():
        e, n = graph.build(osm, grown)
        graph.curves(e, n)
        return e, n

    edges, nodes = source.stage("core_graph", make, fresh)
    kerbs = source.stage("core_kerbs", lambda: measure.measure(edges, nodes, CORE, fresh=fresh), fresh)
    widths = sections.table(edges, kerbs)
    decks.trim(edges, decks.river_bridges())
    for e in edges:
        if e["cls"] == "pedestrian":  # the map tells of cycle lanes on Beale Street, the picture shows bare paving
            e["lanes"] = [x for x in e["lanes"] if x["kind"] == "drive"]
    sections.assign(edges, kerbs, widths)
    sections.limit_medians(edges)
    changes.dress(edges)
    for e in edges:
        if mall(e):  # the trackway: blocks and granite edging, flush with the brick on both sides
            e["flush"] = True
            for s in "LR":
                e[s] = np.array([[0.0, 4.45], [e["length"], 4.45]])
    sections.even(edges)
    sections.join(edges)
    return osm, edges, nodes, kerbs


def lots(osm, box):
    """Surface car parks and bays beside the street."""
    b = shapely.box(*box)
    flat, bays = [], []
    for a in osm["areas"]:
        t = a["tags"]
        if t.get("amenity") != "parking" or not b.intersects(a["g"]) or t.get("building"):
            continue
        k = t.get("parking")
        if k == "street_side" or k == "lane":
            bays.append(a["g"])
        elif k in (None, "surface", "layby"):
            flat.append(a["g"])
    return flat, bays


def grid_cut(polys, size, box):
    """Cuts polygons along a grid, so that every piece is small enough to follow the ground."""
    polys = np.asarray(polys, dtype=object)
    if not len(polys):
        return polys, np.zeros(0, int)
    out, who = [], []
    big = max(size, 160.0)
    idx = np.arange(len(polys))
    for s in ((big, size) if size < big else (size,)):
        b = shapely.bounds(polys)
        x0, y0 = np.floor(b[:, 0] / s), np.floor(b[:, 1] / s)
        nx, ny = np.floor(b[:, 2] / s) - x0 + 1, np.floor(b[:, 3] / s) - y0 + 1
        n = (nx * ny).astype(int)
        rep = np.repeat(np.arange(len(polys)), n)
        k = np.concatenate([np.arange(v) for v in n]) if len(n) else np.zeros(0, int)
        cx, cy = x0[rep] + k % nx[rep], y0[rep] + k // nx[rep]
        cell = shapely.box(cx * s, cy * s, (cx + 1) * s, (cy + 1) * s)
        one = n[rep] == 1
        piece = np.where(one, polys[rep], None)
        piece[~one] = shapely.intersection(polys[rep][~one], cell[~one])
        parts, i = shapely.get_parts(piece, return_index=True)
        parts, j = shapely.get_parts(parts, return_index=True)
        i = i[j]
        ok = (shapely.get_type_id(parts) == 3) & (shapely.area(parts) > 0.02)
        polys, idx = parts[ok], idx[rep][i][ok]
    return polys, idx


def areal(g):
    """Without the lines and points that an overlay leaves where shapes only touch; mixed collections break the next one."""
    if shapely.get_type_id(g) in (3, 6):
        return g
    p = shapely.get_parts(shapely.get_parts(g))
    return shapely.multipolygons(p[shapely.get_type_id(p) == 3])


def tone_of(core, i):
    return np.mean(core.tone_at.get(i, [core.usual]), 0)


def spans(ok):
    """Beginnings and ends of the runs of true values."""
    c = np.flatnonzero(np.diff(np.r_[0, np.asarray(ok, int), 0]))
    return zip(c[::2], c[1::2])


def borders(c, S, own):
    """Arc lengths where a polyline crosses the edge of a block, so that both neighbours cut it in the same place."""
    out = [np.zeros(0)]
    for k in (0, 1):
        for v in (own[k], own[k + 2]):
            a, b = c[:-1, k] - v, c[1:, k] - v
            i = np.flatnonzero(a * b < 0)
            out.append(S[i] + (S[i + 1] - S[i]) * a[i] / (a[i] - b[i]))
    return np.concatenate(out)


def car_parks(osm, edges):
    """All surface car parks, also those the map only knows by their aisles: stalls reach 5.5 m to both sides."""
    flat, bays = lots(osm, CORE)
    flat = [shapely.make_valid(g) for g in flat]
    aisles = [planar.ribbon(e) for e in edges if e["cls"] == "parking_aisle" and e["level"] == 0]
    loose = shapely.difference(shapely.union_all(np.array(aisles, dtype=object)), shapely.buffer(shapely.union_all(np.array(flat, dtype=object)), 1))
    reach = shapely.buffer(shapely.buffer(loose, 5.4, cap_style="flat", join_style="mitre", quad_segs=1), 0)
    more = planar.polygons(shapely.buffer(shapely.buffer(reach, 2.5, join_style="mitre"), -2.5, join_style="mitre"))
    return np.array([*flat, *more], dtype=object), [shapely.make_valid(b) for b in bays]


SEARCH = {}


def search(jobs):
    """Rows of stalls in a few car parks; runs in a worker process."""
    return [stalls.find([SEARCH["lots"][k]], SEARCH["aisles"], None, None) for k in jobs]


def middle(p):
    """The middle of what a line covers: pieces belong to the tile in which it lies."""
    return (p.min(0) + p.max(0)) / 2


def lengths(k, s, most, far=70.0):
    """Cuts the stations k of a line into parts of at most `most` steps and `far` metres; s: arc length."""
    a = 0
    while a < len(k) - 1:
        b = min(a + most, len(k) - 1)
        while b > a + 1 and s[k[b]] - s[k[a]] > far:
            b -= 1
        yield k[a:b + 1]
        a = b


class Shared:
    """What all blocks of the core have in common. Made once and inherited by the worker processes."""

    def __init__(self, fresh=False):
        self.osm, self.edges, self.nodes, self.kerbs = prepare(fresh)
        graph.phases(self.edges)
        b = source.buildings(CORE)
        self.houses = np.array([shapely.make_valid(x[3]) for x in b if x[1] != "gone" and x[2] not in ("roof", "carport")], dtype=object)
        self.house_tree = shapely.STRtree(self.houses)
        self.line_tree = shapely.STRtree(np.array([shapely.LineString(e["p"]) for e in self.edges], dtype=object))
        self.lots, self.bays = car_parks(self.osm, self.edges)
        self.lot_tree = shapely.STRtree(self.lots)
        self.single, self.places = stalls.spaces(self.osm, CORE)
        self.rows = source.stage("core_rows", self.search, fresh)
        E = {e["id"]: e for e in self.edges if e["level"] is not None}
        nodes = {k: [x for x in v if x[0] in E] for k, v in self.nodes.items()}
        self.control = Control(self.osm, E, {k: v for k, v in nodes.items() if v})
        self.rails = rail.city()
        self.supports = trolley.supports(self.rails)
        from .wide import survey

        print(stations(E, {k: v for k, v in nodes.items() if v}, surveyed(), survey(), self.rails), "jumps in the ground passed at an even grade", flush=True)
        self.lift = Lift(E)

    def search(self):
        """Stalls in all car parks, without streets, houses and the stalls that the map draws one by one."""
        from multiprocessing import get_context

        streets = [planar.ribbon(e) for e in self.edges if e["level"] == 0 and CLASSES[e["cls"]][1] >= 2]
        drawn = [shapely.buffer(shapely.LineString(x), 1.2, cap_style="flat") for x in self.single]
        block = np.array([*streets, *drawn, *self.houses], dtype=object)
        tree = shapely.STRtree(block)
        out = []
        for g in self.lots:
            k = tree.query(g, predicate="intersects")
            rest = shapely.difference(g, shapely.union_all(block[k])) if len(k) else g
            out += [q for q in planar.polygons(rest) if q.area > 140]
        SEARCH["lots"] = sorted(out, key=lambda q: -q.area)
        SEARCH["aisles"] = [shapely.LineString(e["p"]) for e in self.edges if e["cls"] == "parking_aisle"]
        n = len(out)
        rows = [None] * n
        jobs = [list(range(k, min(k + 4, n))) for k in range(0, n, 4)]
        with get_context("fork").Pool(2, maxtasksperchild=20) as pool:
            for k, r in enumerate(pool.imap(search, jobs)):
                rows[4 * k:4 * k + len(r)] = r
                if k % 10 == 0:
                    print(f"  car parks {4 * k}/{n}", flush=True)
        return [x for r in rows for x in r]


class Void:
    """Takes what the neighbouring block draws."""

    def add(self, **k):
        pass

    def xy(self, *a):
        pass


class Core:
    SPACE = 2.5  # metres between the stations that are measured before thinning
    TOL = np.array([0.03, 0.03, 0.02, 0.05, 0.05, 0.03, 0.03, 1e9])  # east, north, height, left, right, falls
    LONG = 160.0  # longest street piece
    RUN = 70.0  # longest part of a wall between lanes
    PICTURE = True
    BEHIND = (2.2, 3.4)  # metres from an abutment to the undisturbed bank
    stamped = None  # paving pressed like brick, without the streets that cross it
    control = None

    def __init__(self, shared, own, margin=170.0):
        self.own = own
        self.box = (own[0] - margin, own[1] - margin, own[2] + margin, own[3] + margin)
        g = shapely.box(*self.box)
        self.edges, self.kerbs, self.control, self.rails, self.supports, self.lift = shared.edges, shared.kerbs, shared.control, shared.rails, shared.supports, shared.lift
        keep = {int(i) for i in shared.line_tree.query(g, predicate="intersects")}
        # streets that reach out of the block need the junction at their far end
        keep |= {i for k in list(keep) for n in (self.edges[k]["a"], self.edges[k]["b"]) for i, _ in shared.nodes.get(n, [])}
        self.E = {i: self.edges[i] for i in sorted(keep) if self.edges[i]["level"] is not None}
        unveil(self.E)
        nodes = {n for e in self.E.values() for n in (e["a"], e["b"])}
        self.nodes = {n: v for n in sorted(nodes) if (v := [x for x in shared.nodes[n] if x[0] in self.E])}
        self.osm = source.cut(shared.osm, self.box, 0)
        self.houses = shared.houses[np.sort(shared.house_tree.query(g, predicate="intersects"))]
        self.lots = shared.lots[np.sort(shared.lot_tree.query(g, predicate="intersects"))]
        self.bay = [b for b in shared.bays if g.intersects(b)]
        mine = lambda p: self.mine(np.asarray(p))
        self.rows = [r for r in shared.rows if mine((r[0] + r[1]) / 2)]
        self.single = [x for x in shared.single if mine((x[0] + x[1]) / 2)]
        self.places = [x for x in shared.places if mine(x[0])]

    def plan(self):
        """Layers in order of precedence: pavement, walks, verges, lots and drives, paths, islands."""
        E, box = self.E, self.box
        sections.steady(E)
        sections.meet(E)
        points = [p for p in self.osm["points"] if p["tags"].get("highway") in ("turning_circle", "turning_loop")]
        discs = [shapely.buffer(p["g"], metres(p["tags"].get("diameter")) or 9.5, quad_segs=10) for p in points if shapely.box(*box).contains(p["g"])]
        isl = [shapely.make_valid(a["g"]) for a in self.osm["areas"] if a["tags"].get("area:highway") == "traffic_island" and shapely.box(*box).contains(a["g"])]
        u, use = planar.pavement(E, self.nodes, [*discs, *self.bay], islands=isl)
        self.u, self.use = u, use
        self.rings = []
        if not len(u):
            return self
        self.pieces, self.junctions = planar.split(E, use, u, bays=self.bay)
        pressed = [use[i] for i in use if paving(E[i]) == STAMPED]
        if pressed:
            other = [use[i] for i in use if paving(E[i]) != STAMPED and CLASSES[E[i]["cls"]][1] >= 4]
            self.stamped = shapely.difference(shapely.union_all(np.array(pressed, dtype=object)), shapely.union_all(np.array(other, dtype=object)))
        area = shapely.box(*box)
        self.house_tree = shapely.STRtree(self.houses)
        minor = {i: planar.ribbon(e) for i, e in E.items() if e["level"] == 0 and CLASSES[e["cls"]][1] < 2 and e["tags"].get("tunnel") != "building_passage"}
        if minor:  # drives that the map runs through houses are mapped wrongly, or roofs stand over them
            ids, g = list(minor), np.array(list(minor.values()), dtype=object)
            i, j = self.house_tree.query(g, predicate="intersects")
            under = np.bincount(i, shapely.area(shapely.intersection(g[i], self.houses[j])), len(g))
            minor = {k: minor[k] for k, f in zip(ids, under / np.maximum(shapely.area(g), 1e-6)) if f < 0.5}
        throat = planar.corners(E, self.nodes, {**use, **minor})
        side = walks.Side(self.osm, self.edges, self.pieces, self.kerbs, box, self.houses, [shapely.buffer(g, 0.25) for g in minor.values()])
        w, v, self.rings = walks.strips(side, u)
        self.side = side
        lines = [shapely.LineString(e["p"]) for e in self.rails.edges if e["level"] == 0]
        parts = {
            "road": u,
            "house": [*shapely.buffer(self.houses, 0.02, quad_segs=1, join_style="mitre"), *planar.polygons(shapely.intersection(walks.parks(), area))],
            "walk": [*w, *(shapely.buffer(x["g"], 0.85, cap_style="flat", quad_segs=4) for x in side.walk if area.intersects(x["g"]))],
            "verge": v,
            "drive": [*minor.values(), *throat],
            "lot": self.lots,
            "track": [g for g in lines if area.intersects(g)],
            "brick": self.mall_floor(use),
        }
        for x in side.paths:
            t = x["tags"]
            if area.intersects(x["g"]) and t.get("highway") != "steps":
                line = graph.smooth(np.asarray(x["g"].coords), tol=0.04)
                parts.setdefault(("path", surface(t, WALK if t["highway"] != "path" else DIRT)), []).append(shapely.buffer(shapely.LineString(line), walks.path_width(t) / 2, cap_style="flat", quad_segs=4))
        for a in self.osm["areas"]:
            if a["tags"].get("highway") == "pedestrian" and area.intersects(a["g"]):
                parts.setdefault(("plaza", surface(a["tags"], PAVERS)), []).append(shapely.make_valid(a["g"]))
        # small holes of the pavement: medians, splitter islands, the middle of roundabouts
        holes = np.array([g for p in u for h in p.interiors if (g := shapely.Polygon(h)).area < 2600], dtype=object)
        if len(holes):
            i, _ = shapely.STRtree(shapely.buffer(self.houses, -0.5)).query(holes, predicate="intersects")
            holes = np.delete(holes, np.unique(i))
        parts["isle"] = holes
        parts = {k: np.array(list(v), dtype=object) for k, v in parts.items() if len(v)}
        self.stack({k: (v, shapely.STRtree(v)) for k, v in parts.items()})
        return self

    def mall_floor(self, use):
        """The mall: brick from the trackway to the house fronts."""
        mid = np.array([shapely.LineString(e["p"]) for e in self.E.values() if mall(e)], dtype=object)
        if not len(mid):
            return []
        zone = shapely.union_all(shapely.buffer(mid, 13.6, cap_style="flat"))
        near = lambda g: g[shapely.intersects(g, zone)]
        cross = near(np.array([shapely.buffer(use[i], 0.1) for i in use if not mall(self.E[i]) and CLASSES[self.E[i]["cls"]][1] >= 2], dtype=object))
        solid = shapely.union_all(np.concatenate([shapely.intersection(near(self.u), shapely.box(*shapely.bounds(zone))), near(shapely.buffer(self.houses, 0.02, quad_segs=1, join_style="mitre"))]))
        zone = shapely.difference(zone, shapely.union(solid, shapely.union_all(cross)))
        core = shapely.union_all(shapely.buffer(mid, 5.0))
        g = [g for g in planar.polygons(shapely.buffer(shapely.buffer(zone, -0.6), 0.6)) if g.intersects(core)]
        return planar.polygons(shapely.difference(np.array(g, dtype=object), solid)) if g else []

    def stack(self, pool):
        """Cuts the layers out of each other, cell by cell: one overlay of a whole block would take a minute, and there are forty."""
        self.layers, self.all, sunk = {}, [], []
        x0, y0, x1, y1 = self.own
        for x in np.arange(x0, x1, CELL):
            for y in np.arange(y0, y1, CELL):
                cell, wide = shapely.box(x, y, x + CELL, y + CELL), shapely.box(x - 6, y - 6, x + CELL + 6, y + CELL + 6)

                def get(name):
                    if name not in pool:
                        return NOTHING
                    g, tree = pool[name]
                    k = tree.query(wide, predicate="intersects")
                    if not len(k):
                        return NOTHING
                    g = shapely.union_all(shapely.intersection(g[k], wide))
                    return g if name == "track" else areal(g)

                out, everything, low = self.cut_out(get, [k for k in pool if isinstance(k, tuple)])
                for name, g in out.items():
                    if not g.is_empty:
                        self.layers.setdefault(name, []).extend(planar.polygons(shapely.intersection(shapely.simplify(g, 0.025), cell)))
                self.all += list(planar.polygons(shapely.intersection(shapely.simplify(everything, 0.03), cell)))
                sunk += list(planar.polygons(shapely.intersection(low, cell)))
        self.sunk = shapely.multipolygons(sunk)

    @staticmethod
    def cut_out(get, extra):
        """The layers of one cell in order of precedence, their union, and the paving that rails are set into."""
        union, minus, near = (lambda *g: areal(shapely.union_all(np.array(g, dtype=object)))), (lambda a, b: areal(shapely.difference(a, b))), shapely.buffer
        U, houses, bricks = get("road"), get("house"), get("brick")
        solid = union(U, houses)
        W = minus(near(near(get("walk"), 0.4, quad_segs=2), -0.4, quad_segs=2), solid)
        if not bricks.is_empty:
            W, solid = minus(W, bricks), union(solid, bricks)
        drives, track, bed = get("drive"), get("track"), NOTHING
        if not track.is_empty:
            # Open track lies in its own bed; in streets, drives and walks the rails are set into the paving.
            bed = minus(near(shapely.difference(track, near(union(U, drives, bricks, W), -0.3)), 2.15, cap_style="flat", quad_segs=3), union(U, bricks))
            W = minus(W, bed)
        V = minus(get("verge"), union(solid, W, drives, bed))
        V = near(near(V, -0.12, join_style="mitre"), 0.12, join_style="mitre")
        above = union(solid, W, V)
        A = minus(union(drives, minus(get("lot"), bed)), above)
        A = minus(near(near(A, -0.15, join_style="mitre"), 0.15, join_style="mitre"), above)
        taken = union(above, A, bed)
        P = {}
        for what, m in extra:
            g = get((what, m))
            if g.is_empty:
                continue
            if what == "path":
                g = near(near(g, 0.5, quad_segs=3), -0.5, quad_segs=3)
            g = minus(g, taken)
            taken = union(taken, g)
            P[m] = union(P[m], g) if m in P else g
        if not bricks.is_empty:
            P[BRICK] = union(P[BRICK], bricks) if BRICK in P else bricks
        # slivers between the layers go to the walk they touch, or to the lawn
        gaps = planar.clean(minus(near(near(taken, 0.8, quad_segs=2), -0.8, quad_segs=2), taken), 0.002)
        if len(gaps):
            hit = shapely.dwithin(W, gaps, 0.01)
            W = minus(union(W, *near(gaps[hit], 0.004, join_style="mitre")), solid)
            V = minus(union(V, *near(gaps[~hit], 0.004, join_style="mitre")), union(solid, W))
            taken = union(taken, W, V)
        isle = minus(get("isle"), taken)
        return {"walk": W, "verge": V, "lot": A, "isle": isle, **{("path", m): g for m, g in P.items()}}, union(minus(taken, union(houses, bed)), U, bricks, isle), union(U, bricks, W, A)

    def levels(self):
        """Height of any point: pavement inside, kerb tops at the rim, ground further out."""
        self.H = Heights(list(self.u), list(self.houses), self.box, self.lift)
        pt, top, base = [], [], []
        for f in self.rings:
            inward = f["p"] - f["n"] * 0.35
            f["h"] = self.H.pavement(inward)
            rise = np.where(f["raised"], walks.KERB, 0.0)
            f["full"] = rise.copy()
            low = f["raised"] & (f["dip"] | f["ramp"])
            rise[low] = 0.02
            # flares: half way down next to a ramp
            near = f["raised"] & ~low & (np.roll(low, 1) | np.roll(low, -1))
            rise[near] = 0.09
            f["rise"] = rise
            pt.append(f["p"]), top.append(f["h"] + rise), base.append(f["h"] + f["full"])
        from scipy.spatial import cKDTree

        self.rim = cKDTree(np.vstack(pt))
        self.rim_top, self.rim_full = np.concatenate(top), np.concatenate(base)
        # in short pieces, or every question would walk around a whole city block
        self.rim_line = shapely.STRtree(np.array([shapely.LineString(f["c"][i:i + 9]) for f in self.rings for i in range(0, len(f["c"]) - 1, 8)], dtype=object))
        return self

    def outside(self, p):
        """Height of walks, lots and verges: continuous with the kerb, then drifting to the ground."""
        g = self.H.beside(p)
        d, k = self.rim.query(p, k=12, distance_upper_bound=12)
        m = np.isfinite(d[:, 0])
        k = np.where(np.isfinite(d), k, k[:, :1])
        k[~m] = 0
        w = np.where(np.isfinite(d), 1 / (d + 0.05) ** 2, 0) + 1e-12
        # The edge of a highway in its trench says nothing about the walk on the wall above it.
        F = self.rim_full[k]
        top, foot = F.max(1), F.min(1)
        two, mid = top - foot > 1.0, (top + foot) / 2
        v = np.where(two[:, None], np.where((F > mid[:, None]) == (g > mid)[:, None], w, 0), np.where(np.arange(12) < 3, w, 0))
        full = (F * v).sum(1) / np.maximum(v.sum(1), 1e-30)
        full = np.where(v.sum(1) > 0, full, g)
        edge = (self.rim_top[k[:, :3]] * w[:, :3]).sum(1) / w[:, :3].sum(1)
        (i, _), dist = self.rim_line.query_nearest(shapely.points(p), return_distance=True, all_matches=False, max_distance=12)
        r = np.full(len(p), 99.0)
        r[i] = dist
        lo, hi = full - 0.03 - 0.10 * r, full + 0.03 + 0.14 * r
        out = np.where(m & (r < 9), np.clip(g, lo, hi), g)
        return np.where(r < 0.13, edge, out)

    def tiles(self):
        T = {}

        void = Void()

        def tile(p):
            if not self.mine(p):
                return void
            k = tuple(np.floor((np.asarray(p) + 40960) / 640).astype(int))
            if k not in T:
                T[k] = Tile(tile_bounds(LEVEL, *k), STEP)
            return T[k]

        self.paint = Paint(self)
        self.paint.bikes()
        self.paint.lids()
        self.paint.stalls()
        self.paint.bays()
        self.paint.beale()
        self.paint.merges()
        self.streets(tile)
        self.areas(tile)
        self.rims(tile)
        self.barriers(tile)
        self.walls(tile)
        self.tracks(tile)
        self.overhead(tile)
        self.paint.rails(self.level_crossings)
        self.marks(tile)
        return T

    def tracks(self, tile):
        """Rails, cut where they enter a street."""
        R = self.rails
        U = shapely.union_all(np.asarray(self.u, dtype=object))
        shapely.prepare(U)
        self.level_crossings, self.inlaid = [], []
        for kind, p, h, i, line, s in R.segments(self.sunk, self.own):
            n = normals(p)
            real = shapely.contains_xy(U, p[:, 0], p[:, 1])
            f = lambda q: np.where(real, self.H.pavement(q), self.outside(q))
            tram = rail.kind(R.edges[i]["tags"]) == rail.TRAM
            if kind == rail.STREET and np.median(h - f(p)) > (3 if tram else 2):
                kind = rail.BRIDGE  # the survey saw the street below
            if kind == rail.STREET:
                h, side = flush(h, f(p)) if tram else f(p), (f(p + n) - f(p - n)) / 2
                if not tram:
                    kind = 5  # concrete panels at a grade crossing
                    if real.sum() > 1:
                        self.level_crossings.append((p[real], n[real], h[real], i))
                self.inlaid.append((line, s, h))
            else:
                side = np.zeros(len(p))
            q = np.column_stack([p, h, side])
            k = thin(q, np.array([0.02, 0.02, 0.012, 0.012]))
            T = tile((p[0] + p[-1]) / 2)
            T.add(track_n=len(k), track_kind=kind, track_tilt=np.clip(side[k] * 200 + 128, 0, 255))
            T.xy("track", p[k], h[k])

    def overhead(self, tile):
        """Poles and shelters stand in the tiles; the wires go to one file for the whole line, see network.py."""
        self.wire = trolley.Overhead(self)
        for p, h, kind, angle, tall in [*self.wire.poles, *trolley.shelters(self)]:
            T = tile(p)
            T.add(pole_kind=kind, pole_angle=round(angle / np.pi * 127) % 254, pole_tall=min(255, round(tall / 0.05)))
            T.xy("pole", p, h)

    def marks(self, tile):
        for kind, p, width, param, lot in self.paint.marks:
            q = shapely.get_coordinates(shapely.segmentize(shapely.LineString(p), 2.6)) if kind not in (ARROW, WORD, LID, RXR, STALLS) else p
            h = self.outside(q) if lot else self.H.pavement(q)
            m = len(q) - (kind == STALLS)  # the last point of a row of stalls says how far and which way the lines reach
            k = thin(np.column_stack([q[:m], h[:m]]), np.array([0.03, 0.03, 0.012])) if m > 2 else np.arange(m)
            k = np.r_[k, np.arange(m, len(q))]
            for k in [k] if len(k) < 3 or kind == STALLS else lengths(k, arc(q), len(k), 120.0):
                T = tile(middle(q[k]))
                T.add(mark_n=len(k), mark_kind=kind, mark_width=min(255, round(width / 0.05)), mark_param=param)
                T.xy("mark", q[k], h[k])

    def streets(self, tile):
        """Plain street pieces, cut into tiles, as thinned stations."""
        pic = tone.Picture(self.PICTURE)
        jobs, whole = [], []  # pieces to write, and the longer stretches that share a colour and a tile
        for i, (a, b) in self.pieces.items():
            e = self.E[i]
            cuts = np.arange(0, b, self.LONG)  # counted from the beginning of the street, the same in every block
            cuts = np.r_[a, cuts[(cuts > a + 12) & (cuts < b - 12)], b]
            for z in planar.breaks(e, a, b):
                cuts = np.sort(np.r_[cuts[(np.abs(cuts - z) > 6) | (cuts == a) | (cuts == b)], z])
            for end, z in ((0, self.paint.solid.get((i, 0))), (1, self.paint.solid.get((i, 1)))):
                if z:  # lane lines change from broken to solid here
                    z = z if end == 0 else arc(e["p"])[-1] - z
                    if a + 4 < z < b - 4:
                        cuts = np.sort(np.r_[cuts[np.abs(cuts - z) > 4], z])
            bare = self.paint.gaps(i)
            for c, d in zip(cuts, cuts[1:]):
                if self.mine(point(e, (c + d) / 2)[0]):
                    ends = sorted({x for g in bare for x in g if c + 0.5 < x < d - 0.5})
                    ends = [c, *[x for k, x in enumerate(ends) if not k or x - ends[k - 1] > 0.3], d]
                    whole.append((i, c, d))
                    jobs += [(i, u, v, len(whole) - 1, any(x < (u + v) / 2 < y for x, y in bare)) for u, v in zip(ends, ends[1:])]
        self.tone_at = {}
        self.usual = np.array([0.15, 0.148, 0.142])
        if not jobs:
            return
        # colour: samples across the lanes of every piece
        pts, grp = [], []
        for j, (i, a, b) in enumerate(whole):
            e = self.E[i]
            S, nn = arc(e["p"]), normals(e["p"])
            t = np.linspace(a, b, max(4, int((b - a) / 4)))
            q = np.stack([np.interp(t, S, e["p"][:, 0]), np.interp(t, S, e["p"][:, 1])], 1)
            m = np.stack([np.interp(t, S, nn[:, 0]), np.interp(t, S, nn[:, 1])], 1)
            for f in (-0.6, -0.35, -0.1, 0.2, 0.45, 0.65):
                o = np.where(f < 0, at(e["L"], t) * f, at(e["R"], t) * f)
                pts.append(q + m * o[:, None])
                grp.append(np.full(len(t), j))
        rgb, nd = pic.albedo(np.concatenate(pts))
        col, green = tone.typical(rgb, nd, np.concatenate(grp), len(whole))
        if np.isfinite(col).any():  # the picture ends before the map does
            self.usual = np.nanmedian(col, 0)
        lum = col @ np.array([0.2126, 0.7152, 0.0722])
        hidden = ~np.isfinite(lum) | (green > 0.02) | (lum < 0.45 * self.usual.mean())
        col[hidden] = self.usual
        for i, a, b, j, blank in jobs:
            e = self.E[i]
            if e.get("tone") is not None:
                col[j] = e["tone"]  # newer than the picture
            c = tone.code(col[j])
            self.tone_at.setdefault(i, []).append(col[j])
            t = np.unique(np.r_[np.arange(a, b, self.SPACE), b, [x for x in np.r_[arc(e["p"]), e["L"][:, 0], e["R"][:, 0]] if a < x < b]])
            t = t[np.r_[True, np.diff(t) > 0.05]]
            t[-1] = b
            S, nn = arc(e["p"]), normals(e["p"])
            q = np.stack([np.interp(t, S, e["p"][:, 0]), np.interp(t, S, e["p"][:, 1])], 1)
            m = planar.square(e, np.stack([np.interp(t, S, nn[:, 0]), np.interp(t, S, nn[:, 1])], 1), a, b)
            L, R = at(e["L"], t), at(e["R"], t)
            h = self.H.pavement(q)
            hl, hr = self.H.pavement(q - m * np.maximum(L - 0.3, 0)[:, None]), self.H.pavement(q + m * np.maximum(R - 0.3, 0)[:, None])
            dl, dr = np.clip(hl - h, -1.2, 1.2), np.clip(hr - h, -1.2, 1.2)
            h, dl, dr = self.calm(t, h, dl, dr)
            k = thin(np.column_stack([q, h, L, R, dl, dr, t]), self.TOL)
            T = tile(point(e, sum(whole[j][1:]) / 2)[0])
            lanes = e["lanes"]
            drive = [x for x, l in enumerate(lanes) if l["kind"] in ("drive", "both")]
            bnd = e["fit"]["b"]
            two = len(drive) == 1 and lanes[drive[0]]["dir"] == 0
            first, wide, count = bnd[drive[0]], (bnd[drive[-1] + 1] - bnd[drive[0]]) / (2 if two else len(drive)), 2 if two else len(drive)
            if mall(e):  # the pattern of the trackway needs metres across: 8 is the middle
                first, wide, count = -8.0, 1.0, 0
            line = [] if blank else self.paint.lines(e, a, b)
            T.add(piece_n=len(k), piece_surface=self.made(e, col[j]), piece_flags=self.flags(e, a, b), piece_r=c[0], piece_g=c[1], piece_b=c[2],
                  piece_lane0=round(first * 100) + 32768, piece_laneWidth=min(255, round(wide / 0.02)), piece_laneCount=count, piece_lines=len(line),
                  piece_from=np.arctan2(m[0, 1], m[0, 0]) % (2 * np.pi) / (2 * np.pi) * 65535, piece_to=np.arctan2(m[-1, 1], m[-1, 0]) % (2 * np.pi) / (2 * np.pi) * 65535,
                  piece_phase=planar.phase(e, a))
            T.xy("station", q[k], h[k])
            T.add(station_left=L[k] * 100, station_right=R[k] * 100, station_dl=dl[k] * 100 + 128, station_dr=dr[k] * 100 + 128)
            for ty, v in line:
                v = np.round(v * 100) + 32768
                T.add(line_kind=ty, line_a=v[0], line_m=v[1], line_b=v[2])

    def calm(self, t, *v):
        """Heights and falls along a street as they will be drawn; the half-metre survey needs no smoothing."""
        return v

    def mine(self, p):
        o = self.own
        return bool(o[0] <= p[0] < o[2] and o[1] <= p[1] < o[3])

    def within(self, p):
        o = self.own
        return (p[:, 0] >= o[0]) & (p[:, 0] < o[2]) & (p[:, 1] >= o[1]) & (p[:, 1] < o[3])

    def flags(self, e, a, b):
        return MAJOR if CLASSES[e["cls"]][1] >= 5 else 0

    @staticmethod
    def made(e, rgb):
        """Pale grey paving is concrete, whatever the map leaves open."""
        m = paving(e)
        if m is not None:
            return m
        l = float(rgb @ np.array([0.2126, 0.7152, 0.0722]))
        return CONCRETE if l > 0.235 else ASPHALT

    def areas(self, tile):
        """Junctions, walks, verges, lots, paths and islands, cut small enough to follow the ground."""
        near = shapely.STRtree(np.array([shapely.LineString(self.E[i]["p"]) for i in self.pieces], dtype=object))
        ids = list(self.pieces)
        get = lambda name, least: planar.clean(np.array(self.layers.get(name, []), dtype=object), least)
        sets = [(self.junctions, ASPHALT, 10.0, 0, "road"), (get("walk", 0.15), WALK, 14.0, MINOR, "walk"), (get("verge", 0.3), VERGE, 14.0, MINOR, "green"),
                (get("lot", 0.4), ASPHALT, 16.0, MINOR, "lot"), (get("isle", 0.3), VERGE, 16.0, MINOR, "isle")]
        sets += [(get(k, 0.3), k[1], 14.0, MINOR, "path") for k in self.layers if isinstance(k, tuple)]
        pic = tone.Picture()
        for polys, mat, size, flags, what in sets:
            if not len(polys):
                continue
            # one colour per whole area, or per 40 m of it
            whole, own = grid_cut(polys, 48.0, self.box)
            step = 2.5 if what in ("lot", "isle", "road") else 1.6
            pts, grp = self.scatter(whole, step)
            rgb, nd = pic.albedo(pts)
            col, green = tone.typical(rgb, nd, grp, len(whole))
            usual = {"road": self.usual, "lot": self.usual, "walk": np.array([0.33, 0.31, 0.275]), "path": np.array([0.33, 0.31, 0.275])}.get(what, np.array([0.10, 0.12, 0.06]))
            lum = col @ np.array([0.2126, 0.7152, 0.0722])
            bad = ~np.isfinite(lum) | (((green > 0.03) | (lum < 0.5 * usual.mean())) if what in ("road", "lot", "walk", "path") else False)
            col[bad] = usual
            kind = np.full(len(whole), mat)
            if what == "walk":
                col = 0.5 * col + 0.5 * usual
                col[:] = np.clip(col, 0.16, 0.5)
            if what in ("road", "walk", "path"):
                kind = self.materials(whole, kind, what, near, ids)
            if what == "isle":
                kind[(green < 0.03) & (shapely.area(whole) < 400)] = WALK
            if what in ("isle", "green"):
                young = [a["g"] for a in self.osm["areas"] if a["id"] >= changes.NEW and a["g"].area < 40]
                if young:  # planted after the picture was taken: mulch between low shrubs
                    fresh = shapely.intersects(whole, shapely.buffer(shapely.union_all(young), -0.3)) & (shapely.area(whole) < 40)
                    kind[fresh], col[fresh] = DIRT, (0.074, 0.058, 0.036)
            cells, w = grid_cut(whole, size, self.box)
            ang = self.bearing(cells, near, ids)
            order = np.lexsort((shapely.bounds(cells)[:, 0], w))
            for i in order:
                g = shapely.geometry.polygon.orient(cells[i], 1.0)
                self.polygon(tile, g, int(kind[w[i]]), flags, tone.code(col[w[i]]), ang[i], what)

    def polygon(self, tile, g, kind, flags, c, angle, what):
        rings = [np.asarray(r.coords)[:-1, :2] for r in [g.exterior, *g.interiors]]
        rings = [r for r in rings if len(r) >= 3]
        if not rings or len(rings) > 250:
            return
        p = np.vstack(rings)
        h = self.H.pavement(p) if what == "road" else self.outside(p)
        T = tile(middle(p))
        T.add(poly_rings=len(rings), poly_surface=kind, poly_r=c[0], poly_g=c[1], poly_b=c[2], poly_angle=round(angle / np.pi * 254) % 255, poly_flags=flags, ring_n=[len(r) for r in rings])
        T.xy("vertex", p, h)

    def scatter(self, polys, step):
        """Sample points inside polygons on a grid."""
        b = shapely.bounds(polys)
        pts, grp = [], []
        for i, (x0, y0, x1, y1) in enumerate(b):
            s = max(step, np.sqrt((x1 - x0) * (y1 - y0) / 400))
            x, y = np.meshgrid(np.arange(x0 + s / 2, x1, s), np.arange(y0 + s / 2, y1, s))
            q = np.column_stack([x.ravel(), y.ravel()])
            if not len(q):
                q = np.array([[(x0 + x1) / 2, (y0 + y1) / 2]])
            m = shapely.contains_xy(polys[i], q)
            q = q[m] if m.sum() >= 3 else np.vstack([q[m], np.asarray(shapely.point_on_surface(polys[i]).coords)])
            pts.append(q), grp.append(np.full(len(q), i))
        return np.concatenate(pts), np.concatenate(grp)

    def bearing(self, polys, near, ids):
        """Direction of the nearest street, for the joints of slabs and bricks."""
        c = shapely.centroid(polys)
        (i, j), _ = near.query_nearest(c, return_distance=True, all_matches=False)
        out = np.zeros(len(polys))
        for a, b in zip(i, j):
            e = self.E[ids[b]]
            S = arc(e["p"])
            s = shapely.line_locate_point(near.geometries[b], c[a])
            f = lambda v: np.array([np.interp(v, S, e["p"][:, 0]), np.interp(v, S, e["p"][:, 1])])
            d = f(min(s + 1, S[-1])) - f(max(s - 1, 0))
            out[a] = np.arctan2(d[1], d[0]) % np.pi
        return out

    def materials(self, polys, kind, what, near, ids):
        """Brick and concrete where the map says so."""
        c = shapely.centroid(polys)
        if what == "road":
            # a junction is paved like the most important street that crosses it
            q, t = near.query(shapely.buffer(polys, 0.5), predicate="intersects")
            best = {}
            for a, b in zip(q, t):
                e = self.E[ids[b]]
                r = CLASSES[e["cls"]][1]
                if r > best.get(a, (-1,))[0]:
                    best[a] = (r, self.made(e, tone_of(self, ids[b])))
            kind = np.array([best.get(a, (0, ASPHALT))[1] for a in range(len(polys))])
            kind[kind == TRACKWAY] = PAVERS
            if self.stamped is not None:
                kind[shapely.area(shapely.intersection(polys, self.stamped)) > 0.5 * shapely.area(polys)] = STAMPED
            return kind
        ways = [x for x in (self.side.walk if what == "walk" else self.side.paths)]
        tr, who = shapely.STRtree(np.array([x["g"] for x in ways], dtype=object)), [surface(x["tags"], WALK) for x in ways]
        if not len(who):
            return kind
        (i, j), d = tr.query_nearest(c, return_distance=True, all_matches=False)
        kind = kind.copy()
        who = np.array(who)
        ok = d < 6
        if what == "path":
            return kind
        kind[i[ok]] = who[j[ok]]
        if what == "walk":
            kind[kind == ASPHALT] = WALK
            kind[kind == CONCRETE] = WALK
        return kind

    def rims(self, tile):
        """Kerbs along the pavement and the hidden skirts around everything."""
        for f in self.rings:
            c, S = f["c"], arc(f["c"])
            t, L = f["t"], f["S"]
            x = np.r_[t, L]
            wrap = lambda v: np.r_[v, v[:1]]
            s = np.unique(np.r_[S, t, L, borders(c, S, self.own)])
            s = s[np.r_[True, np.diff(s) > 0.004]]
            q = np.stack([np.interp(s, S, c[:, 0]), np.interp(s, S, c[:, 1])], 1)
            h = np.interp(s, x, wrap(f["h"]))
            rise = np.interp(s, x, wrap(f["rise"]))
            up = np.interp(s, x, wrap(f["raised"].astype(float))) > 0.5
            slim = shapely.geometry.polygon.signed_area(shapely.LinearRing(c)) < 0 and shapely.buffer(shapely.Polygon(c), -1.6).is_empty
            for i, j in spans(up[1:] & up[:-1] & self.within((q[1:] + q[:-1]) / 2)):
                part = np.arange(i, j + 1)
                k = part[thin(np.column_stack([q[part], h[part], rise[part]]), np.array([0.02, 0.02, 0.02, 0.012]))]
                for m in lengths(k, s, 40):  # each in its own tile
                    T = tile(middle(q[m]))
                    T.add(kerb_n=len(m), kerb_flags=1 | SLIM * bool(slim), kerb_rise=np.clip(rise[m], 0, 0.5) * 100)
                    T.xy("kerb", q[m], h[m])
        # Skirts around all paving. The cells it was cut in are no edges of it.
        lines = [[], []]
        for p in self.all:
            p = shapely.geometry.polygon.orient(p, 1.0)
            for r in [p.exterior, *p.interiors]:
                c = np.asarray(shapely.segmentize(r, 7.0).coords)[:, :2]
                if len(c) < 4 or arc(c)[-1] < 5:
                    continue
                edge = np.zeros(len(c) - 1, bool)
                for k in (0, 1):
                    f = (c[:, k] - self.own[k]) / CELL
                    on = np.abs(f - np.round(f)) * CELL < 1e-4
                    edge |= on[1:] & on[:-1] & (np.abs(f[1:] - f[:-1]) * CELL < 1e-3)
                if edge.all():
                    continue
                n = normals(np.vstack([c[-2:-1], c, c[1:2]]))[1:-1]
                lines[0].append((c, n)), lines[1].append(edge)
        if not lines[0]:
            return
        size = [len(c) for c, _ in lines[0]]
        C, N = (np.vstack([x[k] for x in lines[0]]) for k in (0, 1))
        H = self.outside(C)
        drop = np.clip(H - self.H.ground(C + N * 0.8) + 0.22, 0.05, 3.5)
        wall = np.zeros(len(C), bool)
        wall[self.house_tree.query(shapely.points(C + N * 0.4), predicate="dwithin", distance=0.07)[0]] = True
        at_ = np.r_[0, np.cumsum(size)]
        far = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]
        for z, edge in zip(at_, lines[1]):
            k = np.arange(z, z + len(edge) + 1)
            for i, j in spans(~edge & ~(wall[k[1:]] & wall[k[:-1]])):
                part = k[i:j + 1]
                part = part[thin(np.column_stack([C[part], H[part], drop[part]]), np.array([0.015, 0.015, 0.025, 0.2]))]
                for m in lengths(part, far, 40):
                    T = tile(middle(C[m]))
                    T.add(apron_n=len(m), apron_drop=(drop[m] + 1) / 0.02)
                    T.xy("apron", C[m], H[m])

    def barriers(self, tile):
        """The concrete wall between the two directions of an interstate."""
        for e in self.E.values():
            if not e.get("barrier") or e["level"] != 0:
                continue
            S = arc(e["p"])
            t = np.unique(np.r_[S, np.arange(0, S[-1], 8.0), e["L"][:, 0]])
            t = t[np.r_[True, np.diff(t) > 0.05] & (t <= S[-1])]
            nn = normals(e["p"])
            q = np.stack([np.interp(t, S, e["p"][:, 0]), np.interp(t, S, e["p"][:, 1])], 1)
            m = np.stack([np.interp(t, S, nn[:, 0]), np.interp(t, S, nn[:, 1])], 1)
            q = q - m * (at(e["L"], t) + sections.BARRIER / 2)[:, None]
            h, = self.calm(t, self.H.pavement(q))
            # some stations stay in any case, or a straight wall would leave its tile
            k = np.union1d(thin(np.column_stack([q, h]), np.array([0.08, 0.08, 0.05])), np.searchsorted(t, np.arange(0, t[-1], self.RUN / 2)))
            for m in lengths(k, t, 30, self.RUN):
                T = tile(middle(q[m]))
                T.add(kerb_n=len(m), kerb_flags=MEDIAN, kerb_rise=np.zeros(len(m)))
                T.xy("kerb", q[m], h[m])

    def walls(self, tile):
        """The abutments beside streets that pass below a railway, and the walls of terraces. Their lines have the street on the left."""

        def wall(q, s, floor, top, ok):
            for i, j in spans(ok):
                if j - i < 3:
                    continue
                part = np.arange(i, j)
                k = part[thin(np.column_stack([q[part], floor[part], top[part]]), np.array([0.04, 0.04, 0.05, 0.08]))]
                for w in lengths(k, s, 40):
                    T = tile(middle(q[w]))
                    T.add(kerb_n=len(w), kerb_flags=ABUTMENT, kerb_rise=np.clip((top[w] - floor[w] + 0.3) / 0.04, 0, 255))
                    T.xy("kerb", q[w], floor[w] - 0.3)

        def steps(p):
            S = arc(p[:, :2])
            s = np.linspace(0, S[-1], max(2, int(S[-1] / 1.5) + 1))
            return s, np.stack([np.interp(s, S, p[:, k]) for k in range(p.shape[1])], 1)

        for c in earthworks.TERRACES:
            if self.mine(np.mean(c["wall"], 0)[:2]):
                s, p = steps(np.array(c["wall"]))
                q = p[:, :2]
                wall(q, s, np.min([self.H.ground(q - normals(q) * d) for d in self.BEHIND], 0), p[:, 2] + 0.12, np.ones(len(s), bool))
        places = [c for c in (earthworks.news() or {"places": []})["places"] if self.mine(np.mean(c["outline"], 0))]
        if not places:
            return
        shapes = [shapely.make_valid(shapely.Polygon(c["outline"])) for c in places]
        paved = shapely.buffer(shapely.union_all(np.asarray(self.u, dtype=object)), 0.3)
        shapely.prepare(paved)
        for n, c in enumerate(places):
            f, o = np.array(c["floor"]), np.array(c["outline"])
            line, m = shapely.LineString(f[:, :2]), len(f)
            others = shapely.union_all([g for k, g in enumerate(shapes) if k != n])
            for p in (o[:m][::-1], o[m:][::-1]):
                s, q = steps(p)
                floor = np.interp(shapely.line_locate_point(line, shapely.points(q)), arc(f[:, :2]), f[:, 2])
                top = np.max([self.H.ground(q + normals(q) * d) for d in self.BEHIND], 0)
                top = median_filter(top, 5, mode="nearest") + 0.12
                wall(q, s, floor, top, (top - floor > 0.6) & ~shapely.contains_xy(paved, q) & ~shapely.contains_xy(others, q))

    def traffic(self):
        """What moves here needs more than the picture shows: heights along every street, stop lines, stalls, walks."""
        E, out = self.E, dict(roads={}, ends={}, stops={}, walks=[], paths=[], crossings=[], rows=[], places=[], kerbside=[], gates=[])
        for i, e in E.items():
            if e["level"] != 0:
                continue
            S, nn = arc(e["p"]), normals(e["p"])
            for end, z in ((0, 0.0), (1, S[-1])):
                if self.mine(e["p"][-end]) and i in self.pieces:
                    out["ends"][(e["key"], end)] = float(self.pieces[i][end])
            t = np.r_[np.arange(0, S[-1] - 1, 4.0), S[-1]]
            q = np.stack([np.interp(t, S, e["p"][:, 0]), np.interp(t, S, e["p"][:, 1])], 1)
            m = np.stack([np.interp(t, S, nn[:, 0]), np.interp(t, S, nn[:, 1])], 1)
            ok = self.within(q)
            if not ok.any():
                continue
            t, q, m = t[ok], q[ok], m[ok]
            f = self.H.pavement if CLASSES[e["cls"]][1] >= 2 else self.outside
            w = [np.maximum(at(e[s], t) - 0.4, 0.5) for s in "LR"]
            h = f(q)
            out["roads"][e["key"]] = np.column_stack([t, h, (h - f(q - m * w[0][:, None])) / w[0], (f(q + m * w[1][:, None]) - h) / w[1]]).astype(np.float32)
        for (i, end), (s, k, (j, x)) in self.paint.stops.items():
            if self.mine(point(E[i], s)[0]):
                out["stops"][(E[i]["key"], end)] = (float(s), k, (E[j]["key"], x))
        out["inlaid"] = self.inlaid
        out["wire"], out["bars"] = self.wire.held, self.wire.bars
        level = lambda p: self.outside(np.atleast_2d(p))
        out["gates"] = [dict(g, edge=E[g["edge"]]["key"], up=float(self.H.pavement(g["at"][None])[0])) for g in self.paint.gates if self.mine(g["at"])]
        side = [(p, a) for p, a in self.paint.kerbside if self.mine(p)]
        if side:
            h = self.H.pavement(np.array([p for p, _ in side]))
            out["kerbside"] = [(p, float(a), float(z)) for (p, a), z in zip(side, h)]
        for r in self.rows:
            out["rows"].append((*r, level(np.array([r[0], r[1], r[2]]))))
        for r in self.paint.slants:
            if self.mine((r[0] + r[1]) / 2):
                out["rows"].append((*r, self.H.pavement(np.array([r[0], r[1], r[2]]))))
        out["places"] = [(p, float(a), float(level(p)[0])) for p, a, _ in self.places]
        for q, style in self.paint.walks:
            c = np.asarray(shapely.segmentize(q, 6.0).coords)[:, :2]
            if self.mine(c.mean(0)):
                out["crossings"].append((c, self.H.pavement(c), style))
        for f in self.rings:
            wide = f["outer"] - f["inner"]
            c = f["p"] + f["n"] * ((f["outer"] + f["inner"]) / 2)[:, None]
            c, wide = np.vstack([c, c[:1]]), np.r_[wide, wide[:1]]
            for i, j in spans((wide[1:] > 0.7) & (wide[:-1] > 0.7) & self.within((c[1:] + c[:-1]) / 2)):
                k = np.arange(i, j + 1)
                out["walks"].append((c[k], level(c[k]), wide[k]))
        for w in self.side.paths:
            t = w["tags"]
            c = graph.smooth(np.asarray(w["g"].coords)[:, :2], tol=0.05)
            S = arc(c)
            z = np.unique(np.r_[S, np.arange(0, S[-1], 6.0), borders(c, S, self.own)])
            z = z[np.r_[True, np.diff(z) > 0.004]]
            c = np.stack([np.interp(z, S, c[:, 0]), np.interp(z, S, c[:, 1])], 1)
            for i, j in spans(self.within((c[1:] + c[:-1]) / 2)):
                k = np.arange(i, j + 1)
                out["paths"].append((w["id"], z[k], c[k], level(c[k]), walks.path_width(t), t.get("highway") == "steps"))
        return out


TILES = (59, 57, 68, 69)  # level 7 tiles wholly inside the half-metre survey: columns 59 to 67, rows 57 to 68


def blocks():
    x0, y0, x1, y1 = TILES
    return [(x, y, min(x + 2, x1), min(y + 2, y1)) for y in range(y0, y1, 2) for x in range(x0, x1, 2)]


def portion(block):
    return source.WORK / "parts" / ("_".join(map(str, block)) + ".pkl")


def portions(fresh=False):
    """Works out what concerns the whole core and gives every block its part, so that workers need little memory."""
    S = Shared(fresh)
    portion((0,)).parent.mkdir(parents=True, exist_ok=True)
    for b in blocks():
        c = Core(S, tuple(v * 640.0 - 40960.0 for v in b))
        c.edges = c.E
        c.kerbs = {e["key"]: S.kerbs[e["key"]] for e in c.E.values() if e["key"] in S.kerbs}
        c.control = S.control.cut(c.E, c.nodes)
        c.rails = S.rails.cut(c.box)
        L = trolley.lines(S.rails)
        c.supports = [x for x in S.supports if c.mine(trolley.place(L[x["line"]], x["s"])[0])]
        c.lift = Lift(c.E)
        portion(b).write_bytes(pickle.dumps(c, protocol=4))
    print("prepared", len(blocks()), "blocks", flush=True)


def run(block):
    """One block of tiles; runs in a worker process of its own."""
    c = pickle.loads(portion(block).read_bytes())
    c.plan()
    if not len(c.u):
        return block, {}, {}
    c.levels()
    T = c.tiles()
    return block, {k: t.write() for k, t in T.items() if not t.empty()}, c.traffic()
