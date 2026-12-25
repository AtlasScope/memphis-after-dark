"""South Main from Dr. Martin Luther King Jr. Avenue to Talbot, house by house.

Who built what and the division of the fronts follow the National Register survey of 1982; heights and outlines are measured,
colours of the west side of the street are careful guesses, for no aerial picture shows those walls.
"""
from southmain.kit import *  # noqa: F403
from southmain.paintings import arrows, faded, pixels
from southmain.row import body, front, rear, side_windows

TILE = paint(118, 62, 44)


# West side, south to north as one looks at it -----------------------------------------------------------------------
@front("m263")
def adler(p):
    wall = brick(126, 72, 58)
    left, right = (-16.05, 0, -3.7, 34.9), (-0.5, 0, 11.04, 34.9)
    body(p, wall, pieces=[(left, 13.46, 0.3), (right, 13.98, 0.3), ((-3.7, 5.5, -0.5, 34.9), 13.3, 0.3)], skip=("front", "left"), back=rear())
    f = p.face((-16.05, 0), (-3.7, 0))
    L = f.L
    white = paint(208, 204, 194)
    trim = stone(202, 194, 176)
    white_frame = dict(frame=(206, 202, 192), stall=white)
    ground(f, [(0.9, 4.3, 3.7, [("g", 2.2), ("d", 1.1)], white_frame), (4.7, 7.7, 3.7, [("g", 1), ("g", 1)], white_frame), (8.1, L - 0.9, 3.7, [("d", 1.1), ("g", 2.2)], white_frame)], 4.3, wall)
    belt(f, 4.3, 0.35, 0.12, trim)
    three = spots(3, 3.0, 0, L, 5.6, 7.7, ends=0.85)
    storey(f, 4.3, 8.6, three, wall, cols=3, head=trim, sill=trim)
    three = spots(3, 3.0, 0, L, 9.4, 11.4, ends=0.85)
    storey(f, 8.6, 12.4, three, wall, cols=3, head=trim, sill=trim)
    belt(f, 12.4, 0.22, 0.14, trim)
    parapet(f, bow(L, 14.3, 0.9, s0=L / 2 - 2.2, s1=L / 2 + 2.2), 12.4, wall, cap=trim)
    frame_of_brick(f, L / 2 - 1.7, L / 2 + 1.7, 13.0, 14.3, 0.14, 0.05, **trim)
    # North block, banded in brick, with arched windows on the second floor.
    g = p.face((-0.5, 0), (11.04, 0))
    L = g.L
    ground(g, [(0.8, 5.2, 3.7, [("g", 2), ("d", 1), ("g", 1.4)], dict(frame=(58, 56, 52))), (6.0, L - 0.8, 3.7, [("g", 1.5), ("D", 1.7), ("g", 1.5)], dict(frame=(58, 56, 52)))], 4.3, wall)
    belt(g, 4.3, 0.3, 0.12, trim)
    S = [(q[0] + q[1]) / 2 for q in spots(7, 0.95, 0, L, 0, 0, ends=0.75)]
    rounds(g, S, 0.95, 7.1, 4.3, 8.6, 5.5, 0.2, wall, dict(cols=1, rows=2, frame=(206, 202, 192), use=FLATS, blinds=0.4), ring=0.22, out=0.05, look=tone(wall, 1.25), key=0.2)
    sills(g, [(s - 0.5, s + 0.5, 5.5, 7) for s in S], trim)
    storey(g, 8.6, 12.4, [(s - 0.48, s + 0.48, 9.4, 11.3) for s in S], wall, head=trim, sill=trim)
    for y in (4.9, 5.25, 7.9, 8.25, 8.6, 8.95, 11.75, 12.1):
        belt(g, y, 0.08, 0.03, tone(wall, 0.8), fine=True)
    belt(g, 12.4, 0.22, 0.14, trim)
    parapet(g, bow(L, 14.5, 0.8, s0=L / 2 - 2, s1=L / 2 + 2), 12.4, wall, cap=trim)
    frame_of_brick(g, L / 2 - 1.5, L / 2 + 1.5, 13.1, 14.4, 0.14, 0.05, **trim)
    # The court between them has a small gate and the door of the flats.
    p.face((-0.5, 5.5), (-0.5, 0)).wall(0, 5.5, -1.5, 14.28, **wall)
    c = p.face((-3.7, 0), (-0.5, 0))
    railing(p.d, [(*c.plan(s, -0.2), c.low(s)) for s in (0, c.L)], h=2.1, post=1.6, color=(36, 37, 38), step=0.14)
    e = p.face((-3.7, 5.48), (-0.5, 5.48))
    door(e, 1.0, 2.2, e.low(1), e.low(1) + 2.3, 0.03, (60, 44, 36))
    # South side: pairs of windows under brick arches, seen across the car park.
    s = p.face((-16.05, 34.9), (-16.05, 0))
    side_windows(s, 0, s.L, (1.6, 5.6, 9.4), 12, 1.0, 1.9, wall, foot=-2.0, top=13.76, head=tone(wall, 1.15))
    p.place((-16.05, 0, 11.04, 34.9), 15.2)


@front("m275")
def m275(p):
    wall, trim = brick(150, 138, 122), stone(188, 182, 168)
    body(p, brick(138, 92, 76), back=rear())
    f = p.face((0, 0), (7.07, 0))
    ground(f, [(0.55, 3.4, 3.2, [("g", 1.6), ("d", 1.0)], dict(frame=(52, 50, 47), stall=wall)), (3.9, 6.5, 3.2, [("g", 1)], dict(frame=(52, 50, 47), stall=wall))], 4.2, wall)
    belt(f, 3.45, 0.14, 0.07, trim)
    belt(f, 4.2, 0.12, 0.08, trim)
    parapet(f, stepped(f.L, 5.55, [(0, 0.25), (0.6, 0), (f.L - 0.6, 0.25)]), 4.2, wall, cap=trim)
    frame_of_brick(f, 1.0, f.L - 1.0, 4.55, 5.25, 0.1, 0.04, **wall)
    p.place((0, 0, 7.07, 31.2), 5.9)


@front("m285")
def cogic_books(p):
    wall, band = brick(140, 108, 84), paint(70, 60, 52)
    body(p, wall, skip=("front",), lip=0.1)
    f = p.face((0, 0), (27.38, 0))
    L = f.L
    glassy = dict(frame=(70, 62, 54), transom=0.0, riser=0.3, depth=0.5)
    ground(f, [(0.9, 8.6, 3.1, [("G", 1)] * 3, glassy), (10.1, 17.2, 3.1, [("G", 1.4), ("G", 1.4), ("D", 1.9), ("G", 1.4), ("G", 1.4)], glassy | dict(depth=1.8)), (18.7, L - 0.9, 3.1, [("G", 1)] * 3, glassy)], 3.4, wall)
    f.blocks([(-0.05, L + 0.05, 3.4, 5.45)], 0.45, -0.3, faces="flrtb", **band)
    f.studs(f.row(0.45), 0.05, 3.42, 5.4, 0.48, 0.45, faces="flr", **tone(band, 1.12))
    f.text("CHURCH OF GOD IN CHRIST", L / 2, 4.55, 0.42, 0.49, "archivo-black", fine=True, color=(222, 216, 200), mat=PAINT, depth=0.05)
    f.text("BOOKSTORE", L / 2, 3.8, 0.42, 0.49, "archivo-black", fine=True, color=(222, 216, 200), mat=PAINT, depth=0.05)
    p.place((0, 0, L, 10.2), 5.6)


@front("m299")
def pearls(p):
    wall, trim = brick(122, 74, 60), paint(52, 70, 66)
    body(p, wall, back=rear(), skip=("front", "right"))
    f = p.face((0, 0), (13.36, 0))
    L = f.L
    bay = L / 6
    ground(f, [(0.3, L - 0.3, 3.4, [("g", 1), ("|", 0.12), ("e", 1), ("|", 0.12), ("g", 1), ("|", 0.12), ("g", 1), ("|", 0.12), ("d", 0.6), ("g", 0.4), ("|", 0.12), ("g", 1)], dict(frame=(38, 48, 46), stall=trim, lights=12, riser=0.6))], 4.0, wall)
    for k in range(7):
        post(f, min(max(k * bay, 0.16), L - 0.16), 0.24, f.lowest(0, L) - 0.4, 3.42, 0.1, trim)
    f.blocks([(0, L, 3.42, 4.0)], 0.12, 0.0, faces="flrtb", **trim)
    f.text("PEARL'S OYSTER HOUSE", L / 2, 3.53, 0.34, 0.13, "limelight", fine=True, color=(232, 224, 200), mat=PAINT, depth=0.03, light=0.03, prog=WITH_LAMPS)
    f.wall(0, L, 4.0, 5.2, 0.0, **wall)
    pent(f, 4.35, 0.75, 0.85, paint(92, 84, 76), soffit=(110, 100, 84))
    parapet(f, level(L, 5.55), 5.0, wall, cap=tone(PALE, 0.9))
    hanging(f, 0.5, 4.5, 6.6, 1.5, paint(24, 48, 58), ["Pearl's", "OYSTER", "HOUSE"], dict(color=(238, 230, 204), mat=PAINT), cap=0.32, font="limelight", glow=0.08, fine=False, rim=paint(214, 178, 92))
    gooseneck(f, [L * k / 6 for k in (1, 3, 5)], 4.05)
    # Long side on Pontotoc: a painted wall with high windows.
    s = p.face((L, 0), (13.2, 27.5))
    side_windows(s, 3.0, s.L, (1.4,), 7, 1.5, 1.7, wall, frame=(60, 66, 62), foot=-2.0, top=5.36, use=SHOP)
    shop = [(0.5, 2.6, 3.3, [("g", 1)], dict(frame=(38, 48, 46), stall=trim))]
    ground(s, shop, 5.36, wall, s0=0, s1=3.0)
    p.place((0, 0, L, 27.5), 5.7)


@front("m303")
def rumba(p):
    wall, dark = matte(186, 172, 146), paint(44, 40, 42)
    body(p, brick(126, 84, 70), pieces=[((1.55, 0, 16.76, 28.0), 5.09, 0.3)], back=rear())
    f = p.face((1.55, 0), (16.76, 0))
    L = f.L
    ground(f, [(0.5, 7.2, 3.2, [("g", 1.6), ("e", 1.7), ("g", 1.6)], dict(frame=(40, 38, 40), stall=dark)), (7.9, L - 0.5, 3.2, [("g", 1.6), ("d", 0.9), ("w", 0.5), ("g", 1.6)], dict(frame=(40, 38, 40), stall=dark))], 4.4, wall)
    fascia(f, 0.5, 7.2, 3.3, 4.05, dark, "CLUB RUMBA", paint(226, 80, 60), 0.4, "righteous", glow=0.12)
    belt(f, 4.4, 0.16, 0.1, tone(wall, 1.1))
    parapet(f, stepped(L, 5.35, [(0, 0.12), (0.5, 0), (L / 2 - 0.3, 0.12), (L / 2 + 0.3, 0), (L - 0.5, 0.12)]), 4.4, wall, cap=tone(wall, 1.12))
    for k in range(6):
        frame_of_brick(f, 0.7 + k * (L - 1) / 6, 0.7 + (k + 0.82) * (L - 1) / 6, 4.68, 5.15, 0.05, 0.025, **tone(wall, 1.08))
    p.place((1.55, 0, 16.76, 28.0), 5.6)


@front("m311")
def m311(p):
    wall, trim, metal_roof = brick(132, 80, 64), stone(196, 186, 166), metal(66, 76, 90, )
    L = 23.45
    dark = matte(64, 72, 84)
    body(p, wall, roof_look=dark, back=rear(1.2, 1.6, frame=(70, 72, 74)), pieces=[
        ((0, 0, L, 6.5), 9.54, 0.35), ((0, 6.5, 6.8, 61.4), 9.8, 0.2), ((6.8, 6.5, 17.8, 18.5), 11.5, 0.05), ((6.8, 18.5, 17.8, 56), 12.3, 0.05), ((6.8, 56, 17.8, 61.4), 10.0, 0.2), ((17.8, 6.5, L, 61.4), 10.1, 0.2)],
        sides={"left": tone(wall, 0.95)}, coping=metal_roof)
    f = p.face((0, 0), (L, 0))
    n, end = 4, 0.55
    bay = (L - end) / n
    shops = [(end + k * bay, (k + 1) * bay, 3.9, [("g", 1.2), ("e" if k in (0, 2) else "g", 1.2), ("g", 1.2)], dict(frame=(44, 46, 48), stall=paint(58, 60, 62), transom=1.0, lights=8)) for k in range(n)]
    ground(f, shops, 4.8, wall)
    for k in range(n):
        f.blocks([(end + k * bay, (k + 1) * bay, 3.95, 4.55)], 0.05, faces="flrtb", **paint(52, 56, 60))
    holes = [(end + k * bay + 0.2, (k + 1) * bay - 0.2, 5.6, 8.2) for k in range(n)]
    opened(f, holes, 4.8, 9.0, 0.25, **wall)
    for a, b, c, d in holes:
        glass(f, a, b, c, d, -0.25, 6, 4, (52, 56, 58), use=OFFICE, bar=0.045, blinds=0.15)
    sills(f, holes, trim, fine=False)
    f.blocks([(k * bay, k * bay + end, -1.5, 9.0) for k in range(n + 1)], 0.16, faces="flrt", **wall)
    diamonds(f, [k * bay + end / 2 for k in range(n + 1)], 8.55, 0.16, 0.18, trim)
    belt(f, 9.0, 0.16, 0.18, trim)
    parapet(f, level(L, 9.85), 9.0, wall, cap=trim)
    fascia(f, end + bay, 2 * bay, 3.98, 4.52, paint(52, 56, 60), "311 SOUTH MAIN", paint(222, 218, 206), 0.3, "oswald", out=0.06)
    # The hall behind is lit through a raised lantern roof with glass on both sides.
    for a, b in (((6.8, 56), (6.8, 6.5)), ((17.8, 6.5), (17.8, 56))):
        m = p.face(a, b)
        m.win(0.5, m.L - 0.5, 10.25, 11.4, 1, 16, dict(w=2.7, h=0.95, recess=0.05, mull=(0.68, 0), frame=(120, 122, 122), use=OFFICE), out=0.04, **paint(120, 124, 128))
    p.place((0, 0, L, 61.4), 12.4)


@front("m321")
def liquor(p):
    wall, band = matte(172, 152, 122), paint(92, 38, 36)
    body(p, tone(wall, 0.9), back=rear())
    f = p.face((0, 0), (24.55, 0))
    L = f.L
    black = dict(frame=(48, 46, 44), stall=tone(wall, 0.8))
    ground(f, [(1.0, 6.6, 3.0, [("g", 1.5), ("d", 1.0), ("g", 1.5)], black), (9.0, 12.4, 3.0, [("g", 1), ("g", 1)], black), (15.2, L - 1.0, 3.0, [("g", 1.4), ("g", 1.4), ("D", 1.6), ("g", 1.4), ("g", 1.4)], black)], 3.3, wall)
    f.wall(0, L, 3.3, 5.5, **wall)
    fascia(f, 15.2, L - 1.0, 3.35, 4.25, band, "MAIN STREET LIQUOR", paint(240, 220, 170), 0.46, "bevan", glow=0.1)
    fascia(f, 1.0, 6.6, 3.35, 4.05, paint(60, 62, 60), "323 SOUTH MAIN", paint(214, 208, 190), 0.3, "oswald")
    belt(f, 5.5, 0.16, 0.1, PALE)
    parapet(f, level(L, 6.45), 5.5, wall, cap=PALE)
    neon(f, "OPEN", 17.2, 2.1, 0.26, (255, 60, 40), 2.5, "josefin-sans", out=-0.2, tube=0.018, curve=3)
    p.place((0, 0, L, 45), 6.6)


@front("m327")
def green_beetle(p):
    wall, white, green = brick(126, 70, 56), stone(212, 206, 192), paint(34, 62, 48)
    body(p, wall, back=rear(), skip=("front", "left"))
    f = p.face((0, 0), (13.4, 0))
    L = f.L
    black = dict(frame=(28, 40, 34), stall=green, lights=6)
    ground(f, [(0.55, 6.3, 3.3, [("g", 1.8), ("e", 1.5), ("g", 1.8)], black), (7.1, L - 0.55, 3.3, [("g", 1.7), ("g", 1.2), ("d", 0.9), ("g", 1.5)], black)], 4.3, wall)
    fascia(f, 0.55, 6.3, 3.4, 4.15, green, "THE GREEN BEETLE", paint(232, 226, 200), 0.36, "limelight", glow=0.05)
    fascia(f, 7.1, L - 0.55, 3.4, 4.15, green)
    belt(f, 4.3, 0.2, 0.14, white)
    C = [1.35, 3.1, 4.85, L - 4.85, L - 3.1, L - 1.35]
    rounds(f, C, 1.25, 7.0, 4.3, 8.5, 5.3, 0.22, wall, dict(cols=1, rows=2, frame=(206, 202, 192), use=FLATS, blinds=0.4), ring=0.26, out=0.08, look=white, key=0.3)
    f.blocks([(0.6, 5.6, 5.12, 5.3), (L - 5.6, L - 0.6, 5.12, 5.3)], 0.14, faces="flrtb", **white)
    cornice(f, 8.35, 0.62, 0.55, paint(196, 190, 176), brackets=0.95, dentils=0.24)
    parapet(f, level(L, 10.15), 8.9, wall, cap=white)
    crest(f, 9.45, "dentil", 0.02, tall=0.28, step=0.3, wide=0.15, s0=0.3, s1=L - 0.3, look=tone(wall, 1.1), deep=0.1)
    # The tavern's sign over the corner door: a green beetle in tubes.
    x, y = 3.4, 2.05
    a = np.linspace(0, 2 * np.pi, 15)
    tubes(f, [(x + 0.3 * np.cos(t), y + 0.2 * np.sin(t)) for t in a], (90, 255, 120), 2.5, 0.015, -0.24)
    tubes(f, [(x, y - 0.2), (x, y + 0.2)], (90, 255, 120), 2.5, 0.012, -0.24)
    for i in (-1, 1):
        for k in (-0.6, 0, 0.6):
            tubes(f, [(x + i * 0.27, y + k * 0.16), (x + i * 0.42, y + k * 0.34)], (90, 255, 120), 2.5, 0.011, -0.24)
    hanging(f, 0.35, 4.6, 6.0, 1.0, green, ["THE", "GREEN", "BEETLE"], dict(color=(232, 226, 200), mat=PAINT), cap=0.24, font="limelight", glow=0.06, fine=False, rim=paint(214, 190, 120))
    # Vance Avenue side.
    s = p.face((0.05, 27.05), (0, 0))
    holes = spots(6, 1.05, 0, s.L - 1, 5.3, 7.4) + spots(4, 1.6, 2, s.L - 8, 1.5, 3.1)
    opened(s, holes, -2.0, 8.9, 0.18, **wall)
    hung(s, holes, -0.18)
    sills(s, holes, white)
    lintels(s, holes[:6], white)
    s.wall(0, s.L, 8.9, 9.6, **wall)
    s.blocks([(0, s.L, 9.6, 9.72)], 0.05, -0.3, faces="flrt", **white)
    p.place((0, 0, L, 27), 10.3)


@front("m335")
def m335(p):
    wall, trim = brick(64, 64, 66), stone(206, 202, 192)  # painted: dark grey with white bands, seen in the picture of its side wall
    body(p, wall, back=rear(), skip=("front", "right"))
    f = p.face((0, 0), (7.63, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.4, [("g", 1.6), ("e", 1.7), ("g", 1.6)], dict(frame=(60, 74, 78), stall=paint(60, 74, 78), lights=8))], 4.2, wall)
    f.blocks([(0.4, L - 0.4, 3.45, 4.0)], 0.1, faces="flrtb", **paint(60, 74, 78))
    storey(f, 4.2, 8.0, spots(4, 0.85, 0, L, 5.2, 7.1), wall, head=trim, sill=trim)
    f.sheet(shapely.union_all([box(s - 0.3, 7.6, s + 0.3, 7.78) for s in (1.4, 3.0, 4.6, 6.2)]), 0.015, fine=True, color=(40, 40, 40))
    belt(f, 8.0, 0.14, 0.1, trim)
    parapet(f, level(L, 8.85), 8.0, wall, cap=trim)
    # Vance Avenue side: white arrows on dark grey round a panel of squares, our own picture in the place of the mural there.
    s = p.face((L, 0), (7.5, 21.8))
    holes = spots(5, 0.95, 1, s.L - 1, 5.6, 7.3) + [(20.0, 21.0, 1.3, 3.0)]
    opened(s, holes, -2.0, 8.75, 0.16, **wall)
    hung(s, holes, -0.16)
    sills(s, holes, trim)
    for h, tall in ((3.95, 0.12), (4.35, 0.1), (5.05, 0.12), (8.0, 0.14)):
        belt(s, h, tall, 0.05, trim)
    s.studs(s.row(0.4), 0.2, 4.1, 4.3, 0.05, fine=True, **trim)
    y = s.highest(0, 19.4) + 0.12
    arrows(s, 0.25, 19.4, y, 3.92, y + 1.35, gap=(7.6, 11.6), **paint(212, 210, 204))
    pixels(s, 7.6, 11.6, y, 3.92, 11, 10, [(58, 54, 52), (92, 86, 82), (128, 121, 116), (166, 160, 154), (206, 202, 196)])
    p.place((0, 0, L, 21.8), 9.0)


@front("m341")
def chapman(p):
    wall, light, white = brick(92, 66, 58), stone(198, 190, 172), stone(214, 208, 196)
    body(p, wall, back=rear())
    f = p.face((0, 0), (16.52, 0))
    L = f.L
    bay = L / 3
    ground(f, [(k * bay + 0.75, (k + 1) * bay - 0.75, 3.7, [("g", 1.3), ("e" if k == 1 else "g", 1.5), ("g", 1.3)], dict(frame=(40, 40, 40), stall=paint(48, 46, 44), lights=6)) for k in range(3)], 4.6, wall)
    fascia(f, bay + 0.75, 2 * bay - 0.75, 3.85, 4.5, paint(40, 40, 40), "CHAPMAN FURNITURE", paint(222, 210, 176), 0.32, "playfair-display")
    holes = [(k * bay + 0.75, (k + 1) * bay - 0.75, 5.4, 7.6) for k in range(3)]
    storey(f, 4.6, 8.3, holes, wall, frame=(70, 72, 72), cols=4, rows=2, sill=white, use=SHOP, blinds=0.2)
    f.blocks([(max(0, k * bay - 0.62), min(L, k * bay + 0.62), -1.5, 8.3) for k in range(4)], 0.16, faces="flrt", **light)
    f.blocks([(max(0, k * bay - 0.7), min(L, k * bay + 0.7), 7.95, 8.3) for k in range(4)], 0.24, 0.16, faces="flrtb", fine=True, **white)
    belt(f, 8.3, 0.24, 0.26, white)
    parapet(f, stepped(L, 10.05, [(0, 0.25), (0.6, 0), (bay * 0.96, 0.3), (bay * 2.04, 0), (L - 0.6, 0.25)]), 8.54, wall, cap=white)
    for k in range(3):  # bull's eyes with garlands
        c = (k + 0.5) * bay
        ring = shapely.Point(c, 9.35).buffer(0.42, quad_segs=5)
        f.sheet(ring.difference(ring.buffer(-0.14)), 0.09, 0.0, **white)
        f.sheet(ring.buffer(-0.14), 0.02, color=(60, 54, 50))
        for i in (-1, 1):
            t = np.linspace(0, 1, 7)
            curve = shapely.LineString([(c + i * (0.45 + 1.1 * q), 9.45 - 0.42 * 4 * q * (1 - q) * 0.9) for q in t]).buffer(0.07, quad_segs=1)
            f.sheet(curve, 0.06, 0.0, fine=True, **white)
    p.place((-4.4, 0, 16.8, 25.2), 10.4)


@front("m345")
def south_of_beale(p):
    wall, trim = brick(118, 72, 58), stone(196, 188, 168)
    body(p, wall, back=rear(), pieces=[((0, 0, 15.48, 31.7), 11.12, 0.35)])
    f = p.face((0, 0), (15.48, 0))
    L = f.L
    black = dict(frame=(34, 34, 35), stall=paint(40, 40, 41), lights=7)
    ground(f, [(0.6, 7.0, 3.5, [("g", 1.8), ("g", 1.4), ("e", 1.7), ("g", 1.6)], black), (8.4, L - 0.6, 3.5, [("g", 1.6), ("d", 1.0), ("g", 1.6), ("g", 1.4)], black), (7.25, 8.15, 2.6, [("d", 1)], dict(frame=(70, 40, 34), transom=0.3))], 4.4, wall)
    fascia(f, 0.6, 7.0, 3.6, 4.25, paint(34, 34, 35), "SOUTH OF BEALE", paint(226, 92, 44), 0.38, "oswald", glow=0.14)
    fascia(f, 8.4, L - 0.6, 3.6, 4.25, paint(34, 34, 35))
    belt(f, 4.4, 0.18, 0.12, trim)
    for h0, sill_at, top in ((4.4, 5.1, 7.6), (7.6, 8.3, 10.7)):
        storey(f, h0, top + 0.1 * (h0 > 5), spots(7, 1.05, 0, L, sill_at, sill_at + 1.9, ends=0.8), wall, head=trim, sill=trim)
    belt(f, 10.8, 0.26, 0.2, trim)
    parapet(f, stepped(L, 11.85, [(0, 0.2), (0.8, 0), (L / 2 - 2, 0.35), (L / 2 + 2, 0), (L - 0.8, 0.2)]), 11.06, wall, cap=trim)
    frame_of_brick(f, L / 2 - 1.6, L / 2 + 1.6, 11.3, 11.95, 0.1, 0.05, **trim)
    f.awning(8.5, L - 0.7, 3.5, 1.1, 0.7, (44, 44, 46), 0.2, fine=True)
    hanging(f, 7.7, 5.0, 6.7, 0.95, paint(30, 30, 31), ["S", "O", "B"], dict(color=(226, 92, 44), mat=PAINT), cap=0.4, font="anton", glow=0.12)
    p.place((0, 0, L, 31.7), 12.3)


@front("ambassador")
def ambassador(p):
    wall, trim = brick(118, 72, 58), stone(200, 192, 172)
    body(p, wall, back=rear(), skip=("front", "left"))
    f = p.face((0, 0), (11.95, 0))
    L = f.L
    bay = (L - 0.5) / 6
    g = f.highest(0, L)
    shops = [(0.45 + k * 2 * bay, 0.05 + (k * 2 + 2) * bay, 3.3, [("d", 1.0), ("g", 1.4), ("w", 0.3)] if k == 1 else [("g", 1), ("g", 1)], dict(frame=(50, 48, 46), stall=trim)) for k in range(3)]
    ground(f, shops, 3.9, trim)
    f.blocks([(k * 2 * bay + 0.03, k * 2 * bay + 0.42, -1.5, 3.55) for k in range(4)], 0.14, faces="flrt", **trim)
    belt(f, 3.55, 0.3, 0.26, trim)
    urns = Stamp(lambda b: urn(b, 0.75, **trim))
    urns.press(p.b, f, [k * 2 * bay + 0.23 for k in range(4)], 3.85, 0.2)
    for h0, at, top in ((3.9, 4.6, 6.9), (6.9, 7.6, 10.0)):
        storey(f, h0, top, spots(6, 1.0, 0, L, at, at + 1.75, ends=0.6), wall, head=trim, sill=trim)
    belt(f, 10.0, 0.22, 0.16, trim)
    parapet(f, stepped(L, 10.85, [(0, 0.2), (0.7, 0), (L - 0.7, 0.2)]), 10.0, wall, cap=trim)
    fascia(f, L / 2 - 2.2, L / 2 + 2.2, 10.28, 10.75, paint(206, 198, 176), "AMBASSADOR HOTEL", paint(64, 50, 44), 0.3, "cinzel", out=0.04)
    s = p.face((0.2, 45.6), (0, 0))
    side_windows(s, 0, s.L, (1.3, 4.6, 7.6), 13, 1.0, 1.7, wall, foot=-2.5, top=10.7, head=tone(wall, 1.12))
    p.place((0, 0, L, 45.6), 11.3)


@front("v85")
def v85(p):
    wall, trim = brick(150, 96, 74), stone(190, 184, 168)
    W = 12.98
    body(p, wall, back=rear(), pieces=[((0, 0, W, 18.6), 8.15, 0.05)], lip=0.05)
    gable(p.b, 0, 0.25, W, 18.6, 8.15, 9.35, along="v", wall=wall, color=(96, 92, 90), mat=METAL)
    f = p.face((0, 0), (W, 0))
    ground(f, [(0.8, 5.2, 3.1, [("g", 1.4), ("d", 1.0), ("g", 1.4)], dict(frame=(48, 48, 48), stall=wall)), (7.6, 12.0, 3.1, [("g", 1), ("g", 1)], dict(frame=(48, 48, 48), stall=wall))], 4.2, wall)
    storey(f, 4.2, 8.1, spots(5, 1.1, 0, W, 5.0, 7.0), wall, sill=trim, head=trim)
    parapet(f, stepped(W, 8.9, [(0, 0), (2.4, 0.6), (4.6, 1.3), (W - 4.6, 0.6), (W - 2.4, 0)]), 8.1, wall, cap=trim)
    p.place((0, 0, W, 18.6), 10.2)


@front("m361")
def m361(p):
    """Its front is the northern bay of the one that good_fortune draws."""
    body(p, brick(150, 110, 88), back=rear())
    p.clear((0, 0, 7.6, 21.4))


@front("m363")
def good_fortune(p):
    """One Art Deco front over two lots, drawn with the southern one of the two."""
    wall = brick(150, 110, 88)
    glazed, green, bronze = paint(188, 178, 150), paint(78, 104, 88), paint(58, 54, 48)
    W = 14.71 + 7.27
    body(p, wall, back=rear())
    f = p.face((0, 0), (W, 0))
    L = f.L
    bay = L / 3
    joints = dict(color=(188, 178, 150), mat=STONE)
    shops = [(k * bay + 0.62, (k + 1) * bay - 0.62, 3.7, [("g", 1.4), ("D" if k != 1 else "e", 1.7), ("g", 1.4)] if k != 1 else [("G", 1), ("G", 1), ("G", 1), ("G", 1)], dict(frame=(204, 198, 180), stall=paint(188, 178, 150), transom=1.0, lights=9)) for k in range(3)]
    ground(f, shops, 4.0, joints)
    f.wall(0, L, 4.0, 5.3, **joints)
    for y in (4.05, 5.0):
        f.blocks([(k * bay + 0.62, (k + 1) * bay - 0.62, y, y + 0.07) for k in range(3)], 0.05, faces="ftb", fine=True, **green)
    leaf = Stamp(lambda b: rosette(b, 0.2, 7, 0.05, glazed["color"], eye=green["color"], mat=PAINT))
    leaf.press(p.d, f, [k * bay + 0.62 + (j + 0.5) * (bay - 1.24) / 6 for k in range(3) for j in range(6)], 4.55, 0.01)
    parapet(f, stepped(L, 5.75, [(0, 0)] + [q for k in range(3) for q in ((k * bay + 2.0, 0.28), ((k + 1) * bay - 2.0, 0))]), 5.3, joints, cap=glazed)
    # Buttresses that rise in steps past the parapet.
    for w, o, y in ((1.1, 0.1, 5.75), (0.7, 0.24, 6.2), (0.34, 0.36, 6.65)):
        f.blocks([(max(0, k * bay - w / 2), min(L, k * bay + w / 2), -1.5, y) for k in range(4)], o, -0.25 if y > 5 else 0, faces="flrt", **joints)
    f.blocks([(max(0, k * bay - 0.13), min(L, k * bay + 0.13), 4.2, 6.5) for k in range(4)], 0.4, 0.36, faces="flrt", fine=True, **green)
    f.text("GOOD FORTUNE CO.", L * 5 / 6, 4.14, 0.3, 0.06, "righteous", fine=True, color=(150, 40, 34), mat=PAINT, depth=0.05, light=0.1, prog=WITH_LAMPS)
    neon(f, "RAMEN", L * 5 / 6 + 1.3, 2.0, 0.24, (255, 90, 70), 2.5, "josefin-sans", out=-0.2, tube=0.017, curve=3)
    p.place((0, 0, L, 21.4), 6.7)


@front("m371")
def m371(p):
    wall, trim = brick(166, 140, 116), paint(196, 188, 168)
    body(p, brick(134, 84, 68), back=rear())
    f = p.face((0, 0), (11.58, 0))
    L = f.L
    teal = paint(58, 78, 74)
    ground(f, [(0.35, L - 0.35, 3.6, [("e", 1.7), ("|", 0.14), ("g", 2), ("|", 0.14), ("g", 2), ("|", 0.14), ("g", 2), ("|", 0.14), ("g", 2)], dict(frame=(50, 66, 62), stall=teal, lights=10, transom=0.9))], 4.5, wall)
    cornice(f, 3.75, 0.55, 0.34, teal, brackets=2.2, size=0.2)
    C = [(q[0] + q[1]) / 2 for q in spots(5, 1.0, 0, L, 0, 0)]
    rounds(f, C, 1.0, 7.5, 4.5, 9.0, 5.4, 0.2, wall, dict(rows=2, frame=(206, 202, 190), use=FLATS, blinds=0.45), ring=0.22, out=0.09, look=tone(wall, 1.12), rise=0.28, imposts=True)
    sills(f, [(c - 0.5, c + 0.5, 5.4, 7) for c in C], trim)
    f.sheet(shapely.MultiPolygon([box(c - 0.34, 8.62, c + 0.34, 8.88) for c in C]), 0.02, fine=True, **IRON)
    belt(f, 9.0, 0.1, 0.06, tone(wall, 1.1))
    f.studs(f.row(0.42), 0.2, 9.35, 9.6, 0.1, **tone(wall, 0.95))
    belt(f, 9.6, 0.12, 0.14, tone(wall, 1.05))
    parapet(f, level(L, 10.4), 9.0, wall, cap=trim)
    p.place((0, 0, L, 28.4), 10.6)


# East side, north to south as one looks at it ------------------------------------------------------------------------
@front("m300")
def cupcake(p):
    wall, pale, pink = brick(140, 96, 78), matte(214, 206, 190), paint(188, 92, 118)
    body(p, wall, back=rear(), skip=("front", "left"))
    f = p.face((0, 0), (7.05, 0))
    L = f.L
    ground(f, [(0.5, 2.9, 3.0, [("g", 1)], dict(frame=(210, 204, 194), stall=pale)), (3.15, 4.15, 3.0, [("d", 1)], dict(frame=(210, 204, 194))), (4.4, L - 0.4, 3.0, [("g", 1)], dict(frame=(210, 204, 194), stall=pale))], 3.4, pale)
    f.wall(0, L, 3.4, 5.6, **pale)
    fascia(f, 0.5, L - 0.5, 3.35, 4.1, pink, "Cupcake Cutie", paint(244, 236, 226), 0.42, "pacifico", glow=0.05)
    f.awning(0.4, 3.0, 3.1, 0.9, 0.55, (188, 92, 118), 0.18, fine=True)
    f.awning(4.3, L - 0.3, 3.1, 0.9, 0.55, (188, 92, 118), 0.18, fine=True)
    belt(f, 5.6, 0.14, 0.1, tone(pale, 0.92))
    parapet(f, level(L, 6.55), 5.6, pale, cap=tone(pale, 0.9))
    # Pontotoc Avenue side: a worn wall painting, our own picture in the place of the one that pupils made here in 1983.
    s = p.face((-0.1, 25.7), (0, 0))
    holes = [(1.2, 2.5, 1.6, 3.2), (3.4, 4.7, 1.6, 3.2), (11.2, 13.4, 2.3, 3.6), (21.4, 22.7, 1.6, 3.2)]
    opened(s, holes, -2.0, 6.29, 0.16, **wall)
    hung(s, holes[:2] + holes[3:], -0.16)
    sills(s, holes, pale)
    s.wall(11.2, 13.4, 2.3, 3.6, -0.1, **paint(104, 112, 108))
    y = s.highest(5.5, 20.0) + 0.1
    faded(s, 5.6, 19.8, y, 5.55, clear=box(11.15, 2.2, 13.45, 3.65))
    s.sheet(box(0, 5.6, s.L, 6.29), 0.02, **paint(122, 140, 122))
    s.blocks([(c - 0.3, c + 0.3, 0.3, 5.6) for c in (0.5, 5.2, 20.2, s.L - 0.5)], 0.12, faces="flrt", **brick(176, 166, 148))
    p.place((0, 0, L, 25.7), 6.7)


@front("m302")
def m302(p):
    wall, dark = brick(118, 84, 70), paint(58, 56, 54)
    body(p, brick(136, 92, 76), back=rear())
    f = p.face((0, 0), (19.04, 0))
    L = f.L
    third = L / 3
    kinds = ([("g", 1.6), ("e", 1.5), ("g", 1.6)], [("g", 1.6), ("d", 0.95), ("g", 1.6), ("w", 0.3)], [("g", 1.4), ("g", 1.4), ("e", 1.5)])
    ground(f, [(k * third + 0.3, (k + 1) * third - 0.3, 3.2, kinds[k], dict(frame=(46, 45, 44), stall=(paint(58, 56, 54), brick(118, 84, 70), paint(70, 80, 76))[k], lights=7)) for k in range(3)], 3.9, wall)
    names = (("SPA", "sacramento"), ("SOUTH MAIN MASSAGE", "josefin-sans"), ("306", "oswald"))
    for k, (w, font) in enumerate(names):
        fascia(f, k * third + 0.35, (k + 1) * third - 0.35, 3.25, 3.75, (dark, paint(214, 206, 188), paint(70, 80, 76))[k], w, (paint(222, 214, 196), paint(70, 58, 50), paint(222, 214, 196))[k], 0.28, font)
    f.wall(0, L, 3.9, 5.0, **wall)
    pent(f, 4.1, 0.95, 0.8, TILE)
    parapet(f, stepped(L, 5.65, [(0, 0.35), (0.6, 0), (third - 0.3, 0.35), (third + 0.3, 0), (2 * third - 0.3, 0.35), (2 * third + 0.3, 0), (L - 0.6, 0.35)]), 5.0, wall, cap=PALE)
    p.place((0, 0, L, 25.4), 6.2)


@front("m310")
def m310(p):
    wall, white = brick(106, 66, 54), stone(212, 206, 192)
    body(p, brick(130, 82, 66), back=rear())
    f = p.face((0, 0), (12.94, 0))
    L = f.L
    pier = 0.75
    ground(f, [(pier, 5.6, 3.6, [("g", 1.6), ("g", 1.6), ("e", 1.5)], dict(frame=(30, 31, 33), stall=BLACK, top=BLACK)), (5.85, 7.1, 3.6, [("d", 1)], dict(frame=(30, 31, 33), transom=1.2)), (7.35, L - pier, 3.6, [("e", 1.5), ("g", 1.6), ("g", 1.6)], dict(frame=(30, 31, 33), stall=BLACK, top=BLACK))], 4.4, wall)
    f.wall(pier, L - pier, 3.6, 4.4, 0.03, **BLACK)
    f.text("310", 6.47, 3.78, 0.42, 0.05, "oswald", fine=True, color=(222, 216, 200), mat=PAINT, depth=0.03)
    holes = [(1.35, 2.45, 5.35, 7.55), (3.35, 4.45, 5.35, 7.55), (5.55, 6.4, 5.35, 7.55), (6.54, 7.39, 5.35, 7.55), (8.5, 9.6, 5.35, 7.55), (10.5, 11.6, 5.35, 7.55)]
    storey(f, 4.4, 8.9, holes, wall, sill=None)
    surrounds(f, [holes[0], holes[1], holes[4], holes[5]], white, 0.2, 0.06, teeth=0.16, key=0.28)
    surrounds(f, [(5.55, 7.39, 5.35, 7.55)], white, 0.2, 0.06, teeth=0.16, key=0.28)
    for a, b in ((0, pier), (L - pier, L)):
        f.blocks([(a, b, -1.5, 9.6)], 0.1, faces="flrt", **white)
        for y in np.arange(0.5, 9.4, 0.6):
            f.blocks([(a, b, y, y + 0.03)], 0.104, 0.1, faces="f", fine=True, **tone(white, 0.7))
    cornice(f, 8.75, 0.5, 0.42, white, brackets=0.7, s0=0, s1=L)
    parapet(f, peak(L, 10.35, 0.42, L / 2 - 2.1, L / 2 + 2.1, 0.18), 9.2, wall, cap=white)
    crest(f, 9.55, "baluster", 0.02, tall=0.55, step=0.3, wide=0.13, s0=1.2, s1=L / 2 - 2.4, look=white, deep=0.12)
    crest(f, 9.55, "baluster", 0.02, tall=0.55, step=0.3, wide=0.13, s0=L / 2 + 2.4, s1=L - 1.2, look=white, deep=0.12)
    p.place((0, 0, L, 45), 11.2)


@front("m314")
def pontotoc_lounge(p):
    wall, white, tiles = brick(112, 58, 48), stone(206, 198, 182), paint(40, 62, 66)
    body(p, brick(128, 78, 64), back=rear())
    f = p.face((0, 0), (7.07, 0))
    L = f.L
    ground(f, [(0.45, L - 0.45, 3.3, [("g", 1.7), ("D", 1.7), ("g", 1.7)], dict(frame=(120, 96, 58), stall=tiles, reveal=tiles, lights=6))], 4.2, tone(tiles, 1.2))
    f.text("PONTOTOC", L / 2, 3.5, 0.42, 0.02, "limelight", fine=True, color=(226, 196, 120), mat=PAINT, depth=0.05, light=0.14, prog=WITH_LAMPS)
    storey(f, 4.2, 8.2, [(0.65, 1.65, 5.2, 7.2), (L - 1.65, L - 0.65, 5.2, 7.2)], wall, head=white, sill=white, key=0.22, frame=(206, 200, 186))
    # Bay window of pressed metal in the middle.
    c, w, deep = L / 2, 2.5, 0.75
    a = [f.plan(c - w / 2), f.plan(c - w / 2 + 0.6, deep), f.plan(c + w / 2 - 0.6, deep), f.plan(c + w / 2)]
    for q, r in zip(a, a[1:]):
        g = p.face(q, r)
        g.wall(0, g.L, 4.5, 5.2, **white)
        glass(g, 0.08, g.L - 0.08, 5.2, 7.2, 0.0, 2 if g.L > 1.1 else 1, 2, (206, 200, 186), use=FLATS, blinds=0.4)
        g.blocks([(0, 0.08, 5.2, 7.2), (g.L - 0.08, g.L, 5.2, 7.2)], 0.02, faces="f", **white)
        g.wall(0, g.L, 7.2, 7.75, **white)
        cornice(g, 7.6, 0.28, 0.2, white, caps=False)
    lid(p.b, a, 7.85, **white)
    flatten(p.b, poly(ccw(a)), lambda q: np.stack([q[:, 0], np.full(len(q), 4.5), -q[:, 1]], 1), -UP, True, **(white | {"ao": 0.5}))
    f.sheet(shapely.MultiPolygon([box(x - 0.24, 8.45, x + 0.24, 8.75) for k in (1.15, c, L - 1.15) for x in (k - 0.33, k + 0.33)]), 0.02, fine=True, **IRON)
    cornice(f, 8.95, 0.42, 0.36, white, dentils=0.2)
    f.wall(0, L, 8.2, 9.3, **wall)
    parapet(f, peak(L, 9.75, 0.75, 1.0, L - 1.0, 0.15), 9.3, wall, cap=white)
    p.place((0, 0, L, 28), 10.7)


@front("m316")
def m316(p):
    wall, white = brick(112, 72, 58), stone(210, 204, 190)
    body(p, brick(134, 90, 74), back=rear())
    f = p.face((0, 0), (22.87, 0))
    L = f.L
    bay = L / 4
    kinds = ([("g", 1.6), ("e", 1.6), ("g", 1.6)], [("g", 1.5), ("g", 1.5), ("g", 1.5)], [("g", 1.6), ("d", 1.0), ("g", 1.6)], [("g", 1.6), ("e", 1.6), ("g", 1.6)])
    ground(f, [(k * bay + 0.4, (k + 1) * bay - 0.4, 3.4, kinds[k], dict(frame=(42, 42, 43), stall=paint(52, 52, 52), transom=0.8, lights=8)) for k in range(4)], 4.5, wall)
    f.blocks([(0.4, L - 0.4, 3.5, 4.4)], 0.09, faces="flrtb", **stone(206, 200, 186))
    holes = [(k * bay + 0.55, (k + 1) * bay - 0.55, 5.1, 7.5) for k in range(4)]
    opened(f, holes, 4.5, 8.1, 0.22, **wall)
    for k, (a, b, c, d) in enumerate(holes):
        glass(f, a, b, c, d, -0.22, 8, 4, (64, 66, 66), use=OFFICE, blinds=0.12, bar=0.04)
    f.blocks([(0.3, L - 0.3, 4.92, 5.1)], 0.12, faces="flrtb", **white)
    f.wall(0, L, 8.1, 8.6, **wall)
    pts = [(0.0, 8.95)]
    for k in range(4):
        pts += [(k * bay + 0.5, 8.95), ((k + 0.5) * bay, 9.4), ((k + 1) * bay - 0.5, 8.95)]
    parapet(f, [*pts, (L, 8.95)], 8.6, wall, cap=white, t=0.16, lip=0.1)
    for k in range(5):  # white crosses set into the piers
        s = min(max(k * bay, 0.42), L - 0.42)
        f.blocks([(s - 0.07, s + 0.07, 7.75, 8.6), (s - 0.27, s + 0.27, 8.1, 8.24)], 0.04, faces="flrtb", fine=True, **white)
    p.place((0, 0, L, 27.8), 9.6)


@front("m322")
def merchants(p):
    wall, white = brick(124, 78, 62), stone(208, 200, 184)
    W, L = 14.5, 22.72
    dark = cladding(70, 74, 78)
    body(p, wall, back=rear(), pieces=[((0, 0, W, 9.8), 11.2, 0.3), ((13.8, 9.8, W, 31.2), 6.9, 0.2), ((W, 0, L, 31.2), 6.85, 0.9)], sides={"right": dark, "back": dark}, things=False)
    f = p.face((0, 0), (W, 0))
    ground(f, [(0.6, 6.4, 3.4, [("g", 1.7), ("e", 1.6), ("g", 1.7)], dict(frame=(46, 46, 46), stall=paint(50, 54, 52), lights=6)), (7.6, W - 0.6, 3.4, [("g", 1.6), ("d", 1.0), ("g", 1.6), ("g", 1.2)], dict(frame=(46, 46, 46), stall=paint(50, 54, 52), lights=6)), (6.65, 7.35, 2.6, [("d", 1)], dict(frame=(54, 44, 38), transom=0.25))], 4.6, wall)
    belt(f, 4.6, 0.18, 0.1, white)
    x = [(0.8, 2.9, 2), (4.0, 5.05, 1), (5.95, 7.0, 1), (7.6, 8.65, 1), (9.55, 10.6, 1), (11.6, 13.7, 2)]
    holes = [(a, b, 6.0, 8.3) for a, b, _ in x]
    opened(f, holes, 4.6, 9.6, 0.22, **wall)
    for (a, b, c, d), (_, _, n) in zip(holes, x):
        hung(f, [(a, b, c, d)], -0.22, cols=n)
    surrounds(f, holes, white, 0.17, 0.05, key=0.26, head=0.34)
    belt(f, 9.6, 0.16, 0.12, white)
    parapet(f, stepped(W, 11.6, [(0, 0.0), (1.2, 0.5), (3.6, 0.85), (W - 3.6, 0.5), (W - 1.2, 0)]), 9.76, wall, cap=white)
    frame_of_brick(f, 4.0, W - 4.0, 10.55, 11.75, 0.12, 0.05, **white)
    f.text("MERCHANTS HOTEL", W - 2.7, 10.05, 0.3, 0.012, "oswald", fine=True, color=(196, 186, 164), mat=MATTE, depth=0.004)
    for s in (2.4, W - 2.4):
        f.blocks([(s - 0.28, s + 0.28, 12.2, 12.75)], 0.03, -0.35, faces="flrt", **white)
    # The flats added at the corner of Vance: two floors of dark sheet and glass with rooms on the roof.
    g = p.face((W, 0), (L, 0))
    ground(g, [(0.6, g.L - 0.6, 3.0, [("G", 1), ("D", 1.2), ("G", 1), ("G", 1)], dict(frame=(40, 42, 44), transom=0.0))], 3.6, dark)
    storey(g, 3.6, 7.75, [(0.6, 3.8, 4.3, 6.6), (4.4, g.L - 0.6, 4.3, 6.6)], dark, frame=(44, 46, 48), cols=2, rows=1, sill=None)
    s = p.face((L, 0), (23.1, 31.2))
    n = 7
    holes = [(k * s.L / n + 0.8, (k + 1) * s.L / n - 0.8, y, y + 2.2) for k in range(n) for y in (0.7, 4.2)]
    s.wall(0, s.L, -2, 7.75, -0.02, **dark)
    for a, b, c, d in holes:
        glass(s, a, b, c, d, 0.01, 2, 1, (44, 46, 48), use=FLATS, blinds=0.35)
        s.blocks([(a - 0.06, b + 0.06, d, d + 0.08), (a - 0.06, b + 0.06, c - 0.08, c)], 0.1, 0.0, faces="flrtb", fine=True, **dark)
    for v, d in ((7.5, 4.2), (18.0, 4.7), (25.5, 4.5)):
        roof_room = [(16.6, v - d / 2), (20.4, v - d / 2), (20.4, v + d / 2), (16.6, v + d / 2)]
        house(p.b, roof_room, 6.85, 9.25, matte(196, 194, 188), (190, 188, 182))
        r = p.face((20.4, v - d / 2), (20.4, v + d / 2))
        glass(r, 0.4, d - 0.4, 6.95, 9.0, 0.02, 2, 1, (44, 46, 48), use=FLATS)
    p.place((0, 0, L, 31.2), 12.8)


@front("v104")
def v104(p):
    wall, pale = brick(146, 104, 82), stone(192, 186, 172)
    body(p, wall, skip=("front", "left", "right"))
    f = p.face((0, 0), (13.85, 0))
    look = dict(w=1.7, h=1.9, recess=0.16, mull=(0.85, 0.95), bar=0.05, frame=(66, 66, 66), use=FLATS, blinds=0.5)
    for a, b, n in (((0, 0), (13.85, 0), 4), ((13.8, 0), (14.1, 22.9), 6), ((0.1, 23.1), (0, 0), 6)):
        g = p.face(a, b)
        g.wall(0, g.L, -2.0, 0.4, **pale)
        g.win(0, g.L, 0.4, 10.0, 3, n, look, **wall)
        g.wall(0, g.L, 10.0, 10.9, **wall)
        belt(g, 0.3, 0.14, 0.06, pale)
        g.blocks([(0, g.L, 10.8, 10.95)], 0.07, -0.3, faces="flrtb", **pale)
    door(f, 6.3, 7.6, f.low(7) + 0.05, f.low(7) + 2.4, 0.03, (52, 52, 52))
    canopy(f, 5.6, 8.3, 2.95, 1.2, 0.16, rods=2)
    p.place((0, 0, 13.9, 23), 11.0)


@front("m338")
def m338(p):
    wall, trim = brick(96, 62, 52), stone(186, 176, 156)
    body(p, wall, back=rear(), skip=("front", "left"))
    f = p.face((0, 0), (7.94, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.3, [("e", 1.7), ("g", 1.7), ("g", 1.7)], dict(frame=(58, 40, 36), stall=paint(76, 44, 38), lights=7))], 4.2, wall)
    f.blocks([(0.4, L - 0.4, 3.4, 4.0)], 0.12, faces="flrtb", **paint(76, 44, 38))
    storey(f, 4.2, 8.0, spots(4, 0.95, 0, L, 5.1, 7.0), wall, sill=trim, head=trim)
    surrounds(f, spots(4, 0.95, 0, L, 5.1, 7.0), trim, 0.1, 0.05, teeth=0.1, key=0, sill=False)
    f.wall(0, L, 8.0, 8.4, **wall)
    parapet(f, level(L, 8.85), 8.4, wall, cap=trim)
    # What is left of the old metal cornice, over the first bay only.
    cornice(f, 8.15, 0.45, 0.4, trim, s0=0.0, s1=2.1, brackets=0.9)
    arch = shapely.Point(1.05, 8.6).buffer(0.95, quad_segs=6).intersection(box(0, 8.6, 2.1, 9.7))
    f.sheet(arch, 0.12, -0.12, **trim)
    f.sheet(arch.buffer(-0.2), 0.13, fine=True, **tone(trim, 0.6))
    s = p.face((-0.1, 21.6), (0, 0))
    holes = spots(6, 0.95, 0.5, s.L - 0.5, 5.1, 7.0) + spots(3, 1.0, 1, s.L - 6, 1.6, 3.2)
    opened(s, holes, -2.0, 8.4, 0.16, **wall)
    hung(s, holes, -0.16)
    sills(s, holes, trim)
    p.place((0, 0, L, 21.6), 9.6)


@front("m340")
def bennett(p):
    wall, white, teal = brick(132, 118, 104), stone(206, 200, 186), (46, 104, 104)
    body(p, brick(138, 96, 80), back=rear())
    f = p.face((0, 0), (15.15, 0))
    L = f.L
    ground(f, [(0.5, 4.7, 3.3, [("g", 1.6), ("g", 1.6)], dict(frame=(60, 58, 56), stall=paint(84, 82, 78))), (5.1, 8.5, 3.3, [("g", 1.6), ("e", 1.5)], dict(frame=(60, 58, 56), stall=paint(84, 82, 78))), (11.0, L - 0.5, 3.3, [("g", 1.6), ("g", 1.6)], dict(frame=(60, 58, 56), stall=paint(84, 82, 78)))], 4.4, wall)
    # Pedimented door to the flat above.
    y = f.low(9.75)
    door(f, 9.25, 10.25, y + 0.05, y + 2.3, 0.02, solid=paint(88, 44, 38))
    f.blocks([(8.95, 9.22, y - 0.5, y + 2.6), (10.28, 10.55, y - 0.5, y + 2.6)], 0.14, faces="flrt", **white)
    f.sheet(poly([(8.8, y + 2.6), (10.7, y + 2.6), (10.7, y + 2.8), (9.75, y + 3.35), (8.8, y + 2.8)]), 0.24, 0.0, **white)
    f.awning(0.4, 4.8, 3.3, 1.2, 0.75, teal, 0.22)
    f.awning(5.0, 8.6, 3.3, 1.2, 0.75, teal, 0.22)
    f.awning(10.9, L - 0.4, 3.3, 1.2, 0.75, teal, 0.22)
    fascia(f, 0.5, 8.5, 3.5, 4.1, paint(206, 200, 186), "BENNETT STAINED GLASS", paint(52, 60, 62), 0.32, "playfair-display")
    holes = spots(4, 2.6, 0, L, 5.3, 7.3, ends=0.75)
    storey(f, 4.4, 8.0, holes, wall, cols=3, sill=white)
    surrounds(f, holes, white, 0.16, 0.06, key=0.3, head=0.3, sill=False)
    cornice(f, 7.95, 0.66, 0.62, paint(150, 142, 128), brackets=0.62, dentils=0.2)
    parapet(f, level(L, 9.15), 8.6, wall, cap=white)
    for s in np.linspace(0.6, L - 0.6, 5):
        f.blocks([(s - 0.5, s + 0.5, 9.2, 9.65)], 0.02, -0.32, faces="flrt", **wall)
        f.blocks([(s - 0.56, s + 0.56, 9.65, 9.75)], 0.07, -0.37, faces="flrtb", **white)
    p.place((0, 0, L, 14.5), 9.9)


@front("m344")
def crane(p):
    wall, trim, teal = brick(142, 96, 72), stone(196, 188, 168), (40, 92, 96)
    body(p, brick(134, 90, 74), back=rear())
    f = p.face((0, 0), (11.54, 0))
    L = f.L
    ground(f, [(0.5, L - 0.5, 3.3, [("g", 1.6), ("g", 1.6), ("e", 1.7), ("g", 1.6), ("g", 1.6)], dict(frame=(46, 60, 60), stall=paint(46, 60, 60), lights=9))], 4.5, wall)
    f.awning(0.4, L - 0.4, 3.35, 1.3, 0.8, teal, 0.24)
    f.text("F. L. CRANE & SONS", L / 2, 3.72, 0.42, 0.03, "bevan", fine=True, color=(66, 48, 40), mat=PAINT, depth=0.03)
    belt(f, 4.5, 0.14, 0.08, trim)
    holes = spots(5, 1.6, 0, L, 5.3, 7.2, ends=0.6)
    storey(f, 4.5, 7.6, holes, wall, cols=2, sill=trim)
    belt(f, 7.2, 0.24, 0.05, trim)
    f.wall(0, L, 7.6, 9.2, **wall)
    pent(f, 7.95, 1.05, 1.1, TILE)
    # Curved brackets carry the tiles.
    for s in f.row(1.25, 0.2, L - 0.2, 0.14, ends=True):
        q = [f.at(s, 7.0, 0.05), f.at(s, 7.25, 0.4), f.at(s, 7.7, 0.95)]
        p.d.tube(q, 0.06, sides=5, caps=False, **wood(84, 66, 48))
    parapet(f, level(L, 9.6), 9.0, wall, cap=trim)
    p.place((0, 0, L, 27.5), 9.8)


@front("m346")
def m346(p):
    wall, white = brick(160, 126, 98), stone(206, 198, 180)
    body(p, brick(146, 108, 86), back=rear())
    f = p.face((0, 0), (34.41, 0))
    L = f.L
    bay = L / 6
    fronts = [([("g", 1.6), ("e", 1.5), ("g", 1.6)], paint(206, 198, 180), (206, 198, 180), "LUXE BOUTIQUE", "playfair-display", paint(40, 40, 42), paint(214, 196, 150)),
              ([("g", 1.5), ("g", 1.5), ("g", 1.5)], paint(206, 198, 180), (206, 198, 180), None, None, paint(206, 198, 180), None),
              ([("g", 1.6), ("d", 0.95), ("g", 1.6)], paint(196, 190, 176), (196, 190, 176), "350", "oswald", paint(196, 190, 176), paint(70, 66, 60)),
              ([("g", 1.6), ("e", 1.5), ("g", 1.6)], paint(70, 72, 74), (60, 62, 64), "STATE FARM", "archivo-black", paint(206, 200, 188), paint(176, 34, 36)),
              ([("g", 1.5), ("g", 1.5), ("g", 1.5)], paint(70, 72, 74), (60, 62, 64), None, None, paint(206, 200, 188), None),
              ([("g", 1.6), ("d", 0.95), ("g", 1.6)], paint(120, 60, 46), (96, 52, 42), "356", "oswald", paint(120, 60, 46), paint(222, 214, 196))]
    ground(f, [(k * bay + 0.35, (k + 1) * bay - 0.35, 3.1, q[0], dict(frame=q[2], stall=q[1], lights=6)) for k, q in enumerate(fronts)], 3.75, wall)
    for k, q in enumerate(fronts):
        fascia(f, k * bay + 0.35, (k + 1) * bay - 0.35, 3.15, 3.68, q[5], q[3], q[6], 0.28, q[4] or "oswald")
    f.wall(0, L, 3.75, 4.6, **wall)
    pent(f, 4.0, 0.7, 0.75, TILE)
    for k in range(3):
        f.wall(k * 2 * bay, (k + 1) * 2 * bay, 4.6, 4.9, **wall)
    parapet(f, level(L, 5.1), 4.6, wall, cap=white)
    S = [min(max(k * L / 7, 0.3), L - 0.3) for k in range(8)]
    f.blocks([(s - 0.3, s + 0.3, -1.5, 5.45) for s in S], 0.12, -0.3, faces="flrt", **wall)
    f.blocks([(s - 0.36, s + 0.36, 5.45, 5.57) for s in S], 0.18, -0.36, faces="flrtb", **white)
    ball = Stamp(lambda b: b.lathe([(0.12, 0), (0.08, 0.08), (0.2, 0.2), (0.24, 0.34), (0.2, 0.48), (0.0, 0.58)], sides=10, **white))
    ball.press(p.b, f, S, 5.57, -0.1)
    p.place((0, 0, L, 24.7), 6.2)
