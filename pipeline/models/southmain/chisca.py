"""The Chisca, its motor lodge of 1961, and the 266 Lofts opposite."""
from mesh_format import CORRUGATED, TURF
from southmain.kit import *  # noqa: F403
from southmain.site import landmark

CREAM = stone(196, 180, 156)
SASH = (206, 202, 190)
BLACK_ = paint(30, 32, 35)
PITCH = 3.28  # storey height, read off the street photographs against the surveyed cornice


def pairs(f, y0, rows, wall, bay=5.15, s0=0.0, s1=None, corner=1.2, tiny=True):
    """The rhythm of the old hotel: a pair of tall sash, a tiny bathroom window, a pair, and so on."""
    s1 = f.L if s1 is None else s1
    n = max(1, int(round((s1 - s0 - 2 * corner) / bay)))
    w = (s1 - s0 - 2 * corner) / n
    columns(f, [s0 + corner + w * (k + 0.5) for k in range(n)], y0, rows, wall, s0, s1)
    if tiny:
        small = [(s0 + corner + w * k - 0.3, s0 + corner + w * k + 0.3, y0 + PITCH * j + 1.35, y0 + PITCH * j + 2.35) for j in range(rows) for k in range(1, n)]
        for q in small:
            glass(f, *q, 0.008, 1, 2, SASH, (90, 98, 104), use=FLATS, blinds=0.6)
        f.blocks([(a - 0.05, b + 0.05, c - 0.1, c) for a, b, c, _ in small], 0.07, faces="flrtb", fine=True, **CREAM)


def columns(f, at, y0, rows, wall, s0=0.0, s1=None, w=2.05):
    """Columns of paired sash with stone sills at the given places, plain brick between them."""
    s1 = f.L if s1 is None else s1
    pattern = dict(w=w, h=2.1, recess=0.2, mull=(w / 2, 1.05), bar=0.09, frame=SASH, use=FLATS, blinds=0.45)
    x = s0
    for c in sorted(at):
        f.wall(x, c - w / 2 - 0.2, y0, y0 + rows * PITCH, 0.0, **wall)
        f.win(c - w / 2 - 0.2, c + w / 2 + 0.2, y0, y0 + rows * PITCH, rows, 1, pattern, **wall)
        x = c + w / 2 + 0.2
    f.wall(x, s1, y0, y0 + rows * PITCH, 0.0, **wall)
    f.blocks([(c - w / 2 - 0.08, c + w / 2 + 0.08, y0 + PITCH * j + 0.44, y0 + PITCH * j + 0.6) for j in range(rows) for c in at], 0.09, faces="flrtb", fine=True, **CREAM)


def painted_sign(f, s, y0, y1, words=None):
    """White letters one under the other, painted on the brick."""
    words = words or "HOTEL CHISCA"
    step = (y1 - y0 - 0.5) / len(words)
    for k, ch in enumerate(words):
        if ch != " ":
            f.text(ch, s, y1 - 0.25 - step * (k + 1) + 0.16, step * 0.78, 0.02, "alfa-slab-one", wide=1.15 if ch != "I" else 0.6, color=(222, 216, 202), mat=PAINT, depth=0.0, curve=3)


@landmark("chisca", "beale")
def chisca(p):
    """Hotel of 1913, flats since 2016. u from Main Street eastwards, v north towards Dr. Martin Luther King Jr. Avenue."""
    wall = brick(124, 66, 50)
    U0, U1, N, y0, rows = -27.4, 27.4, 35.2, 9.55, 6
    y1 = y0 + rows * PITCH
    top, high = 31.9, 32.95
    main, mlk, east = p.face((U0, N), (U0, -11.8)), p.face((U1, N), (U0, N)), p.face((U1, -11.8), (U1, N))
    west_end, east_end = p.face((U0, -11.8), (-12.4, -11.8)), p.face((13.3, -11.8), (U1, -11.8))
    court = [p.face((-12.4, -11.8), (-12.4, 21.2)), p.face((-12.4, 21.2), (13.3, 21.2)), p.face((13.3, 21.2), (13.3, -11.8))]
    # Main Street: five pairs of sash either side of the middle, the outermost column bricked up long ago.
    cols = sorted(main.L / 2 + i * d for d in (1.7, 4.0, 8.2, 13.6, 17.9) for i in (-1, 1))
    columns(main, cols, y0, rows, wall)
    far = [mlk.L * (k + 0.5) / 11 for k in range(11)]
    columns(mlk, far, y0, rows, wall)
    columns(west_end, [8.85], y0, rows, wall, 0.0, 10.6, 1.1)
    columns(west_end, [12.5], y0, rows, wall, 10.6, west_end.L, 1.3)
    pairs(east, y0 - 2 * PITCH, rows + 2, wall)
    pairs(east_end, y0 - 2 * PITCH, rows + 2, wall, 4.6, 0.0, east_end.L - 2.4, 0.6)
    east_end.wall(east_end.L - 2.4, east_end.L, y0 - 2 * PITCH, y1, 0.0, **wall)
    for f in court:
        pairs(f, y0, rows, wall)
        f.wall(0, f.L, 6.2, y0, 0.0, **wall)
    old = brick(150, 92, 78)
    for f, at, w in ((main, (main.L / 2 - 21.0, main.L / 2 + 21.0), 1.5), (west_end, (3.1,), 1.6), (west_end, (6.7,), 0.8)):
        painted(f, [(box(s - w / 2, y0 + PITCH * j + 0.6, s + w / 2, y0 + PITCH * j + 2.7), old) for s in at for j in range(rows)], 0.006)
    for f in (main, mlk, west_end):
        f.wall(0, f.L, y1, top - 0.3, 0.0, **wall)
        # Attic storey between two cream bands, framed panels, the great cornice, brick parapet.
        f.blocks([(0, f.L, y1 - PITCH + 0.12, y1 - PITCH + 0.5), (0, f.L, y1 - 0.42, y1 - 0.25)], 0.12, faces="flrtb", **CREAM)
        f.run([(0.0, 0.0), (0.22, 0.08), (0.28, 0.4), (0.62, 0.62), (0.7, 0.9), (0.95, 1.12), (1.0, 1.36), (0.0, 1.5)], y1 - 0.25, s0=0, s1=f.L, **CREAM)
        f.studs(f.row(0.5), 0.24, y1 - 0.15, y1 + 0.2, 0.5, 0.1, faces="flrb", **CREAM)
        mids = {"main": cols, "mlk": far, "end": [3.1, 6.7, 8.85, 12.5]}["main" if f is main else "mlk" if f is mlk else "end"]
        edges = [0.35, *[(a + b) / 2 for a, b in zip(mids, mids[1:])], f.L - 0.35]
        f.blocks([(s - 0.09, s + 0.09, y1 - PITCH + 0.5, y1 - 0.42) for s in edges], 0.09, faces="flr", **CREAM)
        f.blocks([(0, f.L, top - 0.4, top - 0.01)], 0.1, -0.3, faces="flrtb", **CREAM)
    for f, parts in ((east, ((0, 38.8, high), (38.8, east.L, top))), (east_end, ((0, east_end.L, high),)), (court[0], ((0, court[0].L, top),)), (court[1], ((0, court[1].L, top),)), (court[2], ((0, court[2].L, high),))):
        # The east wing stands a metre higher than the rest.
        for a, b, y in parts:
            f.wall(a, b, y1, y, 0.0, **wall)
            f.blocks([(a, b, y - 0.16, y - 0.01)] + ([(a, b, y1 - PITCH + 0.12, y1 - PITCH + 0.4), (a, b, y1 + 0.1, y1 + 0.35)] if f is east_end else []), 0.06, -0.3, faces="flrtb", **CREAM)
    base(p, main, mlk, east, (west_end, east_end), wall, cols, far)
    tar = (182, 176, 164)
    roof(p.b, [(U0, -11.8), (-12.4, -11.8), (-12.4, 21.2), (13.3, 21.2), (13.3, 27.0), (U1, 27.0), (U1, N), (U0, N)], top - 0.45, top, 0.3, tar, wall, CREAM)
    roof(p.b, rect(13.3, -11.8, U1, 27.0), high - 0.35, high, 0.3, tar, wall, CREAM)
    for a, c in (((U1, 27.0), (13.3, 27.0)), ((13.3, 27.0), (13.3, 21.2))):
        f = p.face(a, c)
        f.wall(0, f.L, top - 0.5, high, 0.0, **wall)
    # Glazed storey on the north block, lift houses, the painted name towards the court.
    g = rect(-26.6, 21.7, 5.2, 34.7)
    for i, f in enumerate(p.faces(g)):
        f.win(0, f.L, top - 0.45, 34.0, 1, int(f.L / 1.55), dict(w=1.45, h=2.7, recess=0.0, bar=0.06, mull=(0, 0.72), frame=(196, 196, 190), use=FLATS, blinds=0.3), **paint(196, 194, 188))
        f.blocks([(0, f.L, 34.0, 34.6)], 0.5, 0.0, faces="flrtb", **paint(176, 174, 168))
    lid(p.b, g, 34.6, color=(170, 164, 152), mat=MATTE)
    lift = rect(-4.8, 21.18, 5.0, 29.0)
    house(p.b, lift, top - 0.5, 39.95, wall, (150, 142, 130), 0.3, coping=CREAM)
    for f in p.faces(lift):
        f.run([(0.0, 0.0), (0.12, 0.06), (0.16, 0.3), (0.42, 0.48), (0.46, 0.75), (0.0, 0.85)], 39.1, s0=0, s1=f.L, **CREAM)
    f = p.faces(lift)[0]
    f.blocks([(0.0, f.L, 36.55, 36.7)], 0.04, faces="ftb", **CREAM)
    f.text("HOTEL", 2.9, 36.95, 1.35, 0.03, "league-gothic", spacing=0.08, wide=4.6, color=(214, 206, 192), mat=PAINT, depth=0.0, curve=3)
    f.text("CHISCA", 4.85, 34.0, 2.2, 0.03, "league-gothic", spacing=0.08, wide=8.8, color=(214, 206, 192), mat=PAINT, depth=0.0, curve=3)
    glass(f, 5.9, 6.8, 36.95, 38.45, 0.01, 1, 2, SASH, NIGHT, use=OFFICE, level=0.017)
    house(p.b, rect(13.32, 1.4, 19.5, 11.2), high - 0.4, 38.6, wall, (150, 142, 130), 0.3, coping=CREAM)
    house(p.b, rect(19.0, 16.4, 21.8, 21.6), high - 0.4, 35.2, paint(150, 148, 140), (150, 142, 130), 0.1)
    house(p.b, rect(-20.8, -10.0, -19.0, -3.4), top - 0.5, 34.1, paint(150, 148, 140), (150, 142, 130), 0.1)
    house(p.b, rect(-22.6, 8.8, -19.2, 11.0), top - 0.5, 33.6, paint(150, 148, 140), (150, 142, 130), 0.1)
    roof_sign(p)
    # A small condenser for nearly every flat, in the double rows the aerial shows.
    rng = np.random.default_rng(272)
    for u, v0, v1, y in ((-23.6, -10, 19, top), (-16.6, -10, 19, top), (17.0, -9, 0, high), (22.8, -9, 25, high), (24.6, -9, 25, high), (10.6, 23, 34, top), (17.5, 28, 34, top), (23.5, 28, 34, top)):
        for v in np.arange(v0, v1, 1.55):
            if rng.random() < 0.82:
                p.d.box(up((u, v), y + 0.05), (0.85, 0.9, 0.85), skip=("-y",), color=(140, 140, 136), mat=METAL)
    court_yard(p, wall)
    painted_sign(west_end, 1.3, 13.2, 26.0, None)
    painted_sign(east_end, east_end.L - 1.3, 13.2, 26.0, None)
    # A thin white frame on the corner pier towards Main Street, all that is left of an older sign.
    s, line = main.L - 2.5, 0.07
    painted(main, [(box(s - 1.15, 10.0, s + 1.15, 25.8).difference(box(s - 1.15 + line, 10.0 + line, s + 1.15 - line, 25.8 - line)), paint(196, 186, 168))], 0.012)
    p.place([(U0, -35.3), (U1, -35.3), (U1, N), (U0, N)], 34.6, basis="measured")


def base(p, main, mlk, east, ends, wall, cols, far):
    """Ground floor and mezzanine of cream stone and brick panels under two cornices, a marquee over the pavement of Main Street."""
    shop = dict(use=SHOP, level=0.020, blinds=0.05)
    for f, at in ((main, cols), (mlk, far)):
        n = max(2, int(round(f.L / 5.2)))
        w = f.L / n
        holes = [(w * k + (0.75 if k == 0 else 0.42), w * (k + 1) - (0.75 if k == n - 1 else 0.42), -3, 4.85) for k in range(n)]
        opened(f, holes, -2.0, 5.4, 0.4, **CREAM)
        for a, b, _, d in holes:
            y = f.lowest(a, b)
            glass(f, a, b, y + 0.35, 3.7, -0.38, 3, 1, BLACK_["color"], NIGHT, bar=0.07, **shop)
            glass(f, a, b, 3.85, d, -0.38, 6, 1, BLACK_["color"], NIGHT, bar=0.06, **shop)
            f.blocks([(a, b, 3.7, 3.85)], -0.3, faces="ftb", **BLACK_)
            f.wall(a, b, y - 0.6, y + 0.35, -0.34, **BLACK_)
        f.blocks([(w * k - 0.42 if k else 0, min(f.L, w * k + 0.42) if k else 0.75, -2.0, 4.95) for k in range(n)] + [(f.L - 0.75, f.L, -2.0, 4.95)], 0.12, faces="flr", **CREAM)
        f.run([(0, 0), (0.12, 0.04), (0.16, 0.34), (0.46, 0.55), (0.52, 0.84), (0, 0.95)], 5.35, **CREAM)
        f.studs(f.row(0.42), 0.18, 5.45, 5.7, 0.34, faces="flrb", **CREAM)
        # Mezzanine: the same columns of windows, brick panels in cream frames between them.
        x = 0.0
        for c in at:
            f.wall(x, c - 1.25, 6.25, 8.5, 0.0, **CREAM)
            f.win(c - 1.25, c + 1.25, 6.25, 8.5, 1, 1, dict(w=1.95, h=1.85, recess=0.22, mull=(0.975, 0.92), bar=0.09, frame=SASH, use=OFFICE, blinds=0.4), **CREAM)
            if c - 1.25 - x > 1.0:
                painted(f, [(box(x + 0.32, 6.6, c - 1.57, 8.15), wall)], 0.02)
            x = c + 1.25
        f.wall(x, f.L, 6.25, 8.5, 0.0, **CREAM)
        painted(f, [(box(x + 0.32, 6.6, f.L - 0.4, 8.15), wall)], 0.02)
        f.run([(0, 0), (0.12, 0.05), (0.16, 0.32), (0.5, 0.56), (0.56, 0.86), (0, 1.0)], 8.45, **CREAM)
        f.studs(f.row(0.42), 0.18, 8.56, 8.8, 0.36, faces="flrb", **CREAM)
        f.studs(sorted({(a + b) / 2 for a, b in zip([0.4, *at], [*at, f.L - 0.4])}), 0.4, 8.0, 8.75, 0.34, faces="flrb", fine=False, **CREAM)
    f = ends[0]
    # Side towards the annex: one shop window, repaired brick, the cornices end after a short return.
    opened(f, [(1.3, 5.2, -3, 4.85)], -2.0, 5.4, 0.3, **brick(150, 112, 84))
    glass(f, 1.3, 5.2, f.lowest(1, 5) + 0.2, 4.85, -0.28, 3, 2, BLACK_["color"], NIGHT, bar=0.07, **shop)
    f.wall(1.3, 5.2, -2.0, f.lowest(1, 5) + 0.2, -0.28, **BLACK_)
    f.wall(0, f.L, 5.4, 9.55, 0.0, **brick(132, 74, 58))
    f.blocks([(0, 0.7, -2.0, 6.3), (0, 0.55, 8.45, 9.45)], 0.12, faces="frt", **CREAM)
    f.blocks([(0, 7.6, 12.05, 12.45), (10.2, f.L, 12.05, 12.45)], 0.03, faces="flrtb", **CREAM)
    # Marquee with striped edges.
    a, b, o = main.L / 2 - 5.2, main.L / 2 + 5.2, 2.7
    main.blocks([(a, b, 3.75, 4.95)], o, 0.0, faces="flrtb", **BLACK_)
    g = main.sub(a, b, o)
    ends_ = [p.face(main.plan(a, 0.0), main.plan(a, o)), p.face(main.plan(b, o), main.plan(b, 0.0))]
    white = dict(color=(232, 230, 222), mat=PAINT, light=0.09, prog=WITH_POWER)
    for q in (g, *ends_):
        q.blocks([(0.0, q.L, 3.98, 4.72)], 0.02, faces="f", **white)
        q.blocks([(0.0, q.L, y, y + 0.05) for y in (3.84, 4.8)], 0.02, faces="f", **white)
    g.text("THE CHISCA", g.L / 2, 4.1, 0.5, 0.05, "league-gothic", spacing=0.16, color=(168, 34, 30), mat=PAINT, light=0.05, prog=WITH_POWER, depth=0.03, curve=2)
    for q in ends_:
        q.text("CHISCA", q.L / 2, 4.13, 0.44, 0.05, "league-gothic", spacing=0.1, wide=1.9, color=(168, 34, 30), mat=PAINT, light=0.05, prog=WITH_POWER, depth=0.0, curve=2)
    for s in np.linspace(a + 0.8, b - 0.8, 6):
        p.d.box(main.at(s, 3.73, 1.35), (0.3, 0.04, 0.3), color=(255, 232, 200), mat=LAMP, light=3.0, prog=WITH_LAMPS)
    for f in (east, ends[1]):
        f.wall(0, f.L, -2.0, 9.55 - 2 * PITCH, 0.0, **wall)
        n = int(f.L / 4.0)
        f.blocks([(f.L * (k + 0.5) / n - 0.7, f.L * (k + 0.5) / n + 0.7, 0.2, 2.2) for k in range(n)], 0.02, faces="f", color=(52, 62, 70), mat=GLASS)


def roof_sign(p):
    """THE CHISCA on its lattice, 40 to 50 metres over Main Street, read from the north and from the south."""
    a, c = np.array(p.local(403.7, -710.0)), np.array(p.local(413.9, -715.8))
    steel = paint(34, 36, 38)
    t = (c - a) / np.hypot(*(c - a))
    m, n = (a + c) / 2, np.array([-t[1], t[0]])
    P = lambda s, h, w: up(m + t * s + n * w, h)
    y0, y1, y2, y3, y4 = 39.9, 41.6, 43.0, 46.6, 49.6
    wide = {y0: 4.4, y1: 4.7, y2: 6.0, y3: 6.0, y4: 3.4}
    for w in (-0.9, 0.9):
        for y in (y1, y2, y3):
            p.b.beam(P(-wide[y], y, w), P(wide[y], y, w), 0.16, 0.16, **steel)
        p.b.beam(P(-4.4, 47.9, w), P(4.4, 47.9, w), 0.12, 0.12, **steel)
        p.b.beam(P(-2.6, y4, w), P(1.8, y4, w), 0.12, 0.12, **steel)
        for s in (-4.4, -1.5, 1.5, 4.4):
            p.b.beam(P(s, y0, w * 1.6), P(s, 47.9 if abs(s) > 2 else y4, w), 0.15, 0.15, **steel)
        for s in (-6.0, 6.0):
            p.b.beam(P(s, y2, w), P(s, y3, w), 0.12, 0.12, **steel)
        for (s0, h0), (s1, h1) in (((-4.4, y0), (-1.5, y1)), ((4.4, y0), (1.5, y1)), ((-1.5, y0), (1.5, y1)), ((1.5, y0), (-1.5, y1)), ((-6.0, y2), (-4.4, y3)), ((6.0, y2), (4.4, y3)), ((-6.0, y2), (-4.4, y1)), ((6.0, y2), (4.4, y1)), ((-4.4, y3), (-1.5, 47.9)), ((4.4, y3), (1.5, 47.9))):
            p.b.beam(P(s0, h0, w), P(s1, h1, w), 0.09, 0.09, **steel)
        for s in np.arange(-4.4, 4.0, 1.46):
            p.d.beam(P(s, y2, w), P(s + 1.46, y3, w), 0.05, 0.05, **steel)
            p.d.beam(P(s + 1.46, y2, w), P(s, y3, w), 0.05, 0.05, **steel)
    for s in (-6.0, -4.4, -1.5, 1.5, 4.4, 6.0):
        for y in (y2, y3) if abs(s) > 5 else (y1, y2, y3, 47.9):
            p.b.beam(P(s, y, -0.9), P(s, y, 0.9), 0.09, 0.09, **steel)
    white = dict(color=(232, 232, 228), mat=PAINT, light=0.8, prog=WITH_POWER)
    for i in (1, -1):
        q, r = m - t * 6 * i + n * -1.0 * i, m + t * 6 * i + n * -1.0 * i
        g = p.face(q, r)
        g.text("CHISCA", 6.0, 43.1, 3.3, 0.35, "league-gothic", weight=400, wide=9.0, spacing=0.03, depth=0.3, curve=4, **white)
        g.text("The", 3.6, 46.9, 1.5, 0.35, "pacifico", wide=3.0, depth=0.2, curve=4, **white)
        g.text("CHISCA", 6.0, 43.1, 3.3, 0.02, "league-gothic", wide=9.0, spacing=0.03, depth=0.05, curve=4, fine=True, **paint(150, 152, 152))


def court_yard(p, wall):
    """Between the wings: a planted terrace over low rooms, glazed rooms round it, one old roof truss left in the air."""
    pale, dark = paint(204, 202, 194), paint(44, 42, 40)
    tan, board = paint(196, 180, 150), dict(color=(168, 160, 146), mat=CONCRETE)
    cedar, leaf = dict(color=(150, 112, 78), mat=WOOD), dict(color=(64, 78, 42), mat=PLANTING)
    y = 6.85
    low = [(-16.2, -30.7), (-2.4, -30.7), (-2.4, -34.8), (2.8, -34.8), (2.8, -25.1), (13.9, -25.1), (13.9, 21.2), (-12.4, 21.2), (-12.4, -12.4), (-16.2, -12.4)]
    for f in p.faces(low):
        f.wall(0, f.L, -1.5, y, 0.0, **wall)
    lid(p.b, low, y, color=(176, 152, 128), mat=STONE)
    house(p.b, rect(14.6, -24.4, 27.2, -15.6), -1.5, 2.65, wall, (150, 128, 104), 0.2)
    house(p.b, rect(8.4, -30.3, 14.4, -25.9), -1.5, 2.7, wall, (196, 194, 186), 0.2)
    # Glazed rooms along the west wing and the north block, white roof with condensers and two lanterns.
    rooms = [(-12.4, -12.2), (-8.9, -12.2), (-8.9, 10.8), (13.3, 10.8), (13.3, 21.2), (-12.4, 21.2)]
    zinc = dict(color=(156, 160, 162), mat=CORRUGATED)
    for i, f in enumerate(p.faces(rooms)):
        if i in (1, 2):
            n = 5
            f.win(0, f.L, y, 10.1, 1, n, dict(w=f.L / n - 0.9, h=2.55, lift=-0.05, mull=(1.0, 1.9), bar=0.07, recess=0.12, frame=(200, 204, 204), use=FLATS, level=0.018, blinds=0.35), **zinc)
            f.blocks([(f.L * k / n - 0.14, f.L * k / n + 0.14, y, 10.1) for k in range(n + 1)], 0.12, faces="flr", **board)
            f.blocks([(0, f.L, 10.1, 10.55)], 0.55, -0.3, faces="flrtb", **tan)
        else:
            f.wall(0, f.L, y, 10.5, 0.0, **wall)
    lid(p.b, rooms, 10.5, color=(206, 204, 196), mat=MATTE)
    house(p.b, rect(11.6, 3.2, 13.3, 12.6), y, 14.0, wall, (150, 142, 130), 0.2)
    for u0, u1 in ((-5.4, -0.8), (3.0, 9.2)):
        q = rect(u0, 14.3, u1, 18.7)
        walls(p.b, q, 10.5, 11.55, color=(40, 44, 46), mat=GLASS)
        for f in p.faces(q):
            f.blocks([(0, f.L, 11.5, 11.85)], 0.35, -0.2, faces="flrb", **tan)
        lid(p.b, grow(q, 0.35), 11.85, **tan)
    prism(p.b, (-10.5, 14.2), 1.5, 10.5, 11.7, 4, top=0, color=(120, 160, 146), mat=GLASS)
    for k in range(9):
        p.d.box(up((-10.9, -8.6 + 2.2 * k), 10.95), (0.9, 0.95, 0.75), skip=("-y",), color=(190, 188, 180), mat=METAL)
    # Glass lounge between hotel and annex: a brick end, two wide bays to the terrace, a glazed front over Main Street.
    link = [(-16.6, -30.9), (-8.6, -30.9), (-8.6, -29.0), (-2.6, -29.0), (-2.6, -24.0), (-8.6, -24.0), (-8.6, -12.3), (-16.6, -12.3)]
    for i, f in enumerate(p.faces(link)):
        if i == 5:
            f.win(0.3, 7.6, y, 9.6, 1, 2, dict(w=3.3, h=2.65, lift=-0.05, mull=(1.1, 0), bar=0.07, recess=0.1, frame=(190, 190, 184), use=FLATS, level=0.013, blinds=0.0), **pale)
            f.wall(0, 0.3, y, 9.6, 0.0, **pale)
            f.wall(0, 7.6, 9.6, 10.4, 0.0, **pale)
            f.wall(7.6, f.L, y, 10.8, 0.0, **wall)
            for a in (8.6, 10.3):
                glass(f, a, a + 1.0, 7.6, 9.3, 0.02, 2, 2, SASH, NIGHT, use=FLATS, blinds=0.3)
        elif i == 7:
            f.wall(0, f.L, 3.6, 5.6, 0.0, **wall)
            f.win(0, f.L, -0.5, 3.6, 1, 6, dict(w=2.8, h=3.4, mull=(1.4, 1.1), bar=0.08, recess=0.1, frame=(54, 56, 58), use=SHOP, level=0.017, blinds=0.0), **pale)
            f.wall(0, f.L, -2.0, -0.5, 0.0, **wall)
            f.win(0, f.L, 5.9, 9.8, 1, 8, dict(w=2.2, h=3.7, mull=(1.1, 1.25), bar=0.08, recess=0.0, frame=(206, 208, 206), use=FLATS, level=0.013, blinds=0.0), out=0.6, **pale)
            f.blocks([(0, f.L, 5.5, 5.9), (0, f.L, 9.8, 10.4)], 0.75, 0.0, faces="flrtb", **pale)
        else:
            f.wall(0, f.L, y, 10.4, 0.0, **(wall if i == 6 else pale))
    lid(p.b, link, 10.4, color=(186, 186, 182), mat=MATTE)
    railing(p.d, [(*q, 10.4) for q in ((-16.4, -16.8), (-16.4, -30.8), (-8.8, -30.8), (-8.8, -28.8), (-2.8, -28.8), (-2.8, -24.2), (-8.8, -24.2), (-8.8, -16.8))], 1.05, 1.9, "cables", (120, 122, 122))
    # Patio of the restaurant on Main Street: low white wall, dark posts and beams, cedar screens.
    patio = [(-24.9, -33.0), (-16.6, -33.0), (-16.6, -15.6), (-20.6, -15.6), (-20.6, -29.0), (-24.9, -29.0)]
    lid(p.b, grow(patio, 0.1), 4.35, **dark)
    for i, f in enumerate(p.faces(patio)):
        f.blocks([(0, f.L, 4.05, 4.35)], 0.1, -0.15, faces="flrb", **dark)
        if i == 1:
            continue
        n = max(1, int(round(f.L / 2.7)))
        f.blocks([(0, f.L, -1.5, 1.0)], 0.05, -0.2, faces="flrt", **dict(color=(202, 200, 194), mat=BRICK))
        f.blocks([(min(f.L - 0.12, f.L * k / n), min(f.L, f.L * k / n + 0.12), 1.0, 4.05) for k in range(n + 1)], 0.0, -0.12, faces="flr", **dark)
        for k in range(0, n, 2):
            a, b = f.L * k / n + 0.12, f.L * (k + 1) / n
            f.blocks([(a, b, h, h + 0.13) for h in np.arange(1.05, 2.7, 0.17)], -0.02, -0.06, faces="ftb", fine=True, **cedar)
            f.blocks([(a, b, 1.0, 2.75)], -0.07, faces="f", **dark)
    for u, v in ((-18.6, -18.0), (-18.6, -22.0), (-18.6, -26.0), (-18.6, -31.0), (-22.4, -31.0)):
        p.d.box(up((u, v), 3.7), (0.16, 0.22, 0.16), color=(255, 206, 150), mat=LAMP, light=1.6, prog=WITH_LAMPS)
    # Board-marked planters either side of the walk, slender conifers and bamboo in them.
    beds = ((-7.7, 4.0, -1.4, 6.4), (4.8, 4.0, 11.2, 6.4), (-7.7, -2.6, -5.2, 4.0), (8.8, -2.6, 11.2, 4.0), (-7.4, -9.6, -1.4, -7.2), (4.8, -9.6, 13.2, -7.2), (-7.2, -15.0, -1.6, -12.8), (4.8, -15.0, 7.4, -12.8), (-6.4, -21.2, -2.0, -19.0), (5.2, -22.6, 12.6, -20.4))
    rng = np.random.default_rng(1913)
    for k, (u0, v0, u1, v1) in enumerate(beds):
        walls(p.b, rect(u0, v0, u1, v1), y, y + 0.6, **board)
        roof(p.b, rect(u0, v0, u1, v1), y + 0.48, y + 0.6, 0.18, leaf["color"], board, board)
        n = max(2, int((u1 - u0) * (v1 - v0) / 3.2))
        for j in range(n):
            q = (rng.uniform(u0 + 0.5, u1 - 0.5), rng.uniform(v0 + 0.5, v1 - 0.5))
            if k in (0, 1, 2, 3, 4, 5):
                r, t = rng.uniform(0.45, 0.8), rng.uniform(1.3, 2.3)
                cone(p.d, q, [(r * 0.35, y + 0.5), (r * 0.8, y + 0.5 + t * 0.45), (r, y + 0.5 + t * 0.75), (0, y + 0.5 + t)], 6, color=(92 + int(rng.integers(16)), 108, 44), mat=PLANTING)
            else:
                cone(p.d, q, [(0.12, y + 0.5), (0.3, y + 0.9), (0.24, y + 1.7), (0, y + 2.3)], 6, color=(40, 56, 34), mat=PLANTING)
    for a, c in (((-8.8, -11.9), (-5.0, -11.9)), ((9.6, -11.9), (13.8, -11.9)), ((9.6, -15.8), (9.6, -11.9))):
        for q, r in ((a, c), (c, a)):
            f = p.face(q, r)
            f.blocks([(0, f.L, h, h + 0.14) for h in np.arange(y + 0.05, y + 1.75, 0.17)], 0.03, faces="ftb", fine=True, **cedar)
            f.wall(0, f.L, y, y + 1.75, 0.0, color=(86, 66, 50), mat=WOOD)
    for u, v in ((-3.8, -17.0), (8.8, -17.4), (1.6, -22.6), (-3.6, -1.0), (6.4, -1.0)):
        p.d.box(up((u, v), y + 0.72), (0.9, 0.05, 0.9), skip=("-y",), **dark)
        p.d.box(up((u, v), y + 0.36), (0.1, 0.72, 0.1), skip=("-y", "+y"), **dark)
        for du, dv in ((0.75, 0), (-0.75, 0), (0, 0.75), (0, -0.75)):
            p.d.box(up((u + du, v + dv), y + 0.42), (0.42, 0.06, 0.42), skip=("-y",), **cedar)
            p.d.box(up((u + du * 1.25, v + dv * 1.25), y + 0.66), (0.06 if du else 0.42, 0.42, 0.06 if dv else 0.42), skip=("-y",), **cedar)
    railing(p.d, [(*q, y) for q in ((13.8, -12.0), (13.8, -25.0), (2.7, -25.0), (2.7, -34.7))], 1.1, 1.8, "cables", (52, 54, 56))
    railing(p.d, [(*q, y) for q in ((-2.3, -34.7), (-2.3, -31.0))], 1.1, 1.8, "cables", (52, 54, 56))
    # The old truss, 26 metres from wing to wing.
    rust = dict(color=(92, 50, 40), mat=PAINT)
    a, b, lo, hi = -12.4, 13.3, 14.2, 16.45
    P = lambda s, h, w=0.0: up((a + (b - a) * s, -4.1 + w), h)
    n = 8
    for h in (lo, hi):
        for w in (-0.13, 0.13):
            p.b.beam(P(0, h, w), P(1, h, w), 0.09, 0.26, **rust)
    for k in range(n):
        p.b.beam(P(k / n, lo if k % 2 else hi), P((k + 1) / n, hi if k % 2 else lo), 0.16, 0.18, **rust)
        p.b.beam(P(k / n, hi if k % 2 else lo), P((k + 1) / n, lo if k % 2 else hi), 0.1, 0.12, **rust)
    for k in range(n + 1):
        p.b.beam(P(k / n, lo), P(k / n, hi), 0.12, 0.14, **rust)
        for h in (lo, hi):
            p.d.box(P(k / n, h), (0.8, 0.6, 0.32), **rust)
    p.b.box(up((a + 0.2, -4.1), 10.6), (0.35, 7.4, 0.35), skip=("+y",), **rust)


@landmark("chisca_annex", "beale")
def chisca_annex(p):
    """Motor lodge of 1961, flats today: a white slab on round columns, ribbon windows to Main, balconies to Pontotoc Avenue."""
    white = dict(color=(202, 200, 194), mat=BRICK)
    slab, brown = paint(196, 196, 190), dict(color=(96, 66, 48), mat=WOOD)
    u0, u1, v0, v1, h0, top = -27.6, 27.4, -7.1, 12.0, 4.4, 17.5
    ring = rect(u0, v0, u1, v1)
    south, east, north, west = p.faces(ring)
    st = (top - 0.5 - h0) / 4
    # Main Street: four bands of aluminium windows above an open ground floor.
    west.win(1.2, west.L, h0, top - 0.5, 4, 8, dict(w=2.2, h=1.75, lift=0.35, mull=(1.1, 0), bar=0.07, recess=0.03, frame=(186, 190, 192), use=FLATS, blinds=0.45), **paint(168, 174, 176))
    west.blocks([(1.2 + (west.L - 1.2) * k / 8 - 0.05, 1.2 + (west.L - 1.2) * k / 8 + 0.05, h0, top - 0.5) for k in range(9)] + [(1.2, west.L, h0 + st * k - 0.05, h0 + st * k + 0.05) for k in range(5)], 0.12, faces="flrtb", **paint(190, 194, 196))
    for f in (west, south, east, north):
        f.blocks([(0, f.L, top - 0.5, top)], 0.15, -0.3, faces="flrtb", **white)
        f.blocks([(0, f.L, h0 - 0.45, h0)], 0.1, -0.5, faces="flrtb", **slab)
    west.wall(0, 1.2, h0, top - 0.5, 0.0, **white)
    east.win(0, east.L, h0, top - 0.5, 4, 5, dict(w=1.4, h=1.4, recess=0.15, frame=(186, 190, 192), use=FLATS, blinds=0.4), **white)
    # Pontotoc Avenue: deep balconies with brown louvre screens between the white end walls.
    a, b = 7.6, 41.8
    south.hollow(a, b, h0, top - 0.5, 1.7, sides="lr", **slab)
    south.win(a, b, h0, top - 0.5, 4, 9, dict(w=2.9, h=2.35, lift=-0.05, mull=(1.45, 0), bar=0.07, recess=0.03, frame=(176, 180, 180), use=FLATS, blinds=0.4), out=-1.7, **paint(150, 150, 146))
    for k in range(4):
        y = h0 + st * k
        south.blocks([(a, b, y - 0.22, y)], 0.12, -1.7, faces="ftb", **slab)
        railing(p.d, [(*south.plan(s, 0.05), y) for s in (a, b)], 1.0, 1.9, "bars", (206, 208, 206), PAINT)
        south.blocks([(a + (b - a) * j / 9 - 0.06, a + (b - a) * j / 9 + 0.06, y, y + st - 0.22) for j in range(10)], 0.0, -1.6, faces="flr", **slab)
        for j in range(9):
            if (j * 3 + k * 2) % 5 < 2:
                south.blocks([(a + (b - a) * j / 9 + 0.1, a + (b - a) * j / 9 + 1.5, y + 0.02, y + st - 0.3)], -0.05, -0.12, faces="fb", **brown)
    for s0, s1, out in ((0.0, 6.9, 0.0), (6.9, 13.0, 4.2), (42.2, 48.0, 4.6), (48.0, south.L, 0.0)):
        south.blocks([(s0, s1, -2.0, top)], out, -1.0 if out else -0.02, faces="flrt" if out else "f", **white)
        if out:
            x = s0 + 0.9 if s0 < 20 else s1 - 0.9
            south.blocks([(x - 0.7, x + 0.7, 2.6, top - 0.6)], out + 0.02, out, faces="f", color=(96, 94, 88), mat=LATTICE)
    # Court side: open galleries with warm lamps and the stair tower.
    north.hollow(2.0, north.L - 2.0, h0, top - 0.5, 1.6, sides="lr", **white)
    north.wall(2.0, north.L - 2.0, h0, top - 0.5, -1.6, light=0.0006, prog=WITH_LAMPS, **white)
    north.wall(0, 2.0, h0, top - 0.5, 0.0, **white)
    north.wall(north.L - 2.0, north.L, h0, top - 0.5, 0.0, **white)
    doors = [(s, s + 0.95, h0 + st * k, h0 + st * k + 2.1) for k in range(4) for s in np.arange(3.2, north.L - 4, 4.5)]
    north.blocks(doors, -1.57, -1.6, faces="f", **paint(70, 74, 78))
    for k in range(4):
        y = h0 + st * k
        north.blocks([(2.0, north.L - 2.0, y - 0.22, y)], 0.1, -1.6, faces="ftb", **slab)
        railing(p.d, [(*north.plan(s, 0.03), y) for s in (2.0, north.L - 2.0)], 1.0, 1.9, "bars", (206, 208, 206), PAINT)
        north.blocks([(s, s + 0.12, y + 1.7, y + 2.35) for s in np.arange(4.6, north.L - 4, 4.5)], -1.45, -1.58, faces="flrtb", fine=True, color=(255, 214, 160), mat=LAMP, light=3.0, prog=WITH_LAMPS)
    house(p.b, rect(-6.0, 11.2, -1.4, 16.4), -1.5, 21.3, white, (190, 190, 186), 0.2)
    roof(p.b, ring, top - 0.5, top + 0.05, 0.3, (200, 202, 200), white)
    # Below the slab: round columns, a set back glass lobby, parked cars' darkness behind.
    core_ = rect(u0 + 4.6, v0 + 3.2, u1 - 2.0, v1 - 2.4)
    for i, f in enumerate(p.faces(core_)):
        if i in (0, 3):
            f.win(0, f.L if i else 20.0, -0.3, h0 - 0.4, 1, 8 if i == 0 else 5, dict(w=2.3, h=3.9, mull=(1.15, 0.75), bar=0.07, recess=0.0, frame=(170, 174, 176), use=FLATS, level=0.013, blinds=0.05), **paint(160, 164, 166))
            if not i:
                f.wall(20.0, f.L, -2.0, h0 - 0.4, 0.0, **paint(90, 88, 84))
        else:
            f.wall(0, f.L, -2.0, h0 - 0.4, 0.0, **paint(120, 118, 112))
    flatten(p.b, poly(ring), lambda q: np.stack([q[:, 0], np.full(len(q), h0 - 0.45), -q[:, 1]], 1), -UP, True, color=(190, 188, 180), mat=PAINT, light=0.0008, prog=WITH_LAMPS, ao=0.6)
    for u in np.arange(u0 + 0.8, u1, 6.7):
        for v in (v0 + 0.8, v1 - 0.8):
            p.b.tube([up((u, v), -2.0), up((u, v), h0 - 0.45)], 0.3, sides=12, caps=False, **slab)
    walls(p.b, [(u0 - 0.5, v0 - 3.0), (u0 + 20, v0 - 3.0), (u0 + 20, v0 - 2.6), (u0 - 0.1, v0 - 2.6), (u0 - 0.1, v1 - 4), (u0 - 0.5, v1 - 4)], -2.0, 0.75, **white)
    equipment(p.b, ((-24, -5), (24, -5), (24, 10), (-24, 10)), top - 0.5, 8, 0.6)
    p.place(ring, top, basis="measured")


@landmark("lofts_266", "beale")
def lofts_266(p):
    """Two white-roofed bars of flats (2017 and 2019) with a pool court, a ribbed silver tower over the corner entrance."""
    ring = p.outline()
    top, y0, st = 11.5, 1.2, 3.25
    white, slate, blue, base_ = paint(188, 192, 194), dict(color=(72, 86, 98), mat=WOOD), dict(color=(32, 82, 116), mat=WOOD), brick(112, 60, 48)
    capping = paint(206, 206, 202)
    grey = (96, 104, 110)
    for i, f in enumerate(p.faces(ring)):
        L = f.L
        mid = f.plan(L / 2)
        inside = abs(mid[0]) < 34 and -30 < mid[1] < 16
        if L < 1.0:
            f.wall(0, L, -2.5, top, 0.0, **slate)
            continue
        n = max(1, int(round(L / 3.7)))
        w = L / n
        k = 0
        while k < n:
            m = min(n - k, 2)
            a, b = k * w, (k + m) * w
            panel = ((k // 2) + i) % 2 == 0
            look = (white if panel else blue) if inside else (white if panel else slate)
            f.wall(a, b, -2.5, y0, 0.0, **base_)
            low = look if inside else base_
            f.win(a, b, y0, y0 + st, 1, m, dict(w=1.9, h=1.75, mull=(0.95, 0.85), bar=0.08, recess=0.12, frame=(206, 208, 206) if panel else grey, use=FLATS, blinds=0.45), **low)
            f.win(a, b, y0 + st, y0 + 3 * st, 2, m, dict(w=1.9, h=1.75, mull=(0.95, 0.85), bar=0.08, recess=0.12, frame=(206, 208, 206) if panel else grey, use=FLATS, blinds=0.45), **look)
            f.wall(a, b, y0 + 3 * st, top, 0.0, **look)
            if panel:
                f.blocks([(a, b, top - 0.3, top + 0.12)], 0.55, -0.2, faces="flrtb", **capping)
                f.blocks([(a, a + 0.12, y0 + st, top - 0.3), (b - 0.12, b, y0 + st, top - 0.3), ((a + b) / 2 - 0.06, (a + b) / 2 + 0.06, y0 + st, top - 0.3), (a, b, y0 + 2 * st - 0.08, y0 + 2 * st + 0.08), (a, b, y0 + st - 0.1, y0 + st + 0.1)], 0.08, faces="flrtb", fine=True, **paint(150, 158, 164))
            else:
                f.blocks([(a, b, top - 0.12, top)], 0.1, -0.2, faces="flrtb", **slate)
            k += m
    lid(p.b, ring, top - 0.35, color=(206, 208, 204), mat=MATTE)
    rng = np.random.default_rng(9)
    for v in (10.5, 41.0, -4.0, -24.0):
        for u in np.arange(-30, 30, 5.2):
            if shapely.Polygon(ring).buffer(-1.5).contains(shapely.Point(u, v)):
                p.d.box(up((u, v + rng.uniform(-0.4, 0.4)), top + 0.1), (1.9, 0.9, 0.9), skip=("-y",), color=(112, 110, 106), mat=METAL)
    # Pool court in the gap between the bars: deep water in the middle, a shallow ledge at each end, planters under the north bar.
    court = rect(-16.5, -0.2, 15.5, 14.1)
    house(p.b, court, -0.6, 0.5, dict(color=(168, 166, 158), mat=CONCRETE), (178, 166, 146), 0.0)
    pool = rect(-11.0, 4.3, 7.0, 8.6)
    p.b.prism(poly(grow(pool, 0.35)).difference(poly(pool)), 0.5, 0.56, color=(206, 204, 196), mat=STONE)
    for a, b, tint in ((-11.0, -5.2, (176, 214, 208)), (-5.2, 0.6, (84, 190, 196)), (0.6, 7.0, (176, 214, 208))):
        lid(p.b, rect(a, 4.3, b, 8.6), 0.53, color=tint, mat=POOL, light=0.0035, prog=WITH_POWER)
    for a, b in ((-9.6, -5.6), (-4.0, 0.0), (1.6, 5.4), (8.0, 10.6)):
        p.b.box(up(((a + b) / 2, 12.9), 0.85), (b - a, 0.7, 0.9), skip=("-y",), color=(186, 184, 176), mat=CONCRETE)
        p.d.box(up(((a + b) / 2, 12.9), 1.35), (b - a - 0.2, 0.3, 0.7), skip=("-y",), color=(70, 96, 46), mat=PLANTING)
    for u in np.arange(-13.0, 10.0, 2.3):
        p.d.box(up((u, 10.9), 0.78), (0.65, 0.08, 1.9), skip=("-y",), color=(212, 210, 202), mat=PAINT)
        p.d.box(up((u, 11.0), 0.62), (0.5, 0.24, 1.6), skip=("-y", "+y"), color=(120, 116, 108), mat=METAL)
    # Corner tower: silver ribs, blue boards with white letters, dark canopy, steps.
    t = (-38.7, 38.0, -30.0, 46.4)
    silver = dict(color=(168, 172, 176), mat=CORRUGATED)
    T = 13.6
    faces = p.faces(t)
    for i, f in enumerate(faces):
        if i in (2, 3):
            holes = [(s, s + 1.35, y, y + 1.9) for y in (4.9, 8.6) for s in ((1.0, 5.6) if i == 2 else (1.2, 3.0, 5.4))][: 5 if i == 3 else 4]
            opened(f, [*holes, (1.4, f.L - 0.4, -3, 3.3)], -2.0, T, 0.2, out=0.05, **silver)
            for q in holes:
                glass(f, *q, -0.13, 1, 2, grey, NIGHT, use=FLATS, blinds=0.35, bar=0.08)
            f.hollow(1.4, f.L - 0.4, -1.0, 3.3, 2.0, sides="lrt", **BLACK_)
            glass(f, 1.4, f.L - 0.4, 0.4, 3.3, -1.9, 5, 2, BLACK_["color"], NIGHT, bar=0.07, use=SHOP, level=0.023, blinds=0.0)
        else:
            f.wall(0, f.L, -2.0, T, 0.05, **silver)
        f.blocks([(0, f.L, T - 0.15, T + 0.1)], 0.12, -0.2, faces="flrtb", **paint(150, 154, 158))
    lid(p.b, rect(*t), T - 0.3, color=(196, 198, 196), mat=MATTE)
    e = rect(t[0] - 1.7, t[1] + 1.0, t[2] - 0.2, t[3] + 1.7)
    house(p.b, e, 3.7, 4.2, BLACK_, (60, 62, 64), 0.05)
    flatten(p.b, poly(e), lambda q: np.stack([q[:, 0], np.full(len(q), 3.7), -q[:, 1]], 1), -UP, True, color=(150, 146, 138), mat=PAINT, light=0.0008, prog=WITH_LAMPS, ao=0.6)
    for q in ((t[0] - 1.2, t[3] + 1.2), (t[0] - 1.2, t[1] + 1.6), (t[2] - 0.8, t[3] + 1.2)):
        p.b.box(up(q, 1.2), (0.5, 5.2, 0.5), skip=("-y", "+y"), **BLACK_)
    g = shapely.Polygon(rect(t[0], t[1] + 1.0, t[2], t[3]))
    for k in range(5):
        r = np.array(g.buffer(1.8 + 0.34 * k, join_style="mitre").exterior.coords)[:-1]
        walls(p.b, r, -2.0, 0.35 - 0.16 * k, color=(164, 160, 150), mat=CONCRETE)
        lid(p.b, r, 0.35 - 0.16 * k, color=(164, 160, 150), mat=CONCRETE)
    board, letter = paint(30, 104, 166), dict(color=(240, 240, 238), mat=PAINT, depth=0.03, curve=4, light=0.05, prog=WITH_POWER)
    for f, s, words, plate in ((faces[2], 6.6, "MEM", False), (faces[3], 2.4, "266", True)):
        for k, ch in enumerate(words):
            y = 11.3 - 1.75 * k
            f.blocks([(s - 0.8, s + 0.8, y, y + 1.62)], 0.3, 0.05, faces="flrtb", light=0.012, prog=WITH_POWER, **board)
            f.text(ch, s, y + 0.24, 1.15, 0.32, "barlow", weight=700, **letter)
        if plate:
            f.blocks([(s - 0.8, s + 0.8, 7.2, 7.72)], 0.3, 0.05, faces="flrtb", **BLACK_)
            f.text("LOFTS", s, 7.33, 0.26, 0.32, "barlow", weight=600, spacing=0.1, **letter)
    p.place(ring, top, basis="measured")
