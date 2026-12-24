"""Downtown in full detail: every street, walk, lot and path as clean polygons with measured heights."""
import numpy as np
import shapely

from common import tile_bounds, tiles_covering

from . import graph, measure, planar, sections, source, tone, walks
from .graph import CLASSES, metres
from .heights import Heights
from .pack import Tile, thin
from .paint import ARROW, LID, RXR, WORD, Paint
from .sections import arc, at, normals
from .source import CORE

LEVEL = 7  # 640 m tiles
STEP = 0.0125
ASPHALT, CONCRETE, WALK, BRICK, PAVERS, COBBLE, GRAVEL, VERGE, APRON, KERB, GUTTER, STRUCTURE, STEEL, BALLAST, RAIL, DIRT, PLANKS = range(17)
KERB_L, KERB_R, DECK, MINOR, WALK_L, WALK_R, MAJOR = (1 << i for i in range(7))
SURFACES = {
    "asphalt": ASPHALT, "chipseal": ASPHALT, "concrete": CONCRETE, "concrete:plates": CONCRETE, "concrete:lanes": CONCRETE, "paved": None, "paving_stones": PAVERS, "bricks": BRICK, "brick": BRICK, "sett": COBBLE,
    "cobblestone": COBBLE, "unhewn_cobblestone": COBBLE, "gravel": GRAVEL, "fine_gravel": GRAVEL, "compacted": GRAVEL, "pebblestone": GRAVEL, "unpaved": GRAVEL, "ground": DIRT, "dirt": DIRT, "earth": DIRT, "grass": DIRT, "wood": PLANKS, "metal": STEEL,
}


def surface(t, default):
    s = SURFACES.get(t.get("surface"), default)
    return default if s is None else s


def prepare(box, fresh=False):
    """Graph and cross sections of the core; the measurement comes from the cache of `measure`."""
    osm = source.load(CORE)
    grown = (box[0] - 200, box[1] - 200, box[2] + 200, box[3] + 200)

    def make():
        e, n = graph.build(osm, grown)
        graph.curves(e, n)
        return e, n

    edges, nodes = source.stage("core_graph", make, fresh)
    kerbs = source.stage("core_kerbs", lambda: measure.measure(edges, nodes, box, fresh=fresh), fresh)
    widths = sections.table(edges, kerbs)
    sections.assign(edges, kerbs, widths)
    sections.limit_medians(edges)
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


class Core:
    def __init__(self, box=CORE, clip=None, fresh=False):
        self.box = box
        self.osm, self.edges, self.nodes, self.kerbs = prepare(CORE, fresh)
        if clip is not None:
            g = shapely.box(*clip)
            keep = {e["id"] for e in self.edges if g.intersects(shapely.LineString(e["p"]))}
            self.nodes = {k: [x for x in v if x[0] in keep] for k, v in self.nodes.items()}
            self.nodes = {k: v for k, v in self.nodes.items() if v}
            self.box = clip
        else:
            keep = {e["id"] for e in self.edges}
        self.E = {i: self.edges[i] for i in keep}
        b = source.buildings(CORE)
        g = shapely.box(*self.box)
        self.houses = np.array([shapely.make_valid(x[3]) for x in b if x[1] != "gone" and x[2] not in ("roof", "carport") and g.intersects(x[3])], dtype=object)

    def plan(self):
        """Layers in order of precedence: pavement, walks, verges, lots and drives, paths, islands."""
        E, box = self.E, self.box
        points = [p for p in self.osm["points"] if p["tags"].get("highway") in ("turning_circle", "turning_loop")]
        discs = [shapely.buffer(p["g"], metres(p["tags"].get("diameter")) or 9.5, quad_segs=10) for p in points if shapely.box(*box).contains(p["g"])]
        flat, bays = lots(self.osm, box)
        isl = [shapely.make_valid(a["g"]) for a in self.osm["areas"] if a["tags"].get("area:highway") == "traffic_island" and shapely.box(*box).contains(a["g"])]
        u, use = planar.pavement(E, self.nodes, [*discs, *map(shapely.make_valid, bays)], islands=isl)
        self.u, self.use = u, use
        self.pieces, self.junctions = planar.split(E, use, u)
        U = shapely.union_all(u)
        houses = shapely.union_all(shapely.buffer(self.houses, 0.02, quad_segs=1, join_style="mitre")) if len(self.houses) else shapely.Polygon()
        minor = {i: planar.ribbon(e) for i, e in E.items() if e["level"] == 0 and CLASSES[e["cls"]][1] < 2 and e["tags"].get("tunnel") != "building_passage"}
        inside = shapely.area(shapely.intersection(np.array(list(minor.values()), dtype=object), houses)) / np.maximum(shapely.area(list(minor.values())), 1e-6)
        minor = {i: g for (i, g), f in zip(minor.items(), inside) if f < 0.5}
        throat = planar.corners(E, self.nodes, {**use, **minor})
        lot = shapely.union_all(np.array([shapely.make_valid(g) for g in flat], dtype=object)) if flat else shapely.Polygon()
        aisles = shapely.union_all(np.array([minor[i] for i in minor if E[i]["cls"] == "parking_aisle"], dtype=object)) if minor else shapely.Polygon()
        loose = shapely.difference(aisles, shapely.buffer(lot, 1))
        if not loose.is_empty:  # car parks mapped only by their aisles: stalls reach 5.5 m to both sides
            reach = shapely.buffer(shapely.buffer(loose, 5.4, cap_style="flat", join_style="mitre", quad_segs=1), 0)
            lot = shapely.union(lot, shapely.buffer(shapely.buffer(reach, 2.5, join_style="mitre"), -2.5, join_style="mitre"))
        drives = shapely.union_all(np.array([*minor.values(), *throat], dtype=object))
        side = walks.Side(self.osm, self.edges, self.pieces, self.kerbs, box, self.houses, [shapely.buffer(g, 0.25) for g in minor.values()])
        w, v, self.rings = walks.strips(side, u)
        self.side = side
        solid = shapely.union(U, houses)
        W = shapely.union_all(w, grid_size=0.001)
        extra = [shapely.buffer(x["g"], 0.85, cap_style="flat", quad_segs=4) for x in side.walk if shapely.box(*box).intersects(x["g"])]
        W = shapely.union(W, shapely.union_all(np.array(extra, dtype=object)))
        W = shapely.difference(shapely.buffer(shapely.buffer(W, 0.4, quad_segs=2), -0.4, quad_segs=2), solid)
        V = shapely.difference(shapely.difference(shapely.union_all(v, grid_size=0.001), shapely.union(solid, W)), drives)
        V = shapely.buffer(shapely.buffer(V, -0.12, join_style="mitre"), 0.12, join_style="mitre")
        A = shapely.difference(shapely.union(drives, lot), shapely.union_all(np.array([solid, W, V], dtype=object)))
        A = shapely.buffer(shapely.buffer(A, -0.15, join_style="mitre"), 0.15, join_style="mitre")
        A = shapely.difference(A, shapely.union_all(np.array([solid, W, V], dtype=object)))
        taken = shapely.union_all(np.array([solid, W, V, A], dtype=object))
        paths = {}
        for x in side.paths:
            t = x["tags"]
            if not shapely.box(*box).intersects(x["g"]) or t.get("highway") == "steps":
                continue
            m = surface(t, WALK if t["highway"] != "path" else DIRT)
            line = graph.smooth(np.asarray(x["g"].coords), tol=0.04)
            paths.setdefault(m, []).append(shapely.buffer(shapely.LineString(line), walks.path_width(t) / 2, cap_style="flat", quad_segs=4))
        P = {}
        for m, g in paths.items():
            P[m] = shapely.difference(shapely.buffer(shapely.buffer(shapely.union_all(np.array(g, dtype=object)), 0.5, quad_segs=3), -0.5, quad_segs=3), taken)
            taken = shapely.union(taken, P[m])
        plazas = {}
        for a in self.osm["areas"]:
            t = a["tags"]
            if t.get("highway") == "pedestrian" and shapely.box(*box).intersects(a["g"]):
                plazas.setdefault(surface(t, PAVERS), []).append(shapely.make_valid(a["g"]))
        for m, g in plazas.items():
            q = shapely.difference(shapely.union_all(np.array(g, dtype=object)), taken)
            P[m] = shapely.union(P[m], q) if m in P else q
            taken = shapely.union(taken, q)
        # what is left inside small holes of the pavement: medians, splitter islands, the middle of roundabouts
        isles = []
        for p in u:
            for h in p.interiors:
                g = shapely.Polygon(h)
                if g.area < 2600 and not shapely.intersects(g, shapely.buffer(houses, -0.5)):
                    isles.append(shapely.difference(g, taken))
        self.layers = dict(walk=W, verge=V, lot=A, isle=shapely.union_all(np.array(isles, dtype=object)) if isles else shapely.Polygon(), paths=P)
        self.all = shapely.union_all(np.array([shapely.difference(taken, houses), U, self.layers["isle"]], dtype=object))
        self.houses_all = houses
        return self

    def levels(self):
        """Height of any point: pavement inside, kerb tops at the rim, ground further out."""
        self.H = Heights(list(self.u), list(self.houses))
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
        self.rim_line = shapely.STRtree(np.array([shapely.LineString(f["c"]) for f in self.rings], dtype=object))
        return self

    def outside(self, p):
        """Height of walks, lots and verges: continuous with the kerb, then drifting to the ground."""
        g = self.H.beside(p)
        d, k = self.rim.query(p, k=3, distance_upper_bound=12)
        m = np.isfinite(d[:, 0])
        k = np.where(np.isfinite(d), k, k[:, :1])
        k[~m] = 0
        w = np.where(np.isfinite(d), 1 / (d + 0.05) ** 2, 0) + 1e-12
        w /= w.sum(1, keepdims=True)
        full = (self.rim_full[k] * w).sum(1)
        edge = (self.rim_top[k] * w).sum(1)
        (i, _), dist = self.rim_line.query_nearest(shapely.points(p), return_distance=True, all_matches=False, max_distance=12)
        r = np.full(len(p), 99.0)
        r[i] = dist
        lo, hi = full - 0.03 - 0.10 * r, full + 0.03 + 0.14 * r
        out = np.where(m & (r < 9), np.clip(g, lo, hi), g)
        return np.where(r < 0.13, edge, out)

    def tiles(self):
        T = {}

        def tile(p):
            k = tuple(np.floor((np.asarray(p) + 40960) / 640).astype(int))
            if k not in T:
                T[k] = Tile(tile_bounds(LEVEL, *k), STEP)
            return T[k]

        self.paint = Paint(self)
        self.paint.bikes()
        self.paint.lids()
        self.streets(tile)
        self.areas(tile)
        self.rims(tile)
        self.marks(tile)
        return T

    def marks(self, tile):
        for kind, p, width, param in self.paint.marks:
            q = shapely.get_coordinates(shapely.segmentize(shapely.LineString(p), 2.6)) if kind not in (ARROW, WORD, LID, RXR) else p
            h = self.H.pavement(q)
            k = thin(np.column_stack([q, h]), np.array([0.03, 0.03, 0.012])) if len(q) > 2 else np.arange(len(q))
            T = tile(q[k].mean(0))
            T.add(mark_n=len(k), mark_kind=kind, mark_width=min(255, round(width / 0.05)), mark_param=param)
            T.xy("mark", q[k], h[k])

    def streets(self, tile):
        """Plain street pieces, cut into tiles, as thinned stations."""
        pic = tone.Picture()
        jobs = []
        for i, (a, b) in self.pieces.items():
            e = self.E[i]
            n = max(1, int(np.ceil((b - a) / 160)))
            cuts = np.linspace(a, b, n + 1)
            for end, z in ((0, self.paint.solid.get((i, 0))), (1, self.paint.solid.get((i, 1)))):
                if z:  # lane lines change from broken to solid here
                    z = z if end == 0 else arc(e["p"])[-1] - z
                    if a + 4 < z < b - 4:
                        cuts = np.sort(np.r_[cuts[np.abs(cuts - z) > 4], z])
            for c, d in zip(cuts, cuts[1:]):
                jobs.append((i, c, d))
        # colour: samples across the lanes of every piece
        pts, grp = [], []
        for j, (i, a, b) in enumerate(jobs):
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
        col, green = tone.typical(rgb, nd, np.concatenate(grp), len(jobs))
        usual = np.nanmedian(col, 0)
        lum = col @ np.array([0.2126, 0.7152, 0.0722])
        hidden = ~np.isfinite(lum) | (green > 0.02) | (lum < 0.45 * usual.mean())
        col[hidden] = usual
        self.usual = usual
        self.tone_at = {}
        for j, (i, a, b) in enumerate(jobs):
            e = self.E[i]
            c = tone.code(col[j])
            self.tone_at.setdefault(i, []).append(col[j])
            t = np.unique(np.r_[np.arange(a, b, 2.5), b, [x for x in np.r_[arc(e["p"]), e["L"][:, 0], e["R"][:, 0]] if a < x < b]])
            t = t[np.r_[True, np.diff(t) > 0.05]]
            t[-1] = b
            S, nn = arc(e["p"]), normals(e["p"])
            q = np.stack([np.interp(t, S, e["p"][:, 0]), np.interp(t, S, e["p"][:, 1])], 1)
            m = np.stack([np.interp(t, S, nn[:, 0]), np.interp(t, S, nn[:, 1])], 1)
            L, R = at(e["L"], t), at(e["R"], t)
            h = self.H.pavement(q)
            hl, hr = self.H.pavement(q - m * np.maximum(L - 0.3, 0)[:, None]), self.H.pavement(q + m * np.maximum(R - 0.3, 0)[:, None])
            dl, dr = np.clip(hl - h, -1.2, 1.2), np.clip(hr - h, -1.2, 1.2)
            k = thin(np.column_stack([q, h, L, R, dl, dr, t]), np.array([0.03, 0.03, 0.02, 0.05, 0.05, 0.03, 0.03, 1e9]))
            T = tile(q[k].mean(0))
            lanes = e["lanes"]
            drive = [x for x, l in enumerate(lanes) if l["kind"] in ("drive", "both")]
            bnd = e["fit"]["b"]
            two = len(drive) == 1 and lanes[drive[0]]["dir"] == 0
            line = self.paint.lines(e, a, b)
            T.add(piece_n=len(k), piece_surface=surface(e["tags"], ASPHALT), piece_flags=MAJOR if CLASSES[e["cls"]][1] >= 5 else 0, piece_r=c[0], piece_g=c[1], piece_b=c[2],
                  piece_lane0=round(bnd[drive[0]] * 100) + 32768, piece_laneWidth=min(255, round((bnd[drive[-1] + 1] - bnd[drive[0]]) / (2 if two else len(drive)) / 0.02)), piece_laneCount=2 if two else len(drive), piece_lines=len(line),
                  piece_from=np.arctan2(m[0, 1], m[0, 0]) % (2 * np.pi) / (2 * np.pi) * 65535, piece_to=np.arctan2(m[-1, 1], m[-1, 0]) % (2 * np.pi) / (2 * np.pi) * 65535)
            T.xy("station", q[k], h[k])
            T.add(station_left=L[k] * 100, station_right=R[k] * 100, station_dl=dl[k] * 100 + 128, station_dr=dr[k] * 100 + 128)
            for ty, v in line:
                v = np.round(v * 100) + 32768
                T.add(line_kind=ty, line_a=v[0], line_m=v[1], line_b=v[2])

    def areas(self, tile):
        """Junctions, walks, verges, lots, paths and islands, cut small enough to follow the ground."""
        near = shapely.STRtree(np.array([shapely.LineString(self.E[i]["p"]) for i in self.pieces], dtype=object))
        ids = list(self.pieces)
        sets = [(self.junctions, ASPHALT, 10.0, 0, "road"), (planar.clean(self.layers["walk"], 0.15), WALK, 14.0, MINOR, "walk"), (planar.clean(self.layers["verge"], 0.3), VERGE, 14.0, MINOR, "green"),
                (planar.clean(self.layers["lot"], 0.4), ASPHALT, 16.0, MINOR, "lot"), (planar.clean(self.layers["isle"], 0.3), VERGE, 16.0, MINOR, "isle")]
        sets += [(planar.clean(g, 0.3), m, 14.0, MINOR, "path") for m, g in self.layers["paths"].items()]
        pic = tone.Picture()
        for polys, mat, size, flags, what in sets:
            if not len(polys):
                continue
            polys = shapely.simplify(polys, 0.025 if what != "road" else 0.0)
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
        T = tile(p.mean(0))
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
            tr, who = near, [surface(self.E[i]["tags"], ASPHALT) for i in ids]
        else:
            ways = [x for x in (self.side.walk if what == "walk" else self.side.paths)]
            tr, who = shapely.STRtree(np.array([x["g"] for x in ways], dtype=object)), [surface(x["tags"], WALK) for x in ways]
        if not len(who):
            return kind
        (i, j), d = tr.query_nearest(c, return_distance=True, all_matches=False)
        kind = kind.copy()
        who = np.array(who)
        ok = d < (14 if what == "road" else 6)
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
            s = np.unique(np.r_[S, t, L])
            s = s[np.r_[True, np.diff(s) > 0.02]]
            q = np.stack([np.interp(s, S, c[:, 0]), np.interp(s, S, c[:, 1])], 1)
            h = np.interp(s, x, wrap(f["h"]))
            rise = np.interp(s, x, wrap(f["rise"]))
            up = np.interp(s, x, wrap(f["raised"].astype(float))) > 0.5
            cut = np.flatnonzero(np.diff(up.astype(int))) + 1
            for part in np.split(np.arange(len(s)), cut):
                if len(part) < 3 or not up[part[0]]:
                    continue
                k = part[thin(np.column_stack([q[part], h[part], rise[part]]), np.array([0.02, 0.02, 0.02, 0.012]))]
                # pieces of at most 60 stations, each in its own tile
                for a in range(0, len(k) - 1, 40):
                    m = k[a:a + 41]
                    T = tile(q[m].mean(0))
                    T.add(kerb_n=len(m), kerb_flags=1, kerb_rise=np.clip(rise[m], 0, 0.5) * 100)
                    T.xy("kerb", q[m], h[m])
        for p in planar.polygons(self.all):
            if p.area < 3:
                continue
            p = shapely.geometry.polygon.orient(shapely.simplify(p, 0.03), 1.0)
            for r in [p.exterior, *p.interiors]:
                c = np.asarray(shapely.segmentize(r, 7.0).coords)[:, :2]
                if len(c) < 4 or arc(c)[-1] < 5:
                    continue
                n = normals(np.vstack([c[-2:-1], c, c[1:2]]))[1:-1]
                h = self.outside(c)
                g = self.H.ground(c + n * 0.8)
                drop = np.clip(h - g + 0.22, 0.05, 3.5)
                wall = shapely.dwithin(self.houses_all, shapely.points(c + n * 0.4), 0.05)
                k = np.arange(len(c))
                runs = np.split(k, np.flatnonzero(np.diff(wall.astype(int))) + 1)
                for part in runs:
                    if wall[part[0]]:
                        continue
                    part = np.r_[max(part[0] - 1, 0), part, min(part[-1] + 1, len(c) - 1)]
                    part = np.unique(part)
                    for a in range(0, len(part) - 1, 40):
                        m = part[a:a + 41]
                        if len(m) < 2:
                            continue
                        T = tile(c[m].mean(0))
                        T.add(apron_n=len(m), apron_drop=(drop[m] + 1) / 0.02)
                        T.xy("apron", c[m], h[m])
