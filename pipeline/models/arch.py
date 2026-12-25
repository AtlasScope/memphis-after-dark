"""Parts of buildings that every landmark needs, so that all of them share one level of craft.

Plans are lists of (east, north) metres from the model's origin, heights are metres above it. Rings may run either way.
Every function takes the builder to draw into: give it the fine mesh for what nobody can see from across the river.
Keyword arguments that are not named go to MeshBuilder.add: color, mat, light, prog, ao.
"""
import numpy as np
import shapely

from mesh_format import CONCRETE, GLASS, LAMP, MATTE, METAL, PAINT, STONE, WITH_LAMPS


class Frame:
    """A building's own axes: u along its front, v towards its back or north, turned like the building."""

    def __init__(self, east, north, turn=0.0, origin=(0.0, 0.0)):
        """turn: degrees counter-clockwise from east to +u. origin: east and north of the model's origin."""
        self.c = np.array([east - origin[0], north - origin[1]], float)
        a = np.radians(turn)
        self.u, self.v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        self.heading = -a  # clockwise from north, for MeshBuilder.box(yaw=) and merge()

    def __call__(self, u, v):
        p = self.c + u * self.u + v * self.v
        return (float(p[0]), float(p[1]))

    def ring(self, *uv):
        return [self(u, v) for u, v in uv]

    def rect(self, u0, v0, u1, v1):
        return self.ring((u0, v0), (u1, v0), (u1, v1), (u0, v1))

    def at(self, u, v, y):
        """A point for the functions of MeshBuilder: x, y, z."""
        e, n = self(u, v)
        return (e, y, -n)


def ccw(ring):
    """The ring as an array, counter-clockwise seen from above, without a repeated last point."""
    r = np.asarray(ring.exterior.coords if hasattr(ring, "exterior") else ring, float)[:, :2]
    if np.allclose(r[0], r[-1]):
        r = r[:-1]
    x, y = r[:, 0], r[:, 1]
    return r if np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) > 0 else r[::-1]


def grow(ring, d):
    """Moves every wall outwards by d metres (inwards when negative) and keeps the corners sharp and in order."""
    r = ccw(ring)
    e = np.roll(r, -1, 0) - r
    n = np.stack([e[:, 1], -e[:, 0]], 1) / np.linalg.norm(e, axis=1, keepdims=True)
    a, b = np.roll(n, 1, 0), n
    k = 1 + np.sum(a * b, 1, keepdims=True)
    return r + (a + b) * d / np.maximum(k, 0.25)


def up(p, y):
    return (float(p[0]), float(y), -float(p[1]))


def walls(b, ring, y0, y1, part=0, margin=0.0, skip=(), parts=None, **kw):
    """Upright walls round a plan. skip: numbers of edges to leave open; parts: {edge: pattern} for walls that differ."""
    r = ccw(ring)
    for i, (p, q) in enumerate(zip(r, np.roll(r, -1, 0))):
        if i not in skip:
            b.wall((p[0], -p[1]), (q[0], -q[1]), y0, y1, part=(parts or {}).get(i, part), margin=margin, **kw)
    return b


def slab(b, ring, y0, y1, bottom=False, **kw):
    """A solid plate or block without windows."""
    return b.prism(shapely.Polygon(ccw(ring)), y0, y1, bottom=bottom, **kw)


def flat_roof(b, ring, y, parapet=0.9, thick=0.35, color=(118, 116, 112), wall=(170, 166, 158), wall_mat=MATTE, coping=(196, 192, 184), out=0.06):
    """Roof deck with a parapet standing on the wall line and a coping on top."""
    r = ccw(ring)
    inner = grow(r, -thick)
    b.prism(shapely.Polygon(inner), y - 0.01, y, color=color, mat=MATTE, ao=0.85)
    walls(b, r, y, y + parapet, color=wall, mat=wall_mat)
    for p, q in zip(inner, np.roll(inner, -1, 0)):
        b.wall((q[0], -q[1]), (p[0], -p[1]), y, y + parapet, color=wall, mat=wall_mat, ao=0.8)
    return sweep(b, r, [(0.0, 0.0), (out, 0.0), (out, 0.12), (-thick - out, 0.12), (-thick - out, 0.0)], y + parapet, color=coping, mat=wall_mat)


def sweep(b, ring, profile, y=0.0, closed=True, **kw):
    """Draws a moulding: profile is [(metres out from the wall, metres up)...], carried round the plan with mitred corners.

    List the profile so that the visible side lies to its right when walked from first to last point, seen in section with
    the wall on the left: bottom to top for a cornice, whose underside comes first.
    """
    r = ccw(ring) if closed else np.asarray(ring, float)
    lines = []
    for out, h in profile:
        if closed:
            lines.append((grow(r, out), y + h))
        else:
            e = np.gradient(r, axis=0)
            n = np.stack([e[:, 1], -e[:, 0]], 1) / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9)
            lines.append((r + n * out, y + h))
    count = len(r) if closed else len(r) - 1
    for (r0, y0), (r1, y1) in zip(lines, lines[1:]):
        for i in range(count):
            j = (i + 1) % len(r)
            v = [up(r0[i], y0), up(r0[j], y0), up(r1[j], y1), up(r1[i], y1)]
            b.flat(v, [(0, 1, 2, 3)], **kw)
    return b


# Sections as [(out, up)], for a cornice one metre high that stands out one metre.
CORNICES = {
    "plain": [(0, 0), (0.12, 0.0), (0.12, 0.45), (0.9, 0.62), (0.9, 0.95), (1.0, 1.0), (-0.2, 1.0)],
    "classical": [(0, 0), (0.08, 0.0), (0.08, 0.18), (0.16, 0.24), (0.16, 0.42), (0.30, 0.50), (0.78, 0.52), (0.80, 0.70), (0.90, 0.84), (1.0, 0.95), (1.0, 1.0), (-0.2, 1.0)],
    "deco": [(0, 0), (0.18, 0.0), (0.18, 0.3), (0.32, 0.3), (0.32, 0.65), (0.5, 0.65), (0.5, 1.0), (-0.2, 1.0)],
    "band": [(0, 0), (1.0, 0.0), (1.0, 1.0), (0, 1.0)],
}


def cornice(b, ring, y, h=1.2, out=0.9, style="classical", brackets=0.0, fine=None, **kw):
    """Cornice with its foot at height y. brackets: spacing in metres of the blocks under it, drawn into `fine`."""
    sweep(b, ring, [(o * out, u * h) for o, u in CORNICES[style]], y, **kw)
    if brackets:
        r = ccw(ring)
        for p, q in zip(r, np.roll(r, -1, 0)):
            length = float(np.linalg.norm(q - p))
            n = max(1, int(round(length / brackets)))
            t = (q - p) / length
            o = np.array([t[1], -t[0]])
            for k in range(n):
                c = p + t * (k + 0.5) * length / n + o * out * 0.36
                (fine or b).box(up(c, y + h * 0.36), (min(0.4, brackets * 0.4), h * 0.32, out * 0.72), yaw=float(np.arctan2(-t[1], t[0])), skip=("+y",), **kw)
    return b


def band(b, ring, y, h=0.3, out=0.12, **kw):
    """String course."""
    return sweep(b, ring, [(0, 0), (out, 0), (out, h), (0, h)], y, **kw)


def piers(b, a, c, y0, y1, n, w=0.8, d=0.4, ends=True, foot=0.0, **kw):
    """Upright piers in front of the wall from a to c (left to right from outside), at the edges of its n bays."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    length = float(np.linalg.norm(c - a))
    t = (c - a) / length
    o = np.array([t[1], -t[0]])
    for k in range(n + 1) if ends else range(1, n):
        s = np.clip(k * length / n, w / 2, length - w / 2)
        m = a + t * s
        p = [m - t * w / 2, m - t * w / 2 + o * d, m + t * w / 2 + o * d, m + t * w / 2]
        for i in range(3):
            b.wall((p[i][0], -p[i][1]), (p[i + 1][0], -p[i + 1][1]), y0, y1, **kw)
        b.flat([up(p[0], y1), up(p[1], y1), up(p[2], y1), up(p[3], y1)], [(0, 1, 2, 3)], **kw)
        if foot:
            b.box(up(m + o * d / 2, y0 + foot / 2), (w + 0.16, foot, d + 0.16), yaw=float(np.arctan2(-t[1], t[0])), **kw)
    return b


def cut_wall(b, a, c, y0, y1, holes, depth=0.5, behind=None, reveal=None, **kw):
    """Wall from a to c with openings: arcades, doors, garage decks.

    holes: shapely polygons in (metres from a, height). Their sides go `depth` metres in. behind: keyword arguments for a
    wall put at the back of the openings (for instance dict(part=shopfront, color=...)).
    """
    import mapbox_earcut as earcut

    a, c = np.asarray(a, float), np.asarray(c, float)
    length = float(np.linalg.norm(c - a))
    t = (c - a) / length
    o = np.array([t[1], -t[0]])
    face = shapely.box(0, y0, length, y1).difference(shapely.union_all(list(holes)))
    nn = np.array([o[0], 0, -o[1]])
    place = lambda q, back=0.0: np.stack([a[0] + q[:, 0] * t[0] - o[0] * back, q[:, 1], -(a[1] + q[:, 0] * t[1] - o[1] * back)], 1)
    for g in getattr(face, "geoms", [face]):
        g = shapely.geometry.polygon.orient(g)
        rings = [np.asarray(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
        flat = np.concatenate(rings)
        tri = earcut.triangulate_float64(flat, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        p, q, r = flat[tri[:, 0]], flat[tri[:, 1]], flat[tri[:, 2]]
        cw = (q[:, 0] - p[:, 0]) * (r[:, 1] - p[:, 1]) - (q[:, 1] - p[:, 1]) * (r[:, 0] - p[:, 0]) < 0
        b.add(place(flat), np.tile(nn, (len(flat), 1)), np.where(cw[:, None], tri[:, ::-1], tri), uv=flat - [0, y0], **kw)
    if depth > 0:
        side = kw | (reveal or {})
        for h in holes:
            h = h.intersection(shapely.box(0, y0, length, y1))
            r = ccw(h)
            for p, q in zip(r, np.roll(r, -1, 0)):
                if abs(p[1] - y0) < 1e-6 and abs(q[1] - y0) < 1e-6:
                    continue
                e = np.array([p, q])
                b.flat(np.concatenate([place(e), place(e[::-1], depth)]), [(0, 1, 2, 3)], **(side | {"ao": 0.6}))
            if behind is not None:
                x0, v0, x1, v1 = h.bounds
                p, q = a + t * x0 - o * depth, a + t * x1 - o * depth
                b.wall((p[0], -p[1]), (q[0], -q[1]), v0, v1, **behind)
    return b


def arch_shape(s, w, y0, y1, rise=None, steps=10):
    """An arched opening centred s metres along a wall, for cut_wall. rise: height of the curve, half the width by default."""
    rise = w / 2 if rise is None else rise
    a = np.linspace(0, np.pi, steps + 1)
    return shapely.Polygon([(s - w / 2, y0), (s + w / 2, y0), *[(s + np.cos(k) * w / 2, y1 - rise + np.sin(k) * rise) for k in a]])


def column(b, p, y0, y1, r=0.45, style="ionic", sides=14, **kw):
    """Round column with base and capital."""
    h = y1 - y0
    c = up(p, y0)
    b.box((c[0], y0 + 0.12 * r * 4 / 2, c[2]), (r * 2.7, 0.12 * r * 4, r * 2.7), **kw)
    prof = [(r * 1.28, r * 0.48), (r * 1.28, r * 0.8), (r * 1.08, r * 0.95), (r, r * 1.2), (r, h * 0.35), (r * 0.86, h - r * 1.5), (r * 0.98, h - r * 1.4)]
    if style == "corinthian":
        prof[-2:] = [(r * 0.86, h - r * 2.6), (r * 0.95, h - r * 2.4), (r * 1.02, h - r * 1.4), (r * 1.3, h - r * 0.5)]
    elif style == "doric":
        prof += [(r * 1.25, h - r * 0.8), (r * 1.25, h - r * 0.5)]
    else:
        prof += [(r * 1.1, h - r * 0.5)]
    b.lathe(prof, center=c, sides=sides, **kw)
    b.box((c[0], y1 - r * 0.25, c[2]), (r * 2.7, r * 0.5, r * 2.7), **kw)
    return b


def colonnade(b, a, c, y0, y1, n, r=0.45, **kw):
    a, c = np.asarray(a, float), np.asarray(c, float)
    for k in range(n):
        column(b, a + (c - a) * (k / max(1, n - 1)), y0, y1, r, **kw)
    return b


def gable(b, rect, y, h, over=0.5, thick=0.2, wall=None, **kw):
    """Pitched roof over a four-cornered plan; the ridge runs parallel to its first side. wall: colour of the gable ends."""
    p = [np.asarray(q, float) for q in rect]
    t = (p[1] - p[0]) / np.linalg.norm(p[1] - p[0])
    s = (p[3] - p[0]) / np.linalg.norm(p[3] - p[0])
    width = float(np.linalg.norm(p[3] - p[0]))
    drop = over * h / (width / 2)
    r0, r1 = (p[0] + p[3]) / 2, (p[1] + p[2]) / 2
    for lift, flip in ((thick, False), (0.0, True)):
        for a, c, m0, m1, o in ((p[0], p[1], r0, r1, -s), (p[2], p[3], r1, r0, s)):
            e = t if a is p[0] else -t
            v = [up(a - e * over + o * over, y - drop + lift), up(c + e * over + o * over, y - drop + lift), up(m1 + e * over, y + h + lift), up(m0 - e * over, y + h + lift)]
            b.flat(v, [(3, 2, 1, 0) if flip else (0, 1, 2, 3)], **(kw | ({"ao": 0.6} if flip else {})))
    for a, c, m, e in ((p[1], p[2], r1, t), (p[3], p[0], r0, -t)):
        o0, o1 = (c - a) / width, None
        v = [a + e * over - o0 * over, c + e * over + o0 * over, m + e * over]
        q = [up(v[0], y - drop), up(v[2], y + h), up(v[2], y + h + thick), up(v[0], y - drop + thick)]
        b.flat(q, [(0, 1, 2, 3)], **kw)
        q = [up(v[2], y + h), up(v[1], y - drop), up(v[1], y - drop + thick), up(v[2], y + h + thick)]
        b.flat(q, [(0, 1, 2, 3)], **kw)
        if wall is not None:
            b.flat([up(a, y), up(c, y), up(m, y + h)], [(0, 1, 2)], color=wall[0] if isinstance(wall[0], (tuple, list)) else wall, mat=wall[1] if isinstance(wall[0], (tuple, list)) else MATTE)
    for a, c, o in ((p[0], p[1], -s), (p[2], p[3], s)):
        e = t if a is p[0] else -t
        v = [up(a - e * over + o * over, y - drop), up(c + e * over + o * over, y - drop), up(c + e * over + o * over, y - drop + thick), up(a - e * over + o * over, y - drop + thick)]
        b.flat(v, [(0, 1, 2, 3)], **kw)
    return b


def slopes(b, ring, y0, y1, inset, cap=True, **kw):
    """Sloping roof planes from a plan up to the same plan drawn in by `inset`: mansards, hipped rims, setback skirts."""
    r = ccw(ring)
    top = grow(r, -inset)
    for i in range(len(r)):
        j = (i + 1) % len(r)
        b.flat([up(r[i], y0), up(r[j], y0), up(top[j], y1), up(top[i], y1)], [(0, 1, 2, 3)], **kw)
    if cap:
        b.prism(shapely.Polygon(top), y1 - 0.01, y1, **kw)
    return b


def spire(b, ring, y0, y1, **kw):
    """Pyramid over any plan, to one point above its middle."""
    r = ccw(ring)
    m = np.asarray(shapely.Polygon(r).centroid.coords[0])
    for i in range(len(r)):
        b.flat([up(r[i], y0), up(r[(i + 1) % len(r)], y0), up(m, y1)], [(0, 1, 2)], **kw)
    return b


def hip(b, rect, y, h, over=0.5, **kw):
    """Hipped roof over a four-cornered plan with the ridge along its longer sides."""
    r = grow(rect, over)
    if np.linalg.norm(r[1] - r[0]) < np.linalg.norm(r[2] - r[1]):
        r = np.roll(r, -1, 0)
    w = np.linalg.norm(r[2] - r[1]) / 2
    t = (r[1] - r[0]) / np.linalg.norm(r[1] - r[0])
    a, c = (r[0] + r[3]) / 2 + t * w, (r[1] + r[2]) / 2 - t * w
    v = [up(q, y) for q in r] + [up(a, y + h), up(c, y + h)]
    return b.flat(v, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], **kw)


def railing(b, pts, h=1.07, post=1.8, kind="bars", color=(60, 62, 64), mat=PAINT, step=0.13, r=0.025):
    """Railing along [(east, north, height)...]. kind: bars, cables, glass or solid rails."""
    p = np.asarray(pts, float)
    kw = {"color": color, "mat": mat}
    for a, c in zip(p, p[1:]):
        length = float(np.linalg.norm(c - a))
        if length < 0.05:
            continue
        at = lambda s, y: ((a + (c - a) * s)[0], (a + (c - a) * s)[2] + y, -(a + (c - a) * s)[1])
        b.beam(at(0, h), at(1, h), 0.06, 0.05, **kw)
        n = max(1, int(round(length / post)))
        for k in range(n + 1):
            b.beam(at(k / n, 0), at(k / n, h), 0.05, 0.05, up=(1, 0, 0), **kw)
        if kind == "bars":
            b.beam(at(0, 0.1), at(1, 0.1), 0.04, 0.03, **kw)
            for k in range(1, int(length / step)):
                b.beam(at(k * step / length, 0.1), at(k * step / length, h), 0.018, 0.018, up=(1, 0, 0), **kw)
        elif kind == "glass":
            b.flat([at(0, 0.08), at(1, 0.08), at(1, h - 0.04), at(0, h - 0.04)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(150, 168, 172), mat=GLASS)
        else:
            for k in range(1, 9 if kind == "cables" else 4):
                y = h * k / (9 if kind == "cables" else 4)
                b.beam(at(0, y), at(1, y), 0.014 if kind == "cables" else 0.04, 0.014 if kind == "cables" else 0.04, **kw)
    return b


def stairs(b, a, c, y0, y1, width, **kw):
    """Straight flight from the middle of its foot a up to c; as many steps as people need."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    n = max(1, int(round((y1 - y0) / 0.165)))
    t = (c - a) / np.linalg.norm(c - a)
    s = np.array([-t[1], t[0]]) * width / 2
    for k in range(n):
        p, q = a + (c - a) * k / n, a + (c - a) * (k + 1) / n
        h0, h1 = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n
        b.flat([up(p + s, h0), up(p - s, h0), up(p - s, h1), up(p + s, h1)], [(0, 1, 2, 3)], **kw)
        b.flat([up(p + s, h1), up(p - s, h1), up(q - s, h1), up(q + s, h1)], [(0, 1, 2, 3)], **kw)
    for e, order in ((s, (0, 1, 2)), (-s, (2, 1, 0))):
        b.flat([up(c + e, y0), up(a + e, y0), up(c + e, y1)], [order], **kw)
    return b


def equipment(b, ring, y, seed=1, density=1.0, keep=(), big=True):
    """What stands on every flat roof: air handlers, condensers, ducts, vents and a stair head. keep: plans to leave clear."""
    rng = np.random.default_rng(seed)
    free = shapely.Polygon(ccw(ring)).buffer(-2.2)
    for k in keep:
        free = free.difference(shapely.Polygon(ccw(k)).buffer(1.0))
    if free.is_empty or free.area < 30:
        return b
    e = np.diff(ccw(ring), axis=0)
    e = e[np.argmax(np.linalg.norm(e, axis=1))]
    turn = float(np.arctan2(-e[1], e[0]))
    x0, y0, x1, y1 = free.bounds
    placed = []
    greys = [(150, 152, 152), (176, 176, 172), (128, 132, 134), (188, 184, 174)]
    kinds = [((5.5, 2.3, 2.4), 0.9, 1)] * 2 * big + [((2.2, 1.5, 2.2), 0.5, 3), ((1.1, 1.0, 1.1), 0.3, 4), ((3.2, 2.6, 2.6), 0.2, 1), ((0.5, 0.9, 0.5), 0.2, 6)]
    for size, lift, weight in kinds:
        for _ in range(int(np.ceil(weight * density * free.area / 700))):
            for _ in range(12):
                p = np.array([rng.uniform(x0, x1), rng.uniform(y0, y1)])
                foot = shapely.affinity.rotate(shapely.box(p[0] - size[0] / 2, p[1] - size[2] / 2, p[0] + size[0] / 2, p[1] + size[2] / 2), -np.degrees(turn))
                if free.contains(foot) and all(foot.distance(q) > 0.8 for q in placed):
                    placed.append(foot)
                    c = greys[rng.integers(len(greys))]
                    b.box(up(p, y + lift + size[1] / 2), size, yaw=turn, color=c, mat=PAINT, ao=0.9)
                    b.box(up(p, y + lift / 2), (size[0] * 0.85, lift, size[2] * 0.85), yaw=turn, color=(70, 70, 70), ao=0.5, skip=("+y", "-y"))
                    if size[0] > 2 and size[0] < 3:
                        b.lathe([(0.75, 0), (0.75, 0.25), (0.6, 0.25)], center=up(p, y + lift + size[1]), sides=12, color=(60, 62, 64), mat=PAINT)
                    break
    return b


def mast(b, p, y0, y1, r=0.12, color=(180, 180, 178), light=None, **kw):
    """Flagpole or aerial. light: colour of an obstruction lamp on top."""
    b.tube([up(p, y0), up(p, y1)], [r, r * 0.5], sides=6, color=color, mat=PAINT, **kw)
    if light:
        b.lathe([(0.0, -0.2), (0.18, -0.1), (0.18, 0.12), (0.0, 0.22)], center=up(p, y1), sides=8, color=light, mat=LAMP, light=4.0, prog=WITH_LAMPS)
    return b


def flag(b, p, y, w=2.4, h=1.5, heading=0.6, stripes=((178, 34, 52), (240, 240, 240)), canton=(60, 59, 110), paint=None):
    """A flag hanging in a light breeze, drawn as a rippled sheet. paint(s, t): colour at a share of its length from the pole
    and of its height from the top, for other patterns than stripes with a canton."""
    c, s = np.cos(heading), np.sin(heading)
    nx, ny = 9, 7
    g = lambda i, j: (p[0] + c * w * i / nx, y - h * j / ny - 0.10 * w * (i / nx) ** 1.5, -(p[1] + s * w * i / nx + 0.10 * np.sin(i * 1.3) * i / nx))
    for i in range(nx):
        for j in range(ny):
            q = [g(i, j + 1), g(i + 1, j + 1), g(i + 1, j), g(i, j)]
            col = paint((i + 0.5) / nx, (j + 0.5) / ny) if paint else canton if canton and i < nx * 0.42 and j < ny * 0.55 else stripes[j % len(stripes)]
            b.flat(q, [(0, 1, 2, 3), (3, 2, 1, 0)], color=col)
    return b


def awning(b, a, c, y, out=1.4, drop=0.7, color=(60, 80, 70), valance=0.25):
    """Sloping canvas over a shopfront from a to c."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    t = (c - a) / np.linalg.norm(c - a)
    o = np.array([t[1], -t[0]]) * out
    b.flat([up(a + o, y - drop), up(c + o, y - drop), up(c, y), up(a, y)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=color)
    b.flat([up(a + o, y - drop - valance), up(c + o, y - drop - valance), up(c + o, y - drop), up(a + o, y - drop)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=color)
    for p, order in ((a, (0, 1, 2)), (c, (2, 1, 0))):
        b.flat([up(p, y - drop), up(p + o, y - drop), up(p, y)], [order, order[::-1]], color=color)
    return b


def lamp_post(b, p, y, h=4.2, globe=0.24, kcd=6.0, color=(40, 44, 42), arms=0):
    """Post with one opal globe, or several on arms. The light on the ground comes from the street light map."""
    b.tube([up(p, y), up(p, y + h)], [0.07, 0.05], sides=6, color=color, mat=PAINT)
    b.lathe([(0.16, 0), (0.16, 0.5), (0.08, 0.7)], center=up(p, y), sides=8, color=color, mat=PAINT)
    tops = [(0.0, 0.0, h)] if not arms else [(0.45 * np.cos(k), 0.45 * np.sin(k), h - 0.35) for k in np.linspace(0, 2 * np.pi, arms, endpoint=False)] + [(0, 0, h)]
    for dx, dy, dh in tops:
        a = np.linspace(-np.pi / 2, np.pi / 2, 7)
        b.lathe([(globe * np.cos(k), globe * (1 + np.sin(k))) for k in a], center=(p[0] + dx, y + dh, -(p[1] + dy)), sides=10, color=(255, 236, 205), mat=LAMP, light=kcd, prog=WITH_LAMPS)
    return b


__all__ = [n for n, v in list(globals().items()) if callable(v) and getattr(v, "__module__", "") == __name__] + ["CORNICES", "CONCRETE", "METAL", "STONE"]
