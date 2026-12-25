"""The whole city, coarser: streets, junctions, ramps and tracks as flat strips for the view from afar.

The same tiles serve people who land somewhere outside downtown: flags tell which streets have kerbs and
walks, and the browser builds those once somebody is near. Widths come from the medians measured
downtown, heights from the 4 m ground, colours from the 1.2 m picture.
"""
import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d

from common import GAUGE_ZERO, tile_bounds
from rail_level import flush

from . import changes, decks, earthworks, graph, planar, rail, sections, source, tone
from .control import Control
from .core import APRON, ASPHALT, BALLAST, CONCRETE, DECK, KERB_L, KERB_R, MAJOR, MINOR, WALK_L, WALK_R, Core, Void, grid_cut, lots, middle
from .graph import CLASSES, metres
from .heights import CityHeights, Lift, stations, surveyed, unveil
from .pack import Tile, thin
from .paint import PAD, Paint, point
from .sections import OLD, arc, at, normals

LEVEL = 5  # 2560 m tiles
STEP = 0.0425
INNER = ((-9600.0, -14000.0, 14000.0, 8000.0), (-1000.0, -20500.0, 5600.0, -14000.0))  # all streets inside, only the main roads outside; the second box is the country around Colossus 2
CUT = 48.0  # also in src/workers/roads.decode.ts


def inner(x, y):
    return any(a < x < c and b < y < d for a, b, c, d in INNER)


def trail(t):
    """Greenways and other paths made for bicycles or known by name."""
    h = t.get("highway")
    if t.get("footway") in ("sidewalk", "crossing") or "crossing" in (t.get("cycleway"), t.get("path")) or t.get("access") in ("private", "no"):
        return False
    return h == "cycleway" or h in ("path", "footway") and (t.get("bicycle") in ("yes", "designated") or t.get("name") is not None)


ELSEWHERE = {1537700644}  # the Memphis Flyway: the map has it 15 m off, pipeline/models/parks draws it where it stands


def wanted(w):
    if w["id"] in ELSEWHERE:
        return False
    t = w["tags"]
    h = t.get("highway")
    if h in source.MAINS or trail(t):
        return True
    c = shapely.centroid(w["g"])
    if not inner(c.x, c.y):
        return False
    # drives and aisles stay with the picture, which shows them as well from above
    return h in ("residential", "unclassified", "living_street", "pedestrian", "busway") or h == "service" and (t.get("service") in ("alley", "bus") or "name" in t) and w["g"].length > 45


class Quiet(Paint):
    """Marks outside downtown follow the map alone."""

    def __init__(self, core):
        super().__init__(core, picture=False)

    def look(self, g):
        return 0.0, 0.0


class Wide(Core):
    SPACE = 7.0
    TOL = np.array([0.14, 0.14, 0.09, 0.25, 0.25, 0.14, 0.14, 1e9])
    LONG = 150.0
    RUN = 200.0
    BEHIND = (7.5, 10.0)
    PICTURE = False

    def __init__(self, block, widths, own, dens):
        i, j = block
        self.own = self.box = (source.CITY[0] + i * source.BLOCK, source.CITY[1] + j * source.BLOCK, source.CITY[0] + (i + 1) * source.BLOCK, source.CITY[1] + (j + 1) * source.BLOCK)
        g = self.grown = (self.box[0] - 450, self.box[1] - 450, self.box[2] + 450, self.box[3] + 450)
        self.osm = source.block(i, j)
        self.sidewalks = [w["g"] for w in self.osm["roads"] if w["tags"].get("footway") == "sidewalk"]
        crossings = [w for w in self.osm["roads"] if "crossing" in (w["tags"].get("footway"), w["tags"].get("cycleway"), w["tags"].get("path"))]
        self.osm["roads"] = [dict(w, tags={**w["tags"], "highway": "trail"}) if trail(w["tags"]) else w for w in self.osm["roads"] if wanted(w)]
        edges, self.nodes = graph.build(self.osm, g)
        self.osm["roads"] += crossings
        graph.curves(edges, self.nodes)
        decks.trim(edges, own)
        sections.assign(edges, {}, widths)
        sections.limit_medians(edges)
        changes.dress(edges)
        sections.even(edges)
        sections.join(edges)
        self.edges = edges
        self.E = {e["id"]: e for e in edges if e["level"] is not None}
        graph.phases(edges)
        self.nodes = {k: [x for x in v if x[0] in self.E] for k, v in self.nodes.items()}
        self.nodes = {k: v for k, v in self.nodes.items() if v}
        self.dens = dens
        self.rails = rail.city()
        stations(self.E, self.nodes, surveyed(), survey(), self.rails)
        unveil(self.E)
        self.H = CityHeights(Lift(self.E))
        self.control = Control(self.osm, self.E, self.nodes)

    def plan(self):
        E = self.E
        sections.steady(E)
        sections.meet(E)
        points = [p for p in self.osm["points"] if p["tags"].get("highway") in ("turning_circle", "turning_loop")]
        discs = [shapely.buffer(p["g"], metres(p["tags"].get("diameter")) or 9.5, quad_segs=5) for p in points]
        self.u, self.use = planar.pavement(E, self.nodes, discs)
        if not len(self.u):
            self.pieces, self.junctions, self.rings = {}, np.zeros(0, dtype=object), []
            return self
        self.pieces, self.junctions = planar.split(E, self.use, self.u)
        self.rings = []
        # drives, alleys and aisles: strips that begin where they leave the street
        U = shapely.union_all(self.u)
        ids = [i for i, e in E.items() if e["level"] == 0 and CLASSES[e["cls"]][1] < 2 and e["tags"].get("tunnel") != "building_passage"]
        if ids:
            lines = np.array([shapely.LineString(E[i]["p"]) for i in ids], dtype=object)
            rest = shapely.difference(lines, U)
            for i, l, r in zip(ids, lines, rest):
                parts = [q for q in shapely.get_parts(r) if q.length > 6]
                if not parts:
                    continue
                q = max(parts, key=lambda x: x.length)
                a, b = (float(shapely.line_locate_point(l, shapely.Point(q.coords[k]))) for k in (0, -1))
                if b - a > 5:
                    self.pieces[i] = (max(0.0, a - 0.4), min(l.length, b + 0.4))
        if self.sidewalks:
            self.walks = shapely.STRtree(np.array(self.sidewalks, dtype=object))
        return self

    def levels(self):
        return self

    def outside(self, p):
        return self.H.ground(p)

    def calm(self, t, *v):
        """The 4 m ground knows the grade of a street, not every dip. The ends stay, junctions meet them there."""
        if t[-1] - t[0] < 12:
            return v
        u = np.linspace(t[0], t[-1], max(8, int((t[-1] - t[0]) / 3) + 1))
        step = u[1] - u[0]
        f = np.clip(np.minimum(t - t[0], t[-1] - t) / min(14.0, (t[-1] - t[0]) / 2), 0, 1)
        f = f * f * (3 - 2 * f)
        out = []
        for x in v:
            s = np.interp(t, u, gaussian_filter1d(np.interp(u, t, x), 7.0 / step, mode="nearest"))
            out.append(x + (s - x) * f)
        return [out[0], *(np.round(x / 0.05) * 0.05 for x in out[1:])]

    def flags(self, e, a, b):
        r = CLASSES[e["cls"]][1]
        if r < 2:
            return MINOR
        f = MAJOR if r >= 5 else 0
        fast = e["cls"] in ("motorway", "motorway_link", "trunk_link")
        t = np.linspace(a, b, 7)[1:-1]
        S, nn = arc(e["p"]), normals(e["p"])
        q = np.stack([np.interp(t, S, e["p"][:, 0]), np.interp(t, S, e["p"][:, 1])], 1)
        m = np.stack([np.interp(t, S, nn[:, 0]), np.interp(t, S, nn[:, 1])], 1)
        c = q[len(q) // 2]
        i, k = int((c[1] - source.CITY[1]) // 100), int((c[0] - source.CITY[0]) // 100)
        d = self.dens[min(max(i, 0), self.dens.shape[0] - 1), min(max(k, 0), self.dens.shape[1] - 1)]
        if fast:
            return f
        tag = e["tags"].get("sidewalk") or e["tags"].get("sidewalk:both")
        for side, sg, kerb, walk in (("L", -1, KERB_L, WALK_L), ("R", 1, KERB_R, WALK_R)):
            word = "left" if side == "L" else "right"
            has = tag in ("both", "yes", word) or e["tags"].get("sidewalk:" + word) in ("yes", "separate")
            if not has and self.sidewalks and tag not in ("no", "none"):
                x = q + m * (sg * (at(e[side], t) + 2.4))[:, None]
                _, dist = self.walks.query_nearest(shapely.points(x), return_distance=True, all_matches=False)
                has = (dist < 4.2).sum() >= 3 if len(dist) == len(x) else False
            if not has and tag is None and d > 7 and OLD.contains(shapely.Point(c)):
                has = True
            twin = e["oneway"] and side == "L" and r >= 5  # the median of a parkway has a kerb and no walk
            if has and not twin:
                f |= walk
            if has or d > 2.5 or twin and d > 1:
                f |= kerb
        return f

    def tiles(self):
        T, void = {}, Void()

        def tile(p):
            if not self.mine(p):
                return void
            k = tuple(np.floor((np.asarray(p) + 40960) / 2560).astype(int))
            if k not in T:
                T[k] = Tile(tile_bounds(LEVEL, *k), STEP)
            return T[k]

        if len(self.u):
            self.paint = Quiet(self)
            self.paint.merges()
            self.streets(tile)
            self.junction_areas(tile)
            self.car_parks(tile)
            self.barriers(tile)
            self.walls(tile)
            self.tracks(tile)
            self.marks(tile)
        return T

    def tracks(self, tile):
        """All tracks of the block. Those set into streets lie flush with the paving."""
        streets = shapely.union_all(np.asarray(self.u, dtype=object))
        for kind, p, h, i, _, _ in self.rails.segments(streets, self.own, 150):
            n = normals(p)
            side = np.zeros(len(p))
            tram = rail.kind(self.rails.edges[i]["tags"]) == rail.TRAM
            if kind == rail.STREET and np.median(h - self.H.pavement(p)) > 2:
                kind = rail.BRIDGE  # the survey saw the street below
            if kind == rail.STREET:
                h, side = flush(h, self.H.pavement(p)) if tram else self.H.pavement(p), (self.H.pavement(p + n * 1.5) - self.H.pavement(p - n * 1.5)) / 3
                if not tram:
                    kind = 5
            k = thin(np.column_stack([p, h, side]), np.array([0.05, 0.05, 0.04, 0.05]))
            T = tile((p[0] + p[-1]) / 2)
            T.add(track_n=len(k), track_kind=kind, track_tilt=np.clip(side[k] * 200 + 128, 0, 255))
            T.xy("track", p[k], h[k])

    def marks(self, tile):
        self.paint.marks = [m for m in self.paint.marks if m[0] != PAD and self.mine(np.mean(m[1], 0))]
        super().marks(tile)

    def junction_areas(self, tile):
        """What the plain strips leave of the pavement. Corners shared with the strips are kept to the centimetre."""
        ends = []
        for i, (a, b) in self.pieces.items():
            if i in self.use:
                _, _, _, l, r = planar.outline(self.E[i], a, b)
                ends += [l[0], l[-1], r[0], r[-1]]
        from scipy.spatial import cKDTree

        tree = cKDTree(np.array(ends))
        whole, _ = grid_cut(self.junctions, CUT, self.box)
        c = shapely.get_coordinates(shapely.centroid(whole))
        whole = whole[[self.mine(p) for p in c]] if len(whole) else whole
        if not len(whole):
            return
        near = shapely.STRtree(np.array([shapely.LineString(self.E[i]["p"]) for i in self.pieces], dtype=object))
        ids = list(self.pieces)
        q, t = near.query(shapely.buffer(whole, 0.5), predicate="intersects")
        best = {}
        for a, b in zip(q, t):
            r = CLASSES[self.E[ids[b]]["cls"]][1]
            if r > best.get(a, (-1,))[0]:
                best[a] = (r, ids[b])
        x, y = (self.box[0] + self.box[2]) / 2, (self.box[1] + self.box[3]) / 2
        loose = 0.15 if inner(x, y) else 0.35
        for k, g in enumerate(whole):
            r, i = best.get(k, (0, None))
            col = np.mean(self.tone_at[i], 0) if i in self.tone_at else self.usual
            e = self.E.get(i)
            kerb = self.flags(e, 0, sections.length(e["p"])) & (KERB_L | KERB_R) if e else 0
            g = shapely.geometry.polygon.orient(g, 1.0)
            rings = []
            for ring in [g.exterior, *g.interiors]:
                p = np.asarray(ring.coords)[:-1, :2]
                fixed = tree.query(p)[0] < 0.03
                fixed |= (np.abs(p / CUT - np.round(p / CUT)) < 1e-4).any(1)
                if not fixed.any():
                    fixed[0] = True
                s = int(np.flatnonzero(fixed)[0])
                p, fixed = np.roll(p, -s, 0), np.roll(fixed, -s)
                p, fixed = np.vstack([p, p[:1]]), np.r_[fixed, True]
                at_ = np.flatnonzero(fixed)
                keep = np.concatenate([a + thin(p[a:b + 1], np.array([loose, loose]))[:-1] for a, b in zip(at_, at_[1:])])
                if len(keep) >= 3:
                    rings.append(p[keep])
            if not rings:
                continue
            p = np.vstack(rings)
            c = tone.code(col)
            T = tile(middle(p))
            T.add(poly_rings=len(rings), poly_surface=self.made(e, col) if e else ASPHALT, poly_r=c[0], poly_g=c[1], poly_b=c[2], poly_angle=0, poly_flags=(MAJOR if r >= 5 else 0) | kerb, ring_n=[len(x) for x in rings])
            T.xy("vertex", p, self.H.pavement(p))

    def car_parks(self, tile):
        flat, _ = lots(self.osm, self.box)
        flat = [g for g in flat if g.area > 1200 and self.mine(shapely.centroid(g).coords[0])]
        if not flat:
            return
        U = shapely.union_all(self.u)
        shapely.prepare(U)
        g = shapely.simplify(shapely.difference(np.array([shapely.make_valid(x) for x in flat], dtype=object), U), 0.5)
        cells, w = grid_cut(planar.clean(g, 60), CUT, self.box)
        if not len(cells):
            return
        pts, grp = self.scatter(cells, 4.0)
        rgb, nd = tone.Picture(False).albedo(pts)
        col, green = tone.typical(rgb, nd, grp, len(cells))
        bad = ~np.isfinite(col).all(1) | (green > 0.05)
        col[bad] = self.usual
        for g, c in zip(cells, col):
            g = shapely.geometry.polygon.orient(g, 1.0)
            rings = [np.asarray(r.coords)[:-1, :2] for r in [g.exterior, *g.interiors]]
            if len(rings) > 200:
                continue
            p = np.vstack(rings)
            k = tone.code(c)
            T = tile(middle(p))
            T.add(poly_rings=len(rings), poly_surface=ASPHALT, poly_r=k[0], poly_g=k[1], poly_b=k[2], poly_angle=0, poly_flags=MINOR, ring_n=[len(r) for r in rings])
            T.xy("vertex", p, self.H.ground(p) - 0.02)


def survey():
    """Height of bridge decks: half a metre fine downtown, 2 m fine where the city-wide survey is ready."""
    fine = source.Raster("lidar/r0_deck_050.tif", keep=30)
    wide = None
    if (source.RAW / "lidar/r1_dsm_2m.tif").exists() and (source.RAW / "lidar/r1_class_2m.tif").exists():
        wide = source.Raster("lidar/r1_dsm_2m.tif", keep=30), source.Raster("lidar/r1_class_2m.tif", keep=30)

    def f(p):
        h = fine(p[:, 0], p[:, 1], nearest=True)
        if wide:
            z, c = wide[0](p[:, 0], p[:, 1], nearest=True), wide[1](p[:, 0], p[:, 1], nearest=True)
            h = np.where(np.isfinite(h), h, np.where(c == 17, z, np.nan))
        return earthworks.raised(p, h - GAUGE_ZERO)

    return f


def prepare():
    """Widths by class as measured downtown, polygons of the river bridges, density of houses; and the tables cut into blocks."""
    source.blocks()
    rail.city()
    return source.stage("wide_shared", lambda: (sections.table(source.stage("core_graph", dict)[0], source.stage("core_kerbs", dict)), decks.river_bridges(), source.density()))


def blocks():
    n = lambda k: round((source.CITY[k + 2] - source.CITY[k]) / source.BLOCK)
    return [(i, j) for j in range(n(1)) for i in range(n(0))]


def run(block):
    """One block: the finished tiles of streets and of decks. Runs in a worker process of its own."""
    shared = prepare()
    if not any(wanted(x) for x in source.block(*block)["roads"]):
        return block, {}, {}
    w = Wide(block, *shared)
    if not w.E:
        return block, {}, {}
    w.plan()
    pack = lambda T: {k: t.write() for k, t in T.items() if not t.empty()}
    return block, pack(w.tiles()), pack(raised(w))


def raised(w):
    """Ramps and bridges of one block, in tiles of their own."""
    E = w.E
    up = [i for i, e in E.items() if e["level"] > 0]
    T, void = {}, Void()
    if not up:
        return T
    below = [shapely.buffer(shapely.LineString(e["p"]), sum(x["width"] for x in e["lanes"]) / 2 + 0.6, cap_style="flat") for e in E.values() if e["level"] == 0]
    tracks = [shapely.buffer(x["g"], 3.2, cap_style="flat") for x in w.osm["rail"] if x["tags"].get("railway") in ("rail", "tram") and not x["tags"].get("bridge")]
    D = decks.Decks(E, w.nodes, w.H.ground, survey(), shapely.union_all(np.array(below + tracks, dtype=object)))
    pic = tone.Picture(False)

    def tile(p):
        if not w.mine(p):
            return void
        k = tuple(np.floor((np.asarray(p) + 40960) / 2560).astype(int))
        if k not in T:
            T[k] = Tile(tile_bounds(LEVEL, *k), STEP)
        return T[k]

    paint = Lines(E, D.pieces)
    grey = np.array([0.30, 0.292, 0.27])
    for i, (a, b) in D.pieces.items():
        e = E[i]
        n = max(1, int(np.ceil((b - a) / 150)))
        cuts = np.linspace(a, b, n + 1)
        for z in planar.breaks(e, a, b):
            cuts = np.sort(np.r_[cuts[(np.abs(cuts - z) > 6) | (cuts == a) | (cuts == b)], z])
        for c, d in zip(cuts, cuts[1:]):
            S, nn = arc(e["p"]), normals(e["p"])
            t = np.unique(np.r_[np.arange(c, d, 3.0), d, [x for x in np.r_[S, e["L"][:, 0], e["R"][:, 0]] if c < x < d]])
            q = np.stack([np.interp(t, S, e["p"][:, 0]), np.interp(t, S, e["p"][:, 1])], 1)
            m = planar.square(e, np.stack([np.interp(t, S, nn[:, 0]), np.interp(t, S, nn[:, 1])], 1), c, d)
            L, R = at(e["L"], t), at(e["R"], t)
            h = np.interp(t, e["dh"][:, 0], e["dh"][:, 1])
            k = thin(np.column_stack([q, h, L, R]), np.array([0.05, 0.05, 0.03, 0.08, 0.08]))
            rgb, nd = pic.albedo(np.vstack([q + m * (R * 0.5)[:, None], q - m * (L * 0.5)[:, None]]))
            col, _ = tone.typical(rgb, nd, np.zeros(len(rgb), int), 1)
            col = col[0] if np.isfinite(col[0]).all() else grey
            col = np.clip(0.5 * col + 0.5 * grey, 0.1, 0.45)
            v = tone.code(col)
            T_ = tile(middle(q[k]))
            lanes = e["lanes"]
            drive = [x for x, l in enumerate(lanes) if l["kind"] in ("drive", "both")]
            bnd = e["fit"]["b"]
            line = paint.lines(e, c, d)
            sl = e["slope"] * 100
            T_.add(piece_n=len(k), piece_surface=CONCRETE, piece_flags=DECK | MAJOR, piece_r=v[0], piece_g=v[1], piece_b=v[2], piece_lane0=round(bnd[drive[0]] * 100) + 32768,
                   piece_laneWidth=min(255, round((bnd[drive[-1] + 1] - bnd[drive[0]]) / len(drive) / 0.02)), piece_laneCount=len(drive), piece_lines=len(line),
                   piece_from=np.arctan2(m[0, 1], m[0, 0]) % (2 * np.pi) / (2 * np.pi) * 65535, piece_to=np.arctan2(m[-1, 1], m[-1, 0]) % (2 * np.pi) / (2 * np.pi) * 65535, piece_phase=planar.phase(e, c))
            T_.xy("station", q[k], h[k])
            T_.add(station_left=L[k] * 100, station_right=R[k] * 100, station_dl=np.clip(-L[k] * sl + 128, 0, 255), station_dr=np.clip(R[k] * sl + 128, 0, 255))
            for ty, x in line:
                x = np.round(x * 100) + 32768
                T_.add(line_kind=ty, line_a=x[0], line_m=x[1], line_b=x[2])
    for ty, q in planar.loose({i: E[i] for i in up}, D.pieces):
        h = D.height(q)
        k = thin(np.column_stack([q, h]), np.array([0.05, 0.05, 0.03]))
        T_ = tile(middle(q[k]))
        T_.add(mark_n=len(k), mark_kind=ty, mark_width=3, mark_param=0)
        T_.xy("mark", q[k], h[k])
    cells, _ = grid_cut(D.polys, 24.0, w.box) if len(D.polys) else ([], None)
    c = tone.code(grey)
    for g in cells:
        g = shapely.geometry.polygon.orient(g, 1.0)
        rings = [np.asarray(r.coords)[:-1, :2] for r in [g.exterior, *g.interiors]]
        p = np.vstack(rings)
        T_ = tile(middle(p))
        T_.add(poly_rings=len(rings), poly_surface=CONCRETE, poly_r=c[0], poly_g=c[1], poly_b=c[2], poly_angle=0, poly_flags=DECK | MAJOR, ring_n=[len(r) for r in rings])
        T_.xy("vertex", p, D.height(p))
    for p, h in D.rims:
        for a in range(0, len(p) - 1, 30):
            q, z = p[a:a + 31], h[a:a + 31]
            if len(q) < 2:
                continue
            T_ = tile(middle(q))
            T_.add(kerb_n=len(q), kerb_flags=2, kerb_rise=np.zeros(len(q)))
            T_.xy("kerb", q, z)
    for e, n, foot, top, half, turn in D.piers:
        T_ = tile((e, n))
        T_.xy("pier", np.array([[e, n]]), np.array([foot]))
        T_.add(pier_top=top, pier_size=min(255, half / 0.1), pier_angle=round(turn / np.pi * 254) % 255)
    return T


class Lines:
    """Lane lines on decks: no junctions there, so nothing turns solid."""

    def __init__(self, E, pieces):
        self.solid = {}

    lines = Paint.lines
