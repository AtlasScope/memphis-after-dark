"""The block between Front and Main Street: Pembroke Square with its glass passage, Gayoso House's front on Main, the Majestic.

Masses, roofs and the glass vaults were read off the 2017 lidar. The two fronts of Pembroke Square and the passage follow a
photograph each, their heights worked out from the vanishing points; Gayoso House and the Majestic share one taken at dusk,
which is also the record of their lights. Metres above 82.4 m NAVD88: Main Street lies 1.5 m lower, Front Street 2.4 m higher.
"""
from kit import *

MAIN = -1.5  # the pavement of Main Street
GREEN = (40, 74, 68)
GOLD = (206, 166, 74)
STONE_ = (188, 174, 148)
SASH = dict(bay=1.5, storey=2.625, w=1.46, h=2.58, mull=(0.49, 0.86), bar=0.05, glass=(40, 50, 56), blinds=0.35, recess=0.04, use=FLATS)


def front_street(S):
    """Three painted warehouse fronts, 24 m over a pavement that climbs from north to south."""
    b, d = S.b, S.d
    paint, mauve = {"color": (190, 154, 138), "mat": BRICK}, {"color": (150, 124, 116), "mat": BRICK}
    trim = {"color": (212, 196, 172), "mat": STONE}
    red = (128, 44, 34)
    f = S.face((-50.2, 18.5), (-50.2, -18.5))
    cuts = [0.0, 12.1, 24.55, 37.0]
    for part, (s0, s1) in enumerate(zip(cuts, cuts[1:])):
        w, old = s1 - s0, part == 0
        wall, top = (mauve, 22.6) if old else (paint, 24.1)
        at = [s0 + w * (0.06 + 0.88 * (k + 0.5) / 4) for k in range(4)]
        rows = [(8.1, 11.1), (12.8, 15.6), (17.35, 19.35)] if old else [(8.4, 11.25), (13.05, 15.8), (17.4, 19.75)]
        half = 0.76 if old else 0.87
        holes = [arched(s, 2 * half, a, c, steps=6) if old and k == 1 else box(s - half, a, s + half, c) for s in at for k, (a, c) in enumerate(rows)]
        f.cut(holes, 7.0, top, s0, s1, depth=0.3, behind=dict(win=SASH | dict(frame=(196, 184, 160) if old else red, seed=0.2 + 0.1 * part), color=red), **wall)
        f.block(s0 - 0.45 if part else s0, s0 + 0.45, 3.0, top, 0.22, 0.0, "tb", **wall)
        for y in (7.95, 12.75, 17.1):
            f.rails([y], 0.26, 0.14, s0, s1, b=d, **trim)
        for s in at:
            if old:
                f.poly(arched(s, 2.5, 14.5, 16.15, steps=8).difference(arched(s, 1.58, 14.4, 15.63, steps=8)), 0.2, 0.0, b=d, **(mauve | {"color": (128, 104, 98)}))
                f.block(s - 0.85, s + 0.85, 11.65, 12.35, 0.06, b=d, color=(170, 140, 128), mat=BRICK)
                f.block(s - 0.85, s + 0.85, 11.1, 11.4, 0.1, b=d, **trim)
                f.block(s - 0.6, s + 0.6, 21.45, 21.85, 0.03, b=d, color=red)
            else:
                f.poly(arched(s, w / 4.4, 11.7, 12.6, 0.6, 6).difference(arched(s, w / 4.4 - 0.34, 11.6, 12.38, 0.55, 6)), 0.16, 0.0, b=d, **trim)
                f.block(s - 1.15, s + 1.15, 16.0, 16.7, 0.14, b=d, **trim)
                f.disc(s, 16.35, 0.2, 0.2, color=(170, 80, 60))
                for e in (-1.3, 1.3):
                    f.block(s + e - 0.12, s + e + 0.12, 15.5, 16.95, 0.18, b=d, **trim)
                    f.disc(s + e, 16.6, 0.13, 0.24, color=red)
        if old:
            f.moulding([(0, 0), (0.2, 0.05), (0.4, 0.35), (0.4, 0.55), (0, 0.6)], 20.5, s0, s1, **trim)
            f.moulding([(0, 0), (0.12, 0.1), (0.2, 0.4), (0.2, 0.5), (0, 0.5)], 22.05, s0, s1, **mauve)
        else:
            for k in (0, 2):  # one flat arch over two windows, a straight moulding on the last front
                m = (at[k] + at[k + 1]) / 2
                if part == 1:
                    f.poly(arched(m, w * 0.47, 19.95, 21.35, 0.8, 8).difference(arched(m, w * 0.47 - 0.5, 19.9, 21.05, 0.75, 8)), 0.16, 0.0, b=b, **trim)
                f.block(m - 0.5, m + 0.5, 22.3, 22.85, 0.03, b=d, color=(60, 40, 36))
            if part == 2:
                f.rails([20.9], 0.25, 0.16, s0, s1, b=d, **trim)
            f.rails([23.9], 0.2, 0.15, s0, s1, back=-0.3, **trim)
        # Shops between posts of cast iron, canvas over them, a door of wood in the middle
        iron = {"color": (86, 130, 114), "mat": PAINT}
        f.cut([box(s0 + 0.55, 3.2, s1 - 0.5, 6.8)], FOOT, 7.0, s0, s1, depth=0.5, behind=dict(win=dict(bay=2.75, storey=3.59375, w=2.6, h=3.4, mull=(1.3, 2.4), bar=0.08, frame=red, glass=(28, 32, 34), use=SHOP, shop=True, level=0.022, seed=0.35 + part * 0.1), color=red), color=(74, 104, 98), mat=PAINT)
        f.ribs(np.linspace(s0 + 0.45, s1 - 0.4, 5), 1.0, 7.0, 0.34, 0.1, -0.4, "tb", **iron)
        f.block(s0, s1, 6.8, 7.05, 0.16, 0.0, "", **iron)
        for k in range(4):
            q = s0 + 0.6 + (w - 1.0) * k / 4
            if part == 1 and k in (1, 2):
                continue
            f.awning(q, q + (w - 1.0) / 4 - 0.25, 6.2, 1.2, 0.75, False, (216, 210, 198), valance=0.02)
            f.block(q, q + (w - 1.0) / 4 - 0.25, 5.2, 5.46, 1.22, 1.2, b=d, color=(30, 96, 78))
    s = (cuts[1] + cuts[2]) / 2
    f.block(s - 5.3, s + 5.3, 7.08, 7.95, 0.2, 0.0, color=(172, 134, 116), mat=BRICK)
    f.text(s, 7.5, "PEMBROKE SQUARE", 0.48, 0.22, font="cinzel", weight=700, depth=0.05, color=GOLD, mat=PAINT)
    f.text(s, 7.16, "AT PEABODY PLACE", 0.23, 0.22, font="cinzel", weight=700, depth=0.03, color=GOLD, mat=PAINT)
    for e in (-4.7, 4.7):  # plates with half a sun
        f.block(s + e - 0.55, s + e + 0.55, 7.12, 7.92, 0.26, 0.2, b=d, color=(150, 118, 54), mat=PAINT)
        f.poly(shapely.Point(s + e, 7.25).buffer(0.34, quad_segs=5).intersection(box(s + e - 1, 7.25, s + e + 1, 9)), 0.29, b=d, color=GOLD, mat=PAINT)
    f.sub(s - 2.9, s + 2.9, 0.12).plane(3.0, 6.75, win=dict(bay=1.4375, storey=3.75, w=1.36, h=3.6, mull=(0.68, 2.5), bar=0.1, frame=(150, 52, 30), glass=(34, 30, 28), use=OFFICE + ONE_ROOM, shop=True, level=0.03, seed=0.62), rows=1, color=(150, 52, 30))


def main_street(S):
    """The ornate front: shops, two storeys of green bay windows between columns, square windows, round ones, a cornice."""
    b, d = S.b, S.d
    stone = {"color": STONE_, "mat": STONE}
    carved = {"color": (174, 160, 134), "mat": STONE}
    iron = {"color": GREEN, "mat": PAINT}
    f = S.face((50.2, -18.5), (50.2, 18.5))
    edge, bay = 1.75, 6.7
    lines = [edge + bay * k for k in range(6)]
    middle = [edge + bay * (k + 0.5) for k in range(5)]
    sash = SASH | dict(bay=1.8125, storey=2.6875, w=1.75, h=2.6, mull=(0.88, 1.75), bar=0.09, frame=GREEN, use=OFFICE, blinds=0.25)
    pairs = [m + e for m in middle for e in (-1.35, 1.35)]
    f.cut([box(s - 0.9, 15.1, s + 0.9, 17.75) for s in pairs] + [arched(s, 1.8, 18.95, 21.45, steps=8) for s in pairs], 14.9, 22.7, depth=0.42, behind=dict(win=sash | dict(seed=0.31), color=GREEN), **stone)
    # Ends of the front, with a band half way and a carved drop below it
    for s0, s1 in ((0.0, edge), (f.n - edge, f.n)):
        f.plane(FOOT, 14.9, s0, s1, **stone)
        f.block(s0 - 0.05, s1 + 0.05, FOOT, 22.7, 0.22, -0.65, "tb", **stone)
        f.block(s0 - 0.15, s1 + 0.15, 14.0, 14.9, 0.42, 0.0, "", **stone)
        m = (s0 + s1) / 2
        f.disc(m, 13.0, 0.55, 0.42, 10, **carved)
        for k in range(5):
            f.block(m - 0.3 + 0.04 * k, m + 0.3 - 0.04 * k, 11.8 - 0.55 * k, 12.2 - 0.55 * k, 0.34 - 0.02 * k, 0.2, b=d, **carved)
        f.block(m - 0.5, m + 0.5, 21.2, 22.3, 0.36, 0.2, b=d, **carved)
    for s in lines[1:-1]:  # pilasters of the upper storeys
        f.block(s - 0.38, s + 0.38, 14.9, 22.5, 0.12, 0.0, "tb", **stone)
    f.rails([17.95], 0.24, 0.16, **stone)
    f.rails([18.6], 0.3, 0.26, **stone)
    for s in pairs:
        f.poly(arched(s, 2.3, 20.4, 21.72, steps=8).difference(arched(s, 1.84, 20.3, 21.48, steps=8)), 0.1, 0.0, b=d, **stone)
        f.block(s - 1.05, s + 1.05, 14.92, 15.1, 0.18, b=d, **stone)
    # Entablature over the columns, frieze and cornice
    f.plane(13.4, 14.9, **stone)
    f.moulding([(0, 0), (0.3, 0.05), (0.3, 0.3), (0.5, 0.5), (0.75, 0.62), (0.75, 0.8), (0, 0.85)], 14.05, **stone)
    f.ribs(np.arange(edge + 0.35, f.n - edge, 0.67), 13.95, 14.4, 0.28, 0.6, 0.0, "t", b=d, **stone)
    for k in range(17):
        f.disc(edge + 1.0 + k * (f.n - 2 * edge - 2.0) / 16, 22.1, 0.42, 0.12, 7, **carved)
    f.ribs([m + e for m in middle for e in (-3.0, 0.0)], 21.85, 22.3, 0.3, 0.03, b=d, color=(60, 54, 46))
    f.moulding([(0, 0), (0.18, 0.05), (0.18, 0.3), (0.3, 0.42), (0.95, 0.5), (0.95, 0.8), (1.1, 0.98), (0, 1.02)], 22.7, **stone)
    f.ribs(np.arange(0.4, f.n, 0.72), 22.85, 23.2, 0.26, 0.85, 0.2, "t", b=d, **stone)
    f.block(0, f.n, 23.6, 24.6, -0.1, -0.5, "", color=(204, 192, 172), mat=STONE)
    for s0, s1 in ((0.0, 2.4), (f.n / 2 - 5.0, f.n / 2 + 5.0), (f.n - 2.4, f.n)):
        f.block(s0, s1, 23.6, 25.0, 0.05, -0.6, "", color=(204, 192, 172), mat=STONE)
    # Bay windows of iron between the columns
    glass = dict(bay=1.0, storey=3.25, w=0.92, h=3.15, mull=(0, 2.35), bar=0.09, frame=GREEN, glass=(38, 50, 58), blinds=0.2, use=OFFICE, level=0.016)
    for k, m in enumerate(middle):
        a, c, o = m - 2.75, m + 2.75, 0.85
        f.plane(4.4, 13.4, m - bay / 2, m + bay / 2, out=-0.3, color=(34, 60, 56), mat=PAINT)
        corners = [(a, -0.3), (a + 1.15, o), (c - 1.15, o), (c, -0.3)]
        for i, (p, q) in enumerate(zip(corners, corners[1:])):
            g = S.face(f.p(*p), f.p(*q))
            for y, h in ((5.0, 3.25), (9.55, 3.25)):
                g.plane(y, y + h, win=glass | dict(seed=0.4 + 0.03 * k), cols=3 if i == 1 else 1, rows=1, cell=(k * 4 + i, int(y)), **iron)
            for y0, y1, t in ((4.4, 5.0, 0.0), (8.25, 9.55, 0.0), (12.8, 13.25, 0.12)):
                g.block(0, g.n, y0, y1, t, -0.05, "lrtb", **iron)
            g.rails([4.85, 8.2, 9.4, 12.75], 0.16, 0.1, b=d, **iron)
        lid(b, [f.p(*p) for p in corners][::-1], 13.25, **iron)
        lid(b, [f.p(*p) for p in corners][::-1], 4.4, down=True, **iron)
    for s in lines[1:-1]:
        b.lathe([(0.62, 0.0), (0.62, 0.3), (0.5, 0.45), (0.47, 3.0), (0.42, 8.1), (0.5, 8.2), (0.5, 8.35)], center=f.at(s, 4.4, 0.15), sides=12, **stone)
        f.block(s - 0.72, s + 0.72, 12.95, 13.4, 0.75, -0.3, "", **stone)
        for e in (-0.6, 0.6):
            f.sub(s + e - 0.3, s + e + 0.3, 0.55).disc(0.3, 12.85, 0.28, 0.14, 8, **stone)
        f.block(s - 0.5, s + 0.5, FOOT, 4.4, 0.35, -0.6, "tb", **stone)
    # Shops
    f.moulding([(0, 0), (0.45, 0.08), (0.45, 0.5), (0.6, 0.66), (0.6, 0.8), (0, 0.8)], 3.6, **stone)
    for k, (s0, s1) in enumerate(zip(lines, lines[1:])):
        f.plane(MAIN + 0.6, 3.6, s0 + 0.5, s1 - 0.5, out=-0.6, win=dict(bay=1.90625, storey=4.5, w=1.84, h=4.4, mull=(0, 3.1), bar=0.09, frame=GREEN, glass=(28, 32, 34), use=SHOP, shop=True, level=0.022, seed=0.5 + 0.06 * k), rows=1, color=GREEN)
        f.block(s0 + 0.5, s1 - 0.5, FOOT, MAIN + 0.6, -0.45, -0.7, "lrb", **iron)


def flats(S):
    """The taller block between the two fronts and the wing that reaches back to Gayoso House."""
    b, d = S.b, S.d
    stucco = {"color": (206, 192, 172), "mat": CONCRETE}
    pane = dict(bay=3.4, storey=3.2, w=2.1, h=1.7, mull=(1.05, 0), frame=(214, 208, 196), glass=(36, 44, 50), blinds=0.5, recess=0.15, use=FLATS)
    blocks = (((-5, -18, 22, 18.4), 0.0, 35.0), ((-5, 9, 22, 18.5), 35.0, 39.7), ((9.7, -18.3, 19.2, -10), 35.0, 45.6), ((3, -18.2, 9.7, -10), 35.0, 40.6), ((8.3, -8, 17.8, 6), 35.0, 39.8), ((-3.5, -6, 7.6, 5.5), 35.0, 36.1))
    for r, y0, y1 in blocks:
        edge = 0.8 if y1 > 36.5 or not y0 else 0.1
        for i, f in enumerate(S.faces(r)):
            f.plane(y0 if y0 else FOOT, y1 + edge, win=pane | {"seed": 0.5 + 0.07 * i} if y1 != 36.1 else None, **stucco)
            if edge > 0.5:
                f.moulding([(0, 0), (0.25, 0.1), (0.25, 0.45), (0, 0.5)], y1 + 0.35, **stucco)
        roof(b, rect(*r), y1, edge, color=(190, 190, 188), wall=(196, 184, 166))
    f = S.face((22, 18.45), (-5, 18.45))
    for k in range(8):  # balconies to the north
        for s in (3.4, 10.2, 17.0, 23.6):
            f.block(s - 1.5, s + 1.5, 6.0 + 3.4 * k, 6.18 + 3.4 * k, 1.3, b=d, **stucco)
            f.sub(s - 1.5, s + 1.5, 1.25).plane(6.2 + 3.4 * k, 7.15 + 3.4 * k, b=d, color=(60, 62, 64), mat=LATTICE)


def pembroke():
    S = Site("pembroke_square")
    b, d = S.b, S.d
    front_street(S)
    main_street(S)
    flats(S)
    wall, dark = {"color": (176, 146, 130), "mat": BRICK}, {"color": (98, 48, 42), "mat": BRICK}
    plain = dict(bay=3.4, storey=4.4, w=1.5, h=2.3, mull=(0.75, 1.15), frame=(190, 180, 160), glass=(40, 48, 54), blinds=0.4, recess=0.2, use=FLATS)
    # The old roofs fall from the fronts to the middle; the northern house lies a metre lower.
    south = lambda u, v: 21.0 - (np.asarray(u, float) + 5.0) * 0.054
    north = lambda u, v: 20.7 - (np.asarray(u, float) + 5.0) * 0.032
    for (a, c), h, seed in ((((-50.2, -18.5), (-5, -18.5)), south, 0.13), (((-5, 18.5), (-50.2, 18.5)), north, 0.23)):
        f = S.face(a, c)
        ends = [float(h(p[0], 0)) + 0.7 for p in (a, c)]
        f.plane(FOOT - 1, 7.0, **wall).plane(7.0, 19.8, win=plain | {"seed": seed}, rows=3, **wall)
        f.poly(Polygon([(0, 19.8), (f.n, 19.8), (f.n, ends[1]), (0, ends[0])]), **wall)
    lid(b, rect(-50, -18.5, -5, 6.4), south, color=(196, 196, 194))
    lid(b, rect(-50, 6.4, -5, 18.5), north, color=(196, 196, 194))
    b.flat([up((-50, 6.4), 22.2), up((-5, 6.4), 20.7), up((-5, 6.4), 21.7), up((-50, 6.4), 24.1)], [(0, 1, 2, 3), (3, 2, 1, 0)], **wall)
    for r, y0, y1 in (((-50.1, -18.5, -49.7, 6.4), 23.4, 24.1), ((-50.1, 6.4, -49.7, 18.5), 22.0, 22.6)):
        solid(b, rect(*r), y0, y1, **wall)
    for v, h in ((-18.35, south), (18.35, north)):  # copings of the side walls
        b.beam(up((-49.8, v), float(h(-49.8, v)) + 0.62), up((-5, v), float(h(-5, v)) + 0.62), 0.32, 0.24, color=(190, 176, 156), mat=STONE)
    solid(b, rect(-14, 5, -6.5, 11.3), 20.5, 25.0, top_kw={"color": (186, 184, 180)}, **wall)
    solid(b, rect(-37, -15.5, -33, -8), 21.5, 26.0, top_kw={"color": (120, 150, 156), "mat": GLASS}, color=(190, 186, 178))
    equipment(d, rect(-47, -7, -16, 4), 22.4, seed=51, density=0.7)
    for a, c, w, seed in (((22, -18.5), (50.2, -18.5), dark, 0.33), ((50.2, 18.5), (22, 18.5), wall, 0.43)):
        S.face(a, c).plane(FOOT - 1, 7.0, **w).plane(7.0, 24.4, win=plain | {"seed": seed, "frame": (60, 84, 104) if w is dark else plain["frame"]}, rows=4, **w)
    roof(b, rect(22, -18.5, 50.1, 18.5), 23.4, 1.0, color=(196, 196, 194), wall=(168, 140, 124), coping=(190, 176, 156))
    solid(b, rect(39, 3.5, 49, 17.5), 23.4, 24.6, color=(196, 194, 188))
    equipment(d, rect(24, -15, 46, 2), 23.4, seed=52, density=0.8)
    # Wing behind the passage, red brick with white frames
    red = {"color": (164, 92, 72), "mat": BRICK}
    f = S.face((18.7, -36.4), (18.7, -18.2))
    f.plane(FOOT, 5.0, **red).plane(5.0, 23.2, win=dict(bay=3.0, storey=3.6, w=1.3, h=2.1, mull=(0.65, 1.05), frame=(216, 208, 196), glass=(40, 48, 54), blinds=0.5, recess=0.15, use=FLATS, seed=0.71), rows=5, **red)
    f = S.face((3.0, -18.5), (3.0, -53.0))
    f.plane(FOOT, 5.0, **red).plane(5.0, 23.2, win=dict(bay=3.0, storey=3.6, w=1.3, h=2.1, mull=(0.65, 1.05), frame=(216, 208, 196), glass=(40, 48, 54), blinds=0.5, recess=0.15, use=FLATS, seed=0.75), rows=5, **red)
    S.face((3.0, -53.0), (18.7, -53.0)).plane(8.0, 23.2, **red)
    lid(b, [(3, -53), (18.7, -53), (18.7, -18.5), (3, -18.5)], 23.0, color=(192, 190, 186))
    f.block(0, f.n, 23.0, 23.3, 0.05, -0.3, "", color=(196, 184, 166), mat=STONE)
    passage(S)
    S.place(rect(-50.2, -18.5, 50.2, 18.5), 40)
    S.clear([(3, -53), (18.7, -53), (18.7, -36.5), (37.2, -36.5), (37.2, -33.4), (50.2, -33.4), (50.2, -18), (3, -18)])
    return S


def passage(S):
    """Glass vault from Main Street into the block, behind a front of brick with a great arch."""
    b, d = S.b, S.d
    brick, lime, iron = {"color": (146, 66, 48), "mat": BRICK}, {"color": (200, 192, 176), "mat": STONE}, {"color": GREEN, "mat": PAINT}
    mid, r = -25.6, 4.3
    k = np.radians(np.linspace(0, 180, 13))
    for u0, u1, spring, rise, side, mat, tint in ((21.4, 37.4, 4.6, 3.3, 4.35, GLASS, (96, 146, 138)), (37.4, 49.4, 8.0, 3.9, 8.5, PAINT, (74, 112, 112))):
        line = [(mid - np.cos(a) * r, spring + np.sin(a) * rise) for a in k]
        for (v0, y0), (v1, y1) in zip(line, line[1:]):
            b.flat([(u0, y0, -v0), (u1, y0, -v0), (u1, y1, -v1), (u0, y1, -v1)], [(0, 1, 2, 3), (3, 2, 1, 0)], color=tint, mat=mat)
        for u in np.linspace(u0, u1, 9 if mat == GLASS else 14):
            for (v0, y0), (v1, y1) in zip(line, line[1:]):
                d.beam((u, y0 + 0.04, -v0), (u, y1 + 0.04, -v1), 0.12, 0.14 if mat == GLASS else 0.06, **iron)
        for q in ((u0, -33.4, u1, mid - r), (u0, mid + r, u1, -18.5)):
            lid(b, rect(*q), side, color=(196, 192, 184))
        for v in (mid - r, mid + r):
            b.beam((u0, spring - 0.1, -v), (u1, spring - 0.1, -v), 0.3, 0.7, **iron)
    lid(b, rect(18.7, -33.6, 21.4, -18.2), 4.35, color=(196, 192, 184))
    for u, y, rise in ((37.4, 8.0, 3.9), (21.4, 4.6, 3.3)):  # glass gables at the west end of both vaults
        g = [up((u, mid - np.cos(a) * r), y + np.sin(a) * rise) for a in k]
        b.flat([up((u, mid + r), 4.3), up((u, mid - r), 4.3), *g], [tuple(range(len(g) + 2))], color=(150, 160, 160), mat=GLASS)
    S.face((37.4, -18.5), (37.4, -33.4)).plane(4.2, 8.6, 0, 14.9, color=(170, 160, 146))
    # Front: two wings with sloping stone caps, the arch between and behind them
    f = S.face((50.2, -33.4), (50.2, -18.7))
    left, right = (0.0, 4.5), (9.8, f.n)
    for s0, s1 in (left, right):
        m = (s0 + s1) / 2
        f.cut([box(m - 1.45, 0.0, m + 1.45, 3.2), box(m - 1.45, 4.4, m + 1.45, 6.9)], FOOT, 7.6, s0, s1, depth=0.35, behind=dict(win=dict(bay=1.45, storey=2.5, w=1.38, h=2.42, mull=(0.0, 1.7), bar=0.08, frame=GREEN, glass=(40, 52, 60), use=SHOP, level=0.02, seed=0.81), color=GREEN), **brick)
        for q in ((s0, m - 1.5), (m + 1.5, s1)):
            f.block(*q, FOOT, -0.1, 0.12, 0.0, "b", **lime)
        f.block(m - 1.5, m + 1.5, FOOT, 0.0, 0.05, -0.1, "b", **lime)
        f.block(m - 1.6, m + 1.6, 4.2, 4.42, 0.12, 0.0, b=d, **lime)
        f.moulding([(0, 0), (0.25, 0.15), (0.5, 1.05), (0.5, 1.3), (0.3, 1.45), (-0.5, 1.5)], 7.6, s0, s1, **lime)
        f.awning(m - 1.6, m + 1.6, 2.9, 1.3, 0.35, False, (150, 176, 172), valance=0.02)
    for s, e in ((left[1], 1), (right[0], -1)):  # cheeks of the recess
        q = (f.p(s, 0), f.p(s, -1.2)) if e > 0 else (f.p(s, -1.2), f.p(s, 0))
        S.face(*q).plane(FOOT, 9.0, **brick)
    c, back = f.n / 2 + 0.05, -0.8
    top = 11.9
    shape = lambda grow_: Polygon([(c - r - grow_, 3.4), (c + r + grow_, 3.4), *[(c + np.cos(a) * (r + grow_), 8.0 + np.sin(a) * (3.9 + grow_)) for a in k]])
    f.poly(shape(0), back, color=(92, 116, 130), mat=GLASS, light=0.012, prog=WITH_POWER)
    f.poly(shape(0.32).difference(shape(-0.05)), back + 0.35, back - 0.4, b=b, **iron)
    for s in (-2.9, -1.45, 1.45, 2.9):
        h = 8.0 + 3.9 * np.sqrt(1 - (s / r) ** 2)
        f.block(c + s - (0.16 if abs(s) < 2 else 0.05), c + s + (0.16 if abs(s) < 2 else 0.05), 3.4, h, back + 0.16, back, "tb", b=b, **iron)
    for y in (5.2, 6.9, 8.6):
        f.block(c - r, c + r, y, y + 0.1, back + 0.1, back, "lr", b=d, **iron)
    f.block(left[1], right[0], 2.9, 3.6, 0.1, -1.2, "lr", **lime)
    f.sub(left[1], right[0], -1.2).plane(FOOT, 2.9, win=dict(bay=1.75, storey=4.375, w=1.66, h=4.2, mull=(0.83, 2.6), bar=0.1, frame=(22, 40, 38), glass=(20, 24, 26), use=SHOP, shop=True, level=0.03, seed=0.86), rows=1, color=(22, 40, 38))
    # Bowed canopy with gilt letters, struts above it
    bow = [(left[1] + 0.1 + (right[0] - left[1] - 0.2) * t, 0.35 + 1.5 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 9)]
    for p, q in zip(bow, bow[1:]):
        S.face(f.p(*p), f.p(*q)).block(0, np.hypot(q[0] - p[0], q[1] - p[1]), 2.0, 2.75, 0.0, -0.15, "lrb", **iron)
    under = [f.p(*p) for p in bow] + [f.p(right[0] - 0.1, -0.2), f.p(left[1] + 0.1, -0.2)]
    lid(b, under, 2.7, **iron)
    lid(b, under, 2.02, down=True, color=(222, 210, 186), light=0.04, prog=WITH_LAMPS)
    words, cap = "PEABODY PLACE", 0.4
    wide = [lettering(ch, "cinzel", 700, cap)[1] + 0.05 if ch != " " else 0.2 for ch in words]
    span = right[0] - left[1] - 0.2
    start = 0.5 - sum(wide) / span / 2
    for ch, before, w in zip(words, np.cumsum([0, *wide]), wide):
        t = start + (before + w / 2) / span
        s, o = left[1] + 0.1 + span * t, 0.35 + 6.0 * t * (1 - t)
        e = np.subtract(f.p(s + 0.05, 0.35 + 6.0 * (t + 0.0098) * (1 - t - 0.0098)), f.p(s - 0.05, 0.35 + 6.0 * (t - 0.0098) * (1 - t + 0.0098)))
        if ch != " ":
            d.text(ch, f.at(s, 2.18, o + 0.03), right=(e[0], 0, -e[1]), cap=cap, font="cinzel", weight=700, depth=0.03, color=GOLD, mat=PAINT)
    for s in (-1.4, 1.4):
        d.beam(f.at(c + s, 3.5, 0.1), f.at(c + s, 2.75, 1.5), 0.1, 0.12, **iron)
    # A half sun over waves, our own plain version of the emblem
    patina = {"color": (108, 166, 152), "mat": PAINT}
    rays = [(c + np.cos(a) * q, 7.6 + np.sin(a) * q) for i, a in enumerate(np.linspace(0, np.pi, 19)) for q in [1.65 if i % 2 else 1.18]]
    f.poly(Polygon([(c - 1.2, 7.3), (c + 1.2, 7.3), *rays]).buffer(0), back + 0.5, back + 0.38, b=d, **patina)
    for i in range(3):
        t = np.linspace(-1.5, 1.5, 13)
        wave = np.stack([c + t, 7.25 - 0.3 * i + 0.09 * np.sin(t * 4.2 + i)], 1)
        f.poly(Polygon([*wave, *(wave[::-1] - (0, 0.16))]).buffer(0), back + 0.56, back + 0.4, b=d, **patina)


def gayoso_main():
    """The hotel's front on Main Street: dark red brick striped with cream above and below, a canted bay at either end."""
    S = Site("gayoso_main")
    b, d = S.b, S.d
    brick, cream = {"color": (112, 53, 43), "mat": BRICK}, {"color": (212, 188, 140), "mat": STONE}
    ring = [(17.8, -53.3), (50.2, -53.3), (51.6, -52.2), (51.6, -49.8), (50.2, -48.7), (50.2, -38.2), (51.6, -37.1), (51.6, -34.6), (50.2, -33.5), (37.2, -33.5), (37.2, -36.5), (17.8, -36.5)]
    rows = [(4.25, 6.4), (8.3, 10.4), (11.7, 13.8), (15.1, 17.2), (18.9, 21.0)]
    sash = dict(bay=1.125, storey=2.15625, w=1.09, h=2.1, mull=(0, 1.05), bar=0.07, frame=(40, 34, 32), glass=(44, 50, 54), blinds=0.45, recess=0.04, use=FLATS)
    warm = flood(17.5, 25.0, 0.0036, 0.4)
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        f = S.face(p, q)
        rich = i in range(1, 8)
        if i == 0:
            at, start = [20.4, 22.9, 27.6, 30.0], 18.0
        elif i == 8:
            at, start = [3.0, 6.0], 0.0
        elif i == 4:
            at, start = [1.13 + 2.06 * k for k in range(5)], 0.0
        elif rich:
            at, start = [f.n / 2], 0.0
        else:
            at, start = [], 0.0
        foot = 11.0 if i == 0 else 8.0 if i in (8, 9, 10) else 3.4
        half = 0.45 if rich and f.n < 2 else 0.56
        holes = [box(s - half, a, s + half, c) for s in at for a, c in rows if a > foot]
        f.cut(holes, foot, 24.9, depth=0.22, behind=dict(win=sash | dict(seed=0.2 + 0.06 * i), color=(40, 34, 32)), **brick)
        for s in at:
            for a, c in rows:
                if a > foot:
                    f.block(s - half - 0.12, s + half + 0.12, a - 0.16, a, 0.1, b=d, skip="lrb", **cream)
        # Cream courses, mouldings and the great cornice go round the front and a dozen metres down the side.
        if rich or i in (0, 8):
            s0, s1 = (start, f.n) if i != 8 else (0.0, 4.6)
            for y0, y1 in ((4.0, 7.2), (18.5, 21.4)):
                if y0 < foot:
                    continue
                for y in np.arange(y0 + 0.2, y1 - 0.1, 0.66):
                    f.poly(box(s0, y, s1, y + 0.33).difference(shapely.union_all(holes)) if holes else box(s0, y, s1, y + 0.33), 0.03, 0.0, b=b if rich else d, light=warm if y > 10 else 0, prog=WITH_LAMPS, **cream)
            if foot < 5:
                f.rails([3.4, 7.2], 0.42, 0.3, s0, s1, **cream)
            f.moulding([(0, 0), (0.16, 0.05), (0.3, 0.3), (0.3, 0.5), (0.12, 0.7), (0, 0.72)], 17.7, s0, s1, light=warm, prog=WITH_LAMPS, **cream)
            f.block(s0, s1, 21.4, 22.6, 0.1, 0.0, "tb", light=warm, prog=WITH_LAMPS, **cream)
            f.moulding([(0.1, 0), (0.25, 0.1), (0.3, 0.45), (1.0, 0.55), (1.0, 0.85), (1.15, 1.05), (0, 1.12)], 22.6, s0, s1, **cream)
            f.ribs(np.arange(s0 + 0.35, s1, 0.85), 22.7, 23.15, 0.36, 0.95, 0.25, "t", b=b if rich else d, light=warm, prog=WITH_LAMPS, **cream)
            f.ribs(np.arange(s0 + 0.15, s1, 0.3), 22.35, 22.55, 0.15, 0.2, 0.1, "tb", b=d, **cream)
        f.rails([24.8], 0.22, 0.08, back=-0.35, **cream)
        if rich:  # shops behind stone piers
            n = 4 if i == 4 else 1
            f.cut([box(s - f.n / n / 2 + 0.32, -0.9, s + f.n / n / 2 - 0.32, 2.7) for s in spread(0, f.n, n, ends=False)], FOOT, 3.4, depth=0.4, behind=dict(win=dict(bay=2.0, storey=3.59375, w=1.94, h=3.5, mull=(0, 2.6), bar=0.08, frame=(34, 34, 36), glass=(30, 34, 38), use=SHOP, shop=True, level=0.03, seed=0.42 + 0.05 * i), color=(34, 34, 36)), color=(206, 196, 176), mat=STONE)
    roof(b, ring, 23.6, 1.3, color=(196, 194, 188), wall=brick["color"], mat=BRICK, coping=cream["color"])
    solid(b, [(5.8, -50.2), (14.0, -50.2), (14.0, -44.4), (5.8, -44.4)], 23.0, 26.0, top_kw={"color": (180, 176, 170)}, **brick)
    equipment(d, rect(20, -50, 47, -39), 23.6, seed=56, density=0.9)
    lid(b, rect(17.8, -36.5, 37.2, -33.4), 8.5, color=(186, 182, 174))
    S.face((37.2, -33.4), (17.8, -33.4)).plane(4.2, 8.8, **brick)
    S.place(ring, 24)
    S.clear(rect(3, -53.3, 17.8, -36.5))
    return S


def bulbs(S, f, line, step=0.42, r=0.085):
    """A row of bare lamps along points (s, y) of a wall."""
    line = shapely.LineString(line)
    for t in np.arange(step / 2, line.length, step):
        p = line.interpolate(t)
        S.d.lathe([(0.0, -r), (r, 0.0), (0.0, r)], center=f.at(p.x, p.y, 0.14), sides=5, color=(255, 214, 158), mat=LAMP, light=0.45)


def majestic():
    """Cream terracotta front of a silent cinema with green frames and rows of bulbs."""
    S = Site("majestic")
    b, d = S.b, S.d
    cream, green = {"color": (214, 198, 156), "mat": STONE}, {"color": (92, 118, 62), "mat": PAINT}
    navy, white = {"color": (30, 32, 44), "mat": PAINT}, {"color": (232, 226, 212), "mat": PAINT}
    f = S.face((50.3, -66.5), (50.3, -53.4))
    c, L = f.n / 2, f.n
    crown = lambda s: 12.3 + 0.95 * np.sqrt(max(0.0, 1 - ((s - c) / 3.9) ** 2)) * (abs(s - c) < 3.4)
    line = [(s, float(crown(s))) for s in np.linspace(c - 3.4, c + 3.4, 13)]
    wall = Polygon([(0, 3.4), (L, 3.4), (L, 12.3), *line[::-1], (0, 12.3)])
    glow = lambda p: 0.0026 + 0.0 * p[:, 1]
    holes = [box(c - 2.35, 3.75, c + 2.35, 6.6), Polygon([(c - 2.35, 9.35), (c + 2.35, 9.35), (c + 2.35, 10.55), (c + 1.2, 10.95), (c, 11.1), (c - 1.2, 10.95), (c - 2.35, 10.55)])]
    sides = (1.72, L - 1.72)
    for s in sides:
        holes += [box(s - 0.5, 4.0, s + 0.5, 6.3), box(s - 0.5, 9.6, s + 0.5, 10.9)]
    f.poly(wall.difference(shapely.union_all(holes)), light=glow, prog=WITH_LAMPS, **cream)
    for h in holes:
        x0, y0, x1, y1 = h.bounds
        wide = x1 - x0 > 2
        f.plane(y0, y1, x0, x1, out=-0.4, win=dict(bay=0.9375 if wide else 1.0, storey=1.4375 if wide and y1 < 7 else 1.25, w=0.9 if wide else 0.96, h=1.4 if wide and y1 < 7 else 1.2, mull=(0, 0), recess=0.05, blinds=0.0, frame=(196, 190, 176), glass=(24, 28, 32), use=CIVIC, level=0.004, seed=0.3 + 0.1 * y0 % 1), cols=5 if wide else 1, rows=max(1, round((y1 - y0) / 1.4)), color=(196, 190, 176))
        for s, t in ((x0, 1), (x1, -1)):
            q = (f.p(s, 0), f.p(s, -0.4)) if t > 0 else (f.p(s, -0.4), f.p(s, 0))
            S.face(*q).plane(y0, y1, **white)
        f.block(x0, x1, y0 - 0.02, y0, 0.0, -0.4, "lrb", **white)
        if wide:  # white posts lit from below
            for s in np.linspace(x0, x1, 6):
                f.block(s - 0.11, s + 0.11, y0, min(y1, float(crown(s)) - 1.6), -0.24, -0.4, "tb", light=0.005, prog=WITH_LAMPS, **white)
    ring = lambda g, t, o, **kw: f.poly(g.buffer(t, join_style="mitre").difference(g), o, 0.0, b=b, **kw)
    ring(box(c - 2.35, 3.75, c + 2.35, 6.6), 0.3, 0.14, **green)
    ring(box(c - 2.35, 6.95, c + 2.35, 8.95), 0.22, 0.12, **green)
    ring(holes[1], 0.28, 0.14, **green)
    f.block(c - 2.95, c + 2.95, 9.0, 9.3, 0.55, 0.0, **green)
    f.ribs(np.linspace(c - 2.5, c + 2.5, 6), 8.75, 9.0, 0.2, 0.4, 0.1, "t", b=d, **green)
    for s in sides:  # tall panels, green outside, a drop of ornament in the middle
        ring(box(s - 0.5, 4.0, s + 0.5, 10.9), 0.2, 0.12, **green)
        f.block(s - 0.62, s + 0.62, 6.4, 6.62, 0.16, b=d, **green)
        f.block(s - 0.62, s + 0.62, 9.35, 9.55, 0.16, b=d, **green)
        f.poly(box(s - 0.36, 6.85, s + 0.36, 9.15).difference(box(s - 0.3, 6.91, s + 0.3, 9.09)), 0.05, 0.0, b=d, color=(180, 164, 124), mat=STONE)
        for k in range(8):
            f.disc(s, 7.25 + 0.24 * k, 0.1 if k < 7 else 0.17, 0.12, 6, color=(150, 116, 66), mat=STONE)
        f.poly(shapely.Point(s, 11.35).buffer(0.3, quad_segs=4), 0.16, 0.0, b=d, **green)
    # Panel of plaster scrolls between the windows
    gilt = {"color": (166, 118, 66), "mat": STONE}
    f.block(c - 2.3, c + 2.3, 7.0, 8.9, 0.03, b=b, color=(222, 200, 170), mat=STONE)
    for y in (7.3, 8.55):
        f.block(c - 1.9, c + 1.9, y - 0.05, y + 0.05, 0.1, 0.03, b=d, **gilt)
    for k in range(9):
        m = c - 1.9 + 3.8 * k / 8
        if k % 2:
            loop = shapely.affinity.scale(shapely.Point(m, 7.92).buffer(1.0, quad_segs=5), 0.24, 0.52)
            f.poly(loop.difference(shapely.affinity.scale(loop, 0.62, 0.84)), 0.11, 0.03, b=d, **gilt)
        else:
            f.block(m - 0.05, m + 0.05, 7.3, 8.6, 0.1, 0.03, b=d, **gilt)
        for y in (7.3, 8.55):
            f.disc(m, y, 0.15, 0.16, 6, **gilt)
    # Cornice: straight at the sides, an arc with a crest in the middle
    for p, q in zip(line, line[1:]):
        lo, hi = np.array(p), np.array(q)
        f.poly(Polygon([lo - (0, 0.45), hi - (0, 0.45), hi + (0, 0.1), lo + (0, 0.1)]), 0.35, 0.0, b=b, **cream)
    f.ribs([s for s in np.linspace(c - 3.0, c + 3.0, 9)], 12.35, 12.62, 0.22, 0.5, 0.2, "", b=d, **cream)
    for s0, s1 in ((0.0, c - 3.4), (c + 3.4, L)):
        f.moulding([(0, 0), (0.12, 0.05), (0.3, 0.3), (0.3, 0.45), (0, 0.5)], 11.9, s0, s1, **cream)
    for r_, y in ((0.7, 13.35), (0.42, 13.75)):
        f.poly(shapely.Point(c, y).buffer(r_, quad_segs=5), 0.45, 0.1, b=b, **cream)
    f.disc(c, 13.4, 0.42, 0.62, 10, **cream)
    for s in np.linspace(0.6, L - 0.6, 12):  # flood lamps along the top
        d.box(f.at(s, float(crown(s)) + 0.22, 0.05), (0.22, 0.24, 0.2), color=(255, 236, 204), mat=LAMP, light=0.5)
    for s0, s1 in ((0.42, 3.02), (L - 3.02, L - 0.42)):
        band = box(s0 - 0.24, 3.6, s1 + 0.24, 11.75).difference(box(s0 + 0.24, 3.6, s1 - 0.24, 11.27))
        f.poly(band, 0.07, 0.0, b=b, color=(236, 212, 168), mat=PAINT, light=0.011, prog=WITH_LAMPS)
        bulbs(S, f, [(s0, 3.75), (s0, 11.5), (s1, 11.5), (s1, 3.75)])
    # Dark shopfront, awnings, a bowed canopy with the name in blue neon
    f.plane(FOOT, MAIN + 0.7, **navy)
    f.plane(MAIN + 0.7, 2.8, out=-0.05, win=dict(bay=2.1875, storey=3.59375, w=1.7, h=3.3, mull=(0, 2.5), bar=0.09, frame=(24, 24, 32), glass=(30, 28, 30), use=SHOP + ONE_ROOM, shop=True, level=0.035, seed=0.55), rows=1, color=(24, 24, 32))
    f.block(0, L, 2.8, 3.45, 0.4, 0.0, **navy)
    f.block(0, L, 3.02, 3.1, 0.43, 0.4, b=d, color=(150, 152, 160), mat=METAL)
    f.awning(0.4, 3.2, 2.7, 1.4, 1.0, False, (44, 42, 46), valance=0.15)
    f.awning(L - 3.2, L - 0.4, 2.7, 1.4, 1.0, False, (44, 42, 46), valance=0.15)
    bow = [(c - 3.6 + 7.2 * t, 0.4 + 1.5 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 9)]
    for p, q in zip(bow, bow[1:]):
        S.face(f.p(*p), f.p(*q)).block(0, float(np.hypot(q[0] - p[0], q[1] - p[1])), 2.35, 3.2, 0.0, -0.1, "lrb", **navy)
    under = [f.p(*p) for p in bow] + [f.p(c + 3.6, 0.0), f.p(c - 3.6, 0.0)]
    lid(b, under, 3.15, **navy)
    lid(b, under, 2.38, down=True, color=(200, 180, 160), light=0.014, prog=WITH_LAMPS)
    for i, ch in enumerate("MAJESTIC"):
        t = 0.03 + 0.94 * i / 7
        d.text(ch, f.at(c - 3.6 + 7.2 * t, 3.3, 0.3 + 6.0 * t * (1 - t)), right=f.right, cap=0.42, font="josefin-sans", weight=700, depth=0.05, color=(70, 104, 255), mat=LIGHTBOX, light=2.6, prog=WITH_LAMPS)
    f.text(c, 2.62, "GRILLE", 0.26, 1.96, font="josefin-sans", weight=600, spacing=0.12, depth=0.03, color=(190, 194, 204), mat=PAINT)
    for s in (c - 1.0, c + 1.0):  # clipped bays by the door
        y = float(S.ground([f.p(s, 0.75)])[0])
        d.box(f.at(s, y + 0.2, 0.75), (0.5, 0.6, 0.5), yaw=f.yaw, **navy)
        d.beam(f.at(s, y + 0.5, 0.75), f.at(s, y + 1.6, 0.75), 0.05, 0.05, color=(74, 58, 42), mat=WOOD)
        for k, (h, r) in enumerate(((0.62, 0.31), (1.36, 0.24))):
            shrub(d, f.at(s, y + h, 0.75), ball(r), seed=int(s * 10) + k)
    # Terrace behind an iron rail, strings of lamps over it
    posts = [(0.3, 4.2), (4.4, 4.2), (L - 4.4, 4.2), (L - 0.3, 4.2)]
    low = lambda s, o: float(S.ground([f.p(s, o)])[0])
    for (s0, o0), (s1, o1) in ((posts[0], posts[1]), (posts[2], posts[3])):
        railing(d, [(*f.p(s0, o0), low(s0, o0)), (*f.p(s1, o1), low(s1, o1))], 1.05, 1.4, "bars", (28, 28, 32), step=0.14)
    for s, o in posts:
        d.beam(f.at(s, low(s, o) - 0.1, o), f.at(s, 2.2, o), 0.09, 0.09, color=(28, 28, 32), mat=PAINT)
    for k, (s0, s1) in enumerate(((0.3, 0.3), (4.4, 3.0), (L - 4.4, L - 3.0), (L - 0.3, L - 0.3))):
        p, q = np.array(f.at(s1, 2.7, 0.4)), np.array(f.at(s0, 2.15, 4.2))
        path = [p + (q - p) * t - (0, 0.55 * 4 * t * (1 - t), 0) for t in np.linspace(0, 1, 9)]
        for u, v in zip(path, path[1:]):
            d.beam(u, v, 0.02, 0.02, color=(20, 20, 20))
            d.lathe([(0.0, -0.09), (0.05, -0.03), (0.0, 0.02)], center=tuple(v), sides=5, color=(255, 206, 140), mat=LAMP, light=1.2)
    for a, c_ in ((posts[0], posts[1]), (posts[2], posts[3])):
        path = [np.array(f.at(a[0] + (c_[0] - a[0]) * t, 2.15 - 1.6 * t * (1 - t), 4.2)) for t in np.linspace(0, 1, 10)]
        for u, v in zip(path, path[1:]):
            d.beam(u, v, 0.02, 0.02, color=(20, 20, 20))
            d.lathe([(0.0, -0.09), (0.05, -0.03), (0.0, 0.02)], center=tuple(v), sides=5, color=(255, 206, 140), mat=LAMP, light=1.2)
    # The hall behind, three steps of roof
    side = {"color": (150, 118, 100), "mat": BRICK}
    for u0, u1, y in ((4.0, 27.4, 9.3), (27.4, 38.2, 10.5), (38.2, 50.0, 11.75)):
        roof(b, rect(u0, -66.5, u1, -53.4), y, 0.25, color=(198, 194, 186), wall=side["color"], coping=(190, 184, 172))
        ends = S.faces((u0, -66.5, 50.28 if u1 == 50.0 else u1, -53.4))
        ends[1] = S.face((min(u1, 49.7), -66.5), (min(u1, 49.7), -53.4))  # the last one stays behind the glass of the front
        for q in ends:
            q.plane(FOOT, y + 0.25, **side)
    b.flat([f.at(s, y, -0.3) for s, y in [(L, 11.8), (0, 11.8), (0, 12.3), *line, (L, 12.3)]], [tuple(range(len(line) + 4))], **side)
    equipment(d, rect(6, -65, 26, -55), 9.3, seed=57, density=1.2)
    S.place(rect(4.0, -66.5, 50.3, -53.4), 13)
    return S
