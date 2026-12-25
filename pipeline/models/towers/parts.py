"""How the towers are drawn: every wall is worked in metres along it, above the ground and out from it.

Real walls repeat, so whatever repeats is drawn many at a time: boxes(), shafts() and moulds() take a list of places.
"""
import mapbox_earcut as earcut
import numpy as np
import shapely

from arch import Frame, ccw, grow
from mesh_format import LAMP, MATTE, MIRROR, PAINT, WITH_LAMPS, glow, linear

from .survey import DATUM, SITES

UP = np.array([0.0, 1.0, 0.0])
LUMA = np.array([0.2126, 0.7152, 0.0722])
RED = (255, 40, 30)  # obstruction lamps
# Lamps to be drawn as points of light at any distance, too small for a mesh: (kind, candela) -> [east, up, north].
POINTS = {}


class Site:
    """One building: its own axes u and v, heights above its ground, and its walls."""

    def __init__(self, key, origin):
        east, north, turn, ground = SITES[key]
        self.key = key
        self.f = Frame(east, north, turn, origin)
        self.world = Frame(east, north, turn)
        self.origin = origin
        self.base = ground - DATUM
        self.heading = self.f.heading

    def start(self, *builders):
        """Tells the builders on which ground the next parts stand, for street light on walls."""
        for b in builders:
            b.ground = self.base

    def y(self, z):
        return self.base + z

    def at(self, u, v, z):
        return self.f.at(u, v, self.base + z)

    def lamp(self, p, kind, candela):
        """Registers a lamp at p, a point as at() gives it. kind: a name in TINT of src/render/Lights.ts."""
        e, n = self.origin
        POINTS.setdefault((kind, candela), []).append([round(float(v), 2) for v in (e + p[0], p[1], n - p[2])])

    def ring(self, *uv):
        return self.f.ring(*uv)

    def rect(self, u0, v0, u1, v1):
        return self.f.rect(u0, v0, u1, v1)

    def polygon(self, *uv):
        return shapely.Polygon(self.f.ring(*uv))

    def face(self, a, c):
        """The wall from a to c, given in u and v, left to right for someone outside."""
        return Face(self, a, c)

    def faces(self, u0, v0, u1, v1):
        """The four walls of a rectangle: S looks to -v, E to +u, N to +v, W to -u."""
        return {"S": Face(self, (u0, v0), (u1, v0)), "E": Face(self, (u1, v0), (u1, v1)), "N": Face(self, (u1, v1), (u0, v1)), "W": Face(self, (u0, v1), (u0, v0))}

    def box(self, b, u0, v0, u1, v1, z0, z1, skip=("-y",), **kw):
        x, y, z = self.at((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2)
        return b.box((x, y, z), (abs(u1 - u0), z1 - z0, abs(v1 - v0)), yaw=self.heading, skip=skip, **kw)

    def prism(self, b, uv, z0, z1, **kw):
        return b.prism(uv if hasattr(uv, "exterior") else self.polygon(*uv), self.y(z0), self.y(z1), **kw)

    def mould(self, b, path, z, profile, ends=True, color=(200, 200, 200), **kw):
        """A moulding that runs round corners with mitres. path: plan points (u, v), left to right for someone outside."""
        p = np.array([self.f(*q) for q in path], float)
        t = np.diff(p, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        n = np.stack([t[:, 1], -t[:, 0]], 1)
        mitre = [n[0], *[(a + c) / (1 + a @ c) for a, c in zip(n, n[1:])], n[-1]]
        sec = np.asarray(profile, float)
        lines = [np.array([(*(q + m * d), self.y(z + h)) for q, m in zip(p, mitre)]) for d, h in sec]
        up = lambda q: (q[0], q[2], -q[1])
        for lo, hi in zip(lines, lines[1:]):
            for i in range(len(t)):
                b.flat([up(lo[i]), up(lo[i + 1]), up(hi[i + 1]), up(hi[i])], [(0, 1, 2, 3)], color=color, **kw)
        if ends:
            tri = _triangles(sec)
            for i, way in ((0, -t[0]), (-1, t[-1])):
                q = np.array([up(line[i]) for line in lines])
                nrm = np.array([way[0], 0.0, -way[1]])
                b.add(q, np.tile(nrm, (len(q), 1)), _facing(q, tri, nrm), color=color, uv=sec - sec.min(0), **kw)
        return b

    def place(self, name, detail, ring, top, base=-1.0, basis="reconstructed", key=None):
        """Something to point at: a prism in world metres."""
        return {"id": key or self.key, "name": name, "detail": detail, "basis": basis, "ring": self.world.ring(*ring), "base": self.y(base), "top": self.y(top)}


class Face:
    """One wall seen from outside: s metres from its left end, z above the ground, d in front of it."""

    def __init__(self, site, a, c):
        p, q = np.array(site.f(*a)), np.array(site.f(*c))
        self.site, self.a = site, p
        self.length = float(np.linalg.norm(q - p))
        self.t = (q - p) / self.length
        self.o = np.array([self.t[1], -self.t[0]])
        self.right = np.array([self.t[0], 0, -self.t[1]])
        self.out = np.array([self.o[0], 0, -self.o[1]])
        self.heading = float(np.arctan2(-self.t[1], self.t[0]))

    def pts(self, s, z, d=0.0):
        """Positions for the mesh builder; numbers or arrays."""
        s, z, d = np.broadcast_arrays(np.asarray(s, float), np.asarray(z, float), np.asarray(d, float))
        return np.stack([self.a[0] + self.t[0] * s + self.o[0] * d, self.site.base + z, -(self.a[1] + self.t[1] * s + self.o[1] * d)], -1)

    def plan(self, s, d=0.0):
        """East and north from the mesh's origin."""
        return self.a + self.t * s + self.o * d

    def wall(self, b, s0, s1, z0, z1, d=0.0, part=0, cols=None, rows=None, **kw):
        """Flat stretch of wall, with a window pattern if one is given."""
        p, q = self.plan(s0, d), self.plan(s1, d)
        n = len(b.uv)
        b.wall((p[0], -p[1]), (q[0], -q[1]), self.site.y(z0), self.site.y(z1), part=part, cols=cols, rows=rows, **kw)
        if part and len(b.uv) > n:
            # Column and row decide which windows are lit. Every stretch gets columns of its own and the rows of its height,
            # or windows built one by one would all light up together. Mirror glass reads the height of its texture itself.
            bay, storey = b.presets[part - 1][:2]
            room = max(1, int((1000 - b.uv[-1][:, 0].max()) / bay))  # above 1024 stone and mirror mean something else to the shader
            b.uv[-1] = b.uv[-1] + (bay * (7 * n % room), 0.0 if kw.get("mat") == MIRROR else storey * max(0, round(z0 / storey)))
        return b

    def grid(self, b, s0, s1, z0, z1, d=0.0, nx=4, nz=4, **kw):
        """Plain wall in small pieces, so that light on it can fall off."""
        x, y = np.linspace(s0, s1, nx + 1), np.linspace(z0, z1, nz + 1)
        for a, c in zip(x, x[1:]):
            for lo, hi in zip(y, y[1:]):
                self.wall(b, a, c, lo, hi, d, **kw)

    def _quads(self, b, corners, nrm, uv, color, n, **kw):
        k = np.arange(n) * 4
        tri = np.stack([k, k + 1, k + 2, k, k + 2, k + 3], 1).reshape(-1, 3)
        c = np.asarray(color, float)
        if c.ndim == 2:
            c = np.repeat(c, 4, 0)
        b.add(corners.reshape(-1, 3), np.repeat(np.broadcast_to(nrm, (n, 3)), 4, 0), tri, color=c, uv=uv.reshape(-1, 2), **kw)

    def boxes(self, b, rows, skip="B", color=(200, 200, 200), back=False, **kw):
        """Blocks [s0, s1, z0, z1, d0, d1] on the wall. skip: faces nobody sees, any of F L R T B; color: one or one each.

        back: draw the side towards the building too, for parapets that are seen across the roof.
        """
        r = np.asarray(rows, float).reshape(-1, 6)
        if not len(r):
            return b
        s0, s1, z0, z1, d0, d1 = r.T
        faces = {
            "F": ((s0, z0, d1), (s1, z0, d1), (s1, z1, d1), (s0, z1, d1), self.out, s1 - s0, z1 - z0),
            "R": ((s1, z0, d1), (s1, z0, d0), (s1, z1, d0), (s1, z1, d1), self.right, d1 - d0, z1 - z0),
            "L": ((s0, z0, d0), (s0, z0, d1), (s0, z1, d1), (s0, z1, d0), -self.right, d1 - d0, z1 - z0),
            "T": ((s0, z1, d1), (s1, z1, d1), (s1, z1, d0), (s0, z1, d0), UP, s1 - s0, d1 - d0),
            "B": ((s0, z0, d0), (s1, z0, d0), (s1, z0, d1), (s0, z0, d1), -UP, s1 - s0, d1 - d0),
        }
        if back:
            faces["K"] = ((s1, z0, d0), (s0, z0, d0), (s0, z1, d0), (s1, z1, d0), -self.out, s1 - s0, z1 - z0)
        for k, (p0, p1, p2, p3, nrm, w, h) in faces.items():
            if k in skip:
                continue
            q = np.stack([self.pts(*p) for p in (p0, p1, p2, p3)], 1)
            o = np.zeros_like(w)
            uv = np.stack([np.stack([o, o], 1), np.stack([w, o], 1), np.stack([w, h], 1), np.stack([o, h], 1)], 1)
            if k in "FLRK":  # courses of stone and brick line up from block to block
                uv[..., 1] += (z0 % 7.2)[:, None]
            self._quads(b, q, nrm, uv, color, len(r), **kw)
        return b

    def sunk(self, b, fine, spans, z0, z1, d, rim=0.45, lean=0.6, sink=0.12, shade=0.85, color=(200, 200, 200), near=None, **kw):
        """Flat panels between ribs that stand out from them, one for each (s0, s1) of `spans`.

        Seen from the river the shadow of a rib is far smaller than a texel of the shadow map and gets lost. So the panel in the
        main mesh turns away from the rib at either edge, which leaves the side next to the sunward rib dark at any hour, and
        faces a little downwards, which dims it as the sun grows steeper to the wall. The true flat panel, in the colour `near`
        if it has one of its own, lies before it in the fine mesh, close enough for real shadows.
        """
        s0, s1 = np.asarray(spans, float).T
        c = np.asarray(color, float)
        for a, t, la, lt, ca, ct in ((s0, s0 + rim, lean, 0, shade, 1), (s0 + rim, s1 - rim, 0, 0, 1, 1), (s1 - rim, s1, 0, -lean, 1, shade)):
            n = [(self.out * np.cos(q) + self.right * np.sin(q)) * np.cos(sink) - UP * np.sin(sink) for q in (la, lt)]
            p = np.stack([self.pts(a, z0, d), self.pts(t, z0, d), self.pts(t, z1, d), self.pts(a, z1, d)], 1)
            k = np.arange(len(s0))[:, None] * 4
            v = z0 % 7.2
            uv = np.stack([np.stack([q - s0, np.full(len(s0), h)], 1) for q, h in ((a, v), (t, v), (t, v + z1 - z0), (a, v + z1 - z0))], 1)
            tri = np.concatenate([k + np.array([[0, 1, 2]]), k + np.array([[0, 2, 3]])])
            b.add(p.reshape(-1, 3), np.tile([n[0], n[1], n[1], n[0]], (len(s0), 1)), tri, color=np.tile([c * ca, c * ct, c * ct, c * ca], (len(s0), 1)), uv=uv.reshape(-1, 2), **kw)
        return self.boxes(fine, [(a, t, z0, z1, d - 0.05, d + 0.015) for a, t in spans], skip="BLRT", color=near or color, **kw)

    def shafts(self, b, centres, section, z0, z1, top=True, color=(200, 200, 200), **kw):
        """Upright members of any section [(s, d), ...], listed left to right, one at each centre."""
        c = np.atleast_1d(np.asarray(centres, float))
        z0, z1 = np.broadcast_to(np.asarray(z0, float), c.shape), np.broadcast_to(np.asarray(z1, float), c.shape)
        sec = np.asarray(section, float)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(sec, axis=0), axis=1))])
        for i, ((sa, da), (sb, db)) in enumerate(zip(sec, sec[1:])):
            w = np.hypot(sb - sa, db - da)
            if w < 1e-6:
                continue
            q = np.stack([self.pts(c + sa, z0, da), self.pts(c + sb, z0, db), self.pts(c + sb, z1, db), self.pts(c + sa, z1, da)], 1)
            nrm = (self.out * (sb - sa) - self.right * (db - da)) / w
            v0, v1 = z0 % 7.2, z0 % 7.2 + z1 - z0
            uv = np.stack([np.stack([np.full(len(c), run[i]), v0], 1), np.stack([np.full(len(c), run[i + 1]), v0], 1), np.stack([np.full(len(c), run[i + 1]), v1], 1), np.stack([np.full(len(c), run[i]), v1], 1)], 1)
            self._quads(b, q, nrm, uv, color, len(c), **kw)
        if top:
            t = _triangles(sec)
            for k in range(len(c)):
                p = self.pts(c[k] + sec[:, 0], z1[k], sec[:, 1])
                b.add(p, np.tile(UP, (len(p), 1)), _facing(p, t, UP), color=color, uv=sec - sec.min(0), **kw)
        return b

    def moulds(self, b, s0, s1, z, profile, ends=True, color=(200, 200, 200), **kw):
        """Horizontal members with a section [(d, height), ...] listed from the underside outwards and up; one per s0, s1, z."""
        s0, s1, z = (np.atleast_1d(np.asarray(a, float)) for a in (s0, s1, z))
        s0, s1, z = np.broadcast_arrays(s0, s1, z)
        sec = np.asarray(profile, float)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(sec, axis=0), axis=1))])
        for i, ((da, ha), (db, hb)) in enumerate(zip(sec, sec[1:])):
            w = np.hypot(db - da, hb - ha)
            if w < 1e-6:
                continue
            q = np.stack([self.pts(s0, z + ha, da), self.pts(s1, z + ha, da), self.pts(s1, z + hb, db), self.pts(s0, z + hb, db)], 1)
            nrm = (self.out * (hb - ha) - UP * (db - da)) / w
            L, o = s1 - s0, np.zeros(len(s0))
            uv = np.stack([np.stack([o, o + run[i]], 1), np.stack([L, o + run[i]], 1), np.stack([L, o + run[i + 1]], 1), np.stack([o, o + run[i + 1]], 1)], 1)
            self._quads(b, q, nrm, uv, color, len(s0), **kw)
        if ends:
            t = _triangles(sec)
            for k in range(len(s0)):
                for s, nrm in ((s0[k], -self.right), (s1[k], self.right)):
                    p = self.pts(s, z[k] + sec[:, 1], sec[:, 0])
                    b.add(p, np.tile(nrm, (len(p), 1)), _facing(p, t, nrm), color=color, uv=sec - sec.min(0), **kw)
        return b

    def plate(self, b, shape, d0=0.0, d1=0.1, at=((0.0, 0.0),), side=None, **kw):
        """A cut-out in front of the wall: a shapely shape in (s, z), standing from d0 to d1, repeated at every (s, z)."""
        for g in getattr(shape, "geoms", [shape]):
            if g.is_empty or not hasattr(g, "exterior"):
                continue
            g = shapely.geometry.polygon.orient(g)
            rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
            flat = np.concatenate(rings)
            t = earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
            for s, z in at:
                p = self.pts(flat[:, 0] + s, flat[:, 1] + z, d1)
                b.add(p, np.tile(self.out, (len(p), 1)), _facing(p, t, self.out), uv=flat - flat.min(0), **kw)
                if d1 - d0 > 1e-3:
                    for r in rings:
                        q = np.roll(r, -1, 0)
                        e = q - r
                        w = np.linalg.norm(e, axis=1)
                        c = np.stack([self.pts(r[:, 0] + s, r[:, 1] + z, d1), self.pts(r[:, 0] + s, r[:, 1] + z, d0), self.pts(q[:, 0] + s, q[:, 1] + z, d0), self.pts(q[:, 0] + s, q[:, 1] + z, d1)], 1)
                        nrm = (self.right[None] * e[:, 1:] - UP[None] * e[:, :1]) / np.maximum(w, 1e-9)[:, None]
                        o = np.zeros(len(r))
                        uv = np.stack([np.stack([o, o], 1), np.stack([o + d1 - d0, o], 1), np.stack([o + d1 - d0, w], 1), np.stack([o, w], 1)], 1)
                        extra = {k: v for k, v in kw.items() if k not in ("light", "prog", "color")}
                        self._quads(b, c, nrm, uv, side or kw.get("color", (200, 200, 200)), len(r), **extra)
        return b

    def text(self, b, s, at, z, cap, d=0.05, **kw):
        """Letters on the wall, their middle (or left end) at `at` and their feet at z."""
        return b.text(s, self.pts(at, z, d), right=self.right, cap=cap, **kw)


def _triangles(ring):
    flat = np.asarray(ring, float)
    return earcut.triangulate_float64(flat, np.array([len(flat)], np.uint32)).reshape(-1, 3)


def _facing(p, t, nrm):
    """Turns triangles so that they are seen from the side the normal points to."""
    if not len(t):
        return t
    n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]) @ np.asarray(nrm, float)
    return np.where((n > 0)[:, None], t, t[:, ::-1])


def bays(n, length, margin=0.0):
    """Edges of n equal bays between two margins."""
    return np.linspace(margin, length - margin, n + 1)


def middles(edges):
    return (edges[1:] + edges[:-1]) / 2


def ribbon(b, bay, storey, h, panes=2, across=0.0, **kw):
    """Glass without walls between its panes: an upright every `bay` metres, an even number of panes to a cell.

    The window is a little wider than its cell. With a window to every pane the joints, far narrower than a pixel from the
    river, are drawn a whole pixel wide and lighten the glass; the wall must then get `cols` = panes across / `panes`.
    """
    assert panes % 2 == 0, "uprights are counted from the middle of a cell"
    return b.glazing(bay=panes * bay, storey=storey, w=panes * bay + 0.7, h=h, mull=(bay, across), **kw)


def grid(*axes):
    """Every combination, as columns."""
    return [a.ravel() for a in np.meshgrid(*axes, indexing="ij")]


def deck(b, site, ring, z, color=(150, 147, 140), ao=0.85, **kw):
    """Flat roof inside walls that already stand, a finger's breadth away from them so that its edge never shows through."""
    return b.prism(shapely.Polygon(ccw(site.ring(*ring))).buffer(-0.02, join_style="mitre"), site.y(z) - 0.01, site.y(z), color=color, mat=MATTE, ao=ao, **kw)


def parapet(b, site, ring, z, h, thick=0.35, color=(180, 176, 168), mat=MATTE, coping=None):
    """The inner side and top of a parapet; its outer side belongs to the wall."""
    r = ccw(site.ring(*ring))
    inner = grow(r, -thick)
    y0, y1 = site.y(z), site.y(z + h)
    for i in range(len(r)):
        j = (i + 1) % len(r)
        b.wall((inner[j][0], -inner[j][1]), (inner[i][0], -inner[i][1]), y0, y1, color=color, mat=mat, ao=0.75)
        b.flat([(r[i][0], y1, -r[i][1]), (r[j][0], y1, -r[j][1]), (inner[j][0], y1, -inner[j][1]), (inner[i][0], y1, -inner[i][1])], [(0, 1, 2, 3)], color=coping or color, mat=mat)
    return b


def beacon(b, s, u, v, z, r=0.2):
    """Steady red obstruction lamp of 32 candela: its glass here, its light as a point that carries across the river."""
    x, y, q = s.at(u, v, z)
    s.lamp((x, y + r * 1.1, q), "red", 32)
    return b.lathe([(0.0, 0.0), (r, r * 0.3), (r, r * 1.5), (r * 0.6, r * 2.1), (0.0, r * 2.3)], center=(x, y, q), sides=8, color=RED, mat=LAMP, light=0.3, prog=WITH_LAMPS)


def wash(b, first, out, light):
    """Faint light on every plain part added since piece `first` that looks towards `out` (east, north): a wall in the glow
    of the streets before it. Windows and parts with a light of their own stay as they are."""
    for p, n, g in zip(b.p[first:], b.n[first:], b.g[first:]):
        hit = (n[:, 0] * out[0] - n[:, 2] * out[1] > 0.9) & (p[:, 3] == 0) & (g[:, 0] == 0)
        if hit.any():
            g[hit, 0] = [glow(v) for v in light(p[hit, :3])]


def shine(b, first, lamps):
    """Light of a few floodlights on every plain part added since piece `first`. It falls with the square of the distance and
    the slant of the surface, shadows are left out. lamps: [(place, candela)]; levels are those of pale stone, see reflect()."""
    for p, n, c, g in zip(b.p[first:], b.n[first:], b.c[first:], b.g[first:]):
        lux = sum(cd * np.clip(((at - p[:, :3]) * n).sum(1), 0, None) / np.maximum(((at - p[:, :3]) ** 2).sum(1), 0.25) ** 1.5 for at, cd in ((np.asarray(a, float), cd) for a, cd in lamps))
        old = np.where(g[:, 0] > 0, 10 ** ((g[:, 0] - 1) / 254 * 6 - 5), 0.0)
        new = old + 0.0002 * lux  # kcd/m2: a white wall returns a fifth of its lux in candela
        hit = (p[:, 3] == 0) & (c[:, 3] != LAMP) & (g[:, 1] == WITH_LAMPS) & (new > 2e-5)
        g[hit, 0] = np.clip(np.round((np.log10(new[hit]) + 5) / 6 * 254) + 1, 1, 255)


def reflect(b, white=(222, 216, 200)):
    """Floodlight is given as pale stone returns it. Darker parts in the same light return less, by their own colour."""
    full = linear(np.array(white, float)) @ LUMA
    for c, g in zip(b.c, b.g):
        hit = (g[:, 0] > 0) & (g[:, 1] == WITH_LAMPS) & (c[:, 3] != LAMP)
        if hit.any():
            share = np.maximum(linear(c[hit, :3]) @ LUMA / full, 0.01)
            g[hit, 0] = np.clip(np.round(g[hit, 0] + np.log10(share) / 6 * 254), 1, 255)


def dish(b, foot, c, r, turn, sides=12, post=(120, 122, 122), **kw):
    """Satellite dish of radius r around the point c on a post from `foot`; turn: the way it looks, in radians."""
    kw = dict(color=(232, 234, 234), mat=PAINT) | kw
    c, ax = np.asarray(c, float), np.array([np.cos(turn) * 0.9, 0.42, np.sin(turn) * 0.9])
    ax /= np.linalg.norm(ax)
    e1 = np.cross(ax, UP)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(e1, ax)
    t = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    out = e1 * np.cos(t)[:, None] + e2 * np.sin(t)[:, None]
    q, h, rise = np.array([(0.0, 0.0, 0.0), (0.45, 0.06, 0.27), (0.85, 0.22, 0.6), (1.1, 0.42, 0.9)]).T  # radius, depth and slope of the bowl
    pos = np.concatenate([c + (ax * b_ + out * a) * r for a, b_ in zip(q, h)])
    nrm = np.concatenate([(ax - out * k) / np.hypot(1, k) for k in rise])
    k = np.arange(sides)
    a, d = np.concatenate([k + i * sides for i in range(3)]), np.concatenate([(k + 1) % sides + i * sides for i in range(3)])
    tri = np.concatenate([np.stack([a, a + sides, d + sides], 1), np.stack([a, d + sides, d], 1)[sides:]])  # the innermost ring is one point
    front = np.cross(pos[tri[0, 1]] - pos[tri[0, 0]], pos[tri[0, 2]] - pos[tri[0, 0]]) @ ax > 0
    b.add(pos, nrm, tri if front else tri[:, ::-1], **kw)
    b.add(pos, -nrm, tri[:, ::-1] if front else tri, **kw)
    return b.tube([foot, tuple(c)], 0.07, sides=5, color=post, mat=PAINT)


def tip(b, w, s, z, half, d0, d1, h, lean=0.5, **kw):
    """Four-sided point on a wall: a pinnacle when h is positive, a hanging boss when it is negative."""
    q = [w.pts(s - half, z, d1), w.pts(s + half, z, d1), w.pts(s + half, z, d0), w.pts(s - half, z, d0)]
    top = w.pts(s, z + h, d0 + (d1 - d0) * lean)
    order = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)] if h > 0 else [(1, 0, 4), (2, 1, 4), (0, 3, 4)]
    return b.flat([*q, top], order, **kw)


def urn(b, p, h, r, color, sides=8, **kw):
    """Finial shaped like an urn on a small foot."""
    prof = [(r * 0.5, 0), (r * 0.42, h * 0.16), (r, h * 0.36), (r * 0.92, h * 0.5), (r * 0.42, h * 0.62), (r * 0.5, h * 0.72), (0.0, h)]
    return b.lathe(prof, center=p, sides=sides, color=color, **kw)


def rounded(x0, z0, x1, z1, r, top=True, bottom=False, quad=4):
    """Rectangle with round upper (and lower) corners, for openings and panels."""
    body = shapely.box(x0 + r, z0, x1 - r, z1).union(shapely.box(x0, z0 + (r if bottom else 0), x1, z1 - (r if top else 0)))
    for x, z, on in ((x0 + r, z1 - r, top), (x1 - r, z1 - r, top), (x0 + r, z0 + r, bottom), (x1 - r, z0 + r, bottom)):
        if on:
            body = body.union(shapely.Point(x, z).buffer(r, quad_segs=quad))
    return body.simplify(0.003)


def lancet(x, w, z0, z1, steps=4):
    """Pointed opening, w wide, centred at x."""
    r, rise = w, w * 0.866
    a = np.linspace(0, np.pi / 3, steps + 1)
    right = [(x - w / 2 + r * np.cos(t), z1 - rise + r * np.sin(t)) for t in a]
    left = [(x + w / 2 - r * np.cos(t), z1 - rise + r * np.sin(t)) for t in a[::-1][1:]]
    return shapely.Polygon([(x - w / 2, z0), (x + w / 2, z0), *right, *left])


def painted(b, w, shapes, d=0.03, **kw):
    """Flat areas of colour on a wall, [(shape, colour)...]; later ones lie on top and hide what is under them."""
    over = shapely.Polygon()
    for shape, color in reversed(list(shapes)):
        w.plate(b, shape.difference(over), d, d, color=color, **kw)
        over = over.union(shape)
    return b


def flood(y0, y1, low, high=0.0, power=1.0):
    """Light on a wall that falls from `low` kcd/m2 at height y0 to `high` at y1."""
    def light(p):
        t = np.clip((p[:, 1] - y0) / (y1 - y0), 0, 1) ** power
        return low + (high - low) * t
    return light
