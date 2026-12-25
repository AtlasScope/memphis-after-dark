"""The Chisca, its motor lodge of 1961, and the 266 Lofts opposite."""
from mesh_format import CORRUGATED, TURF
from southmain.kit import *  # noqa: F403
from southmain.site import landmark

CREAM = stone(196, 180, 156)
SASH = (206, 202, 190)
BLACK_ = paint(30, 32, 35)


def pairs(f, y0, rows, pitch, wall, bay=5.15, s0=0.0, s1=None, corner=1.2):
    """The rhythm of the old hotel: a pair of tall sash, a tiny bathroom window, a pair, and so on."""
    s1 = f.L if s1 is None else s1
    n = max(1, int(round((s1 - s0 - 2 * corner) / bay)))
    w = (s1 - s0 - 2 * corner) / n
    f.win(s0 + corner, s1 - corner, y0, y0 + rows * pitch, rows, n, dict(bay=5.15, storey=pitch, w=2.1, h=1.8, lift=0.17, recess=0.2, mull=(1.05, 0.9), bar=0.09, frame=SASH, use=FLATS, blinds=0.45), **wall)
    f.wall(s0, s0 + corner, y0, y0 + rows * pitch, 0.0, **wall)
    f.wall(s1 - corner, s1, y0, y0 + rows * pitch, 0.0, **wall)
    small = [(s0 + corner + w * k - 0.3, s0 + corner + w * k + 0.3, y0 + pitch * j + 1.45, y0 + pitch * j + 2.45) for j in range(rows) for k in range(1, n)]
    for q in small:
        glass(f, *q, 0.008, 1, 2, SASH, (90, 98, 104), use=FLATS, blinds=0.6)
    big = [(s0 + corner + w * (k + 0.5) - 1.05, s0 + corner + w * (k + 0.5) + 1.05, y0 + pitch * j + 0.845) for j in range(rows) for k in range(n)]
    f.blocks([(a - 0.06, b + 0.06, c - 0.13, c) for a, b, c in big] + [(a - 0.05, b + 0.05, c - 0.1, c) for a, b, c, _ in small], 0.07, faces="flrtb", fine=True, **CREAM)


def painted_sign(f, s, y0, y1, words="HOTEL CHISCA"):
    """White letters one under the other on a lighter strip with a cream border, painted on the brick."""
    painted(f, [(box(s - 0.85, y0, s + 0.85, y1), paint(196, 186, 168)), (box(s - 0.76, y0 + 0.09, s + 0.76, y1 - 0.09), brick(142, 74, 58))], 0.012)
    step = (y1 - y0 - 0.5) / len(words)
    for k, ch in enumerate(words):
        if ch != " ":
            f.text(ch, s, y1 - 0.25 - step * (k + 1) + 0.16, step * 0.74, 0.045, "league-gothic", color=(214, 206, 190), mat=PAINT, depth=0.0, curve=3)


@landmark("chisca", "beale")
def chisca(p):
    """Hotel of 1913, flats since 2016. u from Main Street eastwards, v north towards Dr. Martin Luther King Jr. Avenue."""
    wall = brick(124, 66, 50)
    U0, U1, N, y0, pitch, rows = -27.4, 27.4, 35.2, 6.2, 3.15, 7
    y1 = y0 + rows * pitch
    top = 31.4
    main, mlk, east = p.face((U0, N), (U0, -11.8)), p.face((U1, N), (U0, N)), p.face((U1, -11.8), (U1, N))
    ends = [p.face((U0, -11.8), (-12.4, -11.8)), p.face((13.3, -11.8), (U1, -11.8))]
    court = [p.face((-12.4, -11.8), (-12.4, 21.2)), p.face((-12.4, 21.2), (13.3, 21.2)), p.face((13.3, 21.2), (13.3, -11.8))]
    for f in (main, mlk, east, *ends, *court):
        street = f in (main, mlk) or f is ends[0]
        s1 = f.L
        if f is ends[0] or f is ends[1]:
            pairs(f, y0, rows, pitch, wall, 5.6, 3.0 if f is ends[0] else 0.0, f.L, 0.9)
            if f is ends[0]:
                f.wall(0, 3.0, y0, y1, 0.0, **wall)
        else:
            pairs(f, y0, rows, pitch, wall)
        f.wall(0, s1, y1, top - 0.3 if street else top - 0.6, 0.0, **wall)
        if street:
            e = f.L if f is not ends[0] else 1.9
            f.blocks([(0, e, y1 - pitch - 0.05, y1 - pitch + 0.35), (0, e, y1 + 0.1, y1 + 0.45)], 0.12, faces="flrtb", **CREAM)
            f.run([(0.0, 0.0), (0.22, 0.08), (0.28, 0.4), (0.62, 0.62), (0.7, 0.9), (0.95, 1.12), (1.0, 1.36), (0.0, 1.5)], y1 + 0.95, s0=0, s1=e, **CREAM)
            f.studs(f.row(0.5) if f is not ends[0] else np.arange(0.3, 1.9, 0.5), 0.24, y1 + 1.05, y1 + 1.4, 0.5, 0.1, faces="flrb", **CREAM)
            f.studs(np.arange(0.6, e, 5.2), 0.36, y1 - pitch + 0.4, y1 + 0.1, 0.1, faces="flr", fine=False, **CREAM)
            f.blocks([(0, e, top - 0.55, top)], 0.1, -0.3, faces="flrtb", **CREAM)
        else:
            f.blocks([(0, f.L, top - 0.75, top - 0.6)], 0.05, -0.3, faces="flrtb", **CREAM)
    base(p, main, mlk, east, ends, wall)
    for q in ((-27.4, -11.8, -12.4, 21.2), (13.3, -11.8, 27.4, 21.2), (-27.4, 21.2, 27.4, 35.2)):
        lid(p.b, rect(*q), top - 0.95, color=(146, 138, 126), mat=MATTE)
    # Glazed storey on the north block, lift houses, the painted name towards the court.
    g = rect(-26.0, 21.9, 5.0, 34.0)
    for i, f in enumerate(p.faces(g)):
        f.win(0, f.L, top - 0.6, 34.0, 1, int(f.L / 1.55), dict(w=1.45, h=2.7, recess=0.0, bar=0.06, mull=(0, 0.72), frame=(196, 196, 190), use=FLATS, blinds=0.3), **paint(196, 194, 188))
        f.blocks([(0, f.L, 34.0, 34.6)], 0.5, 0.0, faces="flrtb", **paint(176, 174, 168))
    lid(p.b, g, 34.6, color=(170, 164, 152), mat=MATTE)
    lift = rect(-6.6, 19.6, 7.4, 26.6)
    house(p.b, lift, top - 1.0, 38.2, wall, (150, 142, 130), 0.3, coping=CREAM)
    f = p.faces(lift)[0]
    f.text("HOTEL", 4.7, 36.0, 1.35, 0.03, "league-gothic", spacing=0.08, wide=4.2, color=(214, 206, 192), mat=PAINT, depth=0.0, curve=3)
    f.text("CHISCA", 7.0, 33.6, 2.1, 0.03, "league-gothic", spacing=0.08, wide=7.6, color=(214, 206, 192), mat=PAINT, depth=0.0, curve=3)
    house(p.b, rect(12.0, 2.2, 18.4, 12.6), top - 1.0, 38.6, wall, (150, 142, 130), 0.3, coping=CREAM)
    roof_sign(p)
    for u0, u1, v0, v1, seed in ((-26, -14, -10, 18, 3), (14, 26.5, 14, 34, 4)):
        equipment(p.b, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)), top - 0.95, seed, 0.8)
    court_yard(p, wall)
    painted_sign(ends[0], 1.35 + 0.35, 8.6, 25.0)
    painted_sign(east, 1.3, 8.6, 25.0)
    p.place([(U0, -35.3), (U1, -35.3), (U1, N), (U0, N)], 34.6, basis="measured")


def base(p, main, mlk, east, ends, wall):
    """Two storeys of cream stone with dark shop windows, a marquee over the pavement of Main Street."""
    shop = dict(use=SHOP, level=0.12, blinds=0.05)
    for f in (main, mlk, ends[0]):
        n = max(2, int(round(f.L / 5.15)))
        w = f.L / n
        holes = [(w * k + 0.55, w * (k + 1) - 0.55, -3, 3.9) for k in range(n)]
        opened(f, holes, -2.0, 4.6, 0.35, **CREAM)
        y = f.lowest(0, f.L) - 0.05
        for a, b, _, d in holes:
            glass(f, a, b, f.lowest(a, b) + 0.35, d, -0.33, 3, 1, BLACK_["color"], NIGHT, bar=0.07, **shop)
            f.wall(a, b, f.lowest(a, b) - 0.6, f.lowest(a, b) + 0.35, -0.3, **BLACK_)
        f.blocks([(w * k - 0.5 if k else 0, min(f.L, w * k + 0.5), -2.0, 4.2) for k in range(n + 1)], 0.14, faces="flr", **CREAM)
        small = [(w * (k + 0.5) - 1.0, w * (k + 0.5) + 1.0, 4.95, 5.75) for k in range(n)]
        opened(f, small, 4.6, 6.2, 0.2, **wall)
        for q in small:
            glass(f, *q, -0.18, 2, 1, SASH, NIGHT, use=OFFICE, level=0.04)
        f.blocks([(0, f.L, 4.2, 4.6), (0, f.L, 5.95, 6.25)], 0.22, faces="flrtb", **CREAM)
    canopy(main, main.L - 16.0, main.L - 9.0, 3.5, 2.2, 0.7, BLACK_, lamps=4)
    f = main.sub(main.L - 16.0, main.L - 9.0, 2.22)
    f.text("THE CHISCA", 3.5, 3.68, 0.34, 0.02, "league-gothic", spacing=0.14, color=(255, 246, 226), mat=LAMP, light=0.8, prog=WITH_POWER, depth=0.02, curve=2)
    for f in (east, ends[1]):
        f.wall(0, f.L, -2.0, 6.2, 0.0, **wall)
        n = int(f.L / 4.0)
        f.blocks([(f.L * (k + 0.5) / n - 0.7, f.L * (k + 0.5) / n + 0.7, 1.0, 3.2) for k in range(n)], 0.02, faces="f", color=(52, 62, 70), mat=GLASS)


def roof_sign(p):
    """THE CHISCA on its lattice, 40 to 50 metres over Main Street, read from the north and from the south."""
    a, c = np.array(p.local(403.7, -710.0)), np.array(p.local(413.9, -715.8))
    steel = paint(34, 36, 38)
    t = (c - a) / np.hypot(*(c - a))
    m, n = (a + c) / 2, np.array([-t[1], t[0]])
    P = lambda s, h, w: up(m + t * s + n * w, h)
    y0, y1, y2, y3, y4 = 38.2, 41.6, 43.0, 46.6, 49.6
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
    """Between the wings: a planted roof terrace over low rooms, to the south the glazed link with the old motor lodge."""
    low = rect(-12.4, -25.2, 14.6, 21.2)
    for f in p.faces(low):
        f.wall(0, f.L, -1.5, 6.9, 0.0, **wall)
    lid(p.b, low, 6.9, color=(150, 132, 116), mat=STONE)
    house(p.b, rect(-12.4, 12.5, 12.8, 21.2), 6.9, 10.4, paint(170, 168, 160), (196, 192, 182), 0.25)
    f = p.face((-12.4, 12.5), (12.8, 12.5))
    f.win(0.6, f.L - 0.6, 7.0, 9.9, 1, 12, dict(w=1.85, h=2.6, mull=(0.92, 0), bar=0.06, recess=0.02, frame=(190, 190, 184), use=FLATS, level=0.06, blinds=0.1), out=0.01, **paint(190, 188, 180))
    for u, v, a, b in ((-8, 4, 7, 2.6), (3, 4, 7, 2.6), (-8, -4, 7, 2.6), (3, -4, 7, 2.6), (-8, -12, 7, 2.2), (3, -12, 7, 2.2)):
        p.b.box(up((u + a / 2 - 1.2, v), 7.2), (a, 0.6, b), skip=("-y",), color=(146, 138, 124), mat=WOOD)
        p.b.box(up((u + a / 2 - 1.2, v), 7.62), (a - 0.5, 0.35, b - 0.5), skip=("-y",), color=(66, 92, 42), mat=PLANTING)
    railing(p.d, [(*q, 6.9) for q in ((14.4, -11.6), (14.4, -25.0), (-2.6, -25.0))], 1.1, 1.8, "bars", (52, 54, 56))
    # Brick and glass building on Main Street that joins hotel and annex.
    link = rect(-16.4, -30.6, -2.6, -8.7)
    for i, f in enumerate(p.faces(link)):
        f.wall(0, f.L, -1.5, 6.0 if i == 3 else 10.0, 0.0, **wall)
        if i == 3:
            f.win(0.4, f.L - 0.4, 6.4, 9.6, 1, 9, dict(w=2.2, h=3.0, mull=(1.1, 0.8), bar=0.07, recess=0.02, frame=(206, 208, 206), use=FLATS, level=0.07, blinds=0.1), **paint(206, 206, 202))
            f.blocks([(0, f.L, 6.0, 6.4), (0, f.L, 9.6, 10.4)], 0.25, 0.0, faces="flrtb", **paint(206, 206, 202))
    roof(p.b, link, 10.0, 10.45, 0.25, (186, 186, 182), wall, paint(200, 200, 196))
    deck = rect(-24.5, -30.0, -16.4, -12.2)
    for f in p.faces(deck):
        f.win(0, f.L, 0.0, 3.4, 1, max(1, int(f.L / 2.4)), dict(w=2.2, h=3.2, mull=(1.1, 0.72), bar=0.07, recess=0.0, frame=BLACK_["color"], use=SHOP, level=0.14, blinds=0.0), **BLACK_)
        f.wall(0, f.L, -2.0, 0.0, 0.0, **wall)
    lid(p.b, deck, 3.55, color=(150, 134, 112), mat=WOOD)
    railing(p.d, [(*q, 3.55) for q in ((-16.4, -30.0), (-24.4, -30.0), (-24.4, -12.3), (-16.4, -12.3))], 1.1, 1.8, "bars", (52, 54, 56))
    house(p.b, rect(14.6, -26.0, 26.4, -14.8), -1.5, 2.6, wall, (150, 128, 104), 0.2)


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
    north.wall(2.0, north.L - 2.0, h0, top - 0.5, -1.6, light=lambda x: 0.006 + 0.0 * x[:, 0], prog=WITH_LAMPS, **white)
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
            f.win(0, f.L if i else 20.0, -0.3, h0 - 0.4, 1, 8 if i == 0 else 5, dict(w=2.3, h=3.9, mull=(1.15, 0.75), bar=0.07, recess=0.0, frame=(170, 174, 176), use=FLATS, level=0.08, blinds=0.05), **paint(160, 164, 166))
            if not i:
                f.wall(20.0, f.L, -2.0, h0 - 0.4, 0.0, **paint(90, 88, 84))
        else:
            f.wall(0, f.L, -2.0, h0 - 0.4, 0.0, **paint(120, 118, 112))
    flatten(p.b, poly(ring), lambda q: np.stack([q[:, 0], np.full(len(q), h0 - 0.45), -q[:, 1]], 1), -UP, True, color=(190, 188, 180), mat=PAINT, light=0.008, prog=WITH_LAMPS, ao=0.6)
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
    # Pool court, open to Front Street between the bars.
    lid(p.b, rect(-16.0, 15.0, 15.0, 37.5), 0.15, holes=[rect(-10.0, 21.0, 7.0, 29.5)], color=(176, 170, 156), mat=CONCRETE)
    lid(p.b, rect(-10.0, 21.0, 7.0, 29.5), 0.05, color=(80, 190, 190), mat=POOL, light=0.03, prog=WITH_POWER)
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
            glass(f, 1.4, f.L - 0.4, 0.4, 3.3, -1.9, 5, 2, BLACK_["color"], NIGHT, bar=0.07, use=SHOP, level=0.14, blinds=0.0)
        else:
            f.wall(0, f.L, -2.0, T, 0.05, **silver)
        f.blocks([(0, f.L, T - 0.15, T + 0.1)], 0.12, -0.2, faces="flrtb", **paint(150, 154, 158))
    lid(p.b, rect(*t), T - 0.3, color=(196, 198, 196), mat=MATTE)
    e = rect(t[0] - 1.7, t[1] + 1.0, t[2] - 0.2, t[3] + 1.7)
    house(p.b, e, 3.7, 4.2, BLACK_, (60, 62, 64), 0.05)
    flatten(p.b, poly(e), lambda q: np.stack([q[:, 0], np.full(len(q), 3.7), -q[:, 1]], 1), -UP, True, color=(150, 146, 138), mat=PAINT, light=0.02, prog=WITH_LAMPS, ao=0.6)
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
