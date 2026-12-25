"""Shared parts of rolling stock: the shell of a body, trucks, wheels, couplers, ladders and rails.

Cars face -Z, x is to the right, y = 0 is the top of the rail, z = 0 the middle between the couplers. Painted parts carry
the number of a column in the table of paint (paint.py) instead of a colour of their own.
"""

import mapbox_earcut as earcut
import numpy as np
import shapely

from mesh_format import LAMP, MATTE, METAL, PAINT, RUBBER, MeshBuilder

# Materials that only src/render/shaders/stock.frag.glsl knows, beside those of mesh_format.py.
BOX_RIBS, RACK, FLUTED, IRON, STEEL, COAL, SCRAP, WRAP, GRILLE, TREAD, COILS, CLOTH, BOARDS, VARNISH, ADVERT, ROLLSIGN, PANE, LUMBER, BULB = range(50, 69)
# Columns of the paint table.
BODY, ROOF, FRAME, TRUCK, RAIL, NOSE, DOOR, LOAD, LOAD2, POST, INNER, SEAT, CEILING, STRIPE, LETTER = range(1, 16)
# Flags of a part: outer skin with livery and lettering; thinner than a pixel from afar; turns with its axle; lit by the lamps inside.
SKIN, THIN, TURN, INSIDE = 16, 32, 64, 128

DARK = (34, 33, 32)
LINE = 0.876  # height of the couplers


class Stock(MeshBuilder):
    """A MeshBuilder with a level of detail, and with the shapes that cars are made of."""

    def __init__(self, name, lod=0):
        super().__init__(name)
        self.lod = lod
        self.lamps = []
        self.marks = {}

    @property
    def triangles(self):
        return sum(len(i) for i in self.i)

    def merge(self, other, offset=(0, 0, 0), yaw=0.0, scale=1.0):
        """Copies another model in. Parts keep their numbers, axles move along."""
        c, s, o = np.cos(yaw), np.sin(yaw), np.asarray(offset, float)
        turn = lambda v: np.stack([v[:, 0] * c - v[:, 2] * s, v[:, 1], v[:, 0] * s + v[:, 2] * c], 1)
        for p, n, col, g, uv, i in zip(other.p, other.n, other.c, other.g, other.uv, other.i):
            self.p.append(np.concatenate([turn(p[:, :3] * scale) + o, p[:, 3:]], 1))
            self.n.append(turn(n))
            self.c.append(col)
            self.g.append(g)
            self.uv.append(np.where((p[:, 3:].astype(int) & TURN) > 0, uv + (o[2], 0), uv))
            self.i.append(i + self.count)
        self.count += other.count
        return self

    # Shapes --------------------------------------------------------------------
    def skin(self, rings, crease=32.0, cols=None, caps=(False, False), cap=None, flip=False, **kw):
        """A surface through rings of points. Every ring runs up the right side, over the roof and down the left side; the
        rings follow each other from front to back. cols: settings for single stretches of the ring, by number."""
        g = np.asarray(rings, float)
        m, n = g.shape[:2]
        a, b, c, d = g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]
        face = np.cross(c - a, d - b)
        size = np.linalg.norm(face, axis=2, keepdims=True)
        face = face / np.maximum(size, 1e-9)
        face[size[..., 0] < 1e-9] = 0
        limit = np.cos(np.radians(crease))
        for j in range(n - 1):
            pos, nrm, tri = [], [], []
            for i in range(m - 1):
                f = face[i, j]
                if not f.any():
                    continue
                k = len(pos)
                for di, dj in ((0, 0), (0, 1), (1, 1), (1, 0)):
                    v = np.zeros(3)
                    for p in (i + di - 1, i + di):
                        for q in (j + dj - 1, j + dj):
                            if 0 <= p < m - 1 and 0 <= q < n - 1 and face[p, q] @ f > limit:
                                v += face[p, q] * size[p, q]
                    pos.append(g[i + di, j + dj])
                    nrm.append(v / max(np.linalg.norm(v), 1e-9))
                tri += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
            if not pos:
                continue
            pos, nrm, tri = np.array(pos), np.array(nrm), np.array(tri)
            if flip:
                nrm, tri = -nrm, tri[:, ::-1]
            self.add(pos, nrm, tri, uv=np.stack([pos[:, 2] + 40, np.maximum(pos[:, 1], 0)], 1), **{**kw, **((cols or {}).get(j) or {})})
        for want, ring, sign in ((caps[0], g[0], -1), (caps[1], g[-1], 1)):
            if want:
                self.lid(ring, sign, **{**kw, **(cap or {})})
        return self

    def lid(self, ring, sign, **kw):
        """Closes a ring of points that lie in one plane across the car."""
        q = np.asarray(ring, float)
        t = earcut.triangulate_float64(q[:, :2], np.array([len(q)], np.uint32)).reshape(-1, 3)
        e = np.cross(q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]])[:, 2]
        t = np.where((e * sign < 0)[:, None], t[:, ::-1], t)
        return self.add(q, np.tile([0, 0, sign], (len(q), 1)), t, uv=np.stack([q[:, 0] + 8, np.maximum(q[:, 1], 0)], 1), **kw)

    def slab(self, polygon, lo, hi, axis="x", sides=(True, True), **kw):
        """A plate cut from a shapely polygon: (z, y) for plates that stand along the car, (x, y) across it, (x, z) lying."""
        for g in getattr(polygon, "geoms", [polygon]):
            if g.is_empty:
                continue
            g = shapely.geometry.polygon.orient(g)
            rings = [np.asarray(r.coords)[:-1] for r in (g.exterior, *g.interiors)]
            flat = np.concatenate(rings)

            def place(q, h):
                h = np.full(len(q), h)
                return np.stack({"x": (h, q[:, 1], q[:, 0]), "z": (q[:, 0], q[:, 1], h), "y": (q[:, 0], h, q[:, 1])}[axis], 1)

            t = earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
            k = "xyz".index(axis)
            for want, h, sign in ((sides[0], lo, -1), (sides[1], hi, 1)):
                if want:
                    p = place(flat, h)
                    e = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])[:, k]
                    n = np.zeros(3)
                    n[k] = sign
                    self.add(p, np.tile(n, (len(p), 1)), np.where((e * sign < 0)[:, None], t[:, ::-1], t), uv=flat - flat.min(0), **kw)
            for r in rings:
                for a, b in zip(r, np.roll(r, -1, 0)):
                    v = np.concatenate([place(np.array([a, b]), lo), place(np.array([b, a]), hi)])
                    out = np.cross(v[1] - v[0], v[2] - v[0])
                    # The outline runs counter-clockwise, so outwards is to the right of it.
                    side = np.array([(b - a)[1], -(b - a)[0]])
                    want = place(side[None], 0.0)[0]
                    want[k] = 0
                    self.flat(v, [(0, 1, 2, 3) if out @ want > 0 else (3, 2, 1, 0)], **kw)
        return self

    def rod(self, pts, r=0.017, slot=RAIL, mat=PAINT, **kw):
        """A thin rail or rung: four sides near by, nothing in the coarser levels. The shader keeps it a pixel wide."""
        if self.lod:
            return self
        pts = np.asarray(pts, float)
        for a, b in zip(pts, pts[1:]):
            d = (b - a) / max(np.linalg.norm(b - a), 1e-9)
            s = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0))
            s /= np.linalg.norm(s)
            u = np.cross(s, d)
            o = np.array([s, u, -s, -u])
            pos = np.concatenate([a + o * r, b + o * r])
            tri = [t for j in range(4) for t in ((j, (j + 1) % 4, (j + 1) % 4 + 4), (j, (j + 1) % 4 + 4, j + 4))]
            e = np.cross(pos[tri[0][1]] - pos[tri[0][0]], pos[tri[0][2]] - pos[tri[0][0]])
            if e @ (o[0] + o[1]) < 0:
                tri = [t[::-1] for t in tri]
            self.add(pos, np.concatenate([o, o]), tri, part=slot | THIN, mat=mat, uv=np.full((8, 2), r * 32), **kw)
        return self

    def ladder(self, x, z0, z1, y0, y1, step=0.42, **kw):
        """Rungs on the side of a car, between two stiles."""
        if self.lod:
            return self
        n = max(2, int(round((y1 - y0) / step)))
        for z in (z0, z1):
            self.rod([(x, y0, z), (x, y1, z)], 0.014, **kw)
        for y in np.linspace(y0 + 0.08, y1 - 0.05, n):
            self.rod([(x, y, z0), (x, y, z1)], 0.012, **kw)
        return self

    def end_ladder(self, z, x0, x1, y0, y1, step=0.42, **kw):
        """The same across the end of a car."""
        if self.lod:
            return self
        for y in np.linspace(y0 + 0.08, y1 - 0.05, max(2, int(round((y1 - y0) / step)))):
            self.rod([(x0, y, z), (x1, y, z)], 0.012, **kw)
        for x in (x0, x1):
            self.rod([(x, y0, z), (x, y1, z)], 0.014, **kw)
        return self

    def cylinder(self, a, b, r, sides=12, caps=True, r1=None, **kw):
        """A straight round piece between two points."""
        return self.tube(np.array([a, b], float), [r, r if r1 is None else r1], sides=sides, caps=caps, **kw)

    # Running gear --------------------------------------------------------------
    def wheel(self, side, z, r, sides=16, x=0.717, **kw):
        """One wheel with its flange inside. It turns with the metres the car has run: see TURN in stock.vert.glsl."""
        rows = [(x - 0.040, r + 0.024), (x - 0.010, r + 0.024), (x + 0.005, r), (x + 0.105, r - 0.004), (x + 0.105, r - 0.065), (x + 0.060, r - 0.085), (x + 0.075, 0.15), (x + 0.115, 0.13), (x + 0.115, 0.0)]
        if self.lod:
            rows, sides = [(x - 0.03, r), (x + 0.105, r), (x + 0.105, 0.0)], 8
        ang = np.arange(sides + 1) * 2 * np.pi / sides
        pos, nrm, tri = [], [], []
        for (x0, r0), (x1, r1) in zip(rows, rows[1:]):
            d = np.array([x1 - x0, r1 - r0])
            nx, nr = -d[1] / np.hypot(*d), d[0] / np.hypot(*d)
            k = len(pos)
            for xx, rr in ((x0, r0), (x1, r1)):
                for t in ang:
                    pos.append((side * xx, r + rr * np.cos(t), z + rr * np.sin(t)))
                    nrm.append((side * nx, nr * np.cos(t), nr * np.sin(t)))
            for j in range(sides):
                q = (k + j, k + j + 1, k + j + sides + 2, k + j + sides + 1)
                for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    p = np.array([pos[v] for v in t])
                    tri.append(t if np.cross(p[1] - p[0], p[2] - p[0]) @ np.array([nrm[v] for v in t]).sum(0) >= 0 else t[::-1])
        return self.turning(pos, nrm, tri, z, r, mat=STEEL, **kw)

    def turning(self, pos, nrm, tri, z, r, **kw):
        """Adds something that turns about the axle at z. The place of the axle travels in uv, its height in the last byte."""
        kw.setdefault("color", (70, 62, 56))
        self.add(pos, nrm, tri, part=TURN | kw.pop("slot", 0), uv=np.tile([z + 32, 0], (len(pos), 1)), **kw)
        self.g[-1][:, 3] = round(r * 200)
        return self

    def axle(self, z, r, reach=1.0, sides=16, box=True):
        """Two wheels, the axle between them and the round covers of its bearings."""
        for s in (-1, 1):
            self.wheel(s, z, r, sides)
            if box and not self.lod:
                ang = np.arange(9) * np.pi / 4
                o = np.stack([np.zeros(9), np.cos(ang), np.sin(ang)], 1)
                c = np.array([0, r, z])
                rim = np.concatenate([c + o * 0.10 + (s * (reach + 0.06), 0, 0), c + o * 0.085 + (s * (reach + 0.15), 0, 0), [c + (s * (reach + 0.15), 0, 0)]])
                nrm = np.concatenate([o, o, [(s, 0, 0)]])
                tri = [t for j in range(8) for t in ((j, j + 1, j + 10), (j, j + 10, j + 9), (j + 9, j + 10, 18))]
                self.turning(rim, nrm, tri if s > 0 else [t[::-1] for t in tri], z, r, mat=IRON, color=(92, 84, 74))
        if not self.lod:
            self.cylinder((-0.7, r, z), (0.7, r, z), 0.08, 6, False, color=DARK, mat=IRON)
        return self

    def coupler(self, end, out, y=LINE, hose=True):
        """Knuckle coupler from the end sill to its face at the end of the car, and the air hose beside it."""
        s = np.sign(out)
        if self.lod > 1:
            return self
        self.box((0, y, (end + out) / 2 - s * 0.05), (0.14, 0.17, abs(out - end) + 0.1), color=(66, 52, 42), mat=IRON)
        if self.lod:
            return self
        for x, w, z, d in ((-0.13, 0.13, out - s * 0.10, 0.24), (0.12, 0.14, out - s * 0.15, 0.20)):
            self.box((x * s, y, z), (w, 0.26, d), yaw=0.12 * s, color=(66, 52, 42), mat=IRON)
        if hose:
            x = 0.42 * s
            self.rod([(x, y - 0.10, end), (x, y - 0.16, end + s * 0.12), (x * 0.86, y - 0.42, end + s * 0.24), (x * 0.45, y - 0.50, out)], 0.028, slot=0, mat=RUBBER, color=(24, 24, 24))
        return self

    def handbrake(self, x, y, z, s):
        """The wheel of the hand brake on the end of a car."""
        if self.lod:
            return self
        ang = np.arange(9) * np.pi / 4
        self.rod([(x + 0.27 * np.cos(a), y + 0.27 * np.sin(a), z + s * 0.10) for a in ang], 0.014)
        for a in (0.0, np.pi / 2):
            self.rod([(x - 0.27 * np.cos(a), y - 0.27 * np.sin(a), z + s * 0.10), (x + 0.27 * np.cos(a), y + 0.27 * np.sin(a), z + s * 0.10)], 0.012)
        self.box((x, y, z + s * 0.05), (0.22, 0.30, 0.08), part=FRAME, mat=PAINT)
        return self


# Trucks -----------------------------------------------------------------------------------------------------------------

poly = shapely.Polygon


def freight_truck(m, z=0.0, base=0.90625, r=0.455, sides=16):
    """Three pieces of cast steel: two side frames and a bolster on springs, as under nearly every freight car."""
    if m.lod > 1:
        return m.box((0, 0.46, z), (2.05, 0.62, 2.45), skip=("+y", "-y"), color=(42, 38, 34), mat=IRON)
    for s in (-1, 1):
        m.axle(z + s * base, r, 1.0, sides)
    out = [(-1.17, 0.36), (-1.15, 0.62), (-0.86, 0.68), (-0.45, 0.83), (0.45, 0.83), (0.86, 0.68), (1.15, 0.62), (1.17, 0.36), (1.06, 0.34), (1.04, 0.44), (0.78, 0.44), (0.74, 0.33), (0.42, 0.19), (-0.42, 0.19), (-0.74, 0.33), (-0.78, 0.44), (-1.04, 0.44), (-1.06, 0.34)]
    frame = poly(out)
    if m.lod:
        frame = poly([out[k] for k in (0, 2, 3, 4, 5, 7, 12, 13)])
    else:
        frame -= poly([(-0.32, 0.30), (0.32, 0.30), (0.32, 0.70), (-0.32, 0.70)]) | poly([(-0.42, 0.33), (-0.42, 0.70), (-0.68, 0.60), (-0.68, 0.44)]) | poly([(0.42, 0.33), (0.42, 0.70), (0.68, 0.60), (0.68, 0.44)])
    frame = shapely.affinity.translate(frame, z)
    for s in (-1, 1):
        m.slab(frame, *sorted((s * 0.93, s * 1.07)), sides=(s < 0 or m.lod == 0, s > 0 or m.lod == 0), part=TRUCK, mat=IRON)
        if not m.lod:
            for k in (-0.20, 0.0, 0.20):
                m.cylinder((s * 1.0, 0.30, z + k), (s * 1.0, 0.56, z + k), 0.085, 7, False, part=TRUCK, mat=IRON)
            m.box((s * 1.0, 0.63, z), (0.30, 0.16, 0.42), part=TRUCK, mat=IRON)
    if not m.lod:
        m.box((0, 0.62, z), (1.9, 0.26, 0.36), part=TRUCK, mat=IRON)
        for s in (-1, 1):
            m.box((0, 0.36, z + s * 0.36), (1.5, 0.10, 0.10), color=DARK, mat=IRON)
    return m


def engine_truck(m, z=0.0, axles=3, base=1.96875, r=0.535):
    """Truck of a road engine: long welded frame, coil springs beside every axle box, brake cylinders and sand pipes."""
    if m.lod > 1:
        return m.box((0, 0.60, z), (2.5, 0.80, 2 * base + 1.0), skip=("+y",), color=(46, 43, 40), mat=IRON)
    at = [z + base * k for k in ((-1, 0, 1) if axles == 3 else (-1, 1))]
    for a in at:
        m.axle(a, r, 1.02, 18)
    L = base + 0.62
    top = [(-L, 0.74), (-L + 0.10, 0.98), (-base + 0.42, 0.98), (-base + 0.62, 0.86), (base - 0.62, 0.86), (base - 0.42, 0.98), (L - 0.10, 0.98), (L, 0.74)]
    low = [(L - 0.16, 0.62), (base - 0.30, 0.66), (base - 0.55, 0.52), (-base + 0.55, 0.52), (-base + 0.30, 0.66), (-L + 0.16, 0.62)]
    frame = shapely.affinity.translate(poly(top + low), z)
    for s in (-1, 1):
        m.slab(frame, *sorted((s * 1.02, s * 1.20)), sides=(s < 0 or m.lod == 0, s > 0 or m.lod == 0), part=TRUCK, mat=IRON)
        for a in at:
            m.box((s * 1.14, r, a), (0.26, 0.34, 0.36), part=TRUCK, mat=IRON, skip=("-x" if s > 0 else "+x",))
            if m.lod:
                continue
            m.cylinder((s * 1.27, r, a), (s * 1.36, r, a), 0.12, 10, True, part=TRUCK, mat=IRON)
            for k in (-0.29, 0.29):
                m.cylinder((s * 1.13, r - 0.12, a + k), (s * 1.13, 0.80, a + k), 0.085, 7, False, part=TRUCK, mat=IRON)
        if m.lod:
            continue
        for a, b in zip(at, at[1:]):
            c = (a + b) / 2
            m.cylinder((s * 1.24, 0.90, c - 0.22), (s * 1.24, 0.90, c + 0.24), 0.10, 8, True, part=TRUCK, mat=IRON)
            m.box((s * 1.22, 0.66, c), (0.10, 0.22, 0.60), part=TRUCK, mat=IRON)
        m.beam((s * 1.27, 0.98, at[0] + 0.55), (s * 1.27, r, at[0] + 0.22), 0.07, 0.07, part=TRUCK, mat=IRON)
        for a in (at[0] - r - 0.10, at[-1] + r + 0.10):
            m.rod([(s * 0.76, 0.95, a), (s * 0.76, 0.12, a - np.sign(a - z) * 0.05)], 0.022, slot=TRUCK, mat=IRON)
    if not m.lod:
        m.box((0, 0.72, z), (2.0, 0.30, 0.55), part=TRUCK, mat=IRON)
        for a, b in zip(at, at[1:]):
            m.box((0, 0.58, (a + b) / 2 + 0.2), (1.3, 0.55, 0.7), color=DARK, mat=IRON)
    return m


def switcher_truck(m, z=0.0):
    """Two axles, wheels of 40 inches, a frame that dips between them and long swing hangers with leaf springs."""
    base, r = 1.375, 0.51
    if m.lod > 1:
        return m.box((0, 0.58, z), (2.4, 0.76, 3.8), skip=("+y",), color=(46, 43, 40), mat=IRON)
    for s in (-1, 1):
        m.axle(z + s * base, r, 1.02, 18)
    half = [(0, 0.80), (0.70, 0.80), (0.98, 0.98), (1.95, 0.98), (2.02, 0.72), (1.72, 0.66), (1.10, 0.66), (0.86, 0.50), (0, 0.50)]
    frame = shapely.affinity.translate(poly(half + [(-a, b) for a, b in half[::-1]]).buffer(0), z)
    for s in (-1, 1):
        m.slab(frame, *sorted((s * 1.02, s * 1.18)), sides=(s < 0 or m.lod == 0, s > 0 or m.lod == 0), part=TRUCK, mat=IRON)
        for k in (-1, 1):
            m.box((s * 1.13, r, z + k * base), (0.26, 0.34, 0.34), part=TRUCK, mat=IRON)
            if not m.lod:
                m.cylinder((s * 1.27, r, z + k * base), (s * 1.34, r, z + k * base), 0.12, 10, True, part=TRUCK, mat=IRON)
                for j in (-0.27, 0.27):
                    m.cylinder((s * 1.13, r - 0.12, z + k * base + j), (s * 1.13, 0.76, z + k * base + j), 0.08, 7, False, part=TRUCK, mat=IRON)
                m.box((s * 1.24, 0.60, z + k * 0.52), (0.07, 0.72, 0.10), part=TRUCK, mat=IRON)
                m.cylinder((s * 1.20, 0.92, z + k * 0.75), (s * 1.20, 0.92, z + k * 1.05), 0.10, 8, True, part=TRUCK, mat=IRON)
        if not m.lod:
            m.beam((s * 1.24, 0.30, z - 0.62), (s * 1.24, 0.30, z + 0.62), 0.09, 0.09, part=TRUCK, mat=IRON, caps=True)
            m.box((s * 1.14, 0.41, z), (0.12, 0.13, 1.1), part=TRUCK, mat=IRON)
    if not m.lod:
        m.box((0, 0.66, z), (2.0, 0.30, 0.6), part=TRUCK, mat=IRON)
    return m


def coach_truck(m, z=0.0, base=1.28125, r=0.455):
    """Truck of a passenger car: frame outside the wheels, air bellows on top, disc brakes."""
    if m.lod > 1:
        return m.box((0, 0.52, z), (2.3, 0.72, 3.4), skip=("+y",), color=(52, 50, 48), mat=IRON)
    for s in (-1, 1):
        m.axle(z + s * base, r, 1.0, 18)
    half = [(0, 0.62), (0.85, 0.62), (1.05, 0.70), (1.60, 0.70), (1.66, 0.56), (1.52, 0.42), (1.02, 0.42), (0.80, 0.34), (0, 0.34)]
    frame = shapely.affinity.translate(poly(half + [(-a, b) for a, b in half[::-1]]).buffer(0), z)
    for s in (-1, 1):
        m.slab(frame, *sorted((s * 0.98, s * 1.16)), sides=(s < 0 or m.lod == 0, s > 0 or m.lod == 0), part=TRUCK, mat=IRON)
        m.cylinder((s * 1.05, 0.62, z), (s * 1.05, 0.92, z), 0.28, 12 if not m.lod else 6, True, color=(28, 28, 28), mat=RUBBER)
        if not m.lod:
            for k in (-1, 1):
                m.cylinder((s * 1.22, 0.60, z + k * 0.55), (s * 1.22, 1.02, z + k * 0.80), 0.045, 6, True, part=TRUCK, mat=METAL)
                m.cylinder((s * 0.42, r, z + k * base), (s * 0.52, r, z + k * base), 0.30, 14, True, color=(120, 116, 110), mat=METAL)
    if not m.lod:
        m.box((0, 0.60, z), (2.0, 0.24, 0.7), part=TRUCK, mat=IRON)
    return m


# Lamps ------------------------------------------------------------------------------------------------------------------


def lamp(m, at, r, facing=-1, color=(255, 250, 238), light=6.0, prog=0, rim=0.03):
    """Round lamp in a ring. light: thousands of candela per square metre as painted; the glare itself is added by the program."""
    x, y, z = at
    if m.lod < 2:
        n = 14 if m.lod == 0 else 8
        ang = np.arange(n) * 2 * np.pi / n
        ring = np.stack([x + r * np.cos(ang), y + r * np.sin(ang), np.full(n, z)], 1)
        tri = [(j, (j + 1) % n, n) if facing > 0 else ((j + 1) % n, j, n) for j in range(n)]
        m.add(np.concatenate([ring, [(x, y, z)]]), np.tile([0, 0, facing], (n + 1, 1)), tri, color=color, mat=LAMP, light=light, prog=prog)
        if m.lod == 0:
            m.cylinder((x, y, z - facing * 0.10), (x, y, z + facing * 0.02), r + rim, n, False, color=(40, 40, 40), mat=MATTE)
    return m
