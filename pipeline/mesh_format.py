"""Mesh bundles for everything modelled by hand: landmarks, bridges, vessels, vehicles, trains.

    b = MeshBuilder("towboat")
    b.box((0, 4, 0), (10, 2, 30), color=(230, 230, 225), mat=PAINT)
    b.save(OUT / "models" / "river.bin", [b, other])

Model space: metres, +X east or right, +Y up, -Z north or forward. The reader is
src/workers/meshes.decode.ts and the material is src/render/shaders/solid.frag.glsl.
"""
import functools
import json
import os
import struct
from pathlib import Path

import numpy as np

from common import OUT, RAW, gz

# Open typefaces for signs, unpacked @fontsource packages (OFL or Apache licence). Only letter shapes are published.
FONTS = Path(os.environ.get("MAD_FONTS", RAW.parent / "fonts" / "x"))

# Material ids, see solid.frag.glsl
MATTE, PAINT, METAL, GLASS, LAMP, CARPAINT, RUBBER, WINDOW, PLANTING, BRICK, STONE, CONCRETE, CORRUGATED, LATTICE, MIRROR, CLADDING, WOOD, POOL, SCREEN, TURF, SIGN, STALLS, LIGHTBOX = range(23)

# What switches a glowing surface on
WITH_LAMPS, ALWAYS, WITH_POWER, SHOW, TAIL, BRAKE, HEAD, TURN_LEFT, TURN_RIGHT = range(9)


# Who uses the rooms behind a window, see mad_occupancy.glsl
HOUSE, OFFICE, SHOP, WAREHOUSE, CIVIC, HOTEL, HOSPITAL, CHURCH, FLATS, PARKING, SCHOOL = range(11)
ONE_ROOM = 16  # added to the use of a shop front: one long room behind all its panes instead of shops drawn by lot. SHOP a restaurant, CIVIC a hall with people, else a lobby
MAX_GLAZING = 255


def linear(rgb):
    """sRGB 0..255 to linear 0..1."""
    c = np.asarray(rgb, float) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def glow(kcd):
    """Encodes a luminance in kcd/m2 (0.00001 to 10) in one byte, logarithmically."""
    return 0 if kcd <= 0 else int(np.clip(round((np.log10(kcd) + 5) / 6 * 254) + 1, 1, 255))


class MeshBuilder:
    def __init__(self, name):
        self.name = name
        self.p, self.n, self.c, self.g, self.uv, self.i = [], [], [], [], [], []
        self.count = 0
        self.presets = []
        self.ground = None  # height of the ground under whatever is added next, for street light on walls

    # Windows -------------------------------------------------------------------
    def glazing(self, bay=3.0, storey=3.6, w=1.4, h=1.9, lift=0.0, recess=0.18, mull=(0, 0), bar=0.035, frame=(150, 148, 142),
                glass=(28, 31, 34), mirror=0.0, blinds=0.4, arch=0.0, level=None, cool=None, use=OFFICE, shop=False, deck=False, seed=0.37):
        """Registers a window pattern and returns its number, to pass as `part=` on any wall.

        One window of w x h metres per cell of bay x storey metres, centred `lift` above the middle, set back by `recess`.
        mull: spacing of upright and level bars (0 none). mirror: 0 clear to 1 coated glass. level: brightness of a lit
        pane in kcd/m2. The wall's uv must be metres with (0, 0) at the lower left corner of a cell: see wall().
        """
        if level is None:
            level = 0.013 if deck else 0.0095 if shop else 0.019 if use in (OFFICE, CIVIC, HOSPITAL, SCHOOL) else 0.0095
        if cool is None:
            cool = 1.0 if deck or shop or use in (OFFICE, CIVIC, HOSPITAL, SCHOOL) else 0.0
        v = [bay, storey, w / 2, h / 2, lift, recess, *mull, *linear(frame), bar, *linear(glass), mirror, blinds, arch, level, cool, use, float(shop), float(deck), seed]
        v = tuple(float(np.float32(x)) for x in v)
        if v not in self.presets:
            if len(self.presets) >= MAX_GLAZING:
                raise ValueError(f"{self.name}: more than {MAX_GLAZING} window patterns in one mesh")
            self.presets.append(v)
        return self.presets.index(v) + 1

    def wall(self, a, b, y0, y1, part=0, cols=None, rows=None, margin=0.0, **kw):
        """Upright wall from a to b, (x, z) points in the order seen left to right from outside.

        With a window pattern the grid is stretched so that whole bays and storeys fit between `margin` at both ends;
        cols and rows override the counts. The margins become plain wall.
        """
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.linalg.norm(b - a))
        if L < 1e-3 or y1 - y0 < 1e-3:
            return self
        d = (b - a) / L
        nn = np.array([-d[1], 0, d[0]])
        quad = lambda s0, s1: [(*(a + d * s0)[:1], y0, (a + d * s0)[1]), (*(a + d * s1)[:1], y0, (a + d * s1)[1]), (*(a + d * s1)[:1], y1, (a + d * s1)[1]), (*(a + d * s0)[:1], y1, (a + d * s0)[1])]
        H = y1 - y0
        if not part:
            return self.add(quad(0, L), np.tile(nn, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (L, 0), (L, H), (0, H)], **kw)
        bay, storey = self.presets[part - 1][:2]
        inner = L - 2 * margin
        cols = cols or max(1, int(round(inner / bay)))
        rows = rows or max(1, int(round(H / storey)))
        if margin > 0:
            for s0, s1 in ((0, margin), (L - margin, L)):
                self.add(quad(s0, s1), np.tile(nn, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(s0, 0), (s1, 0), (s1, H), (s0, H)], **kw)
        u, v = cols * bay, rows * storey
        return self.add(quad(margin, L - margin), np.tile(nn, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (u, 0), (u, v), (0, v)], part=part, **kw)

    def block(self, ring, y0, y1, part=0, margin=0.0, roof=True, roof_color=(120, 118, 114), roof_mat=MATTE, **kw):
        """Upright prism with windows on every side. ring: (x, z) corners, clockwise or not; closed automatically."""
        import shapely

        g = shapely.Polygon([(x, -z) for x, z in ring])
        r = np.asarray(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]
        for p, q in zip(r, np.roll(r, -1, 0)):
            self.wall((p[0], -p[1]), (q[0], -q[1]), y0, y1, part=part, margin=margin, **kw)
        if roof:
            self.prism(g, y1 - 0.01, y1, top=True, color=roof_color, mat=roof_mat)
        return self

    # Low level -----------------------------------------------------------------
    def add(self, pos, nrm, tri, color=(200, 200, 200), mat=MATTE, light=0.0, prog=WITH_LAMPS, uv=None, part=0, ao=1.0):
        """pos (n,3), nrm (n,3), tri (m,3) counter-clockwise from outside; color one rgb (sRGB 0..255) or (n,3).

        light: luminance of a glowing surface in kcd/m2: a number, one per vertex, or a function of the (n, 3) positions,
        which is how floodlit walls fade with height. ao: how open the surface is to the sky, 0..1, given the same way.
        part: window pattern from glazing().
        """
        pos = np.asarray(pos, np.float64).reshape(-1, 3)
        nrm = np.asarray(nrm, np.float64).reshape(-1, 3)
        n = len(pos)
        col = np.broadcast_to(np.asarray(color, np.float64), (n, 3))
        self.p.append(np.concatenate([pos, np.full((n, 1), part)], 1))
        self.n.append(nrm)
        self.c.append(np.concatenate([col, np.full((n, 1), mat)], 1))
        light = light(pos) if callable(light) else light
        ao = ao(pos) if callable(ao) else ao
        lum = np.array([glow(v) for v in np.broadcast_to(np.asarray(light, float), (n,))]) if np.ndim(light) else np.full(n, glow(light))
        shut = 255 - np.round(np.clip(np.broadcast_to(np.asarray(ao, float), (n,)), 0, 1) * 255)
        base = 0 if self.ground is None else int(np.clip(round((self.ground + 32.5) * 2), 1, 255))
        self.g.append(np.stack([lum, np.full(n, prog), shut, np.full(n, base)], 1))
        self.uv.append(np.zeros((n, 2)) if uv is None else np.asarray(uv, np.float64).reshape(-1, 2))
        self.i.append(np.asarray(tri, np.int64).reshape(-1, 3) + self.count)
        self.count += n
        return self

    def flat(self, verts, faces, **kw):
        """Faces given as vertex index lists; every face gets its own flat normal and metre-scaled uv."""
        v = np.asarray(verts, np.float64)
        for f in faces:
            q = v[list(f)]
            a, b = q[1] - q[0], q[2] - q[0]
            nn = np.cross(a, b)
            m = np.linalg.norm(nn)
            if m < 1e-12:
                continue
            nn /= m
            t = np.array([-nn[2], 0, nn[0]])
            t = np.array([1.0, 0, 0]) if np.linalg.norm(t) < 1e-3 else t / np.linalg.norm(t)
            bt = np.cross(nn, t)
            if bt[1] < 0:
                bt = -bt
                t = -t
            uv = np.stack([q @ t, q @ bt], 1)
            uv -= uv.min(0)
            tri = [(0, k, k + 1) for k in range(1, len(q) - 1)]
            self.add(q, np.tile(nn, (len(q), 1)), tri, uv=uv, **kw)
        return self

    # Shapes --------------------------------------------------------------------
    def box(self, center, size, yaw=0.0, skip=(), **kw):
        """Axis box; yaw in radians, clockwise seen from above (a heading). skip: any of -x +x -y +y -z +z."""
        x, y, z = np.asarray(size, float) / 2
        v = np.array([[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z], [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]])
        c, s = np.cos(yaw), np.sin(yaw)
        v = np.stack([v[:, 0] * c - v[:, 2] * s, v[:, 1], v[:, 0] * s + v[:, 2] * c], 1) + np.asarray(center, float)
        f = {"+z": (4, 5, 6, 7), "-z": (1, 0, 3, 2), "+x": (5, 1, 2, 6), "-x": (0, 4, 7, 3), "+y": (7, 6, 2, 3), "-y": (0, 1, 5, 4)}
        return self.flat(v, [q for k, q in f.items() if k not in skip], **kw)

    def beam(self, a, b, w, h, up=(0, 1, 0), caps=False, **kw):
        """Straight member of width w and depth h from a to b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        L = np.linalg.norm(d)
        if L < 1e-6:
            return self
        d /= L
        s = np.cross(d, up)
        if np.linalg.norm(s) < 1e-4:
            s = np.cross(d, (1, 0, 0))
        s /= np.linalg.norm(s)
        u = np.cross(s, d)
        o = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        v = np.array([p + s * i * w / 2 + u * j * h / 2 for p in (a, b) for i, j in o])
        f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        if caps:
            f += [(3, 2, 1, 0), (4, 5, 6, 7)]
        c = (a + b) / 2
        out = []
        for q in f:
            m = v[list(q)]
            if np.dot(np.cross(m[1] - m[0], m[2] - m[0]), m.mean(0) - c) < 0:
                q = q[::-1]
            out.append(q)
        return self.flat(v, out, **kw)

    def tube(self, pts, radius, sides=8, caps=True, smooth=True, **kw):
        """Round pipe along a polyline; radius is one number or one per point."""
        pts = np.asarray(pts, float)
        r = np.broadcast_to(np.asarray(radius, float), (len(pts),))
        t = np.gradient(pts, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        ref = np.array([0, 1.0, 0]) if abs(t[0, 1]) < 0.9 else np.array([1.0, 0, 0])
        rings, nr, uv = [], [], []
        dist = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        for k in range(len(pts)):
            s = np.cross(ref, t[k])
            s /= np.linalg.norm(s)
            u = np.cross(t[k], s)
            ref = u
            ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
            o = np.outer(np.cos(ang), s) + np.outer(np.sin(ang), u)
            rings.append(pts[k] + o * r[k])
            nr.append(o)
            uv.append(np.stack([ang * r[k], np.full(sides, dist[k])], 1))
        tri = []
        for k in range(len(pts) - 1):
            for j in range(sides):
                a, b = k * sides + j, k * sides + (j + 1) % sides
                tri += [(a, b, b + sides), (a, b + sides, a + sides)]
        self.add(np.concatenate(rings), np.concatenate(nr), tri, uv=np.concatenate(uv), **kw)
        if caps:
            for k, sign in ((0, -1), (len(pts) - 1, 1)):
                ring = rings[k]
                order = list(range(sides)) if sign > 0 else list(range(sides))[::-1]
                self.add(np.concatenate([ring, pts[k][None]]), np.tile(t[k] * sign, (sides + 1, 1)), [(order[j], order[(j + 1) % sides], sides) for j in range(sides)], **kw)
        return self

    def lathe(self, profile, center=(0, 0, 0), sides=24, smooth=True, **kw):
        """Solid of revolution about +Y. profile: [(radius, y), ...] from bottom to top."""
        pr = np.asarray(profile, float)
        ang = np.linspace(0, 2 * np.pi, sides + 1)
        ca, sa = np.cos(ang), np.sin(ang)
        c = np.asarray(center, float)
        for k in range(len(pr) - 1):
            (r0, y0), (r1, y1) = pr[k], pr[k + 1]
            m = np.hypot(r1 - r0, y1 - y0)
            if m < 1e-9:
                continue
            nr, ny = (y1 - y0) / m, -(r1 - r0) / m
            pos = np.concatenate([np.stack([r0 * ca, np.full_like(ca, y0), r0 * sa], 1), np.stack([r1 * ca, np.full_like(ca, y1), r1 * sa], 1)]) + c
            nn = np.tile(np.stack([nr * ca, np.full_like(ca, ny), nr * sa], 1), (2, 1))
            uv = np.concatenate([np.stack([ang * max(r0, r1), np.full_like(ang, y0)], 1), np.stack([ang * max(r0, r1), np.full_like(ang, y1)], 1)])
            tri = []
            for j in range(sides):
                a, b = j, j + 1
                tri += [(a, a + sides + 1, b + sides + 1), (a, b + sides + 1, b)]
            self.add(pos, nn, tri, uv=uv, **kw)
        return self

    def prism(self, polygon, y0, y1, bottom=False, top=True, **kw):
        """Extrudes a shapely polygon given in (x, -z), that is (east, north), between two heights."""
        import mapbox_earcut as earcut
        import shapely

        polys = polygon.geoms if hasattr(polygon, "geoms") else [polygon]
        for g in polys:
            if g.is_empty or g.area < 1e-6:
                continue
            g = shapely.geometry.polygon.orient(g)
            rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
            for r in rings:
                for a, b in zip(r, np.roll(r, -1, 0)):
                    v = [(a[0], y0, -a[1]), (b[0], y0, -b[1]), (b[0], y1, -b[1]), (a[0], y1, -a[1])]
                    self.flat(v, [(0, 1, 2, 3)], **kw)
            flat = np.concatenate(rings)
            t = earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
            for ok, y, s in ((top, y1, 1), (bottom, y0, -1)):
                if ok:
                    p = np.stack([flat[:, 0], np.full(len(flat), y), -flat[:, 1]], 1)
                    e1, e2 = p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]
                    ny = np.cross(e1, e2)[:, 1]
                    tt = np.where((ny * s > 0)[:, None], t, t[:, ::-1])
                    self.add(p, np.tile([0, s, 0], (len(p), 1)), tt, uv=flat - flat.min(0), **kw)
        return self

    def merge(self, other, offset=(0, 0, 0), yaw=0.0, scale=1.0):
        """Copies another builder in, turned by a heading and moved."""
        c, s = np.cos(yaw), np.sin(yaw)
        rot = lambda v: np.stack([v[:, 0] * c - v[:, 2] * s, v[:, 1], v[:, 0] * s + v[:, 2] * c], 1)
        number = [0]
        for v in other.presets:
            if v not in self.presets:
                if len(self.presets) >= MAX_GLAZING:
                    raise ValueError(f"{self.name}: more than {MAX_GLAZING} window patterns in one mesh")
                self.presets.append(v)
            number.append(self.presets.index(v) + 1)
        number = np.array(number)
        for p, n, cc, g, uv, i in zip(other.p, other.n, other.c, other.g, other.uv, other.i):
            self.p.append(np.concatenate([rot(p[:, :3] * scale) + np.asarray(offset, float), number[p[:, 3].astype(int)][:, None]], 1))
            self.n.append(rot(n))
            self.c.append(cc)
            g = g.copy()
            g[:, 3] = np.where(g[:, 3] > 0, np.clip(np.round(g[:, 3] * scale + offset[1] * 2 + 65 * (1 - scale)), 1, 255), 0)
            self.g.append(g)
            self.uv.append(uv * np.where(p[:, 3:] > 0, 1, scale))
            self.i.append(i + self.count)
        self.count += other.count
        return self

    # Lettering -----------------------------------------------------------------
    def text(self, s, at, right=(1, 0, 0), up=(0, 1, 0), cap=1.0, font="archivo-black", weight=None, align="center", spacing=0.0, depth=0.08,
             side=None, line=None, curve=5, **kw):
        """Letters as solid shapes: crisp at any distance, lit like any other surface.

        at: where the middle (or left, right) of the baseline sits; cap: height of a capital in metres; depth: how far the
        letters stand off the wall; side: colour of their edges; line: draws only the outline, `line` metres wide, as neon
        tubing does. `font` is the name of a package in FONTS. mat, light, prog and color apply to the front.
        """
        shapes, width = lettering(s, font, weight, cap, spacing, curve)
        at, right, up = np.asarray(at, float), np.asarray(right, float), np.asarray(up, float)
        right, up = right / np.linalg.norm(right), up / np.linalg.norm(up)
        out = np.cross(right, up)
        x0 = {"left": 0.0, "center": -width / 2, "right": -width}[align]
        place = lambda q, d: at + np.outer(q[:, 0] + x0, right) + np.outer(q[:, 1], up) + out * d
        import mapbox_earcut as earcut
        import shapely

        for g in shapes:
            if line:
                g = g.boundary.buffer(line / 2, quad_segs=1, join_style="mitre", mitre_limit=2)
            for poly in getattr(g, "geoms", [g]):
                if poly.is_empty:
                    continue
                poly = shapely.geometry.polygon.orient(poly)
                rings = [np.asarray(r.coords)[:-1] for r in [poly.exterior, *poly.interiors]]
                flat = np.concatenate(rings)
                t = earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
                a, b, c = flat[t[:, 0]], flat[t[:, 1]], flat[t[:, 2]]
                cw = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) < 0
                t = np.where(cw[:, None], t[:, ::-1], t)
                self.add(place(flat, depth), np.tile(out, (len(flat), 1)), t, uv=flat - flat.min(0), **kw)
                if side is not None and depth > 0:
                    for r in rings:
                        for p, q in zip(r, np.roll(r, -1, 0)):
                            e = np.array([p, q])
                            v = np.concatenate([place(e, 0.0), place(e[::-1], depth)])
                            m = (q - p)[1] * right - (q - p)[0] * up
                            self.add(v, np.tile(m / max(np.linalg.norm(m), 1e-9), (4, 1)), [(0, 1, 2), (0, 2, 3)], color=side)
        return self

    # Output --------------------------------------------------------------------
    def encode(self):
        p, n = np.concatenate(self.p), np.concatenate(self.n)
        c, g = np.concatenate(self.c), np.concatenate(self.g)
        uv, idx = np.concatenate(self.uv), np.concatenate(self.i).reshape(-1)
        nn = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9)
        fold = nn[:, 1] < 0
        ox = np.where(fold, (1 - np.abs(nn[:, 2])) * np.where(nn[:, 0] >= 0, 1, -1), nn[:, 0])
        oz = np.where(fold, (1 - np.abs(nn[:, 0])) * np.where(nn[:, 2] >= 0, 1, -1), nn[:, 2])
        lo, hi = p[:, :3].min(0), p[:, :3].max(0)
        scale = max(float((hi - lo).max()) / 65535, 1e-5)
        q = np.concatenate([np.round((p[:, :3] - lo) / scale), p[:, 3:]], 1).astype(np.uint16)
        rec = np.zeros(len(p), dtype=[("p", "<u2", 4), ("n", "i1", 4), ("c", "u1", 4), ("g", "u1", 4), ("uv", "<u2", 2)])
        rec["p"] = q
        rec["n"][:, 0], rec["n"][:, 1] = np.round(ox * 127), np.round(oz * 127)
        rec["c"] = np.clip(np.round(c), 0, 255)
        rec["g"] = g
        rec["uv"] = np.clip(np.round(uv * 32), 0, 65535)
        uniq, inv = np.unique(rec, return_inverse=True)
        idx = inv.reshape(-1)[idx]
        tri = idx.reshape(-1, 3)
        ok = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])
        idx = tri[ok].reshape(-1)
        name = self.name.encode()
        wide = len(uniq) > 65535
        head = struct.pack("<B", len(name)) + name
        head += struct.pack("<IIB3ff", len(uniq), len(idx), wide, *lo, scale)
        head += struct.pack("<B", len(self.presets)) + np.asarray(self.presets, "<f4").tobytes()
        body = b"".join(uniq[k].tobytes() for k in ("p", "n", "c", "g", "uv"))
        body += idx.astype("<u4" if wide else "<u2").tobytes()
        return head + body, len(uniq), len(idx) // 3


def pack(data):
    """The compact form of one mesh from encode(), a quarter of its size once compressed.

    Vertices stand in the order of their first use and every number is the difference to the one before, low and high bytes
    apart, so that whatever repeats along a wall repeats in the file. src/workers/meshes.decode.ts reads both forms.
    """
    at = 1 + data[0]
    nv, ni, wide = struct.unpack_from("<IIB", data, at)
    head = at + 26 + 96 * data[at + 25]
    idx = np.frombuffer(data, "<u4" if wide else "<u2", ni, head + 24 * nv).astype(np.int64)
    used, first = np.unique(idx, return_index=True)
    order = used[np.argsort(first)]
    place = np.zeros(nv, np.int64)
    place[order] = np.arange(len(order))
    idx = place[idx]
    out = [data[:at], struct.pack("<IIB", len(order), ni, 2), data[at + 9 : head]]
    split = lambda a: out.append(np.ascontiguousarray(a).view(np.uint8).reshape(len(a), -1).T.tobytes())
    for kind, width in (("<u2", 4), ("u1", 4), ("u1", 4), ("u1", 4), ("<u2", 2)):  # position, normal, colour, glow, uv
        rows = np.frombuffer(data, kind, nv * width, head).reshape(nv, width)[order].astype(np.int64)
        head += nv * width * np.dtype(kind).itemsize
        for step in np.diff(rows, axis=0, prepend=np.zeros((1, width), np.int64)).T:
            if kind == "u1":
                split((step & 0xFF).astype(np.uint8))
            else:  # small steps in both directions become small numbers
                step = ((step + 0x8000) & 0xFFFF) - 0x8000
                split((((step << 1) ^ (step >> 63)) & 0xFFFF).astype("<u2"))
    # A corner counts back from the next new vertex: 0 is a new one.
    fresh = np.concatenate([[0], np.maximum.accumulate(idx)[:-1] + 1]) if ni else idx
    split((fresh - idx).astype("<u4"))
    return b"".join(out)


def save_bundle(path, builders):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = [struct.pack("<II", 0x4D44414E, len(builders))]
    for b in builders:
        data, nv, nt = b.encode()
        out.append(pack(data))
        print(f"  {b.name}: {nv} vertices, {nt} triangles")
    data = gz(b"".join(out))
    path.write_bytes(data)
    print(f"{path.name}: {len(data) / 1000:.1f} KB")


def save_area(name, meshes, places=(), near=900.0, reach=None, season=None, lamps=(), kept=()):
    """Publishes one area of landmarks for src/world/Landmarks.ts: `<name>.bin`, `<name>.fine.bin` and `<name>.area.json`.

    meshes: [{"mesh": MeshBuilder, "at": (east, up, north), "fine": False, "near": metres, "shadow": True, "reflect": True}].
    Fine meshes hold what is lost beyond `near` metres (railings, brackets, lettering edges): they load late and dissolve
    with distance. places: [{"id", "name", "detail", "basis", "ring": [(east, north)...], "base", "top"}] can be pointed at.
    reach: the area loads only once the camera is this close to it (metres), for places far from downtown.
    season: first and last day it is there, month * 100 + day in Memphis time, the last one perhaps in the next year; such an area holds only fine meshes.
    lamps: [{"tint": a name in TINT of src/render/Lights.ts, "candela", "at": [[east, up, north]...]}], lamps that burn with the
    street lights and are seen as points from any distance: a mesh of that size is left out beyond a few hundred metres.
    kept: paved and mown ground outside the streets, where the app must not grow weeds: polygons, each a list of rings (outline first,
    then holes) of (east, north).
    """
    out = OUT / "models"
    entries = []
    for fine in (False, True):
        group = [m for m in meshes if bool(m.get("fine")) == fine]
        path = out / f"{name}{'.fine' if fine else ''}.bin"
        if group:
            save_bundle(path, [m["mesh"] for m in group])
        elif path.exists():
            path.unlink()
        for m in group:
            e = {"name": m["mesh"].name, "at": [round(float(v), 3) for v in m["at"]]}
            if fine:
                e["near"] = m.get("near", near)
            for k, usual in (("shadow", not fine), ("reflect", not fine), ("doubleSided", False)):
                if m.get(k, usual) != usual:
                    e[k] = bool(m[k])
            entries.append(e)
    for p in places:
        p["ring"] = [[round(float(e), 1), round(float(n), 1)] for e, n in p["ring"]]
        p["base"], p["top"] = round(float(p["base"]), 1), round(float(p["top"]), 1)
    info = {"meshes": entries, "places": list(places)} | ({"reach": reach} if reach else {}) | ({"season": list(season)} if season else {}) | ({"lamps": list(lamps)} if lamps else {})
    if kept:
        # A polygon that others have cut away completely has no outline left.
        info["kept"] = [[[round(float(v), 1) for q in ring for v in q[:2]] for ring in polygon] for polygon in kept if len(polygon) and len(polygon[0]) > 2]
    (out / f"{name}.area.json").write_text(json.dumps(info, separators=(",", ":"), ensure_ascii=False))
    (out / "areas.json").write_text(json.dumps(sorted(p.name[: -len(".area.json")] for p in out.glob("*.area.json"))))


def save_replaced(area, plans):
    """Lists the plans (east, north rings) of buildings modelled by hand, so that pipeline/buildings.py leaves them out."""
    p = Path(__file__).resolve().parent / "models" / "replaced" / f"{area}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    rows = [[[round(float(e), 1), round(float(n), 1)] for e, n in ring] for ring in plans]
    p.write_text("[\n" + ",\n".join(json.dumps(r, separators=(",", ":")) for r in rows) + "\n]\n")


@functools.lru_cache(maxsize=64)
def _font(name, weight):
    from fontTools.ttLib import TTFont

    files = sorted(FONTS.glob(f"*{name}-[0-9]*/package/files/{name}-latin-[0-9]*-normal.woff2"))
    if not files:
        raise ValueError(f"No typeface called {name} in {FONTS}")
    want = weight or 700
    best = min(files, key=lambda f: abs(int(f.name.split("-latin-")[1].split("-")[0]) - want))
    f = TTFont(best)
    return f, f.getGlyphSet(), f.getBestCmap()


def lettering(s, font, weight=None, cap=1.0, spacing=0.0, curve=5):
    """The letters of a line as polygons in metres, and its width. The baseline is y = 0."""
    import shapely
    from fontTools.pens.basePen import BasePen

    f, glyphs, cmap = _font(font, weight)
    height = getattr(f["OS/2"], "sCapHeight", 0) or 0.7 * f["head"].unitsPerEm
    k = cap / height

    class Flat(BasePen):
        def __init__(self, gs):
            super().__init__(gs)
            self.rings = []

        def _moveTo(self, p):
            self.rings.append([p])

        def _lineTo(self, p):
            self.rings[-1].append(p)

        def _curveToOne(self, a, b, c):
            p = self._getCurrentPoint()
            for t in np.linspace(0, 1, curve + 1)[1:]:
                u = 1 - t
                self.rings[-1].append(tuple(u**3 * p[i] + 3 * u * u * t * a[i] + 3 * u * t * t * b[i] + t**3 * c[i] for i in (0, 1)))

        def _qCurveToOne(self, a, c):
            p = self._getCurrentPoint()
            for t in np.linspace(0, 1, curve)[1:]:
                u = 1 - t
                self.rings[-1].append(tuple(u * u * p[i] + 2 * u * t * a[i] + t * t * c[i] for i in (0, 1)))

    x, out = 0.0, []
    for ch in s:
        g = glyphs[cmap.get(ord(ch), ".notdef")]
        pen = Flat(glyphs)
        g.draw(pen)
        rings = [np.asarray(r, float) for r in pen.rings if len(r) > 2]
        if rings:
            area = [0.5 * np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1]) for r in rings]
            sign = np.sign(area[int(np.argmax(np.abs(area)))])
            solid = [shapely.Polygon(r).buffer(0) for r, a in zip(rings, area) if a * sign > 0]
            holes = [shapely.Polygon(r).buffer(0) for r, a in zip(rings, area) if a * sign < 0]
            shape = shapely.union_all(solid)
            if holes:
                shape = shape.difference(shapely.union_all(holes))
            out.append(shapely.affinity.scale(shapely.affinity.translate(shape, x, 0), k, k, origin=(0, 0)))
        x += g.width + spacing / k
    return out, max(0.0, (x - spacing / k) * k)
