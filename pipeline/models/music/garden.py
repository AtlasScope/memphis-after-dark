"""Behind the house at Graceland: trophy building, pool, Meditation Garden, racquetball building, yard and paddock fences.

Plans and heights come from the lidar of 2017 and the aerial photograph of June 2025, fronts and ornament from photographs.
The sides that no photograph shows are plain and reconstructed.
"""
from .graceland import DARK, IRON, SASH, SIDE, STUCCO, WHITE, grille
from .kit import *  # noqa: F403
from .patio import board, fountain_boy, jar, lounge, table, vase
from .sculpture import Lace, bouquet, boy, kneeling, loft, robed, spray, stand

Z = 26.728  # the lidar heights below were read above this level
SLATE = dict(color=(66, 72, 82), mat=WOOD)
RED = dict(color=(96, 66, 58), mat=BRICK)
KERB = dict(color=(126, 84, 68), mat=BRICK)  # low wall and steps between the pool and the garden
TAN = dict(color=(166, 146, 116), mat=BRICK)  # the rough brick of the curved wall
BLACK = dict(color=(34, 33, 33), mat=STONE, grain=0.3)
SAND = ((188, 158, 122), (176, 146, 116), (196, 172, 138), (160, 134, 108), (172, 154, 128))
MARBLE = dict(color=(214, 210, 202), mat=STONE, grain=0.25)
TEAL = (24, 92, 92)
CONCRETE_ = dict(color=(176, 168, 152), mat=CONCRETE, grain=1.6)


def trophy(S):
    """Long shingled room of the 1960s with two arms, white walls and a gable toward the pool."""
    b, d = S.main, S.fine
    S.on(Z + 4.4)
    T = S.frame(3384.3, -11009.9, -83.2)
    floor = Z + 4.55
    u0, u1, v0, v1, mid, end = 1.2, 26.5, -4.5, 6.2, 0.85, 13.3  # the long room, its ridge, the end of the arms
    arms = ((4.7, 3.17, 2.22, 4.09), (23.15, 3.07, 1.84, 3.87))  # ridge, half width, height of eave and ridge above the floor
    outline = [(u0, v0), (u0, v1), (1.85, v1), (1.85, end), (7.55, end), (7.55, v1), (20.4, v1), (20.4, end), (25.95, end), (25.95, v1), (u1, v1)]
    for i, (p, q) in enumerate([*zip(outline, outline[1:]), ((u1, v0), (u0, v0))]):
        f = S.face(T(*q), T(*p), floor)
        f.wall(0, f.L, -2.2, 2.4 if i in (0, 5, 10) else 2.1, 0.0, **STUCCO)
        f.wall(0, f.L, -2.2, 0.75, 0.05, **RED)
        for s in f.row(3.1, 0.6, f.L - 0.6) if f.L > 3 and i not in (0, 3, 7) else ():
            f.pane(s - 0.7, s + 0.7, 0.9, 1.95, 0.02, (2, 1), **SASH)
            grille(f, s - 0.7, s + 0.7, 0.9, 1.95, 0.09, (4, 3))
    for k, half, low, high in arms:  # their gables, to the east
        f = S.face(T(k + half - 0.3, end), T(k - half + 0.3, end), floor)
        f.cut(gable_shape(2 * half - 0.6, 2.0, low + 0.2, high), (), 0.0, **STUCCO)
        ridge_roof(b, lambda u, w, k=k: T(k - w, u), 1.5, end + 0.3, half, floor + low, floor + high)
    ridge_roof(b, lambda u, w: T(u, mid + w), u0 - 0.3, u1 + 0.3, 5.85, floor + 2.33, floor + 3.91)
    north = S.face(T(u0, v1), T(u0, v0), floor)
    north.cut(gable_shape(v1 - v0, 2.3, 2.4, 3.85), (), 0.0, **STUCCO)
    north.pane(8.7, 10.3, 0.05, 2.15, 0.02, (2, 1), bar=0.1, frame=(210, 208, 200), glass=(24, 26, 28), use=CIVIC, level=0.012, cool=0.0)
    f = S.face(T(u1, v0), T(u1, v1), floor)
    f.cut(gable_shape(v1 - v0, -2.2, 2.4, 3.85), [shapely.box(3.1, 0.9, 6.4, 2.35), shapely.box(1.1, 0.0, 2.7, 2.1)], 0.12, **STUCCO)
    f.wall(2.75, f.L, -2.2, 0.8, 0.06, **RED)
    f.pane(3.1, 6.4, 0.9, 2.35, -0.1, (6, 1), bar=0.05, frame=(36, 36, 36), glass=(24, 26, 28), use=HOUSE, blinds=0.3, level=0.009)
    grille(f, 3.1, 6.4, 0.9, 2.35, 0.03, (9, 4))
    f.pane(1.1, 2.7, 0.02, 2.1, -0.1, (2, 1), bar=0.08, frame=(30, 30, 30), glass=(20, 20, 20), use=HOUSE, level=0.012, cool=0.0)
    grille(f, 1.1, 2.7, 0.02, 2.1, 0.02, (4, 6))
    f.studs(f.row(0.55, 0.3, f.L - 0.3), 0.03, 2.42, 2.75, 0.02, **STUCCO)
    # Glass doors at the corner toward the house, under a flat white roof.
    porch = [T(1.15, end + 0.4), T(7.25, end + 0.4), T(7.25, 16.55), T(1.15, 16.55)]
    y = floor + 2.8
    prism(b, porch, y - 0.35, y, bottom=True, **(WHITE | dict(color=(206, 204, 198))))
    for p in porch:
        post(b, tuple(np.array(p) + (np.mean(porch, 0) - p) * 0.06), Z + 4.0, y - 0.3, 0.09, 8, **WHITE)
    e = S.face(T(6.9, end + 0.02), T(2.3, end + 0.02), floor)
    e.pane(0.9, 3.7, 0.02, 2.1, 0.03, (4, 1), bar=0.07, frame=(40, 40, 40), glass=(26, 28, 30), use=CIVIC, level=0.014, cool=0.1)
    # Canvas over the way in to the wash rooms, beside the gable.
    c = S.face(T(u1, 4.3), T(u1, 6.2), floor)
    c.awning(0, 1.9, 2.45, 2.5, 0.35, TEAL, 0.3)
    for s in (0.05, 1.85):
        d.beam(c.at(s, -1.0, 2.45), c.at(s, 2.1, 2.45), 0.05, 0.05, up=tuple(c.away), **IRON)
    S.clear([T(u0, v0), T(u1, v0), T(u1, end), T(20.4, end), T(20.4, v1), T(7.6, v1), T(7.6, 16.6), T(u0, 16.6)])


def ridge_roof(b, P, u0, u1, half, eave, ridge, look=None, thick=0.12):
    """Simple gabled roof; P(u, w): plan point at u along the ridge and w beside it."""
    look = look or SLATE
    at = lambda u, w, y: up(P(u, w), y)
    side = np.array(up(P(0, 1), 0)) - np.array(up(P(0, 0), 0))
    for s in (-1, 1):
        facing(b, [at(u0, s * half, eave + thick), at(u1, s * half, eave + thick), at(u1, 0, ridge + thick), at(u0, 0, ridge + thick)], UP, **look)
        facing(b, [at(u0, s * half, eave - 0.1), at(u1, s * half, eave - 0.1), at(u1, s * half, eave + thick), at(u0, s * half, eave + thick)], side * s, **WHITE)
        facing(b, [at(u0, s * half, eave - 0.1), at(u1, s * half, eave - 0.1), at(u1, s * (half - 0.6), eave - 0.1), at(u0, s * (half - 0.6), eave - 0.1)], -UP, ao=0.55, **WHITE)
    along = np.array(up(P(1, 0), 0)) - np.array(up(P(0, 0), 0))
    for u, k in ((u0, -1), (u1, 1)):
        for s in (-1, 1):
            facing(b, [at(u, s * half, eave - 0.1), at(u, 0, ridge - 0.1), at(u, 0, ridge + thick), at(u, s * half, eave + thick)], along * k, **WHITE)
            facing(b, [at(u, s * half, eave - 0.1), at(u, 0, ridge - 0.1), at(u - k * 0.45, 0, ridge - 0.1), at(u - k * 0.45, s * half, eave - 0.1)], -UP, ao=0.55, **WHITE)
    return b


def pool(S):
    b, d = S.main, S.fine
    y = Z + 3.56
    water = shapely.Polygon(smooth(S.local([(3383.6, -11042.3), (3384.4, -11039.6), (3386.6, -11039.0), (3388.9, -11040.1), (3389.6, -11042.9), (3390.5, -11046.0), (3391.8, -11048.0), (3390.6, -11049.4), (3387.4, -11048.7), (3384.7, -11046.0)]), 0.5, True))
    coping = water.buffer(0.42)
    ring = S.local([(3380.2, -11036.4), (3393.8, -11036.4), (3395.6, -11043.0), (3394.4, -11046.4), (3392.6, -11050.2), (3391.0, -11053.6), PATIO[1], PATIO[0], (3379.6, -11050.0), (3379.0, -11042.0)])
    low = S.face(*S.local(PATIO), y)
    s0, s1, deep = 5.12, 6.95, 1.0  # the steps show as a red patch in the aerial photograph
    patio = shapely.Polygon(ring).difference(shapely.Polygon([low.plan(s, o) for s, o in ((s0, 0.3), (s1, 0.3), (s1, -deep), (s0, -deep))]))
    inside = patio.buffer(-0.22, join_style="mitre")
    flags(b, patio.buffer(-0.19, join_style="mitre").difference(coping), y, 57, (0.3, 1.3), 17.0, colors=SAND, sink=0, base=(116, 102, 88))
    flatten(b, patio.difference(inside), lambda q: up_all(q, y + 0.03), UP, **KERB)
    edge(b, shapely.segmentize(patio, 1.5), sunk(S, y + 0.03, Z + 2.88), 0, 1, **KERB)
    edge(b, inside, lambda q, o: up_all(q, o), y + 0.03, y - 0.03, **KERB)
    for k in range(3):
        low.blocks([(s0, s1, -0.8, -0.16 * (k + 1))], -deep + 0.33 * (k + 1), -deep + 0.33 * k, **KERB)
    flatten(b, coping.difference(water), lambda q: up_all(q, y + 0.05), UP, color=(168, 156, 136), mat=CONCRETE)
    edge(b, water, lambda q, o: up_all(q, o), y + 0.05, y - 0.32, color=(196, 206, 200), mat=MATTE)
    edge(b, coping, lambda q, o: up_all(q, o), y - 0.1, y + 0.05, color=(180, 170, 150))
    lid(b, water, y - 0.16, color=(38, 118, 122), mat=POOL)
    # Diving board, iron furniture, jars of flowers.
    o = np.array(S.local([(3391.9, -11049.9)])[0])
    away = np.array(S.local([(3388.2, -11045.9)])[0]) - o
    away /= np.hypot(*away)
    f = Face(b, d, o, o + away * 3.0, y)
    board(d, f)
    S.keep(patio)
    side = lambda *p: [np.asarray(q) for q in S.local(p)]
    for line in ([*side((3380.3, -11036.5), (3379.1, -11042.0), (3379.7, -11049.9)), low.plan(0.1, -0.11), low.plan(s0 - 0.08, -0.11), low.plan(s0 - 0.08, -deep - 0.05), low.plan(s1 + 0.08, -deep - 0.05), low.plan(s1 + 0.08, -0.11)],
                 [low.plan(s1 + 0.08, -0.11), low.plan(low.L - 0.05, -0.11), *side((3390.9, -11053.5), (3392.5, -11050.1), (3394.3, -11046.4), (3395.5, -11043.0), (3394.7, -11039.6))]):
        rail(d, line, y, 0.95, 0.15, 0.016, 2.2, 0.045, (0.08, 0.98), **IRON)
    for g in (low.sub(s0 - 2.2, s0 - 0.5), S.face(*S.local([(3390.7, -11054.0), (3391.5, -11052.4)]), y)):  # black stone benches before the wall
        g.blocks([(0.0, g.L, -0.24, -0.16)], 0.62, 0.16, **BLACK)
        g.blocks([(0.2, 0.42, -0.7, -0.24), (g.L - 0.42, g.L - 0.2, -0.7, -0.24)], 0.55, 0.23, **BLACK)
    place = lambda e, n: S.local([(e, n)])[0]
    lounge(d, S.close, place(3393.6, -11039.9), y, 200, 1, 3)
    lounge(d, S.close, place(3394.4, -11043.9), y, 172, 3, 4)
    lounge(d, S.close, place(3381.6, -11038.1), y, -30, 1, 5)
    table(d, place(3392.1, -11040.9), y)
    table(d, place(3392.7, -11043.4), y, 20, False)
    fountain_boy(d, place(3393.6, -11046.7), y, 160)
    for k, (e, n) in enumerate(((3392.4, -11048.0), (3380.6, -11043.6), (3381.2, -11049.0), (3387.6, -11037.6), (3391.9, -11038.0))):
        jar(d, S.close, place(e, n), y, k + 1, k == 2)
    for s in (s0 - 0.45, s1 + 0.4):
        vase(d, low.plan(s, -0.55), y, int(s * 10))
    walls_ = S.local([(3385.7, -11037.2), (3392.5, -11036.4)])
    f = S.face(walls_[0], walls_[1], y)
    f.blocks([(0, f.L, -0.4, 0.55)], 0.0, -0.35, **RED)
    f.blocks([(-0.03, f.L + 0.03, 0.55, 0.62)], 0.04, -0.39, color=(170, 160, 142), mat=STONE)


# West and east end of the low wall between pool and garden, a dark red line in the aerial photograph.
PATIO = [(3383.0, -11055.4), (3390.3, -11054.7)]


def sunk(S, y, low=np.inf):
    """place() for edge(): from y (a level or a function) down to just under the ground or `low`. No deeper: the ground the app draws gives way in depth, and whatever goes on below it is seen."""
    at = y if callable(y) else (lambda q: np.full(len(q), float(y)))

    def place(q, top):
        q = np.asarray(q, float)
        h = at(q) if top else np.minimum(np.minimum(GROUND.many(q + S.origin) - 0.03, at(q) - 0.03), low)
        return np.stack([q[:, 0], h, -q[:, 1]], 1)
    return place


def up_all(q, y):
    q = np.asarray(q, float)
    return np.stack([q[:, 0], np.full(len(q), float(y)), -q[:, 1]], 1)


def statue(S, p, y, heading):
    """The family's marble cross with a robed figure before it and two kneeling angels, moved here from Forest Hill."""
    b = S.main
    a = np.radians(heading)
    f = Face(b, S.fine, np.asarray(p) + np.array([np.sin(a), -np.cos(a)]) * 1.65, np.asarray(p) + np.array([-np.sin(a), np.cos(a)]) * 1.65, y)
    w = f.L
    c = w / 2
    f.blocks([(0, w, -0.5, 0.14)], 0.62, -0.62, color=(110, 44, 40), mat=STONE)
    f.blocks([(0.12, 0.95, 0.14, 0.5), (w - 0.95, w - 0.12, 0.14, 0.5), (0.72, w - 0.72, 0.14, 0.34)], 0.5, -0.45, **MARBLE)
    f.blocks([(0.78, w - 0.78, 0.34, 0.5)], 0.42, -0.42, **MARBLE)
    f.sheet(shapely.Polygon([(0.85, 0.5), (w - 0.85, 0.5), (w - 0.85, 0.84), (w - 0.98, 0.95), (0.98, 0.95), (0.85, 0.84)]), 0.34, -0.34, **MARBLE)
    f.sheet(shapely.Polygon([(c - 0.52, 0.95), (c + 0.52, 0.95), (c + 0.44, 1.18), (c - 0.44, 1.18)]), 0.26, -0.3, **MARBLE)
    f.text("PRESLEY", c, 0.6, 0.15, 0.345, "playfair-display", fine=True, spacing=0.04, color=(120, 112, 100), depth=0.0)
    f.sheet(shapely.box(c - 0.19, 1.18, c + 0.19, 3.35).union(shapely.box(c - 0.72, 2.45, c + 0.72, 2.83)), -0.02, -0.28, **MARBLE)
    prism(S.fine, box_at(f.plan(c, 0.16), 0.42, heading), y + 1.18, y + 1.34, **MARBLE)
    robed(S.fine, f.plan(c, 0.16), y + 1.34, 1.35, heading, "wide", **MARBLE)
    for s, inward in ((0.5, 1), (w - 0.5, -1)):  # they look up at him, a little to the front
        kneeling(S.fine, f.plan(s, 0.08), y + 0.5, 0.86, heading + inward * 62, **MARBLE)


def meditation(S):
    """Round pool with jets, the graves, the white pergola and the stepped wall behind."""
    b, d = S.main, S.fine
    y = Z + 2.92
    S.on(y - 0.1)
    c = np.array(S.local([(3390.58, -11063.0)])[0])  # middle of the round pool
    m = np.array(S.local([(3391.07, -11063.94)])[0])  # middle of the pergola's circle, fitted to the survey
    # Outline traced from the aerial photograph of June 2025; shrubs hide its east side beyond the pool.
    path = shapely.Polygon(S.local([(3379.2, -11057.6), (3379.7, -11056.9), (3382.3, -11056.5), PATIO[0], PATIO[1], (3391.3, -11056.6), (3392.6, -11058.6), (3394.2, -11059.4), (3395.1, -11061.1),
                                    (3395.9, -11062.6), (3396.8, -11064.0), (3391.0, -11067.0), (3384.6, -11065.8), (3382.9, -11065.0), (3381.5, -11063.2), (3381.2, -11061.0), (3380.8, -11058.8)]))
    path = path.union(shapely.Polygon(arc(m, 6.0, 180, 360, 20))).buffer(0)
    lawn = shapely.Polygon([*S.local([(3387.9, -11066.0), (3387.15, -11067.2)]), *arc(m, 5.3, 228, 335, 14), *S.local([(3395.3, -11064.9), (3394.2, -11064.1), (3393.75, -11064.3)]), *arc(c, 3.3, 336, 222, 9)]).buffer(0)
    strip = shapely.Polygon(S.local([(3388.55, -11057.15), (3391.75, -11057.05), (3392.05, -11060.05), (3388.8, -11060.2)]))  # grass about the two newer graves
    north, west = (shapely.Polygon(smooth(S.local(r), 0.4, True)) for r in (
        [(3383.9, -11057.9), (3385.8, -11057.5), (3388.3, -11057.6), (3388.5, -11058.9), (3387.2, -11060.3), (3385.6, -11060.3), (3384.3, -11058.9)],
        [(3382.4, -11060.8), (3383.9, -11060.3), (3385.4, -11061.1), (3386.4, -11062.2), (3385.6, -11063.3), (3384.3, -11064.0), (3382.9, -11063.9), (3382.4, -11062.8)]))
    pit = shapely.Point(c).buffer(2.66, quad_segs=7)
    paving = path.difference(shapely.union_all([lawn, strip, pit, north, west]))
    S.keep(path)
    flatten(b, paving, lambda q: up_all(q, y), UP, color=(168, 154, 128), mat=CONCRETE, grain=1.6)
    edge(b, shapely.segmentize(path, 1.0), sunk(S, y), 0, 1, **CONCRETE_)
    for g in (lawn, strip):
        flatten(b, g, lambda q: up_all(q, y - 0.07), UP, color=(70, 92, 40), mat=TURF)
        edge(b, g, lambda q, o: up_all(q, o), y, y - 0.09, **CONCRETE_)  # from above to below: it faces the grass
    for g in (north, west):
        flatten(b, g, lambda q: up_all(q, y + 0.09), UP, color=(74, 56, 42), mat=MATTE)
        edge(b, g, lambda q, o: up_all(q, o), y, y + 0.1, color=(150, 140, 124), mat=STONE)
    tufts, red = (54, 66, 40), (98, 54, 40)  # lilyturf keeps its green in winter, nandina turns red
    for k, (e, n, r, h, tone) in enumerate(((3384.6, -11058.4, 0.5, 0.45, tufts), (3385.7, -11058.1, 0.45, 0.42, tufts), (3387.9, -11058.3, 0.5, 0.45, tufts), (3386.0, -11059.7, 0.5, 0.5, red), (3387.4, -11059.8, 0.4, 0.42, tufts),
                                            (3383.0, -11061.3, 0.45, 0.5, red), (3383.2, -11062.6, 0.55, 0.45, tufts), (3384.9, -11061.4, 0.5, 0.45, tufts), (3385.6, -11062.4, 0.5, 0.5, red), (3384.6, -11063.4, 0.5, 0.45, tufts), (3383.3, -11063.6, 0.4, 0.45, red),
                                            (3392.7, -11056.2, 0.5, 0.7, tufts), (3394.4, -11058.0, 0.5, 0.8, tufts), (3396.0, -11060.0, 0.5, 0.7, red), (3397.4, -11063.9, 0.45, 0.6, tufts))):
        q = S.local([(e, n)])[0]
        shrub(b, q, (y if k < 11 else float(S.ground(q))) + 0.05, r, h, k + 3, tone, 90, 0.55)
    # Urn on a rough stone pedestal and a dark figure in the west bed, a white one in the north bed, two black children by the pool.
    q = S.local([(3384.2, -11062.6)])[0]
    prism(b, box_at(q, 0.62, 12), y, y + 0.85, **TAN)
    prism(b, box_at(q, 0.74, 12), y + 0.85, y + 0.93, color=(150, 136, 112), mat=STONE)
    urn(b, q, y + 0.93, 0.62, 16, color=(38, 36, 34), mat=MATTE)
    shrub(d, q, y + 1.5, 0.3, 0.42, 9, (74, 92, 46), 130, 0.45)
    q = S.local([(3383.6, -11061.9)])[0]
    prism(b, box_at(q, 0.36, 12), y, y + 0.55, **BLACK)
    robed(d, q, y + 0.55, 1.35, 0, "down", **BLACK)
    q = S.local([(3386.85, -11059.55)])[0]
    turned(b, q, [(0.42, y + 0.05), (0.42, y + 0.3), (0.2, y + 0.38), (0.2, y + 0.7), (0.0, y + 0.7)], 14, **MARBLE)
    robed(d, q, y + 0.7, 1.1, 270, "down", **MARBLE)
    for a, r in ((23, 4.3), (62, 3.75)):
        boy(d, arc(c, r, a, a, 1)[0], y, 0.95, a + 180, **BLACK)
    fountain(S, c, y)
    graves(S, c, y - 0.07)
    pergola(S, m, y)
    slope = lambda q: np.interp(np.asarray(q)[:, 0] + S.origin[0], [3395.5, 3402.2], [y - 0.005, Z + 2.78])
    ring = shapely.Polygon(S.local([(3395.2, -11060.9), (3398.4, -11059.8), (3402.1, -11059.6), (3402.4, -11063.5), (3398.6, -11063.6), (3396.3, -11063.3)]))
    flatten(b, ring, lambda q: np.stack([q[:, 0], slope(q), -q[:, 1]], 1), UP, color=(168, 154, 128), mat=CONCRETE, grain=1.6)
    edge(b, shapely.segmentize(ring, 1.0), sunk(S, slope), 0, 1, **CONCRETE_)
    q = S.local([(3400.3, -11061.5)])[0]
    statue(S, q, float(slope([q])[0]), 180)
    S.place("graceland-garden", "Meditation Garden", "Laid out in 1964 and 1965. Elvis Presley and his mother were moved here in 1977; his father, his grandmother, his grandson Benjamin and, in January 2023, his daughter Lisa Marie lie beside them.",
            [*arc(m, 9.0, 185, 345, 14), *S.local([(3402, -11064.0), (3402, -11059.0), (3394.0, -11057.5), (3390.3, -11054.8), (3383.0, -11055.5), (3379.5, -11057.0)])], Z + 2.4, Z + 5.8, clear=False)
    S.place("graceland-pool", "Pool and trophy building", "The kidney-shaped pool and its cut-stone patio date from 1957, the long building beside it was put up for a slot car track.",
            S.local([(3380.0, -11037.0), (3380.2, -11010.8), (3401.2, -11008.4), (3400.6, -11034.4), (3395.6, -11043.0), (3390.6, -11055.0), (3382.6, -11054.4)]), Z + 3.0, Z + 8.7, clear=False)


ALWAYS_ = 1  # program ALWAYS of mesh_format: a flame needs no electricity
GOLD = dict(color=(172, 138, 86), mat=PAINT)
# Middle (east, north) of each plate and the degrees its foot swings east of south, read from the aerial photograph of June 2025.
# Names and dates stand as they were cast; the epitaphs below them are only hinted at.
GRAVES = ((3389.50, -11067.50, 1.5, "MINNIE MAE PRESLEY", "JUNE 17, 1890", "MAY 8, 1980"), (3390.94, -11067.53, 1.5, "ELVIS AARON PRESLEY", "JANUARY 8, 1935", "AUGUST 16, 1977"),
          (3392.56, -11067.19, 26.8, "VERNON ELVIS PRESLEY", "APRIL 10, 1916", "JUNE 26, 1979"), (3393.79, -11066.25, 40.4, "GLADYS LOVE PRESLEY", "APRIL 25, 1912", "AUGUST 14, 1958"))
# His daughter and her son lie across the pool. The photograph shows two pale stones, no more; what is written on them is left out.
LEDGERS = ((3389.32, -11058.72, 4.4, 0.98), (3390.93, -11058.72, 6.5, 1.12))


def fountain(S, c, y):
    """Blue basin level with the paving, six jets, a fence of cast iron and four bowls on stands."""
    b, d, lace = S.main, S.fine, Lace()
    rim = shapely.Point(c).buffer(2.66, quad_segs=7).difference(shapely.Point(c).buffer(2.42, quad_segs=7))
    flatten(b, rim, lambda q: up_all(q, y), UP, color=(186, 178, 164), mat=CONCRETE)
    lid(b, arc(c, 2.42, 0, 360, 28)[:-1], y - 0.08, color=(58, 150, 182), mat=POOL)
    turned(b, c, [(2.42, y - 0.12), (2.42, y)], 28, inside=True, color=(56, 128, 150))
    for k in range(6):
        q = c + (1.35 * np.array([np.cos(1.257 * k), np.sin(1.257 * k)]) if k < 5 else 0)
        spray(S.close, q, y - 0.08, 0.62 if k < 5 else 1.0, k, 10 if k < 5 else 16)
    lace.fence(d, S.close, arc(c, 2.86, 0, 360, 27), y)
    for a in (9.7, 100.7, 183.7, 268.0):
        p = arc(c, 2.88, a, a, 1)[0]
        lace.stand(d, S.close, p, y, a)
        turned(d, p, [(0.17, y + 0.89), (0.16, y + 0.94), (0.08, y + 0.98), (0.1, y + 1.04), (0.25, y + 1.1), (0.33, y + 1.22), (0.35, y + 1.34), (0.31, y + 1.36), (0.0, y + 1.3)], 14, **IRON)
    # The same fence keeps visitors off the lawn with the graves.
    m = np.array(S.local([(3391.07, -11063.94)])[0])
    line = shapely.LineString([arc(c, 3.0, 206, 206, 1)[0], *S.local([(3387.85, -11065.9), (3387.0, -11067.15)]), *arc(m, 5.38, 228, 335, 16), *S.local([(3395.4, -11064.85)]), arc(c, 3.0, 344, 344, 1)[0]])
    n = int(round(line.length / 0.66))
    lace.fence(d, S.close, [line.interpolate(k / n, normalized=True).coords[0] for k in range(n + 1)], y - 0.05)


def graves(S, c, y):
    """Four plates of bronze on granite with their feet to the pergola, the flame at the head of the second, two pale stones across the pool."""
    b, d, near = S.main, S.fine, S.close
    granite = dict(color=(178, 173, 168), mat=STONE, grain=0.3)
    r = np.random.default_rng(1977)
    for e, n, a, name, born, died in GRAVES:
        p = np.array(S.local([(e, n)])[0])
        t = np.radians(a)
        right, head = np.array([np.cos(t), np.sin(t)]), np.array([-np.sin(t), np.cos(t)])
        prism(b, box_at(p, 1.08, a, 2.26), y - 0.03, y + 0.19, color=(150, 146, 142), mat=STONE, grain=0.5, top=False)
        flatten(b, shapely.Polygon(box_at(p, 1.08, a, 2.26)), lambda q: up_all(q, y + 0.19), UP, **granite)
        prism(b, box_at(p, 0.84, a, 1.96), y + 0.19, y + 0.225, color=(46, 37, 32), mat=METAL)
        T = y + 0.228
        frame = shapely.Polygon(box_at(p, 0.81, a, 1.93)).difference(shapely.Polygon(box_at(p, 0.70, a, 1.82)))
        flatten(d, frame, lambda q: up_all(q, T - 0.002), UP, color=(74, 56, 40), mat=PAINT)
        lay = lambda shape, **look: flatten(near, shapely.transform(shape, lambda q: p + right * q[:, :1] + head * q[:, 1:]), lambda q: up_all(q, T), UP, **(GOLD | look))
        # Rows as they stand in a photograph taken from the feet: it gives the width of each line and how tall its narrow letters are.
        rows = [(word, 0.745 - 0.145 * k, 0.072 * len(word), 0.105) for k, word in enumerate(name.split())] + [(born, 0.30, 0.033 * len(born), 0.06), (died, 0.225, 0.033 * len(died), 0.06)]
        if "AARON" in name:
            rows += [("SON OF", 0.178, 0.10, 0.02), ("VERNON ELVIS PRESLEY", 0.120, 0.53, 0.042), ("AND", 0.090, 0.05, 0.018), ("GLADYS LOVE PRESLEY", 0.035, 0.53, 0.042), ("FATHER OF", 0.005, 0.14, 0.02), ("LISA MARIE PRESLEY", -0.052, 0.49, 0.042)]
        for text, v, width, cap in rows:
            shapes, w = lettering(text, "cinzel", 700, cap, 0.06, 2)
            for g in shapes:
                lay(shapely.affinity.affine_transform(g, (width / w, 0, 0, 1, -width / 2, v)))
        lay(shapely.union_all([shapely.box(-0.006, 0.86, 0.006, 0.925), shapely.box(-0.026, 0.895, 0.026, 0.907)]))
        # The epitaph is somebody's text: strokes stand for its words.
        words, x, v = [], -0.31, -0.13 if "AARON" in name else 0.13
        while v > -0.74:
            end = r.uniform(0.12, 0.31)
            while x < end:
                long = r.uniform(0.022, 0.085)
                words.append(shapely.box(x, v, min(x + long, 0.315), v + 0.009))
                x += long + 0.013
            x, v = -0.31, v - 0.042
        lay(shapely.MultiPolygon(words), color=(112, 90, 58))
        # Leaves in relief along the edge.
        rim = shapely.box(-0.378, -0.938, 0.378, 0.938).exterior
        s = np.arange(0, rim.length, 0.03)
        q, ahead = (shapely.get_coordinates(rim.interpolate(k % rim.length)) for k in (s, s + 0.02))
        ahead = (ahead - q) / np.maximum(np.linalg.norm(ahead - q, axis=1, keepdims=True), 1e-9)
        away = np.stack([-ahead[:, 1], ahead[:, 0]], 1) * np.where(np.arange(len(q)) % 2, 1, -1)[:, None]
        lay(shapely.MultiPolygon([shapely.Polygon([m, m + t * 0.015 + n * 0.003, m + t * 0.022 + n * 0.019, m + t * 0.005 + n * 0.014]) for m, t, n in zip(q, ahead, away)]))
    for e, n, a, w in LEDGERS:
        p = S.local([(e, n)])[0]
        for more, h0, h1 in ((0.0, -0.03, 0.15), (-0.14, 0.15, 0.2)):
            prism(b, box_at(p, w + more, a, 2.75 + more), y + h0, y + h1, color=(196, 195, 192), mat=STONE, grain=0.3)
    # The lantern with the flame, on a granite block at his head.
    p = np.array(S.local([(3390.86, -11066.18)])[0])
    prism(b, box_at(p, 0.52, 1.5, 0.3), y - 0.03, y + 0.42, **granite)
    prism(d, box_at(p + (0, -0.155), 0.4, 1.5, 0.02), y + 0.12, y + 0.36, color=(58, 44, 34), mat=METAL)
    near.text("TO ELVIS IN MEMORIAM", up(p + (0.0, -0.168), y + 0.31), (1, 0, 0), (0, 1, 0), 0.02, "cinzel", 700, depth=0.0, curve=2, **GOLD)
    brass = dict(color=(120, 104, 78), mat=METAL)
    for h0, h1, w in ((0.42, 0.46, 0.17), (0.86, 0.9, 0.17), (0.9, 0.95, 0.1)):
        prism(d, arc(p, w, 0, 360, 6)[:-1], y + h0, y + h1, bottom=True, **brass)
    for q in arc(p, 0.155, 0, 360, 6)[:-1]:
        d.beam(up(q, y + 0.46), up(q, y + 0.86), 0.012, 0.012, up=(1, 0, 0), **brass)
    turned(d, p, [(0.05, y + 0.46), (0.05, y + 0.53), (0.0, y + 0.53)], 8, **brass)
    for heading, h, w, tone, light in ((-60, 0.215, 0.030, (255, 150, 52), 1.3), (70, 0.15, 0.021, (255, 172, 74), 1.5), (190, 0.10, 0.018, (255, 206, 128), 2.0)):  # tongues that lean and taper
        at = stand(p, y + 0.528, heading, 1.0)
        loft(d, at, [(h * u, w * r, w * r * 0.85, 0.028 * np.sin(4.2 * u) * u + 0.006, 0.0) for u, r in ((0.0, 0.42), (0.1, 0.82), (0.22, 1.0), (0.36, 0.92), (0.5, 0.7), (0.64, 0.46), (0.78, 0.26), (0.9, 0.11), (1.0, 0.01))],
             12, color=tone, mat=LAMP, light=light, prog=ALWAYS_)
    # Flowers lie there on every day of the year.
    red, white, pink, violet, gold = (156, 20, 28), (224, 222, 212), (206, 112, 134), (120, 84, 160), (206, 158, 44)
    for k, (e, n, tone, size) in enumerate(((3390.25, -11067.0, red, 0.17), (3390.2, -11067.55, red, 0.15), (3390.3, -11068.15, white, 0.16), (3391.68, -11067.1, red, 0.17), (3391.72, -11067.75, white, 0.16), (3390.75, -11068.85, pink, 0.16),
                                            (3391.2, -11068.9, gold, 0.14), (3388.8, -11068.2, violet, 0.15), (3389.7, -11068.85, pink, 0.14), (3390.45, -11066.25, red, 0.13), (3391.3, -11066.25, red, 0.13), (3392.0, -11066.2, white, 0.13),
                                            (3393.4, -11068.5, red, 0.14), (3393.0, -11065.5, pink, 0.13), (3394.9, -11067.1, white, 0.14), (3390.12, -11058.1, white, 0.15), (3390.12, -11059.3, violet, 0.14), (3388.95, -11060.35, red, 0.14),
                                            (3391.0, -11060.35, white, 0.15), (3391.85, -11058.9, pink, 0.13))):
        bouquet(near, S.local([(e, n)])[0], y - 0.02, tone, size, k + 1)
    for e, n, turn, tone in ((3388.35, -11066.6, 200, red), (3388.55, -11067.75, 170, white)):  # wreaths on wire stands
        q = np.array(S.local([(e, n)])[0])
        a = np.radians(turn)
        out, side = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)])
        o = np.array(up(q, y + 0.86))
        ring = [o + side * 0.24 * np.cos(s) + (UP * 0.97 - out * 0.24) * 0.24 * np.sin(s) for s in np.linspace(0, 2 * np.pi, 15)]
        d.tube(ring, 0.07, sides=6, caps=False, color=(54, 72, 42), mat=PLANTING)
        for s in range(0, 14, 2):
            v = ring[s] + out * 0.05
            bouquet(near, (v[0], -v[2]), v[1] - 0.05, tone, 0.075, s + 40, 9)
        for v in (side * 0.2, side * -0.2, out * -0.4):
            d.tube([o + UP * 0.2 - out * 0.06, np.array(up(q, y)) + v], 0.007, sides=3, color=(52, 60, 50), mat=PAINT)


def box_at(p, w, turn, long=None):
    a = np.radians(turn)
    t, n = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    w, h = w / 2, (long or w) / 2
    return [tuple(np.asarray(p) + t * x + n * y) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]


# The curved wall: from angle, to angle, its top above the garden's paving, read from the lidar of 2017. Photographs show four windows
# in its tallest part, which they place at these angles.
WALL = ((186, 213, 1.15), (213, 238, 1.85), (238, 312, 2.62), (312, 336, 2.1), (336, 352, 1.3))
WINDOWS = (254.1, 270.5, 287.1, 303.7)


def pergola(S, m, y):
    b, d = S.main, S.fine
    # Raised walk behind the graves.
    walk = y + 0.25
    g = shapely.Polygon([*arc(m, 8.52, 184, 354, 28), *arc(m, 5.65, 354, 184, 22)])
    flatten(b, g, lambda q: up_all(q, walk), UP, **CONCRETE_)
    edge(b, g, sunk(S, walk, y - 0.03), 0, 1, **CONCRETE_)
    col = Stamp(lambda q: column(q, 2.15, 0.125, "ionic", 10, look=WHITE, crown=dict(color=(52, 42, 38), mat=PAINT)))
    for r in (5.97, 6.83):
        for a in np.linspace(190, 352, 10):
            p = arc(m, r, a, a, 1)[0]
            t = np.radians(a)
            col.put(b, [up(p, walk)], np.array([-np.sin(t), 0, -np.cos(t)]), np.array([np.cos(t), 0, -np.sin(t)]))
        beam = shapely.Polygon([*arc(m, r + 0.13, 186, 356, 26), *arc(m, r - 0.13, 356, 186, 26)])
        flatten(b, beam, lambda q: up_all(q, y + 2.62), UP, **WHITE)
        flatten(b, beam, lambda q: up_all(q, y + 2.4), -UP, turn=True, ao=0.6, **WHITE)
        edge(b, beam, lambda q, o: up_all(q, o), y + 2.4, y + 2.62, **WHITE)
    for a in np.linspace(187, 355, 43):
        p, q = arc(m, 5.74, a, a, 1)[0], arc(m, 7.06, a, a, 1)[0]
        b.beam(up(p, y + 2.69), up(q, y + 2.69), 0.07, 0.15, caps=True, **WHITE)
    # Wall of rough tan brick that steps up to its tallest part, with four arched windows of coloured glass.
    blue, warm = ((36, 66, 140), (44, 104, 150), (52, 132, 150), (40, 60, 110)), ((180, 140, 56), (64, 118, 70), (150, 72, 52), (52, 110, 120))
    cap = dict(color=(150, 136, 112), mat=STONE)
    for a0, a1, top in WALL:
        cuts = {a0, a1, *(w + s for w in WINDOWS for s in (-4.1, 4.1) if a0 < w < a1)}
        cuts = sorted(cuts)
        cuts = [a for p, q in zip(cuts, cuts[1:]) for a in np.linspace(p, q, max(1, int(np.ceil((q - p) / 9))) + 1)[:-1]] + [cuts[-1]]
        for p, q in zip(cuts, cuts[1:]):
            window = next((w for w in WINDOWS if p < w < q), None)
            inner = S.face(arc(m, 8.5, q, q, 1)[0], arc(m, 8.5, p, p, 1)[0], y)
            outer = S.face(arc(m, 8.85, p, p, 1)[0], arc(m, 8.85, q, q, 1)[0], y)
            for f, low in ((inner, -0.1), (outer, -1.3)):
                hole = arched_(f.L / 2, 0.85, 0.9, 1.9) if window else None
                f.cut(shapely.box(0, low, f.L, top), [hole] if window else [], 0.17, **TAN)
                if window:
                    f.sheet(hole, -0.17, color=(46, 46, 48))
                    for k in range(24):  # leaded squares; the photographs show blue above, warmer and greener tones below
                        s, z = f.L / 2 - 0.42 + 0.21 * (k % 4), 0.92 + 0.235 * (k // 4)
                        pane = shapely.box(s + 0.012, z + 0.012, s + 0.198, z + 0.223).intersection(hole.buffer(-0.02))
                        if not pane.is_empty:
                            f.sheet(pane, -0.15, fine=True, color=(blue if k > 11 or k % 5 == 0 else warm)[(k * 7 + k // 4) % 4], mat=PAINT)
        for a, turn in ((a0, 1), (a1, -1)):  # what shows of its ends above the lower neighbour
            ends = [arc(m, r, a, a, 1)[0] for r in (8.5, 8.85)][::turn]
            S.face(*ends, y).wall(0, 0.35, -1.0, top, 0.0, **TAN)
        n = max(2, int((a1 - a0) / 6))
        prism(b, [*arc(m, 8.9, a0, a1, n), *arc(m, 8.45, a1, a0, n)], y + top, y + top + 0.07, **cap)
    p = arc(m, 8.67, 184.5, 184.5, 1)[0]
    prism(b, box_at(p, 0.56, 184.5), y - 0.3, y + 1.15, **TAN)
    prism(b, box_at(p, 0.7, 184.5), y + 1.15, y + 1.24, **BLACK)
    rail(d, arc(m, 8.67, 214.5, 236.5, 4), y + 1.92, 0.55, 0.11, 0.016, 1.2, 0.03, (0.06, 0.5, 1.0), **IRON)
    for a in (196, 205):  # clipped balls behind the low end
        q = arc(m, 9.5, a, a, 1)[0]
        ball(b, q, y + 1.0, 0.45, 9, 6, color=(52, 72, 36), mat=PLANTING, mark=LEAFY)
        post(b, q, y - 0.9, y + 0.7, 0.04, 5, color=(70, 56, 44), mat=MATTE)
    # A white Christ with open arms between the windows and a larger figure beside the east end.
    for a, r, h, low, arms in ((278.8, 7.95, 1.3, 0.65, "wide"), (357.0, 6.7, 1.7, 0.35, "down")):
        p = arc(m, r, a, a, 1)[0]
        prism(b, box_at(p, 0.42, a), walk if r > 7 else y, walk + low, **MARBLE)
        robed(d, p, walk + low, h, a + 180, arms, **MARBLE)


def arched_(s, w, h0, spring):
    return shapely.Polygon([(s - w / 2, h0), (s + w / 2, h0), *arc((s, spring), w / 2, 0, 180, 8)])


def racquetball(S):
    b, d = S.main, S.fine
    S.on(Z + 2.4)
    dry = dict(color=(178, 170, 152), mat=MATTE)
    R = S.frame(3421.8, -11041.2, -0.5)
    ring = R.rect(0, 0, 20.8, 9.8)
    base = Z + 2.6
    top = 7.3
    for i, f in enumerate(S.faces(ring, base)):
        f.wall(0, f.L, -4.0, top, 0.0, **dry)
        f.run([(0, 0), (0.06, 0), (0.06, 0.25), (0, 0.25)], top - 0.25, **(dry | dict(color=(120, 104, 84))))
        if i == 0:
            f.pane(1.2, 3.2, 0.05, 2.35, 0.03, (2, 1), bar=0.08, frame=(60, 48, 40), glass=(26, 28, 30), use=CIVIC, level=0.015, cool=0.0)
            for s in (6.0, 8.6, 15.5):
                f.pane(s, s + 1.2, 3.7, 5.0, 0.03, (2, 1), **SASH)
            f.awning(9.0, 13.6, 2.7, 1.5, 0.5, (140, 40, 36), 0.25)
        if i == 2:
            for s in (4.0, 9.0):
                f.pane(s, s + 1.2, 3.7, 5.0, 0.03, (2, 1), **SASH)
    deck(b, ring, base + 6.45, base + top, 0.3, dict(color=(190, 184, 174)), dry, dict(color=(130, 116, 96), mat=PAINT))
    for u, v, w, h, t in ((6.0, 6.4, 1.5, 1.6, 1.0), (10.9, 4.6, 3.0, 2.7, 0.9), (6.0, 2.2, 2.5, 3.1, 0.8)):
        prism(b, R.rect(u, v, u + w, v + h), base + 6.45, base + 6.45 + t, color=(150, 150, 146), mat=PAINT)
    # Covered way from the walk to its door.
    W = S.frame(3403.6, -11039.9, 0.4)
    y = Z + 6.0
    prism(b, W.rect(0, 0, 15.4, 1.9), y - 0.22, y, bottom=True, **(WHITE | dict(color=(204, 202, 196))))
    for u in np.linspace(0.3, 15.1, 6):
        for v in (0.12, 1.78):
            post(b, W(u, v), Z + 2.6, y - 0.2, 0.05, 6, **WHITE)
    S.place("graceland-racquetball", "Racquetball building", "Elvis Presley had this court with a lounge and dressing rooms built in 1975. Later it showed the awards given to him.", ring, Z - 1.0, base + top)


def yard(S):
    """Carport neighbours, office, trailers, walks, the pump house and the white fences."""
    b, d = S.main, S.fine
    S.on(Z + 5.2)
    white = dict(color=(198, 196, 190), mat=PAINT)
    base = Z + 5.3
    O = S.frame(3417.0, -10971.6, SIDE)
    for rect_ in (O.rect(8.2, 0.55, 26.9, 8.55), O.rect(0.9, 0.3, 8.2, 8.5), O.rect(2.1, -7.3, 8.2, 0.55)):
        for f in S.faces(rect_, base):
            f.wall(0, f.L, -1.4, 34.55 - base, 0.0, **STUCCO)
            for s in f.row(3.4, 0.6, f.L - 0.6):
                f.pane(s - 0.55, s + 0.55, 0.9, 2.1, 0.02, (2, 2), **SASH)
    ridge_roof(b, lambda u, w: O(u, 4.6 + w), 4.6, 27.2, 4.4, 34.5, 35.6, white)
    ridge_roof(b, lambda u, w: O(4.6 - w, u), 0.0, 8.85, 3.9, 34.58, 35.58, white)
    ridge_roof(b, lambda u, w: O(5.15 - w, u), -7.6, 0.3, 3.3, 34.6, 35.5, white)
    ring = O.rect(10.3, -8.0, 29.7, -3.7)
    for f in S.faces(ring, base - 0.4):
        f.wall(0, f.L, -1.4, 34.5 - base + 0.4, 0.0, color=(170, 164, 150), mat=PAINT)
        for s in f.row(3.6, 0.6, f.L - 0.6):
            f.pane(s - 0.55, s + 0.55, 0.95, 2.1, 0.02, (2, 2), **SASH)
    ridge_roof(b, lambda u, w: O(u, -5.55 + w), 10.0, 30.0, 2.65, 34.45, 35.32, dict(color=(86, 88, 92), mat=WOOD))
    S.clear(O.rect(1.1, -7.3, 26.9, 8.55))
    S.clear(ring)
    # Low house with a grey hipped roof east of the garden: pumps.
    H = S.frame(3403.5, -11058.7, -4.0)
    g = float(S.ground(H(0, 0)))
    for f in S.faces(H.rect(-1.75, -1.3, 1.75, 1.3), g):
        f.wall(0, f.L, -0.6, 1.8, 0.0, **WHITE)
        f.pane(f.L / 2 - 0.45, f.L / 2 + 0.45, 0.5, 1.6, 0.02, (1, 6), frame=(190, 188, 180), glass=(120, 120, 116), use=HOUSE, level=0.0, blinds=1.0)
    pitched(b, H, -1.75, 1.75, -1.3, 1.3, g + 1.8, g + 2.45, ends=0.3, eaves=0.3, thick=0.08, roof=dict(color=(98, 98, 98), mat=WOOD), trim=WHITE, hip=(1.0, 1.0))
    # Covered way from the back porch and the walks beyond.
    y = lambda q: GROUND.many(np.asarray(q) + S.origin)
    way = S.local([(3391.4, -10992.6), (3392.4, -11001.6), (3393.2, -11003.7), (3395.7, -11006.6)])
    l, r = offset(way, 0.88), offset(way, -0.88)
    top = Z + 7.55
    roof = shapely.Polygon([*map(tuple, l), *map(tuple, r[::-1])]).buffer(0)
    flatten(b, roof, lambda q: up_all(q, top), UP, color=(204, 202, 196), mat=PAINT)
    flatten(b, roof, lambda q: up_all(q, top - 0.16), -UP, turn=True, ao=0.6, **WHITE)
    edge(b, roof, lambda q, o: up_all(q, o), top - 0.2, top, **WHITE)
    for side in (offset(way, 0.78), offset(way, -0.78)):
        for p in shapely.get_coordinates(shapely.line_interpolate_point(shapely.LineString(side), np.linspace(0.02, 0.98, 6), normalized=True)):
            d.beam(up(p, Z + 4.6), up(p, top - 0.16), 0.06, 0.06, up=(1, 0, 0), **IRON)
    path = dict(color=(172, 160, 138), mat=CONCRETE)
    for line, w in ((way, 1.7), ([(3394.6, -11006.4), (3399.6, -11009.6)], 1.5), ([(3399.4, -11015.0), (3400.4, -11026.6), (3401.8, -11039.0), (3402.6, -11046.0), (3403.2, -11051.4), (3401.6, -11055.2), (3399.6, -11057.6), (3398.6, -11060.2)], 1.4),
                    ([(3399.8, -11009.6), (3404.4, -11005.4), (3409.7, -10997.2), (3411.9, -10989.5), (3412.1, -10980.4), (3411.3, -10972.6)], 1.4), ([(3412.0, -10980.2), (3424.4, -10979.6)], 1.2), ([(3402.0, -11041.4), (3433.0, -11042.6)], 1.2)):
        q = line if line is way else S.local(line)
        q = smooth(q, 1.2) if len(q) > 2 else q
        S.keep(shapely.LineString(q).buffer(w / 2, cap_style="flat"))
        ribbon(b, q, w, y, 0.05, **path)
    drawn = lambda q: y(q) + 0.05
    for line in ([(3419.4, -10980.5), (3419.0, -11000.0), (3418.2, -11030.6)], [(3417.7, -11042.4), (3417.0, -11074.9)], [(3417.0, -11074.9), (3370.5, -11075.1), (3365.5, -11039.9), (3340.0, -11041.4), (3307.0, -11043.6), (3259.0, -11046.8), (3204.6, -11050.4)],
                 [(3418.6, -11021.7), (3444.0, -11025.8), (3486.0, -11033.0)], [(3427.0, -11066.5), (3447.0, -11066.9), (3492.0, -11066.5)]):
        fence(b, S.local(line), drawn)


def build(S):
    S.keep(S.local([(3371.0, -11079.0), (3401.0, -11079.0), (3401.0, -10958.0), (3371.0, -10958.0)]))  # all mown between house, pool and garden wall
    trophy(S)
    pool(S)
    meditation(S)
    racquetball(S)
    yard(S)
