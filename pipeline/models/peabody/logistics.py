"""FedEx Logistics in the old guitar factory, as rebuilt in 2022: brick piers on pale stone, tall black windows, a round corner
with steps at B.B. King and Lt. George W. Lee, a dark metal attic and a garden on the roof.

The bays of both street fronts at the corner are counted and spaced from published photographs, masses come from the 2017
lidar and the June 2025 aerial. The west and south sides repeat the same rhythm in a plainer form.
"""
from kit import *

BRICKS = {"color": (128, 72, 56), "mat": BRICK}
IRON = {"color": (44, 43, 43), "mat": PAINT}
FOOTING = {"color": (196, 190, 178), "mat": STONE}
PANE = dict(bar=0.06, frame=(34, 34, 35), glass=(40, 48, 54), mirror=0.3, blinds=0.12, use=OFFICE, recess=0.04)
LETTER = (236, 236, 236)


def tall_window(f, c, w, floors, seed, foot=4.0):
    """Black window over two floors with a dark panel under it. floors: [(foot, head)...] of the glass."""
    q = round(w * 32) / 32
    for k, (y0, y1) in enumerate(floors):
        h = round((y1 - y0) * 32) / 32
        f.plane(y0, y1, c - w / 2, c + w / 2, -0.3, win=PANE | dict(bay=q, storey=h, w=q - 0.12, h=h - 0.1, mull=((q - 0.12) / 3, h - 0.85), seed=seed + 0.1 * k), cols=1, rows=1, cell=(int(c * 3), k), color=(34, 34, 35))
    edges = [foot, *[y for p in floors for y in p]]
    for y0, y1 in zip(edges[::2], edges[1::2]):
        f.block(c - w / 2, c + w / 2, y0, y1, -0.18, -0.3, "lr", **IRON)
    f.block(c - w / 2, c + w / 2, floors[-1][1], floors[-1][1] + 0.3, -0.2, -0.3, "lr", **IRON)


def attic(f, y0, y1, step, s0=0.0, s1=None, out=-0.12):
    """Panels of grey metal between dark posts, with a thin coping."""
    s1 = f.n if s1 is None else s1
    f.plane(y0, y1, s0, s1, out, color=(92, 93, 94), mat=PAINT)
    f.ribs(np.arange(s0 + step / 2, s1, step), y0, y1, 0.22, out + 0.12, out, "tb", **IRON)
    f.rails([y0, y1 - 0.2], 0.2, out + 0.1, s0, s1, out, **IRON)
    f.block(s0, s1, y1, y1 + 0.1, out + 0.3, out - 0.5, "b", **IRON)


def fedex_logistics():
    S = Site("fedex_logistics")
    b, d = S.b, S.d
    low, base = -3.0, 0.45
    third, second = (9.15, 12.1), (5.65, 8.65)
    r = 10.5
    c = np.array([62.0 - r, 38 + (0.239 * (62 - r) - r) / 0.971])
    north_end = c - r * np.array([0.239, -0.971])

    def shopfronts(f, spans, floor=0.3):
        for a, e in spans:
            n = max(1, round((e - a) / 1.55))
            w = round((e - a) / n * 32) / 32
            f.plane(base, 3.75, a, e, -0.55, win=PANE | dict(bay=w, storey=3.3125, w=w - 0.1, h=3.2, mull=(0, 2.3), use=OFFICE + ONE_ROOM, shop=True, blinds=0, level=0.02, seed=0.5), cols=n, rows=1, cell=(int(a), 0), color=(34, 34, 35))
            f.block(a, e, 3.75, 4.15, -0.2, -0.55, "lr", **IRON)
            f.block(a, e, low, base, -0.1, -0.6, "lrb", **FOOTING)
            f.block((a + e) / 2 - 0.14, (a + e) / 2 + 0.14, base, 3.75, -0.12, -0.55, "tb", **IRON)

    def sconces(f, at, y):
        for s in at:
            f.block(s - 0.13, s + 0.13, y, y + 0.42, 0.26, 0.0, b=d, **IRON)
            d.box(f.at(s, y - 0.02, 0.13), (0.18, 0.04, 0.18), yaw=f.yaw, color=(255, 214, 160), mat=LAMP, light=5.0, skip=("+y",))

    # Lt. George W. Lee Avenue: fifteen windows over eight shopfronts
    f = S.face(north_end, (0, 38))
    p = f.n / 15.94
    at = [p * (0.436 + k) for k in range(15)]
    half = 0.235 * p
    spans = [(at[k] - half, at[min(k + 1, 14)] + half) for k in range(0, 15, 2)]
    holes = [box(s - half, 4.15, s + half, (12.4 if k < 12 else 9.0)) for k, s in enumerate(at)] + [box(s - half, 9.3, s + half, 12.4) for s in at[12:]] + [box(a, low, e, 4.15) for a, e in spans]
    f.cut(holes, low, 12.7, depth=0.6, **BRICKS)
    for k, s in enumerate(at):
        tall_window(f, s, 2 * half, (second, third) if k < 12 else (second,), 0.1 + 0.02 * k)
        if k >= 12:
            f.plane(9.0, 12.0, s - half, s + half, -0.14, **BRICKS)
            f.plane(12.0, 12.4, s - half, s + half, -0.1, **IRON)
    shopfronts(f, spans)
    attic(f, 12.7, 13.9, p)
    sconces(f, [at[k] + p / 2 for k in range(1, 14, 2)], 11.2)
    # B.B. King Boulevard: windows of one floor, blind slots above, a dark arcade below
    g = S.face((62, 3.0), (62, c[1]))
    q = g.n / 12.18
    row = [g.n - q * (0.71 + k) for k in range(10)] + [g.n - q * 11.53]
    half = 0.23 * q
    gate = [(row[k + 1] - half, row[k] + half) for k in (1, 3, 5, 7)] + [(row[0] - half, g.n - 0.2)]
    holes = [box(s - half, 4.15, s + half, 9.0) for s in row] + [box(s - half, 9.3, s + half, 12.4) for s in row[:10]] + [box(a, low, e, 4.15) for a, e in gate]
    g.cut(holes, low, 12.7, depth=0.6, **BRICKS)
    for k, s in enumerate(row):
        tall_window(g, s, 2 * half, (second,), 0.45 + 0.02 * k)
        if k < 10:
            g.plane(9.0, 12.0, s - half, s + half, -0.14, **BRICKS)
            g.plane(12.0, 12.4, s - half, s + half, -0.1, **IRON)
    for a, e in gate:
        g.plane(-0.9, 4.15, a, e, -3.4, win=PANE | dict(bay=1.5, storey=5.0625, w=1.4, h=4.9, mull=(0, 2.5), use=OFFICE + ONE_ROOM, shop=True, blinds=0, level=0.02, seed=0.62), cols=3, rows=1, cell=(int(a), 0), color=(34, 34, 35))
        b.flat([g.at(a, 4.15, -3.4), g.at(e, 4.15, -3.4), g.at(e, 4.15, 0), g.at(a, 4.15, 0)], [(0, 1, 2, 3)], color=(40, 40, 40), ao=0.7)
        b.flat([g.at(a, base - 0.15, 0), g.at(e, base - 0.15, 0), g.at(e, base - 0.15, -3.4), g.at(a, base - 0.15, -3.4)], [(0, 1, 2, 3)], color=(150, 146, 138), mat=CONCRETE)
        g.block(a, e, low, base, -0.1, -0.6, "lrb", **FOOTING)
        railing(d, [(*g.p(a, -0.3), base), (*g.p(e, -0.3), base)], 1.0, 1.6, "rails", color=(40, 40, 40))
        for o, flip in ((a, 1), (e, -1)):
            v = [g.at(o, low, 0), g.at(o, low, -3.4), g.at(o, 4.15, -3.4), g.at(o, 4.15, 0)]
            b.flat(v if flip > 0 else v[::-1], [(0, 1, 2, 3)], **BRICKS, ao=0.7)
    attic(g, 12.7, 13.9, q)
    sconces(g, [(row[k] + row[k + 1]) / 2 for k in range(0, 10, 2)], 11.2)
    letters(b, "FedEx", g.at((row[9] + row[10]) / 2, 10.3, 0.05), g.right, 1.05, "jost", 800, spacing=-0.03, depth=0.12, color=LETTER, light=0.16, mat=SIGN)
    letters(d, "logistics", g.at((row[9] + row[10]) / 2 + 0.5, 9.75, 0.05), g.right, 0.36, "jost", 500, depth=0.06, color=LETTER, light=0.12, mat=SIGN)
    # The round corner: three curved bays between brick piers that stand on stone feet
    mid, end = 51.9, 51.9
    k = lambda a: c + r * np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
    cuts = [-end, -48.6, -38.4, -32.4, -16.4, -10.2, 10.2, 16.4, 32.4, 38.4, 48.6, end]
    for a0, a1 in zip(cuts[::2], cuts[1::2]):  # piers
        a = np.linspace(mid + a0, mid + a1, max(2, int((a1 - a0) / 3) + 2))
        sector(b, c, [(r, base), (r, 12.7)], a, **BRICKS)
        sector(b, c, [(r + 0.12, low), (r + 0.12, base), (r, base)], a, **FOOTING)
        for x, s in ((a[0], -1), (a[-1], 1)):  # their sides
            f = S.face(k(x), c + (k(x) - c) * (1 - 1.2 / r)) if s > 0 else S.face(c + (k(x) - c) * (1 - 1.2 / r), k(x))
            f.plane(base, 12.4, **BRICKS)
            f.plane(low, base, **FOOTING)
    for i, (a0, a1) in enumerate(zip(cuts[1::2], cuts[2::2])):  # bays
        a = np.linspace(mid + a0, mid + a1, max(2, int((a1 - a0) / 5) + 1))
        sector(b, c, [(r, 12.4), (r, 12.7)], a, **BRICKS)
        inner = r - 0.3
        sector(b, c, [(inner - 0.3, 3.85), (inner + 0.12, 3.85), (inner + 0.12, 5.65)], a, **IRON)
        sector(b, c, [(inner + 0.12, 5.65), (inner, 5.65)], a, **IRON)
        sector(b, c, [(inner + 0.1, 8.65), (inner + 0.1, 9.15)], a, **IRON)
        sector(b, c, [(inner + 0.1, 12.1), (inner + 0.1, 12.4), (r, 12.4)], a, **IRON)
        cut = np.linspace(mid + a0, mid + a1, 4 if i == 2 else 3 if i in (1, 3) else 2)
        for j, (x, y) in enumerate(zip(cut, cut[1:])):
            u, v = (c + inner * np.array([np.cos(np.radians(e)), np.sin(np.radians(e))]) for e in (x, y))
            f = S.face(u, v)
            w = round(f.n * 32) / 32
            for h, (y0, y1) in enumerate((second, third)):
                f.plane(y0, y1, win=PANE | dict(bay=w, storey=y1 - y0, w=w - 0.02, h=y1 - y0, mull=(0, 2.1), bar=0.08, seed=0.7 + 0.05 * i), cols=1, rows=1, cell=(j + 5 * i, h), color=(34, 34, 35))
        # Steps up between the piers
        g0 = -1.1
        n = 8
        prof = [(r - 0.2, low), (r - 0.2, g0 + 0.18)]
        for m in range(1, n):
            prof += [(r - 0.2 - 0.32 * m, g0 + 0.18 * m), (r - 0.2 - 0.32 * m, g0 + 0.18 * (m + 1))]
        sector(b, c, [*prof, (r - 5.0, g0 + 0.18 * n)], a, color=(186, 180, 168), mat=CONCRETE)
        for e in ((mid + (a0 + a1) / 2,) if i == 2 else (mid + a0 + 1.4,) if i > 0 and i < 4 else ()):
            o = np.array([np.cos(np.radians(e)), np.sin(np.radians(e))])
            d.tube([up(c + o * (r - 0.1), g0), up(c + o * (r - 0.1), g0 + 1.0), up(c + o * (r - 2.7), g0 + 2.4), up(c + o * (r - 2.7), g0 + 1.4)], 0.025, sides=5, color=(36, 36, 36), mat=PAINT)
    sector(b, c, [(r - 5.0, 3.95), (r - 0.2, 3.95)], np.linspace(0, 103.8, 12), color=(38, 38, 38), ao=0.7)
    hall = np.linspace(-6, 110, 9)  # dark entrance hall behind the piers
    for i, (x, y) in enumerate(zip(hall, hall[1:])):
        f = S.face(*(c + (r - 4.6) * np.array([np.cos(np.radians(e)), np.sin(np.radians(e))]) for e in (x, y)))
        w = round(f.n * 32) / 32
        f.plane(0.2, 3.95, win=PANE | dict(bay=w, storey=3.75, w=w - 0.1, h=3.7, mull=(0, 1.3), use=OFFICE + ONE_ROOM, shop=True, blinds=0, level=0.03, seed=0.66), cols=1, rows=1, cell=(i, 0), color=(34, 34, 35))
    whole = np.linspace(0, 103.8, 17)
    sector(b, c, [(r - 0.12, 12.7), (r - 0.12, 13.9)], whole, color=(92, 93, 94), mat=PAINT)
    sector(b, c, [(r, 12.7), (r, 12.9), (r - 0.12, 12.9)], whole, **IRON)
    sector(b, c, [(r - 0.02, 13.7), (r + 0.18, 13.9), (r + 0.18, 14.0), (r - 0.6, 14.0)], whole, **IRON)
    for a in np.linspace(6, 98, 7):
        o = np.radians(a)
        b.box(up(c + (r - 0.06) * np.array([np.cos(o), np.sin(o)]), 13.3), (0.14, 1.2, 0.22), yaw=-o, skip=("-x", "-y", "+y"), **IRON)
    for a, s in ((mid - 43.5, 1), (mid + 43.5, 1)):
        o = np.radians(a)
        n = np.array([np.cos(o), np.sin(o)])
        letters(b, "FedEx", up(c + n * (r - 0.1), 4.75), (-n[1], 0, -n[0]), 0.62, "jost", 800, spacing=-0.03, depth=0.1, color=LETTER, light=0.2, mat=SIGN)
        letters(d, "logistics", up(c + n * (r - 0.1), 4.4), (-n[1], 0, -n[0]), 0.2, "jost", 500, depth=0.05, color=LETTER, light=0.14, mat=SIGN)
    # West end of the high part, and the black glass box beside the garden court
    f = S.face((0, 38), (0, 23))
    f.cut([box(0.8, 5.6, 5.4, 9.4), box(0.4, low, 14.4, 4.0)], low, 12.7, depth=0.4, **BRICKS)
    f.plane(5.6, 9.4, 0.8, 5.4, -0.35, win=PANE | dict(bay=2.3125, storey=3.8125, w=2.2, h=3.7, mull=(1.1, 0.9), seed=0.8), cols=2, rows=1, color=(34, 34, 35))
    f.plane(-0.4, 4.0, 0.4, 14.4, -0.35, win=PANE | dict(bay=2.34375, storey=4.375, w=2.0, h=4.2, mull=(1.0, 0.9), use=OFFICE + ONE_ROOM, shop=True, level=0.02, seed=0.82), cols=6, rows=1, color=(34, 34, 35))
    attic(f, 12.7, 13.9, 3.0)
    cube = [(-13, 4), (0, 4), (0, 23), (-13, 23)]
    for a, e, n in ((cube[2], cube[3], 4), (cube[3], cube[0], 6)):
        f = S.face(a, e)
        w = round(f.n / n * 32) / 32
        f.plane(low, 11.4, color=(52, 48, 45), mat=PAINT)
        f.plane(0.6, 3.4, 0.0, f.n, 0.02, win=PANE | dict(bay=w, storey=2.8125, w=w - 0.4, h=2.7, mull=((w - 0.4) / 2, 0), use=OFFICE + ONE_ROOM, shop=True, level=0.02, seed=0.84), cols=n, rows=1, color=(52, 48, 45))
        f.plane(4.9, 7.5, 0.0, f.n, 0.02, win=PANE | dict(bay=w, storey=2.59375, w=w - 0.4, h=2.5, mull=((w - 0.4) / 2, 0.6), seed=0.86), cols=n, rows=1, color=(52, 48, 45))
        f.ribs([f.n / n * k for k in range(n + 1)], low, 11.4, 0.34, 0.2, 0.0, "b", **IRON)
        f.rails([4.0, 10.0, 11.1], 0.3, 0.14, **IRON)
        f.ribs([f.n / n * (k + 0.5) for k in range(n)], 7.6, 10.0, 0.08, 0.06, 0.0, "tb", b=d, **IRON)
    roof(b, cube, 11.4, 0.4, 0.3, (214, 213, 208), (60, 58, 56), PAINT)
    # Low brick wall behind the court, and the curved brick wing with ribbon windows
    white = {"color": (222, 222, 218)}
    f = S.face((-13, 4), (-35, 4))
    f.cut([box(1.0, 0.9, 21.0, 3.6), box(1.0, 5.2, 21.0, 7.4)], low, 10.9, depth=0.35, behind=dict(win=PANE | dict(bay=2.5, storey=2.75, w=2.4, h=2.6, mull=(1.2, 0), seed=0.88), color=(34, 34, 35)), **BRICKS)
    bc, br = np.array([-51.0, 6.5]), 19.6
    a = np.linspace(4, 84, 17)
    for y0, y1 in ((low, 1.9), (3.9, 5.2), (7.6, 10.9)):
        sector(b, bc, [(br, y0), (br, y1)], a, **BRICKS)
    for y0, y1, lv in ((1.9, 3.9, 0.02), (5.2, 7.6, 0.012)):
        q = arc(bc, br - 0.35, 4, 84, 8)
        for i, (u, v) in enumerate(zip(q, q[1:])):
            f = S.face(u, v)
            f.plane(y0, y1, win=PANE | dict(bay=1.6875, storey=y1 - y0, w=1.62, h=y1 - y0 - 0.1, mull=(0, 0.8), level=lv, seed=0.9), cols=2, rows=1, cell=(2 * i, int(y0)), color=(34, 34, 35))
        sector(b, bc, [(br, y0), (br - 0.35, y0)], a, **FOOTING)
        sector(b, bc, [(br - 0.35, y1), (br, y1)], a, **IRON)
    wing = [(-62, 4), (-31.5, 4), *arc(bc, br, 4, 84, 8), (-50, 26.0), (-50, 23.4), (-51.2, 23.4), (-51.2, 17), (-60.2, 17), (-60.2, 14.8), (-62, 14.8)]
    lid(b, wing, 10.6, **white)
    sector(b, bc, [(br - 0.3, 10.6), (br - 0.3, 11.0), (br + 0.05, 11.0), (br + 0.05, 10.8)], a, **IRON)
    for q in ([(-48.95, 26.0), (-50, 26.0), (-50, 23.4), (-51.2, 23.4)], [(-60.2, 17), (-60.2, 14.8), (-62, 14.8)]):  # beside the corner block
        for k in zip(q, q[1:]):
            S.face(*k).plane(low, 11.0, **BRICKS)
    corner(S, low)
    # The long workshop: brick bays of paired black windows on two floors
    main = [(-62, -37), (-31, -37), (-31, -43), (-14, -43), (-13, -50), (49, -50), (50, -40), (54, -38), (62, -38), (62, 3), (-62, 4)]
    for (a, e), lit in ((((-62, 14.8), (-62, -37)), 2), (((-13, -50), (49, -50)), 1), (((62, -38), (62, 3)), 1), (((-31, -43), (-14, -43)), 0), (((-14, -43), (-13, -50)), 0), (((49, -50), (50, -40)), 0), (((50, -40), (54, -38)), 0), (((54, -38), (62, -38)), 0), (((-31, -37), (-31, -43)), 0)):
        f = S.face(a, e)
        if not lit:
            f.plane(low, 10.9, **BRICKS)
        else:
            n = max(1, round(f.n / 6.1))
            w = f.n / n
            at = [w * (k + 0.5) + o for k in range(n) for o in (-1.35, 1.35)]
            rows = ((2.7, 5.0), (6.1, 8.6)) if lit > 1 else ((1.4, 4.4), (5.6, 8.6))  # Second Street lies two metres higher
            for y0, y1 in rows:
                h = round((y1 - y0) * 32) / 32
                f.cut([box(s - 0.85, y0, s + 0.85, y1) for s in at], low if y0 < 4 else 5.3, 5.3 if y0 < 4 else 9.9, depth=0.35, behind=dict(win=PANE | dict(bay=1.6875, storey=h, w=1.66, h=h - 0.02, mull=(0.83, h - 0.9), seed=0.92), color=(34, 34, 35)), **BRICKS)
            f.ribs([w * k for k in range(n + 1)], low, 9.9, 1.1, 0.25, 0.0, "tb", **BRICKS)
            f.block(0, f.n, low, rows[0][0] - 0.3, 0.32, 0.0, "b", **FOOTING)
            f.moulding([(0, 0), (0.25, 0), (0.3, 0.1), (0.3, 0.25), (0.05, 0.3)], 9.65, **BRICKS)
            sconces(f, [w * k for k in range(1, n)], 7.6)
            attic(f, 9.9, 10.9, 3.05)
    lid(b, main, 10.45, **white)
    upright(b, grow(main, -0.45), 10.45, 10.9, inward=True, color=(150, 150, 146))
    sweep(b, ccw(main), [(-0.45, 0), (-0.45, 0.06), (0.0, 0.06), (0.0, 0)], 10.9, **IRON)
    low_yard = rect(-61.8, -49.5, -31, -37)
    solid(b, low_yard, low, 6.4, **BRICKS, top_kw=white)
    S.face((-61.8, -49.5), (-31, -49.5)).strips(1.6, 4.4, [5, 12, 19, 26], 3.4, PANE | dict(bay=1.6875, storey=2.8125, w=1.6, h=2.7, mull=(0.8, 1.9), seed=0.94), 1, 0.03, **IRON)
    # Service wing on G. W. Lee Avenue as the lidar has it, and the porch that the aerial picture of 2025 shows west of it
    dock = rect(-0.6, -57.6, 12.6, -49.9)
    south, east_, _, west_ = S.faces(dock)
    for f in (east_, west_):
        f.plane(low, 5.5, **BRICKS)
    south.cut([box(1.1, low, 4.3, 3.1), box(5.4, low, 8.6, 3.1), box(10.2, low, 11.4, 2.0)], low, 5.5, depth=0.3, behind=dict(color=(66, 68, 70), mat=CORRUGATED), **BRICKS)
    roof(b, dock, 4.8, 0.7, 0.3, (222, 222, 218), BRICKS["color"], BRICK, coping=IRON["color"])
    solid(b, rect(-13.6, -57.6, -0.6, -49.9), 4.3, 4.85, color=(60, 60, 60), mat=PAINT, bottom=True, top_kw=white)
    for u, v in ((-13.2, -57.2), (-6.9, -57.2), (-13.2, -50.6)):
        b.box(up((u, v), 1.6), (0.35, 5.4, 0.35), skip=("-y", "+y"), **IRON)
    equipment(d, rect(5.4, -57, 12, -50.8), 4.8, 98, 0.5)
    S.clear(rect(-13.6, -57.6, 12.6, -49.9))
    # Skylights, air handlers and the dark strip of plant between the two roofs
    for u, v0, v1 in ((-46, -24, -12), (-25, -24, -12), (-25, -10, 0), (-4, -25, 0), (4.6, -25, 0), (30.5, -37, -26), (30.5, -22, 0), (42.6, -37, -26), (42.6, -22, 0)):
        solid(b, rect(u - 0.85, v0, u + 0.85, v1), 10.4, 10.9, color=(190, 190, 186), mat=PAINT)
        b.flat([up(p, 10.93) for p in rect(u - 0.65, v0 + 0.2, u + 0.65, v1 - 0.2)], [(0, 1, 2, 3)], color=(120, 140, 160), mat=GLASS, light=0.004, prog=WITH_LAMPS)
    for v in (-43.0, -46.4):
        solid(b, rect(12.6, v - 0.85, 25, v + 0.85), 10.4, 10.9, color=(190, 190, 186), mat=PAINT)
        b.flat([up(p, 10.93) for p in rect(12.8, v - 0.65, 24.8, v + 0.65)], [(0, 1, 2, 3)], color=(120, 140, 160), mat=GLASS, light=0.004, prog=WITH_LAMPS)
    for u, v, w, l in ((-35, -22, 3.4, 8.0), (-13.5, -18.5, 3.8, 8.4), (14.5, -8.6, 3.6, 8.0), (22.8, -8.6, 3.6, 8.0), (14.5, -22, 3.8, 8.6), (38.0, -9.0, 3.4, 7.0), (-50, -41.5, 9.0, 3.4)):
        y = 6.4 if v < -40 else 10.45
        b.box((u, y + 1.3, -v), (w, 1.9, l), color=(168, 176, 170), mat=PAINT, skip=("-y",))
        d.box((u, y + 0.2, -v), (w * 0.92, 0.4, l * 0.94), color=(60, 60, 60), skip=("-y", "+y"))
        for e in (-0.28, 0.0, 0.28):
            d.lathe([(1.0, 0), (1.0, 0.25), (0.9, 0.25), (0.0, 0.1)], center=(u + (w * 0.0 if l > w else e * w), y + 2.25, -(v + (e * l if l > w else 0))), sides=10, color=(70, 72, 74), mat=PAINT)
    seam = {"color": (58, 58, 58), "mat": CORRUGATED}
    solid(b, rect(7, 3.2, 49, 7.8), 10.4, 17.0, **seam, top_kw=white)
    for u0, u1, hi, lo in ((51.6, 61.6, 18.0, 15.2), (-0.6, 7.0, 18.0, 15.4)):  # stair heads with a sloping roof, glass towards the street
        q = rect(u0, 3.2, u1, 7.8)
        east = u0 > 0
        h = lambda u, v: lo + (hi - lo) * ((u - u0) / (u1 - u0) if east else (u1 - u) / (u1 - u0))
        for f in S.faces(q):
            f.poly(Polygon([(0, 10), (f.n, 10), (f.n, h(*f.c)), (0, h(*f.a))]), **seam)
        lid(b, q, h, color=(56, 56, 56), mat=PAINT)
        f = S.face((u1, 3.2), (u1, 7.8)) if east else S.face((u0, 7.8), (u0, 3.2))
        f.plane(13.9, hi - 0.4, 0.3, f.n - 0.3, 0.04, win=PANE | dict(bay=2.0, storey=3.6875, w=1.9, h=3.6, mull=(0.95, 1.2), seed=0.96, level=0.02), cols=2, rows=1, color=(34, 34, 35))
    garden_roof(S, c, r)
    body = [(-62, -49.5), (-31, -49.5), (-13, -50), (49, -50), (62, -38), (62, c[1]), *arc(c, r, 0, 103.8, 5), (0, 38), (0, 23), (-13, 23), (-13, 4), (-31.5, 4), *arc(bc, br, 4, 84, 5), (-51.2, 27.1), (-62, 27.1)]
    S.place(body, 15)
    return S


def corner(S, low):
    """The old showroom at Second Street: brick piers on stone feet, canopies hung on rods, a glazed steel lantern on the roof.
    Taken from the lidar and a photograph of the guitar maker's time; his signs are gone."""
    b, d = S.b, S.d
    top, eave, pier = 11.0, 11.65, 1.62
    ring = rect(-61.2, 17, -51.2, 27.1)
    south, east, north, west = S.faces(ring)
    for f, s0, s1, out in ((north, 0.4, 9.2, 1.5), (west, 0.7, 10.1, 2.2)):
        w = round((f.n - 3 * pier) / 2 * 32) / 32
        starts = [0, pier + w, f.n - pier]
        f.cut([box(s + pier, low, s + pier + w, 9.4) for s in starts[:2]], low, eave, depth=0.65, **BRICKS)
        for s in starts:
            f.block(s - 0.05, s + pier + 0.05, low, 2.85, 0.07, -0.65, "b", **FOOTING)
        for k, s in enumerate(starts[:2]):
            a, e = s + pier, s + pier + w
            f.plane(1.9, 5.65, a, e, -0.5, win=PANE | dict(bay=w, storey=3.75, w=w - 0.1, h=3.7, mull=(w / 2, 2.5), use=OFFICE + ONE_ROOM, shop=True, blinds=0, level=0.02, seed=0.98), cols=1, rows=1, cell=(k, 0), color=(34, 34, 35))
            f.plane(6.1, 9.4, a, e, -0.5, win=PANE | dict(bay=w, storey=3.3125, w=w - 0.1, h=3.2, mull=(w / 2, 1.6), seed=0.99), cols=1, rows=1, cell=(k, 1), color=(34, 34, 35))
            f.block(a, e, 5.6, 6.1, -0.35, -0.5, "lr", **IRON)
            f.block(a - 0.12, e + 0.12, 9.4, 9.66, 0.05, 0.0, "", b=d, **BRICKS)
        f.block(s0, s1, 5.86, 6.2, out, 0.0, "b", b=b, **IRON)
        b.flat([f.at(s0, 5.86, 0), f.at(s1, 5.86, 0), f.at(s1, 5.86, out), f.at(s0, 5.86, out)], [(0, 1, 2, 3)], color=(186, 180, 168), mat=PAINT, light=0.004, prog=WITH_LAMPS)
        for s in (s0 + 0.5, (s0 + s1) / 2, s1 - 0.5):
            d.beam(f.at(s, 6.2, out - 0.12), f.at(s, 9.8, 0.0), 0.05, 0.05, color=(96, 98, 98), mat=METAL)
        for s in (s0 + 2.4, s1 - 2.4):
            d.box(f.at(s, 5.85, out / 2), (0.22, 0.03, 0.22), yaw=f.yaw, color=(255, 226, 184), mat=LAMP, light=6.0, skip=("+y",))
    south.plane(low, eave, 0.0, 1.0, **BRICKS)
    south.plane(10.5, eave, 1.0, south.n, **BRICKS)
    east.plane(10.5, eave, 0.0, 6.4, **BRICKS)
    east.plane(low, eave, 6.4, east.n, **BRICKS)
    roof(b, ring, top, eave - top, 0.45, (222, 222, 218), BRICKS["color"], BRICK, coping=(206, 202, 192))
    q = rect(-59.2, 18.9, -53.8, 24.3)
    steel = {"color": (92, 95, 97), "mat": PAINT}
    for i, f in enumerate(S.faces(q)):
        f.plane(top, 20.6, win=dict(bay=1.8125, storey=1.59375, w=1.75, h=1.53, mull=(0, 0), bar=0.05, frame=(58, 60, 62), glass=(150, 160, 166), mirror=0.25, blinds=1.0, recess=0.02, use=OFFICE, level=0.002, seed=0.995), cols=3, rows=6, color=(58, 60, 62))
        for k in range(3):  # trusses behind the glass, drawn on it
            y0, y1 = top + 0.2 + 3.2 * k, top + 3.1 + 3.2 * k
            f.rails([y0], 0.2, 0.03, b=b, **steel)
            for a, e in ((0.2, f.n / 2), (f.n - 0.2, f.n / 2)):
                b.beam(f.at(a, y1, 0.0), f.at(e, y0 + 0.2, 0.0), 0.07, 0.14, **steel)
    for p in q:
        b.box(up(p, (top + 20.6) / 2), (0.34, 20.6 - top, 0.34), skip=("-y", "+y"), color=(70, 72, 74), mat=PAINT)
    solid(b, grow(q, 0.3), 20.55, 20.9, color=(70, 72, 74), mat=PAINT, bottom=True, top_kw=dict(color=(222, 222, 218)))


def garden_roof(S, c, r):
    """Terrace on the high part: pavers, a lawn, two dark pavilions joined by a pergola, orange tables."""
    b, d = S.b, S.d
    y = 12.9
    ring = [(0.3, 7.8), (61.7, 7.8), *arc(c, r - 0.3, 0, 103.8, 10), (0.3, 37.7)]
    lawn, deck = rect(48.3, 10, 60.6, 27), [(18.5, 41.6), (18.5, 36.2), (33, 36.2), (33, 29), (46.6, 29), (46.6, 8), (61.2, 8), *arc(c, r - 0.8, 0, 103.8, 10)]
    lid(b, ring, y, color=(176, 174, 168))
    lid(b, Polygon(ccw(deck)).buffer(0).difference(Polygon(lawn)), y + 0.05, color=(112, 104, 96), mat=WOOD)
    lid(b, lawn, y + 0.08, color=(58, 96, 40), mat=TURF)
    upright(b, grow(ccw(ring), -0.25), y, 13.95, inward=True, color=(70, 70, 70), mat=PAINT)
    seam = {"color": (52, 52, 53), "mat": CORRUGATED}
    pane = PANE | dict(bay=1.5, storey=2.8125, w=1.42, h=2.75, mull=(0, 0), use=OFFICE + ONE_ROOM, shop=True, blinds=0, level=0.02, seed=0.97)
    for q, glass in ((rect(12.2, 29.2, 33.2, 36.2), (0, 1, 2)), (rect(34, 5, 46, 29), (1,))):
        for i, f in enumerate(S.faces(q)):
            f.plane(y, 16.6, **seam)
            if i in glass:
                n = int((f.n - 1.0) / 1.5) // 2
                f.plane(y + 0.05, y + 2.85, f.n - 0.4 - 1.5 * n, f.n - 0.4, 0.05, win=pane, cols=n, rows=1, color=(34, 34, 35))
        b.flat([up(p, 16.6) for p in grow(q, 0.5)], [(0, 1, 2, 3)], color=(222, 222, 218))
        for f in S.faces(grow(q, 0.5)):
            f.block(0, f.n, 16.3, 16.6, 0.0, -0.5, "t", **IRON)
    b.flat([up(p, 16.64) for p in rect(40.2, 6, 45.8, 28.6)], [(0, 1, 2, 3)], color=(170, 176, 182))
    for q in (np.array([(34, 28.8), (46, 28.8), (50.5, 28.8)]), np.array([(34, 36.6), (46, 36.6), (50.5, 36.6)])):
        b.beam(up(q[0], 16.6), up(q[2], 16.6), 0.3, 0.5, **IRON)
        for p in q:
            b.box(up(p, (y + 16.4) / 2), (0.32, 16.4 - y, 0.32), skip=("-y", "+y"), **IRON)
    for u in np.arange(34, 50.6, 1.65):
        b.beam(up((u, 28.8), 16.75), up((u, 36.6), 16.75), 0.14, 0.26, **IRON)
    for u0, u1 in ((34.2, 40), (40.2, 46), (46.2, 50.3)):
        v = [up(p, 16.95) for p in rect(u0, 29, u1, 36.4)]
        b.flat(v, [(0, 1, 2, 3), (3, 2, 1, 0)], color=(196, 200, 204))
    for u, v in ((52, 31), (52, 34.5), (56, 32.5), (55.5, 40), (50, 42), (44, 39.5), (38, 39), (26, 38.8)):
        d.box(up((u, v), y + 0.78), (2.0, 0.07, 0.8), color=(214, 66, 30), mat=PAINT)
        for o in (-0.72, 0.72):
            d.box(up((u, v + o), y + 0.48), (1.8, 0.06, 0.3), color=(214, 66, 30), mat=PAINT)
        d.box(up((u, v), y + 0.4), (1.5, 0.76, 0.12), color=(180, 54, 26), mat=PAINT, skip=("+y", "-y"))
    for v in (13.2, 16.4, 19.6):  # roof lights over the offices
        solid(b, rect(11.2, v - 1.0, 24.2, v + 1.0), y, y + 0.7, color=(120, 124, 128), mat=PAINT)
        b.flat([up(p, y + 0.73) for p in rect(11.4, v - 0.8, 24, v + 0.8)], [(0, 1, 2, 3)], color=(110, 140, 170), mat=GLASS, light=0.004, prog=WITH_LAMPS)
    for v in (11.0, 14.6, 18.2, 21.8, 25.4):  # planters along the pavilion
        d.box(up((31.4, v), y + 0.45), (1.3, 0.9, 1.3), color=(90, 92, 94), mat=PAINT, skip=("-y",))
        d.lathe([(0.0, 0.0), (0.7, 0.3), (0.85, 0.9), (0.5, 1.5), (0.0, 1.8)], center=up((31.4, v), y + 0.85), sides=8, color=(74, 88, 44), mat=PLANTING)
    for p in ((49.5, 28.0), (60.0, 28.0), (60.0, 9.0), (49.5, 9.0), (58, 44), (47, 47), (36, 44.6), (24, 41.4)):
        d.tube([up(p, y), up(p, y + 3.2)], 0.05, sides=5, color=(40, 40, 40), mat=PAINT)
        d.lathe([(0.0, -0.1), (0.16, 0), (0.0, 0.12)], center=up(p, y + 3.2), sides=6, color=(255, 214, 160), mat=LAMP, light=2.0)
