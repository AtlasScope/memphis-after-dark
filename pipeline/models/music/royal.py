"""Royal Studios, Willie Mitchell's room behind the front of a small theater of 1915.

Plan and heights from the lidar of 2017, the street front measured in photographs; the painting on the door is only
suggested in flat shapes. Sides and back are reconstructed. Heights are metres above the pavement.
"""
from .kit import *  # noqa: F403

Y0 = 89.6 - NAVD
TAN = dict(color=(132, 98, 70), mat=BRICK)
RED = dict(color=(106, 65, 52), mat=BRICK)
BLOCK = dict(color=(150, 146, 136), mat=CONCRETE)
GREEN = dict(color=(32, 70, 56), mat=PAINT)
GREEN_BRICK = dict(color=(30, 66, 53), mat=BRICK)
CREAM = dict(color=(190, 182, 156), mat=BRICK)
STONE_ = dict(color=(172, 166, 152), mat=MATTE)
BLACK = dict(color=(22, 22, 23), mat=PAINT)
GLOBES = (2.9, 4.74, 6.47)  # under the canopy, along the front
ROOF = dict(color=(84, 82, 80), mat=MATTE)


def brick_tones(f, shape, colors, seed, share=0.35):
    """Single bricks lighter or darker than the rest, which is what one sees of these walls from the street."""
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = shape.bounds
    shapely.prepare(shape)
    rects, tones = [], []
    for i, h in enumerate(np.arange(y0, y1 - 0.075, 0.075)):
        s = x0 + (i % 2) * 0.1075
        n = int((x1 - s) / 0.215)
        for k in np.nonzero(r.random(n) < share)[0]:
            q = (s + k * 0.215 + 0.006, s + (k + 1) * 0.215 - 0.006, h + 0.006, h + 0.069)
            if shape.contains(shapely.box(q[0], q[2], q[1], q[3])):
                rects.append(q)
                tones.append(colors[r.integers(len(colors))])
    q = np.array(rects)
    P = lambda s, h: f.at(s, h, 0.004)
    quads(f.d, np.stack([P(q[:, 0], q[:, 2]), P(q[:, 1], q[:, 2]), P(q[:, 1], q[:, 3]), P(q[:, 0], q[:, 3])], 1), color=np.array(tones, float), mat=MATTE)


def record(f, s, h, r):
    """A record painted on the white brick boxes beside the door."""
    disk = lambda k: shapely.Point(s, h).buffer(r * k, quad_segs=8)
    f.sheet(shapely.affinity.scale(disk(1.0), 0.92, 1.05), 0.012, **BLACK)
    for a, c in ((0.93, 0.9), (0.74, 0.72), (0.56, 0.54)):
        f.sheet(shapely.affinity.scale(disk(a).difference(disk(c)), 0.92, 1.05), 0.016, fine=True, color=(58, 58, 58), mat=PAINT)
    f.sheet(disk(0.36), 0.016, fine=True, color=(176, 172, 158), mat=PAINT)
    f.sheet(disk(0.08), 0.02, fine=True, **BLACK)
    f.text("HI RECORDS", s, h + r * 0.15, r * 0.1, 0.02, "barlow-condensed", fine=True, wide=r * 0.52, curve=2, weight=700, align="center", depth=0.0, color=(30, 30, 30), mat=PAINT)
    f.text("ROYAL", s, h - r * 0.25, r * 0.1, 0.02, "barlow-condensed", fine=True, curve=2, weight=700, align="center", depth=0.0, color=(30, 30, 30), mat=PAINT)


def door(f, s, globes):
    """The door with the painted crowd: a man in black with raised arms, faces to both sides, the name in an arch."""

    def paint(g, c, o=0.012, fine=True):
        q = g.centroid
        f.sheet(g, o, fine=fine, color=c, mat=PAINT, light=float(shine(f.at(q.x, q.y), f.away, globes, 40.0, c)), prog=WITH_LAMPS)

    e = np.linspace(0, np.pi, 13)
    arch = shapely.Polygon(np.concatenate([[[s - 1.0, 0.02], [s + 1.0, 0.02], [s + 1.0, 2.1]], np.stack([s + 0.72 * np.cos(e), 2.12 + 0.42 * np.sin(e)], 1), [[s - 1.0, 2.1]]]))
    paint(arch, (188, 186, 176), 0.01, False)
    r = np.random.default_rng(1957)
    for k in (-1, 1):
        for i in range(34):  # the blue strokes behind the faces
            a, y = s + k * r.uniform(0.42, 0.78), r.uniform(0.1, 2.0)
            paint(shapely.box(a - 0.09, y, a + 0.09, y + r.uniform(0.02, 0.045)), [(40, 106, 128), (56, 132, 150), (28, 70, 104)][i % 3], 0.016)
        for i in range(7):
            c = (s + k * (0.86 - 0.05 * (i % 2)), 0.25 + 0.29 * i)
            paint(shapely.Point(c).buffer(0.115, quad_segs=3), (206, 172, 92), 0.018)
            paint(shapely.affinity.scale(shapely.Point(c).buffer(0.075, quad_segs=3), 0.85, 1.1), [(96, 58, 38), (128, 84, 58), (74, 44, 30)][(i + (k > 0)) % 3], 0.022)
            paint(shapely.box(c[0] - 0.066, c[1] + 0.03, c[0] + 0.066, c[1] + 0.09), (24, 20, 18), 0.025)
    head = shapely.Polygon(np.concatenate([np.stack([s + 0.7 * np.cos(e), 2.12 + 0.4 * np.sin(e)], 1), np.stack([s + 0.44 * np.cos(e[::-1]), 2.12 + 0.12 * np.sin(e[::-1])], 1)]))
    paint(head, (196, 128, 70), 0.016)
    f.text("ROYAL", s, 2.28, 0.15, 0.022, "josefin-sans", fine=True, weight=700, align="center", spacing=0.02, depth=0.0, color=(138, 58, 34), mat=PAINT)
    f.blocks([(s - 0.45, s - 0.39, 0.0, 2.18), (s + 0.39, s + 0.45, 0.0, 2.18), (s - 0.45, s + 0.45, 2.12, 2.18)], 0.045, 0.0, color=(38, 92, 100), mat=PAINT)
    paint(shapely.box(s - 0.39, 0.02, s + 0.39, 2.12), (168, 130, 158), 0.014, False)
    paint(shapely.box(s - 0.39, 0.02, s + 0.39, 0.75), (120, 160, 178), 0.018)
    paint(shapely.Polygon([(s - 0.15, 0.62), (s + 0.13, 0.62), (s + 0.17, 1.5), (s + 0.12, 1.62), (s - 0.12, 1.62), (s - 0.17, 1.5)]), (20, 20, 24), 0.024)
    for k in (-1, 1):
        paint(shapely.LineString([(s + k * 0.13, 1.54), (s + k * 0.24, 1.74), (s + k * 0.2, 2.02)]).buffer(0.045, quad_segs=2), (20, 20, 24), 0.026)
        paint(shapely.Point(s + k * 0.2, 2.05).buffer(0.04, quad_segs=2), (110, 70, 48), 0.028)
    paint(shapely.affinity.scale(shapely.Point(s, 1.76).buffer(0.09, quad_segs=3), 0.85, 1.15), (110, 70, 48), 0.03)
    paint(shapely.box(s - 0.075, 1.79, s + 0.075, 1.86), (18, 16, 16), 0.034)
    for x, y in ((-0.2, 0.32), (0.0, 0.4), (0.19, 0.3)):
        paint(shapely.Point(s + x, y).buffer(0.09, quad_segs=3), (92, 56, 38), 0.024)


def marker(S, F, u, v):
    """The state's historical marker on the pavement."""
    b, d = S.main, S.fine
    post(b, F(u, v), Y0 - 0.2, Y0 + 1.5, 0.05, 8, color=(170, 170, 166), mat=PAINT)
    t = np.linspace(0, np.pi, 9)
    g = shapely.Polygon(np.concatenate([[[0, 0], [1.06, 0], [1.06, 0.88]], np.stack([0.53 + 0.17 * np.cos(t), 0.93 + 0.17 * np.sin(t)], 1), [[0, 0.88]]]))
    for a, c in ((F(u - 0.03, v + 0.53), F(u - 0.03, v - 0.53)), (F(u + 0.03, v - 0.53), F(u + 0.03, v + 0.53))):
        f = S.face(a, c, Y0 + 1.48)
        f.sheet(g, 0.0, -0.03, color=(24, 24, 26), mat=PAINT)
        f.sheet(g.buffer(-0.035, join_style="mitre"), 0.004, color=(178, 178, 172), mat=PAINT)
        f.sheet(shapely.Point(0.53, 0.95).buffer(0.11, quad_segs=6), 0.008, fine=True, color=(120, 30, 34), mat=PAINT)
        f.sheet(shapely.Point(0.53, 0.95).buffer(0.085, quad_segs=6), 0.012, fine=True, color=(28, 40, 84), mat=PAINT)
        for y, h, s in ((0.73, 0.055, "WILLIE MITCHELL'S"), (0.64, 0.055, "ROYAL STUDIOS")):
            f.text(s, 0.53, y, h, 0.008, "alegreya", fine=True, curve=2, weight=800, align="center", depth=0.0, color=(26, 26, 28), mat=PAINT)
        f.blocks([(0.1, 0.96 - 0.1 * (i == 9), 0.55 - 0.05 * i, 0.572 - 0.05 * i) for i in range(10)], 0.008, 0.0, faces="f", fine=True, color=(74, 74, 74), mat=PAINT)


def front(S, F):
    """The theater's street front to the west, s from its north corner."""
    b, d = S.main, S.fine
    f = S.face(F(-13.3, 4.35), F(-13.3, -5.1), Y0)
    a0, a1, TOP = 1.72, 7.52, 7.12
    alcove = shapely.box(a0, -0.4, a1, 2.95)
    field = shapely.box(0, -1.0, f.L, TOP).difference(alcove)
    f.sheet(field, **TAN)
    tones = [(140, 108, 72), (108, 76, 48), (150, 120, 82), (90, 62, 44), (132, 94, 58)]
    brick_tones(f, shapely.box(a0, 4.6, a1, TOP).difference(shapely.box(3.62, 5.1, 5.58, 5.84)), tones, 3)
    f.blocks([(0.18, 1.7, -1.0, 7.42), (7.54, 9.08, -1.0, 7.42)], 0.24, 0.0, faces="flrt", **TAN)
    for s0, s1 in ((0.18, 1.7), (7.54, 9.08)):
        g = S.face(f.plan(s0, 0.24), f.plan(s1, 0.24), Y0)
        brick_tones(g, shapely.box(0, 0.0, s1 - s0, 7.4), tones, int(s0 * 10))
        f.blocks([(s0 - 0.06, s1 + 0.1, 7.42, 7.66)], 0.32, -0.5, faces="flrtb", color=(168, 164, 152), mat=STONE)
        m = f.plan((s0 + s1) / 2, -0.1)
        turned(b, m, [(0.09, Y0 + 7.66), (0.05, Y0 + 7.72), (0.04, Y0 + 7.78)], 8, **BLACK)
        ball(b, m, Y0 + 7.87, 0.11, 10, 6, **BLACK)
    # Weathered parapet, a course of standing bricks, the name in stone.
    f.blocks([(0, f.L, TOP, TOP + 0.07)], 0.03, -0.35, faces="ftb", color=(70, 62, 52), mat=MATTE)
    f.blocks([(a0, a1, 6.86, 6.94)], 0.035, 0.0, faces="ftb", color=(98, 68, 42), mat=BRICK)
    n = 70
    s = a0 + 0.35 + (np.arange(n) + 0.5) * (a1 - a0 - 0.7) / n
    f.blocks([(x - 0.033, x + 0.033, 6.36, 6.57) for x in s], 0.008, 0.0, faces="f", fine=True, color=(138, 100, 62), mat=MATTE)
    f.blocks([(3.74, 5.46, 5.22, 5.74)], 0.02, 0.0, **STONE_)
    f.text("ROYAL", 4.6, 5.3, 0.36, 0.024, "cinzel", wide=1.52, weight=600, align="center", depth=0.0, color=(92, 88, 80), mat=MATTE)
    frame = shapely.box(3.62, 5.1, 5.58, 5.86).difference(shapely.box(3.74, 5.22, 5.46, 5.74))
    f.sheet(frame, 0.008, fine=True, color=(120, 84, 50), mat=BRICK)
    # Alcove painted green, three globes under the canopy of cast stone panels.
    back = -1.15
    globes = [f.at(s, 2.8, 0.35) for s in GLOBES]
    f.lit(a0, a1, -0.4, 2.95, globes, 90.0, back, 0.42, **GREEN_BRICK)
    f.hollow(a0, a1, -0.4, 2.95, 1.15, sides="lrt", **GREEN_BRICK)
    lid(b, [f.plan(a0, 0.1), f.plan(a1, 0.1), f.plan(a1, back), f.plan(a0, back)], Y0 + 0.04, color=(134, 128, 118), mat=CONCRETE)
    door(S.face(f.plan(0, back), f.plan(f.L, back), Y0), 5.46, globes)
    t0, t1, o = 4.5, 3.05, 0.95
    P = f.at
    facing(b, [[P(a0, t1, o), P(a1, t1, o), P(a1, t0, 0.3), P(a0, t0, 0.3)]], f.away + UP, color=(150, 134, 124), mat=MATTE)
    k = np.linspace(a0, a1, 7)
    r = np.random.default_rng(6)
    for i in range(6):  # crazy paving in relief on every panel
        cells = shapely.voronoi_polygons(shapely.MultiPoint(np.stack([r.uniform(k[i], k[i + 1], 11), r.uniform(0, 1.6, 11)], 1)), extend_to=shapely.box(k[i], 0, k[i + 1], 1.6))
        for c in cells.geoms:
            c = c.intersection(shapely.box(k[i] + 0.06, 0.04, k[i + 1] - 0.06, 1.56)).buffer(-0.022, join_style="round", quad_segs=1)
            if c.area > 0.01:
                q = lambda g: P(g[:, 0], t1 + g[:, 1] / 1.6 * (t0 - t1), o + g[:, 1] / 1.6 * (0.3 - o) + 0.02)
                w = r.uniform(0.92, 1.12)
                flatten(d, c, q, np.array(f.away) * 0.9 + UP * 0.42, color=(170 * w, 154 * w, 142 * w), mat=MATTE)
    for x in k:
        b.beam(P(x, t1, o + 0.02), P(x, t0, 0.32), 0.07, 0.07, **GREEN)
    f.blocks([(a0 - 0.08, a1 + 0.08, t0 - 0.02, t0 + 0.1)], 0.36, 0.0, **GREEN)
    f.blocks([(a0 - 0.12, a1 + 0.12, t1 - 0.12, t1 + 0.03)], o + 0.05, 0.0, **GREEN)
    f.blocks([(a0 - 0.42, a0 - 0.1, t1 - 0.1, t1 + 0.22), (a1 + 0.1, a1 + 0.42, t1 - 0.1, t1 + 0.22)], o - 0.1, 0.24, **GREEN)
    for s, way in ((a0, -1), (a1, 1)):
        facing(b, [[P(s, t1, 0.0), P(s, t1, o), P(s, t0, 0.3), P(s, t0, 0.0)]], f.right * way, **GREEN)
    for s in GLOBES:
        lamp(b, f.plan(s, 0.35), Y0 + 2.8, 0.12, 1.4, color=(255, 206, 132))
    # White brick boxes with the painted records.
    for s0, s1 in ((-0.28, 1.6), (7.35, 9.22)):
        f.blocks([(s0, s1, -0.5, 1.36)], 1.1, 0.24, faces="flrt", **CREAM)
        g = S.face(f.plan(s0, 1.1), f.plan(s1, 1.1), Y0)
        record(g, g.L / 2 - 0.06, 0.68, 0.53)
    marker(S, F, -15.6, 1.7)
    return f


def annex(S, F):
    """The office beside it, behind a plain wall of mottled brick."""
    b, d = S.main, S.fine
    f = S.face(F(-11.0, -5.15), F(-11.0, -17.7), Y0)
    TOP = 4.7
    f.wall(0, f.L, -1.0, TOP, **RED)
    dark = [(62, 45, 42), (78, 52, 46), (118, 80, 62), (52, 42, 42), (126, 92, 74)]
    dr = 7.1  # middle of the door
    hole = shapely.box(dr - 0.55, 0.6, dr + 0.55, 2.85)
    brick_tones(f, shapely.box(0, 0.0, f.L, TOP - 0.05).difference(hole.buffer(0.1)), dark, 8, 0.3)
    f.blocks([(0, f.L, TOP, TOP + 0.09)], 0.05, -0.3, faces="ftb", color=(112, 56, 42), mat=MATTE)
    f.blocks([(dr - 0.55, dr + 0.55, 0.6, 2.85)], 0.02, 0.0, **BLACK)
    f.pane(dr - 0.36, dr + 0.36, 1.3, 2.6, 0.03, bar=0.05, frame=(26, 26, 28), glass=(20, 22, 24), blinds=0.6, use=OFFICE, level=0.006, cool=0.0)
    f.awning(dr - 1.12, dr + 1.12, 3.24, 1.25, 0.32, color=(30, 31, 34), valance=0.16)
    for s in (dr - 1.0, dr + 1.0):
        post(b, f.plan(s, 1.2), Y0 + 0.5, Y0 + 2.9, 0.03, 6, **BLACK)
    prism(b, [f.plan(dr - 0.9, 1.3), f.plan(dr + 0.9, 1.3), f.plan(dr + 0.9, 0), f.plan(dr - 0.9, 0)], Y0 - 0.2, Y0 + 0.55, color=(84, 80, 76), mat=CONCRETE)
    stairs(b, f.plan(dr, 2.2), f.plan(dr, 1.3), Y0 + 0.02, Y0 + 0.55, 1.5, color=(70, 68, 66), mat=CONCRETE)
    for s in (dr - 0.85, dr + 0.85):
        rail(d, [f.plan(s, 0.1), f.plan(s, 1.25)], Y0 + 0.55, h=0.9, bars=0.12, post=1.1)
        rail(d, [f.plan(s, 1.25), f.plan(s, 2.15)], lambda q: Y0 + 0.55 - 0.5 * np.clip((np.linalg.norm(np.atleast_2d(q) - np.array(f.plan(s, 1.25)), axis=1)) / 0.9, 0, 1), h=0.9, bars=0.12, post=1.0)
    for s in (dr - 1.25, dr + 1.25):
        lamp(b, f.plan(s, 0.16), Y0 + 2.55, 0.08, 1.2, color=(255, 196, 120))
        f.blocks([(s - 0.05, s + 0.05, 2.38, 2.5)], 0.16, 0.0, **BLACK)
    for s0, s1 in ((3.9, dr - 1.05), (dr + 1.05, f.L + 0.3)):
        f.blocks([(s0, s1, -0.4, 0.55)], 0.85, 0.0, faces="flrt", **GREEN_BRICK)
    for s in (4.45, 5.55):
        turned(b, f.plan(s, 0.42), [(0.3, Y0 + 0.5), (0.36, Y0 + 0.8), (0.33, Y0 + 1.25), (0.2, Y0 + 1.75), (0.0, Y0 + 2.05)], 9, color=(52, 66, 34), mat=PLANTING, mark=LEAFY)
    # Flat roofs behind the wall and the old house with its hipped roof that they lean against.
    ring = F.ring((-11.0, -17.7), (-9.6, -17.7), (-9.6, -9.0), (-1.4, -9.0), (-1.4, -5.15), (-11.0, -5.15))
    walls(b, ring, Y0 - 1.0, Y0 + 3.75, skip=[5], **RED)
    deck(b, ring, Y0 + 3.7, Y0 + 3.75, 0.2, dict(color=(188, 188, 184), mat=MATTE), RED)
    ring = F.rect(-9.6, -17.6, 9.2, -9.0)
    walls(b, ring, Y0 - 1.0, Y0 + 3.5, **BLOCK)
    pitched(b, F, -9.6, 9.2, -17.6, -9.0, Y0 + 3.45, Y0 + 5.7, eaves=0.4, ends=0.3, thick=0.08, roof=ROOF, gable=(BLOCK, None), hip=(0.0, 4.2))
    for s in (0.9, 2.6, 9.7, 11.3):
        post(b, f.plan(s, 3.3), Y0 - 0.2, Y0 + 0.8, 0.06, 8, **BLACK)


def build(S):
    F = S.frame(1511, -3765, -1.35)
    b, d = S.on(Y0)
    front(S, F)
    ring = F.rect(-13.3, -5.1, 18.5, 4.55)
    walls(b, ring, Y0 - 1.0, Y0 + 5.48, skip=[3], **BLOCK)
    for v in (4.4, -4.95):  # the side walls step down behind the front
        b.box(F.at(-11.2, v, Y0 + 6.2), (4.2, 1.7, 0.24), np.radians(1.35), **BLOCK)
    b.box(F.at(-13.1, -0.4, Y0 + 6.6), (0.3, 1.0, 9.3), np.radians(1.35), **TAN)
    pitched(b, F, -12.9, 18.5, -5.1, 4.55, Y0 + 5.46, Y0 + 7.2, vr=-0.3, eaves=0.12, ends=0.1, thick=0.08, roof=ROOF, gable=(BLOCK, None), hip=(0.0, 4.2))
    for (u0, v0, u1, v1), h in (((18.5, -3.4, 22.2, 1.3), 5.1), ((18.5, -5.2, 22.2, -3.4), 3.35), ((22.2, -5.2, 28.4, 4.9), 3.05), ((28.4, -0.6, 31.2, 1.8), 2.35), ((2.6, 4.55, 9.2, 7.8), 2.8), ((13.6, 4.55, 18.6, 6.2), 3.25)):
        q = F.rect(u0, v0, u1, v1)
        walls(b, q, Y0 - 1.0, Y0 + h, **BLOCK)
        deck(b, q, Y0 + h - 0.1, Y0 + h, 0.15, ROOF, BLOCK)
    side = S.face(F(-13.3, -5.1), F(18.5, -5.1), Y0)
    side.blocks([(2.5, 3.2, 3.9, 4.4)], 0.4, 0.0, color=(168, 166, 158), mat=METAL)
    annex(S, F)
    S.place("royal-studios", "Royal Studios", "Built as a theater in 1915, a recording studio since the 1950s. Willie Mitchell made Al Green's records here; his family still runs it.", F.ring((-13.8, -5.4), (31.2, -5.4), (31.2, 5.1), (9.4, 5.1), (9.4, 8.0), (2.4, 8.0), (2.4, 4.9), (-13.8, 4.7)), Y0, Y0 + 7.9)
    S.clear(F.ring((-11.2, -17.9), (9.5, -17.9), (9.5, -8.7), (-1.2, -8.7), (-1.2, -5.3), (-11.2, -5.3)))
