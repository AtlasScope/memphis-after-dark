"""Front Street and Madison: Falls, 60 Madison, metro 67, the Madison Hotel, Brinkley Plaza, the Shrine Building, 88 Union."""
import numpy as np
import shapely

from .kit import *  # noqa: F403
from .site import rect


def falls(p):
    """Falls Building, 1910: brown brick between a pale base and two pale storeys under a great metal cornice. Dark: building site."""
    b, d = p.b, p.d
    pale, brown = stone(204, 194, 178), brick(150, 122, 106)
    zinc = paint(104, 106, 102)
    u, v = 23.5, 15.3
    ring = [(-u, -v), (u, -v), (u, v), (5, v), (5, v - 1.6), (-3, v - 1.6), (-3, v), (-u, v)]
    F = p.faces(ring)
    S, E, W = F[0], F[1], F[-1]
    base, step = 8.2, 3.72
    pale0, cor, top = base + 6 * step, base + 8 * step, 43.35
    win = sash(1.32, 2.2, frame=(92, 84, 76), glass=(34, 35, 36), use=FLATS, level=0.0, blinds=0.1)
    street = [(F[2], [4, 4]), (F[6], [4, 4]), (W, [4, 4, 4, 4]), (E, [4, 4, 4, 4]), (S, [4, 4, 4, 4, 4])]
    for f, groups in street:
        g = f.lowest(0, f.L)
        n = len(groups)
        w = f.L / n
        lit = f is not S
        f.blocks([(w * k - (0.6 if k else 0), w * k + (1.2 if k == 0 else 0.6 if k < n else 0), g - 1, base - 1.0) for k in range(n)] + [(f.L - 1.2, f.L, g - 1, base - 1.0)], 0.0, -0.5, faces="flr", **(pale if lit else brown))
        f.blocks([(0, f.L, base - 1.0, base)], 0.0, -0.5, faces="fb", **pale)
        for k in range(n):
            q, r = w * k + (1.2 if k == 0 else 0.6), w * (k + 1) - (1.2 if k == n - 1 else 0.6)
            f.shop(q, r, 4.2, 0.45, 0.6, 0.6, 3, None, (70, 66, 62), stone(120, 116, 108), pale, level=0.0, h0=max(g, f.highest(q, r)))
            f.blocks([(q, r, 4.2, 4.9)], -0.1, -0.5, faces="ftb", **pale).blocks([(q, r, 4.2, 4.2)], 0.0, -0.1, faces="t", **pale)
            f.pane(q, r, 4.9, base - 1.0, -0.5, (3, 1), bar=0.07, frame=(70, 66, 62), use=FLATS, level=0.0, blinds=0.1)
        f.run([(0, 0), (0.12, 0), (0.12, 0.2), (0.35, 0.35), (0.35, 0.5), (0, 0.6)], base - 0.35, caps=False, **pale)
        f.bays(base, pale0, 6, groups, 1.62, win, 0.3, None, brown, brown, sill=(0.16, 0.36, pale), head=(0.22, 0.33, pale))
        strips, piers = f.bays(pale0, cor, 2, groups, 1.62, win, 0.35, None, pale, tone(pale, 0.92))
        f.run([(0, 0), (0.14, 0.04), (0.14, 0.24), (0, 0.32)], pale0 - 0.16, caps=False, **pale)
        for q, r in piers:  # rusticated bands
            f.blocks([(q, r, pale0 + 0.35 + 0.62 * k, pale0 + 0.75 + 0.62 * k) for k in range(10)], 0.09, 0.0, faces="ftb", fine=True, **pale)
        SEAL.press(d, f, [(q + r) / 2 for q, r in piers if r - q > 0.8], base - 0.95, 0.0, 0.9)
        f.wall(0, f.L, cor, cor + 0.3, **brown)
        f.win(0, f.L, cor + 0.3, top - 0.7, 1, 4 * n, sash(1.1, 1.5, frame=(92, 84, 76), use=FLATS, level=0.0), **brown)
        f.wall(0, f.L, top - 0.7, top, **brown)
    big = [(0, 0), (0.15, 0), (0.15, 0.4), (0.4, 0.65), (0.4, 1.0), (1.5, 1.1), (1.5, 1.4), (1.75, 1.7), (1.75, 1.85), (0, 1.95)]
    for line in ([(u, -v + 0.01), (u, v), (5, v)], [(-3, v), (-u, v), (-u, -v), (-u + 1.5, -v)]):
        run(b, line, big, cor - 0.4, **zinc)
    for f in (W, E):
        f.studs(f.row(1.05), 0.4, cor + 0.22, cor + 0.66, 1.4, 0.35, fine=False, **zinc)
    for i in (3, 4, 5):
        F[i].wall(0, F[i].L, F[i].lowest(0, F[i].L) - 1, top, **brown)
    roof(b, ring, 42.9, top, 0.35, (64, 65, 68), brown, zinc)
    steel = cladding(176, 180, 184)
    house(b, rect(-5, -7.0, 5, 6.8), 42.8, 47, steel, (196, 198, 200))
    house(b, rect(-4.6, 8.2, 3.4, 13), 42.8, 47.0, steel, (140, 142, 144))
    house(b, rect(-17.4, 3.4, -5, 6.8), 42.8, 46.1, steel, (170, 174, 178))
    house(b, rect(5, 3.4, 18.7, 6.8), 42.8, 46.1, steel, (170, 174, 178))
    equipment(d, rect(-22, -14, -7, 3), 42.9, 21, 0.8, big=False)
    # Work lights on the empty lower floors, and boards along the pavement.
    for f, s in ((W, 9.0), (W, 21.5), (F[6], 8.0)):
        q = f.low(s)
        f.blocks([(s - 0.35, s + 0.35, q + 3.0, q + 3.2)], 0.25, 0.0, color=(255, 244, 222), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    p.place((-u, -v, u, v), 48)


def mad60(p):
    """60 Madison: parking behind coloured panels, four office floors in ribbons, and a blank tower with big letters."""
    b, d = p.b, p.d
    conc, dark = concrete(182, 176, 168), concrete(114, 114, 115)
    u, v = 22.85, 22.7
    top = 37.0
    main = [(-u, -v), (15, -v), (15, 0), (u, 0), (u, v), (-u, v)]
    F = p.faces(main)
    S, E1, S2, E, N, W = F
    tower = (-u - 0.3, -v - 0.3, -15.5, -8)
    split = W.L + 8 - v  # where the tower starts, along the west front
    base, panels, office = 5.2, 20.4, 35.2
    # River front.
    g = W.lowest(0, W.L)
    W.wall(0, split, g - 1, base, **dark)
    # Five floors of corrugated panels: eleven green bands on dusty pink, a line of concrete at every floor.
    each = (split - 0.7) / 11
    left = 0.7 + each * np.arange(11)
    W.wall(0.7, split, base, panels, **paint(152, 126, 134))
    W.studs(left + each / 2, 1.02, base, panels, 0.02, 0.0, "f", False, **paint(62, 122, 113))
    W.studs([a + each * q for a in left for q in (0.04, 0.14, 0.24, 0.76, 0.86, 0.96)], 0.05, base, panels, 0.03, 0.0, "flr", **paint(134, 106, 114))
    W.studs([a + each * q for a in left for q in (0.4, 0.5, 0.6)], 0.05, base, panels, 0.045, 0.02, "flr", **paint(46, 98, 92))
    W.wall(0, 0.7, base, panels, **conc)
    W.blocks([(0.7, split, base + 3.04 * k - 0.11, base + 3.04 * k + 0.11) for k in range(6)], 0.1, 0.0, faces="ftb", **conc)
    n = 12
    ribbon = dict(w=split / n, h=1.5, recess=0.35, mull=(split / n / 2, 0), bar=0.07, frame=(186, 182, 174), glass=(24, 34, 32), mirror=0.3, use=OFFICE, blinds=0.2)
    W.win(0.9, split, panels, office, 4, n, ribbon | dict(w=(split - 0.9) / n, mull=((split - 0.9) / n / 2, 0)), **conc)
    W.wall(0, 0.9, panels, office, **conc)
    W.blocks([(11.3, 11.9, 2.1, 4.4)], 0.12, 0.0, **paint(196, 40, 44))
    W.wall(0, split, office, top + 0.8, **conc)
    for s in (6.0, 16.0):
        W.pane(s, s + 7.0, g + 0.2, base - 0.9, 0.03, (4, 1), bar=0.06, frame=(60, 60, 60), shop=True, level=0.014, color=dark["color"])
    # The blank stair tower with "metro" from top to bottom and the number beside it.
    T = p.faces(tower)
    for i, f in enumerate(T):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 44.0, **concrete(186, 178, 166))
    t = T[3]
    white = paint(240, 240, 236)
    for k, ch in enumerate("metro"):
        letters(t, ch, t.L * 0.36, 38.0 - 3.05 * k, 2.75, white, "montserrat", 0.32, WITH_LAMPS, weight=500, out=0.3, depth=0.3)
    for ch, h in (("6", 36.9), ("7", 32.1)):
        letters(t, ch, t.L * 0.68, h, 3.9, white, "montserrat", 0.32, WITH_LAMPS, weight=500, out=0.3, depth=0.3)
    t.win(t.L - 2.2, t.L - 1.0, 6.0, 42.0, 10, 1, dict(w=0.7, h=0.8, recess=0.25, frame=(90, 90, 88), use=OFFICE, level=0.004), out=0.02, **concrete(186, 178, 166))
    roof(b, rect(*tower), 43.4, 44.0, 0.3, (150, 148, 142), conc)
    # Madison side: open decks, offices above them; the east wall is blank coursed concrete with a step in it.
    q = 7.6
    g = S.lowest(q, S.L)
    S.wall(q, S.L, g - 1, 1.85, **dark)
    decks(S, 2.2, 6, 3.04, conc, 1.05, q, S.L, 0.2, 0.5, 7.5, top=False)
    S.win(q, S.L, panels, office, 4, 10, ribbon | dict(w=(S.L - q) / 10, mull=((S.L - q) / 20, 0)), **conc)
    S.wall(q, S.L, office, top + 0.8, **conc)
    S.pane(q + 9, q + 15.5, g, g + 3.0, 0.03, (1, 1), bar=0.12, deck=True, use=PARKING, frame=(200, 168, 60), color=dark["color"])
    for f in (E1, S2, E):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, top + 0.8, **tone(conc, 1.02))
        f.blocks([(0, f.L, h, h + 0.08) for h in np.arange(6, top, 3.8)], 0.012, 0.0, faces="f", fine=True, **dark)
    g = N.lowest(0, N.L)
    N.wall(0, N.L, g - 1, base, **conc)
    decks(N, base, 5, 3.04, conc, 1.05, out=0.15, bay=7.5, top=False)
    N.win(0, N.L, panels, office, 4, 14, ribbon | dict(w=N.L / 14, mull=(N.L / 28, 0)), **conc)
    N.wall(0, N.L, office, top + 0.8, **conc)
    low = (15, -v, u, 0)
    for i, f in enumerate(p.faces(low)):
        if i in (0, 1):
            f.wall(0, f.L, f.lowest(0, f.L) - 1, 12.6, **conc)
    roof(b, rect(*low), 12.0, 12.6, 0.3, (150, 148, 142), conc)
    roof(b, main, top, top + 0.8, 0.35, (162, 160, 154), conc)
    shed = paint(206, 206, 202)
    for r, h, c in ((rect(-u + 0.5, -4, -1.5, 17), 41, shed), (rect(15, 17, u - 0.2, v - 0.1), 40, conc), (rect(5, -14, 14.5, 5), 38.6, shed)):
        house(b, r, top - 0.1, h, c, (198, 198, 194), 0.2)
    f = p.face((-u + 0.5, 17), (-u + 0.5, -4))
    f.pane(0.6, f.L - 0.6, top + 1.2, 40.2, 0.03, (8, 1), bar=0.05, frame=(66, 112, 92), glass=(26, 40, 36), mirror=0.3, use=OFFICE, color=shed["color"])
    equipment(d, rect(-14, -22, 4, -5), top, 5, 1.0, big=False)
    p.place([(-u, -v), (u, -v), (u, v), (-u, v)], 44)


def metro67(p):
    """67 Madison, 1925: a palace front of pale stone, nine tall arches to a side, floors in threes between dark belts."""
    b, d = p.b, p.d
    lime, cream = stone(200, 194, 182), brick(206, 192, 162)
    soot = stone(118, 114, 106)
    bronze = (134, 108, 68)
    u, v = 23.5, 23.45
    white = sash(1.18, 1.95, frame=(228, 228, 222), use=FLATS, blinds=0.45, recess=0.2)
    tall = [(-u, 0), (-11, 0), (-11, 5), (-2, 5), (-2, 0), (u, 0), (u, v), (-u, v)]
    f1, f2, f3, top, low = 11.6, 22.35, 33.1, 43.4, 33.6
    N = p.face((u, v), (-u, v))
    W = p.face((-u, v), (-u, -v))
    bay, m = 2.54, (47 - 18 * 2.54) / 2
    for f, end in ((N, N.L), (W, v)):  # end: how far the tall part reaches along this front
        L = f.L
        g = f.lowest(0, L)
        c = [m + bay * (2 * k + 1) for k in range(9)]
        c = [x * L / 47 for x in c]
        # Rusticated base with arches two storeys high.
        arches(f, c, 3.0, 5.0, g - 1.2, 8.1, g + 0.1, 0.7, lime, dict(mull=(4, 5), bar=0.06, frame=bronze, shop=True, use=FLATS + ONE_ROOM, seed=LOBBY, level=0.014, blinds=0.1, color=(150, 120, 78)), None, steps=12, reveal=tone(lime, 0.95))
        KEY.press(d, f, c, 6.15, 0.0, 1.25)
        for q in np.arange(0.6, 8.0, 0.6):  # deep joints between the courses
            f.blocks([(a, a2, q, q + 0.07) for a, a2 in zip([0] + [x + 1.55 for x in c], [x - 1.55 for x in c] + [L])], 0.006, 0.0, faces="f", fine=True, **tone(lime, 0.55))
        f.win(0, L, 8.1, 10.7, 1, 18, dict(w=1.35, h=1.55, mull=(0, 0.78), recess=0.22, bar=0.05, frame=(214, 212, 204), use=FLATS, lift=0.0), **lime)
        f.run([(0, 0), (0.1, 0), (0.1, 0.12), (0, 0.16)], 8.0, caps=(f is N, f is W), **lime)
        # Two or three groups of three storeys; the south half of the river front stops after the second.
        zones = [(f1, f2, 3, L), (f2, f3 if f is N else 29.6, 3 if f is N else 2, L)]
        for h0, h1, rows, reach in zones:
            f.win(0, reach, h0 + 0.35, h1, rows, 18, white, **lime)
            f.wall(0, reach, h0, h0 + 0.35, **lime)
        if f is W:
            f.win(0, end, 29.6, f3, 1, 9, white, **lime)
            f.win(end, L, 29.6, f3, 1, 5, dict(w=3.4, h=2.0, mull=(1.13, 0), recess=0.25, frame=(90, 96, 92), use=FLATS), **lime)
            f.wall(end, L, f3, low, **lime)
            f.run([(0, 0), (0.18, 0.05), (0.18, 0.3), (-0.3, 0.32)], low - 0.1, end, L, **lime)
        f.win(0, end, f3 + 0.35, 40.4, 2, 18 if f is N else 9, white, **lime)
        f.wall(0, end, f3, f3 + 0.35, **lime)
        f.wall(0, end, 40.4, 42.2, **lime)
        n = 18 if f is N else 9
        f.blocks([((k + 0.5) * end / n - 0.75, (k + 0.5) * end / n + 0.75, 40.75, 41.7) for k in range(n)], 0.05, 0.0, faces="flrtb", fine=True, **tone(lime, 1.04))
        for h, e in ((f2, L), (f3, end)):
            f.run([(0, 0), (0.16, 0.05), (0.16, 0.25), (0.3, 0.32), (0.3, 0.42), (0, 0.5)], h - 0.25, 0, e, caps=(f is N, f is W), **soot)
        # Quoins on the corners.
        for s in [0.0, L - 1.3 if f is N else end - 1.3]:
            f.blocks([(s + (0.35 if k % 2 and s > 0 else 0), s + 1.3 - (0.35 if k % 2 and s == 0 else 0), h, h + 0.52) for k, h in enumerate(np.arange(f1 + 0.4, 39.8, 0.62))], 0.07, 0.0, faces="flrtb", fine=True, **lime)
        IRON.press(d, f, [x for x in c if x < end or f is W], 5.0, -0.62, 1.5)
    # Entablature over the base and the great cornice.
    run(b, [(u, v - 5.4), (u, v), (-u, v), (-u, -v)], [(0, 0), (0.1, 0), (0.1, 0.3), (0.2, 0.36), (0.2, 0.58), (0.55, 0.66), (0.6, 0.85), (0, 0.95)], 10.7, **soot)
    for f in (N, W):
        crest(f, 11.05, "dentil", 0.205, 0.22, 0.3, 0.15, look=soot)
    big = [(0, 0), (0.12, 0), (0.12, 0.3), (0.35, 0.45), (0.35, 0.75), (1.4, 0.85), (1.4, 1.15), (1.6, 1.4), (1.6, 1.55), (0, 1.6)]
    run(b, [(u - 0.01, v - 6), (u, v), (-u, v), (-u, 0), (-u + 2, 0)], big, 41.9, **lime)
    N.studs(N.row(1.27), 0.42, 42.4, 42.74, 1.3, 0.3, fine=False, **lime)
    W.studs(np.arange(0.64, v, 1.27), 0.42, 42.4, 42.74, 1.3, 0.3, fine=False, **lime)
    # East side: two windows of stone, then cream brick with a few small windows; the south side is plain.
    E = p.face((u, -v), (u, v))
    g = E.lowest(0, E.L)
    turn = E.L - 5.4
    E.wall(0, turn, g - 1, 8, **cream)
    E.wall(turn, E.L, g - 1, 10.7, **lime)
    E.win(turn, E.L, f1, f3, 6, 2, white, **lime)
    E.win(turn, E.L, f3, 40.4, 2, 2, white, **lime)
    E.wall(turn, E.L, 40.4, 42.2, **lime)
    E.wall(turn, E.L, 10.7, f1, **lime)
    small = sash(0.85, 1.45, frame=(214, 210, 200), use=FLATS)
    E.win(v, turn, 8, top - 2, 9, 2, small, **cream)
    E.win(0, v, 8, f3, 7, 2, small, **cream)
    high = top + 0.75
    E.wall(v, turn, top - 2, high, **cream)
    E.wall(turn, E.L, 42.2, high, **lime)
    N.wall(0, N.L, 42.2, high, **lime)
    W.wall(0, v, 42.2, high, **lime)
    E.wall(0, v, f3, low, **cream)
    S = p.face((-u, -v), (u, -v))
    S.wall(0, S.L, S.lowest(0, S.L) - 1, 6, **cream)
    S.win(0, S.L, 6, f3, 8, 15, sash(1.05, 1.7, frame=(214, 210, 200), use=FLATS), **cream)
    S.wall(0, S.L, f3, low, **cream)
    # South wall of the tall part, its notch, and the light court of the low part.
    R = p.faces(tall)
    for i, cols in ((0, 4), (1, 1), (2, 3), (3, 1), (4, 9)):
        R[i].win(0, R[i].L, f3 - 0.3, 41.2, 2, cols, sash(1.05, 1.7, frame=(214, 210, 200), use=FLATS), **cream)
        R[i].wall(0, R[i].L, 41.2, high, **cream)
    well = rect(-5.5, -16, 6.5, -1.5)
    for q, r in zip(well, np.roll(well, -1, 0)):
        f = p.face(r, q)
        f.win(0, f.L, 8, low, 7, max(2, int(f.L / 3)), sash(1.05, 1.7, frame=(214, 210, 200), use=FLATS), ao=0.7, **cream)
    lid(b, well, 8.0, **matte(140, 138, 132))
    r = rect(-u, -v, u, 0)
    lid(b, r, f3 - 0.1, [well], **matte(150, 148, 142))
    lid(b, rect(-11, 0, -2, 5), f3 - 0.1, **matte(150, 148, 142))
    for a, c in (((u, -v), (-u, -v)), ((u, 0), (u, -v)), ((-u, -v), (-u, 0))):
        f = p.face(a, c).sub(0, float(np.hypot(*np.subtract(c, a))), 0.35)
        f.wall(0, f.L, f3 - 0.1, low, ao=0.8, **cream)
    for q, r in zip(well, np.roll(well, -1, 0)):  # the light court has a parapet too
        f = p.face(q, r).sub(0, float(np.hypot(*np.subtract(r, q))), 0.25)
        f.blocks([(-0.25, f.L + 0.25, f3 - 0.1, low)], 0.0, -0.25, faces="ft", **cream)
    for f in (S, E.sub(0, v), W.sub(v, W.L)):
        f.blocks([(0, f.L, low, low)], 0.0, -0.35, faces="t", **lime)
    roof(b, tall, 43.5, high, 0.4, (152, 150, 144), cream, lime)
    walls(b, rect(-18.0, 5.5, -5.0, 16.2), 43.4, 45.0, part=0, **cream)
    green = paint(86, 124, 108)
    hip(b, rect(-18.0, 5.5, -5.0, 16.2), 45.0, 2.9, 0.5, **green)
    house(b, rect(-2.6, 5.2, 13, 16.6), 43.4, 51.5, cream, coping=lime, part=b.glazing(bay=4.0, storey=3.9, w=2.4, h=1.7, mull=(0.8, 0), frame=(90, 120, 104), use=FLATS))
    house(b, rect(-2.6, 0.2, 13, 5.2), 43.4, 47.9, cream, coping=lime)
    house(b, rect(3.2, 0.8, 6.8, 5.2), 47.6, 51.8, cream, coping=lime)
    house(b, rect(13, 1.0, 15.2, 14.6), 43.4, 47.8, cream, coping=lime)
    house(b, rect(15.2, 2.2, 21.4, 14.5), 43.4, 45.2, cream, (170, 168, 162), coping=lime)
    house(b, rect(15.2, -7.8, 17.2, 0.2), f3 - 0.2, 42.2, cream, coping=lime)
    house(b, rect(17, -v + 0.3, u - 0.2, -10), f3 - 0.2, 39, cream, coping=lime)
    house(b, rect(-15, -v + 0.3, -8.2, -17.2), f3 - 0.2, 38.2, cream, coping=lime)
    house(b, rect(-15, -17.2, -8.2, -13.6), f3 - 0.2, 36.9, cream, coping=lime)
    equipment(d, rect(-22, 16, 22, 23), 43.5, 14, 0.7, big=False)
    # Small blade sign at the corner of the alley, and posters in the first arches.
    blade(p, N, 0.9, 3.4, 6.6, 0.95, 0.2, paint(186, 84, 38), "metro67", dict(color=from_photo(244, 238, 226), mat=PAINT), 0.42, "montserrat", 0.14, weight=600)
    p.place([(-u, -v), (u, -v), (u, v), (-u, v)], 53)


def madhotel(p):
    """Tennessee Trust Building, 1907: a hotel with a white base, brown brick shaft, crested cornice and a terrace on the roof."""
    b, d = p.b, p.d
    white, brown = stone(206, 199, 186), brick(146, 124, 108)
    pale = brick(206, 192, 176)
    dark = (44, 46, 46)
    u, v = 11.5, 11.45
    S, E, N, W = p.faces((-u, -v, u, v))
    g = N.lowest(0, N.L)
    b0, b1, shaft, step = 7.0, 8.6, 12.9, 3.72
    top3 = shaft + 10 * step  # the ornamented storeys start here
    attic, eave, deck = top3 + 2 * step, 59.4, 60.6
    # Madison front, street level: five tall openings between rusticated piers, a dark band half way up.
    x = [1.2, 5.35, 9.45, 13.55, 17.65, 21.8]
    pier = [(0, x[0]), *[(q - 0.55, q + 0.55) for q in x[1:-1]], (x[-1], N.L)]
    N.blocks([(q, r, g - 1, b0 - 0.4) for q, r in pier], 0.0, -0.8, faces="flr", **white)
    for h in np.arange(0.55, b0 - 0.5, 0.55):
        N.blocks([(q, r, h, h + 0.07) for q, r in pier], 0.008, 0.0, faces="f", fine=True, **tone(white, 0.5))
    N.blocks([(0, N.L, b0 - 0.4, b1 - 0.35)], 0.0, -0.8, faces="fb", **white)
    for k in range(5):
        q, r = x[k] + (0.0 if k == 0 else 0.55), x[k + 1] - (0.0 if k == 4 else 0.55)
        h = N.highest(q, r)
        door = k == 2
        N.hollow(q, r, h, b0 - 0.4, 0.8, "lrt", **white)
        if door:
            N.pane(q, r, h, h + 2.75, -0.8, (2, 1), bar=0.12, frame=(142, 88, 46), glass=(40, 30, 22), use=HOTEL, level=0.02, blinds=0.0)
            N.pane(q, r, h + 2.75, 4.0, -0.8, (2, 1), bar=0.07, frame=(142, 88, 46), use=HOTEL, level=0.02, blinds=0.0)
            N.blocks([(q, r, h - 0.6, h + 0.02)], 0.35, -0.8, faces="flrt", **stone(150, 146, 140))
            N.number("79", (q + r) / 2, h + 2.95, -0.78)
        else:
            N.blocks([(q, r, h - 1, h + 0.55)], -0.5, -0.8, faces="ft", **stone(70, 72, 72))
            N.pane(q, r, h + 0.55, 4.0, -0.78, (2, 2), bar=0.06, frame=dark, use=HOTEL + ONE_ROOM, seed=LOBBY, level=0.016, blinds=0.1, shop=True)
        N.blocks([(q, r, 4.0, 4.75)], -0.62, -0.8, faces="ftb", **paint(52, 54, 52))
        N.pane(q, r, 4.75, b0 - 0.4, -0.78, (3, 1), bar=0.06, frame=dark, use=HOTEL, level=0.014, blinds=0.3)
        if not door:
            N.awning(q - 0.05, r + 0.05, 3.95, 1.15, 0.75, (34, 34, 36), 0.18)
    LANTERN.press(d, N, [q for q in x[1:-1]], 3.35, 0.0, 1.15)
    # Center Lane: the stone of the base goes round the corner, with barred windows and nothing to look at.
    W.wall(0, W.L, W.lowest(0, W.L) - 1, b0, **white)
    W.blocks([(0, W.L, h, h + 0.07) for h in np.arange(0.55, b0 - 0.5, 0.55)], 0.008, 0.0, faces="f", fine=True, **tone(white, 0.5))
    for s in (3.9, 7.8, 15.2, 19.0):
        W.pane(s - 0.85, s + 0.85, 3.3, 5.6, 0.02, (4, 1), bar=0.05, frame=dark, use=HOTEL, level=0.004, blinds=0.8)
        W.blocks([(s - 1.0, s + 1.0, 3.08, 3.3)], 0.1, 0.0, faces="flrtb", **tone(white, 0.94))
    side = [(u, v - 2.6), (u, v), (-u, v), (-u, -v)]
    # The wide canopy with the name in tall narrow letters and bulbs under its edge.
    m = N.L / 2
    ch = max(3.55, N.highest(m - 3, m + 3) + 3.25)
    N.blocks([(m - 3.7, m + 3.7, ch, ch + 0.62)], 2.7, 0.0, soft=0.8, **paint(70, 72, 62))
    c = N.sub(m - 3.7, m + 3.7, 2.7)
    ink = paint(244, 242, 232)
    letters(c, "MADISON", 3.7, ch + 0.13, 0.36, ink, "limelight", 0.35, side=None, spacing=0.16, out=0.015, depth=0.01)
    for a in (p.face(N.plan(m - 3.7), N.plan(m - 3.7, 2.7)), p.face(N.plan(m + 3.7, 2.7), N.plan(m + 3.7))):
        letters(a, "MADISON", a.L / 2, ch + 0.17, 0.26, ink, "limelight", 0.35, side=None, spacing=0.05, out=0.015, depth=0.01)
    BULB.press(d, c, c.row(0.42), ch - 0.05, -0.16)
    for s in (m - 2.8, m + 2.8):
        d.beam(N.at(s, ch + 0.6, 2.4), N.at(s, ch + 2.6, 0.0), 0.05, 0.05, **paint(40, 40, 40))
    # Entablature with its scroll, then the second storey under giant keystones.
    run(b, side, [(0, 0), (0.1, 0), (0.1, 0.3), (0.05, 0.34), (0.05, 0.8), (0.16, 0.88), (0.34, 1.02), (0.34, 1.16), (0, 1.25)], b0 - 0.1, **white)
    WAVE.press(d, N, N.row(0.62), b0 + 0.27, 0.05, 0.55)
    for f in (N, W):
        w = f.L / 6
        f.bays(b1 - 0.4, shaft - 1.0, 1, [1] * 6, 2.0, pair(1.75, 2.7, mull=(0.87, 0.95), frame=(222, 220, 212), use=HOTEL, lift=-0.1), 0.4, None, white, tone(white, 0.95))
        for h in np.arange(b1 + 0.1, shaft - 1.1, 0.42):
            f.blocks([(w * k - w * 0.5 + 1.0 if k else 0, w * k + w * 0.5 - 1.0 if k < 6 else f.L, h, h + 0.06) for k in range(7)], 0.006, 0.0, faces="f", fine=True, **tone(white, 0.5))
        VOUSSOIR.press(d, f, [w * (k + 0.5) for k in range(6)], shaft - 1.45, 0.0)
        f.wall(0, f.L, shaft - 1.0, shaft, **white)
    run(b, side, [(0, 0), (0.08, 0), (0.08, 0.3), (0.3, 0.5), (0.36, 0.7), (0, 0.8)], shaft - 0.55, **white)
    # Brown shaft: three bays between broad piers, two double windows to a bay, brick panels with roundels.
    win = pair(1.95, 2.1, frame=(222, 219, 210), use=HOTEL, lift=0.25, blinds=0.5)
    for f in (N, W):
        g3 = f.L / 3
        for zone, rows, look in (((shaft, top3), 10, brown), ((top3, attic), 2, tone(brown, 0.94))):
            f.bays(*zone, rows, [2, 2, 2], 2.55, win, 0.32, None, look, tone(look, 0.9), sill=(0.12, 0.42, white) if rows == 10 else None)
        f.blocks([(g3 * k + a, g3 * k + a + 2.0, shaft + step * r + 0.16, shaft + step * r + 0.62) for k in range(3) for a in (g3 / 2 - 2.3, g3 / 2 + 0.3) for r in range(1, 10)], -0.27, -0.32, faces="ft", fine=True, **tone(brown, 1.08))
        f.blocks([(g3 * k - (0.5 if k else 0), g3 * k + (0.5 if k < 3 else 0), shaft, attic) for k in range(4)], 0.14, 0.0, faces="flr", **tone(brown, 1.04))
        SEAL.press(d, f, [0.6, g3, 2 * g3, f.L - 0.6], top3 - 0.9, 0.14, 1.1)
        f.win(0, f.L, attic, eave - 0.9, 1, 12, dict(w=1.15, h=1.15, recess=0.22, mull=(0.57, 0), bar=0.05, frame=(222, 219, 210), use=HOTEL, lift=0.1), **tone(brown, 0.95))
        f.wall(0, f.L, eave - 0.9, eave, **white)
    run(b, side, [(0, 0), (0.1, 0.02), (0.1, 0.2), (0.24, 0.3), (0.24, 0.44), (0, 0.5)], top3 - 0.2, **white)
    run(b, side, [(0, 0), (0.1, 0), (0.1, 0.32), (0.28, 0.42), (0.28, 0.58), (0, 0.65)], attic - 0.4, **white)
    crest(N, attic - 0.36, "dentil", 0.105, 0.24, 0.28, 0.14, look=white)
    # Cornice on blocks with a crest of leaves; it runs round the street sides and along the east.
    big = [(0, 0), (0.1, 0), (0.1, 0.22), (0.25, 0.3), (0.25, 0.5), (0.95, 0.62), (0.95, 0.85), (1.15, 1.1), (1.15, 1.22), (0, 1.3)]
    round_ = [(u, -v), (u, v), (-u, v), (-u, -v), (-u + 2.6, -v)]
    run(b, round_, big, eave - 0.55, **white)
    for f in (N, W, E):
        f.studs(f.row(0.62), 0.24, eave - 0.24, eave + 0.02, 0.86, 0.22, fine=f is E, **white)
        CREST.press(d, f, f.row(0.92), eave + 0.74, 0.92)
        SPUR.press(d, f, f.row(0.92)[:-1] + f.L / len(f.row(0.92)) / 2, eave + 0.74, 0.92)
    # East side: pale and blank, with a tall slot for two rows of windows and small ones at the top. South: banks of four.
    g = E.lowest(0, E.L)
    slot = (E.L * 0.36, E.L * 0.56)
    hole = arch_shape(sum(slot) / 2, slot[1] - slot[0], 13.0, attic - 1.4, 0.9, 8)
    E.cut([hole], g - 1, attic - 0.4, 0.9, **pale)
    E.win(*slot, 13.0, attic - 1.4, 11, 2, sash(0.95, 1.8, frame=(210, 206, 198), use=HOTEL), out=-0.9, **tone(pale, 0.92))
    E.win(0, E.L, attic - 0.4, attic + 1.9, 1, 6, sash(1.0, 1.6, frame=(210, 206, 198), use=HOTEL), **pale)
    E.win(0, E.L, attic + 1.9, eave, 1, 6, dict(w=0.8, h=0.8, arch=1.0, recess=0.2, bar=0.05, frame=(210, 206, 198), use=HOTEL), **pale)
    g = S.lowest(0, S.L)
    tan = brick(182, 158, 134)
    S.wall(0, S.L, g - 1, 5.4, **tan)
    S.bays(5.4, attic + 2.0, 14, [4, 4, 4], 1.32, sash(1.02, 2.0, frame=(214, 210, 200), use=HOTEL), 0.16, None, tan, tan)
    S.wall(0, S.L, attic + 2.0, deck + 0.9, **tan)
    for f in (N, W, E):
        f.wall(0, f.L, eave + 0.6, deck + 0.9, **white)
    # Roof terrace: boards, a glass rail, the white bar at the river side, lamps on strings, a coloured edge of light.
    inner = roof(b, rect(-u, -v, u, v), deck, deck + 0.9, 0.35, (150, 118, 88), white) and rect(-u + 0.4, -v + 0.4, u - 0.4, v - 0.4)
    plaster, felt = dict(color=from_photo(196, 178, 152), mat=MATTE), (170, 166, 158)
    for r, y0, y1 in (((-1.3, -7.2, 11.4, 5.4), deck, 64.3), ((-1.3, 5.4, 2.7, 9.6), deck, 65.0), ((2.9, -4.4, 11.4, 1.8), 64.0, 69.0), ((7.6, 1.8, 11.4, 3.2), 64.0, 66.4)):
        house(b, rect(*r), y0 - 0.1, y1, plaster, felt, 0.3)
    house(b, rect(3.1, 5.6, 6.9, 9.6), deck, 62.6, paint(206, 206, 200), (196, 196, 192), 0.1, part=louvre(b, (206, 206, 200), 1.8, 1.6))
    for k in range(6):
        cone(b, (4.1 + 0.9 * (k % 3), 6.7 + 1.5 * (k // 3)), [(0.4, 62.5), (0.4, 62.75), (0.32, 62.75), (0.0, 62.62)], 10, **paint(70, 74, 76))
    # The bar: a white glazed pavilion along the penthouse, seen from above in June 2025.
    room = (-7.5, -9.8, -1.3, 3.4)
    for f in p.faces(room):
        f.pane(0, f.L, deck + 0.35, deck + 2.75, 0.0, (max(2, int(f.L / 1.3)), 1), bar=0.05, frame=(236, 236, 232), use=SHOP + ONE_ROOM, seed=TABLES, level=0.05, blinds=0.0, shop=True, color=(232, 232, 228))
        f.wall(0, f.L, deck, deck + 0.35, **paint(236, 236, 232))
    b.prism(shapely.Polygon(rect(-8.1, -10.4, -1.2, 4.0)), deck + 2.75, deck + 3.0, bottom=True, **paint(238, 238, 234))
    for q in ((-9.0, 7.6), (-5.4, 7.4)):  # parasols on the open north end
        b.tube([up(q, deck), up(q, deck + 2.5)], 0.03, sides=5, **paint(220, 220, 214))
        tent(b, rect(q[0] - 1.35, q[1] - 1.35, q[0] + 1.35, q[1] + 1.35), deck + 2.25, deck + 2.75, **matte(142, 190, 186))
        d.box(up(q, deck + 0.37), (1.0, 0.74, 1.0), **wood(128, 104, 84))
    for q in ((-9.3, -7.5), (-9.3, -3.5), (-9.3, 0.5), (-1.9, 10.2), (-7.4, 10.2)):
        d.box(up(q, deck + 0.38), (0.9 if q[1] < 9 else 2.6, 0.76, 2.6 if q[1] < 9 else 0.5), **wood(120, 96, 78))
    railing(d, [(q[0], q[1], deck + 0.9) for q in inner] + [(*inner[0], deck + 0.9)], 0.55, 2.2, "glass")
    edge = [(-u + 0.2, v - 0.2), (-u + 0.2, -v + 0.2)], [(u - 0.2, v - 0.2), (-u + 0.2, v - 0.2)]
    for (a, c), hue in zip(edge, ((236, 60, 190), (70, 230, 120))):  # as photographed in January 2015
        f = p.face(a, c)
        f.blocks([(0.3, f.L - 0.3, deck + 0.9, deck + 0.98)], 0.06, 0.0, faces="ftb", color=hue, mat=SIGN, light=1.1, prog=WITH_POWER)
    for k, s in enumerate(np.linspace(-9, 9, 5)):  # strings of small bulbs from the bar's roof to the parapet
        a, c = np.array([-8.1 if s < 4 else -1.3, s * 0.86, deck + (2.95 if s < 4 else 3.4)]), np.array([-u + 0.4, s, deck + 2.5])
        t = np.linspace(0, 1, 12)
        q = a + (c - a) * t[:, None] - np.array([0, 0, 0.3 if s < 4 else 0.8]) * (4 * t * (1 - t))[:, None]
        d.tube([(e, h, -n) for e, n, h in q], 0.012, sides=3, caps=False, color=(30, 30, 30))
        f = Face(d, d, (0, 0), (1, 0))
        BULB.press(d, f, q[1:-1, 0], q[1:-1, 2] - 0.06, -q[1:-1, 1], 0.8)
        b.tube([(-u + 0.4, deck, -s), (-u + 0.4, deck + 2.6, -s)], 0.04, sides=5, color=(60, 60, 60), mat=PAINT)
    p.place((-u, -v, u, v), 69)


def brinkley(p):
    """Lowenstein's store, 1924: white glazed brick, Egyptian columns, balconies and a turquoise copper cornice. Three cut corners."""
    b, d = p.b, p.d
    tile, tc = brick(228, 224, 212), stone(222, 216, 202)
    slate, copper = stone(62, 68, 66), paint(112, 158, 140)
    frame = (34, 42, 40)
    u, v, cut = 23.3, 23.25, 3.2
    ring = [(-u + cut, -v), (u - cut, -v), (u, -v + cut), (u, v - cut), (u - cut, v), (-u, v), (-u, -v + cut)]
    F = p.faces(ring)
    base, plinth, order, shaft = 6.6, 7.8, 16.7, 17.9
    step = 4.32
    bal = shaft + 4 * step  # floor with the balustrades
    eave, top = 38.7, 41.6
    win = dict(mull=(0, 0.0), bar=0.05, recess=0.12, frame=frame, use=OFFICE, blinds=0.35, glass=(24, 28, 30))
    for i, f in enumerate(F[:5] + [F[6]]):
        L = f.L
        corner = L < 6
        groups = [1] if corner else [1, 3, 3, 3, 3, 1]
        g = f.lowest(0, L)
        n = 1 if corner else 6
        # Dark polished base with bronze shopfronts; the corner towards Main and Monroe holds a door.
        w = L / n
        q0 = 0.55
        f.blocks([(w * k - (0.4 if k else 0), w * k + (0.4 if 0 < k < n else q0 if k == 0 else 0), g - 1, 5.0) for k in range(n)] + [(L - q0, L, g - 1, 5.0)], 0.0, -0.6, faces="flr", **slate)
        f.blocks([(0, L, 5.0, base)], 0.0, -0.6, faces="fb", **slate)
        f.blocks([(0, L, 5.15, 5.24), (0, L, 6.3, 6.42)], 0.03, 0.0, faces="ftb", fine=True, **metal(150, 128, 92))
        for k in range(n):
            q, r = w * k + (q0 if k == 0 else 0.4), w * (k + 1) - (q0 if k == n - 1 else 0.4)
            f.shop(q, r, 5.0, 0.5, 0.45, 1.1, 1 if corner else 3, ((q + r) / 2, 1.9) if corner or k == 2 else None, (168, 150, 112), slate, slate, use=OFFICE + ONE_ROOM if corner or k == 2 else SHOP, level=0.016, number="80" if k == 2 else None)
            if not corner and k not in (0, 5, 2):
                for a in np.linspace(q, r, 3)[:-1]:
                    e = a + (r - q) / 2
                    s = np.linspace(a + 0.05, e - 0.05, 6)
                    for j, (s0, s1) in enumerate(zip(s, s[1:])):  # striped canvas
                        f.awning(s0, s1, 3.9, 1.2, 0.8, (30, 30, 32) if j % 2 == 0 else (226, 218, 196), 0.2, fine=True)
        f.blocks([(0, L, base, plinth)], 0.12, -0.3, faces="ftb", **tc)
        f.run([(0, 0), (0.1, 0.03), (0.1, 0.2), (0, 0.26)], plinth - 0.2, caps=False, mitre=0.414, **tc)
        module, deep = 2.05, 0.42
        kw = dict(ends=(L - 1.75) / 2) if corner else {}
        module = 1.75 if corner else module
        # Second and third floors: one order of papyrus columns, reliefs between the windows.
        strips, piers = f.bays(plinth, order, 2, groups, module, win | dict(w=1.5, h=2.9, mull=(0, 2.0), lift=0.25), deep, wall=tile, fill=tc, **kw)
        f.bays(shaft, bal, 4, groups, module, win | dict(w=1.55, h=2.75, mull=(0, 1.38), lift=0.1), deep, wall=tile, fill=tc, sill=(0.16, 0.3, tc), **kw)
        f.bays(bal, eave - 0.9, 1, groups, module, win | dict(w=1.55, h=2.0, lift=0.45), deep, wall=tile, fill=tc, **kw)
        f.blocks([(q, r, h0, h1) for q, r in piers for h0, h1 in ((order, shaft), (eave - 0.9, eave))], 0.0, -deep, faces="f", **tc)
        inner = [(s0 + module * j, len(range(1)), s0, s1) for (s0, s1), c in zip(strips, groups) for j in range(1, c)]
        PAPYRUS.press(b, f, [q[0] for q in inner], plinth + 0.02, -deep + 0.05)
        f.blocks([(q[0] - 0.22, q[0] + 0.22, h0, h1) for q in inner for h0, h1 in ((shaft, bal), (bal + 1.3, eave - 0.9))], -0.12, -deep, faces="flr", **tile)
        cells = [s0 + module * (j + 0.5) for (s0, s1), c in zip(strips, groups) for j in range(c)]
        f.blocks([(q, r, order, order + 0.5) for q, r in strips] + [(q, r, order + 0.5, shaft - 0.1) for q, r in strips] + [(q, r, shaft - 0.1, shaft + 0.08) for q, r in strips], [-0.02] * len(strips) + [-0.1] * len(strips) + [0.1] * len(strips), -deep, faces="ftb", **tc)
        RELIEF.press(d, f, cells, plinth + 4.0, -deep, 0.95)
        # Balconies of the eighth floor, reliefs on the piers under the eaves.
        for q, r in strips:
            f.blocks([(q, r, bal + 0.1, bal + 0.35), (q, r, bal + 1.15, bal + 1.32)], 0.06, -deep, faces="ftb", **tc)
            crest(f, bal + 0.35, "baluster", -0.02, 0.8, 0.29, 0.13, q, r, tc, 0.2)
        RELIEF.press(d, f, [(q + r) / 2 for q, r in piers if r - q > 1.2], eave - 0.88, 0.0, 0.95)
        f.wall(0, L, eave - 0.9, eave, out=-0.02, **tc) if corner else f.blocks([(q, r, eave - 0.9, eave) for q, r in strips], -0.02, -deep, faces="fb", **tc)
        crest(f, eave + 0.35, "dentil", 0.36, 0.34, 0.5, 0.26, look=copper)
        LEAF.press(d, f, f.row(0.78), top - 0.42, 1.12)
        if corner or i in (1, 3):
            SCONCE.press(d, f, [L / 2 - 1.55, L / 2 + 1.55] if corner else [], 10.3, 0.0)
    line = [(-u, v), (-u, -v + cut), (-u + cut, -v), (u - cut, -v), (u, -v + cut), (u, v - cut), (u - cut, v), (-u, v)][1:]
    run(b, line, [(0, 0), (0.2, 0.0), (0.2, 0.3), (0.35, 0.34), (0.35, 0.75), (0.9, 1.05), (1.25, 1.1), (1.25, 1.75), (1.35, 1.95), (1.35, 2.3), (1.1, 2.5), (0, 2.5)], eave, **copper)
    # Flags on slanting poles beside the corner towards Main Street.
    c = F[1]
    for s in (c.L / 2 - 1.55, c.L / 2 + 1.55):
        a, e = c.at(s, 10.6, 0.3), c.at(s, 12.7, 2.1)
        d.tube([a, e], [0.045, 0.03], sides=6, color=from_photo(210, 206, 196), mat=PAINT)
        flag(d, (e[0], -e[2]), e[1] - 0.05, 1.5, 1.0, float(np.arctan2(-1, -0.6)))
    # West side: beige brick with small windows, a parapet all round, plant on the river side.
    P = F[5]
    beige = brick(200, 190, 176)
    P.wall(0, P.L, P.lowest(0, P.L) - 1, 6, **beige)
    P.win(0, P.L, 6, 40.4, 8, 8, sash(1.0, 1.5, frame=(90, 88, 84), use=OFFICE), **beige)
    for f in F[:5] + [F[6]]:
        f.wall(0, f.L, eave, top + 0.4, **tile)
    P.wall(0, P.L, 40.4, top + 0.4, **beige)
    roof(b, ring, 40.9, top + 0.4, 0.4, (184, 182, 174), tile)
    house(b, rect(-15, -14, 15, 16), 40.8, 45, dict(color=from_photo(214, 210, 200), mat=MATTE), (188, 186, 178))
    house(b, rect(-u + 0.2, 14, -15, v - 0.2), 40.8, 48, beige)
    house(b, rect(-u + 0.2, -3, -15.2, 9), 40.8, 50, beige)
    house(b, rect(-u + 0.6, -13, -15.2, -8), 40.8, 51.5, beige)
    house(b, rect(4, -6, 8, 5), 44.9, 47.6, dict(color=from_photo(206, 202, 192), mat=MATTE))
    equipment(d, rect(-14, -13, 14, 15), 45, 31, 1.0, keep=[rect(4, -6, 8, 5)], big=True)
    p.place(ring, 51)


def shrine(p):
    """Shrine Building, 1923: buff brick with a terracotta base, and the Shriners' halls behind great windows at the top."""
    b, d = p.b, p.d
    buff, tc = brick(206, 194, 172), stone(216, 206, 186)
    u, v = 22.85, 7.95
    S, E, N, W = p.faces((-u, -v, u, v))
    frame = (70, 70, 66)
    base, low9, hall, hall2, casements, top = 8.0, 29.85, 32.0, 38.0, 42.3, 48.5
    line = [(-u, v), (-u, -v), (u, -v), (u, v)]
    for f, n in ((W, 3), (S, 9), (E, 3)):
        w = f.L / n
        g = f.lowest(0, f.L)
        c = [w * (k + 0.5) for k in range(n)]
        # Shops and a mezzanine between slim enamelled columns with swags above. The end piers are as wide as the shops are deep.
        side = lambda k: 0.4 if 0 < k < n else 0.5
        f.blocks([(w * k - (side(k) if k else 0), w * k + (side(k) if k < n else 0), g - 1, base - 1.3) for k in range(n + 1)], 0.0, -0.5, faces="flr", **tc)
        f.blocks([(0, f.L, base - 1.3, base)], 0.0, -0.5, faces="fb", **tc)
        for k in range(n):
            q, r = w * k + side(k), w * (k + 1) - side(k + 1)
            f.shop(q, r, 4.4, 0.45, 0.5, 0.7, 3, ((q + r) / 2, 1.9) if (f is S and k == 4) or (f is W and k == 1) else None, (56, 56, 54), stone(74, 72, 68), tc, use=SHOP if f is W else FLATS + ONE_ROOM, level=0.014, number="66" if f is S else None)
            f.blocks([(q, r, 4.4, 5.0)], -0.2, -0.5, faces="ftb", **tc).blocks([(q, r, 4.4, 4.4)], 0.0, -0.2, faces="t", **tc)
            f.pane(q, r, 5.0, base - 1.3, -0.5, (3, 1), bar=0.06, frame=(56, 56, 54), use=FLATS)
        SHAFTS.press(b, f, [w * k for k in range(1, n)], max(g, 0) + 0.1, 0.0, (base - 1.4 - max(g, 0)) / 6.6)
        SWAG.press(d, f, c, base - 1.15, 0.0, 1.0)
        # Seven office floors in threes, a low attic, then the two great halls.
        win = sash(1.3, 1.95, frame=frame, use=FLATS)
        f.bays(base, low9, 7, [3] * n, 1.42, win, 0.2, None, buff, buff, sill=(0.12, 0.3, tc))
        f.bays(low9, hall, 1, [3] * n, 1.42, dict(w=1.1, h=1.0, recess=0.15, mull=(0.55, 0), frame=frame, use=FLATS), 0.2, None, buff, buff)
        arches(f, c, 4.1, hall2 - 2.6, hall, hall2 + 0.2, hall + 0.6, 0.35, buff, dict(mull=(3, 4), bar=0.08, frame=frame, use=FLATS, level=0.012), (0.3, 0.12, tc), 1.5, steps=10, reveal=tc)
        f.blocks([(x - 2.05, x + 2.05, hall + 2.9, hall + 3.5) for x in c], -0.2, -0.35, faces="ftb", **tc)
        SEAL.press(d, f, c, hall2 - 1.25, 0.05, 1.15)
        f.bays(hall2 + 0.2, casements, 1, [3] * n, 1.45, sash(1.34, 2.9, frame=frame, use=FLATS), 0.25, None, tc, tc)
        f.bays(casements, 47.5, 1, [1] * n, 4.1, dict(w=4.0, h=4.6, lift=-0.2, mull=(0.67, 1.15), bar=0.05, recess=0.15, frame=(64, 78, 72), use=FLATS, level=0.012), 0.35, None, tc, tc)
        LAMP_IRON.press(d, f, [w * k for k in range(1, n)] + [0.35, f.L - 0.35], casements + 2.2, 0.0, 1.5)
        f.wall(0, f.L, 47.5, top + 0.7, **tc)
        f.studs(f.row(w, ends=True, size=0.9), 0.9, 47.0, top + 1.15, 0.12, -0.35, "flrti", False, **tc)
        URN.press(d, f, f.row(w, ends=True, size=0.9), top + 1.15, -0.12, 1.3)
    prof = [(0, 0), (0.1, 0), (0.1, 0.2), (0.32, 0.32), (0.32, 0.46), (0, 0.55)]
    for h in (base - 0.3, hall - 0.2, casements - 0.3, 47.4):
        run(b, line, prof, h, **tc)
    N.wall(0, N.L, N.lowest(0, N.L) - 1, 9, **buff)
    N.win(0, N.L, 9, top - 1.5, 11, 10, sash(1.1, 1.7, frame=frame, use=FLATS), **buff)
    N.wall(0, N.L, top - 1.5, top + 0.7, **buff)
    roof(b, rect(-u, -v, u, v), top, top + 0.7, 0.35, (150, 140, 124), tc)
    house(b, rect(-21, -4, -7, 3), top - 0.1, 50.6, buff, coping=tc)
    house(b, rect(-8.5, 1, 12.5, 7.8), top - 0.1, 53.2, buff, coping=tc)
    house(b, rect(-4, -7.6, 3, -1.5), top - 0.1, 53.2, buff, coping=tc)
    f = p.face((-4, -7.6), (3, -7.6))
    f.sheet(shapely.Point(3.5, 50.6).buffer(1.1, quad_segs=5), 0.02, color=(36, 38, 40), mat=GLASS)
    f.hood(shapely.Point(3.5, 50.6).buffer(1.1, quad_segs=5), 0.28, 0.12, **tc)
    railing(d, [(-u + 0.6, -v + 0.6, top), (-4.2, -v + 0.6, top)], 1.1, 2.0, "rails", (30, 30, 32))
    railing(d, [(3.2, -v + 0.6, top), (u - 0.6, -v + 0.6, top), (u - 0.6, v - 0.6, top)], 1.1, 2.0, "rails", (30, 30, 32))
    equipment(d, rect(13, -7, 22, 7), top, 4, 1.0, big=False)
    p.place((-u, -v, u, v), 53)


def brinkley_gar(p):
    """Parking decks between Front Street and the alley behind Brinkley Plaza; the top deck climbs to the east and falls again beside it."""
    b = p.b
    conc, floor = concrete(188, 182, 172), concrete(170, 166, 158)
    u, v = 22.75, 14.95
    F = p.faces((-u, -v, u, v))
    for f, first in zip(F, (3.4, 4.9, 3.4, 3.4)):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, first - 0.35, **tone(conc, 0.85))
        decks(f, first, 5, 3.1, conc, 1.05, out=0.2, bay=8.5)
        for s in f.row(8.5)[:-1] + f.L / len(f.row(8.5)) / 2:
            f.blocks([(s - 0.3, s + 0.3, first, first + 15.5)], 0.02, -0.4, faces="flr", **conc)
    # Top deck as surveyed: level in the west, a ramp up along the north side and one down to the south.
    north, south = [(-u, 18.95), (-8, 18.95), (19, 20.4), (u, 20.4)], [(-u, 18.95), (-8, 18.95), (10.1, 18.05)]
    for line, v0, v1 in ((north, -4, v), (south, -v, -4)):
        quads(b, [[up((q, v0), y), up((r, v0), z), up((r, v1), z), up((q, v1), y)] for (q, y), (r, z) in zip(line, line[1:])], **floor)
    for a, c in (((-8, -4), (9, -4)), ((9, -4), (-8, -4))):  # wall between the two ramps
        f = p.face(a, c)
        up_ = [(0, 20.0), (f.L, 20.9)] if a[0] < 0 else [(0, 20.9), (f.L, 20.0)]
        f.sheet(shapely.Polygon([(0, 18.0), (f.L, 18.0), *up_[::-1]]), 0.1, -0.1, **conc)
    rim = [(F[2], [(0, 21.45), (3.75, 21.45), (30.75, 20.0), (F[2].L, 20.0)]), (F[1], [(0, 21.9), (F[1].L, 21.45)]), (F[0], [(0, 20.0), (F[0].L, 20.0)]), (F[3], [(0, 20.0), (F[3].L, 20.0)])]
    for f, line in rim:
        screen(p, f.sub(0, f.L, 0.2), shapely.Polygon([(0, 18.0), (f.L, 18.0), *line[::-1]]), 0.2, **conc)
    house(b, rect(10, -14.9, u + 0.1, -2.5), 17.9, 21, conc)
    house(b, rect(17.8, -14.95, u + 0.2, -10), 0, 25, conc)
    W = F[3]
    g = W.low(8)
    W.pane(5, 11.5, g, g + 2.7, 0.22, (2, 1), bar=0.12, frame=(202, 170, 62), deck=True, use=PARKING, color=conc["color"])
    letters(W, "PARK", 8.2, g + 2.95, 0.5, paint(240, 240, 236), "archivo-black", 0.1, out=0.26, depth=0.04)
    p.place((-u, -v, u, v), 25)


def union88(p):
    """88 Union Center, 1927: red-brown brick over limestone, a pale crown whose ornament drips down the piers, an empty sign frame."""
    b, d = p.b, p.d
    red, lime, pale = brick(170, 122, 95), stone(204, 200, 188), stone(206, 198, 182)
    frame = (112, 62, 50)
    u, v = 10.35, 11.4
    S, E, N, W = p.faces((-u, -v, u, v))
    base, top = 6.75, 42.6
    head = top - 1.75
    rows = 11
    step = (head - base) / rows
    rng = np.random.default_rng(1927)
    for f in (E, S):
        L, k = f.L, f.L / 22.8
        g = f.lowest(0, L)
        mod, corner, wide = 1.62 * k, 1.75 * k, 1.55 * k
        win = sash(1.04 * k, 1.8, frame=frame, use=OFFICE, blinds=0.75, recess=0.12, lift=0.28)
        groups = [2, 6, 2]
        strips, piers = f.bays(base, head, rows, groups, mod, win, 0.34, corner, red, tone(red, 0.5), sill=(0.1, 0.2, lime))
        slim = [q + mod * j for (q, r), n in zip(strips, groups) for j in range(1, n)]
        f.studs(slim, 0.52 * k, base, head, 0.0, -0.34, "flr", False, **red)
        # Limestone: one high storey of shops, then up the piers, highest on the slim ones in the middle.
        cells = [(corner * 0.75, strips[0][1] + 0.1), (strips[1][0] - 0.1, L / 2 - 0.45), (L / 2 + 0.45, strips[1][1] + 0.1), (strips[2][0] - 0.1, L - corner * 0.75)]
        solid = [0.0, *[x for c in cells for x in c], L]
        f.blocks([(solid[i], solid[i + 1], g - 1, 4.3) for i in range(0, len(solid), 2)], 0.0, -0.4, faces="flr", **lime)
        f.blocks([(0, L, 4.3, base - 0.3)], 0.0, -0.4, faces="fb", **lime)
        for i, (q, r) in enumerate(cells):
            f.shop(q, r, 4.3, 0.35, 0.45, 0.9, 3 if r - q > 4 else 2, ((q + r) / 2, 1.9) if i == 2 else None, (30, 30, 32), stone(60, 58, 58), lime, use=OFFICE + ONE_ROOM, level=0.02, blinds=0.5, number="88" if f is S else None)
        f.run([(0, 0), (0.12, 0.03), (0.12, 0.2), (0.3, 0.32), (0.3, 0.46), (0, 0.55)], base - 0.4, caps=(f is S, f is E), **lime)
        f.blocks([(q, r, base, base + step + 0.35) for q, r in piers], 0.04, 0.0, faces="flrt", **lime)
        lows, highs = [x for x in slim if x < strips[1][0] or x > strips[1][1]], [x for x in slim if strips[1][0] < x < strips[1][1]]
        f.studs(lows, 0.56 * k, base, base + step + 0.1, 0.04, -0.34, "flrt", False, **lime)
        f.studs(highs, 0.56 * k, base, base + 2.75 * step, 0.04, -0.34, "flrt", False, **lime)
        f.studs(highs, 0.3 * k, base + 0.5, base + 2.75 * step - 0.25, 0.07, 0.04, "flrtb", True, **tone(lime, 0.93))
        # Pale crown: a band above the last windows and what runs down from it, raggedly, brick by brick.
        f.blocks([(0, L, head, top + 0.2)], 0.0, -0.34, faces="fb", **pale)
        flow = []
        for x, w, down in [((q + r) / 2, r - q, 6.2 if 0 < i < 3 else 5.0) for i, (q, r) in enumerate(piers)] + [(x, 0.52 * k, 2.4) for x in slim]:
            n = 6
            y = head
            for j in range(n):
                keep = w * (1 - j / n) * rng.uniform(0.75, 1.0)
                off = (w - keep) * rng.uniform(-0.5, 0.5)
                flow.append(shapely.box(x + off - keep / 2, y - down / n - 0.01, x + off + keep / 2, y))
                y -= down / n
        f.sheet(shapely.union_all(flow), 0.012, **pale)
        crown = ((strips[1][0] - wide, strips[1][1] + wide, 1.4), (strips[1][0], strips[1][1], 3.6), (L / 2 - 3.4, L / 2 + 3.4, 5.3)) if f is E else ((strips[1][0] - wide, strips[1][1] + wide, 1.3), (strips[1][0], strips[1][1], 2.1))
        for q, r, h in crown:  # the steps of the parapet, higher towards Main Street
            f.blocks([(q, r, top + 0.1, top + h)], 0.05, -0.35, faces="flrt", **pale)
            c = p.face(f.plan(r, -0.35), f.plan(q, -0.35))
            c.wall(0, c.L, top, top + h, **tone(pale, 0.85))
        f.blocks([(0, 1.3, top + 0.1, top + 0.9), (L - 1.3, L, top + 0.1, top + 0.9)], 0.05, -0.35, faces="flrti", **pale)
        DISC.press(d, f, f.row(1.05), top - 0.75, 0.0)
        # The bank's green boards beside the corner.
        q, r = (L - 5.3 * k, L - 1.5) if f is S else (1.5, 5.3 * k)
        f.blocks([(q, r, 4.42, 5.5)], 0.14, 0.0, **paint(88, 152, 48))
        m = (q + r) / 2
        letters(f, "Regions", m + 0.42, 4.74, 0.5, paint(248, 250, 244), "alegreya-sc", 0.14, side=(60, 90, 40), weight=700, out=0.2, depth=0.05)
        f.sheet(shapely.Polygon([(m - 1.62, 4.68), (m - 0.86, 4.68), (m - 1.24, 5.3)]), 0.155, fine=True, **paint(206, 228, 132))
    for f, cols in ((N, 4), (W, 4)):
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 12, **red)
        f.win(0, f.L, 12, top - 0.4, 10, cols, sash(1.05, 1.6, frame=frame, use=OFFICE, blinds=0.7), **red)
        f.wall(0, f.L, top - 0.4, top + 0.5, **red).blocks([(0, f.L, top, top + 0.5)], 0.0, -0.35, faces="tilr", **red)
    ladder(N, 6.0, 4.2, 12, 40, step)
    roof(b, rect(-u, -v, u, v), 41.6, top, 0.35, (152, 148, 140), red)
    house(b, rect(-5.2, 5.4, 7.6, 11.1), 41.5, 52.6, red, coping=lime)
    house(b, rect(-8.6, -7.2, 9.6, 5.4), 41.5, 45.8, tone(red, 0.95), (156, 152, 146), coping=lime)
    house(b, rect(-7.0, 5.4, -5.2, 9.4), 41.5, 48.4, red)
    house(b, rect(-7.0, -5.0, -5.6, 1.4), 45.6, 50.0, tone(red, 0.95))
    # The empty lattice that has carried many names.
    black = paint(34, 34, 36)
    f0, f1 = 45.6, 58.6
    for w_ in (-5, -1.7, 1.7, 5):
        for u_ in (5.6, 9.2):
            b.beam(up((u_, w_), f0), up((u_, w_), f1 if u_ > 8 else 52.4), 0.14, 0.14, up=(1, 0, 0), **black)
        b.beam(up((5.6, w_), 52.4), up((9.2, w_), 56.2), 0.1, 0.1, **black)
        b.beam(up((5.6, w_), 47.4), up((9.2, w_), 52.4), 0.1, 0.1, **black)
    for y in np.arange(49, f1 + 0.1, 2.4):
        b.beam(up((9.2, -5), y), up((9.2, 5), y), 0.1, 0.1, **black)
    for w0, w1 in ((-5, -1.7), (-1.7, 1.7), (1.7, 5)):
        for y in (49, 53.8):
            d.beam(up((9.2, w0), y), up((9.2, w1), y + 4.8), 0.07, 0.07, **black)
    equipment(d, rect(-8.4, -7, 4.6, 5.2), 45.6, 9, 1.6, big=False)
    # The low west half of the lot: an old block of three storeys, a lower one behind the tower, an open yard at the street.
    old = tone(red, 0.9)
    for ring, h, open_, rows in (((-35.2, -11.0, -24.8, 11.1), 11.9, (0, 1, 3), 2), ((-24.8, -1.4, -u, 11.1), 7.6, (0,), 1), ((-14.8, -7.2, -9.8, -1.4), 7.6, (0, 3), 1), ((-24.8, -11.0, -14.8, -1.4), 3.2, (0, 1), 0)):
        for i, f in enumerate(p.faces(ring)):
            g = f.lowest(0, f.L)
            if i not in open_:  # built against its neighbour
                f.wall(0, f.L, g - 1, h, **old)
            else:
                f.wall(0, f.L, g - 1, 3.0 if rows else h, **old)
                if rows:
                    f.win(0, f.L, 3.0, h - 0.7, rows, max(2, int(f.L / 3.0)), sash(1.2, 2.0, frame=(74, 70, 66), use=OFFICE, blinds=0.6, level=0.006), **old)
                    f.wall(0, f.L, h - 0.7, h, **old)
                    f.run([(0, 0), (0.12, 0.05), (0.12, 0.25), (0, 0.3)], h - 0.35, **tone(red, 1.15))
        roof(b, rect(*ring), h - 0.45, h, 0.3, (164, 160, 152), old)
    equipment(d, rect(-34.5, -10, -25.5, 10), 11.4, 19, 1.0, big=False)
    p.place([(-35.2, -11.4), (u, -v), (u, v), (-35.2, 11.2)], 60)


# Ornaments -----------------------------------------------------------------------------------------------------------
def _seal(b):
    """Cartouche with scrolls, 1.1 m wide."""
    c = stone(214, 206, 190)
    a = np.linspace(0, 2 * np.pi, 11)[:-1]
    b.flat([(0.32 * np.cos(k), 0.5 + 0.42 * np.sin(k), 0.14) for k in a], [tuple(range(10))], **tone(c, 1.05))
    for i in range(10):
        j = (i + 1) % 10
        o = lambda k, r, z: (r * 1.45 * 0.32 * np.cos(a[k]) / 0.32 * 0.32, 0.5 + r * 0.6 * np.sin(a[k]), z)
        b.flat([o(i, 1.0, 0.0), o(j, 1.0, 0.0), (0.32 * np.cos(a[j]), 0.5 + 0.42 * np.sin(a[j]), 0.14), (0.32 * np.cos(a[i]), 0.5 + 0.42 * np.sin(a[i]), 0.14)], [(0, 1, 2, 3)], **tone(c, 0.82))


def _key(b):
    """Scrolled keystone of an arch, 0.6 m wide."""
    c = stone(206, 200, 188)
    b.flat([(-0.2, 0, 0.12), (0.2, 0, 0.12), (0.3, 0.9, 0.3), (-0.3, 0.9, 0.3)], [(0, 1, 2, 3)], **c)
    b.flat([(-0.2, 0, 0), (-0.2, 0, 0.12), (-0.3, 0.9, 0.3), (-0.3, 0.9, 0)], [(0, 1, 2, 3)], **c)
    b.flat([(0.2, 0, 0.12), (0.2, 0, 0), (0.3, 0.9, 0), (0.3, 0.9, 0.3)], [(0, 1, 2, 3)], **c)
    b.box((0, 0.98, 0.19), (0.74, 0.16, 0.38), skip=("-z",), **c)
    b.flat([(-0.2, 0, 0), (0.2, 0, 0), (0.2, 0, 0.12), (-0.2, 0, 0.12)], [(0, 1, 2, 3)], ao=0.5, **c)


def _iron(b):
    """Spokes of a fanlight, 2.4 m wide."""
    for k in np.linspace(0.35, np.pi - 0.35, 5):
        q = np.array([np.cos(k), np.sin(k)])
        n = np.array([-q[1], q[0]]) * 0.025
        r = [q * 0.25 - n, q * 0.98 - n, q * 0.98 + n, q * 0.25 + n]
        b.flat([(x, y, 0.02) for x, y in r], [(0, 1, 2, 3)], **paint(134, 108, 68))


def _voussoir(b):
    """Splayed stones over a window with a console for a keystone, 2.3 m wide."""
    c = stone(210, 203, 190)
    for i, x in enumerate((-0.95, -0.55, 0.15, 0.55)):
        w, lean = 0.36, (x + 0.2) * 0.35
        b.flat([(x, 0, 0.07), (x + w, 0, 0.07), (x + w + lean, 0.75, 0.07), (x + lean, 0.75, 0.07)], [(0, 1, 2, 3)], **tone(c, 1.0 if i % 2 else 0.94))
    b.flat([(-0.17, -0.08, 0.1), (0.17, -0.08, 0.1), (0.24, 0.85, 0.28), (-0.24, 0.85, 0.28)], [(0, 1, 2, 3)], **c)
    b.flat([(-0.17, -0.08, 0), (-0.17, -0.08, 0.1), (-0.24, 0.85, 0.28), (-0.24, 0.85, 0)], [(0, 1, 2, 3)], **c)
    b.flat([(0.17, -0.08, 0.1), (0.17, -0.08, 0), (0.24, 0.85, 0), (0.24, 0.85, 0.28)], [(0, 1, 2, 3)], **c)


def _wave(b):
    """One crest of a running scroll."""
    c = tone(stone(206, 199, 186), 0.78)
    b.flat([(-0.5, 0.1, 0.03), (0.1, 0.1, 0.03), (0.42, 0.45, 0.03), (0.25, 0.72, 0.03), (0.0, 0.62, 0.03), (0.12, 0.42, 0.03)], [(0, 1, 5), (1, 2, 5), (2, 3, 4, 5)], **c)


def _relief(b):
    """Urn between two flowers: the panels of Lowenstein's store, 1.5 m wide."""
    c = stone(216, 209, 194)
    b.flat([(-0.75, 0.05, 0.03), (0.75, 0.05, 0.03), (0.75, 0.85, 0.03), (-0.75, 0.85, 0.03)], [(0, 1, 2, 3)], **tone(c, 0.86))
    b.flat([(-0.1, 0.16, 0.08), (0.1, 0.16, 0.08), (0.2, 0.55, 0.1), (0.14, 0.74, 0.08), (-0.14, 0.74, 0.08), (-0.2, 0.55, 0.1)], [(0, 1, 2, 3, 4, 5)], **tone(c, 1.06))
    for x in (-0.48, 0.48):
        a = np.linspace(0, 2 * np.pi, 9)[:-1]
        b.flat([(x + 0.2 * np.cos(k), 0.45 + 0.2 * np.sin(k), 0.07) for k in a], [tuple(range(8))], **tone(c, 1.04))


def _sconce(b):
    """Bronze shield that holds a slanting flagpole."""
    k = paint(64, 60, 48)
    b.flat([(0, -0.8, 0.1), (0.34, -0.25, 0.16), (0.3, 0.35, 0.16), (0, 0.55, 0.12), (-0.3, 0.35, 0.16), (-0.34, -0.25, 0.16)], [(0, 1, 2, 3, 4, 5)], **k)
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0)):
        v = [(0, -0.8, 0.1), (0.34, -0.25, 0.16), (0.3, 0.35, 0.16), (0, 0.55, 0.12), (-0.3, 0.35, 0.16), (-0.34, -0.25, 0.16)]
        b.flat([(v[i][0], v[i][1], 0), (v[j][0], v[j][1], 0), v[j], v[i]], [(0, 1, 2, 3)], **tone(k, 0.8))


def _swag(b):
    """Garland between two knots, 2.6 m wide."""
    c = stone(222, 213, 194)
    x = np.linspace(-1.2, 1.2, 9)
    y = 0.75 - 0.5 * np.cos(x / 1.2 * np.pi / 2)
    for i in range(8):
        b.flat([(x[i], y[i] - 0.1, 0.03), (x[i + 1], y[i + 1] - 0.1, 0.03), (x[i + 1], y[i + 1] + 0.1, 0.09), (x[i], y[i] + 0.1, 0.09)], [(0, 1, 2, 3)], **tone(c, 1.05 if i % 2 else 0.88))
    for s in (-1.25, 1.25):
        b.box((s, 0.72, 0.06), (0.26, 0.3, 0.12), skip=("-z",), **c)


def _shaft(b):
    """Slim engaged column of the Shrine Building's base, 6.6 m."""
    column(b, 6.6, 0.24, "corinthian", 0.12, 8, False, True, stone(222, 213, 194))


def _disc(b):
    """Small pale flower in the crown of 88 Union."""
    rosette(b, 0.2, 6, 0.05, (224, 218, 204))


SEAL, KEY, IRON, VOUSSOIR, WAVE, RELIEF, SCONCE, SWAG, SHAFTS, DISC = (Stamp(f) for f in (_seal, _key, _iron, _voussoir, _wave, _relief, _sconce, _swag, _shaft, _disc))
LANTERN = Stamp(lantern, 0.72)
LAMP_IRON = Stamp(lantern, 0.6, (86, 128, 108), (255, 226, 170), 0.8)
BULB = Stamp(lambda b: b.lathe([(0.0, -0.06), (0.06, 0.0), (0.0, 0.07)], sides=5, color=(255, 226, 176), mat=LAMP, light=1.6, prog=WITH_POWER))
CREST = Stamp(antefix, 0.5, 0.62, (206, 199, 186))
SPUR = Stamp(antefix, 0.3, 0.38, (196, 188, 174))
LEAF = Stamp(antefix, 0.5, 0.46, (118, 164, 146), PAINT)
URN = Stamp(urn, 0.9, (222, 213, 194))
PAPYRUS = Stamp(column, 8.85, 0.3, "egyptian", 0.2, 12, False, True, stone(222, 216, 202))
