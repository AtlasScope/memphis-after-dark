"""Shared parts of everything that floats: plating, houses, windows, rails, deck gear.

Plans are given as (starboard, forward) in metres with heights above the water or, for barges, above the keel.
`b.lod` says how much to build: 0 for ten metres away, 1 for a few hundred, 2 for the far river.
"""

import numpy as np

from mesh_format import GLASS, LAMP, METAL, PAINT, RUBBER, MeshBuilder

# The colour of a painted part is looked up in the livery of the vessel; the numbers are shared with src/world/Vessels.ts.
HOUSE, TRIM, STACK, CAP, HULL, DECK, ROOF, STRIPE, DOOR, BOARD, COAMING, LID, CARGO, RAIL, LETTER = range(1, 16)
CLOTH, CABIN, NAME, NUMBER = 16, 32, 64, 128  # cloth that waves; a window that may be lit; a board with the vessel's name; a stencilled number

# Surfaces only the vessel shader knows, beside the shared materials.
PLATE, RIBS, WALKED, COAL, STONE, SAND, SOOT, STEEL, WHEEL, DRIFTWOOD, FABRIC = range(32, 43)

WHITE = (226, 228, 226)
DARK = (34, 36, 38)
GREY = (128, 131, 132)
GLASSY = (40, 50, 56)
INSTRUMENTS = 0.00005  # kcd/m2 on the panes of a dark wheelhouse: enough to be seen from the next deck, not from the bank


class Vessel(MeshBuilder):
    def __init__(self, name, lod):
        super().__init__(name)
        self.lod = lod
        self.windows = 0
        self.lamps = []  # x, y, z, candela-like strength, colour index, cone: read by the shader and the light sprites


    def join(self, other, e=0.0, n=0.0, y=0.0, yaw=0.0):
        """Adds another vessel's mesh, turned to a heading and moved; painted parts keep their livery numbers."""
        c, s = np.cos(yaw), np.sin(yaw)
        turn = lambda v: np.stack([v[:, 0] * c - v[:, 2] * s, v[:, 1], v[:, 0] * s + v[:, 2] * c], 1)  # noqa: E731
        for p, m in zip(other.p, other.n, strict=True):
            self.p.append(np.concatenate([turn(p[:, :3]) + (e, y, -n), p[:, 3:]], 1))
            self.n.append(turn(m))
        self.c += other.c
        self.g += other.g
        self.uv += other.uv
        self.i += [k + self.count for k in other.i]
        self.count += other.count
        return self


def at(e, n, y):
    return (float(e), float(y), -float(n))


def quad(b, pts, **kw):
    """Four corners, anticlockwise from outside, as (starboard, forward, up)."""
    b.flat([at(*p) for p in pts], [(0, 1, 2, 3)], **kw)


def ring_of(half, back, front, cut=0.0, tail=0.0):
    """A plan with the corners cut off, anticlockwise from above, starting at the after starboard corner."""
    r = []
    r += [(half - tail, back), (half, back + tail)] if tail else [(half, back)]
    r += [(half, front - cut), (half - cut, front)] if cut else [(half, front)]
    r += [(-half + cut, front), (-half, front - cut)] if cut else [(-half, front)]
    r += [(-half, back + tail), (-half + tail, back)] if tail else [(-half, back)]
    return r


def edges(ring):
    return list(zip(ring, ring[1:] + ring[:1], strict=True))


def plating(b, a, c, y0, y1, part=HOUSE, color=WHITE, mat=PAINT, low=0.92, high=0.6, **kw):
    """One upright sheet from a to c, left to right from outside, shaded where a deck hangs over it."""
    v = np.array([at(*a, y0), at(*c, y0), at(*c, y1), at(*a, y1)])
    d = v[1] - v[0]
    size = np.linalg.norm(d)
    n = np.array([-d[2], 0, d[0]]) / size
    uv = [(0, y0 + 4), (size, y0 + 4), (size, y1 + 4), (0, y1 + 4)]
    b.add(v, np.tile(n, (4, 1)), [(0, 1, 2), (0, 2, 3)], color=color, mat=mat, part=part, uv=uv, ao=np.array([low, low, high, high]), **kw)


def slab(b, ring, y, thick=0.12, lip=0.24, top=ROOF, edge=TRIM, soffit=HOUSE, shade=0.45, mat=WALKED, color=(150, 156, 160), edge_color=(170, 30, 34), out=0.0):
    """A deck: walked surface, painted edge, and the underside that shades what is below."""
    import shapely

    plan = shapely.Polygon(ring)
    b.prism(plan, y - 0.01, y, color=color, mat=mat, part=top)
    # The painted edge stands a finger's breadth outside the two plates, or their own thin sides would flicker through it.
    outside = shapely.geometry.polygon.orient(plan.buffer(0.012, join_style="mitre"))
    for p, q in edges(list(outside.exterior.coords)[:-1]):
        plating(b, p, q, y - lip, y + (0.05 if b.lod < 2 else 0), part=edge, color=edge_color, low=0.85, high=1.0)
    if b.lod < 2:
        b.prism(plan, y - thick - 0.01, y - thick, bottom=True, top=False, color=WHITE, mat=PAINT, part=soffit, ao=shade)


def frame_on(a, c):
    """Unit vectors along and out of the wall that runs from a to c."""
    d = np.array([c[0] - a[0], c[1] - a[1]], float)
    size = np.linalg.norm(d)
    d /= size
    return d, np.array([d[1], -d[0]]), size


def on_wall(a, c, s, y, out=0.0):
    d, o, _ = frame_on(a, c)
    p = np.array(a, float) + d * s + o * out
    return at(p[0], p[1], y)


def window(b, a, c, s, y, w, h, lit=0.05, frame=DARK, glass=GLASSY, frame_part=0, rim=0.06, out=0.0):
    """A framed pane on a wall, centre s along it, sill at y, `out` metres in front of it. Each has a number, so the shader can light rooms one by one."""
    b.windows += 1
    if b.lod == 2:
        return
    q = lambda ds, dy, o: on_wall(a, c, s + ds, y + dy, o + out)  # noqa: E731
    if b.lod == 0:
        b.flat([q(-w / 2 - rim, -rim, 0.035), q(w / 2 + rim, -rim, 0.035), q(w / 2 + rim, h + rim, 0.035), q(-w / 2 - rim, h + rim, 0.035)], [(0, 1, 2, 3)], color=frame, mat=PAINT, part=frame_part, ao=0.8)
    keep, b.ground = b.ground, (b.windows % 250 + 1) / 2 - 32.5
    b.flat([q(-w / 2, 0, 0.045), q(w / 2, 0, 0.045), q(w / 2, h, 0.045), q(-w / 2, h, 0.045)], [(0, 1, 2, 3)], color=glass, mat=GLASS, part=CABIN, light=lit, prog=2, ao=0.8)
    b.ground = keep


def door(b, a, c, s, y, w=0.86, h=1.95, pane=True, color=(120, 124, 126)):
    if b.lod == 2:
        return
    q = lambda ds, dy, o: on_wall(a, c, s + ds, y + dy, o)  # noqa: E731
    if b.lod == 0:
        b.flat([q(-w / 2 - 0.07, 0.05, 0.02), q(w / 2 + 0.07, 0.05, 0.02), q(w / 2 + 0.07, h + 0.07, 0.02), q(-w / 2 - 0.07, h + 0.07, 0.02)], [(0, 1, 2, 3)], color=(90, 92, 94), mat=PAINT, ao=0.7)
    b.flat([q(-w / 2, 0.12, 0.05), q(w / 2, 0.12, 0.05), q(w / 2, h, 0.05), q(-w / 2, h, 0.05)], [(0, 1, 2, 3)], color=color, mat=PAINT, part=DOOR, ao=0.75)
    if b.lod == 0:
        if pane:
            window(b, a, c, s, y + 1.2, 0.36, 0.5, frame=(92, 96, 98), rim=0.04, out=0.025)
        b.beam(q(w / 2 - 0.12, 0.98, 0.09), q(w / 2 - 0.12, 1.14, 0.09), 0.03, 0.03, color=GREY, mat=METAL)


def rail(b, pts, y, h=1.02, gap=1.55, color=WHITE, part=RAIL, closed=False, thick=0.042):
    """Pipe rail along a plan line. Far away it would only flicker, so it ends with the middle distance."""
    if b.lod == 2:
        return
    p = [np.array(q, float) for q in pts] + ([np.array(pts[0], float)] if closed else [])
    kw = {"color": color, "mat": PAINT, "part": part}
    for a, c in zip(p, p[1:]):
        size = np.linalg.norm(c - a)
        if size < 0.1:
            continue
        for k in (1.0, 0.66, 0.33) if b.lod == 0 else (1.0, 0.5):
            b.beam(at(*a, y + h * k), at(*c, y + h * k), thick, thick, **kw)
        n = max(1, int(round(size / (gap if b.lod == 0 else gap * 2))))
        for k in range(n):
            q = a + (c - a) * k / n
            b.beam(at(*q, y), at(*q, y + h), thick, thick, up=(1, 0, 0), **kw)


def bulwark(b, pts, y, h=1.0, part=HOUSE, thick=0.07, cap=True, color=WHITE):
    """A solid plate instead of a rail."""
    for a, c in zip(pts, pts[1:]):
        plating(b, a, c, y, y + h, part=part, color=color, high=1.0)
        d, o, _ = frame_on(a, c)
        ia, ic = (np.array(a) - o * thick), (np.array(c) - o * thick)
        plating(b, ic, ia, y, y + h, part=part, color=color, low=0.7, high=1.0)
        if cap and b.lod < 2:
            quad(b, [(*a, y + h), (*c, y + h), (*ic, y + h), (*ia, y + h)], color=color, mat=PAINT, part=TRIM)


def board(b, a, c, y, h, cap, flag=NAME, part=BOARD, out=0.06):
    """A plate that carries lettering. Its colour channels tell the shader the width and the height of the capitals."""
    _, _, size = frame_on(a, c)
    v = [on_wall(a, c, 0, y, out), on_wall(a, c, size, y, out), on_wall(a, c, size, y + h, out), on_wall(a, c, 0, y + h, out)]
    n = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0]))
    b.add(v, np.tile(n / np.linalg.norm(n), (4, 1)), [(0, 1, 2), (0, 2, 3)], color=(min(255, size * 10), cap * 100, h * 100), mat=PAINT, part=part | flag, uv=[(0, 0), (size, 0), (size, h), (0, h)])


def staff(b, e, n, y, h, size=1.0):
    """A flagstaff. Returns where the flag is made fast to it, and the size of the flag: the page hoists one there."""
    if b.lod < 2:
        b.tube([at(e, n, y), at(e, n, y + h)], [0.045, 0.028], sides=8 if b.lod == 0 else 3, caps=False, color=(206, 208, 206), mat=PAINT)
    if b.lod == 0:
        b.lathe([(0, -0.05), (0.06, 0), (0, 0.06)], center=at(e, n, y + h), sides=8, color=(214, 178, 84), mat=METAL)
        b.beam(at(e + 0.05, n, y + 0.9), at(e + 0.05, n, y + h - 0.1), 0.012, 0.012, up=(1, 0, 0), color=(226, 224, 214), mat=PAINT)  # halyard
    return (e, n, y + h - 0.12, size)


def solid(b, e, n, y, w, l, h, yaw=0.0, skip=("-y",), **kw):
    """A block standing at y: w across, l along, h high."""
    kw.setdefault("mat", PAINT)
    b.box((e, y + h / 2, -n), (w, h, l), yaw=yaw, skip=skip, **kw)


def post(b, e, n, y0, y1, r, sides=8, **kw):
    kw.setdefault("mat", PAINT)
    b.tube([at(e, n, y0), at(e, n, y1)], r, sides=sides, **kw)


def bitts(b, e, n, y, r=0.16, h=0.62, gap=0.5, along=True, color=(40, 40, 42), part=0):
    """Double timberhead: two posts on a plate, where wires and lines are made fast."""
    if b.lod == 2:
        return
    for k in (-1, 1):
        p = (e, n + k * gap / 2) if along else (e + k * gap / 2, n)
        if b.lod == 0:
            b.lathe([(r * 1.15, 0), (r, 0.04), (r, h - 0.08), (r * 1.25, h - 0.05), (r * 1.25, h), (0, h + 0.02)], center=at(*p, y), sides=10, color=color, mat=PAINT, part=part)
        else:
            solid(b, *p, y, r * 1.8, r * 1.8, h, color=color, part=part)


def kevel(b, e, n, y, along=True, color=(40, 40, 42), size=0.75):
    if b.lod:
        return
    a, c = ((e, n - size / 2), (e, n + size / 2)) if along else ((e - size / 2, n), (e + size / 2, n))
    b.beam(at(*a, y + 0.24), at(*c, y + 0.24), 0.09, 0.08, caps=True, color=color, mat=PAINT)
    m = np.add(a, c) / 2
    solid(b, *m, y, 0.2, 0.2, 0.22, color=color)


def winch(b, e, n, y, yaw=0.0, color=GREY, scale=1.0):
    """Barge winch: a drum between cheeks, with its brake wheel."""
    if b.lod == 2:
        return
    s, c, k = np.sin(yaw), np.cos(yaw), scale
    if b.lod == 1:
        solid(b, e, n, y, 1.0 * k, 1.0 * k, 0.7 * k, yaw=yaw, color=color)
        return
    move = lambda u, v: (e + (u * c + v * s) * k, n + (-u * s + v * c) * k)  # noqa: E731
    solid(b, e, n, y, 1.15 * k, 1.05 * k, 0.1, yaw=yaw, color=(96, 98, 98))
    for u in (-0.42, 0.42):
        solid(b, *move(u, 0), y + 0.1, 0.07 * k, 0.85 * k, 0.62 * k, yaw=yaw, color=color)
    b.tube([at(*move(-0.4, 0), y + 0.46 * k), at(*move(0.4, 0), y + 0.46 * k)], 0.23 * k, sides=10, color=(84, 80, 74), mat=METAL)
    b.tube([at(*move(0.47, 0), y + 0.46 * k), at(*move(0.55, 0), y + 0.46 * k)], 0.33 * k, sides=12, color=color, mat=PAINT)


def tire(b, e, n, y, r=0.52, face=(1, 0)):
    """An old truck tyre on a chain, the fender of every harbour boat."""
    if b.lod == 2:
        return
    f = np.array([face[0], 0, -face[1]], float)
    side = np.cross((0, 1, 0), f)
    ring = [np.array(at(e, n, y)) + f * 0.13 + side * np.cos(k) * r * 0.74 + np.array([0, np.sin(k) * r * 0.74, 0]) for k in np.linspace(0, 2 * np.pi, 13 if b.lod == 0 else 7)]
    b.tube(ring, r * 0.27, sides=6 if b.lod == 0 else 4, caps=False, color=(26, 26, 27), mat=RUBBER)


def lifering(b, a, c, s, y):
    if b.lod:
        return
    m = np.array(on_wall(a, c, s, y, 0.07))
    d, _, _ = frame_on(a, c)
    side = np.array([d[0], 0, -d[1]])
    for k in range(8):
        t = np.linspace(k, k + 1, 3) * np.pi / 4
        b.tube([m + side * np.cos(u) * 0.31 + np.array([0, np.sin(u) * 0.31, 0]) for u in t], 0.06, sides=5, caps=False, color=(222, 92, 36) if k % 2 else (236, 236, 230), mat=PAINT)


def lamp(b, e, n, y, power=1.0, tint=0, cone=0.0, size=0.18, down=True, facing=(0, 0)):
    """A fixture: its glowing face, and an entry in the list the shader lights the decks with."""
    b.lamps.append((float(e), float(y), -float(n), float(power), tint, cone, facing[0], -facing[1]))
    if b.lod == 2:
        return
    color = ((235, 244, 255), (255, 214, 160), (255, 236, 200))[tint]
    b.box(at(e, n, y + 0.05), (size, 0.07, size), color=(70, 72, 74), mat=PAINT)
    b.box(at(e, n, y), (size * 0.8, 0.05, size * 0.8), skip=("+y",), color=color, mat=LAMP, light=18.0 * power, prog=6)


def ladder(b, a, c, s, y0, y1, w=0.45, out=0.12, color=GREY):
    if b.lod:
        return
    for k in (-w / 2, w / 2):
        b.beam(on_wall(a, c, s + k, y0, out), on_wall(a, c, s + k, y1, out), 0.05, 0.05, up=(1, 0, 0), color=color, mat=PAINT)
    for y in np.arange(y0 + 0.3, y1, 0.32):
        b.beam(on_wall(a, c, s - w / 2, y, out), on_wall(a, c, s + w / 2, y, out), 0.035, 0.035, color=color, mat=PAINT)


def stair(b, foot, head, y0, y1, w=0.75, color=GREY, part=RAIL):
    """An inclined ladder between two decks with its hand rails."""
    if b.lod == 2:
        return
    foot, head = np.array(foot, float), np.array(head, float)
    d = (head - foot) / np.linalg.norm(head - foot)
    s = np.array([-d[1], d[0]]) * w / 2
    for k in (-1, 1):
        b.beam(at(*(foot + s * k), y0 + 0.1), at(*(head + s * k), y1), 0.06, 0.22, color=color, mat=PAINT, part=part)
        if b.lod == 0:
            b.beam(at(*(foot + s * k), y0 + 1.0), at(*(head + s * k), y1 + 0.95), 0.04, 0.04, color=color, mat=PAINT, part=part)
    if b.lod == 0:
        n = max(3, int((y1 - y0) / 0.24))
        for i in range(1, n):
            p = foot + (head - foot) * i / n
            quad(b, [(*(p - s - d * 0.11), y0 + (y1 - y0) * i / n), (*(p + s - d * 0.11), y0 + (y1 - y0) * i / n), (*(p + s + d * 0.11), y0 + (y1 - y0) * i / n), (*(p - s + d * 0.11), y0 + (y1 - y0) * i / n)][::-1], color=(108, 110, 112), mat=PAINT)


def dome(b, e, n, y, r, color=(236, 238, 238)):
    """Satellite or radar dome."""
    if b.lod == 2:
        return
    p = [(r * 0.7, 0), (r * 0.98, r * 0.35), (r, r * 0.7), (r * 0.86, r * 1.15), (r * 0.5, r * 1.5), (0, r * 1.65)]
    b.lathe(p if b.lod == 0 else p[::2] + [p[-1]], center=at(e, n, y), sides=12 if b.lod == 0 else 6, color=color, mat=PAINT)


def vent(b, e, n, y, r=0.3, h=0.9, color=WHITE, part=HOUSE):
    """Mushroom ventilator."""
    if b.lod:
        return
    b.lathe([(r * 0.62, 0), (r * 0.62, h * 0.66), (r * 1.15, h * 0.68), (r * 1.1, h * 0.86), (r * 0.6, h), (0, h * 1.03)], center=at(e, n, y), sides=10, color=color, mat=PAINT, part=part)


def boxes(b, ring, y, seed, n=5, clear=()):
    """Air conditioners, lockers and tanks on an upper deck."""
    if b.lod == 2:
        return
    rng = np.random.default_rng(seed)
    e = np.array([p[0] for p in ring])
    f = np.array([p[1] for p in ring])
    put = []
    for _ in range(60):
        if len(put) >= n:
            break
        w, l, h = rng.uniform(0.7, 1.5), rng.uniform(0.8, 1.7), rng.uniform(0.6, 1.15)
        x, z = rng.uniform(e.min() + 1.1, e.max() - 1.1), rng.uniform(f.min() + 1.1, f.max() - 1.1)
        if any(abs(x - p[0]) < (w + p[2]) / 2 + 0.4 and abs(z - p[1]) < (l + p[3]) / 2 + 0.4 for p in [*put, *clear]):
            continue
        put.append((x, z, w, l))
        solid(b, x, z, y, w, l, h, color=[(196, 198, 194), (172, 176, 176), (150, 154, 156)][int(rng.integers(3))])
        if b.lod == 0 and h > 0.8:
            b.lathe([(w * 0.32, 0), (w * 0.32, 0.05), (0, 0.06)], center=at(x, z, y + h), sides=12, color=(58, 60, 62), mat=PAINT)
