"""The bluff south of the bridgeheads: River Tower and the Artesian, the Church of the River, the old Marine Hospital with
the houses of the Metal Museum beside it, and the motel behind.

Outlines, roof steps and heights come from the lidar; fronts from one photograph of River Tower, one drone picture of the
Marine Hospital, one of the church's court and the aerial survey, whose tall buildings lean and show their west sides.
"""
from southmain.kit import *  # noqa: F403
from southmain.site import landmark

CONC, PALE_ = concrete(176, 172, 160), paint(206, 205, 198)
BLACKRAIL = paint(34, 36, 38)


# River Tower -----------------------------------------------------------------------------------------------------------
@landmark("river_tower", "south")
def river_tower(p):
    """Slab of 1960s hotel rooms, now flats: balcony bays between thin concrete fins, some of them glazed in higher up."""
    u0, v0, u1, v1 = -36.6, -11.9, 36.9, 11.9
    g0, st, n = 4.6, 3.3, 12
    top = g0 + st * n
    south, east, north, west = p.faces((u0, v0, u1, v1))
    door = dict(bay=4.0, storey=st, w=3.3, h=2.5, lift=-0.12, recess=0.1, mull=(1.1, 0), bar=0.07, frame=(168, 172, 172), glass=(40, 52, 66), use=FLATS, blinds=0.45)
    band = dict(bay=4.0, storey=st, w=3.9, h=1.75, lift=0.1, recess=0.03, mull=(1.3, 0.87), bar=0.07, frame=(190, 192, 190), glass=(44, 54, 66), mirror=0.25, use=FLATS, blinds=0.25)
    lobby = dict(bay=4.0, storey=g0, w=3.7, h=3.9, lift=-0.1, recess=0.4, mull=(1.23, 2.6), bar=0.08, frame=(60, 62, 64), use=FLATS, shop=True, level=0.017, blinds=0.1)
    end, blank = 8.6, 8.2
    for f in (north, south):
        L = f.L
        w = (L - 2 * end - blank) / 6
        edges = [0.0, end, end + w, end + 2 * w, end + 3 * w, end + 3 * w + blank, end + 4 * w + blank, end + 5 * w + blank, L - end, L]
        kind = ["band", "open", "both", "both", "blank", "both", "both", "open", "band"]
        f.wall(0, L, -2.0, 0.2, **CONC)
        for (a, c), k in zip(zip(edges, edges[1:]), kind):
            if k == "blank":
                f.wall(a, c, 0.2, top, **CONC)
                continue
            f.win(a, c, 0.2, g0, 1, 2, lobby, **CONC)
            if k == "band":
                f.win(a, c, g0, top, n, 2, band, out=0.5, **PALE_)
                f.blocks([(a, c, g0, top)], 0.5, faces="lrb", **PALE_)
                continue
            f.win(a, c, g0, top if k == "open" else g0 + st * 6, n if k == "open" else 6, 2, door, **CONC)
            floors = range(n if k == "open" else 6)
            f.blocks([(a + 0.7, c - 0.7, g0 + st * j - 0.2, g0 + st * j) for j in floors], 1.55, faces="ftblr", **PALE_)
            m = (a + c) / 2
            f.blocks([(m - 0.3, m + 0.3, 0.2, top if k == "open" else g0 + st * 6)], 0.5, faces="flr", **PALE_)
            f.blocks([(a + 0.7, c - 0.7, g0 + st * j + h, g0 + st * j + h + 0.05) for j in floors for h in (0.12, 1.0)], 1.52, 1.47, faces="ft", fine=True, **BLACKRAIL)
            f.blocks([(s - 0.012, s + 0.012, g0 + st * j + 0.12, g0 + st * j + 1.0) for j in floors for s in np.arange(a + 0.85, c - 0.8, 0.24)], 1.5, faces="f", fine=True, **BLACKRAIL)
            if k == "both":
                y = g0 + st * 6
                f.win(a + 0.5, c - 0.5, y + 0.35, top, 6, 2, band, out=1.6, **PALE_)
                for s, t in ((a + 0.5, 0), (c - 0.5, 1)):
                    q = p.face(f.plan(s, 1.6), f.plan(s, 0.0)) if t else p.face(f.plan(s, 0.0), f.plan(s, 1.6))
                    q.win(0, 1.6, y + 0.35, top, 6, 1, band | dict(bay=1.6, w=1.5, mull=(0, 0.87)), **PALE_)
                f.b.flat([f.at(a + 0.5, y + 0.35, 1.6), f.at(a + 1.6, y - 0.9, 0.0), f.at(c - 1.6, y - 0.9, 0.0), f.at(c - 0.5, y + 0.35, 1.6)], [(0, 1, 2, 3)], ao=0.6, **PALE_)
        f.blocks([(max(0, s - 0.28), min(L, s + 0.28), -2.0, top + 0.4) for s in edges], 2.0, faces="flr", **CONC)
    for f in (east, west):
        L = f.L
        f.wall(0, L, -2.0, 0.2, **CONC)
        f.win(0, L, 0.2, g0, 1, 6, lobby, **CONC)
        a, c = L / 2 - 3.6, L / 2 + 3.6
        f.wall(a, c, g0, top, 0.6, **CONC)
        f.blocks([(a, c, g0, top)], 0.6, faces="lr", **CONC)
        for q0, q1 in ((0, a), (c, L)):
            f.win(q0, q1, g0, top, n, 2, door, **CONC)
            f.blocks([(q0 + 0.5, q1 - 0.5, g0 + st * j - 0.2, g0 + st * j) for j in range(n)], 1.5, faces="ftblr", **PALE_)
            f.blocks([(q0 + 0.5, q1 - 0.5, g0 + st * j + h, g0 + st * j + h + 0.05) for j in range(n) for h in (0.12, 1.0)], 1.47, 1.42, faces="ft", fine=True, **BLACKRAIL)
            f.blocks([(s - 0.012, s + 0.012, g0 + st * j + 0.12, g0 + st * j + 1.0) for j in range(n) for s in np.arange(q0 + 0.7, q1 - 0.6, 0.24)], 1.45, faces="f", fine=True, **BLACKRAIL)
    # Top floor of dark glass set back under a deep thin roof.
    for f in p.faces((u0 + 1.2, v0 + 1.4, u1 - 1.2, v1 - 1.4)):
        k = int(f.L / 4)
        f.win(0, f.L, top, 46.6, 1, k, dict(bay=4.0, storey=2.4, w=3.9, h=2.1, recess=0.05, mull=(1.3, 0), bar=0.08, frame=(52, 54, 56), glass=(26, 30, 36), use=FLATS, blinds=0.3), **paint(60, 60, 58))
    p.b.flat([up(c, top + 0.02) for c in rect(u0, v0, u1, v1)], [(0, 1, 2, 3)], color=(150, 148, 142))
    q = rect(-38.2, -13.2, 38.5, 13.2)
    for f in p.faces(q):
        f.wall(0, f.L, 46.55, 47.25, **paint(74, 70, 64))
    p.b.flat([up(c, 47.25) for c in q], [(0, 1, 2, 3)], color=(196, 196, 192))
    p.b.flat([up(c, 46.55) for c in q], [(3, 2, 1, 0)], color=(150, 146, 138), ao=0.5)
    for ring, h in (((-2.9, 0.8, 11.9, 11.2), 50.9), ((-36.9, -4, -26.6, 4), 49.1), ((27.9, -4, 37.6, 4), 49.1)):
        house(p.b, rect(*ring), 47.2, h, paint(168, 164, 154), (178, 178, 174), 0.2)
    equipment(p.b, rect(-24, -11, 24, 0), 47.25, seed=3, density=0.6, keep=[])
    # The drive runs under a coffered concrete roof south of the lobby.
    c = (-6.5, -41.4, 11.5, -13.0)
    for f in p.faces(c):
        f.wall(0, f.L, 3.6, 4.25, **CONC)
    p.b.flat([up(q, 4.25) for q in rect(*c)], [(0, 1, 2, 3)], color=(198, 197, 192))
    p.b.flat([up(q, 3.6) for q in rect(*c)], [(3, 2, 1, 0)], color=(170, 166, 156), ao=0.6)
    for u in (-3.5, 2.5, 8.5):
        for v in (-38.5, -32.6, -26.7, -20.8):
            for f in p.faces((u - 0.4, v - 0.4, u + 0.4, v + 0.4)):
                f.wall(0, 0.8, p.low(u, v) - 0.4, 3.6, **CONC)
            p.b.flat([up(q, 3.59) for q in rect(u - 0.15 + 1.6, v - 0.15, u + 1.9, v + 0.15)], [(3, 2, 1, 0)], color=(255, 222, 170), mat=LAMP, light=3.0, prog=WITH_LAMPS)
    p.place((u0 - 1.5, v0 - 1.4, u1 + 1.5, v1 + 1.4), 47.3, basis="measured")
    p.clear(rect(*c))


# The Artesian ----------------------------------------------------------------------------------------------------------
@landmark("artesian", "south")
def artesian(p):
    """A bent slab in white stucco, its long side to the river, with barrel roofs over the corner bays and a garage behind."""
    ring = [(0.4, 34.5), (-4.2, 37.6), (-9.5, 30.6), (-6.9, 28.7), (-11.7, 21.8), (-8.8, 19.3), (-15.8, 9.7), (-15.6, -11.3), (-5.8, -28.9), (-8.5, -30.3), (-3.9, -38.6), (0.7, -36.1), (8.2, -35.8), (10.4, -39.2),
            (16.8, -39.4), (18.4, -36.8), (18.7, -21.8), (15.8, -21.0), (15.3, -17.4), (6.4, -17.2), (6.2, -5.2), (9.6, -5.0), (11.2, -3.2), (11.2, 3.4), (9.6, 5.2), (6.3, 5.3), (7.0, 17.4), (13.6, 17.4), (15.4, 20.4),
            (18.6, 20.9), (18.2, 36.2), (17.1, 38.2), (11.1, 38.2), (9.2, 35.2)]
    white, grey = stucco_(214, 210, 201), paint(150, 156, 160)
    st, n, top = 3.25, 16, 53.5
    y0 = 1.5
    small = dict(bay=2.6, storey=st, w=1.15, h=1.5, recess=0.12, mull=(0.575, 0), bar=0.06, frame=(146, 152, 156), glass=(38, 48, 60), use=FLATS, blinds=0.4)
    dark = dict(bay=4.2, storey=st, w=3.25, h=2.6, lift=-0.05, recess=0.55, mull=(1.08, 0), bar=0.07, frame=(138, 146, 152), glass=(34, 44, 56), use=FLATS, blinds=0.3)
    for f in p.faces(ring):
        L = f.L
        f.wall(0, L, -4.5, y0, **white)
        if L < 3.4:
            f.wall(0, L, y0, top, **white)
        else:
            river = f.o[0] < -0.4 and L > 11
            wide = river or L > 9.5
            k = max(1, int(round(L / (4.2 if wide else 2.7))))
            f.win(0, L, y0, top, n, k, dark if wide else small, **white)
            if wide:
                w = L / k
                f.blocks([(max(0, w * j - 0.46), min(L, w * j + 0.46), -4.5, top + 0.3) for j in range(k + 1)], 0.55, faces="flr", **white)
                f.blocks([(w * j + 0.5, w * (j + 1) - 0.5, y0 + st * i + 0.12, y0 + st * i + 0.17) for j in range(k) for i in range(n)] + [(w * j + 0.5, w * (j + 1) - 0.5, y0 + st * i + 1.0, y0 + st * i + 1.06) for j in range(k) for i in range(n)], 0.42, 0.36, faces="ft", fine=True, **grey)
                f.blocks([(s, s + 0.03, y0 + st * i + 0.17, y0 + st * i + 1.0) for j in range(k) for i in range(n) for s in np.arange(w * j + 0.62, w * (j + 1) - 0.5, 0.26)], 0.4, faces="f", fine=True, **grey)
    roof(p.b, ring, top, top + 1.0, 0.35, (176, 175, 172), white, white)
    run(p.b, ring + ring[:1], [(0.0, -0.5), (0.35, -0.3), (0.35, 0.0), (0.0, 0.1)], top + 0.2, caps=False, **white)
    # Barrel roofs over the bays at the corners, all standing on the flat roof.
    for u, v, w, d, turn in ((3.4, 32.0, 7.6, 6.4, 0), (15.8, 31.0, 7.0, 7.0, 90), (-5.0, 26.6, 6.6, 4.6, 36), (-9.3, 22.8, 3.8, 3.6, 36), (3.4, -32.5, 7.6, 6.4, 0), (15.8, -31.0, 7.0, 7.0, 90), (-5.4, -24.4, 6.6, 4.8, -32)):
        barrel(p, u, v, w, d, turn, top, 1.9, 1.5, white, grey)
    for q, h in (((4.5, 17.7, 15.3, 21.2), 57.6), ((4.6, -21.2, 15.3, -17.6), 57.6), ((8.7, -27.3, 12.0, -24.2), 58.4), ((4.4, -27.2, 6.5, -23.8), 56.6), ((4.4, 23.8, 7.4, 26.4), 56.7)):
        house(p.b, rect(*q), top, h, white, (170, 170, 168), 0.25)
    # Two vaults over the lifts, screens round them and a curved one on the river side.
    barrel(p, 0.6, 0.2, 11.4, 6.4, 90, top, 4.4, 2.4, white, grey)
    barrel(p, 6.7, 0.1, 8.0, 5.8, 90, top, 7.5, 1.2, white, grey)
    for a, c, h in (((-15.4, 7.0), (4.0, 7.0), 57.5), ((-15.4, -7.0), (4.0, -7.0), 57.5), ((-10.9, -6.8), (-10.9, 6.8), 57.4), ((10.6, -3.4), (10.6, 3.6), 57.0)):
        a, c = np.array(a), np.array(c)
        o = np.array([(c - a)[1], -(c - a)[0]]) / np.hypot(*(c - a)) * 0.13
        for q0, q1 in ((a + o, c + o), (c - o, a - o)):
            p.face(tuple(q0), tuple(q1)).wall(0, float(np.hypot(*(c - a))), top, h, **white)
        lid(p.b, [tuple(a + o), tuple(c + o), tuple(c - o), tuple(a - o)], h, **white)
    for a, c in (((-13.8, 8.4), (-15.4, 4.2)), ((-15.4, 4.2), (-15.8, 0)), ((-15.8, 0), (-15.5, -4.2)), ((-15.5, -4.2), (-14.0, -8.6))):
        for q in ((a, c), (c, a)):
            p.face(*q).wall(0, float(np.hypot(*np.subtract(a, c))), top, 59.3, **white)
    for q, h in (((7.0, 8.0, 13.2, 17.4), 4.2), ((7.0, 5.2, 17.8, 8.0), 7.4), ((11.2, -9.2, 17.8, 5.2), 7.4), ((7.0, -17.8, 9.6, -5.0), 4.3)):
        for f in p.faces(q):
            f.wall(0, f.L, -3.0, h, **white)
        roof(p.b, rect(*q), h, h + 0.4, 0.25, (150, 148, 142), white, white)
    q = (17.8, -2.8, 33.2, 3.0)
    for f in p.faces(q):
        f.win(0, f.L, 7.2, 10.9, 1, max(1, int(f.L / 3)), dict(bay=3.0, storey=3.7, w=2.7, h=2.0, recess=0.06, mull=(1.35, 0), bar=0.06, frame=(146, 152, 156), use=FLATS, blinds=0.0), **white)
    p.b.flat([up(c, 10.9) for c in rect(*q)], [(0, 1, 2, 3)], color=(166, 164, 158))
    p.b.flat([up(c, 7.2) for c in rect(*q)], [(3, 2, 1, 0)], color=(150, 148, 142), ao=0.5)
    garage = (32.4, -83.5, 70.8, 16.7)
    deck = dict(bay=8.4, storey=3.2, w=7.7, h=1.9, lift=0.35, recess=0.5, bar=0.02, frame=(150, 146, 136), use=PARKING, deck=True, blinds=0.0)
    for f in p.faces(garage):
        f.wall(0, f.L, -3.0, 0.6, **white)
        f.win(0, f.L, 0.6, 7.0, 2, int(round(f.L / 8.4)), deck, **white)
        f.blocks([(0, f.L, 7.0, 8.0)], 0.12, -0.2, faces="flrt", **white)
    p.b.flat([up(c, 7.05) for c in rect(*garage)], [(0, 1, 2, 3)], color=(140, 134, 124), mat=CONCRETE)
    for q, h in (((32.4, 3.0, 38.4, 16.7), 10.8), ((32.4, -83.5, 38.2, -74.5), 11.4), ((66.0, -83.5, 70.8, -77.2), 10.8)):
        house(p.b, rect(*q), 7.0, h, white, (180, 178, 172), 0.2)
    for v in np.arange(-74.0, 12.0, 17.0):
        pole(p, 51.6, v, 7.05, 5.5)
    p.place([(0.4, 34.5), (-4.2, 37.6), (-15.8, 9.7), (-15.6, -11.3), (-3.9, -38.6), (17.4, -39.6), (19.5, -36.6), (18.7, 36.1), (17.1, 38.2)], 62.3, basis="measured")
    p.clear(rect(*garage))
    p.clear(rect(11, -9.2, 33, 8))


def stucco_(r, g, b):
    return dict(color=(r, g, b), mat=MATTE)


def pole(p, u, v, y, tall):
    """Twin lamp over a parking deck."""
    p.d.beam((u, y, -v), (u, y + tall, -v), 0.12, 0.12, up=(1, 0, 0), **BLACKRAIL)
    p.lamp("ledWarm", 700, (u, y + tall - 0.1, -v))
    for s in (-1, 1):
        p.d.box((u + s * 0.7, y + tall, -v), (0.9, 0.12, 0.35), 0.0, **BLACKRAIL)
        p.d.box((u + s * 0.8, y + tall - 0.08, -v), (0.6, 0.04, 0.26), 0.0, color=(255, 236, 206), mat=LAMP, light=7.0, prog=WITH_LAMPS)


def barrel(p, u, v, w, d, turn, y, wall, rise, look, cap):
    """A body with a segment-vaulted roof; w across the vault, d along it."""
    a = np.radians(turn)
    t, o = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    P = lambda s, r: tuple(np.array([u, v]) + t * s + o * r)
    x = np.linspace(-w / 2, w / 2, 7)
    h = y + wall + rise * (1 - (2 * x / w) ** 2)
    for s0, s1, r0, r1 in ((-w / 2, w / 2, -d / 2, -d / 2), (w / 2, -w / 2, d / 2, d / 2)):
        q = np.linspace(s0, s1, 7)
        hh = y + wall + rise * (1 - (2 * q / w) ** 2)
        p.b.flat([up(P(s0, r0), y - 0.2), up(P(s1, r1), y - 0.2)] + [up(P(k, r0), z) for k, z in zip(q[::-1], hh[::-1])], [tuple(range(9))], **look)
    for s in (-1, 1):
        c = [P(s * w / 2, -d / 2 * s), P(s * w / 2, d / 2 * s)]
        p.face(*c).wall(0, d, y - 0.2, y + wall, **look)
    e = d / 2 + 0.25
    quads(p.b, [[up(P(x[k], -e), h[k] + 0.06), up(P(x[k + 1], -e), h[k + 1] + 0.06), up(P(x[k + 1], e), h[k + 1] + 0.06), up(P(x[k], e), h[k] + 0.06)] for k in range(6)], **cap)


# The old Marine Hospital -----------------------------------------------------------------------------------------------
HOSPITAL, BUFF_, SLATE = brick(124, 72, 60), stone(180, 170, 152), dict(color=(104, 112, 124), mat=WOOD)
BROWNTIN = paint(58, 48, 44)
SIXSIX = dict(bay=3.4, storey=3.45, w=1.25, h=1.85, lift=-0.05, recess=0.14, mull=(0.42, 0.31), bar=0.04, frame=(212, 209, 198), use=FLATS, blinds=0.6)


def ridge_roof(b, line, half, y0, y1, over, look, trim, hips=(True, True)):
    """A hipped roof that follows a bent line of a plan."""
    line = np.asarray(line, float)
    a, c = offset(line, half + over), offset(line, -(half + over))
    ends = [(line[1] - line[0]) / np.linalg.norm(line[1] - line[0]), (line[-2] - line[-1]) / np.linalg.norm(line[-2] - line[-1])]
    top = line.copy()
    for k, i in ((0, 0), (1, -1)):
        if hips[k]:
            top[i] = line[i] + ends[k] * half
        a[i], c[i] = a[i] - ends[k] * over, c[i] - ends[k] * over
    r, n = lambda q, y: up(q, y), len(line)
    quads(b, [[r(a[k], y0), r(a[k + 1], y0), r(top[k + 1], y1), r(top[k], y1)] for k in range(n - 1)] + [[r(c[k + 1], y0), r(c[k], y0), r(top[k], y1), r(top[k + 1], y1)] for k in range(n - 1)], **look)
    b.flat([r(c[0], y0), r(a[0], y0), r(top[0], y1)], [(0, 1, 2)], **look)
    b.flat([r(a[-1], y0), r(c[-1], y0), r(top[-1], y1)], [(0, 1, 2)], **look)
    rim = list(a) + list(c[::-1])
    t = 0.3
    quads(b, [[r(p0, y0 - t), r(p1, y0 - t), r(p1, y0), r(p0, y0)] for p0, p1 in zip(rim, rim[1:] + rim[:1])], **trim)
    quads(b, [[r(c[k], y0 - t), r(c[k + 1], y0 - t), r(a[k + 1], y0 - t), r(a[k], y0 - t)] for k in range(n - 1)], ao=0.5, **trim)


@landmark("marine_residence", "south")
def marine_residence(p):
    """Three storeys of brick with bent ends, a stone portico and a white lantern with a green dome."""
    eave, ridge = 10.75, 14.2
    line = [(-39.6, -30.6), (-26.0, -16.4), (25.2, -16.4), (39.0, -30.6)]
    half = 5.3
    s, m = offset(line, half), offset(line, -half)
    wings = [(s[0], s[1]), (s[1], s[2]), (s[2], s[3]), (s[3], m[3]), (m[3], m[2]), (m[2], m[1]), (m[1], m[0]), (m[0], s[0])]
    # Plan corners of all brick bodies; the north wing with its cross bar comes on top.
    bodies = [(-8.4, -11.1, 6.0, 24.6), (-17.2, 24.4, 15.2, 34.2), (-9.1, -24.0, 8.3, -21.0)]
    sides = [p.face(tuple(a), tuple(c)) for a, c in wings]
    for q in bodies:
        sides += p.faces(q)
    solid = [shapely.Polygon([*s, *m[::-1]])] + [box(*q) for q in bodies]
    for f in sides:
        middle = f.plan(f.L / 2, 0.3)
        if any(g.buffer(-0.05).contains(shapely.Point(middle)) for g in solid) and f.L < 20:
            continue
        n = max(1, int(round(f.L / 3.4)))
        w = f.L / n
        f.wall(0, f.L, -1.8, 0.45, **HOSPITAL)
        f.win(0, f.L, 0.45, eave, 3, n, SIXSIX, **HOSPITAL)
        f.blocks([(0, f.L, 3.72, 4.0)], 0.07, faces="ftb", **BUFF_)
        f.blocks([(0, f.L, eave - 0.72, eave - 0.2)], 0.16, faces="fb", **BUFF_)
        f.blocks([(w * (k + 0.5) - 0.74, w * (k + 0.5) + 0.74, 0.45 + 3.4333 * (j + 0.5) - 1.1, 0.45 + 3.4333 * (j + 0.5) - 0.97) for k in range(n) for j in range(3)], 0.08, faces="flrt", fine=True, **BUFF_)
    ridge_roof(p.b, line, half, eave, ridge, 0.55, SLATE, paint(66, 62, 60))
    # North wing: slate on both sides of a flat strip, dark metal dormers in between; the cross bar hipped.
    u0, u1, v0, v1 = -8.95, 6.55, -14.5, 26.0
    quads(p.b, [[up((u0, v1), eave), up((u0, v0), eave), up((-3.4, v0), ridge - 0.1), up((-3.4, v1), ridge - 0.1)], [up((u1, v0), eave), up((u1, v1), eave), up((1.0, v1), ridge - 0.1), up((1.0, v0), ridge - 0.1)]], **SLATE)
    p.b.flat([up(q, ridge - 0.1) for q in rect(-3.4, v0, 1.0, v1 + 1)], [(0, 1, 2, 3)], color=(150, 146, 142), mat=PAINT)
    for a, c in (((u0, -10.6), (u0, 24.2)), ((u1, 24.2), (u1, -10.6))):
        p.face(c, a).wall(0, 34.8, eave - 0.3, eave, **paint(66, 62, 60))
    ridge_roof(p.b, [(-17.2, 29.3), (15.2, 29.3)], 4.9, eave, 13.7, 0.55, SLATE, paint(66, 62, 60))
    f = p.face((u0, 24.0), (u0, -11.0))
    e = p.face((u1, -11.0), (u1, 24.0))
    for g in (f, e):
        for k in range(5):
            shed(p, g, 4.4 + 6.4 * k, 3.4, 0.7, eave, 0.60, BROWNTIN)
    north = p.face((25.2, -10.5), (-26.0, -10.5))
    for k in (0, 1, 2, 5.55, 6.55, 7.55):
        shed(p, north, 4.2 + 5.0 * k, 3.6, 0.6, eave, 0.60, BROWNTIN)
    portico(p, eave)
    cupola(p, -1.7, -16.9, 13.6)
    front_steps(p)
    annex(p)
    ring = [tuple(q) for q in s] + [tuple(q) for q in m[::-1]]
    whole = shapely.union_all([shapely.Polygon(ring), box(-8.4, -11.1, 6.0, 24.6), box(-17.2, 24.4, 15.2, 34.2), box(-9.1, -26.9, 8.3, -21.0)])
    p.place([(-39.6 - 3.8, -27.0), (-36.0, -34.4), (-9.1, -26.9), (8.3, -26.9), (35.4, -34.4), (42.8, -27.0), (15.2, 34.2), (-17.2, 34.2)], 14.3, basis="measured")
    p.clear(np.asarray(whole.exterior.coords)[:-1])


def shed(p, f, s, w, inset, z, slope, look):
    """Flat-topped dormer with a row of small windows."""
    y0, y1 = z + slope * inset, z + slope * inset + 1.5
    back = -(y1 + 0.25 - z) / slope
    f.win(s - w / 2, s + w / 2, y0, y1, 1, 3, dict(bay=1.15, storey=1.5, w=0.8, h=1.0, recess=0.05, bar=0.05, frame=(190, 186, 176), use=FLATS, blinds=0.4), out=-inset, **look)
    for a, t in ((s - w / 2, 0), (s + w / 2, 1)):
        tri = [f.at(a, y0, -inset), f.at(a, y1, -inset), f.at(a, y1, -(y1 - z) / slope)]
        p.b.flat(tri if t == 0 else tri[::-1], [(0, 1, 2)], **look)
    quads(p.b, [[f.at(s - w / 2 - 0.15, y1, -inset + 0.2), f.at(s + w / 2 + 0.15, y1, -inset + 0.2), f.at(s + w / 2 + 0.15, y1 + 0.25, back), f.at(s - w / 2 - 0.15, y1 + 0.25, back)]], **look)


def portico(p, eave):
    """Brick arches at the lawn, four stone columns through two storeys, balustrades, a pediment with a round window."""
    f = p.face((-6.4, -26.9), (5.2, -26.9))
    L, floor = f.L, 3.85
    holes = [shapely.union_all([box(s - 1.15, -0.2, s + 1.15, 1.9), shapely.affinity.scale(shapely.Point(s, 1.9).buffer(1.0, 6), 1.15, 0.75)]) for s in (1.95, 5.8, 9.65)]
    f.cut(holes, -1.8, floor - 0.35, 0.5, 0, L, **HOSPITAL)
    f.hollow(0.4, L - 0.4, -0.2, floor - 0.35, 2.4, "lrt")
    for a, c in ((p.face((-6.4, -24.0), (-6.4, -26.9)), 0), (p.face((5.2, -26.9), (5.2, -24.0)), 0)):
        a.wall(0, 2.9, -1.8, floor - 0.35, **HOSPITAL)
    f.blocks([(-0.12, L + 0.12, floor - 0.35, floor)], 0.12, -3.0, faces="flrtb", **BUFF_)
    for s in (0.55, 4.05, 7.55, 11.05):
        c = f.at(s, floor, -0.55)
        p.b.lathe([(0.52, 0.0), (0.52, 0.18), (0.42, 0.3), (0.42, 2.0), (0.35, 5.75), (0.42, 5.85), (0.5, 6.05), (0.5, 6.25)], c, 12, **BUFF_)
    for a, c in ((1.05, 3.55), (4.55, 7.05), (8.05, 10.55)):
        crest(f, floor + 0.1, "baluster", -0.45, 0.8, 0.24, 0.1, a, c, BUFF_, 0.08)
        f.blocks([(a, c, floor + 0.9, floor + 1.03), (a, c, floor, floor + 0.1)], -0.35, -0.6, faces="flrtb", fine=True, **BUFF_)
    y = floor + 6.25
    f.blocks([(-0.15, L + 0.15, y, eave)], 0.05, -3.2, faces="flrb", **BUFF_)
    f.blocks([(-0.45, L + 0.45, eave - 0.05, eave + 0.2)], 0.4, -3.2, faces="flrtb", **BUFF_)
    top = eave + 0.2 + 2.9
    f.b.flat([f.at(-0.1, eave + 0.2, 0.05), f.at(L + 0.1, eave + 0.2, 0.05), f.at(L / 2, top - 0.1, 0.05)], [(0, 1, 2)], **BUFF_)
    for a, c in ((-0.45, L / 2), (L + 0.45, L / 2)):
        q = [(a, eave + 0.2), (c, top + 0.1), (c, top - 0.25), (a + (0.5 if a < 1 else -0.5), eave + 0.2)]
        pts = [f.at(s, h, 0.4) for s, h in q]
        p.b.flat(pts if a > 1 else pts[::-1], [(0, 1, 2, 3)], **BUFF_)
    # Its roof runs back into the main one.
    quads(p.b, [[f.at(-0.45, eave + 0.2, 0.4), f.at(L / 2, top + 0.1, 0.4), f.at(L / 2, top + 0.1, -10.4), f.at(-0.45, eave + 0.2, -5.0)], [f.at(L / 2, top + 0.1, 0.4), f.at(L + 0.45, eave + 0.2, 0.4), f.at(L + 0.45, eave + 0.2, -5.0), f.at(L / 2, top + 0.1, -10.4)]], **SLATE)
    ring = shapely.Point(L / 2, eave + 1.35)
    f.sheet(ring.buffer(0.62, 6).difference(ring.buffer(0.42, 6)), 0.12, 0.02, **BUFF_)
    f.sheet(ring.buffer(0.42, 6), 0.08, 0.06, color=(255, 206, 140), mat=LAMP, light=0.006, prog=WITH_LAMPS)
    g = p.face((-6.4, -24.05), (5.2, -24.05))
    for s in (2.3, 5.8, 9.3):
        g.pane(s - 0.62, s + 0.62, floor + 0.05, floor + 2.75, 0.03, (2, 4), use=FLATS, blinds=0.3, frame=(212, 209, 198))
        g.blocks([(s - 0.8, s + 0.8, floor + 2.75, floor + 3.0)], 0.1, faces="flrtb", fine=True, **BUFF_)
    g.pane(4.9, 6.7, 0.0, 2.5, 0.03, (2, 2), use=FLATS, blinds=0.1, frame=(212, 209, 198))
    for s in (3.8, 7.8):
        g.blocks([(s - 0.1, s + 0.1, floor + 2.0, floor + 2.4)], 0.2, 0.04, faces="flr", fine=True, color=(255, 214, 150), mat=LAMP, light=1.6, prog=WITH_LAMPS)
    for s in (3.7, 7.9):
        f.blocks([(s - 0.1, s + 0.1, 1.9, 2.3)], 0.2, 0.02, faces="flr", fine=True, color=(255, 214, 150), mat=LAMP, light=1.6, prog=WITH_LAMPS)
    f.text("360", 3.88, 1.35, 0.24, 0.04, "roboto-slab", fine=True, color=(210, 200, 170), mat=METAL, depth=0.02)


def cupola(p, u, v, y):
    """White octagonal lantern: base, eight columns, ribbed copper dome, finial."""
    white, green = paint(212, 210, 202), dict(color=(112, 160, 144), mat=PAINT)
    c = (u, y, -v)
    b = p.b
    for r, y0, y1 in ((2.15, y - 3.0, y + 1.7), (1.85, y + 1.7, y + 2.7)):
        b.lathe([(r, y0 - y), (r, y1 - y), (0, y1 - y)], c, 8, **white)
    b.lathe([(2.3, 1.55), (2.35, 1.8), (0, 1.8)], c, 8, **white)
    b.lathe([(0.95, 2.7), (0.95, 5.3)], c, 8, color=(92, 100, 104), mat=PAINT)
    for k in range(8):
        a = np.pi / 8 + k * np.pi / 4
        b.lathe([(0.2, 0), (0.17, 0.15), (0.15, 2.35), (0.22, 2.5)], (u + 1.5 * np.cos(a), y + 2.75, -(v + 1.5 * np.sin(a))), 6, **white)
    b.lathe([(1.4, 5.2), (1.85, 5.25), (1.95, 5.6), (1.8, 5.7), (0, 5.7)], c, 16, **white)
    dome = [(1.75 * np.cos(t), 5.7 + 1.85 * np.sin(t)) for t in np.linspace(0, np.pi / 2 - 0.08, 7)]
    b.lathe(dome + [(0.12, 7.7), (0.16, 7.85), (0.05, 8.0), (0.03, 8.9), (0, 8.95)], c, 16, **green)
    for k in range(16):
        a = k * np.pi / 8
        p.d.tube([(u + (r + 0.02) * np.cos(a), y + h, -(v + (r + 0.02) * np.sin(a))) for r, h in dome], 0.035, sides=4, caps=False, **green)
    b.lathe([(0.7, 2.75), (0.7, 2.95), (0, 2.95)], c, 8, color=(255, 216, 160), mat=LAMP, light=0.6, prog=WITH_LAMPS)


def front_steps(p):
    """Path over the lawn to a small round place, and the walled pool court east of the north wing."""
    y = lambda u, v: p.low(u, v) + 0.07
    V = np.linspace(-46.0, -27.0, 12)
    quads(p.d, [[up((-1.7, a), y(-1.7, a)), up((0.5, a), y(0.5, a)), up((0.5, c), y(0.5, c)), up((-1.7, c), y(-1.7, c))] for a, c in zip(V, V[1:])], color=(158, 146, 128), mat=CONCRETE)
    a = np.linspace(0, 2 * np.pi, 17)
    o = np.stack([-0.6 + 2.4 * np.cos(a), -37.0 + 2.4 * np.sin(a)], 1)
    p.d.flat([up((-0.6, -37.0), y(-0.6, -37.0))] + [up(q, y(*q)) for q in o], [(0, k + 1, k + 2) for k in range(16)], color=(158, 146, 128), mat=CONCRETE)
    court = (8.6, 2.0, 24.6, 23.6)
    z = max(p.low(*q) for q in rect(*court)) + 0.05
    p.b.flat([up(q, z) for q in rect(*court)], [(0, 1, 2, 3)], color=(150, 144, 134), mat=STONE)
    pool = (12.6, 7.4, 20.4, 18.6)
    p.b.flat([up(q, z + 0.03) for q in rect(pool[0] - 0.5, pool[1] - 0.5, pool[2] + 0.5, pool[3] + 0.5)], [(0, 1, 2, 3)], color=(182, 180, 172), mat=STONE)
    p.b.flat([up(q, z + 0.05) for q in rect(*pool)], [(0, 1, 2, 3)], color=(90, 176, 190), mat=POOL)
    for u in (10.2, 22.6):
        for v in np.arange(8.4, 18.4, 1.7):
            p.d.box((u, z + 0.28, -v), (1.7, 0.08, 0.6), 0.0, **BLACKRAIL)
    for f in p.faces((8.4, 1.8, 24.8, 23.8))[:3]:
        railing(p.d, [(*f.plan(0), z), (*f.plan(f.L), z)], 1.4, 2.4, "bars", (30, 32, 34), PAINT, 0.16, 0.014)


def annex(p):
    """Hall with a low hipped roof of red metal, a lower storey all round it, and the free-standing chimney of the boiler house."""
    red, wall = dict(color=(104, 52, 44), mat=CORRUGATED), brick(150, 118, 104)
    lo, hi = (25.3, -2.0, 37.2, 23.1), (28.0, 0.6, 35.3, 21.9)
    for f in p.faces(lo):
        f.wall(0, f.L, -1.8, 0.5, **wall)
        f.win(0, f.L, 0.5, 4.7, 1, max(1, int(round(f.L / 3.6))), SIXSIX | dict(h=2.0), **wall)
        f.wall(0, f.L, 4.7, 5.15, **wall)
    roof(p.b, rect(*lo), 4.95, 5.15, 0.3, (96, 84, 80), wall)
    for f in p.faces(hi):
        f.win(0, f.L, 5.0, 9.0, 1, max(1, int(round(f.L / 3.6))), SIXSIX | dict(h=1.7), **wall)
    hip(p.b, rect(*hi), 9.0, 1.15, 0.35, **red)
    u, v = p.local(-1224.5, -2359.0)
    y = p.low(u, v)
    cone(p.b, (u, v), [(1.15, y - 1.5), (1.05, y + 6.0), (0.85, y + 29.0), (1.0, y + 29.2), (1.0, y + 30.0), (0.7, y + 30.0)], 8, **brick(104, 66, 54))
    p.clear(rect(*lo))


# The Church of the River -----------------------------------------------------------------------------------------------
@landmark("church_on_river", "south")
def church_on_river(p):
    """Low wings round a brick court, long shed roofs that climb outwards from it, white battered end walls, dark glass."""
    tin, rough, dark = dict(color=(92, 88, 88), mat=CORRUGATED), stucco_(200, 198, 190), paint(46, 42, 38)
    glass = dict(bay=2.4, storey=3.4, w=2.2, h=3.0, recess=0.12, mull=(1.1, 0), bar=0.09, frame=(48, 42, 38), use=CIVIC, blinds=0.15, level=0.012, cool=0.0)

    def wing(ring, low, high, axis, inner, plain=()):
        """A shed roof over a ring; the height grows from the inner to the outer coordinate of the axis."""
        q = ccw(ring)
        k = [c[0] if axis == "u" else c[1] for c in q]
        a, c = inner, max(k, key=lambda x: abs(x - inner))
        h = lambda pt: low + (high - low) * ((pt[0] if axis == "u" else pt[1]) - a) / (c - a)
        g = grow(q, 0.9)
        p.b.flat([up(x, h(x)) for x in g], [tuple(range(len(g)))], **tin)
        p.b.flat([up(x, h(x) - 0.3) for x in g], [tuple(range(len(g)))[::-1]], ao=0.45, **dark)
        quads(p.b, [[up(x, h(x) - 0.34), up(y, h(y) - 0.34), up(y, h(y)), up(x, h(x))] for x, y in zip(g, np.roll(g, -1, 0))], **dark)
        for i, f in enumerate(p.faces(ring)):
            y = min(h(f.a), h(f.c)) - 0.3
            if i in plain:
                f.wall(0, f.L, -1.5, y, **rough)
            else:
                f.wall(0, f.L, -1.5, 0.2, **rough)
                f.win(0, f.L, 0.2, y, 1, max(1, int(round(f.L / 2.4))), glass, **dark)
            if abs(h(f.a) - h(f.c)) > 0.2:
                p.b.flat([f.at(0, y), f.at(f.L, y), f.at(f.L if h(f.c) > h(f.a) else 0, max(h(f.a), h(f.c)) - 0.3)], [(0, 1, 2)], **(rough if i in plain else dark))

    wing([(-26.6, -20.6), (-20.0, -14.0), (-20.0, 6.6), (-26.6, 6.6)], 3.85, 5.05, "u", -20.0, (2,))
    wing([(-26.6, -20.6), (26.6, -20.6), (20.0, -14.0), (-20.0, -14.0)], 3.95, 5.2, "v", -14.0)
    wing([(20.0, -14.0), (26.6, -20.6), (26.6, 6.0), (20.0, 6.0)], 3.8, 5.05, "u", 20.0, (2,))
    # Hall and vestry at the north-west corner, white flat roof south of them.
    wing([(-17.6, 1.6), (-7.2, 1.6), (-7.2, 7.0), (-17.6, 7.0)], 6.6, 4.4, "v", 1.6)
    wing([(-17.6, -3.0), (-7.2, -3.0), (-7.2, 1.2), (-17.6, 1.2)], 5.4, 6.7, "v", -3.0)
    q = (-20.0, -14.0, -7.4, 6.8)
    for f in p.faces(q):
        f.win(0, f.L, 0.1, 3.7, 1, int(f.L / 2.4), glass, **dark)
    roof(p.b, rect(*q), 3.75, 3.95, 0.3, (190, 188, 182), dark)
    # The sanctuary: narrow where its two planes meet, wide towards the river.
    r = [(4.9, -2.6), (16.0, -2.6), (17.4, 5.4), (23.6, 20.9), (5.6, 20.9), (8.4, 5.4)]
    south, top, north = 4.1, 7.6, 4.0
    hh = lambda c: top + (south - top) * (5.4 - c[1]) / 7.8 if c[1] < 5.4 else top + (north - top) * (c[1] - 5.4) / 16.0
    g = [(4.2, -3.4), (16.8, -3.4), (18.3, 5.4), (24.8, 21.7), (4.6, 21.7), (7.4, 5.4)]
    p.b.flat([up(g[k], hh(g[k])) for k in (0, 1, 2, 5)], [(0, 1, 2, 3)], **tin)
    p.b.flat([up(g[k], hh(g[k])) for k in (5, 2, 3, 4)], [(0, 1, 2, 3)], **tin)
    p.b.flat([up(g[k], hh(g[k]) - 0.35) for k in (5, 2, 1, 0)], [(0, 1, 2, 3)], ao=0.45, **dark)
    p.b.flat([up(g[k], hh(g[k]) - 0.35) for k in (4, 3, 2, 5)], [(0, 1, 2, 3)], ao=0.45, **dark)
    quads(p.b, [[up(x, hh(x) - 0.38), up(y, hh(y) - 0.38), up(y, hh(y)), up(x, hh(x))] for x, y in zip(g, g[1:] + g[:1])], **dark)
    for i, (a, c) in enumerate(zip(r, r[1:] + r[:1])):
        f = p.face(a, c)
        y = min(hh(a), hh(c)) - 0.35
        look = dark if i in (0, 3) else rough
        f.wall(0, f.L, -4.5 if i in (2, 3, 4) else -1.5, 0.2, **rough)
        if i in (0, 3):
            f.win(0, f.L, 0.2, y, 1, int(f.L / 2.4), glass, **dark)
        else:
            f.wall(0, f.L, 0.2, y, **look)
            p.b.flat([f.at(0, y), f.at(f.L, y), f.at(f.L if hh(c) > hh(a) else 0, max(hh(a), hh(c)) - 0.35)], [(0, 1, 2)], **look)
    house(p.b, rect(7.4, 0.8, 11.6, 5.6), 4.4, 9.4, dark, (92, 88, 88), 0.1)
    # Battered walls run out beyond the ends of the wings and hold the terrace.
    for a, c in (((-26.9, 6.6), (-26.9, 9.6)), ((27.0, 6.0), (27.0, 9.0)), ((24.4, 21.0), (25.6, 25.4)), ((-26.9, -20.6), (-29.5, -23.2)), ((26.9, -20.6), (29.8, -21.8))):
        f = p.face(a, c)
        for q in (f, p.face(c, a)):
            q.wall(0, q.L, -3.0, 3.2, 0.22, **rough)
        p.b.flat([f.at(0, 3.2, 0.22), f.at(f.L, 3.2, 0.22), f.at(f.L, 3.2, -0.22), f.at(0, 3.2, -0.22)], [(0, 1, 2, 3)], **rough)
        e = p.face(f.plan(f.L, 0.22), f.plan(f.L, -0.22))
        e.wall(0, e.L, -3.0, 3.2, **rough)
    p.b.flat([up(q, 0.06 + max(p.low(*c) for c in rect(-6, -12, 18, -4))) for q in rect(-7.2, -13.8, 19.8, -2.6)], [(0, 1, 2, 3)], color=(150, 104, 82), mat=BRICK)
    for u in (-5.0, 3.0, 11.0, 17.0):
        p.d.box((u, 1.0, 13.0), (0.18, 0.5, 0.18), 0.0, color=(255, 214, 150), mat=LAMP, light=1.2, prog=WITH_LAMPS)
    p.place([(-26.8, -20.8), (26.8, -20.8), (26.8, 6.4), (18.2, 6.4), (24.4, 21.6), (4.8, 21.6), (7.6, 6.8), (-26.8, 7.0)], 7.8, basis="measured")


# The Metal Museum's houses ---------------------------------------------------------------------------------------------
def c_v(f, s):
    return f.plan(s)[1]


@landmark("metal_museum_bluff", "south")
def metal_museum_bluff(p):
    """Houses of the old hospital grounds under tall trees. The museum left them for Overton Park in autumn 2026."""
    white, green = boards_(206, 204, 194), dict(color=(74, 116, 98), mat=CORRUGATED)
    # Axes: u east, v north, zero at the main house.
    u0, v0, u1, v1, eaves = -6.6, -9.6, 7.0, 9.6, 7.8
    for q in p.faces((u0, v0, u1, v1)):
        q.wall(0, q.L, -1.5, 0.6, **brick(120, 82, 68))
        q.win(0, q.L, 0.6, eaves, 2, max(3, int(round(q.L / 3.1))), SIXSIX | dict(storey=3.6, h=1.9), **white)
    hip(p.b, rect(u0, v0, u1, v1), eaves, 2.85, 0.5, **green)
    # Portico of two storeys on the west, its gable running back into the roof.
    pale = paint(212, 210, 202)
    left = p.face((-9.0, 7.0), (-9.0, -3.2))
    L, c = left.L, left.L / 2
    left.blocks([(s - 0.19, s + 0.19, 0.45, 7.3) for s in (0.3, L / 3, 2 * L / 3, L - 0.3)], 0.0, -0.38, faces="flrb", **pale)
    left.blocks([(0.0, L, 7.3, 7.95)], 0.06, -2.4, faces="flrb", **pale)
    left.blocks([(0.0, L, 3.75, 4.0)], -0.1, -2.4, faces="flrtb", **pale)
    left.blocks([(-0.2, L + 0.2, -1.0, 0.45)], 0.25, -2.4, faces="flrt", color=(150, 146, 138), mat=STONE)
    left.b.flat([left.at(0.0, 7.95, 0.0), left.at(L, 7.95, 0.0), left.at(c, 9.75, 0.0)], [(0, 1, 2)], **pale)
    left.sheet(shapely.affinity.scale(shapely.Point(c, 8.35).buffer(0.8, 8), 1.0, 0.75).intersection(box(c - 1.2, 8.35, c + 1.2, 9.2)), 0.02, color=NIGHT, mat=GLASS)
    quads(p.b, [[left.at(-0.4, 7.85, 0.4), left.at(c, 9.9, 0.4), left.at(c, 9.9, -6.6), left.at(-0.4, 7.85, -2.6)][::-1], [left.at(c, 9.9, 0.4), left.at(L + 0.4, 7.85, 0.4), left.at(L + 0.4, 7.85, -2.6), left.at(c, 9.9, -6.6)][::-1]], **green)
    door(p.face((u0, v1), (u0, v0)), v1 - c_v(left, c) - 0.7, v1 - c_v(left, c) + 0.7, 0.6, 3.0, 0.06, (212, 210, 202))
    railing(p.d, [(*left.plan(0.4, -0.2), 4.0), (*left.plan(L - 0.4, -0.2), 4.0)], 0.95, 1.6, "bars", (212, 210, 202), PAINT, step=0.2)
    # Smithy and workshops: low red brick with green and grey metal roofs.
    e, n = p.local(-1355.0, -2346.0)
    red = brick(150, 82, 60)
    for q, y0, y1, look in (((e - 12.5, n - 7.0, e + 1.5, n + 6.0), 3.4, 4.6, green), ((e + 1.5, n - 7.5, e + 22.5, n + 6.0), 3.6, 5.2, dict(color=(70, 104, 104), mat=CORRUGATED))):
        for g in p.faces(q):
            g.wall(0, g.L, -1.5, 0.7, **red)
            g.win(0, g.L, 0.7, y0, 1, max(1, int(round(g.L / 3.6))), dict(bay=3.6, storey=2.9, w=2.0, h=1.5, recess=0.12, mull=(0.5, 0.5), bar=0.05, frame=(64, 70, 66), use=CIVIC, level=0.0, blinds=0.1), **red)
        gable(p.b, *q, y0, y1, "u", 0.6, 0.5, red, **look)
    for s, r, h in ((-6.0, 0.35, 6.4), (6.0, 0.16, 7.2), (11.0, 0.16, 7.0)):
        p.b.lathe([(r, 0), (r, h - 3.5), (r * 1.7, h - 3.4), (0, h - 2.9)], (e + s, 3.5, -(n - 0.5)), 8, **paint(110, 110, 106))
    # Two old houses on the drive.
    for (x, y), (w, d), y0, y1, wall, tone in (((-1360.5, -2410.5), (19.5, 17.0), 5.6, 9.6, brick(134, 82, 66), (122, 118, 116)), ((-1385.0, -2415.0), (18.0, 14.5), 4.6, 8.0, boards_(188, 184, 170), (116, 114, 114))):
        c = p.local(x, y)
        q = (c[0] - w / 2 + 0.6, c[1] - d / 2 + 0.6, c[0] + w / 2 - 0.6, c[1] + d / 2 - 0.6)
        for g in p.faces(q):
            g.wall(0, g.L, -1.5, 0.7, **brick(110, 72, 60))
            g.win(0, g.L, 0.7, y0, 2 if y0 > 5 else 1, max(3, int(round(g.L / 3.2))), SIXSIX | dict(storey=2.9, h=1.6), **wall)
        hip(p.b, rect(*q), y0, y1 - y0, 0.7, **boards_(*tone))
        g = p.faces(q)[0]
        g.blocks([(3.0, g.L - 3.0, 2.8, 3.05)], 2.2, faces="flrtb", **paint(206, 204, 196))
        g.blocks([(s - 0.1, s + 0.1, -0.5, 2.8) for s in np.linspace(3.2, g.L - 3.2, 4)], 2.1, 1.9, faces="flr", **paint(206, 204, 196))
        p.clear(rect(*q))
    # Iron gazebo at the edge of the bluff.
    x, y = p.local(-1404.3, -2362.7)
    g0 = p.low(x, y)
    iron = paint(40, 40, 42)
    for k in range(8):
        a = k * np.pi / 4
        p.b.beam((x + 2.6 * np.cos(a), g0 - 0.3, -(y + 2.6 * np.sin(a))), (x + 2.6 * np.cos(a), g0 + 2.7, -(y + 2.6 * np.sin(a))), 0.14, 0.14, up=(1, 0, 0), **iron)
    roof_ = dict(color=(92, 82, 74), mat=WOOD)
    p.b.lathe([(3.3, 2.7), (1.3, 3.4)], (x, g0, -y), 8, **roof_)
    p.b.lathe([(1.3, 3.4), (1.3, 3.6), (1.6, 3.6), (0.0, 4.4)], (x, g0, -y), 8, **roof_)
    p.b.lathe([(0.0, 2.68), (3.3, 2.68)], (x, g0, -y), 8, **iron)
    for k in range(8):
        a, c = k * np.pi / 4, (k + 1) * np.pi / 4
        if k == 0:
            continue
        railing(p.d, [(x + 2.6 * np.cos(a), y + 2.6 * np.sin(a), g0), (x + 2.6 * np.cos(c), y + 2.6 * np.sin(c), g0)], 0.95, 1.2, "bars", (40, 40, 42), PAINT, 0.16, 0.014)
    # Pale shed along the edge; its height is not measured.
    a = p.local(-1409.1, -2383.2)
    q = (a[0] - 6.0, a[1] - 14.5, a[0] + 5.6, a[1] + 14.5)
    low = min(p.low(*c) for c in rect(*q))
    for g in p.faces(q):
        g.wall(0, g.L, low - 1.0, low + 3.4, **dict(color=(150, 152, 150), mat=CORRUGATED))
    p.b.flat([up((q[0] - 0.4, q[1] - 0.4), low + 3.4), up((q[2] + 0.4, q[1] - 0.4), low + 4.4), up((q[2] + 0.4, q[3] + 0.4), low + 4.4), up((q[0] - 0.4, q[3] + 0.4), low + 3.4)], [(0, 1, 2, 3)], color=(150, 160, 166), mat=CORRUGATED)
    p.clear(rect(*q))
    p.clear(rect(e - 12.5, n - 7.5, e + 22.5, n + 6.0))
    p.place((-9.0, -9.6, 7.0, 9.6), 10.6, basis="measured")


def boards_(r, g, b):
    return dict(color=(r, g, b), mat=WOOD)


# The motel -------------------------------------------------------------------------------------------------------------
@landmark("super8", "south")
def super8(p):
    """Motel on five open galleries, a stair across its west end, green metal roof, a cream tower over the lifts."""
    white, wall = paint(196, 196, 194), paint(126, 132, 152)
    green, sheet = dict(color=(84, 108, 104), mat=CORRUGATED), dict(color=(140, 150, 148), mat=CORRUGATED)
    u0, u1, v0, v1, st, n = -27.2, 25.9, -9.6, 9.1, 2.85, 5
    in0, in1, back, eave = -25.0, 24.2, 1.75, 14.2
    room = dict(w=1.55, h=1.25, lift=0.2, recess=0.05, mull=(0.78, 0), bar=0.06, frame=(176, 178, 180), use=HOTEL, blinds=0.7)
    for q0, q1, south in (((in0, v0), (in1, v0), True), ((in1, v1), (in0, v1), False)):
        f = p.face(q0, q1)
        L = f.L
        k0 = -1 if south else 0
        f.win(0, L, 0, n * st - 0.25, n, 14, room, out=-back, **wall)
        f.wall(0, L, n * st - 0.25, eave, -back, **wall)
        f.wall(0, L, -6.5 if south else -1.5, 0, -back, **wall)
        w = L / 14
        doors = [(w * (i + 0.5) + (0.85 if i % 2 else -1.8), st * k) for k in range(k0, n) for i in range(14) if k >= 0 or 4 < i < 11]
        f.blocks([(s, s + 0.95, y + 0.03, y + 2.1) for s, y in doors], 0.03 - back, faces="f", fine=True, **paint(74, 82, 100))
        # Slabs with a deep white edge, two thin rails above them, a lamp by every second door.
        f.blocks([(0, L, st * k - 0.42, st * k + 0.02) for k in range(0 if south else 1, n)], 0.0, -back, faces="ft", **white)
        f.blocks([(0, L, st * k - 0.42, st * k - 0.4) for k in range(0 if south else 1, n)], 0.0, -back, faces="b", light=0.0008, prog=WARM, **white)
        f.blocks([(0, L, st * k + h, st * k + h + 0.045) for k in range(0 if south else 1, n) for h in (0.55, 1.02)], -0.03, -0.08, faces="ftb", fine=True, **white)
        f.blocks([(s - 0.02, s + 0.02, st * k, st * k + 1.02) for k in range(0 if south else 1, n) for s in np.arange(w / 2, L, w)], -0.03, faces="f", fine=True, **white)
        f.blocks([(s - 0.12, s + 0.12, y + 2.2, y + 2.36) for s, y in doors[::2]], 0.1 - back, 0.02 - back, faces="fb", fine=True, color=(255, 226, 180), mat=LAMP, light=2.2, prog=WITH_LAMPS)
        for u in (-15.0, -0.3, 15.2):
            s = u - in0 if south else in1 - u
            f.blocks([(s - 0.5, s + 0.5, -6.5 if south else -1.5, eave)], 0.12, -0.5, faces="flr", **white)
        f.blocks([(0, L, eave - 0.32, eave + 0.02)], 0.3, -back, faces="flrb", color=(168, 160, 146), mat=PAINT)
    # Ends: the rooms stop short, white posts carry the roof, one long flight a storey runs across the west end.
    for a, c in (((in0, v1 - back), (in0, v0 + back)), ((in1, v0 + back), (in1, v1 - back))):
        f = p.face(a, c)
        f.wall(0, f.L, -6.5, eave, 0.0, **wall)
    for u in (u0 + 0.35, u1 - 0.35):
        for v in (v0 + 0.35, v1 - 0.35):
            y = min(p.low(u, v), 0) - 0.5
            p.b.box(up((u, v), (y + eave) / 2), (0.7, eave - y, 0.7), skip=("-y", "+y"), **white)
    for k in range(-1, n):
        for u in (u0 + 0.2, in0 - 0.25):
            p.b.beam(up((u, v1 - 1.4), st * (k + 1)), up((u, v0 + 1.4), st * k), 0.16, 0.42, **white)
            p.d.beam(up((u, v1 - 1.4), st * (k + 1) + 0.95), up((u, v0 + 1.4), st * k + 0.95), 0.05, 0.05, **white)
        for t in np.linspace(0.02, 0.98, 17):
            p.d.box(up(((u0 + in0) / 2, v1 - 1.4 + (v0 - v1 + 2.8) * t), st * (k + 1 - t) + 0.1), (in0 - u0 - 0.5, 0.05, 0.34), color=(120, 120, 122), mat=CONCRETE)
        for v in (v0 + 0.7, v1 - 0.7):
            p.b.box(up(((u0 + in0) / 2, v), st * (k + 1) - 0.1), (in0 - u0, 0.24, 1.4), **white)
    f = p.face((in1, v0), (in1, v1))
    f.blocks([(0, f.L, st * k - 0.42, st * k + 0.02) for k in range(1, n)], u1 - in1, 0.0, faces="flrtb", **white)
    # Roof of ribbed metal, patched with pale sheets on the south slope, and flat strips over the ends.
    gable(p.b, -25.2, v0, 24.0, v1, eave, 17.0, "u", lip=0.35, over=0.1, wall=paint(150, 150, 148), thick=0.18, **green)
    quads(p.b, np.array([[up((-22.0, v0 + 0.1), 14.34), up((-3.4, v0 + 0.1), 14.34), up((-3.4, -0.7), 16.93), up((-22.0, -0.7), 16.93)]]), **sheet)
    for a, c in ((u0, -25.2), (24.0, u1)):
        house(p.b, rect(a, v0, c, v1), eave - 0.4, 14.5, paint(150, 146, 136), green["color"], 0.02)
    cream = paint(200, 192, 170)
    q = rect(-3.3, -8.2, 9.0, 3.8)
    walls(p.b, q, 14.4, 18.9, **cream)
    hip(p.b, q, 18.9, 1.8, 0.35, color=(84, 96, 104), mat=METAL)
    p.d.box(up((3.6, -4.4), 20.0), (1.9, 0.6, 0.9), skip=("-y",), color=(176, 178, 178), mat=METAL)
    p.d.box(up((-1.0, 0.2), 19.8), (0.3, 1.2, 0.3), skip=("-y",), color=(176, 178, 178), mat=METAL)
    # White walls round the pool terrace; pool and lawn are in the ground picture.
    for pts, y in ((((-10.6, v0 + 1.8), (-10.6, -21.5), (13.85, -29.55)), -0.95), (((14.0, -29.7), (14.0, v0 + 1.8)), 0.9)):
        g = shapely.LineString(pts).buffer(0.15, cap_style="flat", join_style="mitre")
        walls(p.b, g, -7.0, y, **white)
        lid(p.b, g, y, **white)
    p.place((u0, v0, u1, v1), 20.7, basis="measured")
