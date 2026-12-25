"""Offices and flats between Front Street and B.B. King: AutoZone's head office, Waterford Plaza, the Tower at Peabody
Place, the former Peabody Place mall and Pembroke Square, with the two car parks that belong to them.

Plans, roof steps and heights: 2017 lidar. Bays and storeys: counted on the architects' photographs and, for walls that no
photograph shows, on the June 2025 aerial, in which the leaning east walls can be read.
"""
from kit import *

WHITE = (212, 208, 194)
CREAM = (214, 205, 184)
BLUE = (22, 44, 62)
INK = (34, 38, 44)
BRICK_RED = (128, 72, 56)


def sheer(f, y0, y1, bay, storey, s0=0.0, s1=None, out=0.0, glass=BLUE, frame=INK, mirror=0.55, level=0.018, seed=0.37, mull=(0, 0), b=None, use=OFFICE, blinds=0.15, cell=(0, 0), **kw):
    """Glass wall from floor to ceiling."""
    s1 = f.n if s1 is None else s1
    cols, rows = max(1, round((s1 - s0) / bay)), max(1, round((y1 - y0) / storey))
    q = lambda x: max(1, round(x * 32)) / 32
    w, h = q((s1 - s0) / cols), q((y1 - y0) / rows)
    win = dict(bay=w, storey=h, w=w - 0.02, h=h - 0.24, mull=mull, bar=0.04, frame=frame, glass=glass, mirror=mirror, blinds=blinds, recess=0.02, use=use, level=level, seed=seed)
    return f.plane(y0, y1, s0, s1, out, win=win, cols=cols, rows=rows, cell=cell, b=b, color=frame, **kw)


def shopfront(f, s0, s1, y0, y1, bay=3.2, out=-0.25, color=INK, level=0.02, seed=0.5, b=None):
    """Glazed ground floor with a stall riser and a transom."""
    n = max(1, round((s1 - s0) / bay))
    w, h = round((s1 - s0) / n * 32) / 32, round((y1 - y0) * 32) / 32
    win = dict(bay=w, storey=h, w=w - 0.12, h=h - 0.35, lift=0.1, mull=(w / 2, max(0.5, h - 1.25)), bar=0.04, frame=color, glass=(26, 30, 34), recess=0.05, use=SHOP, shop=True, level=level, seed=seed)
    return f.plane(y0, y1, s0, s1, out, win=win, cols=n, rows=1, b=b, color=color)


# AutoZone --------------------------------------------------------------------------------------------------------------
def autozone_hq():
    S = Site("autozone_hq")
    b, d = S.b, S.d
    skin = {"color": WHITE, "mat": CONCRETE}
    pane = dict(mull=(1.3, 0), bar=0.04, frame=INK, glass=BLUE, mirror=0.4, blinds=0.12, level=0.02)
    top, eaves = 27.0, 25.2
    # The block on Front Street: six floors, the corners cut away, a colonnade under the lower two
    plan = [(-25, 34), (-25, -1), (35.6, -1), (39.4, 2.8), (39.4, 30.2), (35.6, 34)]
    f = S.face((2.8, -1), (35.6, -1))
    spans = [(1.6, 2.0), (4.3, 2.2), (7.1, 2.2), (10.4, 3.2), (14.7, 4.2), (19.8, 4.6), (25.2, 4.6), (29.2, 1.7), (31.6, 0.9)]
    holes = [box(s - w / 2, 1.7 + 3.98 * k, s + w / 2, 4.2 + 3.98 * k) for k in range(6) for s, w in spans]
    f.cut(holes, -2.5, top + 1.0, depth=0.4, behind=dict(win=pane | dict(bay=1.5, storey=2.5, w=1.44, h=2.44, mull=(0, 0.62), recess=0.03, seed=0.2), color=INK), **skin)
    for y in np.arange(5.0, 25, 3.98):
        f.rails([y], 0.05, 0.03, b=d, color=(150, 148, 138))
    for a, c in (((35.6, -1), (39.4, 2.8)), ((39.4, 30.2), (35.6, 34))):
        f = S.face(a, c)
        f.cut([box(s - 0.45, 1.7 + 3.98 * k, s + 0.45, 4.2 + 3.98 * k) for k in range(6) for s in (1.3, 4.1)], -2.5, top + 1.0, depth=0.35, behind=dict(win=pane | dict(bay=0.9, storey=2.5, w=0.88, h=2.44, mull=(0, 0), recess=0.03, seed=0.24), color=INK), **skin)
    f = S.face((39.4, 2.8), (39.4, 30.2))
    f.grid(9.2, 25.4, 9, 4, 0.62, 1.35, 0.45, win=pane | dict(mull=(1.2, 0), seed=0.28), **skin)
    f.plane(25.4, top + 1.0, **skin)
    f.moulding([(0, 0), (0.2, 0.05), (0.5, 0.3), (0.5, 0.55), (0, 0.6)], 25.5, **skin)
    f.moulding([(0, 0), (0.25, 0.05), (0.45, 0.25), (0.45, 0.5), (0, 0.55)], 8.7, **skin)
    f.plane(8.4, 9.2, **skin)
    sheer(f, 0.4, 8.4, 3.0, 4.0, out=-1.6, mirror=0.2, seed=0.31)
    f.rails([4.3], 0.7, -0.2, back=-1.6, **skin)
    f.block(0, f.n, 8.0, 8.4, 0.0, -1.6, "lrt", **skin)
    f.block(0, f.n, -2.5, 0.5, 0.05, -1.6, "lrb", color=(120, 118, 114), mat=STONE)
    f.ribs(np.linspace(0.45, f.n - 0.45, 10), 0.5, 8.4, 0.62, 0.1, -0.5, "tb", **skin)
    # Towards Gayoso Avenue the ground falls away and the wall gains two floors
    f = S.face((35.6, 34), (-25, 34))
    f.grid(1.2, 25.1, 12, 6, 1.1, 1.45, 0.4, win=pane | dict(mull=(1.3, 0), seed=0.33), **skin)
    f.grid(-6.8, 1.2, 12, 2, 1.1, 1.45, 0.4, win=pane | dict(mull=(1.3, 0), seed=0.35), cell=(0, 20), **skin)
    f.plane(25.1, top + 1.0, **skin)
    f.plane(-11, -6.8, **skin)
    f = S.face((-25, 34), (-25, 30.5))
    f.grid(-6.8, 25.1, 1, 8, 1.5, 1.45, 0.4, win=pane | dict(mull=(0, 0), seed=0.36), **skin)
    f.plane(25.1, top + 1.0, **skin)
    f.plane(-11, -6.8, **skin)
    roof(b, plan, top, 1.0, color=(158, 162, 162), wall=WHITE, coping=WHITE)
    # Block south of the bow
    for a, c, n, seed in (((-31.4, -2.6), (-31.4, -13), 2, 0.41), ((-31.4, -13), (-9, -13), 5, 0.43)):
        f = S.face(a, c)
        f.grid(-7.4, 25.1, n, 8, 1.15, 1.35, 0.75, win=pane | dict(mull=(1.7, 0), seed=seed), **skin)
        f.plane(25.1, top + 0.9, **skin)
        f.plane(-11, -7.4, **skin)
    S.face((-31.4, -2.6), (-31.4, -13)).text(5.2, 25.55, "AutoZone", 1.35, 0.1, b=b, font="archivo-black", depth=0.16, color=(196, 34, 36), side=(110, 20, 22), mat=PAINT, light=0.16, prog=WITH_POWER)
    S.face((-9, 0), (-31.4, 0)).plane(top - 2, top + 0.9, 0, 6.4, **skin)
    roof(b, [(-31.4, -13), (-9, -13), (-9, -0.5), (-25, -0.5), (-31.4, -2.6)], top, 0.9, color=(158, 162, 162), wall=WHITE, coping=WHITE)
    # The bow: nine bands of blue glass on a ring of columns, a terrace on top and the steel visor over it
    c, r = np.array([26.3, 2.2]), 63.2
    a0, a1 = 153.0, 184.7
    glass = arc(c, r, a0, a1, 14)
    for i, (p, q) in enumerate(zip(glass, glass[1:])):
        f = S.face(p, q)
        sheer(f, -3.2, 26.0, 2.5, 4.17, glass=(18, 50, 76), mirror=0.7, seed=0.47, cell=(i, 0), mull=(0, 1.39))
        sheer(f, -7.6, -3.2, 2.5, 4.4, out=-2.2, mirror=0.1, seed=0.49, cell=(i, 30))
        for k in range(8):  # fins at the floors
            f.rails([-3.3 + 4.17 * k], 0.14, 0.42 if k else 0.5, color=(46, 50, 56), mat=PAINT)
        f.block(0, f.n, 25.9, 27.1, 0.12, -0.2, color=(60, 66, 74), mat=PAINT)
        f.block(0, f.n, -3.6, -3.2, 0.05, -2.2, "lrt", color=(150, 148, 140))
        if i % 3 == 0:
            f.block(-0.09, 0.09, -3.2, 26.0, 0.3, 0.0, "tb", color=(46, 50, 56), mat=PAINT)
        if i % 2 == 0:
            b.tube([f.at(0.3, -11, -0.5), f.at(0.3, -3.5, -0.5)], 0.32, sides=8, caps=False, color=(150, 152, 152), mat=PAINT)
    inner = [(-25, 30.6), (-25, -2.6)]
    for p, q in ((inner[0], glass[0]), (glass[-1], (-31.4, -2.6))):
        f = S.face(p, q)
        if f.n > 0.6:
            sheer(f, -3.2, 26.0, 2.5, 4.17, glass=(18, 50, 76), mirror=0.6, seed=0.48, mull=(0, 1.39))
            f.plane(-11, -3.2, **skin)
    S.face((-25, 34), (-25, -2)).plane(-11, 26, **skin)
    lid(b, [*glass, (-31.4, -2.6), *inner[::-1]], 26.6, color=(150, 146, 138))
    upright(d, [tuple(q) for q in glass], 26.6, 27.7, closed=False, color=(120, 130, 136), mat=GLASS)
    f = S.face((-25, 30.6), (-25, -2.6))
    sheer(f, 26.6, 30.2, 2.6, 3.6, mirror=0.2, seed=0.5, level=0.024)
    for y, lo, out in ((31.3, 0.55, 2.3),):
        edge = [tuple(c + (p - c) * (r + out) / r) for p in arc(c, r, a0 - 0.8, a1 + 1.4, 16)]
        back = [(-25, -4.4), (-25, 32.4)]
        ring = [*edge, *back]
        solid(b, ring, y - lo, y, color=(70, 74, 80), mat=PAINT)
        lid(b, ring, y - lo, down=True, color=(150, 152, 150), light=0.004)
        for p, q in zip(edge, edge[1:]):  # louvred eaves outside the glass
            g = S.face(p, q)
            for k in range(3):
                g.block(0, g.n, y - 1.05 - 0.4 * k, y - 0.98 - 0.4 * k, -0.3 - 0.5 * k, -0.62 - 0.5 * k, b=d, color=(196, 198, 196), mat=PAINT)
        for p, q in zip(edge[::2], edge[1::2]):
            m = (np.array(p) * 0.86 + np.array([-25, p[1]]) * 0.14)
            b.beam(up(m, 26.6), up(m, y - lo), 0.4, 0.4, up=(1, 0, 0), color=(120, 124, 128), mat=PAINT)
            d.beam(up(m, y - lo - 1.1), up(np.array(p) * 0.99 + m * 0.01, y - lo), 0.18, 0.3, color=(70, 74, 80), mat=PAINT)
    # Core tower with its strip of glass towards Front Street, plant behind it
    core = rect(-9, -14, 2.8, 1)
    for i, f in enumerate(S.faces(core)):
        if i == 1:
            slots = [box(s - 0.35, -0.1 + 3.98 * k, s + 0.35, 2.1 + 3.98 * k) for k in range(8) for s in (1.7, 11.0)]
            f.cut([*slots, box(3.2, -2.5, 9.4, 31.0)], -2.5, 37.0, depth=0.3, behind=dict(color=BLUE, mat=GLASS), **skin)
            sheer(f, -1.0, 31.0, 1.55, 3.98, 3.2, 9.4, out=-0.28, seed=0.53)
            f.plane(32.6, 35.2, 3.6, 9.0, 0.02, color=(38, 40, 42), ao=0.6)
            f.rails(np.arange(32.7, 35.2, 0.32), 0.1, 0.1, 3.6, 9.0, b=d, color=(80, 84, 86), mat=PAINT)
        else:
            f.plane(-11, 37.0, **skin)
    roof(b, core, 36.4, 0.6, color=(170, 172, 170), wall=WHITE, coping=WHITE)
    for f in S.faces((-9, 1, 2.2, 12)):
        f.plane(top, 32.0, color=WHITE, mat=CONCRETE)
    lid(b, rect(-9, 1, 2.2, 12), 32.0, color=(120, 134, 140))
    pen = (-18, 12, 31, 20.8)
    for f in S.faces(pen):
        f.plane(top, 31.3, **skin)
    lid(b, rect(*pen), 31.3, holes=[rect(11, 13, 20, 20), rect(24, 13, 30, 20)], color=(176, 178, 176))
    for r_ in ((11, 13, 20, 20), (24, 13, 30, 20)):
        upright(b, rect(*r_), 28.0, 31.3, inward=True, color=(140, 142, 142))
        lid(b, rect(*r_), 28.0, color=(96, 98, 100))
    for u in (13, 17.5, 27):  # cooling towers
        d.box((u, 29.4, -16.5), (3.4, 2.6, 4.6), color=(170, 174, 176), mat=PAINT)
        d.lathe([(1.2, 0), (1.35, 0.7), (1.1, 0.7), (0.0, 0.3)], center=(u, 30.7, -16.5), sides=12, color=(110, 114, 118), mat=PAINT)
    equipment(d, rect(4, 22, 34, 32), top, seed=11, density=0.8)
    equipment(d, rect(6, 1, 34, 11), top, seed=12, density=0.7)
    # Glass bridge to the garage, over the ramp
    for a, c_ in (((-8.6, -14), (-8.6, -33.5)), ((1.0, -33.5), (1.0, -14))):
        f = S.face(a, c_)
        sheer(f, 2.4, 14.2, 1.6, 2.95, seed=0.57)
        f.plane(14.2, 15.4, color=WHITE, mat=CONCRETE)
        f.plane(-9.5, 2.4, **skin)
    lid(b, rect(-8.6, -33.5, 1.0, -14), 15.2, color=(150, 156, 158))
    for r_ in ((1.6, -25.5, 5.4, -10.5),):
        solid(b, rect(*r_), 5.4, 5.9, bottom=True, color=(150, 154, 156), mat=PAINT)
        for v in (-24.5, -18, -11.5):
            b.beam((5.0, 0, -v), (5.0, 5.4, -v), 0.25, 0.25, up=(1, 0, 0), color=(110, 114, 118), mat=PAINT)
    S.face((16, -12), (20.2, -12.5)).block(0, 4.2, 0.2, 1.7, 0.2, -0.2, color=(66, 68, 70), mat=STONE)
    S.place([*plan[2:], *glass, (-31.4, -13), (-9, -14), (2.8, -14)], 32)
    S.clear([(-9, -34), (1.5, -34), (1.5, -13), (-9, -13)])
    return S


def decks(f, y0, y1, rows, cols, win=None, pier=0.6, rail=1.05, depth=0.5, s0=0.0, s1=None, seed=0.4, **kw):
    """Open car park: parapets and columns in front of dark decks with strip lights."""
    f.grid(y0, y1, cols, rows, pier, rail + 0.55, depth, s0=s0, s1=s1, sill=rail / (rail + 0.55), win=dict(mull=(0, 0), deck=True, use=PARKING, frame=(120, 118, 112), seed=seed) | (win or {}), **kw)
    return f


def autozone_garage():
    S = Site("autozone_garage")
    b, d = S.b, S.d
    skin = {"color": WHITE, "mat": CONCRETE}
    ring = [(-37, -23), (37, -23), (37, 24), (0, 24), (0, 16), (-37, 16)]
    for i, f in enumerate(S.faces(ring)):
        if f.n < 9:
            f.plane(-10, 14.9, **skin)
            continue
        deep = i in (0, 4, 5)  # the ground falls to the river
        lo = -8.0 if deep else -0.6
        rows = 7 if deep else 5
        cols = max(2, round(f.n / (4.6 if i == 1 else 6.2)))
        decks(f, lo, 13.6, rows, cols, pier=1.5 if i == 1 else 0.9, rail=1.2, seed=0.2 + 0.07 * i, **skin)
        f.plane(13.6, 14.9, **skin)
        f.plane(-12, lo, **skin)
        if i in (4, 5):  # dark louvre screens on the river side
            f.ribs(spread(0, f.n, cols, ends=False), lo + 0.5, 13.4, f.n / cols - 1.6, -0.1, -0.3, color=(52, 56, 60), mat=CORRUGATED)
    lid(b, ring, 13.6, color=(134, 134, 132), mat=CONCRETE)
    upright(b, grow(ring, -0.25), 13.6, 14.9, inward=True, color=(170, 168, 158))
    sweep(b, ccw(ring), [(-0.25, 0), (-0.25, 0.05), (0.03, 0.05), (0.03, 0)], 14.9, color=WHITE)
    for r in ((-10, 9.4, -0.4, 16.2), (18.4, 12, 23.4, 17), (-37.1, -23.1, -33, -17), (12.8, -23.2, 25, -14)):
        solid(b, rect(*r), 13.6 if r[0] > -30 else -12, 17.0, **skin)
    for u in (-24, -9.5, 4.5):
        b.tube([(u, 13.6, 4.5), (u, 20.5, 4.5)], 0.09, sides=5, color=(120, 122, 124), mat=PAINT)
        for e in (-1, 1):
            d.box((u + e * 0.6, 20.5, 4.5), (0.7, 0.16, 0.4), color=(90, 92, 94), mat=PAINT)
            d.box((u + e * 0.6, 20.4, 4.5), (0.6, 0.06, 0.32), color=(255, 236, 206), mat=LAMP, light=5.0)
    S.place(ring, 15)
    return S


# Waterford Plaza -------------------------------------------------------------------------------------------------------
def waterford():
    """A comb of white piers, set back step by step along the street. In every gap a window beside a balcony."""
    S = Site("waterford_plaza")
    b, d = S.b, S.d
    skin = {"color": CREAM, "mat": CONCRETE}
    floors, first, st, top = 15, 3.6, 2.86, 46.6
    # River side: x is the edge of the white wall, by strips (from north to south), each 3 m of wall and 5.4 m of balcony
    west = [(33, 24.6, -15.0), (24.6, 16.4, -13.4), (16.4, 8.2, -11.6), (8.2, 0.0, -10.4), (0.0, -8.4, -8.8), (-8.4, -16.6, -7.2), (-16.6, -24.8, -5.4), (-24.8, -33, -3.4)]
    east = [(-33, -24.8, 17.6), (-24.8, -16.6, 16.4), (-16.6, -8.4, 14.4), (-8.4, 0.0, 12.6), (0.0, 8.2, 11.0), (8.2, 16.4, 9.4), (16.4, 24.6, 7.8), (24.6, 33, 5.4)]
    glass = dict(bay=2.0, storey=round(st * 32) / 32, w=1.94, h=2.45, mull=(0, 0), frame=(200, 196, 184), glass=(24, 40, 58), mirror=0.35, blinds=0.6, use=FLATS, recess=0.04)
    dark = dict(bay=2.6, storey=round(st * 32) / 32, w=2.4, h=2.3, mull=(1.2, 0), frame=(70, 72, 76), glass=(22, 26, 32), mirror=0.1, blinds=0.5, use=FLATS, recess=0.05)
    outline = []
    for side, rows in ((0, west), (1, east)):
        for i, (v0, v1, u) in enumerate(rows):
            f = S.face((u, v0), (u, v1))
            outline += [(u, v0), (u, v1)]
            low = 0.0
            f.plane(-2, 47.9 if not (side == 0 and i > 5) else 44.2, 0, 2.6, **skin)  # the pier
            hi = 47.9 if not (side == 0 and i > 5) else 44.2
            n = floors if hi > 45 else floors - 1
            f.plane(first, first + st * n, 2.6, 4.5, out=-0.5, win=glass | {"seed": 0.11 + 0.05 * i + 0.4 * side}, cols=1, rows=n, color=(200, 196, 184))
            f.plane(first, first + st * n, 4.5, f.n, out=-1.7, win=dark | {"seed": 0.13 + 0.05 * i + 0.4 * side}, cols=1, rows=n, color=(150, 146, 134))
            S.face(f.p(2.6), f.p(2.6, -1.7)).plane(-2, hi, **skin)
            S.face(f.p(f.n, -1.7), f.p(f.n)).plane(-2, hi, color=CREAM, mat=CONCRETE, ao=0.75)
            f.plane(first + st * n, hi, 2.6, f.n, out=0.0, **skin)
            f.block(2.6, f.n, first + st * n - 0.25, first + st * n, 0.0, -1.7, "lrt", **skin)
            for k in range(n):
                y = first + st * k
                f.block(2.6, f.n + 0.0, y - 0.32, y, 0.45, -1.7, "l", **skin)  # slab, a hand's breadth proud of the wall
                f.block(4.5, 4.62, y, y + st - 0.3, -0.5, -1.7, "tb", b=d, **skin)
                for s0, s1, o in ((4.55, f.n - 0.1, 0.38),):
                    p = [f.at(s0, y, o), f.at(s1, y, o)]
                    d.beam(np.add(p[0], (0, 1.05, 0)), np.add(p[1], (0, 1.05, 0)), 0.06, 0.05, color=BLACK, mat=PAINT)
                    f.plane(y + 0.08, y + 1.02, s0, s1, o, b=d, color=(34, 34, 36), mat=LATTICE)
                    S.face(f.p(s0, -0.4), f.p(s0, o)).plane(y + 0.08, y + 1.05, b=d, color=(34, 34, 36), mat=LATTICE)
            # Ground floor
            shopfront(f, 2.7, f.n - 0.1, -0.2, 3.2, 2.6, out=-0.9, level=0.012) if side == 0 else f.plane(-2, first, 2.6, f.n, out=-0.3, **skin)
            f.plane(-2, -0.2, 2.6, f.n, out=-0.3, **skin)
    # Ends: blank cream walls with one column of slots
    for a, c in (((5.4, 33), (-15, 33)), ((-3.4, -33), (17.6, -33))):
        f = S.face(a, c)
        hi = 47.9
        f.cut([box(f.n / 2 + e - 0.5, first + st * k + 0.7, f.n / 2 + e + 0.5, first + st * k + 2.1) for k in range(floors) for e in (-1.1, 1.1)], -2, hi, depth=0.2, behind=dict(win=glass | dict(bay=1.0, storey=1.40625, w=0.96, h=1.36, seed=0.9), color=(200, 196, 184)), **skin)
    # Steps between the strips are walls too
    for rows, sgn in ((west, 1), (east, 1)):
        for (v0, v1, u), (w0, w1, x) in zip(rows, rows[1:]):
            hi = 47.9
            S.face((u, v1), (x, w0)).plane(-2, hi, color=CREAM, mat=CONCRETE)
    hull = [*[(u, v) for v0, v1, u in west for v in (v0, v1)], *[(u, v) for v0, v1, u in east for v in (v0, v1)]]
    r = Polygon(hull)
    low = box(-6, -33, 3.2, -16.6).intersection(r)
    lid(b, r.difference(low), top, color=(186, 184, 178))
    lid(b, low, 43.1, color=(186, 184, 178))
    S.face((3.2, -16.6), (3.2, -33)).plane(43.1, 47.9, **skin)
    S.face((-7.2, -16.6), (3.2, -16.6)).plane(43.1, 47.9, **skin)
    for q in getattr(r, "geoms", [r]):
        upright(b, grow(ccw(q), -0.25), top, 47.9, inward=True, color=(196, 188, 170))
    for r_, y in (((11, -9, 18, 0), 51.6), ((8, 16, 12.4, 23), 50.2)):
        solid(b, rect(*r_), -2 if r_[0] > 10 else 40, y, top_kw={"color": (176, 172, 162)}, **skin)
    equipment(d, rect(-8, -14, 4, 28), top, seed=21, density=1.2, big=False)
    # Entrance hall roof on four legs
    p = (-17.4, -10.4, -7.2, -2.4)
    solid(b, rect(*p), 5.0, 6.7, bottom=True, **skin)
    lid(b, grow(rect(*p), -0.7), 4.98, down=True, color=(226, 214, 184), light=0.05, ao=1.0)
    for u in (-16.9, -7.9):
        for v in (-9.9, -2.9):
            b.box((u, 2.2, -v), (0.9, 5.8, 0.9), skip=("+y", "-y"), **skin)
    f = S.face((-17.4, -2.4), (-17.4, -10.4))
    f.text(4.0, 5.45, "Waterford Plaza", 0.62, 0.06, font="lobster", depth=0.05, color=(110, 104, 98), mat=PAINT)
    f = S.face((-8.7, -2.4), (-8.7, -10.4))
    f.block(2.2, 5.8, -1, 3.3, 0.15, -0.2, **skin)
    shopfront(f, 2.6, 5.4, 0.0, 2.5, 1.4, out=0.17, level=0.03)
    f.text(4.0, 2.72, "200", 0.34, 0.18, font="lora", weight=700, depth=0.03, color=(90, 84, 76))
    S.place(r.buffer(0.01).convex_hull, 48)
    return S


# The Tower at Peabody Place --------------------------------------------------------------------------------------------
def tower():
    """White piers in front of paired windows, glass turrets at the corners, a last storey behind round-headed pilasters."""
    S = Site("tower_peabody_place")
    b, d = S.b, S.d
    skin = {"color": (222, 210, 190), "mat": CONCRETE}
    trim = {"color": (232, 224, 208), "mat": CONCRETE}
    st, first, top = 3.92, 8.2, 59.0
    pane = dict(mull=(0, 0), frame=(60, 64, 68), glass=(22, 34, 46), mirror=0.45, blinds=0.2, level=0.018)
    U, V = 18.6, 24.7
    low, high = first + st * 10, first + st * 12  # the strips of two storeys lie between these
    fronts = [((-10.3, -V), (10.3, -V)), ((U, -16.5), (U, 16.5)), ((10.3, V), (-10.3, V)), ((-U, 16.5), (-U, -16.5))]
    for i, (a, c) in enumerate(fronts):
        f = S.face(a, c)
        # Windows stand in groups: a wide one, pairs, a wide one. Read off the leaning east wall in the 2025 aerial.
        n = 2 if i % 2 == 0 else 4
        gap = (f.n - 2 * 3.6) / n
        at = [(1.75, 2.5), (f.n - 1.75, 2.5)] + [(3.6 + gap * (k + 0.5) + e * gap * 0.225, 1.75) for k in range(n) for e in (-1, 1)]
        piers = [3.6 + gap * k for k in range(n + 1)]
        f.bays(first, low, at, 10, 1.9, 0.35, win=pane | {"seed": 0.21 + 0.1 * i}, **skin)
        f.bays(low, high, at, 1, 2.0, 0.4, sill=0.12, win=pane | dict(mull=(0, 2.9), bar=0.35, seed=0.27 + 0.1 * i), **skin)
        for s in [0.18, *piers, f.n - 0.18]:
            f.block(s - 0.22, s + 0.22, first, high, 0.25, 0.0, "tb", **skin)
        f.rails([first - 0.5, low - 0.3], 0.5, 0.4, **trim)
        f.block(-0.1, f.n + 0.1, high - 0.1, high + 0.5, 0.45, -1.0, **trim)
        # Base of tall openings
        f.grid(-0.2, first - 0.5, n + 1, 1, 1.3, 1.5, 0.8, sill=0.15, win=dict(mull=(1.6, 2.4), frame=(50, 54, 58), glass=(26, 30, 34), use=SHOP, shop=True, level=0.018, seed=0.5 + 0.1 * i), **trim)
        f.plane(FOOT - 1, -0.2, **trim)
        for g in (S.face(f.p(0, -3.0), f.p(0)), S.face(f.p(f.n), f.p(f.n, -3.0))):
            g.plane(FOOT - 1, high + 0.3, **skin)
        # Last storey, set back behind pilasters with round heads
        g = f.sub(0.3, f.n - 0.3, -1.0)
        g.bays(high + 0.5, top + 0.5, [(s - 0.3, w) for s, w in at], 1, 1.3, 0.3, sill=0.3, win=pane | dict(seed=0.33 + 0.1 * i), **trim)
        g.block(0, g.n, top + 0.5, top + 0.75, 0.15, -0.35, **trim)
        for s in piers:
            f.block(s - 0.5, s + 0.5, high + 0.5, top + 0.4, 0.2, -1.1, "b", **trim)
            f.poly(arched(s, 1.0, top + 0.4, top + 1.05, 0.5), 0.2, -1.1, **trim)
        for q in (S.face(g.p(0, -2.0), g.p(0)), S.face(g.p(g.n), g.p(g.n, -2.0))):
            q.plane(high, top + 0.5, **trim)
    # Eight-sided turrets of dark glass, a metre behind the walls between them
    for k, c in enumerate(((-12.95, -19.1), (12.95, -19.1), (12.95, 19.1), (-12.95, 19.1))):
        q = arc(c, 4.7 / np.cos(np.pi / 8), 22.5, 337.5, 7)
        for i, f in enumerate(S.faces(q)):
            if f.o @ np.sign(c) < -0.9:
                f.plane(top, 61.4, **trim)
                continue
            sheer(f, first - 0.4, 61.15, 1.3, st, glass=(16, 30, 44), mirror=0.6, seed=0.6 + 0.05 * k, cell=(i * 3, 0), mull=(0, 0))
            f.rails([first - 0.9 + st * j for j in range(0, 14, 1)], 0.22, 0.1, b=d, color=(60, 66, 72), mat=PAINT)
            f.block(0, f.n, 61.15, 61.45, 0.12, -0.3, **trim)
            f.plane(FOOT - 1, first - 0.4, **trim)
        roof(b, q, 59.1, 2.35, color=(214, 210, 200), wall=trim["color"], mat=CONCRETE, thick=0.4)
    plan = [(-17.6, -14.5), (-8.3, -14.5), (-8.3, -23.7), (8.3, -23.7), (8.3, -14.5), (17.6, -14.5), (17.6, 14.5), (8.3, 14.5), (8.3, 23.7), (-8.3, 23.7), (-8.3, 14.5), (-17.6, 14.5)]
    lid(b, plan, top, color=(206, 202, 194))
    # Machine rooms, with the cooling towers standing in a yard at their south end
    yard = rect(-5.4, -16.2, 5.6, -8.2)
    house = Polygon([(-11.8, -13), (-6.5, -13), (-6.5, -17.2), (6.8, -17.2), (6.8, -6.5), (11.4, -6.5), (11.4, 6.8), (6.5, 6.8), (6.5, 17.3), (-6.5, 17.3), (-6.5, 12.8), (-11.8, 12.8)])
    upright(b, ccw(house), top, 64.1, **skin)
    lid(b, house.difference(Polygon(yard)), 64.1, color=(214, 211, 204))
    upright(b, yard, top + 0.1, 64.1, inward=True, color=(150, 146, 138))
    solid(b, rect(-4.2, -14.6, 3.8, -9.6), top, 62.9, color=(168, 176, 180), mat=METAL)
    for u in (-2.2, 1.8):
        b.lathe([(1.45, 0), (1.45, 0.45), (1.3, 0.45), (1.3, 0.1), (0, 0.1)], center=(u, 62.9, 12.1), sides=16, color=(110, 118, 122), mat=METAL)
    for v0, v1 in ((8.0, 12.8), (-13.0, -8.0)):
        solid(b, rect(-14.4, v0, -11.8, v1), top, 63.0, **skin)
    f = S.face((-11.8, 12.8), (-11.8, -13))
    for s in (9.2, 15.4):  # louvres to the river
        f.plane(60.4, 63.1, s - 2.3, s + 2.3, 0.05, color=(58, 62, 66), mat=CORRUGATED)
        f.rails([61.75], 0.3, 0.12, s - 2.3, s + 2.3, **skin)
    f = S.face((11.4, -6.5), (11.4, 6.8))
    f.plane(60.2, 63.0, 1.4, f.n - 1.4, 0.05, color=(58, 62, 66), mat=CORRUGATED)
    equipment(d, rect(-9, -5, 9, 5), 64.1, seed=31, density=0.7)
    equipment(d, rect(12.5, -6, 16.5, 6), 59.0, seed=32, density=1.4)
    # Low arcades on Main Street and Peabody Place
    for r in ((-22.4, -18, -U, 18), (-12, -28.2, 12, -V)):
        for f in S.faces(r):
            n = max(1, round(f.n / 5))
            if f.n > 5:
                f.cut([arched(s, 3.2, 0, 5.4, 1.2) for s in spread(0, f.n, n, ends=False)], FOOT, 7.2, depth=0.6, **trim)
                f.rails([6.7], 0.5, 0.25, **trim)
            else:
                f.cut([arched(f.n / 2, 2.4, 0, 5.2, 1.0)], FOOT, 7.2, depth=0.6, **trim)
        roof(b, rect(*r), 7.2, 0.7, color=(196, 192, 182), wall=(220, 210, 192))
    S.place([(-U, -14.5), (-17.65, -21), (-10.3, -V), (10.3, -V), (17.65, -21), (U, -14.5), (U, 14.5), (17.65, 21), (10.3, V), (-10.3, V), (-17.65, 21), (-U, 14.5)], 65)
    S.clear([(-22.4, -28), (12, -28), (12, 18), (-22.4, 18)])
    return S


# Peabody Place ---------------------------------------------------------------------------------------------------------
PALE = (208, 203, 193)
PINK = (176, 142, 126)


def mall():
    """The block between Second and B.B. King: big pale walls, a drum with a crown of blue glass and an open lantern."""
    S = Site("peabody_place_mall")
    b, d = S.b, S.d
    pale = {"color": PALE, "mat": CONCRETE}
    stone = {"color": (150, 146, 138), "mat": STONE}
    brick = {"color": PINK, "mat": BRICK}
    pane = dict(mull=(1.5, 1.4), bar=0.045, frame=(170, 174, 176), glass=(34, 46, 58), mirror=0.35, blinds=0.15, level=0.018)
    c, R = np.array([34.0, -45.0]), 17.0
    main = Polygon([(-53, -62), (42, -62), (42, 68), (-53, 68)]).union(Polygon([(42, 24), (52, -20), (42, -20)]))
    # Street walls: brick base with shopfronts, pale panels above, windows cut in 2017
    walls = [((-53, 68), (-53, -62), 0.2, True), ((-53, -62), (24, -62), 0.3, True), ((42, 68), (-53, 68), 0.4, False), ((42, 24), (42, 68), 0.5, True), ((52, -20), (42, 24), 0.6, True)]
    for a, q, seed, shops in walls:
        f = S.face(a, q)
        n = max(2, round(f.n / 9.2))
        w = f.n / n
        top = 24.4
        f.plane(FOOT, 0.6, **stone)
        if shops:
            f.cut([box(k * w + 1.1, 0.6, (k + 1) * w - 1.1, 4.4) for k in range(n)], 0.6, 6.0, depth=0.5, **brick)
            shopfront(f, 0, f.n, 0.6, 4.4, 3.0, out=-0.5, seed=seed, level=0.012)
        else:
            f.plane(0.6, 6.0, **brick)
        f.moulding([(0, 0), (0.25, 0.1), (0.25, 0.5), (0, 0.6)], 6.0, **pale)
        holes = [box((k + 0.5) * w + e - 1.45, y, (k + 0.5) * w + e + 1.45, y + 2.4) for k in range(n) for e in (-1.7, 1.7) for y in (8.2, 13.4)]
        f.cut(holes, 6.0, top + 0.9, depth=0.3, behind=dict(win=pane | dict(bay=2.90625, storey=2.40625, w=2.84, h=2.36, recess=0.04, seed=seed), color=(170, 174, 176)), **pale)
        f.ribs([k * w for k in range(1, n)], 0.6, top, 1.1, 0.3, **pale)
        f.rails([11.7, 17.2, 21.5], 0.25, 0.1, b=d, **pale)
        f.moulding([(0, 0), (0.3, 0.2), (0.45, 0.5), (0.45, 0.8), (0, 0.9)], top + 0.1, **pale)
    white = (222, 221, 218)
    hall = Polygon([(-25, -23), (-25, 24), (-21, 24), (-19, 20), (-14, 18), (-12, 12), (-7, 8), (-4, 2), (2, -1), (6, -5), (12, -8), (19, -10), (27, -12), (35, -14), (33, -23)])
    lid(b, main.difference(hall).difference(shapely.Point(*c).buffer(R - 1.0)), 24.4, color=white)
    for a, q in (((-53, 68), (-53, -62)), ((-53, -62), (24, -62)), ((42, 24), (42, 68)), ((52, -20), (42, 24))):
        f = S.face(q, a)
        f.plane(24.4, 25.3, out=-0.35, color=(196, 192, 184))
    # Glass roof of the old mall hall: a saw of ridges that run to the north-east
    lid(b, hall, 24.2, color=(60, 66, 70))
    t, n = np.array([0.81, 0.586]), np.array([-0.586, 0.81])
    along = np.asarray(hall.exterior.coords) @ n
    for k in np.arange(along.min() - 0.1, along.max(), 4.2):
        for o, (h0, h1) in ((0, (24.6, 26.8)), (2.1, (26.8, 24.6))):
            strip = Polygon([n * (k + o) - t * 80, n * (k + o) + t * 80, n * (k + o + 2.1) + t * 80, n * (k + o + 2.1) - t * 80]).intersection(hall)
            for g in getattr(strip, "geoms", [strip]):
                if g.is_empty or g.geom_type != "Polygon" or g.area < 0.5:
                    continue
                r = ccw(g)
                y = lambda p: h0 + (h1 - h0) * ((p @ n) - k - o) / 2.1
                v = [up(p, y(p)) for p in r]
                b.flat(v, [tuple(range(len(v)))], color=(40, 66, 92), mat=GLASS)
    # Raised cinema box in the north-west and plant
    for r, y, kw in (((-55.6, 38, -24, 68), 30.4, pale), ((-55.6, 27, -45, 38), 29.4, pale), ((-22, 28, -4, 36), 27.6, pale), ((-1, 24, 11, 33), 27.4, pale)):
        solid(b, rect(*r), 24.4 if r[0] > -30 else 6.0, y, top_kw={"color": white}, **kw)
    for f in S.faces((-55.6, 38, -24, 68))[2:]:
        f.moulding([(0, 0), (0.3, 0.2), (0.4, 0.5), (0.4, 0.7), (0, 0.8)], 30.4, **pale)
        f.rails([12.5, 18.5, 24.4], 0.2, 0.08, b=d, **pale)
    solid(b, rect(-2, 50, 43, 68.2), 24.4, 24.42, color=white)
    equipment(d, rect(-50, -58, 8, -28), 24.4, seed=41, density=0.9)
    equipment(d, rect(-52, -20, -28, 24), 24.4, seed=42, density=0.8)
    equipment(d, rect(12, 0, 38, 60), 24.4, seed=43, density=0.9)
    equipment(d, rect(-50, 40, -28, 66), 30.4, seed=44, density=0.6)
    # The drum: stone foot, loggia, ribbon of windows, pairs of windows, crown of blue glass, open ring on pilasters
    turn = lambda r, a0=-125, a1=75, n=20: arc(c, r, a0, a1, n)
    blue = dict(bay=2.96875, storey=5.0, w=2.95, h=4.95, mull=(1.48, 0), bar=0.03, frame=(120, 150, 170), glass=(66, 104, 132), mirror=0.75, blinds=0.0, recess=0.02, level=0.012)
    outer = turn(R + 4.6, -100, 62, 18)
    for i, (p, q) in enumerate(zip(outer, outer[1:])):
        f = S.face(p, q)
        post = i % 3 == 0
        f.plane(FOOT, 0.5, **stone)
        if i % 3 != 1:
            f.cut([box(0.5, 0.5, f.n - 0.5, 3.6)], 0.5, 4.8, depth=0.4, behind=dict(win=dict(bay=2.0, storey=3.125, w=1.95, h=3.0, mull=(0, 2.2), frame=INK, glass=(26, 30, 34), use=SHOP, shop=True, level=0.012, seed=0.3), color=INK), **stone)
        else:
            f.plane(0.5, 4.8, **stone)
        f.plane(4.8, 5.9, **pale)
        f.block(0, f.n, 9.6, 11.0, 0.15, -0.6, **pale)
        f.ribs([0.0], 4.8, 9.6, 1.5 if post else 0.45, 0.1, -0.6, "tb", **pale)
    lid(b, Polygon([*outer, *turn(R, -100, 62, 18)[::-1]]), 4.9, color=(150, 148, 142))
    lid(b, Polygon([*outer, *turn(R, -100, 62, 18)[::-1]]), 11.0, color=PALE)
    lid(b, Polygon([*outer, *turn(R, -100, 62, 18)[::-1]]), 9.6, down=True, color=PALE)
    q = turn(R)
    for i, (p, r) in enumerate(zip(q, q[1:])):
        f = S.face(p, r)
        f.plane(4.8, 9.6, win=pane | dict(bay=3.0, storey=4.8125, w=2.9, h=4.4, mull=(1.0, 1.5), seed=0.71), cols=1, rows=1, cell=(i, 0), color=(120, 124, 126))
        f.plane(11.0, 11.4, **pale)
        f.plane(11.4, 14.4, out=-0.25, win=pane | dict(bay=3.0, storey=3.0, w=2.98, h=2.9, mull=(1.0, 0), seed=0.73), cols=1, rows=1, cell=(i, 2), color=(120, 124, 126))
        f.block(0, f.n, 14.4, 15.6, 0.12, -0.25, "lr", **pale)
        f.cut([box(0.25, 16.6, f.n - 0.25, 19.2)], 15.6, 22.2, depth=0.3, behind=dict(win=pane | dict(bay=2.5, storey=2.59375, w=2.45, h=2.5, mull=(0.83, 1.3), seed=0.77), color=(120, 124, 126)), **pale)
        if i % 2:
            f.block(f.n / 2 - 0.3, f.n / 2 + 0.3, 20.4, 21.1, 0.02, 0.0, "tb", b=d, color=(60, 66, 72))
        f.moulding([(0, 0), (0.4, 0.2), (0.6, 0.5), (0.6, 0.8), (0, 0.9)], 21.9, ends=False, **pale)
        f.plane(22.7, 27.0, win=blue | {"seed": 0.8}, cols=1, rows=1, cell=(i, 9), color=(120, 150, 170))
        if i % 3 == 0:
            f.block(-0.65, 0.65, 11.0, 27.3, 0.5, -0.2, **pale)
        f.block(0, f.n, 27.2, 27.9, 0.75, -1.3, **pale)
    lid(b, arc(c, R - 0.2, 0, 352, 44), 26.2, color=white)
    upright(b, arc(c, R - 0.3, 0, 352, 44), 24.4, 27.2, color=PALE, mat=CONCRETE)
    # Entrance bay with the lantern: an octagon of two open storeys on a tall base
    o = np.array([47.0, -17.0])
    base = arc(o, 7.4, 22.5, 337.5, 7)
    for i, f in enumerate(S.faces(base)):
        f.plane(FOOT, 5.0, **stone)
        f.cut([box(f.n / 2 - 1.8, 16.2, f.n / 2 + 1.8, 20.0), *[box(f.n / 2 + e - 0.65, y, f.n / 2 + e + 0.65, y + 3.4) for e in (-1.2, 1.2) for y in (5.6, 10.6)]], 5.0, 24.6, depth=0.4, behind=dict(win=pane | dict(bay=1.3, storey=3.40625, w=1.25, h=3.3, mull=(0, 1.7), seed=0.83, mirror=0.5), color=(120, 124, 126)), **pale)
        f.block(-0.6, 0.6, 0, 24.6, 0.35, -0.3, "tb", **pale)
        f.moulding([(0, 0), (0.4, 0.2), (0.7, 0.6), (0.7, 1.0), (0, 1.1)], 24.4, **pale)
    lid(b, base, 25.4, color=PALE)
    pillars = arc(o, 5.4, 22.5, 337.5, 7)
    for y0, y1, r, w in ((25.4, 34.6, 5.4, 1.15), (35.8, 40.4, 4.7, 0.85)):
        for k, p in enumerate(arc(o, r, 22.5, 337.5, 7)):
            yaw = -np.radians(22.5 + 45 * k)
            b.box(up(p, (y0 + y1) / 2), (w, y1 - y0, w), yaw=yaw, skip=("-y", "+y"), **pale)
        for rr, h0, h1 in ((r + 1.3, y1, y1 + 0.5), (r + 0.9, y1 + 0.5, y1 + 1.2)):
            g = Polygon(arc(o, rr, 22.5, 337.5, 7)).difference(Polygon(arc(o, r - 1.2, 22.5, 337.5, 7)))
            for q_ in (np.asarray(g.exterior.coords)[:-1],):
                upright(b, q_, h0, h1, **pale)
            upright(b, arc(o, r - 1.2, 22.5, 337.5, 7), h0, h1, inward=True, **pale)
            lid(b, g, h1, color=PALE)
            lid(b, g, h0, down=True, color=PALE)
    for a in range(4):  # the stair or cage that shows inside
        d.beam(up(o + arc((0, 0), 1.6, 45 + 90 * a, 46 + 90 * a, 1)[0], 25.4), up(o + arc((0, 0), 1.6, 45 + 90 * a, 46 + 90 * a, 1)[0], 34.6), 0.16, 0.16, up=(1, 0, 0), color=(150, 150, 146), mat=PAINT)
    for y in (27.5, 30, 32.5):
        q_ = arc(o, 1.6, 45, 315, 3)
        for p, r in zip(q_, np.roll(q_, -1, 0)):
            d.beam(up(p, y), up(r, y), 0.12, 0.12, color=(150, 150, 146), mat=PAINT)
    # Stairs up to the terrace from the corner of Peabody Place
    for k in range(12):
        solid(b, rect(48.5 + 0.38 * k, -27.5, 48.9 + 0.38 * k + 0.02, -23.5), FOOT, 4.8 - 0.4 * k, color=(150, 146, 138), mat=STONE)
    # Bridges over B.B. King to the garage: white trusses with glass
    for v0, v1, x0, x1, y0, y1 in ((29.5, 42.5, 41.5, 66.5, 7.2, 12.2), (-19.5, -13.2, 53.0, 66.5, 7.4, 13.2)):
        for f in (S.face((x0, v0), (x1, v0)), S.face((x1, v1), (x0, v1))):
            sheer(f, y0 + 0.7, y1 - 0.8, 2.6, y1 - y0 - 1.5, glass=(50, 66, 74), mirror=0.3, seed=0.87, level=0.012, frame=(196, 196, 190))
            f.rails([y0, y1 - 0.8], 0.8, 0.18, **pale)
            k = max(2, round(f.n / 4.5))
            for j in range(k):
                a, q_ = (y0 + 0.6, y1 - 0.6) if j % 2 else (y1 - 0.6, y0 + 0.6)
                d.beam(f.at(f.n * j / k, a, 0.2), f.at(f.n * (j + 1) / k, q_, 0.2), 0.22, 0.18, color=(214, 212, 204), mat=PAINT)
            f.ribs(np.linspace(0, f.n, k + 1), y0 + 0.6, y1 - 0.6, 0.22, 0.26, b=d, color=(214, 212, 204), mat=PAINT)
        lid(b, rect(x0, v0, x1, v1), y1, color=(196, 196, 190))
        lid(b, rect(x0, v0, x1, v1), y0, down=True, color=(150, 150, 146))
    S.place([*main.exterior.coords[:-1]], 25)
    S.clear(arc(c, R + 5, 0, 345, 23))
    return S


def pembroke():
    """Two painted warehouse fronts, on Main and on Front Street, with a taller block of flats between them."""
    S = Site("pembroke_square")
    b, d = S.b, S.d
    paint = {"color": (186, 152, 132), "mat": BRICK}
    trim = {"color": (212, 196, 172), "mat": STONE}
    red, green, gold = (128, 44, 34), (44, 82, 70), (206, 166, 74)
    sash = dict(bay=1.5, storey=2.625, w=1.46, h=2.58, mull=(0.49, 0.86), bar=0.05, frame=red, glass=(40, 50, 56), blinds=0.35, recess=0.04, use=FLATS)
    for a, c, left in (((50, -17), (50, 18), True), ((-50, 18.5), (-50, -18.5), False)):
        f = S.face(a, c)
        w = f.n / 3
        for part in range(3):
            s0 = part * w
            old = part == (0 if left else 2)
            top = (21.8 if left else 21.6) if old else 23.0 if left else 21.8
            at = [s0 + w * (k + 0.5) / 4 * 0.88 + w * 0.06 for k in range(4)]
            holes = [box(s - 0.75, 6.5, s + 0.75, 9.5) for s in at] + [box(s - 0.72, 15.4, s + 0.72, 17.8) for s in at]
            holes += [arched(s, 1.5, 10.9, 14.0, steps=6) if old else box(s - 0.75, 10.9, s + 0.75, 13.7) for s in at]
            f.cut(holes, 5.4, top, s0, s0 + w, depth=0.3, behind=dict(win=sash | {"seed": 0.2 + 0.1 * part}, color=red), **paint)
            f.block(s0 - 0.45 if part else s0, s0 + 0.45, 5.4, top, 0.22, 0.0, "tb", **paint)
            for y in (5.4, 10.2, 14.9):
                f.rails([y], 0.28, 0.14, s0, s0 + w, b=d, **trim)
            for s in at:
                f.block(s - 0.95, s + 0.95, 6.3, 6.5, 0.14, b=d, **trim)
                f.block(s - 0.95, s + 0.95, 15.2, 15.4, 0.14, b=d, **trim)
                if old:
                    f.poly(arched(s, 2.3, 12.9, 14.45, steps=8).difference(arched(s, 1.56, 12.8, 14.03, steps=8)), 0.2, 0.0, b=d, **trim)
                    f.block(s - 0.8, s + 0.8, 9.62, 10.1, 0.06, b=d, color=(196, 170, 148))
                    f.block(s - 0.55, s + 0.55, 19.3, 19.8, 0.03, b=d, color=red)
                else:
                    f.poly(arched(s, w / 4.4, 9.55, 10.25, 0.5, 6).difference(arched(s, w / 4.4 - 0.3, 9.5, 10.08, 0.45, 6)), 0.14, 0.0, b=d, **trim)
                    f.disc(s + w * 0.11, 10.0, 0.16, 0.18, color=red)
                    f.block(s - 0.85, s + 0.85, 13.75, 14.3, 0.1, b=d, **trim)
                    f.disc(s, 14.55, 0.14, 0.16, color=red)
                    f.block(s - 0.35, s + 0.35, 20.3, 20.8, 0.02, b=d, color=(70, 44, 38))
            f.moulding([(0, 0), (0.2, 0.05), (0.4, 0.35), (0.4, 0.6), (0, 0.65)], top - 0.6 if not old else top - 1.2, s0, s0 + w, **(paint if not old else trim))
            # Shopfronts between cast-iron posts, canvas above them
            shopfront(f, s0 + 0.5, s0 + w - 0.5, 0.7, 4.5, 2.7, out=-0.45, color=red, seed=0.35 + part * 0.1, level=0.022)
            f.block(s0, s0 + w, 4.5, 5.4, 0.1, -0.45, "lrt", color=green, mat=PAINT)
            f.block(s0, s0 + w, FOOT, 0.7, 0.0, -0.45, "lrb", color=green, mat=PAINT)
            f.ribs(np.linspace(s0 + 0.3, s0 + w - 0.3, 5), 0.0, 4.5, 0.32, 0.12, -0.3, "tb", color=(86, 130, 114), mat=PAINT)
            if left:
                for k in range(4):
                    q = s0 + 0.5 + (w - 0.8) * k / 4
                    if part != 1 or k in (0, 3):
                        f.awning(q, q + (w - 0.8) / 4 - 0.25, 4.4, 1.2, 0.8, False, (216, 210, 198), valance=0.02)
                        f.block(q, q + (w - 0.8) / 4 - 0.25, 3.36, 3.62, 1.22, 1.2, b=d, color=green)
        if left:
            f.block(w + 0.9, 2 * w - 0.9, 4.45, 5.75, 0.35, 0.0, color=(24, 34, 30), mat=PAINT)
            f.text(1.5 * w, 5.05, "PEMBROKE SQUARE", 0.46, 0.37, font="cinzel", weight=700, depth=0.03, color=gold, mat=PAINT)
            f.text(1.5 * w, 4.62, "AT PEABODY PLACE", 0.24, 0.37, font="cinzel", weight=700, depth=0.02, color=gold, mat=PAINT)
    wall = {"color": (176, 146, 130), "mat": BRICK}
    plain = dict(bay=3.4, storey=4.4, w=1.5, h=2.3, mull=(0.75, 1.15), frame=(190, 180, 160), glass=(40, 48, 54), blinds=0.4, recess=0.2, use=FLATS)
    for a, c, y0, y1 in (((-50, -18.5), (-5, -18.5), 21.9, 0.13), ((-5, 18.5), (-50, 18.5), 21.9, 0.23), ((22, -17), (50, -17), 23.4, 0.33), ((50, 18), (22, 18), 23.4, 0.43)):
        S.face(a, c).plane(FOOT - 1, 5.4, **wall).plane(5.4, y0, win=plain | {"seed": y1}, rows=4, **wall)
    roof(b, rect(-50, -18.5, -5, 18.5), 20.9, 0.9, color=(196, 196, 194), wall=(168, 140, 124), coping=(190, 176, 156))
    lid(b, rect(22, -17, 50, 18), 20.9, color=(196, 196, 194))
    upright(b, rect(22.35, -16.65, 49.65, 17.65), 20.9, 23.4, inward=True, color=(168, 140, 124), mat=BRICK)
    for r, y in (((22, -17, 50.1, -16.6), 23.4), ((22, 17.6, 50.1, 18), 23.4), ((49.6, -17, 50.1, 18), 23.05), ((-50.1, -18.5, -49.6, 18.5), 21.85)):
        solid(b, rect(*r), y - 0.12, y + 0.05, color=(190, 176, 156), mat=STONE)
    equipment(d, rect(-48, -16, -8, 16), 20.9, seed=51, density=1.0)
    equipment(d, rect(24, -15, 48, 16), 20.9, seed=52, density=0.8)
    # The tall middle
    stucco = {"color": (206, 192, 172), "mat": CONCRETE}
    flat = dict(bay=3.4, storey=3.2, w=2.1, h=1.7, mull=(1.05, 0), frame=(214, 208, 196), glass=(36, 44, 50), blinds=0.5, recess=0.15, use=FLATS)
    for r, y0, y1 in (((-5, -18, 22, 18.4), 0.0, 34.9), ((-5, 9, 22, 18.5), 34.9, 39.9), ((3, -18.2, 18, -10), 34.9, 43.4), ((5, -10, 15, 7), 34.9, 41.0)):
        for i, f in enumerate(S.faces(r)):
            f.plane(y0 if y0 else FOOT, y1 + 0.8, win=flat | {"seed": 0.5 + 0.07 * i}, **stucco)
            f.moulding([(0, 0), (0.25, 0.1), (0.25, 0.45), (0, 0.5)], y1 + 0.35, **stucco)
        roof(b, rect(*r), y1, 0.8, color=(190, 190, 188), wall=(196, 184, 166))
    f = S.face((22, 18.45), (-5, 18.45))
    for k in range(8):  # balconies towards Gayoso Avenue
        for s in (3.4, 10.2, 17.0, 23.6):
            f.block(s - 1.5, s + 1.5, 6.0 + 3.4 * k, 6.18 + 3.4 * k, 1.3, b=d, **stucco)
            f.sub(s - 1.5, s + 1.5, 1.25).plane(6.2 + 3.4 * k, 7.15 + 3.4 * k, b=d, color=(60, 62, 64), mat=LATTICE)
    solid(b, rect(2, -32, 18, -18), FOOT, 23.0, top_kw={"color": (190, 190, 188)}, **wall)
    # Glass barrel vault over the passage to Main Street
    iron = {"color": (40, 84, 74), "mat": PAINT}
    k = np.radians(np.linspace(0, 180, 11))
    line = [(-23.5 + 3.5 * np.cos(a), 8.6 + 3.3 * np.sin(a)) for a in k]
    for (v0, y0), (v1, y1) in zip(line, line[1:]):
        b.flat([(29, y0, -v0), (58, y0, -v0), (58, y1, -v1), (29, y1, -v1)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=(120, 170, 160), mat=GLASS)
    for u in np.linspace(29, 58, 9):
        for (v0, y0), (v1, y1) in zip(line, line[1:]):
            b.beam((u, y0 + 0.05, -v0), (u, y1 + 0.05, -v1), 0.16, 0.16, **iron)
        for v in (-27, -20):
            b.box((u, 3.6, -v), (0.3, 10.2, 0.3), skip=("+y", "-y"), **iron)
    for v in (-27, -20):
        b.beam((29, 8.5, -v), (58, 8.5, -v), 0.35, 0.4, **iron)
    S.place(rect(-50, -18.5, 50, 18.5), 40)
    S.clear([(2, -32), (18, -32), (18, -18), (2, -18)])
    return S


def place_garage():
    S = Site("peabody_place_garage")
    b, d = S.b, S.d
    cream = {"color": (198, 184, 156), "mat": CONCRETE}
    red = {"color": (142, 74, 56), "mat": BRICK}
    dark = dict(deck=True, use=PARKING, frame=(150, 140, 120), mull=(0, 0))
    ring = [(-79, 7), (-71, -37), (33, -37), (33, -31), (79, -31), (79, 35), (-79, 37)]
    fronts = {}
    for i, f in enumerate(S.faces(ring)):
        fronts[i] = f
        n = max(1, round(f.n / 9.4))
        w = f.n / n
        if f.n < 8:
            f.plane(FOOT, 15.6, **cream)
            continue
        f.plane(FOOT - 1, 0.0, **cream)
        for k in range(n):
            m = 4
            q = (w - 1.8) / m
            at = [(k * w + 0.9 + q * (j + 0.5), q - 0.45) for j in range(m)]
            f.bays(0.0, 12.6, at, 4, 1.7, 0.45, k * w, (k + 1) * w, sill=0.62, win=dark | {"seed": 0.2 + 0.05 * i}, cell=(k * 4, 0), **cream)
            f.block(k * w - (0.55 if k else 0), k * w + 0.55, 0, 13.4, 0.22, 0.0, "tb", **cream)
        f.plane(12.6, 15.6, **cream)
        f.rails([12.9], 0.25, 0.12, b=d, **cream)
        f.moulding([(0, 0), (0.16, 0.05), (0.24, 0.2), (0.24, 0.35), (0, 0.4)], 15.2, **cream)
    # The bay of the entrance, with a shallow arched pediment, looks at Handy Park
    s = S.face(ring[1], ring[2])
    for m in (64.0,):
        s.poly(arched(m, 17.5, 15.4, 18.6, 2.6, 14), 0.3, -0.6, b=b, **cream)
        s.poly(arched(m, 18.3, 15.9, 19.0, 2.8, 14).difference(arched(m, 17.4, 15.0, 18.55, 2.6, 14)), 0.45, -0.6, b=b, **cream)
        s.block(m - 6.4, m + 6.4, 0.0, 3.0, 0.08, 0.02, "lrtb", color=(20, 22, 24))
        s.block(m - 4.6, m + 4.6, 3.1, 4.2, 0.35, 0.0, color=(58, 112, 98), mat=PAINT)
        s.text(m, 3.45, "PEABODY PLACE PARKING", 0.42, 0.37, font="cabin", weight=700, depth=0.02, color=(226, 216, 190), mat=PAINT, light=0.05)
    lid(b, ring, 14.4, holes=[rect(33, 0, 70, 18.5), rect(33, -30.8, 70, -19)], color=(140, 138, 132), mat=CONCRETE, light=0.0012)
    for r in ((33, 0, 70, 18.5), (33, -30.8, 70, -19)):  # ramps between the decks
        b.flat([up((r[0], r[1]), 14.4), up((r[2], r[1]), 11.0), up((r[2], r[3]), 11.0), up((r[0], r[3]), 14.4)], [(0, 1, 2, 3)], color=(128, 126, 120), mat=CONCRETE)
        upright(b, rect(*r), 11.0, 14.4, inward=True, color=(150, 146, 136))
    upright(b, grow(ring, -0.3), 14.4, 15.6, inward=True, color=(186, 174, 150))
    sweep(b, ccw(ring), [(-0.3, 0), (-0.3, 0.06), (0.05, 0.06), (0.05, 0)], 15.6, **cream)
    for v in (-28, -12, -6, 10, 24):  # stall lines
        for u in np.arange(-66, 78, 2.7):
            if not (32 < u < 71 and (-1 < v + 5 and v < 19 and v > -8 or v < -18)):
                lid(d, rect(u, v, u + 0.12, v + 5), 14.43, color=(206, 204, 196))
    # Brick stair towers, two of them with arched white roofs
    for r, y in (((-59, 33.6, -45, 38), 17.5), ((13, 33.4, 21, 38), 18.2), ((68, 33.2, 76, 38), 18.2), ((-79.4, 0, -72, 7), 17.4), ((-78, -16, -70, -9), 17.4), ((13, -40.4, 21, -35.6), 18.2)):
        for i, f in enumerate(S.faces(r)):
            if i == 0 and r[1] < -30 or i == 2 and r[3] > 37:  # open landings towards the street
                k = f.n / 2
                f.cut([box(k - 1.5, 1.0 + 3.3 * j, k + 1.5, 3.4 + 3.3 * j) for j in range(5)], FOOT, y, depth=1.2, behind=dict(color=(60, 58, 54)), **red)
                for j in range(4):
                    a, q = (k - 1.4, k + 1.4) if j % 2 else (k + 1.4, k - 1.4)
                    d.beam(f.at(a, 1.0 + 3.3 * j, -0.7), f.at(q, 4.2 + 3.3 * j, -0.7), 0.3, 0.5, color=(170, 160, 140), mat=CONCRETE)
            else:
                f.plane(FOOT, y, **red)
            f.rails([y - 0.5], 0.35, 0.14, **cream)
        if r[0] < -69:
            k = np.radians(np.linspace(0, 180, 9))
            m, h = (r[1] + r[3]) / 2, (r[3] - r[1]) / 2 + 0.4
            line = [(m + h * np.cos(a), y + 0.1 + 1.7 * np.sin(a)) for a in k]
            for (v0, y0), (v1, y1) in zip(line, line[1:]):
                b.flat([(r[0] - 0.5, y0, -v0), (r[2] + 0.5, y0, -v0), (r[2] + 0.5, y1, -v1), (r[0] - 0.5, y1, -v1)], [(0, 1, 2, 3)], color=(206, 206, 200), mat=PAINT)
            for u, flip in ((r[0], True), (r[2], False)):
                v = [(u, q, -p) for p, q in line]
                g = tuple(range(len(v)))
                b.flat(v, [g if flip else g[::-1]], color=(206, 206, 200), mat=PAINT)
        else:
            roof(b, rect(*r), y - 0.4, 0.4, color=(150, 146, 138), wall=red["color"], mat=BRICK, coping=cream["color"])
    # Shops along B.B. King and Peabody Place: two storeys of brick with stone bands and green canopies
    shop = (-71, -47, -14, -37)
    green = {"color": (38, 78, 66), "mat": PAINT}
    for i, f in enumerate(S.faces(shop)):
        if i == 2:
            continue
        n = max(1, round(f.n / 6.3))
        w = f.n / n
        f.plane(FOOT, 0.4, **red)
        f.cut([box(k * w + 0.8, 0.4, (k + 1) * w - 0.8, 4.0) for k in range(n)], 0.4, 5.2, depth=0.5, **red)
        shopfront(f, 0, f.n, 0.4, 4.0, 3.1, out=-0.5, seed=0.61, level=0.02)
        f.cut([box((k + 0.5) * w + e - 0.75, 6.4, (k + 0.5) * w + e + 0.75, 8.8) for k in range(n) for e in (-1.9, 0, 1.9)], 5.2, 10.9, depth=0.3, behind=dict(win=dict(bay=1.5, storey=2.40625, w=1.45, h=2.35, mull=(0, 1.2), frame=(34, 60, 52), glass=(30, 38, 42), recess=0.03, blinds=0.2, seed=0.66), color=(34, 60, 52)), **red)
        for y in (5.2, 9.5):
            f.rails([y], 0.35, 0.12, **cream)
        f.rails([10.6], 0.35, 0.25, back=-0.3, **cream)
        f.ribs([k * w for k in range(1, n)], 0.0, 10.6, 0.8, 0.18, **red)
        for k in range(0, n, 2):
            d.beam(f.at((k + 0.5) * w - 2.6, 4.3, 1.8), f.at((k + 0.5) * w + 2.6, 4.3, 1.8), 0.16, 0.16, **green)
            f.block((k + 0.5) * w - 2.7, (k + 0.5) * w + 2.7, 4.35, 4.5, 1.9, b=d, **green)
            for e in (-2.4, 2.4):
                d.beam(f.at((k + 0.5) * w + e, 4.45, 1.8), f.at((k + 0.5) * w + e * 0.6, 7.6, 0.05), 0.06, 0.06, **green)
    lid(b, rect(*shop), 10.4, color=(150, 150, 146))
    k = np.radians(np.linspace(0, 180, 11))  # green barrel roof over the corner
    line = [(-42 + 5.4 * np.cos(a), 10.9 + 2.6 * np.sin(a)) for a in k]
    for (v0, y0), (v1, y1) in zip(line, line[1:]):
        b.flat([(-71.6, y0, -v0), (-60, y0, -v0), (-60, y1, -v1), (-71.6, y1, -v1)], [(0, 1, 2, 3)], color=(44, 88, 74), mat=CORRUGATED)
    for u, flip in ((-71.4, True), (-60.2, False)):
        v = [(u, q, -p) for p, q in line]
        g = tuple(range(len(v)))
        b.flat(v, [g if flip else g[::-1]], color=(60, 92, 92), mat=GLASS)
    for u in range(-60, 70, 32):
        b.tube([(u, 14.4, 3.0), (u, 21.0, 3.0)], 0.1, sides=5, color=(110, 112, 114), mat=PAINT)
        for e in (-0.7, 0.7):
            d.box((u + e, 21.0, 3.0), (0.8, 0.16, 0.4), color=(90, 92, 94), mat=PAINT)
            d.box((u + e, 20.9, 3.0), (0.7, 0.06, 0.32), color=(255, 240, 214), mat=LAMP, light=5.0)
    S.place([*ring[:1], (-73, -47), (-14, -47), *ring[2:]], 16)
    return S


if __name__ == "__main__":
    for fn in (autozone_hq, autozone_garage, waterford, tower, mall, pembroke, place_garage):
        s = fn()
        print(s.id, sum(len(i) for i in s.b.i), sum(len(i) for i in s.d.i))
