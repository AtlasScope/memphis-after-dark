"""Graceland: the house of 1939 with its portico, wings, den and rear terrace.

Walls, ridges and eaves are measured in the lidar of 2017 (the house is turned by 4.2 degrees), openings and ornament are
drawn from photographs of 2010 to 2024. Parts of the north wing lie under trees in every survey and are estimated.
"""
from .kit import *  # noqa: F403
from .sculpture import conifer, lilyturf, lion, settee, tulip

BASE = 32.1  # floor of the front terrace
BACK = 12.95  # rear wall of the stair hall's gable, metres behind the front
WIDTH, DEPTH = 19.2, 10.1
TURN = -84.15  # heading of the front from north to south, from the slopes of the roofs in the survey
SIDE = TURN + 90.0  # and of its depth
MID = 9.75  # middle of the portico

ROCK = dict(color=(134, 124, 106), mat=STONE, grain=2.4)
ROCKS = (142, 131, 112)
WHITE = dict(color=(224, 222, 215), mat=PAINT)
STUCCO = dict(color=(216, 214, 206), mat=MATTE)
SHINGLE = dict(color=(88, 76, 68), mat=WOOD)
DARK = (24, 42, 36)
IRON = dict(color=(28, 30, 30), mat=PAINT)
BROWN = dict(color=(70, 54, 44), mat=PAINT)
SASH = dict(bar=0.0155, frame=(220, 218, 210), glass=(26, 28, 30), use=HOUSE, blinds=0.55, level=0.0085, cool=0.0)
TEAL = (24, 92, 92)


def frame(S, east=3375.35, north=-10980.5, turn=TURN):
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
    box = shapely.box(s0, h0, s1, h1)
    for g in shapely.intersection(lines, box):  # one strip per bar: cut out of one sheet, every crossing would cost eight triangles
        if g.length > 0.02:
            f.sheet(g.buffer(0.0065, cap_style="flat"), out, fine=2, **look)
    f.sheet(box.boundary.buffer(0.012, join_style="mitre"), out, fine=2, **look)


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
    windows = (2.2, 5.52, 13.68, 17.0)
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
        f.pane(a, c, 3.95, 5.45, -0.16, (3, 4), **(SASH | dict(glass=(112, 112, 106))))  # white curtains stand behind the panes
        for h in (1.6, 4.7):
            f.blocks([(a, c, h - 0.03, h + 0.03)], -0.12, -0.16, faces="fb", fine=True, **WHITE)
        for h0, h1 in ((0.42, 2.74), (3.95, 5.45)):  # the sash frames
            f.sheet(shapely.box(a, h0, c, h1).difference(shapely.box(a + 0.045, h0 + 0.06, c - 0.045, h1 - 0.045)), -0.13, -0.16, **WHITE)
        f.blocks([(a - 0.08, c + 0.08, 0.33, 0.42), (a - 0.08, c + 0.08, 3.86, 3.95), (a - 0.03, c + 0.03, 2.74, 2.82)], 0.07, -0.16, faces="flrtb", **WHITE)
        shutters(f, a, c, 0.42, 2.76, color=DARK)
        shutters(f, a, c, 3.95, 5.45, color=DARK)
        grille(f, a + 0.03, c - 0.03, 3.98, 5.42, -0.05, (5, 5))
        grille(f, a + 0.03, c - 0.03, 0.46, 2.74, -0.05, (5, 8))
        voussoirs(f, s, 2.8)
    # White planter boxes under the windows beside the portico.
    for s in (5.3, 13.9):
        f.blocks([(s - 0.95, s + 0.95, -0.3, 0.3)], 0.62, 0.12, **WHITE)
        f.blocks([(s - 0.88, s + 0.88, 0.3, 0.52)], 0.56, 0.18, color=(46, 62, 38), mat=PLANTING)
    f.blocks([(-0.05, 6.5, 5.55, 6.05), (13.0, WIDTH + 0.05, 5.55, 6.05)], 0.05, -0.02, faces="flrb", **WHITE)
    for s0, s1 in ((-0.05, 6.4), (13.1, WIDTH + 0.05)):
        f.run([(0, 0), (0.07, 0.0), (0.09, 0.09), (0.2, 0.16), (0.2, 0.2), (0, 0.2)], 5.86, s0, s1, out=0.05, **WHITE)
    for s in (0.22, WIDTH - 0.22):
        f.blocks([(s - 0.055, s + 0.055, -0.3, 5.5)], 0.14, 0.04, **BROWN)
        f.blocks([(s - 0.13, s + 0.13, 5.4, 5.72)], 0.22, 0.02, **BROWN)


def floods(f):
    """What lights the front by night: two floodlights on the lawn and the lantern under the roof of the portico."""
    return Flood([up(f.plan(MID + x, 9.0), BASE - 0.4) for x in (-4.2, 4.2)] + [up(f.plan(MID, 1.35), BASE + 5.95)], (260.0, 260.0, 14.0))


def doorway(f):
    """Entrance with columns, broken curved pediment, stained glass, and the balcony door above."""
    c = MID
    wall = shapely.box(6.42, -1.5, 13.08, 6.3)
    f.cut(wall, [shapely.box(c - 1.0, 0.0, c + 1.0, 2.62), shapely.box(c - 0.52, 3.72, c + 0.52, 5.62)], 0.2, light=floods(f), prog=LAMPLIGHT, **STUCCO)
    f.pane(c - 0.98, c - 0.62, 0.55, 2.2, -0.18, (1, 5), bar=0.03, frame=(60, 60, 58), glass=(20, 36, 92), use=HOUSE, blinds=0.0, level=0.02, cool=1.0)
    f.pane(c + 0.62, c + 0.98, 0.55, 2.2, -0.18, (1, 5), bar=0.03, frame=(60, 60, 58), glass=(20, 36, 92), use=HOUSE, blinds=0.0, level=0.02, cool=1.0)
    f.pane(c - 0.98, c + 0.98, 2.24, 2.6, -0.18, (6, 1), bar=0.03, frame=(60, 60, 58), glass=(24, 40, 96), use=HOUSE, blinds=0.0, level=0.02, cool=1.0)
    f.blocks([(c - 1.0, c - 0.6, 0.0, 0.55), (c + 0.6, c + 1.0, 0.0, 0.55), (c - 0.62, c - 0.52, 0, 2.24), (c + 0.52, c + 0.62, 0, 2.24), (c - 1.0, c + 1.0, 2.18, 2.26)], -0.08, -0.2, **WHITE)
    f.pane(c - 0.52, c + 0.52, 0.02, 2.18, -0.17, (2, 1), bar=0.09, frame=(28, 30, 30), glass=(18, 19, 20), use=HOUSE, level=0.012, cool=0.0)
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
    c, out = MID, 2.99
    lit = dict(light=floods(f), prog=LAMPLIGHT)
    white = WHITE | lit
    floor = [f.plan(s, o) for s, o in ((c - 3.35, 0.0), (c - 3.35, 3.45), (c + 3.35, 3.45), (c + 3.35, 0.0))]
    prism(b, floor, BASE - 1.0, BASE + 0.02, color=(186, 178, 160), mat=STONE)
    near = Flood([(x, -0.4, 6.0) for x in (-4.2, 4.2)], 260.0)  # the same lamps, as a column between them has them before it
    col = Stamp(lambda m: column(m, 5.88, 0.245, "winds", 16, look=white | dict(light=near)))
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
    G = S.frame(M(c, 0)[0] + S.origin[0], M(c, 0)[1] + S.origin[1], SIDE)
    pitched(b, G, -out - 0.3, 5.2, -3.3, 3.3, BASE + 6.98, BASE + 8.32, ends=0.36, eaves=0.2, thick=0.1, roof=SHINGLE, trim=WHITE)


def chimney(S, f, s0, s1, out, h0, h1, shoulder=None, back=-0.3):
    """Stone stack on a gable end."""
    parts = [(s0, s1, h0, shoulder or h1)] + ([(s0 + 0.25, s1 - 0.25, shoulder, h1)] if shoulder else [])
    for a, c, y0, y1 in parts:
        f.blocks([(a, c, y0, y1)], out, back if y1 == h1 else 0.0, faces="flrtb", **ROCK)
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
    for g, s in ((north, 8.1), (south, 2.0)):
        shape = gable_shape(DEPTH, -1.5, 6.28, ridge)
        holes = [shapely.box(s - 0.5, 3.95, s + 0.5, 5.45)] + ([shapely.box(s - 0.5, 0.5, s + 0.5, 2.6)] if g is north else [])
        g.cut(shape, holes, 0.17, reveal=dict(color=(196, 190, 176), mat=MATTE), **ROCK)
        rubble(g, shapely.Polygon([(0.02, -0.2), (DEPTH - 0.02, -0.2), (DEPTH - 0.02, 6.2), (DEPTH / 2, ridge - 0.06), (0.02, 6.2)]).difference(shapely.union_all([h.buffer(0.03) for h in holes])), ROCKS, seed=int(s * 7))
        for h in holes:
            x0, y0, x1, y1 = h.bounds
            g.pane(x0, x1, y0, y1, -0.16, (3, 4), **SASH)
            shutters(g, x0, x1, y0, y1, color=DARK)
            g.blocks([(x0 - 0.08, x1 + 0.08, y0 - 0.09, y0)], 0.07, -0.16, **WHITE)
    chimney(S, north, 3.25, 5.5, 0.5, -1.5, 10.35, 5.2, back=-0.68)
    pitched(b, M, 0, WIDTH, 0, DEPTH, BASE + 6.28, BASE + ridge, ends=0.2, eaves=0.4, thick=0.15, roof=SHINGLE, trim=WHITE)
    stack = S.face(M(14.95, 5.0), M(14.95, 6.4), BASE)
    chimney(S, stack, 0.0, 1.4, 0.9, 8.6, 10.35, back=-0.75)
    # Rear wall: white stucco, small windows in grilles, the gabled stair hall and a dormer.
    rear.wall(0, WIDTH, -1.5, 6.28, 0.0, **STUCCO)
    for s, h0, h1, w in ((1.9, 3.9, 5.3, 0.9), (3.9, 3.9, 5.3, 0.9), (16.3, 3.95, 5.4, 0.9), (2.6, 0.7, 2.5, 1.6)):
        rear.pane(s - w / 2, s + w / 2, h0, h1, 0.02, (3, 4), **SASH)
        rear.blocks([(s - w / 2 - 0.07, s + w / 2 + 0.07, h0 - 0.08, h0)], 0.08, 0.0, **WHITE)
        grille(rear, s - w / 2, s + w / 2, h0, h1, 0.1)
    g0, g1, deep = 6.75, 13.85, BACK
    gable_ = S.face(M(g1, deep), M(g0, deep), BASE)
    L = g1 - g0
    half = shapely.Polygon(arc((L / 2, 6.55), 0.68, 0, 180, 12))
    gable_.cut(gable_shape(L, -1.5, 6.2, 8.2), [half], 0.12, **STUCCO)
    gable_.sheet(half, -0.1, color=(46, 48, 48), mat=PAINT)
    gable_.sheet(shapely.union_all([shapely.box(L / 2 - 0.7, 6.55 + k * 0.11, L / 2 + 0.7, 6.55 + k * 0.11 + 0.045) for k in range(7)]).intersection(half), -0.07, fine=True, **WHITE)
    gable_.pane(1.1, 1.9, 3.7, 5.15, 0.02, (2, 4), **SASH)
    grille(gable_, 1.1, 1.9, 3.7, 5.15, 0.1)
    gable_.pane(3.0, 4.1, 0.05, 2.3, 0.02, (2, 1), bar=0.1, frame=(210, 208, 200), glass=(24, 26, 28), use=HOUSE, level=0.01, cool=0.0)
    for u, a, z in ((g0, deep, DEPTH), (g1, DEPTH, deep)):
        w = S.face(M(u, a), M(u, z), BASE)
        w.wall(0, w.L, -1.5, 6.2, 0.0, **STUCCO)
    e, n = (M((g0 + g1) / 2, 0)[k] + S.origin[k] for k in (0, 1))
    pitched(b, S.frame(e, n, SIDE), 6.5, deep, -L / 2, L / 2, BASE + 6.2, BASE + 8.2, ends=0.25, eaves=0.25, thick=0.13, roof=SHINGLE, trim=WHITE)
    e, n = (M(5.25, 0)[k] + S.origin[k] for k in (0, 1))
    D = S.frame(e, n, SIDE)
    pitched(b, D, 6.6, 9.15, -0.62, 0.62, BASE + 7.95, BASE + 8.35, ends=0.12, eaves=0.12, thick=0.08, roof=SHINGLE, trim=WHITE, gable=(None, WHITE), attic=BASE + 6.6)
    face = S.face(M(5.87, 9.15), M(4.63, 9.15), BASE)
    face.pane(0.22, 1.02, 6.85, 7.85, 0.02, (3, 3), **SASH)
    for u, a, z in ((4.63, 9.15, 6.6), (5.87, 6.6, 9.15)):
        S.face(M(u, a), M(u, z), BASE).wall(0, 2.55, 6.6, 7.95, 0.0, **WHITE)


def wings(S, M):
    b, d = S.main, S.fine
    # Music room to the south, and the covered way from its end to the trophy building.
    x0, x1 = WIDTH, WIDTH + 5.1
    f = S.face(M(x0, 0.5), M(x1, 0.5), BASE)
    f.cut(shapely.box(0, -1.5, 5.1, 3.2), [shapely.box(1.2, 0.7, 3.9, 2.55)], 0.14, **STUCCO)
    f.pane(1.2, 3.9, 0.7, 2.55, -0.13, (4, 3), **SASH)
    f.blocks([(1.05, 1.2, 0.6, 2.7), (3.9, 4.05, 0.6, 2.7), (1.05, 4.05, 2.55, 2.75), (1.0, 4.1, 0.58, 0.7)], 0.08, -0.1, **WHITE)
    f.run(moulding("classical", 0.2, 0.2), 2.74, 1.0, 4.1, out=0.05, **WHITE)
    f.studs(f.row(0.16, 1.1, 4.0), 0.08, 2.68, 2.76, 0.16, 0.0, **WHITE)
    s = S.face(M(x1, 0.5), M(x1, 5.5), BASE)
    s.wall(0, 5.0, -1.5, 3.2, 0.0, **STUCCO)
    s.pane(1.6, 2.6, 0.05, 2.15, 0.02, (2, 4), **SASH)
    e = S.face(M(x1, 5.5), M(x0, 5.5), BASE)
    e.wall(0, 5.1, -1.5, 3.2, 0.0, **STUCCO)
    e.pane(1.3, 3.9, 0.6, 2.5, 0.02, (4, 3), **SASH)
    grille(e, 1.3, 3.9, 0.6, 2.5, 0.08, (7, 4))
    pitched(b, M, x0 - 0.1, x1, 0.5, 5.5, BASE + 3.2, BASE + 4.75, ends=0.3, eaves=0.35, thick=0.13, roof=SHINGLE, trim=WHITE, gable=(None, STUCCO))
    pitched(b, M, x1, 31.0, 1.25, 3.95, BASE + 2.8, BASE + 3.35, ends=0.0, eaves=0.35, thick=0.1, roof=SHINGLE, trim=WHITE, gable=(WHITE, WHITE))
    for u in (24.7, 26.8, 28.9, 30.8):
        for v in (1.25, 3.95):
            b.beam(up(M(u, v), BASE - 1.4), up(M(u, v), BASE + 2.8), 0.12, 0.12, up=(1, 0, 0), **WHITE)
    prism(b, [M(x1, 1.0), M(31.0, 1.0), M(31.0, 4.2), M(x1, 4.2)], BASE - 1.8, BASE - 0.12, color=(120, 80, 67), mat=BRICK)
    # North wing: low, white, with dark shutters, its roof stepping down once.
    n0, n1 = -7.2, -17.75
    f = S.face(M(n0, 4.35), M(0, 4.35), BASE)
    f.wall(0, 7.2, -1.5, 3.0, 0.0, **STUCCO)
    for s in (1.9, 5.0):
        f.pane(s - 0.5, s + 0.5, 0.75, 2.35, 0.02, (3, 4), **SASH)
        shutters(f, s - 0.5, s + 0.5, 0.75, 2.35, color=DARK)
    pitched(b, M, n0, 0.0, 4.35, 10.55, BASE + 2.98, BASE + 4.89, vr=7.45, ends=0.0, eaves=0.35, thick=0.13, roof=SHINGLE, trim=WHITE)
    pitched(b, M, n1, n0, 4.95, 11.9, BASE + 2.4, BASE + 4.41, vr=8.2, ends=0.3, eaves=0.35, thick=0.13, roof=SHINGLE, trim=WHITE, gable=(STUCCO, None))
    # Behind its end a broad gable runs back; H: u from the front to the back, v to the north of the ridge.
    e_, n_ = (M(-12.45, 0)[k] + S.origin[k] for k in (0, 1))
    H = S.frame(e_, n_, SIDE)
    ring = H.rect(4.95, -6.1, 16.05, 5.05)
    for i, g in enumerate(S.faces(ring, BASE)):
        g.wall(0, g.L, -1.5, 2.4 if i == 3 else 2.57, 0.0, **STUCCO)
        for s in np.arange(2.0, g.L - 1.2, 3.4) if i else ():
            g.pane(s - 0.5, s + 0.5, 0.6, 1.95, 0.02, (3, 4), **SASH)
            if i == 3:
                shutters(g, s - 0.5, s + 0.5, 0.6, 1.95, color=DARK)
    pitched(b, H, 8.4, 16.05, -6.1, 5.05, BASE + 2.57, BASE + 4.31, vr=0.0, ends=0.3, eaves=0.3, thick=0.13, roof=SHINGLE, trim=WHITE, gable=(None, STUCCO))
    white = dict(color=(196, 194, 188))
    # Carport and service roofs, flat and white.
    for ring in (H.rect(16.36, 0.2, 29.8, 9.45), H.rect(16.36, -7.55, 35.7, 0.2), H.rect(10.8, 5.05, 16.36, 11.95)):
        deck(b, ring, BASE + 2.26, BASE + 2.36, 0.3, white, WHITE)
        run(b, ring, [(0.0, 0.0), (0.12, 0.0), (0.12, 0.3), (0.0, 0.3)], BASE + 2.06, closed=True, **WHITE)
        under(b, ring, BASE + 2.06, color=(200, 198, 192))
    south = S.face(H(16.05, -7.3), H(29.6, -7.3), BASE)
    south.wall(0, south.L, -1.5, 2.1, 0.0, **STUCCO)
    for s in (2.0, 6.0, 9.6):
        south.pane(s, s + 1.6, 0.7, 1.9, 0.02, (2, 2), **SASH)
    for g in (S.face(H(35.5, -7.3), H(35.5, 0.7), BASE), S.face(H(29.6, 1.1), H(29.6, 9.25), BASE), S.face(H(29.6, 9.25), H(16.6, 9.25), BASE)):
        for s in np.linspace(0.2, g.L - 0.2, 4):
            g.blocks([(s - 0.14, s + 0.14, -1.5, 2.1)], 0.0, -0.28, faces="flr", **BROWN | dict(color=(124, 80, 65), mat=BRICK))
    inner = S.face(H(23.2, -7.3), H(23.2, 9.25), BASE)
    inner.wall(0, inner.L, -1.5, 2.1, 0.0, ao=0.7, **STUCCO)


def den(S, M):
    """The den behind the house with its roof terrace, long canopy and grilled windows."""
    b, d = S.main, S.fine
    u0, u1, v0, v1 = -5.9, 7.65, 10.0, 16.4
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
    s = S.face(M(u1, BACK), M(u1, v1), BASE)
    s.wall(0, s.L, -1.5, top, 0.0, **STUCCO)
    s.pane(1.0, 1.95, 0.02, 2.2, 0.02, (1, 1), bar=0.1, frame=(40, 42, 42), glass=(24, 24, 24), use=HOUSE, level=0.012, cool=0.0)
    ring = [M(u0, v0), M(u1, v0), M(u1, v1), M(u0, v1)]
    deck(b, ring, BASE + 3.4, BASE + top, 0.2, dict(color=(190, 188, 182)), STUCCO, WHITE)
    run(b, [M(u1, BACK), M(u1, v1), M(u0, v1)], moulding("plain", 0.2, 0.16), BASE + top - 0.2, **WHITE)
    n = S.face(M(u0, v1), M(u0, 15.0), BASE)
    n.wall(0, n.L, -1.5, top, 0.0, **STUCCO)
    rail(d, [M(6.05, v1 - 0.25), M(u0 + 0.25, v1 - 0.25), M(u0 + 0.25, v0 + 0.6)], BASE + top, 1.0, 0.13, 0.016, 1.8, 0.04, (0.1, 1.0), **IRON)
    # Stair to the roof: a plain white box beside the gable.
    box = [M(6.05, 11.0), M(7.65, 11.0), M(7.65, v1), M(6.05, v1)]
    prism(b, box, BASE + 3.4, BASE + 5.75, **STUCCO)
    run(b, box, [(0, 0), (0.09, 0), (0.09, 0.1), (0, 0.12)], BASE + 5.7, closed=True, **WHITE)
    door = S.face(M(6.05, v1), M(6.05, 11.0), BASE)
    door.pane(2.8, 3.7, 3.5, 5.4, 0.02, (1, 1), color=(214, 212, 204), mat=PAINT, frame=(200, 198, 190), glass=(190, 188, 182), use=HOUSE, level=0.0, blinds=1.0)
    # Canvas along the whole back, on iron posts where it covers the porch.
    C = S.face(M(13.7, v1), M(u0, v1), BASE)
    C.awning(0.0, C.L, 2.55, 1.15, 0.6, TEAL, 0.2, scallop=0.06)
    deep = v1 - BACK
    quads(b, [[C.at(0, 2.98, -deep), C.at(6.05, 2.98, -deep), C.at(6.05, 2.55, 0.03), C.at(0, 2.55, 0.03)][::-1]], color=TEAL)
    quads(b, [[C.at(0, 2.96, -deep), C.at(6.05, 2.96, -deep), C.at(6.05, 2.53, 0.03), C.at(0, 2.53, 0.03)]], color=np.array(TEAL) * 0.7, ao=0.6)
    for s in (0.2, 2.1, 4.0, 5.9):
        for x in (-0.12, 0.12):
            d.beam(C.at(s + x, -0.1, 1.05), C.at(s + x, 1.95, 1.05), 0.025, 0.025, up=tuple(C.away), **IRON)
        for h in np.arange(0.1, 1.7, 0.3):
            d.beam(C.at(s - 0.12, h, 1.05), C.at(s + 0.12, h + 0.3, 1.05), 0.02, 0.02, up=tuple(C.away), **IRON)
    prism(b, [C.plan(s, o) for s, o in ((-0.2, -3.45), (6.05, -3.45), (6.05, 1.3), (-0.2, 1.3))], BASE - 1.2, BASE - 0.16, color=(168, 150, 126), mat=STONE)
    for s in (0.6, 2.2, 3.9):  # white iron seats on the porch
        g = C.sub(s, s + 1.1, -0.6)
        g.base = BASE - 0.16
        g.blocks([(0, 1.1, 0.4, 0.44), (0, 1.1, 0.44, 0.85)], np.array([0.5, 0.04]), np.array([0.0, 0.0]), fine=True, **WHITE)
        g.blocks([(x, x + 0.05, 0, 0.42) for x in (0.0, 1.05)], 0.48, 0.0, fine=True, **WHITE)


def terrace(S, M, f):
    """The way up to the door: steps between two low walls that splay to the piers of the lions, urns at the walls' inner ends,
    benches before them and beds behind them. Measured in a frontal photograph against the columns and windows; the few
    points the survey has under the tree there agree."""
    b, d = S.main, S.fine
    c = MID
    P = lambda s, o: f.plan(s, o)
    pave = dict(color=(150, 132, 108), mat=STONE)
    prism(b, [P(c + s, o) for s, o in ((-3.5, 3.2), (-1.55, 5.0), (-1.55, 5.5), (1.55, 5.5), (1.55, 5.0), (3.5, 3.2))], BASE - 1.6, BASE, **pave)
    for k in range(3):
        o = 6.1 + 0.4 * k
        prism(b, [P(c - 1.55, 5.4), P(c - 1.55, o), P(c + 1.55, o), P(c + 1.55, 5.4)], BASE - 1.6, BASE - 0.19 * (k + 1), **pave)
    lit = WHITE | dict(light=0.0008, prog=LAMPLIGHT)
    ahead, cap = np.degrees(np.arctan2(f.o[1], f.o[0])), BASE + 0.14
    slab = lambda b, q, w, l, y0, y1, **look: prism(b, [np.array(q) + f.t * i * w / 2 + f.o * k * l / 2 for i, k in ((-1, 1), (1, 1), (1, -1), (-1, -1))], y0, y1, **look)
    for s in (-1, 1):
        Q = lambda a, o: P(c + s * a, o)
        ring = [Q(a, o) for a, o in ((1.5, 5.65), (1.98, 5.75), (2.9, 6.55), (3.68, 7.2), (4.49, 7.2), (4.49, 8.05), (3.68, 8.05), (3.68, 7.78), (2.9, 7.05), (2.2, 6.6), (1.5, 6.3))]
        prism(b, ring, BASE - 1.9, cap - 0.06, **ROCK)
        for k, face in enumerate(S.faces(ring, BASE)):
            rubble(face, shapely.box(0.0, -1.0, face.L, 0.08), ROCKS, seed=60 + k + s, rows=(0.14, 0.24), wide=(0.2, 0.5))
        prism(b, grow(ring, 0.05), cap - 0.06, cap, color=(164, 148, 122), mat=STONE, bottom=True)
        q = Q(4.085, 7.62)
        slab(b, q, 0.70, 0.84, cap, cap + 0.11, **lit)
        slab(b, q, 0.61, 0.74, cap + 0.11, cap + 0.19, **lit)
        lion(d, q, cap + 0.19, ahead, 1.15, s > 0, **lit)  # the one to the south holds a shield
        q = Q(1.75, 6.0)
        slab(b, q, 0.35, 0.35, cap, cap + 0.09, **WHITE)
        tulip(b, q, cap + 0.09)
        conifer(d, q, cap + 0.66, 0.5, 0.15, 70 + s)
        q, v = Q(2.48, 7.66), f.o * 0.83 - f.t * s * 0.56  # the benches turn to the steps
        settee(d, q, float(S.ground(q)) + 0.06, np.degrees(np.arctan2(v[1], v[0])), 1.6)
    green, dark = (52, 70, 40), (36, 52, 32)
    top_ = BASE - 0.05
    hedge(b, [P(-0.6, 2.0), P(4.0, 2.0), P(6.1, 1.9)], top_, 1.25, 1.1, dark)
    hedge(b, [P(13.4, 1.9), P(16.0, 2.0), P(WIDTH + 0.8, 2.0)], top_, 1.25, 1.1, dark)
    for s in (-1, 1):
        for line, h, w in (([(3.25, 4.25), (2.55, 5.45)], 0.16, 1.0), ([(2.75, 5.85), (4.3, 6.75)], 0.12, 0.95), ([(4.1, 4.65), (6.5, 4.9), (9.6, 4.0)], 0.14, 0.55)):
            line = [P(c + s * a, o) for a, o in line]
            hedge(b, line, BASE - 0.12, h, w, green)
            lilyturf(S.close, shapely.LineString(line).buffer(w / 2 + 0.06, cap_style="flat"), BASE - 0.02, int(h * 100 + s), 18)
        for at_, o, r, h, tone in ((3.2, 3.8, 0.66, 1.75, dark), (4.4, 3.75, 0.5, 1.05, green)):
            shrub(d, P(c + s * at_, o), BASE - 0.1, r, h, int(at_ * 10) + s, tone, 420 if r > 0.6 else 230, 0.44, (18, 10), S.close)
    walk = [P(s, o) for s, o in smooth([(c - 3.2, 3.9), (c - 5.2, 3.75), (c - 7.6, 3.4), (c - 10.0, 3.9), (c - 13.0, 5.6)], 0.7)]
    S.keep(shapely.LineString(walk).buffer(0.75, cap_style="flat"))
    ribbon(b, walk, 1.5, lambda q: np.maximum(GROUND.many(np.asarray(q) + S.origin), BASE - 0.5), 0.06, color=(120, 80, 67), mat=BRICK)


def build(S):
    M = frame(S)
    block(S, M)
    wings(S, M)
    den(S, M)
    terrace(S, M, S.face(M(0, 0), M(WIDTH, 0), BASE))
    S.place("graceland", "Graceland", "Built in 1939 and bought by Elvis Presley on 19 March 1957. A museum since 7 June 1982, with about 600,000 visitors a year.",
            [M(0, 0), M(6.5, 0), M(6.5, -3.6), M(13.1, -3.6), M(13.1, 0), M(WIDTH, 0), M(WIDTH, 0.5), M(24.6, 0.5), M(24.6, 5.8), M(WIDTH, 5.8), M(WIDTH, 10.1), M(13.9, BACK), M(13.7, 17.6), M(-4.9, 17.6), M(-4.9, 35.7),
             M(-13.4, 35.7), M(-13.4, 29.8), M(-21.9, 29.8), M(-21.9, 16.4), M(-24.4, 16.4), M(-24.4, 10.8), M(-18.0, 10.8), M(-18.0, 4.6), M(0, 4.3)], BASE, BASE + 9.6)
