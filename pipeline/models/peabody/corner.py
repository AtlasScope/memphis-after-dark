"""Main Street at Peabody Place: the corner house of 1913 beside the Majestic, and the trolley's station.

Corner house: walls, roof and parapets from the 2017 lidar; storeys and the rhythm of the windows on Main Street from the
aerial of June 2025, which shows that wall, and from a photograph taken at the crossing at night. The south front shows only
its two bays at the corner there and repeats them; the west wall is a guess. Station: vaults and their heights from the
lidar, posts, beams and colours from the photograph at dusk that also shows Gayoso House.
"""
from kit import *

BUFF, STONE_, RED = (150, 130, 106), (178, 168, 150), (120, 62, 50)
FRAME = (52, 60, 58)
TEAL = (28, 82, 82)
WIN = dict(mull=(0, 0), bar=0.07, frame=FRAME, glass=(36, 42, 46), blinds=0.45, recess=0.04, use=FLATS)


def fifty_front(S, f, n, arches, seed):
    """n bays; every bay has two wide windows on three storeys and four narrow ones on top. arches: which of the wide windows
    of the third floor are arched, counted from the left."""
    b, d = S.b, S.d
    w = f.n / n
    mid = [w * (k + 0.5) for k in range(n)]
    at = [m + e * w * 0.216 for m in mid for e in (-1, 1)]
    stone, brick, trim = dict(color=STONE_, mat=STONE), dict(color=BUFF, mat=BRICK), dict(color=(206, 198, 180), mat=STONE)
    pair = lambda h, y, s: dict(win=WIN | dict(bay=2.5, storey=h, w=2.46, h=h - 0.04, mull=(1.25, y), seed=seed + s), color=FRAME)
    f.cut([box(s - 1.25, 8.1, s + 1.25, 11.475) for s in at], 7.9, 12.0, depth=0.35, behind=pair(3.375, 2.3, 0.0), **stone)
    f.cut([arched(s, 2.5, 12.45, 16.2, steps=8) if k in arches else box(s - 1.25, 12.45, s + 1.25, 15.45) for k, s in enumerate(at)], 12.0, 17.2,
          depth=0.35, behind=pair(3.75, 1.9, 0.1), **brick)
    f.cut([box(s - 1.2, 17.9, s + 1.2, 20.275) for s in at], 17.2, 20.7, depth=0.3, behind=pair(2.375, 1.2, 0.2), **brick)
    small = dict(win=WIN | dict(bay=0.96875, storey=1.96875, w=0.94, h=1.94, mull=(0, 1.0), seed=seed + 0.3), color=FRAME)
    f.cut([box(m + o - 0.48, 21.45, m + o + 0.48, 23.4) for m in mid for o in (-2.4, -0.8, 0.8, 2.4)], 20.7, 25.3, depth=0.3, behind=small, **brick)
    # Level lines in pale stone, and a cornice under the parapet
    for y, h, o in ((7.75, 0.3, 0.25), (12.0, 0.28, 0.14), (17.2, 0.4, 0.2), (20.7, 0.42, 0.2)):
        f.rails([y], h, o, b=b, **trim)
    f.rails([14.5], 0.3, 0.07, b=d, **(brick | {"color": (138, 116, 96)}))
    f.moulding([(0, 0), (0.12, 0.08), (0.34, 0.4), (0.34, 0.62), (0, 0.7)], 23.75, **trim)
    f.block(0, f.n, 25.25, 25.5, 0.1, -0.4, "b", **trim)
    for k, s in enumerate(at):
        if k in arches:
            f.poly(arched(s, 3.1, 14.95, 16.5, steps=8).difference(arched(s, 2.5, 14.9, 16.2, steps=8)), 0.12, 0.0, b=d, **trim)
        f.block(s - 1.45, s + 1.45, 17.72, 17.9, 0.12, b=d, **trim)
        f.block(s - 1.4, s + 1.4, 20.3, 20.52, 0.08, b=d, **trim)
    f.rails([21.24], 0.2, 0.1, b=d, **trim)
    f.ribs([w * k for k in range(1, n)], 21.12, 25.7, 0.62, 0.14, b=b, color=RED, mat=BRICK)
    for s in (0.45, f.n - 0.45):
        f.block(s - 0.45, s + 0.45, 21.12, 26.2, 0.12, -0.5, "b", color=BUFF, mat=BRICK)
        f.block(s - 0.52, s + 0.52, 26.2, 26.45, 0.2, -0.58, **trim)
    # Shops: stone piers, a deep plain band over them, glass in frames painted teal
    f.plane(6.0, 7.9, **stone)
    edge = [0.0, *[w * k for k in range(1, n)], f.n]
    for k, (a, c) in enumerate(zip(edge, edge[1:])):
        f.block(a - (0.0 if k == 0 else 0.45), a + (1.1 if k == 0 else 0.45), FOOT, 6.0, 0.0, -0.45, "tb", **stone)
        f.plane(FOOT, 0.55, a, c, -0.3, color=(70, 72, 70), mat=STONE)
        f.plane(0.55, 6.0, a, c, -0.4, win=dict(bay=1.625, storey=5.4375, w=1.6, h=5.4, mull=(0, 3.6), bar=0.09, frame=TEAL, glass=(28, 34, 36), use=SHOP, shop=True, level=0.02, seed=seed + 0.05 * k), rows=1, cell=(5 * k, 0), color=TEAL)
        f.ribs([a + (c - a) * q for q in (0.36, 0.66)], FOOT, 6.0, 0.34, -0.1, -0.4, color=TEAL, mat=PAINT)
        f.rails([4.0], 0.22, -0.2, a, c, back=-0.4, b=d, color=TEAL, mat=PAINT)
    f.block(f.n - 1.1, f.n, FOOT, 6.0, 0.0, -0.45, "tb", **stone)
    lid(b, [f.p(0, -0.45), f.p(f.n, -0.45), f.p(f.n), f.p(0)], 6.0, down=True, color=STONE_, ao=0.5)


def fifty():
    S = Site("fifty_peabody_place")
    b, d = S.b, S.d
    house = (-24.3, -11.4, 22.6, 12.3)
    south, east, north, west = S.faces(house)
    fifty_front(S, east, 3, (0, 5), 0.31)
    fifty_front(S, south, 6, (0, 1, 10, 11), 0.57)
    brick = dict(color=(146, 112, 92), mat=BRICK)
    north.plane(FOOT, 25.2, **brick)
    west.plane(FOOT, 8.0, **brick).plane(8.0, 23.4, win=WIN | dict(bay=4.75, storey=3.84375, w=1.5, h=2.1, mull=(0, 1.05), seed=0.8), rows=4, **brick).plane(23.4, 25.2, **brick)
    # On Main Street the parapet rises over the middle bay, a panel of red brick in a pale frame
    s0, s1 = 6.8, 17.5
    east.block(s0, s1, 25.3, 26.45, 0.1, -0.4, "b", color=BUFF, mat=BRICK)
    east.poly(box(s0 + 0.5, 24.75, s1 - 0.5, 26.15), 0.16, 0.0, color=RED, mat=BRICK)
    east.poly(box(s0 + 0.25, 24.55, s1 - 0.25, 26.35).difference(box(s0 + 0.5, 24.75, s1 - 0.5, 26.15)), 0.22, 0.0, b=d, color=(206, 198, 180), mat=STONE)
    east.block(s0 - 0.1, s1 + 0.1, 26.45, 26.72, 0.24, -0.5, color=(206, 198, 180), mat=STONE)
    # The roof falls to the west; penthouses and, new since the survey, the cooling units of the flats
    r = rect(*house)
    slope = lambda u, v=0.0: 23.0 + 0.036 * (u + 24.3)
    lid(b, grow(r, -0.35), slope, color=(196, 194, 188))
    upright(b, grow(r, -0.35), 22.8, 25.3, inward=True, color=(150, 134, 114), mat=BRICK)
    for ring, y in ((rect(-11, -6.6, 11.6, -0.6), 26.5), (rect(-6.6, 0.4, 3.4, 6.7), 28.0), (rect(-17, 2.4, -8.4, 5.5), 26.2), (rect(4.8, 2.4, 13.2, 5.6), 27.0)):
        solid(b, ring, 22.9, y, top_kw={"color": (190, 188, 182)}, color=(158, 148, 134), mat=MATTE)
    rows = [((-18.5, -7.3), (-3.0, -7.3), 15), ((-1.8, -7.3), (7.8, -7.3), 9), ((4.9, 7.3), (9.6, 7.3), 5), ((-10.3, 7.3), (-5.5, 7.3), 5)]
    rows += [((u, v), (u + 1.7, v), 2) for u, v in ((-18.4, 7.0), (-18.4, 8.6), (16.7, 7.0), (16.7, 8.6), (-19, -1.4), (-19, -2.9), (11.3, -1.4), (11.3, -2.9), (17, -1.4), (17, -2.9))]
    for a, c, n in rows:
        for u, v in zip(np.linspace(a[0], c[0], n), np.linspace(a[1], c[1], n)):
            d.box((u, slope(u) + 0.5, -v), (0.8, 0.8, 0.8), skip=("-y",), color=(158, 160, 158), mat=METAL)
    S.place(house, 26.7)
    return S


def vault(b, u0, u1, v0, v1, eave, rise, n=8, thick=0.12, under=None, **kw):
    """A shallow barrel roof whose ridge runs along u, on edges at v0 and v1. The seams of the sheet run over the arch."""
    h, m = (v1 - v0) / 2, (v0 + v1) / 2
    r = (h * h + rise * rise) / (2 * rise)
    top = np.arcsin(h / r)
    k = np.linspace(-top, top, n + 1)
    v, y = m + r * np.sin(k), eave + rise - r * (1 - np.cos(k))
    for sign, drop, look in ((1, 0.0, kw), (-1, thick, under or kw)):
        p = np.array([(u, yy - drop, -vv) for vv, yy in zip(v, y) for u in (u0, u1)])
        nn = np.array([(0, sign * np.cos(a), -sign * np.sin(a)) for a in k for _ in (0, 1)])
        q = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
        t = [(a, c, e) if sign > 0 else (a, e, c) for a, b_, c_, d_ in q for c, e in ((b_, c_), (c_, d_))]
        b.add(p, nn, t, uv=[(u - u0, r * (a + top)) for a in k for u in (u0, u1)], **look)
    for u, right in ((u0, False), (u1, True)):  # the edge of the sheet
        for i in range(n):
            q = [(u, y[i] - thick, -v[i]), (u, y[i + 1] - thick, -v[i + 1]), (u, y[i + 1], -v[i + 1]), (u, y[i], -v[i])]
            b.flat(q, [(0, 1, 2, 3) if right else (3, 2, 1, 0)], **{k_: v_ for k_, v_ in kw.items() if k_ in ("color", "ao")})
    return v, y


def station():
    """A flat vault over both tracks, carried by two deep beams; at either end a rounder one over the platform."""
    S = Site("peabody_place_station")
    b, d = S.b, S.d
    dark, teal, base = dict(color=(34, 42, 42), mat=PAINT), dict(color=(46, 96, 98), mat=PAINT), dict(color=(176, 170, 156), mat=STONE)
    u0, u1, v0, v1 = -6.7, 5.9, -4.5, 5.5
    vault(b, u0, u1, v0, v1, 5.85, 0.9, color=(124, 134, 134), mat=CORRUGATED,
          under=dict(color=(60, 72, 72), mat=PAINT, ao=0.7, light=0.006, prog=WITH_LAMPS))
    for v in (v0 + 0.5, v1 - 0.5):
        b.box(((u0 + u1) / 2, 5.55, -v), (u1 - u0, 0.7, 0.3), color=(40, 52, 52), mat=PAINT, light=0.004, prog=WITH_LAMPS)
        for u in (-4.9, 4.1):
            b.beam((u, 0.9, -v), (u, 5.25, -v), 0.24, 0.24, **dark)
            for e in (-1.7, 1.7):
                d.beam((u, 4.1, -v), (u + e, 5.25, -v), 0.12, 0.14, **dark)
        for u in (-2.9, -0.4, 2.1):
            d.box((u, 5.12, -v), (0.5, 0.1, 0.24), color=(206, 236, 255), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    for u in np.arange(u0 + 1.0, u1, 1.8):
        d.beam((u, 5.86, -v0 - 0.5), (u, 5.86, -v1 + 0.5), 0.1, 0.16, **dark)
    for end, (a, c) in enumerate(((-9.0, -4.7), (3.9, 8.2))):
        vault(b, a, c, -5.4, 6.2, 3.35, 1.72, n=10, color=(54, 66, 62), mat=CORRUGATED,
              under=dict(color=(150, 162, 158), mat=PAINT, ao=0.8, light=0.02, prog=WITH_LAMPS))
        out = a if end == 0 else c
        for v in (-5.1, -1.6, 2.4, 5.9):
            y = 3.2 if v in (-5.1, 5.9) else 4.7
            for u in (a + 0.35, c - 0.35):
                b.box((u, 0.35, -v), (0.62, 1.3, 0.62), skip=("-y",), **base)
                b.beam((u, 1.0, -v), (u, y, -v), 0.18, 0.18, **teal)
            d.beam((a, y, -v), (c, y, -v), 0.14, 0.2, **teal)
        # A screen on the side away from the tracks, half solid, half glass, with a bench before it
        side = S.face((out + 0.4, 5.6), (out + 0.4, -4.8)) if end == 0 else S.face((out - 0.4, -4.8), (out - 0.4, 5.6))
        side.block(0.3, side.n - 0.3, FOOT, 0.95, 0.12, -0.12, "b", **base)
        side.plane(0.95, 3.1, 0.3, side.n - 0.3, win=dict(bay=1.625, storey=2.15625, w=1.55, h=2.08, mull=(0, 0), bar=0.05, frame=(46, 96, 98), glass=(40, 60, 62), use=SHOP, level=0.006, seed=0.9), rows=1, color=(46, 96, 98))
        back = S.face(side.p(side.n - 0.3), side.p(0.3))
        back.plane(0.95, 3.1, color=(58, 112, 112), mat=PAINT, light=0.008, prog=WITH_LAMPS)
        back.block(1.2, back.n - 1.2, 0.45, 0.56, 0.62, 0.14, b=d, color=(96, 70, 48), mat=WOOD)
        for s in (1.8, back.n / 2, back.n - 1.8):
            back.block(s - 0.05, s + 0.05, FOOT, 0.45, 0.55, 0.2, "tb", b=d, **dark)
        # The line's round badge above the eave towards the crossing
        badge = S.face((a, -5.0), (c, -5.0))
        m = badge.n / 2
        badge.poly(shapely.Point(m, 4.35).buffer(0.55, 6), 0.1, -0.06, b=d, color=(206, 200, 184), mat=PAINT)
        badge.disc(m, 4.35, 0.36, 0.15, 10, b=d, color=(52, 60, 58), mat=PAINT)
        S.face(badge.p(badge.n), badge.p(0)).poly(shapely.Point(m, 4.35).buffer(0.55, 6), 0.06, b=d, **dark)
        badge.ribs([m - 0.25, m + 0.25], 3.45, 4.1, 0.06, -0.06, -0.12, "", b=d, **dark)
    S.place((-9.0, -5.4, 8.2, 6.2), 6.8)
    return S
