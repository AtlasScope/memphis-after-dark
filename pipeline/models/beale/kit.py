"""Parts of an old commercial street: sash windows, iron shopfronts, corbelled brick, awnings, sign brackets.

A Front is one street wall. Its own coordinates are s (metres along the wall, from the left as one stands before it),
y (metres above the pavement at its door) and out (metres towards the street). Openings are real: the wall is cut, the
glass stands behind the brick. What nobody sees from the next corner goes to the fine mesh.
"""
import json
from pathlib import Path

import mapbox_earcut as earcut
import numpy as np
import shapely
from shapely import affinity

import arch
from mesh_format import BRICK, CONCRETE, FLATS, LAMP, MATTE, METAL, PAINT, STONE, TURF, WAREHOUSE, WITH_LAMPS, MeshBuilder, lettering

HERE = Path(__file__).resolve().parent
SITES = json.loads((HERE / "sites.json").read_text())
SITE = SITES["buildings"]
SUNK = 1.5  # metres the walls reach below the pavement


def pushed(ring, moves):
    """An outline with some walls moved outwards; a corner stays where its two walls meet."""
    r = np.asarray(ring, float)
    t = np.roll(r, -1, 0) - r
    t /= np.hypot(*t.T)[:, None]
    o = np.stack([t[:, 1], -t[:, 0]], 1) * (1 if shapely.LinearRing(r).is_ccw else -1)
    d = np.array([moves.get(str(k), 0.0) for k in range(len(r))])
    out = r.copy()
    for k in range(len(r)):
        j = k - 1
        if abs(t[j][0] * t[k][1] - t[j][1] * t[k][0]) < 0.3:
            out[k] += o[k] * d[k] if d[k] > d[j] else o[j] * d[j]
        else:
            out[k] += np.linalg.solve([o[j], o[k]], [d[j], d[k]])
    return out.round(3).tolist()


for _key, _moves in SITES["front_lines"].items():
    SITE[_key]["ring"] = pushed(SITE[_key]["ring"], _moves)

GLASS_DARK = (30, 34, 38)
BLACK = (28, 28, 30)
IRON = (46, 48, 50)
STEEL = (120, 124, 126)
WHITE = (226, 224, 214)


class Mesh(MeshBuilder):
    """The shared builder, with the thousands of small faces of this street handled together instead of one by one."""

    def flat(self, verts, faces, **kw):
        if any(np.ndim(kw.get(k)) > (k == "color") for k in ("color", "light", "ao")):
            return super().flat(verts, faces, **kw)
        v = np.asarray(verts, float)
        for n in sorted({len(f) for f in faces}):
            q = v[np.array([f for f in faces if len(f) == n])]
            nn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
            m = np.linalg.norm(nn, axis=1)
            q, nn = q[m > 1e-12], nn[m > 1e-12] / m[m > 1e-12][:, None]
            if not len(q):
                continue
            t = np.stack([-nn[:, 2], np.zeros(len(nn)), nn[:, 0]], 1)
            k = np.linalg.norm(t, axis=1, keepdims=True)
            t = np.where(k < 1e-3, [1.0, 0.0, 0.0], t / np.maximum(k, 1e-9))
            bt = np.cross(nn, t)
            turn = np.where(bt[:, 1:2] < 0, -1.0, 1.0)
            uv = np.stack([np.einsum("mnk,mk->mn", q, t * turn), np.einsum("mnk,mk->mn", q, bt * turn)], -1)
            uv -= uv.min(1, keepdims=True)
            fan = np.array([(0, i, i + 1) for i in range(1, n - 1)])
            self.add(q.reshape(-1, 3), np.repeat(nn, n, 0), (fan[None] + np.arange(len(q))[:, None, None] * n).reshape(-1, 3), uv=uv.reshape(-1, 2), **kw)
        return self


class Block:
    """A main and a fine mesh for neighbours, placed relative to one origin so that positions stay precise."""

    def __init__(self, name, origin):
        self.origin = np.asarray(origin, float)
        self.m, self.f = Mesh(name), Mesh(name + ".fine")
        self.places, self.plans = [], []

    def rel(self, ring):
        return np.asarray(ring, float) - self.origin

    def ground(self, y):
        self.m.ground = self.f.ground = y

    def place(self, key, name, detail, ring=None, top=8.0, basis="measured", base=None):
        s = SITE.get(key, {})
        base = s.get("pavement", 18.0) if base is None else base
        self.places.append({"id": f"beale-{key.replace('_', '-')}", "name": name, "detail": detail, "basis": basis, "ring": ring if ring is not None else s["ring"], "base": base - 0.5, "top": base + top})


# Street walls with their openings, so that the signs can throw coloured light on them (neon.bake_wall)
LIT = []


def rect(s0, y0, s1, y1):
    return shapely.box(s0, y0, s1, y1)


def arched(s, w, y0, y1, rise, steps=8):
    return arch.arch_shape(s, w, y0, y1, rise, steps)


class Front:
    def __init__(self, block, a, c, y):
        self.block = block
        self.a, self.c = block.rel(a), block.rel(c)
        self.y = float(y)
        d = self.c - self.a
        self.length = float(np.hypot(*d))
        self.t = d / self.length
        self.o = np.array([self.t[1], -self.t[0]])
        self.right = np.array([self.t[0], 0.0, -self.t[1]])
        self.face = np.array([self.o[0], 0.0, -self.o[1]])
        self.yaw = float(np.arctan2(-self.t[1], self.t[0]))
        self.m, self.f = block.m, block.f

    @classmethod
    def of(cls, block, key, edge=None, y=None):
        """The street wall of a building in the table, or another of its walls."""
        s = SITE[key]
        r = s["ring"]
        k = s["front"] if edge is None else edge
        return cls(block, r[k], r[(k + 1) % len(r)], s["pavement"] if y is None else y)

    def part(self, s0, s1, out=0.0):
        """A stretch of this front as a front of its own."""
        g = Front.__new__(Front)
        g.__dict__.update(self.__dict__)
        g.a, g.c = self.plan(s0, out), self.plan(s1, out)
        g.length = s1 - s0
        return g

    def plan(self, s, out=0.0):
        return self.a + self.t * s + self.o * out

    def foot(self, s, out=0.0):
        """How far the ground before (or behind) this front lies above its foot: the street falls along every one of them."""
        return float(self.block.floor(*(self.plan(s, out) + self.block.origin))) - self.y

    def at(self, s, y, out=0.0):
        p = self.plan(s, out)
        return np.array([p[0], y + self.y, -p[1]])

    def world(self, s, y, out=0.0):
        """The same point in the scene, for the lamps, which are not kept per block."""
        return self.at(s, y, out) + [self.block.origin[0], 0.0, -self.block.origin[1]]

    def shops(self, y1, holes, spans, top, color, mat=BRICK, depth=0.2, y0=-SUNK, worn=1.0, **kw):
        """The whole street wall in one piece: windows above, wide openings for the shopfronts below."""
        holes = [*holes, *[rect(a, y0 - 0.1, c, t) for (a, c), t in zip(spans, top if isinstance(top, (list, tuple)) else [top] * len(spans))]]
        if mat == BRICK and worn:
            self.weather(y1, holes, color, worn)
        return self.wall(y0, y1, holes, depth, color=color, mat=mat, **kw)

    def weather(self, y1, holes, color, amount=1.0):
        """A century of repairs: fields of other brick, soot under the cornice, rain streaks below the sills."""
        rng = np.random.default_rng(int(abs(self.a[0] * 13.7 + self.a[1] * 7.1 + self.length * 101)))
        L = self.length
        free = rect(0.05, 0.1, L - 0.05, y1 - 0.05).difference(shapely.union_all([h.buffer(0.05) for h in holes]))
        bx, by = 0.215, 0.075
        tone = lambda k, warm=0.0: tuple(np.clip(np.array(color, float) * k * (1 + np.array([warm, 0, -warm])), 0, 255))
        for _ in range(int(L * y1 / 9 * amount)):
            x, y = round(rng.uniform(0, L) / bx) * bx, round((rng.uniform(1.0, y1) + SUNK) / by) * by - SUNK
            w, rows = 2 * bx * round(rng.uniform(0.5, 2.4) / bx / 2), int(rng.integers(3, 16))
            bits = []
            for r in range(rows):  # the edge of a repair follows the bond
                a, c = x - w / 2 + bx * (rng.integers(0, 3) / 2 + 0.5 * (r % 2)), x + w / 2 + bx * (rng.integers(0, 3) / 2 + 0.5 * (r % 2))
                bits.append(rect(a, y + r * by * 2, c, y + (r + 1) * by * 2))
            self.sheet(self.f, shapely.union_all(bits).intersection(free), 0.006, color=tone(rng.choice([0.78, 0.84, 0.9, 1.1, 1.16]), rng.uniform(-0.08, 0.08)), mat=BRICK, uv0=(0.0, -SUNK))
        for h in holes:
            x0, y0, x1, _ = h.bounds
            if y0 < 2.5:
                continue
            for x in (x0 + 0.06, x1 - 0.06):  # where the water runs off
                self.stain(x, y0 - 0.12, rng.uniform(0.22, 0.4), rng.uniform(0.5, 1.5), 0.66, color, free, 0.004)
        x = 0.3
        while x < L:
            w = rng.uniform(0.5, 1.6)
            self.stain(x + w / 2, y1 - 0.06, w, rng.uniform(0.5, 1.6), rng.uniform(0.62, 0.85), color, free, 0.003)
            x += w * rng.uniform(1.0, 1.8)
        return self

    def stain(self, x, y, w, h, k, color, free, out, mat=BRICK):
        """Dirt that water left: k times as bright as the wall at its upper edge, and gone at its sides and its foot."""
        while h > 0.25 and not free.contains(rect(x - w / 2, y - h, x + w / 2, y)):
            h *= 0.75
        if h <= 0.25:
            return
        p, c, uv = [], [], []
        for t in (0.0, 0.3, 0.65, 1.0):
            for u in (-1.0, -0.4, 0.4, 1.0):
                s, v = x + u * w / 2 * (1 - 0.55 * t), y - h * t
                p.append(self.at(s, v, out))
                uv.append((s, v + SUNK))  # the courses of the wall run on through it
                c.append(np.array(color, float) * (1 - (1 - k) * (abs(u) < 1) * (1 - t) ** 1.3))
        i = np.arange(16).reshape(4, 4)
        a, b, d, e = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
        self.f.add(np.array(p), np.tile(self.face, (16, 1)), np.concatenate([np.stack([a, e, d], 1), np.stack([a, d, b], 1)]), uv=np.array(uv), color=np.array(c), mat=mat)

    # Solids ---------------------------------------------------------------------
    def box(self, b, s0, s1, y0, y1, out0, out1, skip=("-z",), **kw):
        c = (self.at((s0 + s1) / 2, (y0 + y1) / 2, (out0 + out1) / 2))
        return b.box(c, (s1 - s0, y1 - y0, out1 - out0), yaw=self.yaw, skip=skip, **kw)

    def wall(self, y0, y1, holes=(), depth=0.22, behind=None, s0=0.0, s1=None, out=0.0, b=None, **kw):
        s1 = self.length if s1 is None else s1
        b = b or self.m
        a, c = self.plan(s0, out), self.plan(s1, out)
        if "color" in kw:
            LIT.append((self.part(s0, s1, out), [affinity.translate(h, -s0, 0) for h in holes], kw["color"], kw.get("mat") == BRICK, y0, y1))
        moved = [affinity.translate(h, -s0, self.y) for h in holes]
        if moved or behind:
            arch.cut_wall(b, a, c, y0 + self.y, y1 + self.y, moved, depth=depth, behind=behind, **kw)
        else:
            b.wall((a[0], -a[1]), (c[0], -c[1]), y0 + self.y, y1 + self.y, **kw)
        return self

    def sheet(self, b, shape, out=0.0, both=False, thick=0.0, edge=None, uv0=None, **kw):
        """A flat shape in (s, y) that stands `out` metres before the wall; thick gives it an edge down to out - thick.
        uv0: where the pattern of its material starts, else at the lower left corner of the shape."""

        for g in getattr(shape, "geoms", [shape]):
            if g.is_empty or g.geom_type != "Polygon" or g.area < 1e-6:
                continue
            g = shapely.geometry.polygon.orient(g)
            rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
            q = np.concatenate(rings)
            t = earcut.triangulate_float64(q, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
            e1, e2 = q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]]
            t = np.where((e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0] < 0)[:, None], t[:, ::-1], t)
            p = np.array([self.at(*k, out) for k in q])
            b.add(p, np.tile(self.face, (len(p), 1)), t, uv=q - (q.min(0) if uv0 is None else uv0), **kw)
            if both:
                p = np.array([self.at(*k, out - max(thick, 0.004)) for k in q])
                b.add(p, np.tile(-self.face, (len(p), 1)), t[:, ::-1], uv=q - q.min(0), **kw)
            if thick:
                col = dict(kw) | ({"color": edge} if edge is not None else {})
                for r in rings:
                    for i in range(len(r)):
                        u, v = r[i], r[(i + 1) % len(r)]
                        b.flat([self.at(*u, out - thick), self.at(*v, out - thick), self.at(*v, out), self.at(*u, out)], [(0, 1, 2, 3)], **col)
        return self

    def moulding(self, b, profile, y, s0=0.0, s1=None, caps=True, **kw):
        """A moulding along the wall: profile [(out, up)...] from the lower to the upper wall line."""
        s1 = self.length if s1 is None else s1
        for (o0, h0), (o1, h1) in zip(profile, profile[1:]):
            b.flat([self.at(s0, y + h0, o0), self.at(s1, y + h0, o0), self.at(s1, y + h1, o1), self.at(s0, y + h1, o1)], [(0, 1, 2, 3)], **kw)
        if caps:
            p = shapely.Polygon([*profile, (0, profile[-1][1]), (0, profile[0][1])]).buffer(0)
            for g in getattr(p, "geoms", [p]):
                if g.geom_type != "Polygon" or g.area < 1e-5:
                    continue
                q = np.asarray(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]
                tri = shapely.constrained_delaunay_triangles(g)
                for k in tri.geoms:
                    v = np.asarray(shapely.geometry.polygon.orient(k).exterior.coords)[:3]
                    b.flat([self.at(s1, y + h, o) for o, h in v][::-1], [(0, 1, 2)], **kw)
                    b.flat([self.at(s0, y + h, o) for o, h in v], [(0, 1, 2)], **kw)
                del q
        return self

    def band(self, y, h, out, s0=0.0, s1=None, b=None, **kw):
        s1 = self.length if s1 is None else s1
        return self.box(b or self.m, s0, s1, y, y + h, 0, out, **kw)

    def dentils(self, y, h, out, w, step, s0=0.0, s1=None, out0=0.0, **kw):
        s1 = self.length if s1 is None else s1
        n = max(1, int(round((s1 - s0) / step)))
        for k in range(n):
            c = s0 + (k + 0.5) * (s1 - s0) / n
            self.box(self.f, c - w / 2, c + w / 2, y, y + h, out0, out0 + out, skip=("-z", "+y"), **kw)
        return self

    def text(self, b, s, y, words, cap, font="archivo-black", out=0.0, depth=0.02, align="center", **kw):
        return b.text(words, self.at(s, y, out), right=self.right, cap=cap, font=font, depth=depth, align=align, **kw)

    def beam(self, b, p, q, w=0.04, h=0.04, **kw):
        """A straight bar between two points (s, y, out)."""
        return b.beam(self.at(*p), self.at(*q), w, h, **kw)

    def rod(self, b, pts, r=0.02, sides=5, **kw):
        return b.tube([self.at(*p) for p in pts], r, sides=sides, caps=False, **kw)


# Masses ---------------------------------------------------------------------------
def decks(key):
    """The flat roofs of a house as the survey found them: outline, and height over the pavement at any point. They fall to the back."""
    s = SITE[key]
    p = np.asarray(s["ring"], float)
    a, c = p[s["front"]], p[(s["front"] + 1) % len(p)]
    n = np.array([a[1] - c[1], c[0] - a[0]]) / np.hypot(*(c - a))
    n = -n if (p.mean(0) - a) @ n < 0 else n
    out = []
    for r in s.get("roofs") or [{"heights": [s["roof"], s["roof"]]}]:
        ring = np.asarray(r.get("ring", s["ring"]), float)
        t = (ring - a) @ n
        out.append((ring, lambda q, t=t, h=r["heights"]: h[0] + (h[1] - h[0]) * np.clip(((np.asarray(q, float) - a) @ n - t.min()) / np.ptp(t), 0, 1)))
    return out


def roof_at(key, e, n):
    """Height of the roof over the pavement at a place, for whatever stands on it."""
    p = shapely.Point(e, n)
    height = min(decks(key), key=lambda d: shapely.Polygon(d[0]).distance(p))[1]
    return float(height((e, n)))


def mass(block, key, roof, top, wall, mat=BRICK, skip=None, back=None, roof_color=(196, 196, 192), sides=None, coping=(150, 146, 138), thick=0.3, ring=None):
    """Side and back walls, roof and parapets; the street wall itself is drawn by the portrait of the house."""
    s = SITE[key]
    y = s["pavement"]
    skip = {s["front"]} if skip is None else set(skip)
    block.ground(y)
    b = block.m
    whole = np.asarray(ring if ring is not None else s["ring"], float)
    drawn = shapely.MultiLineString([whole[[i, (i + 1) % len(whole)]] for i in skip]) if skip else None
    # A house with measured roofs has one body for each of them.
    measured = ring is None and "roofs" in s
    for r, height in decks(key) if measured else [(whole, lambda q: np.full(len(q), roof))]:
        r = arch.ccw(r)
        p, h = block.rel(r), height(r)
        inner = arch.grow(p, -thick)
        hi = height(inner + block.origin[:2]) if measured else h
        n = len(p)
        rise = min(max(top - max(h[0], hi.max()), 0.12), 0.6) if measured else top - roof
        flat = np.stack([inner[:, 0], y + hi, -inner[:, 1]], 1)
        b.add(flat, np.tile([0.0, 1.0, 0.0], (n, 1)), earcut.triangulate_float64(inner, np.array([n], np.uint32)).reshape(-1, 3), roof_color, MATTE, ao=0.85)
        for i in range(n):
            j = (i + 1) % n
            street = drawn is not None and drawn.distance(shapely.Point((r[i] + r[j]) / 2)) < 0.05
            t0, t1 = (top, top) if street else (h[i] + rise, h[j] + rise)
            if not street:
                b.flat([arch.up(p[i], y - SUNK), arch.up(p[j], y - SUNK), arch.up(p[j], y + t1), arch.up(p[i], y + t0)], [(0, 1, 2, 3)], color=(back or wall) if sides is None else sides, mat=mat)
            b.flat([arch.up(inner[j], y + hi[j]), arch.up(inner[i], y + hi[i]), arch.up(inner[i], y + t0), arch.up(inner[j], y + t1)], [(0, 1, 2, 3)], color=(back or wall), mat=mat, ao=0.8)
            b.flat([arch.up(p[i], y + t0), arch.up(p[j], y + t1), arch.up(inner[j], y + t1), arch.up(inner[i], y + t0)], [(0, 1, 2, 3)], color=coping, mat=STONE)
    return block


def rooftop(block, key, roof, seed, density=1.6, extra=()):
    """Small machines on a club's roof: condensers, kitchen fans, vents."""
    s = SITE[key]
    rng = np.random.default_rng(seed)
    free = shapely.unary_union([shapely.Polygon(block.rel(r)).buffer(-1.6) for r, _ in decks(key)])
    if free.is_empty:
        return
    x0, y0, x1, y1 = free.bounds
    done = []
    for _ in range(int(free.area / 45 * density)):
        for _ in range(20):
            p = np.array([rng.uniform(x0, x1), rng.uniform(y0, y1)])
            if free.contains(shapely.Point(p)) and all(np.hypot(*(p - q)) > 2.2 for q in done):
                break
        else:
            continue
        done.append(p)
        y = s["pavement"] + (roof_at(key, *(p + block.origin)) if "roofs" in s else roof)
        kind = rng.integers(4)
        c = [(168, 170, 168), (190, 188, 180), (140, 144, 146), (176, 172, 160)][rng.integers(4)]
        b = block.m if kind < 2 else block.f
        if kind == 0:
            b.box((p[0], y + 0.75, -p[1]), (1.8, 1.1, 1.3), yaw=0.32, color=c, mat=PAINT)
            b.box((p[0], y + 0.12, -p[1]), (1.5, 0.24, 1.1), yaw=0.32, color=(80, 80, 78))
        elif kind == 1:
            b.box((p[0], y + 0.45, -p[1]), (0.9, 0.8, 0.9), yaw=0.32, color=c, mat=PAINT)
            block.f.lathe([(0.34, 0), (0.34, 0.06), (0.05, 0.06)], center=(p[0], y + 0.85, -p[1]), sides=10, color=(60, 62, 62), mat=PAINT)
        elif kind == 2:
            b.lathe([(0.28, 0), (0.28, 0.35), (0.42, 0.45), (0.42, 0.7), (0.0, 0.8)], center=(p[0], y, -p[1]), sides=10, color=(178, 180, 180), mat=METAL)
        else:
            b.lathe([(0.07, 0), (0.07, 0.7), (0.0, 0.7)], center=(p[0], y, -p[1]), sides=6, color=(120, 120, 116))


# Windows --------------------------------------------------------------------------
def pane(b, w, h, frame=WHITE, mull=(0, 0), bar=0.03, use=FLATS, level=None, blinds=0.45, arch_=0.0, seed=0.37, mirror=0.0, glass=GLASS_DARK, shop=False, cool=0.0):
    """One window that fills its opening; the number to pass as part=."""
    w, h = round(w * 20) / 20, round(h * 20) / 20
    return b.glazing(bay=w, storey=h, w=w * 0.998, h=h * 0.998, recess=0.0, mull=mull, bar=bar, frame=frame, glass=glass, use=use, level=level, blinds=blinds, arch=arch_, seed=seed, mirror=mirror, shop=shop, cool=cool)


def sash(fr, s, y0, w, h, frame=WHITE, lights=(1, 1), rise=0.0, sill=None, hood=None, depth=0.2, use=WAREHOUSE, level=0.006, trim=(200, 194, 180), out=0.0, blinds=0.45, seed=None, boarded=None, pair=1, stile=0.06, mat=STONE):
    """A double-hung window (or `pair` of them side by side). Returns its opening for Front.wall.

    lights: panes across and up in the upper sash. sill: how far a stone sill stands out. hood: "flat", "seg" or "round"
    mould over the head, in the colour `trim`.
    """
    b, f = fr.m, fr.f
    x0, x1, y1 = s - w / 2, s + w / 2, y0 + h
    hole = arched(s, w, y0, y1, rise) if rise else rect(x0, y0, x1, y1)
    back = out - depth
    if boarded is not None:
        fr.sheet(b, rect(x0, y0, x1, y1), back, color=boarded, mat=PAINT)
    else:
        part = pane(b, w / pair, h, frame, mull=(0, h / 2), bar=stile * 0.5, use=use, level=level, blinds=blinds, seed=0.37 if seed is None else seed)
        a, c = fr.plan(x0, back), fr.plan(x1, back)
        b.wall((a[0], -a[1]), (c[0], -c[1]), y0 + fr.y, y1 + fr.y, part=part, cols=pair, rows=1, color=frame, mat=PAINT)
    # Frame, meeting rail and glazing bars, proud of the glass
    kw = {"color": frame, "mat": PAINT}
    e = 0.035
    for k in range(pair):
        a0, a1 = x0 + k * w / pair, x0 + (k + 1) * w / pair
        fr.box(f, a0, a0 + stile, y0, y1, back, back + e, **kw)
        fr.box(f, a1 - stile, a1, y0, y1, back, back + e, **kw)
        fr.box(f, a0, a1, y0, y0 + stile * 1.3, back, back + e, **kw)
        if not rise:
            fr.box(f, a0, a1, y1 - stile, y1, back, back + e, **kw)
        fr.box(f, a0, a1, y0 + h / 2 - 0.025, y0 + h / 2 + 0.03, back, back + e + 0.02, **kw)
        for i in range(1, lights[0]):
            x = a0 + (a1 - a0) * i / lights[0]
            fr.box(f, x - 0.012, x + 0.012, y0 + h / 2, y1, back, back + 0.02, **kw)
        for j in range(1, lights[1]):
            v = y0 + h / 2 + h / 2 * j / lights[1]
            fr.box(f, a0, a1, v - 0.012, v + 0.012, back, back + 0.02, **kw)
    if rise:
        a = np.linspace(0, np.pi, 9)
        arc = lambda r0: [(s + np.cos(k) * (w / 2 - r0), y1 - rise + np.sin(k) * (rise - r0)) for k in a]
        fr.sheet(f, shapely.Polygon([*arc(0.0), *arc(stile)[::-1]]), back + e, **kw)
    if sill:
        fr.box(f, x0 - 0.08, x1 + 0.08, y0 - 0.12, y0, out - 0.05, out + sill, color=trim, mat=mat)
    if hood == "flat":
        fr.box(f, x0 - 0.1, x1 + 0.1, y1, y1 + 0.2, out, out + 0.05, color=trim, mat=mat)
    elif hood:
        r = rise if rise else 0.0
        a = np.linspace(0, np.pi, 11)
        arc = lambda g: [(s + np.cos(k) * (w / 2 + g), y1 - r + np.sin(k) * (r + g)) for k in a]
        ring = shapely.Polygon([*arc(0.0), *arc(0.19)[::-1]]).buffer(0)
        ears = [rect(x0 - 0.24, y1 - r - 0.16, x0, y1 - r), rect(x1, y1 - r - 0.16, x1 + 0.24, y1 - r)]
        fr.sheet(f, shapely.union_all([ring, *ears]), out + 0.09, thick=0.09, color=trim, mat=mat)
        if hood == "key":
            fr.sheet(f, shapely.Polygon([(s - 0.09, y1 - 0.02), (s + 0.09, y1 - 0.02), (s + 0.14, y1 + 0.27), (s - 0.14, y1 + 0.27)]), out + 0.14, thick=0.14, color=trim, mat=mat)
    return hole


def row(fr, xs, y0, w, h, **kw):
    """A row of equal windows; returns the openings."""
    return [sash(fr, x, y0, w, h, seed=0.11 + 0.29 * ((k * 5 + int(y0)) % 3), **kw) for k, x in enumerate(xs)]


# Shopfronts -----------------------------------------------------------------------
class Rooms:
    """Panes behind which a lit room can be seen; filled while the shopfronts are drawn, written out by neon.py."""

    panes = []

    @classmethod
    def add(cls, fr, s0, s1, y0, y1, out, place, look, open_=0.0):
        cls.panes.append({"a": fr.world(s0, y0, out), "right": fr.right * (s1 - s0), "h": y1 - y0, "face": fr.face, "place": place, "look": look, "open": open_, "floor": fr.y})


def iron_column(fr, s, y0, y1, r=0.075, color=(40, 74, 62), out=0.0, style="plain", accent=None):
    """Slim cast-iron column on a square foot with a small capital."""
    b, h = fr.f, y1 - y0
    c = fr.at(s, y0, out)
    kw = {"color": color, "mat": PAINT}
    b.box(c + [0, 0.17, 0], (r * 3.0, 0.34, r * 3.0), yaw=fr.yaw, skip=("-y",), **kw)
    prof = [(r * 1.35, 0.34), (r * 1.35, 0.42), (r * 1.05, 0.47), (r, 0.6), (r * 0.86, h - 0.42), (r * 1.15, h - 0.38), (r * 0.95, h - 0.32), (r * 1.6, h - 0.12)]
    b.lathe(prof, center=c, sides=8, **kw)
    b.box(c + [0, h - 0.06, 0], (r * 3.4, 0.12, r * 3.4), yaw=fr.yaw, **(kw | ({"color": accent} if accent else {})))
    if style == "spiral":
        for k in range(2):
            a = np.linspace(0, 2 * np.pi * 5, 41) + k * np.pi
            y = np.linspace(0.62, h - 0.45, 41)
            b.tube([c + [r * np.cos(q) * 0.98, v, r * np.sin(q) * 0.98] for q, v in zip(a, y)], 0.017, sides=4, caps=False, color=accent or color, mat=PAINT)


def door(fr, s0, s1, y1, out, color=(52, 40, 34), glass=0.62, place=None, look=None, leaves=1, bar=METAL, pull=(150, 140, 110), b=None, lit=True):
    """Door leaves with a glazed upper part and a kick plate. They start at the pavement, wherever that is, not at the foot of
    the front; doors on a terrace stay as they are."""
    b = b or fr.m
    w = (s1 - s0) / leaves
    low = fr.foot((s0 + s1) / 2, out + 0.15 if out < -0.5 else 0.15)
    low = low if abs(low) < 0.75 else 0.0
    for k in range(leaves):
        a0, a1 = s0 + k * w + 0.01, s0 + (k + 1) * w - 0.01
        gy = low + (y1 - low) * (1 - glass)
        hole = rect(a0 + 0.13, gy, a1 - 0.13, y1 - 0.15)
        fr.sheet(b, rect(a0, low - 0.05, a1, y1).difference(hole), out, color=color, mat=PAINT)
        fr.box(fr.f, a0 + 0.12, a1 - 0.12, low + 0.08, low + 0.3, out, out + 0.01, color=(120, 112, 96), mat=METAL)
        p = pane(b, a1 - a0 - 0.26, y1 - 0.15 - gy, frame=color, level=0.0, blinds=0.0)
        q0, q1 = fr.plan(a0 + 0.13, out - 0.03), fr.plan(a1 - 0.13, out - 0.03)
        b.wall((q0[0], -q0[1]), (q1[0], -q1[1]), gy + fr.y, y1 - 0.15 + fr.y, part=p, cols=1, rows=1, color=color, mat=PAINT)
        x = a1 - 0.09 if (k % 2 == 0) else a0 + 0.09
        fr.rod(fr.f, [(x, low + 0.85, out + 0.06), (x, low + 1.35, out + 0.06)], 0.014, color=pull, mat=METAL)
        if place and lit:
            Rooms.add(fr, a0 + 0.13, a1 - 0.13, gy, y1 - 0.15, out - 0.018, place, look)


def shopfront(fr, s0, s1, top, plan, place, look="bar", color=(40, 44, 44), panel=None, recess=0.18, glass=(0.55, 2.6), transom=True, column="plain", col_color=None, accent=None, frame=None, door_color=None, deep=1.0, fascia=None, plinth=None, mull=0.0, door_h=2.35, transom_glass=GLASS_DARK, transom_level=0.0):
    """A glazed ground floor between two points of the wall, up to the height `top`.

    plan: [(kind, width)...] from left to right, widths in any unit. Kinds: C column, W window, D door, DD double door
    (both set back `deep` metres between glass cheeks), F door flush with the windows, FF flush double door, P solid panel,
    O window hinged open (bar counter), G roller gate down.
    Between glass[1] and top runs a row of transom lights.
    """
    b, f = fr.m, fr.f
    panel, frame = panel or color, frame or color
    col_color, door_color = col_color or color, door_color or color
    fixed = sum(w for k, w in plan if k == "C") * 1.0
    k = (s1 - s0 - fixed) / max(sum(w for q, w in plan if q != "C"), 1e-6)
    g0, g1 = glass
    back = -recess
    kw = {"mat": PAINT}
    # Soffit and floor of the recess, lintel above
    b.flat([fr.at(s0, top, back - deep), fr.at(s1, top, back - deep), fr.at(s1, top, 0.0), fr.at(s0, top, 0.0)], [(0, 1, 2, 3)], color=panel, mat=PAINT, ao=0.4)
    for e in (s0, s1):
        q = [fr.at(e, -0.6, 0.0), fr.at(e, -0.6, back - deep), fr.at(e, top, back - deep), fr.at(e, top, 0.0)]
        b.flat(q, [(0, 1, 2, 3) if e == s0 else (3, 2, 1, 0)], color=panel, ao=0.55, **kw)
    s = s0
    t0 = g1 + 0.14
    lights = []
    for kind, w in plan:
        w = w if kind == "C" else w * k
        a0, a1 = s, s + w
        s = a1
        if kind == "C":
            m = (a0 + a1) / 2
            fr.box(b, a0 + w * 0.2, a1 - w * 0.2, -0.6, top, back, back + 0.05, color=col_color, **kw)
            if column == "square":
                fr.box(b, a0, a1, -0.6, top, back, 0.0, color=col_color, **kw)
                fr.box(f, a0 - 0.03, a1 + 0.03, 0, 0.35, back, 0.04, color=col_color, **kw)
                fr.box(f, a0 - 0.03, a1 + 0.03, top - 0.3, top, back, 0.04, color=accent or col_color, **kw)
            else:
                iron_column(fr, m, 0.0, top, r=min(0.085, w * 0.42), color=col_color, out=back + 0.12, style=column, accent=accent)
            continue
        if kind in ("D", "DD"):
            m0, m1 = a0 + min(0.35, w * 0.18), a1 - min(0.35, w * 0.18)
            d = back - deep
            door(fr, m0, m1, door_h, d, door_color, place=place, look=look, leaves=len(kind))
            for u0, u1 in ((a0, m0), (m1, a1)):  # glass cheeks at an angle
                p, q = fr.plan(u0, back if u0 == a0 else d), fr.plan(u1, d if u0 == a0 else back)
                part = pane(b, float(np.hypot(*(q - p))), g1 - g0, frame, level=0.0, blinds=0.0)
                cheek = Front(fr.block, p + fr.block.origin, q + fr.block.origin, fr.y)
                Rooms.add(cheek, 0.03, cheek.length - 0.03, g0 + 0.04, g1 - 0.04, 0.014, place, look)
                b.wall((p[0], -p[1]), (q[0], -q[1]), g0 + fr.y, g1 + fr.y, part=part, cols=1, rows=1, color=frame, mat=PAINT)
                b.wall((p[0], -p[1]), (q[0], -q[1]), fr.y - 0.6, g0 + fr.y, color=panel, mat=PAINT)
                b.wall((p[0], -p[1]), (q[0], -q[1]), g1 + fr.y, top + fr.y, color=panel, mat=PAINT)
            fr.sheet(b, rect(m0, door_h, m1, top), d, color=panel, **kw)
            if top - door_h > 0.55:
                Rooms.add(fr, m0 + 0.08, m1 - 0.08, door_h + 0.12, top - 0.12, d + 0.012, place, look)
            continue
        if kind in ("F", "FF"):
            door(fr, a0 + 0.06, a1 - 0.06, door_h, back, door_color, place=place, look=look, leaves=len(kind))
            fr.sheet(b, rect(a0, door_h, a1, t0), back - 0.005, color=frame, **kw)
        elif kind == "P":
            fr.sheet(b, rect(a0, -0.6, a1, top), back, color=panel, **kw)
            fr.box(f, a0 + 0.12, a1 - 0.12, 0.35, min(2.5, top - 0.3), back, back + 0.02, color=tuple(int(c * 0.86) for c in panel), **kw)
            continue
        elif kind == "G":
            fr.sheet(b, rect(a0, -0.6, a1, top), back, color=(118, 120, 122), mat=12)
            continue
        else:
            fr.sheet(b, rect(a0, -0.6, a1, g0), back, color=panel, **kw)
            fr.box(f, a0 + 0.1, a1 - 0.1, 0.12, g0 - 0.1, back, back + 0.025, color=tuple(min(255, int(c * 1.18) + 4) for c in panel), **kw)
            fr.box(b, a0, a1, g0 - 0.05, g0 + 0.03, back, back + 0.09, color=frame, **kw)
            if kind == "W":
                part = pane(b, w, g1 - g0, frame, mull=(mull if mull else 0, 0), bar=0.03, level=0.0, blinds=0.0)
                p, q = fr.plan(a0, back - 0.05), fr.plan(a1, back - 0.05)
                b.wall((p[0], -p[1]), (q[0], -q[1]), g0 + fr.y, g1 + fr.y, part=part, cols=1, rows=1, color=frame, mat=PAINT)
                Rooms.add(fr, a0 + 0.04, a1 - 0.04, g0 + 0.04, g1 - 0.04, back - 0.036, place, look)
            else:  # an open counter: a dark room, stools before it, the leaves folded up under the lintel
                fr.sheet(b, rect(a0, g0, a1, g1), back - 0.35, color=(14, 13, 12))
                Rooms.add(fr, a0, a1, g0, g1, back - 0.33, place, look, open_=1.0)
                fr.box(b, a0, a1, g0, g0 + 0.05, back - 0.3, back + 0.28, color=(92, 62, 40), mat=16)
                fr.box(b, a0, a1, g1 - 0.08, g1 - 0.02, back - 0.1, back + 0.55, color=frame, **kw)
            for e in (a0, a1):
                fr.box(f, e - 0.035, e + 0.035, g0, g1, back - 0.05, back + 0.05, color=frame, **kw)
        # Transom bar and the lights above it
        fr.box(b, a0, a1, g1, t0, back, back + 0.07, color=frame, **kw)
        if transom and top - t0 > 0.3:
            n = max(1, int(round(w / 0.75)))
            part = pane(b, w / n, top - 0.1 - t0, frame, bar=0.025, level=transom_level, blinds=0.0, glass=transom_glass)
            p, q = fr.plan(a0, back - 0.03), fr.plan(a1, back - 0.03)
            b.wall((p[0], -p[1]), (q[0], -q[1]), t0 + fr.y, top - 0.1 + fr.y, part=part, cols=n, rows=1, color=frame, mat=PAINT)
            lights.append((a0, a1, t0, top - 0.1))
            Rooms.add(fr, a0 + 0.03, a1 - 0.03, t0 + 0.03, top - 0.13, back - 0.016, place, look)
            fr.box(b, a0, a1, top - 0.1, top, back, back + 0.05, color=frame, **kw)
        else:
            fr.sheet(b, rect(a0, t0, a1, top), back, color=panel, **kw)
    if fascia:
        y0, h, out, col = fascia
        fr.box(b, s0 - 0.05, s1 + 0.05, y0, y0 + h, 0, out, color=col, mat=PAINT)
        fr.moulding(f, [(out, 0), (out + 0.05, 0.02), (out + 0.07, 0.07), (out + 0.16, 0.10), (out + 0.16, 0.16), (0, 0.18)], y0 + h, s0 - 0.08, s1 + 0.08, color=col, mat=PAINT)
        fr.moulding(f, [(out, -0.05), (out + 0.04, -0.05), (out + 0.04, 0.0)], y0, s0 - 0.05, s1 + 0.05, color=col, mat=PAINT)
    if plinth:
        fr.box(b, s0, s1, -0.6, 0.12, back - 0.02, back + 0.05, color=plinth, mat=CONCRETE)
    return lights


# Cloth and iron ---------------------------------------------------------------------
def awning(fr, s0, s1, y, out=1.3, drop=0.75, colors=((190, 40, 44), (232, 228, 216)), stripe=0.2, valance=0.26, scallop=True, b=None, ends=True, base=0.0, trim=None, peaks=0):
    """Canvas over a shopfront: striped, with a scalloped edge. peaks: number of small gables along it."""
    b = b or fr.m
    n = max(1, int(round((s1 - s0) / stripe))) if len(colors) > 1 else max(1, int(round((s1 - s0) / (stripe if scallop else 2.0))))
    w = (s1 - s0) / n
    two = [(0, 1, 2, 3)]
    for k in range(n):
        a0, a1 = s0 + k * w, s0 + (k + 1) * w
        c = colors[k % len(colors)]
        lift = lambda s: 0.0 if not peaks else 0.5 * (1 - abs(((s - s0) / (s1 - s0) * peaks) % 1 * 2 - 1)) * 0.9
        q = [fr.at(a0, y - drop + lift(a0 + 1e-6), base + out), fr.at(a1, y - drop + lift(a1 - 1e-6), base + out), fr.at(a1, y, base), fr.at(a0, y, base)]
        b.flat(q, two, color=c)
        b.flat(q[::-1], two, color=tuple(int(v * 0.82) for v in c), ao=0.55)
        y1 = y - drop
        if scallop:
            a = np.linspace(0, np.pi, 5)
            low = [((a0 + a1) / 2 - np.cos(v) * w / 2, y1 - valance * 0.55 - np.sin(v) * valance * 0.45) for v in a]
            shape = shapely.Polygon([(a1, y1 + lift(a1 - 1e-6)), (a0, y1 + lift(a0 + 1e-6)), *low])
        else:
            shape = shapely.Polygon([(a0, y1 - valance), (a1, y1 - valance), (a1, y1 + lift(a1 - 1e-6)), (a0, y1 + lift(a0 + 1e-6))])
        fr.sheet(b, shape, base + out, both=True, color=c)
        if trim:
            fr.box(fr.f, a0, a1, y1 - 0.02, y1 + 0.02, base + out - 0.01, base + out + 0.012, color=trim)
    if ends:
        c = colors[0]
        for s in (s0, s1):
            v = [fr.at(s, y - drop, base), fr.at(s, y - drop, base + out), fr.at(s, y, base)]
            b.flat(v, [(0, 1, 2), (2, 1, 0)], color=c)
            v = [fr.at(s, y - drop - valance * 0.8, base + 0.0), fr.at(s, y - drop - valance * 0.8, base + out), fr.at(s, y - drop, base + out), fr.at(s, y - drop, base)]
            b.flat(v, [(0, 1, 2, 3), (3, 2, 1, 0)], color=colors[-1])
    kw = {"color": (70, 72, 74), "mat": PAINT}
    for s in np.linspace(s0 + 0.05, s1 - 0.05, max(2, int((s1 - s0) / 2.2) + 1)):
        fr.beam(fr.f, (s, y - drop - 0.02, base + out - 0.02), (s, y - drop - 0.02, base), 0.025, 0.025, **kw)


def gooseneck(fr, s, y, out=0.75, color=(38, 60, 48), shade=0.17, kcd=0.0, place=None):
    """Barn lamp on a bent arm, shining down on a painted sign."""
    a = np.linspace(0, np.pi * 0.9, 7)
    r = out / 2
    pts = [(s, y, 0.0), *[(s, y + 0.02 + r * 0.75 * np.sin(k), r - r * np.cos(k)) for k in a]]
    fr.rod(fr.f, pts, 0.013, sides=5, color=color, mat=PAINT)
    e = pts[-1]
    c = fr.at(s, e[1] - 0.16, e[2])
    fr.f.lathe([(shade, 0.0), (shade * 0.92, 0.05), (shade * 0.35, 0.12), (0.03, 0.17), (0.0, 0.18)], center=c, sides=10, color=color, mat=PAINT)
    fr.f.lathe([(0.0, -0.005), (0.055, 0.02), (0.0, 0.07)], center=c, sides=6, color=(255, 214, 160), mat=LAMP, light=kcd or 0.25, prog=WITH_LAMPS)
    return e


def speaker(fr, s, y, w=0.42, h=0.7):
    """Loudspeaker over a club's door."""
    c = fr.at(s, y, 0.34)
    fr.f.box(c, (w, h, 0.38), yaw=fr.yaw, color=(24, 24, 26), mat=PAINT)
    fr.beam(fr.f, (s, y, 0.0), (s, y, 0.16), 0.08, 0.08, color=IRON, mat=PAINT)


def flagstaff(fr, s, y, out=1.7, rise=1.0):
    """The national flag on an angled pole."""
    fr.rod(fr.f, [(s, y, 0.05), (s, y + rise, out)], 0.022, color=(210, 208, 200), mat=PAINT)
    p = fr.at(s, y + rise - 0.04, out - 0.03)
    q = fr.at(s, y + 0.18 * rise, out * 0.2)
    down = np.array([0.0, -1.0, 0.0])
    along = q - p
    red, white, blue = (170, 32, 48), (232, 230, 224), (44, 50, 100)
    nx, ny = 6, 7
    L = 1.35
    g = lambda i, j: p + along * (j / ny) * 0.62 + down * (L * i / nx) + fr.right * (0.10 * np.sin(i * 1.7 + j * 0.9) * i / nx)
    for i in range(nx):
        for j in range(ny):
            c = blue if i < 2.6 and j < 4 else (red if j % 2 == 0 else white)
            v = [g(i, j), g(i + 1, j), g(i + 1, j + 1), g(i, j + 1)]
            fr.f.flat(v, [(0, 1, 2, 3), (3, 2, 1, 0)], color=c)


def downpipe(fr, s, y0, y1, color=(40, 42, 44), out=0.08):
    fr.rod(fr.f, [(s, y0, out), (s, y1 - 0.3, out)], 0.05, sides=6, color=color, mat=PAINT)
    fr.box(fr.f, s - 0.13, s + 0.13, y1 - 0.32, y1, 0.0, 0.22, color=color, mat=PAINT)


def balcony(fr, s0, s1, y, out=0.9, h=1.0, color=IRON, kind="bars"):
    """Iron balcony on brackets."""
    fr.box(fr.m, s0, s1, y - 0.1, y, 0, out, color=color, mat=PAINT)
    y += fr.y
    p = [(*fr.plan(s0, 0.03), y), (*fr.plan(s0, out - 0.03), y), (*fr.plan(s1, out - 0.03), y), (*fr.plan(s1, 0.03), y)]
    arch.railing(fr.f, p, h=h, kind=kind, color=color, step=0.12)
    for s in np.linspace(s0 + 0.15, s1 - 0.15, max(2, int((s1 - s0) / 1.4))):
        fr.beam(fr.f, (s, y - fr.y - 0.1, out * 0.85), (s, y - fr.y - 0.75, 0.02), 0.035, 0.05, color=color, mat=PAINT)


def fence(b, block, pts, y=None, h=1.1, color=BLACK, posts=2.2, step=0.13):
    """Iron railing through plan points of the scene, on the ground unless its height is given."""
    if y is None:
        pts = np.asarray(pts, float)
        n = [max(1, round(np.hypot(*(q - p)) / posts)) for p, q in zip(pts, pts[1:])]
        pts = np.array([p + (q - p) * k / m for p, q, m in zip(pts, pts[1:], n) for k in range(m)] + [pts[-1]])
        y = [float(block.floor(*p)) for p in pts]
    p = block.rel(pts)
    ys = np.broadcast_to(np.asarray(y, float), (len(p),))
    arch.railing(b, [(q[0], q[1], v) for q, v in zip(p, ys)], h=h, post=posts, color=color, step=step)


FLOORS = []  # what paved() has laid, for the light that falls on it
HARD = []  # where no grass grows, for the map of ground materials
SCREENS = []  # free-standing cloth that stops the light of lower lamps: a line in (east, north), and how high it reaches


class Laid:
    """A floor in triangles over a grid with lines at x and y and heights h: it is called for its level at a place."""

    def __init__(self, x, y, h):
        self.x, self.y, self.h = x, y, h

    def __call__(self, p, q):
        x, y, h = self.x, self.y, self.h
        i, j = [int(np.clip(np.searchsorted(line, v, "right") - 1, 0, len(line) - 2)) for line, v in ((y, q), (x, p))]
        u, v = (q - y[i]) / (y[i + 1] - y[i]), (p - x[j]) / (x[j + 1] - x[j])
        third = h[i + 1, j] if u >= v else h[i, j + 1]
        return float((1 - max(u, v)) * h[i, j] + abs(u - v) * third + min(u, v) * h[i + 1, j + 1])

    def pieces(self, area):
        """Corners of the triangles of an area, counter-clockwise."""
        x, y = self.x, self.y
        shapely.prepare(area)
        for i in range(len(y) - 1):
            for j in range(len(x) - 1):
                a, d = (x[j], y[i]), (x[j + 1], y[i + 1])
                for half in ((a, (x[j + 1], y[i]), d), (a, d, (x[j], y[i + 1]))):
                    shape = shapely.Polygon(half)
                    if area.contains(shape):
                        yield np.array(half)
                    elif area.intersects(shape):
                        cut = area.intersection(shape)
                        for g in getattr(cut, "geoms", [cut]):
                            if g.geom_type == "Polygon" and g.area > 1e-3:
                                for t in shapely.constrained_delaunay_triangles(g).geoms:
                                    yield np.asarray(shapely.geometry.polygon.orient(t).exterior.coords)[:3]

    def draw(self, b, area, place, color, mat, turn=0.0):
        """Adds an area of it to a mesh, with joints that run on from piece to piece at an angle of so many degrees.

        place(x, y, h) says where a point lies in the block, color may be a function of x and y."""
        q = np.concatenate(list(self.pieces(area)))
        v = np.array([place(x, y, self(x, y)) for x, y in q])
        t = np.arange(len(q)).reshape(-1, 3)
        down = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])[:, 1] < 0
        t[down] = t[down, ::-1]
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        uv = q @ [[c, -s], [s, c]]
        b.add(v, np.tile([0.0, 1.0, 0.0], (len(v), 1)), t, color=np.array([color(x, y) for x, y in q]) if callable(color) else color, mat=mat, uv=uv - uv.min(0))


def lines(area, step):
    """Lines of a grid over an area, across and along."""
    x0, y0, x1, y1 = area.bounds
    return [np.arange(np.floor(a / step), np.ceil(c / step) + 1) * step for a, c in ((x0, x1), (y0, y1))]


def paved(b, block, area, height, step=1.5, color=(150, 146, 138), mat=CONCRETE, turn=0.0):
    """Lays a floor over an area of the scene: height(e, n) gives its level, step the size of the pieces that follow it.

    Where the bare ground would come through between its corners it rises a little more."""
    x, y = lines(area, step)
    e, n = np.meshgrid(x, y)
    laid = Laid(x, y, block.floor.drape(e, n, [height(*q) for q in zip(e.ravel(), n.ravel())])[0])
    FLOORS.append((area, laid))
    if mat != TURF:
        HARD.append(area)
    laid.draw(b, area, lambda e, n, h: (e - block.origin[0], h, block.origin[1] - n), color, mat, turn)


def text_shape(words, font, cap, weight=None, spacing=0.0, align="center", x=0.0, y=0.0, curve=4):
    """Letters as one shape in (x, y), for painted boards and for the tubes that follow their edges."""
    shapes, width = lettering(words, font, weight, cap, spacing, curve)
    dx = {"left": 0.0, "center": -width / 2, "right": -width}[align]
    return [affinity.translate(g, x + dx, y) for g in shapes], width


__all__ = [n for n in globals() if not n.startswith("_")]
