"""Behind the house at Graceland: trophy building, pool, Meditation Garden, racquetball building, yard and paddock fences.

Plans and heights come from the lidar of 2017 and the aerial photograph of June 2025, fronts and ornament from photographs.
The sides that no photograph shows are plain and reconstructed.
"""
from .graceland import DARK, IRON, SASH, SIDE, STUCCO, WHITE, grille
from .kit import *  # noqa: F403

Z = 26.728  # the lidar heights below were read above this level
SLATE = dict(color=(66, 72, 82), mat=WOOD)
RED = dict(color=(98, 57, 47), mat=BRICK)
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
    ring = S.local([(3380.2, -11036.4), (3393.8, -11036.4), (3395.6, -11043.0), (3394.4, -11046.4), (3392.6, -11050.2), (3391.0, -11053.6), (3390.4, -11055.2), (3382.6, -11054.4), (3379.6, -11050.0), (3379.0, -11042.0)])
    patio = shapely.Polygon(ring)
    flags(b, patio.difference(coping), y, 57, (0.3, 1.3), 17.0)
    flatten(b, coping.difference(water), lambda q: up_all(q, y + 0.05), UP, color=(190, 180, 160), mat=CONCRETE)
    edge(b, water, lambda q, o: up_all(q, o), y + 0.05, y - 0.32, color=(196, 206, 200), mat=MATTE)
    edge(b, coping, lambda q, o: up_all(q, o), y - 0.1, y + 0.05, color=(180, 170, 150))
    lid(b, water, y - 0.16, color=(38, 118, 122), mat=POOL)
    # Diving board, iron furniture, urns with winter plants.
    o = np.array(S.local([(3391.9, -11049.9)])[0])
    away = np.array(S.local([(3388.2, -11045.9)])[0]) - o
    away /= np.hypot(*away)
    f = Face(b, d, o, o + away * 3.0, y)
    f.blocks([(0.0, 3.0, 0.42, 0.47)], 0.24, -0.24, **WHITE)
    for s in (0.2, 1.2):
        f.blocks([(s, s + 0.05, 0, 0.42)], 0.2, -0.2, **WHITE)
    rim = S.local([(3380.2, -11036.4), (3379.0, -11042.0), (3379.6, -11050.0), (3382.6, -11054.4)])
    rail(d, [rim[0], rim[1], rim[2], rim[3]], y, 0.95, 0.15, 0.016, 2.2, 0.045, (0.08, 0.98), **IRON)
    rail(d, S.local([(3391.0, -11053.6), (3392.6, -11050.2), (3394.4, -11046.4), (3395.6, -11043.0), (3394.8, -11039.6)]), y, 0.95, 0.15, 0.016, 2.2, 0.045, (0.08, 0.98), **IRON)
    for e, n in ((3381.6, -11038.2), (3392.6, -11039.2), (3393.4, -11044.0), (3382.2, -11051.4), (3389.6, -11052.6)):
        urn(b, S.local([(e, n)])[0], y, 0.62, 10, (58, 78, 48), color=(44, 38, 36), mat=MATTE)
    for e, n, a in ((3381.0, -11044.0, 80), (3381.2, -11047.4, 95), (3392.2, -11041.9, -100)):
        g = Face(b, d, *seat(S.local([(e, n)])[0], a, 1.3), y)
        bench(g, 1.3)
    walls_ = S.local([(3385.7, -11037.2), (3392.5, -11036.4)])
    f = S.face(walls_[0], walls_[1], y)
    f.blocks([(0, f.L, -0.4, 0.55)], 0.0, -0.35, **RED)
    f.blocks([(-0.03, f.L + 0.03, 0.55, 0.62)], 0.04, -0.39, color=(170, 160, 142), mat=STONE)


def up_all(q, y):
    q = np.asarray(q, float)
    return np.stack([q[:, 0], np.full(len(q), float(y)), -q[:, 1]], 1)


def seat(p, heading, w):
    """Ends of a bench at p that looks toward `heading` degrees counter-clockwise from east."""
    a = np.radians(heading)
    t = np.array([-np.sin(a), np.cos(a)]) * w / 2
    return np.asarray(p) - t, np.asarray(p) + t


def bench(g, w, cushion=(202, 200, 186)):
    g.blocks([(0, w, 0.38, 0.44)], 0.28, -0.28, fine=True, color=cushion)
    g.blocks([(0, w, 0.44, 0.86)], -0.2, -0.27, fine=True, color=cushion)
    g.blocks([(s, s + 0.04, 0, 0.62) for s in (0.0, w - 0.04)], 0.28, -0.28, fine=True, faces="flrt", **WHITE)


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
    figure(S.fine, f.plan(c, 0.14), y + 1.18, 1.35, heading, "wide", **MARBLE)
    for s, t in ((0.5, 25), (w - 0.5, -25)):
        q = f.plan(s, 0.05)
        turned(S.fine, q, [(0.24, y + 0.5), (0.22, y + 0.72), (0.12, y + 1.05), (0.05, y + 1.16)], 8, ry=0.9, **MARBLE)
        ball(S.fine, q, y + 1.24, 0.085, 7, 5, **MARBLE)
        g = f.sub(s - 0.18, s + 0.18, -0.1)
        for k in (0.04, 0.32):
            wing = shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(k, 1.05).buffer(0.1, quad_segs=3), 0.8, 3.6), 10 if k < 0.2 else -10)
            g.sheet(wing, 0.0, -0.05, fine=True, **MARBLE)


def meditation(S):
    """Round pool with jets, the graves, the white pergola and the stepped wall behind."""
    b, d = S.main, S.fine
    y = Z + 2.92
    S.on(y - 0.1)
    c = np.array(S.local([(3390.6, -11062.9)])[0])
    m = np.array(S.local([(3391.07, -11063.94)])[0])  # middle of the pergola's circle, fitted to the survey
    path = shapely.Point(c).buffer(8.6, quad_segs=12).union(shapely.Point(m).buffer(6.6, quad_segs=12)).union(shapely.Polygon(S.local([(3380.4, -11056.4), (3391.4, -11054.6), (3394.2, -11056.6), (3390.0, -11062.0)])))
    lawn = shapely.Polygon([*arc(c, 3.35, 205, 338, 10), *arc(m, 4.6, 338, 197, 14)]).buffer(0)
    beds = [shapely.Polygon(smooth(S.local(r), 0.4, True)) for r in ([(3383.0, -11058.4), (3386.6, -11057.4), (3387.0, -11059.4), (3385.2, -11060.6)], [(3383.6, -11061.8), (3386.0, -11061.4), (3385.2, -11064.0), (3383.9, -11064.4)],
                                                                [(3395.0, -11058.6), (3397.6, -11060.4), (3397.4, -11062.0), (3395.0, -11061.4)])]
    pit = shapely.Point(c).buffer(2.5, quad_segs=8)
    paving = path.difference(shapely.union_all([lawn, pit, *beds]))
    flatten(b, paving, lambda q: up_all(q, y), UP, color=(168, 150, 124), mat=CONCRETE, grain=1.6)
    edge(b, path, lambda q, o: up_all(q, o), y - 0.7, y, **CONCRETE_)
    flatten(b, lawn, lambda q: up_all(q, y + 0.05), UP, color=(70, 92, 40), mat=TURF)
    for g in beds:
        flatten(b, g, lambda q: up_all(q, y + 0.22), UP, color=(52, 74, 40), mat=PLANTING)
        edge(b, g, lambda q, o: up_all(q, o), y, y + 0.22, color=(150, 140, 124), mat=STONE)
    # Fountain: blue basin, one tall jet and rings of small ones, iron fence with bowls on posts.
    lit = dict(light=0.006, prog=WITH_LAMPS)
    turned(b, c, [(2.5, y - 0.35), (2.5, y + 0.12), (2.82, y + 0.12), (2.82, y - 0.1)][::-1], 28, color=(186, 178, 164), mat=CONCRETE, soft=False)
    lid(b, arc(c, 2.5, 0, 360, 28)[:-1], y - 0.1, color=(24, 104, 150), mat=POOL)
    turned(b, c, [(2.5, y - 0.1), (2.5, y + 0.1)], 28, inside=True, color=(60, 140, 186), **lit)
    spray = dict(color=(214, 228, 236), mat=GLASS, light=0.003, prog=WITH_LAMPS)
    for r, n, h in ((0.0, 1, 1.5), (0.9, 6, 0.8), (1.75, 10, 0.45)):
        for k in range(n):
            q = c + r * np.array([np.cos(2 * np.pi * k / n), np.sin(2 * np.pi * k / n)])
            turned(d, q, [(0.05, y - 0.1), (0.035, y - 0.1 + h * 0.8), (0.09, y - 0.1 + h * 0.93), (0.02, y - 0.1 + h)], 6, **spray)
    fence_ = arc(c, 3.05, 0, 360, 16)
    rail(d, fence_, y, 0.78, 0.13, 0.016, 5, 0.05, (0.1, 0.98), **IRON)
    for i in range(16):
        g = Face(b, d, fence_[i], fence_[i + 1], y)
        q = shapely.affinity.scale(shapely.Point(g.L / 2, 0.42).buffer(0.2, quad_segs=4), 0.8, 1.25)
        g.sheet(q.difference(q.buffer(-0.03)).union(shapely.Point(g.L / 2, 0.42).buffer(0.07, quad_segs=3)), 0.012, -0.012, fine=True, **IRON)
    for a in (35, 85, 138, 215, 325):
        p = arc(c, 3.05, a, a + 1, 1)[0]
        prism(d, box_at(p, 0.32, a), y, y + 0.95, **IRON)
        turned(d, p, [(0.1, y + 0.95), (0.12, y + 1.1), (0.34, y + 1.42), (0.3, y + 1.42), (0.0, y + 1.3)], 10, **IRON)
    # Four bronze plates on granite between lawn and pool; the flame at the head of the second.
    for a, w in ((212, 1.0), (240, 1.18), (268, 1.0), (296, 1.0)):
        p = c + 4.85 * np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
        for grow_, h, look in ((0.0, 0.16, dict(color=(128, 124, 118), mat=STONE, grain=0.3)), (-0.11, 0.2, dict(color=(44, 34, 28), mat=METAL))):
            prism(b, box_at(p, w + 2 * grow_, a + 90, 2.3 + 2 * grow_), y, y + h, **look)
        for k in range(9):
            q = c + (4.1 + 0.17 * k) * np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
            d.box((q[0], y + 0.205, -q[1]), (w * (0.62 if k % 3 else 0.42), 0.012, 0.05), yaw=np.radians(a - 90), color=(150, 120, 70), mat=METAL)
    p = c + 3.42 * np.array([np.cos(np.radians(240)), np.sin(np.radians(240))])
    prism(b, box_at(p, 0.42, 240), y, y + 0.55, color=(120, 116, 110), mat=STONE)
    turned(d, p, [(0.17, y + 0.55), (0.17, y + 0.95), (0.2, y + 0.95), (0.0, y + 1.05)], 6, color=(150, 160, 160), mat=GLASS)
    turned(d, p, [(0.05, y + 0.6), (0.06, y + 0.68), (0.0, y + 0.84)], 6, color=(255, 170, 70), mat=LAMP, light=2.2, prog=ALWAYS_)
    pergola(S, m, y)
    statue(S, S.local([(3400.5, -11061.5)])[0], Z + 2.75, 180)
    ring = S.local([(3398.6, -11060.0), (3402.2, -11059.6), (3402.6, -11063.6), (3398.8, -11063.4)])
    flatten(b, shapely.Polygon(ring), lambda q: up_all(q, Z + 2.9), UP, **CONCRETE_)
    # White steps between patio and garden.
    f = S.face(*S.local([(3388.5, -11055.4), (3391.7, -11055.0)]), y)
    for k in range(4):
        f.blocks([(0.0, f.L, -0.5, 0.62 - 0.16 * k)], 0.4 + 0.42 * k, -0.6, color=(206, 202, 192), mat=STONE)
    for s in (-0.12, f.L + 0.12):
        f.blocks([(s - 0.12, s + 0.12, -0.4, 0.75)], 2.0, -0.6, **WHITE)
    S.place("graceland-garden", "Meditation Garden", "Built in 1964 and 1965. Elvis Presley, his parents and his grandmother have been buried here since 1977 to 1980; an eternal flame burns at the head of his grave.",
            [*arc(m, 9.0, 185, 360, 14), *S.local([(3401, -11058.5), (3391.0, -11055.0), (3382.0, -11056.4)])], Z + 2.4, Z + 5.8, clear=False)
    S.place("graceland-pool", "Pool and trophy building", "The kidney-shaped pool and its cut-stone patio date from 1957, the long building beside it was put up for a slot car track.",
            S.local([(3380.0, -11037.0), (3380.2, -11010.8), (3401.2, -11008.4), (3400.6, -11034.4), (3395.6, -11043.0), (3390.6, -11055.0), (3382.6, -11054.4)]), Z + 3.0, Z + 8.7, clear=False)


ALWAYS_ = 1  # program ALWAYS of mesh_format: a flame needs no electricity


def box_at(p, w, turn, long=None):
    a = np.radians(turn)
    t, n = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    w, h = w / 2, (long or w) / 2
    return [tuple(np.asarray(p) + t * x + n * y) for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))]


def pergola(S, m, y):
    b, d = S.main, S.fine
    # Raised walk behind the graves.
    g = shapely.Polygon([*arc(m, 8.45, 184, 358, 28), *arc(m, 5.65, 358, 184, 22)])
    flatten(b, g, lambda q: up_all(q, y + 0.38), UP, **CONCRETE_)
    edge(b, g, lambda q, o: up_all(q, o), y - 0.6, y + 0.38, **RED)
    col = Stamp(lambda q: column(q, 2.02, 0.12, "ionic", 10, look=WHITE))
    for r in (5.97, 6.83):
        for a in np.linspace(190, 352, 10):
            p = arc(m, r, a, a, 1)[0]
            t = np.radians(a)
            col.put(b, [up(p, y + 0.38)], np.array([-np.sin(t), 0, -np.cos(t)]), np.array([np.cos(t), 0, -np.sin(t)]))
        beam = shapely.Polygon([*arc(m, r + 0.13, 186, 356, 26), *arc(m, r - 0.13, 356, 186, 26)])
        flatten(b, beam, lambda q: up_all(q, y + 2.62), UP, **WHITE)
        flatten(b, beam, lambda q: up_all(q, y + 2.4), -UP, turn=True, ao=0.6, **WHITE)
        edge(b, beam, lambda q, o: up_all(q, o), y + 2.4, y + 2.62, **WHITE)
    for a in np.linspace(187, 355, 43):
        p, q = arc(m, 5.74, a, a, 1)[0], arc(m, 7.06, a, a, 1)[0]
        b.beam(up(p, y + 2.69), up(q, y + 2.69), 0.07, 0.15, caps=True, **WHITE)
    # Brick wall that steps up toward its middle, with four arched windows of coloured glass.
    A = np.linspace(190, 352, 15)
    steps = [0.95, 1.15, 1.4, 1.65, 1.9, 2.15, 2.15, 2.15, 2.15, 1.9, 1.65, 1.4, 1.15, 0.95]
    colors = ((150, 46, 40), (40, 70, 150), (178, 128, 40), (44, 110, 76))
    for i, h in enumerate(steps):
        p, q = arc(m, 8.5, A[i], A[i + 1], 1)
        inner = S.face(q, p, y + 0.38)
        outer = S.face(*[arc(m, 8.85, A[i + k], A[i + k], 1)[0] for k in (0, 1)], y + 0.38)
        window = i in (4, 6, 7, 9)
        L = inner.L
        for f in (inner, outer):
            hole = arched_(f.L / 2, 0.8, 0.45, h - 0.75) if window else None
            f.cut(shapely.box(0, -1.4, f.L, h), [hole] if window else [], 0.17, **RED)
            f.blocks([(0, f.L, h, h + 0.07)], 0.05, -0.2, color=(150, 140, 124), mat=STONE)
            if window:
                f.sheet(hole, -0.17, color=(60, 60, 58))
                for k in range(14):
                    a0 = k * 2.4 + i
                    s, z = f.L / 2 + 0.3 * np.cos(a0) * (k / 14), 0.45 + (h - 0.8) * (0.15 + 0.75 * ((k * 0.618) % 1))
                    pane = shapely.Point(s, z).buffer(0.13, quad_segs=2).intersection(hole)
                    f.sheet(pane, -0.15, fine=True, color=colors[(k + i) % 4], mat=GLASS, light=0.0024, prog=WITH_LAMPS)
        prism(b, [*arc(m, 8.47, A[i] - 0.9, A[i] + 0.9, 1), *arc(m, 8.9, A[i] + 0.9, A[i] - 0.9, 1)], y - 1.0, y + 0.38 + max(h, steps[max(i - 1, 0)]) + 0.14, **RED)
    for a in (200, 236, 306, 342):  # figures against the wall
        p = arc(m, 7.95, a, a, 1)[0]
        prism(b, box_at(p, 0.42, a), y + 0.38, y + 0.95, **MARBLE)
        figure(d, p, y + 0.95, 1.05, a + 180, "down", **MARBLE)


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
    # Covered way from the back porch and the brick walks beyond.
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
    brick = dict(color=(136, 88, 68), mat=BRICK)
    for line, w in ((way, 1.7), ([(3394.6, -11006.4), (3399.6, -11009.6)], 1.5), ([(3399.4, -11015.0), (3400.4, -11026.6), (3401.8, -11039.0), (3402.6, -11046.0), (3403.2, -11051.4), (3402.0, -11055.6), (3399.2, -11058.0)], 1.4),
                    ([(3399.8, -11009.6), (3404.4, -11005.4), (3409.7, -10997.2), (3411.9, -10989.5), (3412.1, -10980.4), (3411.3, -10972.6)], 1.4), ([(3412.0, -10980.2), (3424.4, -10979.6)], 1.2), ([(3402.0, -11041.4), (3433.0, -11042.6)], 1.2)):
        q = line if line is way else S.local(line)
        ribbon(b, smooth(q, 1.2) if len(q) > 2 else q, w, y, 0.16, **brick)
    drawn = lambda q: y(q) + 0.05
    for line in ([(3419.4, -10980.5), (3419.0, -11000.0), (3418.2, -11030.6)], [(3417.7, -11042.4), (3417.0, -11074.9)], [(3417.0, -11074.9), (3370.5, -11075.1), (3365.5, -11039.9), (3340.0, -11041.4), (3307.0, -11043.6), (3259.0, -11046.8), (3204.6, -11050.4)],
                 [(3418.6, -11021.7), (3444.0, -11025.8), (3486.0, -11033.0)], [(3427.0, -11066.5), (3447.0, -11066.9), (3492.0, -11066.5)]):
        fence(b, S.local(line), drawn)


def build(S):
    trophy(S)
    pool(S)
    meditation(S)
    racquetball(S)
    yard(S)
