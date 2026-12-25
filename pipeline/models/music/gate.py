"""The way up to Graceland: music gates of 1957, guard house, fieldstone wall, drive with its white kerbs, winter figures.

The gate stands where OpenStreetMap and the lidar of 2017 have it; its drawing follows photographs of 2010. The drive is
traced from the aerial photograph of June 2025. The crib and the sleigh are announced for every winter by the house; where
they stand on the lawn is a guess.
"""
from . import handwriting
from .garden import up_all
from .graceland import BASE, IRON, MID, STUCCO, WHITE, WIDTH, frame as house
from .kit import *  # noqa: F403
from .sculpture import robed

GREEN = dict(color=(22, 48, 36), mat=PAINT)
WIRE = dict(color=(214, 216, 212), mat=PAINT)
LEAF = 2.62
PIER = dict(color=(98, 74, 67), mat=BRICK)  # browner than one remembers: measured against the concrete beside it in a photograph of 2012

# The drive: its rim from the gate up the north side, round by the yard and the house and back down; the lawn inside the loop.
RIM = [(3204.2, -10933.4), (3208.5, -10935.0), (3213.0, -10938.3), (3217.8, -10942.2), (3226.6, -10950.9), (3231.3, -10955.3), (3238.6, -10963.4), (3245.0, -10970.3), (3252.5, -10976.3), (3262.0, -10983.6),
       (3268.0, -10986.9), (3274.1, -10988.3), (3285.0, -10986.1), (3291.7, -10983.9), (3300.8, -10980.8), (3311.0, -10976.4), (3320.0, -10972.2), (3333.0, -10966.6), (3346.7, -10961.1), (3351.9, -10959.4), (3362.0, -10954.2),
       (3369.0, -10950.4), (3376.1, -10948.1), (3384.8, -10947.2)]
HOUSE_SIDE = [(3386.0, -10953.0), (3380.0, -10953.0), (3373.9, -10953.9), (3370.5, -10955.6), (3367.4, -10960.5), (3366.3, -10966.0), (3366.2, -10975.0), (3367.5, -10984.4), (3367.9, -10986.5)]
FRONT = [(3368.0, -10986.6), (3368.6, -10987.2), (3370.2, -10989.3), (3370.5, -10992.3), (3369.4, -10994.7), (3368.9, -10995.4)]  # to the foot of the steps
DOWN = [(3368.8, -10995.5), (3368.9, -10997.2), (3368.9, -11002.2), (3368.1, -11006.8), (3364.6, -11013.8), (3358.0, -11020.3), (3348.0, -11024.9), (3333.0, -11026.5), (3316.7, -11024.4), (3309.4, -11022.2), (3298.9, -11017.2), (3285.0, -11007.6),
        (3274.1, -10998.7), (3264.0, -10991.0), (3255.0, -10984.1), (3246.5, -10977.4), (3241.6, -10973.3), (3232.8, -10965.6), (3228.4, -10960.6), (3224.0, -10956.2), (3217.8, -10956.9), (3209.6, -10957.4)]
LAWN = [(3285.8, -10995.4), (3285.4, -10999.6), (3288.3, -11004.4), (3292.8, -11008.1), (3302.8, -11014.4), (3310.6, -11018.3), (3318.3, -11020.2), (3333.1, -11022.0), (3347.2, -11020.2), (3353.9, -11017.2), (3360.0, -11012.8), (3362.2, -11008.9),
        (3362.3, -10999.4), (3361.9, -10995.5), (3361.1, -10983.3), (3360.3, -10976.7), (3358.2, -10970.3), (3353.6, -10967.1), (3347.5, -10966.6), (3341.0, -10968.6), (3335.0, -10970.9), (3323.5, -10975.9), (3311.5, -10981.3), (3300.6, -10986.1),
        (3293.3, -10988.6), (3288.6, -10991.2)]
PATCH = [(3352.4, -10962.6), (3361.4, -10958.6), (3361.6, -10966.8), (3357.6, -10963.9)]


def page(u):
    """Height of a leaf's top edge u metres from the middle of the gate: a page of an open book."""
    u = np.asarray(u, float)
    return 1.98 + 0.56 * (1 - np.exp(-u / 0.32)) + 0.05 * u


PLAYER = [
    [(-0.05, 1.60), (-0.10, 1.70), (-0.09, 1.82), (0.0, 1.88), (0.09, 1.82), (0.10, 1.70), (0.05, 1.60), (0.0, 1.57), (-0.05, 1.60)],
    [(-0.11, 1.76), (-0.12, 1.90), (-0.02, 1.98), (0.12, 1.95), (0.15, 1.85), (0.09, 1.80)],
    [(-0.05, 1.59), (-0.07, 1.52), (-0.24, 1.45), (-0.35, 1.22), (-0.30, 1.06), (-0.12, 1.07)],
    [(0.05, 1.59), (0.07, 1.52), (0.24, 1.46), (0.42, 1.28), (0.55, 1.44)],
    [(-0.20, 1.36), (-0.17, 1.24)], [(0.20, 1.38), (0.17, 1.28)], [(-0.16, 0.93), (0.17, 0.93)],
    [(-0.16, 0.98), (-0.20, 0.62), (-0.32, 0.30), (-0.38, 0.05), (-0.20, 0.03), (-0.14, 0.34), (-0.02, 0.62), (0.02, 0.82)],
    [(0.17, 0.98), (0.24, 0.66), (0.17, 0.36), (0.24, 0.05), (0.42, 0.05), (0.33, 0.34), (0.40, 0.64), (0.27, 0.96)],
    [(0.18, 1.19), (0.62, 1.50)], [(0.21, 1.14), (0.65, 1.45)], [(0.60, 1.52), (0.70, 1.60), (0.76, 1.54), (0.66, 1.44)],
]


def player():
    body = shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(-0.08, 1.04).buffer(0.17, quad_segs=5), 1.1, 0.9), 33).union(shapely.affinity.rotate(shapely.Point(0.12, 1.17).buffer(0.125, quad_segs=5), 33))
    lines = [shapely.LineString(p).buffer(0.013, cap_style="flat", join_style="mitre") for p in PLAYER]
    return shapely.union_all([*lines, body.boundary.buffer(0.014), shapely.Point(0.0, 1.09).buffer(0.05, quad_segs=3).boundary.buffer(0.01)])


def note(x, y, k=1.0, pair=False):
    head = shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(x, y).buffer(0.06 * k, quad_segs=3), 1.25, 0.85), 20)
    stem = shapely.box(x + 0.055 * k, y, x + 0.08 * k, y + 0.36 * k)
    if pair:
        w = 0.24 * k
        return shapely.union_all([head, stem, shapely.affinity.translate(head, w, 0.05 * k), shapely.affinity.translate(stem, w, 0.05 * k),
                                  shapely.Polygon([(x + 0.055 * k, y + 0.29 * k), (x + 0.08 * k + w, y + 0.34 * k), (x + 0.08 * k + w, y + 0.42 * k), (x + 0.055 * k, y + 0.37 * k)])])
    return shapely.union_all([head, stem, shapely.Polygon([(x + 0.08 * k, y + 0.36 * k), (x + 0.2 * k, y + 0.22 * k), (x + 0.17 * k, y + 0.14 * k), (x + 0.15 * k, y + 0.22 * k), (x + 0.08 * k, y + 0.27 * k)])])


def leaf(S, f, middle, sign):
    """One leaf; sign: which way its outer edge lies along the face."""
    d = S.fine
    bow = lambda q, o: f.at(middle + sign * (0.03 + q[:, 0]), q[:, 1], o + 0.16 * np.sin(np.pi * np.clip(q[:, 0] / LEAF, 0, 1)))

    def put(shape, out, back, b, look):
        g = shapely.segmentize(shape, 0.32)
        flatten(b, g, lambda q: bow(q, out), f.away, turn=sign < 0, **look)
        flatten(b, g, lambda q: bow(q, back), -f.away, turn=sign > 0, **look)
        if b is S.main:
            for part in getattr(g, "geoms", [g]):
                for r in [part.exterior, *part.interiors]:
                    q = np.asarray(r.coords)
                    k = np.stack([bow(q[:-1], back), bow(q[1:], back), bow(q[1:], out), bow(q[:-1], out)], 1)
                    quads(b, np.concatenate([k, k[:, ::-1]]), **look)

    u = np.linspace(0, LEAF, 14)
    outline = shapely.Polygon([(0, 0.08), (LEAF, 0.08), *zip(u[::-1], page(u[::-1]))])
    put(outline.difference(outline.buffer(-0.055, join_style="mitre")), 0.03, -0.03, S.main, GREEN)
    inner = outline.buffer(-0.05)
    staves = [shapely.LineString(np.stack([u, 0.12 + (page(u) - 0.24) * k / 13], 1)).buffer(0.0075, cap_style="flat") for k in range(1, 13)]
    bars_ = [shapely.box(x - 0.0075, 0.08, x + 0.0075, 3.0) for x in np.arange(0.2, LEAF, 0.2)]
    for g in (shapely.union_all(staves).intersection(inner), shapely.union_all(bars_).intersection(inner)):
        put(g, 0.006, -0.006, S.close, WIRE)
    man = shapely.affinity.translate(shapely.affinity.scale(player(), -1.0, 1.0, origin=(0, 0)), LEAF - 0.62, 0.32)
    put(man, 0.032, 0.012, d, GREEN)
    for g in (note(0.34, 1.62, 0.85), note(0.72, 1.86, 0.95, True), note(0.42, 0.92, 0.9), note(0.62, 0.34, 0.95, True), note(1.1, 0.5, 0.85), note(1.16, 1.34, 0.8), note(0.26, 0.4, 0.8)):
        put(g, 0.03, 0.014, d, GREEN)


def ball_pier(S, p, w, y, h, stone):
    b = S.main
    ring = [(p[0] - w / 2, p[1] - w / 2), (p[0] + w / 2, p[1] - w / 2), (p[0] + w / 2, p[1] + w / 2), (p[0] - w / 2, p[1] + w / 2)]
    prism(b, ring, y - 0.8, y + h, **PIER)
    prism(b, grow(ring, 0.07), y + h, y + h + 0.13, bottom=True, **stone)
    turned(b, p, [(0.12, y + h + 0.13), (0.09, y + h + 0.2)], 10, **stone)
    ball(b, p, y + h + 0.36, 0.18, 10, 7, **stone)
    return ring


INK = ((222, 222, 216), (222, 222, 216), (222, 222, 216), (24, 24, 26), (40, 60, 130))


def writing(f, n, low, high, seed, cap=(0.035, 0.09), colors=INK, base=lambda s: 0.0, s0=0.06, s1=None, out=0.012, clear=()):
    """What visitors leave on the stones, n words between the heights low and high above base(s) from s0 to s1."""
    s1 = f.L - 0.06 if s1 is None else s1
    r, pos, tri, tone, k = np.random.default_rng(seed), [], [], [], 0
    for lines in handwriting.page(n, s1 - s0, lambda s: base(s + s0), low, high, cap, seed, [shapely.affinity.translate(g, -s0) for g in clear]):
        color = colors[r.integers(len(colors))]
        for p in lines:
            t = np.gradient(p, axis=0)
            t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
            w = np.stack([-t[:, 1], t[:, 0]], 1) * 0.0045
            m, q = len(p), np.concatenate([p - w, p + w])
            pos.append(f.at(q[:, 0] + s0, q[:, 1], out))
            i = np.arange(m - 1)
            tri.append(k + np.concatenate([np.stack([i, i + 1, i + m + 1], 1), np.stack([i, i + m + 1, i + m], 1)]))
            tone += [color] * (2 * m)
            k += 2 * m
    if pos:
        pos = np.concatenate(pos)
        f.k.add(pos, np.broadcast_to(up(f.o, 0.0), pos.shape), np.concatenate(tri), color=np.array(tone, float), mat=PAINT)


def gates(S):
    b, d = S.main, S.fine
    line = S.local([(3203.7, -10933.52), (3203.7, -10938.88)])
    y = S.ground(line[0]) + 0.12
    S.on(y)
    stone = dict(color=(150, 144, 134), mat=STONE, grain=0.4)
    f = S.face(line[0], line[1], y)
    mid = f.L / 2
    leaf(S, f, mid, -1)
    leaf(S, f, mid, 1)
    piers = [(3203.7, -10932.95), (3203.7, -10939.45), (3203.7, -10944.35), (3203.7, -10928.05)]
    for i, p in enumerate(S.local(piers)):
        w = 1.12 if i < 2 else 0.9
        ring = ball_pier(S, p, w, y, 2.32 if i < 2 else 2.2, stone)
        for k, g in enumerate(S.faces(ring, y)):
            if k in (0, 2, 3):
                writing(g, 16 if k == 3 else 5, 0.15, 2.1, 5 + i * 4 + k)
    for k, (a, c) in enumerate(((piers[1], piers[2]), (piers[3], piers[0]))):  # walls with a round scoop filled with white bars
        g = S.face(*S.local([(3203.9 - 0.36, a[1] - 0.5), (3203.9 - 0.36, c[1] + 0.45)]), y)
        w, h = g.L, 2.12
        scoop = shapely.affinity.scale(shapely.Point(w / 2, h).buffer(1.32, quad_segs=10), 1.0, 0.74, origin=(w / 2, h))
        wall_ = shapely.box(0, -0.8, w, h).difference(scoop)
        for q in getattr(wall_, "geoms", [wall_]):
            g.sheet(q, 0.0, -0.36, **PIER)
        back = S.face(*S.local([(3203.9, c[1] + 0.45), (3203.9, a[1] - 0.5)]), y)
        back.sheet(wall_, 0.0, **PIER)
        rim = scoop.boundary.intersection(shapely.box(0, 0, w, h - 0.001))
        cap = rim.buffer(0.055, cap_style="flat").intersection(shapely.box(0, 0, w, h + 0.02))
        g.sheet(cap, 0.05, -0.41, **(stone | dict(color=(190, 186, 176))))
        bars_ = shapely.union_all([shapely.box(x - 0.022, 0.5, x + 0.022, h - 0.02) for x in np.arange(0.12, w, 0.125)]).intersection(scoop)
        g.sheet(bars_.union(shapely.box(w / 2 - 1.3, h - 0.1, w / 2 + 1.3, h - 0.04)).union(shapely.box(w / 2 - 1.14, h - 0.42, w / 2 + 1.14, h - 0.37)), -0.14, -0.18, fine=True, **WHITE)
        writing(g, 42, 0.1, 1.9, 31 + k, s0=0.5, s1=w - 0.5, clear=[scoop.buffer(0.08)])
    guard(S, y)
    S.place("graceland-gates", "Music gates of Graceland", "Made for Elvis Presley in 1957: two wrought-iron pages of an open music book with notes and guitar players.",
            S.local([(3202.9, -10944.9), (3204.5, -10944.9), (3204.5, -10927.5), (3202.9, -10927.5)]), y - 0.2, y + 2.9, clear=False)


def guard(S, y):
    """Small brick guard house of 1971 behind the wall."""
    b = S.main
    ring = S.local([(3204.7, -10944.9), (3209.0, -10944.9), (3209.0, -10941.2), (3204.7, -10941.2)])
    for i, f in enumerate(S.faces(ring, y)):
        f.wall(0, f.L, -0.8, 2.5, 0.0, **PIER)
        for s in f.row(2.0, 0.3, f.L - 0.3):
            f.pane(s - 0.5, s + 0.5, 0.95, 2.1, 0.02, (2, 2), bar=0.03, frame=(214, 212, 204), glass=(26, 28, 30), use=HOUSE, level=0.02, cool=0.4, blinds=0.2)
    roof = S.local([(3204.4, -10945.2), (3209.3, -10945.2), (3209.3, -10939.4), (3204.4, -10939.4)])
    prism(b, roof, y + 2.48, y + 2.82, bottom=True, **WHITE)
    for p in S.local([(3204.7, -10939.7), (3209.0, -10939.7)]):
        prism(b, [(p[0] - 0.16, p[1] - 0.16), (p[0] + 0.16, p[1] - 0.16), (p[0] + 0.16, p[1] + 0.16), (p[0] - 0.16, p[1] + 0.16)], y - 0.5, y + 2.5, **PIER)
    lamp(b, S.local([(3206.8, -10940.3)])[0], y + 2.4, 0.12, 0.9, (255, 224, 180), WITH_LAMPS)
    S.clear(ring)


def wall(S):
    ground = lambda q: GROUND.many(np.asarray(q) + S.origin)
    crest = lambda q: np.interp(-(np.asarray(q)[:, 1] + S.origin[1]), [10945, 10970, 11000, 11050, 11077], [23.42, 23.36, 23.3, 23.26, 23.62])
    line = S.local([(3203.45, -10944.9), (3203.3, -11050.4), (3203.45, -11077.0)])
    fieldstone(S, line, ground, crest, 11)
    f = S.face(line[0], S.local([(3203.38, -10985.0)])[0], 0.0)
    pens = ((22, 22, 24), (22, 22, 24), (218, 218, 212), (40, 60, 130), (116, 30, 30))
    writing(f, 95, 0.25, 1.15, 3, (0.05, 0.15), pens, lambda s: float(ground([f.plan(s)])[0]), s0=0.2, out=0.056)


def drive_level(S):
    """Height of the drive: the ground, but before the steps, where the raster runs up into the terrace, what the survey's own points say."""
    M = house(S)
    f = S.face(M(0, 0), M(WIDTH, 0), BASE)
    o = np.array(f.plan(MID, 0))

    def at(q):
        q = np.asarray(q, float)
        g, s, v = GROUND.many(q + S.origin), np.abs((q - o) @ f.t), (q - o) @ f.o
        w = np.clip((8.5 - s) / 3.5, 0, 1) * np.clip((13.0 - v) / 4.0, 0, 1)
        return g * (1 - w) + np.minimum(g, BASE - 0.80) * w
    return at


def drive(S):
    b = S.main
    ground = drive_level(S)
    fieldstone(S, S.local([(3203.45, -11077.2), (3290.0, -11077.6), (3370.4, -11078.0)]), ground, lambda q: ground(q) + 1.65, 12, faces=False)
    rim, side, down, lawn = (smooth(S.local(p), 2.2) for p in (RIM, HOUSE_SIDE, DOWN, LAWN[:1] + LAWN[1:] + LAWN[:1]))
    patch = smooth(S.local(PATCH), 1.5, True)
    for ring in (lawn, patch):  # mown under its trees; OpenStreetMap has nothing there
        S.keep(ring)
    # Two strips the outlines leave out, before the house and beside the garden wall. They are mown too.
    for line, w in (((3368.0, -10957.5), (3369.3, -10984.0), (3369.6, -10998.5)), 3.4), (((3402.3, -11039.0), (3401.9, -11052.0), (3404.4, -11064.0)), 2.3):
        S.keep(shapely.LineString(S.local(line)).buffer(w))
    door = S.local([(3209.4, -10945.2), (3209.4, -10939.4), (3204.2, -10939.0)])
    road = shapely.Polygon([*rim, *side, *S.local(FRONT), *down, *door]).buffer(0).difference(shapely.Polygon(lawn).buffer(0)).difference(shapely.Polygon(patch).buffer(0))
    carpet(b, road, S.origin, 0.06, 5.0, height=ground, color=(66, 64, 62), mat=CONCRETE, grain=0.31)
    apron = S.local([(3196.8, -10930.4), (3204.2, -10932.4), (3204.2, -10944.6), (3196.8, -10947.6)])
    carpet(b, apron, S.origin, 0.06, 1.5, height=settling(S.origin, [apron[1], apron[0], apron[3], apron[2]], 0.34, 1.6), color=(150, 142, 128), mat=CONCRETE)
    kerb = dict(color=(206, 204, 196), mat=PAINT)
    for line in (rim[3:], side, down, lawn, [*patch, patch[0]]):
        ribbon(b, line, 0.26, ground, 0.06, 0.2, **kerb)


def deer(b, p, y, heading, k=1.0, **look):
    a = np.radians(heading)
    f, r = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])
    o = np.array(up(p, y))
    at = lambda x, s, z: o + k * (f * x + r * s + UP * z)
    b.tube([at(-0.62, 0, 1.0), at(-0.45, 0, 1.04), at(0.1, 0, 1.0), at(0.5, 0, 1.08), at(0.68, 0, 1.32), at(0.78, 0, 1.6)], [0.1 * k, 0.2 * k, 0.21 * k, 0.2 * k, 0.12 * k, 0.09 * k], sides=7, **look)
    b.tube([at(0.72, 0, 1.68), at(0.9, 0, 1.64), at(1.08, 0, 1.55)], [0.1 * k, 0.085 * k, 0.045 * k], sides=6, **look)
    for x, s, kick in ((0.42, 0.12, 0.24), (0.38, -0.12, -0.05), (-0.45, 0.12, -0.26), (-0.42, -0.12, 0.02)):
        b.tube([at(x, s, 0.95), at(x + kick * 0.5, s, 0.5), at(x + kick, s, 0.02)], [0.075 * k, 0.045 * k, 0.03 * k], sides=5, **look)
    horn = dict(color=(150, 120, 84), mat=MATTE)
    for s in (-1, 1):
        b.tube([at(0.76, s * 0.05, 1.76), at(0.62, s * 0.2, 2.0), at(0.72, s * 0.32, 2.3)], 0.016 * k, sides=4, **horn)
        for x, z in ((0.67, 1.92), (0.64, 2.08)):
            b.tube([at(x, s * 0.2, z), at(x + 0.2, s * 0.24, z + 0.16)], 0.013 * k, sides=4, **horn)
    return b


def cone(b, p, y, h=1.55, r=0.42, seed=1, **look):
    """A tree of pale husks on a pole, tier above tier."""
    g = np.random.default_rng(seed)
    b.beam(up(p, y - 0.1), up(p, y + 0.5), 0.045, 0.045, up=(1, 0, 0), color=(120, 96, 66), mat=WOOD)
    y += 0.34
    turned(b, p, [(r * 0.86, y), (r * 0.1, y + h * 0.97), (0.0, y + h)], 10, color=(136, 100, 66), mat=MATTE, **look)
    leaf, away = [], []
    for t in np.arange(11) / 11:
        n = int(30 * (1 - t)) + 7
        a = 2 * np.pi * (np.arange(n) + g.random(n)) / n
        d, side = np.stack([np.cos(a), 0 * a, -np.sin(a)], 1), np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
        k = r * (1 - 0.93 * t)
        root = np.array(up(p, y + h * t + 0.1)) + d * (k - 0.06)
        tip = np.array(up(p, y + h * t)) + d * (k + g.uniform(0.0, 0.09, (n, 1))) + side * g.uniform(-0.06, 0.06, (n, 1)) + UP * g.uniform(-0.04, 0.05, (n, 1))
        leaf.append(np.stack([root - side * 0.013, root + side * 0.013, tip + side * 0.009, tip - side * 0.009], 1))
        away.append(d + UP * 0.5)
    leaf, away = np.concatenate(leaf), np.concatenate(away)
    tone = g.integers(0, 3, len(leaf))
    for k, c in enumerate(((224, 188, 142), (204, 160, 110), (178, 132, 86))):
        facing(b, leaf[tone == k], away[tone == k], color=c, mat=MATTE, **look)
    return b


def dressed(S):
    """The front of the house in December, after a photograph of 2019: bulbs along eaves, cornice and gable, six cones by the walk.

    Unlit the bulbs are as dark as the blue ones beside the drive; that they shine blue too is a conclusion."""
    M = house(S)
    f, c = S.face(M(0, 0), M(WIDTH, 0), BASE), MID
    spots = []
    for line in ([(-0.2, 0.45, 5.9), (c - 3.6, 0.45, 5.9)], [(c + 3.6, 0.45, 5.9), (WIDTH + 0.2, 0.45, 5.9)], [(c - 3.44, 0.6, 6.62), (c - 3.44, 3.6, 6.62), (c + 3.44, 3.6, 6.62), (c + 3.44, 0.6, 6.62)],
                 [(c - 3.5, 3.7, 6.93), (c, 3.7, 8.46), (c + 3.5, 3.7, 6.93)]):
        p = np.array([up(f.plan(s, o), BASE + h) for s, o, h in line])
        run_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        spots.append(np.stack([np.interp(np.arange(0.2, run_[-1], 0.45), run_, p[:, k]) for k in range(3)], 1))
    spots = np.concatenate(spots)
    for q in spots:
        S.fine.beam(q, q - UP * 0.075, 0.032, 0.032, up=(1, 0, 0), color=(26, 36, 78), mat=PAINT)
    n = len(spots) // 3 * 3
    S.bulbs.add(spots[:n] - UP * 0.05, np.tile(UP, (n, 1)), np.arange(n).reshape(-1, 3), color=(34, 84, 255))
    for k, (s, o) in enumerate(((-2.7, 5.0), (1.0, 6.3), (2.9, 6.4))):
        for i, x in enumerate((s, 2 * c - s)):
            q = f.plan(x, o)
            cone(S.fine, q, float(S.ground(q)), seed=2 * k + i, light=0.0005, prog=LAMPLIGHT)


def winter(S):
    """Life-size crib on the lawn before the house, and a sleigh with four reindeer: a sheet of its own that is shown only in
    the weeks around Christmas, and such a sheet holds fine work only."""
    S.main = S.fine
    dressed(S)
    b, d = S.main, S.fine
    F = S.frame(3349.5, -11009.6, 14.0)
    y = float(S.ground(F(0, 0))) + 0.05
    glow_ = dict(light=Flood([F.at(-7.0, -3.2, y + 0.2), F.at(-7.0, 3.2, y + 0.2), F.at(-0.9, 0.0, y + 2.2)], (200.0, 200.0, 30.0)), prog=LAMPLIGHT)
    S.on(y)
    wood = dict(color=(96, 70, 48), mat=WOOD)
    for x in (-2.4, 0.0, 2.4):  # stable, open to the west where the drive is
        b.beam(up(F(-1.3, x), y - 0.3), up(F(-1.3, x), y + 2.5), 0.14, 0.14, up=(1, 0, 0), **wood)
    back = S.face(F(1.2, -2.5), F(1.2, 2.5), y)
    back.blocks([(0, 5.0, -0.3, 2.05)], 0.0, -0.1, faces="flrtb", **(wood | glow_))
    for s in (-2.5, 2.4):
        prism(b, F.rect(-1.0, s, 1.2, s + 0.1), y - 0.3, y + 2.1, **(wood | glow_))
    facing(b, [up(F(-1.8, -2.9), y + 2.55), up(F(-1.8, 2.9), y + 2.55), up(F(1.6, 2.9), y + 2.05), up(F(1.6, -2.9), y + 2.05)], UP, color=(120, 96, 62), mat=WOOD)
    facing(b, [up(F(-1.8, -2.9), y + 2.47), up(F(-1.8, 2.9), y + 2.47), up(F(1.6, 2.9), y + 1.97), up(F(1.6, -2.9), y + 1.97)], -UP, ao=0.6, **wood)
    for i, (u, v, h, c, turn, arms) in enumerate(((0.0, 0.75, 1.62, (60, 88, 150), 200, "pray"), (0.2, -0.8, 1.74, (120, 84, 60), 165, "pray"), (-1.9, 2.0, 1.72, (150, 60, 52), 250, "down"), (-2.5, 2.7, 1.74, (90, 60, 120), 235, "down"),
                                   (-3.0, 1.6, 1.70, (170, 130, 50), 260, "down"), (-1.8, -2.1, 1.7, (122, 108, 84), 120, "down"), (-2.6, -2.7, 1.6, (110, 92, 70), 110, "down"))):
        robed(d, F(u - 0.2, v), y, h, turn, arms, (190, 146, 118), color=c, mat=MATTE, **glow_)
        if i in (2, 3, 4):  # the kings
            turned(d, F(u - 0.2, v), [(0.053 * h, y + 0.955 * h), (0.064 * h, y + 1.03 * h), (0.05 * h, y + 1.01 * h)], 9, color=(178, 136, 48), mat=METAL, **glow_)
    prism(d, F.rect(-0.75, -0.35, -0.25, 0.35), y + 0.1, y + 0.45, **(wood | glow_))
    ball(d, F(-0.5, 0.0), y + 0.5, 0.14, 7, 5, color=(226, 214, 190), **glow_)
    for u, v in ((-1.5, -1.4), (-2.2, 0.2), (-1.4, 1.3)):  # sheep
        ball(d, F(u, v), y + 0.42, 0.26, 8, 6, color=(214, 206, 190), **glow_)
        ball(d, F(u - 0.32, v), y + 0.56, 0.12, 6, 5, color=(70, 60, 52), **glow_)
    lamp(d, F(-0.9, 0.0), y + 2.2, 0.07, 2.0, (255, 214, 150), WITH_LAMPS)
    # The sleigh climbs the slope toward the house.
    G = S.frame(3341.0, -10995.5, 12.0)
    at = lambda q: float(S.ground(q)) + 0.05
    y = at(G(0, 0))
    glow_ = dict(light=Flood([up(G(u, v), y + 0.2) for u, v in ((-6.0, -1.5), (0.5, -5.5), (0.5, 5.5), (6.0, -5.0), (6.0, 5.0))], 110.0), prog=LAMPLIGHT)
    coat = dict(color=(134, 24, 28), mat=PAINT) | glow_
    side = shapely.Polygon(smooth([(-0.9, 0.55), (-0.2, 0.42), (0.55, 0.45), (0.95, 0.75), (1.12, 1.15), (0.85, 1.0), (0.4, 0.95), (-0.15, 1.05), (-0.55, 1.5), (-0.95, 1.55), (-1.05, 1.0)], 0.2, True))
    for v in (-0.5, 0.46):
        plate(b, side, np.array(up(G(0, v), y)), np.array([np.cos(np.radians(12)), 0, -np.sin(np.radians(12))]), depth=0.05, back=True, side=coat, **coat)
    prism(b, G.rect(-0.9, -0.5, 0.8, 0.5), y + 0.45, y + 0.62, **coat)
    prism(b, G.rect(-0.98, -0.5, -0.6, 0.5), y + 0.5, y + 1.5, **coat)
    gold = dict(color=(170, 130, 50), mat=METAL)
    for v in (-0.42, 0.42):
        d.tube([up(G(u, v), y + h) for u, h in ((-1.1, 0.08), (0.9, 0.08), (1.3, 0.2), (1.42, 0.5), (1.25, 0.66))], 0.03, sides=5, **gold)
        for u in (-0.6, 0.4):
            d.beam(up(G(u, v), y + 0.08), up(G(u, v), y + 0.5), 0.03, 0.03, up=(1, 0, 0), **gold)
    figure(d, G(-0.15, 0.0), y + 0.55, 1.45, 12, "down", color=(150, 26, 30), mat=MATTE, **glow_)
    fleece = dict(color=(226, 222, 214), **glow_)
    ball(d, G(-0.13, 0.0), y + 1.885, 0.105, 8, 6, color=(190, 146, 118), **glow_)
    ball(d, G(-0.04, 0.0), y + 1.8, 0.095, 7, 5, **fleece)
    turned(d, G(-0.15, 0.0), [(0.1, y + 1.93), (0.125, y + 1.94), (0.125, y + 1.98), (0.1, y + 1.99)], 9, **fleece)
    turned(d, G(-0.15, 0.0), [(0.115, y + 1.97), (0.09, y + 2.08), (0.02, y + 2.2)], 9, color=(150, 26, 30), **glow_)
    ball(d, G(-0.15, 0.0), y + 2.22, 0.035, 5, 4, **fleece)
    prism(d, G.rect(-0.95, -0.4, -0.45, 0.4), y + 0.62, y + 1.65, color=(100, 66, 44), mat=MATTE, **glow_)
    fur = dict(color=(120, 86, 58), mat=MATTE) | glow_
    for u in (2.9, 5.1):
        for v in (-0.55, 0.55):
            deer(d, G(u, v), at(G(u, v)), 12, 0.95, **fur)
    for v in (-0.55, 0.55):
        d.tube([up(G(1.1, v * 0.7), y + 0.9), up(G(2.9, v), at(G(2.9, v)) + 1.1), up(G(5.4, v), at(G(5.4, v)) + 1.15)], 0.012, sides=4, color=(90, 30, 26), mat=PAINT)
    S.main = Builder(S.name)


def west(S):
    """What stands along the boulevard."""
    gates(S)
    wall(S)


def build(S):
    drive(S)
