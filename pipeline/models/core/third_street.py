"""B.B. King Boulevard and Madison east of it: 200 Madison, AT&T, the Toof and Hein buildings and their garage."""
import numpy as np
import shapely

from .kit import *  # noqa: F403
from .site import rect


def madison200(p):
    """Offices and studios behind one great slope of roof and glass that comes down to the pavement of Madison."""
    b, d = p.b, p.d
    conc, pale, roofing = concrete(198, 192, 182), matte(206, 206, 202), matte(186, 190, 192)
    u0, u1, vt, vb = -19.5, 15.5, 10.0, -23.0
    k = 0.75
    h = lambda v_: 28.4 + (v_ - vt) * k
    # The slope: roofing, a planted slot, then dark glass between pale mullions.
    slant = lambda a, c, look, lift=0.0: quads(b, [[up((u0, a), h(a) + lift), up((u1, a), h(a) + lift), up((u1, c), h(c) + lift), up((u0, c), h(c) + lift)]], **look)
    slant(-3.6, vt, roofing)
    slant(-6.6, -5.6, conc)
    lid(b, rect(u0, -5.6, u1, -3.6), h(-5.6) - 0.6, color=(84, 118, 62), mat=PLANTING)
    f = p.face((u0, -3.6), (u1, -3.6))
    f.wall(0, f.L, h(-5.6) - 0.6, h(-3.6), **conc)
    n, m = 14, 7
    run_ = np.hypot(1, k) * (-6.6 - vb)
    part = b.glazing(bay=2.5, storey=round(run_ / m, 2), w=2.36, h=round(run_ / m, 2) - 0.16, recess=0.0, bar=0.06, frame=(206, 206, 202), glass=(30, 38, 44), mirror=0.45, use=OFFICE, blinds=0.15)
    nn = np.array([0, 1, k]) / np.hypot(1, k)
    b.add([up((u0, vb), h(vb)), up((u1, vb), h(vb)), up((u1, -6.6), h(-6.6)), up((u0, -6.6), h(-6.6))], np.tile(nn, (4, 1)), [(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (n, 0), (n, m), (0, m)], part=part, **pale)
    for j in range(m + 1):
        a = vb + (-6.6 - vb) * j / m
        d.beam(up((u0, a), h(a) + 0.05), up((u1, a), h(a) + 0.05), 0.09, 0.12, **pale)
    for s in np.linspace(u0, u1, 6):
        b.beam(up((s, vb), h(vb) + 0.08), up((s, vt), h(vt) + 0.08), 0.32, 0.36, up=(0, 1, 0), **pale)
    # Cheeks, the wall under the glass, the door.
    for x, sign in ((u0, -1), (u1, 1)):
        g_ = p.face((x, vt), (x, vb)) if sign < 0 else p.face((x, vb), (x, vt))
        pts = [(0, -1.5), (vt - vb, -1.5), (vt - vb, h(vb if sign < 0 else vt)), (0, h(vt if sign < 0 else vb))]
        g_.sheet(shapely.Polygon(pts), 0.0, **conc)
        g_.win(2 if sign < 0 else 15, 18 if sign < 0 else 31, 1.0, 12.6, 3, 5, dict(w=1.6, h=1.8, recess=0.15, mull=(0.8, 0), frame=(70, 72, 74), use=OFFICE), out=0.02, **conc)
    S = p.face((u0, vb), (u1, vb))
    g = S.lowest(0, S.L)
    S.wall(0, S.L, g - 1, h(vb), **conc)
    S.pane(4, S.L - 4, S.highest(4, S.L - 4) + 0.05, 3.2, 0.02, (12, 1), bar=0.07, frame=(66, 68, 70), use=OFFICE, shop=True, level=0.016, color=conc["color"])
    S.blocks([(S.L / 2 - 3.5, S.L / 2 + 3.5, 3.25, 3.6)], 2.0, 0.0, **pale)
    letters(S, "200 MADISON", S.L / 2, 3.72, 0.42, paint(60, 62, 64), "montserrat", 0.12, weight=600, out=1.85, depth=0.05)
    N = p.face((u1, vt), (u0, vt))
    N.wall(0, N.L, 13, h(vt), **conc)
    N.win(3, N.L - 3, 15.5, 27, 3, 9, dict(w=2.4, h=1.7, recess=0.15, mull=(0.8, 0), frame=(70, 72, 74), use=OFFICE), out=0.02, **conc)
    # Long rear slab with a white roof, planters along both sides of the slope.
    slab = (-25, 10, 42, 20)
    for i, f in enumerate(p.faces(slab)):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 1.2, **conc)
        f.win(0, f.L, 1.2, 13.8, 3, max(3, int(f.L / 3.7)), dict(w=2.6, h=1.8, recess=0.15, mull=(0.87, 0), frame=(70, 72, 74), use=OFFICE), **conc)
        f.wall(0, f.L, 13.8, 14.85, **conc)
    roof(b, rect(*slab), 14.4, 14.85, 0.3, (222, 222, 218), conc)
    equipment(d, rect(-23, 11.5, 40, 18.5), 14.4, 6, 0.8, big=False)
    for x0, x1 in ((u0 - 3.2, u0 - 0.8), (u1 + 0.8, u1 + 3.2)):
        g = min(p.low(x0, vb), p.low(x1, 8))
        ring = rect(x0, vb + 1, x1, 8.5)
        walls(b, ring, g - 1, 1.3, **conc)
        lid(b, ring, 1.25, color=(66, 92, 50), mat=PLANTING)
        hedge(d, ((x0 + x1) / 2, vb + 1.4), ((x0 + x1) / 2, 8.1), 1.2, 1.9, 0.62, 7)
    p.place([(u0, vb), (u1, vb), (u1, 10), (42, 10), (42, 20), (-25, 20), (-25, 10), (u0, 10)], 28)


def att9(p):
    """Telephone exchange in buff brick: windows in tall strips, and on the roof the lattice tower of the microwave years."""
    b, d = p.b, p.d
    buff, pale = brick(200, 188, 166), stone(206, 198, 180)
    u, v = 21.45, 22.9
    S, E, N, W = p.faces((-u, -v, u, v))
    base, top = 5.6, 40.5
    strip = dict(w=1.5, h=2.3, recess=0.2, mull=(0.75, 0), bar=0.05, frame=(108, 104, 96), glass=(40, 42, 42), use=OFFICE, level=0.006, blinds=0.7)
    for f, n in ((N, 7), (W, 7), (E, 5), (S, 5)):
        w = f.L / n
        g = f.lowest(0, f.L)
        front = f is N or f is W
        f.blocks([(0, f.L, g - 1, 1.0)], 0.12, 0.0, faces="flrt", **stone(120, 114, 106))
        f.wall(0, f.L, 1.0, base, **(pale if front else buff))
        for k in range(n):
            q, r = w * (k + 0.5) - 0.95, w * (k + 0.5) + 0.95
            f.wall(w * k, q, base, top + 0.6, **buff)
            f.wall(r, w * (k + 1), base, top + 0.6, **buff)
            f.win(q, r, base, top - 3.0, 9, 1, strip, out=-0.25, ao=0.85, **tone(buff, 0.86))
            f.hollow(q, r, base, top - 3.0, 0.25, "lrtb", **buff)
            f.wall(q, r, top - 3.0, top + 0.6, **buff)
        f.blocks([(w * k - (0.42 if k else 0), w * k + (0.42 if k < n else 0), 1.0, top + (1.0 if front else 0.7)) for k in range(n + 1)], 0.28 if front else 0.12, -0.3, faces="flrt", **(pale if front else buff))
        if front:
            f.win(0, f.L, 1.6, 4.6, 1, n, dict(w=2.6, h=2.4, recess=0.25, mull=(0.87, 0), frame=(90, 86, 78), use=OFFICE, level=0.008), out=0.01, **pale)
            f.run([(0, 0), (0.2, 0.08), (0.2, 0.34), (0, 0.4)], base - 0.3, caps=(f is N, f is W), **pale)
            STRIPE.press(d, f, [w * (k + 0.5) for k in range(n)], top - 2.9, 0.02)
    roof(b, rect(-u, -v, u, v), 40.2, top + 0.6, 0.35, (160, 154, 142), buff, pale)
    for r, h in ((rect(-15.4, -21, -6.4, 0.4), 43.3), (rect(0, 12.4, 3.6, 19), 46.6), (rect(3.6, 13.5, 5.2, 18), 44.2), (rect(15, 6.6, 21.2, 13.4), 46.3), (rect(-2.6, -17.6, 1.8, -11.6), 43.6), (rect(-2.6, -8.4, 1.4, -5.0), 43.4), (rect(-2.6, -1.8, 1.6, 9.0), 43.4)):
        house(b, r, 40.0, h, buff, coping=pale)
    house(b, rect(-12.8, -17.4, -6.6, -11.4), 43.0, 46.3, buff)
    for r, h in (((u, 7.2, 27.0, 13.6), 46.3), ((u, -20.6, 27.4, -11.4), 46.0)):  # two brick shafts outside the east wall
        walls(b, rect(*r), -2.0, h, **buff)
        roof(b, rect(*r), h - 0.4, h, 0.25, (160, 154, 142), buff, pale)
    walls(b, rect(u, 13.6, 25.6, 21.8), -2.0, 43.6, **buff)
    roof(b, rect(u, 13.6, 25.6, 21.8), 43.2, 43.6, 0.25, (160, 154, 142), buff, pale)
    # Lattice tower, 8 m square, tapering to a platform; whips above it.
    steel = paint(168, 172, 174)
    c, y0, y1 = (9.5, -10.5), 40.2, 55.5
    corner = lambda i, h: up((c[0] + (4 - 1.2 * (h - y0) / (y1 - y0)) * (-1, 1, 1, -1)[i % 4], c[1] + (4 - 1.2 * (h - y0) / (y1 - y0)) * (-1, -1, 1, 1)[i % 4]), h)
    levels = np.linspace(y0, y1, 5)
    for i in range(4):
        b.beam(corner(i, y0), corner(i, y1), 0.28, 0.28, up=(1, 0, 0), **steel)
        for h0, h1 in zip(levels, levels[1:]):
            b.beam(corner(i, h1), corner(i + 1, h1), 0.16, 0.16, **steel)
            b.beam(corner(i, h0), corner(i + 1, h1), 0.12, 0.12, **steel)
            b.beam(corner(i + 1, h0), corner(i, h1), 0.12, 0.12, **steel)
    deck = [(c[0] + a * 3.6, c[1] + e * 3.6) for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    b.prism(shapely.Polygon(deck), y1, y1 + 0.2, bottom=True, **steel)
    railing(d, [(*q, y1 + 0.2) for q in deck + deck[:1]], 1.1, 1.8, "rails", (168, 172, 174))
    for q, hgt, w in (((c[0] - 2.8, c[1] + 2.6), 4.0, 0.09), ((c[0] + 2.6, c[1] - 2.4), 5.2, 0.07), ((c[0], c[1]), 7.0, 0.1)):
        b.tube([up(q, y1), up(q, y1 + hgt)], [w, w * 0.6], sides=6, **steel)
    mast(b, (10, 3.5), 39.4, 77.5, 0.22, (196, 110, 96))
    p.place((-u, -v, u, v), 56)


def toof(p):
    """Toof Building, 1913: printers' lofts behind an Egyptian front with papyrus columns and a lotus cornice."""
    b, d = p.b, p.d
    red, tc, green = brick(126, 88, 70), stone(212, 198, 168), stone(120, 138, 112)
    u, v = 11.45, 22.55
    S, E, N, W = p.faces((-u, -v, u, v))
    L = N.L
    frame = (66, 74, 66)
    g = N.lowest(0, L)
    s2, order, fifth, top = 5.4, 17.2, 18.6, 23.0
    # Three wide openings between square pillars; the middle one is the way in.
    for q, r in ((0.0, 1.1), (7.6, 8.6), (14.3, 15.3), (21.8, L)):
        N.blocks([(q, r, g - 1, 4.4)], 0.0, -0.6, faces="flr", **tc)
        N.blocks([(q - 0.1 if q else 0, min(r + 0.1, L), 3.75, 4.4)], 0.1, -0.1, **tc)
        N.blocks([(q, r, h, h + 0.09) for h in (3.2, 3.4, 3.6)], 0.04, 0.0, faces="flrtb", fine=True, **green)
    N.blocks([(0, L, 4.4, s2)], 0.05, -0.6, faces="fb", **red)
    N.run([(0, 0), (0.18, 0.04), (0.18, 0.26), (0, 0.3)], s2 - 0.25, out=0.05, **tc)
    N.shop(1.1, 7.6, 4.4, 0.5, 0.6, 1.0, 4, None, frame, stone(96, 92, 86), tc, use=SHOP, level=0.016)
    N.shop(15.3, 21.8, 4.4, 0.5, 0.6, 1.0, 4, None, frame, stone(96, 92, 86), tc, use=SHOP, level=0.016)
    N.shop(8.6, 14.3, 4.4, 1.6, 0.4, 1.0, 3, (11.45, 2.0), frame, stone(96, 92, 86), tc, use=FLATS, level=0.024, number="195")
    # Brick frame with a terracotta roll round five papyrus columns and six window pairs.
    q, r = 2.2, L - 2.2
    N.blocks([(0, q, s2, fifth - 0.6), (r, L, s2, fifth - 0.6)], 0.0, -0.8, faces="flr", **red)
    N.blocks([(q, r, order, fifth - 0.6)], 0.0, -0.8, faces="fb", **red)
    N.blocks([(q, q + 0.2, s2, order), (r - 0.2, r, s2, order), (q, r, order - 0.2, order)], 0.12, -0.2, faces="flrb", **tc)
    N.win(q, r, s2, order, 3, 6, pair(2.35, 2.55, frame=frame, use=FLATS, lift=-0.25), out=-0.8, **tc)
    N.blocks([(q, r, s2, s2)], 0.0, -0.8, faces="t", **tc)
    w = (r - q) / 6
    N.studs([q + w * (k + 0.5) for k in range(6)], 1.5, s2 + 3.9, s2 + 4.3, -0.72, -0.8, "ftb", True, **green)
    DIAMOND.press(d, N, [q + w * (k + 0.5) + e for k in range(6) for e in (-0.7, 0, 0.7)] * 2, [s2 + 3.9] * 18 + [s2 + 7.8] * 18, -0.79)
    LOTUS.press(b, N, [q + w * k for k in range(1, 6)], s2, -0.45)
    # Cavetto cornice with lotus petals, a fifth floor of brick columns above it.
    N.run([(0, 0), (0.1, 0.0), (0.1, 0.12), (0.12, 0.45), (0.3, 0.8), (0.62, 1.02), (0.66, 1.2), (0, 1.25)], fifth - 0.75, **tc)
    PETAL.press(d, N, N.row(0.42), fifth - 0.6, 0.1)
    N.win(0, L, fifth + 0.4, top - 0.9, 1, 9, pair(1.75, 2.1, frame=frame, use=FLATS, lift=-0.05), out=-0.25, **red)
    N.studs(np.linspace(0.35, L - 0.35, 10), 0.6, fifth + 0.4, top - 0.9, 0.0, -0.25, "flr", False, **red)
    N.blocks([(0, L, fifth + 0.4, fifth + 0.4)], 0.0, -0.25, faces="t", **tc)
    N.blocks([(0, L, top - 0.9, top + 0.2)], 0.0, -0.3, faces="fb", **red)
    N.run([(0, 0), (0.1, 0.02), (0.1, 0.24), (-0.35, 0.28)], top + 0.05, **tc)
    # West: seven bays of three windows; east: the painted wall; south plain.
    gw = W.lowest(0, W.L)
    W.wall(0, W.L, gw - 1, 1.0, **red)
    W.bays(1.0, top - 0.9, 5, [3] * 7, 1.62, sash(1.35, 2.5, frame=frame, use=FLATS), 0.18, None, red, red, sill=(0.14, 0.26, tc))
    W.wall(0, W.L, top - 0.9, top + 0.3, **red)
    S.wall(0, S.L, S.lowest(0, S.L) - 1, 1.0, **red)
    S.win(0, S.L, 1.0, top - 0.9, 5, 7, sash(1.35, 2.5, arch=0.25, frame=frame, use=FLATS), **red)
    S.wall(0, S.L, top - 0.9, top + 0.3, **red)
    E.wall(0, E.L, E.lowest(0, E.L) - 1, top + 0.3, **red)
    _toof_mural(E, top)
    roof(b, rect(-u, -v, u, v), 22.4, top + 0.3, 0.35, (170, 166, 158), red, tc)
    for ring, h in ((rect(-11.2, -3.5, -2.5, 4.5), 26), (rect(2.5, 5.5, 7.5, 10.5), 27), (rect(-3.5, -8, 4.5, -3.6), 25)):
        house(b, ring, 22.3, h, red, coping=tc)
    equipment(d, rect(-10, -21, 10, -9), 22.4, 5, 0.9, big=False)
    p.place((-u, -v, u, v), 27)


def _toof_mural(f, top):
    """The mural of the east wall in its large masses: black figures on white, teal, pink and orange fields."""
    L, H = f.L, top - 1.0
    ink, white = matte(36, 36, 40), matte(232, 230, 222)
    teal, pink, orange = matte(56, 140, 146), matte(214, 120, 132), matte(222, 132, 62)
    box = shapely.box
    wave = lambda x, a, w: shapely.Polygon([(x + a * np.sin(t * 5.5), 1.5 + H * t * 0.93) for t in np.linspace(0, 1, 15)] + [(x + w + a * np.sin(t * 5.5 + 0.7), 1.5 + H * t * 0.93) for t in np.linspace(1, 0, 15)])

    def person(x, k, lean=0.0):
        """A standing figure in outline, k metres tall."""
        q = [(-0.16, 0), (-0.03, 0), (0.0, 0.42), (0.05, 0.0), (0.17, 0), (0.13, 0.5), (0.17, 0.78), (0.3, 0.62), (0.34, 0.66), (0.19, 0.86), (0.06, 0.88), (-0.06, 0.88), (-0.2, 0.84), (-0.3, 0.6), (-0.25, 0.57), (-0.15, 0.74), (-0.12, 0.5)]
        body = shapely.Polygon([(x + (a + lean * h) * k, 1.6 + h * k) for a, h in q])
        return shapely.union_all([body, shapely.Point(x + lean * 0.95 * k, 1.6 + 0.955 * k).buffer(0.062 * k, quad_segs=6)])

    painted(f, [
        (box(0.4, 1.4, L - 0.4, H), white),
        (box(0.4, 1.4, 9.0, H), orange),
        (wave(7.0, 0.8, 6.5), pink),
        (wave(14.5, 1.0, 13.5), teal),
        (shapely.Point(21.5, 14.2).buffer(4.2, quad_segs=10), pink),
        (shapely.Point(4.2, 15.5).buffer(3.0, quad_segs=10), tone(orange, 1.15)),
        (shapely.union_all([person(30.4, 15.5, 0.02), person(36.0, 17.5, -0.03), person(41.0, 14.0, 0.03)]), ink),
        (person(21.5, 12.5), tone(teal, 0.45)),
    ])


def toyota_gar(p):
    """Garage of the Toyota Center and AutoZone Park: open cream decks; at the top two long ramps lead up to the Madison side."""
    b, d = p.b, p.d
    conc, floor = concrete(204, 196, 180), concrete(178, 172, 160)
    u0, u1, v0, v1, v2, ue = -17.6, 19.5, -47.6, 39.5, 46.8, 5.0
    south, north, step = 22.4, 24.1, 3.05
    for a, c, n, y in (((u0, v0), (u1, v0), 6, south), ((u1, v0), (u1, 2.0), 6, south), ((u0, 0.5), (u0, v0), 6, south), ((ue, v2), (u0, v2), 7, north), ((u1, v1), (ue, v1), 7, north)):
        f = p.face(a, c)
        first = y - n * step
        f.wall(0, f.L, f.lowest(0, f.L) - 1.2, first - 0.4, **tone(conc, 0.9))
        decks(f, first, n, step, conc, 1.0, out=0.22, deep=1.1, bay=8.2, slab=0.42, posts=0.7)
        f.blocks([(0, f.L, y, y + 1.0)], 0.0, -0.2, faces="tb", **conc)
        back = p.face(f.plan(f.L, -0.2), f.plan(0, -0.2))
        back.wall(0, back.L, y, y + 1.0, ao=0.8, **conc)
    # Top decks: level in the south; the west ramp comes down to the north end, the east one climbs up to it.
    west, east = [(1.0, 25.6), (30.0, north), (v2, north)], [(0.5, south), (6.0, south), (36.0, north), (v1, north)]
    lid(b, rect(u0, v0, u1, 0.5), south, **floor)
    for line, q, r in ((west, u0, 1.0), (east, 1.0, u1)):
        quads(b, [[up((q, w0), y0), up((r, w0), y0), up((r, w1), y1), up((q, w1), y1)] for (w0, y0), (w1, y1) in zip(line, line[1:])], **floor)
    lid(b, rect(1.0, v1, ue, v2), north, **floor)
    p.face((u0, 1.0), (1.0, 1.0)).wall(0, 18.6, 21, 26.6, **conc)
    p.face((1.0, 1.0), (u0, 1.0)).wall(0, 18.6, 25.5, 26.6, **conc)
    for f, low_, high_ in ((p.face((1.0, 0.5), (1.0, 30)), 22.2, [(0, 26.6), (29.5, 25.1)]), (p.face((1.0, 30), (1.0, 0.5)), 24.0, [(0, 25.1), (29.5, 26.6)])):
        f.sheet(shapely.Polygon([(0, low_), (f.L, low_), *high_[::-1]]), 0.1, -0.1, **conc)
    for a, c, line in (((u0, v2), (u0, 0.5), [(0, 25.1), (16.8, 25.1), (46.3, 26.7)]), ((u1, 2.0), (u1, v1), [(0, 23.5), (4, 23.5), (34, 25.1), (37.5, 25.1)])):
        f = p.face(a, c)  # plain walls and sloping rims beside the neighbours
        f.wall(0, f.L, f.lowest(0, f.L) - 1, 20.0, **conc)
        f.sheet(shapely.Polygon([(0, 20.0), (f.L, 20.0), *line[::-1]]), 0.0, -0.2, **conc)
        r = p.face(c, a).sub(0, f.L, 0.2)
        r.sheet(shapely.Polygon([(0, 20.0), (f.L, 20.0), *[(f.L - x, y) for x, y in line]]), 0.0, **conc)
    house(b, rect(5, 39.0, 12, 47), -3, 28.2, conc)
    house(b, rect(-18.4, -49, -11.6, -40.6), -3, 26.6, conc)
    # Cooling plant with two fans on the south half.
    house(b, rect(-2.5, -29.5, 5.0, -20.5), 22.3, 27.4, cladding(176, 180, 182), part=louvre(b, (150, 154, 156), 2.0, 2.0))
    for q in ((-0.8, -25), (3.2, -25)):
        cone(b, q, [(1.7, 27.2), (1.5, 27.9), (1.55, 28.4), (1.4, 28.4), (1.35, 27.9), (0, 27.85)], 16, **paint(120, 124, 128))
    T = p.face((12, 47), (5, 47))
    T.win(1.2, 5.8, 3.5, 26, 7, 1, dict(w=2.6, h=2.2, recess=0.1, mull=(0.87, 0), frame=(110, 112, 112), use=PARKING, level=0.006, blinds=0.0), out=0.02, **conc)
    # Upright PARK sign in blue discs on an orange blade, as it hangs on Madison.
    f = p.face((5, 47), (-18, 47))
    a, c = f.plan(17.5, 0.5), f.plan(17.5, 1.9)
    for sgn, (m, n_) in ((-1, (a, c)), (1, (c, a))):
        g_ = Face(b, d, np.add(m, f.t * 0.14 * sgn), np.add(n_, f.t * 0.14 * sgn))
        g_.wall(0, 1.4, 4.2, 9.4, **paint(212, 112, 52))
        for k, ch in enumerate("PARK"):
            y = 8.75 - 1.25 * k
            g_.sheet(shapely.Point(0.7, y).buffer(0.55, quad_segs=5), 0.015, color=from_photo(40, 78, 156), mat=PAINT, light=0.06, prog=WITH_POWER)
            g_.text(ch, 0.7, y - 0.29, 0.58, 0.03, "montserrat", weight=700, depth=0.012, color=from_photo(244, 244, 240), mat=PAINT, light=0.3, prog=WITH_POWER)
    Face(b, d, np.subtract(c, f.t * 0.14), np.add(c, f.t * 0.14)).wall(0, 0.28, 4.2, 9.4, **paint(212, 112, 52))
    for y in (5.0, 8.6):
        b.beam(f.at(17.5, y, 0), f.at(17.5, y, 0.5), 0.08, 0.08, **paint(60, 62, 64))
    for q in ((-10, 20), (-10, 5), (10, 25), (10, 8), (-9, -12), (9, -12), (-9, -38), (11, -38)):
        y = 25.0 if q[0] < 1 and q[1] > 0 else 23.2 if q[1] > 0 else 22.4
        b.tube([up(q, y - 0.4), up(q, y + 5)], [0.08, 0.06], sides=5, **paint(80, 82, 84))
        b.box(up(q, y + 5.05), (1.4, 0.12, 0.4), color=(236, 240, 246), mat=LAMP, light=1.4, prog=WITH_LAMPS)
        p.lamp(*q, y + 4.95)
    p.place([(-18.4, -49), (u1, -49), (u1, v1), (12, v1), (12, 47), (u0, 47), (u0, -40), (-18.4, -40)], 28)


def toyota_main(p):
    """Hein Building, 1914, now the Toyota Center: dark brick, tall windows in threes, and a cornice on great scrolled brackets."""
    b, d = p.b, p.d
    red, tc = brick(116, 80, 72), stone(208, 190, 152)
    base = stone(196, 184, 164)
    u, v = 23.2, 22.95
    S, E, N, W = p.faces((-u, -v, u, v))
    frame = (214, 202, 172)
    s1, s2, attic, corn, top = 5.0, 9.0, 27.0, 31.0, 33.2
    step = (attic - s2 - 0.6) / 5
    for f in (W, N):
        L, g = f.L, f.lowest(0, f.L)
        n = 8
        w = L / n
        # Shops between terracotta piers; a storey of striped piers over them.
        f.blocks([(w * k - (0.45 if k else 0), w * k + (0.45 if k < n else 0), g - 1, s1 - 0.8) for k in range(n + 1)], 0.0, -0.45, faces="flr", **base)
        f.blocks([(0, L, s1 - 0.8, s1)], 0.0, -0.45, faces="fb", **base)
        for k in range(n):
            f.shop(w * k + 0.45, w * (k + 1) - 0.45, s1 - 0.8, 0.4, 0.5, 0.9, 4, ((k + 0.5) * w, 2.0) if k == (3 if f is W else 4) else None, (120, 112, 94), base, base, use=SHOP, level=0.018, number="175" if f is W else None)
        f.run([(0, 0), (0.14, 0.03), (0.14, 0.26), (0.26, 0.4), (0.26, 0.5), (0, 0.56)], s1 - 0.3, caps=(f is N, f is W), **base)
        ends = [(0, w), (L - w, L)]
        mids = [(w * k, w * (k + 1)) for k in range(1, n - 1)]
        one = sash(1.25, 2.2, frame=frame, use=OFFICE, blinds=0.35)
        for h0, h1, rows in ((s1 + 0.25, s2, 1), (s2 + 0.6, attic, 5)):
            for q, r in ends:
                f.win(q, r, h0, h1, rows, 2, one, **red)
            for q, r in mids:
                f.blocks([(q, q + 0.6, h0, h1), (r - 0.6, r, h0, h1)], 0.0, -0.18, faces="flr", **red)
                for row in range(rows):
                    y = h0 + (h1 - h0) / rows * row
                    f.pane(q + 0.6 + 0.35, r - 0.6 - 0.35, y + 0.55, y + 2.85, -0.3, (3, 2), bar=0.1, frame=frame, use=OFFICE, blinds=0.35, color=red["color"])
                    f.blocks([(q + 0.6, r - 0.6, y, y + 0.55), (q + 0.6, r - 0.6, y + 2.85, y + (h1 - h0) / rows), (q + 0.6, q + 0.95, y + 0.55, y + 2.85), (r - 0.95, r - 0.6, y + 0.55, y + 2.85)], -0.18, -0.3, faces="flrtb", **red)
                    f.blocks([(q + 0.8, r - 0.8, y + 0.42, y + 0.55)], -0.1, -0.18, faces="ftb", fine=True, **tc)
                f.studs(np.linspace(q + 0.8, r - 0.8, 9), 0.17, h1 - 0.42, h1 - 0.06, 0.0, -0.18, "flrb", True, **tone(red, 1.05))
        f.blocks([(w * k - (0.6 if k else 0), w * k + (0.6 if k < n else 0), h, h + 0.24) for k in range(n + 1) for h in np.arange(s1 + 0.5, s2 - 0.2, 0.62)], 0.05, 0.0, faces="flrtb", **tc)
        for h in (s2 + 0.05, attic - 0.05):
            f.run([(0, 0), (0.16, 0.05), (0.16, 0.3), (0.24, 0.38), (0.24, 0.48), (0, 0.55)], h, caps=(f is N, f is W), **tc)
        f.wall(0, L, s2, s2 + 0.6, **red)
        # Low storey of small windows in threes between brackets, which stand in pairs beside the end bays.
        f.win(0, L, attic + 0.5, attic + 2.6, 1, 3 * n, dict(w=0.95, h=1.35, recess=0.2, mull=(0, 0.68), bar=0.08, frame=frame, use=OFFICE), **red)
        f.wall(0, L, attic + 2.6, corn, **red)
        two = [w * k for k in range(1, n) if k in (1, n - 1)]
        big = [0.42, 0.92, *[x + e for x in two for e in (-0.27, 0.27)], *[w * k for k in range(2, n - 1)], L - 0.92, L - 0.42]
        BRACKET.press(b, f, big, corn - 2.55, 0.0)
        small = [w * k + w / 3 * j for k in range(n) for j in (1, 2)]
        BRACKET.press(d, f, small, corn - 1.25, 0.0, 0.5)
        f.wall(0, L, corn + 0.7, top, **red)
        m = L / 2
        f.blocks([(m - 5.2, m + 5.2, corn + 1.0, top + 0.12)], 0.12, 0.0, **tc)
        f.text("HEIN BUILDING", m, corn + 1.38, 0.62, 0.13, "cinzel", weight=700, spacing=0.08, depth=0.03, color=(238, 226, 196))
    line = [(u, v), (-u, v), (-u, -v)]
    run(b, line, [(0, 0), (0.12, 0), (0.3, 0.12), (1.0, 0.2), (1.0, 0.45), (1.2, 0.66), (1.2, 0.8), (0, 0.86)], corn - 0.1, **tc)
    run(b, line, [(0, 0), (0.08, 0.02), (0.08, 0.2), (-0.35, 0.22)], top - 0.06, **tc)
    # East and south: plain brick, small white windows, four broad stacks of dark glass in the middle of the east wall.
    old = brick(150, 108, 92)
    for f in (E, S):
        g = f.lowest(0, f.L)
        f.wall(0, f.L, g - 1, 5.4, **old)
        f.win(0, 13.8, 5.4, attic, 5, 3, sash(1.1, 1.9, frame=frame, use=OFFICE), **old)
        f.win(f.L - 13.8, f.L, 5.4, attic, 5, 3, sash(1.1, 1.9, frame=frame, use=OFFICE), **old)
        f.wall(13.8, f.L - 13.8, 5.4, attic, **old)
        w = (f.L - 27.6) / 4
        for k in range(4):
            f.pane(13.8 + w * k + 0.5, 13.8 + w * (k + 1) - 0.5, 8.6, 8.6 + 4 * step, 0.02, (4, 4), bar=0.12, frame=(70, 72, 72), use=OFFICE, blinds=0.2, color=old["color"])
        f.wall(0, f.L, attic, top + 0.13, **old)
    roof(b, rect(-u, -v, u, v), 32.3, top + 0.12, 0.35, (92, 94, 96), red, tc)
    house(b, rect(-10.5, -6.5, 10, 17), 32.2, 38, cladding(150, 152, 152), (92, 94, 96))
    house(b, rect(3, 6.5, 8, 11), 37.9, 40, cladding(150, 152, 152))
    house(b, rect(19.5, -5, 24.6, 6.5), -2, 41, old, coping=tc)
    b.box(up((27.0, 2.0), 11.2), (7.0, 3.0, 3.6), color=(150, 158, 162), mat=PAINT)
    equipment(d, rect(-21, -21, 21, -8), 32.3, 7, 0.9, big=False)
    p.place((-u, -v, u, v), 41)


# Ornaments -----------------------------------------------------------------------------------------------------------
def _diamond(b):
    b.flat([(0, 0.02, 0.03), (0.22, 0.24, 0.03), (0, 0.46, 0.03), (-0.22, 0.24, 0.03)], [(0, 1, 2, 3)], **stone(176, 98, 70))


def _petal(b):
    """One lotus petal of the Toof cornice."""
    b.flat([(-0.17, 0, 0.04), (0.17, 0, 0.04), (0.2, 0.42, 0.18), (0, 0.72, 0.4), (-0.2, 0.42, 0.18)], [(0, 1, 2, 3, 4)], **stone(150, 160, 128))
    b.flat([(-0.07, 0.03, 0.06), (0.07, 0.03, 0.06), (0.08, 0.4, 0.21), (0, 0.6, 0.35), (-0.08, 0.4, 0.21)], [(0, 1, 2, 3, 4)], **stone(224, 212, 182))


def _bracket(b):
    """Scrolled terracotta bracket, 2.4 m high and 0.42 m wide."""
    c = stone(214, 196, 158)
    side = [(0.0, 0.0), (0.2, 0.12), (0.24, 0.5), (0.2, 0.8), (0.34, 1.35), (0.72, 1.85), (0.9, 2.05), (0.9, 2.45), (0.0, 2.45)]
    for x, order in ((-0.21, 1), (0.21, -1)):
        b.flat([(x, y, z) for z, y in side], [tuple(range(9))[::order]], **tone(c, 0.82))
    for k, ((z0, y0), (z1, y1)) in enumerate(zip(side[:-2], side[1:-1])):
        quads(b, [[(-0.21, y0, z0), (0.21, y0, z0), (0.21, y1, z1), (-0.21, y1, z1)]], **tone(c, 1.06 if k % 2 else 0.96))
        if k in (1, 3, 5):
            m = ((y0 + y1) / 2, (z0 + z1) / 2 + 0.05)
            b.box((0, m[0], m[1]), (0.2, 0.24, 0.12), skip=("-z",), **tone(c, 1.08))


def _stripe(b):
    """Low fluted panel over a strip of windows."""
    for x in np.linspace(-0.75, 0.75, 6):
        b.box((x, 1.2, 0.05), (0.14, 2.4, 0.1), skip=("-z",), **brick(208, 197, 176))


DIAMOND, PETAL, BRACKET, STRIPE = (Stamp(f) for f in (_diamond, _petal, _bracket, _stripe))
LOTUS = Stamp(column, 11.5, 0.42, "egyptian", 0.18, 12, True, True, stone(212, 198, 168))
