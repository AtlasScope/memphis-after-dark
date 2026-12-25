"""South Main from Butler to G.E. Patterson, both sides, and the houses round that corner."""
from southmain.kit import *  # noqa: F403
from southmain.row import body, front, rear, side_windows

BLUE_SIGN, DARK_RED = paint(36, 80, 168), paint(94, 36, 34)


def flanks(p, wall, sides, floors, n, w=1.0, h=1.9, top=9.0, **kw):
    """Side walls that stand free beside a gap: sides as (foot, head) pairs of plan points, left to right from outside."""
    for a, c in sides:
        f = p.face(a, c)
        side_windows(f, 0, f.L, floors, n, w, h, wall, foot=-2.6, top=top, **kw)


# West side -----------------------------------------------------------------------------------------------------------
@front("m481", "lorraine")
def m481(p):
    wall, trim = brick(146, 88, 66), stone(198, 190, 172)
    body(p, wall, back=rear(), pieces=[((0, 0, 14.0, 22.0), 8.36, 0.4), ((0.2, 22.0, 14.0, 45.9), 8.83, 0.2)])
    f = p.face((0, 0), (14.0, 0))
    L = f.L
    w = (L - 0.5) / 4
    piers = [0.25 + k * w for k in range(5)]
    dark = dict(frame=(42, 46, 48), stall=paint(50, 56, 58), lights=4, transom=0.8)
    ground(f, [(piers[k] + 0.3, piers[k + 1] - 0.3, 3.5, b, dark) for k, b in enumerate(([("g", 1.6), ("g", 1.6)], [("e", 1.7), ("g", 1.4)], [("g", 1.4), ("e", 1.7)], [("g", 1.6), ("g", 1.6)]))], 4.4, wall)
    f.blocks([(0.4, L - 0.4, 3.55, 4.15)], 0.07, faces="flrtb", **paint(50, 56, 58))
    f.text("481 SOUTH MAIN", L / 2, 3.72, 0.26, 0.08, "josefin-sans", fine=True, color=(210, 204, 190), mat=PAINT, depth=0.02)
    holes = [(piers[k] + 0.45, piers[k + 1] - 0.45, 5.4, 7.5) for k in range(4)]
    storey(f, 4.4, 8.3, holes, wall, cols=3, frame=(196, 190, 176), sill=trim, head=trim)
    belt(f, 8.3, 0.16, 0.1, trim)
    f.wall(0, L, 8.3, 8.7, **wall)
    parapet(f, stepped(L, 8.95, [(0, 0.3), (0.6, 0), (L / 2 - w, 0.35), (L / 2 + w, 0), (L - 0.6, 0.3)]), 8.7, wall, cap=trim)
    p.place((0, 0, L, 45.9), 9.4)


@front("m487", "lorraine")
def m487(p):
    wall, trim = brick(188, 160, 108), stone(206, 198, 180)
    body(p, brick(158, 116, 88), back=rear(), skip=("front", "left"))
    f = p.face((0, 0), (8.0, 0))
    L = f.L
    ground(f, [(0.7, L - 0.7, 3.5, [("g", 1.7), ("e", 1.7), ("g", 1.7)], dict(frame=(56, 60, 60), stall=wall, lights=8))], 4.5, wall)
    fascia(f, 0.7, L - 0.7, 3.6, 4.25, paint(196, 190, 176), "487", paint(56, 60, 60), 0.36, "bebas-neue")
    holes = [(1.0, L - 1.0, 5.4, 7.7)]
    opened(f, holes, 4.5, 8.7, 0.22, **wall)
    glass(f, *holes[0], -0.22, 6, 4, (74, 80, 78), use=OFFICE, bar=0.045, blinds=0.1)
    sills(f, holes, trim, fine=False)
    lintels(f, holes, trim, t=0.22)
    f.blocks([(0, 0.55, -1.5, 9.3), (L - 0.55, L, -1.5, 9.3)], 0.12, faces="flrt", **wall)
    belt(f, 8.7, 0.14, 0.08, trim, 0.55, L - 0.55)
    parapet(f, stepped(L, 9.35, [(0, 0.25), (0.6, 0), (L / 2 - 1.2, 0.7), (L / 2 + 1.2, 0), (L - 0.6, 0.25)]), 8.7, wall, cap=trim)
    flanks(p, brick(158, 116, 88), [((-0.2, 46.1), (0, 0))], (1.4, 5.4), 8, top=9.5, head=tone(wall, 0.9))
    p.place((0, 0, L, 46), 10.3)


@front("m493", "lorraine")
def m493(p):
    """The first of the two warehouses; its big ground floor door once took furniture vans."""
    wall, white = brick(150, 88, 66), paint(206, 200, 186)
    body(p, wall, back=rear(), skip=("front", "right"))
    f = p.face((0, 0), (7.94, 0))
    L = f.L
    ground(f, [(1.1, L - 1.1, 3.9, [("G", 1.4), ("D", 1.8), ("G", 1.4)], dict(frame=(48, 54, 56), depth=0.8, transom=0.8, lights=6))], 4.8, wall)
    f.blocks([(0, 0.95, -1.5, 12.3), (L - 0.95, L, -1.5, 12.3)], 0.14, faces="flr", **white)
    f.blocks([(0.95, L - 0.95, 4.1, 4.8)], 0.14, faces="flrtb", **white)
    holes = [(1.25, L - 1.25, y, y + 2.5) for y in (5.7, 9.2)]
    opened(f, holes, 4.8, 12.3, 0.22, **wall)
    for q in holes:
        glass(f, *q, -0.22, 6, 3, (190, 184, 170), use=FLATS, bar=0.05, blinds=0.3)
    sills(f, holes, white, fine=False)
    f.blocks([(0.95, L - 0.95, 8.35, 8.85)], 0.06, faces="flrtb", **white)
    f.blocks([(0, L, 12.3, 12.6)], 0.24, faces="flrtb", **white)
    # A frieze of small square panels under the gable.
    c = np.linspace(0.75, L - 0.75, 10)
    for x in c:
        frame_of_brick(f, x - 0.27, x + 0.27, 11.95 - 0.02, 12.28, 0.05, 0.03, **white)
    parapet(f, peak(L, 12.95, 0.75, 0.9, L - 0.9, 0.12), 12.6, wall, cap=white)
    flanks(p, wall, [((L, 0), (8.3, 44.3))], (1.4, 5.7, 9.2), 9, 1.2, 1.9, top=12.7)
    p.place((0, 0, L, 44), 14.0)


@front("m495", "lorraine")
def m495(p):
    wall, white = brick(126, 72, 56), paint(208, 202, 188)
    body(p, wall, back=rear(), skip=("front", "left"))
    f = p.face((0, 0), (8.02, 0))
    L = f.L
    green = paint(44, 76, 66)
    ground(f, [(1.3, L - 1.3, 3.7, [("g", 1.6), ("e", 1.7), ("g", 1.6)], dict(frame=(44, 76, 66), stall=green, lights=6))], 4.4, wall)
    f.text("BIRDIE'S", L / 2, 3.86, 0.4, 0.14, "lobster", fine=True, color=(216, 200, 160), mat=PAINT, depth=0.03, light=0.005, prog=WITH_LAMPS)
    f.blocks([(1.2, L - 1.2, 3.75, 4.35)], 0.1, faces="flrtb", **green)
    # White architrave round all three floors, the window of each floor between light panels.
    f.blocks([(0.8, 1.15, -1.5, 11.6), (L - 1.15, L - 0.8, -1.5, 11.6), (0.8, L - 0.8, 11.6, 12.0)], 0.12, faces="flrtb", **white)
    holes = [(2.0, L - 2.0, y, y + 2.4) for y in (5.3, 8.8)]
    opened(f, holes, 4.4, 12.0, 0.2, **wall)
    for a, b, c, d in holes:
        glass(f, a, b, c, d, -0.2, 4, 3, (70, 76, 74), use=FLATS, bar=0.045, blinds=0.3)
        f.blocks([(1.25, a - 0.08, c, d), (b + 0.08, L - 1.25, c, d)], 0.04, faces="flrtb", **white)
    sills(f, [(1.25, L - 1.25, c, d) for _, _, c, d in holes], white, fine=False)
    belt(f, 12.25, 0.14, 0.1, white)
    parapet(f, stepped(L, 12.85, [(0, 0), (1.3, 0.4), (2.6, 0.75), (L - 2.6, 0.4), (L - 1.3, 0)]), 12.0, wall, cap=white)
    flanks(p, wall, [((-0.1, 45.1), (0, 0))], (1.4, 5.3, 8.8), 9, 1.0, 1.8, top=12.6)
    hanging(f, 0.5, 2.7, 3.5, 0.8, green, ["Birdie's"], paint(216, 200, 160), cap=0.24, font="lobster")
    p.place((0, 0, L, 45), 13.7)


@front("m505", "lorraine")
def ritual(p):
    wall, trim = brick(140, 78, 60), stone(204, 196, 178)
    body(p, brick(150, 100, 80), back=rear(), skip=("front", "left", "right"))
    f = p.face((0, 0), (6.58, 0))
    L = f.L
    dark = paint(40, 44, 46)
    ground(f, [(0.6, L - 0.6, 3.4, [("g", 1.6), ("e", 1.6), ("g", 1.6)], dict(frame=(40, 44, 46), stall=dark, lights=6))], 4.3, wall)
    f.awning(0.4, L - 0.4, 3.35, 1.5, 0.7, (52, 56, 54), 0.24)
    fascia(f, 0.6, L - 0.6, 3.5, 4.15, dark, "RITUAL", paint(222, 214, 196), 0.36, "josefin-sans", glow=0.006)
    holes = [(0.9, L - 0.9, 5.2, 7.5)]
    opened(f, holes, 4.3, 8.4, 0.22, **wall)
    hung(f, holes, -0.22, (198, 192, 178), 4, 2, blinds=0.3)
    sills(f, holes, trim, fine=False)
    lintels(f, holes, trim, t=0.3, fine=False)
    belt(f, 8.35, 0.16, 0.1, trim)
    parapet(f, peak(L, 8.95, 0.75, 0.7, L - 0.7, 0.1), 8.4, wall, cap=trim)
    flanks(p, brick(150, 100, 80), [((0, 39), (0, 0)), ((L, 0), (6.6, 39))], (1.4, 5.3), 7, top=8.85)
    p.place((0, 0, L, 39), 9.8)


@front("m509", "station")
def m509(p):
    wall, trim = brick(132, 78, 62), stone(196, 188, 170)
    body(p, wall, back=rear(), skip=("front", "right"))
    f = p.face((0, 0), (7.39, 0))
    L = f.L
    red = paint(120, 42, 36)
    ground(f, [(0.6, L - 0.6, 3.4, [("g", 2), ("d", 1.0), ("g", 1.3)], dict(frame=(120, 42, 36), stall=red, lights=7))], 4.3, wall)
    fascia(f, 0.6, L - 0.6, 3.5, 4.15, red, "MIDTOWN BIKE COMPANY", paint(226, 218, 200), 0.32, "bebas-neue", glow=0.005)
    holes = [(0.9, L - 0.9, 5.2, 7.4)]
    opened(f, holes, 4.3, 8.4, 0.22, **wall)
    hung(f, holes, -0.22, (198, 192, 178), 5, 2, blinds=0.35)
    sills(f, holes, trim, fine=False)
    f.studs(f.row(0.4), 0.18, 8.2, 8.45, 0.09, **wall)
    belt(f, 8.45, 0.14, 0.12, wall)
    f.wall(0, L, 8.4, 8.8, **wall)
    parapet(f, stepped(L, 9.4, [(0, 0), (L / 2 - 1.3, 0.3), (L / 2 + 1.3, 0)]), 8.8, wall, cap=trim)
    flanks(p, wall, [((L, 0), (7.4, 40.1))], (1.4, 5.3), 7, top=9.0)
    p.place((0, 0, L, 40), 9.7)


@front("m511", "station")
def m511(p):
    wall, trim = brick(166, 116, 84), stone(204, 196, 178)
    body(p, wall, back=rear())
    f = p.face((0, 0), (6.47, 0))
    L = f.L
    plum = paint(88, 30, 40)
    ground(f, [(0.5, L - 0.5, 3.4, [("g", 1.6), ("e", 1.6), ("g", 1.6)], dict(frame=(206, 198, 184), stall=plum, lights=6))], 4.2, wall)
    fascia(f, 0.5, L - 0.5, 3.5, 4.1, plum, "RED VELVET VINTAGE", paint(230, 214, 186), 0.3, "limelight", glow=0.005)
    holes = [(0.8, L - 0.8, 5.1, 7.2)]
    opened(f, holes, 4.2, 8.2, 0.22, **wall)
    hung(f, holes, -0.22, (206, 200, 186), 4, 2, blinds=0.3)
    sills(f, holes, trim, fine=False)
    lintels(f, holes, trim, t=0.24)
    belt(f, 8.0, 0.16, 0.12, trim)
    parapet(f, level(L, 8.95), 8.2, wall, cap=trim)
    frame_of_brick(f, 1.0, L - 1.0, 8.35, 8.8, 0.08, 0.04, **wall)
    p.place((-0.5, 0, 7.3, 40.6), 9.2)


@front("m515", "station")
def m515(p):
    wall, trim = brick(142, 104, 84), stone(186, 178, 162)
    body(p, wall, back=rear())
    f = p.face((0, 0), (7.7, 0))
    L = f.L
    grey = paint(96, 104, 108)
    ground(f, [(0.6, L - 0.6, 3.3, [("g", 1.7), ("g", 1.7), ("d", 1.0), ("g", 1.4)], dict(frame=(96, 104, 108), stall=grey, lights=8))], 4.1, wall)
    fascia(f, 0.6, L - 0.6, 3.4, 4.0, paint(208, 202, 190), "MUSE INSPIRED FASHION", paint(52, 50, 50), 0.28, "poiret-one", weight=700)
    holes = [(0.9, L - 0.9, 5.0, 7.0)]
    opened(f, holes, 4.1, 7.9, 0.22, **wall)
    glass(f, *holes[0], -0.22, 6, 3, (84, 92, 92), use=OFFICE, bar=0.045, blinds=0.15)
    sills(f, holes, trim, fine=False)
    belt(f, 7.8, 0.12, 0.08, trim)
    parapet(f, level(L, 8.4), 7.9, wall, cap=trim)
    p.place((0, 0, 7.8, 42.8), 8.6)


@front("m517", "station")
def m517(p):
    wall, trim = brick(122, 70, 58), stone(196, 188, 170)
    body(p, wall, back=rear(), skip=("front", "left"))
    f = p.face((0, 0), (7.93, 0))
    L = f.L
    ground(f, [(0.6, L - 0.6, 3.5, [("G", 1.7), ("G", 1.7), ("D", 1.8), ("G", 1.5)], dict(frame=(36, 38, 40), lights=7, transom=0.9))], 4.6, wall)
    fascia(f, 0.6, L - 0.6, 3.65, 4.4, paint(28, 30, 32), "TREK BICYCLE", paint(222, 218, 210), 0.4, "libre-franklin", weight=700, glow=0.012)
    belt(f, 4.6, 0.14, 0.1, trim)
    parapet(f, stepped(L, 6.05, [(0, 0.25), (0.8, 0), (L / 2 - 1.5, 0.45), (L / 2 + 1.5, 0), (L - 0.8, 0.25)]), 4.6, wall, cap=trim)
    frame_of_brick(f, 1.3, L - 1.3, 5.0, 5.7, 0.09, 0.04, **trim)
    flanks(p, wall, [((0.5, 42.8), (0, 0))], (2.6,), 7, 1.2, 1.2, top=6.0)
    p.place((0, 0, 8.3, 42.8), 6.6)


def low_twin(p, L, shop, board, words, letter, font, wall, trim, free):
    """523 and 525: one storey under a tin awning over the pavement."""
    body(p, wall, back=rear(), skip=("front", free))
    f = p.face((0, 0), (L, 0))
    ground(f, [shop], 4.0, wall)
    f.awning(0.1, L - 0.1, 3.3, 1.35, 0.55, (92, 94, 92), 0.18)
    f.text(words, L / 2, 4.2, 0.4, 0.05, font, fine=True, wide=L * 0.8, light=0.04, prog=WITH_LAMPS, depth=0.03, **letter)
    f.blocks([(0.5, L - 0.5, 4.05, 4.75)], 0.045, faces="flrtb", **board)
    f.wall(0, L, 4.0, 5.2, **wall)
    f.studs(f.row(0.36), 0.16, 4.98, 5.16, 0.08, **wall)
    parapet(f, level(L, 5.75), 5.2, wall, cap=trim)
    s = p.face((-0.0, 23.2), (0, 0)) if free == "left" else p.face((L, 0), (L, 23.2))
    side_windows(s, 0, s.L, (1.8,), 4, 1.0, 1.7, wall, foot=-2.5, top=5.6)
    return f


@front("m523", "station")
def m523(p):
    low_twin(p, 7.31, (0.6, 6.7, 3.2, [("g", 1.7), ("e", 1.6), ("g", 1.7)], dict(frame=(206, 200, 188), stall=paint(188, 180, 164), transom=0.5)), paint(206, 198, 182), "523 SOUTH MAIN", paint(70, 60, 52), "josefin-sans", brick(148, 92, 70), stone(200, 192, 174), "right")
    p.place((0, 0, 7.3, 23.2), 5.9)


@front("m525", "station")
def paper_and_clay(p):
    low_twin(p, 7.85, (0.6, 7.25, 3.2, [("g", 1.7), ("e", 1.6), ("g", 1.7)], dict(frame=(60, 88, 96), stall=paint(60, 88, 96), transom=0.5)), paint(210, 204, 190), "PAPER & CLAY", paint(60, 88, 96), "josefin-sans", brick(164, 112, 82), stone(200, 192, 174), "left")
    p.place((0, 0, 7.85, 23.2), 6.0)


@front("m531", "station")
def earnestine_and_hazels(p):
    """Brown brick on a corner, painted over more than once, with red tube in the window."""
    wall, trim, dark = brick(126, 82, 62), stone(186, 176, 156), paint(74, 34, 32)
    body(p, wall, back=rear(), skip=("front", "left", "right"))
    f = p.face((0, 0), (6.91, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.3, [("g", 2.1), ("d", 1.05), ("g", 2.0)], dict(frame=(74, 34, 32), stall=dark, transom=0.7, lights=6))], 4.2, wall)
    f.blocks([(0.35, L - 0.35, 3.35, 4.1)], 0.1, faces="flrtb", **dark)
    f.text("EARNESTINE & HAZEL'S", L / 2, 3.55, 0.34, 0.11, "playfair-display", fine=True, wide=5.6, color=(222, 206, 168), mat=PAINT, depth=0.02, curve=2)
    f.awning(0.3, L - 0.3, 3.3, 1.1, 0.5, (70, 32, 30), 0.2)
    # Two windows with a pair of sashes each.
    holes = [(1.0, 2.9, 5.2, 7.2), (L - 2.9, L - 1.0, 5.2, 7.2)]
    storey(f, 4.2, 8.2, holes, wall, frame=(196, 186, 166), cols=2, sill=trim, head=trim)
    f.studs(f.row(0.42), 0.18, 8.2, 8.5, 0.12, **wall)
    belt(f, 8.5, 0.16, 0.18, wall)
    f.wall(0, L, 8.2, 8.8, **wall)
    parapet(f, stepped(L, 9.3, [(0, 0.12), (0.7, 0), (L - 0.7, 0.12)]), 8.8, wall, cap=trim)
    # The sign of glass tube behind the pane, over a dark board.
    a, b = 0.6, 2.6
    f.wall(a, b, 1.15, 2.4, -0.28, fine=True, **paint(36, 16, 16))
    red, yellow = (255, 74, 26), (232, 240, 74)
    neon(f, "Earnestine", (a + b) / 2, 1.88, 0.36, red, 3.2, out=-0.24, wide=1.8, tube=0.022, curve=3)
    neon(f, "&", (a + b) / 2 - 0.68, 1.36, 0.34, yellow, 2.6, out=-0.24, tube=0.022, curve=3)
    neon(f, "Hazel's", (a + b) / 2 + 0.12, 1.36, 0.34, red, 3.2, out=-0.24, wide=1.2, tube=0.022, curve=3)
    neon(f, "BEER", L - 1.4, 1.5, 0.3, (70, 130, 255), 2.0, font="josefin-sans", out=-0.24, wide=0.9, tube=0.018, curve=3)
    # Long side on G.E. Patterson, and the side to the yard with the old staircase up to the jukebox rooms.
    s = p.face((0, 31.4), (0, 0))
    holes = [(c - 0.5, c + 0.5, 5.2, 7.1) for c in np.linspace(2.2, s.L - 2.0, 8)] + [(c - 0.5, c + 0.5, 1.6, 3.3) for c in (3, 8, 13, 24.5)]
    opened(s, holes, -2.5, 8.55, 0.16, **wall)
    hung(s, holes, -0.16, (196, 186, 166))
    sills(s, holes, trim)
    lintels(s, holes, tone(wall, 0.85), t=0.22)
    y = s.low(18.5)
    door(s, 17.8, 18.9, y + 0.05, y + 2.2, 0.03, (74, 34, 32), solid=dark)
    s.awning(28.2, s.L - 0.2, 3.3, 1.0, 0.5, (70, 32, 30), 0.2)
    s.text("EARNESTINE & HAZEL'S", 25.5, 4.0, 0.62, 0.02, "playfair-display", fine=True, wide=8.5, color=(214, 198, 160), mat=PAINT, depth=0.004, curve=2)
    r = p.face((L, 0), (L, 31.4))
    side_windows(r, 0, r.L, (1.6, 5.2), 6, 1.0, 1.8, wall, foot=-2.5, top=8.55)
    ladder(r, 9.0, 3.4, 3.4, 8.2, 3.9, IRON)
    p.place((0, 0, L, 31.4), 9.5)


# East side -------------------------------------------------------------------------------------------------------------
@front("m492", "lorraine")
def m492(p):
    wall, trim = brick(196, 188, 172), stone(214, 206, 192)
    body(p, brick(168, 150, 132), back=rear(), skip=("front", "left"))
    f = p.face((0, 0), (8.0, 0))
    L = f.L
    sage = paint(92, 110, 96)
    ground(f, [(0.8, 2.9, 3.3, [("g", 1)], dict(frame=(212, 206, 194), stall=sage, lights=2)), (3.2, L - 3.2, 3.3, [("e", 1)], dict(frame=(212, 206, 194), stall=sage, lights=2)), (L - 2.9, L - 0.8, 3.3, [("g", 1)], dict(frame=(212, 206, 194), stall=sage, lights=2))], 4.0, wall)
    f.blocks([(0, 0.6, -1.5, 5.6), (L - 0.6, L, -1.5, 5.6)], 0.14, faces="flrt", **wall)
    belt(f, 4.0, 0.16, 0.1, trim, 0.6, L - 0.6)
    fascia(f, 1.6, L - 1.6, 4.25, 4.95, sage, "THE GARDEN BRUNCH CAFE", paint(226, 220, 206), 0.3, "josefin-sans", weight=700)
    parapet(f, stepped(L, 5.55, [(0, 0.2), (0.7, 0), (L - 0.7, 0.2)]), 4.0, wall, cap=trim)
    flanks(p, brick(168, 150, 132), [((-0.0, 30.6), (0, 0))], (2.0,), 5, 1.1, 1.4, top=5.5)
    p.place((0, 0, L, 30.6), 5.8)


@front("m496", "lorraine")
def m496(p):
    wall, pale = brick(130, 74, 58), stone(206, 198, 180)
    body(p, wall, back=rear(), skip=("front", "left", "right"))
    f = p.face((0, 0), (7.76, 0))
    L = f.L
    ground(f, [(0.6, L - 0.6, 3.4, [("G", 1.6), ("e", 1.7), ("G", 1.6)], dict(frame=(44, 48, 50), lights=7))], 4.4, wall)
    f.blocks([(0.6, L - 0.6, 3.5, 4.2)], 0.08, faces="flrtb", **paint(44, 48, 50))
    belt(f, 4.4, 0.24, 0.1, pale)
    holes = spots(3, 1.9, 0, L, 5.4, 7.6, ends=0.55)
    storey(f, 4.4, 8.6, holes, wall, frame=(208, 202, 190), cols=2, sill=pale, head=pale)
    belt(f, 8.6, 0.16, 0.12, pale)
    f.wall(0, L, 8.6, 9.0, **wall)
    parapet(f, stepped(L, 9.4, [(0, 0.15), (0.8, 0), (L - 0.8, 0.15)]), 9.0, wall, cap=pale)
    for a, c in (((0, 30.6), (0, 0)), ((L, 0), (7.9, 30.6))):
        s = p.face(a, c)
        s.wall(0, s.L, -2.5, 9.17, **wall)
    p.place((0, 0, L, 30.6), 9.7)


@front("m498", "lorraine")
def m498(p):
    wall, white, black = brick(104, 66, 56), stone(212, 206, 192), paint(30, 32, 36)
    body(p, brick(126, 88, 72), back=rear())
    f = p.face((0, 0), (7.06, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.1, [("g", 1.7), ("e", 1.7), ("g", 1.7)], dict(frame=(178, 176, 170), stall=black, transom=0.0))], 3.45, black)
    f.blocks([(0, L, 3.15, 4.05)], 0.09, faces="flrtb", **white)
    f.text("URBANARCH", L / 2, 3.42, 0.38, 0.1, "josefin-sans", fine=True, color=(44, 46, 48), mat=PAINT, depth=0.03)
    parapet(f, level(L, 4.2), 3.45, wall, cap=white)
    p.place((-0.6, 0, 7.2, 31), 4.4)


@front("m500", "lorraine")
def m500(p):
    wall, white = brick(140, 84, 64), stone(210, 204, 190)
    body(p, brick(140, 92, 74), back=rear())
    f = p.face((0, 0), (7.77, 0))
    L = f.L
    frame = (212, 206, 194)
    ground(f, [(0.75, 2.75, 3.0, [("g", 1)], dict(frame=frame, stall=wall, riser=0.8, transom=0.0)), (3.2, L - 3.2, 3.2, [("e", 1)], dict(frame=frame, stall=paint(*frame), transom=0.5)), (L - 2.75, L - 0.75, 3.0, [("g", 1)], dict(frame=frame, stall=wall, riser=0.8, transom=0.0))], 3.7, wall)
    lintels(f, [(0.75, 2.75, 0, 3.0), (L - 2.75, L - 0.75, 0, 3.0)], white, t=0.24, fine=False)
    fascia(f, 1.2, L - 1.2, 3.75, 4.4, white, "CELEBRITY CUTS", paint(150, 40, 40), 0.36, "bebas-neue")
    parapet(f, stepped(L, 5.2, [(0, 0), (L / 2 - 1.6, 0.3), (L / 2 + 1.6, 0)]), 3.7, wall, cap=white)
    f.studs(f.row(0.4), 0.18, 4.7, 4.9, 0.07, **wall)
    p.place((0, 0, L, 46), 5.6)


@front("m502", "lorraine")
def m502(p):
    wall, white = brick(118, 96, 84), stone(208, 202, 188)
    body(p, wall, back=rear(), skip=("front", "left"))
    f = p.face((0, 0), (7.37, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.3, [("g", 1.7), ("e", 1.7), ("g", 1.7)], dict(frame=(70, 60, 54), stall=paint(70, 60, 54), lights=7))], 4.3, wall)
    f.blocks([(0.4, L - 0.4, 3.4, 4.1)], 0.1, faces="flrtb", **paint(70, 60, 54))
    belt(f, 4.3, 0.18, 0.14, white)
    # Three arches in a stone order with keystones like consoles.
    C = (L / 2 - 1.75, L / 2, L / 2 + 1.75)
    rounds(f, C, 1.12, 6.9, 4.48, 8.5, 5.35, 0.22, wall, dict(rows=2, frame=(210, 204, 190), use=FLATS, blinds=0.35), ring=0.26, out=0.1, look=white, key=0.24)
    f.blocks([(x - 0.13, x + 0.13, 5.35, 6.78) for x in (C[0] - 0.88, C[0] + 0.875, C[2] - 0.875, C[2] + 0.88)], 0.12, faces="flrtb", **white)
    f.blocks([(C[0] - 1.05, C[2] + 1.05, 5.15, 5.35)], 0.2, faces="flrtb", **white)
    cornice(f, 8.5, 0.35, 0.3, white, dentils=0.2)
    f.wall(0, L, 8.5, 8.9, **wall)
    parapet(f, bow(L, 9.35, 0.7, 10, 0.5, L - 0.5), 8.9, wall, cap=white)
    s = p.face((0, 27.7), (0, 0))
    s.wall(0, s.L, -2.5, 8.84, **wall)
    p.place((0, 0, L, 27.7), 10.2)


@front("m506", "lorraine")
def m506(p):
    wall, white = brick(132, 76, 60), stone(212, 206, 192)
    body(p, wall, back=rear())
    f = p.face((0, 0), (7.91, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.5, [("g", 1.7), ("|", 0.14), ("e", 1.7), ("|", 0.14), ("g", 1.7)], dict(frame=(46, 62, 74), stall=paint(46, 62, 74), lights=8, transom=0.9))], 4.6, wall)
    f.blocks([(0.4, L - 0.4, 3.6, 4.35)], 0.1, faces="flrtb", **paint(46, 62, 74))
    holes = spots(3, 1.55, 1.0, L - 1.0, 5.9, 7.9, ends=0.15)
    storey(f, 4.6, 8.7, holes, wall, frame=(212, 206, 194), cols=1, sill=None)
    f.blocks([(1.0, L - 1.0, 5.68, 5.9), (1.0, L - 1.0, 7.9, 8.2)], 0.1, faces="flrtb", **white)
    f.blocks([(a, a + 0.15, 5.9, 7.9) for a in (1.0, L - 1.15)] + [(holes[k][1], holes[k + 1][0], 5.9, 7.9) for k in (0, 1)], 0.06, faces="flr", **white)
    f.blocks([((q[0] + q[1]) / 2 - 0.14, (q[0] + q[1]) / 2 + 0.14, 7.84, 8.34) for q in holes], 0.16, faces="flrtb", **white)
    f.studs(f.row(0.45), 0.2, 8.65, 8.92, 0.1, **wall)
    belt(f, 8.92, 0.14, 0.13, wall)
    f.wall(0, L, 8.7, 9.1, **wall)
    parapet(f, level(L, 9.55), 9.1, wall, cap=white)
    p.place((0, 0, L, 43), 9.8)


@front("m508", "station")
def m508(p):
    wall, white, panel = brick(140, 80, 62), stone(208, 200, 184), paint(198, 192, 178)
    body(p, wall, back=rear(), skip=("front", "left", "right"))
    f = p.face((0, 0), (7.52, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.5, [("g", 1.7), ("g", 1.7), ("e", 1.7)], dict(frame=(48, 50, 52), stall=paint(48, 50, 52), lights=7))], 4.3, wall)
    belt(f, 4.3, 0.36, 0.14, white)
    holes = [(0.8, L - 0.8, y, y + 2.5) for y in (5.1, 8.6)]
    opened(f, holes, 4.6, 12.0, 0.22, **wall)
    for a, b, c, d in holes:
        f.wall(a, b, c, c + 0.75, -0.18, **panel)
        glass(f, a, b, c + 0.75, d, -0.22, 5, 2, (208, 202, 188), use=FLATS, bar=0.055, blinds=0.35)
        f.blocks([(a + (b - a) * k / 5 - 0.05, a + (b - a) * k / 5 + 0.05, c, d) for k in range(1, 5)], -0.1, -0.22, faces="flr", **panel)
    sills(f, holes, white, fine=False)
    lintels(f, holes, white, t=0.22, fine=False)
    cornice(f, 12.0, 0.55, 0.5, white, brackets=0.9)
    parapet(f, level(L, 12.9), 12.55, wall, cap=white)
    f.wall(0, L, 12.0, 12.55, **wall)
    for a, c in (((0.4, 22.5), (0, 0)), ((L, 0), (8.1, 22.5))):
        s = p.face(a, c)
        s.wall(0, s.L, -2.5, 12.35, **wall)
    p.place((0, 0, 8.2, 27.6), 13.2)


@front("m510", "station")
def m510(p):
    white, trim = brick(204, 200, 188), stone(188, 182, 168)
    body(p, brick(150, 112, 92), back=rear())
    f = p.face((0, 0), (7.82, 0))
    L = f.L
    ground(f, [(0.6, L - 0.6, 3.5, [("g", 1.7), ("e", 1.7), ("g", 1.7)], dict(frame=(40, 42, 44), stall=white, lights=7))], 4.5, white)
    fascia(f, 0.9, L - 0.9, 3.65, 4.3, paint(40, 42, 44), "VIBE & DIME", paint(224, 210, 180), 0.36, "righteous", glow=0.008)
    holes = spots(3, 1.35, 0, L, 5.6, 7.8, ends=0.9)
    storey(f, 4.5, 8.8, holes, white, frame=(48, 50, 50), sill=trim, head=None)
    for y in (4.75, 8.35, 8.6):
        belt(f, y, 0.08, 0.04, trim, fine=True)
    parapet(f, stepped(L, 9.55, [(0, 0), (1.2, 0.3), (2.4, 0.65), (L - 2.4, 0.3), (L - 1.2, 0)]), 8.8, white, cap=trim)
    diamonds(f, (L / 2,), 9.4, 0.28, 0.03, tone(trim, 0.8))
    p.place((0, 0, L, 27.7), 10.3)


@front("m514", "station")
def m514(p):
    wall = brick(134, 88, 70)
    body(p, wall, back=rear(), lip=0.15)
    f = p.face((0, 0), (7.17, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.1, [("g", 1.7), ("d", 1.0), ("g", 1.7), ("g", 1.7)], dict(frame=(56, 50, 46), stall=wall, transom=0.5))], 3.6, wall)
    f.wall(0, L, 3.6, 5.45, **wall)
    pent(f, 3.7, 1.7, 1.25, paint(58, 54, 52), 0.0, L)
    f.blocks([(0, L, 5.4, 5.62)], 0.05, -0.3, faces="flrtb", **paint(58, 54, 52))
    p.place((0, 0, L, 24.8), 5.8)


@front("m516", "station")
def frank_james_hotel(p):
    """A small hotel of 1913 whose front is faced with pale ashlar."""
    pale, trim = stone(196, 186, 162), stone(208, 200, 180)
    body(p, brick(146, 104, 84), back=rear())
    f = p.face((0, 0), (6.94, 0))
    L = f.L
    ground(f, [(0.6, 4.6, 3.4, [("g", 1.7), ("e", 1.6), ("g", 1.4)], dict(frame=(78, 84, 80), stall=paint(78, 84, 80), lights=5)), (5.2, 6.4, 3.0, [("d", 1)], dict(frame=(78, 84, 80), transom=0.6, depth=0.5))], 4.3, pale)
    belt(f, 4.3, 0.24, 0.14, trim)
    holes = [(0.8, 3.1, 5.3, 7.3), (L - 3.1, L - 0.8, 5.3, 7.3)]
    storey(f, 4.3, 8.3, holes, pale, frame=(80, 84, 82), cols=3, rows=2, sill=trim, head=trim)
    f.sheet(shapely.MultiPolygon([box(s - 0.17, 7.85, s + 0.17, 8.15) for s in (1.95, L / 2, L - 1.95)]), 0.02, fine=True, **IRON)
    cornice(f, 8.4, 0.35, 0.32, trim, dentils=0.22)
    f.wall(0, L, 8.3, 8.8, **pale)
    parapet(f, peak(L, 9.05, 0.65, 0.9, L - 0.9, 0.1), 8.8, pale, cap=trim)
    f.blocks([(L / 2 - 1.15, L / 2 + 1.15, 8.82, 9.22)], 0.07, faces="flrtb", **trim)
    f.text("FRANK JAMES 1913", L / 2, 8.93, 0.18, 0.075, "cinzel", fine=True, color=(120, 108, 88), mat=STONE, depth=0.01, wide=2.1)
    p.place((0, 0, L, 24.8), 9.8)


@front("m518", "station")
def wevl(p):
    wall, white = brick(96, 62, 54), stone(212, 206, 192)
    body(p, wall, back=rear(), skip=("front", "left"))
    p.face((0, 24.7), (0, 0)).wall(0, 24.7, -2.5, 8.1, **wall)
    f = p.face((0, 0), (7.42, 0))
    L = f.L
    frame = (212, 206, 194)
    ground(f, [(0.5, L - 0.5, 3.4, [("g", 1.7), ("e", 1.7), ("g", 1.7)], dict(frame=frame, stall=paint(*frame), lights=7))], 4.3, wall)
    fascia(f, 0.5, L - 0.5, 3.5, 4.2, paint(212, 206, 194), "WEVL 89.9 FM", paint(166, 40, 38), 0.4, "alfa-slab-one", glow=0.008)
    holes = [(L / 2 - 1.55, L / 2 + 1.55, 5.3, 7.6)]
    storey(f, 4.3, 8.5, holes, wall, frame=frame, cols=3, sill=None)
    a, b, c, d = holes[0]  # white surround with ears
    f.blocks([(a - 0.24, a, c, d), (b, b + 0.24, c, d), (a - 0.42, b + 0.42, d, d + 0.3), (a - 0.42, b + 0.42, c - 0.2, c)], 0.09, faces="flrtb", **white)
    for s in (1.05, L - 1.05):  # small round-headed niches
        g = arch_shape(s, 0.5, 5.9, 7.2, 0.25, 6)
        f.sheet(g, 0.012, fine=True, **tone(wall, 0.45))
        f.hood(g, 0.12, 0.05, above=5.9, fine=True, **white)
    belt(f, 8.5, 0.16, 0.12, white)
    parapet(f, stepped(L, 9.25, [(0, 0.12), (0.8, 0), (L - 0.8, 0.12)]), 8.5, wall, cap=white)
    p.place((0, 0, L, 24.7), 9.5)


@front("m520", "station")
def m520(p):
    wall, white = brick(138, 80, 62), stone(212, 206, 192)
    body(p, wall, back=rear(), skip=("front", "left", "right"))
    f = p.face((0, 0), (7.36, 0))
    L = f.L
    black = paint(32, 32, 34)
    ground(f, [(0.7, L - 0.7, 3.4, [("g", 1.7), ("e", 1.6), ("g", 1.7)], dict(frame=(32, 32, 34), stall=black, lights=6))], 4.4, wall)
    fascia(f, 0.7, L - 0.7, 3.5, 4.2, black, "SOUTH MAIN SUSHI", paint(214, 60, 44), 0.34, "righteous", glow=0.01)
    belt(f, 4.4, 0.2, 0.12, white)
    k = np.arange(20)
    f.blocks([(0 if s == 0 else L - (0.55 if i % 2 == 0 else 0.34), (0.55 if i % 2 == 0 else 0.34) if s == 0 else L, 4.6 + i * 0.42, 4.6 + i * 0.42 + 0.36) for i in k for s in (0, 1)], 0.07, faces="flrtb", **white)
    low = spots(3, 1.1, 0.5, L - 0.5, 5.5, 7.5)
    storey(f, 4.4, 8.4, low, wall, frame=(210, 204, 190), sill=None)
    for a, b, c, d in low:
        f.blocks([(a - 0.17, a, c, d), (b, b + 0.17, c, d), (a - 0.3, b + 0.3, d, d + 0.26), (a - 0.3, b + 0.3, c - 0.18, c)], 0.08, faces="flrtb", **white)
    C = [(q[0] + q[1]) / 2 for q in low]
    rounds(f, C, 1.1, 10.55, 8.4, 12.4, 9.1, 0.2, wall, dict(rows=2, frame=(210, 204, 190), use=FLATS, blinds=0.4), ring=0.24, out=0.08, look=white, imposts=False)
    f.blocks([(C[0] - 0.85, C[0] - 0.55, 10.4, 10.58), (C[0] + 0.55, C[1] - 0.55, 10.4, 10.58), (C[1] + 0.55, C[2] - 0.55, 10.4, 10.58), (C[2] + 0.55, C[2] + 0.85, 10.4, 10.58)], 0.12, faces="flrtb", **white)
    sills(f, [(c - 0.55, c + 0.55, 9.1, 10) for c in C], white, fine=False)
    cornice(f, 12.4, 0.5, 0.42, white, dentils=0.24)
    f.wall(0, L, 12.4, 13.2, **wall)
    parapet(f, bow(L, 13.75, 0.5, 8, 0.6, L - 0.6), 13.2, wall, cap=white)
    for a, c in (((0, 31), (0, 0)), ((L, 0), (7.3, 31))):
        s = p.face(a, c)
        side_windows(s, 0, s.L, (9.5,), 6, 0.95, 1.7, wall, foot=-2.5, top=12.6)
    p.place((0, 0, L, 31), 14.3)


@front("m522", "station")
def m522(p):
    wall, white = brick(148, 96, 74), stone(212, 206, 194)
    body(p, wall, back=rear())
    f = p.face((0, 0), (7.2, 0))
    L = f.L
    frame = (212, 206, 194)
    ground(f, [(0.8, L - 0.8, 3.3, [("g", 1.7), ("d", 1.0), ("g", 1.7)], dict(frame=frame, stall=paint(*frame), lights=6))], 4.0, wall)
    f.blocks([(0.5, 0.8, -1.5, 3.6), (L - 0.8, L - 0.5, -1.5, 3.6), (0.5, L - 0.5, 3.3, 4.0)], 0.1, faces="flrtb", **paint(*frame))
    f.text("SIR SAMUEL'S", L / 2, 3.46, 0.36, 0.11, "cinzel", fine=True, color=(60, 50, 44), mat=PAINT, depth=0.03)
    parapet(f, level(L, 5.25), 4.0, wall, cap=white)
    f.studs(f.row(0.36), 0.16, 4.75, 4.95, 0.07, **wall)
    p.place((0, 0, L, 17.7), 5.5)


@front("m524", "station")
def m524(p):
    wall, white = brick(142, 90, 72), stone(212, 206, 194)
    body(p, wall, back=rear())
    f = p.face((0, 0), (16.43, 0))
    L = f.L
    dark = dict(frame=(44, 44, 46), stall=paint(44, 44, 46), lights=6, transom=0.9)
    ground(f, [(0.6, 5.3, 3.5, [("g", 1.7), ("e", 1.7), ("g", 1.4)], dark), (5.85, 10.55, 3.5, [("g", 1.6), ("D", 1.7), ("g", 1.6)], dark), (11.1, L - 0.6, 3.5, [("g", 1.4), ("e", 1.7), ("g", 1.7)], dark)], 4.1, wall)
    f.blocks([(0, L, 3.7, 4.6)], 0.12, faces="flrtb", **white)
    f.text("MEMPHIS ESCAPE ROOMS", L / 2, 3.95, 0.42, 0.13, "bebas-neue", fine=True, color=(130, 34, 34), mat=PAINT, depth=0.03, light=0.005, prog=WITH_LAMPS)
    parapet(f, stepped(L, 5.45, [(0, 0.2), (0.6, 0), (5.4, 0.2), (5.8, 0), (10.6, 0.2), (11.0, 0), (L - 0.6, 0.2)]), 4.1, wall, cap=white)
    p.place((0, 0, L, 17.2), 5.8)


@front("m530", "station")
def m530(p):
    wall, white = brick(136, 84, 66), stone(212, 206, 194)
    body(p, wall, back=rear(), skip=("front", "right"))
    f = p.face((0, 0), (6.97, 0))
    L = f.L
    green = paint(38, 70, 60)
    ground(f, [(0.5, L - 0.5, 3.4, [("g", 1.7), ("g", 1.7), ("e", 1.7)], dict(frame=(38, 70, 60), stall=green, lights=7))], 4.1, wall)
    f.blocks([(0.3, L - 0.3, 3.5, 4.5)], 0.08, faces="flrtb", **green)
    frame_of_brick(f, 0.3, L - 0.3, 3.5, 4.5, 0.12, 0.12, **white)
    f.text("530 SOUTH MAIN", L / 2, 3.82, 0.34, 0.09, "josefin-sans", fine=True, color=(216, 208, 190), mat=PAINT, depth=0.02)
    parapet(f, stepped(L, 5.8, [(0, 0), (L / 2 - 1.2, 0.35), (L / 2 + 1.2, 0)]), 4.1, wall, cap=white)
    s = p.face((L, 0), (6.9, 17.2))
    ground(s, [(0.6, 3.6, 3.4, [("g", 1.7)], dict(frame=(38, 70, 60), stall=green)), (6.5, 9.5, 3.0, [("g", 1.7)], dict(frame=(38, 70, 60), stall=green, transom=0.5)), (12.5, 13.6, 2.7, [("d", 1)], dict(frame=(38, 70, 60), transom=0.4))], 4.1, wall)
    s.wall(0, s.L, 4.1, 5.48, **wall)
    p.place((0, 0, L, 17.2), 6.2)


# G.E. Patterson Avenue ---------------------------------------------------------------------------------------------------
@front("g106", "station")
def scoops(p):
    wall, trim = brick(150, 96, 74), stone(206, 198, 182)
    body(p, wall, back=rear())
    f = p.face((0, 0), (5.61, 0))
    L = f.L
    pink = paint(196, 128, 126)
    ground(f, [(0.5, L - 0.5, 3.2, [("g", 1.6), ("e", 1.5), ("g", 1.6)], dict(frame=(210, 204, 192), stall=pink, lights=5))], 4.0, wall)
    f.awning(0.4, L - 0.4, 3.2, 1.1, 0.5, (196, 128, 126), 0.2)
    fascia(f, 0.8, L - 0.8, 3.45, 4.0, paint(214, 208, 196), "SCOOPS PARLOR", paint(150, 60, 66), 0.3, "righteous", glow=0.006)
    parapet(f, stepped(L, 5.25, [(0, 0), (L / 2 - 1.1, 0.35), (L / 2 + 1.1, 0)]), 4.0, wall, cap=trim)
    p.place((0, 0, 6.0, 18.5), 5.8)


@front("g116", "station")
def g116(p):
    wall, trim = brick(140, 90, 72), stone(200, 192, 176)
    body(p, wall, back=rear(), pieces=[((0, 0, 13.5, 22.3), 4.54, 0.3)])
    f = p.face((0, 0), (13.5, 0))
    L = f.L
    dark = dict(frame=(48, 50, 52), stall=paint(48, 50, 52), transom=0.6)
    ground(f, [(0.7, 6.3, 3.2, [("g", 1.7), ("e", 1.7), ("g", 1.7)], dark), (7.2, L - 0.7, 3.2, [("g", 1.7), ("e", 1.7), ("g", 1.7)], dark)], 3.9, wall)
    f.blocks([(0.7, 6.3, 3.25, 3.8), (7.2, L - 0.7, 3.25, 3.8)], 0.08, faces="flrtb", **paint(72, 76, 78))
    parapet(f, stepped(L, 4.95, [(0, 0.2), (0.6, 0), (L - 0.6, 0.2)]), 3.9, wall, cap=trim)
    p.place((0, 0, L, 22.3), 5.2)


@front("g124", "station")
def double_js(p):
    wall, trim = matte(134, 132, 126), paint(38, 38, 40)
    body(p, brick(130, 86, 70), back=rear())
    f = p.face((0, 0), (8.06, 0))
    L = f.L
    ground(f, [(0.6, L - 0.6, 3.6, [("G", 1.5), ("D", 1.8), ("G", 1.5), ("G", 1.5)], dict(frame=(38, 38, 40), transom=0.9, lights=6))], 4.4, wall)
    fascia(f, 1.0, L - 1.0, 3.75, 4.5, trim, "DOUBLE J SMOKEHOUSE", paint(214, 60, 40), 0.36, "bowlby-one", glow=0.025)
    holes = spots(3, 1.4, 0, L, 5.1, 6.5, ends=0.9)
    storey(f, 4.4, 7.0, holes, wall, frame=(38, 38, 40), sill=trim, use=SHOP)
    parapet(f, level(L, 7.35), 7.0, wall, cap=trim)
    p.place((0, 0, 8.1, 23.1), 7.6)


@front("vault", "station")
def vault(p):
    wall, trim = matte(142, 138, 130), paint(38, 38, 40)
    body(p, brick(130, 86, 70), back=rear())
    f = p.face((0, 0), (6.75, 0))
    L = f.L
    ground(f, [(0.6, L - 0.6, 3.4, [("G", 1.6), ("D", 1.7), ("G", 1.6)], dict(frame=(38, 38, 40), transom=0.8, lights=5))], 4.3, wall)
    fascia(f, 1.0, L - 1.0, 3.6, 4.2, trim, "THE VAULT", paint(222, 196, 120), 0.36, "limelight", glow=0.02)
    parapet(f, stepped(L, 5.9, [(0, 0), (0.9, 0.3), (L - 0.9, 0)]), 4.3, wall, cap=trim)
    p.place((0, 0, L, 12.6), 6.4)


@front("g136", "station")
def g136(p):
    wall, green = brick(176, 112, 76), paint(38, 78, 60)
    body(p, wall, back=rear(), pieces=[((-0.2, 0, 12.2, 21.6), 4.46, 0.35), ((12.4, 2.0, 16.0, 12.4), 3.11, 0.0)])
    f = p.face((-0.2, 0), (12.2, 0))
    L = f.L
    frame = (206, 200, 186)
    ground(f, [(0.8, 5.6, 3.0, [("g", 1.6), ("d", 1.0), ("g", 1.6)], dict(frame=frame, stall=wall, transom=0.0)), (6.6, 11.6, 3.0, [("g", 1.6), ("d", 1.0), ("g", 1.6)], dict(frame=frame, stall=wall, transom=0.0))], 3.6, wall)
    for a, b in ((0.6, 5.8), (6.4, 11.8)):
        f.awning(a, b, 3.35, 1.2, 0.8, (38, 78, 60), 0.2)
    parapet(f, level(L, 4.85), 3.6, wall, cap=stone(200, 192, 176))
    # Open terrace beside it.
    g = p.face((12.4, 1.9), (16.0, 1.9))
    g.studs((0.1, g.L - 0.1), 0.16, -1.5, 3.1, 0.0, -0.16, faces="flrb", **green)
    railing(p.d, [(*g.plan(0.1), g.low(0.1)), (*g.plan(g.L - 0.1), g.low(g.L - 0.1))], h=1.0, post=1.2, color=(38, 60, 50))
    p.place((-0.2, 0, 12.2, 21.6), 5.0)


@front("g125", "station")
def ge5(p):
    """GE5: five town houses of 2005 with a big window over each door."""
    body(p, matte(172, 160, 140), back=rear(1.6, 2.0), skip=("front",))
    f = p.face((0, 0), (31.91, 0))
    L = f.L
    w = L / 5
    tints = [(186, 172, 146), (164, 120, 92), (196, 186, 164), (150, 132, 112), (186, 172, 146)]
    dark = (52, 54, 56)
    for k in range(5):
        wall = matte(*tints[k])
        a, b = k * w, (k + 1) * w
        y = f.low((a + b) / 2)
        g0 = [(a + 0.6, a + 3.4, y + 0.1, y + 2.6), (a + 4.1, a + 5.3, y + 0.1, y + 2.5)]
        up2 = [(a + 0.7, a + 4.0, 4.1, 7.0), (a + 4.6, a + 5.7, 4.4, 6.6)]
        up3 = [(a + 0.7, a + 4.0, 8.1, 10.4), (a + 4.6, a + 5.7, 8.3, 10.2)]
        opened(f, g0 + up2 + up3, -2, 11.6, 0.3, s0=a, s1=b, **wall)
        f.wall(*g0[0], -0.3, **(paint(110, 106, 100) | {"mat": CORRUGATED}))
        door(f, *g0[1], -0.3, dark)
        for q in up2 + up3:
            glass(f, *q, -0.3, 3 if q[1] - q[0] > 2 else 1, 2, dark, use=FLATS, blinds=0.3)
        f.blocks([(a + 0.5, a + 4.2, 3.86, 4.02)], 0.95, faces="flrtb", **paint(*dark))
        rail = [(*f.plan(a + 0.55, 0), 4.02), (*f.plan(a + 0.55, 0.9), 4.02), (*f.plan(a + 4.15, 0.9), 4.02), (*f.plan(a + 4.15, 0), 4.02)]
        railing(p.d, rail, h=1.0, post=1.8, color=(46, 48, 50), step=0.13)
        parapet(f, [(a, 12.3 + 0.35 * (k % 2)), (b, 12.3 + 0.35 * (k % 2))], 11.6, wall, cap=paint(*dark))
        f.blocks([(b - 0.05, b + 0.05, -1.5, 12.2)], 0.05, faces="flr", **paint(*dark)) if k < 4 else None
    p.place((0, 0, L, 17), 12.8)


@front("g137", "station")
def st_martin(p):
    """Seven floors on the corner of Mulberry and Patterson, a wholesale house once, flats now."""
    wall, white = brick(108, 62, 52), stone(206, 198, 180)
    body(p, wall, skip=("front", "left", "right"), pieces=[((0, 0, 15.9, 23.5), 21.67, 0.3), ((0.6, 23.5, 15.2, 43.0), 21.2, 0.3), ((0.6, 43.0, 15.2, 52.9), 20.76, 0.3)])
    f = p.face((0, 0), (15.93, 0))
    L = f.L
    floors = [5.6, 9.3, 13.0, 16.7]
    ground(f, [(1.0, 5.4, 3.6, [("g", 1.6), ("g", 1.6)], dict(frame=(52, 54, 54), stall=white, lights=4)), (5.9, L - 5.9, 3.6, [("G", 1), ("D", 1.7), ("G", 1)], dict(frame=(52, 54, 54), depth=1.0)), (L - 5.4, L - 1.0, 3.6, [("g", 1.6), ("g", 1.6)], dict(frame=(52, 54, 54), stall=white, lights=4))], 4.5, white)
    for s in (5.65, L - 5.65):  # portico in stone
        f.blocks([(s - 0.4, s + 0.4, -1.5, 3.9)], 0.35, faces="flr", **white)
    f.blocks([(5.1, L - 5.1, 3.9, 4.5)], 0.5, faces="flrtb", **white)
    belt(f, 4.5, 0.5, 0.18, white)
    holes = [q for y in floors[:3] for q in spots(4, 2.1, 0, L, y, y + 2.3, ends=1.1)]
    storey(f, 4.5, 16.0, holes, wall, frame=(196, 190, 176), cols=2, sill=white, head=white)
    C = [(q[0] + q[1]) / 2 for q in spots(4, 2.1, 0, L, 0, 1, ends=1.1)]
    rounds(f, C, 2.1, 18.2, 16.0, 20.4, 16.7, 0.2, wall, dict(cols=2, rows=2, frame=(196, 190, 176), use=FLATS, blinds=0.35), ring=0.3, out=0.08, look=tone(wall, 1.2), key=0.26)
    belt(f, 20.4, 0.3, 0.16, white)
    f.wall(0, L, 20.4, 21.2, **wall)
    parapet(f, stepped(L, 21.95, [(0, 0.2), (1.0, 0), (L - 1.0, 0.2)]), 21.2, wall, cap=white)
    # Long sides: nine bays of double windows and iron fire stairs.
    for a, c, stair in (((15.9, 0), (15.2, 52.9), True), ((0.6, 52.9), (0, 0), False)):
        s = p.face(a, c)
        holes = [q for y in (1.4, *floors) for q in spots(9, 2.0, 0, s.L, y, y + 2.1)]
        opened(s, holes, -2.5, 21.6, 0.18, **wall)
        hung(s, holes, -0.18, (196, 190, 176), 2)
        sills(s, holes, white)
        lintels(s, holes, tone(wall, 0.85), fine=True)
        if stair:
            ladder(s, 18.0, 4.2, 5.4, 21.0, 3.7, IRON)
            ladder(s, 41.0, 4.2, 5.4, 21.0, 3.7, IRON)
    p.place((0, 0, 15.9, 52.9), 22.4)


@front("g153", "station")
def g153(p):
    wall, trim = brick(168, 176, 164), stone(196, 196, 182)
    body(p, wall, back=rear())
    f = p.face((0, 0), (6.02, 0))
    L = f.L
    ground(f, [(0.5, 4.2, 3.3, [("g", 1.7), ("g", 1.7)], dict(frame=(60, 66, 64), stall=wall, transom=0.6)), (4.6, 5.6, 2.9, [("d", 1)], dict(frame=(60, 66, 64), transom=0.5))], 4.2, wall)
    storey(f, 4.2, 7.9, spots(5, 0.78, 0, L, 5.2, 7.1), wall, frame=(214, 210, 200), sill=trim, head=trim)
    f.studs(f.row(0.36), 0.16, 7.7, 7.92, 0.08, **wall)
    parapet(f, level(L, 8.55), 7.9, wall, cap=trim)
    p.place((0, 0, 11.2, 30.8), 9.8)


@front("g154", "station")
def desoto_lofts(p):
    wall, cream = brick(140, 78, 60), stone(210, 200, 174)
    body(p, wall, back=rear(1.6, 2.0), skip=("front",))
    f = p.face((0, 0), (14.95, 0))
    L = f.L
    blue = paint(52, 84, 120)
    y = f.low(L / 2)
    shops = [(0.8, 4.6), (10.35, 14.15)]
    opened(f, [(a, b, y + 0.9, 3.3) for a, b in shops] + [(6.6, 8.35, y - 0.2, 2.9)], -2, 4.2, 0.25, **wall)
    for a, b in shops:
        glass(f, a, b, y + 0.9, 3.3, -0.25, 3, 2, (206, 198, 180), use=OFFICE)
    door(f, 6.6, 8.35, y + 0.02, 2.9, -0.25, leaves=2, solid=blue)
    f.blocks([(5.95, 6.5, -1.5, 3.2), (8.45, 9.0, -1.5, 3.2), (5.75, 9.2, 3.2, 3.9)], 0.22, faces="flrtb", **paint(212, 206, 194))
    belt(f, 4.2, 0.2, 0.12, cream)
    holes = [q for y0 in (5.1, 8.6) for q in spots(5, 1.7, 0, L, y0, y0 + 2.1, ends=0.9)]
    storey(f, 4.2, 11.7, holes, wall, frame=(208, 202, 188), cols=2, sill=cream, head=cream)
    f.blocks([(a, b, 7.75, 8.25) for a, b, c, d in holes if c < 6], 0.05, faces="flrtb", **cream)
    f.studs(f.row(0.5), 0.24, 11.7, 12.1, 0.14, **wall)
    belt(f, 12.1, 0.18, 0.2, wall)
    f.wall(0, L, 11.7, 12.3, **wall)
    parapet(f, stepped(L, 12.8, [(0, 0.25), (1.0, 0), (L / 2 - 1.8, 0.35), (L / 2 + 1.8, 0), (L - 1.0, 0.25)]), 12.3, wall, cap=cream)
    p.place((0, 0, 15.0, 30.4), 13.2)


@front("g78", "station")
def five_spot(p):
    wall, trim = brick(146, 98, 76), stone(198, 190, 172)
    body(p, wall, back=rear(), skip=("front", "left"))
    f = p.face((0, 0), (6.09, 0))
    L = f.L
    red = paint(132, 38, 32)
    ground(f, [(0.5, L - 0.5, 3.2, [("g", 1.7), ("d", 1.0), ("g", 1.7)], dict(frame=(132, 38, 32), stall=red, lights=5))], 4.1, wall)
    fascia(f, 0.5, L - 0.5, 3.35, 4.0, red, "THE FIVE SPOT", paint(226, 210, 170), 0.34, "bowlby-one", glow=0.01)
    storey(f, 4.1, 8.4, spots(2, 1.0, 0, L, 5.1, 7.0, ends=1.0), wall, sill=trim, head=trim)
    f.studs(f.row(0.4), 0.18, 8.4, 8.65, 0.1, **wall)
    f.wall(0, L, 8.4, 8.75, **wall)
    parapet(f, stepped(L, 9.1, [(0, 0), (L / 2 - 1.2, 0.2), (L / 2 + 1.2, 0)]), 8.75, wall, cap=trim)
    flanks(p, wall, [((-0.1, 30.4), (0, 0))], (1.6, 5.1), 6, top=8.7)
    p.place((0, 0, L, 30.4), 9.4)


@front("g80", "station")
def havenhaus(p):
    wall, trim = paint(198, 192, 178), stone(206, 198, 182)
    body(p, brick(150, 104, 84), back=rear())
    f = p.face((0, 0), (5.69, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.2, [("g", 1.6), ("e", 1.6), ("g", 1.6)], dict(frame=(62, 76, 74), stall=paint(62, 76, 74), lights=5))], 3.9, wall)
    f.text("HAVENHAUS", L / 2, 3.4, 0.32, 0.03, "josefin-sans", fine=True, color=(62, 76, 74), mat=PAINT, depth=0.03)
    parapet(f, stepped(L, 5.15, [(0, 0), (L / 2 - 1.1, 0.3), (L / 2 + 1.1, 0)]), 3.9, wall, cap=trim)
    p.place((0, 0, L, 30.4), 5.6)


# South of the station ------------------------------------------------------------------------------------------------------
@front("m574", "station")
def m574(p):
    wall, trim = paint(190, 182, 166), stone(168, 162, 150)
    body(p, brick(166, 150, 132), back=rear(), skip=("front", "left"))
    f = p.face((0, 0), (15.81, 0))
    L = f.L
    grey = (74, 80, 84)
    ground(f, [(0.8, 5.2, 3.2, [("g", 1.6), ("g", 1.6)], dict(frame=grey, stall=wall, transom=0.7)), (5.9, 9.9, 3.2, [("g", 1.4), ("D", 1.7), ("g", 1.4)], dict(frame=grey, stall=wall, transom=0.7)), (10.6, L - 0.8, 3.2, [("g", 1.6), ("g", 1.6)], dict(frame=grey, stall=wall, transom=0.7))], 4.0, wall)
    belt(f, 4.0, 0.14, 0.08, trim)
    parapet(f, stepped(L, 4.9, [(0, 0.2), (0.7, 0), (L / 2 - 2, 0.25), (L / 2 + 2, 0), (L - 0.7, 0.2)]), 4.0, wall, cap=trim)
    flanks(p, brick(166, 150, 132), [((0, 45.7), (0, 0))], (1.9,), 8, 1.6, 1.4, top=4.7)
    p.place((0, 0, L, 45.7), 5.3)


@front("m580", "station")
def central_station_lofts(p):
    """Two brick ranges side by side with a court between them."""
    wall, trim = brick(138, 82, 64), stone(196, 188, 170)
    body(p, wall, back=rear(1.7, 2.1), skip=("front",), pieces=[((-40.4, 0.4, -8.7, 22.4), 10.9, 0.35), ((-8.7, 10.0, 0.0, 14.9), 10.76, 0.3), ((0.0, 0.0, 31.9, 22.2), 10.9, 0.35)])
    for a, b, n, step in ((-40.4, -8.7, 8, 0.4), (0.0, 31.86, 8, 0.0)):
        f = p.face((a, step), (b, step))
        L = f.L
        w = L / n
        holes = []
        for k in range(n):
            c = (k + 0.5) * w
            holes += [(c - 1.25, c + 1.25, y, y + 2.2) for y in (4.9, 8.0 + 0.2)]
            y = f.low(c)
            holes += [(c - 1.25, c + 1.25, y + 0.9, 3.2)] if k not in (2, 5) else [(c - 0.95, c + 0.95, y - 0.3, 2.9)]
        opened(f, holes, -2.0, 10.9, 0.2, **wall)
        for q in holes:
            if q[1] - q[0] > 2:
                hung(f, [q], -0.2, (72, 78, 76), 3, 3, use=FLATS)
            else:
                door(f, q[0], q[1], q[2] + 0.35, q[3], -0.2, (52, 56, 56), leaves=2)
        sills(f, [q for q in holes if q[1] - q[0] > 2], trim)
        f.blocks([(k * w - 0.28, k * w + 0.28, -1.5, 11.2) for k in range(1, n)] + [(0, 0.3, -1.5, 11.2), (L - 0.3, L, -1.5, 11.2)], 0.14, faces="flrt", **wall)
        belt(f, 4.15, 0.18, 0.08, trim)
        parapet(f, stepped(L, 11.6, [(0, 0.3), (w, 0), (3 * w, 0.75), (5 * w, 0), (7 * w, 0.3)]), 10.9, wall, cap=trim)
    p.place((-40.4, 0, 31.9, 22.3), 12.6)


@front("m608", "station")
def m608(p):
    wall, trim = paint(204, 198, 184), stone(196, 190, 176)
    body(p, brick(168, 152, 136), back=rear(), pieces=[((0, 0, 9.6, 13.0), 5.03, 0.3), ((0, 13.0, 9.6, 31.3), 4.34, 0.2)])
    f = p.face((0, 0), (9.6, 0))
    L = f.L
    ground(f, [(0.7, 4.3, 3.2, [("g", 1.7), ("g", 1.7)], dict(frame=(56, 60, 62), stall=wall)), (5.2, L - 0.7, 3.2, [("e", 1.6), ("g", 1.7)], dict(frame=(56, 60, 62), stall=wall))], 4.0, wall)
    f.studs(f.row(0.62), 0.16, 4.3, 5.3, 0.07, **wall)
    f.sheet(shapely.MultiPolygon([box(s - 0.24, 4.7, s + 0.24, 4.95) for s in f.row(1.9)]), 0.08, fine=True, **IRON)
    parapet(f, level(L, 6.05), 4.0, wall, cap=trim)
    p.place((0, 0, 9.8, 31.3), 6.4)


@front("m612", "station")
def m612(p):
    wall, white = brick(136, 82, 64), stone(210, 204, 190)
    body(p, wall, back=rear(), skip=("front", "left"))
    p.face((0.8, 31.5), (0, 0)).wall(0, 31.5, -2, 9.0, **wall)
    f = p.face((0, 0), (5.92, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.4, [("g", 1.6), ("e", 1.6), ("g", 1.6)], dict(frame=(56, 74, 84), stall=paint(56, 74, 84), lights=5))], 4.2, wall)
    f.blocks([(0.4, L - 0.4, 3.5, 4.1)], 0.08, faces="flrtb", **paint(56, 74, 84))
    C = np.linspace(1.15, L - 1.15, 3)
    rounds(f, C, 1.0, 6.7, 4.2, 8.4, 5.2, 0.2, wall, dict(rows=2, frame=(208, 202, 190), use=FLATS, blinds=0.4), ring=0.24, out=0.07, look=white, imposts=True)
    sills(f, [(c - 0.5, c + 0.5, 5.2, 7) for c in C], white)
    belt(f, 8.3, 0.14, 0.1, wall)
    parapet(f, stepped(L, 9.1, [(0, 0), (1.3, 0.3), (2.1, 0.6), (L - 2.1, 0.3), (L - 1.3, 0)]), 8.4, wall, cap=white)
    p.place((0, 0, 7.0, 45.6), 9.9)


@front("m618", "station")
def monster_market(p):
    wall, trim = brick(158, 108, 84), stone(196, 188, 172)
    # One storey along the street with a roof garden on it, the upper floor set back round a light court.
    E = 17.48
    low = [(0, 0), (E, 0), (E, 14.6), (11.5, 14.6), (11.5, 10.6), (4.7, 10.6), (4.7, 12.4), (0, 12.4)]
    high = [(4.7, 10.6), (11.5, 10.6), (11.5, 14.6), (E, 14.6), (E, 31.0), (16.6, 31.0), (16.6, 36.5), (11.5, 36.5), (11.5, 38.0), (4.7, 38.0)]
    behind = [(4.7, 38.0), (11.5, 38.0), (11.5, 36.5), (16.6, 36.5), (16.6, 31.0), (E, 31.0), (E, 45.64), (0, 45.64), (0, 41.4), (4.7, 41.4)]
    body(p, wall, back=rear(), skip=("front", "right"), pieces=[(low, 3.8, 0.5), (high, 8.1, 0.16), ((0, 12.4, 4.7, 22.3), 8.15, 0.2), ((0, 25.7, 4.7, 41.4), 7.9, 0.16), ((0, 22.3, 0.35, 25.7), 8.1, 0.3), (behind, 3.78, 0.2)], things=False)
    house(p.b, rect(5.0, 33.5, 11.4, 38.0), 7.9, 9.2, paint(150, 150, 146), (160, 158, 152), 0.08)
    p.b.box(up((5.0, 14.4), 9.1), (0.5, 2.2, 8.0), skip=("-y",), **wall)
    unit(p, 13.8, 18.2, 2.2, 2.2, 8.1, 8.7)
    garden = [p.face((4.7, 10.6), (11.5, 10.6)), p.face((11.5, 14.6), (E, 14.6)), p.face((0, 12.4), (4.7, 12.4)), p.face((11.5, 10.6), (11.5, 14.6))]
    for k, g in enumerate(garden):
        glass(g, g.L * 0.18, g.L * 0.82, 3.9, 6.5, 0.02, (4, 4, 2, 2)[k], 1, (44, 48, 48), use=FLATS, blinds=0.3)
    lid(p.b, rect(5.4, 2.2, 15.6, 10.2), 3.86, **wood(120, 96, 70))
    for r in ((0.6, 0.9, 3.8, 11.8), (5.0, 0.9, E - 0.6, 1.7), (15.9, 2.4, E - 0.5, 13.6)):
        p.b.box(up(((r[0] + r[2]) / 2, (r[1] + r[3]) / 2), 4.02), (r[2] - r[0], 0.44, r[3] - r[1]), skip=("-y",), color=(74, 92, 48), mat=PLANTING)
    f = p.face((0, 0), (E, 0))
    L = f.L
    w = L / 3
    green = paint(74, 118, 66)
    ground(f, [(k * w + 0.55, (k + 1) * w - 0.55, 3.1, b, dict(frame=(54, 58, 56), stall=wall, transom=0.5)) for k, b in enumerate(([("g", 1.6), ("g", 1.6), ("g", 1.6)], [("g", 1.5), ("D", 1.7), ("g", 1.5)], [("g", 1.6), ("e", 1.6), ("g", 1.6)]))], 3.7, wall)
    fascia(f, w + 0.3, 2 * w - 0.3, 3.2, 4.0, green, "MEMPHIS MONSTER MARKET", paint(226, 220, 196), 0.34, "chango", glow=0.01)
    parapet(f, level(L, 4.6), 3.7, wall, cap=trim)
    f.blocks([(s - 0.3, s + 0.3, -1.5, 5.2) for s in (0.3, w, 2 * w, L - 0.3)], 0.14, -0.32, faces="flrbt", **wall)
    flanks(p, wall, [((E, 0), (E, 14.6))], (1.6,), 4, 1.5, 1.6, top=4.3)
    flanks(p, wall, [((E, 14.6), (E, 31.0))], (1.6, 5.2), 4, 1.5, 1.6, top=8.26)
    flanks(p, wall, [((E, 31.0), (E, 45.64))], (1.6,), 3, 1.5, 1.6, top=3.98)
    p.place((0, 0, L, 45.6), 8.4)
