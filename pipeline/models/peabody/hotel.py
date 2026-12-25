"""The Peabody, 1925: a U of tan brick, open to the south, on a two-storey stone base that fills most of the block.

Masses, roof steps and both roof signs come from the 2017 lidar. Bays, storeys and ornament were counted on photographs of
the Union, Second and B.B. King fronts; the walls towards the court were never seen close and are kept plain.
"""
from ducks import ducks
from kit import *

BRICK_ = (144, 117, 94)  # the mean of two photographs in midday sun, set against the limestone of the base
CREAM = (186, 171, 144)
BASE = (166, 162, 152)
SILL = (196, 187, 162)
ROW = 3.15  # storey of the bedrooms
FIRST = 9.75  # floor of the lowest bedroom storey
EAVES, SKY = 43.7, 47.4  # top of the brick, eaves above the glass band
COURT = [(-18, -6), (-18, 19), (-12.5, 24.4), (13.8, 24.4), (18.4, 19), (18.4, -6)]  # the open side of the U
MAROON, CANVAS = (84, 20, 34), (214, 206, 196)
SIGN_RED, NEON = (190, 58, 48), (255, 96, 40)

W, H = 1.34375, 1.78125  # bedroom sash, whole thirty-seconds so that every pane is one cell of its pattern
SASH = dict(bay=W, storey=H, w=W, h=H, mull=(0, H / 2), bar=0.055, frame=(38, 40, 42), glass=(30, 34, 37), blinds=0.75, recess=0.03, use=HOTEL)
ARCHED = SASH | dict(storey=2.15625, h=2.15625, mull=(0, 1.2))

row = lambda k: FIRST + ROW * (k - 1)

# Window columns, metres from the left end of the fronts on Second and B.B. King, counted on a photograph from the south-east.
LONG = [3.75, 7.7, 11.65, 15.85, 18.05, 21.5, 24.5, 27.5, 30.5, 33.95, 36.15, 40.35, 44.3, 48.25]
LINK = [2.0, 4.75, 7.5, 10.9, 13.65, 16.4, 20.6, 23.35, 26.1, 29.5, 32.25, 35.0]


def openings(at, rows=range(1, 11)):
    """Sash windows; the top storey has round heads."""
    out = []
    for k in rows:
        y = row(k) + 0.78
        out += [arched(s, W, y, y + 2.15625, steps=6) if k == 10 else box(s - W / 2, y, s + W / 2, y + H) for s in at]
    return out


def shaft(f, s, y0, y1, b=None, **kw):
    """Slender terracotta colonnette with rings, as tall as several storeys."""
    b = b or f.b
    x, _, z = f.at(s, 0, 0.13)
    b.lathe([(0.15, 0), (0.15, y1 - y0)], center=(x, y0, z), sides=6, color=CREAM, mat=STONE)
    for y in np.arange(y0, y1, ROW):
        f.d.lathe([(0.15, 0), (0.24, 0.1), (0.24, 0.28), (0.15, 0.4)], center=(x, y, z), sides=6, color=CREAM, mat=STONE)
    return f


def bedroom_wall(f, at, style, top=EAVES, corner=(False, False), seed=0.3):
    """One stretch of the tower. style: "court" plain, "plain" with bands and sills, "rich" with the terracotta of the
    corner pavilions, which stand a hand's breadth forward."""
    brick = {"color": BRICK_, "mat": BRICK}
    pane = {"win": SASH | {"seed": seed}, "color": (40, 42, 44)}
    top_pane = {"win": ARCHED | {"seed": seed}, "color": (40, 42, 44)}
    rich = style == "rich"
    cuts = [(FIRST - 1.0, row(10), range(1, 10), pane), (row(10), top, (10,), top_pane)]
    if rich:  # the eighth storey is a terracotta frieze
        cuts = [(FIRST - 1.0, row(8) + 0.2, range(1, 8), pane), (row(8) + 0.2, row(9) + 0.35, (8,), pane), (row(9) + 0.35, row(10), (9,), pane), cuts[1]]
    for y0, y1, rows, glass in cuts:
        skin = {"color": CREAM, "mat": STONE} if rich and rows == (8,) else brick
        f.cut(openings(at, rows), y0, y1, depth=0.26, behind=glass, reveal={"color": tuple(int(c * 0.9) for c in skin["color"])}, **skin)
    trim = {"color": CREAM, "mat": STONE}
    for k in range(1, 11):  # sills
        for s in at:
            f.block(s - W / 2 - 0.12, s + W / 2 + 0.12, row(k) + 0.62, row(k) + 0.78, 0.1, b=f.d, skip="b", color=SILL, mat=STONE)
    if style == "court":
        f.rails([top - 0.25], 0.25, 0.08, skip="b", **trim)
        return f
    f.rails([row(8) + 0.12], 0.2, 0.12, **trim)
    f.moulding([(0, 0), (0.1, 0), (0.14, 0.16), (0.34, 0.24), (0.34, 0.42), (0, 0.5)], row(9) + 0.12, **trim)
    f.rails([FIRST - 0.55], 0.3, 0.16, **trim)
    if rich:
        for s in (0.3, f.n - 0.3):
            shaft(f, s, FIRST, row(8) + 0.1)
            shaft(f, s, row(9) + 0.7, row(10) + 1.6)
        for s in at:
            for k in (1, 2):
                y = row(k) + 0.78
                f.frame_(s, y, y + H, W, 0.24, 0.09, **trim)
                f.block(s - W / 2 - 0.36, s + W / 2 + 0.36, y + H + 0.24, y + H + 0.42, 0.24, b=f.d, **trim)
            # The two top storeys are tied together: panel between the windows, one arch round both, a colonnette each side.
            y, z = row(9) + 0.78, row(10) + 0.78
            f.poly(arched(s, W + 0.7, y - 0.12, z + 2.5, steps=8).difference(shapely.union(box(s - W / 2, y, s + W / 2, y + H), arched(s, W, z, z + 2.156, steps=6))), 0.1, 0.0, **trim)
            f.disc(s, (y + H + z) / 2, 0.34, 0.16, **trim)
            f.block(s - 0.17, s + 0.17, z + 2.4, z + 2.95, 0.3, b=f.d, **trim)
            for e in (-1, 1):
                f.d.lathe([(0.17, 0), (0.12, 0.2), (0.12, z + 1.3 - y), (0.2, z + 1.55 - y)], center=f.at(s + e * (W / 2 + 0.55), y - 0.1, 0.16), sides=6, **trim)
            f.disc(s + 0.0, row(8) + 2.95, 0.1, 0.1, **trim)
        for a, c in zip(at, at[1:]):
            m = (a + c) / 2
            f.disc(m, row(10) + 3.3, 0.5, 0.12, **trim)
            f.frame_(m, row(8) + 0.75, row(8) + 2.55, 1.5, 0.14, 0.1, **trim)  # cartouche panels of the frieze
            f.disc(m, row(8) + 1.65, 0.42, 0.16, **trim)
            f.block(m - 0.14, m + 0.14, row(8) + 0.5, row(8) + 2.7, 0.2, b=f.d, **trim)
    else:
        for s in at:
            f.block(s - 0.15, s + 0.15, row(10) + 2.9, row(10) + 3.35, 0.16, b=f.d, **trim)
        for a, c in zip(at, at[1:]):
            if c - a > 2.6:
                f.disc((a + c) / 2, row(10) + 3.1, 0.42, 0.1, **trim)
    return f


def attic(f, at, rich, y=EAVES - 0.02):
    """Parapet over one stretch: balustrades set into the brick, and shells over the outer bays of the pavilions."""
    trim = {"color": CREAM, "mat": STONE}
    f.moulding([(0, 0), (0.18, 0.02), (0.22, 0.16), (0, 0.2)], y, **trim)
    if rich:
        crest = [at[0], at[-1]]
        panels = [(at[0] + at[-1]) / 2] if len(at) == 3 else [(a + c) / 2 for a, c in zip(at[:-1], at[1:])][1:-1]
        for s in crest:
            g = shapely.union_all([arched(s, 2.5, y - 1.2, y + 0.95, 0.95, 10), box(s - 1.55, y - 1.0, s + 1.55, y + 0.12)])
            f.poly(g, 0.2, -0.25, b=f.b, **trim)
            f.poly(arched(s, 1.7, y - 0.2, y + 0.65, 0.7, 8).difference(arched(s, 1.2, y - 0.1, y + 0.45, 0.5, 8)), 0.3, 0.2, b=f.d, **trim)
            f.disc(s, y - 0.62, 0.36, 0.32, **trim)
            for e in (-1, 1):
                f.disc(s + e * 1.25, y - 0.1, 0.26, 0.3, **trim)
    else:
        panels = [(a + c) / 2 if c - a < 2.6 else a for a, c in zip(at, [*at[1:], at[-1] + 9]) if True][:: 1]
        panels = [s for i, s in enumerate(panels) if i == 0 or s - panels[i - 1] > 1.6]
    for s in panels:
        f.block(s - 0.95, s + 0.95, y - 1.05, y - 0.92, 0.16, b=f.d, **trim)
        f.block(s - 0.95, s + 0.95, y - 0.24, y - 0.1, 0.16, b=f.d, **trim)
        f.plane(y - 0.92, y - 0.24, s - 0.9, s + 0.9, 0.02, b=f.d, color=(120, 108, 84), ao=0.5)
        for k in spread(-0.78, 0.78, 6):
            f.block(s + k - 0.07, s + k + 0.07, y - 0.92, y - 0.24, 0.12, b=f.d, skip="tb", **trim)


def fronts(S):
    """The tower's street fronts: pavilions at the corners, plainer walls between them."""
    # (from, to, window columns in metres from `from`, seed)
    long_ = lambda a, c, seed: (S.face(a, c), [(0.0, 13.7, LONG[:3], "rich"), (13.7, 38.3, LONG[3:11], "plain"), (38.3, 52.0, LONG[11:], "rich")], seed)
    four = [3.55, 7.85, 12.15, 16.45]
    faces = [
        long_((38, -6), (38, 46), 0.13),
        long_((-38, 46), (-38, -6), 0.27),
        (S.face((38, 46), (18, 46)), [(0, 20, four, "rich")], 0.41),
        (S.face((-19, 46), (-38, 46)), [(0, 19, [s * 0.95 for s in four], "rich")], 0.55),
        (S.face((18.4, -6), (38, -6)), [(0, 19.6, [s * 0.98 for s in four], "rich")], 0.62),
        (S.face((-38, -6), (-18, -6)), [(0, 20, four, "rich")], 0.71),
        (S.face((18, 43.2), (-19, 43.2)), [(0.0, 9.2, LINK[:3], "plain"), (9.2, 18.5, LINK[3:6], "rich"), (18.5, 37.0, LINK[6:], "plain")], 0.83),
        (S.face((-19, 43.2), (-19, 46)), [(0, 2.8, [1.4], "plain")], 0.9),
        (S.face((18, 46), (18, 43.2)), [(0, 2.8, [1.4], "plain")], 0.94),
    ]
    for f, parts, seed in faces:
        for s0, s1, at, style in parts:
            out = 0.28 if style == "rich" and len(parts) > 1 else 0.0
            g = f.sub(s0, s1, out)
            at = [s - s0 for s in at] if len(parts) > 1 else at
            bedroom_wall(g, at, style, seed=seed)
            attic(g, at, style == "rich")
            if out:
                f.returns(FIRST - 1.0, EAVES, out, s0, s1, color=BRICK_, mat=BRICK)
    for u, v in ((38, 46), (38, -6), (-38, 46), (-38, -6)):  # smooth corners of terracotta
        su, sv = np.sign(u), 1 if v > 0 else -1
        S.b.box((u + su * 0.12, (FIRST + EAVES) / 2 - 0.3, -(v + sv * 0.02)), (0.9, EAVES - FIRST + 0.9, 0.9), skip=("-y",), color=CREAM, mat=STONE)
    for i, (a, c, n) in enumerate(zip(COURT, COURT[1:], (7, 2, 8, 2, 7))):
        f = S.face(a, c)
        bedroom_wall(f, spread(0, f.n, n, ends=False), "court", seed=0.17 + i * 0.13)


def base(S):
    """Two storeys of limestone with shops, tall windows, awnings and two steel marquees on Union."""
    b, d = S.b, S.d
    stone = {"color": BASE, "mat": STONE}
    tall = dict(bay=1.625, storey=3.0, w=1.625, h=3.0, mull=(0, 1.0), bar=0.06, frame=(34, 34, 36), glass=(24, 27, 30), blinds=0.3, recess=0.03, use=HOTEL, level=0.012)
    wide = tall | dict(bay=3.5, w=3.5, storey=2.75, h=2.75, mull=(1.1667, 1.9))
    steel = wide | dict(bay=3.0, w=3.0, frame=(96, 108, 108), mull=(1.0, 0.92))
    shop = dict(bay=3.75, storey=3.25, w=3.75, h=3.25, mull=(1.25, 0), bar=0.07, frame=(30, 30, 32), recess=0.05, use=SHOP, shop=True)
    door = shop | dict(mull=(0.9, 2.3), frame=(120, 96, 52))

    def street(f, top, upper, lower, seed, balustrade=True, s0=0.0, s1=None):
        """upper: [(middle, width, pattern)], lower: [(middle, width, kind)] with kind awning, plain or door."""
        s1, f.joints = f.n if s1 is None else s1, CHANNELLED
        holes = [box(s - w / 2, 0.45 if k != "door" else 0.0, s + w / 2, 3.7) for s, w, k in lower]
        f.cut(holes, FOOT, 4.7, s0, s1, depth=0.45, behind=dict(win=(shop | {"seed": seed}), color=(30, 30, 32)), **stone)
        for s, w, k in lower:
            f.plane(FOOT, 0.45, s - w / 2, s + w / 2, -0.12, color=(92, 88, 82), mat=STONE)
        hy = 5.35
        f.cut([box(s - w / 2, hy, s + w / 2, hy + p["h"]) for s, w, p in upper], 4.7, top, s0, s1, depth=0.3, behind=dict(win=(upper[0][2] | {"seed": seed}), color=(30, 30, 32)) if upper else None, **stone)
        f.moulding([(0, 0), (0.12, 0), (0.16, 0.22), (0, 0.26)], 4.55, s0, s1, **stone)
        f.moulding([(0, 0), (0.1, 0), (0.14, 0.2), (0.5, 0.32), (0.55, 0.52), (0, 0.6)], top - 0.75, s0, s1, **stone)
        f.rails([FOOT], 0.45 - FOOT, 0.08, s0, s1, skip="b", **(stone | {"color": (138, 134, 126)}))
        for s, w, k in lower:
            if k == "awning":
                f.awning(s - w / 2 - 0.2, s + w / 2 + 0.2, 4.35, 1.35, 1.15, color=MAROON, stripes=(CANVAS, [(0.5, 0.85), (w - 0.45, w - 0.1)]), valance=0.22, steps=5)
        if balustrade:
            n = max(1, round((s1 - s0) / 4.2))
            for k in range(n):
                m0, m1 = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
                f.block(m0, m0 + 0.8, top - 0.15, top + 0.95, 0.06, -0.3, **stone)
                f.block(m0 + 0.8, m1, top + 0.72, top + 0.92, 0.02, -0.25, **stone)
                f.block(m0 + 0.8, m1, top - 0.15, top + 0.08, 0.02, -0.25, skip="b", **stone)
                for q in np.arange(m0 + 1.0, m1 - 0.05, 0.36):
                    d.lathe([(0.06, 0), (0.1, 0.2), (0.05, 0.42), (0.07, 0.64)], center=f.at(q, top + 0.08, -0.12), sides=5, **stone)
                urn(d, f.p(m0 + 0.4, -0.12), top + 0.95, 1.25, CREAM, 7)
        else:
            f.block(s0, s1, top - 0.15, top + 0.5, 0.0, -0.35, **stone)

    T = 9.4
    e = S.face((50, -44), (50, 47))  # B.B. King Boulevard; s runs north
    street(e.sub(0, 26), 12.4, [], [(4, 3.4, "plain"), (12, 3.4, "plain"), (20, 3.4, "plain")], 0.2, False)
    f = e.sub(0, 26)
    for s in (4, 9, 14, 19, 24):  # ballroom windows
        f.frame_(s, 5.6, 10.6, 2.0, 0.25, 0.12, arch=True, **stone)
        f.plane(5.6, 9.6, s - 1.0, s + 1.0, 0.03, win=tall | dict(bay=2.0, w=2.0, storey=4.0, h=4.0, level=0.02), cols=1, rows=1, color=(30, 30, 32))
        f.poly(arched(s, 2.0, 9.59, 10.6), 0.03, color=(26, 28, 30), mat=GLASS)
    m = e.sub(26, 70)
    arches = [2.2, 7.3, 12.4, 17.5, 22.6, 27.7, 32.8, 37.9]
    street(m, T + 0.5, [], [(7.3, 3.4, "plain"), (17.5, 3.4, "plain"), (27.7, 3.4, "awning"), (32.8, 3.4, "awning"), (41, 3.0, "door")], 0.3, False)
    for s in arches:
        m.frame_(s, 4.95, 8.6, 1.9, 0.25, 0.12, arch=True, **stone)
        m.plane(4.95, 7.65, s - 0.95, s + 0.95, 0.03, win=tall | dict(bay=1.9, w=1.9, storey=2.7, h=2.7), cols=1, rows=1, color=(30, 30, 32))
        m.poly(arched(s, 1.9, 7.64, 8.6), 0.03, color=(26, 28, 30), mat=GLASS)
    n = e.sub(70, 91)
    street(n, T, [(s, 1.625, tall) for s in (3.0, 8.2, 11.75, 15.3, 18.6)], [(3.0, 3.0, "door"), (10.0, 4.5, "awning"), (16.8, 5.4, "awning")], 0.4)
    canopy(S, n, 0.4, 5.6, 4.0, 3.0)

    u = S.face((50, 47), (-50, 47))  # Union Avenue; s runs west
    upper = [(s, 1.625, tall) for s in (2.6, 6.0, 9.4)]
    street(u.sub(0, 12), T, upper, [(3.2, 4.6, "awning"), (8.6, 4.4, "awning")], 0.5)
    street(u.sub(12, 32), T, [(s, 3.5, wide) for s in (3.6, 10, 16.4)], [(3.6, 4.4, "awning"), (10, 4.4, "awning"), (16.4, 4.4, "awning")], 0.55)
    street(u.sub(32, 69), T, [(s, 3.0, steel) for s in spread(0, 37, 9, ends=False)], [(2.6, 3.6, "awning"), (6.4, 3.0, "door"), *[(s, 3.6, "awning") for s in (11.6, 16.1, 20.7, 25.3)], (30.3, 3.0, "door"), (34.2, 3.6, "awning")], 0.6)
    street(u.sub(69, 88), T, [(s, 3.5, wide) for s in (3.4, 9.5, 15.6)], [(3.4, 4.4, "awning"), (9.5, 4.4, "awning"), (15.6, 4.4, "awning")], 0.65)
    street(u.sub(88, 100), T, [(s, 4.0, wide | dict(bay=4.0, w=4.0, mull=(1.333, 1.9))) for s in (3.2, 8.9)], [(3.2, 4.6, "awning"), (8.8, 4.6, "awning")], 0.7)
    for s in (33.6, 66.6 - 7.6 + 0.6):
        canopy(S, u, s, s + 7.2, 4.1, 3.2, "THE PEABODY")

    w = S.face((-50, 47), (-50, -6))  # Second Street; s runs south
    street(w, T, [(s, 3.5, wide) for s in spread(0, 53, 9, ends=False)], [(s, 4.4, "awning" if i != 5 else "door") for i, s in enumerate(spread(0, 53, 9, ends=False))], 0.75)
    canopy(S, w, 30.0, 35.0, 4.0, 2.6)
    for a, c in (((-50, -6), (-21, -6)), ((-21, -6), (-21, -45))):  # round the open court on Second
        f = S.face(a, c)
        k = spread(0, f.n, max(2, round(f.n / 6.4)), ends=False)
        street(f, T, [(s, 3.5, wide) for s in k], [(s, 3.4, "plain") for s in k], 0.8)
    f = S.face((-21, -46.8), (50, -46.8))
    f.plane(FOOT, 9.4, 0, 24, color=(150, 140, 124), mat=BRICK).plane(FOOT, 14.4, 24, 71, color=(150, 140, 124), mat=BRICK)
    S.face((3, -18), (3, -46.8)).plane(9.0, 14.4, 26.1, 28.8, color=BASE, mat=STONE).plane(9.0, 12.6, 0, 26.1, color=BASE, mat=STONE)
    S.face((50, -18), (3, -18)).plane(8.8, 12.6, color=BASE, mat=STONE)
    S.face((50, -46.8), (50, -44)).plane(FOOT, 14.4, color=BASE, mat=STONE)

    # Roofs of the base, with the plant that stands on them
    grey = {"color": (182, 178, 170)}
    lid(b, rect(-50, -6, -38, 47), T, ao=0.8, **grey)
    lid(b, rect(-38, 43, 38, 47), T, ao=0.6, **grey)
    lid(b, rect(38, -18, 50, 47), T, ao=0.8, **grey)
    lid(b, rect(-21, -46.8, 3, 25), 10.0, ao=0.75, **grey)
    lid(b, rect(3, -18, 38, 25), 9.6, ao=0.7, **grey)
    lid(b, rect(3, -44, 50, -18), 12.45, color=(196, 192, 184))
    solid(b, rect(3, -46.8, 50, -44), 11, 14.5, color=(178, 170, 154), mat=STONE)
    solid(b, rect(-10, -5, 10, 10), T, 11.32, color=(150, 146, 138), mat=MATTE)
    for u0, v0, u1, v1, h in ((-8, 15, -3, 24, 11.4), (3, 15, 8, 24, 11.2), (-5, -13, 5, -5, 11), (-17, 11, -11, 14, 12.4), (11, 11, 17, 14, 12.2), (-46, 30, -41, 39, 11.3)):
        solid(d, rect(u0, v0, u1, v1), T, h, color=(158, 156, 150), mat=PAINT)
    equipment(d, rect(38, -16, 50, 44), T, seed=11, density=1.6)
    equipment(d, rect(-49, -4, -39, 29), T, seed=12, density=1.2, big=False)
    equipment(d, rect(5, -42, 48, -20), 12.45, seed=13, density=0.8)


def canopy(S, f, s0, s1, y, out, words=None):
    """Flat steel marquee hung on rods, with a row of lamps under its edge."""
    iron = {"color": (30, 31, 33), "mat": PAINT}
    f.block(s0, s1, y, y + 0.55, out, **iron)
    f.rails([y + 0.02, y + 0.47], 0.07, out + 0.04, s0 - 0.04, s1 + 0.04, b=S.d, skip="tb", color=(150, 122, 66), mat=METAL)
    f.block(s0 + 0.25, s1 - 0.25, y - 0.03, y, out - 0.25, 0.1, skip="flrt", color=(255, 214, 160), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    for s in (s0 + 0.5, (s0 + s1) / 2, s1 - 0.5):
        S.d.beam(f.at(s, y + 0.5, out - 0.3), f.at(s, y + 3.2, 0.05), 0.05, 0.05, **iron)
    if words:
        f.text((s0 + s1) / 2, y + 0.13, words, 0.32, out + 0.02, font="cinzel", weight=700, spacing=0.05, color=(232, 190, 110), mat=METAL, light=0.35, depth=0.05)
    return f


def skyway(S):
    """The ballroom of glass on top of the east wing, and its shallow hipped roof."""
    b, d = S.b, S.d
    ring = np.array([(38, -6), (38, 46), (18, 46), (18, 43.2), (4, 43.2), (4, 24.4), *COURT[3:]], float)
    clay, tan = (150, 100, 74), (176, 146, 116)
    glass = dict(bay=5.0, storey=2.4, w=4.4, h=2.3, mull=(1.1, 1.0), bar=0.05, frame=(48, 54, 56), glass=(26, 32, 34), blinds=0.55, recess=0.1, use=HOTEL, level=0.02)
    inner = grow(ring, -0.35)
    # Pier edges on the long front: broad, narrow, broad over each pavilion, five broad bays between.
    east = [0.4, 4.9, 7.6, 12.6, 18.0, 23.3, 28.7, 34.0, 39.4, 44.4, 47.1, 51.6]
    for i, f in enumerate(S.faces(inner)):
        f.plane(EAVES - 0.1, EAVES + 0.45, color=tan, mat=STONE)
        cut = [s for s in east if s < f.n] if i == 0 else list(np.linspace(0.3, f.n - 0.3, max(1, round(f.n / 5.0)) + 1))
        for a, c in zip(cut, cut[1:]):
            if c - a > 0.8:
                f.plane(EAVES + 0.45, EAVES + 2.85, a, c, win=glass | dict(bay=round(c - a, 2), w=round(c - a - 0.5, 2), mull=(round((c - a - 0.5) / max(1, round((c - a) / 1.15)), 3), 1.0), seed=0.1 * i), cols=1, rows=1, cell=(int(a), i), color=(60, 60, 58))
        f.plane(EAVES + 0.45, EAVES + 2.85, 0, cut[0], color=clay, mat=STONE).plane(EAVES + 0.45, EAVES + 2.85, cut[-1], f.n, color=clay, mat=STONE)
        f.ribs(cut, EAVES + 0.3, EAVES + 2.9, 0.5, 0.3, color=clay, mat=STONE)
        f.plane(EAVES + 2.85, SKY, color=tan, mat=STONE)
        f.rails([EAVES + 2.85], 0.24, 0.32, color=tan, mat=STONE)
    metal = {"color": (92, 104, 112), "mat": PAINT}
    eaves = grow(ring, 0.55)
    lid(b, eaves, SKY - 0.12, down=True, color=tan, ao=0.5)
    sweep(b, eaves, [(0, 0), (0.05, 0.05), (0.05, 0.22), (0, 0.22)], SKY - 0.12, color=(44, 48, 52), mat=PAINT)
    top, TOP = grow(ring, -5.2), 49.42
    for i, j in zip(range(len(eaves)), [*range(1, len(eaves)), 0]):
        b.flat([up(eaves[i], SKY + 0.1), up(eaves[j], SKY + 0.1), up(top[j], TOP), up(top[i], TOP)], [(0, 1, 2, 3)], **metal)
        f = S.face(eaves[i], eaves[j])
        n = int(f.n / 0.6)
        for k in range(1, n):  # standing seams
            q = lambda r0, r1, y: up(r0[i] + (r1[i] - r0[i]) + (r0[j] - r0[i]) * k / n, y)
            a, c = eaves[i] + (eaves[j] - eaves[i]) * k / n, top[i] + (top[j] - top[i]) * k / n
            d.beam(up(a, SKY + 0.12), up(c, TOP + 0.02), 0.04, 0.05, **metal)
    lid(b, top, TOP, color=(196, 194, 188))


def roofs(S):
    b, d = S.b, S.d
    trim = {"color": CREAM, "mat": STONE}
    west = np.array([(-38, -6), *COURT[:3], (4, 24.4), (4, 43.2), (-19, 43.2), (-19, 46), (-38, 46)], float)
    lid(b, grow(west, -0.4), 43.0, color=(168, 146, 128), ao=0.9)  # paved terrace
    upright(b, grow(west, -0.4), 43.0, EAVES, inward=True, color=BRICK_, mat=BRICK, ao=0.75)
    sweep(b, west, [(-0.45, -0.02), (-0.45, 0.12), (0.06, 0.12), (0.06, -0.02)], EAVES, **trim)
    railing(d, [(-37.2, y, 43.0) for y in (-5.2, 45.2)], 1.5, 2.2, "rails", (40, 42, 44))
    railing(d, [(-37.2, 45.2, 43.0), (-19.8, 45.2, 43.0), (-19.8, 42.4, 43.0), (3.2, 42.4, 43.0)], 1.5, 2.2, "rails", (40, 42, 44))
    for a, c in (((-38, -6), (-38, 46)), ((-38, 46), (-19, 46)), ((-19, 43.2), (4, 43.2))):
        a, c = np.asarray(a, float), np.asarray(c, float)
        n = max(2, round(np.linalg.norm(c - a) / 5.2))
        for k in range(n):
            p = a + (c - a) * (k + 0.5) / n
            for q in (-0.75, 0.75):
                urn(d, p + (c - a) / np.linalg.norm(c - a) * q, EAVES + 0.1, 1.15, CREAM, 7)

    def house(r, y0, y1, arches=(), urns=(), seed=1):
        """Brick penthouse with a terracotta coping, arched windows and urns."""
        for i, f in enumerate(S.faces(r)):
            at = spread(0, f.n, 3, ends=False) if i in arches else []
            if len(at):
                at = [f.n / 2 + k * 2.7 for k in (-1, 0, 1)]
            f.cut([arched(s, 1.3125, y0 + (y1 - y0) * 0.42, y0 + (y1 - y0) * 0.42 + 2.5, steps=6) for s in at], y0, y1, depth=0.25, color=BRICK_, mat=BRICK, behind=dict(color=(28, 32, 36), mat=GLASS))
            for s in at:
                f.block(s - 0.13, s + 0.13, y0 + (y1 - y0) * 0.42 + 2.5, y0 + (y1 - y0) * 0.42 + 2.95, 0.12, b=d, **trim)
        lid(b, rect(*r), y1 - 0.6, color=(176, 172, 164))
        upright(b, grow(rect(*r), -0.3), y1 - 0.6, y1, inward=True, color=BRICK_, mat=BRICK)
        sweep(b, rect(*r), [(-0.35, 0), (-0.35, 0.16), (0.1, 0.16), (0.1, 0)], y1, **trim)
        for q in urns:
            urn(d, q, y1 + 0.15, 1.35, CREAM, 8)

    e = (19, 1, 32, 15)
    house(e, 48, 53.35, (1, 3), [(31.7, v) for v in (1.4, 2.6, 6.2, 9.8, 13.4, 14.6)] + [(19.3, v) for v in (1.4, 2.6, 13.4, 14.6)] + [(u, 1.3) for u in (23, 28)])
    solid(b, rect(-32, 0, -19.2, 12), 43.0, 52.8, top=False, color=BRICK_, mat=BRICK)
    sweep(b, rect(-32, 0, -19.2, 12), [(-0.35, 0), (-0.35, 0.16), (0.1, 0.16), (0.1, 0)], 52.8, **trim)
    upright(b, rect(-31.7, 0.3, -19.5, 11.7), 48.9, 52.8, inward=True, color=(60, 56, 50))
    lid(b, rect(-31.7, 0.3, -19.5, 11.7), 48.9, color=(48, 48, 48))
    for u in (-29.5, -25.6, -21.8):
        for v in (3.3, 8.7):
            b.box((u, 50.6, -v), (3.0, 3.4, 4.4), color=(196, 198, 196), mat=PAINT)
            b.lathe([(1.15, 0), (1.15, 0.5), (0.9, 0.5), (0.85, 0.1)], center=(u, 52.3, -v), sides=12, color=(172, 174, 172), mat=PAINT)

    # The house that carries the southern sign, and the lift lobby in front of it
    house((-10, 30, 9, 39), 43, 50.9, (), [(u, 38.6) for u in (-9.6, -8.4, 7.4, 8.6)] + [(u, 30.4) for u in (-9.6, 8.6)])
    house((-5, 30.4, 6, 38.4), 50.3, 52.8)
    for s, w in ((9.5, 6.0),):  # stepped crest towards Union
        f = S.face((9, 39), (-10, 39))
        f.poly(shapely.union_all([arched(s, w, 49, 52.0, 1.2, 10), box(s - w / 2 - 1.2, 49, s + w / 2 + 1.2, 50.9)]), 0.12, -0.4, b=b, **trim)
        f.poly(arched(s, 4.4, 49.6, 51.6, 0.9, 10), 0.2, 0.12, color=BRICK_, mat=BRICK)
    house((-10, 24.8, 9, 30), 43, 47.45)
    f = S.face((-10, 30), (-10, 24.8))
    f.plane(43.0, 45.5, 0.8, 4.4, 0.03, win=dict(bay=1.8, storey=2.5, w=1.6, h=2.4, mull=(0.8, 0), frame=(40, 40, 42), use=HOTEL + ONE_ROOM, level=0.02, shop=True), color=(40, 40, 42))


def signs(S):
    """THE / PEABODY on both faces of the middle lattice, to Beale Street and to Union Avenue, and THE PEABODY towards the
    ballpark: red letters edged with a line of neon."""
    b, d = S.b, S.d
    iron = (27, 27, 29)
    red = dict(color=SIGN_RED, light=0.34, tube=dict(inset=0.17, width=0.075, color=NEON, light=3.6), font="merriweather", weight=700, back=True)
    # Southern sign on its steel lattice
    y0, u0, u1, v = 49.6, -9.4, 9.8, 34.6
    lattice(b, (u0, v), (u1, v), y0, 58.2, bay=2.4, rows=4, w=0.17, depth=3.2, out=(0, 1), color=iron)
    lattice(b, (-4.6, v), (5.0, v), 58.2, 62.3, bay=2.4, rows=2, w=0.17, depth=3.2, out=(0, 1), color=iron)
    for u in np.linspace(u0, u1, 5):  # raking struts, painted red
        b.beam((u, y0 - 3.4, -(v - 3.6)), (u, y0 + 4.2, -v), 0.16, 0.16, color=(120, 30, 34), mat=PAINT)
    letters(b, "PEABODY", (0.2, 54.0, -(v - 0.35)), (1, 0, 0), 2.75, spacing=0.3, **red)
    letters(b, "THE", (0.2, 58.75, -(v - 0.35)), (1, 0, 0), 2.6, spacing=0.4, **red)
    # The same words on the other face of the lattice, for Union Avenue
    letters(b, "PEABODY", (0.2, 54.0, -(v + 3.55)), (-1, 0, 0), 2.75, spacing=0.3, **red)
    letters(b, "THE", (0.2, 58.75, -(v + 3.55)), (-1, 0, 0), 2.6, spacing=0.4, **red)
    # Eastern sign on the roof of the Skyway
    s0, s1, u = 14.4, 40.4, 30.2
    lattice(b, (u, s0), (u, s1), 49.3, 53.1, bay=2.6, rows=2, w=0.11, depth=2.2, out=(-1, 0), color=iron)
    letters(b, "THE PEABODY", (u + 0.3, 50.15, -(s0 + s1) / 2), (0, 0, -1), 2.5, spacing=0.17, **red)
    e, n = S.to(746.5, -274.8)
    mast(b, (e, n), 50, 67.6, 0.1, (190, 188, 180))
    flag(d, (e, n), 67.2, 2.7, 1.6, heading=0.9)


def duck_palace(S):
    """The ducks' marble house on the roof terrace, with a pool, a fountain and a little hotel to sleep in.

    That it stands on the terrace is known, the exact spot and its shape are a guess."""
    d = S.d
    u, v, y = -14.6, 33.4, 43.0
    marble, brass = {"color": (206, 202, 194), "mat": STONE}, {"color": (170, 132, 62), "mat": METAL}
    d.box((u, y + 0.2, -v), (5.6, 0.4, 4.2), skip=("-y",), **marble)
    for i in (-1, 1):
        for j in (-1, 1):
            d.box((u + i * 2.5, y + 1.75, -(v + j * 1.8)), (0.34, 2.7, 0.34), skip=("-y", "+y"), **marble)
    d.box((u, y + 3.2, -v), (5.9, 0.28, 4.5), **marble)
    d.flat([(u - 2.95, y + 3.34, -(v - 2.25)), (u + 2.95, y + 3.34, -(v - 2.25)), (u + 2.95, y + 3.34, -(v + 2.25)), (u - 2.95, y + 3.34, -(v + 2.25)), (u - 1.2, y + 4.3, -v), (u + 1.2, y + 4.3, -v)],
           [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], color=(92, 104, 112), mat=PAINT)
    d.lathe([(0.1, 0), (0.16, 0.2), (0.0, 0.55)], center=(u, y + 4.3, -v), sides=8, **brass)
    for a, c in (((-2.5, -1.8), (2.5, -1.8)), ((2.5, -1.8), (2.5, 1.8)), ((2.5, 1.8), (-2.5, 1.8)), ((-2.5, 1.8), (-2.5, -1.8))):
        f = S.face((u + a[0], v + a[1]), (u + c[0], v + c[1]))
        f.block(0.1, f.n - 0.1, y + 0.4, y + 0.95, 0.06, -0.06, b=d, **marble)
        for s in np.arange(0.3, f.n - 0.2, 0.3):  # brass bars
            d.beam(f.at(s, y + 0.95), f.at(s, y + 3.06), 0.02, 0.02, up=(1, 0, 0), **brass)
    d.flat([(u - 2.3, y + 0.62, -(v - 1.6)), (u + 0.9, y + 0.62, -(v - 1.6)), (u + 0.9, y + 0.62, -(v + 1.6)), (u - 2.3, y + 0.62, -(v + 1.6))], [(0, 1, 2, 3)], color=(60, 96, 104), mat=POOL)
    d.lathe([(0.3, 0), (0.12, 0.25), (0.1, 0.6), (0.5, 0.75), (0.55, 0.85), (0.1, 0.8)], center=(u - 0.8, y + 0.55, -v), sides=12, **marble)
    d.box((u - 0.8, y + 1.5, -v), (0.12, 0.2, 0.3), **brass)
    d.box((u + 1.65, y + 1.0, -v), (1.0, 1.2, 2.2), color=BRICK_, mat=BRICK)  # the ducks' own Peabody
    d.box((u + 1.65, y + 1.66, -v), (1.1, 0.12, 2.3), **marble)
    for k in range(5):
        d.box((u + 1.14, y + 1.15, -(v - 0.9 + k * 0.45)), (0.04, 0.24, 0.16), color=(255, 206, 140), mat=LAMP, light=0.25)
    d.box((u, y + 3.0, -v), (4.6, 0.04, 3.2), skip=("+y",), color=(255, 220, 170), mat=LAMP, light=0.5)
    S.face((u - 2.5, v - 2.27), (u + 2.5, v - 2.27)).text(2.5, y + 3.09, "ROYAL DUCK PALACE", 0.2, 0.0, font="cinzel", weight=700, spacing=0.03, depth=0.03, **brass)
    # Three on the water, two on the rim beside their house; gone while they are in the lobby
    S.guests.append((ducks([(u - 1.75, v - 0.95, y + 0.62, 25, True, False), (u - 0.1, v + 1.0, y + 0.62, 160, False, False), (u - 1.6, v + 0.75, y + 0.62, -70, False, False),
                            (u + 1.02, v - 1.35, y + 0.62, 250, False, True), (u + 1.02, v + 1.3, y + 0.62, 80, False, True)]), 140, (17, 11)))


def hotel():
    S = Site("peabody")
    fronts(S)
    base(S)
    skyway(S)
    roofs(S)
    signs(S)
    duck_palace(S)
    S.place([(-50, 47), (-50, -6), (-21, -6), (-21, -47), (50, -47), (50, 47)], 9.6)
    S.places[-1]["top"] = S.y0 + 43.7
    S.place((-17.6, 31, -11.6, 36), 47.5, "peabody-ducks", 42.9, clear=False)
    S.place((38, -6, 18, 46), 49.4, "peabody-skyway", 43.7, clear=False)
    return S
