"""Graceland: the house of 1939 with its portico, wings, den and rear terrace.

Walls, ridges and eaves are measured in the lidar of 2017 (the house is turned by 4.2 degrees), openings and ornament are
drawn from photographs of 2010 to 2024. Parts of the north wing lie under trees in every survey and are estimated.
"""
from .kit import *  # noqa: F403

BASE = 32.1  # floor of the front terrace
WIDTH, DEPTH = 19.2, 11.1
MID = 9.75  # middle of the portico

ROCK = dict(color=(134, 124, 106), mat=STONE, grain=2.4)
ROCKS = (142, 131, 112)
WHITE = dict(color=(224, 222, 215), mat=PAINT)
STUCCO = dict(color=(216, 214, 206), mat=MATTE)
SHINGLE = dict(color=(88, 76, 68), mat=WOOD)
DARK = (24, 42, 36)
IRON = dict(color=(28, 30, 30), mat=PAINT)
BROWN = dict(color=(70, 54, 44), mat=PAINT)
SASH = dict(bar=0.045, frame=(220, 218, 210), glass=(26, 28, 30), use=HOUSE, blinds=0.55, level=0.0085, cool=0.0)
TEAL = (24, 92, 92)


def frame(S, east=3375.35, north=-10980.5, turn=-85.8):
    """u runs along the front from its north corner, v to the back."""
    return S.frame(east, north, turn)


def grille(f, s0, s1, h0, h1, out, n=(3, 4), **look):
    """Diamond lattice of flat iron before a window."""
    look = look or IRON
    w, h = (s1 - s0) / n[0], (h1 - h0) / n[1]
    lines = []
    for i in range(-n[1], n[0] + n[1]):
        lines.append(shapely.LineString([(s0 + i * w, h0), (s0 + (i + n[1]) * w, h1)]))
        lines.append(shapely.LineString([(s0 + i * w, h1), (s0 + (i + n[1]) * w, h0)]))
    g = shapely.union_all([x.buffer(0.011, cap_style="flat") for x in lines]).intersection(shapely.box(s0, h0, s1, h1))
    f.sheet(g.union(shapely.box(s0, h0, s1, h1).boundary.buffer(0.018, join_style="mitre")), out, fine=2, **look)


def arched(s, w, h0, spring):
    return shapely.Polygon([(s - w / 2, h0), (s + w / 2, h0), *arc((s, spring), w / 2, 0, 180, 10)])


def voussoirs(f, s, spring, r0=0.55, r1=0.98, n=9):
    r = np.random.default_rng(int(s * 100))
    for k in range(n):
        a, z = 180 * k / n + 1.0, 180 * (k + 1) / n - 1.0
        g = shapely.Polygon([*arc((s, spring), r0, a, z, 2), *arc((s, spring), r1 + r.uniform(-0.05, 0.05), z, a, 2)])
        f.sheet(g, 0.045 + r.uniform(0, 0.02), 0.0, fine=False, color=np.array(ROCKS) * r.uniform(0.85, 1.12), mat=STONE)


def stone_front(f):
    """Five bays of Tishomingo limestone, the middle three metres either side left to the white wall under the portico."""
    windows = (2.2, 5.3, 13.9, 17.0)
    w = 1.02
    lower, upper = [arched(s, w, 0.42, 2.8) for s in windows], [shapely.box(s - w / 2, 3.95, s + w / 2, 5.45) for s in windows]
    parts = [shapely.box(0, -1.5, 6.42, 6.3), shapely.box(13.08, -1.5, WIDTH, 6.3)]
    for part in parts:
        holes = [h for h in lower + upper if part.contains(h)]
        f.cut(part, holes, 0.17, reveal=dict(color=(196, 190, 176), mat=MATTE, ao=0.7), **ROCK)
        arches = shapely.union_all([shapely.Point(s, 2.8).buffer(1.02).intersection(shapely.box(s - 1.05, 2.8, s + 1.05, 4)) for s in windows])
        area = shapely.box(part.bounds[0], -0.2, part.bounds[2], 5.55).difference(shapely.union_all([h.buffer(0.03, join_style="mitre") for h in holes])).difference(arches)
        rubble(f, area, ROCKS, seed=int(part.bounds[0]) + 39)
    for s in windows:
        a, c = s - w / 2, s + w / 2
        f.pane(a, c, 0.42, 2.78, -0.16, (4, 6), **SASH)
        f.sheet(shapely.Polygon(arc((s, 2.8), w / 2, 0, 180, 10)), -0.12, **WHITE)
        f.pane(a, c, 3.95, 5.45, -0.16, (3, 4), **SASH)
        for h in (1.6, 4.7):
            f.blocks([(a, c, h - 0.03, h + 0.03)], -0.12, -0.16, faces="fb", fine=True, **WHITE)
        f.blocks([(a - 0.08, c + 0.08, 0.33, 0.42), (a - 0.08, c + 0.08, 3.86, 3.95), (a - 0.03, c + 0.03, 2.74, 2.82)], 0.07, -0.16, faces="flrtb", **WHITE)
        shutters(f, a, c, 0.42, 2.76, color=DARK)
        shutters(f, a, c, 3.95, 5.45, color=DARK)
        grille(f, a + 0.03, c - 0.03, 3.98, 5.42, -0.05)
        grille(f, a + 0.03, c - 0.03, 0.46, 2.74, -0.05, (3, 6))
        voussoirs(f, s, 2.8)
    # White planter boxes under the windows beside the portico.
    for s in (5.05, 14.15):
        f.blocks([(s - 0.95, s + 0.95, -0.3, 0.3)], 0.62, 0.12, **WHITE)
        f.blocks([(s - 0.88, s + 0.88, 0.3, 0.52)], 0.56, 0.18, color=(46, 62, 38), mat=PLANTING)
    f.blocks([(-0.05, 6.5, 5.55, 6.05), (13.0, WIDTH + 0.05, 5.55, 6.05)], 0.05, -0.02, faces="flrb", **WHITE)
    for s0, s1 in ((-0.05, 6.4), (13.1, WIDTH + 0.05)):
        f.run([(0, 0), (0.07, 0.0), (0.09, 0.09), (0.2, 0.16), (0.2, 0.2), (0, 0.2)], 5.86, s0, s1, out=0.05, **WHITE)
    for s in (0.22, WIDTH - 0.22):
        f.blocks([(s - 0.055, s + 0.055, -0.3, 5.5)], 0.14, 0.04, **BROWN)
        f.blocks([(s - 0.13, s + 0.13, 5.4, 5.72)], 0.22, 0.02, **BROWN)


def doorway(f):
    """Entrance with columns, broken curved pediment, stained glass, and the balcony door above."""
    c = MID
    wall = shapely.box(6.42, -1.5, 13.08, 6.3)
    f.cut(wall, [shapely.box(c - 1.0, 0.0, c + 1.0, 2.62), shapely.box(c - 0.52, 3.72, c + 0.52, 5.62)], 0.2, light=0.0032, prog=WITH_LAMPS, **STUCCO)
    f.pane(c - 0.98, c - 0.62, 0.55, 2.2, -0.18, (1, 5), bar=0.03, frame=(60, 60, 58), glass=(20, 36, 92), use=HOUSE, blinds=0.0, level=0.02, cool=1.0)
    f.pane(c + 0.62, c + 0.98, 0.55, 2.2, -0.18, (1, 5), bar=0.03, frame=(60, 60, 58), glass=(20, 36, 92), use=HOUSE, blinds=0.0, level=0.02, cool=1.0)
    f.pane(c - 0.98, c + 0.98, 2.24, 2.6, -0.18, (6, 1), bar=0.03, frame=(60, 60, 58), glass=(24, 40, 96), use=HOUSE, blinds=0.0, level=0.02, cool=1.0)
    f.blocks([(c - 1.0, c - 0.6, 0.0, 0.55), (c + 0.6, c + 1.0, 0.0, 0.55), (c - 0.62, c - 0.52, 0, 2.24), (c + 0.52, c + 0.62, 0, 2.24), (c - 1.0, c + 1.0, 2.18, 2.26)], -0.08, -0.2, **WHITE)
    f.pane(c - 0.52, c + 0.52, 0.02, 2.18, -0.17, (2, 1), bar=0.09, frame=(28, 30, 30), glass=(18, 19, 20), shop=True, use=HOUSE, level=0.012, cool=0.0)
    grille(f, c - 0.5, c + 0.5, 0.06, 2.14, -0.1, (4, 7))
    for s in (c - 1.18, c + 1.18):
        f.blocks([(s - 0.15, s + 0.15, 0.0, 2.62)], 0.16, 0.0, **WHITE)
        f.blocks([(s - 0.19, s + 0.19, 0.0, 0.2), (s - 0.19, s + 0.19, 2.5, 2.64)], 0.2, 0.0, **WHITE)
    f.blocks([(c - 1.42, c + 1.42, 2.62, 2.95)], 0.2, 0.0, **WHITE)
    f.run(moulding("classical", 0.2, 0.24), 2.93, c - 1.42, c + 1.42, out=0.18, **WHITE)
    for sign in (-1, 1):  # the two halves of the pediment roll up into scrolls
        line = [(c + sign * x, 3.13 + y) for x, y in ((1.62, 0.02), (1.25, 0.12), (0.9, 0.28), (0.62, 0.46), (0.42, 0.5))]
        f.sheet(shapely.LineString(line).buffer(0.075, cap_style="flat").union(shapely.Point(line[-1]).buffer(0.13)), 0.38, 0.05, **WHITE)
        f.sheet(shapely.Polygon([(c + sign * 1.6, 3.12), (c + sign * 0.42, 3.12), *line[::-1]]).buffer(0), 0.14, 0.0, **STUCCO)
    turned_ = shapely.Point(c, 3.42).buffer(0.25, quad_segs=6)
    f.sheet(turned_, 0.34, 0.1, **WHITE)
    f.sheet(shapely.affinity.scale(turned_, 0.8, 0.8), 0.36, color=(38, 42, 44), mat=PAINT)
    f.sheet(shapely.affinity.scale(turned_, 0.42, 0.42), 0.38, fine=True, color=(150, 140, 110), mat=METAL)
    # Balcony door with its bowed iron rail.
    f.pane(c - 0.52, c + 0.52, 3.74, 5.6, -0.18, (2, 3), bar=0.06, frame=(40, 42, 42), glass=(20, 22, 24), use=HOUSE, blinds=0.5, level=0.0085)
    grille(f, c - 0.5, c + 0.5, 3.78, 5.56, -0.08, (3, 5))
    f.blocks([(c - 0.66, c - 0.52, 3.7, 5.7), (c + 0.52, c + 0.66, 3.7, 5.7), (c - 0.7, c + 0.7, 5.62, 5.78)], 0.06, 0.0, **WHITE)
    rail(f.d, [f.plan(c + x, o) for x, o in ((-0.72, 0.02), (-0.66, 0.3), (-0.3, 0.44), (0.3, 0.44), (0.66, 0.3), (0.72, 0.02))], BASE + 3.72, 0.85, 0.075, 0.014, 5, 0.03, (0.05, 0.98), **IRON)
    f.blocks([(c - 0.74, c + 0.74, 3.62, 3.72)], 0.46, 0.0, **WHITE)
    for s in (c - 1.95, c + 1.95):  # lanterns
        f.blocks([(s - 0.08, s + 0.08, 1.95, 2.3)], 0.2, 0.05, color=(255, 206, 140), mat=LAMP, light=0.9, prog=WITH_LAMPS)
        f.blocks([(s - 0.1, s + 0.1, 2.3, 2.36), (s - 0.1, s + 0.1, 1.9, 1.95), (s - 0.02, s + 0.02, 2.36, 2.55)], 0.22, 0.0, fine=True, **IRON)
    f.blocks([(c - 2.75, c - 2.35, 1.35, 1.85), (c + 2.45, c + 2.85, 1.4, 1.7)], 0.03, fine=True, color=(66, 52, 36), mat=METAL)


def portico(S, M, f):
    b, d = S.main, S.fine
    c, out = MID, 2.72
    lit = dict(light=0.004, prog=WITH_LAMPS)
    white = WHITE | lit
    floor = [f.plan(s, o) for s, o in ((c - 3.35, 0.0), (c - 3.35, 3.2), (c + 3.35, 3.2), (c + 3.35, 0.0))]
    prism(b, floor, BASE - 1.0, BASE + 0.02, color=(186, 178, 160), mat=STONE)
    col = Stamp(lambda m: column(m, 5.88, 0.245, "winds", 16, look=white))
    for s in (-2.86, -1.52, 1.52, 2.86):
        col.put(b, [up(f.plan(c + s, out), BASE + 0.02)], f.right, f.away)
    for s in (c - 3.02, c + 3.02):  # pilasters on the wall
        f.blocks([(s - 0.25, s + 0.25, 0.0, 5.35)], 0.12, 0.0, **white)
        f.blocks([(s - 0.3, s + 0.3, 0.0, 0.28), (s - 0.29, s + 0.29, 5.3, 5.36), (s - 0.32, s + 0.32, 5.74, 5.9)], 0.17, 0.0, **white)
        f.blocks([(s - 0.27, s + 0.27, 5.36, 5.74)], 0.15, 0.0, **white)
        f.blocks([(s + x - 0.05, s + x + 0.05, 5.4, 5.66) for x in (-0.2, -0.07, 0.07, 0.2)], 0.2, 0.1, fine=True, **white)
    # Entablature on three sides.
    line = [f.plan(c - 3.14, 0.0), f.plan(c - 3.14, out + 0.3), f.plan(c + 3.14, out + 0.3), f.plan(c + 3.14, 0.0)]
    run(b, line, [(-0.56, 0.0), (0.0, 0.0), (0.0, 0.16), (0.035, 0.17), (0.035, 0.34), (0.07, 0.35), (0.07, 0.42), (0.0, 0.44), (0.0, 0.62), (0.06, 0.64), (0.06, 0.72), (0.27, 0.76), (0.27, 0.86), (0.35, 0.95), (0.0, 0.97)], BASE + 5.9, caps=False, **white)
    for p, q in zip(line, line[1:]):
        g = Face(b, d, p, q, BASE)
        g.studs(g.row(0.21, 0.03, g.L - 0.03), 0.11, 6.52, 6.64, 0.14, 0.0, faces="flrb", **white)
    back = Face(b, d, f.plan(c + 2.58, out - 0.26), f.plan(c - 2.58, out - 0.26), BASE)
    back.wall(0, 5.16, 5.9, 6.4, 0.0, ao=0.7, **white)
    for s, turn in ((c - 2.58, False), (c + 2.58, True)):
        p, q = f.plan(s, 0.0), f.plan(s, out - 0.26)
        g = Face(b, d, q, p, BASE) if not turn else Face(b, d, p, q, BASE)
        g.wall(0, g.L, 5.9, 6.4, 0.0, ao=0.7, **white)
    under(b, [f.plan(s, o) for s, o in ((c - 3.0, 0.0), (c - 3.0, out + 0.2), (c + 3.0, out + 0.2), (c + 3.0, 0.0))], BASE + 6.38, **white)
    turned(d, f.plan(c, 1.35), [(0.16, BASE + 5.75), (0.2, BASE + 6.05), (0.1, BASE + 6.2)], 8, color=(255, 214, 160), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    d.beam(np.array(up(f.plan(c, 1.35), BASE + 6.2)), np.array(up(f.plan(c, 1.35), BASE + 6.38)), 0.03, 0.03, **IRON)
    # Pediment: the wall behind it, an oval light in a wreath, sloping cornices with blocks under them.
    y0, y1, half = 6.86, 8.24, 3.14
    slope = (y1 - y0) / half
    oval = shapely.affinity.scale(shapely.Point(c, 7.32).buffer(0.32), 1.0, 0.68)
    f.cut(shapely.Polygon([(c - half, y0 - 0.02), (c + half, y0 - 0.02), (c, y1)]), [oval], 0.1, out=out + 0.24, **white)
    f.sheet(oval, out + 0.15, color=(26, 28, 30), mat=GLASS)
    f.sheet(oval.buffer(0.07).difference(oval), out + 0.29, out + 0.24, **white)
    leaf = [shapely.affinity.rotate(shapely.affinity.translate(shapely.affinity.scale(shapely.Point(0, 0).buffer(0.05, quad_segs=2), 1.6, 0.7), c + 0.46, 7.32), a, origin=(c, 7.32)) for a in range(0, 360, 20)]
    f.sheet(shapely.affinity.scale(shapely.union_all(leaf), 1.0, 0.72, origin=(c, 7.32)), out + 0.28, fine=True, **white)
    # Straight up from each eave to the point.
    for s in (-1, 1):
        a, z = (c + s * (half + 0.36), y0 - 0.02), (c, y1 + 0.13)
        for lo, hi, o0, o1 in ((-0.16, 0.0, out + 0.24, out + 0.52), (0.0, 0.17, out + 0.24, out + 0.66)):
            g = shapely.Polygon([(a[0], a[1] + lo), (z[0], z[1] + lo), (z[0], z[1] + hi), (a[0], a[1] + hi)])
            f.sheet(g if g.exterior.is_ccw else shapely.Polygon(list(g.exterior.coords)[::-1]), o1, o0, **white)
        n = 13
        for k in range(1, n):
            q = k / n
            x, y = a[0] + (z[0] - a[0]) * q, a[1] + (z[1] - a[1]) * q - 0.27
            f.sheet(shapely.Polygon([(x - 0.055, y - 0.055 * -s * slope), (x + 0.055, y + 0.055 * -s * slope), (x + 0.055, y + 0.12 + 0.055 * -s * slope), (x - 0.055, y + 0.12 - 0.055 * -s * slope)]), out + 0.4, out + 0.24, fine=True, **white)
    G = S.frame(M(c, 0)[0] + S.origin[0], M(c, 0)[1] + S.origin[1], 4.2)
    pitched(b, G, -out - 0.3, 5.2, -3.3, 3.3, BASE + 6.98, BASE + 8.32, ends=0.36, eaves=0.2, thick=0.1, roof=SHINGLE, trim=WHITE)


def chimney(S, f, s0, s1, out, h0, h1, shoulder=None):
    """Stone stack on a gable end."""
    parts = [(s0, s1, h0, shoulder or h1)] + ([(s0 + 0.25, s1 - 0.25, shoulder, h1)] if shoulder else [])
    for a, c, y0, y1 in parts:
        f.blocks([(a, c, y0, y1)], out, -0.3 if y1 == h1 else 0.0, faces="flrt", **ROCK)
        rubble(f.sub(a, c, out), shapely.box(0, max(y0, -0.2), c - a, y1), ROCKS, seed=int(y1 * 10))
    a, c = parts[-1][:2]
    f.blocks([(a - 0.08, c + 0.08, h1, h1 + 0.16)], out + 0.08, -0.4, color=(150, 140, 122), mat=STONE)
    for x in ((a * 2 + c) / 3, (a + c * 2) / 3):
        turned(f.b, f.plan(x, out / 2 - 0.1), [(0.17, f.base + h1), (0.15, f.base + h1 + 0.45), (0.0, f.base + h1 + 0.4)], 8, color=(120, 74, 58), mat=MATTE)


def block(S, M):
    """The two-storey house."""
    b = S.main
    S.on(BASE - 0.3)
    f = S.face(M(0, 0), M(WIDTH, 0), BASE)
    stone_front(f)
    doorway(f)
    portico(S, M, f)
    ridge = 9.42
    north, south, rear = S.face(M(0, DEPTH), M(0, 0), BASE), S.face(M(WIDTH, 0), M(WIDTH, DEPTH), BASE), S.face(M(WIDTH, DEPTH), M(0, DEPTH), BASE)
    for g, s in ((north, 9.1), (south, 2.0)):
        shape = gable_shape(DEPTH, -1.5, 6.28, ridge)
        holes = [shapely.box(s - 0.5, 3.95, s + 0.5, 5.45)] + ([shapely.box(s - 0.5, 0.5, s + 0.5, 2.6)] if g is north else [])
        g.cut(shape, holes, 0.17, reveal=dict(color=(196, 190, 176), mat=MATTE), **ROCK)
        rubble(g, shapely.Polygon([(0.02, -0.2), (DEPTH - 0.02, -0.2), (DEPTH - 0.02, 6.2), (DEPTH / 2, ridge - 0.06), (0.02, 6.2)]).difference(shapely.union_all([h.buffer(0.03) for h in holes])), ROCKS, seed=int(s * 7))
        for h in holes:
            x0, y0, x1, y1 = h.bounds
            g.pane(x0, x1, y0, y1, -0.16, (3, 4), **SASH)
            shutters(g, x0, x1, y0, y1, color=DARK)
            g.blocks([(x0 - 0.08, x1 + 0.08, y0 - 0.09, y0)], 0.07, -0.16, **WHITE)
    chimney(S, north, 4.45, 6.75, 0.8, -1.5, 10.35, 5.2)
    pitched(b, M, 0, WIDTH, 0, DEPTH, BASE + 6.28, BASE + ridge, ends=0.2, eaves=0.4, thick=0.15, roof=SHINGLE, trim=WHITE)
    stack = S.face(M(14.7, 5.0), M(14.7, 6.6), BASE)
    chimney(S, stack, 0.0, 1.6, 0.9, 8.8, 10.35)
    # Rear wall: white stucco, small windows in grilles, the gabled stair hall and a dormer.
    rear.wall(0, WIDTH, -1.5, 6.28, 0.0, **STUCCO)
    for s, h0, h1, w in ((1.9, 3.9, 5.3, 0.9), (3.9, 3.9, 5.3, 0.9), (16.3, 3.95, 5.4, 0.9), (2.6, 0.7, 2.5, 1.6)):
        rear.pane(s - w / 2, s + w / 2, h0, h1, 0.02, (3, 4), **SASH)
        rear.blocks([(s - w / 2 - 0.07, s + w / 2 + 0.07, h0 - 0.08, h0)], 0.08, 0.0, **WHITE)
        grille(rear, s - w / 2, s + w / 2, h0, h1, 0.1)
    g0, g1, deep = 6.0, 13.1, 14.35
    gable_ = S.face(M(g1, deep), M(g0, deep), BASE)
    L = g1 - g0
    half = shapely.Polygon(arc((L / 2, 6.55), 0.68, 0, 180, 12))
    gable_.cut(gable_shape(L, -1.5, 6.2, 8.2), [half], 0.12, **STUCCO)
    gable_.sheet(half, -0.1, color=(46, 48, 48), mat=PAINT)
    gable_.sheet(shapely.union_all([shapely.box(L / 2 - 0.7, 6.55 + k * 0.11, L / 2 + 0.7, 6.55 + k * 0.11 + 0.045) for k in range(7)]).intersection(half), -0.07, fine=True, **WHITE)
    gable_.pane(1.1, 1.9, 3.7, 5.15, 0.02, (2, 4), **SASH)
    grille(gable_, 1.1, 1.9, 3.7, 5.15, 0.1)
    gable_.pane(3.0, 4.1, 0.05, 2.3, 0.02, (2, 1), bar=0.1, frame=(210, 208, 200), glass=(24, 26, 28), shop=True, use=HOUSE, level=0.01, cool=0.0)
    for u, a, z in ((g0, deep, DEPTH), (g1, DEPTH, deep)):
        w = S.face(M(u, a), M(u, z), BASE)
        w.wall(0, w.L, -1.5, 6.2, 0.0, **STUCCO)
    e, n = (M((g0 + g1) / 2, 0)[k] + S.origin[k] for k in (0, 1))
    pitched(b, S.frame(e, n, 4.2), 6.5, deep, -L / 2, L / 2, BASE + 6.2, BASE + 8.2, ends=0.25, eaves=0.25, thick=0.13, roof=SHINGLE, trim=WHITE)
    e, n = (M(4.3, 0)[k] + S.origin[k] for k in (0, 1))
    D = S.frame(e, n, 4.2)
    pitched(b, D, 7.0, 9.55, -0.62, 0.62, BASE + 7.95, BASE + 8.35, ends=0.12, eaves=0.12, thick=0.08, roof=SHINGLE, trim=WHITE, gable=(None, WHITE), attic=BASE + 6.6)
    face = S.face(M(4.92, 9.55), M(3.68, 9.55), BASE)
    face.pane(0.22, 1.02, 6.85, 7.85, 0.02, (3, 3), **SASH)
    for u, a, z in ((3.68, 9.55, 7.0), (4.92, 7.0, 9.55)):
        S.face(M(u, a), M(u, z), BASE).wall(0, 2.55, 6.6, 7.95, 0.0, **WHITE)


def wings(S, M):
    b, d = S.main, S.fine
    # Music room to the south under a hipped roof.
    x0, x1 = WIDTH, WIDTH + 6.2
    f = S.face(M(x0, 0.7), M(x1, 0.7), BASE)
    f.cut(shapely.box(0, -1.5, 6.2, 3.2), [shapely.box(1.6, 0.7, 4.3, 2.55)], 0.14, **STUCCO)
    f.pane(1.6, 4.3, 0.7, 2.55, -0.13, (4, 3), **SASH)
    f.blocks([(1.45, 1.6, 0.6, 2.7), (4.3, 4.45, 0.6, 2.7), (1.45, 4.45, 2.55, 2.75), (1.4, 4.5, 0.58, 0.7)], 0.08, -0.1, **WHITE)
    f.run(moulding("classical", 0.2, 0.2), 2.74, 1.4, 4.5, out=0.05, **WHITE)
    f.studs(f.row(0.16, 1.5, 4.4), 0.08, 2.68, 2.76, 0.16, 0.0, **WHITE)
    s = S.face(M(x1, 0.7), M(x1, 7.1), BASE)
    s.wall(0, 6.4, -1.5, 3.2, 0.0, **STUCCO)
    s.pane(2.4, 4.0, 0.7, 2.5, 0.02, (3, 4), **SASH)
    shutters(s, 2.4, 4.0, 0.7, 2.5, color=DARK)
    e = S.face(M(x1, 7.1), M(x0, 7.1), BASE)
    e.wall(0, 6.2, -1.5, 3.2, 0.0, **STUCCO)
    e.pane(1.8, 4.4, 0.6, 2.5, 0.02, (4, 3), **SASH)
    grille(e, 1.8, 4.4, 0.6, 2.5, 0.08, (7, 4))
    pitched(b, M, x0 - 0.1, x1, 0.7, 7.1, BASE + 3.2, BASE + 4.85, ends=0.3, eaves=0.35, thick=0.13, roof=SHINGLE, trim=WHITE, hip=(0.0, 2.4))
    # North wing: low, white, with dark shutters.
    n0 = -7.2
    f = S.face(M(n0, 3.0), M(0, 3.0), BASE)
    f.wall(0, 7.2, -1.5, 3.05, 0.0, **STUCCO)
    for s in (1.9, 5.0):
        f.pane(s - 0.5, s + 0.5, 0.75, 2.35, 0.02, (3, 4), **SASH)
        shutters(f, s - 0.5, s + 0.5, 0.75, 2.35, color=DARK)
    pitched(b, M, n0, 0.0, 3.0, 11.2, BASE + 3.05, BASE + 4.95, ends=0.0, eaves=0.35, thick=0.13, roof=SHINGLE, trim=WHITE)
    # The hipped block at the end of the wing.
    e_, n_ = (M(-13.4, 0)[k] + S.origin[k] for k in (0, 1))
    H = S.frame(e_, n_, 4.2)
    ring = H.rect(2.6, -6.0, 14.6, 6.0)
    for i, g in enumerate(S.faces(ring, BASE)):
        g.wall(0, g.L, -1.5, 2.95, 0.0, **STUCCO)
        for s in np.arange(2.0, g.L - 1.2, 3.4):
            g.pane(s - 0.5, s + 0.5, 0.8, 2.35, 0.02, (3, 4), **SASH)
            if i == 3:
                shutters(g, s - 0.5, s + 0.5, 0.8, 2.35, color=DARK)
    pitched(b, H, 2.6, 14.6, -6.0, 6.0, BASE + 2.95, BASE + 4.5, ends=0.35, eaves=0.35, thick=0.13, roof=SHINGLE, trim=WHITE, hip=(4.6, 0.0), gable=(None, STUCCO))
    white = dict(color=(196, 194, 188))
    # Carport and service roofs, flat and white.
    for ring in (H.rect(14.6, -5.8, 27.6, 10.2), H.rect(27.6, -5.8, 32.5, 1.8), H.rect(8.0, 6.0, 14.6, 11.8)):
        deck(b, ring, BASE + 2.36, BASE + 2.46, 0.3, white, WHITE)
        run(b, ring, [(0.0, 0.0), (0.12, 0.0), (0.12, 0.3), (0.0, 0.3)], BASE + 2.16, closed=True, **WHITE)
        under(b, ring, BASE + 2.16, color=(200, 198, 192))
    for g, holes in ((S.face(H(27.6, -5.6), H(27.6, 10.0), BASE), ()), (S.face(H(14.6, -5.6), H(27.6, -5.6), BASE), (2.0, 6.0, 9.6)), (S.face(H(27.6, 10.0), H(14.8, 10.0), BASE), ())):
        if holes:
            g.wall(0, g.L, -1.5, 2.2, 0.0, **STUCCO)
            for s in holes:
                g.pane(s, s + 1.6, 0.7, 1.95, 0.02, (2, 2), **SASH)
        else:
            for s in np.linspace(0.2, g.L - 0.2, 4):
                g.blocks([(s - 0.14, s + 0.14, -1.5, 2.2)], 0.0, -0.28, faces="flr", **BROWN | dict(color=(126, 72, 56), mat=BRICK))
    inner = S.face(H(21.5, -5.6), H(21.5, 10.0), BASE)
    inner.wall(0, inner.L, -1.5, 2.2, 0.0, ao=0.7, **STUCCO)


def den(S, M):
    """The den behind the house with its roof terrace, long canopy and grilled windows."""
    b, d = S.main, S.fine
    u0, u1, v0, v1 = -7.2, 6.2, 10.9, 17.3
    top = 3.55
    E = S.face(M(u1, v1), M(u0, v1), BASE)
    L = E.L
    windows = ((1.3, 3.9), (5.6, 7.5), (9.2, 12.6))
    E.cut(shapely.box(0, -1.5, L, top), [shapely.box(a, 0.85, c, 2.15) for a, c in windows], 0.14, **STUCCO)
    for a, c in windows:
        E.pane(a, c, 0.85, 2.15, -0.13, (max(2, round((c - a) / 1.2)), 1), bar=0.05, frame=(50, 50, 48), glass=(26, 27, 28), use=HOUSE, blinds=0.35, level=0.009)
        grille(E, a, c, 0.85, 2.15, 0.02, (round((c - a) / 0.42), 3))
        m = (a + c) / 2
        E.blocks([(m - 0.42, m + 0.42, 0.28, 0.75)], 0.35, 0.0, color=(178, 176, 168), mat=PAINT)
        E.blocks([(m - 0.36, m + 0.36, h, h + 0.02) for h in np.arange(0.34, 0.7, 0.06)], 0.365, 0.35, faces="fb", fine=True, color=(90, 90, 86), mat=PAINT)
    s = S.face(M(u1, 14.35), M(u1, v1), BASE)
    s.wall(0, s.L, -1.5, top, 0.0, **STUCCO)
    s.pane(1.0, 1.95, 0.02, 2.2, 0.02, (1, 1), bar=0.1, frame=(40, 42, 42), glass=(24, 24, 24), shop=True, use=HOUSE, level=0.012, cool=0.0)
    ring = [M(u0, v0), M(u1, v0), M(u1, v1), M(u0, v1)]
    deck(b, ring, BASE + 3.4, BASE + top, 0.2, dict(color=(190, 188, 182)), STUCCO, WHITE)
    run(b, [M(u1, 14.35), M(u1, v1), M(u0, v1)], moulding("plain", 0.2, 0.16), BASE + top - 0.2, **WHITE)
    n = S.face(M(u0, v1), M(u0, 14.7), BASE)
    n.wall(0, n.L, -1.5, top, 0.0, **STUCCO)
    rail(d, [M(4.5, v1 - 0.25), M(u0 + 0.25, v1 - 0.25), M(u0 + 0.25, v0 + 0.3)], BASE + top, 1.0, 0.13, 0.016, 1.8, 0.04, (0.1, 1.0), **IRON)
    # Stair to the roof: a plain white box beside the gable.
    box = [M(4.5, 11.1), M(6.2, 11.1), M(6.2, 16.6), M(4.5, 16.6)]
    prism(b, box, BASE + 3.4, BASE + 5.75, **STUCCO)
    run(b, box, [(0, 0), (0.09, 0), (0.09, 0.1), (0, 0.12)], BASE + 5.7, closed=True, **WHITE)
    door = S.face(M(4.5, 16.6), M(4.5, 11.1), BASE)
    door.pane(2.8, 3.7, 3.5, 5.4, 0.02, (1, 1), color=(214, 212, 204), mat=PAINT, frame=(200, 198, 190), glass=(190, 188, 182), use=HOUSE, level=0.0, blinds=1.0)
    # Canvas along the whole back, on iron posts where it covers the porch.
    C = S.face(M(13.2, v1), M(u0, v1), BASE)
    C.awning(0.0, C.L, 2.95, 1.5, 0.75, TEAL, 0.22, scallop=0.06)
    quads(b, [[C.at(0, 2.95, -3.0), C.at(7.0, 2.95, -3.0), C.at(7.0, 2.95, 0.03), C.at(0, 2.95, 0.03)][::-1]], color=TEAL)
    quads(b, [[C.at(0, 2.93, -3.0), C.at(7.0, 2.93, -3.0), C.at(7.0, 2.93, 0.03), C.at(0, 2.93, 0.03)]], color=np.array(TEAL) * 0.7, ao=0.6)
    for s in (0.2, 2.4, 4.7, 6.9):
        for x in (-0.12, 0.12):
            d.beam(C.at(s + x, -0.1, 1.42), C.at(s + x, 2.2, 1.42), 0.025, 0.025, up=tuple(C.away), **IRON)
        for h in np.arange(0.1, 2.0, 0.3):
            d.beam(C.at(s - 0.12, h, 1.42), C.at(s + 0.12, h + 0.3, 1.42), 0.02, 0.02, up=tuple(C.away), **IRON)
    prism(b, [C.plan(s, o) for s, o in ((-0.2, -3.0), (7.1, -3.0), (7.1, 1.7), (-0.2, 1.7))], BASE - 1.2, BASE - 0.16, color=(168, 150, 126), mat=STONE)
    for s in (1.2, 2.9, 5.2):  # white iron seats on the porch
        g = C.sub(s, s + 1.1, -0.6)
        g.base = BASE - 0.16
        g.blocks([(0, 1.1, 0.4, 0.44), (0, 1.1, 0.44, 0.85)], np.array([0.5, 0.04]), np.array([0.0, 0.0]), fine=True, **WHITE)
        g.blocks([(x, x + 0.05, 0, 0.42) for x in (0.0, 1.05)], 0.48, 0.0, fine=True, **WHITE)


def terrace(S, M, f):
    """Rough stone steps between the lions, beds, hedges, benches and the brick walk."""
    b, d = S.main, S.fine
    c = MID
    P = lambda s, o: f.plan(s, o)
    pave = dict(color=(150, 132, 108), mat=STONE)
    top = [P(s, o) for s, o in ((c - 3.6, 3.2), (c - 2.0, 5.7), (c + 2.0, 5.7), (c + 3.6, 3.2))]
    prism(b, top, BASE - 1.6, BASE, **pave)
    for k in range(4):
        y = BASE - 0.17 * (k + 1)
        ring = [P(s, o) for s, o in ((c - 1.75, 5.6), (c - 1.75, 6.06 + 0.4 * k), (c + 1.75, 6.06 + 0.4 * k), (c + 1.75, 5.6))]
        prism(b, ring, BASE - 1.6, y, **pave)
    for s in (-1, 1):
        # Cheek walls and pedestals of the same stone as the house.
        for (a, z, o0, o1, h) in ((1.78, 2.35, 4.7, 6.4, 0.12), (1.8, 2.95, 6.4, 7.55, 0.2)):
            s0, s1 = sorted((c + s * a, c + s * z))
            g = f.sub(s0, s1, o1)
            ring = [P(s0, o0), P(s1, o0), P(s1, o1), P(s0, o1)]
            prism(b, ring, BASE - 1.9, BASE + h, **ROCK)
            for face in S.faces(ring, BASE):
                rubble(face, shapely.box(0.0, -1.0, face.L, h), ROCKS, seed=int(o1 * 9 + s), rows=(0.14, 0.24), wide=(0.2, 0.5))
            lid(b, grow(ring, 0.05), BASE + h + 0.05, color=(164, 148, 122), mat=STONE)
        lion(S.fine, P(c + s * 2.38, 6.95), BASE + 0.28, np.degrees(np.arctan2(f.o[1], f.o[0])), 1.05, **(WHITE | dict(light=0.002, prog=WITH_LAMPS)))
        urn(b, P(c + s * 2.07, 5.35), BASE + 0.16, 0.75, 12, (50, 74, 42))
        urn(b, P(c + s * 3.0, 4.4), BASE, 0.6, 12, (50, 74, 42))
        # White iron bench at the foot of the steps.
        g = f.sub(*sorted((c + s * 3.15, c + s * 4.65)), 7.7)
        g.base = BASE - 0.85
        g.blocks([(0, 1.5, 0.42, 0.46)], 0.5, 0.04, fine=True, **WHITE)
        lace = shapely.box(0.0, 0.46, 1.5, 0.95).difference(shapely.union_all([shapely.Point(x, y).buffer(0.055, quad_segs=2) for x in np.arange(0.1, 1.5, 0.14) for y in (0.56, 0.7, 0.84)]))
        g.sheet(lace, 0.05, fine=True, **WHITE)
        g.sheet(shapely.box(0.05, 0.0, 0.12, 0.42).union(shapely.box(1.38, 0.0, 1.45, 0.42)), 0.48, fine=True, **WHITE)
    green, dark = (52, 70, 40), (36, 52, 32)
    top_ = BASE - 0.05
    hedge(b, [P(-0.6, 2.0), P(4.0, 2.0), P(6.1, 1.9)], top_, 1.25, 1.1, dark)
    hedge(b, [P(13.4, 1.9), P(16.0, 2.0), P(WIDTH + 0.8, 2.0)], top_, 1.25, 1.1, dark)
    for s in (-1, 1):
        hedge(b, [P(c + s * 3.5, 4.3), P(c + s * 2.45, 5.9)], BASE - 0.1, 0.32, 0.9, green)
        hedge(b, [P(c + s * 3.7, 4.6), P(c + s * 6.5, 4.9), P(c + s * 9.6, 4.0)], BASE - 0.15, 0.3, 0.55, green)
        for o, r, h in ((3.9, 0.75, 1.7), (3.75, 0.5, 1.0)):
            q = P(c + s * (3.05 if r > 0.6 else 4.3), o)
            turned(b, q, [(r * 0.7, BASE - 0.1), (r, BASE + h * 0.45), (r * 0.8, BASE + h * 0.8), (0.0, BASE + h)], 10, color=dark, mat=PLANTING)
    walk = [P(s, o) for s, o in smooth([(c - 3.2, 3.9), (c - 5.2, 3.75), (c - 7.6, 3.4), (c - 10.0, 3.9), (c - 13.0, 5.6)], 0.7)]
    ribbon(b, walk, 1.5, lambda q: np.maximum(GROUND.many(np.asarray(q) + S.origin), BASE - 0.5), 0.14, color=(122, 74, 60), mat=BRICK)


def build(S):
    M = frame(S)
    block(S, M)
    wings(S, M)
    den(S, M)
    terrace(S, M, S.face(M(0, 0), M(WIDTH, 0), BASE))
    S.place("graceland", "Graceland", "Built in 1939 and bought by Elvis Presley on 19 March 1957. A museum since 7 June 1982, with about 600,000 visitors a year.",
            [M(0, 0), M(6.3, 0), M(6.3, -3.1), M(13.2, -3.1), M(13.2, 0), M(WIDTH + 6.2, 0.7), M(WIDTH + 6.2, 7.1), M(WIDTH, 7.1), M(WIDTH, 11.1), M(13.1, 14.35), M(13.2, 18.7), M(-7.2, 18.7), M(-19.4, 14.6), M(-19.4, 2.6), M(-7.2, 3.0)], BASE, BASE + 9.6)
